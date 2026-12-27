"""
OptimaX by X44TO — ядро: запуск команд, реєстр, журнал відкату, каталог оптимізацій.

Режим --dry-run (або запуск не на Windows) нічого не змінює в системі, лише показує дії.
Читання стану системи (ro=True) у режимі перегляду на Windows виконується по-справжньому.
"""
from __future__ import annotations

import calendar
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
from dataclasses import dataclass, field
from typing import Callable, Optional

try:
    import winreg
except ImportError:  # не Windows: інтерфейс можна переглянути, дії виконуються «вхолосту»
    winreg = None

import secfs as SF
import shellrestart
from i18n import tr, tweak_text

APP_NAME = "OptimaX"
AUTHOR = "X44TO"
APP_TITLE = f"{APP_NAME} by {AUTHOR}"
VERSION = "7.9.0"
IS_WIN = sys.platform == "win32"
DRY_RUN = (not IS_WIN) or ("--dry-run" in sys.argv)
DEMO = os.environ.get("OPTIMAX_DEMO", "gaming")  # демо-залізо поза Windows: gaming/laptop/old/x3d/ryzen/xeon


# ───────────────────────── скасування ─────────────────────────
# Раніше «Зупинити» було одним прапорцем на всю програму: кожна нова фонова дія скидала його (і губила щойно
# натиснуту зупинку), а зупинка у вікні переривала й чужі фонові дії. Тепер у кожної дії свій токен
# (ui_kit.Worker створює його й прив'язує до свого потоку), а CANCEL — це токен поточного потоку.
class CancelToken:
    """Скасування однієї дії. Під час закриття програми (stop_all) вважаються скасованими всі токени."""

    def __init__(self):
        self._ev = threading.Event()

    def set(self) -> None:
        self._ev.set()

    def clear(self) -> None:
        self._ev.clear()

    def is_set(self) -> bool:
        return self._ev.is_set() or _SHUTDOWN.is_set()

    def wait(self, timeout: Optional[float] = None) -> bool:
        end = None if timeout is None else time.time() + timeout
        while not self.is_set():
            left = 0.2 if end is None else min(0.2, end - time.time())
            if left <= 0:
                return False
            self._ev.wait(left)
        return True


_SHUTDOWN = threading.Event()
_TLS = threading.local()
_DEFAULT_TOKEN = CancelToken()  # потоки без власного токена (служби, трей, командний рядок)


def current_token() -> CancelToken:
    return getattr(_TLS, "token", None) or _DEFAULT_TOKEN


def bind_cancel(token: Optional[CancelToken]) -> None:
    """Прив'язує токен до поточного потоку (None — повернути типовий)."""
    _TLS.token = token


def inherit_cancel(fn: Callable) -> Callable:
    """Обгортка для дочірнього потоку дії: він бачить той самий токен, що й потік, який його створив."""
    token = current_token()

    def wrapped(*a, **kw):
        bind_cancel(token)
        try:
            return fn(*a, **kw)
        finally:
            bind_cancel(None)
    return wrapped


def stop_all() -> None:
    """Закриття програми: скасувати всі дії."""
    _SHUTDOWN.set()


class _CleanupToken(CancelToken):
    """Токен прибирання під час закриття: діє лише «Зупинити» самої дії, а не закриття програми (_SHUTDOWN)."""

    def __init__(self, outer: CancelToken):
        super().__init__()
        self._ev = outer._ev

    def is_set(self) -> bool:
        return self._ev.is_set()


def shutdown_cleanup(fn: Callable) -> Callable:
    """7.2: повернення тимчасових змін під час закриття програми (профіль гри). stop_all() скасовує всі дії, тож
    відкат після нього не виконувався б (undo_ids зупиняється на CANCEL, довгі команди обриваються) і зміна лишалася
    б у системі до наступного запуску. Така функція працює з токеном, на який закриття програми не діє."""
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        prev = getattr(_TLS, "token", None)
        _TLS.token = _CleanupToken(prev or _DEFAULT_TOKEN)
        try:
            return fn(*a, **kw)
        finally:
            _TLS.token = prev
    return wrapper


class _CurrentCancel:
    """E.CANCEL — токен поточного потоку; інтерфейс той самий, що в threading.Event."""

    def set(self) -> None:
        current_token().set()

    def clear(self) -> None:
        current_token().clear()

    def is_set(self) -> bool:
        return current_token().is_set()

    def wait(self, timeout: Optional[float] = None) -> bool:
        return current_token().wait(timeout)


CANCEL = _CurrentCancel()

if IS_WIN:
    SF.pin_environment()  # ComSpec, ProgramData, PSModulePath… — справжні, а не перевизначені користувачем
    if not DRY_RUN:
        SF.pin_temp()  # 7.1.1: тимчасові файли процесу з правами адміністратора — у захищеній папці
APPDATA = os.environ.get("APPDATA") or os.path.expanduser("~")
DATA_DIR = os.path.join(APPDATA, APP_NAME)
CREATE_NO_WINDOW = 0x08000000
TIMEOUT_RC = -999

GUID_RE = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
HIGH_PERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
POWER_SAVER = "a1841308-3541-4fab-bc81-f71556f20b4a"
ULTIMATE_TPL = "e9a42b02-d5df-448d-aa00-03f14749eb61"


def _oem() -> str:
    if IS_WIN:
        try:
            return f"cp{ctypes.windll.kernel32.GetOEMCP()}"
        except Exception:
            pass
    return "utf-8"


OEM = _oem()


def _clock_offset() -> int:
    """Зсув місцевого часу від UTC у хвилинах — той, що показує годинник Windows."""
    k32 = ctypes.WinDLL("kernel32")
    loc, utc = (ctypes.c_ushort * 8)(), (ctypes.c_ushort * 8)()  # SYSTEMTIME: рік, місяць, день тижня, день, год, хв…
    k32.GetSystemTime(ctypes.byref(utc))
    k32.GetLocalTime(ctypes.byref(loc))
    a, b = (calendar.timegm((t[0], t[1], t[3], t[4], t[5], t[6])) for t in (loc, utc))
    return round((a - b) / 60)


def _python_offset() -> int:
    now = int(time.time())
    return round((calendar.timegm(time.localtime(now)) - now) / 60)


def sync_timezone() -> bool:
    """7.9 (скарга: замір о 14:17 підписано 04:17, хоча годинник Windows правильний). Python бере місцевий час із
    бібліотеки C, а та читає пояс один раз за запуск: Windows змінила його пізніше (автовизначення після входу) або
    пояс не прочитався — і лишається запасний тихоокеанський. Звіряємо з годинником Windows; розійшлися — просимо
    прочитати пояс знову, не допомогло — задаємо зсув самі (лише в процесі OptimaX). -> чи час тепер збігається."""
    if not IS_WIN:
        return True
    try:
        want = _clock_offset()
        if _python_offset() == want:
            return True
        crt = ctypes.CDLL("ucrtbase")
        crt._putenv_s(b"TZ", b"")
        crt._tzset()
        if _python_offset() != want:
            h, m = divmod(abs(want), 60)
            crt._putenv_s(b"TZ", f"OXT{'-' if want > 0 else ''}{h:02d}:{m:02d}".encode())  # у TZ знак навпаки
            crt._tzset()
        return _python_offset() == want
    except (AttributeError, OSError, ValueError):
        return False


def is_admin() -> bool:
    if not IS_WIN:
        return True
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def session_users():
    """7.5.3: (хто увійшов у Windows, від чийого імені працює OptimaX) або None, якщо дізнатися не вдалося.
    Різні імена — OptimaX запустили з паролем іншого адміністратора: тоді її HKCU — профіль того адміністратора,
    і зміни «для поточного користувача» (ігри у вікні, Game Bar, миша) потрапляють не тому, хто грає."""
    if not IS_WIN:
        return None
    try:
        from ctypes import wintypes
        buf, n = ctypes.c_wchar_p(), wintypes.DWORD()
        wts = ctypes.windll.wtsapi32
        # WTS_CURRENT_SERVER_HANDLE = 0, WTS_CURRENT_SESSION = -1, WTSUserName = 5
        if not wts.WTSQuerySessionInformationW(None, wintypes.DWORD(0xFFFFFFFF), 5, ctypes.byref(buf),
                                               ctypes.byref(n)):
            return None
        try:
            sess = buf.value or ""
        finally:
            wts.WTSFreeMemory(buf)
        size = wintypes.DWORD(257)
        name = ctypes.create_unicode_buffer(257)
        if not ctypes.windll.advapi32.GetUserNameW(name, ctypes.byref(size)):
            return None
        return (sess, name.value) if sess and name.value else None
    except Exception:  # діагностика: без неї OptimaX працює як і раніше
        return None


def other_user():
    """7.5.3: (увійшов, OptimaX) — лише якщо це різні користувачі, інакше None."""
    u = session_users()
    return u if u and u[0].lower() != u[1].lower() else None


def win_build() -> int:
    if IS_WIN:
        try:
            return sys.getwindowsversion().build
        except Exception:
            pass
    return 22631


# ───────────────────────── запуск процесів ─────────────────────────
def _decode(b: bytes, enc: Optional[str] = None) -> str:
    if not b:
        return ""
    if enc:
        return b.decode(enc, "replace")
    if b"\x00" in b[:200]:  # sfc.exe та частина утиліт пишуть UTF-16
        return b.decode("utf-16-le", "replace").lstrip("﻿")
    return b.decode(OEM, "replace")


def first_line(s: str, n: int = 90) -> str:
    lines = (s or "").strip().splitlines()
    return (lines[0] if lines else "")[:n]


def _cmdline(cmd):
    """Рядок команди — через cmd.exe з /d. 7.3: subprocess(shell=True) запускає «cmd.exe /c …» без /d, і cmd.exe
    спершу виконує HKCU\\Software\\Microsoft\\Command Processor\\AutoRun — те, що туди записала будь-яка програма
    користувача, запускалося б з правами адміністратора OptimaX. /s — зовнішні лапки знімаються завжди, тож сама
    команда передається як є. Список — без cmd.exe, як і раніше."""
    if not isinstance(cmd, str):
        return cmd
    return f'"{SF.sysexe("cmd.exe")}" /d /s /c "{cmd}"'


def run(cmd, timeout: int = 30, log: Optional[Callable] = None, input_text: Optional[str] = None,
        enc: Optional[str] = None, ro: bool = False, stoppable: Optional[bool] = None):
    """-> (код повернення, вивід). ro=True — лише читання, виконується навіть у режимі перегляду.
    «Зупинити» перериває читання й довгі команди (≥ 60 с); коротку команду, що змінює систему, дає завершити,
    щоб не лишати зміну наполовину. stoppable — явно задати це правило (ps() так передає ro свого скрипту)."""
    shown = cmd if isinstance(cmd, str) else subprocess.list2cmdline(cmd)
    if not IS_WIN:
        if log and not ro:
            log(f"  [dry-run] {shown[:110]}")
        return (1, "") if ro else (0, "")
    if DRY_RUN and not ro:
        if log:
            log(f"  [dry-run] {shown[:110]}")
        return 0, ""
    if isinstance(cmd, list) and cmd:
        cmd = [SF.sysexe(cmd[0])] + list(cmd[1:])  # не шукати schtasks.exe у папці програми чи поточній папці
    try:
        p = subprocess.Popen(_cmdline(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if input_text else subprocess.DEVNULL,
                             creationflags=CREATE_NO_WINDOW, cwd=_child_cwd())
    except Exception as e:
        return 1, str(e)
    chunks = []
    reader = threading.Thread(target=_drain, args=(p.stdout, chunks.append), daemon=True)
    reader.start()
    if input_text:
        try:
            p.stdin.write(input_text.encode(OEM, "replace"))
            p.stdin.close()
        except OSError:
            pass
    # subprocess.run(timeout=…) на Windows після тайм-ауту вбиває лише cmd.exe і далі чекає, поки дочірні процеси
    # (dism → DismHost, wsreset → Store) закриють канал виводу, — тобто тайм-аут не спрацьовував узагалі,
    # а кнопка «Зупинити» не могла перервати довгу команду. Тепер зупиняємо все дерево процесів.
    if stoppable is None:
        stoppable = ro or timeout >= 60
    token = current_token()
    deadline = time.time() + timeout
    while True:
        try:
            p.wait(0.2)
            break
        except subprocess.TimeoutExpired:
            if time.time() > deadline or (stoppable and token.is_set()):
                kill_tree(p)
                reader.join(5)
                return TIMEOUT_RC, "[TIMEOUT]" if time.time() > deadline else "[CANCELLED]"
    reader.join(5)  # нащадок, що пережив процес, може тримати канал — довше його не чекаємо
    return p.returncode, _decode(b"".join(chunks), enc).strip()


def _child_cwd():
    """Поточна папка дочірніх процесів — System32: cmd.exe шукає програму спершу в поточній папці, а в портативної
    версії це може бути «Завантаження»."""
    if not IS_WIN:
        return None
    d = SF.system_dir()
    return d if os.path.isdir(d) else None


def _drain(pipe, put) -> None:
    try:
        for block in iter(lambda: pipe.read1(4096), b""):  # read1 — не чекати повних 4 КБ, віддавати що є
            put(block)
    except (OSError, ValueError):
        pass


def kill_tree(p) -> None:
    """Зупиняє процес разом з усіма дочірніми (taskkill /T), а не лише оболонку cmd.exe."""
    try:
        subprocess.run([SF.sysexe("taskkill"), "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=20,
                       creationflags=CREATE_NO_WINDOW, cwd=_child_cwd())
    except Exception:
        pass
    try:
        p.kill()
    except Exception:
        pass


_JOB = None
_JOB_LOCK = threading.Lock()


def bind_child(p) -> bool:
    """7.5.1: процес тесту (стрес, GPU, VRAM, PresentMon) — в об'єкт завдання з KILL_ON_JOB_CLOSE: коли OptimaX
    закривається чи падає, Windows сама завершує його разом із дочірніми. Інакше стрес на 100 % ішов би далі вже без
    аварійної зупинки за температурою, яка живе в OptimaX. -> чи вдалося."""
    global _JOB
    if not IS_WIN or p is None:
        return False
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        with _JOB_LOCK:
            if _JOB is None:
                class _Basic(ctypes.Structure):
                    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", ctypes.c_uint32),
                                ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", ctypes.c_uint32),
                                ("f", ctypes.c_size_t), ("g", ctypes.c_uint32), ("h", ctypes.c_uint32)]

                class _Ext(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
                    _fields_ = [("basic", _Basic), ("io", ctypes.c_uint64 * 6), ("pm", ctypes.c_size_t),
                                ("jm", ctypes.c_size_t), ("ppm", ctypes.c_size_t), ("pjm", ctypes.c_size_t)]
                k32.CreateJobObjectW.restype = ctypes.c_void_p
                job = k32.CreateJobObjectW(None, None)
                if not job:
                    return False
                info = _Ext()
                info.basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                k32.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                                                        ctypes.c_uint32]
                if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                    k32.CloseHandle(ctypes.c_void_p(job))
                    return False
                _JOB = job  # навмисно не закриваємо: дескриптор закриє сама Windows, коли завершиться OptimaX
            k32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            return bool(k32.AssignProcessToJobObject(_JOB, ctypes.c_void_p(int(p._handle))))
    except Exception:
        return False


# PSModulePath — лише системні модулі: автозавантаження модуля (Get-ScheduledTask → ScheduledTasks) інакше першим
# перевірило б Documents\WindowsPowerShell\Modules користувача, куди може писати будь-яка його програма
PS_PREFIX = ("$ProgressPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
             "$env:PSModulePath=[Environment]::GetFolderPath('System')+'\\WindowsPowerShell\\v1.0\\Modules;'+"
             "[Environment]::GetFolderPath('ProgramFiles')+'\\WindowsPowerShell\\Modules';")


# 7.8 (безпека): політика виконання на час процесу — RemoteSigned, а не Bypass: системні модулі (NetAdapter,
# ScheduledTasks…) з неї вантажаться так само, а завантажені з інтернету скрипти — ні. Bypass і закодований текст
# команди (-EncodedCommand) — типові ознаки шкідливих завантажувачів для антивірусів; сам текст коду -Command не
# підпадає під політику, тож поведінка та сама.
PS_POLICY = "RemoteSigned"


def ps_argv(script: str) -> list:
    """Аргументи powershell.exe для скрипту: текст відкритим рядком (-Command), видно в журналі процесів і будь-якому
    антивірусі. Список аргументів іде в CreateProcess без cmd.exe, тож лапки в скрипті екранує subprocess, а
    PowerShell отримує текст дослівно."""
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", PS_POLICY,
            "-Command", PS_PREFIX + script]


def ps(script: str, timeout: int = 30, log: Optional[Callable] = None, ro: bool = False,
       stoppable: Optional[bool] = None):
    if not IS_WIN or (DRY_RUN and not ro):
        if log and not ro:
            head = (script.strip().splitlines() or [""])[0]
            log(f"  [dry-run] powershell: {head[:90]}")
        return (1, "") if (ro and not IS_WIN) else (0, "")
    if stoppable is None:
        stoppable = ro or timeout >= 60
    return run(ps_argv(script), timeout, None, enc="utf-8-sig", ro=True, stoppable=stoppable)


def ps_json(script: str, timeout: int = 40):
    """PowerShell-запит, що повертає JSON. Лише читання. -> об'єкт або None."""
    _rc, out = ps(script, timeout, ro=True)
    # Код повернення не дивимося: PowerShell повертає 1, якщо остання команда скрипту дала помилку, хоча JSON уже
    # виведено. stderr злитий зі stdout — попередження й помилки окремих команд (обмежений режим мови, зламаний
    # WMI-клас, антивірус) стоять перед JSON або після нього, тож шукаємо сам JSON.
    return parse_json_out(out)


def parse_json_out(out: str):
    out = (out or "").strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except Exception:
        pass
    lines = out.splitlines()
    for line in reversed(lines):  # -Compress: увесь JSON — один рядок
        s = line.strip()
        if s[:1] in "{[" and s[-1:] in "}]":
            try:
                return json.loads(s)
            except Exception:
                continue
    starts = [i for i, ln in enumerate(lines) if ln.lstrip()[:1] in "{["]
    ends = [i for i, ln in enumerate(lines) if ln.rstrip()[-1:] in "}]"]
    for a in starts:  # багаторядковий JSON серед сторонніх рядків
        for b in reversed(ends):
            if b < a:
                break
            try:
                return json.loads("\n".join(lines[a:b + 1]))
            except Exception:
                continue
    return None


def as_list(x):
    return x if isinstance(x, list) else ([x] if x else [])


def stream(cmd, log: Callable, parse: Callable, timeout: int = 1800, enc: Optional[str] = None) -> bool:
    """Довга команда з порядковим виводом (SFC, DISM, defrag). cmd — рядок (через cmd.exe) або список аргументів."""
    if DRY_RUN:
        log(f"  [dry-run] {cmd if isinstance(cmd, str) else subprocess.list2cmdline(cmd)}")
        return True
    if isinstance(cmd, list) and cmd:
        # 7.1.1: список — без cmd.exe: жоден аргумент (наприклад, диск) не розбирається як команда
        cmd = [SF.sysexe(cmd[0])] + list(cmd[1:])
    try:
        p = subprocess.Popen(_cmdline(cmd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding=enc or OEM, errors="replace", creationflags=CREATE_NO_WINDOW,
                             cwd=_child_cwd())
    except Exception as e:
        log(tr("e.stream_fail", err=e))
        return False
    import queue
    lines = queue.Queue()

    def read():
        try:
            for raw in p.stdout:
                lines.put(raw)
        except (OSError, ValueError):
            pass
        lines.put(None)
    threading.Thread(target=read, daemon=True).start()
    t0 = time.time()
    while True:
        # перевіряємо «Зупинити» й тайм-аут і тоді, коли команда довго мовчить (DISM може мовчати хвилинами)
        if CANCEL.is_set() or time.time() - t0 > timeout:
            kill_tree(p)
            log(tr("e.stream_stop"))
            return False
        try:
            raw = lines.get(timeout=0.3)
        except queue.Empty:
            continue
        if raw is None:
            break
        line = raw.replace("\x00", "").strip()
        if not line:
            continue
        out = parse(line)
        if out:
            log(out)
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        kill_tree(p)
    return p.returncode == 0


# ───────────────────────── реєстр ─────────────────────────
def _types():
    return {"dword": winreg.REG_DWORD, "sz": winreg.REG_SZ, "expand": winreg.REG_EXPAND_SZ,
            "qword": winreg.REG_QWORD, "bin": winreg.REG_BINARY, "multi": winreg.REG_MULTI_SZ}


TYPE_NAMES = {"dword": "REG_DWORD", "sz": "REG_SZ", "expand": "REG_EXPAND_SZ", "qword": "REG_QWORD",
              "bin": "REG_BINARY", "multi": "REG_MULTI_SZ"}


def _split(path: str):
    hive, _, sub = path.partition("\\")
    return {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER,
            "HKCR": winreg.HKEY_CLASSES_ROOT, "HKU": winreg.HKEY_USERS}[hive.upper()], sub


def _enc(v):
    return {"hex": bytes(v).hex()} if isinstance(v, (bytes, bytearray)) else v


def _dec(v):
    return bytes.fromhex(v["hex"]) if isinstance(v, dict) and "hex" in v else v


def reg_get(path: str, name: str):
    """-> (тип, значення) або None."""
    if not winreg:
        return None
    try:
        hive, sub = _split(path)
        with winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            v, t = winreg.QueryValueEx(k, name)
            return t, v
    except OSError:
        return None


_AUDIO_KEYS = "hklm\\software\\microsoft\\windows\\currentversion\\mmdevices\\audio\\"


def _reg_restore(path: str):
    """7.9: розділи звукових пристроїв Windows закриває на запис навіть адміністраторам. Відкриваємо їх так, як програми
    відновлення (SeRestorePrivilege + REG_OPTION_BACKUP_RESTORE): права й власник розділу лишаються, як були."""
    adv, ker = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    ker.GetCurrentProcess.restype = ctypes.c_void_p
    tok, key = ctypes.c_void_p(), ctypes.c_void_p()
    if not adv.OpenProcessToken(ctypes.c_void_p(ker.GetCurrentProcess()), 0x28, ctypes.byref(tok)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        for priv in ("SeRestorePrivilege", "SeBackupPrivilege"):
            tp = (ctypes.c_uint32 * 4)(1, 0, 0, 2)  # TOKEN_PRIVILEGES: кількість, LUID, SE_PRIVILEGE_ENABLED
            if not adv.LookupPrivilegeValueW(None, priv, ctypes.byref(tp, 4)):
                raise ctypes.WinError(ctypes.get_last_error())
            adv.AdjustTokenPrivileges(tok, False, ctypes.byref(tp), 0, None, None)
    finally:
        ker.CloseHandle(tok)
    rc = adv.RegCreateKeyExW(ctypes.c_void_p(winreg.HKEY_LOCAL_MACHINE), ctypes.c_wchar_p(_split(path)[1]), 0, None, 4,
                             winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY, None, ctypes.byref(key), None)
    if rc:
        raise ctypes.WinError(rc)
    return key.value


def _reg_key(path: str, create: bool):
    hive, sub = _split(path)
    acc = winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
    try:
        return winreg.CreateKeyEx(hive, sub, 0, acc) if create else winreg.OpenKey(hive, sub, 0, acc)
    except PermissionError:
        if not path.lower().startswith(_AUDIO_KEYS):
            raise
        return _RawKey(_reg_restore(path))


def _reg_has(path: str) -> bool:
    try:
        hive, sub = _split(path)
        winreg.CloseKey(winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY))
        return True
    except OSError:
        return False


class _RawKey:
    """Дескриптор розділу з _reg_restore для «with»."""

    def __init__(self, h: int):
        self.h = h

    def __enter__(self):
        return self.h

    def __exit__(self, *_a):
        winreg.CloseKey(self.h)


def reg_set(path: str, name: str, value, rtype) -> None:
    if isinstance(rtype, str):
        rtype = _types()[rtype]
    with _reg_key(path, True) as k:
        winreg.SetValueEx(k, name, 0, rtype, value)


def reg_del_value(path: str, name: str) -> None:
    if not winreg:
        return
    try:
        with _reg_key(path, False) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def reg_subkeys(path: str) -> list:
    if not winreg:
        return []
    try:
        hive, sub = _split(path)
        with winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError:
        return []


def reg_values(path: str) -> list:
    """-> [(ім'я, значення, тип)]"""
    if not winreg:
        return []
    try:
        hive, sub = _split(path)
        with winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return [winreg.EnumValue(k, i) for i in range(winreg.QueryInfoKey(k)[1])]
    except OSError:
        return []


# ───────────────────────── служби та живлення ─────────────────────────
def svc_get_start(name: str):
    """'auto' | 'delayed-auto' | 'demand' | 'disabled' | None (немає такої служби)."""
    if not IS_WIN:
        return "auto"
    base = rf"HKLM\SYSTEM\CurrentControlSet\Services\{name}"
    st = reg_get(base, "Start")
    mode = {2: "auto", 3: "demand", 4: "disabled"}.get(st[1]) if st else None
    if mode == "auto":
        d = reg_get(base, "DelayedAutostart")
        if d and d[1] == 1:
            mode = "delayed-auto"
    return mode


# Усі задачі планувальника через COM (Schedule.Service): у рази швидше за Get-ScheduledTask, який будує повні
# CIM-об'єкти (тригери, дії) для кожної з кількох сотень задач. Вивід — «1|\шлях\задача» (1 — увімкнена).
TASKS_PS = ("$s=New-Object -ComObject Schedule.Service;$s.Connect();"
            "$o=New-Object System.Collections.Generic.List[string];"
            "function W($f){try{foreach($t in $f.GetTasks(1)){$o.Add([string][int][bool]$t.Enabled+'|'+$t.Path)}}catch{};"
            "try{foreach($c in $f.GetFolders(0)){W $c}}catch{}};"
            "W ($s.GetFolder('\\'));[Console]::Out.Write(($o -join [char]10))")


def all_tasks() -> dict:
    """{\\шлях\\задача: увімкнена} для всіх задач планувальника (і прихованих) або {} при помилці."""
    if not IS_WIN:
        return {}
    _rc, out = ps(TASKS_PS, 90, ro=True)
    res = {}
    for ln in (out or "").splitlines():
        en, _, path = ln.strip().partition("|")
        if en in ("0", "1") and path.startswith("\\"):
            res[path] = en == "1"
    return res


def task_command(name: str) -> str:
    """Шлях до exe, який запускає задача планувальника, або '' (задачі немає чи прочитати не вдалося)."""
    import html
    rc, out = run(["schtasks", "/Query", "/TN", name, "/XML"], 15, ro=True)
    if rc != 0:
        return ""
    m = re.search(r"<Command>(.*?)</Command>", out or "", re.S)
    return html.unescape(m.group(1)).strip().strip('"') if m else ""


def active_scheme() -> str:
    """GUID активної схеми живлення; "" — Windows не відповіла. 7.9 (аудит): раніше тоді поверталася «Збалансована»:
    зміна параметра вмикала її замість схеми користувача, а відкат його схему вже не повертав."""
    if not IS_WIN:
        return BALANCED
    for _ in range(2):
        _, out = run("powercfg /getactivescheme", 10, ro=True)
        m = GUID_RE.search(out or "")
        if m:
            return m.group(0).lower()
    return ""


def list_schemes():
    _, out = run("powercfg /list", 10, ro=True)
    res = []
    for line in out.splitlines():
        m = GUID_RE.search(line)
        if m:
            nm = re.search(r"\(([^)]*)\)", line)
            res.append((m.group(0).lower(), nm.group(1) if nm else ""))
    return res


def pw_get(guid: str, sub: str, setting: str, mode: str = "ac", ctx=None):
    """Поточне значення параметра схеми живлення (від мережі або від батареї) або None. ctx — зміна, для якої читаємо:
    7.9 (аудит): powercfg не відповів — це «не вдалося», а не «такого параметра немає»."""
    if not IS_WIN:
        return None
    # /qh, а не /query: приховані параметри (паркування ядер тощо) /query не показує зовсім — старе значення
    # тоді не читалося, і зміна лишалася без запису відкату (6.14)
    rc, out = run(["powercfg", "/qh", guid, sub, setting], 10, ro=True)
    vals = re.findall(r"0x[0-9a-fA-F]{8}", out)
    if len(vals) < 2:
        if ctx is not None and rc == TIMEOUT_RC:
            ctx.fail(f"powercfg {setting}")
        return None
    return int(vals[-1] if mode == "dc" else vals[-2], 16)


def ensure_ultimate(log: Optional[Callable] = None, known: str = "", before: Optional[Callable] = None):
    """Знаходить або створює схему Ultimate Performance. known — GUID схеми, створеної раніше (назва схеми залежить
    від мови Windows). before(guid) — викликається ДО створення: записати відкат. -> (guid, створено_зараз)."""
    schemes = list_schemes()
    known = str(known or "").lower()
    if known and GUID_RE.fullmatch(known) and any(g == known for g, _nm in schemes):
        return known, False
    for g, nm in schemes:
        if any(w in nm.lower() for w in ("ultimate", "максимальн", "найвищ", "ultimative", "optimales", "najwyższa",
                                          "máximo rendimiento", "massime prestazioni", "maximale prestaties",
                                          "desempenho máximo", "en yüksek performans")):
            return g, False
    if before:
        # 7.9 (аудит 2): GUID копії вибираємо самі, як в «Еко»: запис «видалити її» — на диску ще до появи схеми, а не
        # після відповіді powercfg (аварія чи тайм-аут між ними лишали схему без запису)
        import uuid
        guid = str(uuid.uuid4())
        before(guid)
        rc, out = run(f"powercfg -duplicatescheme {ULTIMATE_TPL} {guid}", 15, log, stoppable=False)
        if rc in (0, TIMEOUT_RC):
            m = GUID_RE.search(out)
            got, now = m.group(0).lower() if m else guid, {g for g, _nm in list_schemes()}
            return (got if guid not in now and got in now and got != ULTIMATE_TPL else guid), True
    rc, out = run(f"powercfg -duplicatescheme {ULTIMATE_TPL}", 15, log)
    m = GUID_RE.search(out)
    if rc == 0 and m:
        return m.group(0).lower(), True
    return HIGH_PERF, False


# ───────────────────────── журнал відкату ─────────────────────────
# 6.17: зміни системи й відкати — строго по одному. Журнал має один попередній запис (WAL) і одну позначку пакета:
# два паралельні застосування (швидко перемкнули два перемикачі) затирали WAL одне одного, а відкат міг повернути
# той самий запис двічі. RLock — бо застосування всередині викликає відкат конфліктних змін, і навпаки.
CHANGE_LOCK = threading.RLock()


# 7.9 (аудит 2): журнал один на комп'ютер, а HKCU — свій у кожного облікового запису Windows. Без власника запису
# відкат з іншого облікового запису «повертав» значення в ЙОГО реєстр і стирав запис, а сама зміна лишалася назавжди.
_HKCU_CMD = re.compile(r"\bHKCU\b|HKEY_CURRENT_USER", re.I)
_SID_RE = re.compile(r"S-1-\d+(-\d+){1,15}")
OTHER_ACCOUNT = ("  ⚠ Частину цієї зміни зроблено з іншого облікового запису Windows — її записи лишаються в журналі. "
                 "Увійдіть у той обліковий запис і відкотіть там",
                 "  ⚠ Part of this change was made from another Windows account — its records stay in the journal. "
                 "Sign in to that account and undo it there")


def per_user(rec: dict) -> bool:
    """Запис повертає значення в реєстрі користувача (HKCU)."""
    if rec.get("t") == "reg":
        return str(rec.get("p") or "").upper().startswith("HKCU\\")
    return rec.get("t") in ("cmd", "ps") and _HKCU_CMD.search(str(rec.get("c") or "")) is not None


def foreign(rec: dict) -> bool:
    """Запис зробив інший обліковий запис Windows. Записи без власника (до 7.9) і невідомий SID — як раніше."""
    sid = rec.get("sid")
    me = SF.user_sid() if sid else ""
    return bool(sid and me and sid != me) and _account_exists(sid)


def _account_exists(sid: str) -> bool:
    """Обліковий запис видалено чи профіль перенесено на новий SID — увійти «в той» уже не можна: запис повертаємо, як
    до 7.9, інакше він лишався б у журналі назавжди. Не прочиталося — вважаємо, що існує."""
    if not winreg:
        return True
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList" "\\" + sid,
                            0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY):
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _own(undo: list) -> list:
    """Позначити нові записи про HKCU їхнім власником."""
    for r in undo:
        if isinstance(r, dict) and "sid" not in r and per_user(r) and SF.user_sid():
            r["sid"] = SF.user_sid()
    return undo


def _serial(fn):
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        with CHANGE_LOCK:
            return fn(*a, **kw)
    return wrapper


class JournalError(RuntimeError):
    """Журнал відкату не вдалося записати на диск. Без запису зміну потім не буде як повернути — тож її не робимо."""


