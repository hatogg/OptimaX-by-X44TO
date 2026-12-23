"""Повний аудит 7.9.0 (застосунок): тимчасова схема живлення, оновлення, обслуговування, видалення, частота екрана.
Команди Windows не виконуються; усе зі станом іде в окремому процесі з тимчасовою APPDATA."""
import json
import os
import subprocess
import sys

from _util import IS_WIN, ROOT, env_for, has_qt, skip, src_path, tail

PRE = r"""
import json, os, re, sys, tempfile, time
sys.argv = ["x", "--dry-run", "--lang=en"]
import optimax_path, engine as E, features as F
R, logs = {}, []
log = logs.append
BAL, ULT = E.BALANCED, "aaaaaaaa-1111-2222-3333-444444444444"
PLAN, calls = {"act": BAL, "stop_rc": 0}, []
def run(cmd, *a, **k):
    s = cmd if isinstance(cmd, str) else " ".join(cmd)
    calls.append(s)
    if s.startswith("sc stop"):
        return PLAN["stop_rc"], ""
    m = re.search(r"-setactive (\S+)", s)
    if m:
        PLAN["act"] = m.group(1)
    return 0, ""
E.run = run
E.active_scheme = lambda: PLAN["act"]
E.ensure_ultimate = lambda *a, **k: (ULT, False)
E.reg_get = lambda *a: None
def booster(**opt):
    F.CFG["booster"] = dict(F.CFG["booster"], services=False, kill=False, purge=False, timer=False, dnd=False,
                            bg_low=False, **opt)
    F.HW_HINT.update(amd_cpu=False, laptop=False)
    import power as PW
    PW.on_ac = lambda: True
"""


def _run(body: str, **extra) -> dict:
    if IS_WIN:
        skip("підмінені команди й стан — лише поза Windows")
    p = subprocess.run([sys.executable, "-c", PRE + body + "\nprint('RESULT ' + json.dumps(R))"], cwd=ROOT,
                       env=env_for("gaming", **extra), capture_output=True, timeout=90)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    return json.loads(line[7:])


def test_user_power_changes_are_not_recorded_against_the_game_plan():
    """C2-1: зміна посеред режиму гри пишеться у вашу схему; власні зміни режиму гри її не чіпають."""
    r = _run(r"""
E.IS_WIN, E.DRY_RUN = True, False
E.is_admin = lambda: True
E.BEFORE_APPLY[:] = [F._own_plan_first]
E.live_refresh = lambda *a, **k: None
class Live:
    def __init__(self, *a, **k): pass
E.LiveState = Live
E.tweak_state = lambda *a, **k: False
E.list_schemes = lambda: [(BAL, "Balanced"), (ULT, "Ultimate Performance")]
booster(power=True)
F.BOOSTER._start(log)
R["game"] = PLAN["act"]
t = E.Tweak("x_reg", "perf", [], custom=True)
t._title = "x"
E.apply_tweaks([t], log, header=False)
R["other"] = PLAN["act"]
E.apply_tweaks([E.BY_ID["ultimate_power"]], log, header=False, by="booster")
E.undo_ids(["ultimate_power"], log)
PLAN["act"] = ULT
E.apply_tweaks([E.BY_ID["ultimate_power"]], log, header=False)
R["rec"] = [x["c"] for x in E.JOURNAL.get("ultimate_power")["undo"] if "setactive" in x.get("c", "")]
R["state"] = F.CFG["booster_state"]["plan"]
# схема профілю гри — спершу відкотити її запис
E.JOURNAL.put(F.PROFILE_POWER_ID, [{"t": "cmd", "c": "powercfg -setactive " + BAL}])
PLAN["act"] = ULT
E.apply_tweaks([E.BY_ID["core_parking"]], log, header=False)
R["gprof"] = [E.JOURNAL.has(F.PROFILE_POWER_ID), PLAN["act"]]
""")
    assert r["other"] == r["game"], "зміна не про живлення не перемикає схему посеред гри"
    assert r["rec"] == ["powercfg -setactive 381b4222-f694-41f0-9685-ff5bb260df2e"] and r["state"] is None, r
    assert r["gprof"] == [False, "381b4222-f694-41f0-9685-ff5bb260df2e"], r


