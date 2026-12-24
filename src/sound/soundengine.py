"""
OptimaX 7.9 — «Звук»: двигун. Обробка звуку «для всіх програм одразу» у Windows можлива лише всередині самої звукової
системи (audiodg.exe). Туди ставить свій модуль Equalizer APO (Jonas Thedering, GPL-2.0-or-later,
https://sourceforge.net/projects/equalizerapo/) — OptimaX запускає його власний інсталятор і дає йому свою конфігурацію.

Що змінюється в системі:
• інсталятор Equalizer APO: модуль на вибраних пристроях і DisableProtectedAudioDG=1 (без цього Windows не
  завантажує модулі без підпису Microsoft; деякі захищені DRM плеєри можуть не грати). Усе повертає його видалення;
• OptimaX: лише значення ConfigPath в HKLM\\SOFTWARE\\EqualizerAPO — через журнал відкату. Ваша власна конфігурація
  Equalizer APO лишається на місці, вимкнули «Звук» — діє знову вона.

Межа довіри: інсталятор — лише з вписаною сумою; конфігурація, модуль і плагіни — у ProgramData\\OptimaX\\sound, куди
пишуть тільки адміністратори (власна папка config в Equalizer APO відкрита на запис усім користувачам, а рядок VSTPlugin
у ній завантажує будь-яку бібліотеку в службу звуку — тому нею не користуємось).
"""
from __future__ import annotations

import ctypes
import glob
import hashlib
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
SETUP = f"EqualizerAPO-x64-{VERSION}.exe"
URL = f"https://downloads.sourceforge.net/project/equalizerapo/{VERSION}/{SETUP}"
PAGE = "https://sourceforge.net/projects/equalizerapo/files/"
SETUP_SHA256 = "7403be7427bbe1936a40dded082829b6e217fc4f5990fee5cba501f0ae055afa"
MAX_SETUP = 40 << 20
REG = r"HKLM\SOFTWARE\EqualizerAPO"
MMDEV = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio"
APO_GUIDS = ("{eacd2258-fcac-4ff4-b36d-419e924a6d79}", "{ec1cc9ce-faed-4822-828a-82a81a6f018f}")
FX_VALUES = tuple("{d04e05a6-594b-4fb6-a80d-01af5eed7d1d}," + str(i) for i in (1, 2, 5, 6, 7))
TWEAK = "sound:engine"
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
_DEMO_ON = {"installed": True}


def install_dir() -> str:
    """Папка Equalizer APO, з якої можна запускати файли (Program Files), або ""."""
    if demo():
        return "/demo" if _DEMO_ON["installed"] else ""
    v = E.reg_get(REG, "InstallPath")
    d = str(v[1]) if v else ""
    if not d or not os.path.isfile(os.path.join(d, "EqualizerAPO.dll")):
        return ""
    import secfs as SF
    return d if SF.trusted_location(os.path.join(d, "EqualizerAPO.dll")) else ""


def status() -> dict:
    """{engine — двигун встановлено, active — діє наша конфігурація, tool — є звуковий модуль}"""
    active = E.JOURNAL.has(TWEAK)
    if active and not demo():
        v = E.reg_get(REG, "ConfigPath")
        active = bool(v) and os.path.normcase(str(v[1])) == os.path.normcase(path("config"))
    return dict(engine=bool(install_dir()), active=active, tool=bool(tool() and _shipped(DLL)))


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


def tweak() -> E.Tweak:
    t = E.Tweak(TWEAK, "game", [E.R(REG, "ConfigPath", path("config"), "sz")])
    t._title = tr("snd.tweak")
    return t


def check_setup(data: bytes) -> bool:
    return bool(SETUP_SHA256) and hashlib.sha256(data).hexdigest() == SETUP_SHA256


