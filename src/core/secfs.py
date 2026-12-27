"""
OptimaX — безпечні шляхи для програми з правами адміністратора (6.7).

OptimaX працює як адміністратор, а значить усе, що вона читає й запускає, мусить лежати там, куди звичайна програма
користувача (без прав адміністратора) не може писати. Інакше будь-яка така програма підкидає свій файл — і OptimaX
виконує його з правами адміністратора чи SYSTEM. Тут зібрано те, що для цього потрібно:

• Справжні системні папки. ProgramData, SystemRoot, ComSpec, PSModulePath — змінні середовища, і користувач може
  перевизначити їх для себе (HKCU\\Environment); процес з правами адміністратора успадковує їх. Тому папки беремо
  з Windows API (SHGetKnownFolderPath, GetSystemDirectory), а змінні середовища процесу виправляємо на старті.
• Повні шляхи до системних програм (powershell.exe, schtasks, icacls…). Windows шукає програму, названу лише на ім'я,
  спершу в папці самої програми й у поточній папці — у портативної версії це, наприклад, «Завантаження».
• Захищені папки в ProgramData. За замовчуванням у ProgramData будь-хто може створити папку (і стати її власником),
  а в підпапках — створювати файли. secure_dir() робить папку власністю адміністраторів, лишає запис лише
  адміністраторам і SYSTEM, а підкинуте посилання (junction) замість папки відкладає вбік.
• Довірене розташування exe: задачі планувальника з правами адміністратора чи SYSTEM запускають лише копію OptimaX
  з Program Files — портативний exe у «Завантаженнях» може підмінити будь-яка програма.

Модуль не залежить від engine (engine імпортує його першим) і поза Windows нічого не робить.
"""
from __future__ import annotations

import ctypes
import ipaddress
import os
import stat
import subprocess
import sys
import tempfile
import threading
import time

IS_WIN = sys.platform == "win32"
CREATE_NO_WINDOW = 0x08000000

SID_SYSTEM = "S-1-5-18"
SID_ADMINS = "S-1-5-32-544"
SID_USERS = "S-1-5-32-545"
SID_TRUSTED_INSTALLER = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
TRUSTED_OWNERS = frozenset({SID_SYSTEM, SID_ADMINS, SID_TRUSTED_INSTALLER})

FOLDERID = {
    "ProgramData": "{62AB5D82-FDC1-4DC3-A9DD-070D1D495D97}",
    "ProgramFiles": "{905E63B6-C1BF-494E-B29C-65B732D3D21A}",
    "ProgramFilesX64": "{6D809377-6AF0-444B-8957-A3773F02200E}",
    "ProgramFilesX86": "{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}",
    "Windows": "{F38BF404-1D43-42F2-9305-67DE0B28FC23}",
    "LocalAppData": "{F1B32785-6FBA-4FCF-9D55-7B8E7F157091}",
    "Documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",  # 7.8: файли налаштувань ігор (gamepresets)
    "SavedGames": "{4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4}",
}

MARK = ".optimax-secured"
SCHEME = "1"  # версія схеми захисту: зміниться — папки захистяться ще раз
APP = "OptimaX"

_LOCK = threading.RLock()
_DONE: set = set()  # папки, уже перевірені в цьому процесі
_CACHE: dict = {}


# ───────────────────────── системні папки ─────────────────────────
def _known_folder(name: str) -> str:
    if not IS_WIN:
        return ""
    if name in _CACHE:
        return _CACHE[name]
    path = ""
    try:
        class GUID(ctypes.Structure):
            _fields_ = [("d1", ctypes.c_uint32), ("d2", ctypes.c_uint16), ("d3", ctypes.c_uint16),
                        ("d4", ctypes.c_ubyte * 8)]
        guid = GUID()
        ole32, shell32 = ctypes.windll.ole32, ctypes.windll.shell32
        if ole32.CLSIDFromString(ctypes.c_wchar_p(FOLDERID[name]), ctypes.byref(guid)) == 0:
            out = ctypes.c_void_p()
            if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(out)) == 0 and out.value:
                path = ctypes.wstring_at(out.value)
                ole32.CoTaskMemFree(out)
    except Exception:  # noqa: BLE001 — старий Windows, урізана збірка: нижче є запасний варіант
        path = ""
    if path and not os.path.isabs(path):
        path = ""
    _CACHE[name] = path
    return path


