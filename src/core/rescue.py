"""
OptimaX — аварійний відкат.

• Пакет змін: після кожного застосування OptimaX запам'ятовує, що саме й коли змінено.
• Перевірка після перезавантаження: журнал подій Windows — синій екран (BugCheck 1001), аварійне
  перезавантаження чи зникнення живлення (Kernel-Power 41), неочікуване вимкнення (EventLog 6008),
  скидання відеодрайвера (Display 4101). Якщо таке сталося після змін — OptimaX пропонує їх відкотити.
  Щоб перевірка відбулася навіть без автозапуску, на 3 дні створюється задача «OptimaX Safety».
• OptimaX-Rescue.cmd — звичайний командний файл, який генерується з журналу змін після кожного запису.
  Він повертає зміни без Python і без запуску програми, зокрема в безпечному режимі Windows.
  Що він відкотив, OptimaX дізнається з файлу done.txt і прибирає ці записи з журналу.
"""
from __future__ import annotations

import base64
import ipaddress
import os
import re
import subprocess
import time

import engine as E
import secfs as SF
import features as F
from i18n import tr

RESCUE_NAME = "OptimaX-Rescue.cmd"
SAFETY_TASK = "OptimaX Safety"
SOUND_ENGINE = "sound:engine"  # soundengine.TWEAK
WATCH_DAYS = 3
BATCH_GAP = 120  # записи журналу, зроблені з проміжком до 2 хв, — один пакет
EVENT_IDS = {1001: "bsod", 41: "power", 6008: "shutdown", 4101: "gpu"}


def rescue_dir() -> str:
    """%ProgramData%\\OptimaX\\rescue, захищена від запису звичайними програмами: цей файл запускають з правами
    адміністратора, а done.txt поруч прибирає записи з журналу відкату."""
    return E.admin_dir("rescue")


def rescue_path() -> str:
    return os.path.join(rescue_dir(), RESCUE_NAME)


# ───────────────────────── пакети змін ─────────────────────────
def batches(journal: E.Journal = None) -> list:
    """Записи журналу, згруповані за часом: [[новіші id…], [старіші…]] — від найновішого пакета."""
    j = journal or E.JOURNAL
    out, cur, last = [], [], None
    for tid in j.newest_first():  # той самий порядок, що й у відкаті програми
        e = j.get(tid) or {}
        ts = e.get("ts", 0)
        if last is not None and abs(last - ts) > BATCH_GAP:  # abs: годинник між змінами могли перевести назад
            out.append(cur)
            cur = []
        cur.append(tid)
        last = ts
    if cur:
        out.append(cur)
    return out


def record_batch(before: set, kind: str = "apply", log=lambda *_: None) -> list:
    """Після застосування: запам'ятати новий пакет і почати стежити за стабільністю."""
    new = [i for i in E.JOURNAL.newest_first() if i not in before]
    if not new:
        return []
    import guard as G
    F.CFG["safety"] = dict(ts=int(time.time()), ids=new, kind=kind, boot=G.boot_time(), checked=False)
    if E.IS_WIN and not E.DRY_RUN and not F.autostart_enabled() and F.elevated_tasks_ok():
        cmd = subprocess.list2cmdline(F._self_command() + ["--check-crash"])
        if E.run(["schtasks", "/Create", "/TN", SAFETY_TASK, "/TR", cmd, "/SC", "ONLOGON", "/RL", "HIGHEST", "/IT",
                  "/DELAY", "0000:30", "/F"], 20, log)[0] == 0:
            E.task_anywhere(SAFETY_TASK, log)
    write_rescue()
    return new


def _stop_watch() -> None:
    st = F.CFG["safety"] or {}
    if st:
        st["checked"] = True
        F.CFG["safety"] = st
    if E.IS_WIN and not E.DRY_RUN:
        E.run(["schtasks", "/Delete", "/TN", SAFETY_TASK, "/F"], 20)


# ───────────────────────── журнал подій Windows ─────────────────────────
EVENTS_PS = r"""
$t=(Get-Date).AddSeconds(-{age})
$ev=Get-WinEvent -FilterHashtable @{{LogName='System'; Id=41,6008,1001,4101; StartTime=$t}} -MaxEvents 40 -ErrorAction SilentlyContinue
@($ev | ForEach-Object {{ @{{id=$_.Id; prov=$_.ProviderName; ts=([DateTimeOffset]$_.TimeCreated).ToUnixTimeSeconds()}} }}) | ConvertTo-Json -Compress
"""


def crash_events(since: float) -> list:
    """Події збоїв після моменту since: [{id, kind, ts}] від найранішої."""
    if not E.IS_WIN:
        if F.CFG["demo_crash"]:
            return [dict(id=41, kind="power", ts=int(since) + 3600), dict(id=1001, kind="bsod", ts=int(since) + 3590)]
        return []
    age = max(60, int(time.time() - since))
    data = E.ps_json(EVENTS_PS.format(age=age), 40)
    out = []
    for d in E.as_list(data):
        if not isinstance(d, dict):
            continue
        eid, prov = int(d.get("id") or 0), str(d.get("prov") or "")
        if eid == 1001 and "SystemErrorReporting" not in prov and "BugCheck" not in prov:
            continue
        if eid == 41 and "Kernel-Power" not in prov or eid == 4101 and "Display" not in prov:
            continue
        if eid in EVENT_IDS and int(d.get("ts") or 0) >= since:
            out.append(dict(id=eid, kind=EVENT_IDS[eid], ts=int(d["ts"])))
    return sorted(out, key=lambda e: e["ts"])


def check(force: bool = False):
    """-> {ts, ids, events, kinds} якщо після останнього пакета змін був збій, інакше None."""
    st = F.CFG["safety"] or {}
    # 7.5.1: settings.json пише будь-яка програма — не той тип не має валити задачу перевірки після збою
    if not isinstance(st, dict) or not isinstance(st.get("ts"), (int, float)) or isinstance(st.get("ts"), bool):
        return None
    if not st or (st.get("checked") and not force):
        return None
    ids = [i for i in (st.get("ids") if isinstance(st.get("ids"), list) else []) if isinstance(i, str)
           and E.JOURNAL.has(i)]
    if not ids:
        _stop_watch()
        return None
    events = crash_events(st["ts"] + 30)
    if not events:
        if time.time() - st["ts"] > WATCH_DAYS * 86400:
            _stop_watch()
        return None
    kinds = sorted({e["kind"] for e in events}, key=list(EVENT_IDS.values()).index)
    return dict(ts=st["ts"], ids=ids, events=events, kinds=kinds)


