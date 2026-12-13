"""
OptimaX 7.8 — Windows Update на час гри (опція режиму гри «wu_hold»).

Дві частини:
• сторож служб: режим гри зупиняє wuauserv / DoSvc / BITS один раз (features._heavy), а Windows (UsoSvc, тригери
  служб) може запустити їх знову посеред гри. Раз на WATCH_S секунд — стан цих служб через Service Control Manager
  (ctypes, без підпроцесів); служба, яку зупинив режим гри і яку Windows знову запустила, зупиняється ще раз — не
  більше MAX_RESTOPS разів на службу за гру, далі лише запис у журнал (з Windows не боремося);
• «Період активності» Windows Update (UX\\Settings ActiveHoursStart/End, SmartActiveHoursState): на час гри
  зсуваємо так, щоб він покривав найближчі GAME_HOURS годин, — у межах періоду активності Windows не
  перезавантажує ПК для встановлення оновлень. Через журнал (запис відкату — до зміни, Rescue.cmd теж повертає).
  Після гри повертаємо старі значення, лише якщо їх ніхто не змінив за час гри (інакше це чуже рішення — лишаємо й
  прибираємо запис журналу). Групові політики (Policies\\...\\WindowsUpdate) не чіпаємо: якщо період задає політика —
  пропускаємо з поясненням.
"""
from __future__ import annotations

import ctypes
import math
import time

import engine as E
from i18n import tr

WU_SERVICES = ("wuauserv", "DoSvc", "BITS")
WATCH_S = 120  # як часто сторож дивиться на служби
MAX_RESTOPS = 3  # стільки разів за гру зупиняємо службу, яку Windows запускає знову; далі — лише запис у журнал
UX_KEY = r"HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
POL_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
POL_AU = POL_KEY + r"\AU"
HOURS_ID = "boost:wu_hours"
CFG_KEY = "wu_hours"  # що записав режим гри (для «не повертати, якщо змінено»)
GAME_HOURS = 10
# Windows 10 1703+ і Windows 11: період активності — до 18 годин (раніше — 12). Політика ActiveHoursMaxRange може
# звузити його до 8–18
MAX_SPAN = 18
DEFAULT_HOURS = (8, 17)  # значення Windows, якщо параметрів ще немає


# ───────────────────────── сторож служб ─────────────────────────
def watch_step(running: dict, ours, counts: dict, gave_up) -> tuple:
    """Один крок сторожа (чиста функція). running — {служба: True/False/None (невідомо)}; ours — служби, які
    зупинив режим гри; counts — скільки разів кожну вже зупиняли повторно (змінюється тут); gave_up — служби, про
    які вже написали «більше не зупиняємо». -> (що зупинити зараз, про що написати «здаємося»)."""
    stop, give_up = [], []
    for s in ours:
        if s not in WU_SERVICES or running.get(s) is not True:
            continue
        n = counts.get(s)
        # 7.8: лічильник із settings.json (його пише будь-яка програма) — лише невід'ємне ціле, інакше 0: рядок чи
        # список у файлі кидали ValueError / TypeError, і сторож падав щоразу до кінця гри
        n = n if isinstance(n, int) and not isinstance(n, bool) and n >= 0 else 0
        if n < MAX_RESTOPS:
            counts[s] = n + 1
            stop.append(s)
        elif s not in gave_up:
            give_up.append(s)
    return stop, give_up


class _SS(ctypes.Structure):  # SERVICE_STATUS_PROCESS
    _fields_ = [("type", ctypes.c_ulong), ("state", ctypes.c_ulong), ("accepted", ctypes.c_ulong),
                ("exit", ctypes.c_ulong), ("svc_exit", ctypes.c_ulong), ("check", ctypes.c_ulong),
                ("hint", ctypes.c_ulong), ("pid", ctypes.c_ulong), ("flags", ctypes.c_ulong)]


SERVICE_QUERY_STATUS, SERVICE_STOP = 0x4, 0x20
RUNNING_STATES = (2, 4)  # START_PENDING, RUNNING
_DEMO_RUN: dict = {}


def _adv():
    a = ctypes.windll.advapi32
    a.OpenSCManagerW.restype = ctypes.c_void_p
    a.OpenSCManagerW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong]
    a.OpenServiceW.restype = ctypes.c_void_p
    a.OpenServiceW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_ulong]
    a.CloseServiceHandle.argtypes = [ctypes.c_void_p]
    a.QueryServiceStatusEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong,
                                       ctypes.POINTER(ctypes.c_ulong)]
    a.ControlService.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
    return a


