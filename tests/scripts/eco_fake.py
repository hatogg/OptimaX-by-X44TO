"""7.6: «Еко» / «Продуктивність» (ecomode.py) на фальшивій Windows: окрема схема живлення, повернення саме вашої
схеми, закріплена політикою схема, фонові служби, пауза оновлень, OptimaX-Rescue.cmd, режим гри під час Еко.

Запуск: FAKE_TARGET=tests/scripts/eco_fake.py python tests/scripts/fake_windows.py --out DIR"""
import json
import os
import re
import sys
import types

import engine as E  # noqa: E402
import features as F  # noqa: E402
import ecomode as ECO  # noqa: E402
import rescue as RS  # noqa: E402

F.note_hw({"laptop": False})  # FAKE_HW=gaming: на ноутбуці режим гри схему живлення не чіпає (7.9)

G = E.run.__globals__
assert "PW" in G, "run me via tests/scripts/fake_windows.py"
FW = types.SimpleNamespace(**G)
HIGH = E.HIGH_PERF
RUNNING = {"wsearch", "sysmain"}
NET = []
_argv = G["run_argv"]
_ps = G["fake_ps"]


def run_argv(a):
    low = [x.lower() for x in a]
    exe = os.path.basename(a[0]).lower().removesuffix(".exe") if a else ""
    if exe == "powercfg" and len(a) > 3 and low[1] == "-duplicatescheme":  # копія з GUID призначення
        G["SCHEMES"][low[3]] = "Copy"
        return 0, f"Power Scheme GUID: {low[3]}  (Copy)"
    if exe == "powercfg" and low[1] == "-changename":
        G["SCHEMES"][low[2]] = a[3]
        return 0, ""
    if exe == "sc" and len(low) > 2 and low[1] == "query":
        return 0, "STATE : 4  RUNNING" if low[2] in RUNNING else "STATE : 1  STOPPED"
    if exe in ("net", "sc") and len(low) > 2 and low[1] in ("stop", "start"):
        NET.append(f"{low[1]} {low[2]}")
        (RUNNING.discard if low[1] == "stop" else RUNNING.add)(low[2])
        return 0, ""
    return _argv(a)


def fake_ps(code):
    m = re.search(r"powercfg -setactive ([0-9a-f-]{36}) 2>\$null; if\(\$LASTEXITCODE -ne 0\)"
                  r"\{powercfg -setactive ([0-9a-f-]{36})\}", code)
    if m:
        g = m.group(1) if m.group(1) in G["SCHEMES"] else m.group(2)
        G["PW"]["active"] = g
        return 0, ""
    m = re.search(r"powercfg -delete ([0-9a-f-]{36}) 2>\$null", code)
    if m:
        G["SCHEMES"].pop(m.group(1), None)
        return 0, ""
    m = re.search(r"Start-Service -Name '([A-Za-z]+)'", code)
    if m:
        NET.append(f"start {m.group(1).lower()}")
        RUNNING.add(m.group(1).lower())
        return 0, ""
    return _ps(code)


G["run_argv"] = run_argv
G["fake_ps"] = fake_ps
F.service_running = lambda n: n.lower() in RUNNING  # як sc query, лише без розбору виводу

R = {}
LOG = []
log = LOG.append
F.CFG["eco"] = dict(F.CFG["eco"], gpu_limit=False)  # відеокарту фальшива Windows не моделює (є демо-тест)
WUX = E.WUX.lower()


def wu():
    return sorted((REG.get(WUX) or {"values": {}})["values"])


REG = G["REG"]


def snap():
    return {"active": G["PW"]["active"], "has_eco": ECO.ECO_GUID in G["SCHEMES"], "journal": F.eco_active(),
            "turbo": G["PW"]["vals"].get((ECO.ECO_GUID, "SUB_PROCESSOR", "PERFBOOSTMODE")),
            "cpu": G["PW"]["vals"].get((ECO.ECO_GUID, "SUB_PROCESSOR", "PROCTHROTTLEMAX")),
            "running": sorted(RUNNING), "wu": wu(), "state": F.CFG["eco_state"]}


# ── 1. ваша схема «Висока продуктивність» → Еко → Продуктивність ──
G["PW"]["active"] = HIGH
res = ECO.enable(F.CFG, log)
R["on"] = dict(snap(), res=res)
R["again"] = ECO.enable(F.CFG, log)
res = ECO.disable(F.CFG, log)
R["off"] = dict(snap(), res=res)
R["net"] = list(NET)

# ── 2. схему закріплено політикою (зміна lock_power) ──
FW.reg_set(ECO.LOCK_KEY, "ActivePowerScheme", 1, HIGH)


def policy():
    v = (REG.get(ECO.LOCK_KEY.lower()) or {"values": {}})["values"].get("activepowerscheme")
    return v[2] if v else None


ECO.enable(F.CFG, log)
R["lock_on"] = {"policy": policy(), "active": G["PW"]["active"]}
ECO.disable(F.CFG, log)
R["lock_off"] = {"policy": policy(), "active": G["PW"]["active"], "has_eco": ECO.ECO_GUID in G["SCHEMES"]}

# ── 3. режим гри під час Еко не перемикає схему; Еко під час режиму гри спершу повертає його схему ──
ECO.enable(F.CFG, log)
F.CFG["booster"] = dict(F.CFG["booster"], services=False, kill=False, purge=False, timer=False, dnd=False, power=True)
F.BOOSTER.start(log)
R["boost_in_eco"] = {"plan": F.CFG["booster_state"]["plan"], "active": G["PW"]["active"]}
F.BOOSTER.stop(log)
ECO.disable(F.CFG, log)
G["PW"]["active"] = HIGH
F.BOOSTER.start(log)
R["boost_before"] = G["PW"]["active"]
ECO.enable(F.CFG, log)
R["boost_stopped"] = {"booster": bool(F.CFG["booster_state"]), "active": G["PW"]["active"]}
ECO.disable(F.CFG, log)
R["boost_back"] = G["PW"]["active"]

# ── 4. OptimaX-Rescue.cmd повертає Еко без Python ──
G["PW"]["active"] = HIGH
RUNNING.update({"wsearch", "bits"})
ECO.enable(F.CFG, log)
path = RS.write_rescue()
fails = FW.run_rescue(path, "/all")
R["rescue"] = {"fails": fails, "active": G["PW"]["active"], "has_eco": ECO.ECO_GUID in G["SCHEMES"],
               "running": sorted(RUNNING), "wu": wu()}

# ── 5. підмінений settings.json: лише числа в межах ──
F.CFG["eco"] = {"cpu_max": "100; powercfg -h off", "gpu_pct": 5, "turbo_off": "no", "auto": 1}
R["clean"] = ECO.settings()

R["log_tail"] = [str(x) for x in LOG[-40:]]
out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "."
with open(os.path.join(out_dir, "roundtrip.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
print("RESULT ok")
