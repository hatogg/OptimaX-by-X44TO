"""
OptimaX 7.9 — «Звук»: двигун. Обробка звуку «для всіх програм одразу» у Windows можлива лише всередині самої звукової
системи (audiodg.exe). Туди OptimaX ставить модуль Equalizer APO 1.4.2 (Jonas Thedering, GPL-2.0-or-later,
https://sourceforge.net/projects/equalizerapo/): файли з офіційного інсталятора, незмінні, лежать у нашому інсталяторі.

Що змінюється в системі — усе через журнал відкату, і все повертає «Вимкнути»:
• sound:engine — розділ HKLM\\SOFTWARE\\EqualizerAPO, реєстрація модуля (regsvr32) і DisableProtectedAudioDG=1 (без
  цього Windows не завантажує звукові модулі без підпису Microsoft; деякі захищені DRM плеєри можуть не грати);
• sound:dev:… — для кожного пристрою: наш модуль перед модулем виробника, який працює далі всередині нього.
Якщо Equalizer APO вже встановила сама людина — беремо її двигун і міняємо лише ConfigPath (та додаємо пристрої).

Межа довіри: двигун, конфігурація, модуль і плагіни — у ProgramData\\OptimaX\\sound, куди пишуть тільки адміністратори
(рядок VSTPlugin завантажує будь-яку бібліотеку в службу звуку, тож чужа папка конфігурації не годиться).
"""
from __future__ import annotations

import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import engine as E
import features as F
import optimax_path
import soundcfg as SC
from i18n import tr

VERSION = "1.4.2"
ENGINE_FILES = ("EqualizerAPO.dll", "fftw3f.dll", "sndfile.dll", "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll",
                "vcruntime140.dll", "vcruntime140_1.dll")
REG = r"HKLM\SOFTWARE\EqualizerAPO"
MMDEV = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio"
APO_GUIDS = ("{eacd2258-fcac-4ff4-b36d-419e924a6d79}", "{ec1cc9ce-faed-4822-828a-82a81a6f018f}")  # до змішування, після
FX = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},"  # 1 LFX, 2 GFX, 5 SFX, 6 MFX, 7 EFX; 13–15 — їхні списки (Windows 10+)
FX_MODES = "{d3993a3f-99c2-4402-b5ec-a92a0367664b},"
MODE_DEFAULT = "{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}"
FX_OFF = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},5"  # «Вимкнути всі покращення» у властивостях пристрою
FX_VALUES = tuple(FX + str(i) for i in (1, 2, 5, 6, 7))
TWEAK, TWEAK_DEV = "sound:engine", "sound:dev:"
EXE, DLL = "optimax-sound.exe", "optimax_sound.dll"
_LOCK = threading.RLock()


def demo() -> bool:
    """Перегляд: не Windows або --dry-run. Систему не читаємо й не чіпаємо — показуємо приклад."""
    return not E.IS_WIN or E.DRY_RUN


# ───────────────────────── стан ─────────────────────────
def state() -> dict:
    return SC.clean(F.CFG["sound"])


def save(s: dict) -> None:
    F.CFG["sound"] = s


# ───────────────────────── файли ─────────────────────────
def root() -> str:
    import mining as MG
    return MG.layer_root("sound")


def path(*parts) -> str:
    return os.path.join(root(), *parts)


def _shipped(name: str) -> str:
    """Файл із папки програми, якому можна довіряти (як native.exe_path), або ""."""
    if getattr(sys, "frozen", False):
        p = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), name)
    elif name.startswith("soundengine"):
        p = os.path.join(optimax_path.ROOT, "packaging", name)
    else:
        if not E.IS_WIN:
            name = {EXE: "optimax-sound", DLL: "liboptimax_sound.so"}[name]
        p = os.path.join(optimax_path.ROOT, "native", "sound", "target", "release", name)
    if not os.path.isfile(p):
        return ""
    if E.IS_WIN:
        import secfs as SF
        if SF.is_reparse(p) or not SF.trusted_location(p) or not SF.trusted_owner(p):
            return ""
    return p


def tool() -> str:
    return _shipped(EXE)


