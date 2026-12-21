"""Головне вікно на справжньому PyQt6 (у CI — offscreen) з демо-залізом: усі розділи та основні сценарії."""
from _util import cases, has_qt, IS_WIN, run_script, skip, src_path, tail

CONFIGS = [("gaming", "uk"), ("laptop", "ru"), ("old", "en")]  # 7.6: «ru» — стара мова, відкривається українською
SIMPLE_NAV = {"home", "eco", "library", "games", "diagnose", "backup", "settings"}  # 7.6: + «Еко»


def check_612(st: dict) -> None:
    """OptimaX 6.12: «Чому зависає?» — демо-фризи, AMD fTPM, ловець і глибокий запис, банер, очищення."""
    z = st["freeze"]
    assert z["rows"] == 5, z  # fTPM, підсумок і три фризи
    assert z["running"] and z["deep"] and z["stopped"], z
    assert z["in_view"], "the freeze banner must scroll the Diagnostics page to the freeze card"
    assert z["banner"][0] and z["banner"][1] and z["banner"][2], z["banner"]
    assert z["cleared_rows"] == 2, z  # після «Очистити»: попередження fTPM і «фризів поки не було»


def check_616(st: dict) -> None:
    """OptimaX 6.16: «Здоров'я ПК» — 14 перевірок з оцінкою, безпечні виправлення одним планом з повторною перевіркою,
    окреме виправлення через журнал відкату, розділ у звіті."""
    h = st["health"]
    assert h["checks"] == 14 and 0 <= h["score"] <= 100 and h["ring"] == str(h["score"]), h
    assert h["rows_all"] == 14 and h["rows"] == 14 - h["oks"], ("OK checks are folded until asked", h)
    assert h["crash_synced"], "the health check reads the crash log — the crash card must show it too"
    if h["safe"]:
        assert h["fix_visible"] and "PlanDialog" in h["plan_dialogs"] and "RunDialog" in h["plan_dialogs"], h
        assert h["safe_after"] == 0, ("every safe fix must clear its problem on re-check", h)
    assert h["journal"] and h["autorun_after"] == "ok", ("a settings fix goes through the rollback journal", h)
    assert h["report"], "the report must have the PC health section"


def check_66(st: dict) -> None:
    """OptimaX 6.6: бібліотека, простий вигляд, «Чому впав комп?», телефон, перенесення, «Що нового», звіт."""
    lib = st["library"]
    assert lib["tiles"] == 4, lib
    det = lib["detail"]
    assert det[0] and det[1] == "Counter-Strike 2" and det[2] and "212" in det[3], det
    assert lib["started"] and lib["boost_on"], "Play must start the game and Game Mode before it"
    assert lib["boost_off"], "Game Mode started by Play must switch itself off when the game closes"
    assert lib["ux"][0] and lib["ux"][1], "7.9: a PhysX game shows the UnhobbleX block"
    assert lib["ux_other"] is False, "7.9: other games do not"
    assert lib["sessions"] == ["cs2.exe"] and "212" in lib["sub"], lib
    s = st["simple"]
    assert s["card"] and s["full_hidden"] and s["cfg"] and set(s["nav"]) == SIMPLE_NAV, s
    assert s["review"][0] and s["review"][1] >= 10, "the one Optimize button opens the review of the recommended plan"
    assert s["restored"], s
    assert s["header_toggle"] == [True, True, False, False, True], s  # 7.2.1: з простого вигляду можна повернутися
    assert s["laptop_nav"][0] == s["laptop_nav"][1], "the Laptop tile is shown on laptops only"
    c = st["crash"]
    assert c["kinds"] == ["power", "bsod"] and c["rows"] >= 4 and c["gpu"] == 2 and c["whea"] == 1, c
    assert c["in_view"], "the crash banner must scroll the Diagnostics page to the crash card"
    p = st["phone"]
    assert not p.get("http_error"), p
    assert p["running"] and p["url"].startswith("http://") and p["qr"] and p["shown"], p
    assert p["page"] and p["api"] and p["foreign"] == 404 and p["new_code"] and p["stopped"], p
    t = st["transfer"]
    assert t["format"] == "optimax-settings" and 10 <= t["tweaks"] <= st["applied"], (t, st["applied"])
    assert t["review"][0] and t["review"][1] == "import" and t["review"][2] >= 10, t
    assert st["whats_new"] == [True, True], st["whats_new"]
    assert st["report"] == ["ok", "ok"], st["report"]


