"""7.9: звуковий модуль (native/sound). Бібліотеку запускаємо так, як Equalizer APO: VSTPluginMain -> dispatcher ->
processReplacing, із параметрами з mic.bin. Немає зібраного модуля — пропуск."""
import ctypes
import json
import math
import os
import random
import struct
import subprocess
import tempfile

import pytest

from _util import IS_WIN, ROOT, skip

REL = os.path.join(ROOT, "native", "sound", "target", "release")
DLL = os.path.join(REL, "optimax_sound.dll" if IS_WIN else "liboptimax_sound.so")
EXE = os.path.join(REL, "optimax-sound.exe" if IS_WIN else "optimax-sound")
SR = 48000
N = 80
(ON, IN_GAIN, NS, GATE, AGC, AGC_T, DEESS, COMP, WARM, LOWCUT, OUT_GAIN, PITCH, ROBOT, RADIO, ECHO, REVERB,
 DRIVE) = range(17)
PP = ctypes.POINTER(ctypes.POINTER(ctypes.c_float))
MASTER = ctypes.CFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_ssize_t,
                          ctypes.c_void_p, ctypes.c_float)
DISP = ctypes.CFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_ssize_t,
                        ctypes.c_void_p, ctypes.c_float)
PROC = ctypes.CFUNCTYPE(None, ctypes.c_void_p, PP, PP, ctypes.c_int32)


class AEffect(ctypes.Structure):
    _fields_ = [("magic", ctypes.c_int32), ("dispatcher", DISP), ("process", PROC), ("setp", ctypes.c_void_p),
                ("getp", ctypes.c_void_p), ("programs", ctypes.c_int32), ("params", ctypes.c_int32),
                ("ins", ctypes.c_int32), ("outs", ctypes.c_int32), ("flags", ctypes.c_int32),
                ("r1", ctypes.c_ssize_t), ("r2", ctypes.c_ssize_t), ("delay", ctypes.c_int32),
                ("q1", ctypes.c_int32), ("q2", ctypes.c_int32), ("ratio", ctypes.c_float),
                ("object", ctypes.c_void_p), ("user", ctypes.c_void_p), ("uid", ctypes.c_int32),
                ("version", ctypes.c_int32), ("replacing", PROC), ("dbl", ctypes.c_void_p),
                ("future", ctypes.c_char * 56)]


def need():
    if not (os.path.isfile(DLL) and os.path.isfile(EXE)):
        skip("native/sound is not built")


def write_params(path, seq=2, bands=(), **kw):
    v = [0.0] * N
    v[ON], v[GATE], v[AGC_T] = 1.0, -100.0, -20.0
    for k, x in kw.items():
        v[globals()[k]] = float(x)
    v[19] = len(bands)
    for i, b in enumerate(bands):
        v[20 + i * 4:24 + i * 4] = b
    with open(path, "wb") as f:
        f.write(struct.pack("<4I", 0x4E53584F, 1, seq, N) + struct.pack(f"<{N}f", *v))


