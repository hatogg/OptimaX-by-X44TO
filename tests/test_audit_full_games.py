"""Повний аудит 7.9.0, «ігри»: розумна оптимізація, бібліотека, заміри FPS, профілі, Steam, пресети."""
import csv
import json
import os
import subprocess
import sys
import tempfile

from _util import ROOT, env_for, has_qt, skip
if "engine" not in sys.modules:  # окремий запуск файла: режим перегляду й чиста папка налаштувань
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import engine as E
import features as F
import abtest as AB
import fpstest as FT
import gamepresets as GPR
import gameprof as GP
import gameready as GR
import library as LB
import steamopt as ST


def test_fixed_with_fps_still_lower_is_reverted():
    d = lambda res, avg, low=0.0: {"result": res, "delta": {"avg": avg, "low1": low}}
    assert AB.lean_down(d("fixed", -1.5)) and AB.lean_down(d("fixed", 0.4, -3.0))
    assert not AB.lean_down(d("fixed", -1.0, -2.0)) and not AB.lean_down(d("fixed", 6.0, -3.5))


DIALOG = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E
E.IS_WIN = False
E.DRY_RUN = True
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
import abtest as AB, fpstest as FT, smart_ui as SU, telemetry as TM, ui_kit as UK
from i18n import tr
TM.offer = lambda *a, **k: None
UK.Ask.ask = staticmethod(lambda *a, **k: True)
toasts = []
class Main(QMainWindow):
    pages, checks, _workers, hw = {}, [], set(), {}
    def toast(self, *a): toasts.append(a)
    def __getattr__(self, n): return lambda *a, **k: None
m = Main()
def wait(cond):
    t0 = time.time()
    while not cond() and time.time() - t0 < 20:
        app.processEvents(); time.sleep(0.01)
ids = [t.id for t in E.TWEAKS if t.group in AB.PERF_GROUPS and t.reversible and not t.reboot and not t.custom][:3]
E.apply_tweaks([E.BY_ID[i] for i in ids], lambda *_: None)
ids = [i for i in ids if E.JOURNAL.has(i)]
def dialog(stage):
    s = AB.Session(ids, [], []); s.stage = stage
    d = SU.SmartDialog(m, s); d.started = True
    return d
R = {"n": len(ids)}
# «Зупинити» під час замірів «після»
d = dialog("after"); d._stopped(); wait(lambda: d.finished_ok)
R["stop"] = [d.status.text() == tr("v78.sm_stopped") + " " + tr("v78.sm_unverified", n=len(ids)),
             not d.btn_revert.isHidden()]
# повернення тимчасово відкочених не вдалося
apply, restore = E.apply_tweaks, SU.to_restore
E.apply_tweaks = lambda *a, **k: {"fail": 1, "status": {}}
SU.to_restore = lambda s: ["no_such"]
d = dialog("probe"); d._fail("boom"); wait(lambda: d.finished_ok)
R["restore"] = tr("v78.sm_not_back", n=1) in d.status.text()
E.apply_tweaks, SU.to_restore = apply, restore
# гра не дала кадрів
errs = []
d = dialog("base"); d.s.game = "C:\\g\\g.exe"; d._fail = errs.append; d._game_done({})
R["noframes"] = errs == [tr("fps.no_frames", exe="g.exe")]
# відкат не вдався — не «Відкочено», кнопка лишається
undo = E.undo_ids
E.undo_ids = lambda *a, **k: {"undone": 0, "partial": len(ids)}
d = dialog("done"); d.finished_ok = True; d.btn_revert.show(); toasts.clear(); d.revert_all()
wait(lambda: toasts)
R["undo"] = [toasts[0][-1] == "warn", not d.btn_revert.isHidden()]
E.undo_ids = undo
print("RESULT " + json.dumps(R))
"""


def test_smart_dialog_is_honest_after_stop_and_failures():
    if not has_qt():
        skip("PyQt6 is not installed")
    p = subprocess.run([sys.executable, "-c", DIALOG], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=200)
    out = p.stdout.decode("utf-8", "replace")
    assert "RESULT " in out, out + p.stderr.decode("utf-8", "replace")
    r = json.loads(out.split("RESULT ", 1)[1].splitlines()[0])
    assert r["n"] and r["stop"] == [True, True] and r["restore"] and r["noframes"] and r["undo"] == [True, True], r


def test_library_page_does_not_scan_while_a_game_runs(monkeypatch):
    if not has_qt():
        skip("PyQt6 is not installed")
    code = r"""
import sys
sys.argv = ["x", "--dry-run", "--lang=en"]
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
import library as LB, pages_library as PL
jobs = []
class Tracker: active = {"cs2.exe": 0}
class Main(QMainWindow):
    pages, hw, tracker = {}, {}, Tracker()
    def run_quick(self, *a, **k): jobs.append(a[0])
    def __getattr__(self, n): return lambda *a, **k: None
