"""7.9 (аудит): FPS у бібліотеці, «що реально дало», один запис фону на гру, збереження профілю під час виходу."""
import io
import json
import os
import subprocess
import sys
import time

import pytest

from _util import ROOT, env_for, has_qt, skip

import engine as E
import features as F
import fpstest as FT
import gameprof as GP
import gamereport as GR
import library as LB
import monitor as M
import procmon as PM

ON = [(87, 19), (93, 5), (66, 39), (76, 56), (80, 4), (85, 5), (90, 41), (88, 5)]  # справжні записи автора
GAME = dict(key="k", name="ARC Raiders", dir=r"D:\Games\ARC", exes=["arc.exe", "arclaunch.exe"],
            main=r"D:\Games\ARC\arc.exe", store="steam")


@pytest.fixture
def lib(monkeypatch):
    monkeypatch.setattr(LB, "games", lambda: [dict(GAME)])
    monkeypatch.setattr(LB, "sessions", lambda: [])
    monkeypatch.setattr(GP, "hist_all", lambda: {})
    return monkeypatch


def _rows(on, off, step=86400):
    now = int(time.time())
    return ([dict(ts=now - 90 * 86400 + i * step, avg=a, low1=lo, prof=False) for i, (a, lo) in enumerate(off)]
            + [dict(ts=now - 40 * 86400 + i * step, avg=a, low1=lo, prof=True) for i, (a, lo) in enumerate(on)])


OFF = [(75 + (i % 3 - 1), 33 + (i % 5 - 2)) for i in range(32)]


# ── 1: середній FPS зріс, а 1% low провалився ──
def test_low1_collapse_is_never_better(lib):
    import pages_gameprof as PG
    lib.setattr(LB, "fps_history", lambda exes: _rows(ON, OFF))
    r = GP.real_effect(GAME)
    assert r["d_avg"] > r["noise"], "average alone would have said better"
    assert r["verdict"] == "worse" and r["low_drop"] and r["d_low"] < -r["noise_low"]
    lines = [t for t, _s, _c in PG.fps_lines({"real": r})]
    assert any("1% low " + f"{r['d_low']:+.1f}%" in t for t in lines), lines
    lib.setattr(GP, "watched", lambda: {"k": (GAME, {})})
    assert GP.real_all() == [], "the share card shows only the average: no claim there"


def test_low1_noise_does_not_hide_or_invent(lib):
    lib.setattr(LB, "fps_history", lambda exes: _rows([(90, 33), (91, 30), (89, 35)], OFF))
    assert GP.real_effect(GAME)["verdict"] == "better"
    lib.setattr(LB, "fps_history", lambda exes: _rows([(90, 5), (91, 5), (89, 40), (90, 41), (90, 5)], OFF))
    assert GP.real_effect(GAME)["verdict"] == "worse", "however jumpy, a halved 1% low is not better"


