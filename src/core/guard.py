"""
OptimaX — сторож налаштувань (помічає, що оновлення Windows повернуло змінене), пробний режим
(зміни відкочуються після перезавантаження, якщо їх не підтвердити) та обслуговування за розкладом.
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import time

import engine as E
import features as F
from i18n import tr

SKIP_GROUPS = {"maint", "metro", "game", "msi", "visual"}
TRIAL_TASK = "OptimaX Trial"
MAINT_TASK = "OptimaX Maintenance"
DAYS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


# ───────────────────────── сторож ─────────────────────────
def os_fingerprint() -> str:
    """Збірка Windows + номер оновлення (UBR): змінюється після кожного накопичувального оновлення."""
    if not E.IS_WIN:
        return f"{E.win_build()}.demo"
    ubr = E.reg_get(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "UBR")
    return f"{E.win_build()}.{ubr[1] if ubr else 0}"


def _svc_ok(t: E.Tweak) -> bool:
    for op in t.ops:
        if op[0] == "svc":
            cur = E.svc_get_start(op[1])
            if cur is not None and cur != op[2] and not (op[2] == "auto" and cur == "delayed-auto"):
                return False
    return True


def _demo_reverted() -> list:
    """Поза Windows імітуємо, що оновлення повернуло рекламу й Copilot, щоб було видно, як працює сторож."""
    fixed = set(F.CFG["demo_guard_fixed"] or [])
    return [i for i in ("ads_tips", "ai_copilot", "disable_telemetry") if E.JOURNAL.has(i) and i not in fixed][:2]


def guarded(tid: str) -> bool:
    """Чи стежить сторож за цим записом журналу."""
    t = E.BY_ID.get(tid)
    # прибрані в 6.9 сторож не пропонує застосувати знову, навіть якщо оновлення Windows їх скинуло
    return bool(t) and t.group not in SKIP_GROUPS and t.reversible and not t.custom and not t.retired


def looks_like_restore(reverted: list) -> bool:
    """Не діє більшість змін — так буває після відновлення системи (або переустановки), а не після оновлення.
    Тоді не варто пропонувати першим застосувати їх знову: якщо систему відновлювали через проблему, вона повернеться."""
    total = sum(1 for tid in E.JOURNAL.newest_first() if guarded(tid))
    return len(reverted) >= 5 and len(reverted) >= 0.6 * max(total, 1)


def _restored(rec: dict) -> bool:
    """Чи значення цього запису відкату вже таке, як до OptimaX (не прочитати — вважаємо, що ні)."""
    if E.DRY_RUN:
        return True
    t = rec.get("t")
    if t == "live":
        return True
    if t == "reg":
        cur = E.reg_get(rec["p"], rec["n"])
        if rec.get("kv"):
            now = E.kv_get(cur[1], rec["kv"]) if cur else None
            return str(now or "").lower() == str(rec.get("kvold") or "").lower()
        old = rec.get("old")
        return cur is None if old is None else bool(cur) and E.reg_matches(cur, E._dec(old[1]))
    if t == "svc":
        return E.svc_get_start(rec["n"]) in (None, rec["old"])
    if t == "pw":
        return rec.get("old") is None or E.pw_get(rec["g"], rec["s"], rec["st"], rec.get("m") or "ac") == rec["old"]
    return False


def forget(ids, log=lambda *_: None) -> int:
    """Прибирає записи з журналу, не чіпаючи систему: значення вже такі, як були до OptimaX.
    Аудит 7.9: сторож позначає зміну, щойно скинулося хоч одне її значення. Решта могла лишитися зміненою — їхні
    записи відкату лишаємо, інакше їх уже ніщо б не повернуло."""
    n = 0
    for tid in ids:
        if E.JOURNAL.has(tid):
            left = [r for r in (E.JOURNAL.get(tid) or {}).get("undo", []) if not _restored(r)]
            if left:
                E.JOURNAL.replace_undo(tid, left)
            else:
                E.JOURNAL.pop(tid)
            log(f"  · {tid}")
            n += 1
    st = dict(F.CFG["guard_state"] or {})
    st["reverted"] = [i for i in st.get("reverted") or [] if i not in set(ids)]
    F.CFG["guard_state"] = st
    return n


def check_reverted() -> list:
    """Застосовані через OptimaX твіки, які зараз уже не діють."""
    if not E.IS_WIN:
        return _demo_reverted()
    out = []
    for tid in E.JOURNAL.newest_first():
        t = E.BY_ID.get(tid)
        if not guarded(tid) or (E.JOURNAL.get(tid) or {}).get("partial"):
            continue  # аудит 7.9: залишок часткового відкату — зміну скасував користувач, а не оновлення Windows
        regs = [op for op in t.ops if op[0] in ("reg", "kv") and not callable(op[3])]
        # 6.14: лише значення реєстру, які оновлення Windows могло скинути. Не E.probe: той бачить і те, чого
        # повторне застосування не виправить (наприклад, нову програму Copilot) — сторож пропонував би це без кінця
        if regs and any(E.op_state(op, E._CHEAP) is False for op in regs):
            out.append(tid)
        elif not _svc_ok(t):
            out.append(tid)
    return out


def run_check(log=lambda *_: None) -> dict:
    ids = check_reverted()
    F.CFG["guard_state"] = dict(ts=int(time.time()), os=os_fingerprint(), reverted=ids)
    if ids:
        log(tr("guard.found", n=len(ids)))
        for i in ids:
            log(f"  · {E.entry_title(i)}")
    else:
        log(tr("guard.clean"))
    return {"ok": True, "reverted": ids}


def reapply(ids, log, progress=None) -> dict:
    """Застосовує знову. Журнал зберігає перший знімок, тож відкат і далі повертає ваші початкові значення."""
    items = [E.BY_ID[i] for i in ids if i in E.BY_ID and not E.BY_ID[i].retired]
    res = E.apply_tweaks(items, log, progress, header=False)
    if not E.IS_WIN:
        F.CFG["demo_guard_fixed"] = sorted(set(F.CFG["demo_guard_fixed"] or []) | set(ids))
    run_check(lambda *_: None)
    return res


def due(hours: float = 6.0) -> bool:
    """Чи час перевіряти: минуло N годин або змінилася версія Windows."""
    st = F.CFG["guard_state"] or {}
    # 7.9 (аудит 2): час у майбутньому (годинник переводили назад) — теж пора
    return st.get("os") != os_fingerprint() or not 0 <= time.time() - st.get("ts", 0) <= hours * 3600


# ───────────────────────── пробний режим ─────────────────────────
def boot_time() -> float:
    if not E.IS_WIN:
        return float(F.CFG["demo_boot"] or 1_000_000)
    k32 = ctypes.windll.kernel32
    k32.GetTickCount64.restype = ctypes.c_ulonglong
    return time.time() - k32.GetTickCount64() / 1000


def _self_cmd(extra: str) -> str:
    return subprocess.list2cmdline(F._self_command() + [extra])


def start_trial(ids: list, log) -> dict:
    """Запам'ятовує щойно застосовані зміни; після перезавантаження OptimaX сам запитає, залишати їх чи ні."""
    ids = [i for i in ids if E.JOURNAL.has(i)]
    if not ids:
        return {"ok": False}
    F.CFG["trial"] = dict(ids=ids, ts=int(time.time()), boot=boot_time())
    if E.IS_WIN and not E.DRY_RUN and not F.autostart_enabled() and F.elevated_tasks_ok():
        # з автозапуском OptimaX і так стартує сам; портативна копія запитає під час наступного запуску
        if E.run(["schtasks", "/Create", "/TN", TRIAL_TASK, "/TR", _self_cmd("--trial"), "/SC", "ONLOGON", "/RL",
                  "HIGHEST", "/IT", "/DELAY", "0000:15", "/F"], 20, log)[0] == 0:
            E.task_anywhere(TRIAL_TASK, log)
    log(tr("trial.started", n=len(ids)))
    return {"ok": True, "n": len(ids)}


