"""7.9: DirectX 9–11 — повний пакет Microsoft замість веб-інсталятора winget. На CI ставимо його насправді."""
import json
import os
import subprocess
import sys
import tempfile

import pytest

from _util import IS_WIN, ROOT, skip, tail

import optimax_path  # noqa: F401
import apps as A
import dxruntime as DX
import engine as E


def _fake(monkeypatch, tmp_path, signed=True, installs=True, size=DX.MIN_SIZE + 1):
    """Фальшива Windows: DXSETUP кладе файли (або ні)."""
    calls, state = [], {"left": ["C:\\Windows\\System32\\d3dx9_43.dll"]}
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "admin_dir", lambda sub, **k: str(tmp_path))
    monkeypatch.setattr(DX.SF, "windows_dir", lambda: str(tmp_path / "win"))
    monkeypatch.setattr(DX, "missing", lambda: state["left"])
    monkeypatch.setattr(DX, "microsoft_signed", lambda p: signed)

    def download(dest, log, progress):
        open(dest, "wb").close()

    def run(cmd, *a, **k):
        calls.append(cmd)
        if cmd[-1].startswith("/T:"):
            open(os.path.join(cmd[-1][3:], "DXSETUP.exe"), "wb").close()
        elif installs:
            state["left"] = []
        return 0, ""
    monkeypatch.setattr(DX, "_download", download)
    monkeypatch.setattr(E, "run", run)
    return calls


def test_installs_without_winget_and_cleans_up(monkeypatch, tmp_path):
    calls = _fake(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "winget_path", lambda: None)
    assert A.install([(DX.PKG, "DirectX")], lambda *_: None) == {"ok": 1, "fail": 0}
    assert [os.path.basename(c[0]) for c in calls] == ["directx_Jun2010_redist.exe", "DXSETUP.exe"]
    assert os.listdir(tmp_path) == []


def test_unsigned_package_never_runs(monkeypatch, tmp_path):
    calls = _fake(monkeypatch, tmp_path, signed=False)
    r = A.install([(DX.PKG, "DirectX")], lambda *_: None)
    assert r["fail"] == 1 and "Microsoft" in r["why"] and calls == [] and os.listdir(tmp_path) == []


def test_exit_code_zero_without_files_is_a_failure(monkeypatch, tmp_path):
    _fake(monkeypatch, tmp_path, installs=False)
    r = A.install([(DX.PKG, "DirectX")], lambda *_: None)
    assert r["ok"] == 0 and r["fail"] == 1 and "d3dx9_43.dll" in r["why"]


CODE = r"""
import json, sys
sys.argv = ["x"]
import optimax_path
import apps as A, dxruntime as DX, engine as E, verify as V
R = {"admin": E.is_admin(), "before": DX.missing(), "log": []}
own = DX.microsoft_signed
def signed(p):
    R["sha"], R["signer"] = V.sha256(p), V.signer(p)
    return own(p)
DX.microsoft_signed = signed
R["res"] = A.install([(DX.PKG, "DirectX")], lambda *a: R["log"].append(" ".join(map(str, a))))
R["after"] = DX.missing()
print("RESULT " + json.dumps(R, default=str))
"""


def test_real_install_on_windows_ci():
    if not IS_WIN or not os.environ.get("GITHUB_ACTIONS"):
        skip("installs DirectX for real — only on a Windows CI runner")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="oxdx_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("OPTIMAX_DEMO", None)
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=900)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if not r["before"]:
        pytest.skip("DirectX June 2010 is already on this runner")
    assert r["res"]["ok"] == 1 and r["after"] == [], r
