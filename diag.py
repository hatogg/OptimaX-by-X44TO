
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
    return r, a[::2][9600:]
def lev(x, f):
    if not x: return -200.0
    a = sum(v * math.sin(2 * math.pi * f * i / 48000) for i, v in enumerate(x))
    b = sum(v * math.cos(2 * math.pi * f * i / 48000) for i, v in enumerate(x))
    return round(20 * math.log10(max(1e-9, 2 * math.hypot(a, b) / len(x))), 1)
def put(**k):
    st = dict(SE.state(), **k); SE.save(SC.clean(st)); SE.apply(SE.state()); time.sleep(1.0)

import cmath
def glitches(tag, sec="2", tot=[0]):
    f = os.path.join(d, "r.oxs"); r = SE.tool_run(["record", sec, f], 45)
    a = array("f"); a.frombytes(open(f, "rb").read()); x = a[::2][9600:]
    ph, n = None, 0
    for k in range(0, len(x) - 479, 480):
        c = sum(x[k + i] * cmath.exp(-2j * math.pi * 1000 * (i % 48) / 48000) for i in range(480))
        p = cmath.phase(c) if abs(c) > 1 else None
        if ph is not None and (p is None or abs(cmath.phase(cmath.exp(1j * (p - ph)))) > 0.15): n += 1
        ph = p if p is not None else ph
    return n
    print("GL", tag, "windows", len(x) // 480, "glitches", n, "peak", r.get("peak"), flush=True)
t1 = tone(1000, 590)
import wave as W
def wav():
    p = os.path.join(d, "t.wav"); w = W.open(p, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(array("h", [int(0.2 * 32767 * math.sin(2 * math.pi * 1000 * (i // 2) / 48000)) for i in range(48000 * 2 * 100)]).tobytes()); w.close(); return p
import winsound
w = wav()
def many(tag, change):
    c = []
    for n in range(40):
        if change: put(mic_eq=[SC.P(1000, 9, 1)] if n % 2 else [])
        else: time.sleep(1)
        c.append(glitches(tag))
    print("GL", tag, "recordings with glitch", sum(x > 0 for x in c), "of 40", c, flush=True)
pl = SB.Player(); pl.play("a" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
many("engine on, params change", True); many("engine on, no change", False); pl.close()
SE.disable(lambda x: None); time.sleep(2)
pl = SB.Player(); pl.play("a" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
many("engine OFF, our player", False); pl.close()
winsound.PlaySound(w, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP); time.sleep(1); many("engine OFF, winsound", False)
os._exit(0)