def tool_run(args: list, timeout: int = 60) -> dict:
    """Одна команда optimax-sound -> її JSON; збій — {"ok": False}."""
    exe = tool()
    if not exe:
        return {"ok": False, "err": "tool"}
    flags = subprocess.CREATE_NO_WINDOW if E.IS_WIN else 0
    try:
        p = subprocess.run([exe, *args], capture_output=True, timeout=timeout, creationflags=flags)
        r = json.loads(p.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        return r if isinstance(r, dict) else {"ok": False}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return {"ok": False, "err": "tool"}


def _dirs(log) -> None:
    import mining as MG
    for d in ("", "bin", "live", "config", "plugins", "clips"):
        MG._secure(path(d) if d else root(), log)


def dll_path() -> str:
    """Модуль у bin\\ з частиною суми в імені: службу звуку не зупиняємо, щоб замінити завантажений файл."""
    src = _shipped(DLL)
    if not src:
        return ""
    return path("bin", f"optimax_sound-{E.file_sha256(src)[:10]}.dll")


def _put(name: str, text: str) -> None:
    """Файл конфігурації — цілком і одразу: двигун перечитує папку щойно вона змінилась."""
    p = path("config", name)
    try:
        with open(p, encoding="utf-8", newline="") as f:
            if f.read() == text:
                return
    except OSError:
        pass
    tmp = path(name + ".part")  # не в папці config: інакше двигун перечитував би її двічі
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, p)


def prepare(log) -> str:
    """Папки, модуль і порожні файли даних. -> шлях модуля."""
    _dirs(log)
    dst, src = dll_path(), _shipped(DLL)
    if dst and (not os.path.isfile(dst) or E.file_sha256(dst) != E.file_sha256(src)):
        shutil.copyfile(src, dst)
        for old in glob.glob(os.path.join(glob.escape(path("bin")), "optimax_sound-*.dll")):
            if old != dst:
                try:
                    os.remove(old)
                except OSError:
                    pass  # служба звуку ще тримає — приберемо наступного разу
    tool_run(["blank", path("live")])
    if not demo():  # рівні для індикатора пише служба звуку (LOCAL SERVICE)
        import secfs as SF
        SF._icacls(path("live", "meter.bin"), "/grant", "*S-1-5-19:(M)")
    for n in ("plugins_out.txt", "plugins_mic.txt"):
        if not os.path.isfile(path("config", n)):
            _put(n, "# OptimaX\r\n")
    return dst


# ───────────────────────── пристрої ─────────────────────────
DEMO = {"out": [dict(id="{11111111-1111-1111-1111-111111111111}", name="Навушники (USB Audio)", on=True, default=True),
                dict(id="{22222222-2222-2222-2222-222222222222}", name="Колонки (Realtek)", on=False, default=False)],
        "mic": [dict(id="{33333333-3333-3333-3333-333333333333}", name="Мікрофон (USB Audio)", on=True, default=True)]}


def devices(kind: str) -> list:
    """Увімкнені й під'єднані пристрої: [{id, name, on — чи стоїть на ньому двигун, default}]."""
    if demo():
        return [dict(d) for d in DEMO[kind]]
    base = MMDEV + ("\\Render" if kind == "out" else "\\Capture")
    dflt = default_device(kind)
    out = []
    for g in E.reg_subkeys(base):
        st = E.reg_get(f"{base}\\{g}", "DeviceState")
        if not SC.GUID_RE.match(g) or not st or st[1] != 1:
            continue
        pr = f"{base}\\{g}\\Properties"
        conn = E.reg_get(pr, "{a45c254e-df1c-4efd-8020-67d146a850e0},2")
        dev = E.reg_get(pr, "{b3f8fa53-0004-438e-9003-51a46e139bfc},6")
        name = " ".join(x for x in (str(conn[1]) if conn else "", f"({dev[1]})" if dev else "") if x) or g
        fx = [E.reg_get(f"{base}\\{g}\\FxProperties", v) for v in FX_VALUES]
        on = any(v and str(v[1]).lower() in APO_GUIDS for v in fx)
        out.append(dict(id=g.lower(), name=name[:80], on=on, default=g.lower() == dflt))
    return sorted(out, key=lambda d: (not d["default"], d["name"]))


class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]

    @classmethod
    def of(cls, text: str):
        import uuid
        return cls.from_buffer_copy(uuid.UUID(text).bytes_le)


def _call(obj, index: int, types: list, *args) -> int:
    """Метод COM за номером у таблиці. Повертає HRESULT."""
    tbl = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(tbl[index])(obj, *args)


