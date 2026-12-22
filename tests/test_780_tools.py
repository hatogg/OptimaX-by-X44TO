"""7.8, «Інструменти»: менше плиток — злиті плитки з вкладками; «Мережа» — пункт меню, «Блок реклами» — її вкладка.
Старі переходи (сторінки й розділи Hardware Center колишніх плиток) ведуть на нову плитку з потрібною вкладкою."""
import json
import subprocess
import sys

from _util import env_for, has_qt, ROOT, skip, tail

# старі плитки (до 7.8), що злились або пішли з «Інструментів»: куди вели
OLD = {"info": ("hwc", "info"), "vram": ("hwc", "vram"), "peripherals": ("hwc", "peripherals"),
       "mouse": ("page", "mouse"), "stress": ("hwc", "stress"),
       "phone": ("page", "phone"), "procs": ("hwc", "procs"), "startup": ("page", "startup"),
       "boot": ("hwc", "boot"), "overview": ("hwc", "overview"), "gpu": ("hwc", "gpu"),
       "build": ("hwc", "build"), "overlay": ("hwc", "overlay"), "bottleneck": ("page", "bottleneck"),
       "apps": ("page", "apps"), "windiag": ("hwc", "windiag")}


def test_tiles_and_tabs_static():
    import pages_toolhub as TH
    tiles = {t[0]: t for _g, items in TH.GROUPS for t in items}
    assert [len(items) for _g, items in TH.GROUPS] == [4, 9, 4, 4], [len(i) for _g, i in TH.GROUPS]
    assert len(tiles) == 21
    assert "network" not in tiles and "adblock" not in tiles
    assert {"network", "adblock"}.isdisjoint(TH.TOOL_PAGES)  # «Мережа» — пункт меню: без «←» до плиток
    # кожна злита плитка — справжня плитка, веде на свою першу вкладку; кожна стара ціль — рівно в одній вкладці
    for tid, tabs in TH.TABS.items():
        assert tid in tiles and tiles[tid][2] == tabs[0][0], tid
        assert len(tabs) >= 2
    for old, target in OLD.items():
        assert target in TH.TAB_OF, old
    assert len(TH.TAB_OF) == sum(len(t) for t in TH.TABS.values())
    # сторінки вкладок живуть під «Інструментами» («←» у шапці)
    assert {"mouse", "phone", "startup", "apps", "bottleneck"} <= TH.TOOL_PAGES
    assert TH.PAGE_ALIASES["adblock"] == ("network", "adblock")
    assert TH.PAGE_ALIASES["devices"] == ("games", "irq") and "devices" not in TH.TOOL_PAGES


def test_strings_exist():
    import i18n
    import pages_toolhub as TH
    for tid in TH.TABS:
        for k in (f"v78t.t.{tid}", TH.tile_desc_key(tid)):
            assert k in i18n.STR, k
    for k in ("v78t.g.sys", "v78t.net.tab", "v78t.net.ab_tab"):
        assert k in i18n.STR, k


def test_network_in_nav_not_simple():
    import ast
    from _util import src_path
    tree = ast.parse(open(src_path("optimizer.py"), encoding="utf-8").read())
    nav = next(ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "NAV")
    keys = {k for _cap, items in nav for k, _ic, _t in items}
    assert "network" in keys and "adblock" not in keys
    item = next(x for _cap, items in nav for x in items if x[0] == "network")
    assert item == ("network", "globe", "nav.network")
    src = open(src_path("optimizer.py"), encoding="utf-8").read()
    simple = src.split("SIMPLE_NAV = (", 1)[1].split(")", 1)[0]
    assert "network" not in simple


