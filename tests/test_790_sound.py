"""7.9: «Звук» — стан, пресети, конфігурація Equalizer APO, саундпад, сторінка; на Windows — справжній Equalizer APO."""
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from array import array

from _util import IS_WIN, ROOT, env_for, has_qt, skip, tail

import soundcfg as SC

G1 = "{11111111-1111-1111-1111-111111111111}"
G2 = "{33333333-3333-3333-3333-333333333333}"


def test_state_survives_garbage():
    d = SC.clean({})
    assert d["preset"] == "game" and d["voice"] == "clean" and SC.clean(d) == d
    evil = {"on": "yes", "out_dev": 'x" ; Include: C:\\evil.txt', "preset": "../../x", "bands": {"both": [
        ["PK", float("nan"), 999, 0], ["XX", 1, 1, 1], "a", ["LS", 50, 3, 1], [1, 2]] + [["PK", 100, 1, 1]] * 50},
        "tone": {"bass": 99}, "own": [{"id": "zz", "name": "x"}, {"id": "a" * 12, "name": "A\nB\0"}],
        "mic": {"ns": "1", "gate": -5000}, "effect": [], "voice": None, "mine": 5,
        "board": [{"id": "../../../etc", "name": "x"}, {"id": "b" * 12, "name": "ok", "gain": 1e9, "key": [0, 13]}, 7]}
    s = SC.clean(evil)
    assert s["out_dev"] == "" and s["preset"] == "game" and len(s["bands"]["both"]) == SC.BANDS_MAX
    assert s["tone"]["bass"] == 1 and s["mic"]["ns"] == 0 and s["mic"]["gate"] == -100
    assert s["own"] == [{"id": "a" * 12, "name": "AB", "bands": [], "tone": SC.DEFAULT["tone"]}]
    assert len(s["board"]) == 1 and s["board"][0]["gain"] == 2
    assert s["board"][0]["key"] is None, "Enter — не можна"
    json.dumps(s)
    for bad in (None, [], "x", 5):
        assert SC.clean(bad) == d


def test_every_preset_is_sane_and_never_clips():
    import i18n
    s = SC.clean({})
    for name in SC.PRESETS:
        p = SC.choose_preset(s, name)
        assert SC.clean(p) == p, name
        top = max(max(SC.response(SC.ear_bands(p, e))) for e in ("left", "right"))
        assert top + SC.preamp(p) <= 0.06, name
        assert f"snd.p.{name}" in i18n.STR and f"snd.d.{name}" in i18n.STR
    for g in SC.GAMES:
        if g != "gta":  # у шутерах кроки (2–4 кГц) мають вийти вперед відносно вибухів
            r = SC.response(SC.PRESETS[g], [50, 3000])
            assert r[1] - r[0] >= 6, g
    assert set(SC.EXES.values()) <= set(SC.GAMES)
    for v in SC.VOICES:
        assert SC.clean(SC.choose_voice(s, v))["voice"] == v and f"snd.vc.{v}" in i18n.STR
    for e in SC.EFFECTS:
        assert set(SC.EFFECTS[e]) <= set(SC.FX) and f"snd.fx.{e}" in i18n.STR


def test_config_text():
    s = SC.choose_preset(SC.clean({}), "warzone")
    assert "Device" not in SC.config_text(s, [G1], [G2], "C:\\m.dll"), "вимкнено — не чіпаємо нічого"
    s["on"] = True
    t = SC.config_text(s, [G1], [G2], "C:\\m.dll")
    # бустовий пресет тихішає від запасу Preamp → вихідний VST вмикається, щоб повернути гучність (makeup)
    assert f"Device: {G1}\r\nPreamp: -" in t and t.count("VSTPlugin") == 1 and "b3V0" in t and G2 not in t
    assert SC.makeup(s) > 0.05 and SC.out_values(s)[2] == SC.makeup(s)
    # рівний пресет не тихішає → ні «Ніч», ні makeup, вихідний VST зайвий
    flat = SC.choose_preset(SC.clean({}), "flat")
    flat["on"] = True
    assert SC.makeup(flat) <= 0.05 and "VSTPlugin" not in SC.config_text(flat, [G1], [], "C:\\m.dll")
    s["mic_on"], s["tone"]["night"], s["bands"]["left"] = True, 0.5, [SC.P(4000, 3)]
    t = SC.config_text(s, [G1, "all"], [G2], "C:\\m.dll")
    assert "all;" not in t and t.count("VSTPlugin") == 2 and t.index(G2) > t.index("b3V0") and "Channel: L\r\n" in t
    assert "VSTPlugin" not in SC.config_text(s, [G1], [G2], ""), "без модуля — без рядків, що його шукають"
    assert not re.search(r"\d,\d", t), "крапка в числах за будь-якої мови"


def test_params_file_is_updated_in_place():
    p = os.path.join(tempfile.mkdtemp(), "mic.bin")
    s = SC.choose_voice(SC.clean({}), "stream")
    SC.write_params(p, SC.mic_values(s))
    ino = os.stat(p).st_ino
    s["effect"] = "robot"
    SC.write_params(p, SC.mic_values(SC.clean(s)))
    raw = open(p, "rb").read()
    magic, _v, seq, n = struct.unpack("<4I", raw[:16])
    v = struct.unpack(f"<{n}f", raw[16:])
    assert os.stat(p).st_ino == ino and magic == SC.MAGIC and seq % 2 == 0 and seq > 2
    assert v[0] == 1 and abs(v[12] - 0.9) < 1e-6 and v[19] == len(s["mic_eq"])
    assert SC.mic_values(s, raw=True)[0] == 0


def test_my_voice_rules():
    assert SC.my_voice({"spoken": 1, "speech": -20}) == {}, "мовчали — не вигадуємо"
    quiet = SC.my_voice(dict(noise=-75, speech=-24, low=0, mud=-4, presence=-8, sib=-20, spoken=9))
    noisy = SC.my_voice(dict(noise=-42, speech=-28, low=-9, mud=4, presence=-16, sib=-6, spoken=9))
    assert noisy["mic"]["ns"] > quiet["mic"]["ns"] and noisy["mic"]["gate"] > -100 == quiet["mic"]["gate"]
    assert noisy["mic"]["deess"] > quiet["mic"]["deess"]
    assert [b[2] > 0 for b in noisy["eq"]] == [True, False, True] and quiet["eq"] == []