def windows_dir() -> str:
    if not IS_WIN:
        return ""
    p = _known_folder("Windows")
    if not p:
        try:
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.kernel32.GetWindowsDirectoryW(buf, 260) and os.path.isabs(buf.value):
                p = buf.value
        except Exception:  # noqa: BLE001
            p = ""
    return p or r"C:\Windows"


def system_dir() -> str:
    """Справжня System32 (не з %SystemRoot%, яке користувач може перевизначити)."""
    if not IS_WIN:
        return ""
    if "System32" in _CACHE:
        return _CACHE["System32"]
    p = ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260) and os.path.isabs(buf.value):
            p = buf.value
    except Exception:  # noqa: BLE001
        p = ""
    p = p or os.path.join(windows_dir(), "System32")
    _CACHE["System32"] = p
    return p


def program_data() -> str:
    if not IS_WIN:
        return ""
    return _known_folder("ProgramData") or os.environ.get("ProgramData") or r"C:\ProgramData"


def program_files_dirs() -> list:
    out = []
    for n in ("ProgramFiles", "ProgramFilesX64", "ProgramFilesX86"):
        p = _known_folder(n)
        if p and p not in out:
            out.append(p)
    return out


def local_appdata() -> str:
    """Справжня %LOCALAPPDATA% поточного користувача (з Windows API, а не зі змінної середовища)."""
    return _known_folder("LocalAppData") if IS_WIN else ""


def user_temp() -> str:
    """7.1.1: справжня тимчасова папка користувача (%LOCALAPPDATA%\\Temp) — для очищення. Змінну TEMP процесу з
    правами адміністратора OptimaX перенаправляє в захищену папку (pin_temp), а саме значення TEMP користувач міг
    перевизначити (HKCU\\Environment) на будь-яку папку, вміст якої тоді видалявся б з правами адміністратора."""
    la = local_appdata()
    return os.path.join(la, "Temp") if la else ""


def data_root() -> str:
    """%ProgramData%\\OptimaX — спільна папка програми з правами адміністратора й служб SYSTEM."""
    return os.path.join(program_data(), APP)


_PS_DIR = os.path.join("WindowsPowerShell", "v1.0")


def sysexe(name: str) -> str:
    """Повний шлях до системної програми (powershell.exe, schtasks, icacls…), якщо вона є в System32; інакше — як є.
    Шлях із папкою не змінюється."""
    if not IS_WIN or not name or os.path.dirname(name):
        return name
    base = name if os.path.splitext(name)[1] else name + ".exe"
    sd = system_dir()
    if base.lower() == "powershell.exe":
        cand = os.path.join(sd, _PS_DIR, base)
    else:
        cand = os.path.join(sd, base)
    return cand if os.path.isfile(cand) else name


def explorer_exe() -> str:
    """7.1.1: повний шлях до explorer.exe. Він лежить у папці Windows, а не в System32 (sysexe його не знайде), а
    за самим ім'ям Windows шукає програму спершу в папці OptimaX.exe і в поточній — у портативної версії це
    «Завантаження», куди будь-яка програма може покласти свій explorer.exe."""
    if not IS_WIN:
        return "explorer.exe"
    return os.path.join(windows_dir(), "explorer.exe")


def open_external(target: str) -> bool:
    """7.3: адреса, папка чи документ — через explorer.exe, тобто обробником самого користувача, без прав
    адміністратора. os.startfile / webbrowser / QDesktopServices з процесу OptimaX (адміністратор) беруть обробник
    і з HKCU\\Software\\Classes, який може переписати будь-яка програма користувача (так обходять UAC через
    ms-settings:), — і запустили б його з правами адміністратора. -> чи вдалося запустити."""
    target = str(target or "").strip()
    if not target or "\x00" in target:
        return False
    if not IS_WIN:
        import webbrowser
        url = target if ":" in target.split("/", 1)[0] else "file://" + os.path.abspath(target)
        try:
            return bool(webbrowser.open(url))
        except Exception:
            return False
    try:
        subprocess.Popen([explorer_exe(), target])
        return True
    except OSError:
        return False