def test_game_mode_services_plan_purge_and_onedrive():
    """C2-10, C2-11, SEC-6, C2-6."""
    r = _run(r"""
import hardware as H
booster(power=True)
F.BOOSTER.start(log)
PLAN["act"] = ULT  # обрали посеред гри
F.BOOSTER.stop(log)
R["kept"] = PLAN["act"] == ULT
PLAN["act"] = BAL
F.BOOSTER.start(log)
F.BOOSTER.stop(log)
R["back"] = PLAN["act"] == BAL
F.service_running = lambda s: s in ("WSearch", "SysMain")
purged = []
E.purge_standby = lambda: purged.append(1)
H.memory_lists = lambda: {"free_mb": 100}
booster(power=False)
F.CFG["booster"] = dict(F.CFG["booster"], services=True, purge=True)
PLAN["stop_rc"] = 1051  # є залежні служби — Windows відмовляє
F.BOOSTER.start(log, auto=True)
F.BOOSTER.finish_deferred(log)
R["auto_purged"] = len(purged)
R["refused"] = F.CFG["booster_state"]["services"]
R["net"] = [c for c in calls if c.startswith("net stop") or "/y" in c]
F.BOOSTER.stop(log)
F.BOOSTER.start(log)
R["manual_purged"] = len(purged)
F.BOOSTER.stop(log)
pf = tempfile.mkdtemp()
os.makedirs(os.path.join(pf, "Microsoft OneDrive"))
exe = os.path.join(pf, "Microsoft OneDrive", "OneDrive.exe")
open(exe, "w").close()
F.ONEDRIVE_EXE = os.path.join(pf, "none.exe")
E.SF.program_files_dirs = lambda: [pf]
E.DRY_RUN = False
started = []
E.start_as_user = lambda p, *a: started.append(p) or True
F.CFG["booster_state"] = {"ts": 1, "onedrive": True}
F.BOOSTER.stop(log)
R["od"] = started == [exe]
os.remove(exe)
F.CFG["booster_state"] = {"ts": 1, "onedrive": True}
R["od_missing"] = F.BOOSTER.stop(log).get("partial", 0)
""")
    assert r["kept"] and r["back"], r
    assert r["auto_purged"] == 0 and r["manual_purged"] == 1, r
    assert r["refused"] == [] and r["net"] == [], r
    assert r["od"] and r["od_missing"], r


def test_maintenance_leaves_window_settings_and_skips_games():
    """C2-4, C2-5."""
    if not has_qt():
        skip("немає PyQt6")
    r = _run(r"""
import optimizer as O, guard as G
G.run_check = lambda log: (F.CFG.__setitem__("guard_state", {"ts": 9, "reverted": []}), {"reverted": []})[1]
F.CFG["booster_state"] = {"ts": 1}
F.CFG.save()
ran = []
real = G.run_maintenance
G.run_maintenance = lambda log: ran.append(1) or real(log)
O.maintenance_main()
R["game"] = len(ran)
F.CFG["booster_state"] = None
window = F.Config()
maint = F.CFG
window["theme"] = "light"
O.maintenance_main()
R["disk"] = F.Config()["theme"], F.Config()["maint_last"]
F.CFG = window
R["got"] = G.load_maintenance()
R["last"] = bool(window["maint_last"]) and window["theme"]
R["ran"] = len(ran)
""")
    assert r["game"] == 0 and r["ran"] == 1, r
    assert r["disk"] == ["light", None] and r["got"] and r["last"] == "light", r


