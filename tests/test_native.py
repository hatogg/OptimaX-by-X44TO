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
    assert sum(d["hist"]) == d["stalls"] and d["max_us"] >= max(d["series"]) - 0.11  # обидва округлено окремо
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


# ───────────────────────── 7.4: DPC / ISR (ETW) на Rust ─────────────────────────
def _events(seed: int, n: int = 4000):
    """Синтетичний потік: кілька драйверів, вкладені ISR усередині DPC, сміттєві тривалості, різні ядра, секунди."""
    import random
    rnd = random.Random(seed)
    mods = [(0x1000, "nvlddmkm.sys", 0x1000), (0x3000, "ndis.sys", 0x1000), (0x5000, "storport.sys", 0x1000),
            (0x7000, "ACPI.sys", 0), (0x9000, r"\SystemRoot\System32\drivers\USBXHCI.SYS", 0x800)]
    routines = [0x1010, 0x1500, 0x3020, 0x5100, 0x7777, 0x9010, 0x9900, 0xFFFF0]
    ev, t = [], 50_000_000
    for i in range(n):
        t += rnd.randint(50, 40_000)  # 10 МГц: 5 мкс … 4 мс між подіями
        dur = rnd.choice((rnd.randint(1, 300), rnd.randint(100, 3000), rnd.randint(1, 60)))
        cpu = rnd.randrange(8)
        if i % 97 == 0:
            ev.append((False, t, t + 10, rnd.choice(routines), cpu))      # від'ємна тривалість — «bad»
            continue
        ev.append((False, t, t - dur, rnd.choice(routines), cpu))
        if i % 5 == 0:  # ISR усередині щойно доданого DPC
            ev.insert(len(ev) - 1, (True, t - dur // 3, t - dur // 2, rnd.choice(routines), cpu))
    return mods, ev


def _py_state(mods, ev, own):
    stats = LT.ExecStats(10_000_000)
    dmap = LT.DriverMap()
    for b, name, size in mods:
        dmap.add(b, name, size)
    if own:
        stats.own = own
        stats.gpu_of = lambda r: bool(dmap.lookup(r)) and LT.driver_kind(dmap.lookup(r)) == own
    for isr, ts, initial, routine, cpu in ev:
        stats.add(isr, ts, initial, routine, cpu)
    stats.finish()
    return LT._etw_state(stats, dmap, {"events": len(ev)}, "done", 0.0, 0.0)


def _rs_state(exe, mods, ev, own, tmp):
    src = os.path.join(tmp, "ev.txt")
    with open(src, "w", encoding="utf-8") as f:
        f.write(f"F 10000000 {own or '-'}\n")
        for b, name, size in mods:
            f.write(f"M {b} {size} {name}\n")
        for isr, ts, initial, routine, cpu in ev:
            f.write(f"E {int(isr)} {ts} {initial} {routine} {cpu}\n")
    out = os.path.join(tmp, "rs.json")
    p = subprocess.run([exe, f"--etw-replay={src}", f"--out={out}"], capture_output=True, timeout=60)
    assert p.returncode == 0, p.stderr
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def _close(a, b, path=""):
    if isinstance(a, dict):
        assert set(a) <= set(b), (path, set(a) ^ set(b))
        for k in a:
            _close(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        assert abs(float(a) - float(b)) <= 0.11 + 1e-6 * abs(float(a)), (path, a, b)  # округлення до 0.1
    elif isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool):
        assert abs(a - b) <= 1, (path, a, b)  # round() Python (банківське) проти Rust
    else:
        assert a == b, (path, a, b)


@pytest.mark.parametrize("seed,own", [(1, None), (2, "gpu"), (3, "usb")])
def test_etw_rust_matches_python(exe, seed, own, tmp_path):
    """Обчислення DPC/ISR на Rust дають те саме, що ExecStats на Python: драйвери, гістограми, серії, серії ядер,
    зайнятість ядер без подвійного рахунку і без власних DPC пристрою."""
    mods, ev = _events(seed)
    py = json.loads(json.dumps(_py_state(mods, ev, own)))  # як прочитає програма: кортежі стають списками
    rs = _rs_state(exe, mods, ev, own, str(tmp_path))
    assert rs["engine"] == "rust" and rs["bad"] > 0 and rs["isr_n"] > 0
    py_drv = {d["name"]: d for d in py.pop("drivers")}
    rs_drv = {d["name"]: d for d in rs.pop("drivers")}
    _close(py_drv, rs_drv, "drivers")
    for k in ("cores",):
        py_c, rs_c = py.pop(k), rs.pop(k)
        _close(py_c, rs_c, k)
        if own:
            assert any(c["own_n"] for c in py_c) and any(c["busy"] for c in py_c)
    _close(py, rs)


def test_etw_rust_kinds_match_python():
    src = _rs("etw.rs")
    for kind, pats in LT.DRIVER_KINDS:
        block = re.search(r'\(\s*"%s",\s*&\[(.*?)\]' % kind, src, re.S).group(1)
        assert tuple(re.findall(r'"([^"]+)"', block)) == pats, kind
    for name in ("BURST_GAP_US", "CORE_HORIZON_US", "FINE_STEP"):
        assert float(re.search(r"%s: f64 = ([\d_.]+);" % name, src).group(1).replace("_", "")) == getattr(LT, name)


def test_etw_rust_session_on_windows(exe, tmp_path):
    """Справжня сесія журналу подій ядра в Rust (CI на Windows Server з правами адміністратора): DPC/ISR є, модулі
    ядра й драйвери відомі, вимір ядер для прив'язки переривань, сесія зупиняється після тесту."""
    if not E.IS_WIN:
        pytest.skip("журнал подій ядра — лише Windows")
    if not E.is_admin():
        pytest.skip("потрібні права адміністратора (працює в CI)")
    out = str(tmp_path / "etw.json")
    p = subprocess.run([exe, "--hw-test=latency_etw", f"--out={out}", "--seconds=4", "--purpose=irq", "--own=gpu"],
                       capture_output=True, timeout=120)
    assert p.returncode == 0, p.stderr
    with open(out, encoding="utf-8") as f:
        st = json.load(f)
    assert st["state"] == "done" and st["engine"] == "rust", st
    assert st["events"] > 0 and st["dpc_n"] > 0 and st["modules"] > 20, st
    assert st["drivers"] and any(d["name"] != "?" for d in st["drivers"]), st["drivers"]
    assert 0 < st["dpc_max"] < 1e6 and st["bad"] < max(10, st["dpc_n"] // 100), st
    assert st["cores"] and any(c["busy"] > 0 for c in st["cores"]), st["cores"]
    for c in st["cores"]:
        assert c["busy"] <= c["sum"] + 1 and sum(n for _, n in c["hist"]) == c["n"], c
    assert "events_lost" in st and st["session"] in ("system", "kernel"), st
    assert not LT.stop_leftover(LT.IRQ_SESSION), "сесія «OptimaX IRQ» лишилася"
    # той самий вимір через програму (hwtests → optimax-native) і підсумок «Тесту затримки»
    r = LT.latency_result({"stall": {"state": "done", "engine": "rust", "max_us": 300, "series": [1], "t": 4},
                           "etw": st})
    assert r["drivers"]


def test_etw_rust_driver_ties_keep_python_order(exe, tmp_path):
    """Рівні за найдовшим викликом драйвери — у порядку появи, як у Python (раніше порядок HashMap — випадковий)."""
    mods = [(0x1000 * (i + 1), f"drv{i}.sys", 0x800) for i in range(12)]
    ev = [(False, 50_000_000 + i * 1000, 50_000_000 + i * 1000 - 500, 0x1000 * (i + 1) + 0x10, 0) for i in range(12)]
    py = json.loads(json.dumps(_py_state(mods, ev, None)))
    for _ in range(3):
        rs = _rs_state(exe, mods, ev, None, str(tmp_path))
        assert [d["name"] for d in rs["drivers"]] == [d["name"] for d in py["drivers"]], rs["drivers"]