SCRIPT = r'''
import json, sys
sys.path.insert(0, ROOT)
sys.argv = ["x", "--lang=uk", "--dry-run"]
import lifecycle as L
import optimizer as O
O.F.CFG["onboarded"] = True  # 7.8: наявна інсталяція — без знайомства першого запуску
import pages_toolhub as TH
from PyQt6.QtWidgets import QSystemTrayIcon, QWidget

L.start_server = lambda *a, **k: None
QSystemTrayIcon.show = lambda self: None
O.Main.run_quick = lambda self, title, job, *a, **k: None
OLD = json.loads(OLD_JSON)
app = O.QApplication(sys.argv)
O.apply_theme(app)
w = O.Main(start_hidden=True)
w.resize(1280, 820)
w.show()
app.processEvents()
r = {"old": {}}


def state():
    """(ключ сторінки, розділ HWC, назва вкладки, назва в шапці, підсвічений пункт меню)"""
    page = w.stack.currentWidget()
    key = next(k for k in w.pages._specs if dict.get(w.pages, k) is page)
    head = [h for h in page.findChildren(QWidget, "pageHeader")][0]
    tabs = [s for s in getattr(head, "_v78_tabs", {}).values() if not s.isHidden()]
    tab = next((b.full for b in tabs[0].btns if b.isChecked()), None) if tabs else None
    sec = page.current if key == "hwcenter" else None
    return [key, sec, tab, head.title_lbl.text(), w.nav_keys[w.nav.checkedId()]]


for old, (kind, val) in OLD.items():
    TH.open_target(w, (kind, val))
    app.processEvents()
    r["old"][old] = state()
tools = w.pages["tools"]
r["tiles"] = len(tools.tiles)
# плитка -> перша вкладка; клік по іншій вкладці -> її сторінка, перемикач той самий
tools.tiles["devices"].click()
app.processEvents()
r["devices_first"] = state()
head = [h for h in w.stack.currentWidget().findChildren(QWidget, "pageHeader")][0]
seg = head._v78_tabs["devices"]
seg.btns[1].click()
app.processEvents()
r["devices_second"] = state()
w.go("network")
app.processEvents()
r["network"] = state()
net = w.pages["network"]
r["net_back"] = any(b.isVisible() for b in net.findChildren(O.QPushButton, "pageBack"))
r["ab_built_early"] = net._ab is not None
w.go("adblock")
app.processEvents()
r["adblock"] = [state(), net.tab, net._ab is not None and net._ab.isVisible(),
                any(p.isVisible() for p in net._net_parts)]
r["alias_same"] = w.pages["adblock"] is net._ab
r["ab_can_disable"] = hasattr(w.pages["adblock"], "disable")
net.tabs.btns[0].click()
app.processEvents()
r["back_to_net"] = [net.tab, net._ab.isVisible(), all(p.isVisible() for p in net._net_parts)]
print("RESULT " + json.dumps(r, ensure_ascii=False))
'''


def test_old_ids_open_new_tiles_with_tabs():
    if not has_qt():
        skip("PyQt6 is not installed")
    import pages_toolhub as TH
    from i18n import tr
    env = env_for("gaming")
    code = "ROOT = %r\nOLD_JSON = %r\n" % (ROOT, json.dumps(OLD)) + SCRIPT
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, timeout=300)
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    import i18n
    prev = i18n.LANG
    i18n.set_language("uk")
    try:
        _check(r, TH, tr)
    finally:
        i18n.set_language(prev)


def _check(r, TH, tr):
    for old, target in OLD.items():
        key, sec, tab, title, nav = r["old"][old]
        tid, i = TH.TAB_OF[tuple(target)]
        want_key = "hwcenter" if target[0] == "hwc" else target[1]
        assert key == want_key and (sec == target[1] or target[0] == "page"), (old, r["old"][old])
        assert nav == "tools", (old, nav)
        assert tab == tr(TH.TABS[tid][i][1]).replace("&&", "&").replace("&", "&&"), (old, tab)
        assert title == tr(f"v78t.t.{tid}"), (old, title)
    assert r["tiles"] == 21
    assert r["devices_first"][0] == "mouse" and r["devices_second"][:2] == ["hwcenter", "peripherals"], r
    assert r["devices_second"][3] == tr("v78t.t.devices")
    assert r["network"][0] == "network" and r["network"][4] == "network" and not r["net_back"], r
    assert not r["ab_built_early"], "the ad-block tab must be built on demand"
    st, tab, ab_vis, net_vis = r["adblock"]
    assert st[0] == "network" and st[4] == "network" and tab == "adblock" and ab_vis and not net_vis, r
    assert r["alias_same"] and r["ab_can_disable"]
    assert r["back_to_net"] == ["network", False, True], r