LB.due = lambda: True
PL.LibraryPage(Main())
print("JOBS", len(jobs))
"""
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=100)
    assert b"JOBS 0" in p.stdout, p.stderr.decode("utf-8", "replace")


def test_background_capture_keeps_the_overlay(monkeypatch):
    import overlay as OV
    seen = []
    monkeypatch.setattr(FT, "_capture", lambda *a: seen.append(OV.PAUSED.is_set()) or {})
    FT.capture("a.exe", 1, print, None, pause_overlay=False)
    FT.capture("a.exe", 1, print, None)
    assert seen == [False, True] and not OV.PAUSED.is_set()


def test_fps_record_keeps_its_profile_mark(monkeypatch):
    F.CFG["game_fps"] = {}
    monkeypatch.setattr(LB, "games", lambda: [{"key": "k", "exes": ["a.exe"]}])
    monkeypatch.setattr(GP.MANAGER, "snap", {"k": 1})
    LB.add_fps("a.exe", {"avg": 100.0})
    monkeypatch.setattr(GP.MANAGER, "snap", {})
    F.CFG["game_profile_hist"] = {}
    assert [r["prof"] for r in GP._bg_rows({"key": "k", "exes": ["a.exe"]})] == [True]


def test_active_keys_do_not_wait_for_sync():
    m = GP.Manager()
    m.active = {"k": {"since": 5}}
    m._publish()
    with m.lock:  # RLock: чужий потік
        import threading
        got = []
        t = threading.Thread(target=lambda: got.append((m.active_keys(), m.since("k"))))
        t.start()
        t.join(5)
    assert got == [({"k"}, 5)]


def test_diag_csv_does_not_mix_swap_chains(tmp_path):
    p = str(tmp_path / "a.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Application", "ProcessID", "SwapChainAddress", "MsBetweenPresents"])
        w.writerows([["Game.exe", "1", "0xA", "7"]] * 50 + [["Game.exe", "2", "0xB", "33"]] * 10)
    assert FT.parse_csv_by_app(p)["game.exe"] == FT.parse_csv(p) and len(FT.parse_csv(p)) == 50


def test_steam_autostart_disabled_by_windows_is_not_done(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "reg_get", lambda p, n: ("REG_BINARY", b"\x03\0\0\0") if "StartupApproved" in p
                        else ("REG_SZ", "steam.exe -silent"))
    monkeypatch.setattr(E.JOURNAL, "has", lambda _i: False)
    assert not ST.autostart()
    assert "error" in ST.set_autostart(True, print)


def test_gta5_msaa8_is_lowered():
    assert GPR.target("<=0", "8", GPR.PRESETS["gta5"].get("range")) == "0"


def test_cod_folder_follows_documents(monkeypatch, tmp_path):
    monkeypatch.setattr(GPR, "docs_roots", lambda: [str(tmp_path)])
    assert os.path.join(str(tmp_path), "Call of Duty", "players") in GPR.cod_roots()


def test_system_managed_pagefile_on_one_drive_is_enough(monkeypatch):
    monkeypatch.setattr(E, "reg_get", lambda *_: ("REG_MULTI_SZ", [r"C:\pagefile.sys 0 0",
                                                                   r"D:\pagefile.sys 1000 2000"]))
    assert GR._pagefile() == (GR.OK, "system")


def test_two_exes_of_one_game_count_once(monkeypatch):
    F.CFG["play"] = {}
    monkeypatch.setattr(LB, "known_exes", lambda: {"ac.exe": "G", "game.exe": "G"})
    t = LB.Tracker()
    t.tick({"ac.exe"}, now=1000)
    for now in range(1100, 4600, 100):  # без пауз: довша за LB.GAP — сон ПК, а не гра
        t.tick({"ac.exe", "game.exe"}, now=now)
    t.tick(set(), now=4600)
    assert LB.play_time(["ac.exe", "game.exe"]) == 3600 and LB.session_count(["ac.exe", "game.exe"]) == 1


def test_damaged_library_record_is_cleaned(monkeypatch):
    F.CFG["library"] = {"games": [{"key": "k", "name": "n", "dir": "d", "exes": ["a.exe", 5, None]}]}
    g = LB.games()[0]
    assert g["exes"] == ["a.exe"] and LB.known_exes()["a.exe"] == "n"


def test_launch_without_cwd(monkeypatch):
    import secfs as SF
    got = []
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(SF, "explorer_exe", lambda: "explorer.exe")
    monkeypatch.setattr(LB.subprocess, "Popen", lambda *a, **k: got.append(k))
    assert LB.launch({"name": "g", "appid": "10", "main": os.path.join("gone", "g.exe")}, print)["ok"]
    assert got == [{}]


def test_library_page_opens_without_store():
    if not has_qt():
        skip("PyQt6 is not installed")
    code = r"""
import sys
sys.argv = ["x", "--dry-run", "--lang=en"]
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
import features as F, library as LB, pages_library as PL
F.CFG["library"] = {"games": [{"key": "k", "name": "n", "dir": "d", "exes": ["a.exe"]}]}
class Main(QMainWindow):
    pages, hw = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
p = PL.LibraryPage(Main())
p.select(LB.games()[0])
print("OK")
"""
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=100)
    assert b"OK" in p.stdout, p.stderr.decode("utf-8", "replace")
