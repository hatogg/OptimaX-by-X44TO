"""7.9: незалежний аудит (грудень 2026) — тести на кожну підтверджену помилку."""
import json
import os
import subprocess
import sys
import tempfile
import time

from _util import SCRIPTS, env_for, tail
from test_audit_790_design import run

import abtest as AB
import acready as AR
import engine as E
import features as F
import gputune as GT
import monitor as M


def test_small_loss_does_not_blame_a_harmless_change():
    """−2,6 % від зміни, що діє після перезавантаження: жодна з решти не винна, тож нічого не прибираємо."""
    live, boot = [f"t{i}" for i in range(11)], ["b0"]
    s, on = AB.Session(live, boot, []), set()
    for _ in range(300):
        a = s.next()
        if a["do"] == "done":
            break
        if a["do"] == "measure":
            k = 0.974 if "b0" in on else 1.0
            s.feed({"avg": 200 * k, "low1": 140 * k})
        elif a["do"] == "apply":
            on |= set(a["ids"])
            s.ok(applied=list(a["ids"]))
        elif a["do"] == "undo":
            on -= set(a["ids"])
            s.ok()
        else:
            s.ok()
    assert a["do"] == "done" and s.overall == "worse"
    assert s.removed == [], s.removed


def test_power_changes_survive_reapplying_ultimate():
    """Перевірка застосованих: «Ultimate» видаляє й створює схему, а параметри живлення решти змін діють і далі."""
    code = r'''
import json, sys
sys.path.insert(0, %r)
import engine as E, hardware as H, modes as MO, smart_ui as SM
import re as _re
FAKE = E.run.__globals__
hw = dict(H.detect_hw()); hw["hybrid"] = True
log = lambda *a: None
order = [t.id for t in SM.in_order(["usb_suspend", "ultimate_power"])]
calls = []
real = E.apply_tweaks
E.apply_tweaks = lambda items, *a, **k: calls.append([t.id for t in items]) or {"ok": len(items)}
class J:
    has = staticmethod(lambda i: i in ("ultimate_power", "usb_suspend", "game_mode_on"))
keep, E.JOURNAL = E.JOURNAL, J
SM.power_again(["ultimate_power"], log, hw); SM.power_again(["game_mode_on"], log, hw)
E.JOURNAL, E.apply_tweaks = keep, real
print("RESULT " + json.dumps({"order": order, "calls": calls}))
''' % os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    d = tempfile.mkdtemp()
    f = os.path.join(d, "t.py")
    with open(f, "w", encoding="utf-8") as h:
        h.write(code)
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py")], capture_output=True, timeout=200,
                       env=env_for(FAKE_TARGET=f, FAKE_HW="gaming", QT_QPA_PLATFORM="offscreen"))
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(text)
    r = json.loads(line[7:])
    assert r["order"] == ["ultimate_power", "usb_suspend"]
    assert r["calls"] == [["usb_suspend"]], "лише параметри живлення і лише після «Ultimate»"


def test_background_apply_keeps_the_interrupted_package_mark(monkeypatch):
    t = E.BY_ID["game_mode_on"]
    op = {"kind": "undo", "ts": 1, "ids": ["x"], "by": ""}
    monkeypatch.setattr(E, "op_pending", lambda o: ["x"])
    monkeypatch.setitem(E.JOURNAL.data, "op", dict(op))
    try:
        E.apply_tweaks([t], lambda *_: None, header=False, by="gameprof")
        assert E.JOURNAL.op() == op
        E.apply_tweaks([t], lambda *_: None, header=False)
        assert E.JOURNAL.op() is None, "ваше застосування — як і раніше"
    finally:
        E.JOURNAL.data["applied"].pop(t.id, None)