def test_hotkeys():
    import soundboard as SB
    assert SC.clean_key([0, 0x70]) and SC.clean_key([2, ord("Q")]) and SC.clean_key([0, 0x61])
    # 7.9: вистачає однієї клавіші — літера, цифра, знак, Insert…
    for one in ([0, 65], [4, 65], [0, ord("1")], [0, 0xC0], [0, 0x2D]):
        assert SC.clean_key(one) == one, one
    assert SB.key_text([0, 0xC0]) == "`" and SB.key_text([0, 0x2D]) == "Insert" and SB.key_text([0, 65]) == "A"
    assert SC.is_typing([0, 65]) and SC.is_typing([4, 0xC0]) and not SC.is_typing([0, 0x70]) and not SC.is_typing([1, 65])
    for bad in ([1, 0x73], [2, ord("C")], [2, ord("V")], [0, 0x20], [0, 0x0D], [0, 0x3A], [2, 0x1B], [8, 65], [True, 65], ["2", 65], [2]):
        assert SC.clean_key(bad) is None, bad
    s = SC.clean({"stop_key": [0, 0x71], "board": [
        dict(id="a" * 12, name="A", key=[0, 0x70]), dict(id="b" * 12, name="B", key=[0, 0x70]),
        dict(id="c" * 12, name="C", key=[3, ord("G")])]})
    t = SB.table(s)
    assert [x[0] for x in t.values()] == ["stop", "a" * 12], "повтор і Ctrl+Alt+G (режим гри) — не беремо"
    assert SB.key_text([3, ord("1")]) == "Ctrl+Alt+1" and SB.taken(s, [0, 0x71]) and not SB.taken(s, [0, 0x71], "stop")


def test_one_key_works_with_shift_held_and_does_not_repeat():
    """Клавіша спрацьовує раз на натискання, і коли затиснуто Shift / Ctrl (біг, присід); точніше сполучення — перше."""
    import hotkeys as HK
    w = HK.Watcher(None, {1: ("k", 0, ord("K"), ""), 2: ("ck", 2, ord("K"), ""), 3: ("g", 0, ord("G"), "")})

    def press(*vks):
        w.step(lambda vk: False)
        return w.step(lambda vk: vk in vks)
    K, G, CTRL, ALT, SHIFT, WIN = ord("K"), ord("G"), 0x11, 0x12, 0x10, 0x5B
    assert press(K) == ["k"] and w.step(lambda vk: vk == K) == [], "утримування — не повтор"
    assert press(K, SHIFT) == ["k"] and press(K, CTRL) == ["ck"] and press(K, CTRL, SHIFT) == ["ck"]
    assert press(G, CTRL) == ["g"] and press(G, CTRL, ALT) == [], "Ctrl+Alt+G — режим гри"
    assert press(G, WIN) == [] and sorted(press(K, G)) == ["g", "k"]


def test_key_is_assigned_from_the_tile_and_typing_does_not_play():
    if not has_qt():
        skip("PyQt6 is not installed")
    r = _run("""
import json, optimax_path
import engine as E
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS, winkey as WK
class Main:
    hw, pages = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
pg = PS.SoundPage(Main())
pg.s["board"] = [dict(id=c * 12, name=c, gain=1.0, sec=2, key=k) for c, k in (("a", [0, 75]), ("b", [0, 0x70]))]
pg.sync()
played, asked, game = [], [], [False]
pg.play = lambda c, *a: played.append(c[0])
pg._assign = lambda c, n: asked.append(c[0])
t = pg.pads["a" * 12]
t.grab()
QTest.mouseClick(t, Qt.MouseButton.LeftButton, pos=t.chip.center().toPoint())
first = [list(asked), list(played)]
WK.game_in_front = lambda: game[0]
for game[0] in (False, True):  # браузер, потім гра
    pg._on_key("a" * 12); pg._on_key("b" * 12)
print("RESULT " + json.dumps([first, played]))
""")
    assert r == [[["a"], []], ["b", "a", "b"]], r


def test_one_key_on_real_windows():
    import ctypes
    import time
    import engine as E
    import hotkeys as HK
    if not E.IS_WIN:
        skip("Windows only")
    got, u = [], ctypes.windll.user32
    w = HK.Watcher(got.append, {1: ("x", 0, 0x86, "F23")})
    w.start()
    try:
        time.sleep(0.2)
        for vk, up in ((0x10, 0), (0x86, 0), (0x86, 2), (0x10, 2)):  # Shift утримується
            u.keybd_event(vk, 0, up, 0)
            time.sleep(0.08)
        if not got:
            skip("no interactive desktop")
        assert got == ["x"]
    finally:
        w.stop()


def test_numpad_key_with_shift_on_real_windows():
    """Shift + Num 1 — за скан-кодом, як від справжньої клавіатури: Windows сама вирішує, Num 1 це чи End."""
    import ctypes
    import time
    import engine as E
    import hotkeys as HK
    if not E.IS_WIN:
        skip("Windows only")
    got, u = [], ctypes.windll.user32
    w = HK.Watcher(got.append, {1: ("n", 0, 0x61, "Num 1")})
    seen = set()
    w.start()
    try:
        time.sleep(0.2)
        for scan, up in ((0x2A, 0), (0x4F, 0), (0x4F, 2), (0x2A, 2)):
            u.keybd_event(0, scan, 8 | up, 0)  # KEYEVENTF_SCANCODE
            for _ in range(8):
                seen |= {vk for vk in (0x10, 0x23, 0x61) if u.GetAsyncKeyState(vk) & 0x8000}
                time.sleep(0.01)
        if not seen & {0x23, 0x61}:
            skip("scan codes do not reach this session")
        assert got == ["n"], seen
    finally:
        w.stop()


def _run(code: str, *args) -> dict:
    env = env_for(LANG="uk", PYTHONFAULTHANDLER="1")
    p = subprocess.run([sys.executable, "-c", code, "--lang=uk", *(args or ("--dry-run",))], cwd=ROOT, env=env,
                       capture_output=True, timeout=150)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, (p.returncode, tail(out))
    return json.loads(line[7:])


def test_engine_on_off_goes_through_the_journal():
    r = _run("""
import json, os, optimax_path
import engine as E, features as F, soundengine as SE, soundcfg as SC
log = []
s = SC.choose_preset(SE.state(), "cs2"); s["on"] = s["mic_on"] = True; SE.save(s)
inst = SE.enable(log.append)
st = SE.status()
cfg = open(SE.path("config", "config.txt"), encoding="utf-8").read()
off = SE.disable(log.append)
print("RESULT " + json.dumps(dict(inst=inst["ok"], active=st["active"], off=off["ok"],
      after=SE.status()["active"], eq=cfg.count("Filter:"), files=sorted(os.listdir(SE.path("config"))),
      stops=sum("Audiosrv" in str(x) for x in log), op=[o[2] for o in SE.tweak().ops if o[0] == "reg"])))
""")
    assert r["inst"] and r["active"] and r["off"] and not r["after"]
    assert r["eq"] == 5 and r["files"] == ["config.txt", "plugins_mic.txt", "plugins_out.txt"] and r["stops"] == 2
    assert r["op"] == ["InstallPath", "ConfigPath", "EnableTrace", "DisableProtectedAudioDG"]