def test_uninstall_recovers_profile_state_and_refresh_rate():
    """C2-7, C2-8."""
    r = _run(r"""
import lifecycle as L, gamescene as GS, vibrance as VB, power as PW, gameprof as GP
VB._DEMO = {0: {"cur": 63, "min": -63, "max": 63, "default": 0}}
GS.write_state({"vivid": [[0, 13, 63]], "ts": 1})
PW._demo.update(ac=False, hz=144)
F.CFG["refresh_power"] = {"enabled": True, "battery_hz": 60}
PW.RefreshByPower().tick(F.CFG["refresh_power"], log)
R["battery"] = PW.current_rate()
L.uninstall_cleanup(True, log)
R["after"] = [PW.current_rate(), VB._DEMO[0]["cur"], GP.needs_recovery()]
# вимкнули опцію (сторінка спершу ставить максимум) — повертається ваша частота
PW._demo.update(ac=False, hz=120)
r = PW.RefreshByPower()
r.tick({"enabled": True}, log)
PW.set_rate(144)
r.tick({"enabled": False}, log)
R["off"] = [PW.current_rate(), F.CFG["refresh_user_hz"]]
# частоту між тим обрали самі — вихід її не чіпає
PW._demo.update(hz=120)
F.CFG["refresh_user_hz"] = 144
PW.restore_user_rate(log)
R["own"] = [PW.current_rate(), F.CFG["refresh_user_hz"]]
""")
    assert r["battery"] == 60 and r["after"] == [144, 13, False], r
    assert r["off"] == [120, None], r
    assert r["own"] == [120, None], r


def test_transfer_keeps_cores_profile_and_hotkeys():
    """C2-12."""
    r = _run(r"""
import transfer as TR
d = tempfile.mkdtemp()
p = os.path.join(d, "game.exe")
open(p, "w").close()
res = TR.apply_settings({"hotkeys": False, "games": [{"path": p, "cores": True, "profile": "latency"}]})
g = F.CFG["games"][0]
R["ok"] = [g["cores"], g.get("profile"), F.CFG["hotkeys"], "hotkeys" in res["keys"]]
TR.apply_settings({"games": [{"path": p, "cores": "yes", "profile": ["x"], "boost": 0}]})
R["bad"] = [F.CFG["games"][0]["cores"], F.CFG["games"][0]["profile"], F.CFG["games"][0]["boost"]]
""")
    assert r["ok"] == [True, "latency", False, True] and r["bad"] == [True, "latency", True], r


def test_old_installers_are_removed_before_download(tmp_path):
    """C2-13."""
    import updater as U
    for n in ("OptimaX-Setup-7.7.0.exe", "OptimaX-Setup-7.8.0.exe.part", "layer.zip"):
        (tmp_path / n).write_text("x")
    U._drop_old_setups(str(tmp_path))
    assert os.listdir(tmp_path) == ["layer.zip"]
    with open(src_path("updater.py"), encoding="utf-8") as f:
        assert "_drop_old_setups(ddir)\n" in f.read()


def test_update_stops_game_mode_before_setup_and_quits_without_questions():
    """C2-3, UI-3."""
    if not has_qt():
        skip("немає PyQt6")
    r = _run(r"""
import optimizer as O, ui_kit as UK
from PyQt6.QtCore import QTimer
app = O.QApplication([])
O.apply_theme(app)
w = O.Main()
asks = []
UK.Ask.ask = staticmethod(lambda *a, **k: (asks.append(a[1]), False)[1])
F.BOOSTER.start(log)
w.update_info = {"version": "9.9", "url": "u", "kind": "setup"}
O.Ask.ask = staticmethod(lambda *a, **k: True)
real_dialog = O.RunDialog
def dialog(parent, title, job):
    if not asks and "dl" not in R:
        R["dl"] = 1
        d = real_dialog(parent, title, lambda l, p: {"path": "OptimaX-Setup-9.9.exe"})
        QTimer.singleShot(300, d.accept)
        return d
    return real_dialog(parent, title, job)
O.RunDialog = dialog
seen = {}
def launch(path, kind):
    seen.update(boost=F.BOOSTER.active, timers=w.bg_timer.isActive())
    return True
O.U.launch = launch
quits = []
w.quit_app = lambda: quits.append(w._updating)
QTimer.singleShot(20000, lambda: os._exit(3))
w.install_update()
R.update(seen=seen, quits=quits, asks=len(asks))
# UI-3: «Вихід», поки вікно виконання працює, — спершу питає
w._updating = w.quitting = False
O.RunDialog = real_dialog
d = real_dialog(w, "t", lambda l, p: time.sleep(1.5))
asks.clear()
UK.Ask.ask = O.Ask.ask = staticmethod(lambda *a, **k: (asks.append(1), False)[1])
w.quitting = True
w.close()
R["busy_asked"] = len(asks)
d.worker.wait()
os._exit(print('RESULT ' + json.dumps(R), flush=True) or 0)
""")
    assert r["seen"] == {"boost": False, "timers": False} and r["quits"] == [True] and r["asks"] == 0, r
    assert r["busy_asked"] == 1, r
    with open(os.path.join(ROOT, "packaging", "OptimaX.iss"), encoding="utf-8-sig") as f:
        assert "for I := 1 to 480 do" in f.read()