def ps_module_path() -> str:
    """Лише системні модулі PowerShell. Типовий PSModulePath починається з Documents\\WindowsPowerShell\\Modules
    користувача — модуль, підкинутий туди, PowerShell з правами адміністратора завантажив би сам."""
    parts = [os.path.join(system_dir(), _PS_DIR, "Modules")]
    for pf in program_files_dirs()[:1]:
        parts.append(os.path.join(pf, "WindowsPowerShell", "Modules"))
    return ";".join(parts)


PATHEXT = ".COM;.EXE;.BAT;.CMD"


def _system_path() -> list:
    """Системний PATH з HKLM (без PATH користувача), зі змінними, розгорнутими вже за справжніми значеннями."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment") as k:
            val, _t = winreg.QueryValueEx(k, "Path")
        return [winreg.ExpandEnvironmentStrings(p.strip()) for p in str(val).split(";") if p.strip()]
    except OSError:
        return []


# Змінні користувача, які OptimaX справді потрібні: його папки, проксі, масштаб і вибір карти для Mesa (мають лише
# назву, а не шлях до бібліотеки). Шляхи й TEMP нижче однаково замінюються на справжні.
USER_ENV_KEEP = frozenset((
    "appdata", "localappdata", "userprofile", "username", "userdomain", "userdomain_roamingprofile", "homedrive",
    "homepath", "logonserver", "sessionname", "clientname", "path", "pathext", "temp", "tmp", "onedrive",
    "onedriveconsumer", "onedrivecommercial", "http_proxy", "https_proxy", "all_proxy", "no_proxy", "qt_scale_factor",
    "mesa_d3d12_default_adapter_name", "gallium_driver"))


def _env_values(hive: str, sub: str) -> dict:
    import winreg
    out = {}
    try:
        with winreg.OpenKey(getattr(winreg, hive), sub) as k:
            for i in range(winreg.QueryInfoKey(k)[1]):
                name, val, _t = winreg.EnumValue(k, i)
                out[name] = str(val)
    except OSError:
        pass
    return out


# 7.9 (аудит 2): стандартні змінні процесу Windows, яких немає серед системних змінних HKLM, і прапорці, які OptimaX
# передає своїм процесам (SHIM_MCCOMPAT — gpuselect; решта — перемикачі збірки й тестів, лише 0/1)
PROCESS_ENV = frozenset((
    "allusersprofile", "commonprogramfiles", "commonprogramfiles(x86)", "commonprogramw6432", "computername", "comspec",
    "driverdata", "number_of_processors", "os", "processor_architecture", "processor_architew6432",
    "processor_identifier", "processor_level", "processor_revision", "programdata", "programfiles", "programfiles(x86)",
    "programw6432", "psmodulepath", "public", "safeboot_option", "systemdrive", "systemroot", "userdnsdomain", "windir",
    "nodefaultcurrentdirectoryinexepath", "shim_mccompat", "optimax_native", "optimax_bench_fast"))
# те, чим завантажувач PyInstaller передає дочірньому процесу розпаковану папку й заставку: без них OptimaX не стартує
_BOOT_ENV = ("_pyi_", "_meipass")
# запуск із вихідного коду (розробка, тести, CI): тут середовище й так керує самим Python
_DEV_ENV = ("python", "optimax_", "fake_", "github_", "runner_", "virtual_env", "coverage")


def _bundled(value: str) -> bool:
    """Усі шляхи — у папці самої програми: QT_PLUGIN_PATH і QML2_IMPORT_PATH задає PyInstaller (pyi_rth_pyqt6) ще до
    нашого коду, і без них у зібраній OptimaX не відкрилося б жодне вікно. Чужі шляхи сюди не проходять."""
    base = getattr(sys, "_MEIPASS", "")
    parts = str(value).split(os.pathsep)
    return bool(base) and all(os.path.isabs(p) and is_under(p, base) for p in parts)


def _env_ok(name: str) -> bool:
    n = name.lower()
    if n in USER_ENV_KEEP or n in PROCESS_ENV or n.startswith(_BOOT_ENV):
        return True
    return not getattr(sys, "frozen", False) and (n.startswith(_DEV_ENV) or n in ("qt_qpa_platform", "ci"))


def scrub_env(env, system: dict) -> list:
    """7.9 (аудит): змінні, які задав собі користувач (HKCU\\Environment), — туди пише будь-яка його програма, а процес з
    правами адміністратора їх успадковує: OPENSSL_CONF, QT_QPA_PLATFORM_PLUGIN_PATH чи COR_PROFILER_PATH завантажили б
    чужу бібліотеку в OptimaX або в її PowerShell. 7.9 (аудит 2): лишаємо за переліком дозволених, а не прибираємо
    знайдені в реєстрі: змінні сеансу лежать ще й у підрозділах Volatile Environment, а значення могли вже стерти.
    Системні (HKLM) — зі значенням HKLM, потрібні й стандартні — як є, решту — геть. -> прибрані чи виправлені."""
    sysval = {n.lower(): v for n, v in system.items()}
    gone = []
    for name in list(env):
        # «=C:» — поточні папки дисків cmd.exe
        if name.startswith("=") or name.lower() in USER_ENV_KEEP or _bundled(env[name]):
            continue
        if name.lower() in sysval:
            val = os.path.expandvars(sysval[name.lower()])
            if env[name] == val:
                continue
            env[name] = val
        elif _env_ok(name):
            continue
        else:
            del env[name]
        gone.append(name)
    return gone


def pin_environment() -> None:
    """Змінні середовища, які успадкують усі запущені OptimaX процеси, — на справжні системні значення."""
    if not IS_WIN:
        return
    wd, sd, pd = windows_dir(), system_dir(), program_data()
    env = os.environ
    env["SystemRoot"] = wd  # до scrub_env: системні змінні розгортаються через них
    env["windir"] = wd
    env["SystemDrive"] = os.path.splitdrive(wd)[0] or "C:"
    scrub_env(env, _env_values("HKEY_LOCAL_MACHINE", r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"))
    env["ComSpec"] = os.path.join(sd, "cmd.exe")  # subprocess(shell=True) запускає саме %ComSpec%
    env["ProgramData"] = pd
    env["ALLUSERSPROFILE"] = pd
    env["NoDefaultCurrentDirectoryInExePath"] = "1"  # cmd.exe не шукатиме програми в поточній папці
    env["PSModulePath"] = ps_module_path()
    # 7.1.1: SystemDrive (вище), Program Files і LOCALAPPDATA теж підставляються в шляхи й команди (chkdsk, cctk.exe,
    # кеші шейдерів) — їх користувач так само може перевизначити для себе
    pf, pf64, pf86 = (_known_folder(n) for n in ("ProgramFiles", "ProgramFilesX64", "ProgramFilesX86"))
    for name, val in (("ProgramFiles", pf), ("ProgramW6432", pf64 or pf), ("ProgramFiles(x86)", pf86),
                      ("CommonProgramFiles", pf and os.path.join(pf, "Common Files")),
                      ("CommonProgramW6432", (pf64 or pf) and os.path.join(pf64 or pf, "Common Files")),
                      ("CommonProgramFiles(x86)", pf86 and os.path.join(pf86, "Common Files")),
                      ("LOCALAPPDATA", local_appdata())):
        if val:
            env[name] = val
    front = [sd, wd, os.path.join(sd, "Wbem"), os.path.join(sd, _PS_DIR)]
    # 7.3: лише системний PATH (HKLM) і стандартний PATHEXT. PATH і PATHEXT користувача (HKCU\Environment) пише
    # будь-яка його програма: «.BAT» у PATHEXT і powercfg.bat у %LOCALAPPDATA%\Microsoft\WindowsApps (вона в PATH
    # користувача) — і cmd.exe чи PowerShell запустили б цей файл замість powercfg.exe з правами адміністратора
    rest = [p for p in _system_path() if p and p not in front]
    env["PATH"] = os.pathsep.join(front + rest)
    env["PATHEXT"] = PATHEXT


def pin_temp() -> str:
    """7.1.1: TEMP/TMP процесу з правами адміністратора — захищена %ProgramData%\\OptimaX\\tmp. У звичайній %TEMP%
    будь-яка програма користувача може підмінити файл між записом і читанням (результати тестів, профіль WPR, звіт
    батареї) або поставити посилання на місці файлу, який OptimaX з правами адміністратора перезапише чи видалить.
    Дочірні процеси (тести, перевірка відеокарти) успадковують цю папку. -> шлях або "" (лишилася як була)."""
    if not (IS_WIN and is_admin()):
        return ""
    try:
        d = secure_dir(os.path.join(data_root(), "tmp"), users_read=True)
    except (OSError, ValueError):
        return ""
    os.environ["TEMP"] = os.environ["TMP"] = d
    tempfile.tempdir = None  # tempfile кешує папку з першого виклику
    return d


def _machine_certs(store: str) -> list:
    """Сертифікати комп'ютера (LocalMachine) зі сховища ROOT чи CA у DER. Писати туди може лише адміністратор."""
    class Cert(ctypes.Structure):
        _fields_ = [("enc", ctypes.c_uint32), ("data", ctypes.c_void_p), ("size", ctypes.c_uint32),
                    ("info", ctypes.c_void_p), ("store", ctypes.c_void_p)]
    c32 = ctypes.WinDLL(os.path.join(system_dir(), "crypt32.dll"))
    c32.CertOpenStore.restype = ctypes.c_void_p
    c32.CertOpenStore.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p]
    c32.CertEnumCertificatesInStore.restype = ctypes.POINTER(Cert)
    c32.CertEnumCertificatesInStore.argtypes = [ctypes.c_void_p, ctypes.POINTER(Cert)]
    c32.CertCloseStore.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    # CERT_STORE_PROV_SYSTEM_W; LOCAL_MACHINE | READONLY | OPEN_EXISTING
    h = c32.CertOpenStore(10, 0, None, 0x20000 | 0x8000 | 0x4000, store)
    if not h:
        return []
    out = []
    try:
        p = c32.CertEnumCertificatesInStore(h, None)
        while p:
            if p.contents.enc & 1:  # X509_ASN_ENCODING
                out.append(ctypes.string_at(p.contents.data, p.contents.size))
            p = c32.CertEnumCertificatesInStore(h, p)  # попередній запис звільняє сама
    finally:
        c32.CertCloseStore(h, 0)
    return out