def download(log, progress=None) -> str:
    """Інсталятор Equalizer APO з офіційного SourceForge. Звідки б не прийшов — довіряємо лише вписаній сумі."""
    import secfs as SF
    import updater as U
    dst = path(SETUP)
    try:
        with U._open(URL, 60) as r:
            total, buf = int(r.headers.get("Content-Length") or 0), bytearray()
            while chunk := r.read(1 << 17):
                if E.CANCEL.is_set():
                    raise RuntimeError(tr("e.stopped").strip())
                buf += chunk
                if len(buf) > MAX_SETUP:
                    raise RuntimeError(tr("snd.bad_setup"))
                if progress and total:
                    progress(len(buf), total, tr("upd.downloading", mb=f"{len(buf) / 2**20:.0f}"))
    except OSError as e:
        log(f"  · {type(e).__name__}: {str(e)[:120]}")
        raise RuntimeError(tr("snd.dl_fail")) from None
    if not check_setup(bytes(buf)):
        raise RuntimeError(tr("snd.bad_setup"))
    with SF.remove_then_create(dst, "wb") as f:
        f.write(buf)
    return dst


def install(log, progress=None, file: str = "") -> dict:
    """Поставити двигун. file — інсталятор, який людина завантажила сама. Пристрої вибирає людина у вікні Equalizer
    APO: його код уміє повернути кожному пристрою те, що було."""
    if demo():
        _DEMO_ON["installed"] = True
        log(f"  [dry-run] {SETUP}")
        return enable(log)
    import secfs as SF
    _dirs(log)
    if file:
        with open(file, "rb") as f:
            data = f.read(MAX_SETUP + 1)
        if not check_setup(data):
            raise RuntimeError(tr("snd.bad_setup"))
        exe = path(SETUP)
        with SF.remove_then_create(exe, "wb") as f:
            f.write(data)
    else:
        exe = download(log, progress)
    try:
        log(tr("snd.setup_run"))
        # без E.run: вікно вибору пристроїв чекає на людину скільки треба
        subprocess.run([exe], cwd=root())
    finally:
        try:
            os.remove(exe)
        except OSError:
            pass
    if not install_dir():
        return {"ok": False, "error": tr("snd.not_installed")}
    return enable(log)


def pick_devices(log) -> dict:
    """Вікно Equalizer APO з вибором пристроїв (навушники, мікрофон)."""
    d = install_dir()
    if not d or demo():
        log("  [dry-run] DeviceSelector.exe")
        return {"ok": True}
    exe = os.path.join(d, "DeviceSelector.exe")
    if not os.path.isfile(exe):
        return {"ok": False}
    subprocess.run([exe], cwd=d)
    return {"ok": True}


def remove(log) -> dict:
    """Видалити двигун його ж програмою видалення — вона повертає пристроям їхні початкові модулі."""
    r = disable(log)
    d = install_dir()
    if demo():
        _DEMO_ON["installed"] = False
        return r
    exe = os.path.join(d, "Uninstall.exe") if d else ""
    if exe and os.path.isfile(exe):
        subprocess.run([exe], cwd=d)
        for _ in range(240):  # програма видалення NSIS продовжує роботу копією з тимчасової папки
            if not os.path.isfile(exe):
                break
            time.sleep(1)
    return {"ok": not install_dir()}


# ───────────────────────── увімкнути / застосувати ─────────────────────────
@E._serial
def enable(log) -> dict:
    with _LOCK:
        if not status()["engine"]:
            return {"ok": False, "error": tr("snd.not_installed")}
        prepare(log)
        apply(state(), log)
    r = E.apply_tweaks([tweak()], log, header=False)
    if r.get("fail"):
        return dict(r, ok=False)
    return {"ok": restart_audio(log)}


@E._serial
def disable(log) -> dict:
    if not E.JOURNAL.has(TWEAK):
        return {"ok": True}
    ok = E.undo_one(TWEAK, log) is True
    return {"ok": restart_audio(log) and ok}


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
    """[{name, on, tail}] — лише бібліотеки з нашої папки plugins; tail — налаштування, які записав редактор."""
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


def edit_plugins(kind: str, log) -> dict:
    """Вікна самих плагінів — у редакторі Equalizer APO: він зберігає їхні налаштування в наш файл."""
    d = install_dir()
    exe = os.path.join(d, "Editor.exe") if d else ""
    if demo() or not os.path.isfile(exe):
        log("  [dry-run] Editor.exe")
        return {"ok": demo()}
    subprocess.Popen([exe, path("config", _plug_file(kind))], cwd=d)
    return {"ok": True}