def test_library_tick_and_startup_wiring():
    """G1, G2, G3, G9, UI-6, закриття."""
    with open(os.path.join(ROOT, "optimizer.py"), encoding="utf-8") as f:
        s = f.read()
    tick = s.split("def gameprof_tick", 1)[1].split("def open_fps_test", 1)[0]
    assert 'pages.built("library")' in tick and 'pages.get("library")' not in tick
    assert "FT.capture(real, LB.FPS_SECONDS, log, None, pause_overlay=False)" in s
    assert "not GS.weak_cpu()" in s.split("def _pm_sessions", 1)[1].split("def _pm_tick", 1)[0]
    fix = s.split("def do_fix", 1)[1].split("def open_wizard", 1)[0]
    assert "singleShot" not in fix and fix.count("on_done=self._fixed") == 2
    close = s.split("def closeEvent(self, e):", 1)[1].split("def apply_theme", 1)[0]
    assert close.index("GT.on_quit()") < close.index("GT.SESSION.close()")
    assert "PW.restore_user_rate(" in close


def test_game_plan_returns_after_user_changes_but_not_during_smart_measurements():
    """Незалежна перевірка 1, 4: профіль і режим гри повертають свою схему після ваших змін; під час замірів — ні."""
    r = _run(r"""
import gameprof as GP
E.IS_WIN, E.DRY_RUN = True, False
E.is_admin = lambda: True
E.BEFORE_APPLY[:] = [F._own_plan_first]
E.live_refresh = lambda *a, **k: None
class Live:
    def __init__(self, *a, **k): pass
E.LiveState = Live
E.tweak_state = lambda *a, **k: False
E.pw_get = lambda *a, **k: 1
E.ensure_ultimate = lambda *a, **k: (ULT, False)
F.boost_power_skip = lambda: ""
sync = lambda m: m._sync_power(log, {"ok": 0, "fail": 0})
def manager():
    m = GP.Manager()
    m.ready, m.active = True, {"g": {"power": "ultimate"}}
    return m
m = manager()
sync(m)
R["profile"] = [PLAN["act"] == ULT]
E.apply_tweaks([E.BY_ID["core_parking"]], log, header=False)
R["profile"].append(PLAN["act"] == ULT)
sync(m)
R["profile"].append(PLAN["act"] == ULT)
E.undo_ids([F.PROFILE_POWER_ID], log)
# режим гри взяв схему першим, профіль чекає
booster(power=True)
F.BOOSTER._start(log)
m = manager()
sync(m)
R["wait"] = m.power_wait
F.OWN_PLAN = True
F.BOOSTER.release_plan(log)
sync(m)
F.BOOSTER.plan_again(log)
R["measuring"] = [PLAN["act"] == ULT, F.BOOSTER.plan_again_due()]
F.OWN_PLAN = False
F.BOOSTER.plan_again(log)
R["after"] = [PLAN["act"] == ULT, F.BOOSTER.plan_again_due()]
F.BOOSTER.stop(log)
R["end"] = PLAN["act"] == BAL
""")
    assert r["profile"] == [True, False, True] and r["wait"] is True, r
    assert r["measuring"] == [False, False] and r["after"] == [True, False] and r["end"] is True, r


def test_wallpaper_engine_does_not_block_scheduled_maintenance():
    r = _run(r"""
import guard as G, overlay as OV
F.CFG["booster_state"] = None
OV.known_games = lambda: {"wallpaper64.exe", "cs2.exe"}
for exe in ("wallpaper64.exe", "cs2.exe"):
    E.processes = lambda exe=exe: [(9, exe)]
    R[exe] = G.game_running()
""")
    assert r == {"wallpaper64.exe": False, "cs2.exe": True}
