"""7.9 (аудит 2): інтерфейс — вікна запитань, «Очищення», профіль гри, клавіатура, підписи для диктора."""
import json
import os
import re
import subprocess
import sys

import pytest

from _util import ROOT

HEAD = r'''
import os, sys, json, tempfile
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
os.environ["APPDATA"] = os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
import optimax_path
sys.argv = ["x", "--dry-run", "--lang=" + LANG]
import optimizer as O, ui_kit as UK, ui_motion as UM, engine as E, features as F
from PyQt6.QtCore import *; from PyQt6.QtWidgets import *; from PyQt6.QtTest import QTest
from PyQt6.QtCore import qInstallMessageHandler; qInstallMessageHandler(lambda *a: None)
app = QApplication(sys.argv); O.apply_theme(app); UK.MOTION["on"] = False
def pump(ms=60): QTest.qWait(ms)
class M(QWidget):
    """Головне вікно в мініатюрі: сторінки викликають лише це."""
    hw = {}; pages = {}; _workers = set(); tracker = None
    def __init__(self): super().__init__(); self.calls = []
    def run_action(self, a, b): self.calls.append(a.id)
    def run_tweak_once(self, t, b): self.calls.append(t.id)
    def __getattr__(self, n): return lambda *a, **k: None
'''


def run(body, screen="1366x768", lang="uk", tmp=None, demo="gaming"):
    w, h = map(int, screen.split("x"))
    cfg = tmp / f"s{screen}.json"
    cfg.write_text(json.dumps({"screens": [{"name": "s", "x": 0, "y": 0, "width": w, "height": h, "logicalDpi": 96,
                                            "logicalBaseDpi": 96, "dpr": 1}]}))
    env = dict(os.environ, QT_QPA_PLATFORM=f"offscreen:configfile={cfg.name}", OPTIMAX_DEMO=demo)
    r = subprocess.run([sys.executable, "-c", f"ROOT={str(ROOT)!r}; LANG={lang!r}\n" + HEAD + body], env=env, text=True, cwd=tmp,
                       capture_output=True, timeout=100, encoding="utf-8")
    m = re.search(r"^RESULT (.*)$", r.stdout, re.M)
    assert m, r.stdout[-1500:] + r.stderr[-3000:]
    return json.loads(m.group(1))


@pytest.mark.parametrize("screen", ["1024x566", "1280x720", "1366x768", "1536x864", "1920x1080"])
def test_ask_never_clips(tmp_path, screen):
    """Згода на статистику при 1366×768 губила останні рядки: Qt стискає нове вікно до 2/3 екрана."""
    bad = run('''
bad = []; H = app.primaryScreen().availableGeometry().height()
P = "Довге пояснення звичайним текстом, яке переноситься на кілька рядків у вікні. " * 7 + "\\n\\n"
for n in (0, 5, 12, 17, 20, 23, 29, 35, 42, 60):
    text = P + "\\n".join(f"рядок {i}" for i in range(n))
    d = UK.Ask(None, "Назва", text, "OK"); d.show(); pump(5)
    b = next(x for x in d.findChildren(QLabel) if x.text() == text)
    ok = [x for x in d.findChildren(QPushButton)][-1]
    if b.height() + 2 < b.heightForWidth(b.width()) or d.height() > H or ok.geometry().bottom() > d.height():
        bad.append((n, b.height(), b.heightForWidth(b.width()), d.height()))
    d.close()
print("RESULT", json.dumps(bad))''', screen, tmp=tmp_path)
    assert bad == []


def test_cleanup_asks_before_irreversible(tmp_path):
    r = run('''
import pages_tools as PT
asked = []; answer = [False]
PT.Ask.ask = staticmethod(lambda p, t, text, *a: asked.append(text) or answer[0])
m = M(); p = PT.CleanupPage(m); rows = p.findChildren(PT.ActionRow)
for x in rows: x.btn.click()
no = list(m.calls); n = len(asked); m.calls.clear(); answer[0] = True
for x in rows: x.btn.click()
raw = [a for a in asked if "cl.ask" in a]
print("RESULT", json.dumps([no, n, m.calls, raw, list(PT.ASK_FIRST)]))''', tmp=tmp_path)
    no, n, yes, raw, first = r
    assert n == len(first) == 5 and not raw
    assert not set(first) & set(no) and set(first) <= set(yes) and "fu_temp" in no