def dismiss() -> None:
    _stop_watch()


# ───────────────────────── аварійне завершення самої OptimaX ─────────────────────────
def recover_on_start(log=lambda *_: None) -> dict:
    """Під час запуску: повернути оптимізацію, застосування якої обірвалося, знайти перерваний пакет
    і зробити знімок початкових налаштувань, якщо його ще немає (оновлення з 6.3)."""
    res = E.recover_interrupted(log)
    if res.get("op") and F.CFG["smart"]:  # розумна оптимізація продовжить сама й поверне узгоджений стан
        E.JOURNAL.end_op()
        res.update(op=None, ids=[])
    try:
        import baseline as BL
        BL.ensure(log)  # без журналу («lost») знімок не робиться: поточні значення вже не «початкові»
    except Exception as e:  # знімок — запасний механізм; без нього програма працює як раніше
        log(f"  ⚠ baseline: {type(e).__name__}: {e}")
    if res.get("tweak"):
        write_rescue()
    res["journal"] = E.JOURNAL.problem
    return res


def revert(log, progress=None) -> dict:
    st = F.CFG["safety"] or {}
    ids = [i for i in st.get("ids", []) if E.JOURNAL.has(i)]
    res = E.undo_ids(ids, log, progress) if ids else {"undone": 0}
    _stop_watch()
    return res


def describe(kinds) -> str:
    return ", ".join(tr(f"rs.kind.{k}") for k in kinds)


# ───────────────────────── OptimaX-Rescue.cmd ─────────────────────────
def _q(s: str) -> str:
    """Рядок усередині лапок для reg/sc у .cmd: % подвоюємо, лапки екрануємо (лише для аргументів програми — cmd.exe
    \\" не розуміє, тож текст із лапками сюди не потрапляє: див. _cmd_safe)."""
    return str(s).replace("%", "%%").replace('"', '\\"')


def _cmd_safe(s) -> bool:
    """Текст можна покласти в лапки рядка .cmd: лише друковані ASCII без лапок. У лапках cmd.exe не розбирає
    & | < > ^ ( ), % подвоює _q, а затримане розгортання (!) вимкнене в setlocal. Лапка ж закрила б лапки,
    а CR/LF почали б новий рядок — і решта значення виконалася б окремою командою з правами адміністратора."""
    return isinstance(s, str) and all(" " <= c <= "~" for c in s) and '"' not in s


def _qa(s: str) -> str:
    """_q для аргументу в лапках: \\ перед закриваючою лапкою програма прочитала б як лапку — подвоюємо."""
    s = _q(s)
    return s + "\\" if s.endswith("\\") else s


def _ctl(s: str) -> str:
    """Керівні символи -> пробіл: CR/LF (і Ctrl-Z, який cmd.exe теж читає як кінець рядка) почали б новий рядок."""
    return "".join(" " if c < " " or c == "\x7f" else c for c in str(s))


def _echo(s: str) -> str:
    for a, b in (("^", "^^"), ("&", "^&"), ("|", "^|"), ("<", "^<"), (">", "^>"), ("%", "%%")):
        s = str(s).replace(a, b)
    return _ctl(s)


def _echo_block(s: str) -> str:
    """Підпис кроку для echo всередині ( … ). Лапки прибираємо (у лапках ^ не екранує, а дужки й & тоді треба
    було б лишати як є), а все інше екрануємо — разом із дужками, інакше «Program Files (x86)» закриє блок.
    % не подвоюємо: команда вже записана з %% там, де відсоток буквальний."""
    s = _ctl(str(s).replace('"', ""))
    for a, b in (("^", "^^"), ("&", "^&"), ("|", "^|"), ("<", "^<"), (">", "^>"), ("(", "^("), (")", "^)")):
        s = s.replace(a, b)
    return s


def _echo_id(tid: str) -> str:
    """id запису для echo в done.txt / failed.txt так, щоб cmd.exe надрукував його дослівно: msi:PCI\\VEN_10DE&DEV_…
    без екранування & виконав би решту як команду. Те, що echo дослівно не надрукує (лапки — у них ^ не екранує;
    керівні символи, пробіли з країв, «on»/«off», «/?»), пишемо як b64:… — sync() декодує."""
    tid = str(tid)
    if (tid and tid == tid.strip() and '"' not in tid and tid[0] != "/" and not tid.startswith("b64:")
            and tid.lower() not in ("on", "off") and all(c >= " " and c != "\x7f" for c in tid)):
        return _echo(tid).replace("(", "^(").replace(")", "^)")
    return "b64:" + base64.b64encode(tid.encode("utf-8", "surrogatepass")).decode("ascii")


def _unecho_id(s: str) -> str:
    """Зворотне до _echo_id: що записав echo (або сам рядок скрипта, якщо його прочитали без cmd.exe) -> id."""
    if s.startswith("b64:"):
        try:
            return base64.b64decode(s[4:], validate=True).decode("utf-8", "surrogatepass")
        except (ValueError, UnicodeDecodeError):
            return s
    out, i = [], 0
    while i < len(s):
        if s[i] == "^" and i + 1 < len(s):
            out.append(s[i + 1])
            i += 2
        elif s.startswith("%%", i):
            out.append("%")
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


_REG_HIVE_NET = {"HKLM": "LocalMachine", "HKCU": "CurrentUser", "HKCR": "ClassesRoot", "HKU": "Users"}
_REG_KIND_NET = {1: "String", 2: "ExpandString", 7: "MultiString"}  # рядкові типи: у reg add — лише _reg_exe_ok
_REG_NUM_NET = {0: "None", 3: "Binary", 4: "DWord", 11: "QWord"}  # для шляху чи імені, яких не можна лишити в лапках .cmd


