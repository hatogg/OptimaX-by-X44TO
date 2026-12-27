"""
OptimaX 7.6 — «Еко» і «Продуктивність»: режим для роботи від зарядної станції чи ДБЖ, коли вимкнули світло.

Еко — один запис журналу (ECO_ID), тож «Продуктивність» — це просто його відкат, а не «застосувати все знову»:
• схема живлення «OptimaX Eco» (копія «Економії енергії», інакше «Збалансованої»): без турбо, максимальний стан
  процесора CPU_MAX %. Схема окрема — твіки користувача лежать у його власній схемі й не змінюються; відкат
  вмикає саме ту схему, що була, і видаляє нашу. Якщо схему закріплено політикою (lock_power) — політика теж на
  час Еко вказує на нашу схему й повертається першою;
• фонові служби зі списку BG_SERVICES, які зараз працюють, — зупиняються (тип запуску не змінюється), відкат їх
  запускає; оновлення Windows — на паузі ECO_PAUSE_DAYS днів (якщо паузу не тримає зміна «Пауза оновлень»).
Поза журналом (бо в нього свій механізм):
• ліміт потужності відеокарти — gputune (NVML / ADLX), той самий запис журналу «--gpu-reset», що й у розділі
  кулерів: OptimaX-Rescue.cmd і «Відкотити все» повертають заводські значення. Драйвер NVIDIA скидає ліміт після
  перезавантаження — тоді OptimaX ставить його знову, поки Еко ввімкнено (startup);
• частота екрана 60 Гц (за бажанням) — як у ноутбука на батареї (power.py), попередня частота — у eco_state.

Перемикання: кнопка на сторінці, трей, гаряча клавіша, ярлики на робочому столі (задачі планувальника з найвищими
правами — без вікна UAC) і, за бажанням, автоматично, коли Windows бачить живлення від батареї (ДБЖ через USB чи
ноутбук). Зарядні станції комп'ютеру про відключення світла не кажуть — для них ярлики й гаряча клавіша.
"""
from __future__ import annotations

import subprocess
import time

import engine as E
import features as F
import power as PW
from i18n import tr

ECO_ID = F.ECO_ID
ECO_GUID = "e4a9c3f1-7b2d-4c65-8f0e-3a1d9b6c5e27"  # наша схема: сталий GUID, щоб не плодити копії
ECO_NAME = "OptimaX Eco"
LOCK_KEY = E.LOCK_KEY  # те саме, що пише зміна lock_power
# фонові служби, без яких ПК працює звичайно, крім друку й самої служби оновлень (оновлення —
# паузою, а не зупинкою служби посеред встановлення)
BG_SERVICES = ("WSearch", "SysMain", "DiagTrack", "WerSvc", "BITS", "DoSvc", "MapsBroker")
ECO_PAUSE_DAYS = 7  # забули повернути «Продуктивність» — пауза оновлень однаково закінчиться сама
CPU_MIN, CPU_MAX = 30, 99
GPU_MIN, GPU_MAX = 50, 95
DEFAULTS = {"cpu_max": 70, "turbo_off": True, "gpu_limit": True, "gpu_pct": 70, "pause_bg": True, "hz60": False,
            "auto": False}
TASKS = {"eco": "OptimaX Eco", "perf": "OptimaX Performance"}
PROFILES = ("eco", "perf")
DEMO = {"shortcuts": False}


def _int(v, lo: int, hi: int, default: int) -> int:
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def settings(cfg=None) -> dict:
    """Налаштування Еко з settings.json — лише дані: числа в межах, перемикачі — справжні bool."""
    raw = (cfg or F.CFG)["eco"]
    raw = raw if isinstance(raw, dict) else {}
    out = dict(DEFAULTS)
    for k in ("turbo_off", "gpu_limit", "pause_bg", "hz60", "auto"):
        if isinstance(raw.get(k), bool):
            out[k] = raw[k]
    out["cpu_max"] = _int(raw.get("cpu_max"), CPU_MIN, CPU_MAX, DEFAULTS["cpu_max"])
    out["gpu_pct"] = _int(raw.get("gpu_pct"), GPU_MIN, GPU_MAX, DEFAULTS["gpu_pct"])
    return out


