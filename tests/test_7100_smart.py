"""7.10: розумна оптимізація — контрольний замір після відкату, слабка графіка, мобільні процесори, «Спершу головне»."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_790_laptop import run

import abtest as AB
import hardware as H
import telemetry as TM
import whyzero as WZ


def session(base, verify, low=0.6):
    s = AB.Session(["t"], [], [])
    s.base = [dict(avg=x, low1=x * low, low01=x * low) for x in base]
    s.stage, s.result = "verify", "same"
    for x in verify:
        assert s.next()["label"] == "verify"
        s.feed(dict(avg=x, low1=x * low))
    return s


def test_check_after_rollback():
    base = [263, 264, 262, 263]
    assert session(base, [262, 263, 264]).verify_result() == "back"
    assert session(base, [253, 254, 253.5]).verify_result() == "low", "звіт RTX 4050: винні не зміни"
    assert session(base, [200, 263, 310]).verify_result() == "unclear"
    assert session(base, [262]).verify_result() == ""
    s = session(base, [262, 263, 264])
    assert s.next() == {"do": "done", "result": "same"}
    s = session(base, [262, 263, 264])
    for m in s.verify:
        m["low1"] = 90.0
    assert s.verify_result() == "low", "і за 1% low"


def test_scene_is_remembered():
    s = AB.Session(["t"], [], [])
    s.scene = "lite"
    assert AB.Session.from_dict(s.to_dict()).scene == "lite"
    assert AB.Session.from_dict(dict(s.to_dict(), scene="..\\x")).scene == ""


def test_slow_fps_is_precise():
    import gpubench as GB
    assert GB.frame_stats([800.0] * 30)["avg"] == 1.25 and GB.frame_stats([1000 / 144.04] * 300)["avg"] == 144.0
    assert set(GB.QUALITIES["lite"]) == set(GB.QUALITY) and "lite" in GB.PRESETS and "lite" in GB.DEMO_SCALE


@pytest.mark.parametrize("cpu,mobile", [
    ("Intel(R) Core(TM) i3-7100U CPU @ 2.40GHz", 1), ("11th Gen Intel(R) Core(TM) i5-1145G7 @ 2.60GHz", 1),
    ("13th Gen Intel(R) Core(TM) i7-1360P", 1), ("Intel(R) Core(TM) Ultra 7 255HX", 1), ("Intel(R) Core(TM) 5 120U", 1),
    ("Intel(R) Core(TM) i7-4700MQ CPU", 1), ("AMD Ryzen 7 7435HS", 1), ("AMD Ryzen 5 5500U with Radeon Graphics", 1),
    ("Intel(R) Core(TM) i7-14700KF", 0), ("Intel(R) Core(TM) Ultra 9 285K", 0), ("AMD Ryzen 5 5600G with Radeon", 0),
    ("AMD Ryzen 7 9800X3D 8-Core Processor", 0), ("Intel(R) Core(TM) i5-3570K CPU @ 3.40GHz", 0),
    ("Intel(R) Core(TM) i5-11400 @ 2.60GHz", 0), ("Intel(R) Core(TM) i7-8700T", 0), ("AMD Ryzen 5 5500", 0), ("", 0)])
def test_mobile_cpu(cpu, mobile):
    assert bool(H.MOBILE_CPU.search(cpu)) == bool(mobile)


def test_first_things():
    def c(i, lvl, fix=None):
        return dict(id=i, level=lvl, title=i.upper(), detail="як", fix=fix)
    checks = [c("xmp", "warn", ("hint", "bios")), c("channel", "warn"), c("refresh", "warn"), c("mining", "info"),
              c("disk", "info"), c("vbs", "info", ("tweak", "disable_vbs"))]
    got = WZ.first(checks)
    assert [x["id"] for x in got] == ["channel", "xmp"] and got[1]["fix"] == ("hint", "bios") and got[1]["detail"] == "як"
    assert "refresh" not in {x["id"] for x in got} and "mining" not in {x["id"] for x in got}, "лише те, що додає FPS"
    assert [x["id"] for x in WZ.first(checks, skip=["channel"])] == ["xmp"]
    assert WZ.first(None) == WZ.first([]) == []


def test_report_shows_the_check_and_low1_error():
    sm = dict(base=dict(avg=490.1, low1=312.1), final=dict(avg=485.4, low1=226.1), result="blind", kept=["a"],
              reverted=4, margin=7.8, margin_low1=31.26, check=dict(avg=253.5, low1=150), check_res="low", measures=16)
    p = TM.payload("smart", {"cpu": "i7", "gpus": []}, sm)
    assert p["mlow"] == 31.3 and p["chk"]["avg"] == 253.5 and p["chkres"] == "low"
    old = TM.payload("smart", {"cpu": "i7", "gpus": []}, dict(sm, check=None, check_res="<b>", margin_low1=None))
    assert old["chkres"] == "" and old["chk"] == {} and old["mlow"] is None
    slow = TM.payload("smart", {"cpu": "n"}, dict(base=dict(avg=1.34), final=dict(avg=1.25), result="same"))
    assert slow["pct"] == -6.7
    node = shutil.which("node")
    if not node:
        return
    src = (Path(__file__).resolve().parents[1] / "tools/stats-relay/worker.js").read_text(encoding="utf-8")
    bad = dict(p, chkres="toString", chk=5)
    js = src.replace("export default", "const worker =") + (
        "\nfor (const p of " + json.dumps([p, old, bad]) + ") console.log(message(validate(p)) + '\\n====');")
    out = subprocess.run([node, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr
    new, legacy, junk = out.stdout.split("====")[:3]
    assert "(похибка ±31.3%)" in new and "після відкату: <b>253.5</b>" in new and "винні не відкочені зміни" in new
    assert "після відкату" not in legacy + junk and "undefined" not in new + legacy + junk


DIALOG = """
from PyQt6.QtWidgets import QApplication, QMainWindow
app = QApplication([])
import smart_ui as SU, telemetry as TM, gpubench as GB
GB.DemoRun.SPEED = 400
sent = []
TM.offer = lambda main, kind, data, log=None: sent.append(data)
class Main(QMainWindow):
    pages, checks, _workers = {}, [], set()
    def __getattr__(self, n): return lambda *a, **k: None