def _ps_text(s) -> str:
    """Рядок для PowerShell. 7.8 (безпека): звичайне значення (друковані ASCII без лапок — _cmd_safe) — відкритим
    рядком в одинарних лапках PowerShell: у рядку .cmd воно стоїть у подвійних лапках, де cmd.exe нічого не розбирає
    (% подвоює _ps_line), а ' подвоює psq. Решта (лапки, керівні символи, не-ASCII) — як і раніше без жодного символу
    самого рядка в коді: base64 і декодування на місці. Так значення не закриє лапки ні в cmd.exe, ні в PowerShell."""
    if _cmd_safe(str(s)):
        return _psq(str(s))
    b64 = base64.b64encode(str(s).encode("utf-8", "surrogatepass")).decode("ascii")
    return f"[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64}'))"


def _is_audio(rec: dict) -> bool:
    return rec.get("t") == "reg" and not rec.get("kv") and str(rec.get("p", "")).lower().startswith(E._AUDIO_KEYS)


def _audio_lines(rec: dict) -> list:
    """Крок для розділу звукового пристрою. Програма пише туди з правом відновлення (engine._reg_restore), бо Windows
    часто закриває ці розділи навіть адміністраторам. Тут — лише звичайна спроба: код, що піднімає права, у .cmd —
    вірна ознака вірусу для антивірусів, і разом із файлом зник би весь аварійний відкат. Відмова — у failed.txt і
    підказка наприкінці. Пристрою вже немає — нічого не робимо: його розділ не створюємо наново."""
    set_, act = _reg_act(rec)
    if not act:
        return [f"rem {_echo(rec['p'])}\\{_echo(rec['n'])}: type {rec['old'][0]} is not supported"]
    dev = "\\".join(rec["p"].split("\\")[1:9])
    # .NET не каже, що DeleteValue дістав відмову, — перевіряємо самі
    check = "" if set_ else "$k=$h.OpenSubKey($s);if ($k -and $null -ne $k.GetValue($n)) { exit 1 };"
    return [_ps_line(_reg_head(rec) + f"if (-not $h.OpenSubKey({_ps_text(dev)})) {{ exit 0 }};"
                     + ("" if set_ else "$k=$h.OpenSubKey($s);if (-not $k -or $null -eq $k.GetValue($n)) { exit 0 };")
                     + f"$k=$h.{'CreateSubKey($s)' if set_ else 'OpenSubKey($s,$true)'};{act};$k.Close();{check}"
                     "} catch { exit 1 };exit 0")]


def _reg_head(rec: dict) -> str:
    hive, _, sub = rec["p"].partition("\\")
    return ("$ErrorActionPreference='Stop';try {"
            "$h=[Microsoft.Win32.RegistryKey]::OpenBaseKey("
            f"[Microsoft.Win32.RegistryHive]::{_REG_HIVE_NET[hive.upper()]},"
            "[Microsoft.Win32.RegistryView]::Registry64);"
            f"$s={_ps_text(sub)};$n={_ps_text(rec['n'])};")


def _reg_ps(rec: dict) -> str:
    """Те саме, що engine.reg_set / reg_del_value (64-розрядне подання реєстру), але через .NET у PowerShell: так
    повертаються рядкові значення (і шляхи з лапками чи не-ASCII), які в рядку reg add стали б командою cmd.exe.
    '' — тип, якого не підтримуємо."""
    set_, act = _reg_act(rec)
    if not act:
        return ""
    if not set_:  # як reg delete: значення вже немає — мети досягнуто
        return _reg_head(rec) + f"$k=$h.OpenSubKey($s,$true);if ($k) {{ {act};$k.Close() }}}} catch {{ exit 1 }};exit 0"
    return _reg_head(rec) + f"$k=$h.CreateSubKey($s);{act};$k.Close()}} catch {{ exit 1 }};exit 0"


def _reg_act(rec: dict) -> tuple:
    """-> (чи запис, а не видалення; дія над відкритим розділом $k — "" для типу, якого не підтримуємо)."""
    old = rec.get("old")
    if old is None:
        return False, "$k.DeleteValue($n,$false)"
    rtype, val = old[0], E._dec(old[1])
    if rtype in (0, 3) and val is None:  # 7.9 (аудит): порожні REG_NONE / REG_BINARY winreg читає як None
        val = b""
    if rtype == 7:
        v = "[string[]]@(" + ",".join(_ps_text(x) for x in (val or [])) + ")"
    elif rtype in (1, 2):
        v = _ps_text(val)
    elif rtype == 4:  # .NET приймає DWORD/QWORD як знакове число з тими самими бітами
        x = int(val) & 0xFFFFFFFF
        v = f"[int]({x - (1 << 32) if x >> 31 else x})"
    elif rtype == 11:
        x = int(val) & 0xFFFFFFFFFFFFFFFF
        v = f"[long]({x - (1 << 64) if x >> 63 else x})"
    elif rtype in (0, 3) and isinstance(val, (bytes, bytearray)):
        v = f"[byte[]][Convert]::FromBase64String('{base64.b64encode(bytes(val)).decode('ascii')}')"
    else:
        return True, ""
    kind = _REG_KIND_NET.get(rtype) or _REG_NUM_NET[rtype]
    return True, f"$k.SetValue($n,{v},[Microsoft.Win32.RegistryValueKind]::{kind})"


def _reg_exe_ok(rtype, val) -> bool:
    """Рядкове значення можна лишити в reg add: усі символи — _cmd_safe; у REG_MULTI_SZ ще й без \\ і порожніх
    рядків (роздільник \\0 і \\ перед лапкою reg прочитав би інакше). Усе інше — через _reg_ps."""
    if rtype in (1, 2):
        return _cmd_safe(val)
    return isinstance(val, list) and all(_cmd_safe(x) and x and "\\" not in x for x in val)


