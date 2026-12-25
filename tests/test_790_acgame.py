"""7.9: готовність до античита на картці гри (acready.for_game) і ізоляція ядра з FACEIT / Vanguard."""
from test_audit_790_design import run

import acready as AR
import engine as E
import hardware as H


def res(inst=(), **f):
    base = dict(win11=True, tpm=True, secureboot=True, vbs=True, hvci=True, iommu=True, virt=True, testsign=False,
                debug=False, kss=False)
    return dict(rows=AR.evaluate({**base, **f}, set(inst)))


def test_ids_only_for_games_named_in_sources():
    ids = AR.ids_for_game
    assert ids("VALORANT", ["vanguard"]) == ["vanguard"]
    assert ids("League of Legends", ["vanguard"]) == ["vanguard_lol"]
    assert ids("Call of Duty®", ["ricochet"]) == ["ricochet"]
    assert ids("Call of Duty®: Modern Warfare® (2019)", ["ricochet"]) == []
    assert ids("Battlefield™ 6", ["javelin"]) == ["javelin"] and ids("Battlefield 2042", ["javelin"]) == []
    assert ids("Counter-Strike 2", [], {"faceit"}) == ["faceit"] and ids("Counter-Strike 2") == []
    assert ids("Minecraft", [], {"faceit"}) == [] and ids(None, None, None) == []


def test_line_says_what_is_wrong():
    st, text = AR.game_line(AR.for_game(res(tpm=False, secureboot=False), "VALORANT", ["vanguard"]))
    assert st == AR.BAD and "TPM 2.0" in text and "Secure Boot" in text and "IOMMU" not in text
    st, _t = AR.game_line(AR.for_game(res(iommu=False), "VALORANT", ["vanguard"]))
    assert st == AR.OK, "a possible requirement is not a block"
    st, _t = AR.game_line(AR.for_game(res(kss=True), "Apex Legends", ["eac"]))
    assert st == AR.WARN
    assert AR.game_line(AR.for_game(res(tpm=None), "VALORANT", ["vanguard"])) == ("", ""), "unknown is not «ready»"
    assert AR.game_line(AR.for_game({}, "VALORANT", ["vanguard"])) == ("", "")
    assert AR.for_game(res(secureboot=False, inst={"faceit"}), "Counter-Strike 2")[0]["id"] == "faceit"


def test_core_isolation_is_not_suggested_with_anticheat(monkeypatch):
    t = E.BY_ID["disable_vbs"]
    assert E.compat(t, {"ac_vbs": True})[0] == "warn" and not E.auto_ok(t, {"ac_vbs": True})
    assert E.compat(t, {"build": 26100})[0] == "ok"
    seen = []
    monkeypatch.setattr(E, "reg_get", lambda k, n: seen.append(k) or ((4, 1) if k.endswith("\\vgk") else None))
    assert H.needs_core_isolation() is True
    monkeypatch.setattr(E, "reg_get", lambda k, n: (4, 1) if "BEService" in k else None)
    assert H.needs_core_isolation() is False, "BattlEye does not need VBS"


def test_library_card_shows_it():
    """Картка гри: рядок і кнопка з'являються лише тоді, коли античит справді не пустить."""
    r = run("""
import acready as AR
from pages_library import LibraryPage
class Main:
    hw, pages, calls = {}, {}, []
    def run_quick(self, title, job, busy=None, on_done=None, ok_msg=None, silent=False): self.calls.append(title)
    def go(self, key): pass
m = Main()
import library as LB
LB.games = lambda: [{"key": "x"}]
LB.due = lambda: False
LibraryPage.show_games = lambda self, g: None
p = LibraryPage(m)
valo = dict(key="v", name="VALORANT", dir=r"C:\\Riot Games\\VALORANT", exes=["valorant.exe"], store="mine")
other = dict(key="m", name="Minecraft", dir=r"C:\\mc", exes=["mc.exe"], store="mine")
good = AR.features(AR.DEMO_FACTS["gaming"])
out = []
def show(g, f):
    F.CFG["ac_last"] = dict(ts=1, features=f, rows=[])
    p.sync_ready(g)
    out.append([p.det_ready.text(), p.btn_ready.isHidden()])
show(valo, {**good, "secureboot": False}); show(valo, good); show(other, {**good, "secureboot": False})
n = len([c for c in m.calls if c == __import__("i18n").tr("ac.title")])
print("RESULT " + json.dumps({"out": out, "checks": n}))
""")
    bad, ok, none = r["out"]
    assert "Secure Boot" in bad[0] and bad[1] is False
    assert ok[0] and ok[1] is True and none == ["", True]
    assert r["checks"] == 1, "стан системи читаємо раз за запуск"
