"""7.10: «Для аудіофілів» — корекція навушників (AutoEq), crossfeed, A/B однакової гучності."""
import math

from _util import run_script, tail

import soundcfg as SC
import soundengine as SE

G1 = "{11111111-1111-1111-1111-111111111111}"
G2 = "{33333333-3333-3333-3333-333333333333}"
DLL = "C:\\m.dll"


def state(**hp):
    return SC.clean({"on": True, "preset": "flat", "bands": {}, "hp": dict(dev=G1, name="HD 650", src="a", **hp)})


def test_every_profile_is_usable():
    ms = SE.models()
    assert len(ms) > 5000 and len({m[0].casefold() for m in ms}) == len(ms)
    for name, src, bands in ms:
        s = state(bands=bands)
        assert name == SC._name(name, 90) and src == SC._name(src, 40), name
        assert [b[0] for b in s["hp"]["bands"]] == [b[0] for b in bands], name
        assert all(abs(a[2] - b[2]) < 0.06 and abs(a[3] - b[3]) < 0.01 for a, b in zip(s["hp"]["bands"], bands)), name
    for m in ms[::400]:  # жоден профіль не хрипить, навіть разом із басовим пресетом
        s = SC.choose_preset(state(bands=m[2]), "bass")
        hp = s["hp"]["bands"]
        assert max(SC.response(SC.ear_bands(s, "both") + hp)) + SC.preamp(s) + SC.hp_preamp(s) <= 0.11, m[0]


def test_search():
    assert SE.find_models("hd 650")[0][0] == "Sennheiser HD 650" == SE.find_models("650 sennheiser")[0][0]
    assert any("WH-1000XM4" in m[0] for m in SE.find_models("wh1000xm4"))
    assert SE.find_models("") == SE.find_models(" - ") == SE.find_models("немає такої") == []


def test_garbage_state():
    for bad in (None, 5, [], {"dev": "x", "name": 5, "bands": "z", "feed": "9"}, {"dev": G1 + "\n", "feed": float("nan")}):
        assert SC.clean({"hp": bad})["hp"] == SC.HP
    assert SC.clean({"hp": {"dev": G1, "feed": 99}})["hp"]["feed"] == 3
    assert SC.clean({"hp": {"dev": G1, "bands": [SC.P(100, 3)]}})["hp"]["bands"] == [], "без назви корекції немає"


def test_only_the_chosen_device_is_corrected():
    s = state(bands=[SC.P(100, 6)], feed=2)
    t = SC.config_text(s, [G1, G2], [], DLL)
    part = t[t.index(f"Device: {G1}\r\n"):]
    assert "Gain 6.00 dB" in part and "Preamp: -6" in part and SC.FEED_CHUNK[2] in part
    assert part.index(f"Device: {G1}; {G2}") > part.index(SC.FEED_CHUNK[2]), "далі — знову всі пристрої"
    assert "Gain 6.00" not in SC.config_text(s, [G2], [], DLL)
    assert "VSTPlugin" not in SC.config_text(s, [G1], [], ""), "без модуля немає й crossfeed"
    assert SC.hp_bands(s, G2) == [] == SC.hp_bands(SC.clean({}), "")


def test_ab_is_equally_loud():
    s = SC.choose_preset(state(bands=[SC.P(100, 6, 0.7, "LS"), SC.P(3000, -5)], feed=3), "warzone")
    t = SC.config_text(s, [G1, G2], [], DLL, True)
    assert "Filter" not in t and "VST" not in t and "Include" not in t and t.count("Preamp") == 2
    for g in (G1, G2):
        resp = [a + b for a, b in zip(SC.response(SC.ear_bands(s, "both") + SC.hp_bands(s, g)),
                                      SC.feed_response(3 if g == G1 else 0))]
        loud = 10 * math.log10(sum(10 ** (x / 10) for x in resp) / len(resp))
        pre = SC.preamp(s) + (SC.hp_preamp(s) if g == G1 else 0)
        assert abs(loud + pre + SC.makeup(s) - SC.matched(s, g)) < 0.11
    assert SC.matched(SC.clean({"on": True, "preset": "flat", "bands": {}}), G1) == 0


def test_page():
    rc, out, r = run_script("audiophile_ui.py", timeout=300)
    assert rc == 0 and r, tail(out)
    assert not r["errors"], r["errors"]
    assert r["picked"] == ["Sennheiser HD 650", "{11111111-1111-1111-1111-111111111111}", True] and r["feed"] == 2
    assert r["ab"] == [True, True, False], "пішли зі сторінки — обробка повернулася"
    assert r["removed"] == ["", 2]