def _reg_lines(rec: dict) -> list:
    path, name, old = rec["p"], rec["n"], rec.get("old")
    rtype, val = (old[0], E._dec(old[1])) if old is not None else (None, None)
    if rtype in (0, 3) and val is None:
        val = b""
    # Рядкові значення (і шлях чи ім'я, які не можна безпечно лишити в лапках) — лише через PowerShell у base64:
    # жоден символ значення не проходить розбір cmd.exe. Інакше «a" & whoami & rem "» чи «\r\ncalc.exe» у старому
    # значенні стали б окремою командою з правами адміністратора.
    if (not (_cmd_safe(path) and _cmd_safe(name)) or rtype == 0
            or (rtype in _REG_KIND_NET and not _reg_exe_ok(rtype, val))):
        code = _reg_ps(rec)
        if code:
            return [_ps_line(code)]
        return [f"rem {_echo(path)}\\{_echo(name)}: type {rtype} is not supported"]
    vflag = "/ve" if name == "" else f'/v "{_qa(name)}"'
    if old is None:
        return [f'reg delete "{_qa(path)}" {vflag} /f']
    if rtype in (1, 2):
        data = f'/t {"REG_SZ" if rtype == 1 else "REG_EXPAND_SZ"} /d "{_qa(val)}"'
    elif rtype == 4:  # int(): лише цифри — метасимволів cmd.exe тут бути не може
        data = f"/t REG_DWORD /d {int(val) & 0xFFFFFFFF}"
    elif rtype == 11:
        data = f"/t REG_QWORD /d {int(val) & 0xFFFFFFFFFFFFFFFF}"
    elif rtype == 3 and isinstance(val, (bytes, bytearray)):  # .hex(): лише 0-9a-f
        hx = bytes(val).hex()
        data = "/t REG_BINARY" + (f" /d {hx}" if hx else "")
    elif rtype == 7:
        items = [_q(x) for x in (val or [])]
        data = '/t REG_MULTI_SZ /d "' + "\\0".join(items) + '"' if items else "/t REG_MULTI_SZ"
    else:
        return [f"rem {_echo(path)}\\{_echo(name)}: type {rtype} is not supported"]
    return [f'reg add "{_qa(path)}" {vflag} {data} /f']


# Видалення, яке «не знайшло що видаляти», — не збій: значення вже таке, як до OptimaX
GONE_OK = ("reg delete ", "bcdedit /deletevalue ")


def _psq(s: str) -> str:
    """Рядок PowerShell в одинарних лапках. Лапкою PowerShell вважає й ‘ ’ ‚ ‛ (папка «Assassin’s Creed» закрила б
    рядок, а решта шляху стала б кодом) — подвоюємо кожну. 7.1.1: одна реалізація для всієї програми (secfs.psq)."""
    return SF.psq(s)


FIND_FALLBACK = r"C:\Windows\System32\find.exe"
EXPLORER_FALLBACK = r"C:\Windows\explorer.exe"


def _literal_exe(path: str, fallback: str) -> str:
    """7.1.1: повний шлях до системної програми — літералом на момент генерації, а не через %SystemRoot%: скрипт
    виконується з правами адміністратора, а змінні середовища користувач може перевизначити для себе. Шлях, який
    не можна безпечно лишити в лапках .cmd (не-ASCII), — запасний сталий шлях."""
    return path if path and os.path.isabs(path) and _cmd_safe(path) and "%" not in path else fallback


PS_CMD_MAX = 7000  # рядок .cmd — до 8191 символу
# 7.9 (аудит 2): довший рядок cmd.exe пропускає чи розриває, а що після межі — могло б стати окремою командою. Такого
# рядка в скрипті не буває: крок рахується як невдалий, і запис лишається в журналі для OptimaX
LINE_MAX = 8100
TOO_LONG = "the value is too long for a .cmd file - undo it in OptimaX"
OTHER_ACCOUNT = "made from another Windows account - sign in to it and undo it there"


def _ps_line(code: str) -> str:
    """Крок PowerShell у рядку .cmd. 7.8 (безпека): відкритим текстом (-Command "…"), якщо код можна дослівно
    покласти в подвійні лапки cmd.exe (друковані ASCII без лапок; % подвоюємо, затримане розгортання вимкнене); інакше
    — як і раніше, закодованим (-EncodedCommand): тоді жоден символ коду не проходить розбір cmd.exe. Політика —
    RemoteSigned, як у engine.ps."""
    full = E.PS_PREFIX + code
    if _cmd_safe(full) and len(full) < PS_CMD_MAX:
        if full.endswith("\\"):  # \ перед закриваючою лапкою PowerShell прочитав би як лапку
            full += " "
        body = full.replace("%", "%%")
        return f'powershell -NoProfile -NonInteractive -ExecutionPolicy {E.PS_POLICY} -Command "{body}"'
    b64 = base64.b64encode(full.encode("utf-16-le", "surrogatepass")).decode("ascii")
    return f"powershell -NoProfile -NonInteractive -ExecutionPolicy {E.PS_POLICY} -EncodedCommand {b64}"


def _file_undo_ps(rec: dict) -> str:
    """Те саме, що engine._undo_file: файл, який гра встигла замінити своїм, лишаємо; помилка (гра запущена й тримає
    бібліотеку) — ненульовий код, тож крок потрапить у failed.txt, а не в done.txt."""
    p, b, sha = _psq(rec["p"]), _psq(rec.get("bak") or ""), _psq(str(rec.get("sha") or "").upper())
    return ("$ErrorActionPreference='Stop';"
            f"$p={p};$b={b};$h={sha};"
            "Remove-Item -LiteralPath ($p+'.optimax-tmp') -Force -ErrorAction SilentlyContinue;"
            "if (Test-Path -LiteralPath $p) {"
            " if ($h -and (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $h) {"
            "  if ($b -and (Test-Path -LiteralPath $b)) { Remove-Item -LiteralPath $b -Force }; exit 0 };"
            " Remove-Item -LiteralPath $p -Force };"
            "if ($b -and (Test-Path -LiteralPath $b)) { Move-Item -LiteralPath $b -Destination $p -Force };"
            "exit 0")


_HIVE_PS = {"HKLM": "HKEY_LOCAL_MACHINE", "HKCU": "HKEY_CURRENT_USER", "HKCR": "HKEY_CLASSES_ROOT", "HKU": "HKEY_USERS"}


