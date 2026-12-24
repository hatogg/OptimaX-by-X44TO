"""Нічний аудит 7.9.0, інтерфейс: гонки фонових відповідей, «готово» після збою, обрізані тексти, хибні кольори."""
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


def test_game_readiness_button_and_late_preset_answer():
    """Повернулися на сторінку, поки перевірка йде, — кнопка не лишається «Працює…»; причина збою встановлення зникає
    після наступної перевірки; старіша відповідь пошуку пресетів не показує колишній упор."""
    r = run("""
from pages_gameready import GameReadyPage
p = GameReadyPage(main)
text = p.btn.text()
res = {"rows": [], "checks": [], "ts": 0}
p.check(); p.check()
n = len(main.queue)
while main.queue:
    main.queue.pop(0)[2](dict(res))
btn = [p.btn.text() == text, p.btn.isEnabled()]
p._installed({"why": "WHY-TEXT"})
main.queue.pop(0)[2](dict(res))
labels = lambda: [w.text() for i in range(p.rt_box.count()) if hasattr(w := p.rt_box.itemAt(i).widget(), "text")]
first = labels()
p.check(); main.queue.pop(0)[2](dict(res))
second = labels()
row = lambda m: dict(rows=[dict(gid="cs2", n=1, mode=m, lim=False, name=m, ue=False)], low=False, mb=0, hz=0, cap=0)
from pages_gameready import PresetsCard
from ui_kit import vbox
host = QWidget()
p = PresetsCard(main, vbox(host))
p.scan_presets(); p.scan_presets()
old, new = main.queue[-2:]
new[2](row("comp")); old[2](row("fps"))
out(parallel=n, btn=btn, first=first, second=second, shown=p.gp_meta["rows"][0]["mode"])
""")
    assert r["parallel"] == 1 and r["btn"] == [True, True], r
    assert r["first"] == ["WHY-TEXT"] and r["second"] == [], r
    assert r["shown"] == "comp", r


def test_interrupts_unreadable_cpu_is_not_few_cores():
    r = run("""
import hardware as H
from pages_devctl import IrqPanel
from PyQt6.QtWidgets import QLabel, QMenu
p = IrqPanel(main)
p.open()
main.queue.pop(0)[2]({"error": "x"})
bad = [w.text() for w in p.findChildren(QLabel)]
p.ctl.load_msi()
main.queue.pop(0)[2]({"devs": H.msi_devices(), "cpus": H.irq_cpus()})
row = next(r for r in p.ctl.msi_rows if getattr(r, "pick", None))
def rebuild(m, *_a):  # перелік перечитався, поки меню відкрите
    p.ctl._fill_msi({"devs": H.msi_devices(), "cpus": H.irq_cpus()})
    from PyQt6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
QMenu.exec = rebuild
try:
    p.ctl.pick_menu(row); err = ""
except RuntimeError as e:
    err = str(e)
out(few=tr("v79.sh_few", n=H.IRQ_SHOOTER_CORES) in bad, err=err, rows=len(p.ctl.msi_rows))
""")
    assert not r["few"], "перелік не прочитався — не «менше 6 ядер»"
    assert not r["err"], r
    assert r["rows"] > 0


def test_failures_are_not_reported_as_success_or_silence():
    r = run("""
import pages_tools as PT
b = PT.BackupPage(main)
b._baseline_checked({"error": "boom"})
base = main.toasts[-1:]
E.IS_WIN = True
import power as PW
PW.rates = lambda: []
PW.current_rate = lambda: 60
lp = PT.LaptopPage(main)
main.queue.clear(); main.toasts.clear()
lp.full_report()
main.queue.pop(0)[2]("C:/no/such/report.html")
out(base=base, report=main.toasts)
""")
    assert r["base"] and r["base"][0][0] == "bad", r
    assert r["report"] and r["report"][0][0] == "bad", r


def test_schedule_changes_go_one_by_one_and_last_wins():
    r = run("""
import guard as G
import pages_tools as PT
calls = []
G.set_schedule = lambda on, day, hour, log=None: calls.append([on, day, hour]) or True
s = PT.SettingsPage(main)
s.sw_sched.set_quiet(True)
main.queue.clear()
for h in (13, 14, 15):
    s.hour.setValue(h)
together = len(main.queue)
while main.queue:
    _t, job, fin = main.queue.pop(0)
    fin(job(print, None))
s.on_show()
main.queue.pop(0)[2]({"error": "x"})
out(together=together, calls=calls, auto=s.sw_autostart.isChecked())
""")
    assert r["together"] == 1, "задачу планувальника змінює лише одна дія"
    assert [c[2] for c in r["calls"]] == [13, 15] and all(c[0] for c in r["calls"]), r
    assert not r["auto"], "збій запиту — не «увімкнено»"