def test_game_mode_waits_for_smart_measurements(monkeypatch):
    b, took = F.GameBooster(F.CFG), []
    monkeypatch.setattr(b, "_take_plan", lambda st, log: took.append(1))
    monkeypatch.setattr(b, "_light", lambda *a: None)
    monkeypatch.setattr(F, "boost_power_skip", lambda: "")
    monkeypatch.setattr(F, "boost_options", lambda g: {"power": True})
    try:
        for own, want in ((True, []), (False, [1])):
            monkeypatch.setattr(F, "OWN_PLAN", own)
            F.CFG["booster_state"] = None
            b._start(lambda *_: None, auto=True)
            assert took == want and bool((F.CFG["booster_state"] or {}).get("plan_again")) is own
    finally:
        F.CFG["booster_state"] = None


def test_priority_for_a_game_that_starts_after_game_mode(monkeypatch):
    procs, b = [], F.GameBooster(F.CFG)
    monkeypatch.setattr(E, "processes", lambda: list(procs))
    monkeypatch.setattr(M, "_get_priority", lambda pid: 0x20)  # процес вигаданий — на справжній Windows його немає
    monkeypatch.setattr(M, "_set_priority", lambda pid, c: True)
    st = {"ts": 1, "prio": []}
    F.CFG["booster_state"] = st
    try:
        b._light(st, {"prio": True}, r"C:\G\late.exe", lambda *_: None)
        F.CFG["booster_state"] = st
        assert st["prio_want"] == "late.exe" and not b.prio_due(E.processes)
        procs.append((77, "Late.exe"))
        assert b.prio_due(E.processes)
        b.prio_late(lambda *_: None)
        got = F.CFG["booster_state"]
        assert [x[0] for x in got["prio"]] == [77] and "prio_want" not in got and not b.prio_due(E.processes)
    finally:
        F.CFG["booster_state"] = None


def test_balancer_leaves_launchers_voice_and_kept_apps(monkeypatch):
    import bgrules as BR
    monkeypatch.setattr(E, "IS_WIN", True)
    prio = {1: 0x20, 2: 0x20, 3: 0x20, 4: 0x20}
    monkeypatch.setattr(M, "_get_priority", prio.get)
    monkeypatch.setattr(M, "_set_priority", lambda p, c: prio.__setitem__(p, c) or True)
    monkeypatch.setattr(M, "_set_eco", lambda *a: False)
    monkeypatch.setattr(M, "_proc_times", lambda p: (1, 0))
    monkeypatch.setattr(BR, "rules", lambda exe: {"mine.exe": "keep"} if exe == "game.exe" else {})
    b = M.Balancer()
    shares = {1: ("EpicGamesLauncher.exe", .3), 2: ("krisp.exe", .2), 3: ("mine.exe", .2), 4: ("other.exe", .2),
              9: ("game.exe", .5)}
    b.sampler = type("S", (), {"sample": lambda self: dict(shares)})()
    b.tick({"game.exe"}, lambda *_: None, fg_pid=9)
    assert prio == {1: 0x20, 2: 0x20, 3: 0x20, 4: M.BELOW_NORMAL}


def test_unconfirmed_gpu_change_from_the_last_run_is_not_called_stable(monkeypatch):
    st = {"pending": {"key": "nvidia:0:X", "what": "apply", "ts": int(time.time()) - 9999}}
    monkeypatch.setattr(GT, "state", lambda cfg: st)
    cleared = []
    monkeypatch.setattr(GT, "clear_pending", lambda cfg: cleared.append(1))
    monkeypatch.setattr(GT, "_MARKED", [False])
    assert GT.confirm_stable({}) is False and not cleared
    monkeypatch.setattr(GT, "_MARKED", [True])
    assert GT.confirm_stable({}) is True and cleared


def test_failed_check_does_not_erase_the_last_result():
    assert not AR.readable({"rows": [1], "features": {"tpm": None, "vbs": None}})
    assert AR.readable({"rows": [1], "features": {"tpm": False, "vbs": None}})
    assert not AR.readable({"error": "x"}) and not AR.readable(None)


MAIN = """
import optimizer as O, library as LB, gameserver as GSV, soundengine as SE, fpstest as FT, monitor as M
O.apply_theme(app)
GSV.weak_cpu = lambda threads=None: WEAK
w = O.Main()
jobs = []
"""


