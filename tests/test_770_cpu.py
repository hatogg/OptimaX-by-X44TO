"""7.7: нові процесори — розпізнавання платформи, перевірки мікрокоду / Windows / драйвера 3D V-Cache, фонові
програми на E-ядрах у режимі гри (EcoQoS) і чесне повернення з підкинутого стану."""
import os
import subprocess
import sys
import tempfile
import json

from _util import IS_WIN, ROOT, skip, tail

import hardware as H


def test_platform_detection():
    cases = {
        "13th Gen Intel(R) Core(TM) i9-13900K": "raptor",
        "14th Gen Intel(R) Core(TM) i7-14700KF": "raptor",
        "13th Gen Intel(R) Core(TM) i5-13400F": "raptor",
        "13th Gen Intel(R) Core(TM) i7-13700H": "",  # ноутбучний — Vmin Shift його не стосується
        "Intel(R) Core(TM) i9-14900HX": "",
        "Intel(R) Core(TM) Ultra 9 285K": "arrow",
        "Intel(R) Core(TM) Ultra 7 255H": "",
        "Intel(R) Core(TM) Ultra 7 258V": "",
        "AMD Ryzen 7 9800X3D 8-Core Processor": "zen",
        "AMD Ryzen 5 5600X 6-Core Processor": "zen",
        "AMD Ryzen 5 3600 6-Core Processor": "",  # Zen 2 — оптимізація Windows не для нього
        "AMD Ryzen AI 9 HX 370 w/ Radeon 890M": "zen",
        "Intel(R) Core(TM) i5-3570K CPU @ 3.40GHz": "",
    }
    got = {cpu: H.cpu_platform(cpu) for cpu in cases}
    assert got == cases, {k: v for k, v in got.items() if v != cases[k]}
    assert H.cpu_platform("14th Gen Intel(R) Core(TM) i7-14700K", laptop=True) == ""


def run_checks(monkeypatch, hw, rev=None, ubr=0, has_vcache=True):
    import engine as E
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(H, "cpu_microcode", lambda: rev)
    monkeypatch.setattr(H, "win_ubr", lambda: ubr)
    monkeypatch.setattr(E, "reg_get", lambda p, n: (4, 3) if has_vcache and p.endswith("amd3dvcacheSvc") else None)
    out = []
    H._cpu_checks(hw, lambda cid, level, fix=None, **kw: out.append((cid, level, fix and fix[0], kw)))
    return out


def test_raptor_microcode(monkeypatch):
    hw = {"cpu": "14th Gen Intel(R) Core(TM) i9-14900K", "build": 26100}
    assert run_checks(monkeypatch, hw, rev=0x129) == [("ucode_raptor", "warn", "hint", {"rev": "0x129",
                                                                                         "need": "0x12B"})]
    assert run_checks(monkeypatch, hw, rev=0x12F)[0][:2] == ("ucode_raptor", "ok")
    assert run_checks(monkeypatch, hw, rev=None) == [], "microcode not readable — say nothing"
    alder_die = {"cpu": "13th Gen Intel(R) Core(TM) i5-13400F", "build": 26100}
    assert run_checks(monkeypatch, alder_die, rev=0x37) == [], "Alder Lake die — another microcode branch"


def test_arrow_and_zen_windows(monkeypatch):
    arrow = {"cpu": "Intel(R) Core(TM) Ultra 7 265K", "build": 22631}
    ids = [(c, lv) for c, lv, *_ in run_checks(monkeypatch, arrow, rev=0x114)]
    assert ids == [("ucode_arrow", "ok"), ("arrow_win", "warn")], ids
    zen = {"cpu": "AMD Ryzen 7 9700X 8-Core Processor", "build": 22631}
    assert [c[:2] for c in run_checks(monkeypatch, zen, ubr=4037)] == [("zen_bp", "warn")]
    assert run_checks(monkeypatch, zen, ubr=4112) == []
    assert run_checks(monkeypatch, dict(zen, build=26100), ubr=100) == []
    assert [c[:2] for c in run_checks(monkeypatch, dict(zen, build=19045))] == [("zen_bp", "info")]


def test_dual_x3d_driver(monkeypatch):
    hw = {"cpu": "AMD Ryzen 9 9950X3D 16-Core Processor", "build": 26100, "x3d_dual": True}
    assert [c[:2] for c in run_checks(monkeypatch, hw, has_vcache=False)] == [("x3d_driver", "warn")]
    assert [c[:2] for c in run_checks(monkeypatch, hw, has_vcache=True)] == [("x3d_driver", "ok")]


CODE = r"""
import json, sys
sys.argv = ["x"]
import optimax_path
import engine as E, features as F, monitor as M
E.IS_WIN = True
calls = []
M.set_eco = lambda pid, on: calls.append([pid, on]) or True
M._get_priority = lambda pid: 0x20
M._set_priority = lambda pid, cls: True
E.processes = lambda: [(10, "chrome.exe"), (11, "Discord.exe"), (12, "msedge.exe"), (13, "svchost.exe")]
import winkey as WK
WK.BLOCKER.stop = lambda: None
F.CFG["booster_state"] = {"eco": [[10, "chrome.exe"], [11, "Discord.exe"], [13, "svchost.exe"], [12, "chrome.exe"],
                                  ["12", "msedge.exe"], [True, "msedge.exe"], "junk", [12, "msedge.exe", 3]]}
F.BOOSTER.stop(lambda *a: None)
print("RESULT " + json.dumps(calls))
"""


def test_eco_restore_only_own_live_processes():
    if IS_WIN:
        skip("fake process list runs only outside Windows")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="ox77e_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    # Discord і svchost не з BG_LOW, pid 12 — інша програма, рядок замість числа, True, сміття — не чіпаємо
    assert json.loads(line[7:]) == [[10, False]]
