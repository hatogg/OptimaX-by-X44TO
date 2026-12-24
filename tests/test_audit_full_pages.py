"""Повний аудит 7.9.0, сторінки: план без аналізу, відповіді майстра, перегляд після застосування,
чужий текст у підписах, вузьке вікно."""
import json
import os
import subprocess
import sys

import pytest

from _util import ROOT, env_for, has_qt, tail

pytestmark = pytest.mark.skipif(not has_qt(), reason="PyQt6 не встановлено")

PRE = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=uk"]
import optimax_path
import engine as E
E.IS_WIN, E.DRY_RUN = False, True
import features as F
import ui_kit as UK
from i18n import tr
from PyQt6.QtWidgets import QApplication, QWidget
app = QApplication([])
UK.apply_app_theme(app)


class Main(QWidget):
    # фонові дії не виконуються, а чекають у queue: тест сам вирішує, яка відповідь прийде першою
    def __init__(self):
        super().__init__()
        self.hw, self.pages, self.checks, self.queue, self.toasts, self._workers = {}, {}, [], [], [], set()
        self.update_info, self.analysis = None, {}

    def run_quick(self, title, job, busy=None, on_done=None, ok_msg=None, silent=False):
        old = busy.text() if busy else None
        if busy:
            busy.setEnabled(False)
            busy.setText("...")

        def finish(res):
            if busy:
                busy.setEnabled(True)
                busy.setText(old)
            if on_done:
                on_done(res)
        self.queue.append((title, job, finish))

    def toast(self, text, kind="ok"):
        self.toasts.append([kind, text])

    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        return lambda *a, **k: None


main = Main()


def out(**kw):
    print("RESULT " + json.dumps(kw, ensure_ascii=False, default=str))
"""


def run(code: str) -> dict:
    p = subprocess.run([sys.executable, "-c", PRE + code], cwd=ROOT, env=env_for(QT_QPA_PLATFORM="offscreen"),
                       capture_output=True, timeout=120)
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(text)
    return json.loads(line[7:])


HW = r"""
from pages_optimize import OptimizePage
LAPTOP = {"device": "laptop", "laptop": True, "profile": "T"}
main.hw = None
op = OptimizePage(main)
"""


def test_no_plan_before_hardware_analysis():
    r = run(HW + r"""
op.modes.choose("gaming")
modes = op.stack.currentWidget() is op.review
op.set_mode(1)
op.wizard.i = len(op.wizard.steps()) - 1
op.wizard.render()
op.wizard.next()
wizard = op.stack.currentWidget() is op.review
op.set_mode(2)
op.expert.apply_profile("M")
picked = op.expert.selected()
main.hw = LAPTOP
op.set_mode(0)
op.modes.choose("gaming")
out(modes=modes, wizard=wizard, picked=picked, toasts=[k for k, _ in main.toasts],
    after=op.stack.currentWidget() is op.review)
""")
    assert r == {"modes": False, "wizard": False, "picked": [], "toasts": ["warn"] * 3, "after": True}


def test_wizard_keeps_answers():
    r = run(HW + r"""
op.set_mode(1)
wz = op.wizard
wz.pick("usage", "work", False)
wz.i = 2
wz.render()
main.hw = LAPTOP
op.set_hw(LAPTOP)  # аналіз закінчився посеред майстра
mid = [wz.i, wz.ans["usage"], wz.ans["device"]]
wz.i = len(wz.steps()) - 1
wz.render()
wz.next()
in_review = op.stack.currentWidget() is op.review
op.back_from_review()
out(mid=mid, in_review=in_review, back=[op.stack.currentWidget() is wz, wz.ans["usage"], wz.i == len(wz.steps()) - 1])
""")
    assert r == {"mid": [2, "work", "laptop"], "in_review": True, "back": [True, "work", True]}


def test_review_shows_applied_changes_after_apply():
    r = run(HW + r"""
applied = set()
E.probe = lambda t: t.id in applied
ids = [t.id for t in E.TWEAKS if t.reversible][:3]
main.hw = LAPTOP
op.show_review(ids, "modes")
rv = op.review
for row in rv.rows:
    row.sw.setChecked(True)
rv.rows[2].sw.setChecked(False)
applied.add(ids[0])
op.refresh()
out(done=[x.done for x in rv.rows], selected=rv.selected() == [ids[1]])
""")
    assert r == {"done": [True, False, False], "selected": True}


def test_startup_toggle_after_list_was_reloaded():
    r = run(r"""
