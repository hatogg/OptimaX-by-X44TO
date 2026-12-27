"""7.9: другий аудит і новий вигляд «Ігор», «Бібліотеки» та «Інструментів» — тести на знайдені помилки."""
import json
import os
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, env_for, tail  # noqa: E402

sys.path.insert(0, ROOT)
PRE = """
import json, sys, time
sys.path.insert(0, sys.argv[1])
import optimax_path
import engine as E
E.IS_WIN, E.DRY_RUN = False, True
import features as F
from PyQt6.QtWidgets import QApplication
app = QApplication([])
"""


def run(code: str) -> dict:
    p = subprocess.run([sys.executable, "-c", PRE + code, ROOT], cwd=ROOT, env=env_for(), capture_output=True,
                       timeout=120)
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(text)
    return json.loads(line[7:])


def test_vibrance_changed_during_the_game_applies_at_once():
    """Насиченість у профілі змінили посеред гри — діє одразу; закрилася гра з більшою — лишається менша іншої."""
    r = run("""
import gamescene as GS, vibrance as VB
VB._DEMO[0]["cur"] = 13
s, log, cur, vivid = GS.Scenes(), [], lambda: VB._DEMO[0]["cur"], {"vivid"}
out = []
s.sync({"a": vivid}, log.append, now=0, levels={"a": 80}); out.append(cur())
s.sync({"a": vivid}, log.append, now=1, levels={"a": 100}); out.append(cur())
s.sync({"a": vivid, "b": vivid}, log.append, now=2, levels={"a": 100, "b": 70}); out.append(cur())
s.sync({"b": vivid}, log.append, now=3, levels={"b": 70})
s.sync({"b": vivid}, log.append, now=500, levels={"b": 70}); out.append(cur())
saved = GS.load_state()["vivid"]
s.sync({}, log.append, now=600); s.sync({}, log.append, now=700); out.append(cur())
print("RESULT " + json.dumps({"out": out, "saved": saved, "want": [VB.to_level(p, -63, 0, 63) for p in (80, 100, 70)]}))
""")
    w80, w100, w70 = r["want"]
    assert r["out"] == [w80, w100, w100, w70, 13], r
    assert r["saved"] == [[0, 13, w70]], "повертаємо початкову, а не проміжну"


def test_timer_note_is_honest_when_windows_limits_it():
    """Оптимізація тримає таймер, а Windows обмежує його самою OptimaX: не «уже діє», а «не діє на ігри»."""
    r = run("""
F.timer_held_by_tweak = lambda: True
F.boost_timer_why = lambda: "win11"
from pages_tools import GamesPage
class Main:
    hw, pages = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
g = GamesPage(Main())
t = g.opt_sw["timer"]
a = [t.note, t.idle, t.works()]
F.boost_timer_why = lambda: ""
g.sync_notes()
logs = []
F.BOOSTER._light({}, {"timer": True}, None, logs.append)
from i18n import tr
print("RESULT " + json.dumps({"bad": a, "good": [t.note, t.idle],
                              "useless": tr("v79.tile_timer_useless"),
                              "held": tr("v79.tile_timer_held"), "groups": [h.count.text() for h in g.groups.values()],
                              "keys": sorted(g.all_sw)}))
""")
    assert r["bad"] == [r["useless"], True, False] and r["good"] == [r["held"], False], r


def test_every_game_mode_switch_is_in_exactly_one_group():
    import pages_tools as P
    keys = [k for _g, ks in P.BOOST_GROUPS for k in ks]
    assert len(keys) == len(set(keys)) == 14 and set(keys) == set(P.BOOST_ICONS)
    assert len(set(P.BOOST_ICONS.values())) == 14, "у кожної плитки свій значок"


def test_tile_rows_have_no_lonely_tile():
    r = run("""
import pages_toolhub as TH
def grid(n):
    g = TH.TileGrid([TH.Tile(str(i), "gear", "t", "d") for i in range(n)])
    out = {}
    for w in (520, 800, 1120, 1500):
        g.resize(w, 10); g.relayout()
        rows = {}
        for t in g.tiles:
            rows.setdefault(t.y(), []).append(t)
        out[w] = [len(v) for _y, v in sorted(rows.items())]
        assert all(max(t.x() + t.width() for t in v) == w for v in rows.values()), "ряд — на всю ширину"
        assert g.heightForWidth(w) == max(t.y() + t.height() for t in g.tiles)
    return out
print("RESULT " + json.dumps({n: grid(n) for n in (1, 3, 4, 5, 9)}))
""")
    assert r["5"]["1120"] == [3, 2] and r["9"]["1120"] == [3, 3, 3] and r["4"]["1120"] == [4], r
    assert r["4"]["800"] == [2, 2] and r["3"]["1120"] == [3] and r["1"]["1120"] == [1], r


