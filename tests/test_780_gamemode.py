"""7.8: режим гри — сторож служб Windows Update (ліміт 3), період активності на час гри й «не повертати, якщо змінено»,
частоти екранів (59.94 ≈ 60), ноутбук від батареї, порядок подій сценаріїв гри (старт → кінець, лаунчер → гра),
«лише основний екран», fso_global — лише вручну."""
import json
import subprocess
import sys

from _util import ROOT, env_for

sys.path.insert(0, ROOT)
import wuhold as W  # noqa: E402
import display as D  # noqa: E402
import gamescene as GS  # noqa: E402
import overlay as OV  # noqa: E402


# ── сторож служб ──
def test_watcher_restops_each_service_at_most_three_times():
    ours = ["wuauserv", "BITS"]
    counts, gave, stops, gives = {}, [], [], []
    for _ in range(6):  # Windows щоразу запускає обидві знову
        stop, give = W.watch_step({"wuauserv": True, "BITS": True}, ours, counts, gave)
        stops.append(stop)
        gives += give
        gave += give
    assert sum(s.count("wuauserv") for s in stops) == W.MAX_RESTOPS == 3
    assert sum(s.count("BITS") for s in stops) == 3
    assert stops[3:] == [[], [], []]
    assert sorted(gives) == ["BITS", "wuauserv"], "«здаємося» пишемо один раз на службу"


def test_watcher_ignores_stopped_unknown_and_foreign_services():
    counts = {}
    stop, give = W.watch_step({"wuauserv": False, "DoSvc": None, "WSearch": True}, ["wuauserv", "DoSvc", "WSearch"],
                              counts, [])
    assert stop == [] and give == [] and counts == {}
    # служба, яку режим гри не зупиняв (не в ours), — не наша справа
    assert W.watch_step({"BITS": True}, ["wuauserv"], {}, []) == ([], [])


def test_watcher_counts_from_settings_are_data():
    """7.8: лічильник повторних зупинок — з settings.json: сміття там не валить сторожа."""
    counts = {"wuauserv": "abc", "BITS": [1], "DoSvc": 3}
    stop, give = W.watch_step({"wuauserv": True, "BITS": True, "DoSvc": True}, ["wuauserv", "BITS", "DoSvc"], counts,
                              [])
    assert stop == ["wuauserv", "BITS"] and give == ["DoSvc"]
    assert counts["wuauserv"] == 1 and counts["BITS"] == 1


# ── період активності ──
def test_active_hours_cover_next_ten_hours_and_respect_limits():
    assert W.covers(8, 17, 9, 0, 8) and not W.covers(8, 17, 9, 0, 10)
    assert W.covers(22, 10, 23, 30, 10)  # через північ
    assert not W.covers(5, 5, 5, 0, 1)  # однакові межі — порожній період
    # 14:40, звичайні 8–17: новий період — з 14:00 до 01:00 (11 год ≥ 10 год гри від 14:40)
    assert W.plan_hours(14, 40, 8, 17) == (14, 1)
    assert W.plan_hours(14, 0, 8, 17) == (14, 0)
    s, e = W.plan_hours(23, 59, 8, 17)
    assert s == 23 and (e - s) % 24 == 11 and W.covers(s, e, 23, 59, 10)
    assert W.plan_hours(9, 0, 8, 20) is None, "уже покриває — нічого не змінюємо"
    assert W.plan_hours(9, 0, None, "x") is not None  # параметрів немає — типові 8–17
    # ніколи довше за 18 год (обмеження Windows) і за ActiveHoursMaxRange політики
    for h in range(24):
        for m in (0, 30, 59):
            s, e = W.plan_hours(h, m, 0, 1, hours=30)
            assert 0 < (e - s) % 24 <= W.MAX_SPAN
    s, e = W.plan_hours(10, 30, 0, 1, max_span=8)
    assert (e - s) % 24 == 8


