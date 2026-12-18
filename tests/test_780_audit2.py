"""7.8 (аудит, другий прохід): лічильник зависань відеодрайвера, температура диска в SMART, профілі ігор з
settings.json."""
from _util import ROOT  # noqa: F401  (шляхи модулів)
import crashlog as CL
import storagehealth as SH


def test_one_tdr_is_one_case():
    ev = [dict(id=4101, prov="Display", ts=1000, props=["nvlddmkm"]),
          dict(id=13, prov="nvlddmkm", ts=1001), dict(id=153, prov="nvlddmkm", ts=1002),
          dict(id=4101, prov="Display", ts=5000)]
    r = CL.gpu_resets(ev)
    assert r["n"] == 2 and r["last"] == 5000 and r["driver"] == "nvlddmkm"


def test_hot_disk_is_caution_not_failure():
    a = dict(current=40, threshold=45, raw=60)
    assert SH.attr_level(0xC2, a) == SH.CAUTION
    assert SH.attr_level(0xBE, a) == SH.CAUTION
    assert SH.attr_level(0x05, dict(current=5, threshold=10, raw=0)) == SH.BAD


def test_bad_profile_shape_is_ignored(monkeypatch):
    import gamedb as GD
    import mining as MG
    monkeypatch.setattr(MG, "profiles", lambda: {"x": {"rating": ["bad"]}, "y": "str"})
    monkeypatch.setattr(MG, "game_key", lambda g: g["k"])
    monkeypatch.setattr(GD, "builtin", lambda g: {})
    monkeypatch.setattr(GD, "engine_of", lambda g: "")
    assert MG.profile({"k": "y"}) == {}
    rec = GD.lookup({"k": "x", "path": "x.exe"})
    assert rec.get("bad") == [] and not rec.get("mode")