def tls_context():
    """7.9 (аудит): перевірка сертифікатів для оновлень OptimaX — лише за сховищем комп'ютера. Звичайний контекст
    Python довіряє й проміжним сертифікатам користувача (CurrentUser\\CA), які будь-яка програма додає без запиту."""
    import ssl
    if IS_WIN:
        ctx, n = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), 0
        ctx.verify_flags |= getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0)
        try:
            for der in _machine_certs("ROOT") + _machine_certs("CA"):
                try:
                    ctx.load_verify_locations(cadata=der)
                    n += 1
                except ssl.SSLError:  # поодинокий сертифікат, якого OpenSSL не розбирає
                    continue
        except (OSError, AttributeError):
            n = 0
        if n:
            return ctx
    return ssl.create_default_context()


PS_QUOTES = "'\u2018\u2019\u201a\u201b"


def psq(s) -> str:
    """Рядок у одинарних лапках PowerShell. 7.1.1: PowerShell вважає одинарною лапкою не лише ', а й ‘ ’ ‚ ‛
    (U+2018–U+201B) — подвоювати треба кожну з них, інакше рядок закінчується раніше і решта стає командою."""
    out = str(s)
    for q in PS_QUOTES:
        out = out.replace(q, q + q)
    return "'" + out + "'"