def test_policies_are_not_touched():
    assert W.policy_decision({})[0] is None
    assert W.policy_decision({"SetActiveHours": 1})[0] == "policy"
    assert W.policy_decision({"ActiveHoursStart": 6})[0] == "policy"
    assert W.policy_decision({"NoAutoRebootWithLoggedOnUsers": 1})[0] == "noreboot"
    assert W.policy_decision({"SetActiveHoursMaxRange": 1, "ActiveHoursMaxRange": 12}) == (None, 12)
    assert W.policy_decision({"SetActiveHoursMaxRange": 1, "ActiveHoursMaxRange": 99}) == (None, 18)


def test_hold_from_two_threads_writes_once(monkeypatch):
    """7.8: режим гри вмикають два потоки одночасно — період активності записується один раз, другий бачить «held»,
    а не порожній журнал (і не рапортує збій)."""
    import threading
    import time
    import engine as E
    held, writes, out = set(), [], []

    def apply(items, log, **kw):
        time.sleep(0.2)  # перший потік ще пише
        writes.append(items[0].id)
        held.add(items[0].id)
        return {"ok": 1}
    monkeypatch.setattr(E, "apply_tweaks", apply)
    monkeypatch.setattr(E.JOURNAL, "has", lambda tid: tid in held)
    cfg = {}
    th = [threading.Thread(target=lambda: out.append(W.hold(lambda *_: None, cfg, now=time.mktime(
        (2026, 12, 13, 22, 0, 0, 0, 0, -1))))) for _ in range(2)]
    for t in th:
        t.start()
    for t in th:
        t.join(5)
    assert writes == [W.HOURS_ID]
    assert sorted(r.get("skip") or "did" for r in out) == ["did", "held"]


def test_restore_only_if_nobody_changed_active_hours():
    ours = {"start": 14, "end": 1, "smart": None}
    assert W.restore_ok(ours, {"start": 14, "end": 1, "smart": None})
    assert W.restore_ok(ours, {"start": 14, "end": 1, "smart": 1}), "smart ми не чіпали — його стан не важить"
    assert not W.restore_ok(ours, {"start": 9, "end": 1, "smart": None}), "користувач змінив — чуже рішення"
    assert not W.restore_ok(dict(ours, smart=0), {"start": 14, "end": 1, "smart": 1}), "Windows увімкнула знову"
    assert not W.restore_ok(None, {"start": 14, "end": 1})
    assert not W.restore_ok({"start": "rm -rf", "end": 1}, {"start": "rm -rf", "end": 1})


# ── частоти екранів ──
def test_refresh_rate_normalisation():
    assert D.hz_same(59.94, 60) and D.hz_same(59, 60) and D.hz_same(164.96, 165) and D.hz_same(143, 144)
    assert not D.hz_same(60, 75) and not D.hz_same(120, 144)
    assert not D.hz_lower(59, 60) and not D.hz_lower(164.96, 165)
    assert D.hz_lower(60, 144) and not D.hz_lower(144, 60) and not D.hz_lower("x", 60)
    assert D.norm_rates([59, 60, 120, 119, 144, 143, 165, 164, 0, 5000, "x"]) == [60, 120, 144, 165]


def test_laptop_panel_on_battery_is_not_warned_and_once_a_day():
    now = 1_000_000.0
    panel = {"key": r"\\.\DISPLAY1", "cur": 60, "max": 165, "internal": True}
    ext = dict(panel, key=r"\\.\DISPLAY2", internal=False)
    assert not D.should_warn(panel, True, {}, now)
    assert D.should_warn(panel, False, {}, now)
    assert D.should_warn(ext, True, {}, now), "зовнішній монітор від батареї — попереджаємо"
    assert not D.should_warn(ext, True, {ext["key"]: now - 3600}, now), "не частіше разу на добу"
    assert D.should_warn(ext, True, {ext["key"]: now - D.WARN_EVERY}, now)
    assert D.should_warn(ext, True, {ext["key"]: "junk"}, now)
    assert not D.should_warn(dict(ext, cur=59, max=60), False, {}, now)


