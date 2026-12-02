"""7.4: виправлення за аудитом перед випуском 7.4.0-beta.1 — кожен знайдений сценарій як тест."""
from _util import run_script, tail


def test_mice_atk_rollback_only_same_mouse_and_valid_snapshot():
    code, out, r = run_script("audit740_mice.py")
    assert code == 0 and r, tail(out)
    # непридатний знімок — миша не змінена, «не вдалося», у журналі нічого
    assert (r["bad_ok"], r["bad_fail"], r["bad_journal"], r["bad_dpi"]) == (0, 1, False, 800), r
    # знімок знає, яка це миша
    assert r["a_ok"] == 1 and r["rec_has_id"] and r["rec_valid"], r
    # інша миша на приймачі: відкат і зміна відмовляють, у її пам'ять — жодного запису, запис лишається
    assert (r["swap_undone"], r["swap_partial"], r["swap_writes"], r["swap_kept"]) == (0, 1, 0, True), r
    assert (r["swap_change_ok"], r["swap_change_writes"]) == (0, 0), r
    # та сама миша повернулася — відкат проходить
    assert (r["back_undone"], r["back_dpi"]) == (1, 800), r
    # скан і зміна — по черзі
    assert r["change_locked"] >= 1 and r["scan_locked"] > r["change_locked"], r


def test_prio_all_with_my_games_and_user_rollback():
    code, out, r = run_script("audit740_prio.py")
    assert code == 0 and r, tail(out)
    assert (r["sync1_added"], r["sync1_val"]) == (2, 3), r
    # «Мої ігри» перебирають значення: запис «усім іграм» відкочено, значення стоїть, повторна синхронізація не чіпає
    assert (r["handover_gameprio"], r["handover_mine"], r["handover_val"]) == (False, True, 3), r
    assert (r["resync_val"], r["resync_mine"]) == (3, True), r
    # «Мої ігри» вимкнули — значення під журналом «усім іграм», нічого поза журналом
    assert r["mine_off_val"] is None and (r["back_val"], r["back_journal"]) == (3, True), r
    # відкат користувача не повертається; увімкнули наново — повертається
    assert r["user_undo_readded"] is False and r["reenable_readded"] is True, r
    assert (r["off_removed"], r["off_ok"], r["off_left"]) == (2, 1, []), r
    assert r["filter"] == {"java.exe": False, "javaw.exe": False, "wallpaper64.exe": False, "steam.exe": False,
                           "msmpeng.exe": False, "eldenring.exe": True}, r
    assert r["steam"] == ["G0"], r


BALANCER = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
import monitor as M
E.IS_WIN, E.DRY_RUN = True, False
PRIO, CT, SET = {}, {}, []
M._get_priority = lambda pid: PRIO.get(pid, 0)
def setp(pid, cls):
    SET.append((pid, cls)); PRIO[pid] = cls; return True
M._set_priority = setp
M._proc_times = lambda pid: (CT[pid], 0) if pid in CT else None
M._set_eco = lambda pid, on: True
b = M.Balancer(store=lambda v: None)
for pid in (10, 11):
    PRIO[pid], CT[pid] = M.BELOW_NORMAL, 1000 + pid
    b.lowered[pid] = ("app%d.exe" % pid, 0x20, 0, 1000 + pid, False)
PRIO[11] = 0x80  # користувач сам поставив HIGH у диспетчері завдань
b.restore_all(lambda *a: None)
print("RESULT " + json.dumps({"p10": PRIO[10], "p11": PRIO[11], "sets": SET}))
"""


def test_balancer_keeps_priority_user_changed():
    import json
    import subprocess
    import sys

    from _util import ROOT, env_for
    p = subprocess.run([sys.executable, "-c", BALANCER], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    assert r["p10"] == 0x20 and r["p11"] == 0x80 and r["sets"] == [[10, 0x20]], r


WHATSNEW_TG = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import engine as E
E.IS_WIN = False
import pages_life as PL, secfs as SF, ui_kit as UK, whatsnew as WN
opened, shown = [], []
SF.open_external = lambda t: opened.append(t) or True
R = {}
for answer in (1, 0):
    UK.Ask.exec = lambda self, a=answer: shown.append((self.windowTitle(), [b.text() for b in
                                                        self.findChildren(UK.QPushButton)])) or a
    PL.show_whats_new(None, E.VERSION)
R["opened"], R["buttons"] = opened, shown[0][1]
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_whats_new_invites_to_telegram():
    """7.4.2: після оновлення — кнопка «Підписатися в Telegram»; канал відкривається лише за нею, адреса — стала."""
    import json
    import subprocess
    import sys

    from _util import ROOT, env_for, has_qt, skip
    if not has_qt():
        skip("PyQt6 не встановлено")
    p = subprocess.run([sys.executable, "-c", WHATSNEW_TG], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    assert r["opened"] == ["https://t.me/OptimaX_by_X44TO"], "відкрито один раз — лише коли натиснули кнопку"
    assert "Підписатися в Telegram" in r["buttons"] and "Закрити" in r["buttons"]