def save(cfg, **kw) -> dict:
    cur = settings(cfg)
    cur.update({k: v for k, v in kw.items() if k in DEFAULTS})
    cfg["eco"] = cur
    return settings(cfg)


def active() -> bool:
    return F.eco_active()


def state(cfg=None) -> dict:
    st = (cfg or F.CFG)["eco_state"]
    return dict(st) if isinstance(st, dict) else {}


def profile_arg(argv) -> str:
    """--profile=eco | --profile=perf (ярлики й задачі планувальника) -> 'eco' | 'perf' | ''."""
    for a in argv or ():
        if isinstance(a, str) and a.startswith("--profile="):
            v = a.split("=", 1)[1].strip().lower()
            return v if v in PROFILES else ""
    return ""


# ───────────────────────── схема живлення ─────────────────────────
def _set(guid: str, setting: str, value: int, log) -> bool:
    ok = True
    for verb in ("-setacvalueindex", "-setdcvalueindex"):
        rc, _out = E.run(["powercfg", verb, guid, "SUB_PROCESSOR", setting, str(int(value))], 10, log,
                         stoppable=False)
        ok = ok and rc == 0
    return ok


def f_eco_scheme(ctx) -> None:
    log = ctx.log
    s = settings()
    old = E.active_scheme()
    if old == ECO_GUID:  # наша схема вже активна без запису журналу (збій минулого разу) — повертати на «Збалансовану»
        old = E.BALANCED
    if not old:
        log(tr("e.scheme_unread"))
        ctx.fail("powercfg /getactivescheme")
        return
    if E.DRY_RUN or not E.IS_WIN:
        log(f"  [dry-run] powercfg: {ECO_NAME} (CPU ≤ {s['cpu_max']}%, turbo {'off' if s['turbo_off'] else 'on'})")
        ctx.undo.append({"t": "cmd", "c": f"powercfg -setactive {old}"})
        return
    # записи відкату — до змін (LIFO): спершу (під час відкату — останнім) видалити нашу схему, потім повернути стару
    # 7.9 (аудит 2): звичайні команди powercfg — їх відкат виконує engine._undo_powercfg: зі схемою, яку тримає політика
    # («Закріпити схему живлення»), і без «видалено», коли Windows відмовила видаляти активну
    ctx.undo.append({"t": "cmd", "c": f"powercfg -delete {ECO_GUID}"})
    if ECO_GUID not in {g for g, _n in E.list_schemes()}:
        rc, out = E.run(["powercfg", "-duplicatescheme", E.POWER_SAVER, ECO_GUID], 15, log, stoppable=False)
        if rc != 0:  # «Економії енергії» немає (Modern Standby) — від «Збалансованої»
            rc, out = E.run(["powercfg", "-duplicatescheme", E.BALANCED, ECO_GUID], 15, log, stoppable=False)
        if rc != 0:
            log(tr("eco.scheme_fail", msg=E.first_line(out)))
            ctx.fail("powercfg -duplicatescheme")
            return
    E.run(["powercfg", "-changename", ECO_GUID, ECO_NAME], 10, log)
    if s["turbo_off"] and not _set(ECO_GUID, "PERFBOOSTMODE", 0, log):
        ctx.fail("PERFBOOSTMODE")
    if not _set(ECO_GUID, "PROCTHROTTLEMAX", s["cpu_max"], log):
        ctx.fail("PROCTHROTTLEMAX")
    _set(ECO_GUID, "PROCTHROTTLEMIN", 5, log)
    rec = {"t": "cmd", "c": f"powercfg -setactive {old}"}
    ctx.undo.append(rec)
    pol = E.reg_get(LOCK_KEY, "ActivePowerScheme")
    if pol and str(pol[1]).lower() != ECO_GUID:
        # зміна «Закріпити схему живлення»: політика інакше повертала б закріплену схему. Запис реєстру — після
        # запису «увімкнути стару схему», тож під час відкату політика повертається першою
        E.exec_op(E.R(LOCK_KEY, "ActivePowerScheme", ECO_GUID, "sz"), ctx)
    rc, out = E.run(["powercfg", "-setactive", ECO_GUID], 15, log, stoppable=False)
    if rc != 0 or E.active_scheme() != ECO_GUID:
        log(tr("eco.scheme_fail", msg=E.first_line(out)))
        ctx.fail("powercfg -setactive")
        if rc != E.TIMEOUT_RC and E.active_scheme() == old:
            ctx.undo.discard(rec)
        return
    log(tr("eco.scheme_on", cpu=s["cpu_max"]))


