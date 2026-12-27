"""7.9 (аудит 2): картка результату, «що реально дало», сценарії гри, насиченість кольорів, античит, спільні exe,
GPU-тест."""
import ctypes
import math
import os
import random
import sys
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, has_qt  # noqa: E402

sys.path.insert(0, ROOT)
import abtest as AB  # noqa: E402
import display as D  # noqa: E402
import engine as E  # noqa: E402
import features as F  # noqa: E402
import gameprof as GP  # noqa: E402
import gamescene as GS  # noqa: E402
import gpuinfo as GI  # noqa: E402
import library as LB  # noqa: E402
import vibrance as VB  # noqa: E402

DEV = r"\\.\DISPLAY1"
qt = pytest.mark.skipif(not has_qt(), reason="PyQt6")


def game(name, exe, key=None):
    d = "D:\\Games\\" + name
    return dict(key=key or name.lower(), name=name, dir=d, exes=[exe], main=d + "\\" + exe, store="steam")


@pytest.fixture
def cfg(monkeypatch):
    """Налаштування в пам'яті."""
    data = dict(F.CFG.data)
    monkeypatch.setattr(F.CFG, "data", data)
    monkeypatch.setattr(F.CFG, "save", lambda *a, **k: None)
    return data


@pytest.fixture
def state(monkeypatch):
    """Позначка сценаріїв у пам'яті."""
    box = {}
    monkeypatch.setattr(GS, "write_state", lambda st: box.update(st=st) or "")
    monkeypatch.setattr(GS, "load_state", lambda: box.get("st"))
    monkeypatch.setattr(E, "IS_WIN", False)
    return box


# ───────── 1: картка результату ─────────
def side(avg, low, **kw):
    return dict(dict(avg=avg, low1=low, low01=low * .7, runs=3, spread=dict(avg=.004, low1=.01, low01=.02), ts=1), **kw)


def heroes(cfg, tests=None, bench=(), smart=None):
    import sharecard as SC
    cfg.update(fps_tests={r"c:\g\x.exe": tests} if tests else {}, bench=list(bench), smart_last=smart, game_profiles={})
    return SC.hero_candidates()


@qt
def test_card_follows_the_apps_own_verdict(cfg):
    fg = dict(before=side(60, 45, fg=False), after=side(115, 80, fg=True, game_avg=58))
    assert heroes(cfg, fg) == [], "frame generation"
    assert heroes(cfg, dict(before=side(100, 70), after=side(106, 40))) == [], "1% low collapsed"
    loud = dict(spread=dict(avg=.05, low1=.08, low01=.1))
    h = heroes(cfg, dict(before=side(100, 70, **loud), after=side(105, 73, **loud)))[0]
    assert h["same"] and h["noise"] > 5, "+5% within ±10% is not a gain"
    h = heroes(cfg, dict(before=side(100, 70), after=side(112, 78)))[0]
    assert not h["same"] and round(h["pct"]) == 12
    h = heroes(cfg, dict(before=side(100, 70), after=side(88, 60)))[0]
    assert not h["same"] and h["pct"] < 0, "an honest loss is still shown as a loss"


@qt
def test_card_bench_compares_the_same_card_and_power(cfg):
    def b(score, gpu="RTX 3060", power="ac"):
        return dict(kind="own", preset="1080p", mode="bench", score=score, rev=3, gpu=gpu, power=power, ts=score)
    assert heroes(cfg, bench=[b(4000, "GTX 1050"), b(14000)]) == []
    assert heroes(cfg, bench=[b(9000, power="battery"), b(14000)]) == []
    h = heroes(cfg, bench=[b(4000, "GTX 1050"), b(13000), b(9000, power="battery"), b(14000)])[0]
    assert (h["before"], h["after"], h["same"]) == (13000, 14000, False)
    assert heroes(cfg, bench=[b(13700), b(14000)])[0]["same"], "+2.2% of two single runs is noise"


@qt
def test_card_smart_worse_is_not_a_gain(cfg):
    sm = dict(base=dict(avg=100), final=dict(avg=108), result="unexplained", margin=3.0, significant=True)
    assert heroes(cfg, smart=sm) == []
    assert not heroes(cfg, smart=dict(sm, result="better"))[0]["same"]


# ───────── 2: «що реально дало» ─────────
@pytest.fixture
def lib(monkeypatch, cfg):
    g = game("G", "g.exe")
    monkeypatch.setattr(LB, "games", lambda: [g])
    monkeypatch.setattr(LB, "sessions", lambda: [])
    monkeypatch.setattr(GP, "hist_all", lambda: {})
    return monkeypatch, g