def test_glass_sheet_keeps_focus(tmp_path):
    r = run('''
w = QWidget(); w.resize(600, 500); v = QVBoxLayout(w); behind = [QPushButton(str(i)) for i in range(4)]
for b in behind: v.addWidget(b)
w.show(); w.activateWindow(); behind[1].setFocus(); pump()
s = UM.GlassSheet(w); a, b = QPushButton("a"), QPushButton("b"); s.body.addWidget(a); s.body.addWidget(b); s.open(); pump()
seq = []
for i in range(5):
    QTest.keyClick(w.focusWidget(), Qt.Key.Key_Tab); seq.append(w.focusWidget().text())
QTest.keyClick(w.focusWidget(), Qt.Key.Key_Backtab); seq.append(w.focusWidget().text())
QTest.keyClick(w.focusWidget(), Qt.Key.Key_Escape); pump(400)
print("RESULT", json.dumps([seq, w.focusWidget() is behind[1]]))''', tmp=tmp_path)
    assert r == [["a", "b", "a", "b", "a", "b"], True]


def test_profile_panel_new_game(tmp_path):
    r = run('''
import pages_gameprof as PG
saved = []
p = PG.ProfilePanel(save=lambda g, pr, done: (saved.append(pr), done()))
g = {"key": "k", "name": "G", "exes": ["g.exe"], "dir": "C:\\\\G"}; p.load(g)
cb, _v = p.boxes["power"]
out = [p.sw_on.isChecked(), p.rows["power"].isEnabled()]
cb.setCurrentIndex(1); cb.activated.emit(1); p._pump()
out += [saved[-1]["enabled"], saved[-1]["power"], p.sw_on.isChecked()]
p.sw_on.click(); p._pump()
out += [saved[-1]["enabled"], p.rows["power"].isEnabled(), p.rows["boost"].isEnabled()]
p.sw_on.click(); p._pump(); out += [saved[-1]["enabled"], saved[-1]["power"], p.rows["power"].isEnabled()]
print("RESULT", json.dumps(out))''', tmp=tmp_path)
    assert r == [False, True, True, "high", True, False, False, False, True, "high", True]


@pytest.mark.parametrize("demo", ["gaming", "old", "laptop"])
@pytest.mark.parametrize("purpose", ["games", "work"])
def test_more_changes_equals_plan(tmp_path, demo, purpose):
    r = run(f'''
import hardware as H, modes as MD, pages_optimize as PO
F.CFG["purpose"] = {purpose!r}
hw = H.detect_hw(); an = H.analyze(hw); ids = PO.plan_left(hw, an)
plan = MD.plan(MD.for_purpose({purpose!r}, hw), hw, applied=list(E.JOURNAL.data["applied"]))["ids"]
axes = PO.perf_axes(hw, an, [], {{}}); rec = set(an["recommended"]); done = rec - set(an["left_ids"]) | set(ids)
plan = [i for i in plan if i in ids or not E.probe(E.BY_ID[i])]  # те, що вже ввімкнено в самій Windows, — не «ще зміна»
real = [(k, len(rec & done) / len(rec) if k == "opt" else v) for k, v in axes if k != "privacy"]
after = PO.score_after(axes, ids, an)
top = PO.perf_score(real + [("privacy", 1.0)])
print("RESULT", json.dumps([ids == plan or [ids, plan], after <= top, len(ids)]))''', tmp=tmp_path, demo=demo)
    assert r[:2] == [True, True] and r[2]


