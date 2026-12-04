"""7.5: профілі стабільності (stability.py) — фази по черзі, зупинка на першій помилці з хвилиною, WHEA після профілю,
частина, що не запустилася, не вдає «стабільно»; і «Готовність до античитів» (acready.py)."""
import sys

from _util import ROOT

sys.path.insert(0, ROOT)
import acready as AC  # noqa: E402
import hwtests as HT  # noqa: E402
import stability as STB  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class Child:
    """Фальшивий процес тесту: працює seconds, потім done; fail_at — помилка обчислень на цій секунді."""

    def __init__(self, clock, part, seconds, fail_at=None, crash_at=None):
        self.clock, self.part, self.t0, self.seconds = clock, part, clock(), seconds
        self.fail_at, self.crash_at = fail_at, crash_at
        self.stopped = False
        self.cleaned = False

    def poll(self):
        el = self.clock() - self.t0
        if self.crash_at is not None and el >= self.crash_at:
            return dict(state="crash")
        if self.stopped:
            return dict(state="cancelled", t=el)
        st = dict(state="running" if el < self.seconds else "done", t=el, errors=0)
        if self.fail_at is not None and el >= self.fail_at:
            st["errors"] = 3
        return st

    def stop(self):
        self.stopped = True

    def cleanup(self):
        self.cleaned = True


def drive(run, clock, step=5.0, limit=40000):
    for _ in range(limit):
        st = run.poll()
        if st["state"] != "running":
            return st
        clock.t += step
    raise AssertionError("profile never finished")


def starter_for(clock, log, **faults):
    def start(part, seconds):
        f = faults.get(part, {})
        if f.get("refuse"):
            raise RuntimeError("no OpenGL")
        c = Child(clock, part, f.get("seconds", seconds), f.get("fail_at"), f.get("crash_at"))
        log.append((part, round(clock() - 1000)))
        return c
    return start


def test_profiles_add_up():
    assert [STB.minutes(p) for p in STB.ORDER] == [15, 60, 480]


def test_phases_run_in_order_and_pass():
    clock, log = Clock(), []
    run = STB.Run("quick", starter_for(clock, log, vram={"seconds": 60}), lambda since: dict(n=0, fatal=0), clock)
    st = drive(run, clock)
    while st["state"] == "running" or run._whea_thread:
        st = run.poll()
    assert st["state"] == "done" and not st["failures"], st
    parts = [p for p, _t in log]
    assert parts[:3] == ["cpu", "ram", "gpu"] and parts[3:] and set(parts[3:]) == {"vram"}, parts
    assert log[2][1] >= 6 * 60, "the GPU phase starts after the CPU + RAM phase"
    assert len(parts) > 4, "video memory is re-checked in passes until its phase time is up"
    r = STB.result(st, [], "", {})
    assert r["status"] == HT.PASS and r["test"] == "stability", r


def test_first_error_stops_the_profile_with_its_minute():
    clock, log = Clock(), []
    run = STB.Run("standard", starter_for(clock, log, ram={"fail_at": 7 * 60 + 3}), None, clock)
    st = drive(run, clock)
    assert st["failures"] == [dict(part="ram", kind="errors", minute=8)], st["failures"]
    assert [p for p, _t in log] == ["cpu", "ram"], "nothing else starts after an error"
    r = STB.result(st, [], "", {})
    assert r["status"] == HT.FAIL and r["fail_minute"] == 8 and "8" in r["summary"], r


def test_stopped_children_are_not_crashes():
    """Фаза вичерпала час і зупинила тест пам'яті — це не «процес упав»."""
    clock, log = Clock(), []
    run = STB.Run("quick", starter_for(clock, log, ram={"seconds": 10 ** 6}), None, clock)
    st = drive(run, clock)
    assert not st["failures"], st["failures"]


def test_part_that_cannot_start_is_not_stable():
    clock, log = Clock(), []
    run = STB.Run("quick", starter_for(clock, log, gpu={"refuse": True}, vram={"refuse": True}), None, clock)
    st = drive(run, clock)
    assert {e["part"] for e in st["errors_soft"]} == {"gpu", "vram"}
    r = STB.result(st, [], "", {})
    assert r["status"] == HT.WARN, "a skipped GPU phase must not be reported as fully stable"


def test_user_stop_and_overheat():
    clock, log = Clock(), []
    run = STB.Run("night", starter_for(clock, log), None, clock)
    clock.t += 60
    run.poll()
    run.stop()
    st = drive(run, clock)
    assert st["state"] == "cancelled" and not st["failures"]
    assert STB.result(st, [], "", {})["status"] == HT.SKIPPED
    assert STB.result(st, [], "cpu", {})["status"] == HT.FAIL, "an emergency stop is a failure, not «stopped»"


