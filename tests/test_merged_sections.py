"""Однакові функції зведено в одне місце: старі посилання ведуть куди треба, нічого не загубилося."""
from test_audit_full_pages import pytestmark, run  # noqa: F401


def test_laptop_page_keeps_the_battery_verdict():
    r = run(r"""
from pages_tools import LaptopPage
p = LaptopPage(main)
p._fill([dict(name="A", wear=2, full=50000, design=51000, cycles=10), dict(name="B", wear=45, full=20000, design=40000,
                                                                          cycles=900)])
res = (F.CFG["hwc_last"] or {}).get("battery") or {}
out(status=res.get("status"), n=len(res.get("findings") or []), text=p.bat_text.text(), info=p.info.text())
""")
    assert r["status"] == "fail" and r["n"] == 2, r
    assert "45" in r["text"] and r["info"], r


def test_diagnostics_says_what_to_do_about_the_limit():
    r = run(r"""
from pages_extra import DiagnosePage, LIMIT_ADVICE
p = DiagnosePage(main)
shown = {}
for k in ("gpu", "cpu", "none", "mixed", "ram"):
    p.show_result({"bottleneck": {"main": k, "share": 90}, "findings": [], "stats": {}, "game": "g", "n": 9})
    shown[k] = [p.res_adv.text().count("•"), p.res_adv.isHidden()]
out(shown=shown, dumps=hasattr(p.crash, "btn_find"), report=hasattr(p, "save_report"))
""")
    assert r["shown"] == {"gpu": [4, False], "cpu": [5, False], "none": [3, False], "mixed": [2, False],
                          "ram": [0, True]}, r
    assert r["dumps"] and not r["report"], r


def test_memory_page_owns_the_cleaner():
    r = run(r"""
from pages_memory import MemoryPage
from pages_tools import CleanupPage, GamesPage
from ui_kit import QPushButton
p = MemoryPage(main)
p.on_show()
p.spin["free_mb"].setValue(2048)
p.auto_sw.click()
p.set_cleaner_status({"standby_mb": 2048, "free_mb": 512}, 3)
g = GamesPage(main)
c = CleanupPage(main)
from PyQt6.QtWidgets import QLabel
texts = [x.text() for x in c.findChildren(QLabel)]
out(cfg=F.CFG["cleaner"], status=p.mc_status.text(), games=[hasattr(g, "mc_sw"), hasattr(g, "tm_sw")],
    dup=E.ACTION_BY_ID["fu_memory"].title in texts, sfc=E.ACTION_BY_ID["fix_sfc"].title in texts)
""")
    assert r["cfg"]["free_mb"] == 2048 and r["cfg"]["enabled"] is True and "3" in r["status"], r
    assert r["games"] == [False, False] and not r["dup"] and r["sfc"], r


def test_old_hardware_links_open_the_new_place():
    r = run(r"""
from pages_hwcenter import HwCenterPage, SECTIONS
went = []
main.go = went.append
hc = HwCenterPage(main)
for k in ("laptop", "windiag", "mouse"):
    hc.show_section(k)
hc.show_section("cpu")
hc.show_section("gputune")
hc.show_section("reports")
hc.show_section("overlay")
out(went=went, sections=SECTIONS, cores=hc.core_box.count(), uv=hc.uv_box.count(), pd=hc.pd_card.isHidden())
""")
    assert r["went"] == ["laptop", "diagnose", "mouse"], r
    assert not {"laptop", "windiag", "inspect"} & set(r["sections"]), r
    assert r["cores"] >= 1 and r["uv"] >= 2 and r["pd"], r


def test_graphics_presets_live_in_the_library():
    r = run(r"""
import gamepresets as GP
import library as LB
from pages_gameready import GameReadyPage, PresetsCard
from pages_library import LibraryPage
p = GameReadyPage(main)
lib = LibraryPage(main)
st = dict(gid="cs2", name="CS2", files=["x"], mode="fps", cap=0, lim=False, max_cap=141, has_lim=True, tex=True, n=3,
          mine=False, running=False)
lib.sel = {"key": "k"}
lib._gm_fill(st, "k")
shown = [not lib.gm_cap_box.isHidden(), lib.gm_cap.isEnabled(), "141" in lib.gm_cap_t.text()]
lib.gm_cap.click()
cap = GP.choice("cs2")[1]
lib.sel = {"key": "k"}
lib._gm_fill(dict(st, mode="quality", lim=True, cap=141, n=1), "k")
only_cap = not lib.gm_btn.isHidden()  # «Якість» із лімітом FPS — теж є що застосувати
lib._gm_fill(dict(st, has_lim=False), "k")
# гра з бібліотеки — на своїй картці, решта — у списку внизу
LB.games = lambda: [dict(key="k", name="CS2", dir="", exes=["cs2.exe"])]
GP.available = lambda: [("cs2", ["a"]), ("minecraft", ["b"])]
GP.pending = lambda *a: 2
rows = [x["gid"] for x in PresetsCard._scan({})["rows"]]
out(old=hasattr(p, "gp_box") or hasattr(p, "hz_box"), ac=hasattr(p, "anticheat"), shown=shown, cap=cap,
    nolim=lib.gm_cap_box.isHidden(), rows=rows, only_cap=only_cap)
""")
    assert not r["old"] and r["ac"], r
    assert r["shown"] == [True, True, True] and r["cap"] is True and r["nolim"], r
    assert r["rows"] == ["minecraft"] and r["only_cap"], r