def test_library_search_and_single_measurement():
    r = run("""
import library as LB
from ui_kit import Spark
G = [dict(key=str(i), name=n, dir="C:/G/" + n, exes=[n.lower() + ".exe"], store="steam", appid="", main="")
     for i, n in enumerate(("Apex", "Rust", "Metro"))]
LB.games = lambda: G
LB.due = lambda: False
from pages_library import LibraryPage
class Main:
    hw, pages = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
p = LibraryPage(Main()); p.resize(1200, 900); p.show(); app.processEvents()
def shown(): return sorted(t.g["name"] for t in p.tiles if not t.isHidden())
a = shown()
p.find.setText("ru"); b, count = shown(), p.head.count.text()
p.find.setText("zzz"); c, none = shown(), not p.empty.isHidden()
p.find.setText("")
old = list(p.tiles); p.show_games(G)
ghosts = [t for t in old if not t.isHidden()]
p.select(G[1])
on = [t.g["name"] for t in p.tiles if t.on]
s = Spark(110, "FPS"); s.resize(300, 110); s.set_series([([100], "#00ff00")])
img = s.grab().toImage()
px = [img.pixelColor(x, y) for x in range(300) for y in range(110)]
dot = sum(c.green() > 200 and c.red() < 90 for c in px)
print("RESULT " + json.dumps({"a": a, "b": b, "count": count, "c": c, "none": none, "ghosts": len(ghosts), "on": on,
                              "dot": dot}))
""")
    assert r["a"] == ["Apex", "Metro", "Rust"] and r["b"] == ["Rust"] and r["count"] == "1 / 3", r
    assert r["c"] == [] and r["none"], r
    assert r["ghosts"] == 0, "стара картка не лишається видимою під новою"
    assert r["on"] == ["Rust"] and r["dot"] > 10, "один замір — точка на графіку, а не порожньо"


def test_initials_and_wrapping():
    import game_ui as GU
    assert [GU.initials(x) for x in ("Counter-Strike 2", "Fortnite", "7 Days to Die", "", "—")] == \
        ["CS", "FO", "7D", "?", "?"]
    r = run("""
import game_ui as GU
from PyQt6.QtGui import QFontMetricsF
from ui_kit import make_font
f = make_font(12)
m = QFontMetricsF(f)
long = " ".join(["слово"] * 60)
out = GU.wrap_lines(long, f, 200)
print("RESULT " + json.dumps({"n": len(out), "fit": all(m.horizontalAdvance(x) <= 200.5 for x in out),
                              "dots": out[-1][-1],
                              "one": GU.wrap_lines("коротко", f, 200), "none": GU.wrap_lines("", f, 200)}))
""")
    assert r["n"] == 2 and r["fit"] and r["dots"] == "…" and r["one"] == ["коротко"] and r["none"] == [], r


def test_info_is_not_red_and_cleanup_has_no_duplicates():
    import pages_acready
    import pages_extra
    import pages_gameready
    import pages_health
    import pages_mining
    import gameready as GR
    import healthcheck as HC
    from ui_kit import THEMES
    keys = {pages_gameready.KIND[GR.INFO], pages_health.DOT[HC.INFO], pages_acready.DOT[pages_acready.AC.INFO],
            pages_mining.LEVEL_COLOR["info"], pages_extra.LEVEL_COLOR["info"]}
    assert keys == {"acc2"} and THEMES["dark"]["acc2"] != THEMES["dark"]["acc"]
    r = run("""
from pages_tools import CleanupPage, ActionRow
from PyQt6.QtWidgets import QLabel
class Main:
    hw, pages = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
p = CleanupPage(Main())
t = [next(l.text() for l in a.findChildren(QLabel) if l.objectName() == "rowTitle") for a in p.findChildren(ActionRow)]
print("RESULT " + json.dumps({"t": t}))
""")
    assert len(r["t"]) == len(set(r["t"])) > 15, r


def test_back_from_left_changes_returns_to_dashboard():
    r = run("""
from pages_optimize import OptimizePage
went = []
class Main:
    hw, pages = {}, {}
    def go(self, k): went.append(k)
    def __getattr__(self, n): return lambda *a, **k: None
p = OptimizePage(Main())
ids = [t.id for t in E.TWEAKS if t.reversible][:3]
p.show_review(ids, "home"); p.back_from_review()
p.show_review(ids, "modes"); p.back_from_review()
from pages_optimize import AxisTile
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
t, hits = AxisTile("bolt", "x"), []
QTest.keyClick(t, Qt.Key.Key_Space); QTest.mouseClick(t, Qt.MouseButton.LeftButton)
t.set_axis(0.5, "d", lambda: hits.append(1), "tip")
QTest.keyClick(t, Qt.Key.Key_Space); QTest.mouseClick(t, Qt.MouseButton.LeftButton)
print("RESULT " + json.dumps({"went": went, "hits": len(hits)}))
""")
    assert r == {"went": ["home"], "hits": 2}, r