def rate(lib, n_on, n_off, sd, low_sd, eff=0.0, runs=700, seed=1):
    mp, g = lib
    rnd, ts, res = random.Random(seed), time.time() - 300 * 86400, {"better": 0, "worse": 0, "same": 0}
    for _ in range(runs):
        rows = []
        for i in range(n_on + n_off):
            z, k = rnd.gauss(0, 1), 1 + eff * (i >= n_off)
            rows.append(dict(ts=int(ts + i * 86400), avg=100 * k * math.exp(sd * z), prof=i >= n_off,
                             low1=70 * k * math.exp(low_sd * (.7 * z + .714 * rnd.gauss(0, 1)))))
        mp.setattr(LB, "fps_history", lambda _e, rows=rows: rows)
        res[GP.real_effect(g)["verdict"]] += 1
    return {k: v / runs for k, v in res.items()}


@pytest.mark.parametrize("n_on,n_off", [(3, 3), (5, 5), (10, 10), (3, 15), (15, 3)])
def test_profile_without_effect_is_rarely_better_or_worse(lib, n_on, n_off):
    for sd, low_sd in ((.05, .10), (.10, .18), (.20, .30)):
        r = rate(lib, n_on, n_off, sd, low_sd)
        assert r["better"] <= .035 and r["worse"] <= .035, (sd, r)


def test_real_gain_is_still_seen(lib):
    assert rate(lib, 5, 5, .05, .10, eff=.15, runs=300)["better"] > .7
    assert rate(lib, 3, 3, .02, .04, eff=.15, runs=300)["better"] > .85


# ───────── 3: частота після гри, що ввімкнула свій режим раніше ─────────
class FakeUser32:
    def __init__(self, cur, reg):
        self.m = {-1: cur, -2: reg}

    def EnumDisplaySettingsW(self, _dev, i, p):
        o = p._obj
        o.dmPelsWidth, o.dmPelsHeight, o.dmDisplayFrequency = self.m[i]
        return 1


@pytest.mark.parametrize("cur,reg,old,want", [
    ((2560, 1440, 144), (2560, 1440, 144), 60, 144),  # «початкові» 60 Гц були режимом гри
    ((2560, 1440, 144), (2560, 1440, 60), 60, 60),
    ((2560, 1440, 144), (2560, 1440, 60), 120, 120),  # 120 поставлено тимчасово до гри — як раніше
    ((1280, 960, 144), (2560, 1440, 144), 60, 60),  # досі чийсь повноекранний режим — не чіпаємо
    ((2560, 1440, 100), (2560, 1440, 144), 60, None),  # частоту змінили вручну
])
def test_desktop_rate_comes_back(monkeypatch, cur, reg, old, want):
    seen = []
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(D, "_u32", lambda: FakeUser32(cur, reg))
    monkeypatch.setattr(D, "_dm", _DM)
    monkeypatch.setattr(D, "modes_of", lambda _d: {"cur": cur[2]})
    monkeypatch.setattr(D, "set_rate", lambda dev, hz, persist=False: seen.append(hz) or 0)
    assert GS.restore_one("hz", dict(device=DEV, old=old, new=144), lambda *_: None)
    assert seen == ([] if want is None else [want])


class _DM(ctypes.Structure):
    _fields_ = [("dmPelsWidth", ctypes.c_ulong), ("dmPelsHeight", ctypes.c_ulong),
                ("dmDisplayFrequency", ctypes.c_ulong)]


# ───────── 4, 8: повторне повернення і від'єднаний екран ─────────
@pytest.fixture
def screens(monkeypatch, state):
    """Екрани NVIDIA: [{name, cur}] у порядку переліку; номер — лише місце."""
    all_ = [dict(name="A", cur=0, min=-63, max=63, default=0), dict(name="B", cur=0, min=-63, max=63, default=0)]
    now = {"on": list(all_), "calls": 0, "ok": True}

    def set_levels(items, back=False):
        now["calls"] += 1
        if not now["ok"]:
            return list(items)
        for i, old, new in items:
            if i < len(now["on"]) and (not back or now["on"][i]["cur"] == new):
                now["on"][i]["cur"] = old if back else new
        return []
    monkeypatch.setattr(VB, "read_all", lambda: [(i, dict(s)) for i, s in enumerate(now["on"])])
    monkeypatch.setattr(VB, "screens", lambda: dict(n=len(now["on"]), ids=[s["name"] for s in now["on"]]))
    monkeypatch.setattr(VB, "_monitors", lambda: [s["name"] for s in now["on"]])
    monkeypatch.setattr(VB, "set_levels", set_levels)
    now.update(a=all_[0], b=all_[1])
    return now