def trial_state():
    """-> None | ('active', trial) — ще не перезавантажувались | ('decide', trial) — пора вирішувати."""
    t = F.CFG["trial"]
    if not t or not isinstance(t, dict):  # 7.5.1: зіпсований запис у settings.json — немов пробного режиму немає
        return None
    boot = t.get("boot", 0)
    rebooted = boot_time() > (boot if isinstance(boot, (int, float)) and not isinstance(boot, bool) else 0) + 120
    return ("decide" if rebooted else "active"), t


def end_trial(keep: bool, log, progress=None) -> dict:
    t = F.CFG["trial"] or {}
    res = {"ok": True, "kept": keep}
    if not keep and t.get("ids"):
        res.update(E.undo_ids(t["ids"], log, progress))
        left = [i for i in t["ids"] if E.JOURNAL.has(i)]
        if left:  # аудит 7.9: зупинено чи не все відкотилось — пробний режим лишається, щоб повторити
            F.CFG["trial"] = dict(t, ids=left)
            log(tr("trial.left", n=len(left)))
            return dict(res, ok=False)
    F.CFG["trial"] = None
    if E.IS_WIN and not E.DRY_RUN:
        E.run(["schtasks", "/Delete", "/TN", TRIAL_TASK, "/F"], 20)
    log(tr("trial.kept") if keep else tr("trial.reverted"))
    return res


