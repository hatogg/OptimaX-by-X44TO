"""7.4: optimax-native (Rust) — ті самі пороги й формат стану, що в Python-версії тесту затримки, самоперевірка,
зупинка файлом .stop, і запасний Python-шлях: немає exe, не пройшов перевірку, вимкнено, впав."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import pytest

from _util import ROOT

sys.path.insert(0, ROOT)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import engine as E  # noqa: E402
import latencytest as LT  # noqa: E402
import native as NV  # noqa: E402

NATIVE = os.path.join(ROOT, "native")
CARGO = shutil.which("cargo")


def _rs(name: str) -> str:
    with open(os.path.join(NATIVE, "src", name), encoding="utf-8") as f:
        return f.read()


def test_thresholds_match_python():
    src = _rs("stall.rs")
    assert float(re.search(r"STALL_MIN_US: f64 = ([\d.]+);", src).group(1)) == LT.STALL_MIN_US
    assert float(re.search(r"STALL_WARN_US: f64 = ([\d.]+);", src).group(1)) == LT.STALL_WARN_US
    b = re.search(r"BUCKETS_US: \[f64; \d+\] = \[([^\]]+)\];", src).group(1)
    assert tuple(float(x) for x in b.split(",")) == tuple(float(x) for x in LT.BUCKETS_US)


def test_no_third_party_crates():
    """Без залежностей: під час збирання нічого не завантажується."""
    with open(os.path.join(NATIVE, "Cargo.toml"), encoding="utf-8") as f:
        toml = f.read()
    deps = re.search(r"^\[dependencies\]\n((?:[^\[].*\n?)*)", toml, re.M)
    assert not deps or not deps.group(1).strip()
    with open(os.path.join(NATIVE, "Cargo.lock"), encoding="utf-8") as f:
        assert f.read().count("[[package]]") == 1


@pytest.fixture(scope="module")
def exe():
    if not CARGO:
        pytest.skip("cargo is not installed")
    p = subprocess.run([CARGO, "build", "--release", "--locked", "--manifest-path", os.path.join(NATIVE, "Cargo.toml")],
                       capture_output=True, timeout=600)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")[-3000:]
    path = NV._dev_path()
    assert os.path.isfile(path)
    return path


def test_rust_unit_tests(exe):
    p = subprocess.run([CARGO, "test", "--release", "--locked", "--manifest-path", os.path.join(NATIVE, "Cargo.toml")],
                       capture_output=True, timeout=600)
    assert p.returncode == 0, (p.stdout + p.stderr).decode("utf-8", "replace")[-3000:]


def test_self_test(exe):
    st = NV.self_test(exe)
    assert st["ok"] is True and "latency_stall" in st["tests"] and st["timer_step_ns"] < 1000


def _wait(path: str, until: float) -> dict:
    data = {}
    while time.time() < until:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            pass
        if data.get("state") in ("done", "cancelled", "error"):
            break
        time.sleep(0.1)
    return data


def test_stall_state_format_matches_python(exe):
    out = os.path.join(tempfile.mkdtemp(), "s.json")
    p = subprocess.Popen([exe, "--hw-test=latency_stall", f"--out={out}", "--seconds=2"])
    p.wait(timeout=30)
    d = _wait(out, time.time() + 5)
    py = LT.StallStats(2).state()
    assert set(py) <= set(d), set(py) - set(d)
    assert d["state"] == "done" and d["kind"] == "latency_stall" and d["engine"] == "rust"
    assert len(d["hist"]) == len(py["hist"]) and len(d["series"]) == 2 and len(d["core_max"]) == d["cores"]
    assert sum(d["hist"]) == d["stalls"] and d["max_us"] >= max(d["series"])
    assert isinstance(d["lost_pct"], float) and 0 <= d["lost_pct"] < 100
    # підсумок рахується тим самим кодом, що й для Python-версії
    assert LT.latency_result({"stall": d, "etw": None}, admin=False)


def test_stop_file_cancels(exe):
    out = os.path.join(tempfile.mkdtemp(), "s.json")
    p = subprocess.Popen([exe, "--hw-test=latency_stall", f"--out={out}", "--seconds=60"])
    try:
        time.sleep(1.2)
        open(out + ".stop", "w").close()
        p.wait(timeout=5)
    finally:
        if p.poll() is None:
            p.kill()
    assert _wait(out, time.time() + 2)["state"] == "cancelled"


def test_unknown_test_is_an_error(exe):
    out = os.path.join(tempfile.mkdtemp(), "s.json")
    rc = subprocess.run([exe, "--hw-test=cpu", f"--out={out}"], timeout=10).returncode
    assert rc == 2 and _wait(out, time.time() + 2)["state"] == "error"


@pytest.mark.skipif(E.IS_WIN, reason="Windows: a build-folder exe is untrusted by design (see below)")
def test_test_proc_uses_rust_and_falls_back(exe):
    import hwtests as HT
    NV.reset()
    tp = HT.TestProc("latency_stall", {"seconds": 1})
    try:
        assert tp.native is True and tp.proc.args[0] == exe
        d = _wait(tp.out, time.time() + 10)
        assert d.get("engine") == "rust" and tp.poll()["state"] == "done"
    finally:
        tp.cleanup()
    # впав — до кінця запуску Python
    tp = HT.TestProc("latency_stall", {"seconds": 1})
    tp.proc.kill()
    tp.proc.wait()
    assert tp.native is True and tp.poll()["state"] == "crash"
    assert NV.available("latency_stall") is False
    assert NV.command("latency_stall", "x", {}) == []
    tp.cleanup()
    NV.reset()


def test_fallbacks(monkeypatch, tmp_path):
    NV.reset()
    monkeypatch.setenv("OPTIMAX_NATIVE", "0")
    assert NV.command("latency_stall", "x", {}) == []
    monkeypatch.setenv("OPTIMAX_NATIVE", "1")
    assert NV.command("cpu", "x", {}) == [], "only tests that exist in Rust"
    # немає exe
    monkeypatch.setattr(NV, "_dev_path", lambda: str(tmp_path / "missing"))
    NV.reset()
    assert NV.available("latency_stall") is False
    # exe є, але самоперевірка не ok
    bad = tmp_path / NV.EXE
    bad.write_text("#!/bin/sh\necho '{\"ok\": false}'\n")
    bad.chmod(0o755)
    monkeypatch.setattr(NV, "_dev_path", lambda: str(bad))
    NV.reset()
    if not E.IS_WIN:
        assert NV.info() == {} and NV.command("latency_stall", "x", {}) == []
    NV.reset()


@pytest.mark.skipif(not E.IS_WIN, reason="Windows trust check")
def test_untrusted_location_is_refused(exe):
    """Exe не з Program Files (тут — папка збірки) OptimaX, що працює як адміністратор, не запускає."""
    NV.reset()
    assert NV.exe_path() == ""
    NV.reset()
