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
import functools
import glob
import json
import lzma
import os
import re
import shutil
import struct
import subprocess
import sys
import threading
import time

import engine as E
import features as F
import optimax_path
import soundcfg as SC
import sounddev as SD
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
# мікрофон: звичайний, «сирий» (Discord з Bypass System Audio Input Processing), зв'язок, мовлення. Модуль, у якого
# названо лише перший, решта потоків обходить (перевірено на Windows Server 2022 і 2025: −180 дБ замість −14)
MIC_MODES = [MODE_DEFAULT, "{9E90EA20-B493-4FD1-A1A8-7E1361A956CF}", "{98951333-B9CD-48B1-A0A3-FF40682D73F7}",
             "{FC1CFC9B-B9D6-4CFA-B5E0-4BB2166878B2}"]
FX_OFF = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},5"  # «Вимкнути всі покращення» у властивостях пристрою
FX_VALUES = tuple(FX + str(i) for i in (1, 2, 5, 6, 7))
TWEAK, TWEAK_DEV = "sound:engine", "sound:dev:"
EXE, DLL = "optimax-sound.exe", "optimax_sound.dll"
_LOCK = threading.RLock()
RESTARTING = threading.Event()  # 7.9 (аудит): Audiosrv зупинила сама OptimaX — це не збій служби, решта програми чекає
GAME = ""  # пресет запущеної гри («Пресет під гру»); збережений вибір людини не змінюється
PLAYING = [False]  # 7.10: запущено будь-яку гру з «Бібліотеки», навіть без свого пресета


def demo() -> bool:
    """Перегляд: не Windows або --dry-run. Систему не читаємо й не чіпаємо — показуємо приклад."""
    return not E.IS_WIN or E.DRY_RUN


# ───────────────────────── стан ─────────────────────────
def state() -> dict:
    return SC.clean(F.CFG["sound"])


def effective(s: dict) -> dict:
    """Те, що має звучати зараз: стан людини або, на час гри, пресет гри. Crossfeed у грі вимкнено (розмиває напрям
    кроків), ефекти для музики теж (бас глушив би кроки), а захист від вибухів, навпаки, діє лише в грі: музиці він
    зіпсував би динаміку."""
    if GAME and s["on"] and s["auto"]:
        s = SC.choose_preset(s, GAME)
    if not PLAYING[0]:
        return dict(s, guard=False)
    return dict(s, hp=dict(s["hp"], feed=0), music=dict.fromkeys(SC.MUSIC_FX, 0.0))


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


_REC = [None]  # процес, що саме пише голос