def test_device_names_and_undo_command_are_strict():
    assert D.valid_device(r"\\.\DISPLAY1") and D.valid_device(r"\\.\DISPLAY12")
    for bad in (r"\\.\DISPLAY1'; calc", "DISPLAY1", r"\\?\DISPLAY1", None, 5):
        assert not D.valid_device(bad)
    ps = D.undo_ps(r"\\.\DISPLAY2", 60)
    # 7.8 (аудит): вихід шукається за ідентифікатором монітора (без нього — записаний вихід як є)
    assert r"Find('\\.\DISPLAY2', '')" in ps and "Set($d, 60)" in ps
    for dev, hz in (("x'; calc", 60), (r"\\.\DISPLAY1", "60; calc"), (r"\\.\DISPLAY1", True)):
        try:
            D.undo_ps(dev, hz)
        except ValueError:
            continue
        raise AssertionError(f"accepted {dev!r} {hz!r}")


def test_topology_structs_and_main_display_plan():
    assert D.TOPO_SIZES == (72, 64), "розміри DISPLAYCONFIG_PATH_INFO / MODE_INFO як у Windows SDK"
    modes = [{"type": 1, "x": 0, "y": 0}, {"type": 2, "x": 0, "y": 0}, {"type": 1, "x": 2560, "y": 0},
             {"type": 2, "x": 0, "y": 0}]
    paths = [{"src_mode": 2, "tgt_mode": 3}, {"src_mode": 0, "tgt_mode": 1}]
    keep, order, remap = D.solo_plan(paths, modes)
    assert keep == [1] and order == [0, 1] and remap == {0: 0, 1: 1}
    # основний — другий у списку режимів: індекси переписуються
    keep, order, remap = D.solo_plan([{"src_mode": 0, "tgt_mode": 1}, {"src_mode": 2, "tgt_mode": None}],
                                     [{"type": 1, "x": -1920, "y": 0}, {"type": 2, "x": 0, "y": 0},
                                      {"type": 1, "x": 0, "y": 0}])
    assert keep == [1] and order == [2] and remap == {2: 0}
    assert D.solo_plan([{"src_mode": 0, "tgt_mode": 1}], modes[:2]) is None, "один екран — вимикати нічого"
    assert D.solo_plan(paths, [{"type": 1, "x": 5, "y": 5}] * 4) is None, "основного не знайдено — не чіпаємо"


# ── сценарії гри: порядок подій ──
class Recorder(GS.Scenes):
    def __init__(self):
        super().__init__()
        self.events = []

    def _apply(self, s, log):
        self.events.append(("on", s))
        self.applied[s] = True
        return True

    def _restore(self, s, log):
        self.events.append(("off", s))
        self.applied.pop(s, None)
        return True


def test_scene_events_are_ordered_even_if_the_game_dies_at_once():
    r = Recorder()
    t = 1000.0
    r.sync({"g": {"solo", "hz", "awake"}}, print, now=t)
    r.sync({}, print, now=t + 1)  # гра впала через секунду
    assert r.events == [("on", "solo"), ("on", "hz"), ("on", "awake")], "до кінця запасу — нічого не знімаємо"
    assert not r.due(t + 2) and r.due(t + 1 + GS.GRACE_S)
    r.sync({}, print, now=t + 1 + GS.GRACE_S)
    assert r.events[3:] == [("off", "awake"), ("off", "hz"), ("off", "solo")], "повернення — після й у зворотному"
    r.sync({}, print, now=t + 100)
    assert len(r.events) == 6


def test_launcher_to_game_does_not_repeat_start_and_end():
    r = Recorder()
    t = 0.0
    r.sync({"g": {"awake"}}, print, now=t)  # лаунчер
    r.sync({}, print, now=t + 5)  # лаунчер закрився, гри ще немає
    r.sync({"g": {"awake"}}, print, now=t + 12)  # з'явився процес гри
    r.sync({"g": {"awake"}}, print, now=t + 60)
    assert r.events == [("on", "awake")]
    # дві гри: сценарій знімається, лише коли закрилася й друга
    r.sync({"g": {"awake"}, "h": {"awake", "solo"}}, print, now=t + 70)
    r.sync({"h": {"awake", "solo"}}, print, now=t + 200)
    assert r.events == [("on", "awake"), ("on", "solo")]
    r.sync({}, print, now=t + 300)
    r.sync({}, print, now=t + 300 + GS.GRACE_S)
    assert r.events[2:] == [("off", "awake"), ("off", "solo")]