def _write_atomic(path: str, data, durable: bool) -> None:
    """Запис через тимчасовий файл: файл на диску — або старий, або новий, але ніколи не наполовину записаний.
    durable — ще й дочекатися фізичного запису (fsync): журнал має пережити вимкнення світла одразу після змін.
    Антивірус, що саме сканує файл, на мить блокує заміну — пробуємо кілька разів."""
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    if SF.is_reparse(folder):
        # 7.8 (аудит): папка даних у %APPDATA% (baseline.json, налаштування) — її може підмінити будь-яка програма
        # користувача; за посиланням OptimaX з правами адміністратора писала б файл туди, куди воно веде
        raise OSError(f"{folder}: reparse point")
    tmp = path + ".tmp"
    with SF.remove_then_create(tmp, "w", encoding="utf-8") as f:  # чужий .tmp (чи посилання) не дописуємо
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        if durable:
            os.fsync(f.fileno())
    for i in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == 5:
                raise
            time.sleep(0.15 * (i + 1))


class Journal:
    """Журнал відкату: для кожної застосованої зміни — що саме було до неї.

    Надійність (6.4):
    • Попередній запис (write-ahead). Перед кожною зміною в системі її запис відкату вже лежить на диску
      (back.pending.json). Якщо OptimaX аварійно закриється посеред оптимізації, під час наступного запуску
      recover_interrupted() поверне саме те, що встигло змінитися, — у системі не лишиться змін без запису.
    • Резервна копія. Попередня версія журналу зберігається як back.json.bak; пошкоджений файл (вимкнули світло
      під час запису) відкладається як back.json.corrupt-<час>, а журнал відновлюється з копії.
    • Помилка запису більше не ігнорується: put() кидає JournalError, і пакет змін зупиняється.
    • Позначка операції ("op"): пакет застосування чи відкату, який не дійшов до кінця, видно після перезапуску."""

    def __init__(self, path: str):
        self.path = path
        self.bak = path + ".bak"
        self.wal = (path[:-5] if path.endswith(".json") else path) + ".pending.json"
        self.lock = threading.RLock()
        self.data = {"applied": {}}
        self.listeners = []  # викликаються після кожного запису (наприклад, оновлення OptimaX-Rescue.cmd)
        self.problem = None  # None | "restored" — відновлено з копії | "lost" — журнал пошкоджено, копії немає
        self.save_error = None
        self._wal = None
        self.unreadable = False
        self._load()

    # ── читання й запис ──
    @staticmethod
    def _read(p: str) -> dict:
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
        if not (isinstance(d, dict) and isinstance(d.get("applied"), dict)):
            raise ValueError("not an OptimaX journal")
        for tid, e in d["applied"].items():
            if not (isinstance(e, dict) and isinstance(e.get("undo"), list)):
                raise ValueError(f"bad entry {tid}")
        return d

    def _load(self) -> None:
        broken = False
        if os.path.exists(self.path):
            for i in range(5):
                try:
                    self.data = self._read(self.path)
                    return
                except OSError:
                    # 6.17: файл тимчасово заблокований (антивірус, резервне копіювання, друга копія OptimaX) — це не
                    # пошкодження. Раніше добрий журнал ішов у карантин, а відновлювався з .bak на запис старішим.
                    time.sleep(0.2 * (i + 1))
                except Exception:
                    broken = True
                    break
            if not broken:  # так і не прочитався: журнал не чіпаємо й нічого не змінюємо, доки він недоступний
                self.unreadable = True
                return
            try:  # пошкоджений файл не перезаписуємо — відкладаємо поруч, щоб його можна було дослідити
                os.replace(self.path, f"{self.path}.corrupt-{int(time.time())}")
            except OSError:
                pass
        # основного файлу немає або він зіпсований: аварія між кроками запису — новіша копія в .tmp, інакше .bak
        for p in (self.path + ".tmp", self.bak):
            if not os.path.exists(p):
                continue
            try:
                self.data = self._read(p)
            except OSError:
                continue
            except Exception:
                # 7.9 (аудит 2): зіпсована й копія — журнал був, і він утрачений (і під час наступних запусків, доки не
                # записано новий): аварійний відкат, що ще має старі зміни, не затираємо (rescue._keep_old)
                broken = broken or p == self.bak
                continue
            self.problem = "restored"
            self._save()
            return
        if broken:
            self.problem = "lost"

    def _save(self, notify: bool = True) -> bool:
        if self.unreadable:  # порожній журнал у пам'яті не має затерти справжній на диску
            self.save_error = JOURNAL_PROBLEM or "the rollback journal is locked by another program"
            return False
        ok = True
        try:
            if os.path.exists(self.path):  # попередня версія — резервна копія
                try:
                    shutil.copyfile(self.path, self.bak)
                except OSError:
                    pass
            _write_atomic(self.path, self.data, durable=True)
            self.save_error = None
        except Exception as e:
            ok = False
            self.save_error = f"{type(e).__name__}: {e}"
        if notify:
            for cb in list(self.listeners):
                try:
                    cb(self)
                except Exception:
                    pass
        return ok

    # ── записи ──
    def has(self, tid: str) -> bool:
        return tid in self.data["applied"]

    def get(self, tid: str):
        return self.data["applied"].get(tid)

    @staticmethod
    def _rec_key(r: dict) -> tuple:
        """Що саме повертає запис: той самий параметр, службу, задачу, файл чи команду."""
        kv = r.get("kv")
        if isinstance(kv, dict):  # 7.9 (аудит): у «gcfg» це словник — у множині він кидав TypeError, і зміна зривалася
            kv = tuple(sorted(kv.items()))
        return (r.get("t"), r.get("p"), r.get("n"), kv, r.get("g"), r.get("s"), r.get("st"), r.get("m"),
                r.get("c"), r.get("k"))

    def put(self, tid: str, undo: list, title: str = None, group: str = None) -> None:
        with self.lock:
            _own(undo)
            old = self.data["applied"].get(tid)
            now = time.time()
            # last — порядок останнього застосування (для _hand_over); ts лишається першим. Завжди більший за попередні:
            # годинник Windows іде кроками по 15 мс, та й час можуть перевести назад
            last = max([now] + [float(e.get("last") or 0) + 0.001 for e in self.data["applied"].values()])
            if old is not None:
                old["last"] = last
                # 6.17: після часткового відкату в записі лишилися лише кроки, що не повернулися. Повторне
                # застосування знову змінило й решту — дописуємо їхні записи (найперший знімок кожного параметра
                # лишається), інакше ці зміни вже ніщо не поверне.
                # 7.1.1: так само й для повного запису: динамічні твіки (msi_gpu, disable_nagle, amd_ulps, задачі
                # NVIDIA) при повторному застосуванні змінюють нові пристрої й задачі — їхні записи раніше губилися.
                # 7.9 (аудит 2): той самий параметр HKCU іншого облікового запису — інше значення
                have = {(self._rec_key(r), r.get("sid")) for r in old["undo"]}
                extra = [r for r in undo if not {(self._rec_key(r), r.get("sid")), (self._rec_key(r), None)} & have]
                if extra:
                    prev = list(old["undo"])
                    live = [r for r in extra if r.get("t") == "live"]  # оновлення (Провідник…) — як і раніше, останнім
                    old["undo"] = live + prev + [r for r in extra if r.get("t") != "live"]
                    if not self._save():
                        old["undo"] = prev
                        raise JournalError(self.save_error)
                else:
                    self._save()
                return
            entry = {"ts": int(now), "last": last, "undo": list(undo)}
            if title:
                entry["title"] = title
            if group:
                entry["group"] = group
            self.data["applied"][tid] = entry
            if not self._save():
                self.data["applied"].pop(tid, None)
                raise JournalError(self.save_error)

    def pop(self, tid: str) -> None:
        with self.lock:
            self.data["applied"].pop(tid, None)
            self._save()

    def replace_undo(self, tid: str, undo: list, partial: bool = True) -> None:
        """Після часткового відкату лишаємо в журналі лише кроки, які не вдалося повернути. partial=False — записи
        лише уточнено (_hand_over), відкату не було."""
        with self.lock:
            e = self.data["applied"].get(tid)
            if e is not None:
                e["undo"] = list(undo)
                if partial:
                    e["partial"] = True
                self._save()

    # ── попередній запис (write-ahead) однієї оптимізації ──
    def begin(self, tid: str, title: str = None, group: str = None) -> None:
        with self.lock:
            if self._wal is None:
                # аудит 7.9: від зміни, що не відкотилася, лишився попередній запис — єдина його копія (detach: журнал
                # не писався). Спершу переносимо його в журнал, а не затираємо новим; не вдалося — JournalError
                left = self.interrupted()
                undo = [r for r in (left or {}).get("undo", ()) if valid_undo(r)]
                if undo:
                    self.put(left["tid"], undo, left.get("title"), left.get("group"))
            self._wal = {"tid": tid, "ts": int(time.time()), "title": title, "group": group,
                         "fresh": tid not in self.data["applied"], "undo": []}
            try:
                _write_atomic(self.wal, self._wal, durable=True)
            except Exception as e:
                self._wal = None
                raise JournalError(f"{type(e).__name__}: {e}") from None

    def note(self, undo: list) -> None:
        """Записи відкату поточної оптимізації — на диск до того, як зміна відбудеться. Без fsync: процес, що
        аварійно завершився, файл не втрачає, а від вимкнення світла не вберігає й сам реєстр Windows."""
        with self.lock:
            if self._wal is None:
                return
            self._wal["undo"] = _own(list(undo))
            try:
                _write_atomic(self.wal, self._wal, durable=False)
            except Exception as e:
                raise JournalError(f"{type(e).__name__}: {e}") from None

    def commit(self, tid: str, undo: list, title: str = None, group: str = None) -> None:
        if undo:
            self.put(tid, undo, title, group)
            with self.lock:  # аудит 7.9: застосовано знову — запис уже не «залишок часткового відкату»
                e = self.data["applied"].get(tid)
                if e is not None and e.pop("partial", None):
                    self._save()
        self.abort()

    def detach(self) -> None:
        """7.5.1: перестати вести попередній запис, але лишити файл на диску (у ньому — невідкочене)."""
        with self.lock:
            self._wal = None

    def abort(self) -> None:
        with self.lock:
            self._wal = None
            try:
                os.remove(self.wal)
            except OSError:
                pass

    def interrupted(self):
        """Запис оптимізації, застосування якої обірвалося (аварійне завершення), або None."""
        try:
            with open(self.wal, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) and d.get("tid") and isinstance(d.get("undo"), list) else None
        except (OSError, ValueError):
            return None

    # ── позначка пакета (застосування чи відкату), щоб після аварії знати, що він не дійшов до кінця ──
    def begin_op(self, kind: str, ids=(), by: str = "") -> None:
        with self.lock:
            self.data["op"] = {"kind": kind, "ts": int(time.time()), "ids": list(ids)[:500], "by": by}
            if not self._save(notify=False):
                self.data.pop("op", None)
                raise JournalError(self.save_error)

    def end_op(self) -> None:
        with self.lock:
            if self.data.pop("op", None) is not None:
                self._save(notify=False)

    def op(self):
        return self.data.get("op")

    def newest_first(self):
        """Від найновішого до найстарішого: відкат строго у зворотному порядку, інакше значення, яке змінили два твіки,
        повернеться до проміжного стану, а не до початкового.
        7.9 (аудит 2): вирішує порядок запису (словник зберігає його й у JSON), а не ts: годинник між змінами могли
        перевести назад (сіла батарейка плати, інша Windows на диску) — і новіша зміна ставала «старішою»."""
        with self.lock:
            return list(self.data["applied"])[::-1]

    def count(self) -> int:
        return len(self.data["applied"])


def admin_dir(sub: str, users_read: bool = True) -> str:
    """Папка для того, що OptimaX з правами адміністратора потім читає чи запускає: %ProgramData%\\OptimaX\\<sub>,
    захищена від запису звичайними програмами (secfs.secure_dir). У режимі перегляду, поза Windows і без прав
    адміністратора — %APPDATA%\\OptimaX\\<sub>, як і раніше."""
    if IS_WIN and not DRY_RUN and is_admin():
        return SF.secure_dir(os.path.join(SF.data_root(), sub), users_read=users_read)
    d = os.path.join(DATA_DIR, sub)
    os.makedirs(d, exist_ok=True)
    return d


LEGACY_JOURNAL = os.path.join(DATA_DIR, "back.json")
JOURNAL_PROBLEM = ""  # не вдалося перенести журнал у захищену папку — причина (видно у звіті й журналі програми)


def _journal_path() -> str:
    """6.7: журнал відкату — у %ProgramData%\\OptimaX\\state. Раніше він лежав у %APPDATA%, куди може писати будь-яка
    програма користувача, а відкат виконує записані в ньому команди з правами адміністратора."""
    global JOURNAL_PROBLEM
    if DRY_RUN:
        return os.path.join(DATA_DIR, "back.dryrun.json")
    if not (IS_WIN and is_admin()):
        return LEGACY_JOURNAL
    try:
        path = os.path.join(admin_dir("state"), "back.json")
        _migrate_journal(LEGACY_JOURNAL, path)
        return path
    except Exception as e:  # noqa: BLE001
        # 6.17: не назад у %APPDATA% — той файл може підмінити будь-яка програма, а відкат виконує його з правами
        # адміністратора. Захищена папка є, лише перенести не вдалося — журнал там, без старих записів.
        JOURNAL_PROBLEM = f"{type(e).__name__}: {e}"
        try:
            return os.path.join(admin_dir("state"), "back.json")
        except Exception:  # noqa: BLE001 — захищеної папки немає зовсім: журнал недоступний (див. нижче)
            return os.path.join(DATA_DIR, "back.admin.json")


def _migrate_journal(old: str, new: str) -> None:
    """Переносить журнал (і незавершений запис оптимізації) зі старого місця; старі файли перейменовує, щоб їх
    більше ніхто не читав. Записи, що не проходять перевірку (valid_undo), не переносяться — їх і так не виконати."""
    old_wal = old[:-5] + ".pending.json"
    stamp = int(time.time())
    if os.path.exists(old) and not os.path.exists(new):
        data = Journal._read(old)
        dropped = []
        for tid, e in list(data["applied"].items()):
            good = [r for r in e["undo"] if migratable_undo(r)]
            if len(good) != len(e["undo"]):
                dropped.append(tid)
                e["undo"] = good
                e["partial"] = True
        if dropped:
            data["migrated_dropped"] = dropped[:200]
        _write_atomic(new, data, durable=True)
        os.replace(old, f"{old}.moved-{stamp}")
        for extra in (old + ".bak", old + ".tmp"):
            if os.path.exists(extra):
                os.replace(extra, f"{extra}.moved-{stamp}")
    if os.path.exists(old_wal):
        # 7.8 (аудит): незавершений запис зі старого місця НЕ переносимо й не читаємо. Нового WAL майже завжди немає
        # (його прибирають після кожної зміни), тож підкинутий у %APPDATA% back.pending.json переносився б під час
        # кожного запуску, а recover_interrupted відкочував би його записи (HKLM) з правами адміністратора без питань.
        # Справжній незавершений запис часів до 6.17 давно неактуальний.
        os.replace(old_wal, f"{old_wal}.moved-{stamp}")


# 6.17: старий журнал у %APPDATA% міг переписати будь-яка програма користувача, а записи cmd / ps / file відкат
# виконує з правами адміністратора. Під час перенесення в захищену папку беремо лише ті команди, які OptimaX сама
# могла записати (каталог і відомі шаблони), а файлові записи — з контрольною сумою і не в системних папках.
_KNOWN_UNDO_RE = [re.compile(p, re.I) for p in (
    r"powercfg -(setactive|delete) \{?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\}?",
    r"powercfg -h on",
    r"Set-MpPreference -DisableRealtimeMonitoring \$false",
    r"Set-MpPreference -ScanAvgCPULoadFactor \d{1,3} -EnableLowCpuPriority \$(true|false) "
    r"-ScanOnlyIfIdleEnabled \$(true|false)",
    r"(Enable|Disable)-MMAgent -MemoryCompression",
    r"winget install -e --id Microsoft\.OneDrive --silent --accept-package-agreements --accept-source-agreements",
    r"#[^\r\n]{0,80}",  # порожній крок режиму перегляду
)]


def _catalog_undo() -> set:
    known = {PF_UNDO.strip()}
    for t in TWEAKS:
        for op in list(t.ops) + list(t.off):
            if op and op[0] == "cmd":
                for c in (op[1], op[2]):  # «off» — команда стану за замовчуванням, теж із каталогу
                    if isinstance(c, str):
                        known.add(c.strip())
    return known


def _catalog_targets() -> tuple:
    """7.8 (аудит): параметри реєстру (шлях, ім'я), служби й завдання, які змінює каталог оптимізацій."""
    reg, svc, task = set(), set(), set()
    for t in TWEAKS:
        for op in list(t.ops) + list(t.off):
            if not op:
                continue
            if op[0] in ("reg", "regdel") and isinstance(op[1], str) and isinstance(op[2], str):
                reg.add((op[1].lower(), op[2].lower()))
            elif op[0] == "svc" and isinstance(op[1], str):
                svc.add(op[1].lower())
            elif op[0] == "task":
                task.update(n.lower() for n in op[1] if isinstance(n, str))
    return reg, svc, task


def migratable_undo(rec) -> bool:
    """Запис зі старого (незахищеного) журналу можна переносити: форма правильна, команда — з каталогу OptimaX.
    7.8 (аудит): і реєстр / служби / завдання — лише ті, які змінює сам каталог (HKCU — будь-який: туди користувач
    і так пише сам, підвищення прав немає). Файлові записи не переносимо: відкат видаляв би підкинутий шлях від імені
    адміністратора."""
    if not valid_undo(rec):
        return False
    t = rec["t"]
    if t in ("cmd", "ps"):
        c = rec["c"].strip()
        return c in _catalog_undo() or any(r.fullmatch(c) for r in _KNOWN_UNDO_RE)
    reg, svc, task = _catalog_targets()
    if t == "reg":
        return rec["p"].upper().startswith("HKCU\\") or (rec["p"].lower(), rec["n"].lower()) in reg
    if t == "svc":
        return rec["n"].lower() in svc
    if t == "task":
        return rec["n"].lower() in task
    return t in ("pw", "live")  # file, gcfg, nvdrs, миша — у старому журналі їх бути не може або їм не довіряємо


# ── перевірка записів відкату ──
_UNDO_TYPES = {"reg", "svc", "task", "cmd", "ps", "pw", "live", "file", "hidpp", "atk", "razer", "asus",  # миша (7.4)
               "nvdrs",  # 7.5: профіль драйвера NVIDIA
               "gcfg"}  # 7.7: налаштування гри (gamepresets)
_HIVES = ("HKLM\\", "HKCU\\", "HKCR\\", "HKU\\")
_SVC_NAME = re.compile(r"^[A-Za-z0-9_.$\-]{1,256}$")
_SVC_START = {"auto", "demand", "disabled", "boot", "system", "delayed-auto"}
_TASK_NAME = re.compile(r'^[^"%^&|<>\r\n]{1,400}$')
_PW_ID = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_LIVE = {"explorer", "broadcast", "env", "syscolor", "mouse", "keyboard", "anim"}
_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
_KV_KEY = re.compile(r"^[A-Za-z0-9_]{1,64}$")  # параметр у спільному рядку реєстру (KV)
_KV_VAL = re.compile(r"^[A-Za-z0-9_.\-]{0,64}$")


def valid_undo(rec) -> bool:
    """Запис відкату має очікувану форму: відомий тип і поля, які не можуть стати чужою командою.
    Записи типу cmd / ps (команди з каталогу оптимізацій) захищає місце зберігання журналу — admin_dir."""
    if not isinstance(rec, dict) or rec.get("t") not in _UNDO_TYPES:
        return False
    if "sid" in rec and not (isinstance(rec["sid"], str) and _SID_RE.fullmatch(rec["sid"])):
        return False
    t = rec["t"]
    if t == "reg":
        p, n, old = rec.get("p"), rec.get("n"), rec.get("old", 0)
        if "kv" in rec:  # параметр у спільному рядку (KV): ім'я й значення — лише безпечні символи
            kv, kvold = rec.get("kv"), rec.get("kvold")
            if not (isinstance(kv, str) and _KV_KEY.match(kv)):
                return False
            if kvold is not None and not (isinstance(kvold, str) and _KV_VAL.match(kvold)):
                return False
        return (isinstance(p, str) and p.upper().startswith(_HIVES) and isinstance(n, str) and
                (old is None or (isinstance(old, list) and len(old) == 2 and isinstance(old[0], int))))
    if t == "svc":
        return bool(isinstance(rec.get("n"), str) and _SVC_NAME.match(rec["n"]) and rec.get("old") in _SVC_START)
    if t == "task":
        return bool(isinstance(rec.get("n"), str) and _TASK_NAME.match(rec["n"]))
    if t in ("cmd", "ps"):
        return isinstance(rec.get("c"), str) and "\x00" not in rec["c"]
    if t == "pw":
        if not all(isinstance(rec.get(k), str) and _PW_ID.match(rec[k]) for k in ("g", "s", "st")):
            return False
        return rec.get("old") is None or (isinstance(rec["old"], int) and not isinstance(rec["old"], bool))
    if t == "live":
        return rec.get("k") in _LIVE
    if t == "file":
        p, bak, sha = rec.get("p"), rec.get("bak"), rec.get("sha") or ""
        import ntpath  # шляхи до ігор — шляхи Windows (і в демо-режимі поза Windows)
        return (isinstance(p, str) and (ntpath.isabs(p) or os.path.isabs(p)) and isinstance(sha, str)
                and (not sha or _HEX64.match(sha))
                and (bak is None or (isinstance(bak, str) and bak.startswith(p + ".optimax-bak"))))
    if t in ("hidpp", "atk", "razer", "asus"):  # 7.4: знімок налаштувань миші — лише числа в межах
        import mice
        return mice.valid_rec(rec)
    if t == "nvdrs":  # 7.5: параметр профілю драйвера NVIDIA — відомий ідентифікатор і число
        import nvdrs
        return nvdrs.valid_rec(rec)
    if t == "gcfg":  # 7.7: налаштування гри — файл відомої гри, ключі з її білого списку
        import gamepresets
        return gamepresets.valid_rec(rec)
    return False


JOURNAL_PATH = _journal_path()
JOURNAL = Journal(JOURNAL_PATH)
if JOURNAL_PATH.endswith("back.admin.json"):
    # 6.17: захищену папку створити не вдалося, а файл у %APPDATA% може підмінити будь-яка програма — не читаємо
    # його й не змінюємо систему, доки причину (JOURNAL_PROBLEM) не усунуто: зміна без надійного запису відкату гірша
    JOURNAL.data = {"applied": {}}
    JOURNAL.unreadable = True


class UndoLog(list):
    """Список записів відкату, який після кожного нового запису одразу зберігає його в журнал на диску
    (Journal.note) — ще до того, як операція змінить систему."""

    def __init__(self, on_change: Optional[Callable] = None):
        super().__init__()
        self.on_change = on_change

    def _changed(self) -> None:
        if self.on_change:
            self.on_change(self)

    def append(self, rec) -> None:
        super().append(rec)
        self._changed()

    def insert(self, i, rec) -> None:
        super().insert(i, rec)
        self._changed()

    def extend(self, recs) -> None:
        super().extend(recs)
        self._changed()

    def __iadd__(self, recs):
        super().extend(recs)
        self._changed()
        return self

    def discard(self, rec) -> None:
        """Прибрати запис, доданий наперед, якщо зміна точно не відбулася."""
        for i in range(len(self) - 1, -1, -1):
            if self[i] is rec:
                super().pop(i)
                self._changed()
                return


class Ctx:
    """Контекст виконання: журнал виводу, накопичення записів відкату, знайдене залізо."""

    def __init__(self, log: Callable, journal: Journal = None, hw: dict = None):
        self.log = log
        self.journal = journal or JOURNAL
        self.hw = hw or {}
        self.undo: list = UndoLog()
        self._tasks = False
        self.deferred = None  # множина «живих» оновлень, які виконаємо один раз наприкінці пакета
        self.appx_batch = None  # усі Metro-пакети цього пакета змін — видаляються одним PowerShell (_appx_remove)
        self.appx_done: dict = {}
        self.failed: list = []  # кроки поточної оптимізації, що не вдалися (команда, служба, живлення…)
        self.na = 0  # 7.9 (аудит 2): кроки, яким тут нема чого міняти (служби, адаптера, параметра немає)
        self.ran = False  # виконано команду, яка не має відкату
        self.live = None  # LiveState: справжній стан системи — «вже застосовано, нічого не змінюю» (apply_tweaks)
        self.scheme = None  # 7.1.1: активна схема живлення для ряду операцій «pw» поспіль (exec_op)

    def begin(self, track: bool = False) -> None:
        """track — кожен запис відкату одразу потрапляє в попередній запис журналу (Journal.begin/note)."""
        self.undo = UndoLog(self.journal.note if track else None)
        self.failed = []
        self.na = 0
        self.ran = False
        self.scheme = None

    def fail(self, what: str) -> None:
        """Крок не вдався, але решту оптимізації можна лишити: у підсумку вона буде «частково», а не «готово»."""
        self.failed.append(str(what)[:120])

    def enabled_tasks(self):
        """Множина ввімкнених задач планувальника (у нижньому регістрі) або None."""
        if self._tasks is False:
            self._tasks = None
            if IS_WIN:
                # 7.1.1: знімок LiveState пакета (apply_tweaks уже читав усі задачі) — без другого обходу планувальника
                got = self.live.tasks() if self.live is not None else None
                names = {p.lower() for p, en in (got if got is not None else all_tasks()).items() if en}
                if names:
                    self._tasks = names
        return self._tasks


# ───────────────────────── операції каталогу ─────────────────────────
def R(path, name, value, t="dword"):
    return ("reg", path, name, value, t)


def RD(path, name):
    return ("regdel", path, name)


def S(name, start="disabled"):
    return ("svc", name, start)


def C(cmd, undo=None, timeout=30, pre=None):
    """pre (7.8, аудит) — перевірка стану до команди: ("rc0", запит) — уже так, якщо запит повернув 0;
    ("re", запит, regex) — уже так, якщо regex є у виводі; ("ps", код, «уже», «немає») — вивід PowerShell (значення
    переліку, не перекладається) дорівнює «уже» → нічого не робимо, порожній чи «немає» → функції в цій Windows немає;
    ("fn", функція) — функція повернула True → уже так.
    Без цього відкат записував фіксовану команду: компонент, вимкнений ще до OptimaX, відкат УВІМКНУВ би."""
    return ("cmd", cmd, undo, timeout, pre)


def pre_state(cmd: str, prop: str) -> str:
    """Скрипт перевірки для C(..., pre=("ps", ...)): значення стану, «absent», якщо Windows не знає такої функції
    (0x800F080C) чи нічого не повернула без помилки, і «error» — за будь-якої іншої помилки."""
    return ("$e = $null; $r = " + cmd + " -ErrorAction SilentlyContinue -ErrorVariable e; "
            "if ($e) { if (@($e | ForEach-Object { $_.Exception.HResult }) -contains -2146498548) { 'absent' } "
            "else { 'error' } } elseif ($null -eq $r) { 'absent' } else { $r." + prop + " }")


def _cmd_pre(pre) -> str:
    """'already' | 'absent' | 'unknown' (не прочиталося) | '' (треба виконати)."""
    if not pre or not IS_WIN or DRY_RUN:
        return ""
    kind = pre[0]
    if kind == "rc0":
        rc, _ = run(pre[1], 20, ro=True)
        return "already" if rc == 0 else "unknown" if rc == TIMEOUT_RC else ""
    if kind == "re":
        rc, out = run(pre[1], 20, ro=True)
        if rc != 0:
            return "unknown"
        if re.search(pre[2], out or "", re.I):
            return "already"
        if re.search(pre[2].split("\\s")[0] + r"\s+(no|ні|нет|nein|non|nie|nej|não|nee)\s*$", out or "", re.I | re.M):
            return ""  # явно вимкнено: вмикаємо, а відкат поверне типове «вимкнено»
        # 7.9 (аудит 2): параметр є, але слово незнайоме («Ja», «Oui» — bcdedit їх перекладає): чи вже
        # ввімкнено, невідомо, а відкат «deletevalue» стер би те, що задали ще до OptimaX
        return "unknown" if re.search(pre[2].split("\\s")[0] + r"\s", out or "", re.I) else ""
    if kind == "fn":  # 7.8 (аудит): перевірка без виводу команд (він перекладений)
        try:
            got = pre[1]()
        except Exception:
            got = None
        return "already" if got else "unknown" if got is None else ""
    if kind == "ps":
        # 7.8 (аудит): «немає» — лише коли скрипт сам це сказав (PRE_ABSENT). Порожній вивід чи помилка запиту
        # (DISM зайнятий, чекає перезавантаження) — невідомо. 7.9 (аудит 2): тоді команду не виконуємо: її відкат —
        # стала команда, і компонент, вимкнений ще до OptimaX, він УВІМКНУВ би
        rc, out = ps(pre[1], 60, ro=True)
        val = (out or "").strip().splitlines()[-1].strip() if rc == 0 and (out or "").strip() else ""
        if val.lower() == str(pre[3]).lower():
            return "absent"
        want = pre[2] if isinstance(pre[2], tuple) else (pre[2],)
        if val.lower() in [str(x).lower() for x in want]:
            return "already"
        return "" if val and val != "error" else "unknown"
    return ""


def compactos_on() -> Optional[bool]:
    """7.8 (аудит): Compact OS уже ввімкнено? Вивід `compact /compactos:query` перекладений, тому дивимося самі файли:
    більшість типових бінарників System32 стиснута WOF (WofIsExternalFile, провайдер файлів = 2). Без цього відкат
    («compactos:never») розпакував би систему, яку користувач стиснув ще до OptimaX. None — не дізналися."""
    try:
        wof = ctypes.WinDLL("wofutil")
    except (OSError, AttributeError):
        return None
    sysdir = os.path.join(SF.windows_dir(), "System32")
    hits = n = 0
    for name in ("notepad.exe", "cmd.exe", "kernel32.dll", "shell32.dll", "user32.dll", "ole32.dll"):
        path = os.path.join(sysdir, name)
        if not os.path.isfile(path):
            continue
        ext, prov = ctypes.c_int(0), ctypes.c_ulong(0)
        if wof.WofIsExternalFile(ctypes.c_wchar_p(path), ctypes.byref(ext), ctypes.byref(prov), None, None) < 0:
            continue
        n += 1
        hits += bool(ext.value) and prov.value == 2
    return hits * 2 > n if n >= 3 else None


def TK(*tasks):
    return ("task", tasks)


def P(setting, value, sub="SUB_PROCESSOR", mode="ac"):
    return ("pw", sub, setting, value, mode)


def F(fn):
    return ("fn", fn)


def D(fn):
    return ("dyn", fn)


def X(kind):
    return ("live", kind)


def FILE(src, dest):
    """Покласти копію src у dest (наприклад, бібліотеку поруч з exe гри). Відкат: прибрати нашу копію і повернути
    файл, що лежав там раніше (його відкладено поруч як <ім'я>.optimax-bak)."""
    return ("file", src, dest)


def KV(path, name, key, value):
    """Один параметр «ключ=значення» у спільному рядку реєстру (DirectX\\UserGpuPreferences:
    DirectXUserGlobalSettings = "SwapEffectUpgradeEnable=1;VRROptimizeEnable=1;"). Відкат повертає лише цей параметр,
    а не весь рядок: інакше відкат однієї зміни мовчки скасовував би інші, що пишуть у той самий рядок."""
    return ("kv", path, name, key, value)


def kv_get(s, key: str):
    """Значення параметра key у рядку «a=1;b=2;» або None."""
    for part in str(s or "").split(";"):
        if part.startswith(key + "="):
            return part[len(key) + 1:]
    return None


def kv_set(s, key: str, value) -> str:
    """Рядок із параметром key = value (value None — параметр прибрати). Порядок решти параметрів не змінюється:
    наявний параметр замінюється на своєму місці, новий — дописується в кінець. Порожній результат — ''."""
    parts, done = [], False
    for p in str(s or "").split(";"):
        if not p:
            continue
        if p.startswith(key + "="):
            if value is not None and not done:
                parts.append(f"{key}={value}")
            done = True
            continue
        parts.append(p)
    if value is not None and not done:
        parts.append(f"{key}={value}")
    return ";".join(parts) + ";" if parts else ""


def file_sha256(path: str) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_doc(text: str):
    """Опис дії для панелі «Що саме зміниться»."""
    def deco(fn):
        fn.cmd = text
        return fn
    return deco


def reg_matches(cur, value) -> bool:
    """Прочитане з реєстру (тип, значення) — те саме, що записували?"""
    if cur is None:
        return False
    if isinstance(value, (bytes, bytearray)):
        return isinstance(cur[1], (bytes, bytearray)) and bytes(cur[1]) == bytes(value)
    return str(cur[1]).lower() == str(value).lower()