def test_colors_and_disabled_rows():
    """Довідка — нейтральна крапка; легенда блоку реклами — кольорів графіка; встановлену програму не вибрати кліком."""
    r = run("""
import pages_life as PL
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QFrame, QLabel
T = UK.T
row = PL.row(PL.FZ_LEVEL["unknown"], "t")
dot = next(w.styleSheet() for w in row.findChildren(QLabel) if "background" in w.styleSheet())
from pages_lab import AdblockPage
a = AdblockPage(main, embedded=True)
leg = [w.styleSheet() for w in a.chart_card.findChildren(QFrame) if w.width() == 10 and "background" in w.styleSheet()]
from pages_extra import PickRow
def click(p):
    c = QPointF(p.rect().center())
    ev = QMouseEvent(QEvent.Type.MouseButtonRelease, c, c, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton,
                     Qt.KeyboardModifier.NoModifier)
    p.mouseReleaseEvent(ev)
    return p.check.isChecked()
p = PickRow("a", "b")
free = click(p)
p.check.setChecked(False); p.check.setEnabled(False)
out(dot=T["acc2"] in dot and T["acc"] + ";" not in dot, legend=[T["line3"] in leg[0], T["acc"] + ";" in leg[1]],
    free=free, installed=click(p))
""")
    assert r["dot"] and r["legend"] == [True, True], r
    assert r["free"] and not r["installed"], r


def test_long_titles_are_cut_with_the_real_font():
    r = run("""
import pages_library as PL
import pages_mouse as PM
from PyQt6.QtWidgets import QLabel
name = "Grand Theft Auto: San Andreas - The Definitive Edition"
t = PL.GameTile(dict(name=name, key="k", exes=["a.exe"], store="steam", appid=""))
lb = next(w for w in t.findChildren(QLabel) if w.text().startswith("Grand"))
m = UK.label("", "h2")
PM._elide(m, name, 200)
for w in (t, m):
    w.show()
app.processEvents()
out(tile=[lb.sizeHint().width(), PL.TILE_W], mouse=[m.sizeHint().width(), 200], cut=lb.text())
""")
    assert "…" in r["cut"]
    assert r["tile"][0] <= r["tile"][1] and r["mouse"][0] <= r["mouse"][1], r


def test_games_header_fits_a_narrow_page():
    r = run("""
import pages_tools as PT
g = PT.GamesPage(main)
g.resize(1000, 700); g.show(); app.processEvents()
narrow, w1 = g.hot_l.isHidden(), g.hero.minimumSizeHint().width()
g.resize(1300, 700); app.processEvents()
out(narrow=narrow, wide=not g.hot_l.isHidden(), saved=g.hero.minimumSizeHint().width() - w1)
""")
    assert r["narrow"] and r["wide"] and r["saved"] > 60, r


def test_gpu_section_is_not_hidden_while_card_is_still_changed():
    """Вимкнення розділу «Кулери й андервольт»: іде інша зміна чи карта не скинулась — розділ лишається ввімкненим."""
    r = run("""
import threading
import gputune as GT
import pages_gputune as PG
class Switch:
    def __init__(self): self.on = False
    def blockSignals(self, _b): pass
    def setChecked(self, on): self.on = on
class Page: pass
page = Page(); page.main = main; page.gt = {"run": None}; page.gt_enable = Switch()
class Tuner:
    last_error = "drv"
PG._tuner = lambda: Tuner()
off, restored = [], []
PG._off = lambda p: off.append(1)
GT.SESSION.stop_fans = lambda: None
GT.SESSION.close = lambda: None
ok = {"v": False}
GT.restore_original = lambda cfg, t: restored.append(1) or ok["v"]
F.CFG["gpu_tune"] = {"enabled": True, "active": True}
def turn_off():
    page.gt_enable.on = False
    PG._set_enabled(page, False)
    return [page.gt_enable.on, len(off), len(restored), GT.enabled(F.CFG)]
ready, go = threading.Event(), threading.Event()
def hold():
    with E.CHANGE_LOCK:
        ready.set(); go.wait(20)
th = threading.Thread(target=hold); th.start(); ready.wait(20)
busy = turn_off()
go.set(); th.join()
fail = turn_off()
ok["v"] = True
done = turn_off()
free = E.CHANGE_LOCK.acquire(blocking=False)
out(busy=busy, fail=fail, done=done, toasts=[k for k, _ in main.toasts], free=free)
""")
    assert r["busy"] == [True, 0, 0, True] and r["fail"] == [True, 0, 1, True], r
    assert r["done"] == [False, 1, 2, False] and r["toasts"] == ["warn", "bad"] and r["free"], r


