"""
OptimaX Hardware Center — аналіз дампів синіх екранів (cdb.exe) і пристрої з помилкою драйвера.

cdb.exe (консольний налагоджувач із Debugging Tools for Windows) у складі OptimaX не постачається — це сотні мегабайтів
і ліцензія Microsoft на розповсюдження. OptimaX шукає вже встановлений: поруч із програмою (tools\\cdb\\cdb.exe — якщо
його туди поклали), у Windows SDK (Windows Kits\\10\\Debuggers\\x64). 6.17: лише там, куди звичайна програма
користувача писати не може (Program Files, Windows) — не з PATH і не з портативної папки, бо cdb запускається з правами
адміністратора. Без cdb лишається розбір за кодом помилки з заголовка дампу (crashlog.py), як і раніше.

З cdb: `cdb -z <дамп> -c "!analyze -v; q"` із символами з офіційного сервера Microsoft
(srv*<кеш>*https://msdl.microsoft.com/download/symbols). Дамп відкривається лише для читання; мінідампи для певності
копіюються в тимчасову папку й аналізуються з копії. З виводу беремо BUGCHECK_CODE, MODULE_NAME, IMAGE_NAME,
FAILURE_BUCKET_ID, PROCESS_NAME, STACK_TEXT і підозрюваний драйвер (.sys).
"""
from __future__ import annotations

import optimax_path  # корінь репозиторію (запуск із вихідного коду)
import glob
import os
import re
import shutil
import subprocess
import tempfile
import time

import engine as E
from i18n import tr

SYMBOLS_URL = "https://msdl.microsoft.com/download/symbols"
CDB_TIMEOUT = 600
MEMORY_DMP = os.path.join(__import__("secfs").windows_dir() or r"C:\Windows", "MEMORY.DMP")  # 7.4: не %SystemRoot%
FIELDS = ("BUGCHECK_CODE", "BUGCHECK_STR", "MODULE_NAME", "IMAGE_NAME", "FAILURE_BUCKET_ID", "PROCESS_NAME",
          "SYMBOL_NAME", "DEFAULT_BUCKET_ID")


def _app_dir() -> str:
    import sys
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return optimax_path.ROOT  # 7.5.3: модуль лежить у папці, корінь — вище


def _pf_dirs() -> tuple:
    """(Program Files (x86), Program Files) — з Windows API (secfs), а не зі змінних середовища, які користувач
    може перевизначити для себе (HKCU\\Environment)."""
    import secfs as SF
    known = {n: SF._known_folder(n) for n in ("ProgramFilesX86", "ProgramFiles")}
    return (known["ProgramFilesX86"] or r"C:\Program Files (x86)", known["ProgramFiles"] or r"C:\Program Files")


def cdb_candidates() -> list:
    pf86, pf = _pf_dirs()
    app = _app_dir()
    return [os.path.join(app, "tools", "cdb", "cdb.exe"), os.path.join(app, "cdb", "cdb.exe"),
            os.path.join(app, "cdb.exe"),
            os.path.join(pf86, "Windows Kits", "10", "Debuggers", "x64", "cdb.exe"),
            os.path.join(pf, "Windows Kits", "10", "Debuggers", "x64", "cdb.exe"),
            os.path.join(pf86, "Windows Kits", "8.1", "Debuggers", "x64", "cdb.exe")]


def _trusted(path: str) -> bool:
    """Як apps.trusted_tool: файл у Program Files чи Windows, не посилання, власник — SYSTEM/адміністратори/TI."""
    import secfs as SF
    return (bool(path) and os.path.isfile(path) and not SF.is_reparse(path) and SF.trusted_location(path)
            and SF.trusted_owner(path))


def find_cdb() -> str:
    """Шлях до cdb.exe або "" (на Windows: поруч із встановленою програмою, Windows SDK, WinDbg з Microsoft Store).
    6.17: кожен кандидат — лише з довіреного розташування (_trusted: Program Files чи Windows, власник —
    адміністратори/SYSTEM/TrustedInstaller). PATH не переглядаємо: туди будь-яка програма користувача може додати
    свою папку з «cdb.exe», а копія поруч із портативною OptimaX (напр. у «Завантаженнях») так само не захищена."""
    if not E.IS_WIN:
        return ""
    for p in cdb_candidates():
        if _trusted(p):
            return p
    for p in sorted(glob.glob(os.path.join(_pf_dirs()[1], "WindowsApps", "Microsoft.WinDbg_*", "amd64", "cdb.exe")),
                    reverse=True):
        if _trusted(p):
            return p  # WinDbg з Microsoft Store (якщо папка взагалі читається)
    return ""


