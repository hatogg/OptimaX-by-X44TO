"""7.9: ноутбуки й мінус FPS. «Максимум процесора» (EPP 0, агресивний Turbo, Ultimate, усі ядра без сну) на ноутбуці
забирає вати у відеокарти (звіт 7.7.0: −43%). У 7.7.1 його прибрали лише з build_plan, і він повертався іншими шляхами:
«Ще змін: N», профіль «Ноутбук», відповідь «Ігровий ПК» у майстрі, режим гри, порада «Чому лагає?»."""
import json
import os
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, env_for, tail  # noqa: E402

sys.path.insert(0, ROOT)
PRE = """
import json, sys, time
sys.path.insert(0, sys.argv[1])
import optimax_path
import engine as E
E.IS_WIN, E.DRY_RUN = False, True
import features as F, hardware as H, modes as MD, abtest as AB, monitor as MO
hw = H._from_demo("laptop")
pc = H._from_demo("gaming")
HOT = set(F.HOT)
"""


def run(code: str, demo: str = "laptop") -> dict:
    p = subprocess.run([sys.executable, "-c", PRE + code, ROOT], cwd=ROOT, env=env_for(demo), capture_output=True,
                       timeout=120)
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(text)
    return json.loads(line[7:])


def test_no_automatic_path_maxes_the_cpu_on_a_laptop():
    r = run("""
R = {"left": sorted(HOT & set(H.analyze(hw)["left_ids"])), "rec": sorted(HOT & set(H.analyze(hw)["recommended"])),
     "prof": sorted(t.id for t in E.TWEAKS if "T" in t.p and t.id in HOT)}
for dev in ("laptop", "gaming", "old", "xeon", "handheld"):
    for goal in ("fps", "latency", "quiet"):
        ids = F.build_plan({"device": dev, "usage": "games", "goal": goal, "av": "defender", "ms": []}, hw)
        R[f"{dev}/{goal}"] = sorted(HOT & set(ids))
for m in ("safe", "gaming", "lowend"):
    R["mode/" + m] = sorted(HOT & set(MD.plan(m, hw, bottleneck={}, evidence={})["ids"]))
ans = {"device": "gaming", "usage": "games", "goal": "fps", "av": "defender", "ms": []}
print("RESULT " + json.dumps(dict(hot=R, cpu=sorted(HOT), warn={i: E.compat(E.BY_ID[i], hw)[0] for i in HOT},
                                  pc=sorted(HOT & set(F.build_plan(ans, pc))))))
""")
    assert all(v == [] for v in r["hot"].values()), {k: v for k, v in r["hot"].items() if v}
    assert "hybrid_cores" in r["cpu"], "усі P-ядра без сну — той самий «максимум процесора»"
    assert set(r["warn"].values()) <= {"warn", "block", "na"}, "вручну — з попередженням"
    assert {"ultimate_power", "core_parking"} <= set(r["pc"]), "на настільному Intel — як і було"


def test_wizard_answer_gaming_pc_on_a_laptop_gives_the_laptop_plan():
    r = run("""
a = lambda dev, h: F.build_plan({"device": dev, "usage": "games", "goal": "fps", "av": "defender", "ms": []}, h)
print("RESULT " + json.dumps({"same": a("gaming", hw) == a("laptop", hw), "pm": "laptop_power_mode" in a("gaming", hw),
                              "pc": "laptop_power_mode" in a("gaming", pc)}))
""")
    assert r == {"same": True, "pm": True, "pc": False}, r


def test_power_mode_stays_in_the_plan_whatever_limits_fps():
    r = run("""
out = {}
for lim in ("cpu", "gpu", "power", "ram", "disk"):
    out[lim] = "laptop_power_mode" in MD.plan("gaming", hw, bottleneck={"main": lim, "share": 80}, evidence={})["ids"]
out["lowend"] = "laptop_power_mode" in MD.plan("lowend", hw, bottleneck={}, evidence={})["ids"]
out["pc"] = "laptop_power_mode" in MD.plan("gaming", pc, bottleneck={}, evidence={})["ids"]
print("RESULT " + json.dumps(out))
""")
    assert r == dict(cpu=True, gpu=True, power=True, ram=True, disk=True, lowend=True, pc=False), r


def test_mobile_xeon_is_a_laptop():
    r = run("""
x = dict(hw, cpu="Intel(R) Xeon(R) W-11955M CPU @ 2.60GHz")
H._finish(x)
y = H._from_demo("xeon")
print("RESULT " + json.dumps([x["device"], x["profile"], y["device"]]))
""")
    assert r == ["laptop", "T", "xeon"], r


def test_game_mode_leaves_the_power_plan_alone_on_a_laptop():
    r = run("""
import power as PW
runs, log = [], []
E.run = lambda cmd, *a, **k: (runs.append(str(cmd)), (0, ""))[1]
E.active_scheme = lambda: E.BALANCED
opt = dict(F.CFG["booster"], services=False, kill=False, purge=False, timer=False, dnd=False, bg_low=False)
F.CFG["booster"] = opt
def go(h, ac=True):
    F.note_hw(h); PW._demo["ac"] = ac; runs.clear(); log.clear()
    why = F.boost_power_skip()
    F.BOOSTER.start(log.append); st = dict(F.CFG["booster_state"]); F.BOOSTER.stop(log.append)
    return [why, st["plan"], any("setactive" in x for x in runs)]
from i18n import tr
R = {"lap": go(hw), "said": tr("v79.power_skip_laptop") in log, "bat": go(hw, False)[0], "pc": go(pc)}
print("RESULT " + json.dumps(R))
""")
    assert r["lap"] == ["laptop", None, False] and r["said"], r
    assert r["bat"] == "battery" and r["pc"][0] == "" and r["pc"][2], r