def _kv_undo_ps(rec: dict) -> str:
    """Те саме, що engine._undo_kv: у спільному рядку реєстру повертаємо лише свій параметр, решту не чіпаємо."""
    hive, _, rest = rec["p"].partition("\\")
    k = _psq("Registry::" + _HIVE_PS.get(hive.upper(), hive) + "\\" + rest)
    old = "$null" if rec.get("kvold") is None else _psq(rec["kvold"])
    had = "$true" if rec.get("old") is not None else "$false"
    return ("$ErrorActionPreference='Stop';"
            f"$k={k};$n={_psq(rec['n'])};$key={_psq(rec['kv'])};$old={old};$had={had};"
            "$cur=(Get-ItemProperty -LiteralPath $k -Name $n -ErrorAction SilentlyContinue).$n;"
            # як engine.kv_set: параметр — на своєму місці, решта рядка в тому самому порядку
            "$parts=@();$done=$false;"
            "foreach ($p in ([string]$cur -split ';')) { if (-not $p) { continue };"
            " if ($p.StartsWith($key+'=')) { if (($null -ne $old) -and -not $done) { $parts += ($key+'='+$old) };"
            " $done=$true; continue }; $parts += $p };"
            "if (($null -ne $old) -and -not $done) { $parts += ($key+'='+$old) };"
            "$s=''; if ($parts.Count) { $s=($parts -join ';')+';' };"
            "if ($s -eq '' -and -not $had) { Remove-ItemProperty -LiteralPath $k -Name $n -ErrorAction "
            "SilentlyContinue; exit 0 };"
            "if (-not (Test-Path -LiteralPath $k)) { New-Item -Path $k -Force | Out-Null };"
            "Set-ItemProperty -LiteralPath $k -Name $n -Value $s -Type String;"
            "exit 0")


class _When(str):
    """Крок, який виконується лише за умови cond (команда cmd.exe з кодом 0, коли крок потрібен). Сам рядок — команда
    кроку: невдача рахується як і в інших кроках, а невиконана умова — не збій."""

    def __new__(cls, cmd: str, cond: str):
        s = super().__new__(cls, cmd)
        s.cond = cond
        return s


def _find_exe() -> str:
    return _literal_exe(os.path.join(SF.system_dir(), "find.exe") if SF.system_dir() else "", FIND_FALLBACK)


def undo_lines(rec: dict) -> list:
    """Команди .cmd для одного запису відкату з журналу. Рядок «rem …» — крок, який виконати не можна: запис
    лишиться в журналі (див. build_script)."""
    if not E.valid_undo(rec):
        return [f"rem {_echo(tr('e.undo_bad', what=str(rec)[:60]))}"]
    t = rec.get("t")
    if t == "reg" and rec.get("kv"):
        return [_ps_line(_kv_undo_ps(rec))]
    if _is_audio(rec):
        return _audio_lines(rec)
    if t == "reg":
        return _reg_lines(rec)
    if t == "svc":  # 7.8 (аудит): служби вже немає (оновлення драйвера прибрало) — нічого повертати, як і в програмі
        return [_When(f'sc config "{_q(rec["n"])}" start= {rec["old"]}', f'sc query "{_q(rec["n"])}" >nul 2>&1')]
    if t == "task":
        if _ctl(rec["n"]) != rec["n"]:  # ім'я з керівним символом розірвало б рядок скрипта
            return [f"rem {_echo(tr('e.undo_bad', what=rec['n'][:60]))}"]
        tn = _qa(rec["n"])
        return [_When(f'schtasks /Change /Enable /TN "{tn}"', f'schtasks /Query /TN "{tn}" >nul 2>&1')]
    step = E.plan_step(rec)
    if step:  # 7.9 (аудит): схеми вже немає — як engine._undo_powercfg: «Збалансована», а видаляти нічого
        verb, g = step
        if verb == "delete":
            return [_When(f"powercfg -delete {g}", f"powercfg /query {g} >nul 2>&1")]
        back = "" if g == E.BALANCED else f" >nul 2>&1 || powercfg -setactive {E.BALANCED}"
        return [f"powercfg -setactive {g}{back}"]
    if t == "cmd" and E.onedrive_legacy(rec):  # 7.8 (аудит): справжнім winget, як у f_onedrive
        rec = {"t": "ps", "c": E.ONEDRIVE_UNDO_PS}
        t = "ps"
    if t == "cmd":
        c = str(rec["c"])
        if _ctl(c.replace("\t", " ")) != c.replace("\t", " "):  # CR/LF почали б новий рядок скрипта поза обліком кроку
            return [f"rem {_echo(tr('e.undo_bad', what=c[:60]))}"]
        return [c.replace("%", "%%")]
    if t == "ps":
        code = str(rec.get("c") or "")
        if not code.strip() or code.lstrip().startswith("#"):
            return []
        return [_ps_line(code)]
    if t == "pw":
        if rec.get("old") is None:
            return []
        verb = "-setdcvalueindex" if rec.get("m") == "dc" else "-setacvalueindex"
        # Як engine._undo_record: схему знову активуємо, лише якщо вона й зараз активна — інакше Rescue перемкнув би
        # на неї ПК, який після OptimaX уже перейшов на іншу схему
        # 7.5.1: схеми вже немає — параметр зник разом із нею, крок не потрібен (і не має рахуватися збоєм)
        return [_When(f"powercfg {verb} {rec['g']} {rec['s']} {rec['st']} {rec['old']}",
                      f"powercfg /query {rec['g']} >nul 2>&1"),
                _When(f"powercfg -setactive {rec['g']}",
                      f'powercfg /getactivescheme 2>nul | "{_find_exe()}" /i "{rec["g"]}" >nul')]
    if t == "file":  # копія, яку OptimaX поклала поруч із грою (Mesa), і файл, що лежав там раніше
        return [_ps_line(_file_undo_ps(rec))]
    if t in ("hidpp", "atk", "razer", "asus"):  # 7.4: миша — без Python її протоколом не поговорити
        return [f"rem {_echo(tr('rs.mouse'))}"]
    if t == "nvdrs":  # 7.5: профіль драйвера NVIDIA — без Python з NVAPI не поговорити
        return [f"rem {_echo(tr('rs.nvdrs'))}"]
    if t == "gcfg":  # 7.7: налаштування гри — на роботу Windows не впливають, повертає сама OptimaX
        return [f"rem {_echo(tr('rs.gcfg'))}"]
    return []  # live: оновлення Провідника — в кінці; решта діє після перезавантаження