def hwc_sections() -> tuple:
    """SECTIONS із pages_hwcenter.py без імпорту Qt (кількість розділів міняється з кожною версією)."""
    import ast
    import os
    from _util import ROOT
    tree = ast.parse(open(src_path("pages_hwcenter.py"), encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SECTIONS":
            return ast.literal_eval(node.value)
    return ()


def check_hwc(st: dict) -> None:
    """Hardware Center: усі розділи SECTIONS (з перевіркою збірки, затримками, кулерами, датчиками й мишею), тести
    на демо-залізі пройдені, звіт і перевірка перед покупкою, кулери й андервольт демо-карти, частота опитування й
    відкат миші."""
    h = st["hwc"]
    assert h["built"] == len(hwc_sections()) >= 21, h
    mo = h["mouse"]
    assert mo["poll"]["ok"] and mo["poll"]["demo"] and mo["poll"]["nearest"] in (125, 500, 1000), mo
    assert mo["applied"] == [True, True, True], ("speed 10 + no acceleration goes through the rollback journal", mo)
    assert mo["undone"] == [False, mo["before"]], ("the rollback returns the previous values", mo)
    assert "0.629" in mo["conv"], mo  # CS2 2.0 → Valorant: 2 × 0.022 / 0.07
    # 7.4: «Миша» — окремий пункт меню; старе посилання з Hardware Center веде туди, демо-миша вибрана одразу
    assert mo["current"] and mo["rows"] >= 1 and mo["hero"] == 1 and mo["cards"] == 3, mo
    assert mo["tabs"] == [False, False, False, True], ("one tab at a time", mo)
    g = h["gputune"]
    assert g["off"] == [True, False, False], ("test mode: the driver must not be touched until turned on", g)
    assert g["enabled"] and g["name"] and g["caps"] == 5 and g["fans"], g
    nv = g["vendor"] == "nvidia"  # демо-карта AMD андервольтиться напругою, зсуву частоти в неї немає
    assert g["offset"] == (60 if nv else None) and g["reset"] == [0 if nv else None, False, False], g
    assert "°C" in g["live"], g
    assert h["build"][0] >= 3 and h["build"][2] >= 1, ("the build check moved from the Hardware page", h["build"])
    for t in ("cpu_multi", "ram", "vram", "storage_health", "disk_bench", "latency"):
        assert h[t] in ("pass", "warn"), (t, h)
    assert h["latency_drivers"] >= 2, h
    assert h["report"][1] >= 5 and h["report"][2] > 3000 and h["report"][3] > 1000, h["report"]
    assert h["tiles"] >= 9 and h["inspect"], h
    assert isinstance(h["pdf"], int) and h["pdf"] > 1500, h["pdf"]


@cases("demo,lang", CONFIGS)
def test_main_window(demo, lang):
    if not has_qt():
        skip("PyQt6 is not installed")
    if IS_WIN:
        skip("demo hardware exists only outside Windows; on Windows the built exe runs --selftest-ui")
    rc, out, r = run_script("ui_smoke.py", lang, demo=demo, timeout=1500)
    assert rc == 0 and r, tail(out, 80)
    st = r["steps"]
    assert not r["errors"], "\n".join(r["errors"])
    assert not r["bad"] and not r["raw"], (r["bad"], r["raw"])
    assert st["hw"] and st["pages"] >= 14, st
    t = st["tools"]  # 7.6: плитки «Інструментів» відкривають сторінки з «←» назад і підсвіченим пунктом меню
    assert t["tiles"] == 21 and t["back_home"], t  # 7.8: злиті плитки з вкладками, «Мережа» — у меню
    assert all(back and nav == "tools" for _tid, back, nav in t["opened"]), t
    assert st["modes"]["rows"] >= 10 and st["modes"]["smart"] and st["modes"]["safe"] >= 10, st["modes"]
    assert st["modes"]["limit"]
    assert st["applied"] >= 15 and st["batch"] == st["applied"], st
    assert st.get("banner") and st["banner"][0], st.get("banner")
    assert st["after_rescue"] == 0, "emergency rollback left changes of the batch"
    assert st["smart_switch"] and st["smart"]["result"] in ("better", "same", "fixed"), st["smart"]
    assert st["smart"]["measures"] >= 3
    assert st["card"] == [1200, 675]
    assert "ShareDialog" in r["dialogs"] and "SmartDialog" in r["dialogs"]
    check_66(st)
    check_hwc(st)
    check_612(st)
    check_616(st)


def test_splash_hands_over_to_the_main_window():
    """6.13.1: заставка під час запуску передає місце головному вікну й закривається. У 6.13 цього шляху не
    перевіряв жоден тест (самоперевірка створює вікно без заставки), і він зависав у всіх: вікно лишалося прозорим."""
    if not has_qt():
        skip("PyQt6 is not installed")
    rc, out, r = run_script("splash_handoff.py", timeout=120)
    assert rc == 0 and r, tail(out, 40)
    assert r["motion"], "the splash is shown only with animations on — the test must run that way"
    assert r["built"] and r["window_visible"] and r["splash_closed"], r
    assert r["opacity"] == 1.0, "the main window must end fully opaque"
    assert 0 <= r["handoff_ms"] < 1200, f"the hand-over animation did not run (took {r['handoff_ms']} ms)"
    # потік інтерфейсу зайнятий одразу після появи вікна (сторінки будуються): запасний таймер спрацьовує раніше
    # за анімацію, і її запізнілий крок не має лишити вікно напівпрозорим
    rc, out, r = run_script("splash_handoff.py", "block", timeout=120)
    assert rc == 0 and r, tail(out, 40)
    assert r["built"] and r["window_visible"] and r["splash_closed"], r
    assert r["opacity"] == 1.0, f"the main window was left at opacity {r['opacity']} after a busy start"


def test_mining_card():
    """Майнінгова P106-100 (демо): розділ «Ігри на P106-100» — пошук і призначення ігор, Mesa для OpenGL-гри,
    примітка в GPU-тесті й повний відкат."""
    if not has_qt():
        skip("PyQt6 is not installed")
    if IS_WIN:
        skip("demo hardware exists only outside Windows")
    rc, out, r = run_script("ui_smoke.py", "uk", demo="mining", timeout=1500)
    assert rc == 0 and r, tail(out, 80)
    assert not r["errors"], "\n".join(r["errors"])
    assert not r["raw"], r["raw"]
    st = r["steps"]
    assert st["mining_card"], "a mining card must get its own section on the Games page"
    m = st["mining"]
    assert m["rows"] == 4 and m["mesa"] and m["dxvk"], m
    assert m["gpu"] == 5, "4 exe from the scan + the DirectX 9 exe that DXVK puts on the card"
    assert any("DXVK" in t for t in m["texts"]) and any("Mesa" in t for t in m["texts"]), m["texts"]
    assert "P106-100" in m["bench_note"], m["bench_note"]
    assert m["left"] == 0, "Revert all must remove every mining change"
    # Universal GPU Renderer: перевірка DirectX / Vulkan, режими, перевірка рендерингу, аналізатори
    assert "1.4.303" in m["probe"] and "582.78" in m["probe"], m["probe"]
    assert m["checked"] and m["menus"] >= 3 and m["link"] >= 2 and m["shader"], m
    assert st["anticheat_plan"] == [["dxvk", ["anticheat"]]], st["anticheat_plan"]
    d = st["mining_diag"]
    assert d["render"] == "mining" and "render_ok" in d["keys"] and d["fps"], d
    assert d["hist"] >= 2 and d["hist_rows"] > 0, d
    check_66(st)


def test_hwc_groups_cover_every_section_once():
    """7.4: угорі Hardware Center — групи; кожен розділ рівно в одній групі, груп небагато."""
    import ast
    import os
    from _util import ROOT
    tree = ast.parse(open(src_path("pages_hwcenter.py"), encoding="utf-8").read())
    groups = next(ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "GROUPS")
    flat = [s for _g, secs in groups for s in secs]
    assert sorted(flat) == sorted(hwc_sections()) and len(flat) == len(set(flat))
    assert len(groups) <= 7