def ps_ips(servers) -> str:
    """7.1.1: DNS-адреси для PowerShell — лише справжні IP, кожна в лапках psq. Адреси беруться з реєстру адаптерів і
    dns-backup.json — це дані, а не частина команди."""
    ok = []
    for s in servers:
        try:
            ipaddress.ip_address(str(s).split("%")[0])
        except ValueError:
            continue
        ok.append(psq(s))
    return ",".join(ok)


# ───────────────────────── власник, посилання, розташування ─────────────────────────
def is_admin() -> bool:
    if not IS_WIN:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def owner_sid(path: str):
    """SID власника файлу чи папки ('S-1-5-32-544') або None, якщо дізнатися не вдалося."""
    if not IS_WIN:
        return None
    try:
        adv, k32 = ctypes.windll.advapi32, ctypes.windll.kernel32
        owner, sd = ctypes.c_void_p(), ctypes.c_void_p()
        rc = adv.GetNamedSecurityInfoW(ctypes.c_wchar_p(path), 1, 1, ctypes.byref(owner), None, None, None,
                                       ctypes.byref(sd))  # SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION
        if rc != 0 or not owner.value:
            return None
        s = ctypes.c_void_p()
        try:
            if not adv.ConvertSidToStringSidW(owner, ctypes.byref(s)) or not s.value:
                return None
            sid = ctypes.wstring_at(s.value)
            k32.LocalFree(s)
        finally:
            k32.LocalFree(sd)
        return sid if isinstance(sid, str) and sid.startswith("S-1-") else None
    except Exception:  # noqa: BLE001
        return None