def test_one_time_actions_are_only_in_cleanup():
    r = run(r"""
from pages_optimize import OptimizePage
from pages_tools import CleanupPage
from PyQt6.QtWidgets import QLabel
e = OptimizePage(main).expert
c = CleanupPage(main)
groups = sorted({x.t.group for x in e.rows.values()})
once = [x.t.id for x in e.rows.values() if x.t.group == "maint"]
texts = [x.text() for x in c.findChildren(QLabel)]
out(groups=groups, once=once, gone=[i for i in ("dns_winsock", "memory_clean", "fix_drivers") if i in E.BY_ID],
    chkdsk=E.BY_ID["fix_errors"].title in texts, hib=E.BY_ID["hibernation_off"].title in texts,
    chips="maint" in e.chips)
""")
    assert "space" in r["groups"] and not r["once"] and not r["gone"] and not r["chips"], r
    assert r["chkdsk"] and not r["hib"], r


def test_imported_settings_reach_the_open_pages():
    r = run(r"""
import telemetry as TM
from pages_memory import MemoryPage
from pages_tools import GamesPage, LaptopPage, BackupPage, SettingsPage
g, l, b, m, s = GamesPage(main), LaptopPage(main), BackupPage(main), MemoryPage(main), SettingsPage(main)
F.CFG["booster"] = dict(F.CFG["booster"], profile="custom", winkey=True, found=True, wu_hold=True, kill=False)
F.CFG["refresh_power"] = dict(F.CFG["refresh_power"], enabled=True, battery_hz=90)
F.CFG["guard"] = dict(F.CFG["guard"], enabled=False)
F.CFG["cleaner"] = dict(F.CFG["cleaner"], enabled=True, standby_mb=4096, free_mb=2048)
g.reload(); l.on_show(); b.reload(); m.on_show()
stats = None
if hasattr(s, "sw_stats"):
    TM.set_consent(True)
    s.on_show()
    stats = s.sw_stats.isChecked()
out(game=[g.opt_sw["winkey"].isChecked(), g.found_sw.isChecked(), g.wu_sw.isChecked(), g.opt_sw["kill"].isChecked()],
    hz=[l.sw_rfp.isChecked(), l.spin_hz.value()], guard=b.sw_guard.isChecked(),
    mem=[m.auto_sw.isChecked(), m.spin["standby_mb"].value(), m.spin["free_mb"].value()],
    cfg=[F.CFG["cleaner"]["standby_mb"], F.CFG["cleaner"]["free_mb"]], stats=stats)
""")
    assert r["game"] == [True, True, True, False] and r["hz"] == [True, 90] and r["guard"] is False, r
    assert r["mem"] == [True, 4096, 2048] and r["cfg"] == [4096, 2048] and r["stats"] in (None, True), r


def test_interrupts_are_read_again_after_a_rollback():
    r = run(r"""
from pages_devctl import IrqPanel
ids = ["irq:PCI1"]
E.JOURNAL.newest_first = lambda: list(ids)
p = IrqPanel(main)
p.sync()
never = len(main.queue)
p.open()
main.queue.pop()[2]({"devs": [], "cpus": []})
p.sync()
same = len(main.queue)
ids.clear()
p.sync()
out(never=never, same=same, after=len(main.queue))
""")
    assert (r["never"], r["same"], r["after"]) == (0, 0, 1), r


def test_no_change_is_zero_not_a_dash():
    r = run(r"""
from pages_optimize import HomePage
from PyQt6.QtWidgets import QLabel
h = HomePage(main)
base = {k: 1000 for k, _c, _l in __import__("pages_optimize").METRIC_ROWS}
F.CFG["snapshot"] = dict(base, ts=1)
h.set_metrics(dict(base))
same = [h.ba_grid.itemAtPosition(i, 3).widget().text() for i in range(1, len(base) + 1)]
h.set_metrics({})
none = [h.ba_grid.itemAtPosition(i, 3).widget().text() for i in range(1, len(base) + 1)]
out(same=sorted(set(same)), none=sorted(set(none)))
""")
    assert r["same"] == ["0%"] and r["none"] == ["—"], r


def test_release_notes_follow_the_language():
    r = run(r"""
import i18n
import updater as U
body = "- Новинка\n\n<details>\n<summary>English</summary>\n\n- **New** thing\n\n</details>\n\n---\n\nfiles"
uk = U.clean_notes(body)
i18n.LANG = "en"
out(uk=uk, en=U.clean_notes(body), plain=U.clean_notes("- only"))
""")
    assert r["uk"] == "- Новинка" and r["en"] == "- New thing" and r["plain"] == "- only", r