class _Com:
    """Перелік звукових пристроїв Windows (IMMDeviceEnumerator) на час блока with."""

    def __enter__(self):
        self.ole = ctypes.WinDLL("ole32")
        self.init = self.ole.CoInitializeEx(None, 0) in (0, 1)
        self.objs = []
        p = ctypes.c_void_p()
        a, b = (_GUID.of(x) for x in ("bcde0395-e52f-467c-8e3d-c4579291692e", "a95664d2-9614-4f35-a746-de8db63617e6"))
        if self.ole.CoCreateInstance(ctypes.byref(a), None, 23, ctypes.byref(b), ctypes.byref(p)) < 0 or not p:
            self.__exit__()
            raise OSError("MMDeviceEnumerator")
        self.enum = self.keep(p)
        return self

    def keep(self, p):
        self.objs.append(p)
        return p

    def device(self, kind: str, guid: str = ""):
        p = ctypes.c_void_p()
        if guid:
            did = ("{0.0.0.00000000}." if kind == "out" else "{0.0.1.00000000}.") + guid
            hr = _call(self.enum, 5, [ctypes.c_wchar_p, ctypes.c_void_p], did, ctypes.byref(p))
        else:
            hr = _call(self.enum, 4, [ctypes.c_int, ctypes.c_int, ctypes.c_void_p], 0 if kind == "out" else 1, 0,
                       ctypes.byref(p))
        if hr < 0 or not p:
            raise OSError("device")
        return self.keep(p)

    def __exit__(self, *_a):
        for p in reversed(self.objs):
            _call(p, 2, [])
        self.objs = []
        if self.init:
            self.ole.CoUninitialize()


def default_device(kind: str) -> str:
    if demo():
        return DEMO[kind][0]["id"]
    try:
        with _Com() as c:
            p = ctypes.c_wchar_p()
            if _call(c.device(kind), 5, [ctypes.c_void_p], ctypes.byref(p)) < 0 or not p.value:
                return ""
            return p.value.rsplit(".", 1)[-1].lower()  # рядок COM свідомо не звільняємо окремо: десятки байтів
    except OSError:
        return ""


_VOL = {"out": 0.8, "mic": 0.9}


def volume(kind: str, guid: str = "", set_to: float = None):
    """Гучність пристрою 0…1 (None — не прочитати); set_to — встановити."""
    if demo():
        if set_to is not None:
            _VOL[kind] = set_to
        return _VOL[kind]
    try:
        with _Com() as c:
            v = ctypes.c_void_p()
            iid = _GUID.of("5cdf2c82-841e-4546-9722-0cf74078229a")
            if _call(c.device(kind, guid), 3, [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p],
                     ctypes.byref(iid), 23, None, ctypes.byref(v)) < 0 or not v:
                return None
            c.keep(v)
            if set_to is not None:
                _call(v, 7, [ctypes.c_float, ctypes.c_void_p], max(0.0, min(1.0, set_to)), None)
            f = ctypes.c_float()
            return f.value if _call(v, 9, [ctypes.c_void_p], ctypes.byref(f)) >= 0 else None
    except OSError:
        return None


# ───────────────────────── Equalizer APO ─────────────────────────
def own_dir() -> str:
    return path("engine", VERSION)


def shipped_engine() -> list:
    """Файли двигуна поруч із програмою або [], якщо бракує хоч одного."""
    fs = [_shipped(os.path.join("soundengine", n)) for n in ENGINE_FILES]
    return fs if all(fs) else []


def foreign_dir() -> str:
    """Папка Equalizer APO, який людина встановила сама, або ""."""
    if demo():
        return ""
    v = E.reg_get(REG, "InstallPath")
    d = str(v[1]) if v else ""
    if not d or os.path.normcase(d) == os.path.normcase(own_dir()):
        return ""
    dll = os.path.join(d, "EqualizerAPO.dll")
    if not os.path.isfile(dll):
        return ""
    import secfs as SF
    return d if SF.trusted_location(dll) else ""


def _put_engine() -> None:
    """Двигун — у захищену папку: файли в папці програми служба звуку тримала б відкритими під час оновлення."""
    os.makedirs(own_dir(), exist_ok=True)
    for src in shipped_engine():
        dst = os.path.join(own_dir(), os.path.basename(src))
        if not os.path.isfile(dst) or E.file_sha256(dst) != E.file_sha256(src):
            shutil.copyfile(src, dst)