def user_sid() -> str:
    """7.9 (аудит 2): SID облікового запису, від імені якого працює OptimaX (саме його реєстр — HKCU). "" — невідомо."""
    if not IS_WIN:
        return ""
    if "sid" in _CACHE:
        return _CACHE["sid"]
    sid = ""
    try:
        adv, k32 = ctypes.WinDLL("advapi32"), ctypes.WinDLL("kernel32")
        vp, dw = ctypes.c_void_p, ctypes.c_uint32
        k32.GetCurrentProcess.restype = vp
        k32.CloseHandle.argtypes = k32.LocalFree.argtypes = [vp]
        k32.LocalFree.restype = vp
        adv.OpenProcessToken.argtypes = [vp, dw, ctypes.POINTER(vp)]
        adv.GetTokenInformation.argtypes = [vp, ctypes.c_int, vp, dw, ctypes.POINTER(dw)]
        adv.ConvertSidToStringSidW.argtypes = [vp, ctypes.POINTER(vp)]
        tok, n, buf, s = vp(), dw(), (vp * 32)(), vp()
        if adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0008, ctypes.byref(tok)):  # TOKEN_QUERY
            try:
                # TokenUser: перше поле — вказівник на SID (сам він у тому ж буфері, до 68 байтів)
                if (adv.GetTokenInformation(tok, 1, buf, ctypes.sizeof(buf), ctypes.byref(n))
                        and adv.ConvertSidToStringSidW(buf[0], ctypes.byref(s)) and s.value):
                    sid = ctypes.wstring_at(s.value)
                    k32.LocalFree(s)
            finally:
                k32.CloseHandle(tok)
    except Exception:  # noqa: BLE001 — без SID усе працює, як до 7.9
        sid = ""
    _CACHE["sid"] = sid if sid.startswith("S-1-") else ""
    return _CACHE["sid"]


def trusted_owner(path: str) -> bool:
    return owner_sid(path) in TRUSTED_OWNERS


