
import json, os, subprocess, sys, time, math, tempfile, urllib.request, zipfile, io, struct, threading
from array import array
import optimax_path
import engine as E, features as F, secfs as SF, soundcfg as SC, soundengine as SE, soundboard as SB
R, d = {}, tempfile.mkdtemp()
def done(**k):
    R.update(k); print("RESULT " + json.dumps(R)); sys.stdout.flush(); os._exit(0)
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
def sh(c, t=120):
    p = subprocess.run(c, capture_output=True, timeout=t, shell=isinstance(c, str))
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")[-400:]
# 1. віртуальна звукова карта (крок CI): що грає в CABLE Input, те чути з мікрофона CABLE Output
sh("net start Audiosrv")
sh(r'reg delete HKLM\SOFTWARE\EqualizerAPO /f /reg:64')  # слід попереднього тесту
outs, mics = SE.devices("out"), SE.devices("mic")
R["devs"] = [outs, mics]
if not (outs and mics):
    done(skip="no virtual audio device")
out = next((x for x in outs if "CABLE" in x["name"]), outs[0])["id"]
mic = next((x for x in mics if "CABLE" in x["name"]), mics[0])["id"]
R["vol"] = [SE.volume("out", out, 1.0), SE.volume("mic", mic, 1.0)]
def snap():
    t = ""
    for k in (SE.MMDEV + "\\Render\\" + out, SE.MMDEV + "\\Capture\\" + mic):
        t += subprocess.run(["reg", "query", k + "\\FxProperties", "/s", "/reg:64"], capture_output=True).stdout.decode("cp866")
    return t
before = snap()
# 2. наш код: двигун, реєстрація, пристрої, журнал, перезапуск служби
rel = os.path.join(optimax_path.ROOT, "native", "sound", "target", "release")
SE._shipped = lambda n: os.path.join(optimax_path.ROOT, "packaging", n) if n.startswith("soundengine") else os.path.join(rel, n)
R["shipped"] = all(os.path.isfile(x) for x in SE.shipped_engine())
s = SC.choose_voice(SC.clean({"on": True, "mic_on": True}), "raw")
s["bands"]["both"], s["mic_eq"] = [], []
SE.save(SC.clean(s))
logs = []
R["ops"] = [[t.id] + [list(map(str, o)) for o in t.ops] for t in [SE._dev_tweak(k, d) for k, d in SE.missing()]]
R["enable"] = SE.enable(lambda x: logs.append(str(x)))
R["status"], R["logs"] = SE.status(), logs[-25:]
R["on"] = [x["on"] for x in SE.devices("out") + SE.devices("mic")]
R["fx"] = [[E.reg_get(SE.MMDEV + "\\Render\\" + x["id"] + "\\FxProperties", v) for v in SE.FX_VALUES] for x in SE.devices("out")]
time.sleep(1)
R["audiosrv"] = F.service_running("Audiosrv")
def tone(f, sec, amp=0.2):
    p = os.path.join(d, f"t{f}.oxs")
    open(p, "wb").write(array("f", [v for i in range(int(48000 * sec)) for v in
                                    [amp * math.sin(2 * math.pi * f * i / 48000)] * 2]).tobytes())
    return p
def rec(sec=2):
    f = os.path.join(d, "r.oxs"); r = SE.tool_run(["record", str(sec), f], 30)
    if not r.get("ok"):
        return r, []
    a = array("f"); a.frombytes(open(f, "rb").read())
    return r, a[::2][24000:]
def lev(x, f):
    if not x: return -200.0
    a = sum(v * math.sin(2 * math.pi * f * i / 48000) for i, v in enumerate(x))
    b = sum(v * math.cos(2 * math.pi * f * i / 48000) for i, v in enumerate(x))
    return round(20 * math.log10(max(1e-9, 2 * math.hypot(a, b) / len(x))), 1)
def put(**k):
    st = dict(SE.state(), **k); SE.save(SC.clean(st)); SE.apply(SE.state()); time.sleep(1.0)

import ctypes, glob
E.reg_set(SE.REG, "EnableTrace", "true", "sz"); SE.restart_audio(lambda x: None); time.sleep(2)
pl = SB.Player(); t1 = tone(1000, 590)
pl.play("a" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
def env(x):
    return [round(lev(x[a:a + 2400], 1000)) for a in range(0, len(x) - 2399, 2400)]
bad = 0
for n in range(45):
    g = 9 if n % 2 else 0
    put(mic_eq=[SC.P(1000, 9, 1)] if g else [])
    t = time.strftime("%H:%M:%S"); f = os.path.join(d, "r.oxs"); r = SE.tool_run(["record", "2", f], 30)
    a = array("f"); a.frombytes(open(f, "rb").read()); e = env(a[::2])
    ok = all(abs(v - (-14 + g)) <= 1 for v in e[8:])
    bad += not ok
    if not ok: print("BAD", n, t, "want", -14 + g, e, flush=True)
print("RUNS 45 BAD", bad, flush=True)
SE.disable(lambda x: None)
for p in glob.glob(r"C:\Windows\ServiceProfiles\LocalService\AppData\Local\Temp\EqualizerAPO.log") + glob.glob(r"C:\Windows\Temp\EqualizerAPO.log"):
    t = open(p, errors="replace").read().splitlines()
    print("LOG", p, len(t))
    import collections, re
    c = collections.Counter(re.sub(r"^.*?\): |[0-9.]+", "", x)[:110] for x in t)
    for k, v in c.most_common(60): print("  ", v, k)
    print("\n".join(x[:260] for x in t if re.search("rror|not |fail|could", x, re.I))[-6000:])
os._exit(0)