class Host:
    """Мінімальний хост VST. На Windows модуль шукає live поруч із папкою bin, у якій лежить."""

    def __init__(self, sr=SR, mode=b"mic", mono=True, **params):
        need()
        self.root = tempfile.mkdtemp(prefix="oxs_")
        self.live = os.path.join(self.root, "live")
        os.makedirs(self.live)
        os.makedirs(os.path.join(self.root, "bin"))
        lib = DLL
        if IS_WIN:
            import shutil
            lib = shutil.copy(DLL, os.path.join(self.root, "bin", "optimax_sound.dll"))
        os.environ["OPTIMAX_SOUND_DIR"] = self.live
        subprocess.run([EXE, "blank", self.live], check=True, capture_output=True)
        write_params(os.path.join(self.live, "mic.bin"), **params)
        if mode == b"out":
            os.replace(os.path.join(self.live, "mic.bin"), os.path.join(self.live, "out.bin"))
        self.cb = MASTER(lambda fx, op, i, v, p, o: (1 if mono else 0) if op == 4 else 2400 if op == 1 else 0)
        self.lib = ctypes.CDLL(lib)
        self.lib.VSTPluginMain.restype = ctypes.POINTER(AEffect)
        self.fx = self.lib.VSTPluginMain(self.cb)
        e = self.fx.contents
        assert e.magic == 0x56737450 and (e.ins, e.outs) == (2, 2) and e.flags & 0x30 == 0x30
        self.d(0)
        self.d(10, opt=float(sr))
        self.d(11, val=512)
        self.d(24, val=len(mode), ptr=ctypes.cast(ctypes.c_char_p(mode), ctypes.c_void_p))
        self.d(12, val=1)

    def d(self, op, val=0, ptr=None, opt=0.0):
        return self.fx.contents.dispatcher(ctypes.addressof(self.fx.contents), op, 0, val, ptr, opt)

    def run(self, left, right=None, block=480, each=None):
        right = right if right is not None else [0.0] * len(left)
        out = ([], [])
        for a in range(0, len(left), block):
            if each:
                each(a)
            n = min(block, len(left) - a)
            bufs = [(ctypes.c_float * n)(*c[a:a + n]) for c in (left, right)]
            outs = [(ctypes.c_float * n)() for _ in range(2)]
            t = ctypes.POINTER(ctypes.c_float) * 2
            self.fx.contents.replacing(ctypes.addressof(self.fx.contents), t(*[ctypes.cast(b, ctypes.POINTER(
                ctypes.c_float)) for b in bufs]), t(*[ctypes.cast(b, ctypes.POINTER(ctypes.c_float)) for b in outs]), n)
            out[0].extend(outs[0])
            out[1].extend(outs[1])
        return out

    def close(self):
        self.d(12, val=0)
        self.d(1)


def sine(f, s=1.0, amp=0.1, sr=SR):
    return [amp * math.sin(2 * math.pi * f * i / sr) for i in range(int(s * sr))]


def rms(x):
    return math.sqrt(sum(v * v for v in x) / max(1, len(x)))


def dbr(a, b):
    return 20 * math.log10(max(1e-9, a) / max(1e-9, b))


def tone(x, f, sr=SR):
    """Амплітуда однієї частоти в сигналі."""
    s = sum(v * math.sin(2 * math.pi * f * i / sr) for i, v in enumerate(x))
    c = sum(v * math.cos(2 * math.pi * f * i / sr) for i, v in enumerate(x))
    return 2 * math.hypot(s, c) / len(x)


def once(sig, sr=SR, mono=True, right=None, **p):
    h = Host(sr=sr, mono=mono, **p)
    out = h.run(sig, right)
    h.close()
    return out


def test_off_is_bit_exact():
    x = sine(440)
    left, right = once(x, ON=0)
    assert max(abs(a - b) for a, b in zip(left, x)) < 1e-6 and left == right, "моно-мікрофон чути в обох каналах"


def test_eq_band_and_low_cut():
    x = sine(1000)
    y = once(x, bands=[(0, 1000, 6, 1)])[0]
    assert abs(dbr(rms(y[24000:]), rms(x[24000:])) - 6) < 0.2
    y = once(sine(40), LOWCUT=100)[0]
    assert dbr(rms(y[24000:]), rms(sine(40))) < -20


def test_noise_suppression_removes_noise_at_any_rate():
    rnd = random.Random(1)
    for sr in (48000, 44100, 16000):
        noise, lp = [], 0.0
        for _ in range(sr * 2):  # шум кімнати: більше низьких, як від кулера
            lp = lp * 0.9 + rnd.gauss(0, 0.02) * 0.1
            noise.append(lp * 4)
        y = once(noise, sr=sr, NS=1.0)[0]
        assert dbr(rms(y[sr:]), rms(noise[sr:])) < -25, sr
        h = Host(sr=sr, NS=1.0)
        z = h.run(noise, block=441)[0]  # інший розмір блока — той самий результат, без пропусків
        h.close()
        assert len(z) == len(noise) and abs(dbr(rms(z[sr:]), rms(y[sr:]))) < 1.5