def test_diagnostics_never_advises_maxing_the_cpu_on_a_laptop():
    r = run("""
s = [dict(cpu=60, core_max=80, gpu=70, avail_mb=6000, pages_in=5, disk=5, temp=70, passive=100, limit=70)] * 20
def fix(state):
    E.power_mode_state = lambda: state
    f = MO.summarize(s, hw, None, {})["findings"]
    return next(x["fix"] for x in f if x["key"] == "power_limit")
print("RESULT " + json.dumps({"off": fix(False), "on": fix(True), "na": fix(None)}))
""")
    assert r["off"] == ["tweak", "laptop_power_mode"], r
    assert r["on"] == r["na"] == ["hint", "laptop_ac"], r


def test_changes_left_from_older_versions_are_reported():
    r = run("""
have = {"laptop_ac_max", "ultimate_power"}
E.JOURNAL.has = lambda i: i in have
import whyzero, gameready as GR
row = lambda h: next((c for c in H.build_check(h) if c["id"] == "laptop_cpu"), None)
a = row(hw)
have.clear(); b = row(hw); have.add("ultimate_power"); c = row(pc)
print("RESULT " + json.dumps({"a": [a["level"], a["fix"], a["title"], a["detail"]] if a else None, "b": b, "c": c,
      "titles": [E.BY_ID[i].title for i in ("laptop_ac_max", "ultimate_power")], "gr": "laptop_cpu" in GR.GAME_CHECKS}))
""")
    assert r["a"] and r["a"][0] == "warn" and r["a"][1] == ["page", "backup"], r
    assert all(t in r["a"][3] for t in r["titles"]), r
    assert r["b"] is None and r["c"] is None and r["gr"], r


def test_result_leaning_lower_is_never_left_applied():
    """«У межах похибки», але FPS нижчий, — приросту не доведено, тож зміни відкочуємо (раніше — лише blind)."""
    import abtest as AB
    d = lambda res, a, lo=0.0: {"result": res, "delta": {"avg": a, "low1": lo}}  # noqa: E731
    assert AB.lean_down(d("same", -2.9)) and AB.lean_down(d("same", -1.5)) and AB.lean_down(d("same", 0.4, -3.0))
    assert not AB.lean_down(d("same", -1.0)) and not AB.lean_down(d("same", 0.3, -2.9)), "шум одного тесту — не мінус"
    assert not AB.lean_down(d("same", 1.5, -0.5)) and not AB.lean_down(d("better", 4.0, -3.0))
    assert AB.lean_down(d("blind", -0.2)) and not AB.lean_down(d("blind", 2.0, 1.0))


def test_dialog_rolls_back_and_says_so():
    r = run("""
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import smart_ui as SU, telemetry as TM
from i18n import tr
sent = []
TM.offer = lambda main, kind, data, log=None: sent.append(data)
from PyQt6.QtWidgets import QMainWindow
class Main(QMainWindow):
    pages, checks, _workers = {}, [], set()
    def __getattr__(self, n): return lambda *a, **k: None
m = Main(); m.hw = hw
ids = [t.id for t in E.TWEAKS if t.group in AB.PERF_GROUPS and t.reversible and not t.reboot and not t.custom][:3]
E.apply_tweaks([E.BY_ID[i] for i in ids], lambda *_: None, hw=hw)
applied = [i for i in ids if E.JOURNAL.has(i)]
s = AB.Session(applied, [], [], laptop=True)
s.base = [dict(avg=100.0 + x, low1=80.0) for x in (0, 1, -1)]
s.after = [dict(avg=97.5 + x, low1=79.0) for x in (0, 1, -1)]
s.final = AB.mean_metric(s.after); s.result, s.stage = "same", "done"
dlg = SU.SmartDialog(m, s); dlg.started = True
dlg._done()
t0 = time.time()
while not dlg.finished_ok and time.time() - t0 < 20:
    app.processEvents(); time.sleep(0.01)
t0 = time.time()
while not sent and time.time() - t0 < 3:
    app.processEvents(); time.sleep(0.01)
sm = F.CFG["smart_last"]
card = SU.SmartCard(m)
print("RESULT " + json.dumps({"n": len(applied), "left": sum(map(E.JOURNAL.has, applied)), "big": dlg.res_big.text(),
      "t": dlg.res_t.text(), "want": tr("sm.r.same.auto_t", n=len(applied)), "d": dlg.res_d.text(),
      "rev": sm.get("reverted"), "sent": sent[0].get("reverted") if sent else None, "card": card.last.text()}))
""")
    assert r["n"] and r["left"] == 0 and r["rev"] == r["sent"] == r["n"], r
    assert r["t"] == r["want"] and r["big"] == "0%" and "100" in r["d"] and "98" in r["d"], r
    assert "-2.5" in r["d"] and str(r["n"]) in r["card"], r