def tool_run(args: list, timeout: int = 60) -> dict:
    """Одна команда optimax-sound -> її JSON; збій — {"ok": False}."""
    exe = tool()
    if not exe:
        return {"ok": False, "err": "tool"}
    flags = subprocess.CREATE_NO_WINDOW if E.IS_WIN else 0
    try:
        with subprocess.Popen([exe, *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, creationflags=flags) as p:
            E.bind_child(p)  # закрили OptimaX посеред запису — запис не лишається писати сам
            if args[0] == "record":
                _REC[0] = p
            try:
                out = p.communicate(timeout=timeout)[0]
            except subprocess.TimeoutExpired:
                p.kill()
                raise
            finally:
                if _REC[0] is p:
                    _REC[0] = None
        r = json.loads(out.decode("utf-8", "replace").strip().splitlines()[-1])
        return r if isinstance(r, dict) else {"ok": False}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return {"ok": False, "err": "tool"}


def _dirs(log) -> None:
    import mining as MG
    for d in ("", "bin", "live", "config", "plugins"):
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
    for i in range(12):  # двигун саме читає файл і не дає його замінити — мить почекати
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if i == 11:
                raise
            time.sleep(0.02)


def prepare(log) -> str:
    """Папки, модуль і порожні файли даних. -> шлях модуля."""
    revive(log)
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
    drop_records()
    if not demo():  # рівні для індикатора пише служба звуку (LOCAL SERVICE)
        import secfs as SF
        SF._icacls(path("live", "meter.bin"), "/grant", "*S-1-5-19:(M)")
    for n in ("plugins_out.txt", "plugins_mic.txt"):
        if not os.path.isfile(path("config", n)):
            _put(n, "# OptimaX\r\n")
    return dst


@E._serial
def forget_probe() -> None:
    """Після запуску: лишок перевірки пристрою, яку обірвав збій. Не в prepare(): те йде й посеред перевірки."""
    if not demo():
        E.reg_del_value(REG, "DeviceTestPipeName")


def stop_record() -> None:
    p = _REC[0]
    if p is not None:
        try:
            p.kill()
            p.wait(2)
        except (OSError, subprocess.SubprocessError):
            pass
    drop_records()


def drop_records() -> None:
    """Записи голосу («Перевірити голос», «Мій голос») на диску не лишаються."""
    for n in ("voice.oxs", "test.oxs"):
        try:
            os.remove(path(n))
        except OSError:
            pass


def drop_clips() -> None:
    """Тестові збірки 7.9 мали саундпад: його підготовлені копії звуків більше не потрібні."""
    shutil.rmtree(path("clips"), ignore_errors=True)
    try:
        os.remove(path("live", "board.bin"))
    except OSError:
        pass  # немає або старий модуль ще тримає


class Player:
    """Один запис на типовому пристрої («Перевірити голос»). on_end викликається з потоку очікування."""

    def __init__(self, on_end=lambda: None):
        self.on_end, self.p = on_end, None

    def play(self, file: str) -> bool:
        self.stop()
        exe = tool()
        if not exe or not os.path.isfile(file):
            return False
        try:
            p = self.p = subprocess.Popen([exe, "play", file], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL,
                                          creationflags=subprocess.CREATE_NO_WINDOW if E.IS_WIN else 0)
        except OSError:
            return False
        E.bind_child(p)
        threading.Thread(target=lambda: (p.wait(), self.on_end()), name="sound play", daemon=True).start()
        return True

    def stop(self) -> None:
        p, self.p = self.p, None
        if p is not None and p.poll() is None:
            try:
                p.kill()
                p.wait(2)
            except (OSError, subprocess.SubprocessError):
                pass


# ───────────────────────── пристрої ─────────────────────────
DEMO = {"out": [dict(id="{11111111-1111-1111-1111-111111111111}", name="Навушники (USB Audio)", on=True, default=True,
                     link="radio"),
                dict(id="{22222222-2222-2222-2222-222222222222}", name="Колонки (Realtek)", on=False, default=False,
                     link="wire")],
        "mic": [dict(id="{33333333-3333-3333-3333-333333333333}", name="Мікрофон (USB Audio)", on=True, default=True,
                     link="radio")]}


def _side(kind: str) -> str:
    return MMDEV + ("\\Render" if kind == "out" else "\\Capture")


def _ours(kind: str, guid: str) -> bool:
    """Наш модуль на пристрої стоїть і Windows його не обходить («Вимкнути всі покращення»)."""
    fx = f"{_side(kind)}\\{guid}\\FxProperties"
    off = E.reg_get(fx, FX_OFF)
    return not (off and off[1]) and _slots(fx)


def _slots(fx: str) -> bool:
    return any(str((E.reg_get(fx, v) or (0, ""))[1]).lower() in APO_GUIDS for v in FX_VALUES)


def devices(kind: str, away: bool = False) -> list:
    """Увімкнені й під'єднані пристрої: [{id, name, on — чи стоїть на ньому двигун, default}]. away — і від'єднані."""
    if demo():
        return [dict(d) for d in DEMO[kind]]
    base = _side(kind)
    dflt = default_device(kind)
    out = []
    for g in E.reg_subkeys(base):
        st = E.reg_get(f"{base}\\{g}", "DeviceState")
        if not SC.GUID_RE.match(g) or not st or (st[1] != 1 and not away):
            continue
        pr = f"{base}\\{g}\\Properties"
        conn = E.reg_get(pr, "{a45c254e-df1c-4efd-8020-67d146a850e0},2")
        dev = E.reg_get(pr, "{b3f8fa53-0004-438e-9003-51a46e139bfc},6")
        name = " ".join(x for x in (str(conn[1]) if conn else "", f"({dev[1]})" if dev else "") if x) or g
        out.append(dict(id=g.lower(), name=name[:80], on=_ours(kind, g), link=SD.link(pr, name), default=g.lower() == dflt))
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
            p = ctypes.c_void_p()
            if _call(c.device(kind), 5, [ctypes.c_void_p], ctypes.byref(p)) < 0 or not p.value:
                return ""
            try:
                return ctypes.wstring_at(p.value).rsplit(".", 1)[-1].lower()
            finally:  # 7.9 (аудит): питаємо щотакту, тож рядок COM звільняємо
                ctypes.windll.ole32.CoTaskMemFree(p)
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


CLSID = r"HKLM\SOFTWARE\Classes\CLSID\%s\InprocServer32"


def _class_dll() -> str:
    v = E.reg_get(CLSID % APO_GUIDS[0], "")
    return str(v[1]) if v else ""


def taken_over() -> bool:
    """Поки «Звук» було ввімкнено, людина поставила власний Equalizer APO: реєстрація й пристрої тепер його."""
    undo = (E.JOURNAL.get(TWEAK) or {}).get("undo") or ()
    if not any(r.get("n") == "InstallPath" for r in undo):
        return False  # свого двигуна ми й не ставили: пристрої з самого початку працювали на Equalizer APO людини
    dll = _class_dll()
    return (bool(dll) and not _registered()) or os.path.isfile(os.path.join(own_dir(), "Uninstall.exe"))


def _put_engine() -> None:
    """Двигун — у захищену папку: файли в папці програми служба звуку тримала б відкритими під час оновлення."""
    os.makedirs(own_dir(), exist_ok=True)
    for src in shipped_engine():
        dst = os.path.join(own_dir(), os.path.basename(src))
        if not os.path.isfile(dst) or E.file_sha256(dst) != E.file_sha256(src):
            shutil.copyfile(src, dst)


def is_on() -> bool:
    """Чи діє наша конфігурація. Дешево — для такту вікна: status() ще й перевіряє права десятка файлів."""
    if not E.JOURNAL.has(TWEAK):
        return False
    v = None if demo() else E.reg_get(REG, "ConfigPath")
    return demo() or bool(v) and os.path.normcase(str(v[1])) == os.path.normcase(path("config"))


def _skipped() -> set:
    v = F.CFG["sound_skip"]
    return {x for x in v if isinstance(x, str) and SC.GUID_RE.match(x)} if isinstance(v, list) else set()


def _skip(guids) -> None:
    F.CFG["sound_skip"] = sorted(_skipped() | {g.lower() for g in guids})[-50:]


def settle() -> None:
    """У фоні: дочекатися, поки служба звуку після перезапуску відповідає, — інакше чекало б вікно."""
    for k in ("out", "mic"):
        volume(k)


def status() -> dict:
    """{engine — двигун є (у програмі чи встановлений людиною), active — діє наша конфігурація, tool — є модуль}"""
    active = is_on()
    return dict(engine=demo() or active or bool(shipped_engine() or foreign_dir()), active=active,
                tool=bool(tool() and _shipped(DLL)))


def _quick_restart() -> bool:
    """Перезапуск служби звуку напряму: net stop / start перевіряє стан раз на кілька секунд, і весь цей час тиша.
    False — не вийшло (залежні служби, відмова): тоді — net."""
    import wuhold as W
    a = W._adv()
    a.StartServiceW.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
    scm = a.OpenSCManagerW(None, None, 0x1)
    if not scm:
        return False
    h = a.OpenServiceW(scm, "Audiosrv", 0x4 | 0x10 | 0x20)  # стан, запуск, зупинка
    try:
        if not h:
            return False
        st, need = W._SS(), ctypes.c_ulong(0)

        def wait(state: int, sec: float) -> bool:
            end = time.monotonic() + sec
            while time.monotonic() < end:
                if not a.QueryServiceStatusEx(h, 0, ctypes.byref(st), ctypes.sizeof(st), ctypes.byref(need)):
                    return False
                if st.state == state:
                    return True
                time.sleep(0.02)
            return False
        a.ControlService(h, 1, ctypes.byref(W._SS()))
        return wait(1, 8) and bool(a.StartServiceW(h, 0, None)) and wait(4, 8)
    finally:
        if h:
            a.CloseServiceHandle(h)
        a.CloseServiceHandle(scm)


def restart_audio(log) -> bool:
    """Двигун читає шлях конфігурації лише під час запуску служби. Звук на мить пропадає."""
    if demo():
        log("  [dry-run] net stop/start Audiosrv")
        return True
    _OWED.clear()
    RESTARTING.set()
    try:
        if _quick_restart():
            log("  · Audiosrv ↻")
            return True
        E.run(["net", "stop", "Audiosrv", "/y"], 40, log)
        return _start_audio(log)
    finally:
        RESTARTING.clear()


def _start_audio(log) -> bool:
    for _ in range(4):  # без звуку не лишаємо: запуск повторюємо, поки служба не запрацює
        if E.run(["net", "start", "Audiosrv"], 40, log)[0] == 0 or F.service_running("Audiosrv"):
            return True
        time.sleep(1.5)
    log(tr("snd.audio_fail"))
    return False


def _audio_stopped() -> bool:
    """Саме зупинена, а не «ще запускається»; вимкнену людиною (disabled) не чіпаємо."""
    rc, out = E.run("sc query Audiosrv", 8, ro=True)
    return rc == 0 and "STOPPED" in out.upper() and E.svc_get_start("Audiosrv") != "disabled"


def revive(log) -> None:
    """7.9 (аудит): OptimaX зняли посеред перезапуску служби звуку — вона лишалася зупиненою, і звуку не було зовсім.
    Викликає prepare(), тобто й запуск програми, у фоні."""
    if demo() or not E.JOURNAL.has(TWEAK) or RESTARTING.is_set() or not _audio_stopped():
        return
    with E.CHANGE_LOCK:  # поки чекали, службу міг перезапустити хтось інший
        if not _audio_stopped():
            return
        RESTARTING.set()
        try:
            if _start_audio(log):  # невдачу пише в журнал сама
                log(tr("snd.audio_back"))
        finally:
            RESTARTING.clear()


def _registered() -> bool:
    return os.path.normcase(_class_dll()) == os.path.normcase(os.path.join(own_dir(), "EqualizerAPO.dll"))


def tweak() -> E.Tweak:
    ops = [E.R(REG, "ConfigPath", path("config"), "sz")]
    if not foreign_dir():
        dll = os.path.join(own_dir(), "EqualizerAPO.dll")
        ops = [E.R(REG, "InstallPath", own_dir(), "sz"), *ops, E.R(REG, "EnableTrace", "false", "sz"),
               E.R(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Audio", "DisableProtectedAudioDG", 1),
               E.C(f'regsvr32 /s "{dll}"', f'regsvr32 /u /s "{dll}"', 60, ("fn", _registered))]
        if _class_dll() and not _registered():  # чужий двигун не з Program Files: беремо свій, а відкат поверне шлях
            ops[-1:] = [E.R(CLSID % g, "", dll, "sz") for g in APO_GUIDS]
    t = E.Tweak(TWEAK, "game", ops)
    t._title = tr("snd.tweak")
    return t


# у цьому порядку пробуємо, поки Windows не запустить модуль
MODES = {"out": ("efx", "mfx", "sfx", "lfx"), "mic": ("mid", "end", "efx", "lfx")}


def _first_mode(kind: str, guid: str) -> str:
    key = f"{_side(kind)}\\{guid}"
    has = {i for i in (1, 2, 5, 6, 7, 13, 14, 15) if E.reg_get(key + "\\FxProperties", FX + str(i))}
    if has and has <= {1, 2}:
        return "lfx"  # «сирих» потоків такий пристрій не відкриває взагалі — обійти модуль нікому
    # Bluetooth у Windows 11 може бути спільним пристроєм: EFX там не діє
    comb = E.reg_get(key + "\\Properties", "{b3f8fa53-0004-438e-9003-51a46e139bfc},41")
    # 7.9: Discord відкриває мікрофон «сирим», а SFX у такому потоці Windows не запускає — обробки голосу там не було.
    # MFX запускає, якщо «сирий» режим названо. Мікрофон Bluetooth перевірити не можна — лишаємо SFX
    if kind == "mic" and not comb and not SD.link(key + "\\Properties", "").startswith("bt"):
        return "mid"
    return "mfx" if comb and kind == "out" else "efx"


def _modes(n: int, mic: bool, old) -> list:
    """Режими, у яких Windows запускає модуль на місці n. Назване виробником лишаємо; для EFX можливий лише звичайний."""
    old = [str(x) for x in old[1]] if old and isinstance(old[1], (list, tuple)) else []
    low = [x.lower() for x in old]
    want = MIC_MODES if mic and n != 7 else [] if old else [MODE_DEFAULT]
    return old + [x for x in want if x.lower() not in low]


def device_ops(kind: str, guid: str, mode: str = "") -> list:
    """Зміни одного пристрою — ті самі, що робить власний вибір пристроїв Equalizer APO (DeviceAPOInfo::install): модуль
    виробника не зникає, а стає вкладеним (PreMixChild / PostMixChild). mode: куди ставити модуль — «efx» (SFX + EFX),
    «mfx» (SFX + MFX), «lfx» (LFX + GFX, старі драйвери), «sfx» (лише SFX), «mid» /
    «end» (лише MFX / EFX — мікрофон); порожньо — вибрати за драйвером."""
    key = f"{_side(kind)}\\{guid}"
    fx, child, out = key + "\\FxProperties", REG + "\\Child APOs\\" + guid, kind == "out"
    cur = {}
    for i in (1, 2, 5, 6, 7, 13, 14, 15):
        v = E.reg_get(fx, FX + str(i))
        if v and i < 13 and str(v[1]).lower() in APO_GUIDS:  # наш уже стоїть: модуль виробника — у вкладених
            v = E.reg_get(child, FX + str(i))
            v = v if v and not str(v[1]).startswith("!") else None
        if v:
            cur[i] = str(v[1])
    fresh = "fxproperties" not in [k.lower() for k in E.reg_subkeys(key)]
    mode = mode or _first_mode(kind, guid)
    pre, post, alt = {"lfx": (1, 2, (5, 6)), "mfx": (5, 6, (1, 2)), "efx": (5, 7, (1, 2)), "sfx": (5, 0, (1, 2)),
                      "mid": (6, 0, (1, 2)), "end": (7, 0, (1, 2))}[mode]
    if pre in (6, 7) and set(cur) - {1, 2}:  # решта модулів виробника лишається на своїх місцях
        a, b = cur.get(pre, ""), ""
    elif pre not in cur and post not in cur:
        a, b = cur.get(alt[0], ""), cur.get(alt[1], "")
    else:
        a, b = cur.get(pre, ""), cur.get(post, "")
    ops = [E.R(child, "PreMixChild", a, "sz"), E.R(child, "PostMixChild", b if out and post else "", "sz"),
           E.R(child, "AllowSilentBufferModification", "false" if out else "true", "sz"),
           E.R(child, "Version", "2", "sz"),
           # що було на пристрої — і для програми видалення самого Equalizer APO, якщо людина поставить його згодом
           *[E.R(child, FX + str(i), cur.get(i, "!KEY" if fresh else "!VALUE"), "sz") for i in (1, 2, 5, 6, 7)]]
    if fresh:
        ops.append(E.R(fx, "{b725f130-47ef-101a-a5f1-02608c9eebac},10", "OptimaX", "sz"))
    ops += [E.RD(fx, FX + str(i)) for i in ((5, 6, 7) if pre == 1 else (1, 2)) if E.reg_get(fx, FX + str(i))]
    for n, g in ((pre, APO_GUIDS[0]), (post, APO_GUIDS[1]))[:2 if out and post else 1]:
        ops.append(E.R(fx, FX + str(n), g.upper(), "sz"))
        was = E.reg_get(fx, FX_MODES + str(n))
        new = _modes(n, not out, was)
        if pre != 1 and (not was or new != list(was[1])):
            ops.append(E.R(fx, FX_MODES + str(n), new, "multi"))
    put = {o[2] for o in ops if o[1] == fx}
    for i in (1, 2, 5, 6, 7):  # 7.9 (рев'ю): модуль лишився на іншому місці — обробка йшла б двічі, а модуля виробника не було б
        if FX + str(i) not in put and str((E.reg_get(fx, FX + str(i)) or (0, ""))[1]).lower() in APO_GUIDS:
            ops.append(E.R(fx, FX + str(i), cur[i], "sz") if i in cur else E.RD(fx, FX + str(i)))
    if E.reg_get(fx, FX_OFF):
        ops.append(E.RD(fx, FX_OFF))
    return ops


def _dev_id(kind: str, guid: str) -> str:
    return TWEAK_DEV + kind + ":" + guid.strip("{}")


def _dev_tweak(kind: str, d: dict, mode: str = "") -> E.Tweak:
    t = E.Tweak(_dev_id(kind, d["id"]), "game", device_ops(kind, d["id"], mode))
    t._title = tr("snd.tweak_dev", name=d["name"])
    return t


def missing() -> list:
    """Під'єднані навушники, колонки й мікрофони, на яких обробки ще немає: [(напрям, пристрій)]."""
    return [] if demo() else [(k, d) for k in ("out", "mic") for d in devices(k) if not d["on"]]


# ───────────────────────── перевірка: чи справді Windows запустила модуль ─────────────────────────
class _Pipe:
    """Канал, у який модуль на старті каже, на якому пристрої й де (до чи після змішування) його запущено. Драйвери
    різні: на частині пристроїв Windows мовчки не запускає EFX чи MFX — інакше цього не дізнатися."""

    def __enter__(self):
        import secrets
        self.name, self.got, self.stop = "OptimaXSound" + secrets.token_hex(6), set(), False
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateNamedPipeW.restype = k.CreateFileW.restype = ctypes.c_void_p
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        sd = ctypes.c_void_p()
        if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                "D:(A;;GA;;;BA)(A;;GA;;;SY)(A;;GRGW;;;LS)", 1, ctypes.byref(sd), None):
            raise ctypes.WinError(ctypes.get_last_error())

        class SA(ctypes.Structure):
            _fields_ = [("n", ctypes.c_uint32), ("sd", ctypes.c_void_p), ("inherit", ctypes.c_int)]
        sa = SA(ctypes.sizeof(SA), sd, 0)
        # лише читання й перший екземпляр цього імені; повідомлення — з цього ж ПК (PIPE_REJECT_REMOTE_CLIENTS)
        h = k.CreateNamedPipeW("\\\\.\\pipe\\" + self.name, 0x00080001, 8, 1, 0, 4096, 0, ctypes.byref(sa))
        k.LocalFree(sd)
        if h in (None, ctypes.c_void_p(-1).value):
            raise ctypes.WinError(ctypes.get_last_error())
        self.h = ctypes.c_void_p(h)
        self.t = threading.Thread(target=self._read, name="sound-probe", daemon=True)
        self.t.start()
        return self

    def _read(self) -> None:
        buf, n = ctypes.create_string_buffer(4096), ctypes.c_uint32()
        while not self.stop:
            self.k.ConnectNamedPipe(self.h, None)
            data = b""
            while len(data) < 4096 and self.k.ReadFile(self.h, buf, 4096, ctypes.byref(n), None) and n.value:
                data += buf.raw[:n.value]
            self.k.DisconnectNamedPipe(self.h)
            try:
                m = json.loads(data.decode("utf-8", "replace"))
                if m.get("phase") == "Initialize":
                    self.got.add((str(m.get("deviceGuid")).lower(), str(m.get("stage"))))
            except (ValueError, AttributeError):
                pass

    def __exit__(self, *_a):
        self.stop = True
        for _ in range(20):  # розбудити читання й дочекатися кінця потоку
            h = self.k.CreateFileW("\\\\.\\pipe\\" + self.name, 0x40000000, 0, None, 3, 0, None)
            if h not in (None, ctypes.c_void_p(-1).value):
                self.k.CloseHandle(ctypes.c_void_p(h))
            self.t.join(0.2)
            if not self.t.is_alive():
                self.k.CloseHandle(self.h)
                return


# служба ще прокидається після перезапуску: варто спробувати ще; решта відмов (зайнято, заборонено) за мить не минуть
_SOON = {0x88890004, 0x8889000F, 0x88890010, 0x800706BA, 0x80070490}
IN_USE = 0x8889000A
NO_RAW = 0x88890027  # AUDCLNT_E_RAW_MODE_UNSUPPORTED
_HR = {}  # {пристрій: чому не відкрився}
_UNSURE = set()  # не відкрилися, та місце модуля тут могло бути й ні до чого (служба ще прокидається, від'єднали)


def _open_stream(kind: str, guid: str, raw: bool = False):
    """Короткий беззвучний потік: саме під час його створення Windows завантажує модулі пристрою. raw — «сирий», як у
    Discord; None — такого режиму пристрій не має."""
    _HR.pop(guid, None)
    try:
        with _Com() as c:
            a, f = ctypes.c_void_p(), ctypes.c_void_p()
            # IAudioClient2 / IAudioClient
            iid = _GUID.of("726778cd-f60a-4eda-82de-e47610cd78aa" if raw else "1cb9ad4c-dbfa-4c32-b178-c2f568a703b2")
            if _call(c.device(kind, guid), 3, [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p],
                     ctypes.byref(iid), 23, None, ctypes.byref(a)) < 0 or not a:
                return False
            c.keep(a)
            if raw:  # AudioClientProperties: розмір, без розвантаження, «зв'язок», AUDCLNT_STREAMOPTIONS_RAW
                hr = _call(a, 16, [ctypes.c_void_p], (ctypes.c_uint32 * 4)(16, 0, 3, 1))
                if hr < 0:
                    _HR[guid] = hr & 0xFFFFFFFF
                    return None
            if _call(a, 8, [ctypes.c_void_p], ctypes.byref(f)) < 0 or not f:
                return False
            hr = _call(a, 3, [ctypes.c_int, ctypes.c_uint32, ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p,
                              ctypes.c_void_p], 0, 0, 2000000, 0, f, None)
            c.ole.CoTaskMemFree(f)
            if hr < 0:
                _HR[guid] = hr & 0xFFFFFFFF
                return None if raw and _HR[guid] == NO_RAW else False
            _call(a, 10, [])
            time.sleep(0.15)
            _call(a, 11, [])
            return True
    except OSError:
        return False


def _busy(kind: str, guid: str) -> bool:
    """Чи грає на пристрої щось саме зараз: модуль «після змішування» тоді вже завантажено старий, і новий Windows
    візьме, лише коли пристрій замовкне й заграє знову."""
    try:
        with _Com() as c:
            m, e, n = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_int()
            iid = _GUID.of("77aa99a0-1bd6-484f-8bc7-2c654c9a9b6f")  # IAudioSessionManager2
            if _call(c.device(kind, guid), 3, [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p],
                     ctypes.byref(iid), 23, None, ctypes.byref(m)) < 0 or not m:
                return False
            c.keep(m)
            if _call(m, 5, [ctypes.c_void_p], ctypes.byref(e)) < 0 or not e:
                return False
            c.keep(e)
            _call(e, 3, [ctypes.c_void_p], ctypes.byref(n))
            for i in range(n.value):
                s, st = ctypes.c_void_p(), ctypes.c_int()
                if _call(e, 4, [ctypes.c_int, ctypes.c_void_p], i, ctypes.byref(s)) >= 0 and s:
                    c.keep(s)
                    if _call(s, 3, [ctypes.c_void_p], ctypes.byref(st)) >= 0 and st.value == 1:
                        return True
    except OSError:
        pass
    return False


def _raw_safe(guid: str) -> bool:
    """Модуль мікрофона — там, де його не обходить і «сирий» потік (MFX чи EFX)."""
    fx = f"{_side('mic')}\\{guid}\\FxProperties"
    return any(str((E.reg_get(fx, FX + i) or (0, ""))[1]).lower() == APO_GUIDS[0] for i in "67")


def _to_raw() -> list:
    """Мікрофони, де модуль стоїть по-старому (SFX) і «сирий» Discord його обходить, а нове місце ще не пробували. Нове
    Windows бере лише після перезапуску служби звуку, тож — коли ніщо не грає й мікрофони вільні."""
    no = _skipped() | _TRIED
    r = [("mic", d) for d in devices("mic") if d["on"] and d["id"] not in no and not _raw_safe(d["id"]) and
         E.JOURNAL.has(_dev_id("mic", d["id"])) and (_mode("mic", d["id"]) or _first_mode("mic", d["id"])) in ("mid", "end")]
    return r if r and _idle() else []


def _idle() -> bool:
    """Ніщо не грає й мікрофони вільні: службу звуку можна перезапустити."""
    return not any(_busy(k, d["id"]) for k in ("out", "mic") for d in devices(k))


def _needs_post(kind: str, guid: str) -> bool:
    """Чи чекає двигун на модуль «після змішування»: фільтри тоді працюють у ньому."""
    fx = f"{_side(kind)}\\{guid}\\FxProperties"
    return any(str((E.reg_get(fx, FX + i) or (0, ""))[1]).lower() == APO_GUIDS[1] for i in "267")


STUCK_SEC = 20  # звичайно перевірка триває 1–2 с


def _each(fn, items: list, sec: float) -> bool:
    """fn для кожного, до 8 разом, не довше sec. False — хтось завис: його потік лишаємо (daemon), він нічого не тримає."""
    todo, lock, errs = list(items), threading.Lock(), []

    def work():
        while True:
            with lock:
                if not todo:
                    return
                x = todo.pop(0)
            try:
                fn(x)
            except Exception as e:  # noqa: BLE001 — віддаємо тому, хто чекає, а не губимо в потоці
                errs.append(e)
    ts = [threading.Thread(target=work, name="sound-check", daemon=True) for _ in items[:8]]
    for t in ts:
        t.start()
    end = time.monotonic() + sec
    for t in ts:
        t.join(max(0.0, end - time.monotonic()))
    if errs:
        raise errs[0]
    return not any(t.is_alive() for t in ts)


def _unstick(log) -> bool:
    """Процес звуку завмер із нашим модулем усередині: знімаємо його й перезапускаємо службу — виклики, що чекали на
    нього, повертаються з помилкою."""
    log(tr("snd.stuck"))
    E.run(["taskkill", "/F", "/IM", "audiodg.exe"], 10, log)
    return restart_audio(log)


def _probe(devs: list, log, restart: bool = True, last: bool = False) -> tuple:
    """Перезапуск звуку (restart) і перевірка пристроїв. -> (служба запустилась, [ті, де модуль не працює]).
    7.10: Windows інколи завмирала, відкриваючи пристрій із новим модулем (IAudioClient::Initialize не повертався), і
    увімкнення «Звуку» чекало вічно. Тепер — один перезапуск і друга спроба (last); знову — пристрої повертаємо, як
    були."""
    bad, done, late = [], [], threading.Event()  # late — чекати перестали: потік, що завис, далі нічого не пробує
    with _Pipe() as p:
        E.reg_set(REG, "DeviceTestPipeName", p.name, "sz")
        try:
            if restart and not restart_audio(log):
                return False, devs
            for _ in range(100):  # служба вже працює, а пристрої з'являються ще мить
                if devices("out") or devices("mic"):
                    break
                time.sleep(0.05)

            def check(x):
                judge(x)
                done.append(x)

            def judge(x):
                kind, d = x
                if d.get("link") == "bt_call" or kind == "mic" and d.get("link") == "bt":
                    return  # відкрити мікрофон чи телефонний вихід Bluetooth — перемкнути навушники в режим дзвінка
                opened, end = False, kind == "mic" and _raw_safe(d["id"])
                for i in range(6):
                    if late.is_set():
                        return
                    # місце — заради «сирих» потоків: таким і перевіряємо; пристрій його не вміє — звичайним
                    opened = _open_stream(kind, d["id"], True) if end else None
                    if opened is None:
                        opened = _open_stream(kind, d["id"])
                    if opened or _HR.get(d["id"], 0x88890004) not in _SOON:
                        break
                    time.sleep(0.15)
                if not opened and _HR.get(d["id"]) == IN_USE and x not in again:
                    again.append(x)
                    return
                if not opened:
                    log(f"  · {d['name']}: ? {_HR.get(d['id'], 0):#x}")
                want = (d["id"].lower(), "PostMix" if _needs_post(kind, d["id"]) else "PreMix")
                for _ in range(20):  # модуль каже про себе ще під час створення потоку
                    if want in p.got or not opened:
                        break
                    time.sleep(0.02)
                # не відкрився — пристрій зайнятий чи мікрофон закрито: не судимо; та в новому місці це міг зробити і модуль
                broken = end and not opened and _HR.get(d["id"]) not in (IN_USE, 0x80070005)
                if broken and _HR.get(d["id"], 0x88890004) in _SOON:
                    _UNSURE.add(d["id"])
                if broken or opened and want not in p.got:
                    bad.append((kind, d))
            again = []  # виходи на одному залізі (колонки й навушники Realtek) заважають один одному — їх по черзі
            fine = _each(check, devs, STUCK_SEC)  # решту — разом
            for x in list(again) if fine else ():
                time.sleep(0.05)
                fine = fine and _each(check, [x], STUCK_SEC)
        finally:
            E.reg_del_value(REG, "DeviceTestPipeName")
    if fine:
        return True, bad
    hung = [x for x in devs if x not in done] or list(again)
    late.set()
    ok = _unstick(log)
    if not ok or last:
        return ok, bad + [x for x in hung if x not in bad]
    ok, still = _probe(hung, log, restart=False, last=True)
    return ok, [x for x in bad if x not in hung] + still


def _mode(kind: str, guid: str) -> str:
    """Місце, яке минулого разу спрацювало на цьому пристрої, — щоб не шукати його знову з перезапусками."""
    m = F.CFG["sound_mode"].get(guid)
    return m if m in MODES[kind] else ""


@E.shutdown_cleanup
def _home(devs: list, log) -> None:
    """Мікрофони — на старе місце, де вони працювали. І тоді, коли OptimaX саме закривають: інакше — без обробки."""
    E.apply_tweaks([_dev_tweak(k, d, "efx") for k, d in devs], log, header=False)


def _remember(modes: dict) -> None:
    if modes:
        F.CFG["sound_mode"] = dict(list({**F.CFG["sound_mode"], **modes}.items())[-50:])


def _attach(devs: list, log, move: bool = False, free=lambda: True) -> tuple:
    """Поставити модуль на пристрої; де Windows його не запустила — спробувати інше місце. -> (служба працює, [ті, що
    не вдалися: їх повернуто, як були]). move — переїзд мікрофонів, що вже працюють: їх повертаємо на старе місце.
    free — чи можна ще раз перезапустити службу звуку; ні — далі не шукаємо."""
    tried = {}
    _UNSURE.difference_update(d["id"] for _k, d in devs)
    for k, d in devs:  # стоїть, але обходиться («Вимкнути всі покращення»): поверх себе модуль виробника загубився б
        _undo_dev(_dev_id(k, d["id"]), log)
    E.apply_tweaks([_dev_tweak(k, d, _mode(k, d["id"])) for k, d in devs], log, header=False)
    ok, bad = _probe(devs, log)
    while ok and bad and not E.CANCEL.is_set() and free():
        again = []
        for k, d in bad:
            E.undo_one(_dev_id(k, d["id"]), log)
            seen = tried.setdefault(d["id"], [_mode(k, d["id"]) or _first_mode(k, d["id"])])
            mode = next((m for m in MODES[k] if m not in seen), "")
            if mode:
                seen.append(mode)
                E.apply_tweaks([_dev_tweak(k, d, mode)], log, header=False)
                again.append((k, d))
        if not again:
            break
        ok, still = _probe(again, log)
        bad = [x for x in bad if x not in again] + still
    else:
        if bad:  # обірвали на півдорозі: про місця це ще нічого не каже
            _TRIED.update(d["id"] for _k, d in bad)
    lost_ids = {d["id"] for _k, d in bad}
    good = {g: seen[-1] for g, seen in tried.items() if g not in lost_ids}
    # 7.9 (рев'ю): нове місце відкинуто через мить без служби чи від'єднаний мікрофон — назавжди старе не запам'ятовуємо
    vague = {g for g, m in good.items() if g in _UNSURE and m in ("efx", "lfx")}
    _TRIED.update(vague | lost_ids & _UNSURE)
    _remember({g: m for g, m in good.items() if g not in vague} if ok else {})
    for k, d in bad:
        E.undo_one(_dev_id(k, d["id"]), log)
    if move and bad:
        _home([x for x in bad if x[1]["id"] in _TRIED or x[1]["id"] not in _FRESH], log)
    if bad and ok:  # служба ще тримає місця, які ми щойно повернули
        if free():
            ok = restart_audio(log)
        else:
            _OWED.set()
    return ok, bad


def _low(v):
    return None if v is None or str(v[1]).startswith("!") else str(v[1]).lower()  # «!VALUE» — місце було порожнє


def _forget_driver(kind: str, guid: str) -> None:
    """Драйвер оновився й записав свої модулі поверх наших: старі значення в журналі — від попереднього драйвера,
    повертати їх не можна."""
    # 7.9 (аудит 2): вирішуємо для кожного запису окремо. Було — для всього пристрою: «наших модулів немає — отже,
    # драйвер оновився». Та їх немає і після обірваного «Вимкнути» чи відмови запису, і друге «Вимкнути» губило решту
    # модулів виробника; а коли драйвер переписав лише частину, поверх нових модулів вертався старий
    i = _dev_id(kind, guid)
    e = E.JOURNAL.get(i)
    if not e:
        return
    fx, child = f"{_side(kind)}\\{guid}\\FxProperties".lower(), (REG + "\\Child APOs\\" + guid).lower()
    was = {r["n"]: _low(r.get("old")) for r in e["undo"] if str(r.get("p", "")).lower() == fx}
    old = {r["n"]: r.get("old") for r in e["undo"] if str(r.get("p", "")).lower() == fx}
    now = {n: _low(E.reg_get(fx, n)) for n in {*was, *FX_VALUES}}
    # що стояло в місцях, яких ми не чіпали, записано у вкладених — вірити йому можна, поки той запис наш
    noted = {r["n"] for r in e["undo"] if str(r.get("p", "")).lower() == child}
    first = {n: was[n] if n in was else _low(E.reg_get(child, n)) for n in FX_VALUES if n in was or n in noted}
    new = {n for n, v in first.items() if now[n] not in (None, v, *APO_GUIDS)}  # тут уже модуль нового драйвера

    def stale(n: str) -> bool:
        if n in new or n.startswith(FX_MODES) and FX + n[len(FX_MODES):] in new:
            return True  # режими нового модуля теж не чіпаємо: без них Windows його не запустить
        if now[n] is None:
            # порожньо: поки поруч ще наші модулі або «Вимкнути» обірвалося (partial) — це ми, старе повертаємо; інакше
            # місце звільнив драйвер, і його старого модуля, можливо, вже немає
            return bool(new) or not (e.get("partial") or set(now.values()) & set(APO_GUIDS))
        ours = str(_modes(int(n[-1]), kind == "mic", old[n])).lower() if n.startswith(FX_MODES) else "optimax"
        return n not in FX_VALUES and now[n] not in (was[n], str([MODE_DEFAULT]).lower(), ours)
    keep = [r for r in e["undo"] if str(r.get("p", "")).lower() != fx or not stale(r["n"])]
    if len(keep) != len(e["undo"]):
        E.JOURNAL.replace_undo(i, keep, partial=False)


_WAIT = set()  # щойно під'єднані, на яких уже щось грало: перевірка — згодом
_FRESH = set()  # щойно під'єднані мікрофони, де модуль ще не запускався: перевірка — з перезапуском, коли все стихне
_OWED = threading.Event()  # модуль повернуто на старе місце, а перезапуск служби відкладено: заграла музика чи гра
_TRIED = set()  # переїзд обірвався, і чи підходить нове місце, невідомо: до наступного запуску чи кнопки не чіпаємо


@E._serial
def adopt(log, game=lambda: False) -> dict:
    """Щойно під'єднані навушники й мікрофони (радіо, Bluetooth, USB) — без кнопок і без перезапуску служби: Windows
    читає налаштування пристрою, коли відкриває на ньому перший потік. Не прийняв — лишаємо, як був, до кнопки.
    game() — чи йде гра: службу звуку під нею не перезапускаємо, навіть коли вона саме мовчить (завантаження, пауза)."""
    if not is_on():
        for x in (_WAIT, _FRESH, _TRIED, _OWED):
            x.clear()
        return {"new": [], "bad": []}
    if E.CANCEL.is_set():  # OptimaX закривається
        return {"new": [], "bad": []}
    if _OWED.is_set() and _idle() and not game():  # доти мікрофон лишався без обробки
        _OWED.clear()
        restart_audio(log)
    skip = _skipped()
    # «Вимкнути всі покращення» у Windows і відкат у «Змінах» — вибір людини: повертає лише кнопка на сторінці
    devs = [(k, d) for k, d in missing() if d["id"] not in skip and
            not (E.reg_get(f"{_side(k)}\\{d['id']}\\FxProperties", FX_OFF) or (0, 0))[1]]
    # музика вже грала, коли під'єднали: перевіряємо, щойно пристрій замовкне
    late = [(k, d) for k in ("out", "mic") for d in devices(k)
            if d["on"] and d["id"] in _WAIT and not _busy(k, d["id"])] if _WAIT else []
    move = [] if game() else _to_raw()
    if not devs and not late and not move:
        return {"new": [], "bad": []}
    new, wait, bad = [], [], []
    if move:
        new, bad = _move(move, log, lambda: _idle() and not game())
    if devs or late:
        n, wait, b = _join(devs, late, log)
        new, bad = new + n, bad + b
    if bad and not E.CANCEL.is_set():
        _skip(d["id"] for _k, d in bad)
    s = state()
    apply(effective(s), log)

    def names(items):  # вибрано інший пристрій — на цьому обробки й не має бути
        return [d["name"] for k, d in items if s[f"{k}_dev"] in ("", d["id"])]
    return {"new": names(new), "wait": names(x for x in wait if x in devs), "bad": [d["name"] for _k, d in bad]}


def _move(devs: list, log, free) -> tuple:
    """Мікрофони зі старого місця — туди, де їх чує й «сирий» Discord. -> ([щойно під'єднані, що запрацювали], [ті, що
    не працюють ніде])."""
    ids = {d["id"] for _k, d in devs}
    try:
        fail = _attach(devs, log, True, free)[1]
    except OSError as e:  # перевірити не вдалося: неперевірене місце не лишаємо
        log(f"  ⚠ {type(e).__name__}: {e}")
        fail = devs
        _TRIED.update(ids)
        for k, d in devs:
            E.undo_one(_dev_id(k, d["id"]), log)
        _home(devs, log)
        _OWED.set()
    bad = [x for x in fail if x[1]["id"] in _FRESH and x[1]["id"] not in _TRIED]  # не працював ніде й ніколи
    _remember({d["id"]: "efx" for _k, d in fail if d["id"] not in _TRIED | _FRESH})
    new = [x for x in devs if x[1]["id"] in _FRESH and x not in fail]
    _FRESH.difference_update(ids - _TRIED)
    return new, bad


def _join(devs: list, late: list, log) -> tuple:
    """Щойно під'єднані (devs) і ті, що чекали паузи (late). -> ([працюють], [зайняті], [не прийняли])."""
    for k, d in devs:
        _forget_driver(k, d["id"])
    if devs:
        E.apply_tweaks([_dev_tweak(k, d, _mode(k, d["id"])) for k, d in devs], log, header=False)
    try:
        _ok, bad = _probe(devs + late, log, restart=False)
    except OSError as e:  # перевірити не вдалося — це ще не «не працює»
        log(f"  ⚠ {type(e).__name__}: {e}")
        bad = []
    wait = [x for x in bad if _busy(x[0], x[1]["id"])]
    bad = [x for x in bad if x not in wait]
    # на новому місці Windows модуль не запустила — старе. Перевіряти його зараз марно: без перезапуску служби Windows
    # тримає модуль на попередньому місці. Не запам'ятовуємо: коли все стихне, _to_raw() перевірить уже з перезапуском
    back = [(k, d) for k, d in bad if k == "mic" and _raw_safe(d["id"])]
    if back:
        for k, d in back:
            E.undo_one(_dev_id(k, d["id"]), log)
        _home(back, log)
        _FRESH.update(d["id"] for k, d in back if not _mode(k, d["id"]))
        bad = [x for x in bad if x not in back]
    _WAIT.difference_update(d["id"] for _k, d in devs + late)
    _WAIT.update(d["id"] for _k, d in wait)
    for k, d in bad:
        E.undo_one(_dev_id(k, d["id"]), log)
    return [x for x in devs + late if x not in bad and x not in wait and x not in back], wait, bad


def lost() -> list:
    """Під'єднані пристрої, з яких обробку прибрало оновлення драйвера чи Windows."""
    # 7.9 (аудит 2): крім тих, де її вимикала людина, а Windows відмовила в частині кроків, — драйвер тут ні до чого
    skip = _skipped()
    return [d["name"] for k, d in missing()
            if d["id"] not in skip and E.JOURNAL.has(_dev_id(k, d["id"]))] if status()["active"] else []


# ───────────────────────── увімкнути / застосувати ─────────────────────────
@E._serial
def enable(log) -> dict:
    """Увімкнути; коли вже ввімкнено — додати нові пристрої."""
    if not status()["engine"]:
        return {"ok": False, "error": tr("snd.no_engine")}
    F.CFG["sound_skip"] = []  # кнопку натиснула людина — пробуємо всі пристрої
    with _LOCK:
        prepare(log)
        if not demo() and not foreign_dir():
            _put_engine()
        apply(effective(state()), log)
    if not status()["active"]:
        r = E.apply_tweaks([tweak()], log, header=False)
        if r.get("status", {}).get(TWEAK) not in ("ok", "already"):
            disable(log)
            return {"ok": False, "error": tr("snd.fail")}
    devs = missing()
    _TRIED.clear()
    old = {d["id"] for k, d in devs if k == "mic"}  # старе місце мікрофона — не назавжди: кнопка шукає краще знову
    F.CFG["sound_mode"] = {g: m for g, m in F.CFG["sound_mode"].items() if g not in old or m not in ("efx", "lfx")}
    try:
        ok, bad = _attach(devs, log) if devs else (restart_audio(log), [])
        apply(effective(state()), log)  # тепер відомо, на яких пристроях стоїть обробка
    except OSError as e:
        log(f"  ⚠ {type(e).__name__}: {e}")
        ok, bad = False, []
    on = any(d["on"] for k in ("out", "mic") for d in devices(k))
    if not ok or not on:  # без звуку чи без жодного пристрою не лишаємо
        disable(log)
        return {"ok": False, "error": tr("snd.fail" if not ok or bad else "snd.no_devs")}
    if bad:
        _skip(d["id"] for _k, d in bad)
        return {"ok": True, "note": tr("snd.dev_bad", names=", ".join(d["name"] for _k, d in bad))}
    return {"ok": True}


@E._serial
def _undo_dev(tid: str, log):
    """Відкат одного запису «Звуку». 7.9 (аудит): і зі «Змін», і з «відкотити все» — з тією самою перевіркою, що й у
    «Вимкнути»: інакше поверх нового драйвера записувалися модулі старого."""
    if tid.startswith(TWEAK_DEV) and not demo():
        kind, guid = tid[len(TWEAK_DEV):].split(":", 1)
        if "{%s}" % guid not in [g.lower() for g in E.reg_subkeys(_side(kind))]:
            E.JOURNAL.pop(tid)  # Windows уже забула цей пристрій: повертати нічого
            return True
        _forget_driver(kind, "{%s}" % guid)
        if E.JOURNAL.has(tid):  # позначка — до змін: якщо OptimaX зніметься посеред відкату, він продовжиться, де став
            E.JOURNAL.replace_undo(tid, E.JOURNAL.get(tid)["undo"])
    return E.undo_one(tid, log)


@E._serial
def disable(log) -> dict:
    ids = [i for i in list(E.JOURNAL.data["applied"]) if i.startswith(TWEAK_DEV)]
    ids += [TWEAK] if E.JOURNAL.has(TWEAK) else []
    if not ids:
        return {"ok": True}
    ok = True
    if not demo():
        E.reg_del_value(REG, "DeviceTestPipeName")
        if taken_over():
            _hand_over(ids, log)
            ids = [TWEAK] if E.JOURNAL.has(TWEAK) else []
    devs = [i for i in ids if i != TWEAK]
    for i in devs:
        ok = _undo_dev(i, log) is True and ok
    # 7.9 (аудит): пристрій, який повернути не вдалося, ще вказує на модуль двигуна. Зняти його з реєстрації — лишити
    # пристрій з модулем, якого немає; тож двигун чекає, поки повернуться всі: «Вимкнути» можна натиснути ще раз
    left = any(i.startswith(TWEAK_DEV) for i in E.JOURNAL.data["applied"])
    if left:
        _skip("{%s}" % i.rsplit(":", 1)[-1] for i in devs)  # двигун діє — adopt() не має вертати їх назад
    elif TWEAK in ids:
        ok = _undo_dev(TWEAK, log) is True and ok
    ok = restart_audio(log) and ok
    if left:
        log("  ⚠ " + tr("snd.off_part"))
        return {"ok": False, "error": tr("snd.off_part")}
    if ok and not demo() and not os.path.isfile(os.path.join(own_dir(), "Uninstall.exe")):
        shutil.rmtree(path("engine"), ignore_errors=True)
    return {"ok": ok}


def _hand_over(ids: list, log) -> None:
    """Двигун тепер людини: з пристроїв і реєстрації нічого не забираємо, лише повертаємо їй її конфігурацію."""
    for i in ids:
        if i != TWEAK:
            E.JOURNAL.pop(i)
    e = E.JOURNAL.get(TWEAK)
    if e:
        E.JOURNAL.replace_undo(TWEAK, [r for r in e["undo"] if r.get("n") == "ConfigPath"], partial=False)
    cur, d = E.reg_get(REG, "ConfigPath"), E.reg_get(REG, "InstallPath")
    if cur and d and os.path.normcase(str(cur[1])) == os.path.normcase(path("config")):
        E.reg_set(REG, "ConfigPath", os.path.join(str(d[1]), "config"), "sz")
        E.JOURNAL.pop(TWEAK)


def targets(s: dict) -> tuple:
    """Від'єднані теж: Bluetooth-навушники ввімкнуться згодом, а конфігурацію до того ніхто не перепише."""
    def pick(kind):
        sel = s[f"{kind}_dev"]
        return [sel] if sel else [d["id"] for d in devices(kind, True) if d["on"]]
    return pick("out"), pick("mic")


def apply(s: dict, log=lambda *_: None, raw: bool = False) -> None:
    """Стан -> файли двигуна. Параметри мікрофона діють миттєво, еквалайзер — щойно двигун перечитає файл (~0,1 с)."""
    with _LOCK:
        if not os.path.isdir(path("live")):
            return
        SC.write_params(path("live", "mic.bin"), SC.mic_values(s, raw or RAW[0]))
        if s["music"]["dyn"]:
            LEVEL[0] = volume("out", s["out_dev"]) or 0.0
        dll, out, v = dll_path(), path("live", "out.bin"), SC.out_values(s, LEVEL[0])
        text = SC.config_text(s, *targets(s), dll if dll and os.path.isfile(dll) else "", BYPASS[0])
        # 7.9 (аудит): гучність (makeup) повертає втрату від config.txt. Якщо той замінити не вдалося, звук не має стати
        # гучнішим (було до +7 дБ): тихіше — спершу модуль, гучніше — спершу config.txt
        louder = v[2] > SC.read_gain(out)
        if not louder:
            SC.write_params(out, v)
        _put("config.txt", text)
        if louder:
            SC.write_params(out, v)


LEVEL = [1.0]  # гучність Windows, яку вже знає модуль


def follow_volume() -> None:
    """Динамічний бас: людина покрутила гучність Windows — модуль має про це знати (сам він її не бачить).
    shortcut: пристроїв з обробкою може бути кілька, а файл параметрів один — беремо вибраний або типовий."""
    s = effective(state())
    if not s["on"] or not s["music"]["dyn"]:
        return
    x = volume("out", s["out_dev"])
    if x is None or abs(x - LEVEL[0]) < 0.015:
        return
    if not _LOCK.acquire(blocking=False):  # саме застосовується інша зміна — вікно програми не має чекати
        return
    try:
        SC.write_volume(path("live", "out.bin"), x)
        LEVEL[0] = x
    except (OSError, struct.error):
        pass  # файла ще немає або його саме замінюють — спробуємо наступного разу
    finally:
        _LOCK.release()


BYPASS = [False]  # A/B на сторінці «Звук»: навушники саме звучать без обробки. Не зберігається
RAW = [False]  # іде запис «Мого голосу»: гра чи нові навушники не мають увімкнути обробку посеред нього


def leave_game() -> None:
    """OptimaX закривається посеред гри: далі звучить вибір людини, а не гри."""
    global GAME
    was = GAME or PLAYING[0]
    GAME, PLAYING[0] = "", False
    if was and is_on():
        apply(effective(state()))


def meter():
    if demo():
        import random
        t = int(time.time() * 20)
        a = abs(((t * 7) % 40) / 40 - 0.5) * 0.5 + random.random() * 0.05
        return t, a, min(0.85, a * 1.8), 1.8, 1.0
    return SC.read_meter(path("live", "meter.bin"))


# ───────────────────────── корекція навушників ─────────────────────────
@functools.lru_cache(1)
def models() -> list:
    """[[модель, чиї заміри, смуги]] — профілі AutoEq (tools/autoeq.py). Немає файлу чи зіпсований — порожньо."""
    from ui_kit import asset
    try:
        with lzma.open(asset("autoeq.json.xz") or "", "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, lzma.LZMAError, EOFError):
        return []


def find_models(text: str, limit: int = 200) -> list:
    """Кожне слово запиту — десь у назві, у будь-якому порядку. Дефіси й пробіли не важать: «wh1000» знаходить WH-1000."""
    def flat(t):
        return re.sub(r"[\W_]+", "", t.casefold())
    words = [w for w in map(flat, text.split()) if w]
    out = []
    for m in models() if words else ():
        name = flat(m[0])
        if all(w in name for w in words):
            out.append(m)
    return sorted(out, key=lambda m: len(m[0]))[:limit]  # коротша назва — сама модель, довші — її варіанти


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
    if os.path.isfile(dst) and E.file_sha256(dst) != E.file_sha256(file):
        try:
            os.remove(dst)
        except OSError:  # стару версію ще тримає служба звуку — нова стане поруч
            name = f"{name[:-4][:66]}-{E.file_sha256(file)[:6]}.dll"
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


def undo_step(tid: str, log):
    """Відкат зі «Змін» чи розумного режиму. Двигун без пристроїв не лишаємо й навпаки: він повертається цілим."""
    if tid == TWEAK:
        return True if disable(log)["ok"] else "partial"
    _skip(["{%s}" % tid.rsplit(":", 1)[-1]])
    if not demo() and taken_over():  # двигун уже людини — її пристроїв не чіпаємо (як у disable)
        E.JOURNAL.pop(tid)
        return True
    return _undo_dev(tid, log)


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