def test_accessible_names(tmp_path):
    r = run('''
import pages_mouse as PM
from pages_optimize import TweakRow
from ui_kit import label, hbox, vbox
out = []
w = QWidget(); v = vbox(w)
def add(*items):
    h = hbox(); v.addLayout(h)
    for x in items: h.addLayout(x) if isinstance(x, QLayout) else h.addWidget(x)
tv = vbox(); tv.addWidget(label("Друга", "rowTitle")); tv.addWidget(label("опис", "desc"))
a, b, spin, spin2 = UK.Switch(), UK.Switch(), QSpinBox(), QSpinBox()
add(label("Перша", "rowTitle"), a); add(b, tv); add(label("Диск"), spin, label("Мережа"), spin2)
g = QGridLayout(); cb = QComboBox(); g.addWidget(label("Гра"), 0, 0); g.addWidget(cb, 0, 1); v.addLayout(g)
own = UK.Check(); own.setAccessibleName("Своє"); add(label("Чуже"), own)
alone = UK.Switch(); v.addWidget(alone)
sa = UK.scroller(w); sa.show(); pump()
out.append([x.accessibleName() for x in (a, b, spin, spin2, cb, own, alone)])
t = E.TWEAKS[0]; out.append(TweakRow(t).sw.accessibleName() == t.title)
c = UK.OptionCard("Т", "О"); out.append([c.accessibleName(), c.accessibleDescription()])
out.append(bool(UK.ProfileCard(E.PROFILES[0]).accessibleName()))
head = UK.page_header("a", "b"); out.append(bool(head.findChild(QPushButton, "pageBack").accessibleName()))
hit = []; row = PM.DeviceRow("Миша", "1К", QWidget(), False, lambda: hit.append(1))
QTest.keyClick(row, Qt.Key.Key_Return); pump(); out.append([hit, row.accessibleName(), row.focusPolicy().name])
picked = []; bars = PM.RateBars((125, 500, 1000), 1000, picked.append)
for k in (Qt.Key.Key_Return, Qt.Key.Key_Left, Qt.Key.Key_Space): QTest.keyClick(bars, k)
ro = PM.RateBars((125, 500), 125); QTest.keyClick(ro, Qt.Key.Key_Right); QTest.keyClick(ro, Qt.Key.Key_Return)
out.append([picked, ro.focusPolicy().name])
print("RESULT", json.dumps(out))''', tmp=tmp_path)
    assert r == [["Перша", "Друга", "Диск", "Мережа", "Гра", "Своє", ""], True, ["Т", "О"], True, True,
                 [[1], "Миша", "TabFocus"], [[500], "NoFocus"]]


def test_light_contrast(tmp_path):
    r = run('print("RESULT", json.dumps(UK.THEMES))', tmp=tmp_path)

    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    t = r["light"]
    for fg in ("ok", "warn"):
        for bg in ("bg", "surf", "surf2", "hover", "side", "logbg", f"{fg}_bg"):
            assert (lum(t[bg]) + .05) / (lum(t[fg]) + .05) >= 4.5, (fg, bg)
    assert (r["dark"]["ok"], r["dark"]["warn"]) == ("#4CC38A", "#E5A54B")  # темна тема без змін


def test_long_name_and_nav_height(tmp_path):
    r = run('''
import pages_library as PL
box = QWidget(); box.resize(300, 200); v = QVBoxLayout(box); n = PL.NameLabel(); v.addWidget(n); box.show()
n.set_name("Назва" * 20); pump(); one = [n.text().endswith("…"), n.width() <= 300, bool(n.toolTip())]
n.set_name("Half-Life 2: Episode One і ще кілька слів"); pump(); two = n.text() == n.full and not n.toolTip()
class Rail: k = 0.0; snap_indicator = lambda s: None
nav = QWidget(); nv = UK.vbox(nav, spacing=1); items = [UM.NavItem(Rail(), str(i), "gear") for i in range(13)]
for i in items: nv.addWidget(i)
nv.addStretch(); sa = QScrollArea(); sa.setWidgetResizable(True); sa.setWidget(nav); hs = []
for h in (700, 440, 200):
    sa.resize(100, h); UM.fit_nav(sa); hs.append(items[0].height())
print("RESULT", json.dumps([one, two, hs]))''', tmp=tmp_path)
    assert r == [[True, True, True], True, [36, 32, 30]]


def test_texts(tmp_path):
    code = '''
import i18n
keys = [f"risk.{k}" for k in ("danger", "removes", "irrev", "xbox", "fps", "security")] + ["b.relogin", "b.long",
        "theme.to_dark"]
import pages_tools as PT
keys += [f"cl.ask.{k}" for k in PT.ASK_FIRST]
miss = [(l, k) for l, d in i18n.EXTRA.items() for k in keys if not d.get(k)]
print("RESULT", json.dumps([miss, i18n.TWEAK_TEXT["cool_mode"]]))'''
    miss, cool = run(code, tmp=tmp_path)
    assert miss == []
    assert "майже без" not in cool[1] and "almost no" not in cool[3] and "Turbo" in cool[1]
