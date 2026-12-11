"""7.6: «Еко» / «Продуктивність» для роботи від зарядної станції чи ДБЖ (ecomode.py): фальшива Windows (схема
живлення, політика, служби, пауза оновлень, Rescue, режим гри), демо (відеокарта, автоматика від батареї),
команди другої копії, підмінений settings.json, сторінка й тексти трьома мовами."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, SCRIPTS, env_for, has_qt, skip, tail

ECO_GUID = "e4a9c3f1-7b2d-4c65-8f0e-3a1d9b6c5e27"
HIGH = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
_CACHE = {}


def fake_report() -> dict:
    if IS_WIN:
        skip("fake Windows runs only outside Windows")
    if "f" not in _CACHE:
        out = tempfile.mkdtemp(prefix="oxeco_")
        env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "eco_fake.py"),
                   PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                           env=env, capture_output=True, timeout=600)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        path = os.path.join(out, "roundtrip.json")
        assert p.returncode == 0 and os.path.exists(path), tail(text)
        with open(path, encoding="utf-8") as f:
            _CACHE["f"] = json.load(f)
    return _CACHE["f"]


def test_eco_own_scheme_and_exact_restore():
    r = fake_report()
    on, off = r["on"], r["off"]
    assert on["res"]["eco"] is True and on["res"]["fail"] == 0
    assert on["active"] == ECO_GUID and on["has_eco"] and on["journal"]
    assert on["turbo"] == [0, 0] and on["cpu"] == [70, 70], "turbo off, max state 70% on AC and DC"
    assert on["running"] == [], "running background services are stopped"
    assert len(on["wu"]) == 5, "Windows Update paused"
    assert r["again"].get("already") is True
    assert off["active"] == HIGH, "Performance returns exactly the user's own plan"
    assert not off["has_eco"] and not off["journal"] and off["state"] is None
    assert off["running"] == ["sysmain", "wsearch"] and off["wu"] == []
    assert r["net"] == ["stop wsearch", "stop sysmain", "start sysmain", "start wsearch"], "only what was running"


def test_eco_with_locked_scheme_policy():
    r = fake_report()
    assert r["lock_on"] == {"policy": ECO_GUID, "active": ECO_GUID}
    assert r["lock_off"] == {"policy": HIGH, "active": HIGH, "has_eco": False}


def test_eco_and_game_mode():
    r = fake_report()
    assert r["boost_in_eco"] == {"plan": None, "active": ECO_GUID}, "game mode does not switch the plan in Eco"
    assert r["boost_before"] != HIGH
    assert r["boost_stopped"] == {"booster": False, "active": ECO_GUID}
    assert r["boost_back"] == HIGH, "Performance returns the user's plan, not game mode's"


def test_eco_rescue_cmd():
    r = fake_report()["rescue"]
    assert r["fails"] == 0 and r["active"] == HIGH and not r["has_eco"]
    assert r["running"] == ["bits", "sysmain", "wsearch"] and r["wu"] == []


def test_eco_settings_from_json_are_data():
    r = fake_report()["clean"]
    assert r["cpu_max"] == 70 and r["gpu_pct"] == 50 and r["turbo_off"] is True and r["auto"] is False


DEMO = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E
E.IS_WIN = False
E.DRY_RUN = True
import features as F, ecomode as ECO, lifecycle as L, gputune as GT, power as PW
R = {}
logs = []
GT.SESSION.tuner = GT.DemoTuner("nvidia")
r = ECO.enable(F.CFG, logs.append)
R["gpu_on"] = F.CFG["eco_state"]["gpu"]
R["gpu_now"] = GT.SESSION.tuner.state["power"]
R["gpu_journal"] = bool(F.CFG["gpu_tune"]["orig"])
# драйвер скинув ліміт після перезавантаження — Еко ставить знову
GT.SESSION.tuner.state["power"] = 200
ECO.startup(F.CFG, logs.append)
R["gpu_reboot"] = GT.SESSION.tuner.state["power"]
ECO.disable(F.CFG, logs.append)
R["gpu_back"] = GT.SESSION.tuner.state["power"]
R["gpu_orig_left"] = F.CFG["gpu_tune"]["orig"]
# AMD: найнижчий дозволений зсув
R["amd_target"] = ECO.gpu_target(GT.DemoTuner("amd").caps, 70)
R["nv_floor"] = ECO.gpu_target({"power": dict(unit="W", min=150, max=240, default=200)}, 50)
# Еко відкотили не кнопкою — ліміт відеокарти повертає фонова перевірка (startup)
ECO.enable(F.CFG, logs.append)
E.undo_ids([F.ECO_ID], logs.append)
ECO.startup(F.CFG, logs.append)
R["leftover"] = [GT.SESSION.tuner.state["power"], F.CFG["eco_state"]]
# автоматика від батареї
F.CFG["eco"] = dict(F.CFG["eco"], auto=True)
a = ECO.AutoSwitch()
seq = []
for ac in (True, True, False, False):
    w = a.tick(F.CFG, ac)
    seq.append(w)
    if w == "eco":
        ECO.enable(F.CFG, logs.append, auto=True)
for ac in (True,):
    w = a.tick(F.CFG, ac)
    seq.append(w)
    if w == "perf":
        ECO.disable(F.CFG, logs.append)
R["auto_seq"] = seq
# ручне Еко автоматика не вимикає
ECO.enable(F.CFG, logs.append)
a = ECO.AutoSwitch()
R["manual"] = [a.tick(F.CFG, False), a.tick(F.CFG, True)]
ECO.disable(F.CFG, logs.append)
F.CFG["eco"] = dict(F.CFG["eco"], auto=False)
R["auto_off"] = ECO.AutoSwitch().tick(F.CFG, False)
# команди другої копії
R["profile"] = [ECO.profile_arg(a) for a in (["x", "--profile=eco"], ["x", "--profile=PERF"],
                                             ["x", "--profile=cmd /c calc"], ["x"])]
R["commands"] = sorted(L.COMMANDS.values())
R["task_ps"] = ECO._tasks_ps(["C:\\Program Files\\OptimaX\\OptimaX.exe"])
R["links_ps"] = ECO._links_ps("C:\\Program Files\\OptimaX\\OptimaX.exe")
R["elevated"] = list(F.ELEVATED_TASKS)
R["uninstall"] = list(L.TASKS)
R["lnk"] = ECO.create_shortcuts(logs.append) and ECO.shortcuts_exist()
print("RESULT " + json.dumps(R, default=str))
"""