def svc_running(names) -> dict:
    """{служба: True/False/None} — без підпроцесів (OpenSCManager + QueryServiceStatusEx)."""
    if not E.IS_WIN:
        return {n: _DEMO_RUN.get(n, False) for n in names}
    out = {n: None for n in names}
    a = _adv()
    scm = a.OpenSCManagerW(None, None, 0x1)  # SC_MANAGER_CONNECT
    if not scm:
        return out
    try:
        for n in names:
            h = a.OpenServiceW(scm, n, SERVICE_QUERY_STATUS)
            if not h:
                continue
            try:
                st, need = _SS(), ctypes.c_ulong(0)
                if a.QueryServiceStatusEx(h, 0, ctypes.byref(st), ctypes.sizeof(st), ctypes.byref(need)):
                    out[n] = st.state in RUNNING_STATES
            finally:
                a.CloseServiceHandle(h)
    finally:
        a.CloseServiceHandle(scm)
    return out


def svc_stop(name: str) -> bool:
    """Зупинити службу (ControlService SERVICE_CONTROL_STOP) — без net.exe: посеред гри підпроцесів не запускаємо."""
    if name not in WU_SERVICES:
        return False
    if not E.IS_WIN or E.DRY_RUN:
        _DEMO_RUN[name] = False
        return True
    a = _adv()
    scm = a.OpenSCManagerW(None, None, 0x1)
    if not scm:
        return False
    try:
        h = a.OpenServiceW(scm, name, SERVICE_STOP | SERVICE_QUERY_STATUS)
        if not h:
            return False
        try:
            st = _SS()
            return bool(a.ControlService(h, 1, ctypes.byref(st)))  # SERVICE_CONTROL_STOP
        finally:
            a.CloseServiceHandle(h)
    finally:
        a.CloseServiceHandle(scm)


