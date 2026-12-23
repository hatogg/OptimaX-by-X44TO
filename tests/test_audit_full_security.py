"""Повний аудит 7.9.0 (23.12), безпека: середовище процесу з правами адміністратора, сертифікати для оновлень, задачі
планувальника й браузери. Частина тестів працює лише на справжній Windows (CI)."""
import json
import os
import subprocess
import sys

import pytest

from _util import IS_WIN, ROOT, env_for, tail
import engine as E
import secfs as SF


def test_user_variables_do_not_reach_the_elevated_process():
    env = {"OPENSSL_CONF": "x", "QT_QPA_PLATFORM_PLUGIN_PATH": "x", "COR_PROFILER_PATH": "x", "APPDATA": "a",
           "Path": "p", "HTTPS_PROXY": "h", "OS": "Evil", "NUMBER_OF_PROCESSORS": "8",
           "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"}
    user = {k: "" for k in env if k != "NUMBER_OF_PROCESSORS"}
    gone = SF.scrub_user_env(env, user, {"os": "Windows_NT"})
    assert sorted(gone) == ["COR_PROFILER_PATH", "OPENSSL_CONF", "OS", "QT_QPA_PLATFORM_PLUGIN_PATH"]
    assert env == {"APPDATA": "a", "Path": "p", "HTTPS_PROXY": "h", "OS": "Windows_NT", "NUMBER_OF_PROCESSORS": "8",
                   "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"}


def test_registered_but_missing_browser_does_not_let_edge_go(monkeypatch, tmp_path):
    exe = tmp_path / "chrome.exe"
    exe.write_text("")
    cmds = {"Google Chrome": f'"{exe}"', "Firefox-1": r'"C:\Gone\firefox.exe"', "VMWAREHOSTOPEN.EXE": f'"{tmp_path}"',
            "Microsoft Edge": r'"C:\Edge\msedge.exe"'}
    monkeypatch.setattr(E, "reg_subkeys", lambda root: list(cmds) if root.startswith("HKLM") else [])
    monkeypatch.setattr(E, "reg_get", lambda path, _n: (1, cmds[path.split("\\")[4]]))
    assert E.other_browsers() == ["Google Chrome"]
    exe.unlink()
    assert E.other_browsers() == []


WIN = r"""
import json, os, winreg
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
    winreg.SetValueEx(k, "OPENSSL_CONF", 0, winreg.REG_SZ, "C:\\nope.cnf")
os.environ["OPENSSL_CONF"] = "C:\\nope.cnf"
R = {}
try:
    import secfs as SF
    SF.pin_environment()
    R["env"] = os.environ.get("OPENSSL_CONF")
finally:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        winreg.DeleteValue(k, "OPENSSL_CONF")
import urllib.request
ctx = SF.tls_context()
R["certs"] = len(ctx.get_ca_certs())
with urllib.request.urlopen("https://github.com/hatogg/OptimaX-by-X44TO", timeout=30, context=ctx) as r:
    R["http"] = r.status
import engine as E
if E.is_admin():
    name = "OptimaX Test Task"
    E.run(["schtasks", "/Create", "/TN", name, "/TR", "cmd.exe /c exit", "/SC", "ONCE", "/ST", "00:00", "/RL", "HIGHEST",
           "/IT", "/F"], 20)
    R["task_ok"] = E.task_anywhere(name)
    _rc, xml = E.run(["schtasks", "/Query", "/TN", name, "/XML"], 20, ro=True)
    R["xml"] = [x in xml for x in ("<DisallowStartIfOnBatteries>false", "<StopIfGoingOnBatteries>false",
                                   "<ExecutionTimeLimit>PT0S", "<Priority>5")]
    E.run(["schtasks", "/Delete", "/TN", name, "/F"], 20)
print("RESULT " + json.dumps(R))
"""


@pytest.mark.skipif(not IS_WIN, reason="справжня Windows")
def test_environment_certificates_and_tasks_on_real_windows():
    p = subprocess.run([sys.executable, "-c", WIN], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    assert r["env"] is None, "HKCU\\Environment не доходить до процесу"
    assert r["certs"] > 5 and r["http"] == 200, r
    if "task_ok" in r:
        assert r["task_ok"] and all(r["xml"]), r