def test_mining_actions_tell_about_failure():
    r = run("""
import pages_mining as PM
class Card:
    main = main
    rows = []
    _busy = PM.MiningCard._busy
    refresh_rows = PM.MiningCard.refresh_rows
c = Card()
for res in ({"undone": 1}, {"fail": 1, "rolled_back": True}, {"error": "x"}, {"busy": True}):
    PM.MiningCard._after(c, res, "Gra")
out(toasts=[k for k, _ in main.toasts])
""")
    assert r["toasts"] == ["bad", "bad", "warn"], r


def test_pixmaps_follow_live_theme():
    r = run("""
import pages_tools as PT
from PyQt6.QtWidgets import QPushButton
h = UK.page_header("a", "b")
back = h.findChild(QPushButton, "pageBack")
g = PT.GameRow({"path": "C:/x/game.exe"}, main)
h.show(); g.show()
corner = lambda: g.av.pixmap().toImage().pixelColor(8, 20).name()
arrow = lambda: back.icon().pixmap(20, 20).toImage()
def ink():
    im = arrow()
    return min((im.pixelColor(x, y) for x in range(im.width()) for y in range(im.height())
                if im.pixelColor(x, y).alpha() > 250), key=lambda c: c.lightness()).name().upper()
UK.set_theme("dark", app); a = [corner(), ink()]
UK.set_theme("light", app); b = [corner(), ink()]
out(a=a, b=b, sub=[UK.THEMES[t]["sub"] for t in ("dark", "light")],
    surf=[UK.THEMES[t]["surf2"].lower() for t in ("dark", "light")])
""")
    assert [r["a"][0], r["b"][0]] == r["surf"], r
    near = [abs(int(x[1:3], 16) - int(y[1:3], 16)) for x, y in zip((r["a"][1], r["b"][1]), r["sub"])]
    assert max(near) <= 3, r  # стрілку масштабовано — відтінок може зсунутися на одиницю


def test_unhobblex_answer_does_not_touch_another_game():
    r = run("""
import pages_library as PL
import unhobblex as UX
class Page:
    pass
seen = []
p = Page(); p.main = main; p.btn_ux = UK.button("x")
p.sync_ux = lambda g: seen.append(g["name"])
p._ux_launch = lambda: seen.append("launch")
E.IS_WIN, E.DRY_RUN = True, False
UX.supported, UX.installed = (lambda g: True), (lambda: False)
PL.Ask.ask = staticmethod(lambda *a, **k: True)
p.sel = {"name": "A"}
PL.LibraryPage.open_unhobblex(p)
p.sel = {"name": "B"}
main.queue.pop(0)[2]({"ok": True})
out(seen=seen)
""")
    assert r["seen"][0] == "B", r


def test_lost_overlay_session_is_announced():
    r = run("""
import overlay_ui as OU
import overlay as OV
import procmon as PM
c = OU.OverlayController(main)
class Stream:
    import threading
    lock = threading.Lock(); recording = [1] * 40
c.stream = Stream()
c.rec = dict(t0=time.time(), samples=[], game="g.exe", recorder=None)
def boom(*a): raise OSError("disk full")
OV.session_report = boom
c.toggle_record(wait=True)
out(toasts=[k for k, _ in main.toasts])
""")
    assert r["toasts"] == ["bad"], r


def test_long_toast_fits_the_window():
    r = run("""
from PyQt6.QtWidgets import QWidget
host = QWidget(); host.resize(900, 600); host.show()
t = UK.Toast(host)
t.show_msg(tr("irq.stale_toast", n=2), "warn"); app.processEvents()
end = t.slide.endValue()
long = [end.x(), end.x() + t.width(), t.text.height() >= t.text.heightForWidth(t.text.width())]
t.show_msg("OK"); app.processEvents()
out(long=long, short=t.width())
""")
    assert r["long"][0] >= 0 and r["long"][1] <= 900 and r["long"][2], r
    assert r["short"] < 200, "коротке повідомлення — як і раніше, за текстом"


def test_texts_lead_to_places_that_exist():
    """«Hardware Center» і «Майнінгова карта» — не пункти меню з 7.6: підказки ведуть у «Інструменти» й «Ігри»."""
    r = run("""
import i18n
keys = ("irq.stale_toast", "mg.guard_fail", "mg.guard_original", "mg.guard_uncap", "fz.a.disk_smart", "fz.a.heat",
        "fz.a.whea", "hc.todo.disk", "ov.no_pm", "pm.toast", "crash.a.disk_check", "pd.disk.do")
out(bad=[k for k in keys for t in i18n.STR[k]
         if "Hardware Center" in t or "Майнінгова карта" in t or "Mining card" in t or "«Залізо»" in t])
""")
    assert not r["bad"], r