# ───────────────────────── обслуговування за розкладом ─────────────────────────
MAINT_DIRS = [r"%TEMP%", r"%SystemRoot%\Temp", r"%LOCALAPPDATA%\CrashDumps",
              r"%ProgramData%\Microsoft\Windows\WER\ReportArchive", r"%ProgramData%\Microsoft\Windows\WER\ReportQueue"]


def _maint_dir(d: str) -> str:
    """7.8 (аудит): папки з Windows API, а не зі змінних середовища — їх (HKCU\\Environment) пише будь-яка програма
    користувача, а обслуговування видаляє файли з правами адміністратора."""
    import secfs as SF
    if d == "%TEMP%":
        return E._user_temp()
    for var, real in (("%SystemRoot%", SF.windows_dir()), ("%LOCALAPPDATA%", SF.local_appdata()),
                      ("%ProgramData%", SF.program_data())):
        if d.startswith(var):
            return real + d[len(var):] if real else ""
    return ""


def run_maintenance(log) -> dict:
    """Тихе обслуговування: тимчасові файли, звіти про збої, перевірка сторожем. Без перезапуску Провідника."""
    log(tr("maint.start"))
    freed = 0
    if not E.DRY_RUN:
        for d in MAINT_DIRS:
            path = _maint_dir(d)
            if path:
                # 7.9 (аудит): лише файли, старші за добу, — у %TEMP% саме зараз може працювати інсталятор
                freed += E.clean_dir(path, 86400)
    else:
        log("  [dry-run] TEMP, Windows\\Temp, CrashDumps, WER")
    log(tr("e.freed_mb", mb=f"{freed / 2**20:.0f}"))
    g = run_check(log)
    info = dict(ts=int(time.time()), freed_mb=round(freed / 2**20), reverted=len(g["reverted"]))
    F.CFG["maint_last"] = info
    try:
        # 7.1.1: журнал — у захищеній папці (admin_dir): у %APPDATA% на місці maintenance.log програма користувача
        # могла поставити посилання, і OptimaX з правами адміністратора дописувала б у будь-який файл
        with open(os.path.join(E.admin_dir("logs"), "maintenance.log"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M") + f"  freed={info['freed_mb']}MB reverted={info['reverted']}\n")
    except (OSError, ValueError):
        pass
    log(tr("maint.done"))
    return info


def game_running() -> bool:
    """7.9 (аудит): увімкнений режим гри чи запущена відома гра — обслуговування за розкладом не заважає."""
    if F.CFG["booster_state"]:
        return True
    import overlay as OV
    # Wallpaper Engine, SteamVR, Blender — теж у списку Steam, але працюють увесь день
    return bool({(n or "").lower() for _pid, n in E.processes()} & (OV.known_games() - F.NOT_GAME_EXES))


def _maint_file() -> str:
    return os.path.join(E.admin_dir("state"), "maintenance-last.json")


def save_maintenance() -> None:
    """7.9 (аудит): підсумок окремого процесу — у захищену папку, а не в settings.json поверх запущеного вікна."""
    E._write_atomic(_maint_file(), {k: F.CFG[k] for k in ("maint_last", "guard_state")}, durable=False)


def load_maintenance() -> bool:
    """Вікно забирає підсумок обслуговування за розкладом (лише новіший за свій). True — щось нове."""
    got = False
    try:
        with open(_maint_file(), encoding="utf-8") as f:
            d = json.load(f)
        for k in ("maint_last", "guard_state"):
            new = F._shape(k, d.get(k))
            if new and new.get("ts", 0) > (F.CFG[k] or {}).get("ts", 0):
                F.CFG[k] = new
                got = True
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return got


def set_schedule(on: bool, day: int, hour: int, log=lambda *_: None) -> bool:
    if not E.IS_WIN or E.DRY_RUN:
        F.CFG["schedule"] = dict(enabled=on, day=day, hour=hour)
        return True
    if on:
        if not F.elevated_tasks_ok(log):
            return False
        rc, _ = E.run(["schtasks", "/Create", "/TN", MAINT_TASK, "/TR", _self_cmd("--maintenance"), "/SC", "WEEKLY",
                       "/D", DAYS[day % 7], "/ST", f"{hour % 24:02d}:00", "/RL", "HIGHEST", "/IT", "/F"], 20, log)
    else:
        rc, _ = E.run(["schtasks", "/Delete", "/TN", MAINT_TASK, "/F"], 20, log)
        if rc != 0 and E.run(["schtasks", "/Query", "/TN", MAINT_TASK], 20, ro=True)[0] != 0:
            rc = 0  # 7.8 (аудит): задачі вже немає (прибрали вручну чи чистильником) — вимкнення теж вдалося
    if rc == 0:  # 7.8 (аудит): налаштування — лише після справжньої зміни задачі
        F.CFG["schedule"] = dict(enabled=on, day=day, hour=hour)
    return rc == 0