def play(s, log, t, on=True):
    s.sync({"g": {"vivid"}} if on else {}, log, now=t, levels={"g": 90} if on else None)


def test_failed_restore_is_retried_in_the_tray(screens, state):
    s, log = GS.Scenes(), []
    play(s, log.append, 0)
    assert screens["a"]["cur"] == screens["b"]["cur"] > 0
    assert not s.due(10 ** 6), "a live game: nothing to retry"
    screens["ok"] = False
    play(s, log.append, 100, False)
    play(s, log.append, 130, False)
    assert s.applied and not s.due(150) and s.due(190), "once a minute"
    n = len(log)
    play(s, log.append, 190, False)
    assert len(log) == n, "the same failure is logged once"
    screens["ok"] = True
    play(s, log.append, 260, False)
    assert screens["a"]["cur"] == screens["b"]["cur"] == 0 and state["st"] is None
    assert not s.due(10 ** 6), "done: no more work"


def test_unplugged_screen_gets_its_own_level_back(screens, state):
    screens["b"]["cur"] = 10
    s, log = GS.Scenes(), []
    play(s, log.append, 0)
    screens["on"] = [screens["b"]]  # перший екран від'єднали: другий тепер має номер 0
    play(s, log.append, 100, False)
    play(s, log.append, 130, False)
    assert screens["b"]["cur"] != 0, "B must not get A's level"
    assert state["st"]["vivid"] and s.due(200)
    r = GS.Scenes()  # OptimaX перезапустили — набір екранів прочитано з позначки
    assert r.recover(log.append)["fail"] == 1
    screens["on"] = [screens["a"], screens["b"]]
    play(r, log.append, 300, False)
    assert (screens["a"]["cur"], screens["b"]["cur"]) == (0, 10) and state["st"] is None


def test_equal_levels_do_not_wait_for_the_unplugged_screen(screens, state):
    s, log = GS.Scenes(), []
    play(s, log.append, 0)
    vivid = screens["a"]["cur"]
    screens["on"] = [screens["b"]]
    play(s, log.append, 100, False)
    play(s, log.append, 130, False)
    assert screens["b"]["cur"] == 0 and screens["a"]["cur"] == vivid, "what is connected is restored now"
    calls = screens["calls"]
    play(s, log.append, 200, False)
    assert screens["calls"] == calls, "NVAPI is left alone until the monitor is back"
    play(s, log.append, 300)
    assert screens["b"]["cur"] == vivid, "the missing monitor does not switch the feature off"
    play(s, log.append, 400, False)
    play(s, log.append, 430, False)
    assert screens["b"]["cur"] == 0


def test_absent_screen_is_restored_when_it_returns(screens, state):
    s, log = GS.Scenes(), []
    play(s, log.append, 0)
    screens["on"] = [screens["b"]]
    play(s, log.append, 100, False)
    play(s, log.append, 130, False)
    screens["on"] = [screens["a"], screens["b"]]
    play(s, log.append, 200, False)
    assert screens["a"]["cur"] == 0 and not s.applied and state["st"] is None


def test_display_is_not_touched_when_the_marker_cannot_be_saved(monkeypatch, screens, state):
    done = []
    monkeypatch.setattr(GS, "write_state", lambda st: "OSError: disk full" if st else "")
    monkeypatch.setattr(D, "save_topology", lambda: {"paths": "x"})
    monkeypatch.setattr(D, "solo_primary", lambda _l: done.append("solo") or True)
    monkeypatch.setattr(D, "set_rate", lambda *a, **k: done.append("hz") or 0)
    monkeypatch.setattr(D, "displays", lambda: [dict(primary=True, internal=False, device=DEV, cur=60, max=144)])
    monkeypatch.setattr(F, "eco_active", lambda: False)
    monkeypatch.setattr(GS, "_on_battery", lambda: False)
    s = GS.Scenes()
    r = s.sync({"g": {"solo", "hz", "vivid"}}, lambda *_: None, now=0, levels={"g": 90})
    assert r == {"ok": 0, "fail": 3} and not done and not screens["calls"], (r, done)
    assert not any(s.applied.values()), "nothing was changed: nothing to restore"


