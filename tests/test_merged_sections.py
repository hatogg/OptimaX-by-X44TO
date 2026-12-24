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