_GUID_BR = re.compile(r"\{[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}")


def _dns_backup() -> list:
    """7.1.1: DNS адаптерів до фільтра реклами (adblock: dns-backup.json) — [(guid, індекс, [адреси])]. Файл є, лише
    поки фільтр стоїть на 127.0.0.1. Усе з файлу — лише дані: GUID за шаблоном, індекс — ціле число, адреси
    перевіряє ipaddress (у скрипт іде їхній канонічний запис, а не рядок із файлу)."""
    try:
        import adblock as AB
        data = AB._read_json(os.path.join(AB.data_dir(), "dns-backup.json"), {})
    except Exception:  # noqa: BLE001 — без фільтра реклами аварійний відкат працює як раніше
        return []
    out = []
    for guid, b in (data.items() if isinstance(data, dict) else []):
        if not (isinstance(guid, str) and _GUID_BR.fullmatch(guid) and isinstance(b, dict)):
            continue
        idx = b.get("idx")
        idx = idx if isinstance(idx, int) and not isinstance(idx, bool) and 0 < idx < 10 ** 7 else None
        servers = []
        for v in list(b.get("ns4") or []) + list(b.get("ns6") or []):
            try:
                ip = ipaddress.ip_address(str(v))
            except ValueError:
                continue
            if not ip.is_loopback and str(ip) not in servers:
                servers.append(str(ip))
        out.append((guid, idx, servers))
    return out


def _dns_restore_ps(entries: list) -> list:
    """Те саме, що adblock.disable / restore_system_dns, але без Python і без служби фільтра: зупинити й видалити
    задачу «OptimaX DNS», прибрати правило брандмауера й повернути DNS адаптерів, як було до фільтра (DHCP, якщо
    адреси були автоматичні). Інакше після /all ПК лишався б з DNS 127.0.0.1, який нікому обслуговувати.
    -> коди PowerShell: перший — задача й брандмауер, далі по одному на адаптер (рядок .cmd — до 8191 символу)."""
    import adblock as AB
    task = _psq(AB.TASK)
    head = "$ErrorActionPreference='Continue';$sd=[Environment]::SystemDirectory;"
    out = [head + f"& (Join-Path $sd 'schtasks.exe') /End /TN {task} 2>$null | Out-Null;"
           f"& (Join-Path $sd 'schtasks.exe') /Delete /TN {task} /F 2>$null | Out-Null;"
           f"& (Join-Path $sd 'netsh.exe') advfirewall firewall delete rule {_psq('name=' + AB.TASK)} 2>$null"
           " | Out-Null;exit 0"]
    for guid, _idx, servers in entries:
        # 7.9 (аудит): лише за GUID, як у програмі: старий номер інтерфейсу міг дістатися іншому адаптеру
        out.append(head + AB._restore_one_ps(guid, servers))
    if entries:
        out.append(head + "& (Join-Path $sd 'ipconfig.exe') /flushdns | Out-Null;exit 0")
    return out


def _cut(cmd: str, n: int = 150) -> str:
    """Початок команди для failed.txt. Відсотки в ній уже подвоєні — обрізаний навпіл %% лишив би одинокий %."""
    s = cmd[:n]
    if (len(s) - len(s.rstrip("%"))) % 2:
        s = s[:-1]
    return s


def _pinned_path() -> list:
    """7.3: reg, sc, powershell… — лише із системних папок. PATH і PATHEXT користувача може переписати будь-яка його
    програма (powercfg.bat у папці з його PATH), а скрипт виконується з правами адміністратора."""
    wd, sd = (SF.windows_dir(), SF.system_dir()) if E.IS_WIN else ("C:\\Windows", "C:\\Windows\\System32")
    dirs = [sd, wd, sd + "\\Wbem", sd + "\\WindowsPowerShell\\v1.0"]
    if not all(_cmd_safe(d) for d in dirs):  # не-ASCII шлях Windows — лишаємо як є, ніж зламати скрипт
        return []
    return [f'set "PATH={";".join(_q(d) for d in dirs)}"', f'set "PATHEXT={SF.PATHEXT}"']