def exec_op(op, ctx: Ctx) -> None:
    k, log = op[0], ctx.log
    if k != "pw":
        ctx.scheme = None  # 7.1.1: будь-яка інша операція могла перемкнути схему живлення (f_ultimate, powercfg)
    if k == "reg":
        _, path, name, value, rt = op
        if callable(value):
            value = value()
            if value == "":  # 7.9 (аудит): активну схему не прочитано — порожню політику не пишемо
                log(tr("e.scheme_unread"))
                ctx.fail(f"reg {name}")
                return
        old = reg_get(path, name)
        ctx.undo.append({"t": "reg", "p": path, "n": name,
                         "old": None if old is None else [old[0], _enc(old[1])]})
        if DRY_RUN:
            log(f"  [dry-run] reg {path} \\ {name} = {value}")
        else:
            reg_set(path, name, value, rt)
            if not reg_matches(reg_get(path, name), value):  # 6.14: перевіряємо справжній результат запису
                log(tr("e.reg_verify", path=path, name=name))
                ctx.fail(f"reg {name}")
    elif k == "regdel":
        _, path, name = op
        old = reg_get(path, name)
        rec = None
        if old is not None:
            rec = {"t": "reg", "p": path, "n": name, "old": [old[0], _enc(old[1])]}
            ctx.undo.append(rec)
        if DRY_RUN:
            log(f"  [dry-run] reg delete {path} \\ {name}")
        elif rec is not None:
            reg_del_value(path, name)
            if reg_get(path, name) is not None:  # 7.1.1: перевіряємо справжній результат, як і для запису
                log(tr("e.reg_verify", path=path, name=name))
                ctx.fail(f"reg {name}")
                ctx.undo.discard(rec)  # значення лишилося як було — повертати нічого
    elif k == "kv":
        _, path, name, key, value = op
        old = reg_get(path, name)
        cur = old[1] if old is not None and isinstance(old[1], str) else ""
        # «old» — увесь рядок, як і в звичайному записі реєстру (його розуміють старіші версії й аварійний відкат);
        # «kv» / «kvold» — що саме повертати: лише цей параметр
        ctx.undo.append({"t": "reg", "p": path, "n": name,
                         "old": None if old is None else [old[0], _enc(old[1])],
                         "kv": key, "kvold": kv_get(cur, key)})
        if DRY_RUN:
            log(f"  [dry-run] reg {path} \\ {name} += {key}={value}")
        else:
            reg_set(path, name, kv_set(cur, key, value), "sz")
            now = reg_get(path, name)
            if now is None or str(kv_get(now[1], key) or "").lower() != str(value).lower():
                log(tr("e.reg_verify", path=path, name=name))
                # 7.5.3: що саме лежить у рядку — видно, чи його переписала Windows / інша програма
                log(tr("e.kv_now", param=key, want=value, now=kv_show(now[1] if now is not None else None)))
                ctx.fail(f"reg {name}")
    elif k == "svc":
        _, name, start = op
        old = svc_get_start(name)
        if old is None:
            log(tr("e.svc_missing", name=name))
            ctx.na += 1
            return
        if old == start:
            return
        rec = {"t": "svc", "n": name, "old": old}
        ctx.undo.append(rec)
        # 7.1.1: списки аргументів, без cmd.exe — %ЗМІННІ% середовища користувача в імені не розгортаються
        rc, out = run(["sc", "config", name, "start=", start], 12, log)
        if start == "disabled" and rc == 0:  # 7.9 (аудит): зупиняємо, лише коли режим змінився, а не до відмови
            run(["sc", "stop", name], 12, log)
        # 6.14: «[DISABLED] ім'я» лише тоді, коли режим справді змінився (захищену службу Windows не дає змінити)
        now = start if DRY_RUN else svc_get_start(name)
        if rc != 0 or now != start:
            log(tr("e.svc_fail", name=name, why=first_line(out, 60) or tr("e.code", rc=rc)))
            ctx.fail(f"svc {name}")
            if rc not in (0, TIMEOUT_RC) and now == old:
                # 7.9 (аудит): Windows відмовила — нічого не змінено. Із записом відкат діставав би ту саму відмову
                # щоразу, і зміна назавжди «висіла» б у журналі
                ctx.undo.discard(rec)
        else:
            log(f"  [{start.upper()}] {name}")
    elif k == "task":
        en, n = ctx.enabled_tasks(), 0
        if en is None and IS_WIN and not DRY_RUN:
            # 7.8 (аудит): список задач не прочитався (тайм-аут, обмежений PowerShell) — не знаємо, які з них уже
            # вимкнені. Записати всі «наосліп» означало б, що відкат УВІМКНЕ вимкнені ще до OptimaX задачі.
            log(tr("e.tasks_disabled", n=0))
            ctx.fail("tasks: list unavailable")
            return
        for tn in op[1]:
            if en is not None and tn.lower() not in en:
                continue
            rec = {"t": "task", "n": tn}
            ctx.undo.append(rec)  # 6.17: запис відкату — до зміни (аварія посередині не лишить задачу без запису)
            # 7.1.1: список аргументів, без cmd.exe: ім'я задачі (її могла створити програма користувача) — лише дані
            rc, _ = run(["schtasks", "/Change", "/Disable", "/TN", tn], 15, log, stoppable=False)
            if rc == 0:
                n += 1
            else:
                if rc != TIMEOUT_RC:
                    ctx.undo.discard(rec)
                if en is not None or rc == TIMEOUT_RC:  # задача точно є й увімкнена, але вимкнути не вдалося
                    ctx.fail(f"task {tn}")
        ctx.na += not n
        log(tr("e.tasks_disabled", n=n))
    elif k == "cmd":
        _, cmd, undo, to = op[:4]
        state = _cmd_pre(op[4] if len(op) > 4 else None)
        if state == "unknown":
            # 7.9 (аудит 2): стан до команди не прочитався. Відкат уже є в журналі (повторне застосування) —
            # початковий стан відомий, виконуємо; інакше стала команда відкату могла б змінити те, що було до OptimaX
            if undo and any(r.get("t") == "cmd" and r.get("c") == undo for e in ctx.journal.data["applied"].values()
                            for r in e["undo"]):
                state = ""
            else:
                log(tr("e.skipped", why="?", cmd=cmd[:60]))
                ctx.fail(cmd[:60])
                return
        if state:  # 7.8 (аудит): уже так (чи компонента немає) — без команди й без запису відкату
            log(tr("e.cmd_already" if state == "already" else "e.cmd_absent", cmd=cmd[:60]))
            ctx.na += state == "absent"
            return
        # 6.17: запис відкату — до зміни: тайм-аут чи аварія посеред команди (DISM, bcdedit) інакше лишали зміну
        # без запису. Команду, що змінює систему, «Зупинити» не обриває на півдорозі — лише тайм-аут.
        rec = {"t": "cmd", "c": undo} if undo else None
        if rec:
            ctx.undo.append(rec)
        rc, out = run(cmd, to, log, stoppable=False)
        if rc == 3010:  # DISM/MSI: успіх, потрібне перезавантаження
            rc = 0
        if rc == TIMEOUT_RC:
            log(tr("e.slow", cmd=cmd[:60]))
        elif rc != 0:
            log(tr("e.skipped", why=first_line(out, 60) or tr("e.code", rc=rc), cmd=cmd[:55]))
        if rc != 0:
            ctx.fail(cmd[:60])
        ctx.ran = ctx.ran or rc == 0
        if rec and rc not in (0, TIMEOUT_RC):  # команда відмовила — нічого не змінено, повертати нічого
            ctx.undo.discard(rec)
    elif k == "pw":
        _, sub, setting, value, mode = op
        # 7.1.1: активну схему читаємо один раз на ряд параметрів живлення поспіль (кеш скидає будь-яка інша
        # операція — вона могла перемкнути схему), а не окремим powercfg для кожного параметра
        g = ctx.scheme or active_scheme()
        if not g:
            log(tr("e.scheme_unread"))
            ctx.fail(f"powercfg {setting}")
            return
        ctx.scheme = g
        old = pw_get(g, sub, setting, mode, ctx)
        if old is None and not DRY_RUN:
            # 6.14: старе значення не прочиталося — параметр не змінюємо: його не було б як повернути
            log(tr("e.pw_na", setting=setting))
            ctx.na += 1
            return
        rec = {"t": "pw", "g": g, "s": sub, "st": setting, "old": old, "m": mode}
        ctx.undo.append(rec)  # запис відкату — до зміни, як і для реєстру
        verb = "-setdcvalueindex" if mode == "dc" else "-setacvalueindex"
        rc, _ = run(f"powercfg {verb} {g} {sub} {setting} {value}", 10, log, stoppable=False)
        if rc != 0:
            # 7.1.1: discard (через попередній запис журналу), а не list.remove; за тайм-аутом запис лишається —
            # зміна могла відбутися
            if rc != TIMEOUT_RC:
                ctx.undo.discard(rec)  # нічого не змінилося — і повертати нічого
            log(tr("e.pw_na", setting=setting))
            ctx.fail(f"powercfg {setting}")
            return
        run(f"powercfg -setactive {g}", 10, log)
    elif k == "file":
        _, src, dest = op
        if SF.system_target(os.path.dirname(dest)):  # «папка гри» з налаштувань веде в Windows (чи це посилання туди)
            raise RuntimeError(tr("e.file_system", path=dest))
        # 7.1.1: папка гри береться з settings.json, а копіює OptimaX з правами адміністратора. Посилання (junction,
        # symlink) на шляху могло б завести копію в чужу папку (Program Files іншої програми) — таке не виконуємо.
        # Саму Program Files не забороняємо: Steam і його ігри законно лежать у Program Files (x86).
        if _has_link(os.path.dirname(dest)):
            raise RuntimeError(tr("e.file_link", path=dest))
        sha = file_sha256(src)
        bak = None
        if os.path.lexists(dest):
            if not SF.is_reparse(dest) and file_sha256(dest) == sha:
                return  # там уже такий самий файл — змінювати й повертати нічого
            bak = dest + ".optimax-bak"
            n = 1
            while os.path.lexists(bak):  # lexists: і «зависле» посилання — теж зайняте ім'я
                n += 1
                bak = f"{dest}.optimax-bak{n}"
        ctx.undo.append({"t": "file", "p": dest, "sha": sha, "bak": bak})
        if DRY_RUN:
            log(f"  [dry-run] copy {os.path.basename(src)} → {dest}")
            return
        tmp = dest + ".optimax-tmp"
        if bak:
            os.replace(dest, bak)
        # 7.1.1: тимчасовий файл — лише новий (x): залишок попередньої спроби чи підкинуте посилання на його місці
        # прибирається, а не дописується (copyfile пішов би за посиланням)
        with open(src, "rb") as fs, SF.remove_then_create(tmp, "wb") as fd:
            shutil.copyfileobj(fs, fd)
        os.replace(tmp, dest)
    elif k == "fn":
        op[1](ctx)
    elif k == "dyn":
        sub_ops = list(op[1](ctx))
        ctx.na += not sub_ops
        for sub_op in sub_ops:
            exec_op(sub_op, ctx)
    elif k == "live":
        if ctx.deferred is not None and op[1] == "explorer":
            ctx.deferred.add(op[1])
        else:
            live_refresh(op[1], log)
        if not any(r.get("t") == "live" and r.get("k") == op[1] for r in ctx.undo):
            ctx.undo.insert(0, {"t": "live", "k": op[1]})  # під час відкату виконається останнім


# Команда відкату, яка «не знайшла що видаляти», — не збій: значення вже таке, як до OptimaX
# (те саме правило, що й в OptimaX-Rescue.cmd: rescue.GONE_OK)
UNDO_GONE_OK = ("reg delete ", "bcdedit /deletevalue ")


def _undo_target_left(cmd: str) -> bool:
    """Команда видалення з UNDO_GONE_OK відмовила: чи лишилося те, що вона мала прибрати."""
    c = cmd.strip()
    if c.lower().startswith("reg delete "):
        return run("reg query " + re.sub(r"\s+/f$", "", c[len("reg delete "):], flags=re.I), 15, ro=True)[0] == 0
    rc, out = run("bcdedit /enum {current}", 15, ro=True)
    return rc != 0 or re.search(rf"^{re.escape(c.split()[-1])}\s", out or "", re.I | re.M) is not None


def _undo_record(rec: dict, log: Callable, deferred: set = None) -> None:
    if not valid_undo(rec):  # зіпсований чи підкинутий запис не виконуємо — він лишиться в журналі як невдалий
        raise ValueError(tr("e.undo_bad", what=str(rec)[:80]))
    t = rec["t"]
    if t == "live" and deferred is not None and rec.get("k") == "explorer":
        deferred.add("explorer")
        return
    if t in ("hidpp", "atk", "razer", "asus"):  # 7.4: миша (--dry-run — у mice)
        import mice
        mice.restore(rec, log)
        return
    if t == "nvdrs":  # 7.5: профіль драйвера NVIDIA (--dry-run — у nvdrs)
        import nvdrs
        nvdrs.restore(rec, log)
        return
    if t == "gcfg":  # 7.7: налаштування гри (--dry-run — у gamepresets)
        import gamepresets
        gamepresets.restore(rec, log)
        return
    if DRY_RUN:
        what = rec.get("p") or rec.get("n") or rec.get("c") or rec.get("st") or rec.get("k") or ""
        log(f"  [dry-run] undo {t}: {str(what)[:100]}")
        return
    if t == "reg" and rec.get("kv"):
        _undo_kv(rec)
    elif t == "reg" and rec["p"].lower().startswith(_AUDIO_KEYS) and not _reg_has("\\".join(rec["p"].split("\\")[:9])):
        return  # 7.9: Windows уже забула цей звуковий пристрій — не створювати його розділ наново
    elif t == "reg":
        if rec["old"] is None:
            reg_del_value(rec["p"], rec["n"])
            if reg_get(rec["p"], rec["n"]) is not None:  # 7.1.1: не видалилося — запис лишається в журналі
                raise RuntimeError(tr("e.reg_denied", where=f"{rec['p']}\\{rec['n']}"))
        else:
            old = _dec(rec["old"][1])
            cur = reg_get(rec["p"], rec["n"])
            # 7.6: уже точно як було (відновлення системи, ручна зміна) — писати нічого, крок виконано. Порівняння
            # точне — і тип, і регістр літер (reg_matches їх не розрізняє: «SOFTWARE\…» замість «Software\…» — не те)
            if cur is not None and cur[0] == rec["old"][0] and cur[1] == old:
                return
            try:
                reg_set(rec["p"], rec["n"], old, rec["old"][0])
            except PermissionError:
                # 7.6: Windows захищає цей розділ (WinError 5 навіть від адміністратора) — кажемо зрозуміло, а не
                # «PermissionError»; запис лишається в журналі, як і будь-який невдалий крок
                raise RuntimeError(tr("e.reg_denied", where=f"{rec['p']}\\{rec['n']}")) from None
    elif t == "svc":
        rc, out = run(["sc", "config", rec["n"], "start=", rec["old"]], 15, log)
        # 1060 — служби вже немає: повертати нічого. 7.9 (аудит): відмова, але режим і так початковий — теж
        if rc not in (0, 1060) and svc_get_start(rec["n"]) != rec["old"]:
            raise RuntimeError(f"sc config {rec['n']}: {first_line(out, 70) or rc}")
        if rc == 0 and rec["old"] in ("auto", "delayed-auto"):
            # 7.4: служба, яку твік зупинив, — знову запущена, а не лише «автоматично з наступного запуску Windows».
            # Не запустилась (вже працює — 1056, чи залежності) — не помилка відкату: тип запуску повернуто
            run(["sc", "start", rec["n"]], 20, log)
    # 6.14: невдалий крок — це виняток, як і для реєстру та служб. Раніше код повернення команд, задач, PowerShell
    # і живлення не перевірявся: відкат, який не спрацював, вважався виконаним, і запис зникав із журналу —
    # зміну потім не було як повернути ні з програми, ні через OptimaX-Rescue.cmd.
    elif t == "task":
        rc, out = run(["schtasks", "/Change", "/Enable", "/TN", rec["n"]], 15, log)
        if rc != 0:
            gone, _ = run(["schtasks", "/Query", "/TN", rec["n"]], 15, ro=True)
            if gone != 1:  # задача є (0) чи запит не вдався (тайм-аут) — не вважаємо, що повертати нічого
                raise RuntimeError(f"schtasks /Enable {rec['n']}: {first_line(out, 70) or rc}")
    elif plan_step(rec) and IS_WIN:  # 7.6: схеми живлення — з перевіркою, а не «як записано»
        _undo_powercfg(*plan_step(rec), log)
    elif t == "cmd" and onedrive_legacy(rec):
        rc, out = ps(ONEDRIVE_UNDO_PS, 1800, log)  # 7.8 (аудит): старий запис «winget install» — справжнім winget
        if rc != 0:
            raise RuntimeError(f"OneDrive: {first_line(out, 70) or rc}")
    elif t == "cmd":
        rc, out = run(rec["c"], 1800, log)
        # 6.17: тайм-аут — не «вже немає». 7.9 (аудит): і відмова (доступ заборонено) — теж: перевіряємо, чи значення
        # справді зникло, а не лише те, що команда відмовила
        gone_ok = (rc not in (0, 3010, TIMEOUT_RC) and rec["c"].lower().startswith(UNDO_GONE_OK)
                   and not _undo_target_left(rec["c"]))
        if rc not in (0, 3010) and not gone_ok:
            raise RuntimeError(f"{rec['c'][:60]}: {first_line(out, 70) or rc}")
    elif t == "ps":
        code = rec["c"]
        if not code.strip() or code.lstrip().startswith("#"):  # порожній крок (запис режиму перегляду)
            return
        # 7.8 (аудит): повернення OneDrive (winget завантажує й ставить) — до 30 хв, як і старий запис «cmd»
        rc, out = ps(code, 1800 if code == ONEDRIVE_UNDO_PS else 120, log)
        if rc != 0:
            raise RuntimeError(f"PowerShell: {first_line(out, 70) or rc}")
    elif t == "pw":
        if rec.get("old") is None:
            return
        verb = "-setdcvalueindex" if rec.get("m") == "dc" else "-setacvalueindex"
        rc, out = run(["powercfg", verb, rec["g"], rec["s"], rec["st"], str(rec["old"])], 10, log)
        if rc != 0:
            # 7.5.1: схеми, у якій змінювали параметр, уже немає (видалили «Максимальну продуктивність», скинули схеми)
            # — разом із нею зник і параметр: повертати нема чого, запис не має «висіти» в журналі назавжди
            if IS_WIN and not DRY_RUN and rec["g"].lower() not in {g for g, _n in list_schemes()} and list_schemes():
                log(tr("e.pw_gone"))
                return
            raise RuntimeError(f"powercfg {rec['st']}: {first_line(out, 70) or rc}")
        if active_scheme() == rec["g"]:
            run(["powercfg", "-setactive", rec["g"]], 10, log)
    elif t == "live":
        live_refresh(rec["k"], log)
    elif t == "file":
        _undo_file(rec, log)


def kv_restored(cur, rec: dict):
    """Що записати після відкату одного параметра KV: рядок або None (значення прибрати, якщо його не було до
    OptimaX і в ньому не лишилося нічого чужого). cur — поточний рядок."""
    s = kv_set(cur if isinstance(cur, str) else "", rec["kv"], rec.get("kvold"))
    if not s and rec.get("old") is None:
        return None
    return s


def kv_show(v) -> str:
    """7.5.3: рядок KV для журналу — один рядок, обрізаний (його пише будь-яка програма користувача)."""
    if v is None:
        return "—"
    v = str(v).replace("\r", " ").replace("\n", " ")
    return v if len(v) <= 100 else v[:100] + "…"


def _undo_kv(rec: dict) -> None:
    cur = reg_get(rec["p"], rec["n"])
    new = kv_restored(cur[1] if cur is not None else "", rec)
    if new is None:
        reg_del_value(rec["p"], rec["n"])
    else:
        reg_set(rec["p"], rec["n"], new, "sz")
    # 7.5.3: перевіряємо справжній результат, як і для звичайного запису: інакше відкат «вдавався», а параметр
    # лишався (рядок тут же переписала Windows / інша програма) — і пошук порівнював не той стан
    now = reg_get(rec["p"], rec["n"])
    got = kv_get(now[1], rec["kv"]) if now is not None and isinstance(now[1], str) else None
    if str(got or "").lower() != str(rec.get("kvold") or "").lower():
        raise RuntimeError(tr("e.kv_undo", param=rec["kv"], want=rec.get("kvold") or "—",
                              now=kv_show(now[1] if now is not None else None)))


def _undo_file(rec: dict, log: Callable) -> None:
    path, bak = rec["p"], rec.get("bak")
    if SF.system_target(path):  # 6.17: OptimaX кладе файли лише в папки ігор — системний шлях означає підкинутий запис
        raise ValueError(tr("e.undo_bad", what=path[:80]))
    if _has_link(os.path.dirname(path)):  # 7.1.1: папку гри відтоді підмінили посиланням — за ним не йдемо
        raise RuntimeError(tr("e.file_link", path=path))
    tmp = path + ".optimax-tmp"
    if os.path.lexists(tmp):
        os.remove(tmp)
    if os.path.exists(path):
        if rec.get("sha") and file_sha256(path) != rec["sha"]:
            # файл уже не наш: гра оновилася й поклала свій. Його не чіпаємо, а відкладена нами стара версія файлу
            # гри більше не потрібна — прибираємо, щоб не лишалася в папці гри без жодного запису
            log(tr("e.file_changed", path=path))
            if bak and os.path.exists(bak):
                os.remove(bak)
            return
        os.remove(path)  # гра запущена й тримає бібліотеку — помилка, запис лишиться в журналі до наступної спроби
    if bak and os.path.exists(bak):
        os.replace(bak, path)


def _rollback(records: list, log: Callable, deferred: set = None) -> list:
    """Виконує записи відкату від останнього до першого. -> записи, які повернути не вдалося (у початковому порядку)."""
    failed = []
    for rec in reversed(list(records)):
        if foreign(rec) and not DRY_RUN:
            if not any(foreign(r) for r in failed):
                import i18n
                log(OTHER_ACCOUNT[i18n.LANG != "uk"])
            failed.append(rec)
            continue
        try:
            _undo_record(rec, log, deferred)
        except Exception as e:
            log(f"  ⚠ {type(e).__name__}: {e}")
            failed.append(rec)
    return list(reversed(failed))


def _undo_target(rec: dict):
    """Що змінює запис відкату: параметр реєстру, служба, параметр живлення чи (7.9, аудит 2) активна схема — вона одна
    на всіх: «Максимальний план», «Еко» і профіль гри. None — інші типи (не порівнюємо)."""
    t = rec.get("t")
    step = plan_step(rec)
    if step:
        return ("plan",) if step[0] == "setactive" else None
    keys = {"reg": ("p", "n", "kv"), "svc": ("n",), "pw": ("g", "s", "st", "m")}.get(t)
    return (t,) + tuple(str(rec.get(k) or "").lower() for k in keys) if keys and valid_undo(rec) else None


def _heir_of(rec: dict, key: tuple, undo: list):
    """Запис новішої зміни (undo) про те саме значення, у який передано початкове з rec, або None. Рядок із кількома
    параметрами одні зміни пишуть цілим (журнали 7.8), інші — одним параметром (kv): це теж те саме значення."""
    for r in undo:
        k = _undo_target(r)
        if r.get("sid") and rec.get("sid") and r["sid"] != rec["sid"]:
            continue  # той самий параметр HKCU, але іншого облікового запису Windows
        if k == key == ("plan",):  # перший запис — він виконається останнім
            r.clear()
            r.update(rec)
            return r
        if k == key:
            r.update({f: rec[f] for f in ("old", "kvold") if f in rec})
            return r
        if not k or k[0] != "reg" or k[:3] != key[:3] or "" not in (k[3], key[3]):
            continue
        if k[3]:  # старіша писала весь рядок, новіша — параметр
            r["kvold"] = kv_get((rec["old"] or [1, ""])[1], r["kv"])
            r["old"] = rec["old"]
        else:
            s = kv_restored((r["old"] or [1, ""])[1], rec)
            r["old"] = None if s is None else [1, s]
        return r
    return None


def _hand_over(tid: str, records: list, journal: Journal = None) -> list:
    """7.9 (аудит): те саме значення змінила й новіша зміна, а відкочують старішу. Раніше старіша повертала початкове
    значення (новіша мовчки переставала діяти), а відкат новішої записував своє «було» — проміжне значення OptimaX, і
    воно лишалося назавжди без запису в журналі. Тепер початкове значення переходить до найближчої новішої зміни, а
    система не змінюється. Закріплення схеми (LOCK_KEY) ще й повертаємо одразу: інакше Windows і далі тримала б
    схему; так само — коли старішу застосували ще раз після новішої: у системі зараз її значення.
    -> записи, які треба виконати."""
    j = journal or JOURNAL
    order = j.newest_first()
    newer = order[:order.index(tid)][::-1] if tid in order else []

    def last(entry: dict):
        return entry.get("last") or entry.get("ts") or 0
    left, moved = [], {}
    holder = next((o for o in newer if any(_undo_target(r) == ("plan",) for r in j.get(o)["undo"])), None)
    for rec in records:
        key = _undo_target(rec)
        step = plan_step(rec) if holder else None
        if step and step[0] == "delete" and step[1] == active_scheme():
            # 7.9 (аудит 2): нашу схему зараз тримає новіша зміна — видалить її та, хто з неї піде останнім
            j.replace_undo(holder, [rec] + j.get(holder)["undo"], partial=False)
            continue
        if rec.get("kv") and rec.get("old") is None:
            # рядка до OptimaX не було: прибрати його порожнім має той, хто відкотиться останнім
            for other in newer:
                undo = [dict(r, old=None) if r.get("kv") and
                        (r["p"], r["n"], r.get("sid")) == (rec["p"], rec["n"], rec.get("sid")) else r
                        for r in j.get(other)["undo"]]
                if undo != j.get(other)["undo"]:
                    j.replace_undo(other, undo, partial=False)
        if key in moved:  # пізніший запис того самого значення в цій зміні: початкове вже передано
            if rec.get("p") == LOCK_KEY and ("plan",) not in moved:
                left.append(rec)
            continue
        heir = None
        for other in newer if key else ():
            undo = [dict(r) for r in j.get(other)["undo"]]
            if _heir_of(rec, key, undo) is not None:
                heir = j.get(other)
                j.replace_undo(other, undo, partial=False)
                break
        if heir is None:
            left.append(rec)
            continue
        moved[key] = True
        # 7.9 (аудит 2): схема лишається за новішою зміною — і закріплення на ній теж
        if (rec.get("p") == LOCK_KEY and ("plan",) not in moved) or last(j.get(tid)) > last(heir):
            left.append(rec)
    return left


@_serial
def undo_one(tid: str, log: Callable, deferred: set = None):
    """-> True — повернуто; "partial" — частину кроків повернути не вдалося (вони лишаються в журналі, щоб
    повторити відкат пізніше або через OptimaX-Rescue.cmd); False — у журналі немає такого запису."""
    entry = JOURNAL.get(tid)
    if not entry:
        return False
    failed = _rollback(_hand_over(tid, entry["undo"]), log, deferred)
    if failed:
        JOURNAL.replace_undo(tid, failed)
    else:
        JOURNAL.pop(tid)
        if tid == "timer_resolution" and IS_WIN and not DRY_RUN:
            import features as F
            if not F.timer_held_by_tweak():  # 7.9 (аудит): відкочено — OptimaX більше не тримає 0.5 мс до свого закриття
                set_timer_resolution(False)
    if JOURNAL.save_error:  # 6.14: відкат зроблено, але журнал на диску лишився старим — кажемо про це
        log(tr("e.journal_stale", err=JOURNAL.save_error))
    return "partial" if failed else True


# ───────────────────────── Explorer і миттєве застосування ─────────────────────────
def explorer_start(log=None) -> None:
    if DRY_RUN:
        return
    for _ in range(8):  # Windows сама перезапускає оболонку за секунду-дві
        time.sleep(0.5)
        _, out = run('tasklist /fi "imagename eq explorer.exe" /nh', 8, ro=True)
        if "explorer.exe" in out.lower():
            return
    # 7.1.1: за повним шляхом (за самим ім'ям Windows шукає й у папці OptimaX.exe та поточній) і зі звичайними
    # правами користувача — оболонка, запущена з правами адміністратора, передавала б їх усьому, що з неї відкрито
    exe = SF.explorer_exe()
    if not start_as_user(exe, log=log) and log:
        # 7.8 (аудит): без запасного запуску з правами адміністратора — така оболонка передала б їх усьому, що з неї
        # відкрито. Провідник зазвичай перезапускає сама Windows (AutoRestartShell); ні — кажемо, як запустити.
        log(tr("v78a.explorer_manual"))


def _explorer_paused() -> shellrestart.Paused:
    return shellrestart.Paused([p for p, n in processes() if (n or "").lower() == "explorer.exe"])


def _explorer_back(p: shellrestart.Paused, log=None) -> None:
    """Після shellrestart.Paused: Провідник працює — або його запускаємо, або кажемо, що він не закрився."""
    if not p.ok and log:
        log(tr("e.explorer_busy"))
    explorer_start(log)


def restart_explorer(log=None) -> None:
    """Лише на прохання людини («Перезапустити Провідник»). Після оптимізації Провідник не чіпаємо — live_refresh."""
    if DRY_RUN or not IS_WIN:
        if log:
            log("  [dry-run] explorer ↻")
        return
    with _explorer_paused() as p:
        pass
    _explorer_back(p, log)


USER_TASK = "OptimaX Launch"


def task_anywhere(name: str, log=None) -> bool:
    """7.9 (аудит): задача, яку щойно створив schtasks /Create, — без його типових обмежень. Типові: не запускати від
    батареї, зупинити, щойно ноутбук від'єднали від мережі (разом із самою OptimaX), знімати через 72 години й
    пріоритет 7 — нижчий за звичайний, а його успадковує все, що запущено із задачі. Ключів для цього в schtasks немає."""
    if not IS_WIN or DRY_RUN:
        return True
    rc, _ = ps("$ErrorActionPreference='Stop';$t=Get-ScheduledTask -TaskName " + _psq(name) + " -TaskPath '\\';"
               "$t.Settings.DisallowStartIfOnBatteries=$false;$t.Settings.StopIfGoingOnBatteries=$false;"
               "$t.Settings.ExecutionTimeLimit='PT0S';$t.Settings.Priority=5;Set-ScheduledTask -InputObject $t | Out-Null",
               30, log, stoppable=False)
    return rc == 0


def start_as_user(path: str, args: str = "", log=None) -> bool:
    """Запускає програму зі звичайними правами користувача, а не з правами адміністратора, з якими працює OptimaX
    (6.14). Одноразова задача планувальника з рівнем LIMITED: на відміну від explorer.exe <шлях>, їй можна
    передати аргументи. Задача одразу видаляється — програма, яку вона запустила, працює далі."""
    if not path or '"' in path or '"' in args:
        return False
    command = f'"{path}"' + (f" {args}" if args else "")
    rc, _ = run(["schtasks", "/Create", "/TN", USER_TASK, "/TR", command, "/SC", "ONCE", "/ST", "00:00",
                 "/RL", "LIMITED", "/IT", "/F"], 20, log)
    if rc != 0:
        return False
    task_anywhere(USER_TASK, log)  # від батареї /Run відповідав «успішно», а програма не запускалася
    rc, _ = run(["schtasks", "/Run", "/TN", USER_TASK], 20, log)
    run(["schtasks", "/Delete", "/TN", USER_TASK, "/F"], 20, log)
    return rc == 0


def _apply_syscolors() -> None:
    idx, cols = [], []
    for name, i in (("Hilight", 13), ("HilightText", 14), ("HotTrackingColor", 26)):
        v = reg_get(r"HKCU\Control Panel\Colors", name)
        if v:
            try:
                r, g, b = [int(x) for x in str(v[1]).split()[:3]]
                idx.append(i)
                cols.append(r | (g << 8) | (b << 16))
            except ValueError:
                pass
    if idx:
        ctypes.windll.user32.SetSysColors(len(idx), (ctypes.c_int * len(idx))(*idx),
                                          (ctypes.c_ulong * len(cols))(*cols))


def _apply_mouse() -> None:
    def g(n, d):
        v = reg_get(r"HKCU\Control Panel\Mouse", n)
        try:
            return int(v[1]) if v else d
        except (ValueError, TypeError):
            return d
    u = ctypes.windll.user32
    u.SystemParametersInfoW(0x0004, 0, (ctypes.c_int * 3)(g("MouseThreshold1", 6), g("MouseThreshold2", 10),
                                                         g("MouseSpeed", 1)), 3)
    u.SystemParametersInfoW(0x0071, 0, ctypes.c_void_p(g("MouseSensitivity", 10)), 3)