def list_dumps() -> dict:
    import crashlog as CL
    out = []
    for d in CL.dumps() if E.IS_WIN else _demo_dumps():
        name, text = CL.describe_code(d.get("code") or 0) if d.get("code") else ("", "")
        out.append(dict(d, path=os.path.join(CL.DUMP_DIR, d["name"]) if E.IS_WIN else d["name"],
                        code_text=f"0x{d['code']:X} {name}".strip() if d.get("code") else ""))
    if E.IS_WIN and os.path.isfile(MEMORY_DMP):
        try:
            st = os.stat(MEMORY_DMP)
            out.append(dict(name="MEMORY.DMP", path=MEMORY_DMP, ts=int(st.st_mtime), size=st.st_size,
                            code=CL.dump_code(MEMORY_DMP), code_text=""))
        except OSError:
            pass
    return dict(cdb=find_cdb() if E.IS_WIN else "", dumps=out)


def _demo_dumps() -> list:
    if E.DEMO not in ("gaming", "mining"):
        return []
    return [dict(name="110626-9812-01.dmp", ts=int(time.time()) - 86400 * 3, size=1_310_720, code=0x116)]


def sympath() -> str:
    # 6.17: кеш символів — у захищеній папці (E.admin_dir), а не в %TEMP%: cdb з правами адміністратора читає
    # звідти .pdb, і підкинутий туди файл (чи посилання замість папки) потрапив би в налагоджувач
    cache = E.admin_dir("symbols")
    return f"srv*{cache}*{SYMBOLS_URL}"


def parse_analyze(text: str) -> dict:
    """Вивід `!analyze -v` -> {поле: значення, stack: [...], suspect: драйвер .sys або ""}."""
    out = {}
    for f in FIELDS:
        m = re.search(rf"^{f}:\s*(.+?)\s*$", text, re.M)
        if m:
            out[f.lower()] = m.group(1).strip()
    if "bugcheck_code" not in out:
        m = re.search(r"BugCheck\s+([0-9A-Fa-f]+),", text)
        if m:
            out["bugcheck_code"] = m.group(1)
    m = re.search(r"^Probably caused by\s*:\s*(\S+)", text, re.M)
    if m:
        out["probably"] = m.group(1)
    st = re.search(r"^STACK_TEXT:\s*\n(.*?)(?:\n\s*\n|\Z)", text, re.M | re.S)
    if st:
        out["stack"] = [ln.strip() for ln in st.group(1).splitlines() if ln.strip()][:12]
    img = out.get("image_name") or out.get("probably") or ""
    out["suspect"] = img if img.lower().endswith(".sys") else ""
    try:
        out["code"] = int(out.get("bugcheck_code", "0"), 16)
    except ValueError:
        out["code"] = 0
    return out


DEMO_ANALYZE = """BugCheck 116, {ffffb20f1b2c4010, fffff8065a1c8b90, ffffffffc000009a, 4}
Probably caused by : nvlddmkm.sys ( nvlddmkm+108b90 )

BUGCHECK_CODE:  116
BUGCHECK_STR:  0x116
PROCESS_NAME:  System
STACK_TEXT:
ffff8a01`1b6e7a08 fffff806`5a1f3b5e     : 00000000`00000116 ffffb20f`1b2c4010 : nt!KeBugCheckEx
ffff8a01`1b6e7a10 fffff806`5a1b1e94     : ffffb20f`1b2c4010 fffff806`5a1c8b90 : dxgkrnl!TdrBugcheckOnTimeout+0xfe

MODULE_NAME: nvlddmkm
IMAGE_NAME:  nvlddmkm.sys
FAILURE_BUCKET_ID:  0x116_IMAGE_nvlddmkm.sys
"""