def test_windows_devices_are_read_without_a_crash():
    """Справжні виклики Windows (COM), на раннері — здебільшого без звукових карт: порожньо, але не збій."""
    if not IS_WIN:
        skip("Windows only")
    r = _run("""
import json, optimax_path
import soundengine as SE
R = dict(demo=SE.demo())
for k in ("out", "mic"):
    R[k] = [SE.devices(k), SE.default_device(k), SE.volume(k), SE.volume(k, "{11111111-1111-1111-1111-111111111111}")]
R["st"] = SE.status()
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS
class Main:
    def toast(self, *a): pass
    def run_quick(self, *a, **k): pass
p = PS.SoundPage(Main()); p.show()
for t in PS.TABS:
    p.show_tab(t); p._tick(); app.processEvents()
p.close_sound()
R["page"] = p.b_main.isVisible()
print("RESULT " + json.dumps(R))
""", "--real")
    print(r)
    assert r["demo"] is False and r["st"]["active"] is False and r["page"]
    for k in ("out", "mic"):
        assert isinstance(r[k][0], list) and r[k][3] is None


def test_plugins_are_checked():
    r = _run("""
import json, os, tempfile, optimax_path
import soundengine as SE
d = tempfile.mkdtemp()
def pe(name, machine=0x8664, body=b"VSTPluginMain"):
    p = os.path.join(d, name)
    head = b"MZ" + b"\\0" * 58 + (64).to_bytes(4, "little") + b"PE\\0\\0" + machine.to_bytes(2, "little")
    open(p, "wb").write(head + body)
    return p
log = lambda *_: None
good = pe("Good One.dll")
R = dict(ok=SE.add_plugin("mic", good, log)["ok"], dup=SE.add_plugin("mic", good, log)["ok"],
         x86=SE.is_vst2(pe("a.dll", 0x14c)), v3=SE.is_vst2(pe("b.dll", body=b"GetPluginFactory")),
         name=SE.add_plugin("mic", pe("q;%.dll"), log)["ok"])
f = SE.path("config", "plugins_mic.txt")
t = open(f, encoding="utf-8").read()
t = t.replace(".dll\\"", ".dll\\" ChunkData \\"QUJD\\"")
open(f, "w", encoding="utf-8").write(t + 'VSTPlugin: Library "C:\\\\evil.dll"\\n')
it = SE.plugins("mic")
it[0]["on"] = False
SE.set_plugins("mic", it)
R["items"] = SE.plugins("mic")
SE.drop_plugin("mic", "Good One.dll")
R["left"] = [SE.plugins("mic"), os.listdir(SE.path("plugins"))]
print("RESULT " + json.dumps(R))
""")
    assert r["ok"] and not r["dup"] and r["x86"] == "snd.pl_x64" and r["v3"] == "snd.pl_vst2" and not r["name"]
    assert r["items"] == [{"name": "Good One.dll", "on": False, "tail": ' ChunkData "QUJD"'}], "чужі шляхи відкидаємо"
    assert r["left"] == [[], []]


def test_page_changes_reach_the_engine():
    if not has_qt():
        skip("PyQt6 not installed")
    r = _run("""
import json, time, optimax_path
import features as F, engine as E
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS, soundengine as SE, soundcfg as SC
toasts = []
class Main:
    def toast(self, t, k="ok"): toasts.append(k)
    def run_quick(self, title, job, busy=None, on_done=None, ok_msg=None, silent=False):
        r = job(lambda *_: None, None)
        if on_done: on_done(r)
def spin(t=0.3):
    e = time.time() + t
    while time.time() < e: app.processEvents(); time.sleep(0.005)
cfg = lambda: open(SE.path("config", "config.txt"), encoding="utf-8").read()
p = PS.SoundPage(Main()); p.resize(1100, 900); p.show(); spin()
R = {"none": p.b_main.isEnabled() and not p.st["active"]}
p.b_main.click(); spin()
R["on"] = [p.st["active"], p.s["on"], "Filter" in cfg()]
p.chips["cinema"].click(); spin()
R["cinema"] = [F.CFG["sound"]["preset"], "Gain 4.00" in cfg(), p.s["tone"]["night"]]
g = p.eq.g
g.bands[0][2] = 9.0; g.changed.emit(); spin()
R["edit"] = [F.CFG["sound"]["preset"], "Gain 9.00" in cfg(), p.b_save.isVisible()]
p.add_own("Моє"); spin()
R["own"] = [p.p_t.text(), p.flows["own"][0].isVisible()]
p.ear.select(1, True); g.bands.append(SC.P(4000, 5)); g.changed.emit(); spin()
R["ear"] = ["Channel: L" in cfg(), len(p.s["bands"]["both"])]
for t in PS.TABS:
    p.show_tab(t); spin(0.1)
p.vt["podcast"].click(); p.mp["ns"].s.setValue(100); spin()
R["voice"] = [F.CFG["sound"]["voice"], round(F.CFG["sound"]["mic"]["ns"], 2), F.CFG["sound"]["mic"]["warmth"]]
p.ft["robot"].click(); spin()
R["fx"] = SC.mic_values(SE.state())[12]
p.b_main.click(); spin()
R["off"] = p.st["active"]
p.close_sound()
R["bad"] = [t for t in toasts if t == "bad"]
print("RESULT " + json.dumps(R))
""")
    assert r["none"] and r["on"] == [True, True, True]
    assert r["cinema"] == ["cinema", True, 0.25] and r["edit"] == ["custom", True, True]
    assert r["own"] == ["Моє", True] and r["ear"] == [True, 3]
    assert r["voice"] == ["custom", 0.5, 0.5] and abs(r["fx"] - 0.9) < 1e-6 and r["off"] is False and r["bad"] == []


def _wav(path, sig, sr=48000):
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(array("h", [int(v * 32767) for s in sig for v in (s, s)]).tobytes())