# ── 6: сесії, а не записи ──
def test_samples_of_one_play_are_one_session(lib):
    lib.setattr(LB, "fps_history", lambda exes: _rows([(90, 33)] * 4, OFF, step=900)[-4:] + _rows([], OFF))
    assert GP.real_effect(GAME) == {}, "4 samples of one evening are one play"
    rows = _rows([], OFF) + _rows([(90, 33)] * 6, [], step=900)
    base = rows[-1]["ts"]
    for i, r in enumerate(rows[-6:]):
        r["ts"] = base - 5 * 86400 + (i // 2) * 86400 + (i % 2) * 2700  # запис між ними відкинуто — пауза 45 хв
    lib.setattr(LB, "fps_history", lambda exes: rows)
    assert GP.real_effect(GAME)["n_on"] == 6
    first = rows[-6]["ts"]
    lib.setattr(LB, "sessions", lambda: [dict(exe="arc.exe", start=first - 200 + d * 86400,
                                              last=first + 3000 + d * 86400, end=None) for d in range(3)])
    assert GP.real_effect(GAME)["n_on"] == 3


# ── 2, 3, 4, 5: фоновий запис ──
def _capture(monkeypatch, tmp_path, frames, front=lambda n: 7, polls=4, name="arc.exe", **kw):
    seen = {"cmd": None, "killed": False, "ended": [], "n": 0}

    class P:
        def __init__(self, cmd, **_k):
            seen["cmd"] = cmd
            self.k = 0
            self.stdout = io.BytesIO(b"")
            with open(cmd[cmd.index("--output_file") + 1], "w") as f:
                f.write("Application,ProcessID,SwapChainAddress,MsBetweenPresents\n"
                        + "".join(f"arc.exe,7,0x1,{x}\n" for x in frames))

        def poll(self):
            self.k += 1
            return 0 if self.k > polls or seen["killed"] else None

        def kill(self):
            seen["killed"] = True

    def pid():
        seen["n"] += 1
        return front(seen["n"])
    import verify
    monkeypatch.setattr(verify, "signature", lambda p: {"status": "valid"})
    monkeypatch.setattr(FT, "find_presentmon", lambda: "pm.exe")
    monkeypatch.setattr(FT, "tools_dir", lambda: str(tmp_path))
    monkeypatch.setattr(FT, "_end_session", lambda pm, n: seen["ended"].append(n))
    monkeypatch.setattr(FT.subprocess, "Popen", P)
    monkeypatch.setattr(FT.time, "sleep", lambda s: None)
    monkeypatch.setattr(E, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(E, "process_path", lambda p: name and "C:\\G\\" + name)
    monkeypatch.setattr(M, "foreground_pid", pid)
    monkeypatch.setattr(E, "IS_WIN", True)
    try:
        seen["res"] = FT.capture("arc.exe", 60, lambda *_: None, None, **kw)
    except RuntimeError as e:
        seen["err"] = e
    finally:
        monkeypatch.setattr(E, "IS_WIN", False)
    seen["files"] = os.listdir(tmp_path)
    return seen


BG = dict(pause_overlay=False)
FULL = [10.0] * 6000


def test_background_capture_needs_the_game_in_front(monkeypatch, tmp_path):
    r = _capture(monkeypatch, tmp_path, FULL, front=lambda n: 7 if n < 3 else 99, **BG)
    assert isinstance(r.get("err"), FT.CaptureDiscarded) and r["killed"] and not r["files"]
    assert r["ended"] == [FT.BG_SESSION] and FT.BG_SESSION in r["cmd"]
    # ім'я захищеної гри не читається, а на мить переднього вікна немає — це не втрата
    r = _capture(monkeypatch, tmp_path, FULL, front=lambda n: 0 if n == 3 else 7, name="", **BG)
    assert r["res"]["avg"] == 100
    r = _capture(monkeypatch, tmp_path, FULL, name="chrome.exe", **BG)
    assert isinstance(r.get("err"), FT.CaptureDiscarded) and r["cmd"] is None


def test_manual_test_ignores_focus_and_keeps_its_session(monkeypatch, tmp_path):
    r = _capture(monkeypatch, tmp_path, FULL, front=lambda n: 99)
    assert r["res"]["avg"] == 100 and FT.CAPTURE_SESSION in r["cmd"] and FT.BG_SESSION != FT.CAPTURE_SESSION


def test_truncated_capture_is_not_a_measurement(monkeypatch, tmp_path):
    r = _capture(monkeypatch, tmp_path, [10.0] * 300)
    assert "res" not in r and not isinstance(r["err"], FT.CaptureDiscarded) and "3" in str(r["err"])
    r = _capture(monkeypatch, tmp_path, [10.0] * 300, **BG)
    assert isinstance(r.get("err"), FT.CaptureDiscarded)
    # ручний: пауза 15 с посередині — запис повний, як і раніше; трохи запізнілі перші кадри — теж
    r = _capture(monkeypatch, tmp_path, [10.0] * 2200 + [15000.0] + [10.0] * 2200)
    assert r["res"]["gaps"] == 1
    assert _capture(monkeypatch, tmp_path, [10.0] * 5000)["res"]["avg"] == 100


def test_one_loading_hitch_does_not_ruin_the_background_minute(monkeypatch, tmp_path):
    fr = [10.0] * 2700 + [6000.0] + [10.0] * 2700
    r = _capture(monkeypatch, tmp_path, fr, **BG)["res"]
    assert r["low1"] == 100 and r["gaps"] == 1
    assert _capture(monkeypatch, tmp_path, fr)["res"]["low1"] < 20, "manual test: as before"
    r = _capture(monkeypatch, tmp_path, [10.0] * 2900 + [900.0] + [10.0] * 2900, **BG)["res"]
    assert r["low1"] < 60 and r["stutters"] == 1, "a real stutter still counts"


# ── 7: один запис фону на гру ──
def test_game_with_two_exes_is_not_its_own_culprit(lib):
    procs = {"arc.exe": (55, 6000, 1, 95), "arclaunch.exe": (9, 1600, 0, 0), "chrome.exe": (6, 1000, 0, 0)}
    rec = PM.Recorder("arclaunch.exe")
    rec.samples = [dict(procs=procs, t=i * 2, net_kbs=None) for i in range(1, 60)]
    assert [p["name"] for p in rec.finish()["processes"]] == ["chrome.exe"]
    old = PM.analyze([dict(procs=procs, t=2, net_kbs=None)], "arclaunch.exe")  # запис до виправлення
    assert [p["name"] for p in GR._culprits(old, {"arc.exe", "arclaunch.exe"})] == ["chrome.exe"]


# ── 9: зупинене до зміни застосування — не «збережено» ──
def test_cancelled_gpu_preference_is_a_failure(lib):
    lib.setattr(E, "apply_tweaks", lambda items, log, **k: {"ok": 0, "fail": 0, "partial": 0, "cancelled": True})
    r = GP._sync_gpu(GP.sane_game(GAME), dict(GP.DEFAULT, gpu="high"), lambda *_: None)
    assert r["fail"] == 1


WINDOW = r"""
import sys, json, time, threading
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN, E.DRY_RUN = False, True
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtCore import QTimer
import features as F, library as LB, gameprof as GP, ui_kit as UK
import optimizer as O
QDialog.exec = lambda s, *a, **k: 0
now = int(time.time())
def game(n, exes):
    d = "D:\\G\\" + n
    return dict(key=d.lower(), name=n, dir=d, exes=exes, main=d + "\\" + exes[0], store="steam", appid="")
G = [game("Arc", ["arc.exe", "arclaunch.exe"]), game("Mafia", ["mafia.exe"])]
F.CFG["library"] = dict(games=G, ts=now, v=LB.LIBRARY_V, fps=True)
F.CFG["motion"] = False; F.CFG["snow"] = False; F.CFG["first_run"] = False; F.CFG["onboarded"] = True
F.CFG["close_to_tray"] = False; F.CFG["theme"] = "dark"; F.CFG["pm_auto"] = True
app = QApplication([])
O.apply_theme(app)
def spin(ms):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end: app.processEvents(); time.sleep(.002)
def idle():
    while m._workers: spin(20)
m = O.Main(); m.show(); m.bg_timer.stop()
R = {}
m.detect(); m.go("library"); hw_was = m.hw
p = m.pages["library"]
# 10: гру вибрано до того, як залізо визначилося
p.select(G[0])
R["vib_before"] = p.prof.rows["vibrance"].isHidden()
idle(); spin(50); idle()
hw = dict(m.hw, nvidia=True); m.hw = hw
for k, sync in m.HW_SYNC:
    if k == "library": sync(p, m)
R["vib_after"] = p.prof.rows["vibrance"].isHidden()
idle()
# 8: тло панелі після зміни теми
UK.set_theme("light", app); spin(50)
c = UK.qc("surf", 150)
css = p.prof.styleSheet()
R["panel"] = f"rgba({c.red()},{c.green()},{c.blue()},{c.alpha()})" in css and UK.T["line2"] in css
# 11: гра зникла зі списку; сховані пошуком картки не лишаються
from pages_library import GameTile
import PyQt6.QtCore as C
p.find.setText(""); p.show_games(G); p.find.setText("maf"); p.show_games(G); p.find.setText("")
app.sendPostedEvents(None, C.QEvent.Type.DeferredDelete)
R["tiles"] = len(p.findChildren(GameTile))
p.find.setText(""); p.select(G[0]); p.show_games(G[1:])
R["gone"] = [p.sel is None, p.det.isHidden()]
p.show_games(G); idle()
# 7: два exe однієї гри — один запис
t = m.tracker
def tick(run):
    m._pm_sessions(t.tick(run))
tick({"arclaunch.exe"}); tick({"arclaunch.exe", "arc.exe"})
R["recs"] = [(sorted(getattr(r, "exes", ())), r.game) for r in m.pm_rec.values()]
tick({"arc.exe"}); R["still"] = len(m.pm_rec)
tick(set()); R["closed"] = len(m.pm_rec)
# 4: іде вікно виконання — фоновий запис не починається
import fpstest as FT
starts = []
FT.capture = lambda *a, **k: starts.append(a[0]) or {}
FT.find_presentmon = lambda: "pm.exe"
O.GSV.weak_cpu = lambda: False
LB.fps_due = lambda *a, **k: False
m._library_tick({"arc.exe"}); spin(50); idle()  # старт гри запускає свої дії — чекаємо їх
LB.fps_due = lambda *a, **k: True
go = threading.Event()
dlg = O.RunDialog(p, "x", lambda log, prog: go.wait(20) and {})
m._library_tick({"arc.exe"}); idle(); R["during"] = list(starts)
go.set(); dlg.worker.wait(); spin(50)
m._library_tick({"arc.exe"}); idle(); R["after"] = list(starts)
m._library_tick(set()); idle()
# 9, 12: вихід у межах паузи автозбереження, поки служба звуку перезапускається
p.select(G[0]); idle()
GP.gpu_paths = lambda g: [g["main"]]
seen = {}
stop = E.stop_all
def stop_all():
    seen["saved"] = [GP.profile(G[0])["gpu"], E.JOURNAL.has(GP.gpu_id(G[0]["main"])), len(p.prof._todo)]
    stop()
E.stop_all = stop_all
applied = []
real_apply = E.apply_tweaks
def ap(items, log, *a, **k):
    r = real_apply(items, log, *a, **k); applied.append(r); return r
E.apply_tweaks = ap
cb, vals = p.prof.boxes["gpu"]; cb.setCurrentIndex(vals.index("high")); p.prof._edited()
import soundengine as SE
SE.RESTARTING = threading.Event(); SE.RESTARTING.set()
threading.Timer(1.2, SE.RESTARTING.clear).start()
asks = []
O.Ask.ask = staticmethod(lambda *a, **k: asks.append(1) or True)
app.quit = lambda: None
t0 = time.monotonic(); m.quit_app()
R.update(saved=seen["saved"], ok=[r["ok"] + r["already"] for r in applied],
         cancelled=[bool(r.get("cancelled")) for r in applied],
         waited=time.monotonic() - t0 > 1.0, restarting=SE.RESTARTING.is_set(), asks=len(asks))
print("RESULT " + json.dumps(R), flush=True)
import os
os._exit(0)
"""


def test_window_flows():
    if not has_qt():
        skip("PyQt6 is not installed")
    p = subprocess.run([sys.executable, "-c", WINDOW], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=100)
    out = p.stdout.decode("utf-8", "replace")
    assert "RESULT " in out, (out + p.stderr.decode("utf-8", "replace"))[-3000:]
    r = json.loads(out.split("RESULT ", 1)[1].splitlines()[0])
    assert not r["vib_after"], r
    assert r["panel"], "10: panel background follows the theme"
    assert r["tiles"] == 2 and r["gone"] == [True, True], r
    assert r["recs"] == [[["arc.exe", "arclaunch.exe"], "arc.exe"]] and r["still"] == 1 and r["closed"] == 0, r
    assert r["during"] == [] and r["after"] == ["arc.exe"], r
    assert r["saved"][0] == "high" and r["saved"][2] == 0 and r["ok"] == [1] and r["cancelled"] == [False], r
    assert r["waited"] and not r["restarting"] and r["asks"] == 0, r