# ───────────────────────── період активності ─────────────────────────
def _hour(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 23 else None


def covers(start: int, end: int, now_h: int, now_m: int, hours: int) -> bool:
    """Чи покриває період [start, end) (години, через північ теж) наступні hours годин від now_h:now_m."""
    span = (end - start) % 24
    if span == 0:  # однакові межі — період порожній (Windows такого не приймає з інтерфейсу)
        return False
    off = ((now_h - start) % 24) * 60 + now_m
    return off + hours * 60 <= span * 60


def plan_hours(now_h: int, now_m: int, cur_start, cur_end, hours: int = GAME_HOURS, max_span: int = MAX_SPAN):
    """Новий період активності на час гри -> (start, end) або None (нинішній і так покриває). Початок — поточна
    година, кінець — година, до якої минуть hours годин гри (округлення вгору), але не довше max_span."""
    s, e = _hour(cur_start), _hour(cur_end)
    if s is None or e is None:
        s, e = DEFAULT_HOURS
    if covers(s, e, now_h, now_m, hours):
        return None
    span = min(max(1, math.ceil((now_m + hours * 60) / 60)), max(1, min(max_span, MAX_SPAN)))
    return now_h % 24, (now_h + span) % 24


def policy_decision(pol: dict) -> tuple:
    """Групові політики Windows Update -> (причина пропуску або None, максимальна тривалість періоду).
    pol — {ім'я: значення} з Policies\\...\\WindowsUpdate і ...\\AU (None — немає)."""
    def on(name):
        return pol.get(name) == 1
    if on("SetActiveHours") or pol.get("ActiveHoursStart") is not None or pol.get("ActiveHoursEnd") is not None:
        return "policy", MAX_SPAN  # період задає адміністратор — не наше рішення
    if on("NoAutoRebootWithLoggedOnUsers"):
        return "noreboot", MAX_SPAN  # політика й так не дає перезавантажувати, поки користувач у системі
    span = MAX_SPAN
    rng = pol.get("ActiveHoursMaxRange")
    if on("SetActiveHoursMaxRange") and isinstance(rng, int) and 8 <= rng <= 18:
        span = rng
    return None, span


def restore_ok(ours: dict, now: dict) -> bool:
    """Повертати старі значення можна, лише якщо зараз стоїть саме те, що записав режим гри: інакше період за час гри
    змінив користувач, Windows чи інша програма — це чуже рішення."""
    if not isinstance(ours, dict) or not isinstance(now, dict):
        return False
    for k in ("start", "end"):
        if _hour(ours.get(k)) is None or now.get(k) != ours.get(k):
            return False
    if ours.get("smart") is not None and now.get("smart") != ours.get("smart"):
        return False
    return True


def _dword(path: str, name: str):
    v = E.reg_get(path, name)
    return v[1] if v and isinstance(v[1], int) else None


def read_hours() -> dict:
    return {"start": _dword(UX_KEY, "ActiveHoursStart"), "end": _dword(UX_KEY, "ActiveHoursEnd"),
            "smart": _dword(UX_KEY, "SmartActiveHoursState")}


def read_policy() -> dict:
    names = ("SetActiveHours", "ActiveHoursStart", "ActiveHoursEnd", "SetActiveHoursMaxRange", "ActiveHoursMaxRange")
    pol = {n: _dword(POL_KEY, n) for n in names}
    pol["NoAutoRebootWithLoggedOnUsers"] = _dword(POL_AU, "NoAutoRebootWithLoggedOnUsers")
    return pol


def hours_tweak(start: int, end: int, smart_off: bool) -> E.Tweak:
    ops = [E.R(UX_KEY, "ActiveHoursStart", start), E.R(UX_KEY, "ActiveHoursEnd", end)]
    if smart_off:  # «Автоматично змінювати період активності» посунув би його назад посеред гри
        ops.append(E.R(UX_KEY, "SmartActiveHoursState", 0))
    t = E.Tweak(HOURS_ID, "game", ops, custom=True)
    t._title = tr("v78g.wu_hours_t")
    return t


@E._serial
def hold(log, cfg=None, now=None) -> dict:
    """Режим гри увімкнувся: зсунути період активності (через журнал). -> {did, skip}.
    7.8: перевірка «вже зсунуто» і запис — під одним CHANGE_LOCK: режим гри вмикають кілька потоків (кнопка,
    «Бібліотека», профіль гри), і другий інакше бачив порожній журнал, поки перший ще писав, — і рапортував збій."""
    import features as F
    cfg = cfg or F.CFG
    if E.JOURNAL.has(HOURS_ID):  # уже зсунуто (минулий раз не повернули) — вдруге не пишемо
        return {"did": False, "skip": "held"}
    reason, span = policy_decision(read_policy() if E.IS_WIN else {})
    if reason:
        log(tr(f"v78g.wu_{reason}"))
        return {"did": False, "skip": reason}
    cur = read_hours() if E.IS_WIN else {"start": 8, "end": 17, "smart": None}
    lt = time.localtime(now or time.time())
    new = plan_hours(lt.tm_hour, lt.tm_min, cur["start"], cur["end"], GAME_HOURS, span)
    if new is None:
        log(tr("v78g.wu_covered"))
        return {"did": False, "skip": "covered"}
    smart_off = bool(cur.get("smart"))
    ours = {"start": new[0], "end": new[1], "smart": 0 if smart_off else None, "ts": int(time.time())}
    cfg[CFG_KEY] = ours  # що порівнювати після гри — до зміни
    r = E.apply_tweaks([hours_tweak(new[0], new[1], smart_off)], log, header=False, by="booster")
    if not r.get("ok"):
        if not E.JOURNAL.has(HOURS_ID):
            cfg[CFG_KEY] = None
        log(tr("v78g.wu_hours_fail"))
        return {"did": False, "skip": "fail", "partial": True}
    log(tr("v78g.wu_hours_on", start=new[0], end=new[1]))
    return {"did": True}


@E._serial
def release(log, cfg=None) -> dict:
    """Гру закрито (чи OptimaX запустилась після аварії): повернути старий період — лише якщо його не змінили."""
    import features as F
    cfg = cfg or F.CFG
    if not E.JOURNAL.has(HOURS_ID):
        cfg[CFG_KEY] = None
        return {"did": False}
    ours = cfg[CFG_KEY]
    now = read_hours() if E.IS_WIN else ({k: ours.get(k) for k in ("start", "end", "smart")}
                                         if isinstance(ours, dict) else {})
    if isinstance(ours, dict) and not restore_ok(ours, now):
        # період за час гри змінили не ми — лишаємо як є; запис журналу прибираємо, щоб відкат у «Резервних копіях»
        # чи Rescue.cmd не перезаписав чуже рішення
        E.JOURNAL.pop(HOURS_ID)
        cfg[CFG_KEY] = None
        log(tr("v78g.wu_hours_changed"))
        return {"did": False, "changed": True}
    # ours немає (settings.json скинуто) — журнал каже, що зсунули ми: повертаємо початкові значення
    r = E.undo_ids([HOURS_ID], log, by="booster")
    if E.JOURNAL.has(HOURS_ID):
        log(tr("v78g.wu_hours_undo_fail"))
        return {"did": False, "partial": True, **r}
    cfg[CFG_KEY] = None
    log(tr("v78g.wu_hours_back"))
    return {"did": True}


def pending() -> bool:
    """Після аварії: період активності досі зсунутий режимом гри."""
    return E.JOURNAL.has(HOURS_ID)