f_eco_scheme.cmd = f"powercfg -duplicatescheme → {ECO_NAME}; PERFBOOSTMODE=0; PROCTHROTTLEMAX"


def f_eco_services(ctx) -> None:
    """Зупинити фонові служби, що зараз працюють. Тип запуску не змінюється — відкат лише запускає їх знову."""
    stopped = 0
    for name in BG_SERVICES:
        if not F.service_running(name):
            continue
        ctx.undo.append({"t": "ps", "c": f"Start-Service -Name '{name}' -ErrorAction SilentlyContinue; exit 0"})
        # 7.9 (аудит): sc stop, а не net stop /y: залежні служби мовчки не зупиняються — Windows відмовить
        rc, _out = E.run(["sc", "stop", name], 30, ctx.log, stoppable=False)
        stopped += int(rc == 0)
        if rc != 0:  # 7.8 (аудит): служба не зупинилась — Eco не «повністю ввімкнено»
            ctx.fail(f"sc stop {name}")
    ctx.log(tr("eco.services", n=stopped))


f_eco_services.cmd = "sc stop " + " / ".join(BG_SERVICES)


def _pause_end() -> str:
    return E._utc_iso(ECO_PAUSE_DAYS)


def _ops(ctx) -> list:
    s = settings()
    ops = [E.F(f_eco_scheme)]
    if s["pause_bg"]:
        ops.append(E.F(f_eco_services))
        if not E.JOURNAL.has("wu_pause"):  # паузу вже тримає зміна каталогу — її не перезаписуємо
            ops += [E.R(E.WUX, "PauseUpdatesExpiryTime", _pause_end(), "sz"),
                    E.R(E.WUX, "PauseFeatureUpdatesStartTime", E._wu_now(), "sz"),
                    E.R(E.WUX, "PauseFeatureUpdatesEndTime", _pause_end(), "sz"),
                    E.R(E.WUX, "PauseQualityUpdatesStartTime", E._wu_now(), "sz"),
                    E.R(E.WUX, "PauseQualityUpdatesEndTime", _pause_end(), "sz")]
    return ops


def tweak() -> E.Tweak:
    t = E.Tweak(ECO_ID, "perf", [E.D(_ops)], custom=True)
    t._title = tr("eco.journal")
    return t


# ───────────────────────── відеокарта ─────────────────────────
def _tuner():
    import gputune as GT
    return GT.SESSION.open()


def unit_text(unit: str) -> str:
    return tr("sn.u.w") if unit == "W" else str(unit or "")


def gpu_target(caps: dict, pct: int):
    """Ліміт для Еко: NVIDIA — pct % від стандартного (не нижче межі драйвера й POWER_MIN_PCT); AMD — найнижчий
    дозволений драйвером зсув (у AMD це відсотки від стандартного, і діапазон малий)."""
    p = (caps or {}).get("power")
    if not p:
        return None
    if p.get("unit") == "W":
        return int(max(p["min"], min(p["max"], round(p["default"] * pct / 100))))
    return int(p["min"])