def test_sound_polling_does_not_block_background_work():
    r = run(MAIN.replace("WEAK", "False") + """
class W: quiet = True
w._workers = {W()}
a = w._busy()
W.quiet = False
b = w._busy()
w._workers = set()
SE.is_on = lambda: True
w.run_quick = lambda title, job, **k: jobs.append(k.get("quiet"))
w._ticks = 1; w._sound_devices(); idle = list(jobs); jobs.clear(); w._snd_busy = False
w.tracker.active = {"g.exe": {}}
w._sound_devices(); mid = list(jobs)
GSV.weak_cpu = lambda threads=None: True
w._ticks = 4; w._sound_devices()
print("RESULT " + json.dumps({"a": a, "b": b, "idle": idle, "mid": mid, "weak": list(jobs)}), flush=True)
import os; os._exit(0)
""")
    assert r == {"a": False, "b": True, "idle": [True], "mid": [], "weak": []}


def test_closing_one_game_keeps_game_mode_for_the_other():
    r = run(MAIN.replace("WEAK", "True") + """
stops = []
w._auto_stop = lambda: stops.append(1)
w.run_quick = lambda *a, **k: None
w._ac_tick = w._pm_sessions = lambda res: None
w._hz_check = w._sound_game = lambda: None
F.CFG["booster"] = dict(F.CFG["booster"], auto=False)
F.CFG["booster_state"] = {"ts": 1, "auto": True}
w.auto_boost = True
w.lib_boost = {"names": {"a.exe"}, "new": {"a.exe"}, "ts": time.time(), "seen": True}
w.launch_game(dict(key="b", name="B", exes=["b.exe"], main=""))
w._library_tick({"a.exe"}); w._library_tick(set())      # A закрили, B ще запускається
w._library_tick({"b.exe"})
first = len(stops)
w._library_tick(set())                                   # закрили й B
print("RESULT " + json.dumps({"first": first, "end": len(stops), "lb": w.lib_boost}), flush=True)
F.CFG["booster_state"] = None
import os; os._exit(0)
""")
    assert r == {"first": 0, "end": 1, "lb": None}


def test_profile_shares_game_mode_with_another_game():
    r = run("""
import gameprof as GP
m = GP.Manager(); m.ready = True
stops = []
F.GameBooster.stop = lambda self, log: stops.append(1) or {}
F.CFG["booster_state"] = {"ts": 1, "auto": True}
m.active = {"b": dict(name="B", boost=True, main="", prio={})}
m._sync_booster(print, {"fail": 0}, ["b"])
held = m.holds_booster()
m.active = {}
m.others_hold = lambda: True
m._sync_booster(print, {"fail": 0}, [])
n1 = len(stops)
m.active = {"b": dict(name="B", boost=True, main="", prio={})}
m._sync_booster(print, {"fail": 0}, ["b"])
m.active = {}
m.others_hold = lambda: False
m._sync_booster(print, {"fail": 0}, [])
F.CFG["booster_state"] = {"ts": 1, "auto": False}
m.active = {"b": dict(name="B", boost=True, main="", prio={})}
m._sync_booster(print, {"fail": 0}, ["b"])
print("RESULT " + json.dumps({"held": held, "n1": n1, "n2": len(stops), "by_hand": m.holds_booster()}))
F.CFG["booster_state"] = None
""")
    assert r == {"held": True, "n1": 0, "n2": 1, "by_hand": False}


def test_undoing_a_sound_device_respects_a_new_driver(monkeypatch):
    import soundengine as SE
    tid = SE.TWEAK_DEV + "out:{aa}"
    calls = []
    monkeypatch.setattr(SE, "demo", lambda: False)
    monkeypatch.setattr(SE, "_skip", lambda ids: None)
    monkeypatch.setattr(SE, "_forget_driver", lambda k, g: calls.append((k, g)))
    monkeypatch.setattr(E, "undo_one", lambda i, log, *a: calls.append(i) or True)
    monkeypatch.setattr(E.JOURNAL, "pop", lambda i: calls.append("pop"))
    monkeypatch.setattr(SE, "taken_over", lambda: False)
    monkeypatch.setattr(E, "reg_subkeys", lambda k: ["{{AA}}"])
    assert SE.undo_step(tid, print) is True and calls == [("out", "{{aa}}"), tid]
    calls.clear()
    monkeypatch.setattr(E, "reg_subkeys", lambda k: [])
    assert SE.undo_step(tid, print) is True and calls == ["pop"], "пристрою вже немає"