def _read(path):
    """Benchmark пише wav із 32-бітними числами — модуль wave таких не читає."""
    b = open(path, "rb").read()
    i = 12
    while i < len(b):
        cid, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            tag, ch, _r, _b, _a, bits = struct.unpack("<HHIIHH", b[i + 8:i + 24])
            if tag == 0xFFFE:
                tag = struct.unpack("<H", b[i + 32:i + 34])[0]
        if cid == b"data":
            d = b[i + 8:i + 8 + n]
            a = array("f" if tag == 3 else "h")
            assert bits in (16, 32), (tag, bits)
            a.frombytes(d[:len(d) // a.itemsize * a.itemsize])
            k = 1 if tag == 3 else 1 / 32768
            return [[v * k for v in a[c::ch]] for c in (0, 1)]
        i += 8 + n + (n & 1)
    raise AssertionError("no data")


def _level(x, f, sr=48000):
    x = x[sr // 4:]
    s = sum(v * math.sin(2 * math.pi * f * i / sr) for i, v in enumerate(x))
    c = sum(v * math.cos(2 * math.pi * f * i / sr) for i, v in enumerate(x))
    return 20 * math.log10(max(1e-9, 2 * math.hypot(s, c) / len(x)))


def test_real_equalizer_apo():
    """Справжній двигун: Benchmark.exe з офіційного інсталятора читає нашу конфігурацію й завантажує наш модуль.
    Реєстр чіпаємо лише на одноразовому раннері CI."""
    if not IS_WIN or not os.environ.get("CI"):
        skip("only on the Windows CI runner")
    import hashlib
    import shutil
    import urllib.request
    import winreg
    import soundengine as SE
    d = tempfile.mkdtemp(prefix="oxapo_")
    sys.path.insert(0, os.path.join(ROOT, "packaging"))
    import release
    name = f"EqualizerAPO-x64-{SE.VERSION}.exe"
    setup, url = os.path.join(d, name), f"https://downloads.sourceforge.net/project/equalizerapo/{SE.VERSION}/{name}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "OptimaX"}), timeout=90) as r:
            data = r.read()
    except OSError as e:
        skip(f"SourceForge is unavailable: {e}")
    assert hashlib.sha256(data).hexdigest() == release.SOUND_SHA256, (hashlib.sha256(data).hexdigest(), len(data), data[:64])
    with open(setup, "wb") as f:
        f.write(data)
    app = os.path.join(d, "app")
    p = subprocess.run(["7z", "x", "-y", "-o" + app, setup], capture_output=True)
    bench = os.path.join(app, "Benchmark.exe")
    assert os.path.isfile(bench), p.stdout[-600:]
    for sub in ("config", "bin", "live"):
        os.makedirs(os.path.join(d, sub))
    dll = shutil.copy(os.path.join(ROOT, "native", "sound", "target", "release", "optimax_sound.dll"),
                      os.path.join(d, "bin", "optimax_sound.dll"))
    with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EqualizerAPO", 0,
                            winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
        winreg.SetValueEx(k, "InstallPath", 0, winreg.REG_SZ, app)
        winreg.SetValueEx(k, "ConfigPath", 0, winreg.REG_SZ, os.path.join(d, "config"))
        winreg.SetValueEx(k, "EnableTrace", 0, winreg.REG_SZ, "true")

    def go(s, guid, sig, sr=48000):
        SC.write_params(os.path.join(d, "live", "mic.bin"), SC.mic_values(s))
        SC.write_params(os.path.join(d, "live", "out.bin"), SC.out_values(s))
        for n in ("plugins_out.txt", "plugins_mic.txt"):
            open(os.path.join(d, "config", n), "w").write("# OptimaX\r\n#off VSTPlugin: Library \"x.dll\"\r\n")
        with open(os.path.join(d, "config", "config.txt"), "w", encoding="utf-8", newline="") as f:
            f.write(SC.config_text(s, [G1], [G2], dll))
        _wav(os.path.join(d, "in.wav"), sig, sr)
        p = subprocess.run([bench, "--nopause", "-v", "--guid", guid, "--batchsize", "480", "-i",
                            os.path.join(d, "in.wav"), "-o", os.path.join(d, "out.wav")], cwd=app, capture_output=True,
                           timeout=120)
        log = (p.stdout + p.stderr).decode("utf-8", "replace")
        assert p.returncode == 0 and os.path.isfile(os.path.join(d, "out.wav")), log[-1500:]
        out = _read(os.path.join(d, "out.wav"))
        os.remove(os.path.join(d, "out.wav"))
        return out, log
    freqs = [60, 100, 300, 1000, 2100, 3900, 9000]
    sig = [sum(0.05 * math.sin(2 * math.pi * f * i / 48000) for f in freqs) for i in range(48000 * 2)]
    s = SC.choose_preset(SC.clean({"on": True, "mic_on": True}), "warzone")
    s["bands"]["left"] = [SC.P(1000, 6, 2)]
    out, log = go(s, G1, sig)
    for ear, x in (("left", out[0]), ("right", out[1])):
        want = SC.response(SC.ear_bands(s, ear), freqs)
        # запас Preamp знято двигуном, гучність (makeup) повернув наш модуль на виході
        got = [_level(x, f) - 20 * math.log10(0.05) - SC.preamp(s) - SC.makeup(s) for f in freqs]
        assert all(abs(a - b) < 0.4 for a, b in zip(want, got)), (ear, want, got, log[-1500:])
    # Bluetooth-гарнітура з мікрофоном — 16 кГц: фільтри вище половини частоти не мають розгойдувати звук
    x = [0.05 * math.sin(2 * math.pi * 1000 * i / 16000) for i in range(32000)]
    out, log = go(SC.choose_preset(s, "cs2"), G1, x, 16000)
    assert max(map(abs, out[0])) < 0.2 and 'Filter' in open(os.path.join(d, "config", "config.txt")).read(), log[-1500:]
    # мікрофон: наш модуль усередині двигуна — еквалайзер голосу й робот
    s = dict(SC.choose_voice(s, "raw"), mic_eq=[SC.P(1000, 6, 1)])
    out, log = go(s, G2, [0.1 * math.sin(2 * math.pi * 1000 * i / 48000) for i in range(96000)])
    assert abs(_level(out[0], 1000) - 20 * math.log10(0.1) - 6) < 0.3, log[-1500:]
    s = SC.choose_preset(s, "night")
    out, log = go(s, G1, [0.7 * math.sin(2 * math.pi * 1000 * i / 48000) for i in range(96000)])
    eq = SC.response(SC.ear_bands(s, "both"), [1000])[0] + SC.preamp(s) + SC.makeup(s)
    assert _level(out[0], 1000) - 20 * math.log10(0.7) - eq < -2, "«Ніч» стискає гучне: " + log[-1500:]


REAL = r"""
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
out = SE.default_device("out") or outs[0]["id"]  # саме на ньому грає саундпад «собі»
R["out"] = [x["name"] for x in outs if x["id"] == out]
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
T = {}
def timed(mod, name):
    f = getattr(mod, name)
    def w(*a, **k):
        t = time.perf_counter()
        try:
            return f(*a, **k)
        finally:
            T.setdefault(name, []).append(round((time.perf_counter() - t) * 1000))
    setattr(mod, name, w)
for m, n in ((SE, "prepare"), (SE, "_dirs"), (SE, "_put_engine"), (SE, "apply"), (SE, "status"), (SE, "restart_audio"),
             (SE, "_attach"), (SE, "_probe"), (SE, "_open_stream"), (SE, "settle"), (E, "apply_tweaks"), (E, "undo_one"),
             (SE, "enable"), (SE, "disable")):
    timed(m, n)
def lap(name):
    R.setdefault("ms", {})[name] = dict(T, hr={k: hex(v) for k, v in SE._HR.items()}); T.clear()
R["enable"] = SE.enable(lambda x: logs.append(str(x))); SE.settle(); lap("enable")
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
def lev(x, f, w=2400):
    #Рівень тону в дБ — медіана вікон по 50 мс. Віртуальна машина CI зрідка губить мить звуку (і без нашого модуля), фаза
    # стрибає, і сума за весь запис показувала б на 9 дБ менше, ніж є.
    v = []
    for a in range(0, len(x) - w + 1, w):
        s = sum(x[a + i] * math.sin(2 * math.pi * f * i / 48000) for i in range(w))
        c = sum(x[a + i] * math.cos(2 * math.pi * f * i / 48000) for i in range(w))
        v.append(20 * math.log10(max(1e-9, 2 * math.hypot(s, c) / w)))
    return round(sorted(v)[len(v) // 2], 1) if v else -200.0
def put(**k):
    st = dict(SE.state(), **k); SE.save(SC.clean(st)); SE.apply(SE.state()); time.sleep(1.0)
pl = SB.Player()
t1, t2 = tone(1000, 30), tone(700, 6)
R["play"] = pl.play("a" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
r, x = rec(); R["base"] = [r, lev(x, 1000)]
m0 = SE.meter(); r, x = rec(1); R["meter"] = [m0, SE.meter()]
put(mic_eq=[SC.P(1000, 9, 1)]); R["mic_eq"] = lev(rec()[1], 1000)
put(mic_eq=[], bands={"both": [SC.P(1000, -9, 1)], "left": [], "right": []}); R["out_eq"] = lev(rec()[1], 1000)
put(bands={"both": [], "left": [], "right": []})
pl.stop(); time.sleep(0.5)
R["quiet"] = lev(rec(1)[1], 700)
pl.play("b" * 12, 1.0, mic=True, own=False, file=t2); time.sleep(0.5)
R["board"] = lev(rec()[1], 700)
# «сирий» потік, як у Discord з Bypass System Audio Input Processing: спершу старе місце модуля, тоді нове
import ctypes
def raw(sec=1.5):
    P, U = ctypes.c_void_p, ctypes.c_uint32
    x = []
    with SE._Com() as c:
        a, f, g = P(), P(), P()
        iid = SE._GUID.of("726778cd-f60a-4eda-82de-e47610cd78aa")
        SE._call(c.device("mic", mic), 3, [P, U, P, P], ctypes.byref(iid), 23, None, ctypes.byref(a)); c.keep(a)
        hr = [SE._call(a, 16, [P], (U * 4)(16, 0, 3, 1)), SE._call(a, 8, [P], ctypes.byref(f))]
        ch, sr = struct.unpack("<HI", ctypes.string_at(f.value + 2, 6)); bits = struct.unpack("<H", ctypes.string_at(f.value + 14, 2))[0]
        hr.append(SE._call(a, 3, [ctypes.c_int, U, ctypes.c_int64, ctypes.c_int64, P, P], 0, 0, 10000000, 0, f, None))
        iid = SE._GUID.of("c8adbd64-e71e-48a0-a4de-185c395cd317")
        hr.append(SE._call(a, 14, [P, P], ctypes.byref(iid), ctypes.byref(g)))
        if min(hr) < 0 or bits != 32:
            return [hex(h & 0xFFFFFFFF) for h in hr] + [bits], None
        c.keep(g); SE._call(a, 10, []); end = time.time() + sec
        while time.time() < end:
            b, n, fl = P(), U(), U()
            while SE._call(g, 3, [P, P, P, P, P], ctypes.byref(b), ctypes.byref(n), ctypes.byref(fl), None, None) == 0:
                v = array("f"); v.frombytes(ctypes.string_at(b, n.value * ch * 4)); x += v[::ch]
                SE._call(g, 4, [U], n.value)
            time.sleep(0.01)
        SE._call(a, 11, [])
    return [ch, sr, len(x)], lev([v for v in x[sr // 2:]] if sr == 48000 else [], 700)
def place(m):
    E.undo_one(SE._dev_id("mic", mic), lambda x: None)
    if m:
        E.apply_tweaks([SE._dev_tweak("mic", dict(id=mic, name="M"), m)], lambda x: None, header=False)
        put()
    SE.restart_audio(lambda x: None)  # без цього Windows ще тримає модуль на попередньому місці
    time.sleep(1.5)
R["end"] = SE._raw_safe(mic)
pl.play("b" * 12, 1.0, mic=True, own=False, file=tone(700, 40)); time.sleep(0.5); R["raw_new"] = raw()
place("efx"); R["raw_old"] = raw(); R["old_heard"] = lev(rec()[1], 700)
pl.stop(); pl.close(); time.sleep(1)
R["move"] = [SE.adopt(lambda x: None), SE._raw_safe(mic)]; time.sleep(1)
pl = SB.Player(); pl.play("b" * 12, 1.0, mic=True, own=False, file=t2); time.sleep(0.5)
R["raw_moved"], R["moved"] = raw(), lev(rec()[1], 700)
pl.close()
# навушники під'єднали згодом: обробка — без перезапуску служби звуку
import sounddev as SD
R["links"] = [x["link"] for x in SE.devices("out") + SE.devices("mic")]
E.undo_one(SE._dev_id("out", out), lambda x: None)
put(bands={"both": [SC.P(1000, -9, 1)], "left": [], "right": []})
R["adopt"] = [SE.adopt(lambda x: None), SE._ours("out", out)]; time.sleep(1)
pl = SB.Player(); pl.play("c" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
R["adopted_eq"] = lev(rec()[1], 1000); pl.close()
# те саме, коли на них уже грає музика: не відкидаємо, а чекаємо паузи
time.sleep(1); E.undo_one(SE._dev_id("out", out), lambda x: None); time.sleep(1)
pl = SB.Player(); pl.play("d" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1.5)
R["busy"] = [SE._busy("out", out), SE.adopt(lambda x: None), SE._ours("out", out), SE.F.CFG["sound_skip"]]
pl.close(); time.sleep(2)
R["idle"] = [SE._busy("out", out), SE.adopt(lambda x: None), sorted(SE._WAIT)]; time.sleep(1)
pl = SB.Player(); pl.play("e" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
R["busy_eq"] = lev(rec()[1], 1000); pl.close()
R["problems"] = SD.problems()
said = []; R["find"] = SD.find(said.append); R["find_log"] = said[-6:]
T.clear(); R["disable"] = SE.disable(lambda x: None); SE.settle(); lap("disable"); time.sleep(1)
R["left"] = [k for k in (("InstallPath", SE.REG), ("ConfigPath", SE.REG), ("PreMixChild", SE.REG + "\\Child APOs\\" + out),
             ("DisableProtectedAudioDG", r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Audio")) if E.reg_get(k[1], k[0])]
R["clsid"], R["same"], R["jr"] = SE._registered(), snap().strip() == before.strip(), E.JOURNAL.has(SE.TWEAK)
R["diff"] = [before, snap()] if not R["same"] else []
tl = os.path.join(os.environ.get("SystemRoot", ""), "ServiceProfiles", "LocalService", "AppData", "Local", "Temp",
                  "EqualizerAPO.log")
R["apo_log"] = open(tl, errors="replace").read()[-900:] if os.path.isfile(tl) else ""
# власний Equalizer APO людини, поставлений згодом: «Вимкнути» не забирає в нього реєстрацію
if R["disable"]["ok"]:
    R["again"] = SE.enable(lambda x: None); lap("again")
    SE.disable(lambda x: None); T.clear()
    pl = SB.Player(); pl.play("f" * 12, 1.0, mic=False, own=True, file=t1); time.sleep(1)
    R["again2"] = SE.enable(lambda x: None); SE.settle(); lap("enable, music"); pl.close()
    dll = os.path.join(d, "EqualizerAPO.dll"); open(dll, "wb").write(b"x")
    for g in SE.APO_GUIDS:
        E.reg_set(SE.CLSID % g, "", dll, "sz")
    E.reg_set(SE.REG, "InstallPath", d, "sz")
    SE.disable(lambda x: None)
    R["theirs"] = [SE._class_dll() == dll, str(E.reg_get(SE.REG, "ConfigPath")[1]) == os.path.join(d, "config"),
                   [i for i in E.JOURNAL.data["applied"] if i.startswith("sound")]]
done()
"""


def test_whole_chain_inside_windows_audio():
    """Служба звуку Windows, двигун із нашого інсталятора, наш журнал, файли, права, модуль і саундпад: тон грає на
    віртуальну карту, а запис із її мікрофона проходить усю обробку."""
    if not IS_WIN or not os.environ.get("CI"):
        skip("only on the Windows CI runner")
    env = env_for(LANG="uk", PYTHONFAULTHANDLER="1")
    p = subprocess.run([sys.executable, "-c", REAL, "--lang=uk"], cwd=ROOT, env=env, capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, (p.returncode, tail(out))
    r = json.loads(line[7:])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    import warnings
    for k, v in (r.get("ms") or {}).items():
        warnings.warn(f"«Звук», мс — {k}: {json.dumps(v)}")
    if r.get("skip"):
        skip(r["skip"])
    assert r["enable"]["ok"] and r["status"]["active"] and r["audiosrv"], r
    assert r["base"][1] > -40, r
    assert abs(r["mic_eq"] - r["base"][1] - 9) < 1.5, r
    assert r["out_eq"] - r["base"][1] < -7.5, r
    assert r["meter"][0] and r["meter"][1][0] > r["meter"][0][0], ("рівні мають оновлюватися", r)
    assert r["quiet"] < -60 and r["board"] > -30, ("саундпад у мікрофоні", r)
    assert r["end"] and r["raw_new"][1] > -30, ("Discord бере мікрофон «сирим»: саундпад має бути й там", r)
    assert r["old_heard"] > -30 and r["raw_old"][1] < -60, ("старе місце «сирий» потік обходив — тож і перенесли", r)
    assert not r["move"][0]["bad"] and r["move"][1] and r["raw_moved"][1] > -30 and r["moved"] > -30, ("переїзд", r)
    assert r["disable"]["ok"] and not r["left"] and not r["clsid"] and not r["jr"], r
    assert r["adopt"][1] and r["adopt"][0]["new"] and r["adopted_eq"] - r["base"][1] < -7.5, r
    assert r["busy"][0] and not r["busy"][1]["bad"] and r["busy"][2] and not r["busy"][3], r
    assert not r["idle"][0] and not r["idle"][1]["bad"] and not r["idle"][2] and r["busy_eq"] - r["base"][1] < -7.5, r
    assert r["find"].get("text"), r
    assert r["again"]["ok"] and r["theirs"] == [True, True, []], r
    assert r["ms"]["enable, music"]["enable"][0] < 2500 and r["ms"]["disable"]["disable"][0] < 1500, r["ms"]
    assert r["same"] or not r["diff"][0].strip(), ("пристрої — точно як були", r)


def test_device_keeps_the_maker_module():
    """Модуль виробника не зникає, а стає вкладеним; вибір місця — як у Equalizer APO."""
    r = _run("""
import json, optimax_path
import engine as E, soundengine as SE
FX, G = SE.FX, "{11111111-1111-1111-1111-111111111111}"
def ops(kind, vals, fresh=False, props=(), mode=""):
    base = SE.MMDEV + ("\\\\Render\\\\" if kind == "out" else "\\\\Capture\\\\") + G
    E.reg_subkeys = lambda p: ["Properties"] + ([] if fresh else ["FxProperties"])
    E.reg_get = lambda p, n: (1, vals[n]) if p == base + "\\\\FxProperties" and n in vals else (
        (1, 1) if p.endswith("Properties") and n in props else None)
    o = SE.device_ops(kind, G, mode)
    return {x[2]: (x[3] if x[0] == "reg" else None) for x in o if not str(x[3:4]).startswith("('!") and
            not ("Child" in x[1] and x[2].startswith("{"))}
V, W = "{aaaaaaaa-0000-0000-0000-000000000001}", "{aaaaaaaa-0000-0000-0000-000000000002}"
print("RESULT " + json.dumps(dict(
    new=ops("out", {FX + "5": V, FX + "7": W, SE.FX_OFF: 1}), old=ops("out", {FX + "1": V, FX + "2": W}),
    sfx=ops("out", {FX + "5": V, FX + "7": W}, mode="sfx"), fresh=ops("mic", {}, True), bt=ops("out", {FX + "5": V}, props=["{b3f8fa53-0004-438e-9003-51a46e139bfc},41"]),
    mic=ops("mic", {FX + "5": V, FX + "1": W}), mic6=ops("mic", {FX + "5": V, FX + "6": W, SE.FX_MODES + "6": ["{ab}"]}), mic1=ops("mic", {FX + "1": W}),
    micbt=ops("mic", {FX + "5": V}, props=["{b3f8fa53-0004-438e-9003-51a46e139bfc},41"]))))
""")
    f = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},"
    pre, post = "{EACD2258-FCAC-4FF4-B36D-419E924A6D79}", "{EC1CC9CE-FAED-4822-828A-82A81A6F018F}"
    n, o, m = r["new"], r["old"], r["mic"]
    assert (n["PreMixChild"][-3:], n["PostMixChild"][-3:], n[f + "5"], n[f + "7"]) == ("01}", "02}", pre, post)
    assert n["{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},5"] is None and "{d3993a3f-99c2-4402-b5ec-a92a0367664b},5" in n
    assert (o[f + "1"], o[f + "2"], o["PreMixChild"][-3:], o["PostMixChild"][-3:]) == (pre, post, "01}", "02}")
    M = "{d3993a3f-99c2-4402-b5ec-a92a0367664b},"
    assert r["fresh"][f + "6"] == pre and f + "5" not in r["fresh"] and len(r["fresh"][M + "6"]) == 4 and r["bt"][f + "6"] == post
    assert r["sfx"][f + "5"] == pre and f + "7" not in r["sfx"] and r["sfx"]["PostMixChild"] == ""
    # мікрофон: наш модуль — у MFX з усіма режимами (діє й для «сирого» Discord), SFX виробника лишається, де був
    assert m[f + "6"] == pre and m[f + "1"] is None and f + "5" not in m and m["PreMixChild"] == m["PostMixChild"] == ""
    assert r["mic6"]["PreMixChild"][-3:] == "02}" and r["mic6"][M + "6"] == ["{ab}", *r["fresh"][M + "6"]]
    assert r["mic1"][f + "1"] == pre and M + "6" not in r["mic1"] and M + "5" not in r["mic1"]
    assert r["micbt"][f + "5"] == pre and f + "7" not in r["micbt"] and r["micbt"]["PreMixChild"][-3:] == "01}"


SIM = r"""
import json, os, sys
import optimax_path
import engine as E, secfs as SF, soundengine as SE
T, REG, cmds, bad = {"dword": 4, "sz": 1, "multi": 7}, {}, [], set()
k = lambda p: p.lower()
E.reg_get = lambda p, n: REG.get(k(p), {}).get(n.lower())
def put(p, n, v, t="sz"):
    REG.setdefault(k(p), {})[n.lower()] = (T.get(t, t), v)
E.reg_set = put
E.reg_del_value = lambda p, n: REG.get(k(p), {}).pop(n.lower(), None)
E.reg_subkeys = lambda p: sorted({x[len(p) + 1:].split("\\")[0] for x in REG if x.startswith(k(p) + "\\")})
E._reg_has = lambda p: any(x == k(p) or x.startswith(k(p) + "\\") for x in REG)
def run(c, *a, **kw):
    c = c if isinstance(c, str) else " ".join(c)
    cmds.append(c)
    for g in SE.APO_GUIDS:
        if c.startswith("regsvr32 /s"):
            put(SE.CLSID % g, "", c.split('"')[1])
        elif c.startswith("regsvr32 /u"):
            REG.pop(k(SE.CLSID % g), None)
    return 0, ""
class Live:
    def __init__(self, **kw): pass
E.run, E.DRY_RUN, E.IS_WIN, E.LiveState = run, False, True, Live
E.is_admin, E.invalidate_live = (lambda: True), (lambda: None)
E.tweak_state = lambda t, l, strict=False: None
E.compat = lambda t, h: ("ok", "")
E._cmd_pre = lambda pre: "already" if pre and pre[1]() else ""
E.BEFORE_APPLY.clear()
SE.demo, SE.default_device = (lambda: False), (lambda kind: "")
SE.prepare = SE._put_engine = SE.apply = lambda *a, **kw: None
SE.shipped_engine = lambda: ["x"]
SE._busy = lambda k, g: True  # музика грає: вмикаємо з перезапуском служби
SE.restart_audio = lambda log: cmds.append("RESTART") or True
SE._probe = lambda devs, log: (SE.restart_audio(log), [x for x in devs if x[1]["id"] in bad])
SF.trusted_location = lambda p: "program files" in p.lower()
isf = os.path.isfile
os.path.isfile = lambda p: "EqualizerAPO.dll" in str(p) or isf(p)
G, H = "{11111111-1111-1111-1111-111111111111}", "{22222222-2222-2222-2222-222222222222}"
log = lambda *_: None
def dev(g, **fx):
    b = SE.MMDEV + "\\Render\\" + g
    put(b, "DeviceState", 1, 4)
    put(b + "\\FxProperties", "x", "1")
    for i, v in fx.items():
        put(b + "\\FxProperties", SE.FX + i[1:], v)
    return b + "\\FxProperties"
def fresh():
    REG.clear(); cmds.clear(); bad.clear(); E.JOURNAL.data = {"applied": {}}
def snap():
    return json.dumps({a: b for a, b in sorted(REG.items()) if b and "child apos" not in a})
R = {}
fresh(); dev(G, _5="{OLD}"); a = snap(); R["on"] = SE.enable(log)["ok"]; R["ours"] = SE._ours("out", G)
SE.disable(log); R["back"] = snap() == a
# власний Equalizer APO не з Program Files
fresh(); dev(G); put(SE.REG, "InstallPath", "D:\\A"); put(SE.REG, "ConfigPath", "D:\\A\\config")
for g in SE.APO_GUIDS: put(SE.CLSID % g, "", "D:\\A\\EqualizerAPO.dll")
a = snap(); SE.enable(log); R["took"] = SE._registered(); SE.disable(log); R["foreign"] = snap() == a
# драйвер оновився: старих модулів не повертаємо
fresh(); f = dev(G, _5="{OLD}", _7="{OLDE}"); SE.enable(log)
REG[k(f)] = {"x": (1, "1"), (SE.FX + "5").lower(): (1, "{NEW}"), (SE.FX + "6").lower(): (1, "{NEWM}")}
a = json.dumps(REG[k(f)]); R["lost"] = len(SE.lost()); SE.disable(log); R["driver"] = json.dumps(REG[k(f)]) == a
fresh(); f = dev(G, _5="{OLD}"); SE.enable(log)
REG[k(f)] = {"x": (1, "1"), (SE.FX + "5").lower(): (1, "{NEW}")}
a = json.dumps(REG[k(f)]); SE.enable(log); R["re"] = SE._ours("out", G); SE.disable(log)
R["driver2"] = json.dumps(REG[k(f)]) == a
# «Вимкнути всі покращення» обходить і нас: повторне ввімкнення повертає, модуль виробника не губиться
fresh(); f = dev(G, _5="{OLD}"); SE.enable(log); put(f, SE.FX_OFF, 1, 4); R["off"] = SE._ours("out", G)
SE.enable(log); R["fixed"] = [SE._ours("out", G), E.reg_get(SE.REG + "\\Child APOs\\" + G, "PreMixChild")[1]]
# один пристрій не пустив: після відкату — ще один перезапуск; відкат зі «Змін» — теж
fresh(); dev(G); dev(H); bad.add(H); r = SE.enable(log); R["bad"] = [r["ok"], bool(r.get("note")), cmds[-1]]
R["h"] = SE._ours("out", H)
cmds.clear(); E.undo_ids(E.JOURNAL.newest_first(), log); R["ids"] = [cmds[-1], SE._ours("out", G), E.JOURNAL.count()]
# пристрій зник: його розділ не створюємо наново
fresh(); dev(G); SE.enable(log)
for x in [x for x in REG if "render" in x]: REG.pop(x)
E.undo_ids(E.JOURNAL.newest_first(), log); R["ghost"] = any("render" in x for x in REG); R["left"] = E.JOURNAL.count()
# власний Equalizer APO у Program Files: беремо його двигун, а «Вимкнути» повертає пристрої як були
fresh(); dev(G, _5="{OLD}", _7="{OLDE}"); P = "C:\\Program Files\\EqualizerAPO"
put(SE.REG, "InstallPath", P); put(SE.REG, "ConfigPath", P + "\\config")
for g in SE.APO_GUIDS: put(SE.CLSID % g, "", P + "\\EqualizerAPO.dll")
a = snap(); SE.enable(log); R["own"] = [SE._registered(), SE._ours("out", G)]
SE.disable(log); R["own"] += [snap() == a, E.JOURNAL.count()]
# щойно під'єднані навушники — без перезапуску служби; хто не прийняв, того не мучимо
playing = set(); SE._busy = lambda k, g: g in playing
SE._probe = lambda devs, log, restart=True: (True, [x for x in devs if x[1]["id"] in bad]) if not restart else None
fresh(); dev(G); put(SE.REG, "ConfigPath", SE.path("config")); E.JOURNAL.data["applied"][SE.TWEAK] = {"undo": []}
SE.F.CFG["sound_skip"] = []; cmds.clear(); bad.add(H); dev(H); R["join"] = [len(x) for x in SE.adopt(log).values()] + [len(cmds), SE._ours("out", G)]
# на навушниках уже грала музика: модуль лишається, перевірка — коли стихне
bad.clear(); SE.F.CFG["sound_skip"] = []; K = "{33333333-4444-5555-6666-777777777777}"; dev(K); bad.add(K); playing.add(K)
r = SE.adopt(log); R["busy"] = [len(r["wait"]), len(r["bad"]), SE._ours("out", K), SE.adopt(log)["new"]]
playing.clear(); bad.clear(); r = SE.adopt(log); R["busy"] += [len(r["new"]), SE._WAIT == set()]; bad.add(H)
SE._skip([H]); SE.E.undo_one(SE._dev_id("out", H), log)
R["join2"] = SE.adopt(log) == {"new": [], "bad": []}
# відкат одного пристрою й «Вимкнути всі покращення» — вибір людини: само не повертається
bad.clear(); put(SE.MMDEV + "\\Render\\" + G + "\\FxProperties", SE.FX_OFF, 1, 4)
R["respect"] = [SE.adopt(log)["new"], SE._ours("out", G)]
fresh(); dev(G); E.JOURNAL.data["applied"][SE.TWEAK] = {"undo": []}; put(SE.REG, "ConfigPath", SE.path("config"))
SE.F.CFG["sound_skip"] = []; SE.adopt(log); a = SE._ours("out", G)
E.undo_ids([SE._dev_id("out", G)], log); R["respect"] += [a, SE.adopt(log)["new"], SE._ours("out", G)]
print("RESULT " + json.dumps(R))
"""


def test_rollback_in_hard_cases():
    r = _run(SIM, "--real")
    assert r == dict(on=True, ours=True, back=True, took=True, foreign=True, lost=1, driver=True, re=True, driver2=True,
                     off=False, fixed=[True, "{OLD}"], bad=[True, True, "RESTART"], h=False,
                     ids=["RESTART", False, 0], ghost=False, left=0,
                     own=[False, True, True, 0], busy=[1, 0, True, [], 1, True], join=[1, 0, 1, 0, True], join2=True, respect=[[], False, True, [], False]), r


def test_headroom_covers_the_worst_case():
    for bands in ([SC.P(20, 15, 0.7, "LS")], [SC.P(1234, 15, 10)], [SC.P(18000, 12, 0.7, "HS")], SC.PRESETS["bass"]):
        s = SC.clean(dict(bands={"both": bands}))
        fr = [1 * 21000 ** (i / 3000) for i in range(3000)]
        for sr in (44100, 48000, 192000):
            assert max(SC.response(bands, fr, sr)) + SC.preamp(s) < 0.15, (bands, sr)
    s = SC.clean(dict(bands={"both": []}, tone={"wide": 1}))
    assert SC.preamp(s) <= -3.5


def test_game_preset_does_not_touch_the_choice():
    import soundengine as SE
    s = SC.clean({"on": True, "auto": True, "preset": "bass", "bands": {"both": SC.PRESETS["bass"]}})
    SE.GAME = "cs2"
    try:
        assert SE.effective(s)["bands"]["both"] == [list(b) for b in SC.PRESETS["cs2"]] and s["preset"] == "bass"
        assert SE.effective(dict(s, auto=False)) == dict(s, auto=False)
    finally:
        SE.GAME = ""
    o = SC.clean(dict(s, own=[dict(id="a" * 12, name="x", bands=[], tone={"night": 0.5})]))
    assert SC.choose_preset(o, "a" * 12)["tone"]["night"] == 0.5
    assert SC.choose_preset(o, "flat")["tone"] == SC.DEFAULT["tone"]


def test_kind_of_headphones():
    import engine as E
    import sounddev as SD
    old, vals = E.reg_get, {}
    E.reg_get = lambda p, n: (1, vals[n]) if n in vals else None
    try:
        for enum, inst, name, want in (
                ("BTHENUM", "", "Headphones (WH-1000XM4 Stereo)", "bt"), ("BTHHFENUM", "", "Headset (X)", "bt_call"),
                ("BTHENUM", "", "Headset (X Hands-Free AG Audio)", "bt_call"), ("BTHLEENUM", "", "Buds", "bt"),
                ("USB", "", "Динаміки (Arctis 7 Wireless)", "radio"), ("USB", "", "Speakers (2.4G Receiver)", "radio"),
                ("", "{1}.USB\\VID_1532", "Speakers (Kraken)", "usb"), ("HDAUDIO", "", "Realtek", "wire"),
                ("ROOT", "", "CABLE Input", "virtual"), ("", "", "?", "")):
            vals.clear()
            vals.update({k: v for k, v in ((SD.ENUM, enum), (SD.INST, inst)) if v})
            assert SD.link("x", name) == want, name
        vals.update({SD.ENUM: "HDAUDIO", SD.FORM: 9})
        assert SD.link("x", "TV") == "display"
    finally:
        E.reg_get = old