def _apply_keyboard() -> None:
    def g(n, d):
        v = reg_get(r"HKCU\Control Panel\Keyboard", n)
        try:
            return int(v[1]) if v else d
        except (ValueError, TypeError):
            return d
    u = ctypes.windll.user32
    u.SystemParametersInfoW(0x0017, g("KeyboardDelay", 1), None, 3)  # SPI_SETKEYBOARDDELAY
    u.SystemParametersInfoW(0x000B, g("KeyboardSpeed", 31), None, 3)  # SPI_SETKEYBOARDSPEED


def live_refresh(kind: str, log=None) -> None:
    """Застосувати зміну одразу, без виходу з системи."""
    if DRY_RUN:
        if log:
            log(f"  [dry-run] refresh: {kind}")
        return
    try:
        u = ctypes.windll.user32
        if kind == "explorer":
            # 7.9: Провідник сам не перезапускаємо. Десятки змін і одразу по них перезапуск оболонки Microsoft Defender
            # вважає атакою (Behavior:Win32/DefenseEvasion.A!ml) і блокує OptimaX; план однаково просить перезавантаження
            shellrestart.refresh()
            if log:
                log(tr("e.explorer_later"))
        elif kind == "broadcast":
            res = ctypes.c_ulong(0)
            u.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 2, 3000, ctypes.byref(res))
        elif kind == "env":  # змінні середовища користувача: Провідник і нові програми побачать їх без виходу
            res = ctypes.c_ulong(0)
            u.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 2, 3000, ctypes.byref(res))
        elif kind == "syscolor":
            _apply_syscolors()
        elif kind == "mouse":
            _apply_mouse()
        elif kind == "keyboard":
            _apply_keyboard()
        elif kind == "anim":
            cur = reg_get(r"HKCU\Control Panel\Desktop\WindowMetrics", "MinAnimate")
            on = 0 if (cur and str(cur[1]) == "0") else 1
            u.SystemParametersInfoW(0x0049, 8, (ctypes.c_uint * 2)(8, on), 3)
    except Exception as e:
        if log:
            log(f"  ⚠ refresh {kind}: {e}")


# ───────────────────────── низькорівневі помічники ─────────────────────────
class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", ctypes.c_ulong), ("HighPart", ctypes.c_long)]


class LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Luid", LUID), ("Attributes", ctypes.c_ulong)]


class TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [("PrivilegeCount", ctypes.c_ulong), ("Privileges", LUID_AND_ATTRIBUTES * 1)]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", ctypes.c_ulong),
                ("cntThreads", ctypes.c_ulong), ("th32ParentProcessID", ctypes.c_ulong),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_wchar * 260)]


def mem_status() -> MEMSTAT:
    s = MEMSTAT()
    s.dwLength = ctypes.sizeof(s)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s


_PRIV_DONE = set()
_PRIV_FAILED = set()


def enable_privilege(name: str) -> bool:
    if not IS_WIN:
        return True
    if name in _PRIV_DONE:
        return True
    k32, adv = ctypes.windll.kernel32, ctypes.windll.advapi32
    h = ctypes.c_void_p
    k32.GetCurrentProcess.restype = h
    adv.OpenProcessToken.argtypes = [h, ctypes.c_ulong, ctypes.POINTER(h)]
    adv.AdjustTokenPrivileges.argtypes = [h, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p,
                                          ctypes.c_void_p]
    if name in _PRIV_FAILED:  # 6.17: без прав адміністратора не вийде й надалі — не відкриваємо токен щосекунди
        return False
    k32.CloseHandle.argtypes = [h]
    token = h()
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x28, ctypes.byref(token)):
        _PRIV_FAILED.add(name)
        return False
    try:  # 6.17: дескриптор токена закриваємо (раніше витікав на кожен виклик, коли привілею не було)
        luid = LUID()
        if not adv.LookupPrivilegeValueW(None, name, ctypes.byref(luid)):
            _PRIV_FAILED.add(name)
            return False
        tp = TOKEN_PRIVILEGES(1, (LUID_AND_ATTRIBUTES * 1)(LUID_AND_ATTRIBUTES(luid, 2)))
        adv.AdjustTokenPrivileges(token, 0, ctypes.byref(tp), 0, None, None)
        ok = k32.GetLastError() == 0
    finally:
        k32.CloseHandle(token)
    (_PRIV_DONE if ok else _PRIV_FAILED).add(name)
    return ok


DEMO_PROCS = ["System", "explorer.exe", "OneDrive.exe", "steam.exe", "Discord.exe", "chrome.exe",
              "MicrosoftEdgeUpdate.exe", "Widgets.exe", "svchost.exe"]


MAX_PROCS = 65536


def processes() -> list:
    """-> [(pid, ім'я exe)]"""
    if not IS_WIN:
        return [(1000 + i, n) for i, n in enumerate(DEMO_PROCS)]
    return [(pid, name) for pid, _parent, name in process_tree()]


def process_tree() -> list:
    """-> [(pid, pid батька, ім'я exe)] (лише Windows)"""
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return []
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    res = []
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok and len(res) < MAX_PROCS:  # 7.6: запобіжник — зламаний знімок не має крутити цикл без кінця
        res.append((e.th32ProcessID, e.th32ParentProcessID, e.szExeFile))
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return res


def process_path(pid: int):
    if not IS_WIN:
        return None
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_wchar_p,
                                               ctypes.POINTER(ctypes.c_ulong)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_ulong(1024)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
    finally:
        k32.CloseHandle(h)
    return None


def _has_link(path: str) -> bool:
    """Посилання (junction, symlink) будь-де на шляху до папки, крім кореня диска."""
    p = os.path.abspath(path)
    while True:
        parent = os.path.dirname(p)
        if parent == p:
            return False
        if SF.is_reparse(p):
            return True
        p = parent


def clean_dir(path: str, older: int = 0) -> int:
    """Видаляє вміст папки (зайняті файли пропускає). older — лише файли, старші за стільки секунд. -> звільнено
    байтів."""
    freed = 0
    limit = time.time() - older if older else None
    if not path or not os.path.isdir(path):
        return 0
    # 6.14: шлях приходить зі змінних середовища (%TEMP%, %LOCALAPPDATA%), які користувач — і будь-яка його
    # програма — може перевизначити, а видаляємо ми з правами адміністратора. Власні дані OptimaX (журнал відкату,
    # Rescue), посилання на місці папки й корінь диска не чистимо ніколи.
    real = os.path.realpath(path)
    own = SF.data_root()
    if _has_link(path) or os.path.dirname(real) == real or (own and SF.is_under(real, os.path.realpath(own))):
        return 0
    # 7.1.1: обхід зверху вниз без заходу в посилання. os.walk(topdown=False) заходив у junction усередині папки
    # (is_symlink() для junction — False), і програма користувача могла так видалити будь-яку папку з правами
    # адміністратора: досить створити %TEMP%\x → C:\Program Files\…

    def moved(d: str) -> bool:
        # 7.8 (аудит): папку могли підмінити посиланням уже після того, як ми її записали в чергу (TOCTOU), — тоді
        # видаляли б файли там, куди веде посилання. Перевіряємо безпосередньо перед читанням і перед кожним видаленням.
        return d != path and (SF.is_reparse(d) or not SF.is_under(os.path.realpath(d), real))

    def enter(d: str, drop: bool):
        """Видалити файли папки d. -> [папка, дескриптор, підпапки, чи видаляти її саму] або None — не зайшли."""
        nonlocal freed
        try:
            # 7.9 (аудит 2): між перевіркою й видаленням лишалася мить для підміни. Тепер папку (і всі над нею) тримаємо
            # відкритою без дозволу на перейменування й видалення. Не відкрилася чи це посилання — пропускаємо
            held = SF.hold_dir(d)
        except OSError:
            return None
        subs: list = []
        try:
            entries = [] if moved(d) or (d == path and _has_link(d)) else list(os.scandir(d))
        except OSError:
            entries = []
        for e in entries:
            fp = e.path
            if SF.is_reparse(fp):
                for rm in (os.rmdir, os.remove):  # саме посилання (junction — rmdir), не те, куди воно веде
                    try:
                        rm(fp)
                        break
                    except OSError:
                        pass
                continue
            try:
                st = e.stat(follow_symlinks=False)
                if e.is_dir(follow_symlinks=False):
                    subs.append((fp, limit is None or st.st_ctime <= limit))
                    continue
                if limit is not None and max(st.st_mtime, st.st_ctime) > limit:
                    continue
                if moved(d):
                    break
                os.remove(fp)
                freed += st.st_size
            except OSError:
                pass
        return [d, held, subs, drop]
    stack = [enter(path, False)]
    try:
        while stack and stack[-1]:
            cur, held, subs, drop = stack[-1]
            if subs:
                got = enter(*subs.pop())
                if got:
                    stack.append(got)
                continue
            stack.pop()
            SF.release_dir(held)
            if drop:
                try:
                    os.rmdir(cur)
                except OSError:
                    pass
    finally:
        for f in stack:
            SF.release_dir(f and f[1])
    return freed


def _env(p: str) -> str:
    return os.path.expandvars(p)


def _user_temp() -> str:
    """Тимчасова папка користувача для очищення (7.1.1): не змінна TEMP — вона вказує на захищену папку OptimaX."""
    return SF.user_temp() or os.environ.get("TEMP", "")


def _system_drive() -> str:
    """7.1.1: системний диск ("C:") — з папки Windows (Windows API), а не зі змінної SystemDrive, яку користувач
    може перевизначити: вона потрапляла в рядок команди cmd.exe (chkdsk, defrag) з правами адміністратора."""
    d = os.path.splitdrive(SF.windows_dir())[0] if IS_WIN else ""
    return d if re.fullmatch(r"[A-Za-z]:", d or "") else "C:"


class _PowerThrottling(ctypes.Structure):
    _fields_ = [("Version", ctypes.c_ulong), ("ControlMask", ctypes.c_ulong), ("StateMask", ctypes.c_ulong)]


THROTTLE_SPEED, THROTTLE_TIMER = 0x1, 0x4  # PROCESS_POWER_THROTTLING_EXECUTION_SPEED, …_IGNORE_TIMER_RESOLUTION
_NO_THROTTLE = [0]  # чого зараз просимо Windows не робити з OptimaX: кожен виклик замінює попередній цілком


def no_throttle(what: int, on: bool = True) -> None:
    """Windows 11 пригальмовує процес, чиє вікно згорнуте чи невидиме: не гарантує точність таймера й тримає його на
    повільних ядрах, — а OptimaX зазвичай у треї. Біт у ControlMask з 0 у StateMask каже Windows цього не робити
    (SetProcessInformation, ProcessPowerThrottling)."""
    if not IS_WIN:
        return
    _NO_THROTTLE[0] = _NO_THROTTLE[0] | what if on else _NO_THROTTLE[0] & ~what
    try:
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
        st = _PowerThrottling(1, _NO_THROTTLE[0], 0)
        k32.SetProcessInformation(k32.GetCurrentProcess(), 4, ctypes.byref(st), ctypes.sizeof(st))
    except (AttributeError, OSError):  # Windows 10 до 1709 цього не знає
        pass


def set_timer_resolution(on: bool) -> bool:
    """Точність системного таймера 0.5 мс, поки процес OptimaX працює."""
    if not IS_WIN or DRY_RUN:
        return True
    if on:
        no_throttle(THROTTLE_TIMER)
    cur = ctypes.c_ulong(0)
    return ctypes.windll.ntdll.NtSetTimerResolution(5000, 1 if on else 0, ctypes.byref(cur)) == 0


def _nt_memory_command(cmd: int) -> int:
    nt = ctypes.windll.ntdll
    nt.NtSetSystemInformation.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    nt.NtSetSystemInformation.restype = ctypes.c_long
    v = ctypes.c_int(cmd)
    return nt.NtSetSystemInformation(80, ctypes.byref(v), 4)


def purge_standby() -> bool:
    """Очищення standby-списку пам'яті (як ISLC/RAMMap). Робочі набори процесів не чіпає."""
    if not IS_WIN or DRY_RUN:
        return True
    enable_privilege("SeProfileSingleProcessPrivilege")
    return _nt_memory_command(4) == 0


# ───────────────────────── складні дії ─────────────────────────
LOCK_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Power\PowerSettings"  # зміна lock_power («Закріпити схему»)
_PWR_UNDO = re.compile(r"powercfg -(setactive|delete) "
                       r"\{?([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\}?", re.I)
# записи «Еко» до 7.9: ті самі дії рядком PowerShell, повз перевірку результату й закріплення схеми
_PWR_UNDO_OLD = re.compile(_PWR_UNDO.pattern + r" 2>\$null; ?(?:exit 0|if\(\$LASTEXITCODE -ne 0\)"
                           r"\{powercfg -setactive [0-9a-f-]{36}\};exit \$LASTEXITCODE)", re.I)


def plan_step(rec: dict):
    """Запис «увімкнути / видалити схему живлення» -> (setactive | delete, GUID), інакше None."""
    rx = {"cmd": _PWR_UNDO, "ps": _PWR_UNDO_OLD}.get(rec.get("t"))
    m = rx.fullmatch(str(rec.get("c") or "").strip()) if rx else None
    return (m.group(1).lower(), m.group(2).lower()) if m else None


def follow_lock(guid: str, log=None) -> None:
    """7.6: «Закріпити схему живлення» тримає політику на схемі, активній у мить застосування. Коли OptimaX сама
    вмикає іншу схему (відкат Ultimate, розумна оптимізація), закріплення переходить на неї — інакше політика
    вказувала б на видалену схему й повертала б її. Запис lock_power у журналі однаково прибере політику цілком."""
    pol = reg_get(LOCK_KEY, "ActivePowerScheme")
    if pol and str(pol[1]).strip("{} ").lower() != guid:
        reg_set(LOCK_KEY, "ActivePowerScheme", guid, "sz")
        if log:
            log(tr("e.lock_follow", guid=guid))


def _undo_powercfg(verb: str, guid: str, log) -> None:
    """7.6: відкат «powercfg -setactive / -delete». Схеми, на яку треба повернутися, вже немає (видалили, скинули
    схеми, її прибрав попередній відкат) — «Збалансована», а не відкат, що ніколи не вдасться й тримає зміну в
    журналі (розумна оптимізація: «не вдалося відкотити чи повернути: Максимальний план живлення»). Видаляти вже
    видалену схему — нічого. Закріплену схему політика переносить на ту, що вмикаємо (follow_lock)."""
    schemes = {g for g, _n in list_schemes()}
    if verb == "delete":
        if schemes and guid not in schemes:
            log(tr("e.plan_gone"))
            return
        if active_scheme() == guid:  # видалити активну схему Windows не дасть — спершу «Збалансована»
            # 7.6: …або схема, на яку вже вказує закріплення (попередній крок відкату переніс його туди), — інакше
            # закріплення пішло б на «Збалансовану», і після перезавантаження Windows увімкнула б не ту схему
            pol = reg_get(LOCK_KEY, "ActivePowerScheme")
            locked = str(pol[1]).strip("{} ").lower() if pol else ""
            _undo_powercfg("setactive", locked if locked in schemes and locked != guid else BALANCED, log)
        rc, out = run(["powercfg", "-delete", guid], 15, log, stoppable=False)
        now = {g for g, _n in list_schemes()} if rc != 0 else set()
        if rc != 0 and (guid in now or not now):  # 7.9 (аудит 2): перелік не прочитався — не «видалено»
            raise RuntimeError(f"powercfg -delete: {first_line(out, 70) or rc}")
        return
    target = guid
    if schemes and guid not in schemes:
        target = BALANCED if BALANCED in schemes else sorted(schemes)[0]
        log(tr("e.plan_back_fallback", guid=target))
    follow_lock(target, log)
    rc, out = set_scheme(target, log)
    if rc != 0 or active_scheme() != target:
        raise RuntimeError(gp_block_msg(target) or f"powercfg -setactive: {first_line(out, 70) or rc}")


def set_scheme(guid: str, log=None):
    """7.6: powercfg -setactive, що враховує закріплення схеми політикою. Служба живлення читає політику
    ActivePowerScheme під час оновлення групових політик (і під час запуску Windows), а не щоразу з реєстру: після
    перезавантаження вона тримає закріплену тоді схему, навіть коли follow_lock уже переписав значення, і
    powercfg відповідає «Group policy override settings exist» (звіт: відкат Максимального плану в 7.6.0).
    Тоді — оновити політики комп'ютера й спробувати ще раз. -> (rc, вивід)"""
    rc, out = run(["powercfg", "-setactive", guid], 15, log, stoppable=False)
    if rc == 0 or rc == TIMEOUT_RC or not IS_WIN or DRY_RUN or active_scheme() == guid:
        return rc, out
    if reg_get(LOCK_KEY, "ActivePowerScheme") is None and "policy" not in out.lower():
        return rc, out  # не політика — оновлення політик тут не допоможе
    if log:
        log(tr("e.plan_gp_refresh"))
    run(["gpupdate", "/target:computer", "/force", "/wait:60"], 90, log, stoppable=False)
    for _ in range(3):
        if active_scheme() == guid:  # закріплену схему служба ввімкнула сама
            return 0, ""
        rc, out = run(["powercfg", "-setactive", guid], 15, log, stoppable=False)
        if rc == 0:
            return rc, out
        time.sleep(1)
    return rc, out


def scheme_locked(out: str = "") -> str:
    """7.9: GUID схеми, на якій живлення тримає групова політика («Закріпити схему живлення» в OptimaX чи чужа);
    "?" — значення в реєстрі немає, але powercfg відмовив через політику; "" — не закріплено."""
    pol = reg_get(LOCK_KEY, "ActivePowerScheme")
    if pol:
        return str(pol[1]).strip("{} ").lower() or "?"
    return "?" if "policy" in (out or "").lower() else ""


def gp_block_msg(guid: str) -> str:
    """7.6: зрозуміла причина, коли схему не дає ввімкнути закріплення політикою, — замість обрізаного рядка
    powercfg. Закріплення OptimaX уже вказує на потрібну схему — Windows увімкне її після перезавантаження, а запис
    лишається в журналі й наступний відкат його допрацює. Чужу політику (gpedit, інша програма) OptimaX не чіпає."""
    pol = reg_get(LOCK_KEY, "ActivePowerScheme")
    if pol is None:
        return tr("e.plan_gp_foreign", guid=guid)
    if str(pol[1]).strip("{} ").lower() == guid:
        return tr("e.plan_gp_reboot", guid=guid)
    return tr("e.plan_gp_other", guid=str(pol[1])[:40])


@cmd_doc("powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61; powercfg -setactive <guid>")
def f_ultimate(ctx: Ctx) -> None:
    log = ctx.log
    if DRY_RUN:
        log("  [dry-run] powercfg: Ultimate Performance")
        ctx.undo.append({"t": "cmd", "c": f"powercfg -setactive {BALANCED}"})
        return
    old = active_scheme()
    if not old:
        log(tr("e.scheme_unread"))
        ctx.fail("powercfg /getactivescheme")
        return
    made: list = []

    def before(guid: str) -> None:
        made.append({"t": "cmd", "c": f"powercfg -delete {guid}"})
        ctx.undo.append(made[0])
    new, created = ensure_ultimate(log, before=before)
    if new == HIGH_PERF:
        log(tr("e.plan_fallback"))
    # 7.1.1: записи відкату — до зміни. Створену схему прибираємо при відкаті й тоді, коли перемкнутися на неї не
    # вдалося: вона вже є в системі.
    if made and not (created and made[0]["c"].endswith(new)):
        ctx.undo.discard(made.pop())  # Windows не прийняла наш GUID — такої схеми немає
    if created and not made:
        ctx.undo.append({"t": "cmd", "c": f"powercfg -delete {new}"})
    rec = {"t": "cmd", "c": f"powercfg -setactive {old}"}
    ctx.undo.append(rec)
    pol = reg_get(LOCK_KEY, "ActivePowerScheme")
    if pol and str(pol[1]).strip("{} ").lower() != new:
        # 7.6: схему закріплено (lock_power) — закріплення на час Ultimate теж на ній; запис відкату — після запису
        # «увімкнути стару схему», тож під час відкату політика повертається першою
        exec_op(R(LOCK_KEY, "ActivePowerScheme", new, "sz"), ctx)
    rc, out = set_scheme(new, log)
    if rc != 0:
        log(tr("e.plan_fail", msg=first_line(out)))
        ctx.fail("powercfg -setactive")
        if rc != TIMEOUT_RC:
            ctx.undo.discard(rec)
        return
    log(tr("e.plan_active", guid=new))


# 7.7: повзунок «Режим живлення» (накладка на «Збалансовану»). Чужих GUID не пишемо: лише ці три й те, що було
OVERLAY_BEST = "ded574b5-45a0-4f42-8737-46345c09c238"  # «Найкраща продуктивність»
OVERLAY_DEFAULT = "00000000-0000-0000-0000-000000000000"  # «Збалансовано / Рекомендовано»
OVERLAY_SAVER = "961cc777-2547-4f9d-8174-7d86181b8a7a"  # «Краща батарея»


class _GUID(ctypes.Structure):
    _fields_ = [("b", ctypes.c_ubyte * 16)]


def overlay_scheme():
    """Діючий режим живлення (GUID у нижньому регістрі) або None — не вдалося прочитати (Windows до 1709)."""
    if not IS_WIN:
        return OVERLAY_DEFAULT
    import uuid
    g = _GUID()
    try:
        rc = ctypes.windll.powrprof.PowerGetEffectiveOverlayScheme(ctypes.byref(g))
    except (AttributeError, OSError):
        return None
    return str(uuid.UUID(bytes_le=bytes(g.b))) if rc == 0 else None


def set_overlay(guid: str) -> int:
    """-> код Windows (0 — вдалося). Діє для джерела живлення, від якого ноутбук працює зараз."""
    import uuid
    g = _GUID()
    g.b[:] = list(uuid.UUID(guid).bytes_le)
    fn = ctypes.windll.powrprof.PowerSetActiveOverlayScheme
    fn.argtypes = [_GUID]
    fn.restype = ctypes.c_ulong
    return int(fn(g))


def set_scheme_now(guid: str) -> bool:
    """Схема живлення викликом Windows, без powercfg: під час завершення сеансу нові процеси вже не запускаються."""
    if not IS_WIN or DRY_RUN or not GUID_RE.fullmatch(str(guid or "")):
        return False
    import uuid
    g = _GUID()
    g.b[:] = list(uuid.UUID(guid).bytes_le)
    fn = ctypes.windll.powrprof.PowerSetActiveScheme
    fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(_GUID)]
    fn.restype = ctypes.c_ulong
    return fn(None, ctypes.byref(g)) == 0


def active_scheme_now() -> str:
    """GUID активної схеми викликом Windows, без powercfg (див. set_scheme_now); "" — не прочиталася."""
    if not IS_WIN:
        return ""
    import uuid
    try:
        p = ctypes.c_void_p()
        fn = ctypes.windll.powrprof.PowerGetActiveScheme
        fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        fn.restype = ctypes.c_ulong
        if fn(None, ctypes.byref(p)) != 0 or not p.value:
            return ""
        guid = str(uuid.UUID(bytes_le=ctypes.string_at(p.value, 16)))
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
        free(p)
        return guid
    except (OSError, AttributeError):
        return ""


def overlay_undo_ps(guid: str) -> str:
    """Запис відкату (PowerShell): повернути режим, лише коли ноутбук від розетки — інакше Windows записала б його
    для батареї, а не туди, звідки ми його змінили; запис тоді лишається в журналі до наступної спроби."""
    if not GUID_RE.fullmatch(guid):
        raise ValueError(guid)
    return ("$c='[DllImport(\"powrprof.dll\")]public static extern uint PowerSetActiveOverlayScheme(Guid g);'\n"
            "Add-Type -Namespace OX -Name Ov -MemberDefinition $c\n"
            "Add-Type -AssemblyName System.Windows.Forms\n"
            "if([System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus -ne 'Online'){\n"
            "Write-Output 'On battery: plug in the charger and undo again'; exit 2}\n"
            f"if([OX.Ov]::PowerSetActiveOverlayScheme([guid]{_psq(guid)}) -ne 0){{exit 1}}")


def power_mode_state():
    """True — «Найкраща продуктивність», False — інший режим, None — не застосовно зараз (від батареї, схема не
    «Збалансована», режим не прочитався): повзунок діє лише на «Збалансовану» і окремо для розетки й батареї."""
    import power
    if not power.on_ac() or active_scheme() != BALANCED:
        return None
    cur = overlay_scheme()
    return None if cur is None else cur == OVERLAY_BEST


@cmd_doc("PowerSetActiveOverlayScheme(ded574b5-45a0-4f42-8737-46345c09c238)")
def f_power_mode(ctx: Ctx) -> None:
    log = ctx.log
    if DRY_RUN:
        log("  [dry-run] Power mode: Best performance")
        ctx.undo.append({"t": "ps", "c": overlay_undo_ps(OVERLAY_DEFAULT)})
        return
    import power
    if not power.on_ac():
        log(tr("e.pmode_battery"))  # змінили б режим для батареї — не те, що обіцяє зміна
        ctx.fail("power mode")
        return
    if active_scheme() != BALANCED:
        # на «Високій» / Ultimate повзунок не діє: нічого не змінено — і не «готово» (аудит 7.7)
        log(tr("e.pmode_scheme"))
        ctx.fail("power mode")
        return
    old = overlay_scheme()
    if old is None:
        log(tr("e.pmode_na"))
        ctx.fail("power mode")
        return
    if old == OVERLAY_BEST:
        return
    rec = {"t": "ps", "c": overlay_undo_ps(old)}
    ctx.undo.append(rec)  # запис відкату — до зміни
    rc = set_overlay(OVERLAY_BEST)
    if rc != 0 or overlay_scheme() != OVERLAY_BEST:
        if rc != 0:
            ctx.undo.discard(rec)
        log(tr("e.pmode_fail", rc=rc))
        ctx.fail("power mode")
        return
    log(tr("e.pmode_ok"))


f_power_mode.check = lambda live: power_mode_state()


@cmd_doc("NtSetTimerResolution(5000)")
def f_hold_timer(ctx: Ctx) -> None:
    ok = set_timer_resolution(True)
    ctx.log(tr("e.timer_ok") if ok else tr("e.timer_fail"))
    if not ok:  # 7.8 (аудит): не «готово», коли таймер не взявся
        ctx.fail("timer")


PF_APPLY = r"""
$cs = Get-CimInstance Win32_ComputerSystem
if ($cs.AutomaticManagedPagefile) { Set-CimInstance -InputObject $cs -Property @{AutomaticManagedPagefile=$false} }
$name = "$env:SystemDrive\pagefile.sys"
$pf = Get-CimInstance Win32_PageFileSetting | Where-Object { $_.Name -ieq $name }
if (-not $pf) { $pf = New-CimInstance -ClassName Win32_PageFileSetting -Property @{Name=$name} }
Set-CimInstance -InputObject $pf -Property @{InitialSize=[uint32]4096; MaximumSize=[uint32]8192}
"""
PF_UNDO = r"""
Get-CimInstance Win32_PageFileSetting | Remove-CimInstance
$cs = Get-CimInstance Win32_ComputerSystem
Set-CimInstance -InputObject $cs -Property @{AutomaticManagedPagefile=$true}
"""


@cmd_doc("Win32_PageFileSetting: InitialSize=4096, MaximumSize=8192")
def f_pagefile(ctx: Ctx) -> None:
    if DRY_RUN:
        ctx.log("  [dry-run] pagefile 4096-8192 MB")
        ctx.undo.append({"t": "ps", "c": PF_UNDO})
        return
    _, out = ps("(Get-CimInstance Win32_ComputerSystem).AutomaticManagedPagefile", 20, ro=True)
    state = out.strip().lower()
    if state != "true":
        # 6.14: файл підкачки, заданий вручну (або стан, який не вдалося прочитати), не чіпаємо. Раніше розмір усе
        # одно змінювався, а запису відкату не було: ваші значення губилися назавжди.
        ctx.log(tr("e.pf_manual") if state == "false" else
                tr("e.skipped", why=first_line(out, 60) or "?", cmd="Win32_PageFileSetting"))
        if state != "false":  # аудит 7.9: стан не прочитався — нічого не зроблено, тож не «готово»
            ctx.fail("pagefile")
        ctx.na += 1
        return
    ctx.undo.append({"t": "ps", "c": PF_UNDO})  # запис відкату — до зміни
    rc, out = ps(PF_APPLY, 45)
    if rc != 0:
        ctx.log(f"  ⚠ pagefile: {first_line(out)}")
        ctx.fail("pagefile")  # 6.17: не «готово», якщо розмір не змінився


# 7.8 (безпека): f_defender (Set-MpPreference -DisableRealtimeMonitoring $true) прибрано. Зміна «disable_defender»
# не пропонується з 6.9 (retired — apply_tweaks її не застосовує, звідки б не прийшов запит), а відкат у тих, хто
# застосував її раніше, іде з записів журналу («… $false» — у valid_undo). Код, що вимикає захист, лише лежав у
# збірці й був зайвою ознакою для антивірусів.


# 7.9: і «Обмежити Defender» прибрано: непідписана програма, що переписує налаштування антивіруса, для самого Defender —
# Behavior:Win32/DefenseEvasion. OptimaX налаштувань антивіруса більше не змінює; відкат давніх записів — з журналу.
@cmd_doc("Set-MpPreference -ScanAvgCPULoadFactor … (7.9: —)")
def f_defender_limit(ctx: Ctx) -> None:
    ctx.fail("defender limit")


# 7.8 (аудит): winget — справжній exe з пакета «Інсталятор програм» (Program Files\WindowsApps), шуканий у мить запуску.
# Голе «winget» не знаходилося (PATH OptimaX закріплено на системні папки, а псевдонім лежить у папці користувача) —
# видалення йшло лише запасним шляхом, а відкат («winget install») не спрацьовував ніколи, ні в OptimaX, ні в Rescue.
ONEDRIVE_UNDO_PS = (
    "$w=@(Get-AppxPackage -AllUsers -Name Microsoft.DesktopAppInstaller -ErrorAction SilentlyContinue | "
    "Sort-Object {[version]$_.Version} -Descending | ForEach-Object { Join-Path $_.InstallLocation 'winget.exe' } | "
    "Where-Object { Test-Path -LiteralPath $_ })[0]; if(-not $w){exit 9009}; "
    "& $w install -e --id Microsoft.OneDrive --silent --accept-package-agreements --accept-source-agreements; "
    "exit $LASTEXITCODE")


def onedrive_legacy(rec: dict) -> bool:
    """Запис відкату OneDrive до 7.8: «winget install … Microsoft.OneDrive» — голе winget не знаходилося ніколи."""
    c = str(rec.get("c") or "").strip().lower()
    return rec.get("t") == "cmd" and c.startswith("winget install") and "microsoft.onedrive" in c


USF_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
# Робочий стіл, Документи, Зображення, Музика, Відео, Завантаження
KNOWN_FOLDERS = ("Desktop", "Personal", "My Pictures", "My Music", "My Video", "{374DE290-123F-4565-9164-39C4925E467B}")


def onedrive_folders() -> list:
    """7.8 (аудит): папки користувача, які Windows перенесла в OneDrive («Резервне копіювання папок»). Видалити OneDrive
    й вимкнути синхронізацію тоді — Робочий стіл і Документи вказують у папку, де файли «лише в хмарі» стають
    недоступні, а нові більше не зберігаються в хмару."""
    out = []
    for name in KNOWN_FOLDERS:
        v = reg_get(USF_KEY, name)
        if v and isinstance(v[1], str) and re.search(r"[\\/]onedrive\b", v[1], re.I):
            out.append(name)
    return out


@cmd_doc("winget uninstall Microsoft.OneDrive / OneDriveSetup.exe /uninstall")
def f_onedrive(ctx: Ctx) -> None:
    log = ctx.log
    moved = onedrive_folders() if IS_WIN else []
    if moved:  # виняток до будь-якої зміни: решта кроків твіку (вимкнення синхронізації) теж не виконується
        log(tr("e.od_folders"))
        raise RuntimeError("OneDrive: " + ", ".join(moved))
    run("taskkill /f /im OneDrive.exe", 8, log)
    if not DRY_RUN:
        time.sleep(1)
    # 7.1.1: запис відкату — до видалення (тайм-аут чи аварія посередині інакше лишали OneDrive без запису); прибираємо
    # його, лише якщо жоден спосіб видалення точно не спрацював — і тоді результат «частково», а не «готово»
    rec = {"t": "ps", "c": ONEDRIVE_UNDO_PS}
    ctx.undo.append(rec)
    import apps as AP
    wg = AP.winget_path() if IS_WIN and not DRY_RUN else "winget"
    rc = 9009
    if wg:
        rc, _ = run([wg, "uninstall", "--id", "Microsoft.OneDrive", "--silent", "--accept-source-agreements"], 120,
                    log, stoppable=False)
    codes = [rc]
    if rc == 0:
        log(tr("e.od_winget"))
    else:
        log(tr("e.od_classic"))
        for exe in (r"%SystemRoot%\SysWOW64\OneDriveSetup.exe", r"%SystemRoot%\System32\OneDriveSetup.exe"):
            codes.append(run(f'"{exe}" /uninstall', 60, log, stoppable=False)[0])
        ps("Get-AppxPackage *OneDrive* | Remove-AppxPackage -ErrorAction SilentlyContinue", 90, log, stoppable=False)
    if 0 not in codes:
        ctx.fail("onedrive uninstall")
        if TIMEOUT_RC not in codes:
            ctx.undo.discard(rec)