def test_network_card_starts_measuring_and_rests_behind_a_game():
    r = run("""
import netpath_ui as NU
from types import SimpleNamespace as NS
calls = []
class Rec:
    def __init__(self, n): self.n = n
    def __getattr__(self, k): return lambda *a, **kw: calls.append(f"{self.n}.{k}") or (False if k == "isActive" else {})
cls = next(c for c in vars(NU).values() if isinstance(c, type) and "_sync_run" in vars(c))
def go(in_game, active_win):
    calls.clear()
    me = NS(_active=lambda: True, _in_game=lambda: in_game, timer=Rec("timer"), probe=Rec("probe"), map=Rec("map"),
            window=lambda: NS(isActiveWindow=lambda: active_win), refresh=lambda: calls.append("refresh"), tick_n=1)
    cls._sync_run(me)
    return list(calls)
free = go(False, True)
me = NS(_in_game=lambda: True, probe=Rec("probe"), map=Rec("map"), tick_n=1,
        window=lambda: NS(isActiveWindow=lambda: False))
calls.clear(); cls.refresh(me)
print("RESULT " + json.dumps({"free": free, "behind": list(calls)}))
""")
    assert {"timer.start", "probe.start", "refresh"} <= set(r["free"]) and "probe.stop" not in r["free"]
    assert r["behind"] == ["probe.set_paused", "map.set_animating"]


def test_turning_sound_off_is_one_locked_step():
    import soundengine as SE
    assert hasattr(SE.disable, "__wrapped__"), "між пристроями adopt() під'єднав би щойно повернений знову"


def test_stopping_the_search_also_restores_power_settings(monkeypatch):
    import smart_ui as SM
    calls = []
    monkeypatch.setattr(E, "apply_tweaks", lambda items, *a, **k: calls.append([t.id for t in items]) or {"ok": 1})
    monkeypatch.setattr(E, "undo_ids", lambda ids, *a, **k: calls.append(list(ids)) or {"undone": 1})
    monkeypatch.setattr(E.JOURNAL, "has", lambda i: i in ("ultimate_power", "usb_suspend"))
    assert SM.restore(["ultimate_power"], print, None, {}) == {"ok": 1}
    assert SM.undo(["ultimate_power"], print, None, {}) == {"undone": 1}
    assert calls == [["ultimate_power"], ["usb_suspend"]] * 2


def test_library_game_takes_over_game_mode_from_a_profile():
    r = run(MAIN.replace("WEAK", "True") + """
w.run_quick = lambda *a, **k: None
F.CFG["booster_state"] = {"ts": 1, "auto": True}
import gameprof as GP
GP.MANAGER.booster_ours, w.auto_boost = True, False
w.launch_game(dict(key="b", name="B", exes=["b.exe"], main=""))
print("RESULT " + json.dumps([w.auto_boost, GP.MANAGER.booster_shared, GP.MANAGER.others_hold()]), flush=True)
F.CFG["booster_state"] = None
import os; os._exit(0)
""")
    assert r == [True, True, True]


def test_windows_update_hold_when_game_mode_is_just_stopping(monkeypatch):
    import wuhold as W
    held = []
    monkeypatch.setattr(W, "hold", lambda log, cfg: held.append(1) or {})
    b = F.GameBooster(F.CFG)

    def start(*_a):  # поки чекали на замок, попередній режим вимкнувся
        F.CFG["booster_state"] = {"ts": 2, "wu": True}
        return {"ok": True, "started": True}
    monkeypatch.setattr(b, "_start", start)
    F.CFG["booster_state"] = {"ts": 1}
    try:
        assert b.start(print) == {"ok": True} and held == [1]
    finally:
        F.CFG["booster_state"] = None
