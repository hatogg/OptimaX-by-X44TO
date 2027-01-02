"""7.10: процесорний тест (native/src/gamecpu.rs), розумна оптимізація з ним і замір «до / після» нової пам'яті."""
import os
import time

from _util import skip
from test_790_laptop import run
from test_7100_smart import DIALOG

import abtest as AB
import features as F
import hwtests as HT
import native as NV
import smart_ui as SU
import telemetry as TM


def test_real_run(monkeypatch):
    exe = NV._dev_path()
    if not os.path.isfile(exe):
        skip("optimax-native is not built")
    monkeypatch.setattr(NV, "info", lambda: dict(NV.self_test(exe), path=exe))  # на Windows довіряють лише Program Files
    assert NV.available("gamecpu")
    monkeypatch.setattr(HT, "GAMECPU_SECONDS", 2)
    r = HT.GameCpuRun()
    t0, seen = time.time(), set()
    while time.time() - t0 < 60:
        st = r.poll()
        seen.add(st["state"])
        if st["state"] in ("done", "error", "cancelled"):
            break
        time.sleep(0.1)
    r.cleanup()
    m = st["result"]
    assert st["state"] == "done" and "running" in seen and st["duration"] == 2, st
    assert m["avg"] > m["low1"] >= m["low01"] > 0 and 1 < m["lat_ns"] < 5000 and m["bw_gbs"] > 0.1, m
    r = HT.GameCpuRun()
    time.sleep(1)
    r.stop()
    while r.p.alive and time.time() - t0 < 90:
        time.sleep(0.1)
    assert r.poll()["state"] == "cancelled"
    r.cleanup()


def test_session_measures_like_the_gpu_test():
    s = AB.Session(["t"], [], [], provider="cpu")
    assert s.max_base() == AB.BASE_RUNS_PRECISE and s.settling()
    assert AB.Session.from_dict(s.to_dict()).provider == "cpu"
    assert AB.Session(["t"], provider="game").max_base() == AB.BASE_RUNS_MAX
    sm = dict(base=dict(avg=200), final=dict(avg=210), result="better", mode="new")
    assert TM.payload("smart", {}, dict(sm, provider="cpu"))["mode"] == "new_cpu"
    assert TM.payload("smart", {}, dict(sm, provider="gpu"))["mode"] == "new"


def test_memory_compare():
    def runs(x):
        return [dict(avg=x + d, low1=(x + d) * 0.7, low01=x / 2) for d in (-1, 0, 1, 0)]
    r = AB.compare(runs(200), runs(230))
    assert r["result"] == "better" and r["avg"] == 15 and r["margin"] < 3
    assert AB.compare(runs(200), runs(201))["result"] == "same" and AB.compare(runs(200), runs(180))["result"] == "worse"


def test_when_to_ask_again(monkeypatch):
    run_ = dict(avg=200.0, low1=150.0)
    d = dict(ts=int(time.time()) - 60, ram=[2133, 1], runs=[run_] * 4)
    hw = dict(ram_speed=2133, ram_modules=1)
    cases = [(d, hw, False), (d, dict(hw, ram_speed=3200), True), (d, dict(hw, ram_modules=2), True),
             (d, dict(hw, ram_speed=0), False), (d, {}, False), (None, hw, False),
             (dict(d, ts=5), dict(hw, ram_speed=3200), False), (dict(d, ram=["x", 1]), dict(hw, ram_speed=3200), False),
             (dict(d, runs="x"), dict(hw, ram_speed=3200), False), (dict(d, runs=[5, {}]), dict(hw, ram_speed=3200), False)]
    monkeypatch.setattr(HT, "gamecpu_ready", lambda: True)
    for cfg, now, want in cases:
        monkeypatch.setitem(F.CFG.data, "mem_check", cfg)
        assert SU.mem_due(now) is want, (cfg, now)


def test_before_and_after_in_the_window():
    r = run(DIALOG + """
GB.DemoRun.SPEED = 2000
m.hw = dict(hw, ram_speed=2133, ram_modules=1)
m.checks = [dict(id="xmp", level="warn", title="XMP", detail="BIOS", fix=("hint", "bios"))]
fixed, said = [], []
m.do_fix = lambda *a: fixed.append(a)
SU.Ask.info = staticmethod(lambda *a: said.append(a[1]))
SU.Ask.ask = staticmethod(lambda *a, **k: True)
def go(self):
    self.show()
    t0 = time.time()
    while not self.over and time.time() - t0 < 60:
        app.processEvents(); time.sleep(0.01)
    out.append([self.t.text(), self.d.text(), self.status.text(), len(self.runs)])
    return self.result()
out = []
SU.MemDialog.exec = go
SU.FirstDialog.exec = lambda self: (self._pick(("hint", "bios"), True), 0)[1]
res = {"go": SU.first_things(m)}
res["saved"] = [F.CFG["mem_check"]["ram"], len(F.CFG["mem_check"]["runs"])]
res["due"] = SU.mem_due(m.hw)
m.hw = dict(m.hw, ram_speed=3200)
GB.DEMO_FPS = {k: v * 1.2 for k, v in GB.DEMO_FPS.items()}
SU.mem_resume(m)
res.update(fixed=fixed, said=len(said), out=out, left=F.CFG["mem_check"])
print("RESULT " + json.dumps(res))
""")
    assert r["go"] is False and r["saved"] == [[2133, 1], 4] and r["due"] is False and r["fixed"] == [["hint", "bios"]], r
    assert r["said"] == 1 and r["left"] is None and len(r["out"]) == 2, r
    t, d, s, n = r["out"][1]
    assert n == 4 and "2133" in d and "3200" in d and "+2" in s, r


def test_smart_dialog_with_the_cpu_test():
    r = run(DIALOG + """
GB.DemoRun.SPEED = 3000
s = AB.Session(ids, [], [], provider="cpu")
d = SU.SmartDialog(m, s); d.started = True
d.step(); wait(d, 90)
print("RESULT " + json.dumps({"ok": d.finished_ok, "res": s.result, "gpu": d.gpu_plan, "text": d.res_d.text(),
                              "share": d.btn_share.isHidden(), "how": SU.tr("sm.cpu_note")}))
""")
    assert r["ok"] and r["res"] and r["gpu"] is None and r["how"] in r["text"] and r["share"], r
