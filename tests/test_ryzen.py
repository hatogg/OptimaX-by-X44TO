"""7.5.1: AMD Ryzen — автоматичні плани без змін живлення, що забирають Precision Boost (Ultimate Performance,
заборона паркування, мінімум 100%, заборона простою); вручну — з попередженням, заборона простою — заблокована.
Мета «затримка» більше не додає processor_idle і dynamic_tick на жодному залізі."""
import json
import subprocess
import sys

from _util import ROOT, env_for

CODE = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E, features as F, hardware as H, modes as MD
R = {}
hws = {d: H._from_demo(d) for d in ("ryzen", "x3d", "gaming", "xeon")}
R["amd"] = {d: hw["amd_cpu"] for d, hw in hws.items()}
R["harm"] = list(E.RYZEN_HARM)
plans = {}
for d, hw in hws.items():
    for goal in ("fps", "latency", "quiet"):
        for dev in ("gaming", "xeon"):
            ans = dict(F.wizard_defaults(hw), device=dev, usage="games", goal=goal)
            plans[f"{d}/{dev}-{goal}"] = F.build_plan(ans, hw)
    plans[f"{d}/mode"] = MD.plan("gaming", hw, bottleneck={}, evidence={})["ids"]
R["plans"] = plans
R["compat"] = {i: E.compat(E.BY_ID[i], hws["ryzen"])[0] for i in E.RYZEN_HARM}
R["compat_intel"] = {i: E.compat(E.BY_ID[i], hws["gaming"])[0] for i in ("ultimate_power", "core_parking")}
R["checks"] = [c["id"] + ":" + c["level"] for c in H.build_check(hws["ryzen"])]

print("RESULT " + json.dumps(R))
"""


def result():
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env_for("ryzen"), capture_output=True, timeout=300)
    out = p.stdout.decode("utf-8", "replace")
    line = next((l for l in reversed(out.splitlines()) if l.startswith("RESULT ")), None)
    assert line, out + p.stderr.decode("utf-8", "replace")
    return json.loads(line[7:])


def test_ryzen_rules():
    r = result()
    assert r["amd"] == {"ryzen": True, "x3d": True, "gaming": False, "xeon": False}, r["amd"]
    assert set(r["harm"]) == {"ultimate_power", "processor_idle", "core_parking", "min_cpu_state",
                              "hybrid_cores"}, r["harm"]
    for name, ids in r["plans"].items():
        assert "dynamic_tick" not in ids and "processor_idle" not in ids, name
        if name.startswith(("ryzen/", "x3d/")):
            assert not set(ids) & set(r["harm"]), (name, set(ids) & set(r["harm"]))
    # Intel лишається як було: Ultimate і паркування в ігровому плані
    assert {"ultimate_power", "core_parking"} <= set(r["plans"]["gaming/gaming-fps"]), r["plans"]["gaming/gaming-fps"]
    assert "min_cpu_state" in r["plans"]["xeon/xeon-fps"]
    assert r["compat"] == {"ultimate_power": "warn", "processor_idle": "block", "core_parking": "warn",
                           "min_cpu_state": "warn", "hybrid_cores": "na"}, r["compat"]
    assert r["compat_intel"] == {"ultimate_power": "ok", "core_parking": "warn"}, r["compat_intel"]
