"""7.9: звіти 7.8 з ноутбуків (−1,7…−20,5% і жодного плюса): холодні заміри «до» проти гарячих «після», тест одразу
після перезавантаження, відкат лише за середнім FPS і бот, що не казав, чим закінчилося."""
import math
import os
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT  # noqa: E402

sys.path.insert(0, ROOT)
import abtest as AB  # noqa: E402


def drive(measure, boot=(), **kw):
    s = AB.Session([f"t{i}" for i in range(11)], list(boot), [], **kw)
    acts, applied = [], set()
    for _ in range(400):
        a = s.next()
        acts.append(a)
        if a["do"] == "done":
            return s, acts
        if a["do"] == "measure":
            f = measure(a["label"], acts)
            s.feed({"avg": f, "low1": f * 0.7})
        elif a["do"] == "apply":
            applied |= set(a["ids"])
            s.ok(applied=sorted(applied))
        else:
            applied -= set(a.get("ids", []))
            s.ok()
    raise AssertionError("session did not finish")


def warming(seed):
    """Зміни нічого не дають: холодний ноутбук починає на 6% швидше й осідає за кілька замірів."""
    rnd = random.Random(seed)
    n = [0]

    def f(_label, _acts):
        n[0] += 1
        return 100 * (1 + 0.06 * math.exp(-(n[0] - 1) / 2)) * rnd.gauss(1, 0.01)
    return f


def test_warming_laptop_is_not_reported_as_worse(monkeypatch):
    monkeypatch.setattr(AB, "DESK_MAX", 0)  # як до 7.9: без жодного прогріву
    cold = [drive(warming(i))[0].result for i in range(200)]
    warm = [drive(warming(i), laptop=True)[0].result for i in range(200)]
    assert cold.count("unexplained") + cold.count("fixed") >= 30, "симуляція мала б показувати проблему"
    assert warm.count("unexplained") + warm.count("fixed") <= 8, warm


def labels(acts):
    return [a.get("label") or a["do"] for a in acts]


def test_settle_is_longer_on_a_laptop():
    s, acts = drive(lambda *_: 100.0, laptop=True)
    lb = labels(acts)
    assert lb[:4] == ["settle"] * AB.SETTLE_RUNS + ["base"]
    i = lb.index("apply")
    assert lb[i + 1:i + 5] == ["settle"] * AB.SETTLE_RUNS + ["after"]
    assert s.summary()["runs"] == {"base": 3, "after": 3}
    desk = labels(drive(lambda *_: 100.0)[1])  # 7.9 (аудит 2): настільний ПК теж гріється — прогрів коротший
    assert desk[:3] == ["settle", "settle", "base"] and desk[desk.index("apply") + 1:][:2] == ["settle", "after"]
    assert desk.count("settle") == 3
    assert "settle" not in labels(drive(lambda *_: 100.0, laptop=True, provider="game", game="g.exe")[1])


def test_after_reboot_any_pc_waits_for_calm():
    """Автозапуск після входу забирає FPS: перші заміри — прогрів, а не «після»."""
    def f(label, acts):
        lb = labels(acts)
        if "reboot" not in lb:
            return 100.0
        return {1: 60.0, 2: 80.0, 3: 97.0}.get(len(lb) - lb.index("reboot") - 1, 100.0)
    s, acts = drive(f, boot=["b0"])
    assert labels(acts).count("settle") > AB.SETTLE_RUNS and s.result == "same", (labels(acts), s.result)
    assert min(m["avg"] for m in s.after) == 100.0


def test_settle_has_a_limit():
    k = iter(range(10 ** 6))
    s, _ = drive(lambda *_: 100.0 + 15 * (next(k) % 2), laptop=True)
    assert len(s.warm) <= AB.SETTLE_MAX


def test_noisy_after_gets_more_runs():
    vals = iter([100.0, 70.0, 101.0] + [100.0, 101.0] * 200)
    s, acts = drive(lambda label, _a: next(vals) if label == "after" else 100.0)
    assert len(s.after) > 3 and len(s.after) <= AB.BASE_RUNS_PRECISE


def test_settle_survives_resume():
    s = AB.Session(["t"], [], [], laptop=True)
    s.next()
    s.feed({"avg": 100.0, "low1": 70.0})
    r = AB.Session.from_dict(s.to_dict())
    assert r.laptop == 1 and len(r.warm) == 1 and r.next()["label"] == "settle"


def test_lean_down_looks_at_low1_too():
    assert AB.lean_down({"result": "blind", "delta": {"avg": 0.0, "low1": -15.4}})
    assert AB.lean_down({"result": "blind", "delta": {"avg": -3.6, "low1": 1.0}})
    assert not AB.lean_down({"result": "blind", "delta": {"avg": 1.0, "low1": 2.0}})
    assert not AB.lean_down({"result": "same", "delta": {"avg": -1.0, "low1": -1.0}})


def test_payload_tells_the_outcome():
    import telemetry as TM
    p = TM.payload("smart", {"cpu": "i7"}, {"base": {"avg": 336}, "final": {"avg": 267}, "result": "blind",
                                            "kept": ["a"], "reverted": 14})
    assert p["res"] == "blind" and p["reverted"] == 14 and p["kept"] == 1