def test_ultimate_on_ryzen_is_explained_in_the_game_profile():
    r = run("""
import gameprof as GP
from pages_gameprof import ProfilePanel
from PyQt6.QtWidgets import QLabel
from i18n import tr
g = dict(key="k", name="Game", dir="C:\\\\Games\\\\Game", exes=["game.exe"], store="steam", appid="", main="")
GP.profiles = lambda: {"k": dict(GP.DEFAULT, power="ultimate")}
def has(hw):
    d = ProfilePanel()
    d.load(g, hw)
    return any(l.text() == tr("v79.prof_ryzen") and not l.isHidden() for l in d.findChildren(QLabel))
print("RESULT " + json.dumps({"amd": has({"amd_cpu": True, "cpu": "AMD Ryzen 5 5600X"}), "intel": has({"amd_cpu": False}),
                              "fx": has({"amd_cpu": True, "cpu": "AMD FX(tm)-8350"})}))
""")
    assert r == {"amd": True, "intel": False, "fx": False}, r


def test_profile_panel_never_leaves_the_game_card():
    """Профіль на картці: праворуч, доки вміщується, інакше — під рештою. З усіма кнопками (майнінгова карта, NVIDIA)
    картка у вікні 1280 виходила за край."""
    r = run("""
import library as LB
import pages_library as PL
g = dict(key="c:\\\\games\\\\game", name="Game", dir="C:\\\\Games\\\\Game", exes=["game.exe"], store="steam", appid="",
         main="C:\\\\Games\\\\Game\\\\game.exe")
LB.games = lambda: [g]
class Games: mining = None
class Main:
    hw, pages = {"nvidia": True, "mining_gpu": "P106-100"}, {"games": Games}
    def __getattr__(self, n): return lambda *a, **k: None
pg = PL.LibraryPage(Main())
pg.show()
out = {}
for w in (1700, 1280, 1204, 1044):
    pg.resize(w, 900)
    pg.select(g)
    for _ in range(5): app.processEvents()
    out[w] = [pg.prof_side, pg.det.width() <= w - 64]
print("RESULT " + json.dumps(out))
""")
    assert all(fits for _side, fits in r.values()), r
    assert r["1700"][0] is True and r["1044"][0] is False, r


def test_tab_labels_come_back_after_a_zero_width():
    """Сторінка на мить має ширину 0: підпис вкладки ставав порожнім, поля кнопки рахувалися за «XXXX», і коли місце
    з'являлося, лишалося «Перевір…». Поля міряємо лише за повним підписом — на будь-якому шрифті."""
    r = run("""
import ui_kit as UK
from PyQt6.QtWidgets import QWidget
app.setStyleSheet(UK.build_qss())
T2 = ["Перевірка збірки", "Стрес-тести"]
def check(px, family):
    f = app.font(); f.setPixelSize(px)
    if family: f.setFamily(family)
    app.setFont(f)
    box = QWidget(); box.resize(900, 100)
    seg = UK.Segmented(T2, shrink=True); seg.setParent(box); box.show(); app.processEvents()
    w = seg.sizeHint().width()
    def at(x): seg.resize(x, 40); app.processEvents(); return [b.text() for b in seg.btns]
    out = {"zero": at(4), "full": at(w)}
    out["tight"] = [at(x) for x in range(130, w - 12, 9)]
    return dict(out, again=at(w), hint=[w, seg.sizeHint().width()])
R = [check(px, fam) for px in (11, 13, 14, 17) for fam in ("", "DejaVu Sans", "Liberation Sans")]
print("RESULT " + json.dumps({"r": R}))
""")
    full = ["Перевірка збірки", "Стрес-тести"]
    for x in r["r"]:
        assert x["full"] == x["again"] == full and x["hint"][0] == x["hint"][1], x
        assert all(t != full for t in x["tight"]), "а коли справді тісно — скорочуються"