def test_noise_suppression_keeps_a_voice():
    """Штучна «мова»: гармоніки 130 Гц зі складами. Шум поруч — голос лишається, паузи тихі."""
    rnd = random.Random(3)
    x = []
    for i in range(SR * 4):
        t = i / SR
        env = max(0.0, math.sin(2 * math.pi * 3 * t)) if t % 2 < 1.4 else 0.0
        f0 = 130 + 12 * math.sin(2 * math.pi * 1.3 * t)
        x.append(env * sum(0.12 / k * math.sin(2 * math.pi * f0 * k * t) for k in range(1, 12)) + rnd.gauss(0, 0.004))
    y = once(x, NS=1.0)[0]
    talk = slice(int(SR * 2.2), int(SR * 3.3))
    assert dbr(rms(y[talk]), rms(x[talk])) > -6
    pause = slice(int(SR * 3.8), int(SR * 3.98))
    assert dbr(rms(y[pause]), rms(x[pause])) < -12


def test_gate_agc_and_limiter():
    quiet, loud = [v * 0.02 for v in sine(300)], sine(300, amp=0.3)
    y = once(loud + quiet + quiet, GATE=-40)[0]
    assert abs(dbr(rms(y[12000:40000]), rms(loud[12000:40000]))) < 0.5, "мову поріг не чіпає"
    assert rms(y[-24000:]) < 1e-4, "у паузі — тиша"
    def talk(amp):  # склади 3 рази на секунду: рівний тон — це шум, його автогучність не піднімає
        return [v * max(0.0, math.sin(2 * math.pi * 3 * i / SR)) for i, v in enumerate(sine(300, 8, amp=amp))]
    a = once(talk(0.03), AGC=1, AGC_T=-20)[0]
    b = once(talk(0.6), AGC=1, AGC_T=-20)[0]
    assert abs(dbr(rms(a[-48000:]), rms(b[-48000:]))) < 7 and rms(a[-48000:]) > 0.05
    y = once(sine(300, amp=0.8), IN_GAIN=24)[0]
    assert max(map(abs, y)) <= 0.9, "лімітер: без перевантаження"


def test_pitch_moves_the_tone():
    for st, want in ((12, 440), (-12, 110), (5, 293.7)):
        y = once(sine(220, 2), PITCH=st)[0][SR:]
        near = max(tone(y, want + d) for d in (-22, 0, 22))
        assert near > 3 * tone(y, 220), (st, near, tone(y, 220))


def test_every_effect_is_audible_and_stable():
    rnd = random.Random(2)
    x = [v * (0.5 + 0.5 * math.sin(i / 9000)) + rnd.gauss(0, 0.002) for i, v in enumerate(sine(180, 2, 0.2))]
    base = once(x)[0]
    for k in ("ROBOT", "RADIO", "ECHO", "REVERB", "DRIVE", "WARM", "COMP"):
        y = once(x, **{k: 1.0})[0]
        assert all(math.isfinite(v) for v in y) and max(map(abs, y)) <= 0.9, k
        assert rms([a - b for a, b in zip(y, base)]) > 0.004, f"{k}: нічого не змінює"


def test_live_parameters_and_broken_input():
    h = Host()
    p = os.path.join(h.live, "mic.bin")

    def each(a):
        if a == 24000:  # OptimaX пише у той самий файл, поки він відкритий
            write_params(p + ".n", seq=4, OUT_GAIN=-20)
            with open(p + ".n", "rb") as s, open(p, "r+b") as f:
                f.write(s.read())
    y = h.run(sine(500), each=each)[0]
    h.close()
    assert dbr(rms(y[-12000:]), rms(y[6000:20000])) < -19
    z = once([float("nan")] * 4800 + sine(500), COMP=0.5, NS=0.5)[0]
    assert all(math.isfinite(v) for v in z)