m = Main(); m.hw = hw
ids = [t.id for t in E.TWEAKS if t.group in AB.PERF_GROUPS and t.reversible and not t.reboot and not t.custom][:3]
def wait(d, sec=60):
    t0 = time.time()
    while not d.finished_ok and time.time() - t0 < sec:
        app.processEvents(); time.sleep(0.01)
    t0 = time.time()
    while not sent and time.time() - t0 < 2:
        app.processEvents(); time.sleep(0.01)
"""


def test_dialog_checks_after_rollback():
    r = run(DIALOG + """
E.apply_tweaks([E.BY_ID[i] for i in ids], lambda *_: None, hw=hw)
s = AB.Session(ids, [], [])
s.base = [dict(avg=9000.0 + x, low1=8000.0) for x in (0, 9, -9)]
s.after = [dict(avg=8700.0 + x, low1=7900.0) for x in (0, 9, -9)]
s.final = AB.mean_metric(s.after); s.result, s.stage = "same", "done"
d = SU.SmartDialog(m, s); d.started = True
d._done(); wait(d)
print("RESULT " + json.dumps({"n": len(s.verify), "res": F.CFG["smart_last"].get("check_res"), "text": d.res_d.text(),
  "sent": [sent[0].get("check_res"), sent[0]["reverted"]] if sent else None, "count": len(sent), "smart": F.CFG["smart"],
  "ok": d.finished_ok, "left": sum(map(E.JOURNAL.has, ids))}))
""")
    assert r["ok"] and r["n"] == 3 and r["res"] == "low" and r["left"] == 0, r
    assert r["sent"] == ["low", 3] and r["count"] == 1 and r["smart"] is None and "9000" in r["text"], r


def test_dialog_on_very_weak_graphics():
    r = run(DIALOG + """
out = {}
for fps in (0.05, 1.0):
    GB.DEMO_FPS = {k: fps for k in GB.DEMO_FPS}
    s = AB.Session(ids, [], [])
    d = SU.SmartDialog(m, s); d.started = True
    d.step()
    t0 = time.time()
    while not (d.finished_ok or s.warm or s.base) and time.time() - t0 < 30:
        app.processEvents(); time.sleep(0.01)
    out[str(fps)] = [s.scene, s.result, d.finished_ok, sum(map(E.JOURNAL.has, ids)), d.res_d.text()]
    d.stop(); wait(d, 20)
print("RESULT " + json.dumps(out))
""")
    assert r["0.05"][:4] == ["lite", "weak", True, 0] and "3 FPS" in r["0.05"][4], r
    assert r["1.0"][:2] == ["lite", None], r


def test_first_dialog():
    r = run(DIALOG + """
m.checks = [dict(id="xmp", level="warn", title="XMP", detail="BIOS", fix=("hint", "bios")),
            dict(id="channel", level="warn", title="Планка", detail="Друга", fix=None)]
fixed = []
m.do_fix = lambda *a: fixed.append(a)
acts = [lambda d: d._pick(("hint", "bios")), lambda d: d.reject(), lambda d: d.accept()]
seen = []
def fake(self):
    seen.append(len(self.findChildren(SU.QWidget)))
    self.show(); app.processEvents()
    acts.pop(0)(self)
    return self.result()
SU.FirstDialog.exec = fake
go = [SU.first_things(m) for _ in range(4)]
print("RESULT " + json.dumps({"go": go, "fixed": fixed, "skip": F.CFG["first_skip"], "shown": len(seen)}))
""")
    assert r == {"go": [False, False, True, True], "fixed": [["hint", "bios"]], "skip": ["channel", "xmp"], "shown": 3}, r