# ───────── 5: бібліотеки гри під суворим античитом ─────────
def test_guarded_game_is_unknown_not_a_wrong_card(monkeypatch):
    import anticheat as AC
    import monitor as MON
    nv, load = "0x0_0x1", {"3d": 0.0}

    class Mon:
        def sample(self, _p, _fg):
            return dict(fg=True, eng={nv: dict(load, copy=0, other=0)}, vram={}, shared={})

        def close(self):
            pass
    opened = []
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(GI, "pids_of", lambda _n: {7})
    monkeypatch.setattr(GI, "RenderMonitor", Mon)
    monkeypatch.setattr(GI.time, "sleep", lambda _s: None)
    monkeypatch.setattr(MON, "foreground_process", lambda: "game.exe")
    monkeypatch.setattr(MON, "foreground_pid", lambda: 7)
    monkeypatch.setattr(E, "process_path", lambda _pid: r"D:\Games\Valo\game.exe")
    monkeypatch.setattr(AC, "for_exe", lambda _p: {"strict": True})
    monkeypatch.setattr(GI.ctypes, "WinDLL", lambda *a, **k: opened.append(a), raising=False)
    r = GI.check({"game.exe"}, nv, 1)
    assert r["verdict"] == "unknown" and not opened, r
    assert GI.explain(r, "P106-100") not in (GI.explain({"verdict": "igpu"}, "P106-100"),
                                             GI.explain({"verdict": "none"}, "P106-100"))
    load["3d"] = 60.0
    assert GI.check({"game.exe"}, nv, 1)["verdict"] == "mining", "system counters are still evidence"
    monkeypatch.setattr(E, "process_path", lambda _pid: None)
    assert GI.process_modules(7) == [] and not opened


# ───────── 6: гра, що сховала шлях exe ─────────
@pytest.fixture
def procs(monkeypatch, cfg, state):
    g = dict(game("Prot", "prot.exe"), exes=["prot_launcher.exe", "prot.exe"])
    table = {}  # pid -> [ім'я, шлях]
    monkeypatch.setattr(GP, "watched", lambda: {"prot": (g, dict(GP.DEFAULT, awake=True))})
    monkeypatch.setattr(GP, "_procs", lambda: [(p, v[0]) for p, v in table.items()])
    monkeypatch.setattr(GP, "_path", lambda pid: table[pid][1] if pid in table else None)
    monkeypatch.setattr(GP, "_verified", lambda g_, pid: GP._under(GP._path(pid) or "", g_["dir"]))
    monkeypatch.setattr(GP, "_unread", lambda pid: not GP._path(pid))
    monkeypatch.setattr(GP, "write_state", lambda _s: "")
    monkeypatch.setattr(GP.GS, "SCENE", GS.Scenes())
    m = GP.Manager()
    m.ready = True
    return m, table, g


def tick(m):
    if m.needs_sync():
        m.sync(lambda *_: None)
    return bool(m.active)


def test_protected_game_keeps_its_profile_until_it_closes(procs):
    m, t, g = procs
    t[1] = ["prot.exe", None]
    assert not tick(m), "never seen a readable process: today's behaviour"
    t.clear()
    t[2] = ["prot_launcher.exe", g["dir"] + r"\prot_launcher.exe"]
    assert tick(m)
    t[3] = ["prot.exe", None]
    assert tick(m)
    t.pop(2)
    t[4] = ["prot.exe", None]
    assert tick(m), "launcher gone, the game itself hides its path"
    t.pop(3)
    assert tick(m)
    t.clear()
    assert not tick(m), "closed: released"


def test_same_exe_of_another_game_does_not_hold_the_profile(procs):
    m, t, g = procs
    t[2] = ["prot.exe", g["dir"] + r"\prot.exe"]
    assert tick(m)
    t[3] = ["prot.exe", r"D:\Games\Other\prot.exe"]
    assert tick(m)
    t.pop(2)
    assert not tick(m), "only the other game is left"