def _gpu_apply(cfg, log, prev=None) -> dict:
    """-> {key, prev, set, unit} або {} (ліміт не змінено)."""
    import gputune as GT
    try:
        t = _tuner()
    except Exception as e:  # noqa: BLE001 — без відеокарти Еко однаково працює
        log(tr("eco.gpu_na", why=f"{type(e).__name__}: {e}"))
        return {}
    if not t.ok() or "power" not in t.caps:
        log(tr("eco.gpu_na", why=tr((t.why or {}).get("power") or "gt.why.unsupported")))
        return {}
    target = gpu_target(t.caps, settings(cfg)["gpu_pct"])
    cur = t.read().get("power_limit")
    if prev is None:
        prev = cur
    if target is None or (cur is not None and target >= cur):
        log(tr("eco.gpu_low", cur=cur, unit=unit_text(t.caps["power"]["unit"])))
        return {}
    try:
        GT.remember_original(cfg, t)  # запис журналу «--gpu-reset»: Rescue і «Відкотити все» повернуть карту
    except RuntimeError as e:
        log(str(e))
        return {}
    if not t.power_set(target):
        log(tr("eco.gpu_fail", err=t.last_error or "—"))
        return {}
    unit = t.caps["power"]["unit"]
    log(tr("eco.gpu_on", gpu=t.name, cur=cur, new=target, unit=unit_text(unit)))
    return {"key": t.key, "prev": prev, "set": target, "unit": unit}


def _gpu_restore(cfg, log, st: dict) -> bool:
    import gputune as GT
    if not st.get("key"):
        return True
    try:
        t = _tuner()
    except Exception as e:  # noqa: BLE001
        log(tr("eco.gpu_back_fail", err=f"{type(e).__name__}: {e}"))
        return False
    if not t.ok() or t.key != st["key"]:
        log(tr("eco.gpu_back_fail", err=tr("gt.why.no_gpu")))
        return False
    tune = GT.state(cfg)
    prev = st.get("prev")
    if tune.get("active") or not isinstance(prev, int) or isinstance(prev, bool):
        # профіль кулерів / андервольту користувача — лише наш ліміт назад, решту не чіпаємо
        ok = isinstance(prev, int) and not isinstance(prev, bool) and t.power_set(prev)
    else:
        ok = GT.restore_original(cfg, t)  # картою більше ніхто не керує — заводські значення й без запису журналу
    log(tr("eco.gpu_back") if ok else tr("eco.gpu_back_fail", err=t.last_error or "—"))
    return ok