def test_whea_after_the_profile():
    clock, log = Clock(), []
    run = STB.Run("quick", starter_for(clock, log), lambda since: dict(n=4, fatal=0), clock)
    st = drive(run, clock)
    while st["state"] == "running" or run._whea_thread:
        st = run.poll()
    assert STB.result(st, [], "", {})["status"] == HT.WARN
    st["whea"] = dict(n=1, fatal=1)
    assert STB.result(st, [], "", {})["status"] == HT.FAIL


def test_wrong_gpu_is_reported():
    clock = Clock()

    class G(Child):
        def poll(self):
            st = super().poll()
            if st["state"] == "done":
                st["result"] = dict(verdict="stable", idle_gpu="NVIDIA P104-100", gpu="Intel(R) HD Graphics 510")
            return st

    def start(part, seconds):
        return G(clock, part, seconds) if part == "gpu" else Child(clock, part, seconds)
    st = drive(STB.Run("quick", start, None, clock), clock)
    assert any(e["part"] == "gpu" and "HD Graphics 510" in e["error"] for e in st["errors_soft"]), st


# ───────────────────────── готовність до античитів ─────────────────────────
def test_anticheat_requirements_have_sources():
    for a in AC.ANTICHEATS:
        assert a["src"] and all(u.startswith("https://") for u in a["src"]), a["id"]
        assert set(a["need"]) <= set(AC.FEATURES) and set(a["need"].values()) <= {"on", "off", "maybe", "blocks"}
    assert AC.CHECKED.count("-") == 2


def test_anticheat_features_from_raw():
    f = AC.features(dict(build=22631, sb=True, tpm=dict(spec="2.0, 0, 1.59", en=True, act=True),
                         dg=dict(vbs=2, run=[2], avail=[1, 2, 3]), hv=True, vt=False, opts=" NOEXECUTE=OPTIN",
                         kss=None))
    assert f == dict(win11=True, secureboot=True, tpm=True, vbs=True, hvci=True, iommu=True, virt=True,
                     testsign=False, debug=False, kss=False), f
    g = AC.features(dict(build=19045, sb=None, fw="Legacy", tpm=dict(spec="1.2, 2, 3", en=True, act=True), dg=None,
                         hv=False, vt=True, opts=" TESTSIGNING DEBUG=1"))
    assert g["secureboot"] is False and g["tpm"] is False and g["vbs"] is None and g["virt"] is True
    assert g["testsign"] and g["debug"] and g["kss"] is None and g["win11"] is False
    assert AC.features(dict(sbreg=1))["secureboot"] is True
    assert AC.features({})["secureboot"] is None, "unknown is not «off»"


def test_anticheat_verdicts():
    good = dict(win11=True, secureboot=True, tpm=True, vbs=True, hvci=True, iommu=True, virt=True, testsign=False,
                debug=False, kss=False)
    rows = {r["id"]: r for r in AC.evaluate(good)}
    assert all(r["st"] == AC.OK for r in rows.values()), rows
    no_sb = dict(good, secureboot=False, win11=False, hvci=False)
    rows = {r["id"]: r for r in AC.evaluate(no_sb, {"javelin"}, vbs_off_by_us=True)}
    assert rows["javelin"]["st"] == AC.BAD and rows["javelin"]["installed"]
    assert rows["faceit"]["st"] == AC.BAD  # Windows 11 і Secure Boot обов'язкові
    assert rows["vanguard"]["st"] == AC.INFO, "Riot needs TPM / Secure Boot only on Windows 11; HVCI only maybe"
    assert rows["vanguard"]["ours"], "OptimaX turned VBS off itself — say so"
    assert rows["eac"]["st"] == AC.OK
    order = [r["id"] for r in AC.evaluate(no_sb, {"javelin"})]
    assert order[0] == "javelin", "installed anti-cheats come first"
    ts = dict(good, testsign=True, kss=True)
    rows = {r["id"]: r for r in AC.evaluate(ts)}
    assert rows["battleye"]["st"] == AC.BAD and rows["eac"]["st"] == AC.BAD
    unk = {r["id"]: r for r in AC.evaluate({k: None for k in AC.FEATURES})}
    assert all(r["st"] == AC.UNKNOWN for r in unk.values())


def test_anticheat_cache_is_recomputed():
    """settings.json пише будь-яка програма: зі збереженого беремо лише ознаки, стан рахуємо самі."""
    bad = dict(ts=5, features=dict(secureboot=False, tpm="yes"), rows=[dict(id="javelin", st="ok", installed=True,
                                                                              items=[["x", "y", "z"]])])
    r = AC.from_cache(bad)
    rows = {x["id"]: x for x in r["rows"]}
    assert rows["javelin"]["st"] == AC.BAD and rows["javelin"]["installed"]
    assert r["features"]["tpm"] is None
    assert AC.from_cache("junk") == {} and AC.from_cache({"rows": 1}) == {}
    assert AC.report_lines(r)