def build_script(journal: E.Journal = None) -> str:
    j = journal or E.JOURNAL
    groups = batches(j)
    newest = j.newest_first()
    last = groups[0] if groups else []
    when = time.strftime("%d.%m.%Y %H:%M", time.localtime(j.get(last[0]).get("ts", 0))) if last else "—"
    # DisableDelayedExpansion: інакше (параметр DelayedExpansion у реєстрі) «!» у шляхах і значеннях розгорталися б
    L = ["@echo off", "setlocal EnableExtensions DisableDelayedExpansion"] + _pinned_path() + ["chcp 65001 >nul",
         f"rem {E.APP_TITLE} {E.VERSION}: emergency rollback, generated {time.strftime('%Y-%m-%d %H:%M')}.",
         "rem Reverts changes from the OptimaX journal without starting the program (also in Safe Mode).",
         "rem Without a menu: OptimaX-Rescue.cmd /last (last batch) or /all (everything); exit code = failed steps.",
         # 7.9 (аудит): net session відповідає лише за працюючої служби «Сервер» — у безпечному режимі (чи коли її
         # вимкнено) скрипт не бачив прав і без кінця запитував їх знову. fltmc теж потребує прав, але не служби
         "net session >nul 2>&1 && goto admin", "fltmc >nul 2>&1 && goto admin",
         f"echo {_echo(tr('rs.cmd_admin'))}",
         'if "%~1"=="" goto elevate',
         "powershell -NoProfile -Command \"Start-Process -FilePath '%~f0' -ArgumentList '%~1' -Verb RunAs\" >nul 2>&1",
         "exit /b 1", ":elevate",
         "powershell -NoProfile -Command \"Start-Process -FilePath '%~f0' -Verb RunAs\" >nul 2>&1",
         "exit /b 1", ":admin", "set FAIL=0", "set QUIET=", "set SNDBAD=", "set AUDBAD=",
         'if /i "%~1"=="/all" set QUIET=1', 'if /i "%~1"=="/last" set QUIET=1',
         "if not defined QUIET cls", "echo.",
         f"echo   {_echo(E.APP_TITLE + ' - ' + tr('rs.cmd_title'))}", "echo.",
         f"echo   {_echo(tr('rs.cmd_state', n=len(newest), last=len(last), when=when))}", "echo."]
    dns = _dns_backup()
    # 7.1.1: DNS фільтра реклами — не в журналі (його повертає сама служба фільтра). Якщо вона зламалася, /all
    # має повернути й DNS адаптерів — інакше без працюючого фільтра на 127.0.0.1 не відкриється жоден сайт.
    dns_sub = []
    if dns:
        dns_sub = ["", ":dns", f"echo   - {_echo(tr('rs.cmd_dns'))}"]
        dns_sub += [f'{_ps_line(code)} >nul 2>&1 || (set /a FAIL+=1 & >>"%~dp0failed.txt" echo '
                    f'dns: {_echo_block(tr("rs.cmd_dns"))})' for code in _dns_restore_ps(dns)]
        dns_sub += ["exit /b 0"]
    if not newest:
        L += [f"echo   {_echo(tr('rs.cmd_nothing'))}"]
        if dns:  # змін у журналі немає, але DNS фільтра стоїть — /all повертає й його
            L += ['if /i "%~1"=="/all" call :dns']
        L += ["if not defined QUIET pause", "exit /b 0"] + dns_sub
        return "\r\n".join(L) + "\r\n"
    # 7.9 (аудит 2): записи HKCU іншого облікового запису Windows не виконуємо в реєстр поточного. whoami не відповів —
    # як раніше (OXn не задано)
    sids = sorted({r["sid"] for tid in newest for r in (j.get(tid) or {}).get("undo", [])
                   if E.valid_undo(r) and r.get("sid")})
    find = f'"{_find_exe()}"'
    for n, sid in enumerate(sids):
        L += [f"set OX{n}=", f'whoami /user >nul 2>&1 && (whoami /user 2>nul | {find} "{sid}" >nul || set OX{n}=1)']
    L += [f"echo   [1] {_echo(tr('rs.cmd_last', n=len(last)))}",
          f"echo   [2] {_echo(tr('rs.cmd_all', n=len(newest)))}",
          f"echo   [3] {_echo(tr('rs.cmd_exit'))}", "echo.",
          'if /i "%~1"=="/all" goto all', 'if /i "%~1"=="/last" goto last',
          'choice /c 123 /n /m "> "', "if errorlevel 3 exit /b 0", "if errorlevel 2 goto all", "goto last"]
    index = {tid: n for n, tid in enumerate(newest)}
    explorer = any(r.get("t") == "live" and r.get("k") == "explorer"
                   for tid in newest for r in (j.get(tid) or {}).get("undo", []))
    devs = [i for i in newest if i.startswith("sound:dev:")]
    for label_, ids in (("last", last), ("all", newest)):
        if SOUND_ENGINE in ids:
            # 7.9 (аудит): модуль звуку знімаємо з реєстрації лише після всіх його пристроїв (як soundengine.disable):
            # пристрій, який і далі посилається на незареєстрований модуль, лишився б без звуку
            ids = [i for i in ids if i != SOUND_ENGINE] + [i for i in devs if i not in ids] + [SOUND_ENGINE]
        L += ["", f":{label_}", "echo."]
        L += [f"call :x{index[tid]}" for tid in ids]
        if label_ == "all" and dns:
            L += ["call :dns"]
        L += ["goto finish"]
    L += ["", ":finish"]
    if explorer:
        # 7.1.1: Провідник — за повним шляхом (за самим ім'ям cmd.exe шукає його й у поточній папці та PATH)
        L += ["taskkill /f /im explorer.exe >nul 2>&1",
              f'start "" "{_literal_exe(SF.explorer_exe(), EXPLORER_FALLBACK)}"']
    L += ["echo.", f"echo   {_echo(tr('rs.cmd_done'))}",
          f"if not %FAIL%==0 echo   {_echo(tr('rs.cmd_fail'))}",
          f"if defined AUDBAD echo   {_echo(tr('rs.cmd_audio'))}",
          f"echo   {_echo(tr('rs.cmd_reboot'))}", "echo.", "if not defined QUIET pause", "exit /b %FAIL%"]
    for tid in newest:
        e = j.get(tid) or {}
        # XF — скільки збоїв було до цього запису: done.txt лише тоді, коли всі його кроки повернулися. Інакше sync()
        # прибрав би з журналу й ті кроки, що не відкотилися, — і повернути їх уже не було б як.
        L += ["", f":x{index[tid]}", "set XF=%FAIL%", f"echo   - {_echo(E.entry_title(tid)[:300])}"]
        note = _echo_block(tid).replace("%", "%%")  # id — не команда: відсоток у ньому буквальний
        if tid == SOUND_ENGINE and devs:
            L.append(f'if defined SNDBAD (set /a FAIL+=1 & >>"%~dp0failed.txt" echo {note}: skipped, a sound device was '
                     'not restored & exit /b 0)')
        for rec in reversed(e.get("undo", [])):
            at = len(L)
            for cmd in undo_lines(rec):
                if cmd.startswith("rem "):  # крок, який виконати не можна, — теж не повернувся
                    L += [cmd, f'set /a FAIL+=1 & >>"%~dp0failed.txt" echo {note}: {_echo_block(_cut(cmd[4:]))}']
                elif cmd.lower().startswith("reg delete ") and cmd.endswith(" /f"):
                    # 7.4: «уже видалено» — лише якщо значення справді немає: відмову (доступ заборонено) раніше теж
                    # вважали успіхом, запис ішов у done.txt і зникав із журналу, а значення лишалося
                    query = "reg query " + cmd[len("reg delete "):-len(" /f")]
                    L.append(f'{cmd} >nul 2>&1 || ({query} >nul 2>&1 && (set /a FAIL+=1 & >>"%~dp0failed.txt" echo '
                             f'{note}: {_echo_block(_cut(cmd))}))')
                elif cmd.lower().startswith(GONE_OK):  # уже видалено (наприклад, іншим твіком) — мети досягнуто
                    # 7.9 (аудит): bcdedit відмовив (доступ заборонено), а параметр і далі є — це збій, а не «видалено»
                    L.append(f'{cmd} >nul 2>&1 || (bcdedit /enum {{current}} 2>nul | find /i "{_qa(cmd.split()[-1])}" '
                             f'>nul && (set /a FAIL+=1 & >>"%~dp0failed.txt" echo {note}: {_echo_block(_cut(cmd))}))')
                else:  # невдалий крок — у failed.txt поруч зі скриптом: видно, що саме не повернулося
                    bad = f'(set /a FAIL+=1 & >>"%~dp0failed.txt" echo {note}: {_echo_block(_cut(cmd))})'
                    if cmd.lower().startswith("dism "):
                        # 7.9 (аудит): 3010 — успіх, потрібне перезавантаження (як у програмі), а не збій
                        bad = f"(if errorlevel 3011 {bad} else if not errorlevel 3010 {bad})"
                    step = f"{cmd} >nul 2>&1 || {bad}"
                    L.append(f"{cmd.cond} && ({step})" if isinstance(cmd, _When) else step)
            if any(len(x) > LINE_MAX for x in L[at:]):
                L[at:] = [f'set /a FAIL+=1 & >>"%~dp0failed.txt" echo {_cut(note)}: {TOO_LONG}']
            elif rec.get("sid") in sids and len(L) > at:
                ox = f"OX{sids.index(rec['sid'])}"
                L[at:] = [f'if defined {ox} (set /a FAIL+=1 & >>"%~dp0failed.txt" echo {note}: {OTHER_ACCOUNT})',
                          *(f"if not defined {ox} ({x})" if not x.startswith("rem ") else x for x in L[at:])]
        if tid in devs:
            L.append("if not %FAIL%==%XF% set SNDBAD=1")
        if any(_is_audio(r) for r in e.get("undo", [])):
            L.append("if not %FAIL%==%XF% set AUDBAD=1")
        L += ["if not %FAIL%==%XF% exit /b 0", f'>>"%~dp0done.txt" echo {_echo_id(tid)}', "exit /b 0"]
    L += dns_sub
    return "\r\n".join(x if len(x) <= LINE_MAX else "set /a FAIL+=1" for x in L) + "\r\n"