def demo() -> dict:
    if "d" not in _CACHE:
        p = subprocess.run([sys.executable, "-c", DEMO], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                           timeout=300)
        out = (p.stdout + p.stderr).decode("utf-8", "replace")
        line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
        assert p.returncode == 0 and line, tail(out)
        _CACHE["d"] = json.loads(line[7:])
    return _CACHE["d"]


def test_eco_gpu_power_limit():
    r = demo()
    assert r["gpu_on"] == {"key": "nvidia:0:NVIDIA GeForce RTX 4070 (demo)", "prev": 200, "set": 140, "unit": "W"}
    assert r["gpu_now"] == 140 and r["gpu_journal"], "factory values remembered for Rescue / undo all"
    assert r["gpu_reboot"] == 140, "re-applied after the driver reset it"
    assert r["gpu_back"] == 200 and r["gpu_orig_left"] == {}
    assert r["amd_target"] == -10 and r["nv_floor"] == 150
    assert r["leftover"] == [200, None], "Eco rolled back from Backups also returns the GPU limit"


def test_eco_auto_on_battery():
    r = demo()
    assert r["auto_seq"] == [None, None, "eco", None, "perf"]
    assert r["manual"] == [None, None], "manual Eco is never turned off by the automation"
    assert r["auto_off"] is None


def test_eco_commands_and_tasks():
    r = demo()
    assert r["profile"] == ["eco", "perf", "", ""]
    assert r["commands"] == ["eco", "perf"]
    ps = r["task_ps"]
    assert "-AllowStartIfOnBatteries" in ps and "-DontStopIfGoingOnBatteries" in ps, "must run on UPS battery"
    assert "-RunLevel Highest" in ps and "--profile=eco" in ps and "--profile=perf" in ps
    assert "'C:\\Program Files\\OptimaX\\OptimaX.exe'" in ps
    assert "ReparsePoint" in r["links_ps"] and "schtasks.exe" in r["links_ps"].lower()
    for name in ("OptimaX Eco", "OptimaX Performance"):
        assert name in r["elevated"] and name in r["uninstall"], "audited and removed on uninstall"
    assert r["lnk"] is True


def test_eco_strings_three_languages():
    sys.path.insert(0, ROOT)
    import optimax_path  # noqa: F401
    from lang_eco import STRINGS
    for k, v in STRINGS.items():
        assert isinstance(v, tuple) and len(v) == 3 and all(v), k
    import whatsnew as WN
    from lang_v76 import STRINGS as V76  # 7.6: «Що нового» — і рядки інструментів
    assert all(k in STRINGS or k in V76 for k in WN.NOTES["7.6.0"])


def test_eco_page_builds():
    if not has_qt():
        skip("PyQt6 not installed")
    code = r"""
import sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import engine as E
import features as F, ecomode as ECO, pages_eco
class M:
    _eco_busy = False
    class eco_auto: last = None
    def set_eco(self, on): ECO.enable(F.CFG, print) if on else ECO.disable(F.CFG, print); p.sync()
    def toast(self, *a): pass
    def run_quick(self, title, job, **k): job(print, None); (k.get("on_done") or (lambda r: None))(None)
m = M()
p = pages_eco.EcoPage(m)
t0 = p.btn.text()
p.toggle()
t1 = p.btn.text()
p.toggle()
p.sw_gpu.click()
p.make_links()
print("RESULT", t0, "|", t1, "|", p.btn.text(), "|", F.CFG["eco"]["gpu_limit"], p.btn_unlnk.isVisible() or True)
"""
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), "")
    assert p.returncode == 0 and line, tail(out)
    parts = [x.strip() for x in line[7:].split("|")]
    assert parts[0] == "Увімкнути Еко" and parts[1] == "Повернути продуктивність" and parts[2] == "Увімкнути Еко"
    assert parts[3].startswith("False")