from PyQt6.QtCore import QEvent
from pages_tools import StartupPage
p = StartupPage(main)
items = [{"name": "App", "src": "x", "cmd": "a.exe", "enabled": True}]
p._fill(items)
row = p.rows[0]
p.toggle(row, False)
done = main.queue[-1][2]
p._fill([dict(items[0])])  # «Оновити», поки зміна ще йде
app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
n = len(main.queue)
done({"ok": True})
out(reloaded=len(main.queue) - n)
""")
    assert r == {"reloaded": 1}


def test_foreign_text_is_not_html():
    r = run(r"""
from PyQt6.QtCore import Qt
evil = '<img src="//10.0.0.5/a">'
par = QWidget()
toast = UK.Toast(par)
toast.show_msg(evil)
w = [UK.label(evil), UK.badge(evil), toast.text]
tip = UK.tip_text(evil)
out(plain=[x.textFormat() == Qt.TextFormat.PlainText and x.text() == evil for x in w],
    tip="<img" not in tip and "&lt;img" in tip, simple=UK.tip_text("C:/Games/a.exe"))
""")
    assert r == {"plain": [True, True, True], "tip": True, "simple": "C:/Games/a.exe"}


def test_narrow_window_stacks_columns_and_keeps_short_labels():
    r = run(r"""
def part():
    w = QWidget()
    w.setMinimumWidth(400)
    return w
host = QWidget()  # вікно верхнього рівня саме не дало б звузити себе нижче мінімуму
c = UK.Columns([part(), part()])
c.setParent(host)
host.show()

seen = []
for width in (900, 500):
    c.resize(width, 300)
    app.processEvents()
    seen.append(c.box.direction().name)
s = UK.Segmented(["Свій", "Мінімальна затримка", "Стабільний frametime"], shrink=True)
s.setParent(host)
s.show()
s.resize(s.sizeHint().width() - 80, s.sizeHint().height())
app.processEvents()
out(seen=seen, least=c.minimumSizeHint().width(), first=s.btns[0].text(), cut=s.btns[1].text() != s.btns[1].full)
""")
    assert r == {"seen": ["LeftToRight", "TopToBottom"], "least": 400, "first": "Свій", "cut": True}


def test_long_dialogs_fit_the_screen():
    r = run(r"""
room = app.primaryScreen().availableGeometry()
a = UK.Ask(main, "t", "\n".join(f"• {i}" for i in range(100)), "ok", False)
a.show()
app.processEvents()
d = UK.RunDialog(main, "t", lambda log, p: None)
size = [d.width() <= room.width(), d.height() <= room.height()]
d.worker.wait()
out(ask=a.height() <= room.height(), run=size)
""")
    assert r == {"ask": True, "run": [True, True]}


def test_server_check_after_list_was_rebuilt():
    r = run(r"""
from PyQt6 import sip
from PyQt6.QtWidgets import QLabel, QPushButton
from pages_extra import NetworkPage
val, btn = QLabel(), QPushButton()
NetworkPage.check_server(type("P", (), {"main": main})(), {}, val, btn)
done = main.queue[-1][2]
done({"error": "addr"})
sip.delete(val)
done({"ms": 20, "ok": 5, "sent": 5})
out(toasts=[k for k, _ in main.toasts])
""")
    assert r == {"toasts": ["bad"]}


def test_dashboard_is_idle_behind_a_game():
    r = run(r"""
import hardware as H
from pages_optimize import HomePage
calls = []
H.sys_stats = lambda: calls.append(1) or {}
F.GameBooster.active = property(lambda self: True)


class Win:
    def isMinimized(self):
        return False

    def isActiveWindow(self):
        return False


HomePage.tick(type("P", (), {"window": lambda self: Win()})())
out(calls=len(calls))
""")
    assert r == {"calls": 0}


def test_game_mode_header_names_the_running_game():
    """Режим увімкнули кнопкою, а гру запустили потім — у шапці була «—» замість назви."""
    r = run(r"""
import types
from pages_tools import GamesPage
main.tracker = types.SimpleNamespace(active={})
page = GamesPage(main)
seen = []
page.hero.set_state = lambda on, ts, game: seen.append(game)
F.CFG["booster_state"] = {"ts": 1, "game": ""}
page.update_state()
main.tracker.active = {"mafiadefinitiveedition.exe": 0}
page.update_state()
F.CFG["booster_state"] = None
page.update_state()
out(seen=seen)
""")
    assert r["seen"] == ["", "Mafiadefinitiveedition", ""], r