# Лише служби Windows, без яких система й залізо точно працюють. Версія 6.3 додавала сюди ще всі служби з
# автозапуском, які не працювали в мить застосування. На ноутбуках серед них бувають службові програми виробника
# (клавіатура, клавіші Fn, тачпад), і після перезавантаження ті переставали працювати. SharedAccess (спільний доступ
# до інтернету) теж прибрано: без нього не працює мобільна точка доступу.
FORCE_OFF = ["WMPNetworkSvc", "RemoteRegistry", "Fax", "WerSvc", "PcaSvc", "wercplsupport", "MapsBroker", "lfsvc",
             "RetailDemo", "TrkWks", "WalletService", "PhoneSvc", "SmsRouter"]
# DiagTrack і dmwappushservice до 6.9 вимикав і цей пакет, і disable_telemetry; тепер — лише disable_telemetry.
# Записи журналу старіших версій про них — не шкідливі, тож виправлення старих змін (LEGACY_FIXES) їх не чіпає.
FORCE_OFF_HISTORY = FORCE_OFF + ["DiagTrack", "dmwappushservice"]


@cmd_doc("sc config " + " ".join(FORCE_OFF) + " start= disabled")
def f_services(ctx: Ctx) -> None:
    for name in FORCE_OFF:
        exec_op(S(name, "disabled"), ctx)


# Зміни, які робили старіші версії і які тепер вважаються шкідливими: (твік, чи цей запис журналу треба відкотити).
LEGACY_FIXES = [
    # 6.3: службові програми виробника ноутбука (клавіатура, Fn, тачпад), SharedAccess (мобільна точка доступу)
    ("disable_services", lambda u: u.get("t") == "svc" and u.get("n") not in FORCE_OFF_HISTORY),
    # до 6.3.2: очищення файлу підкачки під час кожного вимкнення — вимкнення й перезавантаження ставали повільними
    ("optimize_pagefile", lambda u: u.get("t") == "reg" and u.get("n") == "ClearPageFileAtShutdown"),
    # до 6.3.2: завдання, яке налаштовує мобільний інтернет (LTE) на ноутбуках
    ("disable_spy_tasks", lambda u: u.get("t") == "task" and str(u.get("n", "")).endswith("\\Provisioning\\Cellular")),
]


def legacy_to_repair() -> list:
    """-> [(id твіку, запис журналу)], які треба повернути до початкового стану."""
    out = []
    for tid, bad in LEGACY_FIXES:
        rec = JOURNAL.get(tid) or {}
        out += [(tid, u) for u in rec.get("undo", []) if bad(u)]
    return out


@_serial
def repair_legacy(log: Callable) -> dict:
    """Повертає ці записи до початкового стану з журналу і прибирає їх із нього — решта змін користувача лишається."""
    todo, done = legacy_to_repair(), []
    for tid, u in todo:
        log(f"  · {tid}: {u.get('n') or u.get('p')} → {u.get('old', '')}")
        try:
            _undo_record(u, log)
            done.append((tid, u))
        except Exception as e:  # не вдалося — запис лишається в журналі, спробуємо під час наступного запуску
            log(f"  ⚠ {type(e).__name__}: {e}")
    todo = done
    with JOURNAL.lock:
        for tid in {t for t, _ in todo}:
            rec = JOURNAL.get(tid)
            if rec is None:
                continue
            rec["undo"] = [u for u in rec.get("undo", []) if all(u is not b for t, b in todo if t == tid)]
            if rec["undo"]:
                JOURNAL._save()
            else:
                JOURNAL.pop(tid)
    return {"ok": True, "n": len(todo)}


TCP_IFACES = r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"


@cmd_doc(r"Tcpip\Parameters\Interfaces\<GUID>: TcpAckFrequency=1, TCPNoDelay=1, TcpDelAckTicks=0")
def dyn_nagle(ctx: Ctx):
    guids = reg_subkeys(TCP_IFACES) if IS_WIN else ["{interface-guid}"]
    ctx.log(tr("e.ifaces", n=len(guids)))
    ops = []
    for g in guids:
        for n, v in (("TcpAckFrequency", 1), ("TCPNoDelay", 1), ("TcpDelAckTicks", 0)):
            ops.append(R(TCP_IFACES + "\\" + g, n, v))
    return ops


GPU_CLASS = r"HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
ENUM_ROOT = r"HKLM\SYSTEM\CurrentControlSet\Enum"
MSI_SUB = r"Device Parameters\Interrupt Management\MessageSignaledInterruptProperties"


def msi_key(instance_id: str) -> str:
    return f"{ENUM_ROOT}\\{instance_id}\\{MSI_SUB}"


def pnp_devices(classes=("Display",), ctx=None) -> list:
    """Присутні PCI-пристрої: [{'id', 'name', 'cls'}]. Лише читання. ctx — зміна, для якої читаємо: 7.9 (аудит): запит
    не вдався — це «не вдалося», а не «готово» без жодної дії."""
    if not IS_WIN:
        demo = {"Display": ("PCI\\VEN_10DE&DEV_2786\\4&1", "NVIDIA GeForce RTX 4070"),
                "Net": ("PCI\\VEN_8086&DEV_15F3\\3&2", "Intel(R) Ethernet Controller I225-V"),
                "USB": ("PCI\\VEN_8086&DEV_7AE0\\3&3", "Intel(R) USB 3.20 eXtensible Host Controller"),
                "SCSIAdapter": ("PCI\\VEN_144D&DEV_A80A\\4&4", "Standard NVM Express Controller"),
                "MEDIA": ("PCI\\VEN_10DE&DEV_22BC\\4&5", "NVIDIA High Definition Audio")}
        return [{"id": demo[c][0], "name": demo[c][1], "cls": c} for c in classes if c in demo]
    cls = ",".join(f"'{c}'" for c in classes)
    rc, out = ps(f"Get-PnpDevice -PresentOnly -Class {cls} -ErrorAction SilentlyContinue | "
                 "Where-Object { $_.InstanceId -like 'PCI\\*' } | "
                 "Select-Object @{n='id';e={$_.InstanceId}}, @{n='name';e={$_.FriendlyName}}, "
                 "@{n='cls';e={$_.Class}} | ConvertTo-Json -Compress", 40, ro=True)
    data = parse_json_out(out)
    if ctx is not None and data is None and rc != 0:  # 7.9 (аудит 2): і код помилки, а не лише тайм-аут
        ctx.fail("Get-PnpDevice")
    return [d for d in as_list(data) if isinstance(d, dict) and d.get("id")]


@cmd_doc(r"Enum\PCI\<GPU>\...\MessageSignaledInterruptProperties: MSISupported=1")
def dyn_msi_gpu(ctx: Ctx):
    return [R(msi_key(d["id"]), "MSISupported", 1) for d in pnp_devices(("Display",), ctx)]


def _integrated_gpu(desc: str) -> bool:
    """7.5.3 (аудит): ULPS — режим дискретної Radeon; вбудованій графіці Ryzen його не вимикаємо."""
    import hardware as H
    return H.is_integrated(desc)


@cmd_doc(r"Class\{4d36e968-...}\000X: EnableUlps=0")
def dyn_amd_ulps(ctx: Ctx):
    if not IS_WIN:
        return [R(GPU_CLASS + r"\0000", "EnableUlps", 0)]
    ops = []
    for sub in reg_subkeys(GPU_CLASS):
        if not sub.isdigit():
            continue
        prov = reg_get(GPU_CLASS + "\\" + sub, "ProviderName")
        desc = reg_get(GPU_CLASS + "\\" + sub, "DriverDesc")
        text = f"{prov[1] if prov else ''} {desc[1] if desc else ''}".lower()
        if ("amd" in text or "ati " in text or "radeon" in text) and not _integrated_gpu(desc[1] if desc else ""):
            ops.append(R(GPU_CLASS + "\\" + sub, "EnableUlps", 0))
    return ops


NV_TASK_MASKS = ("NvTmRep", "NvTmMon", "NvProfileUpdater", "NvDriverUpdateCheck", "NvNodeLauncher")


@cmd_doc("NvTelemetryContainer → disabled; schtasks NvTmRep*/NvTmMon*/NvProfileUpdater* → disabled")
def dyn_nvidia_tasks(ctx: Ctx):
    if not IS_WIN:
        return [TK(r"\NvTmRep_CrashReport1_{demo}")]
    masks = tuple(m.lower() for m in NV_TASK_MASKS)
    tasks = all_tasks()
    if not tasks:  # 7.9 (аудит): у Windows завжди є задачі — список не прочитався, а не «немає що вимикати»
        ctx.fail("tasks: list unavailable")
    names = [p for p in tasks if p.rsplit("\\", 1)[-1].lower().startswith(masks)]
    return [TK(*names)] if names else []


PREFETCH_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters"


@cmd_doc("SSD, >12 GB RAM: SysMain → disabled;  HDD: SysMain → auto, EnablePrefetcher=3")
def dyn_sysmain(ctx: Ctx):
    if ctx.hw.get("ssd"):
        return [S("SysMain", "disabled")]
    return [S("SysMain", "auto"), R(PREFETCH_KEY, "EnablePrefetcher", 3)]


DX_PREF = r"HKCU\Software\Microsoft\DirectX\UserGpuPreferences"
DX_GLOBAL = "DirectXUserGlobalSettings"  # спільний рядок «ключ=значення;» для кількох оптимізацій (KV)


NIC_KEYWORDS = ("*EEE", "EEELinkAdvertisement", "AdvancedEEE", "EnableGreenEthernet", "GreenEthernet",
                "PowerSavingMode", "ULPMode", "*SelectiveSuspend")


def _psq(s: str) -> str:
    return SF.psq(s)  # 7.1.1: і типографські лапки ‘ ’ ‚ ‛, які PowerShell теж вважає одинарними


def _nic_plan_lines(plan: list, undo: bool) -> list:
    """Команди за планом змін адаптерів: undo=False — нові значення, True — попередні. Адаптер шукаємо за описом
    (InterfaceDescription): ім'я «Ethernet» після перевстановлення драйвера стає «Ethernet 2», а опис — ні. Якщо
    адаптера вже немає, повертати нічого; інакше помилка — це помилка (запис лишиться для повторної спроби)."""
    out = []
    for s in plan:
        if not isinstance(s, dict) or not s.get("k") or not s.get("d"):
            continue
        val = s["v"] if undo else s["to"]
        if s["k"] == "__pm":
            cmd = (f"Set-NetAdapterPowerManagement -InterfaceDescription {_psq(s['d'])} "
                   f"-AllowComputerToTurnOffDevice {_psq(val)} -NoRestart")
        else:
            cmd = (f"Set-NetAdapterAdvancedProperty -InterfaceDescription {_psq(s['d'])} "
                   f"-RegistryKeyword {_psq(s['k'])} -RegistryValue {_psq(val)} -NoRestart")
        if undo:
            out.append(f"if (Get-NetAdapter -InterfaceDescription {_psq(s['d'])} -ErrorAction SilentlyContinue) "
                       f"{{ {cmd} -ErrorAction Stop }}")
        else:
            out.append(cmd + " -ErrorAction SilentlyContinue")
    return out


def _nic_run(ctx: Ctx, read_script: str, dry_note: str) -> None:
    """6.17: спершу лише читання — що й на що зміниться; запис відкату йде в журнал (WAL) до зміни; потім окремий
    скрипт змін, який «Зупинити» не обриває на півдорозі. Раніше старі значення збиралися тим самим скриптом, що
    й змінював, тож тайм-аут чи аварія лишали змінені адаптери без запису."""
    if DRY_RUN:
        ps(read_script, 60, ctx.log)
        ctx.undo.append({"t": "ps", "c": dry_note})
        return
    rc, out = ps(read_script, 60, ro=True)
    plan = [s for s in as_list(parse_json_out(out)) if isinstance(s, dict) and s.get("k") and s.get("d")]
    if not plan and rc != 0:  # аудит 7.9: читання не вдалося (тайм-аут, PowerShell) — це не «змінювати нічого»
        ctx.log(f"  ⚠ {first_line(out, 90) or rc}")
        ctx.fail("nic")
        return
    if not plan:
        ctx.log(tr("e.nic_done", n=0))
        ctx.na += 1
        return
    # 7.5.1: запис відкату — окремо на кожен адаптер: один спільний на дві мережеві карти з кількома властивостями
    # кожна перевищував межу рядка cmd.exe (8191 символ), і OptimaX-Rescue.cmd не міг його виконати
    by_dev: dict = {}
    for step in plan:
        by_dev.setdefault(str(step.get("d")), []).append(step)
    for steps in by_dev.values():
        ctx.undo.append({"t": "ps", "c": "; ".join(_nic_plan_lines(steps, undo=True))})
    rc, out = ps("; ".join(_nic_plan_lines(plan, undo=False)), 90, stoppable=False)
    if rc != 0:  # 7.1: чесний результат — «частково», а не «готово»
        ctx.log(f"  ⚠ {first_line(out, 90) or rc}")
        ctx.fail("nic")
        return
    ctx.log(tr("e.nic_done", n=len(plan)))


@cmd_doc("Set-NetAdapterPowerManagement -AllowComputerToTurnOffDevice Disabled; "
         "Set-NetAdapterAdvancedProperty *EEE / GreenEthernet / PowerSavingMode = 0")
def f_nic_power(ctx: Ctx) -> None:
    kws = ",".join(_psq(k) for k in NIC_KEYWORDS)
    script = (
        "$r=@(); foreach ($a in Get-NetAdapter -Physical -ErrorAction SilentlyContinue) {"
        " $pm = Get-NetAdapterPowerManagement -Name $a.Name -ErrorAction SilentlyContinue;"
        " if ($pm -and [string]$pm.AllowComputerToTurnOffDevice -notin @('Unsupported','Disabled')) {"
        "  $r += @{d=$a.InterfaceDescription; n=$a.Name; k='__pm'; v=[string]$pm.AllowComputerToTurnOffDevice;"
        " to='Disabled'} }"
        f" foreach ($kw in @({kws})) {{"
        "  $p = Get-NetAdapterAdvancedProperty -Name $a.Name -RegistryKeyword $kw -ErrorAction SilentlyContinue;"
        "  if ($p -and ($p.RegistryValue -join ',') -ne '0') {"
        "   $r += @{d=$a.InterfaceDescription; n=$a.Name; k=$kw; v=($p.RegistryValue -join ','); to='0'} } } };"
        " $r | ConvertTo-Json -Compress")
    _nic_run(ctx, script, "# restore adapter power settings")


WIFI_FILTER = ("$_.NdisPhysicalMedium -eq 9 -or $_.InterfaceDescription -match "
               "'Wi-?Fi|Wireless|WLAN|802\\.11|Killer.*AX|Centrino'")
# 7.0.1: частина Realtek 2.5G та USB-адаптерів віддає NdisPhysicalMedium = 0 (не вказано) —
# тоді Ethernet видно з MediaType
ETH_FILTER = ("($_.NdisPhysicalMedium -eq 14 -or ($_.NdisPhysicalMedium -eq 0 -and $_.MediaType -eq '802.3')) -and "
              "$_.InterfaceDescription -notmatch "
              "'Wi-?Fi|Wireless|WLAN|802\\.11|TAP|VPN|Virtual|Hamachi|Radmin|Wintun|WireGuard|ZeroTier'")


def _nic_props(ctx: Ctx, media_filter: str, prop_filter: str, target: str) -> None:
    """Змінює додаткові властивості фізичних адаптерів і запам'ятовує попередні значення.
    target — PowerShell-вираз нового значення для властивості $p (порожній результат = пропустити)."""
    script = (
        "$r=@(); foreach ($a in Get-NetAdapter -Physical -ErrorAction SilentlyContinue | "
        f"Where-Object {{ {media_filter} }}) {{"
        " foreach ($p in Get-NetAdapterAdvancedProperty -Name $a.Name -AllProperties -ErrorAction SilentlyContinue |"
        f"  Where-Object {{ {prop_filter} }}) {{"
        f"  $v = {target};"
        "  if ($v -ne $null -and [string]$v -ne ($p.RegistryValue -join ',')) {"
        "   $r += @{d=$a.InterfaceDescription; n=$a.Name; k=$p.RegistryKeyword; v=($p.RegistryValue -join ',');"
        " to=[string]$v} } } }; $r | ConvertTo-Json -Compress")
    _nic_run(ctx, script, "# restore adapter properties")


@cmd_doc("Wi-Fi: Roaming Aggressiveness → найнижче значення (адаптер менше шукає інші точки доступу)")
def f_wifi_gaming(ctx: Ctx) -> None:
    _nic_props(ctx, WIFI_FILTER,
               "$_.RegistryKeyword -match 'Roam' -and $_.DisplayName -match 'Aggress|Sensitiv|Roam'",
               "($p.ValidRegistryValues | Where-Object { $_ -match '^\\d+$' } | ForEach-Object { [int]$_ } | "
               "Measure-Object -Minimum).Minimum")


@cmd_doc("Ethernet: *InterruptModeration = 0, *FlowControl = 0")
def f_eth_latency(ctx: Ctx) -> None:
    _nic_props(ctx, ETH_FILTER, "$_.RegistryKeyword -in @('*InterruptModeration','*FlowControl')",
               "$(if (-not $p.ValidRegistryValues -or $p.ValidRegistryValues -contains '0') { '0' })")


# ── 6.14: справжній стан адаптерів (а не лише журнал OptimaX) ──
# Якщо Interrupt Moderation чи Flow Control уже вимкнули вручну, «застосовано» має бути видно й без OptimaX.
NIC_STATE_PS = (
    "$r=@(); foreach ($a in Get-NetAdapter -Physical -ErrorAction SilentlyContinue) {"
    " $pm = Get-NetAdapterPowerManagement -Name $a.Name -ErrorAction SilentlyContinue;"
    " $p = @(Get-NetAdapterAdvancedProperty -Name $a.Name -AllProperties -ErrorAction SilentlyContinue | ForEach-Object {"
    "  @{k=[string]$_.RegistryKeyword; v=($_.RegistryValue -join ','); d=[string]$_.DisplayName;"
    "    valid=@($_.ValidRegistryValues | ForEach-Object { [string]$_ })} });"
    " $r += @{n=$a.Name; m=[int]$a.NdisPhysicalMedium; desc=[string]$a.InterfaceDescription; mt=[string]$a.MediaType;"
    "  up=($a.Status -eq 'Up');"
    "  pm=$(if ($pm) { [string]$pm.AllowComputerToTurnOffDevice } else { '' }); p=$p} };"
    " ConvertTo-Json -InputObject @($r) -Compress -Depth 4")
_WIFI_RE = re.compile(r"Wi-?Fi|Wireless|WLAN|802\.11|Killer.*AX|Centrino", re.I)  # як WIFI_FILTER
# 7.1: і віртуальні адаптери VPN (TAP, Hamachi, Radmin…), що кажуть про себе «802.3»
_NOT_ETH_RE = re.compile(r"Wi-?Fi|Wireless|WLAN|802\.11|TAP|VPN|Virtual|Hamachi|Radmin|Wintun|WireGuard|ZeroTier", re.I)


def nic_snapshot() -> Optional[list]:
    """Фізичні адаптери з їхніми додатковими властивостями й керуванням живленням (лише читання). None — не вдалося."""
    if not IS_WIN:
        return None
    rc, out = ps(NIC_STATE_PS, 60, ro=True)
    data = parse_json_out(out)
    if data is None:
        return None
    return [a for a in as_list(data) if isinstance(a, dict)]


def _is_eth(a: dict) -> bool:
    m = int(a.get("m") if a.get("m") is not None else -1)
    return (m == 14 or (m == 0 and a.get("mt") == "802.3")) and not _NOT_ETH_RE.search(str(a.get("desc") or ""))


def _is_wifi(a: dict) -> bool:
    return int(a.get("m") or -1) == 9 or bool(_WIFI_RE.search(str(a.get("desc") or "")))


def _props(a: dict) -> list:
    return [p for p in as_list(a.get("p")) if isinstance(p, dict)]


def eth_latency_state(nics) -> Optional[object]:
    """*InterruptModeration і *FlowControl на Ethernet уже 0? True / False / "na" (немає таких властивостей) / None."""
    if nics is None:
        return None
    seen = False
    eth = [a for a in nics if _is_eth(a)]
    # 7.0.1 (скарга: «вимкнув вручну, а OptimaX не бачить»): стан — за підключеними адаптерами; другий, невикористаний
    # порт на платі не робить твік «не застосованим»
    if any(a.get("up") for a in eth):
        eth = [a for a in eth if a.get("up")]
    for a in eth:
        for p in _props(a):
            if p.get("k") not in ("*InterruptModeration", "*FlowControl"):
                continue
            valid = [str(x) for x in as_list(p.get("valid"))]
            if valid and "0" not in valid:
                continue  # цей адаптер не вміє 0 — твік його й не чіпає
            seen = True
            if str(p.get("v")) != "0":
                return False
    return True if seen else "na"


def wifi_gaming_state(nics) -> Optional[object]:
    """Roaming Aggressiveness на Wi-Fi уже найнижча? True / False / "na" / None."""
    if nics is None:
        return None
    seen = False
    for a in nics:
        if not _is_wifi(a):
            continue
        for p in _props(a):
            if not (re.search("roam", str(p.get("k") or ""), re.I)
                    and re.search("Aggress|Sensitiv|Roam", str(p.get("d") or ""), re.I)):
                continue
            nums = [int(x) for x in as_list(p.get("valid")) if re.fullmatch(r"\d+", str(x))]
            if not nums:
                continue
            seen = True
            if str(p.get("v")) != str(min(nums)):
                return False
    return True if seen else "na"


def nic_power_state(nics) -> Optional[object]:
    """Адаптерам заборонено засинати, а енергозбереження (EEE тощо) вимкнене? True / False / "na" / None."""
    if nics is None:
        return None
    seen = False
    for a in nics:
        pm = str(a.get("pm") or "")
        if pm and pm != "Unsupported":
            seen = True
            if pm != "Disabled":
                return False
        for p in _props(a):
            if p.get("k") in NIC_KEYWORDS:
                seen = True
                if str(p.get("v")) != "0":
                    return False
    return True if seen else "na"


f_nic_power.check = lambda live: nic_power_state(live.nic())
f_wifi_gaming.check = lambda live: wifi_gaming_state(live.nic())
f_eth_latency.check = lambda live: eth_latency_state(live.nic())


@cmd_doc("Get-MMAgent: 32+ ГБ → Disable-MMAgent -MemoryCompression; до 12 ГБ → Enable-MMAgent -MemoryCompression")
def f_memory_compression(ctx: Ctx) -> None:
    ram = float(ctx.hw.get("ram_gb") or 0)
    if not ram and IS_WIN:
        try:
            ram = mem_status().ullTotalPhys / 2**30
        except Exception:
            ram = 16.0
    want = False if ram >= 30 else True if ram <= 12.5 else None
    if want is None:
        ctx.log(tr("e.mc_keep", gb=f"{ram:.0f}"))
        return
    if IS_WIN:
        _, cur = ps("(Get-MMAgent).MemoryCompression", 20, ro=True)
        if cur.strip().lower() == str(want).lower():
            ctx.log(tr("e.mc_already", state=tr("e.on" if want else "e.off")))
            return
        if cur.strip().lower() not in ("true", "false"):
            # аудит 7.9: стан не прочитався — відкат записав би вигаданий «протилежний» і міг змінити те, що було
            ctx.log(tr("e.skipped", why=first_line(cur, 60) or "?", cmd="Get-MMAgent"))
            ctx.fail("MMAgent")
            return
    verb, back = ("Enable", "Disable") if want else ("Disable", "Enable")
    rec = {"t": "ps", "c": f"{back}-MMAgent -MemoryCompression"}
    ctx.undo.append(rec)  # 6.17: запис — до зміни
    rc, _ = ps(f"{verb}-MMAgent -MemoryCompression", 40, ctx.log)
    if rc != 0 and not DRY_RUN:
        if rc != TIMEOUT_RC:  # 7.5.1: за тайм-аутом команда могла спрацювати — запис відкату лишаємо (rule 2)
            ctx.undo.discard(rec)
        ctx.fail("MMAgent")
        return
    ctx.log(tr("e.mc_set", gb=f"{ram:.0f}", state=tr("e.on" if want else "e.off")))


MMD_RENDER = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
FX_DISABLE = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},5"  # PKEY_AudioEndpoint_Disable_SysFx


@cmd_doc(r"MMDevices\Audio\Render\<пристрій>\FxProperties: {1da5d803-…},5 = 1; перезапуск Audiosrv")
def f_audio_fx(ctx: Ctx) -> None:
    log = ctx.log
    if not IS_WIN:
        log(f"  [dry-run] reg {MMD_RENDER}\\<device>\\FxProperties \\ {FX_DISABLE} = 1")
        ctx.undo.append({"t": "reg", "p": MMD_RENDER + r"\{demo}\FxProperties", "n": FX_DISABLE, "old": None})
        return
    n = denied = 0
    for dev in reg_subkeys(MMD_RENDER):
        st = reg_get(f"{MMD_RENDER}\\{dev}", "DeviceState")
        if not st or st[1] != 1:  # лише активні пристрої
            continue
        if JOURNAL.has("sound:dev:out:" + dev.strip("{}").lower()):  # 7.9: тут працює «Звук» — це вимкнуло б і його
            continue
        path = f"{MMD_RENDER}\\{dev}\\FxProperties"
        old = reg_get(path, FX_DISABLE)
        if old and old[1] == 1:
            continue
        if DRY_RUN:
            log(f"  [dry-run] reg {path} \\ {FX_DISABLE} = 1")
            n += 1
            continue
        # 7.1.1: запис відкату — до зміни; прибираємо його, лише якщо запис у реєстр точно не відбувся
        rec = {"t": "reg", "p": path, "n": FX_DISABLE, "old": None if old is None else [old[0], _enc(old[1])]}
        ctx.undo.append(rec)
        try:
            reg_set(path, FX_DISABLE, 1, "dword")
            n += 1
        except OSError:
            ctx.undo.discard(rec)
            denied += 1
    log(tr("e.audio_fx", n=n))
    if denied:
        log(tr("e.audio_denied", n=denied))
        ctx.fail("audio fx")  # 7.1.1: не «готово», якщо частину пристроїв не змінено
    if n:
        run("net stop Audiosrv /y", 30, log)
        start_service(ctx, "Audiosrv")


def _utc_iso(days: int = 0) -> str:
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wu_now() -> str:
    return _utc_iso(0)


def _wu_pause_end() -> str:
    return _utc_iso(35)


def _display_version() -> str:
    v = reg_get(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "DisplayVersion")
    if v and v[1]:
        return str(v[1])
    b = win_build()
    rid = reg_get(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "ReleaseId")
    if b < 19042 and rid and re.fullmatch(r"\d{4}", str(rid[1])):  # до 20H2 версія — лише в ReleaseId (1809, 1909, 2004)
        return str(rid[1])
    return "25H2" if b >= 26200 else "24H2" if b >= 26100 else "23H2" if b >= 22631 else "22H2"


def _product_version() -> str:
    return "Windows 11" if win_build() >= 22000 else "Windows 10"


@cmd_doc("NtSetSystemInformation: MemoryFlushModifiedList + MemoryPurgeStandbyList")
def f_memory_clean(ctx: Ctx) -> None:
    log = ctx.log
    if DRY_RUN:
        log("  [dry-run] NtSetSystemInformation(MemoryPurgeStandbyList)")
        return
    before = mem_status().ullAvailPhys
    if not enable_privilege("SeProfileSingleProcessPrivilege"):
        log(tr("e.no_priv", p="SeProfileSingleProcessPrivilege"))
    codes = [_nt_memory_command(3), _nt_memory_command(4)]
    after = mem_status().ullAvailPhys
    if all(c == 0 for c in codes):
        log(tr("e.ram_freed", a=f"{before / 2**30:.1f}", b=f"{after / 2**30:.1f}"))
    else:
        log(tr("e.nt_fail", codes=codes))
        ctx.fail("memory")  # 7.8 (аудит): пам'ять не звільнено — не «готово»