# ───────── 7: спільне ім'я exe ─────────
def test_shared_exe_rows_belong_to_their_game(monkeypatch, cfg):
    a, b, c = game("GMod", "hl2.exe"), game("HL2", "hl2.exe"), game("Solo", "solo.exe")
    monkeypatch.setattr(LB, "games", lambda: [a, b, c])
    monkeypatch.setattr(LB, "sessions", lambda: [])
    now = int(time.time()) - 86400 * 90

    def rows(**kw):
        return [dict(ts=now + i * 86400, avg=90.0 if i % 2 else 260.0, low1=60.0, prof=bool(i % 2), **kw)
                for i in range(8)]
    cfg["game_fps"] = {"hl2.exe": rows(), "solo.exe": rows()}
    assert GP.real_effect(a) == {} and GP.fps_rows(a) == ([], 0), "whose old rows these are is unknown"
    assert GP.real_effect(c)["n_on"] == 4, "one owner: old rows count as before"
    cfg["game_fps"]["hl2.exe"] = rows() + [dict(r, key="gmod") for r in rows()][:3] + [dict(rows()[0], key="hl2")]
    assert len(GP.fps_rows(a)[0]) == 3 and len(GP.fps_rows(b)[0]) == 1
    cfg["fps_tests"] = {b["main"]: dict(before=side(60, 45), after=side(90, 60))}
    assert not GP.fps_info(a)["before"] and GP.fps_info(b)["before"]


def test_game_key_of_the_running_exe(monkeypatch, cfg):
    a, b, c = game("GMod", "hl2.exe"), game("HL2", "hl2.exe"), game("Solo", "solo.exe")
    monkeypatch.setattr(LB, "games", lambda: [a, b, c])
    monkeypatch.setattr(E, "IS_WIN", True)
    paths = {5: b["main"]}
    monkeypatch.setattr(GP, "_procs", lambda: [(p, "hl2.exe") for p in paths])
    monkeypatch.setattr(GP, "_path", paths.get)
    monkeypatch.setattr(F, "sys_dirs", lambda: ("c:\\windows\\",))
    assert GP.game_key("HL2.exe") == "hl2" and GP.game_key("solo.exe") == "solo" and GP.game_key("x.exe") == ""
    paths[6] = a["main"]
    assert GP.game_key("hl2.exe") == "", "both run: unknown"
    paths.clear()
    paths[7] = None
    assert GP.game_key("hl2.exe") == ""


# ───────── 9: «стало швидше» ─────────
def test_bench_noise_is_at_least_the_tests_own():
    def b(delta, changes=0, gpu="A", ts=0):
        return dict(kind="own", preset="1080p", mode="bench", gpu=gpu, delta=delta, changes=changes, ts=ts)
    res = b(4.0, 2, ts=99)
    assert AB.bench_noise([], res) == AB.BENCH_NOISE == 2.5
    assert AB.bench_noise([b(.3, ts=i) for i in range(5)] + [res], res) == 2.5
    assert AB.bench_noise([b(d, ts=i) for i, d in enumerate((2, -3, 2.5))] + [res], res) == pytest.approx(7.2, abs=.1)
    other = [b(9, gpu="B", ts=i) for i in range(4)] + [b(9, 3, ts=9 + i) for i in range(4)]
    assert AB.bench_noise(other, res) == 2.5, "another card and runs after changes say nothing about noise"


@qt
def test_lab_page_uses_the_noise(cfg):
    import inspect
    import pages_lab as PL
    src = inspect.getsource(PL)
    assert src.count("abtest.bench_noise(") == 2 and "d >= 1 " not in src


# ───────── 10: прогрів настільного ПК ─────────
def drive(measure, provider="gpu"):
    s, k, labels = AB.Session([f"t{i}" for i in range(6)], [], [], provider=provider, game="g.exe"), 0, []
    for _ in range(300):
        a = s.next()
        if a["do"] == "done":
            return s, labels
        if a["do"] == "measure":
            labels.append((a["label"], a.get("n"), a.get("of")))
            v = measure(k)
            k += 1
            s.feed({"avg": v, "low1": v * .7})
        else:
            s.ok(applied=a.get("ids"))
    raise AssertionError("did not finish")


def test_desktop_warmup_is_short_and_honest():
    _s, calm = drive(lambda _k: 100.0)
    assert calm[:3] == [("settle", 1, 4), ("settle", 2, 4), ("base", 1, None)], "stable: two runs are enough"
    assert [x for x in calm if x[0] == "settle"][2:] == [("settle", 1, 1)]
    s, hot = drive(lambda k: 100 * (1 - .06 * (1 - math.exp(-k / 2))))
    n = [x[0] for x in hot].index("base")
    assert 2 < n <= AB.DESK_MAX and s.base[0]["avg"] < 96, "the first cold runs are not the baseline"
    assert all(x[1] <= x[2] for x in hot if x[0] == "settle")
    assert "settle" not in {x[0] for x in drive(lambda _k: 100.0, provider="game")[1]}