def status() -> dict:
    """{engine — двигун є (у програмі чи встановлений людиною), active — діє наша конфігурація, tool — є модуль}"""
    active = E.JOURNAL.has(TWEAK)
    if active and not demo():
        v = E.reg_get(REG, "ConfigPath")
        active = bool(v) and os.path.normcase(str(v[1])) == os.path.normcase(path("config"))
    return dict(engine=demo() or active or bool(shipped_engine() or foreign_dir()), active=active,
                tool=bool(tool() and _shipped(DLL)))


def restart_audio(log) -> bool:
    """Двигун читає шлях конфігурації лише під час запуску служби. Звук пропадає на 2–3 с."""
    if demo():
        log("  [dry-run] net stop/start Audiosrv")
        return True
    E.run(["net", "stop", "Audiosrv", "/y"], 40, log)
    for _ in range(4):  # без звуку не лишаємо: запуск повторюємо, поки служба не запрацює
        if E.run(["net", "start", "Audiosrv"], 40, log)[0] == 0 or F.service_running("Audiosrv"):
            return True
        time.sleep(1.5)
    log(tr("snd.audio_fail"))
    return False


def _registered() -> bool:
    v = E.reg_get(r"HKLM\SOFTWARE\Classes\CLSID\%s\InprocServer32" % APO_GUIDS[0], "")
    return bool(v) and os.path.normcase(str(v[1])) == os.path.normcase(os.path.join(own_dir(), "EqualizerAPO.dll"))