@cmd_doc("chkdsk C: /f")
def f_chkdsk(ctx: Ctx) -> None:
    drive = _system_drive()
    run(["chkdsk", drive, "/f"], 25, ctx.log, input_text="Y\n")  # 7.1.1: список, без cmd.exe
    if IS_WIN and not DRY_RUN:
        # 7.5.1: відповідь «Y» — лише англійською (німецька Windows чекає «J»): перевірку справді заплановано, якщо
        # autochk з'явився в BootExecute для цього диска; інакше — не «заплановано»
        v = reg_get(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager", "BootExecute")
        lines = [str(x).lower() for x in (v[1] if v and isinstance(v[1], (list, tuple)) else [v[1]] if v else [])]
        if not any("autochk" in x and drive.lower() in x for x in lines):
            ctx.log(tr("e.chkdsk_not"))
            ctx.fail("chkdsk")
            return
    ctx.log(tr("e.chkdsk"))


@cmd_doc("pnputil /scan-devices")
def f_clean_invalid(ctx: Ctx) -> None:
    if run("pnputil /scan-devices", 30, ctx.log)[0] != 0:  # 7.5.1: чесний результат
        ctx.fail("pnputil")


REG_JUNK = [
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\RecentDocs",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\RunMRU",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\ComDlg32\LastVisitedPidlMRU",
    r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\ComDlg32\OpenSavePidlMRU",
    r"HKCU\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\Bags",
    r"HKCU\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\BagMRU",
]


@cmd_doc("reg delete RecentDocs, RunMRU, TypedPaths, UserAssist, ComDlg32 MRU, ShellBags")
def f_clean_registry(ctx: Ctx) -> None:
    for key in REG_JUNK:
        run(f'reg delete "{key}" /f', 10, ctx.log)


@cmd_doc("TEMP, Windows\\Temp, SoftwareDistribution\\Download, Edge cache")
def f_clean_junk(ctx: Ctx) -> None:
    # Без Prefetch: Windows за ним швидше запускає програми, після видалення все стартує повільніше, доки не
    # збере його знову. Без wsreset (відкриває вікно Store) і DISM (на ноутбуці з HDD — до години): прибирання
    # WinSxS тепер окрема дія «Прибрати старі копії оновлень» у розділі «Очищення».
    log, freed = ctx.log, 0
    if DRY_RUN:
        log("  [dry-run] TEMP, Windows\\Temp, SoftwareDistribution\\Download, Edge")
        return
    for p in (_user_temp(), _env(r"%SystemRoot%\Temp")):
        freed += clean_dir(p)
    run("ie4uinit.exe -ClearIconCache", 15, log)
    log(tr("e.wu_cache"))
    for s in ("wuauserv", "bits"):
        run(f"net stop {s}", 25, log)
    freed += clean_dir(_env(r"%SystemRoot%\SoftwareDistribution\Download"))
    for s in ("wuauserv", "bits"):
        run(f"net start {s}", 25, log)
    log(tr("e.edge_cache"))
    for sub in ("Cache", "Code Cache", "GPUCache"):
        freed += clean_dir(os.path.join(os.environ.get("LOCALAPPDATA", ""),
                                        "Microsoft", "Edge", "User Data", "Default", sub))
    log(tr("e.freed_mb", mb=f"{freed / 2**20:.0f}"))


POWER_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\Power"


@cmd_doc("powercfg -h off (відкат умикає гібернацію, лише якщо вона була ввімкнена до OptimaX)")
def f_hibernation_off(ctx: Ctx) -> None:
    """Раніше відкат завжди робив «powercfg -h on» — навіть якщо гібернацію ви вимкнули самі: після відкату
    з'являвся файл hiberfil.sys на кілька гігабайтів."""
    cur = reg_get(POWER_KEY, "HibernateEnabled")
    hiberfil = os.path.join(_system_drive() + "\\", "hiberfil.sys")
    # гібернація справді ввімкнена лише тоді, коли є hiberfil.sys: на віртуальних машинах і ПК без підтримки S4
    # HibernateEnabled буває 1, а «powercfg -h on» потім не спрацює
    if (cur is not None and not cur[1]) or (IS_WIN and not os.path.exists(hiberfil)):
        ctx.log(tr("e.hib_off_already"))
        return
    # 7.1.1: запис відкату — до зміни (тайм-аут чи аварія посеред команди інакше лишали зміну без запису)
    rec = {"t": "cmd", "c": "powercfg -h on"}
    ctx.undo.append(rec)
    rc, out = run("powercfg -h off", 30, ctx.log, stoppable=False)
    if rc != 0:
        ctx.log(tr("e.skipped", why=first_line(out, 60) or tr("e.code", rc=rc), cmd="powercfg -h off"))
        ctx.fail("powercfg -h off")
        if rc != TIMEOUT_RC:
            ctx.undo.discard(rec)


def a_clean_winsxs(ctx: Ctx) -> None:
    """Старі копії оновлень Windows (WinSxS). Довго, але можна зупинити будь-коли: Windows сама обриває це
    прибирання за розкладом через годину і потім продовжує."""
    ctx.log(tr("e.winsxs"))
    if not stream("dism /online /cleanup-image /startcomponentcleanup", ctx.log, _pct_parser("DISM"), 3600):
        ctx.fail("dism")  # 7.5.1: помилка чи «Зупинити» — не «готово»


APPX_SCRIPT = r"""
$all = @(Get-AppxPackage)
foreach ($p in @({names})) {{
  $m = @($all | Where-Object {{ $_.Name -like ('*' + $p + '*') }})
  if (-not $m.Count) {{ 'MISS|' + $p; continue }}
  try {{ $m | Remove-AppxPackage -ErrorAction Stop; 'OK|' + $p }} catch {{ 'ERR|' + $p + '|' + $_.Exception.Message }}
}}
"""


def parse_appx(out: str) -> dict:
    """Вивід APPX_SCRIPT -> {пакет: ("ok" | "miss" | "err", повідомлення)}."""
    res = {}
    for ln in (out or "").splitlines():
        kind, _, rest = ln.strip().partition("|")
        if kind in ("OK", "MISS", "ERR") and rest:
            pkg, _, msg = rest.partition("|")
            res[pkg] = (kind.lower(), msg.strip())
    return res


def _appx_remove(ctx: Ctx, pkgs) -> dict:
    """Видаляє пакети одним запуском PowerShell на весь пакет змін (6.9): раніше кожен додаток — окремий PowerShell
    і окремий повільний Get-AppxPackage, тож 20 додатків на старому ПК видалялися кілька хвилин."""
    done = ctx.appx_done
    todo = [p for p in dict.fromkeys(list(ctx.appx_batch or []) + list(pkgs)) if p not in done]
    if todo and any(p in todo for p in pkgs):
        names = ", ".join(_psq(p) for p in todo)
        rc, out = ps(APPX_SCRIPT.format(names=names), min(60 + 40 * len(todo), 1800), ctx.log)
        res = parse_appx(out)
        for p in todo:
            if p in res:
                done[p] = res[p]
            elif rc == TIMEOUT_RC:
                done[p] = ("timeout", "")
    return {p: done.get(p) for p in pkgs}


def f_appx(pkgs):
    @cmd_doc("Get-AppxPackage " + ", ".join(pkgs) + " | Remove-AppxPackage")
    def _f(ctx: Ctx) -> None:
        if DRY_RUN or not IS_WIN:
            for pkg in pkgs:
                ctx.log(f"  [dry-run] Remove-AppxPackage {pkg}")
            return
        for pkg, r in _appx_remove(ctx, pkgs).items():
            kind, msg = r or ("", "")
            # 7.5.1: помилка, тайм-аут чи жодної відповіді PowerShell — не «✓ готово» (rule 4)
            if kind == "timeout":
                ctx.log(tr("e.timeout_pkg", pkg=pkg))
                ctx.fail(pkg)
            elif kind == "miss":
                ctx.log(f"  · {pkg} — {tr('e.appx_missing')}")
            elif kind == "err":
                ctx.log(f"  ⚠ {pkg}: {first_line(msg, 90)}")
                ctx.fail(pkg)
            elif kind == "ok":
                ctx.log(f"  · {pkg}")
            else:
                ctx.log(f"  ⚠ {pkg}: {tr('e.appx_no_result')}")
                ctx.fail(pkg)
    _f.appx = list(pkgs)
    _f.check = lambda live: live.appx_absent(pkgs)  # 6.14: уже видалено (вручну чи раніше) — «вже застосовано»
    return _f


# ── Microsoft Edge ──
EDGE_STUB = r"SystemApps\Microsoft.MicrosoftEdge_8wekyb3d8bbwe\MicrosoftEdge.exe"
EDGE_ARGS = ["--uninstall", "--system-level", "--force-uninstall"]  # без --delete-profile: закладки й паролі лишаються


def edge_dirs() -> list:
    return [os.path.join(d, "Microsoft", "Edge", "Application") for d in SF.program_files_dirs()]


def edge_installed():
    """True / False; None — папки програм не прочиталися чи це не Windows."""
    dirs = edge_dirs() if IS_WIN else []
    return any(os.path.isfile(os.path.join(d, "msedge.exe")) for d in dirs) if dirs else None


def edge_setups() -> list:
    """Власні інсталятори Edge (Application\\<версія>\\Installer\\setup.exe) з довіреного місця, новіші — першими."""
    out = []
    for d in edge_dirs():
        try:
            vers = [v for v in os.listdir(d) if re.fullmatch(r"\d+(\.\d+){3}", v)]
        except OSError:
            continue
        for v in sorted(vers, key=lambda x: [int(n) for n in x.split(".")], reverse=True):
            p = os.path.join(d, v, "Installer", "setup.exe")
            if os.path.isfile(p) and not SF.is_reparse(p) and SF.trusted_location(p) and SF.trusted_owner(p):
                out.append(p)
    return out


NOT_BROWSERS = ("msedge.exe", "iexplore.exe", "vmwarehostopen.exe")  # VMware Tools теж реєструється як браузер


def other_browsers() -> list:
    """Браузери, крім Edge й Internet Explorer, як їх бачить Windows («Програми за замовчуванням»). 7.9 (аудит): лише
    ті, чий exe справді є: запис лишається й після видаленого браузера, і Edge прибирався б останнім."""
    names = set()
    for root in (r"HKLM\SOFTWARE\Clients\StartMenuInternet", r"HKCU\SOFTWARE\Clients\StartMenuInternet"):
        for n in reg_subkeys(root):
            v = reg_get(rf"{root}\{n}\shell\open\command", "")
            m = re.match(r'\s*"([^"]+)"|\s*(.+?\.exe)\b', str(v[1]) if v else "", re.I)
            exe = os.path.expandvars(m.group(1) or m.group(2)) if m else ""
            if exe and os.path.basename(exe).lower() not in NOT_BROWSERS and os.path.isfile(exe):
                names.add(n)
    return sorted(names)


@cmd_doc(r"Edge\Application\<version>\Installer\setup.exe " + " ".join(EDGE_ARGS))
def f_edge(ctx: Ctx) -> None:
    """7.9: Edge — його ж інсталятором. Поза Європейською економічною зоною той відмовляє, доки не бачить exe старого
    Edge у SystemApps; порожній файл із цією назвою знімає відмову, після видалення прибираємо його. WebView2 (на ньому
    працюють інші програми) не чіпаємо. Успіх — лише коли msedge.exe справді зник, а не за кодом інсталятора."""
    log = ctx.log
    if DRY_RUN or not IS_WIN:
        log("  [dry-run] Edge setup.exe " + " ".join(EDGE_ARGS))
        return
    if edge_installed() is False:
        log(f"  · Microsoft Edge — {tr('e.appx_missing')}")
        return
    if not other_browsers():  # без жодного браузера людина не завантажить новий
        log(tr("v79.edge_only"))
        ctx.fail("Edge")
        return
    setups = edge_setups()
    if not setups:
        log(tr("v79.edge_no_setup"))
        ctx.fail("Edge")
        return
    run("taskkill /f /im msedge.exe", 10, log)
    stub = os.path.join(SF.windows_dir(), EDGE_STUB)
    made_dir = made = False
    try:
        try:
            if not os.path.isdir(os.path.dirname(stub)):
                os.mkdir(os.path.dirname(stub))
                made_dir = True
            with open(stub, "xb"):
                made = True
        except OSError as e:  # уже є або Windows не дала створити — пробуємо й так
            log(f"  · {os.path.basename(stub)}: {type(e).__name__}")
        rc, _ = run([setups[0]] + EDGE_ARGS, 300, log, stoppable=False)
    finally:
        try:
            if made:
                os.remove(stub)
            if made_dir:
                os.rmdir(os.path.dirname(stub))
        except OSError as e:
            log(f"  ⚠ {stub}: {type(e).__name__}")
    for _i in range(20):  # інсталятор дочищає файли у фоні
        if edge_installed() is False:
            log(tr("v79.edge_done"))
            return
        time.sleep(1)
    log(tr("v79.edge_left", rc=rc))
    ctx.fail("Edge")


f_edge.check = lambda live: None if edge_installed() is None else not edge_installed()


COPILOT_APP = "Microsoft.Copilot"


@cmd_doc("Get-AppxPackage Microsoft.Copilot — перевірка: нову програму Copilot політика не вимикає")
def f_copilot_app(ctx: Ctx) -> None:
    """6.14 (скарга тестерів «Copilot не вимкнувся»): на нових збірках Windows 11 Copilot — окрема програма з Microsoft
    Store, і політика TurnOffWindowsCopilot її не вимикає. Нічого не змінюємо — лише чесно кажемо, що Copilot лишився,
    і підказуємо, як його прибрати («Видалити додаток Copilot» у «Вбудованих додатках»)."""
    if DRY_RUN or not IS_WIN:
        return
    live = ctx.live or LiveState(slow=True)
    if live.appx_absent([COPILOT_APP]) is False:
        ctx.log(tr("e.copilot_app"))
        ctx.fail("copilot app")


f_copilot_app.check = lambda live: live.appx_absent([COPILOT_APP])


# ───────────────────────── каталог оптимізацій ─────────────────────────
@dataclass
class Tweak:
    id: str
    group: str
    ops: list = field(default_factory=list)
    off: list = field(default_factory=list)  # відкат за замовчуванням, якщо в журналі нічого немає
    p: str = ""  # профілі: F, M, L, T (ноутбук), O (старий ПК), X (Xeon/сервер)
    impact: str = "safe"  # safe — безпечно; medium — помірно; habits — впливає на звички
    reboot: bool = False
    relogin: bool = False
    long: bool = False
    risky: str = ""  # ключ попередження
    needs: str = ""  # ключ заліза, без якого твік недоступний
    warn_on: tuple = ()  # ключі заліза, на яких твік працює, але з попередженням
    block_on: tuple = ()  # ключі заліза, на яких твік шкодить і заблокований
    auto_off: tuple = ()  # 7.5.1: ключі заліза, на яких твік не йде в автоматичні плани (вручну — з попередженням)
    conflicts: tuple = ()
    win11: bool = False
    win10: bool = False  # лише для Windows 10 (у Windows 11 цих елементів немає)
    min_build: int = 0  # найстаріша збірка Windows 10, де цей параметр існує
    reversible: bool = True
    custom: bool = False
    # 6.9: OptimaX цю зміну більше не пропонує (ключ причини retired.<ключ>). Опис лишається, щоб ті, у кого вона
    # застосована, бачили її в експертному меню й могли відкотити до свого початкового значення.
    retired: str = ""
    _title: str = ""
    _desc: str = ""

    def __post_init__(self):
        if self.retired:
            self.p = ""  # у жоден профіль, режим чи план вона вже не потрапляє

    @property
    def title(self) -> str:
        return self._title or tweak_text(self.id)[0]

    @property
    def desc(self) -> str:
        d = self._desc or tweak_text(self.id)[1]
        if self.retired:
            d = (d + " " if d else "") + tr("retired.note", why=tr(f"retired.{self.retired}"))
        return d

    def badges(self):
        b = []
        if self.retired:
            b.append((tr("b.retired"), "bad"))
        if self.reboot:
            b.append((tr("b.reboot"), "muted"))
        if self.relogin or (not self.reboot and any(op[:2] == ("live", "explorer") for op in self.ops)):
            b.append((tr("b.relogin"), "muted"))
        if self.long:
            b.append((tr("b.long"), "muted"))
        if self.win11:
            b.append(("Windows 11", "muted"))
        if self.win10:
            b.append(("Windows 10", "muted"))
        if self.risky:
            b.append((tr(f"risk.{self.risky}"), "bad"))
        return b


TWEAKS: list = []


def tw(id_, group, ops=None, **kw) -> Tweak:
    t = Tweak(id_, group, ops or [], **kw)
    TWEAKS.append(t)
    return t


# Каталог чесно поділено на дві частини:
#   speed   — «Швидкість»: те, що можна побачити в замірах (FPS, затримка, завантаження, простій ядер);
#   comfort — «Зручність і приватність»: менше реклами, стеження й зайвого, порядок на диску. FPS від цього не росте,
#             тож обіцянка «доводимо цифрами» стосується першої частини.
# «visual» (значки, розширення, тема, Alt+Tab…) — в експертному меню: окремої сторінки «Вигляд» більше немає.
GROUP_KINDS = {
    "speed": ["perf", "gaming", "hw", "net", "laptop", "lite", "svc"],
    "comfort": ["ai", "privacy", "explorer", "visual", "wu", "audio", "system", "space", "maint", "metro"],
}
GROUP_IDS = GROUP_KINDS["speed"] + GROUP_KINDS["comfort"]


def group_kind(gid: str) -> str:
    return next((k for k, gs in GROUP_KINDS.items() if gid in gs), "comfort")

SP = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
MM = r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
PRIO = r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl"
TCPIP = r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters"
DNSC = r"HKLM\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters"
EXPL = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer"
ADV = EXPL + r"\Advanced"
PERS = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
POL = r"HKLM\SOFTWARE\Policies\Microsoft\Windows"
GCS = r"HKCU\System\GameConfigStore"
DESK = r"HKCU\Control Panel\Desktop"
USB_SUB, USB_SET = "2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"
WIFI_SUB, WIFI_SET = "19cbb8fa-5279-450e-9fac-8a3d5fedd0c1", "12bbebe6-58d6-4636-95bb-3217ef867c1a"
NONE_SUB, STANDBY_NET = "fea3413e-7e05-4911-9a71-700331f1c294", "f15576e8-98b7-4186-b944-eafa664402d9"
X3D = ("x3d_dual",)
LAP = ("laptop",)
RYZEN = ("amd_cpu",)
# 7.9: auto_off=LAP — «максимум процесора» на ноутбуці лише вручну. Процесор і відеокарта ділять живлення й
# охолодження: зайві вати процесора забираються у відеокарти (звіт 7.7.0: 385 → 219 FPS). У 7.7.1 ці зміни прибрали
# тільки з build_plan, і вони поверталися через «Ще змін: N», профіль «Ноутбук», майстер і режим гри. Правило — у
# каталозі, тож діє для кожного автоматичного шляху

# ── Продуктивність процесора і пам'яті ──
# 7.5.1: на Ryzen — не в автоматичних планах. AMD радить звичайний «Збалансований»: Precision Boost / CPPC піднімають
# частоту ядер, що працюють, за рахунок тих, що сплять. Ultimate, заборона паркування й мінімум 100% тримають усі ядра
# активними — гра отримує нижчий буст і рвані кадри (9800X3D + RTX 5070 у CS2: frametime 1.9 → 5–6 мс)
tw("ultimate_power", "perf", [F(f_ultimate)], off=[C(f"powercfg -setactive {BALANCED}")], p="FMX",
   block_on=X3D, auto_off=RYZEN + LAP, min_build=17134)
# 6.17: не в профілях — на CPU з Turbo / PBO і SMT заборона простою знижує частоту під навантаженням.
# 7.5.1: на Ryzen заблоковано — простій замість сну крутиться в циклі й забирає ресурси сусіднього потоку SMT
tw("processor_idle", "perf", [P("IDLEDISABLE", 1)], impact="medium", auto_off=LAP, block_on=X3D + RYZEN)
tw("core_parking", "perf", [P("CPMINCORES", 100), P("CPMAXCORES", 100)], p="FMX", warn_on=("hybrid",),
   block_on=X3D, auto_off=RYZEN + LAP)
tw("power_throttling", "perf", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
                                  "PowerThrottlingOff", 1), P("PROCTHROTTLEMAX", 100)], p="FMX", auto_off=LAP)
tw("turbo_aggressive", "perf", [P("PERFBOOSTMODE", 2)], p="FX", auto_off=LAP, conflicts=("cool_mode", "laptop_ac_max"))
tw("min_cpu_state", "perf", [P("PROCTHROTTLEMIN", 100)], p="X", impact="medium", auto_off=RYZEN + LAP)
tw("lock_power", "perf", [R(LOCK_KEY, "ActivePowerScheme", active_scheme, "sz")], p="FMX", block_on=LAP)
tw("cpu_scheduling", "perf", [R(PRIO, "Win32PrioritySeparation", 38)], p="FMX")
# 6.9: те саме, що cpu_scheduling + system_responsiveness разом, — дві зміни одного значення плутали відкат
tw("rt_boost", "perf", [R(SP, "SystemResponsiveness", 0), R(PRIO, "Win32PrioritySeparation", 0x26)], retired="dup",
   conflicts=("system_responsiveness",))
# 6.17: 10, а не 0 — Windows значення менше 10 замінює на 20 (стандарт), тож 0 нічого не змінював
tw("system_responsiveness", "perf", [R(SP, "SystemResponsiveness", 10), R(SP + r"\Tasks\Games", "GPU Priority", 8),
                                     R(SP + r"\Tasks\Games", "Priority", 6),
                                     R(SP + r"\Tasks\Games", "Scheduling Category", "High", "sz"),
                                     R(SP + r"\Tasks\Games", "SFIO Priority", "High", "sz")], p="FMX",
   conflicts=("rt_boost",))
# 6.9: IoPageLockLimit — параметр часів Windows XP, сучасна Windows його не читає
tw("registry_boost", "perf", [R(MM, "IoPageLockLimit", 0xFFFFFFFF), R(MM, "DisablePagingExecutive", 1)],
   reboot=True, retired="legacy")
# 6.9: лише вручну — фіксований розмір без запасу може закінчитися у важкій грі, а заміри FPS цього не покажуть
tw("optimize_pagefile", "perf", [F(f_pagefile)], reboot=True)
tw("memory_compression", "perf", [F(f_memory_compression)], p="FMTOX", reboot=True)
tw("spectre_off", "perf", [R(MM, "FeatureSettingsOverride", 3), R(MM, "FeatureSettingsOverrideMask", 3)],
   reboot=True, impact="habits", risky="security")

# ── Ігри ──
tw("gpu_hw_scheduling", "gaming", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", 2)],
   p="FM", reboot=True, min_build=19041, block_on=("mining_gpu",))
tw("game_mode_on", "gaming", [R(r"HKCU\Software\Microsoft\GameBar", "AllowAutoGameMode", 1),
                              R(r"HKCU\Software\Microsoft\GameBar", "AutoGameModeEnabled", 1)], p="FMLTOX")
tw("disable_xbox_gamebar", "gaming", [R(GCS, "GameDVR_Enabled", 0), R(POL + r"\GameDVR", "AllowGameDVR", 0),
                                      R(r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR",
                                        "AppCaptureEnabled", 0),
                                      R(r"HKCU\SOFTWARE\Microsoft\GameBar", "UseNexusForGameBarEnabled", 0),
                                      S("XblGameSave"), S("XboxNetApiSvc")], p="FMX", impact="habits",
   block_on=X3D)
tw("fso_global", "gaming", [R(GCS, "GameDVR_FSEBehaviorMode", 2), R(GCS, "GameDVR_HonorUserFSEBehaviorMode", 1),
                            R(GCS, "GameDVR_FSEBehavior", 2), R(GCS, "GameDVR_DXGIHonorFSEWindowsCompatible", 1)],
   impact="medium", block_on=("mining_display",))  # справжній повноекранний режим — лише на карті з монітором
# 7.8: fso_global — лише вручну (жодного профілю, плану чи «розумної оптимізації»): з вимкненою FSO гра виводиться
# напряму, і оверлей OptimaX поверх неї не видно, а на Windows 10 1903+ / 11 FSO дає ті самі переваги (independent
# flip) — доказу приросту немає
tw("windowed_opt", "gaming", [KV(DX_PREF, DX_GLOBAL, "SwapEffectUpgradeEnable", "1")], p="FMX", win11=True)
tw("timer_resolution", "gaming", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\kernel",
                                    "GlobalTimerResolutionRequests", 1), F(f_hold_timer)], p="FMX", reboot=True,
   win11=True)  # 6.17: GlobalTimerResolutionRequests є лише з Windows 11 / Server 2022
tw("dynamic_tick", "gaming", [C("bcdedit /set disabledynamictick yes", "bcdedit /deletevalue disabledynamictick",
                                pre=("re", "bcdedit /enum {current}", r"disabledynamictick\s+(yes|так|да)"))],
   reboot=True, impact="medium")  # 6.17: лише вручну — Microsoft: «only for debugging», замірів користі немає
tw("hpet_tsc", "gaming", [C("bcdedit /set useplatformclock true", "bcdedit /deletevalue useplatformclock"),
                          C("bcdedit /set tscsyncpolicy Enhanced", "bcdedit /deletevalue tscsyncpolicy")],
   reboot=True, impact="medium", risky="fps", retired="hpet")
tw("disable_mouse_accel", "gaming", [R(r"HKCU\Control Panel\Mouse", "MouseSpeed", "0", "sz"),
                                     R(r"HKCU\Control Panel\Mouse", "MouseThreshold1", "0", "sz"),
                                     R(r"HKCU\Control Panel\Mouse", "MouseThreshold2", "0", "sz"),
                                     R(r"HKCU\Control Panel\Mouse", "MouseSensitivity", "10", "sz"), X("mouse")],
   impact="medium")  # 6.9: не в профілях — це звичка, а не FPS (у майстрі: мета «мінімальна затримка»)
tw("vrr_windowed", "gaming", [KV(DX_PREF, DX_GLOBAL, "VRROptimizeEnable", "1")], p="FMX", win11=True)
tw("auto_hdr", "gaming", [KV(DX_PREF, DX_GLOBAL, "AutoHDREnable", "1")], win11=True, impact="medium")
KBD = r"HKCU\Control Panel\Keyboard"
tw("keyboard_fast", "gaming", [R(KBD, "KeyboardDelay", "0", "sz"), R(KBD, "KeyboardSpeed", "31", "sz"), X("keyboard")],
   off=[R(KBD, "KeyboardDelay", "1", "sz"), R(KBD, "KeyboardSpeed", "31", "sz"), X("keyboard")], p="F",
   impact="medium")

# ── Залізо і драйвери ──
tw("hybrid_cores", "hw", [P("SCHEDPOLICY", 2), P("SHORTSCHEDPOLICY", 2), P("CPMINCORES1", 100)], p="FM",
   needs="hybrid", auto_off=RYZEN + LAP)  # 7.9 (аудит 2): CPMINCORES — те саме, що core_parking: на Ryzen шкодить
tw("msi_gpu", "hw", [D(dyn_msi_gpu)], p="F", reboot=True, impact="medium")
tw("nvidia_telemetry", "hw", [S("NvTelemetryContainer"), D(dyn_nvidia_tasks),
                              R(r"HKLM\SOFTWARE\NVIDIA Corporation\NvControlPanel2\Client", "OptInOrOutPreference", 0),
                              R(r"HKLM\SOFTWARE\NVIDIA Corporation\Global\FTS", "EnableRID44231", 0),
                              R(r"HKLM\SOFTWARE\NVIDIA Corporation\Global\FTS", "EnableRID64640", 0),
                              R(r"HKLM\SOFTWARE\NVIDIA Corporation\Global\FTS", "EnableRID66610", 0)],
   p="FMLTOX", needs="nvidia")
tw("amd_ulps", "hw", [D(dyn_amd_ulps)], p="FMX", needs="amd_gpu", reboot=True,
   warn_on=LAP)  # 7.5.3 (аудит): на ноутбуці дискретна Radeon без ULPS не засинає — батарея сідає швидше
tw("disable_vbs", "hw", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard",
                           "EnableVirtualizationBasedSecurity", 0),
                         R(r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios"
                           r"\HypervisorEnforcedCodeIntegrity", "Enabled", 0)],
   reboot=True, impact="habits", risky="security",  # 6.7: лише вручну — вимикає захист ядра (Memory Integrity)
   auto_off=("ac_vbs",))  # 7.9: FACEIT і Vanguard можуть вимагати VBS / HVCI — без них гра не запуститься
tw("pcie_aspm", "hw", [P("ASPM", 0, "SUB_PCIEXPRESS")], p="FMX", auto_off=LAP)
tw("usb_suspend", "hw", [P(USB_SET, 0, USB_SUB)], p="FMTX")

# ── Мережа ──
tw("optimize_network", "net", [R(TCPIP, "TCPNoDelay", 1), R(TCPIP, "TcpAckFrequency", 1),
                               R(DNSC, "CacheHashTableBucketSize", 1), R(DNSC, "CacheHashTableSize", 384),
                               R(DNSC, "MaxCacheEntryTtlLimit", 64000), R(DNSC, "MaxSOACacheEntryTtlLimit", 301),
                               C("netsh int tcp set global autotuninglevel=normal",
                                 "netsh int tcp set global autotuninglevel=normal"),
                               C("netsh int tcp set global dca=enabled", "netsh int tcp set global dca=default"),
                               C("netsh int tcp set global ecncapability=disabled",
                                 "netsh int tcp set global ecncapability=default"),
                               C("netsh int tcp set global rss=enabled", "netsh int tcp set global rss=enabled"),
                               C("ipconfig /flushdns")], reboot=True, retired="net")
# 6.9: лише вручну — Nagle діє тільки на TCP (WoW та інші MMO), а шутери (CS2, Valorant…) працюють через UDP
tw("disable_nagle", "net", [D(dyn_nagle)])
tw("network_stack_boost", "net", [
    C("netsh int tcp set global autotuninglevel=normal", "netsh int tcp set global autotuninglevel=normal"),
    C("netsh int tcp set global rss=enabled", "netsh int tcp set global rss=enabled"),
    C("netsh int tcp set global dca=enabled", "netsh int tcp set global dca=default"),
    C("netsh int tcp set heuristics disabled", "netsh int tcp set heuristics enabled")], retired="net")
tw("network_throttling", "net", [R(SP, "NetworkThrottlingIndex", 0xFFFFFFFF)])  # 6.9: лише вручну
tw("network_packet_opt", "net", [
    C("netsh int tcp set supplemental template=internet congestionprovider=ctcp",
      "netsh int tcp set supplemental template=internet congestionprovider=default"),
    C("netsh int tcp set global ecncapability=disabled", "netsh int tcp set global ecncapability=default")],
   retired="ctcp")
tw("nic_power", "net", [F(f_nic_power), P(WIFI_SET, 0, WIFI_SUB)], p="FMTOX", reboot=True)
tw("delivery_p2p", "net", [R(POL + r"\DeliveryOptimization", "DODownloadMode", 0)], p="FMLTOX")
tw("wifi_gaming", "net", [F(f_wifi_gaming)], p="FM", needs="wifi", warn_on=LAP, reboot=True)
tw("ethernet_latency", "net", [F(f_eth_latency)], p="F", needs="ethernet", reboot=True, impact="medium")

# ── Ноутбук ──
# 7.7: повзунок «Режим живлення» Windows («Найкраща продуктивність») — накладка на «Збалансовану» схему. Виробники
# ставлять «Рекомендовано» чи «Краща батарея», і навіть від розетки ноутбук тримає нижчі ліміти процесора
tw("laptop_power_mode", "laptop", [F(f_power_mode)], p="TO", needs="battery", min_build=16299)
tw("laptop_ac_max", "laptop", [P("PERFEPP", 0), P("PERFBOOSTMODE", 2)], needs="battery", auto_off=LAP,
   conflicts=("cool_mode", "turbo_aggressive"))
tw("laptop_dc_save", "laptop", [P("PERFBOOSTMODE", 0, mode="dc"), P("PERFEPP", 80, mode="dc"),
                                P("ESBATTTHRESHOLD", 30, "SUB_ENERGYSAVER", "dc")], p="TO", needs="battery",
   conflicts=("cool_mode",))
tw("cool_mode", "laptop", [P("PERFBOOSTMODE", 0), P("PERFBOOSTMODE", 0, mode="dc"), P("SYSCOOLPOL", 1),
                           P("SYSCOOLPOL", 1, mode="dc")], impact="medium",
   conflicts=("laptop_ac_max", "turbo_aggressive", "laptop_dc_save"))
tw("standby_net_off", "laptop", [P(STANDBY_NET, 0, NONE_SUB, "dc")], p="TO", needs="modern_standby")
tw("wake_timers_off", "laptop", [P("RTCWAKE", 0, "SUB_SLEEP", "dc")], p="TO", needs="battery")
tw("s3_sleep", "laptop", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\Power", "PlatformAoAcOverride", 0)],
   off=[RD(r"HKLM\SYSTEM\CurrentControlSet\Control\Power", "PlatformAoAcOverride")], needs="modern_standby",
   reboot=True, impact="medium")

# ── Легкість для слабких і старих ПК ──
VFX = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
tw("visual_fx_perf", "lite", [R(VFX, "VisualFXSetting", 2),
                              R(DESK, "UserPreferencesMask", bytes.fromhex("9012038010000000"), "bin"),
                              R(DESK + r"\WindowMetrics", "MinAnimate", "0", "sz"), R(DESK, "FontSmoothing", "2", "sz"),
                              R(ADV, "TaskbarAnimations", 0), R(ADV, "ListviewAlphaSelect", 0),
                              R(ADV, "ListviewShadow", 0), R(r"HKCU\Software\Microsoft\Windows\DWM", "EnableAeroPeek", 0),
                              X("anim")], p="O", relogin=True, impact="habits")
