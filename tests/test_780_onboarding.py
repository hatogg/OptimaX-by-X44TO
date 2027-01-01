"""7.8: знайомство на першому запуску й проста головна для новачків (tests/scripts/onboarding_ui.py)."""
from _util import run_script, tail, cases


def test_purpose_picks_a_careful_plan():
    import modes as MD
    gaming = {"device": "gaming", "ram_gb": 32}
    weak = {"device": "old", "ram_gb": 4}
    assert MD.for_purpose("games", gaming) == "gaming" and MD.for_purpose("", gaming) == "gaming"
    assert MD.for_purpose("work", gaming) == "safe" and MD.for_purpose("mix", gaming) == "safe"
    assert MD.for_purpose("work", weak) == "lowend" and MD.for_purpose("games", weak) == "lowend"
    import onboarding as OB
    assert OB.default_purpose(gaming) == "games" and OB.default_purpose({"device": "laptop"}) == "mix"


@cases("lang", ["uk", "en"])
def test_first_run_welcome_then_simple_home(lang):
    rc, out, r = run_script("onboarding_ui.py", lang, timeout=600)
    assert rc == 0 and r, tail(out)
    assert not r["errors"], r["errors"]
    assert r["first_run"] and not r["onboarded_before"] and r["shown"], r
    d = r["dialog"]
    assert d["step1"][1] == 3 and not d["step1"][3]
    assert d["step1"][4] == "mix" and d["step1"][2] == "games" and d["step1"][5] == ["games"]  # за залізом
    assert d["kept"] == "work"  # вибір людини аналіз не перебиває
    assert d["step2"][1] == ["simple", "full"] and d["step2"][2] == "simple"
    assert d["step3"][2] and d["step3"][3] == 4  # «Пізніше» і чотири пункти «зміни можна повернути»
    assert d["result"] == {"purpose": "work", "simple": True, "start": True}
    # відповіді збережено: простий вигляд, меню з підписами, обережний план у перегляді змін
    assert r["expect_mode"] in ("safe", "lowend")
    assert r["cfg"] == {"onboarded": True, "purpose": "work", "simple": True, "pinned": True,
                        "mode": r["expect_mode"]}, r
    assert r["on_optimize"]
    assert r["nav"] == ["home", "eco", "diagnose", "backup", "settings"], r["nav"]  # без ігрових розділів
    h = r["home"]
    assert h["next"] and h["safe"] and h["tiles"] == 3 and not h["live"] and not h["bottom"] and not h["reanalyze"]
    assert h["title"] == r["nav_home"]
    assert r["legal"] == [True, False, False, True], r["legal"]
    f = r["full"]
    assert f["live"] and f["bottom"] and not f["next"] and f["library"] and f["nav_home"] != r["nav_home"]
    assert r["again"] == {"first_run_after": False, "dialogs": 1}
    assert r["tray"] == {"pending": True, "dialogs": 1, "shown": True, "onboarded": True}, r["tray"]
