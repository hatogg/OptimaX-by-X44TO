"""Нічний аудит 7.9: режим гри, профілі, «Еко», розумна оптимізація. Команди Windows не виконуються."""
import json
import os
import subprocess
import sys
import tempfile
import threading

import pytest

from _util import APP_FILES, ROOT, env_for, has_qt, skip, tail  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:  # окремий запуск файла: режим перегляду й чиста папка налаштувань
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import abtest as AB
import ecomode as ECO
import engine as E
import features as F
import gameprof as GP
import gamescene as GS


def quiet(*_a):
    return None


@pytest.fixture
def boost(monkeypatch, tmp_path):
    """Чисті налаштування й журнал; у режимі гри ввімкнено лише схему живлення."""
    c = F.Config(str(tmp_path / "settings.json"))
    c["booster"] = dict(c["booster"], services=False, kill=False, purge=False, timer=False, dnd=False, bg_low=False)
    monkeypatch.setattr(F, "CFG", c)
    monkeypatch.setattr(F.BOOSTER, "cfg", c)
    monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / "back.json")))
    monkeypatch.setattr(E, "admin_dir", lambda *_a: str(tmp_path))
    monkeypatch.setitem(F.HW_HINT, "laptop", False)
    monkeypatch.setitem(F.HW_HINT, "amd_cpu", False)
    return c


def start_meanwhile(seen: list, threads: list, tid: str):
    """Підміна E.apply_tweaks: поки зміна застосовується, фоновий такт вмикає режим гри з іншого потоку."""
    def apply(_items, _log, *_a, **_k):
        t = threading.Thread(target=lambda: F.BOOSTER.start(quiet, auto=True))
        t.start()
        threads.append(t)
        t.join(0.5)
        seen.append(F.BOOSTER.active)  # режим гри не має втрутитися, поки запису в журналі ще немає
        E.JOURNAL.put(tid, [{"t": "cmd", "c": "x"}])
        return {"ok": 1, "fail": 0, "partial": 0}
    return apply


def test_game_mode_waits_while_eco_is_being_enabled(boost, monkeypatch):
    seen, threads = [], []
    boost["eco"] = dict(boost["eco"], gpu_limit=False, hz60=False)
    monkeypatch.setattr(E, "apply_tweaks", start_meanwhile(seen, threads, F.ECO_ID))
    assert ECO.enable(boost, quiet)["eco"] is True
    threads[0].join(5)
    assert seen == [False]
    assert F.BOOSTER.active and boost["booster_state"]["plan"] is None, "у «Еко» схему не міняє"


def test_game_mode_waits_while_profile_switches_the_plan(boost, monkeypatch):
    seen, threads = [], []
    monkeypatch.setattr(E, "apply_tweaks", start_meanwhile(seen, threads, GP.POWER_ID))
    m = GP.Manager()
    m.active = {"g": {"power": "high"}}
    m._sync_power(quiet, {"ok": 0, "fail": 0})
    threads[0].join(5)
    assert seen == [False]
    assert boost["booster_state"]["plan"] is None, "схему вже тримає профіль — початкову пам'ятає лише він"