KEPT_NAME = "OptimaX-Rescue-old-"


def kept_copies() -> list:
    """Аварійні відкати, збережені від утраченого журналу (_keep_old)."""
    try:
        return sorted(f for f in os.listdir(rescue_dir()) if f.startswith(KEPT_NAME))
    except OSError:
        return []


def _keep_old(j: E.Journal, path: str) -> None:
    """7.9 (аудит 2): журнал і його копія зіпсовані — старі зміни пам'ятає лише попередній OptimaX-Rescue.cmd. Перед
    першим перезаписом (для кожної втрати — один раз) лишаємо його поруч під іншим ім'ям."""
    if j.problem != "lost" or getattr(j, "rescue_kept", False) or not os.path.isfile(path):
        return
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        text = f.read()
    if "\r\n:x0\r\n" in text:  # є що відкочувати
        dest = os.path.join(rescue_dir(), f"{KEPT_NAME}{int(time.time())}.cmd")
        with SF.remove_then_create(dest, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    j.rescue_kept = True


def write_rescue(journal: E.Journal = None) -> str:
    """Перегенерувати файл. -> шлях (або '' при помилці запису)."""
    if (journal or E.JOURNAL).unreadable:
        # 7.5.1: журнал на диску не прочитався (заблокований антивірусом чи копіюванням) — у пам'яті порожній. Не
        # затираємо робочий OptimaX-Rescue.cmd сценарієм «нічого відкочувати»: він може бути єдиним способом відкату
        return ""
    try:
        path = rescue_path()
        _keep_old(journal or E.JOURNAL, path)
        tmp = path + ".tmp"
        with SF.remove_then_create(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(build_script(journal))
        os.replace(tmp, path)
        return path
    except OSError:
        return ""


def sync(journal: E.Journal = None) -> list:
    """Що вже повернув OptimaX-Rescue.cmd — прибрати з журналу (без повторного відкату)."""
    j = journal or E.JOURNAL
    done = os.path.join(rescue_dir(), "done.txt")
    if not os.path.exists(done):
        return []
    try:
        with open(done, encoding="utf-8", errors="replace") as f:
            ids = [ln.strip() for ln in f if ln.strip()]
        os.remove(done)
    except OSError:
        return []
    # cmd.exe друкує id дослівно; рядок, записаний без cmd.exe, лишається в екранованому вигляді (^&, %%) чи b64:… —
    # тож порівнюємо точний id: спершу рядок як є, тоді розекранований
    ids = [i if j.has(i) else _unecho_id(i) for i in ids]
    gone = [i for i in dict.fromkeys(ids) if j.has(i)]
    for tid in gone:
        # 7.9 (аудит 2): як і у відкаті програми: новішу зміну того самого значення Rescue повернути не зміг — початкове
        # значення переходить до неї, інакше її відкат записав би проміжне вже назавжди
        E._hand_over(tid, (j.get(tid) or {}).get("undo", []), j)
        j.pop(tid)
    write_rescue(j)
    return gone


def state() -> dict:
    p = rescue_path()
    try:
        mtime = int(os.path.getmtime(p))
    except OSError:
        mtime = 0
    return dict(path=p, updated=mtime, n=E.JOURNAL.count(), last=len((batches() or [[]])[0]))


def _sync_before_apply(_log=None) -> None:
    """7.9 (аудит): Rescue запустили, поки OptimaX працює: done.txt чекав наступного запуску, а зміну тим часом
    застосовували знову — і sync() прибирав уже її запис відкату. Тепер done.txt враховується до нових змін."""
    sync()


if _sync_before_apply not in E.BEFORE_APPLY:
    E.BEFORE_APPLY.append(_sync_before_apply)
if _sync_before_apply not in E.BEFORE_UNDO:
    E.BEFORE_UNDO.append(_sync_before_apply)


def _on_journal_change(journal) -> None:
    write_rescue(journal)


if _on_journal_change not in E.JOURNAL.listeners:
    E.JOURNAL.listeners.append(_on_journal_change)