def test_night_mode_keeps_direction():
    need()
    h = Host(mode=b"out")
    with open(os.path.join(h.live, "out.bin"), "r+b") as f:
        f.seek(16 + 4)
        f.write(struct.pack("<f", 0.8))
        f.seek(8)
        f.write(struct.pack("<I", 4))
    boom = sine(100, 1, 0.8)
    out = h.run(boom + sine(100, 1, 0.02), [v * 0.5 for v in boom] + sine(100, 1, 0.01))
    h.close()
    big, small = rms(out[0][24000:48000]), rms(out[0][-24000:])
    assert dbr(big, small) < dbr(0.8, 0.02) - 8, "гучне тихіше відносно тихого"
    assert abs(rms(out[0][24000:48000]) / rms(out[1][24000:48000]) - 2) < 0.02, "баланс каналів той самий"


def test_music_effects_reach_the_module():
    """7.10: «Для музики» — значення з soundcfg.out_values справді діють у бібліотеці: бас 50 Гц отримує обертони,
    тихий низ гучнішає, а без ефектів звук не змінюється."""
    need()
    import soundcfg as SC
    base = SC.clean({"on": True, "preset": "flat", "bands": {}})

    def go(x, vol=1.0, **fx):
        h = Host(mode=b"out")
        s = dict(base, music=dict(base["music"], **fx))
        SC.write_params(os.path.join(h.live, "out.bin"), SC.out_values(s, vol))
        y = h.run(x, x)[0]
        h.close()
        return y[24000:48000]
    low, quiet = sine(50, 1, 0.3), sine(50, 1, 0.03)
    assert dbr(rms(go(low)), rms(low[24000:])) == pytest.approx(0, abs=0.01)
    assert dbr(rms(go(low, deep=1)), rms(low[24000:])) > 0.5
    assert dbr(rms(go(quiet, 0.2, dyn=1)), rms(quiet[24000:])) > 5 > 1 > dbr(rms(go(sine(50, 1, 0.5), dyn=1)), 0.3536)


def test_makeup_restores_loudness_without_clipping():
    """7.9: makeup (p[2]) повертає гучність, яку з'їв запас Preamp, а лімітер тримає піки підсиленої смуги від хрипу."""
    need()
    h = Host(mode=b"out")
    with open(os.path.join(h.live, "out.bin"), "r+b") as f:
        f.seek(16 + 8)              # індекс 2 — makeup, дБ (ніч = 0)
        f.write(struct.pack("<f", 4.0))
        f.seek(8)
        f.write(struct.pack("<I", 4))
    q = sine(500, 1, 0.1)           # далеко від повної шкали — лімітер мовчить, чистий +4 дБ
    out = h.run(q, q)
    h.close()
    assert 3.5 < dbr(rms(out[0][24000:48000]), rms(q[24000:48000])) < 4.5, "makeup ≈ +4 дБ"
    h2 = Host(mode=b"out")
    with open(os.path.join(h2.live, "out.bin"), "r+b") as f:
        f.seek(16 + 8)
        f.write(struct.pack("<f", 6.0))
        f.seek(8)
        f.write(struct.pack("<I", 4))
    loud = sine(500, 1, 0.7)        # 0.7·2 ≈ 1.4 до шкали — лімітер мусить утримати
    o2 = h2.run(loud, loud)
    h2.close()
    assert max(abs(v) for v in o2[0][24000:48000]) <= 0.92, "лімітер тримає пік нижче повної шкали"