def test_one_style_on_every_page():
    """Перемикачі, значки карток, шапки й підписи груп — зі спільних віджетів, а не свої на кожній сторінці."""
    import glob
    import re
    src = {os.path.basename(p): open(p, encoding="utf-8").read()
           for p in glob.glob(os.path.join(ROOT, "src/pages/*.py"))}
    for name, s in src.items():
        for ln in s.splitlines():
            if re.search(r"= section_card\(tr\(", ln):
                assert re.search(r'"[a-z]+"\)$|INFO_ICON|,$', ln.split("  #")[0].rstrip()), (name, ln)
        assert '"micro"))' not in s or name in ("pages_mouse.py", "pages_memory.py", "pages_optimize.py"), name
        assert 'label(tr("log.title")' not in s, name
    r = run("""
import ui_kit as UK, game_ui as GU
sw = UK.Switch(); sw.set_quiet(True); sw.resize(42, 24)
c = sw.grab().toImage().pixelColor(8, 12)
hero = GU.HeroCard(); hero.resize(800, 120)
lit = lambda: sum(hero.grab().toImage().pixelColor(x, 103).red() > 180 for x in range(800))
UK.MOTION["on"] = False
a = lit(); hero.set_level(0.5); app.processEvents(); time.sleep(.05); app.processEvents(); b = lit()
hero.set_level(0); hero.set_on(True); app.processEvents(); time.sleep(.05); app.processEvents(); d = lit()
print("RESULT " + json.dumps({"on": c.name(), "acc": UK.T["acc"].lower(), "ticks": [a, b, d]}))
""")
    assert r["on"] == r["acc"], r
    a, b, d = r["ticks"]
    assert a == 0 and 0 < b < d, "шкала світиться лише тоді, коли є що показати"


def test_score_after_counts_only_what_the_changes_really_touch():
    """Прогноз оцінки: оптимізація — повна, приватність — на частку змін приватності, решта — як є; без змін — немає."""
    r = run("""
import pages_optimize as PO
priv = [t.id for t in E.TWEAKS if t.group == "privacy"]
axes = [("opt", 0.0), ("privacy", 0.0), ("build", 0.5), ("balance", 1.0), ("memory", 1.0), ("disk", 1.0)]
print("RESULT " + json.dumps({"now": PO.perf_score(axes), "none": PO.score_after(axes, []),
                              "opt": PO.score_after(axes, ["not_privacy"]), "all": PO.score_after(axes, priv)}))
""")
    assert r == {"now": 45, "none": None, "opt": 80, "all": 90}, r


def test_score_header_zone_and_forecast():
    """Шапка оцінки: зона за оцінкою; прогноз — лише коли він справді більший; малюється і до першого аналізу, і
    вузькою, і без анімацій."""
    r = run("""
import ui_kit as UK, game_ui as GU
UK.MOTION["on"] = False
b = GU.ScoreHero([(0, "a"), (65, "b"), (85, "c")])
out = {"wait": b.zone()}
b.resize(900, 220); b.grab()
for name, v in (("low", 45), ("edge", 65), ("great", 97), ("zero", 0)):
    b.set_score(v); out[name] = b.zone(); b.grab()
b.set_score(45, 90); out["after"] = b.after; full = b.grab().toImage()
b.set_score(45); out["differs"] = full != b.grab().toImage()
b.set_score(90, 90); out["same"] = b.after
b.set_score(100); b.resize(300, 220); b.grab()
print("RESULT " + json.dumps(out))
""")
    assert r == {"wait": -1, "low": 0, "edge": 1, "great": 2, "zero": 0, "after": 90, "differs": True, "same": None}, r


def test_dashboard_tiles_lead_where_the_fix_is():
    """Дашборд: червоні лише слабкі складові; плитка веде туди, де це роблять, а де робити нічого — не натискається;
    шапка влазить у найменше вікно обома мовами з довгими назвами заліза."""
    r = run("""
import hardware as H
from i18n import set_language
import ui_kit as UK, pages_optimize as PO
UK.MOTION["on"] = False
class Main:
    hw, went = {}, []
    def go(self, k): self.went.append(k)
    def open_hwc(self, k): self.went.append("hwc:" + k)
    def __getattr__(self, k): return lambda *a, **kw: None
out = {"width": 0}
for lang in ("uk", "en"):
    set_language(lang)
    m = Main(); h = PO.HomePage(m)
    hw = dict(H.detect_hw(), cpu="13th Gen Intel(R) Core(TM) i9-13900HX", ram_gb=64,
              gpus=[("NVIDIA GeForce RTX 4080 SUPER", 16, "")])
    an = dict(H.analyze(hw), neck="none")
    h.set_analysis(hw, an, [dict(level="warn", title="t", detail="d", fix=None)] * 3)
    out["width"] = max(out["width"], h.an_card.minimumSizeHint().width())
out["weak"] = [k for k, t in h.ax_tiles.items() if t.weak]
for k in ("build", "balance", "memory", "disk"):
    h.ax_tiles[k].click()
out["went"] = list(m.went)
E.probe = lambda t: True  # застосовано все, і поза аналізом теж
h.set_analysis(hw, dict(an, left=0, left_ids=[], opt=100, privacy=100), [])
out["idle"] = [h.ax_tiles[k].go is None for k in ("opt", "privacy")] + [h.score_hero.after]
print("RESULT " + json.dumps(out))
""")
    assert r["width"] <= 940, r
    assert r["weak"][:3] == ["opt", "privacy", "build"], r
    assert r["went"] == ["hwc:build", "diagnose", "memory", "cleanup"], r
    assert r["idle"] == [True, True, None], r