tw("transparency_off", "lite", [R(PERS, "EnableTransparency", 0), X("broadcast")], p="O", impact="habits")
tw("bg_apps_off", "lite", [R(r"HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                             "GlobalUserDisabled", 1),
                           R(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search", "BackgroundAppGlobalToggle", 0),
                           R(POL + r"\AppPrivacy", "LetAppsRunInBackground", 2)], p="TO", impact="habits")
tw("widgets_off", "lite", [R(r"HKLM\SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests", 0),
                           R(POL + r"\Windows Feeds", "EnableFeeds", 0)], p="FMLTOX", relogin=True, impact="medium")
tw("edge_bg_off", "lite", [R(r"HKLM\SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled", 0),
                           R(r"HKLM\SOFTWARE\Policies\Microsoft\Edge", "BackgroundModeEnabled", 0)], p="FMLTOX")
# 7.9 (аудит): стиснення пам'яті обслуговує SysMain — без неї ПК із 8 ГБ раніше йде у файл підкачки, а
# memory_compression у тому ж плані вмикає саме стиснення
tw("sysmain_smart", "lite", [D(dyn_sysmain)], p="FMTOX", block_on=("low_ram_ssd",))
tw("defender_limit", "lite", [F(f_defender_limit)], conflicts=("disable_defender",), retired="deflimit")
tw("startup_delay", "lite", [R(EXPL + r"\Serialize", "StartupDelayInMSec", 0),
                             R(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon", "SyncForegroundPolicy",
                               0)],
   off=[RD(EXPL + r"\Serialize", "StartupDelayInMSec"),
        RD(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon", "SyncForegroundPolicy")], p="FMLTOX")
# Через реєстр, а не fsutil: fsutil пише ті самі значення, але відкат «set … 2» повертав стандартне значення,
# а не ваше (якщо ви вже вимикали це вручну, відкат умикав назад). Тепер журнал повертає точне початкове значення.
FS_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\FileSystem"
tw("ntfs_lastaccess", "lite", [R(FS_KEY, "NtfsDisableLastAccessUpdate", 1)], p="O", reboot=True)
tw("ntfs_8dot3", "lite", [R(FS_KEY, "NtfsDisable8dot3NameCreation", 1)], p="O", reboot=True)
tw("w10_news_off", "lite", [R(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Feeds", "ShellFeedsTaskbarViewMode", 2),
                            X("explorer")], p="FMLTOX", win10=True)
tw("w10_cortana_off", "lite", [R(ADV, "ShowCortanaButton", 0), R(POL + r"\Windows Search", "AllowCortana", 0),
                               X("explorer")], p="FMLTOX", win10=True)
tw("w10_ink_off", "lite", [R(r"HKLM\SOFTWARE\Policies\Microsoft\WindowsInkWorkspace", "AllowWindowsInkWorkspace", 0)],
   p="FMOX", win10=True)
tw("w10_meetnow_off", "lite", [R(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Explorer",
                                 "HideSCAMeetNow", 1), X("explorer")], p="FMLTOX", win10=True)

# ── Windows 11: AI і реклама ──
HPOL = r"HKCU\Software\Policies\Microsoft\Windows"
WAI = POL + r"\WindowsAI"
PAINT = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Paint"
EDGE = r"HKLM\SOFTWARE\Policies\Microsoft\Edge"
CDM = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
# Політика «вимкнути Copilot» (1 = вимкнено) для користувача й для всього ПК, кнопка на панелі завдань (0 = прихована).
# 6.14: f_copilot_app нічого не змінює — перевіряє, чи не лишилася нова програма Copilot, якої політика не стосується.
tw("ai_copilot", "ai", [R(HPOL + r"\WindowsCopilot", "TurnOffWindowsCopilot", 1),
                        R(POL + r"\WindowsCopilot", "TurnOffWindowsCopilot", 1), R(ADV, "ShowCopilotButton", 0),
                        F(f_copilot_app)],
   p="FMLTOX", win11=True, impact="habits")
tw("ai_recall", "ai", [R(WAI, "AllowRecallEnablement", 0), R(WAI, "DisableAIDataAnalysis", 1),
                       R(HPOL + r"\WindowsAI", "DisableAIDataAnalysis", 1),
                       C("DISM /Online /Disable-Feature /FeatureName:Recall /NoRestart",
                         "DISM /Online /Enable-Feature /FeatureName:Recall /NoRestart", 240,
                         # 7.9 (аудит): «без файлів» і «вимкнеться після перезавантаження» — теж уже вимкнено; інакше
                         # відкат УВІМКНУВ би Recall, якого до OptimaX не було
                         pre=("ps", pre_state("Get-WindowsOptionalFeature -Online -FeatureName Recall", "State"),
                              ("Disabled", "DisabledWithPayloadRemoved", "DisablePending"), "absent"))],
   p="FMLTOX", win11=True, reboot=True, impact="medium")
tw("ai_click_to_do", "ai", [R(WAI, "DisableClickToDo", 1), R(HPOL + r"\WindowsAI", "DisableClickToDo", 1)],
   p="FMLTOX", win11=True, impact="medium")
tw("ai_apps", "ai", [R(PAINT, "DisableCocreator", 1), R(PAINT, "DisableGenerativeFill", 1),
                     R(PAINT, "DisableImageCreator", 1),
                     R(r"HKLM\SOFTWARE\Policies\WindowsNotepad", "DisableAIFeatures", 1),
                     R(WAI, "DisableSettingsAgent", 1)], p="FMLTOX", win11=True, impact="medium")
tw("ai_edge", "ai", [R(EDGE, "HubsSidebarEnabled", 0), R(EDGE, "Microsoft365CopilotChatIconEnabled", 0),
                     R(EDGE, "CopilotPageContext", 0), R(EDGE, "ComposeInlineEnabled", 0)], p="FMLTOX",
   impact="medium")
tw("ads_start", "ai", [R(ADV, "Start_IrisRecommendations", 0), R(ADV, "Start_AccountNotifications", 0)],
   p="FMLTOX", win11=True)
tw("ads_tips", "ai", [R(CDM, n, 0) for n in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled",
                                             "SubscribedContent-310093Enabled", "SubscribedContent-338393Enabled",
                                             "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled",
                                             "SystemPaneSuggestionsEnabled", "SilentInstalledAppsEnabled",
                                             "SoftLandingEnabled")]
   + [R(POL + r"\CloudContent", "DisableWindowsConsumerFeatures", 1)], p="FMLTOX")
tw("ads_explorer", "ai", [R(ADV, "ShowSyncProviderNotifications", 0)], p="FMLTOX")
tw("ads_setup_nag", "ai", [R(r"HKCU\Software\Microsoft\Windows\CurrentVersion\UserProfileEngagement",
                             "ScoobeSystemSettingEnabled", 0)], p="FMLTOX")
tw("ads_lockscreen", "ai", [R(CDM, "RotatingLockScreenOverlayEnabled", 0), R(CDM, "SubscribedContent-338387Enabled", 0)],
   p="FMLTOX")
tw("search_no_bing", "ai", [R(HPOL + r"\Explorer", "DisableSearchBoxSuggestions", 1),
                            R(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0),
                            X("explorer")], p="FMLTOX", relogin=True, impact="medium")

# ── Конфіденційність ──
tw("disable_telemetry", "privacy", [R(POL + r"\DataCollection", "AllowTelemetry", 0),
                                    R(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection",
                                      "AllowTelemetry", 0), S("DiagTrack"), S("dmwappushservice"),
                                    R(r"HKCU\SOFTWARE\Microsoft\Input\TIPC", "Enabled", 0),
                                    R(r"HKLM\SOFTWARE\Policies\Microsoft\InputPersonalization",
                                      "AllowInputPersonalization", 0),
                                    R(r"HKCU\SOFTWARE\Microsoft\InputPersonalization",
                                      "RestrictImplicitTextCollection", 1),
                                    R(r"HKCU\SOFTWARE\Microsoft\InputPersonalization",
                                      "RestrictImplicitInkCollection", 1)], p="FMLTOX")
tw("disable_privacy", "privacy", [R(r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0),
                                  R(POL + r"\AdvertisingInfo", "DisabledByGroupPolicy", 1),
                                  R(r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Privacy",
                                    "TailoredExperiencesWithDiagnosticDataEnabled", 0),
                                  R(r"HKCU\SOFTWARE\Microsoft\Personalization\Settings", "AcceptedPrivacyPolicy", 0)],
   p="FMLTOX")
TELEMETRY_TASKS = [
    r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
    r"\Microsoft\Windows\Application Experience\ProgramDataUpdater",
    r"\Microsoft\Windows\Customer Experience Improvement Program\Consolidator",
    r"\Microsoft\Windows\Customer Experience Improvement Program\UsbCeip",
    r"\Microsoft\Windows\DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector",
    r"\Microsoft\Windows\Feedback\Siuf\DmClient",
    r"\Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload",
    r"\Microsoft\Windows\Windows Error Reporting\QueueReporting",
    r"\Microsoft\Windows\CloudExperienceHost\CreateObjectTask",
    r"\Microsoft\Windows\Autochk\Proxy",
    r"\Microsoft\Windows\NetTrace\GatherNetworkInfo",
    r"\Microsoft\Windows\Diagnosis\Scheduled",
    r"\Microsoft\Windows\WindowsAI\CreateSuggestionIndex",
    r"\Microsoft\Windows\Recall\AutoIndexRecall",
]
SPY_TASKS = [
    r"\Microsoft\Windows\Maps\MapsToastTask", r"\Microsoft\Windows\Maps\MapsUpdateTask",
    r"\Microsoft\Windows\Shell\FamilySafetyMonitor", r"\Microsoft\Windows\Shell\FamilySafetyRefreshTask",
    r"\Microsoft\Windows\Location\Notifications", r"\Microsoft\Windows\Location\WindowsActionDialog",
    r"\Microsoft\Windows\BrokerInfrastructure\BrokerTask",
]
tw("disable_telemetry_tasks", "privacy", [TK(*TELEMETRY_TASKS)], p="FMLTOX")
tw("disable_spy_tasks", "privacy", [TK(*SPY_TASKS)], p="FMTOX", impact="medium")

# ── Провідник і панель завдань ──
CLS86 = r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}"
BLOCKED = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Shell Extensions\Blocked"
BAGS_ALL = r"HKCU\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\Bags\AllFolders\Shell"
CTX_JUNK = ["{e2bf9676-5f8f-435c-97eb-11607a5bedf7}",  # Поділитися
            "{f81e9010-6ea4-11ce-a7ff-00aa003ca9f6}",  # Надати доступ
            "{596AB062-B4D2-4215-9F74-E9109B0A8153}",  # Відновити попередню версію
            "{7AD84985-87B4-4a16-BE58-8B72A5B390F7}",  # Передати на пристрій
            "{CB3B0003-8088-4EDE-8769-8B354AB2FF8C}"]  # Запитати Copilot
tw("classic_context", "explorer", [C(f'reg add "{CLS86}\\InprocServer32" /f /ve', f'reg delete "{CLS86}" /f',
                                     pre=("rc0", f'reg query "{CLS86}\\InprocServer32" /ve')),
                                   X("explorer")], off=[C(f'reg delete "{CLS86}" /f'), X("explorer")], win11=True,
   impact="medium")
tw("taskbar_end_task", "explorer", [R(ADV + r"\TaskbarDeveloperSettings", "TaskbarEndTask", 1)], win11=True)
tw("explorer_this_pc", "explorer", [R(ADV, "LaunchTo", 1)], impact="medium")
tw("explorer_fast_folders", "explorer", [R(BAGS_ALL, "FolderType", "NotSpecified", "sz"), X("explorer")],
   p="FMLTOX")
tw("explorer_no_gallery", "explorer", [R(r"HKCU\Software\Classes\CLSID\{e88865ea-0e1c-4e20-9aa6-edcd0212c87c}",
                                         "System.IsPinnedToNameSpaceTree", 0), X("explorer")], win11=True)
tw("explorer_no_recent", "explorer", [R(EXPL, "ShowRecent", 0), R(EXPL, "ShowFrequent", 0), X("explorer")],
   impact="medium")
tw("ctx_menu_clean", "explorer", [R(BLOCKED, c, "", "sz") for c in CTX_JUNK] + [X("explorer")], impact="medium")

# ── Оновлення Windows під контролем ──
WUPOL = POL + r"\WindowsUpdate"
WUX = r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
tw("wu_no_drivers", "wu", [R(WUPOL, "ExcludeWUDriversInQualityUpdate", 1),
                           R(r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching", "SearchOrderConfig", 0)],
   p="FMX", impact="medium")
tw("wu_no_auto_reboot", "wu", [R(WUPOL + r"\AU", "NoAutoRebootWithLoggedOnUsers", 1)], p="FMLTOX")
tw("wu_pause", "wu", [R(WUX, "PauseUpdatesExpiryTime", _wu_pause_end, "sz"),
                      R(WUX, "PauseFeatureUpdatesStartTime", _wu_now, "sz"),
                      R(WUX, "PauseFeatureUpdatesEndTime", _wu_pause_end, "sz"),
                      R(WUX, "PauseQualityUpdatesStartTime", _wu_now, "sz"),
                      R(WUX, "PauseQualityUpdatesEndTime", _wu_pause_end, "sz")], impact="habits")
tw("wu_lock_version", "wu", [R(WUPOL, "TargetReleaseVersion", 1), R(WUPOL, "ProductVersion", _product_version, "sz"),
                             R(WUPOL, "TargetReleaseVersionInfo", _display_version, "sz")], impact="medium")

# ── Звук ──
tw("audio_fx_off", "audio", [F(f_audio_fx)], p="FM", impact="medium")
tw("audio_no_ducking", "audio", [R(r"HKCU\Software\Microsoft\Multimedia\Audio", "UserDuckingPreference", 3)],
   p="FMLTOX")

# ── Система ──
DEF = r"HKLM\SOFTWARE\Policies\Microsoft\Windows Defender"
tw("disable_defender", "system", [R(DEF, "DisableAntiSpyware", 1),
                                  R(DEF + r"\Real-Time Protection", "DisableRealtimeMonitoring", 1),
                                  R(DEF + r"\Real-Time Protection", "DisableBehaviorMonitoring", 1),
                                  R(DEF + r"\Real-Time Protection", "DisableOnAccessProtection", 1),
                                  R(DEF + r"\Real-Time Protection", "DisableIOAVProtection", 1)],
   reboot=True, risky="danger", impact="habits", conflicts=("defender_limit",), retired="defender")
tw("remove_onedrive", "system", [F(f_onedrive), R(POL + r"\OneDrive", "DisableFileSyncNGSC", 1),
                                 R(POL + r"\OneDrive", "DisableLibrariesDefaultSaveToOneDrive", 1),
                                 RD(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "OneDrive"),
                                 R(r"HKCU\Software\Classes\CLSID\{018D5C66-4533-4307-9B53-224DE2ED1FE6}",
                                   "System.IsPinnedToNameSpaceTree", 0)], risky="removes", impact="habits")
tw("fast_startup_off", "system", [R(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                                    "HiberbootEnabled", 0)],
   off=[R(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power", "HiberbootEnabled", 1)], p="FMX")
PV = r"HKLM\SOFTWARE\Microsoft\Windows Photo Viewer\Capabilities"
tw("set_photo_viewer", "system", [R(PV, "ApplicationName", r"@%ProgramFiles%\Windows Photo Viewer\photoviewer.dll,-3009",
                                    "sz"),
                                  R(PV, "ApplicationDescription",
                                    r"@%ProgramFiles%\Windows Photo Viewer\photoviewer.dll,-3069", "sz"),
                                  R(r"HKLM\SOFTWARE\RegisteredApplications", "Windows Photo Viewer",
                                    r"SOFTWARE\Microsoft\Windows Photo Viewer\Capabilities", "sz")]
   + [R(PV + r"\FileAssociations", ext, "PhotoViewer.FileAssoc.Tiff", "sz")
      for ext in (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff")], p="FMLTOX")

# ── Служби ──
# 7.9: лише вручну. Ці 13 служб і так сплять (запуск на вимогу), тож FPS не дають, а їх масове повернення під час
# «Відкотити все» Microsoft Defender вважає атакою й блокує OptimaX
tw("disable_services", "svc", [F(f_services)], impact="medium")
tw("disable_search_index", "svc", [S("WSearch")], p="O", impact="habits")  # 6.9: лише для старих ПК (диск)

# ── Місце на диску ──
tw("compact_os", "space", [C("compact /compactos:always", "compact /compactos:never", 3600, pre=("fn", compactos_on))],
   p="O", long=True)
tw("hibernation_off", "space", [F(f_hibernation_off)], p="O", warn_on=LAP, impact="habits")
tw("reserved_storage_off", "space", [C("DISM /Online /Set-ReservedStorageState /State:Disabled",
                                       "DISM /Online /Set-ReservedStorageState /State:Enabled", 180,
                                       pre=("ps", pre_state("Get-WindowsReservedStorageState", "ReservedStorageState"),
                                            "Disabled", "absent"))], p="O",
   min_build=19041)

# ── Обслуговування (разові дії) ──
tw("fix_errors", "maint", [F(f_chkdsk)], reversible=False, reboot=True)
tw("clean_invalid", "maint", [F(f_clean_invalid)], reversible=False)
tw("clean_registry", "maint", [F(f_clean_registry)], reversible=False)  # 6.9: не в планах — це не прискорення
# 7.9: «Глибоке очищення» — лише дія в «Очищенні» (junk_full), не в планах: зупинка Windows Update і видалення тисяч
# тимчасових файлів одразу після десятків змін для Microsoft Defender — замітання слідів, і він блокував OptimaX

# ── Metro-додатки ──
METRO = [
    ("remove_3dbuilder", ["Microsoft.3DBuilder"]),
    ("remove_camera", ["Microsoft.WindowsCamera"]),
    ("remove_mail", ["Microsoft.windowscommunicationsapps", "Microsoft.WindowsMaps"]),
    ("remove_money", ["Microsoft.BingFinance", "Microsoft.BingSports"]),
    ("remove_groove", ["Microsoft.ZuneMusic", "Microsoft.ZuneVideo"]),
    ("remove_people", ["Microsoft.People", "Microsoft.Office.OneNote"]),
    ("remove_phone", ["Microsoft.WindowsPhone", "Microsoft.Windows.Photos"]),
    ("remove_solitaire", ["Microsoft.MicrosoftSolitaireCollection"]),
    ("remove_voice", ["Microsoft.WindowsSoundRecorder"]),
    ("remove_xbox", ["Microsoft.XboxApp", "Microsoft.XboxGameOverlay", "Microsoft.XboxGamingOverlay",
                     "Microsoft.XboxIdentityProvider", "Microsoft.Xbox.TCUI", "Microsoft.XboxSpeechToTextOverlay"]),
    # Windows 11
    ("remove_clipchamp", ["Clipchamp.Clipchamp"]),
    ("remove_news", ["Microsoft.BingNews", "Microsoft.BingWeather", "Microsoft.BingSearch"]),
    ("remove_teams", ["MSTeams", "MicrosoftTeams"]),
    ("remove_outlook", ["Microsoft.OutlookForWindows"]),
    ("remove_devhome", ["Microsoft.Windows.DevHome"]),
    ("remove_todo", ["Microsoft.Todos"]),
    ("remove_family", ["MicrosoftCorporationII.MicrosoftFamily"]),
    ("remove_copilot", ["Microsoft.Copilot"]),
    ("remove_quickassist", ["MicrosoftCorporationII.QuickAssist"]),
    ("remove_feedback", ["Microsoft.WindowsFeedbackHub"]),
    ("remove_tips", ["Microsoft.Getstarted", "Microsoft.GetHelp"]),
    ("remove_powerautomate", ["Microsoft.PowerAutomateDesktop"]),
    ("remove_cortana", ["Microsoft.549981C3F5F10"]),
    # 7.9
    ("remove_365", ["Microsoft.MicrosoftOfficeHub"]),
    ("remove_widgets", ["MicrosoftWindows.Client.WebExperience", "Microsoft.StartExperiencesApp"]),
    ("remove_phonelink", ["Microsoft.YourPhone"]),
    ("remove_promo", ["king.com.", "7EE7776C.LinkedInforWindows"]),
]
# 7.9: «Вибрати зайве» — без додатків, якими часто користуються (камера, фото, програвач, Xbox, зв'язок із телефоном,
# батьківський контроль, список справ, віддалена допомога). Edge — лише коли є інший браузер
JUNK_APPS = ("remove_edge", "remove_copilot", "remove_365", "remove_widgets", "remove_news", "remove_teams",
             "remove_outlook", "remove_clipchamp", "remove_devhome", "remove_feedback", "remove_tips",
             "remove_powerautomate", "remove_cortana", "remove_solitaire", "remove_promo", "remove_3dbuilder",
             "remove_money")


def junk_apps() -> list:
    """Що вибирає «Вибрати зайве»: лише те, що на цьому ПК ще є."""
    return [i for i in JUNK_APPS if not probe(BY_ID[i]) and (i != "remove_edge" or other_browsers())]


tw("remove_edge", "metro", [F(f_edge)], reversible=False, impact="habits", risky="irrev")
for _id, _pk in METRO:
    tw(_id, "metro", [F(f_appx(_pk))], reversible=False, impact="habits",
       risky="xbox" if _id == "remove_xbox" else "irrev")

# ── Зовнішній вигляд (вкладка «Вигляд») ──
SHELL_ICONS = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons"
tw("tweak_no_arrows", "visual", [R(SHELL_ICONS, "29", r"%windir%\System32\imageres.dll,197", "sz"),
                                 C("ie4uinit.exe -ClearIconCache"), X("explorer")],
   off=[RD(SHELL_ICONS, "29"), C("ie4uinit.exe -ClearIconCache"), X("explorer")])
tw("tweak_show_ext", "visual", [R(ADV, "HideFileExt", 0), X("explorer")], off=[R(ADV, "HideFileExt", 1), X("explorer")])
tw("tweak_show_hidden", "visual", [R(ADV, "Hidden", 1), X("explorer")], off=[R(ADV, "Hidden", 2), X("explorer")])
tw("tweak_dark_mode", "visual", [R(PERS, "AppsUseLightTheme", 0), R(PERS, "SystemUsesLightTheme", 0), X("broadcast")],
   off=[R(PERS, "AppsUseLightTheme", 1), R(PERS, "SystemUsesLightTheme", 1), X("broadcast")])
tw("tweak_no_aero_shake", "visual", [R(ADV, "DisallowShaking", 1)], off=[RD(ADV, "DisallowShaking")])
tw("tweak_fast_alttab", "visual", [R(DESK, "MenuShowDelay", "0", "sz"), R(ADV, "ExtendedUIHoverTime", 1), X("anim")],
   off=[R(DESK, "MenuShowDelay", "400", "sz"), RD(ADV, "ExtendedUIHoverTime"), X("anim")])
STICKY = r"HKCU\Control Panel\Accessibility"
tw("tweak_no_sticky", "visual", [R(STICKY + r"\StickyKeys", "Flags", "506", "sz"),
                                 R(STICKY + r"\ToggleKeys", "Flags", "58", "sz"),
                                 R(STICKY + r"\Keyboard Response", "Flags", "122", "sz")],
   off=[R(STICKY + r"\StickyKeys", "Flags", "510", "sz"), R(STICKY + r"\ToggleKeys", "Flags", "62", "sz"),
        R(STICKY + r"\Keyboard Response", "Flags", "126", "sz")])
tw("sel_color", "visual", custom=True)
tw("sel_text_color", "visual", custom=True)

BY_ID = {t.id: t for t in TWEAKS}
# 7.5.1: зміни, що на AMD Ryzen забирають буст (перевірка збірки радить їх відкотити, якщо вони вже діють)
RYZEN_HARM = tuple(t.id for t in TWEAKS if set(RYZEN) & set(t.auto_off + t.block_on))
LAPTOP_HARM = tuple(t.id for t in TWEAKS if set(LAP) & set(t.auto_off))  # 7.9: те саме для ноутбуків


def _conflict_map() -> dict:
    """Конфлікти симетричні: якщо A конфліктує з B, то й B з A (у каталозі достатньо вказати з одного боку)."""
    m = {t.id: set(t.conflicts) for t in TWEAKS}
    for t in TWEAKS:
        for o in t.conflicts:
            m.setdefault(o, set()).add(t.id)
    return m


CONFLICTS = _conflict_map()


def conflicts_of(tid: str) -> set:
    return CONFLICTS.get(tid, set())


def resolve_conflicts(ids, applied=None) -> tuple:
    """Із вибраного прибирає те, що суперечить уже застосованому або вибраному раніше в цьому ж пакеті
    (наприклад, «Агресивний Turbo» і «Тихий режим»: друге просто перезаписало б перше).
    -> (що застосовувати, [(id, з чим конфліктує)])."""
    applied = set(JOURNAL.data["applied"]) if applied is None else set(applied)
    keep, dropped = [], []
    for tid in ids:
        clash = next((o for o in sorted(conflicts_of(tid)) if o in applied or o in keep), None)
        if clash:
            dropped.append((tid, clash))
        else:
            keep.append(tid)
    return keep, dropped


def _admin_op(op) -> bool:
    """Чи потрібні права адміністратора для операції. Без них змінюються лише параметри поточного користувача."""
    if op[0] in ("reg", "regdel", "kv"):
        return not str(op[1]).upper().startswith("HKCU")
    return op[0] != "live"


def needs_admin(t: Tweak) -> bool:
    return any(_admin_op(op) for op in t.ops)


def _admin_record(rec: dict) -> bool:
    if rec.get("t") == "reg":
        return not str(rec.get("p", "")).upper().startswith("HKCU")
    return rec.get("t") != "live"


# ───────────────────────── справжній стан твіків (6.14) ─────────────────────────
# Раніше «застосовано» визначалося за реєстром лише для твіків із записами реєстру, а для решти (мережа, живлення,
# служби, задачі, програми) — лише за журналом OptimaX: зроблене вручну програма не бачила й «застосовувала» знову.
# Тепер стан кожної операції читається з системи. Дешеве (реєстр, служби) — завжди; дороге (PowerShell, powercfg) —
# у фоні (refresh_live_state) і під час застосування.
_UNSET = object()


class LiveState:
    """Справжній стан системи для твіків. slow=False — лише те, що вже прочитано (для потоку інтерфейсу)."""

    def __init__(self, slow: bool = True):
        self.slow = slow
        self.ts = time.time()
        self._nic = _UNSET
        self._tasks = _UNSET
        self._apps = _UNSET
        self._scheme = None
        self._pw: dict = {}

    def nic(self):
        if self._nic is _UNSET:
            if not self.slow:
                return None
            self._nic = nic_snapshot()
        return self._nic

    def tasks(self):
        if self._tasks is _UNSET:
            if not self.slow:
                return None
            got = all_tasks() if IS_WIN else {}
            self._tasks = {k.lower(): v for k, v in got.items()} if got else None
        return self._tasks

    def pw(self, sub: str, setting: str, mode: str):
        key = (sub, setting, mode)
        if key not in self._pw:
            if not self.slow or not IS_WIN:
                return None
            if self._scheme is None:
                self._scheme = active_scheme()
            self._pw[key] = pw_get(self._scheme, sub, setting, mode) if self._scheme else None
        return self._pw[key]

    def apps(self):
        """Назви встановлених Appx-пакетів (у нижньому регістрі) або None."""
        if self._apps is _UNSET:
            if not self.slow or not IS_WIN:
                return None
            rc, out = ps("Get-AppxPackage -ErrorAction SilentlyContinue | ForEach-Object { $_.Name }", 120, ro=True)
            names = [ln.strip().lower() for ln in (out or "").splitlines() if ln.strip() and " " not in ln.strip()]
            self._apps = set(names) if rc == 0 and names else None
        return self._apps

    def appx_absent(self, pkgs):
        apps = self.apps()
        if apps is None:
            return None
        return not any(p.lower() in name for p in pkgs for name in apps)  # як -like '*пакет*' у APPX_SCRIPT

    def prefetch(self) -> "LiveState":
        """Прочитати все дороге одразу (у фоновому потоці). ts — момент початку читання (з запасом у секунду:
        журнал пише цілі секунди), щоб зміни, зроблені під час читання, вважалися новішими за знімок."""
        start = int(time.time()) - 1
        if IS_WIN:
            self.nic()
            self.tasks()
            self.apps()
            for t in TWEAKS:
                for op in t.ops:
                    if op[0] == "pw":
                        self.pw(op[1], op[2], op[4])
        self.ts = start
        return self


LIVE: Optional[LiveState] = None  # останній фоновий знімок (refresh_live_state); None — застарів або ще не читався
_LIVE_GEN = [0]


def refresh_live_state() -> dict:
    """Фоном: справжній стан мережевих адаптерів, живлення, задач і програм — для «вже застосовано».
    Якщо під час читання щось застосували чи відкотили (invalidate_live), знімок застарів ще до кінця — не беремо."""
    global LIVE
    gen = _LIVE_GEN[0]
    st = LiveState(slow=True).prefetch()
    st.slow = False  # далі лише читається з потоку інтерфейсу
    if gen == _LIVE_GEN[0]:
        LIVE = st
    return {"ok": True, "fresh": LIVE is st}


def invalidate_live() -> None:
    """Після застосування чи відкату знімок застарів: доки не прочитано новий — дороге невідоме (див. probe)."""
    global LIVE
    _LIVE_GEN[0] += 1
    LIVE = None


def op_state(op, live: LiveState):
    """Стан однієї операції: True — уже як після твіка, False — ні, None — невідомо, "na" — нічого змінювати."""
    k = op[0]
    if k in ("reg", "kv"):
        if callable(op[3]) or not winreg:
            return None
        cur = reg_get(op[1], op[2])
        if k == "kv":  # параметр у спільному рядку: решта рядка може бути будь-якою
            return cur is not None and str(kv_get(cur[1], op[3]) or "").lower() == str(op[4]).lower()
        return cur is not None and str(cur[1]).lower() == str(op[3]).lower()
    if k == "regdel":
        return None if not winreg else reg_get(op[1], op[2]) is None
    if k == "svc":
        if not IS_WIN:
            return None
        cur = svc_get_start(op[1])
        if cur is None:
            return "na"  # такої служби немає
        return cur == op[2] or (op[2] == "auto" and cur == "delayed-auto")
    if k == "task":
        tasks = live.tasks()
        if tasks is None:
            return None
        present = [tasks[n.lower()] for n in op[1] if n.lower() in tasks]
        return "na" if not present else not any(present)
    if k == "pw":
        cur = live.pw(op[1], op[2], op[4])
        if cur is None:
            return None
        try:
            return cur == int(op[3])
        except (TypeError, ValueError):
            return None
    if k == "fn":
        check = getattr(op[1], "check", None)
        if check is None:
            return None
        try:
            return check(live)
        except Exception:  # noqa: BLE001 — перевірка стану не має ламати показ чи застосування
            return None
    if k == "live":
        return "na"  # оновлення інтерфейсу Windows — не стан
    return None  # cmd, dyn, file — стан не читається


def tweak_state(t: Tweak, live: LiveState, strict: bool = False):
    """True — твік уже діє, False — ні, None — невідомо.
    strict (перед застосуванням): True лише коли прочитано стан кожної операції, що щось змінює."""
    states = [op_state(op, live) for op in t.ops]
    if any(s is False for s in states):
        return False
    known = any(s is True for s in states)
    if strict:
        return True if known and not any(s is None for s in states) else None
    return True if known else None


_CHEAP = LiveState(slow=False)  # без кешу: лише реєстр і служби


def probe(t: Tweak) -> bool:
    """Чи застосовано твік — за справжнім станом системи; якщо його не прочитати — за журналом відкату.
    Знімок дорогих станів, старший за запис журналу, не використовуємо: тоді він ще не бачив цієї зміни."""
    live = LIVE if LIVE is not None and LIVE.ts >= (JOURNAL.get(t.id) or {}).get("ts", 0) else _CHEAP
    st = tweak_state(t, live)
    if st is None:  # 7.9 (аудит 2): записи лише іншого облікового запису Windows — тут зміна не діє
        undo = (JOURNAL.get(t.id) or {}).get("undo")
        return JOURNAL.has(t.id) and not (undo and all(foreign(r) for r in undo))
    return bool(st)


WIN10_RELEASES = {17134: "1803", 17763: "1809", 18362: "1903", 19041: "2004"}


def compat(t: Tweak, hw: dict):
    """-> (стан, пояснення). Стан: ok | warn | block | na."""
    if t.retired:  # 6.9: не пропонується; застосовану раніше можна лише відкотити
        return "na", tr("retired.na")
    if not hw:
        return "ok", ""
    build = hw.get("build") or 0
    if t.win11 and build and build < 22000:
        return "na", tr("need.win11")
    if t.win10 and build >= 22000:
        return "na", tr("need.win10")
    if t.min_build and build and build < t.min_build:
        return "na", tr("need.build", ver=WIN10_RELEASES.get(t.min_build, str(t.min_build)))
    if t.needs and not hw.get(t.needs):
        return "na", tr(f"need.{t.needs}")
    for k in t.block_on:
        if hw.get(k):
            return "block", tr(f"block.{k}")
    for k in t.auto_off:
        if hw.get(k):
            return "warn", tr(f"auto_off.{k}")
    for k in t.warn_on:
        if hw.get(k):
            return "warn", tr(f"warn.{k}")
    return "ok", ""


def auto_ok(t: Tweak, hw: dict) -> bool:
    """7.5.1: чи може зміна потрапити в автоматичний план (майстер, режими, «розумна оптимізація») на цьому залізі.
    Вручну її можна застосувати й так — compat покаже попередження."""
    return not any((hw or {}).get(k) for k in t.auto_off)


def describe_ops(t: Tweak) -> list:
    """Технічний опис змін для панелі «Що саме зміниться»."""
    out = []
    for op in t.ops:
        k = op[0]
        if k == "reg":
            v = op[3]
            if callable(v):
                v = "<" + tr("d.current_plan") + ">"
            elif isinstance(v, (bytes, bytearray)):
                v = bytes(v).hex(" ").upper()
            elif isinstance(v, int) and v > 255:
                v = f"0x{v:X}"
            out.append(f"{tr('d.reg')}: {op[1]}\\{op[2]} = {v} ({TYPE_NAMES.get(op[4], op[4])})")
        elif k == "regdel":
            out.append(f"{tr('d.reg')}: {op[1]}\\{op[2]} → {tr('d.delete')}")
        elif k == "kv":
            out.append(f"{tr('d.reg')}: {op[1]}\\{op[2]}: {op[3]}={op[4]} (REG_SZ, {tr('d.kv_part')})")
        elif k == "svc":
            out.append(f"{tr('d.service')}: {op[1]} → {op[2]}")
        elif k == "task":
            names = [n.rsplit("\\", 1)[-1] for n in op[1]]
            more = f" +{len(names) - 3}" if len(names) > 3 else ""
            out.append(f"{tr('d.tasks')}: {', '.join(names[:3])}{more} → {tr('d.disabled')}")
        elif k == "cmd":
            out.append(f"{tr('d.command')}: {op[1]}")
        elif k == "pw":
            out.append(f"{tr('d.power')} ({tr('d.' + op[4])}): {op[1]} / {op[2]} = {op[3]}")
        elif k in ("fn", "dyn"):
            out.append(f"{tr('d.action')}: {getattr(op[1], 'cmd', op[1].__name__)}")
    return out


# ───────────────────────── профілі ─────────────────────────
PROFILES = [
    dict(key="F", color="#4F9EF8"),
    dict(key="M", color="#3DDC84"),
    dict(key="L", color="#F0C040"),
    dict(key="T", color="#C07AF0"),
    dict(key="O", color="#FF9F5A"),
    dict(key="X", color="#2DD4BF"),
]


def profile_name(key: str) -> str:
    return tr(f"prof.{key}.name")


# ───────────────────────── разові дії (виправлення та очищення) ─────────────────────────
@dataclass
class Action:
    id: str
    fn: Callable
    kind: str = "clean"  # clean — очищення; fix — виправлення

    @property
    def title(self) -> str:
        return tr(f"act.{self.id}.t")

    @property
    def desc(self) -> str:
        return tr(f"act.{self.id}.d")


def a_clean_temp(ctx: Ctx) -> None:
    if DRY_RUN:
        ctx.log("  [dry-run] TEMP, Windows\\Temp")
        return
    # 7.8 (аудит): без Prefetch — як і у f_clean_junk: після його видалення програми стартують повільніше
    freed = sum(clean_dir(p) for p in (_user_temp(), _env(r"%SystemRoot%\Temp")))
    ctx.log(tr("e.freed_mb", mb=f"{freed / 2**20:.0f}"))


def _explorer_files(patterns) -> int:
    n = 0
    for pat in patterns:
        for f in glob.glob(_env(pat)):
            try:
                os.remove(f)
                n += 1
            except OSError:
                pass
    return n


def a_reset_icons(ctx: Ctx) -> None:
    if DRY_RUN:
        ctx.log("  [dry-run] iconcache*.db, explorer")
        return
    with _explorer_paused() as p:
        n = _explorer_files([r"%LOCALAPPDATA%\IconCache.db",
                             r"%LOCALAPPDATA%\Microsoft\Windows\Explorer\iconcache_*.db"])
    _explorer_back(p, ctx.log)
    ctx.log(tr("e.cache_files", n=n))


def a_clear_thumbs(ctx: Ctx) -> None:
    if DRY_RUN:
        ctx.log("  [dry-run] thumbcache_*.db")
        return
    with _explorer_paused() as p:
        n = _explorer_files([r"%LOCALAPPDATA%\Microsoft\Windows\Explorer\thumbcache_*.db"])
    _explorer_back(p, ctx.log)
    ctx.log(tr("e.cache_files", n=n))


def a_clear_clipboard(ctx: Ctx) -> None:
    # 7.9 (аудит): без вкладеного cmd — той запускався без /d і виконав би AutoRun із HKCU з правами адміністратора
    run("echo off | clip", 8, ctx.log)


def a_flush_dns(ctx: Ctx) -> None:
    if run("ipconfig /flushdns", 15, ctx.log)[0] != 0:  # аудит 7.9: чесний результат
        ctx.fail("ipconfig /flushdns")
    run("ipconfig /registerdns", 15, ctx.log)


def a_net_reset(ctx: Ctx) -> None:
    for c in ("netsh winsock reset", "netsh int ip reset", "arp -d *", "netsh int tcp reset"):
        # аудит 7.9: чесний результат, як у f_dns_winsock («int ip» і порожня таблиця arp повертають помилку й тоді,
        # коли все гаразд)
        if run(c, 25, ctx.log)[0] != 0 and "int ip" not in c and not c.startswith("arp"):
            ctx.fail(c)
    ctx.log(tr("e.net_reset_note"))


BLOAT_PROCS = ["OneDrive.exe", "MicrosoftEdgeUpdate.exe", "SearchIndexer.exe", "CompatTelRunner.exe",
               "YourPhone.exe", "PhoneExperienceHost.exe", "GameBar.exe", "GameBarFTServer.exe", "Widgets.exe",
               "WidgetService.exe", "Cortana.exe", "SkypeApp.exe", "SkypeBackgroundHost.exe"]


def a_kill_bloat(ctx: Ctx) -> None:
    n = 0
    for p in BLOAT_PROCS:
        rc, _ = run(f"taskkill /f /im {p}", 8, ctx.log)
        n += rc == 0
    ctx.log(tr("e.killed", n=n))


def a_restart_explorer(ctx: Ctx) -> None:
    restart_explorer(ctx.log)


def _pct_parser(label: str):
    last = [-10]

    def parse(line: str):
        m = re.search(r"(\d{1,3})(?:[.,]\d+)?\s*%", line)
        if m:
            pct = min(100, int(m.group(1)))
            if pct >= last[0] + 5 or (pct == 100 and last[0] != 100):
                last[0] = pct
                n = max(0, min(20, pct // 5))
                return f"  {label} [{'█' * n}{'░' * (20 - n)}] {pct}%"
            return None
        return f"  {line[:120]}"
    return parse


def a_optimize_disk(ctx: Ctx) -> None:
    ok = stream(["defrag", _system_drive(), "/O", "/U", "/V"], ctx.log, _pct_parser("defrag"), 7200)
    ctx.log(tr("e.done") if ok else tr("e.disk_warn"))
    if not ok:
        ctx.fail("defrag")  # 7.8 (аудит)


def a_sfc_dism(ctx: Ctx) -> None:
    if not integrity_check(ctx.log, None, 0, 2):
        ctx.fail("sfc/dism")  # 7.8 (аудит): SFC чи DISM не завершилися успішно — не «готово»


def a_reset_wu(ctx: Ctx) -> None:
    log = ctx.log
    for s in ("wuauserv", "bits", "cryptsvc", "msiserver"):
        run(f"net stop {s}", 30, log)
    stamp = time.strftime("%Y%m%d%H%M%S")
    for folder in (r"%SystemRoot%\SoftwareDistribution", r"%SystemRoot%\System32\catroot2"):
        rc, _ = run(f'ren "{folder}" {folder.rsplit(chr(92), 1)[-1]}.old{stamp}', 30, log)
        if rc != 0:  # 6.17: служба ще тримає папку (чи немає прав) — скидання не відбулося, не пишемо «готово»
            ctx.fail(f"ren {folder}")
    for s in ("wuauserv", "bits", "cryptsvc", "msiserver"):
        run(f"net start {s}", 30, log)


def a_reset_store(ctx: Ctx) -> None:
    run("wsreset.exe", 120, ctx.log)
    run("taskkill /f /im WinStore.App.exe", 8, ctx.log)


def start_service(ctx: Ctx, name: str) -> bool:
    """Запустити службу після перезапуску. Аудит 7.9: не запустилася — крок не вдався («частково»), а не «готово» зі
    зупиненою службою. net start повертає 2 і тоді, коли служба вже працює, — тож дивимося її справжній стан."""
    rc, _ = run(["net", "start", name], 30, ctx.log, stoppable=False)
    if rc == 0:
        return True
    _, out = run(["sc", "query", name], 8, ro=True)
    if re.search(r":\s*4\s+RUNNING", out or ""):
        return True
    ctx.log(tr("e.skipped", why=tr("e.code", rc=rc), cmd=f"net start {name}"))
    ctx.fail(f"net start {name}")
    return False


def a_fix_audio(ctx: Ctx) -> None:
    for c in ("net stop Audiosrv /y", "net stop AudioEndpointBuilder /y"):
        run(c, 30, ctx.log)
    for s in ("AudioEndpointBuilder", "Audiosrv"):
        start_service(ctx, s)


def a_fix_search(ctx: Ctx) -> None:
    run("taskkill /f /im SearchHost.exe", 8, ctx.log)
    run("taskkill /f /im SearchApp.exe", 8, ctx.log)
    run("net stop WSearch /y", 30, ctx.log)
    start_service(ctx, "WSearch")


def a_enable_trim(ctx: Ctx) -> None:
    if run("fsutil behavior set DisableDeleteNotify 0", 15, ctx.log)[0] != 0:  # 7.5.1: чесний результат
        ctx.fail("fsutil")


SHADER_DIRS = [r"%LOCALAPPDATA%\D3DSCache", r"%LOCALAPPDATA%\NVIDIA\DXCache", r"%LOCALAPPDATA%\NVIDIA\GLCache",
               r"%LOCALAPPDATA%\..\LocalLow\NVIDIA\PerDriverVersion\DXCache", r"%LOCALAPPDATA%\AMD\DxCache",
               r"%LOCALAPPDATA%\AMD\DxcCache", r"%LOCALAPPDATA%\AMD\VkCache", r"%LOCALAPPDATA%\AMD\GLCache",
               r"%LOCALAPPDATA%\Intel\ShaderCache", r"%ProgramData%\NVIDIA Corporation\NV_Cache"]


def a_clear_shaders(ctx: Ctx) -> None:
    if DRY_RUN:
        ctx.log("  [dry-run] D3DSCache, NVIDIA DXCache/GLCache, AMD DxCache/VkCache, Intel ShaderCache")
        return
    freed = 0
    for d in SHADER_DIRS:
        path = os.path.normpath(_env(d))
        if os.path.isdir(path):
            got = clean_dir(path)
            freed += got
            ctx.log(f"  · {path}: {got / 2**20:.0f} MB")
    ctx.log(tr("e.freed_mb", mb=f"{freed / 2**20:.0f}"))
    ctx.log(tr("e.shaders_note"))


ACTIONS = [
    Action("fu_memory", f_memory_clean), Action("fu_temp", a_clean_temp), Action("fu_icons", a_reset_icons),
    Action("fu_thumbs", a_clear_thumbs), Action("fu_clip", a_clear_clipboard), Action("fu_bloat", a_kill_bloat),
    Action("fu_shaders", a_clear_shaders), Action("disk_optimize", a_optimize_disk), Action("junk_full", f_clean_junk),
    Action("clean_winsxs", a_clean_winsxs),
    Action("fu_dns", a_flush_dns, "fix"), Action("fu_net", a_net_reset, "fix"),
    Action("fu_explorer", a_restart_explorer, "fix"), Action("fix_audio", a_fix_audio, "fix"),
    Action("fix_search", a_fix_search, "fix"), Action("fix_store", a_reset_store, "fix"),
    Action("fix_wu", a_reset_wu, "fix"), Action("fix_sfc", a_sfc_dism, "fix"),
]
ACTION_BY_ID = {a.id: a for a in ACTIONS}
ACTION_BY_ID["trim_on"] = Action("trim_on", a_enable_trim, "fix")


def a_igpu_games(ctx: Ctx) -> None:
    """7.7: ноутбук із двома картами — ігри бібліотеки на дискретну карту (через профілі ігор, з відкатом)."""
    import gameprof as GP
    r = GP.fix_igpu_games(ctx.hw or {}, ctx.log)
    if r["fail"]:
        ctx.fail("gpu")
    elif not r["ok"]:
        ctx.log(tr("e.igpu_none"))


ACTION_BY_ID["igpu_games"] = Action("igpu_games", a_igpu_games, "fix")


def run_action(a: Action, log: Callable, hw: dict = None):
    ctx = Ctx(log, hw=hw)
    log(f"[►] {a.title}")
    try:
        a.fn(ctx)
    except Exception as e:
        log(tr("e.err", err=f"{type(e).__name__}: {e}"))
        return {"error": str(e)}
    if ctx.failed:  # 6.17: дія, крок якої не вдався, — «частково», а не «готово»
        log(tr("e.done_partial", n=len(ctx.failed)))
        return {"ok": False, "partial": len(ctx.failed)}
    log(tr("e.done"))
    return {"ok": True}


# ───────────────────────── запуск, відкат, перевірка цілісності ─────────────────────────
class SkipTweak(Exception):
    """7.9: крок сам визначив, що змінювати не треба чи не можна (схему живлення тримає групова політика): це
    пропуск із поясненням, а не помилка. Записане до цього в журнал run_tweak відкочує, як і після помилки."""


def run_tweak(t: Tweak, ctx: Ctx):
    """-> True — застосовано, "partial" — частина кроків не вдалася (ctx.failed), False — помилка або не вдався
    жоден крок, None — пропущено (не підходить цьому залізу чи Windows), "already" — уже діє, нічого не змінено,
    "na" — жоден крок нічого не змінив, бо міняти тут нічого (служби, адаптера чи параметра немає)."""
    if t.win11 and win_build() < 22000:
        ctx.log(tr("e.win11_only"))
        return None
    if t.win10 and win_build() >= 22000:
        ctx.log(tr("e.win10_only"))
        return None
    state, reason = compat(t, ctx.hw)
    if state in ("na", "block"):
        ctx.log(tr("e.blocked", reason=reason))
        return None
    if not DRY_RUN and needs_admin(t) and not is_admin():
        ctx.log(tr("e.need_admin"))
        return None
    # 6.14: усе, що змінює твік, уже так у системі (зроблено вручну чи іншою програмою) — нічого не чіпаємо
    if ctx.live is not None and not t.custom and tweak_state(t, ctx.live, strict=True) is True:
        ctx.log(tr("e.already"))
        return "already"
    title = t._title or None
    track = t.reversible
    if track:  # JournalError тут — ще нічого не змінено; пакет зупиниться
        ctx.journal.begin(t.id, title, t.group)
    ctx.begin(track)
    try:
        for op in t.ops:
            exec_op(op, ctx)
        if track:
            ctx.journal.commit(t.id, list(ctx.undo), title=title, group=t.group)
    except Exception as e:
        # Оптимізація або вся, або ніяк: те, що встигло змінитися до помилки, одразу повертаємо — інакше в системі
        # лишився б «напівзастосований» пункт. Записи відкату вже на диску, тож навіть аварія під час цього
        # відкату не загубить їх (recover_interrupted доверне під час наступного запуску).
        skip = isinstance(e, SkipTweak)
        ctx.log(str(e) if skip else tr("e.err", err=f"{type(e).__name__}: {e}"))
        keep_wal = False
        if track and ctx.undo:
            failed = _rollback(list(ctx.undo), ctx.log)
            skip = skip and not failed
            if failed:  # що не повернулося — у журнал, щоб можна було повторити відкат
                try:
                    ctx.journal.put(t.id, failed, title=title, group=t.group)
                except JournalError:
                    # 7.5.1: журнал не записався (диск повний) — попередній запис лишається єдиною копією: не видаляємо
                    # його, а лишаємо в ньому те, що не повернулося; наступний запуск доверне (recover_interrupted)
                    try:
                        ctx.journal.note(failed)
                        keep_wal = True
                    except JournalError:
                        pass
            ctx.log(tr("e.rolled_back") if not failed else tr("e.rolled_back_part", n=len(failed)))
        if track:
            if keep_wal:
                ctx.journal.detach()
            else:
                ctx.journal.abort()
            if isinstance(e, JournalError):
                raise
        return None if skip else False
    if ctx.failed:  # 6.14: не «✓ готово», якщо щось не вдалося
        return "partial" if ctx.undo or len(ctx.failed) < len(t.ops) else False
    if ctx.na and track and not ctx.undo and not ctx.ran:
        return "na"  # 7.9 (аудит 2): причину вже видно в журналі вище — і не «✓ готово»
    return True


def integrity_check(log: Callable, progress: Optional[Callable], done: int, total: int) -> bool:
    log("\n" + "═" * 58)
    log(" " + tr("e.integrity"))
    log("═" * 58)
    if progress:
        progress(done, total, "SFC /scannow")
    log("\n[►] SFC /scannow")
    ok = stream("sfc /scannow", log, _pct_parser("SFC"), 3600, enc="utf-16-le")
    log(tr("e.sfc_ok") if ok else tr("e.sfc_warn"))
    if CANCEL.is_set():
        return False
    if progress:
        progress(done + 1, total, "DISM RestoreHealth")
    log("\n[►] DISM /Online /Cleanup-Image /RestoreHealth")
    ok2 = stream("DISM /Online /Cleanup-Image /RestoreHealth", log, _pct_parser("DISM"), 1800)
    log(tr("e.dism_ok") if ok2 else tr("e.dism_warn"))
    return bool(ok and ok2)


RESTORE_POINT_NAME = f"{APP_NAME} Restore Point"


# Помилка читання (немає прав, зламаний WMI) — окремий рядок «ERR», а не «точок немає»: інакше старий стан не
# відрізнити від порожнього. Відповідь — окремим рядком: PowerShell може дописати CLIXML у той самий потік.
LAST_RP_PS = ("try { $p = Get-ComputerRestorePoint -ErrorAction Stop | Sort-Object SequenceNumber | Select-Object -Last 1; "
              "if ($p) { [Console]::Out.WriteLine([string]$p.SequenceNumber + '|' + $p.Description) } "
              "else { [Console]::Out.WriteLine('0|') } } catch { [Console]::Out.WriteLine('ERR') }")


def last_restore_point():
    """-> (номер, опис) найновішої точки відновлення; (0, "") — точок немає; None — не вдалося прочитати."""
    rc, out = ps(LAST_RP_PS, 40, ro=True)
    line = next((s.strip() for s in reversed((out or "").splitlines()) if re.match(r"\s*\d+\|", s)), None)
    if line is None:
        return None
    seq, _, desc = line.partition("|")
    return int(seq), desc


def create_restore_point(log: Callable) -> dict:
    log(tr("e.rp"))
    key = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore"
    name = "SystemRestorePointCreationFrequency"
    old = reg_get(key, name)
    ok = False
    # 6.14: точка створена лише тоді, коли з'явилася НОВА — з більшим номером, ніж найновіша до спроби. Раніше
    # успіхом вважалося «в описі останньої точки є OptimaX», і стара точка OptimaX давала хибне «створено».
    before = None if DRY_RUN else last_restore_point()
    # 7.8 (аудит): захист системи вимкнено — не вмикаємо його мовчки (Enable-ComputerRestore лишався б увімкненим і
    # займав місце після будь-якого відкату OptimaX). Вимкнути назад не можна: це видаляє всі точки, і нашу теж.
    sr = reg_get(key, "RPSessionInterval")
    if not DRY_RUN and IS_WIN and sr is not None and sr[1] == 0:
        log(tr("e.rp_off"))
        return {"ok": False, "off": True}
    if not DRY_RUN:  # без цього Windows пропускає точку, якщо за 24 години вже була інша
        try:
            reg_set(key, name, 0, "dword")
        except OSError as e:
            # 7.9 (аудит): без прав адміністратора виняток зривав увесь пакет: не застосовувалося нічого
            log(f"  ⚠ {type(e).__name__}: {e}")
            log(tr("e.rp_fail"))
            return {"ok": False}
    try:
        rc, out = ps(f"Checkpoint-Computer -Description '{RESTORE_POINT_NAME}' "
                     "-RestorePointType MODIFY_SETTINGS", 120, log)
        if DRY_RUN:
            ok = True
        else:
            after = last_restore_point()
            # before = None — PowerShell не відповів (без точок відповідь «0|»), і довести, що точка нова, нічим
            ok = bool(before is not None and after and after[1].strip() == RESTORE_POINT_NAME and after[0] > before[0])
        if not ok and out:
            log(f"  ⚠ {first_line(out)}")
    finally:
        if not DRY_RUN:
            if old is None:
                reg_del_value(key, name)
            else:
                reg_set(key, name, old[1], old[0])
    log(tr("e.rp_ok") if ok else tr("e.rp_fail"))
    return {"ok": ok}


# Викликаються перед першою зміною кожного пакета (baseline.py: знімок початкових налаштувань Windows).
BEFORE_APPLY: list = []
# 7.9 (аудит): викликаються перед відкатом (rescue.py: що вже повернув OptimaX-Rescue.cmd, поки програма працює).
BEFORE_UNDO: list = []
BACKGROUND_BY = ("gameprof", "booster", "auto")  # застосування без людини — див. own_op в apply_tweaks


@_serial
def apply_tweaks(items, log: Callable, progress: Optional[Callable] = None, sfc: bool = False,
                 header: bool = True, hw: dict = None, restore_point: bool = False, by: str = "") -> dict:
    ctx = Ctx(log, hw=hw)
    if IS_WIN and not DRY_RUN:
        ctx.live = LiveState(slow=True)  # 6.14: справжній стан — щоб не «застосовувати» те, що вже так
    retired = [t for t in items if t.retired]  # 6.9: прибрані зміни не застосовуємо, звідки б не прийшов запит
    items = [t for t in items if not t.retired]
    keep, dropped = resolve_conflicts([t.id for t in items])
    items = [t for t in items if t.id in set(keep)]
    if len(items) > 1:
        ctx.deferred = set()  # Провідник перезапускаємо один раз наприкінці, а не після кожного твіка
    ctx.appx_batch = [p for t in items for op in t.ops if op[0] == "fn" for p in getattr(op[1], "appx", ())]
    total = len(items) + (2 if sfc else 0) + (1 if restore_point else 0)
    ok = fail = skipped = partial = already = 0
    failed_items: list = []
    status: dict = {}  # 7.5.2: підсумок кожної зміни (ok / already / partial / fail / skipped) — для smart_ui
    reboot = False
    step = 0
    error = None
    rp = None  # аудит 7.9: чи справді створено точку відновлення (None — не просили)
    if header:
        log("═" * 58)
        log(f" {APP_TITLE} — {tr('e.header_run')}")
        log("═" * 58)
        if DRY_RUN:
            log(tr("e.preview"))
    for tid, other in dropped:
        log(tr("e.conflict", title=entry_title(tid), other=entry_title(other)))
    for t in retired:
        log(tr("e.retired_skip", title=t.title))
    if not DRY_RUN and not is_admin() and any(needs_admin(t) for t in items):
        log(tr("e.need_admin_all"))
    # 7.9 (аудит): фонове застосування (профіль гри, Windows Update) не затирає позначку пакета, який обірвався
    # минулого разу, — інакше пропозиція його відкотити зникала б (для відкату так само — undo_ids, 7.8)
    cur = JOURNAL.op()
    own_op = not (by in BACKGROUND_BY and cur and op_pending(cur))
    try:
        if own_op:
            JOURNAL.begin_op("apply", [t.id for t in items], by)
    except JournalError as e:  # журнал не записується (диск повний, немає доступу) — не змінюємо нічого
        log(tr("e.journal_fail", err=str(e)))
        return {"ok": 0, "fail": 0, "skipped": len(items), "reboot": False, "error": "journal",
                "conflicts": dropped}
    # чужий (перерваний) пакет у журналі — перевірки «перед вашими змінами» прочитали б його, а не цю фонову зміну
    for hook in list(BEFORE_APPLY) if own_op else ():
        try:
            hook(log)
        except Exception as e:  # знімок початкових налаштувань не має заважати оптимізації
            log(f"  ⚠ {type(e).__name__}: {e}")
    if restore_point:
        if progress:
            progress(0, total, tr("e.rp_step"))
        rp = bool(create_restore_point(log).get("ok"))
        step = 1
    for i, t in enumerate(items):
        if CANCEL.is_set():
            log(tr("e.stopped"))
            break
        if progress:
            progress(step + i, total, t.title)
        log(f"\n[►] {t.title}")
        try:
            res = run_tweak(t, ctx)
        except JournalError as e:
            log(tr("e.journal_fail", err=str(e)))
            error = "journal"
            fail += 1
            status[t.id] = "fail"
            break
        if res is None:
            skipped += 1
            status[t.id] = "skipped"
            continue
        if res == "na":
            # 7.9 (аудит 2): у підсумку — «пропущено», а не «готово». Статус — як «вже так»: система в потрібному стані,
            # і розумна оптимізація (smart_ui.step_bad) не вважає це невдалим кроком
            skipped += 1
            status[t.id] = "already"
            continue
        if res == "already":
            already += 1
            status[t.id] = "already"
            continue
        if res == "partial":
            partial += 1
            status[t.id] = "partial"
            failed_items.append(t.id)
            log(tr("e.done_partial", n=len(ctx.failed)))
        elif res:
            ok += 1
            status[t.id] = "ok"
            log(tr("e.done_reboot") if t.reboot else tr("e.done"))
        else:
            fail += 1
            status[t.id] = "fail"
            failed_items.append(t.id)
            if ctx.failed:
                log(tr("e.not_applied"))
        reboot = reboot or t.reboot
    for kind in sorted(ctx.deferred or ()):
        live_refresh(kind, log)
    if own_op:
        JOURNAL.end_op()  # пакет дійшов до кінця (перевірка цілісності нижче нічого не змінює в журналі)
    if sfc and not CANCEL.is_set() and not error:
        integrity_check(log, progress, step + len(items), total)
    if progress:
        progress(total, total, tr("e.finished"))
    if header:
        log("\n" + "═" * 58)
        msg = tr("e.summary", ok=ok)
        if partial:
            msg += tr("e.summary_partial", n=partial)
        if already:
            msg += tr("e.summary_already", n=already)
        if fail:
            msg += tr("e.summary_fail", fail=fail)
        if skipped or dropped or retired:
            msg += tr("e.summary_skip", n=skipped + len(dropped) + len(retired))
        msg += tr("e.summary_reboot") if reboot else "."
        log(" " + msg)
        log("═" * 58)
    invalidate_live()  # знімок стану для «застосовано» застарів — інтерфейс прочитає новий
    res = {"ok": ok, "fail": fail, "skipped": skipped + len(retired), "reboot": reboot, "conflicts": dropped,
           "partial": partial, "failed_items": [entry_title(i) for i in failed_items], "already": already,
           "status": status}
    if rp is not None:
        res["restore_point"] = rp
    if CANCEL.is_set():
        res["cancelled"] = True
    if error:
        res["error"] = error
    return res


def run_selected(ids, log: Callable, progress: Optional[Callable] = None, sfc: bool = True, hw: dict = None,
                 restore_point: bool = False) -> dict:
    wanted = set(ids)
    return apply_tweaks([t for t in TWEAKS if t.id in wanted], log, progress, sfc, hw=hw, restore_point=restore_point)


def entry_title(tid: str) -> str:
    t = BY_ID.get(tid)
    if t:
        return t.title
    e = JOURNAL.get(tid) or {}
    return e.get("title") or tid


def op_pending(op: dict) -> list:
    """Що лишилося від перерваного пакета: undo — ще не відкочені його записи; apply — записи, зроблені з його
    початку (їх і пропонують відкотити)."""
    if op.get("kind") == "undo":
        return [i for i in op.get("ids") or [] if JOURNAL.has(i)]
    return [i for i in JOURNAL.newest_first() if (JOURNAL.get(i) or {}).get("ts", 0) >= op.get("ts", 0)]


def _undone_outside(ids, log) -> set:
    """7.9 (аудит): Rescue повернув новішу зміну того самого значення, поки OptimaX працює: без цього відкат старішої
    повертав початкове, а запис новішої лишався в журналі — і її відкат записав би проміжне значення вже назавжди.
    -> які з ids Rescue вже повернув: їх немає в журналі, але це не «відкату немає»."""
    had = {i for i in ids if JOURNAL.has(i)}
    for hook in list(BEFORE_UNDO):
        try:
            hook(log)
        except Exception as e:  # noqa: BLE001 — файл Rescue не має заважати відкату
            log(f"  ⚠ {type(e).__name__}: {e}")
    return {i for i in had if not JOURNAL.has(i)}


@_serial
def undo_ids(ids, log: Callable, progress: Optional[Callable] = None, by: str = "") -> dict:
    # Завжди від найновішого до найстарішого, хоч би в якому порядку прийшли id (пробний режим, «зміни між
    # тестами FPS», аварійний відкат…): якщо два твіки змінили одне значення, лише так воно стане початковим.
    ids = list(dict.fromkeys(ids))
    titles = {i: entry_title(i) for i in ids}
    done = _undone_outside(ids, log)
    order = {tid: i for i, tid in enumerate(JOURNAL.newest_first())}
    ids = sorted((i for i in ids if i not in done), key=lambda tid: order.get(tid, len(order)))
    for tid in done:
        log(f"\n[↩] {titles[tid]}")
        log(tr("e.undone"))
    n, partial = len(done), 0
    reboot = sound = False
    deferred = set() if len(ids) > 1 else None
    admin = DRY_RUN or is_admin()
    # 7.8 (аудит): позначку перерваного пакета з минулого запуску (її читає recover_on_start) не чіпаємо, якщо
    # відкочуємо щось інше: фоновий відкат під час запуску (період активності Windows Update, профілі ігор) затирав
    # її, і пропозиція відкотити напівзастосований пакет не з'являлася. Відкат самого пакета — як і раніше
    cur = JOURNAL.op()
    own_op = cur is None or set(op_pending(cur)) <= set(ids)
    if own_op:
        try:
            JOURNAL.begin_op("undo", ids, by)
        except JournalError:
            pass  # відкат усе одно робимо: він лише повертає систему до початкового стану
    for i, tid in enumerate(ids):
        if CANCEL.is_set():
            break
        title = entry_title(tid)
        if progress:
            progress(i, len(ids), title)
        log(f"\n[↩] {title}")
        t = BY_ID.get(tid)
        entry = JOURNAL.get(tid) or {}
        if not admin and any(_admin_record(r) for r in entry.get("undo", [])):
            log(tr("e.need_admin"))
            continue
        reboot = reboot or bool(t and t.reboot) or tid.startswith(("msi:", "irq:"))
        if tid.startswith("sound:"):  # 7.9: пристрої, реєстрація модуля й служба звуку — одне ціле
            import soundengine as SE
            sound = True
            res = SE.undo_step(tid, log)
        else:
            res = undo_one(tid, log, deferred)
        if res == "partial":
            partial += 1
            log(tr("e.undo_partial", n=len((JOURNAL.get(tid) or {}).get("undo", []))))
        elif res:
            n += 1
            log(tr("e.undone"))
        else:
            log(tr("e.no_undo"))
    for kind in sorted(deferred or ()):
        live_refresh(kind, log)
    if sound and "sound:engine" not in ids:
        SE.restart_audio(log)
    if own_op:
        JOURNAL.end_op()
    if progress:
        progress(len(ids), len(ids), tr("e.finished"))
    log(tr("e.undone_total", n=n))
    invalidate_live()
    return {"undone": n, "partial": partial, "reboot": reboot}


@_serial
def recover_interrupted(log: Callable = lambda *_: None) -> dict:
    """Після аварійного завершення OptimaX (виліт, зняли процес, синій екран, зникло світло):

    1. Оптимізацію, яка застосовувалась у мить аварії, повертаємо одразу за попереднім записом журналу —
       вона «напівзастосована», і в журналі відкату її ще немає.
    2. Пакет, що не дійшов до кінця, повертаємо як {"op": {kind, ts, ids, by}, "ids": [...]}:
       apply — зміни цього пакета, які вже застосовано (інтерфейс запропонує їх відкотити);
       undo — зміни, які ще не відкочено (запропонує завершити відкат).
    Позначку пакета знімає той, хто ухвалить рішення (Journal.end_op)."""
    res = {"tweak": None, "records": 0, "failed": 0, "op": None, "ids": []}
    w = JOURNAL.interrupted()
    keep = False
    if w:
        tid = w["tid"]
        # 7.9 (аудит 2): журнал утрачено чи відновлено зі старішої копії — запису цієї зміни в ньому вже немає, і те, що
        # встигло змінити повторне застосування, поверне лише попередній запис
        if w.get("undo") and JOURNAL.unreadable:
            keep = True  # …а журнал зайнятий іншою програмою — дочекаємося запуску, коли він прочитається
        elif (w.get("fresh") or JOURNAL.problem) and not JOURNAL.has(tid) and w.get("undo"):
            log(tr("e.recover_tweak", title=w.get("title") or entry_title(tid)))
            failed = _rollback(w["undo"], log)
            res.update(tweak=tid, records=len(w["undo"]), failed=len(failed))
            if failed:  # не вдалося — у журнал, щоб повернути пізніше (зокрема через OptimaX-Rescue.cmd)
                try:
                    JOURNAL.put(tid, failed, title=w.get("title"), group=w.get("group"))
                except JournalError:  # 7.5.1: журнал не записався — попередній запис лишається до наступного запуску
                    keep = True
        elif not w.get("fresh") and JOURNAL.has(tid) and w.get("undo"):
            # 7.1.1: обірвалося повторне застосування того, що вже є в журналі. Нові зміни цього застосування
            # (нові пристрої, задачі) дописуємо до запису — інакше їх ніщо не поверне; для вже записаних параметрів
            # лишається найперший знімок (Journal.put)
            try:
                JOURNAL.put(tid, [r for r in w["undo"] if valid_undo(r)], title=w.get("title"), group=w.get("group"))
            except JournalError:  # аудит 7.9: як і вище — журнал не записався, попередній запис не видаляємо
                keep = True
        if not keep:
            JOURNAL.abort()
    op = JOURNAL.op()
    if op:
        ids = op_pending(op)
        if ids:
            res.update(op=op, ids=ids)
        else:
            JOURNAL.end_op()  # нічого не лишилося — і пропонувати нічого
    return res


@_serial
def undo_or_default(t: Tweak, log: Callable) -> dict:
    log(f"\n[↩] {t.title}")
    # 7.9 (аудит): уже повернув Rescue — готово: типові значення Windows (t.off) затерли б ваше початкове
    res = bool(_undone_outside([t.id], log))
    invalidate_live()
    res = res or undo_one(t.id, log)
    if res == "partial":
        log(tr("e.undo_partial", n=len((JOURNAL.get(t.id) or {}).get("undo", []))))
        return {"undone": 0, "partial": 1}
    if res:
        log(tr("e.undone"))
        return {"undone": 1, "partial": 0}
    if t.off:
        ctx = Ctx(log)
        ctx.begin()
        for op in t.off:
            exec_op(op, ctx)
        if ctx.failed:  # 6.14: справжній результат, а не завжди «відкочено 1»
            log(tr("e.undo_partial", n=len(ctx.failed)))
            return {"undone": 0, "partial": 1, "defaults": True}
        log(tr("e.defaults"))
        return {"undone": 1, "partial": 0, "defaults": True}
    log(tr("e.nothing"))
    return {"undone": 0, "partial": 0}