def test_mixed_noise_suppression_has_no_echo():
    """Шумодав на 50 %: частини без обробки й з обробкою складаються вчасно, а не з різницею в 10 мс."""
    x = [v * max(0.0, math.sin(2 * math.pi * 3 * i / SR)) for i, v in enumerate(
        [sum(0.12 / k * math.sin(2 * math.pi * 130 * k * i / SR) for k in range(1, 12)) for i in range(SR * 3)])]
    y = once(x, NS=0.001)[0]
    a, b = x[SR:SR * 2], y[SR + 960:SR * 2 + 960]
    assert rms([p - q for p, q in zip(a, b)]) < 0.02 * rms(a), "затримка — рівно 20 мс, без другої копії"


def test_changes_do_not_click_and_old_echo_is_gone():
    base = [0.2 * math.sin(2 * math.pi * 200 * i / SR) for i in range(SR)]
    for kw in (dict(COMP=0.65), dict(DRIVE=0.5), dict(NS=1), dict(PITCH=-5)):
        h = Host()

        def each(a):
            if a == 24000:
                write_params(os.path.join(h.live, "n"), seq=4, **kw)
                with open(os.path.join(h.live, "n"), "rb") as s, open(os.path.join(h.live, "mic.bin"), "r+b") as f:
                    f.write(s.read())
        y = h.run(base, each=each)[0]
        h.close()
        assert max(abs(p - q) for p, q in zip(y[23900:24600], y[23901:24601])) < 0.03, kw


def test_switching_voices_does_not_click():
    """Автогучність, поріг, кількість смуг, шумодав, висота — увімкнення й вимкнення посеред звуку."""
    base = [0.05 * math.sin(2 * math.pi * 203 * i / SR) for i in range(SR * 2)]
    eq = dict(bands=[(0, 200, 9, 1), (0, 3000, 4, 1)])
    for a, b in ((dict(AGC=1), {}), ({}, dict(AGC=1)), ({}, eq), (eq, {}), ({}, dict(GATE=-45)), ({}, dict(NS=0.35)),
                 (dict(NS=0.35), {}), ({}, dict(PITCH=-5)), (dict(AGC=1, NS=0.5, **eq), dict(PITCH=4)),
                 ({}, dict(LOWCUT=90)), (dict(AGC=1), dict(ON=0))):
        h = Host(**a)

        def each(n):
            if n == 48000:
                write_params(os.path.join(h.live, "n"), seq=4, **b)
                with open(os.path.join(h.live, "n"), "rb") as s, open(os.path.join(h.live, "mic.bin"), "r+b") as f:
                    f.write(s.read())
        y = h.run(base, each=each)[0]
        h.close()
        d = [abs(p - q) for p, q in zip(y, y[1:])]
        usual = max(max(d[40000:47900]), max(d[80000:95000]), 0.0015)
        assert max(d[47990:60000]) < 2.5 * usual, (a, b, max(d[47990:60000]), usual)


def test_one_silent_side_does_not_make_the_voice_quieter():
    x = sine(300, 1)
    y = once([0.0] * len(x), right=x, mono=False)[0]
    assert abs(dbr(rms(y[SR // 2:]), rms(x[SR // 2:]))) < 0.3
    y = once(x, right=x, mono=False)[0]
    assert abs(dbr(rms(y[SR // 2:]), rms(x[SR // 2:]))) < 0.1


def test_plugin_window_keeps_settings():
    """Вікно плагіна тестуємо на власному модулі: вікна в нього немає, а налаштування читаються й пишуться."""
    need()
    f = os.path.join(tempfile.mkdtemp(), "t.txt")
    with open(f, "w") as h:
        h.write(' ChunkData "b3V0"')
    r = subprocess.run([EXE, "vst", DLL, f, "-"], capture_output=True)
    assert json.loads(r.stdout)["ok"] and open(f).read() == ' ChunkData "b3V0"'
    r = subprocess.run([EXE, "vst", DLL, f, "Вікно"], capture_output=True)
    assert json.loads(r.stdout)["err"] == "noeditor" and "b3V0" in open(f).read()
