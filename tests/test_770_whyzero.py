"""7.7: пояснення, чому розумна оптимізація не дала приросту (whyzero)."""
from _util import ROOT  # noqa: F401 — папки модулів у sys.path

import whyzero as WZ

GROUPS = {"cpu_scheduling": "perf", "disable_services": "svc", "gpu_hw_scheduling": "hw", "msi_gpu": "hw"}


def chk(cid, level, title="t"):
    return {"id": cid, "level": level, "title": title, "detail": "", "fix": None}


def tr(key, **kw):
    return key + ("|" + ",".join(f"{k}={v}" for k, v in sorted(kw.items())) if kw else "")


def test_only_for_zero_or_small_gain():
    assert WZ.needed({"result": "same"})
    assert WZ.needed({"result": "better", "delta": {"avg": 1.5}})
    assert not WZ.needed({"result": "better", "delta": {"avg": 12.0}})
    assert not WZ.needed({"result": "unexplained", "delta": {"avg": -4}})
    assert not WZ.needed(None) and WZ.explain({"result": "better", "delta": {"avg": 26}}, [], GROUPS) == []


def test_limiters_ordered_by_effect_and_capped():
    checks = [chk("xmp", "warn"), chk("refresh", "warn"), chk("display", "warn"), chk("channel", "warn"),
              chk("vbs", "info"), chk("gamemode", "info"), chk("xmp", "ok"), chk("hags", "info"), "junk", None]
    got = WZ.limiters(checks)
    assert [x["id"] for x in got] == ["display", "channel", "xmp"], got
    assert WZ.limiters([chk("vbs", "info"), chk("thermal", "info")]) == [
        {"id": "vbs", "title": "t", "gain": "2–10"}], "only VBS / ReBAR count as info"


def test_gpu_test_with_cpu_side_changes():
    sm = {"result": "same", "provider": "gpu", "measured": ["cpu_scheduling", "disable_services", "msi_gpu"]}
    ok = [chk("xmp", "ok")]
    kinds = [x["kind"] for x in WZ.explain(sm, ok, GROUPS)]
    assert kinds == ["gpu_bound", "tuned"], kinds
    assert [x["kind"] for x in WZ.explain(dict(sm, provider="game"), ok, GROUPS)] == ["tuned"]
    gpu_side = dict(sm, measured=["gpu_hw_scheduling", "msi_gpu", "cpu_scheduling"])
    assert [x["kind"] for x in WZ.explain(gpu_side, ok, GROUPS)] == ["tuned"]
    # перевірки збірки ще не було — «уже налаштований» не стверджуємо
    assert [x["kind"] for x in WZ.explain(sm, [], GROUPS)] == ["gpu_bound"]


def test_limits_replace_tuned_and_text():
    items = WZ.explain({"result": "same", "provider": "game"}, [chk("refresh", "warn", "60 Hz")], GROUPS)
    assert [x["kind"] for x in items] == ["limit"]
    t = WZ.text(items, tr)
    assert t.splitlines()[0] == "wz.head" and "wz.limit_smooth" in t and "60 Hz" in t
    assert WZ.text([], tr) == ""


def test_finding_fixed_by_an_applied_change_is_not_shown():
    vbs = dict(chk("vbs", "info"), fix=("tweak", "disable_vbs"))
    assert WZ.limiters([vbs], applied={"disable_vbs"}) == []
    assert [x["id"] for x in WZ.limiters([vbs])] == ["vbs"]