def tweak() -> E.Tweak:
    ops = [E.R(REG, "ConfigPath", path("config"), "sz")]
    if not foreign_dir():
        dll = os.path.join(own_dir(), "EqualizerAPO.dll")
        ops = [E.R(REG, "InstallPath", own_dir(), "sz"), *ops, E.R(REG, "EnableTrace", "false", "sz"),
               E.R(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Audio", "DisableProtectedAudioDG", 1),
               E.C(f'regsvr32 /s "{dll}"', f'regsvr32 /u /s "{dll}"', 60, ("fn", _registered))]
    t = E.Tweak(TWEAK, "game", ops)
    t._title = tr("snd.tweak")
    return t


def device_ops(kind: str, guid: str) -> list:
    """Зміни одного пристрою — ті самі, що робить власний вибір пристроїв Equalizer APO (DeviceAPOInfo::install): модуль
    виробника не зникає, а стає вкладеним (PreMixChild / PostMixChild)."""
    key = MMDEV + ("\\Render\\" if kind == "out" else "\\Capture\\") + guid
    fx, child, out = key + "\\FxProperties", REG + "\\Child APOs\\" + guid, kind == "out"
    cur = {}
    for i in (1, 2, 5, 6, 7, 13, 14, 15):
        v = E.reg_get(fx, FX + str(i))
        if v and not (i < 13 and str(v[1]).lower() in APO_GUIDS):
            cur[i] = v[1] if i > 7 else str(v[1])
    fresh = "fxproperties" not in [k.lower() for k in E.reg_subkeys(key)]
    if fresh or ((1 in cur or 2 in cur) and not any(i in cur for i in (5, 6, 7, 13, 14, 15))):
        pre, post, alt = 1, 2, (5, 6)
    else:  # Bluetooth у Windows 11 може бути спільним пристроєм: EFX там не діє
        pre, post, alt = 5, 6 if E.reg_get(key + "\\Properties", "{b3f8fa53-0004-438e-9003-51a46e139bfc},41") else 7, (1, 2)
    if pre not in cur and post not in cur:
        a, b = cur.get(alt[0], ""), cur.get(alt[1], "")
    else:
        a, b = cur.get(pre, ""), cur.get(post, "")
    ops = [E.R(child, "PreMixChild", a, "sz"), E.R(child, "PostMixChild", b if out else "", "sz"),
           # тиша в мікрофоні — не привід мовчати саундпаду
           E.R(child, "AllowSilentBufferModification", "false" if out else "true", "sz"), E.R(child, "Version", "2", "sz")]
    if fresh:
        ops.append(E.R(fx, "{b725f130-47ef-101a-a5f1-02608c9eebac},10", "OptimaX", "sz"))
    ops += [E.RD(fx, FX + str(i)) for i in ((5, 6, 7) if pre == 1 else (1, 2)) if E.reg_get(fx, FX + str(i))]
    for n, g in ((pre, APO_GUIDS[0]), (post, APO_GUIDS[1]))[:2 if out else 1]:
        ops.append(E.R(fx, FX + str(n), g.upper(), "sz"))
        if pre == 5 and not E.reg_get(fx, FX_MODES + str(n)):
            ops.append(E.R(fx, FX_MODES + str(n), [MODE_DEFAULT], "multi"))
    if E.reg_get(fx, FX_OFF):
        ops.append(E.RD(fx, FX_OFF))
    return ops


def device_tweaks() -> list:
    """Усі під'єднані навушники, колонки й мікрофони, на яких двигуна ще немає."""
    out = []
    for kind in ("out", "mic") if not demo() else ():
        for d in devices(kind):
            if not d["on"]:
                t = E.Tweak(TWEAK_DEV + kind + ":" + d["id"].strip("{}"), "game", device_ops(kind, d["id"]))
                t._title = tr("snd.tweak_dev", name=d["name"])
                out.append(t)
    return out


# ───────────────────────── увімкнути / застосувати ─────────────────────────
@E._serial
def enable(log) -> dict:
    """Увімкнути; коли вже ввімкнено — додати нові пристрої."""
    if not status()["engine"]:
        return {"ok": False, "error": tr("snd.no_engine")}
    with _LOCK:
        prepare(log)
        if not demo() and not foreign_dir():
            _put_engine()
        apply(state(), log)
    items = ([] if status()["active"] else [tweak()]) + device_tweaks()
    r = E.apply_tweaks(items, log, header=False) if items else {}
    st = r.get("status", {})
    if st.get(TWEAK, "ok") not in ("ok", "already"):
        disable(log)
        return {"ok": False, "error": tr("snd.fail")}
    on = [d for k in ("out", "mic") for d in devices(k) if d["on"]]
    if not on:
        disable(log)
        return {"ok": False, "error": tr("snd.no_devs")}
    if not restart_audio(log):  # без звуку не лишаємо
        disable(log)
        return {"ok": False, "error": tr("snd.fail")}
    return {"ok": True}


@E._serial
def disable(log) -> dict:
    ids = [i for i in list(E.JOURNAL.data["applied"]) if i.startswith(TWEAK_DEV)]
    ids += [TWEAK] if E.JOURNAL.has(TWEAK) else []
    if not ids:
        return {"ok": True}
    ok = True
    for i in ids:
        if i.startswith(TWEAK_DEV) and not demo():
            kind, guid = i[len(TWEAK_DEV):].split(":", 1)
            base = MMDEV + ("\\Render" if kind == "out" else "\\Capture")
            if "{%s}" % guid not in [g.lower() for g in E.reg_subkeys(base)]:
                E.JOURNAL.pop(i)  # Windows уже забула цей пристрій: повертати нічого
                continue
        ok = E.undo_one(i, log) is True and ok
    ok = restart_audio(log) and ok
    if ok and not demo():
        shutil.rmtree(path("engine"), ignore_errors=True)
    return {"ok": ok}


def targets(s: dict) -> tuple:
    outs = [s["out_dev"]] if s["out_dev"] else [d["id"] for d in devices("out")]
    mics = [s["mic_dev"]] if s["mic_dev"] else [d["id"] for d in devices("mic")]
    return outs, mics


def apply(s: dict, log=lambda *_: None, raw: bool = False) -> None:
    """Стан -> файли двигуна. Параметри мікрофона діють миттєво, еквалайзер — щойно двигун перечитає файл (~0,1 с)."""
    with _LOCK:
        if not os.path.isdir(path("live")):
            return
        SC.write_params(path("live", "mic.bin"), SC.mic_values(s, raw))
        SC.write_params(path("live", "out.bin"), SC.out_values(s))
        dll = dll_path()
        _put("config.txt", SC.config_text(s, *targets(s), dll if dll and os.path.isfile(dll) else ""))


def meter():
    if demo():
        import random
        t = int(time.time() * 20)
        a = abs(((t * 7) % 40) / 40 - 0.5) * 0.5 + random.random() * 0.05
        return t, a, min(0.85, a * 1.8), 1.8, 1.0
    return SC.read_meter(path("live", "meter.bin"))


# ───────────────────────── плагіни ─────────────────────────
PLUG_RE = re.compile(r'^(#off )?VSTPlugin: Library "([^"]+)"(.*)$')
NAME_RE = re.compile(r"^[\w .\-()]{1,80}\.dll$", re.I)


def _plug_file(kind: str) -> str:
    return "plugins_out.txt" if kind == "out" else "plugins_mic.txt"


def plugins(kind: str) -> list:
    """[{name, on, tail}] — лише бібліотеки з нашої папки plugins; tail — налаштування плагіна."""
    out = []
    try:
        with open(path("config", _plug_file(kind)), encoding="utf-8-sig", errors="replace") as f:
            text = f.read(4 << 20)
    except OSError:
        return []
    for line in text.splitlines():
        m = PLUG_RE.match(line.strip())
        if m:
            name = m.group(2).replace("/", "\\").rsplit("\\", 1)[-1]
            if NAME_RE.match(name) and os.path.isfile(path("plugins", name)):
                out.append(dict(name=name, on=not m.group(1), tail=m.group(3)))
    return out[:16]


def set_plugins(kind: str, items: list) -> None:
    lines = ["# OptimaX"] + [("" if p["on"] else "#off ") + f'VSTPlugin: Library "{path("plugins", p["name"])}"' +
                             p.get("tail", "") for p in items]
    _put(_plug_file(kind), "\r\n".join(lines) + "\r\n")


def is_vst2(file: str) -> str:
    """"" — бібліотека VST 2 для x64; інакше причина відмови (ключ повідомлення)."""
    try:
        with open(file, "rb") as f:
            data = f.read(64 << 20)
        pe = int.from_bytes(data[0x3C:0x40], "little")
        if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0":
            return "snd.pl_bad"
        if int.from_bytes(data[pe + 4:pe + 6], "little") != 0x8664:
            return "snd.pl_x64"
    except OSError:
        return "snd.pl_bad"
    return "" if b"VSTPluginMain" in data else "snd.pl_vst2"


def add_plugin(kind: str, file: str, log) -> dict:
    """Копія бібліотеки в захищену папку: оригінал у «Завантаженнях» могла б підмінити будь-яка програма, а
    завантажує його служба звуку."""
    name = os.path.basename(file)
    why = is_vst2(file) if NAME_RE.match(name) else "snd.pl_bad"
    if why:
        return {"ok": False, "error": tr(why)}
    prepare(log)
    items = plugins(kind)
    if any(p["name"].lower() == name.lower() for p in items):
        return {"ok": False, "error": tr("snd.pl_dup")}
    dst = path("plugins", name)
    if not os.path.isfile(dst):
        shutil.copyfile(file, dst)
    set_plugins(kind, items + [dict(name=name, on=True, tail="")])
    log(f"  · VST: {name}")
    return {"ok": True}


def drop_plugin(kind: str, name: str) -> None:
    set_plugins(kind, [p for p in plugins(kind) if p["name"] != name])
    if not any(p["name"] == name for k in ("out", "mic") for p in plugins(k)):
        try:
            os.remove(path("plugins", name))
        except OSError:
            pass  # служба звуку ще тримає файл


def edit_plugin(kind: str, name: str, log) -> dict:
    """Вікно самого плагіна — в окремому процесі: його збій не зачепить ні OptimaX, ні звук. Після закриття вікна нові
    налаштування — у наш файл."""
    if demo():
        log(f"  [dry-run] VST: {name}")
        return {"ok": True}
    cur = next((p for p in plugins(kind) if p["name"] == name), None)
    if not cur:
        return {"ok": False}
    f = path("edit.txt")
    with open(f, "w", encoding="utf-8", newline="") as h:
        h.write(cur["tail"])
    r = tool_run(["vst", path("plugins", name), f, name], 24 * 3600)
    if not r.get("ok"):
        return {"ok": False, "error": tr("snd.pl_noui" if r.get("err") == "noeditor" else "snd.pl_fail")}
    with open(f, encoding="utf-8", errors="replace") as h:
        tail = h.read(5 << 20)
    if len(tail) > 4 << 20 or any(c in tail for c in "\r\n\0"):
        return {"ok": False, "error": tr("snd.pl_fail")}
    items = plugins(kind)  # поки вікно було відкрите, список міг змінитися
    for p in items:
        if p["name"] == name:
            p["tail"] = tail
    set_plugins(kind, items)
    return {"ok": True}