def cdb_env(cdb: str) -> dict:
    """7.1.1: середовище для cdb без змінних, якими користувач керує налагоджувачем: _NT_* (шляхи розширень і
    символів, журнал) та INIT (тека з tools.ini) — інакше cdb з правами адміністратора вантажив би DLL-розширення
    з теки, куди пише будь-яка програма. Розширення — лише з власної теки winext; символи — через -y (sympath)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("_NT_") and k.upper() != "INIT"}
    env["_NT_DEBUGGER_EXTENSION_PATH"] = os.path.join(os.path.dirname(cdb), "winext")
    return env


def analyze_dump(path: str, log) -> dict:
    """!analyze -v через cdb (лише читання). -> результат Hardware Center «windiag_dump»."""
    import hwtests as HT
    cdb = find_cdb()
    if not E.IS_WIN:
        text = DEMO_ANALYZE
    elif not cdb:
        return HT.result("windiag_dump", HT.NA, tr("da.no_cdb"))
    else:
        src = path
        tmp = ""
        try:
            if os.path.getsize(path) < 64 << 20:  # мінідамп — аналізуємо копію, оригінал не відкривається взагалі
                # копія — теж у захищеній папці: у %TEMP% її могли б підмінити до запуску cdb, а теку — замінити
                # посиланням перед rmtree
                tmp = os.path.join(tempfile.mkdtemp(prefix="oxdmp_", dir=E.admin_dir("dumps", users_read=False)),
                                   os.path.basename(path))
                shutil.copy2(path, tmp)
                src = tmp
            log(f"  cdb -z {os.path.basename(path)} -c \"!analyze -v; q\"")
            # 7.1.1: очищене середовище й робоча тека — тека самого cdb (довірена), а не поточна
            p = subprocess.run([cdb, "-z", src, "-y", sympath(), "-c", "!analyze -v; q"], capture_output=True,
                               timeout=CDB_TIMEOUT, creationflags=E.CREATE_NO_WINDOW, env=cdb_env(cdb),
                               cwd=os.path.dirname(cdb))
            text = (p.stdout or b"").decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            return HT.result("windiag_dump", HT.NA, tr("da.timeout", s=CDB_TIMEOUT))
        except OSError as e:
            return HT.result("windiag_dump", HT.NA, tr("e.err", err=e))
        finally:
            if tmp:
                shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    a = parse_analyze(text)
    if not a.get("code") and not a.get("module_name"):
        return HT.result("windiag_dump", HT.NA, tr("da.unparsed"))
    import crashlog as CL
    name, cat = CL.describe_code(a["code"]) if a.get("code") else ("", "unknown")
    f = [(HT.FAIL, "da.f.bsod", dict(code=f"0x{a['code']:X}", name=name or a.get("bugcheck_str", "")))]
    if a.get("suspect"):
        f.append((HT.WARN, "da.f.suspect", dict(drv=a["suspect"])))
    f.append(("info", f"crash.cat.{cat or 'unknown'}", {}))
    rows = [("da.r.file", os.path.basename(path)), ("da.r.code", f"0x{a['code']:X} {name}".strip()),
            ("da.r.module", a.get("module_name")), ("da.r.image", a.get("image_name")),
            ("da.r.bucket", a.get("failure_bucket_id")), ("da.r.process", a.get("process_name")),
            ("da.r.stack", "\n".join(a.get("stack") or [])[:900] or None)]
    log(tr("da.log", code=f"0x{a['code']:X}", drv=a.get("suspect") or a.get("module_name") or "?"))
    return HT.result("windiag_dump", HT.FAIL, tr("da.sum", code=f"0x{a['code']:X}", name=name or "?"), rows=rows,
                     findings=f, analysis={k: v for k, v in a.items() if k != "stack"}, stack=a.get("stack") or [])


DRIVER_PS = r"""
$r = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Error' } |
  ForEach-Object { @{name=$_.FriendlyName; id=[string]$_.InstanceId; cls=[string]$_.Class
                     code=[int]$_.ConfigManagerErrorCode} })
ConvertTo-Json -InputObject $r -Compress
"""


def problem_devices():
    """Пристрої з помилкою; None — дізнатися не вдалося (це не «все працює»)."""
    if not E.IS_WIN:
        return [] if E.DEMO != "old" else [dict(name="PCI Simple Communications Controller", cls="Unknown", code=28)]
    try:
        data = E.ps_json(DRIVER_PS, 40)
        if data is None:  # 7.9 (аудит): тайм-аут чи заблокований PowerShell («немає проблем» — це «[]»)
            return None
        # 7.9 (аудит): пристрій без драйвера часто не має назви — показуємо його ідентифікатор
        return [dict(x, name=x.get("name") or x.get("id") or "?") for x in E.as_list(data) if isinstance(x, dict)]
    except Exception:
        return None