# ───────── потоки гри ─────────
def test_threads_edited_or_removed_mid_game_are_given_back(boost, monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", False)  # маски — у пам'яті (_DEMO_AFF), і на Windows
    game = dict(key="g", name="G", dir="C:\\Games\\G", exes=["g.exe"], main="C:\\Games\\G\\g.exe")
    prof = dict(GP.DEFAULT, threads="no_cpu0")
    w = {"g": (game, prof)}
    full = GP._all_mask()
    monkeypatch.setattr(GP, "watched", lambda: dict(w))
    monkeypatch.setattr(GP, "_procs", lambda: [(77, "g.exe")])
    monkeypatch.setattr(GP, "_DEMO_AFF", {})
    monkeypatch.setattr(GP.GS, "SCENE", GS.Scenes())
    m = GP.Manager()
    m.ready = True
    m.sync(quiet)
    assert GP._DEMO_AFF[77] == full & ~1
    w["g"] = (game, dict(prof, threads="keep", prio="high"))
    m.sync(quiet)
    assert GP._DEMO_AFF[77] == full, "«не змінювати» посеред гри — знову всі процесори"
    w["g"] = (game, prof)
    m.sync(quiet)
    assert GP._DEMO_AFF[77] == full & ~1
    w.clear()  # профіль прибрали, гра ще працює
    m.sync(quiet)
    assert GP._DEMO_AFF[77] == full


# ───────── сценарії після аварії ─────────
def test_failed_recovery_is_not_forgotten_by_the_next_game(boost, monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", False)  # екран — у пам'яті (_DEMO), і на Windows
    import vibrance as VB
    screen = {"cur": 63, "min": -63, "max": 63, "default": 0}
    monkeypatch.setattr(VB, "_DEMO", {0: screen})
    GS.write_state({"vivid": [[0, 13, 63]], "ts": 1})  # OptimaX впала посеред гри: було 13, лишилось 63
    real = VB.set_levels
    monkeypatch.setattr(VB, "set_levels", lambda items, back=False: list(items))  # драйвер ще не готовий
    s = GS.Scenes()
    assert s.recover(quiet)["fail"] == 1 and GS.needs_recovery()
    monkeypatch.setattr(VB, "set_levels", real)
    s.sync({"g": {"vivid"}}, quiet, now=0, levels={"g": 100})
    assert screen["cur"] == 63 and GS.load_state()["vivid"] == [[0, 13, 63]], "початкова — та, що до аварії"
    s.sync({}, quiet, now=100)
    s.sync({}, quiet, now=200)
    assert screen["cur"] == 13 and GS.load_state() is None


# ───────── розумна оптимізація ─────────
def smart(harm: dict, live, boot=()):
    """Сесія на рівних замірах: harm — {зміна: частка втраченого FPS}."""
    s, on = AB.Session(list(live), list(boot), []), set()
    for _ in range(300):
        a = s.next()
        if a["do"] == "done":
            return s
        if a["do"] == "measure":
            f = 100.0
            for i in on:
                f *= 1 - harm.get(i, 0)
            s.feed({"avg": f, "low1": f * 0.7})
        elif a["do"] == "apply":
            on |= set(a["ids"])
            s.ok(applied=sorted(on))
        else:
            on -= set(a.get("ids", []))
            s.ok()
    raise AssertionError("session did not finish")


def test_one_culprit_removed_but_fps_still_lower_is_worse():
    live = [f"t{i}" for i in range(6)]
    s = smart({"t2": 0.15, "b0": 0.20}, live, ["b0"])
    sm = s.summary()
    assert sm["removed"] == ["t2"] and sm["delta"]["avg"] == -20.0
    assert sm["result"] == "unexplained", "−20% — це не «шкідливі прибрано»"
    assert smart({"t2": 0.15}, live, ["b0"]).result == "fixed"


DIALOG = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E
E.IS_WIN = False
E.DRY_RUN = True
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
import abtest as AB, features as F, power as PW, smart_ui as SU, telemetry as TM
TM.offer = lambda *a, **k: None
class Main(QMainWindow):
    pages, checks, _workers, hw = {}, [], set(), {"laptop": True}
    def __getattr__(self, n): return lambda *a, **k: None
m = Main()
R = {}
# зміну, яку не вдалося тимчасово відкотити, прибрали з пошуку (skipped), але вона діє
ids = [t.id for t in E.TWEAKS if t.group in AB.PERF_GROUPS and t.reversible and not t.reboot and not t.custom][:3]
E.apply_tweaks([E.BY_ID[i] for i in ids], lambda *_: None)
ids = [i for i in ids if E.JOURNAL.has(i)]
s = AB.Session(ids, [], [])
s.exclude(ids[:1])
s.base = [dict(avg=100.0, low1=80.0)] * 3
s.after = [dict(avg=80.0, low1=60.0)] * 3
s.final = AB.mean_metric(s.after); s.result, s.stage = "unexplained", "done"
d = SU.SmartDialog(m, s); d.started = True
d._done()
t0 = time.time()
while not d.finished_ok and time.time() - t0 < 20:
    app.processEvents(); time.sleep(0.01)
R["ids"], R["left"] = len(ids), [i for i in ids if E.JOURNAL.has(i)]
# замір у грі: ноутбук від'єднали від зарядки між замірами
s = AB.Session(["t"], [], [], provider="game", game="C:\\g\\g.exe", laptop=True)
d = SU.SmartDialog(m, s); d.started = True
errs = []
d._fail = errs.append
d.step = lambda: None
for ac in (True, True, False):
    PW._demo["ac"] = ac
    s.next()
    d._game_done({"avg": 100.0, "low1": 70.0})
R["fed"], R["errs"], R["power"] = len(s.base), errs == [E.tr("sm.power_changed")], s.power
print("RESULT " + json.dumps(R))
"""


def test_dialog_reverts_skipped_and_notices_power_change():
    if not has_qt():
        skip("PyQt6 is not installed")
    p = subprocess.run([sys.executable, "-c", DIALOG], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=200)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    assert r["ids"] == 3 and r["left"] == [], "«зміни продуктивності відкочено» — справді всі"
    assert r["fed"] == 2 and r["errs"] is True and r["power"] == "ac"