def is_reparse(path: str) -> bool:
    """Посилання (symlink, junction): переходити за ним не можна — воно могло вести будь-куди."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)) or stat.S_ISLNK(st.st_mode)


def hold_dir(path: str):
    """7.9 (аудит 2): дескриптор папки зі спільним доступом лише на читання й запис: поки він відкритий, папку ніхто
    не перейменує, не видалить і не підмінить посиланням (як updater._hold для файлу). OSError — не відкрилася, це
    посилання чи не папка. Поза Windows — None."""
    if not IS_WIN:
        return None
    from ctypes import wintypes

    class Info(ctypes.Structure):  # BY_HANDLE_FILE_INFORMATION
        _fields_ = [("attrs", wintypes.DWORD), ("rest", wintypes.DWORD * 12)]
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                wintypes.DWORD, wintypes.HANDLE]
    k32.GetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    # FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES (лише з атрибутами спільний доступ не діє); FILE_SHARE_READ | WRITE;
    # OPEN_EXISTING; FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT — саме посилання, а не його ціль
    h = k32.CreateFileW(os.path.abspath(path), 0x81, 0x3, None, 3, 0x02200000, None)
    if not h or h == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    info = Info()
    if not k32.GetFileInformationByHandle(h, ctypes.byref(info)) or info.attrs & 0x410 != 0x10:
        release_dir(h)
        raise OSError(f"{path}: reparse point")
    return h


def release_dir(h) -> None:
    if h:
        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(h))


def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p)).rstrip("\\/")


def is_under(path: str, folder: str) -> bool:
    if not path or not folder:
        return False
    p, f = _norm(path), _norm(folder)
    return p == f or p.startswith(f + os.sep)


# 7.8 (аудит): папки всередині Windows, куди звичайний користувач МОЖЕ створювати файли (за замовчуванням Windows).
# exe звідти — не «системний», хоч і лежить у C:\Windows
WIN_WRITABLE = ("Temp", "Tasks", "tracing", r"Registration\CRMLog", r"debug\WIA", r"PLA\Reports", r"PLA\Rules",
                r"PLA\Templates", r"ServiceProfiles\LocalService\AppData\Local\Temp",
                r"System32\Tasks", r"System32\Tasks_Migrated", r"System32\FxsTmp", r"System32\com\dmp",
                r"System32\spool\PRINTERS", r"System32\spool\SERVERS", r"System32\spool\drivers\color",
                r"System32\Microsoft\Crypto\RSA\MachineKeys", r"System32\LogFiles\WMI",
                r"SysWOW64\Tasks", r"SysWOW64\FxsTmp", r"SysWOW64\com\dmp")


def trusted_location(path: str) -> bool:
    """exe лежить у Program Files чи Windows — туди звичайна програма користувача писати не може (крім WIN_WRITABLE)."""
    if not IS_WIN or not path:
        return False
    real = os.path.realpath(path)
    win = windows_dir()
    if win and is_under(real, win):
        return not any(is_under(real, os.path.join(win, *sub.split("\\"))) for sub in WIN_WRITABLE)
    return any(is_under(real, d) for d in program_files_dirs())


def self_trusted() -> bool:
    """Чи можна задачам планувальника з правами адміністратора запускати саме цю копію OptimaX."""
    if not IS_WIN:
        return True
    if not getattr(sys, "frozen", False):
        return trusted_location(sys.executable) and trusted_location(os.path.abspath(sys.argv[0] or ""))
    return trusted_location(sys.executable)


def system_target(path: str) -> bool:
    """Шлях веде в системну папку Windows (з урахуванням посилань): класти туди файли з папки гри не можна."""
    if not IS_WIN or not path:
        return False
    real = os.path.realpath(path)
    return is_under(real, windows_dir()) or os.path.dirname(real.rstrip("\\/")) == real.rstrip("\\/")


# ───────────────────────── захищені папки в ProgramData ─────────────────────────
def _icacls(*args) -> int:
    try:
        p = subprocess.run([sysexe("icacls")] + list(args), capture_output=True, timeout=120,
                           creationflags=CREATE_NO_WINDOW if IS_WIN else 0, cwd=system_dir() or None)
        return p.returncode
    except Exception:  # noqa: BLE001
        return -1


def _grants(users_read: bool) -> list:
    g = [f"*{SID_SYSTEM}:(OI)(CI)F", f"*{SID_ADMINS}:(OI)(CI)F"]
    if users_read:
        g.append(f"*{SID_USERS}:(OI)(CI)RX")
    return g


def harden(path: str, users_read: bool = True, children: bool = True) -> bool:
    """Власник — адміністратори; дозволи — лише SYSTEM і адміністратори (+ читання для користувачів).
    children — те саме для вмісту (файли, підкинуті туди раніше, коли папка ще була відкрита для запису)."""
    if not IS_WIN:
        return True
    ok = _icacls(path, "/setowner", f"*{SID_ADMINS}", "/C", "/Q") == 0
    _icacls(path, "/reset", "/C", "/Q")  # прибрати чужі явні дозволи
    ok = _icacls(path, "/inheritance:r", "/grant:r", *_grants(users_read), "/C", "/Q") == 0 and ok
    if children and os.listdir(path):
        _icacls(os.path.join(path, "*"), "/setowner", f"*{SID_ADMINS}", "/T", "/C", "/Q")
        _icacls(os.path.join(path, "*"), "/reset", "/T", "/C", "/Q")  # вміст успадковує дозволи папки
    return ok


def _marked(path: str) -> bool:
    m = os.path.join(path, MARK)
    try:
        if is_reparse(m) or not os.path.isfile(m) or not trusted_owner(m):
            return False
        with open(m, encoding="ascii") as f:
            return f.read().strip() == SCHEME
    except (OSError, ValueError):
        return False


def _mark(path: str) -> None:
    m = os.path.join(path, MARK)
    try:
        if os.path.lexists(m):
            os.remove(m)
        with open(m, "x", encoding="ascii") as f:
            f.write(SCHEME)
    except OSError:
        pass


def _quarantine(path: str, log=None) -> None:
    """Посилання чи файл на місці нашої папки — відкладаємо (перейменовуємо саме посилання, не те, куди воно веде)."""
    n, dest = 0, f"{path}.untrusted-{int(time.time())}"
    while os.path.lexists(dest):
        n += 1
        dest = f"{path}.untrusted-{int(time.time())}-{n}"
    os.rename(path, dest)
    if log:
        log(f"  ⚠ {os.path.basename(path)}: {os.path.basename(dest)}")


def _chain(path: str) -> list:
    root = data_root()
    rel = os.path.relpath(os.path.abspath(path), os.path.abspath(root))  # без normcase: назви папок як задано
    out, cur = [root], root
    if rel != ".":
        for part in rel.split(os.sep):
            cur = os.path.join(cur, part)
            out.append(cur)
    return out


def secure_dir(path: str, users_read: bool = True, log=None) -> str:
    """Створює (за потреби) і захищає папку всередині %ProgramData%\\OptimaX. -> шлях.
    Поза Windows і без прав адміністратора — просто створює папку."""
    path = os.path.normpath(path)
    if not (IS_WIN and is_admin()):
        os.makedirs(path, exist_ok=True)
        return path
    if not is_under(path, data_root()):
        raise ValueError(f"{path} is outside {data_root()}")
    key = (_norm(path), users_read)
    with _LOCK:
        if key in _DONE:
            return path
        chain = _chain(path)
        for i, p in enumerate(chain):
            leaf = i == len(chain) - 1
            if os.path.lexists(p) and (is_reparse(p) or not os.path.isdir(p)):
                _quarantine(p, log)
            elif os.path.isdir(p) and not _marked(p):
                # 7.1.1: у ProgramData звичайний користувач може створити папку заздалегідь, до першого запуску
                # OptimaX, і покласти туди «журнал відкату». Захистити таку папку на місці — означає залишити
                # підкинутий вміст; тож чужу (власник — не SYSTEM/адміністратори) відкладаємо й створюємо нову.
                sid = owner_sid(p)
                if sid is not None and sid not in TRUSTED_OWNERS:
                    _quarantine(p, log)
            if not os.path.isdir(p):
                os.mkdir(p)
            if not _marked(p) or (leaf and not trusted_owner(p)):
                # корінь — без вмісту: у ньому є папки з власними, суворішими дозволами (фільтр реклами, шари)
                ok = harden(p, users_read=users_read or not leaf, children=leaf and p != chain[0])
                if ok:
                    _mark(p)
                elif leaf:
                    # 6.17: дозволи не стали — папку, куди можуть писати користувачі, не віддаємо як захищену
                    # (раніше мітка ставилась і після невдалого icacls, і повторної спроби вже не було)
                    raise PermissionError(f"icacls failed for {p}")
        _DONE.add(key)
    return path


def remove_then_create(path: str, mode: str = "w", **kw):
    """Відкрити новий файл: якщо на його місці вже щось лежить (чужий файл чи посилання), спершу прибрати.
    Відкриття з "x" не піде за посиланням і не допише чужий файл, який зберіг би чужого власника."""
    if os.path.lexists(path):
        os.remove(path)
    return open(path, mode.replace("w", "x"), **kw)