def test_awake_result_is_the_real_call():
    """7.8: «не гасити екран» — результат саме цього виклику SetThreadExecutionState (у постійному потоці), а не
    значення від попереднього разу; знімається тим самим потоком."""
    calls = []
    a = GS._Awake(api=lambda flags: (calls.append(flags), 0)[1])  # Windows відмовила
    assert a.set(True) is False
    a2 = GS._Awake(api=lambda flags: (calls.append(flags), 1)[1])
    assert a2.set(True) is True
    assert a2.set(False) is True
    assert calls[-2:] == [GS.ES_CONTINUOUS | GS.ES_DISPLAY_REQUIRED | GS.ES_SYSTEM_REQUIRED, GS.ES_CONTINUOUS]


def test_stop_all_restores_without_waiting():
    r = Recorder()
    r.sync({"g": {"solo"}}, print, now=0)
    r.stop_all(print)
    assert r.events == [("on", "solo"), ("off", "solo")] and not r.applied


# ── FSO ──
def test_fso_hint_only_when_tweak_applied():
    assert OV.fso_hint(True) and OV.fso_hint(True, "Hardware: Legacy Flip")
    assert not OV.fso_hint(True, "Hardware: Independent Flip")
    assert not OV.fso_hint(False, "Hardware: Legacy Flip")


CODE = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E, features as F, hardware as H, modes as MD, gameprof as GP
R = {"p": E.BY_ID["fso_global"].p, "plans": [], "modes": [], "rec": []}
for demo in ("gaming", "laptop", "old"):
    hw = H._from_demo(demo)
    for dev in ("gaming", "laptop", "handheld", "old", "xeon"):
        for usage in ("games", "mixed", "work"):
            for goal in ("latency", "fps", "quiet"):
                ans = dict(F.wizard_defaults(hw), device=dev, usage=usage, goal=goal)
                R["plans"] += F.build_plan(ans, hw)
    for mode in MD.MODES:
        R["modes"] += MD.plan(mode, hw, {"main": "gpu", "share": 90}, {})["ids"]
R["for_limit"] = sorted(set().union(*MD.FOR_LIMIT.values()))
R["profiles"] = [t.id for t in E.TWEAKS if t.p and t.id == "fso_global"]
R["clean"] = GP.clean({"solo": True, "awake": "yes", "hz": 1})
R["is_set"] = GP.is_set(GP.clean({"awake": True}))
R["booster_default"] = F.DEFAULTS["booster"]["wu_hold"]
print("RESULT " + json.dumps(R))
"""


def test_fso_global_is_manual_only():
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((ln for ln in out.splitlines() if ln.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, out[-3000:]
    r = json.loads(line[7:])
    assert r["p"] == "" and r["profiles"] == []
    assert r["plans"] and "fso_global" not in r["plans"]
    assert r["modes"] and "fso_global" not in r["modes"]
    assert "fso_global" not in r["for_limit"]
    # заодно: сценарії профілю — лише bool, режим гри не міняє Windows Update без згоди
    assert r["clean"]["solo"] is True and r["clean"]["awake"] is False and r["clean"]["hz"] is False
    assert r["is_set"] is True
    assert r["booster_default"] is False


CODE_UNINSTALL = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E, features as F, wuhold as W, lifecycle as LC
import time
r = W.hold(lambda *_: None, F.CFG, now=time.mktime((2026, 12, 13, 22, 0, 0, 0, 0, -1)))
R = {"hold": r, "pending": W.pending(), "state": F.CFG["booster_state"]}
LC.E.run = lambda *a, **k: (0, "")  # schtasks — не запускаємо
LC.uninstall_cleanup(False, lambda *_: None)
R["after"] = W.pending()
print("RESULT " + json.dumps(R))
"""


def test_uninstall_returns_active_hours_left_by_game_mode():
    """7.8: режиму гри вже немає, а зсунутий ним період активності лишився в журналі (повернення не вдалося) —
    видалення OptimaX без відкату інших змін однаково повертає це «тимчасове на час гри»."""
    p = subprocess.run([sys.executable, "-c", CODE_UNINSTALL], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((ln for ln in out.splitlines() if ln.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, out[-3000:]
    r = json.loads(line[7:])
    assert r["hold"].get("did") and r["pending"] and not r["state"]
    assert r["after"] is False
