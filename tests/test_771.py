"""7.7.1: звіт 7.7.0 — ноутбук (Core Ultra 7 255HX + RTX 5060 Laptop), GPU-тест 385 → 219 FPS після розумної
оптимізації, похибка ±30.9%, причину не знайдено, 34 зміни лишились. План ноутбука без «максимуму процесора»,
нестабільні заміри «до» зупиняють сесію ще до змін, а доведене погіршення без причини відкочується саме."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT

sys.path.insert(0, ROOT)
import abtest as AB  # noqa: E402


def drive(measure, n_live=6, limit=200, mode="new"):
    live = [f"t{i}" for i in range(n_live)]
    applied, labels = set(), []
    s = AB.Session(live, [], [])
    s.mode = mode
    for i in range(limit):
        a = s.next()
        if a["do"] == "done":
            return s, labels, applied
        if a["do"] == "measure":
            if a["label"] != "settle":  # прогрів GPU-тесту в порівняння не йде
                labels.append(a["label"])
            s.feed(measure(a["label"], applied, i))
        elif a["do"] == "apply":
            applied |= set(a["ids"])
            s.ok(applied=sorted(applied))
        elif a["do"] == "undo":
            applied -= set(a["ids"])
            s.ok()
        else:
            s.ok()
    raise AssertionError("session did not finish")


def test_unstable_baseline_stops_before_any_change():
    """Ноутбук гріється: заміри «до» стрибають на ±30% — і після двох додаткових нічого не застосовано."""
    jumpy = iter([385, 250, 330, 230, 360])

    def m(label, applied, i):
        v = next(jumpy) if label in ("base", "base_more") else 300
        return {"avg": v, "low1": v * 0.13}
    s, labels, applied = drive(m)
    sm = s.summary()
    assert labels == ["base"] * AB.BASE_RUNS + ["base_more"] * (AB.BASE_RUNS_MAX - AB.BASE_RUNS), labels
    assert sm["result"] == "unstable" and not applied and not sm["removed"], sm
    assert sm["delta"] is None and sm["runs"] == {"base": AB.BASE_RUNS_MAX, "after": 0}, sm
    assert ("sm.ev_unstable", {"n": 0}) in s.events


def test_baseline_that_settles_goes_on():
    """Один невдалий замір «до»: додаткові заміри його розбавляють — далі звичайна сесія."""
    vals = iter([200, 160, 201, 199, 200])

    def m(label, applied, i):
        if label in ("base", "base_more"):
            v = next(vals)
            return {"avg": v, "low1": v * 0.8}
        return {"avg": 204, "low1": 163}
    s, labels, applied = drive(m)
    assert labels[:4] == ["base", "base", "base", "base_more"], labels
    assert s.result != "unstable" and applied, (s.result, labels)


def test_normal_spread_takes_no_extra_runs():
    vals = iter([100, 103, 97])

    def m(label, applied, i):
        if label == "base":
            v = next(vals)
            return {"avg": v, "low1": v * 0.8}
        return {"avg": 100, "low1": 80}
    s, labels, _ = drive(m)
    assert "base_more" not in labels and s.result in ("same", "better"), (s.result, labels)


def test_audit_never_stops_with_changes_rolled_back():
    """«Перевірка» спершу відкочує застосовані зміни — зупинитись там означало б лишити їх відкоченими."""
    jumpy = iter([385, 250, 330])

    def m(label, applied, i):
        v = next(jumpy) if label == "base" else 300
        return {"avg": v, "low1": v * 0.13}
    s, labels, _ = drive(m, mode="audit")
    assert s.result != "unstable" and "base_more" not in labels, (s.result, labels)


def test_unstable_session_survives_resume():
    s = AB.Session(["a"], [], [])
    s.base = [{"avg": 385, "low1": 50, "low01": 40}, {"avg": 250, "low1": 30, "low01": 20},
              {"avg": 330, "low1": 40, "low01": 30}]
    s.stage = "base"
    from types import SimpleNamespace as NS
    tw = {"a": NS(group="perf", reversible=True, custom=False, reboot=False, risky="", retired="", p="F")}
    r = AB.Session.from_dict(s.to_dict(), tw)
    a = r.next()
    assert a["do"] == "measure" and a["label"] == "base_more" and a["n"] == 4, a


def test_smart_ui_reverts_unexplained_by_itself():
    src = open(os.path.join(ROOT, "src", "ui", "smart_ui.py"), encoding="utf-8").read()
    assert "self._auto_revert(auto, sm)" in src and '"unstable": "warn"' in src
    assert "self._after_revert = (sm, [i for i in ids if i not in left])" in src
    assert "self._offer_stats(*self._after_revert)" in src  # анонімний звіт — після відкату