# ───────────────────────── перемикання ─────────────────────────
@E._serial
def enable(cfg, log, auto: bool = False) -> dict:
    if active():
        return {"ok": 1, "already": True}
    s = settings(cfg)
    log(tr("eco.on_t"))
    # режим гри чи профіль гри тримають «Максимальну продуктивність» — спершу повертаємо їхню схему, інакше
    # «Продуктивність» потім увімкнула б не вашу схему, а схему режиму гри
    # 7.9 (аудит): під замком режиму гри — «Еко» вмикається кілька секунд (зупинка служб), а фоновий такт за 4 с знову
    # вмикав режим гри: запису «Еко» в журналі ще не було, тож «Максимальна продуктивність» лягала поверх «Еко»
    with F._BOOST_LOCK:
        if F.BOOSTER.active:
            F.BOOSTER.stop(log)
        if E.JOURNAL.has(F.PROFILE_POWER_ID):
            E.undo_ids([F.PROFILE_POWER_ID], log, by="eco")
        st = {"ts": int(time.time()), "auto": bool(auto)}
        cfg["eco_state"] = st  # одразу: аварія посеред перемикання не має загубити, що повертати
        res = E.apply_tweaks([tweak()], log, header=False, by="eco")
    if s["gpu_limit"]:
        st["gpu"] = _gpu_apply(cfg, log)
        cfg["eco_state"] = st
    hz_bad = 0
    if s["hz60"]:
        rates = PW.rates()
        cur = PW.current_rate()
        target = min([r for r in rates if r >= 60] or [cur])
        if rates and target < cur:
            # 7.8 (аудит): стару частоту — до зміни: аварія одразу після перемикання не має лишити екран на 60 Гц
            # без запису, що повертати
            st["hz"] = cur
            cfg["eco_state"] = st
            err = getattr(cfg, "save_error", None)
            if err:
                # 7.9 (аудит 2): стара частота не записалася на диск (диск повний, файл зайнятий) — після аварії її
                # нікому було б повернути, тож екран не чіпаємо
                log(tr("v78g.hz_mark_fail", err=err))
                st.pop("hz")
                cfg["eco_state"] = st
                hz_bad = 1
            elif PW.set_rate(target):
                log(tr("eco.hz", hz=target))
            else:
                st.pop("hz", None)
                cfg["eco_state"] = st
    if not active():  # схему не ввімкнено й нічого не записано — Еко не діє
        cfg["eco_state"] = None
        if st.get("gpu"):
            _gpu_restore(cfg, log, st["gpu"])
        if st.get("hz"):
            PW.set_rate(st["hz"])
    on = active()
    log(tr("eco.done") if on else tr("eco.fail"))
    out = dict(res if isinstance(res, dict) else {}, eco=on)
    out["partial"] = int(out.get("partial") or 0) + hz_bad
    if not on:
        out["fail"] = max(1, int(out.get("fail") or 0))
    return out


@E._serial
def disable(cfg, log) -> dict:
    st = state(cfg)
    log(tr("eco.off_t"))
    res = {}
    if E.JOURNAL.has(ECO_ID):
        res = E.undo_ids([ECO_ID], log, by="eco")
    ok = not E.JOURNAL.has(ECO_ID)
    gpu_ok = True
    hz_left = False
    if isinstance(st.get("gpu"), dict):
        gpu_ok = _gpu_restore(cfg, log, st["gpu"])
    gpu_left = not gpu_ok
    hz = st.get("hz")
    if isinstance(hz, int) and not isinstance(hz, bool):
        rates = PW.rates()
        if hz in rates and PW.set_rate(hz):  # 7.6: частота з settings.json — лише одна з тих, що дає монітор
            log(tr("eco.hz_back", hz=hz))
        elif hz in rates and PW.current_rate() != hz:
            gpu_ok = False  # 7.8 (аудит): частоту не повернули — «частково», а не «повернуто»
            log(tr("eco.hz_back_fail", hz=hz))
            hz_left = True
    if not E.JOURNAL.has(ECO_ID):
        # 7.8 (аудит): неповернену частоту не забуваємо — фонова перевірка (_leftovers) спробує ще. 7.9: і ліміт
        # відеокарти (драйвер саме перезапускався) — інакше карта лишалася б обмеженою
        left = {"hz": hz} if hz_left else {}
        if gpu_left:
            left["gpu"] = st["gpu"]
        cfg["eco_state"] = dict(left, tries=0) if left else None
    log(tr("eco.back") if ok and gpu_ok else tr("eco.back_part"))
    out = {"undone": int((res or {}).get("undone") or 0), "eco": active(),
           "partial": int((res or {}).get("partial") or 0) + int(not gpu_ok)}
    if not ok:
        out["fail"] = 1
    return out


