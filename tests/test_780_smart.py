"""7.8: звіт i5-3570K + P106 — GPU-тест, 3+3 заміри з розкидом ~3,5%, похибка ±10%: −9,8% записано як «без змін», а
11 змін лишились. Тепер заміри «до» додаються до похибки ≤ 4%, «після» — стільки ж, а коли похибка все одно понад 5% —
чесне «тест не бачить різниці», без пошуку шкоди наосліп і без запису «без ефекту» в докази змін."""
import os
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT

sys.path.insert(0, ROOT)
import abtest as AB  # noqa: E402
import whyzero as WZ  # noqa: E402


def drive(measure, n_live=11, provider="gpu", limit=400):
    live = [f"t{i}" for i in range(n_live)]
    s = AB.Session(live, [], [], provider=provider, game="g.exe" if provider == "game" else None)
    applied, acts = set(), []
    for _ in range(limit):
        a = s.next()
        acts.append(a)
        if a["do"] == "done":
            return s, acts
        if a["do"] == "measure":
            f = measure(a["label"], applied)
            s.feed({"avg": f, "low1": f * 0.8})
        elif a["do"] == "apply":
            applied |= set(a["ids"])
            s.ok(applied=sorted(applied))
        elif a["do"] == "undo":
            applied -= set(a["ids"])
            s.ok()
        else:
            s.ok()
    raise AssertionError("session did not finish")


def noisy(cv, harm=0.0, culprit="t3", seed=0):
    rnd = random.Random(seed)
    # прогрів (7.9: і на настільному ПК) у порівняння не йде — і випадкових чисел у сесії не забирає
    return lambda label, applied: 100 if label == "settle" else \
        100 * (1 - harm * (culprit in applied)) * rnd.gauss(1, cv)


def test_noisy_baseline_gets_more_runs_and_after_matches():
    """Розкид ~3,5%: трьох замірів «до» замало для похибки ≤ 4% — їх більше, а «після» стільки ж."""
    s, acts = drive(noisy(0.035, seed=3))
    labels = [a.get("label") for a in acts if a["do"] == "measure"]
    assert "base_prec" in labels, labels
    nb = len(s.base)
    assert AB.BASE_RUNS < nb <= AB.BASE_RUNS_PRECISE
    assert len([x for x in labels if x == "after"]) == max(AB.AFTER_RUNS, nb)
    prec = [a for a in acts if a.get("label") == "base_prec"][0]
    assert prec["of"] == AB.BASE_RUNS_PRECISE and prec["m"] > AB.TARGET_MARGIN * 100


def test_stable_baseline_stays_at_three_runs():
    s, acts = drive(noisy(0.005, seed=1))
    assert len(s.base) == AB.BASE_RUNS and not any(a.get("label") == "base_prec" for a in acts)


def test_real_harm_is_found_instead_of_no_change():
    """Зміна, що забирає 10% FPS, при розкиді 3,5%: у 7.7.1 частина сесій писала «без змін»; тепер її знаходять."""
    found = same = 0
    for seed in range(40):
        s, _ = drive(noisy(0.035, harm=0.10, seed=seed))
        found += "t3" in s.removed
        same += s.result == "same"
    assert found >= 25 and same == 0, (found, same)


def test_blind_result_when_margin_stays_too_big():
    """Розкид ~6% (до 10% — ще не «нестабільно»): похибка понад 5% — «тест не бачить різниці», без пошуку шкоди."""
    seen = 0
    for seed in range(20):
        s, acts = drive(noisy(0.06, seed=seed))
        if s.result != "blind":
            continue
        seen += 1
        assert s.margin("avg") > AB.BLIND_MARGIN
        after_apply = acts[[i for i, a in enumerate(acts) if a["do"] == "apply"][0] + 1:]
        assert not any(a["do"] == "undo" for a in after_apply), "blind не шукає шкоду в шумі"
        ev = [kw for k, kw in s.events if k == "sm.ev_blind"]
        assert ev and ev[0]["m"] >= AB.BLIND_MARGIN * 100
    assert seen >= 10, seen


def test_game_provider_is_capped_at_five_base_runs():
    """У грі кожен замір просить людину — заради точності не більше BASE_RUNS_MAX."""
    s, _ = drive(noisy(0.05, seed=2), provider="game")
    assert len(s.base) <= AB.BASE_RUNS_MAX


def test_blind_and_wide_same_are_not_no_effect_evidence():
    ev = AB.update_evidence({}, {"result": "blind", "margin": 10.4, "measured": ["a"], "delta": {"avg": -9.8}})
    assert "none" not in ev.get("a", {})
    ev = AB.update_evidence({}, {"result": "same", "margin": 8.0, "measured": ["a"], "delta": {"avg": 1.0}})
    assert "none" not in ev.get("a", {})
    ev = AB.update_evidence({}, {"result": "same", "margin": 3.0, "measured": ["a"], "delta": {"avg": 1.0}})
    assert ev["a"]["none"] == 1


def test_resume_keeps_precision_pending():
    s = AB.Session(["perf_x"], [], [])
    s.base = [{"avg": 100.0, "low1": 80.0}, {"avg": 93.0, "low1": 75.0}, {"avg": 104.0, "low1": 83.0}]
    s.stage = "base"
    a = s.next()
    assert a["label"] == "base_prec"
    s.feed({"avg": 99.0, "low1": 80.0})
    assert len(s.base) == 4


def test_whyzero_explains_blind_and_mining_ceiling():
    from i18n import tr
    sm = {"result": "blind", "provider": "gpu", "measured": []}
    assert WZ.needed(sm)
    checks = [{"id": "mining", "level": "info", "title": "Майнінгова відеокарта P106-100", "fix": ("hint", "mining")}]
    items = WZ.explain(sm, checks, {})
    assert items and items[0]["id"] == "mining"
    txt = WZ.text(items, tr)
    assert "P106-100" in txt and "DXVK" in txt


def test_smart_ui_reverts_blind_leaning_down_and_hints_gpu_test():
    src = open(os.path.join(ROOT, "src", "ui", "smart_ui.py"), encoding="utf-8").read()
    assert "AB.lean_down(sm)" in src and '"blind": "warn"' in src
    assert "self.gpu_hint.setVisible(not game)" in src
    assert "sm.done_log_m" in src