def _leftovers(cfg, log, st: dict) -> None:
    """Запис журналу «Еко» відкотили не кнопкою «Продуктивність» («Резервні копії», «Відкотити все») — повернути
    й те, що поза журналом: ліміт відеокарти й частоту екрана."""
    left = {}
    if isinstance(st.get("gpu"), dict) and not _gpu_restore(cfg, log, st["gpu"]):
        left["gpu"] = st["gpu"]
    hz = st.get("hz")
    if isinstance(hz, int) and not isinstance(hz, bool) and hz in PW.rates():
        if not PW.set_rate(hz) and PW.current_rate() != hz:
            left["hz"] = hz
    tries = st.get("tries") if isinstance(st.get("tries"), int) and not isinstance(st.get("tries"), bool) else 0
    # 7.8 (аудит): ще кілька спроб, а не одразу забути
    cfg["eco_state"] = dict(left, tries=tries + 1) if left and tries < 3 else None


@E._serial
def startup(cfg, log) -> dict:
    """Під час запуску OptimaX (і у фоні): Еко ввімкнено, а драйвер відеокарти після перезавантаження скинув ліміт —
    ставимо знову; Еко відкотили в обхід «Продуктивності» — повертаємо решту (_leftovers)."""
    st = state(cfg)
    if not active():
        if st:
            _leftovers(cfg, log, st)
        return {"ok": 1}
    g = st.get("gpu")
    if isinstance(g, dict) and g.get("key") and settings(cfg)["gpu_limit"]:
        try:
            cur = _tuner().read().get("power_limit")
        except Exception:  # noqa: BLE001
            cur = None
        if cur is not None and cur != g.get("set"):
            st["gpu"] = _gpu_apply(cfg, log, prev=g.get("prev")) or g
            cfg["eco_state"] = st
    return {"ok": 1}


class AutoSwitch:
    """Еко від батареї: Windows бачить батарею — ноутбук або ДБЖ, підключене через USB. Повертає 'eco' | 'perf' |
    None. «Продуктивність» — лише якщо Еко ввімкнулося саме так (ручне Еко автоматика не вимикає)."""

    def __init__(self):
        self.last = None

    def tick(self, cfg, on_ac=None) -> str:
        if not settings(cfg)["auto"]:
            self.last = None
            return None
        ac = PW.on_ac() if on_ac is None else on_ac
        prev, self.last = self.last, ac
        if prev == ac:
            return None
        if not ac and not active():
            return "eco"
        # аудит 7.9: і перший такт після запуску (prev — None): батарея сіла, ПК вимкнувся посеред «Еко», світло
        # повернулося вже без OptimaX — інакше автоматичне «Еко» лишалося б увімкненим назавжди
        if ac and active() and state(cfg).get("auto"):
            return "perf"
        return None


# ───────────────────────── ярлики й задачі ─────────────────────────
def shortcut_names() -> dict:
    return {"eco": tr("eco.lnk_eco"), "perf": tr("eco.lnk_perf")}


def _tasks_ps(cmd: list) -> str:
    exe, base = cmd[0], subprocess.list2cmdline(cmd[1:])
    parts = []
    for prof, name in TASKS.items():
        args = (base + " " if base else "") + f"--profile={prof}"
        # від батареї теж (світла немає — живлення якраз від ДБЖ), без обмеження часу: якщо OptimaX ще не працює,
        # задача й запускає саму програму
        parts.append(
            f"$a=New-ScheduledTaskAction -Execute {E._psq(exe)} -Argument {E._psq(args)};"
            "$p=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) "
            "-LogonType Interactive -RunLevel Highest;"
            "$s=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
            "-ExecutionTimeLimit (New-TimeSpan -Seconds 0) -MultipleInstances IgnoreNew;"
            f"Register-ScheduledTask -TaskName {E._psq(name)} -Action $a -Principal $p -Settings $s -Force | Out-Null")
    return "$ErrorActionPreference='Stop';" + ";".join(parts)


def _links_ps(icon: str) -> str:
    import secfs as SF
    sch = SF.sysexe("schtasks.exe")
    names = shortcut_names()
    parts = ["$ErrorActionPreference='Stop';$d=[Environment]::GetFolderPath('Desktop');$w=New-Object -ComObject "
             "WScript.Shell"]
    for prof, task in TASKS.items():
        parts.append(
            f"$f=Join-Path $d {E._psq(names[prof] + '.lnk')};"
            # 7.6: робочий стіл пише будь-яка програма користувача — посилання на місці ярлика не переходимо
            "if(Test-Path -LiteralPath $f){if((Get-Item -LiteralPath $f -Force).Attributes -band "
            "[IO.FileAttributes]::ReparsePoint){exit 5};Remove-Item -LiteralPath $f -Force};"
            f"$l=$w.CreateShortcut($f);$l.TargetPath={E._psq(sch)};"
            f"$l.Arguments={E._psq('/Run /TN ' + subprocess.list2cmdline([task]))};$l.WindowStyle=7;"
            + (f"$l.IconLocation={E._psq(icon + ',0')};" if icon else "") + "$l.Save()")
    return ";".join(parts)


def create_shortcuts(log) -> bool:
    if not E.IS_WIN or E.DRY_RUN:
        DEMO["shortcuts"] = True
        log("  [dry-run] " + ", ".join(shortcut_names().values()))
        return True
    if not F.elevated_tasks_ok(log):  # задачі з найвищими правами — лише для встановленої копії
        return False
    other = E.other_user()
    if other:
        # 7.8 (аудит): OptimaX запущено з паролем іншого адміністратора — задачі були б від його імені (і працювали б
        # лише в його сеансі), а ярлики лягли б на ЙОГО робочий стіл, не того, хто за ПК
        log(tr("eco.lnk_other", user=other[0], admin=other[1]))
        return False
    cmd = F._self_command()
    rc, out = E.ps(_tasks_ps(cmd), 60, log)
    if rc != 0:
        log(tr("eco.lnk_fail", err=E.first_line(out)))
        return False
    icon = cmd[0] if len(cmd) == 1 else ""
    rc, out = E.ps(_links_ps(icon), 30, log)
    if rc != 0:
        log(tr("eco.lnk_fail", err=E.first_line(out) or rc))
        return False
    log(tr("eco.lnk_ok"))
    return True


def remove_shortcuts(log) -> bool:
    if not E.IS_WIN or E.DRY_RUN:
        DEMO["shortcuts"] = False
        return True
    ok = True
    for name in TASKS.values():
        ok = F.delete_task(name, log) and ok
    remove_links(log)
    return ok


def remove_links(log) -> None:
    """Лише файли ярликів на робочому столі (задачі видаляє інсталятор сам — lifecycle.TASKS)."""
    if not E.IS_WIN or E.DRY_RUN:
        return
    names = [E._psq(n + ".lnk") for n in shortcut_names().values()]
    E.ps("$d=[Environment]::GetFolderPath('Desktop');foreach($n in @(" + ",".join(names) + ")){$f=Join-Path $d $n;"
         "if((Test-Path -LiteralPath $f) -and -not ((Get-Item -LiteralPath $f -Force).Attributes -band "
         "[IO.FileAttributes]::ReparsePoint)){Remove-Item -LiteralPath $f -Force}}", 20, log)


def shortcuts_exist() -> bool:
    if not E.IS_WIN:
        return DEMO["shortcuts"]
    rc, _ = E.run(["schtasks", "/Query", "/TN", TASKS["eco"]], 10, ro=True)
    return rc == 0


def summary(cfg=None) -> list:
    """Що зробить Еко з поточними налаштуваннями — рядки для сторінки (ключі рядків з параметрами)."""
    s = settings(cfg)
    out = [("eco.do.cpu", {"cpu": s["cpu_max"]})]
    if s["turbo_off"]:
        out.append(("eco.do.turbo", {}))
    if s["gpu_limit"]:
        out.append(("eco.do.gpu", {"pct": s["gpu_pct"]}))
    if s["pause_bg"]:
        out.append(("eco.do.bg", {}))
    if s["hz60"]:
        out.append(("eco.do.hz", {}))
    return out
