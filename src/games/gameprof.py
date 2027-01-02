"""
OptimaX — профілі ігор (Game Booster 2.0): що змінювати, поки працює конкретна гра з «Бібліотеки».

Профіль гри — лише значення з білих списків:
• схема живлення на час гри: не змінювати / «Висока продуктивність» / «Максимальна продуктивність» (Ultimate,
  якщо її не вдається отримати — «Висока продуктивність», і про це пишеться в журнал);
• відеокарта для exe гри (налаштування «Графіка» Windows, GpuPreference): не змінювати / висока продуктивність (на
  ПК з майнінговою картою — саме вона, як у mining.py) / енергозбереження. Windows читає його під час запуску гри,
  тож воно діє, поки є профіль, і пишеться в журнал відкату одразу після збереження профілю (як «Мої ігри»);
• пріоритет процесу гри: не змінювати / звичайний / вище звичайного / високий. Реального часу немає й не буде:
  значення береться з settings.json, а realtime від імені адміністратора може «покласти» систему;
• чи вмикати режим гри (features.BOOSTER) з його власним відкатом.

Як це працює:
• фоновий такт головного вікна (needs_sync — лише порівняння імен процесів, без змін і без запуску програм) помічає,
  що exe гри з профілем запустився чи закрився, і лише тоді запускає sync у фоні;
• схема живлення — один запис журналу (features.PROFILE_POWER_ID) на всі запущені ігри з профілями: найсильніша з
  потрібних. Початкова схема записана один раз, тож дві гри одночасно не плутають, що повертати. Відкат — коли
  закриється остання така гра, коли закривається OptimaX, а після аварії — під час наступного запуску (recover) або
  через OptimaX-Rescue.cmd. Якщо схему вже змінив режим гри, профіль її не чіпає (і навпаки: режим гри не чіпає
  схему, яку тримає профіль) — повертає той, хто змінив;
• режим гри профіль вмикає лише тоді, коли той ще вимкнений, і вимикає, коли закриється остання гра з профілем, якій
  він потрібен;
• пріоритет — лише процесам, чий exe лежить у папці гри з бібліотеки; повертається, лише якщо в процесу досі наш
  пріоритет (гру закрили — повертати нічого).

Межа довіри: settings.json (профілі, бібліотека) пише будь-яка програма користувача. Звідти беремо лише значення з
білих списків; шлях exe — лише ім'я значення реєстру HKCU і перевірка «процес лежить у папці гри»: він ніколи не
запускається і не стає командою. Стан сесії («кому який пріоритет повернути після аварії») — у захищеній папці
%ProgramData%\\OptimaX\\state (як журнал відкату), і навіть із неї пріоритет повертається лише процесу з папки гри,
який досі має саме той пріоритет, що поставив профіль.
"""
from __future__ import annotations

import json
import math
import ntpath
import os
import threading
import time

import engine as E
import features as F
import gamescene as GS
from i18n import tr

POWER = ("keep", "high", "ultimate")
GPU = ("keep", "high", "saving")
PRIO = ("keep", "normal", "above", "high")
PRIO_CLASS = {"normal": 0x20, "above": 0x8000, "high": 0x80}  # без realtime (0x100) — навмисно
GPU_VALUE = {"high": "2", "saving": "1"}
POWER_RANK = {"high": 1, "ultimate": 2}
# 7.6: потоки гри — на яких логічних процесорах їй працювати (SetProcessAffinityMask, лише поки працює процес:
# Windows забуває це, щойно гра закриється, тож журнал не потрібен). keep — як вирішить Windows; no_cpu0 — без
# логічного процесора 0 (на ньому більшість переривань і служб); pcores — лише P-ядра гібридного Intel (фон
# лишається E-ядрам); vcache — лише кристал з 3D V-Cache двокристального X3D (7950X3D / 9950X3D)
THREADS = ("keep", "no_cpu0", "pcores", "vcache")
# 7.9: насиченість кольорів NVIDIA на час гри (vibrance.py, сценарій vivid): keep — не змінювати, інакше % як у
# NVIDIA App; після гри повертається та, що була
VIBRANCE = ("keep", "70", "80", "90", "100")
MAX_DELAY = 120  # 7.6: затримка застосування після запуску гри, с (щоб не заважати завантаженню й античиту)
DEFAULT = {"enabled": True, "power": "keep", "gpu": "keep", "prio": "keep", "boost": False, "threads": "keep",
           "delay": 0, "solo": False, "awake": False, "hz": False, "frameless": False,
           "vibrance": "keep"}
# 7.8: сценарії гри (gamescene.py): лише основний екран, не гасити екран, підняти частоту — так / ні
SCENE_KEYS = ("solo", "awake", "hz")
FLAGS = SCENE_KEYS + ("frameless",)  # 7.10: + вікно без рамки (borderless.py) — стежить вікно OptimaX, не сценарії
POWER_ID = F.PROFILE_POWER_ID
GPU_PREFIX = "gprof:gpu:"
CFG_KEY = "game_profiles"
STATE_FILE = "gameprof.json"  # 7.2: стан сесії — у захищеній папці (E.admin_dir), а не в settings.json
RETRY_AFTER = 60  # с: невдалий відкат схеми живлення — повторити не раніше
HIST_KEY = "game_profile_hist"
HIST_KEEP = 20
MAX_KEY = 400
MAX_EXES = 40
MAX_STATE = 64
REAL_N = 3  # 7.3: «що реально дало» — щонайменше стільки ігрових сесій із записом FPS з кожного боку
REAL_MIN = 0.05  # різниця, меншу за 5 %, між різними ігровими сесіями не відрізнити від зміни сцени
REAL_TRIM = 8  # від стількох сесій «дивні» відкидаються з оцінки розкиду
REAL_LOW_K = 1.2  # «гірше» каже і середній FPS, і 1% low: дві перевірки — удвічі більше хибних, тож друга суворіша
REAL_LOW_MAX = 0.5  # 7.9 (аудит): 1% low, що впав удвічі, — провал, хоч би як він сам стрибав між сесіями
PLAY_GAP = 30 * 60  # записи з меншою паузою — одна гра (фоновий запис — раз на 15 хв)


# ───────────────────────── профілі (дані з settings.json) ─────────────────────────
def clean(raw) -> dict:
    """Профіль із settings.json -> лише значення з білих списків (решта — типові)."""
    p = dict(DEFAULT)
    if not isinstance(raw, dict):
        return p
    for k, allowed in (("power", POWER), ("gpu", GPU), ("prio", PRIO), ("threads", THREADS), ("vibrance", VIBRANCE)):
        v = raw.get(k)
        if isinstance(v, str) and v in allowed:
            p[k] = v
    for k in ("enabled", "boost") + FLAGS:
        if isinstance(raw.get(k), bool):
            p[k] = raw[k]
    d = raw.get("delay")
    if isinstance(d, int) and not isinstance(d, bool) and 0 <= d <= MAX_DELAY:
        p["delay"] = d
    return p


def is_set(p: dict) -> bool:
    """Чи змінює профіль хоч щось."""
    return any(p.get(k) != DEFAULT[k] for k in ("power", "gpu", "prio", "boost", "threads", "vibrance") + FLAGS)


# ───────────────────────── потоки гри (7.6) ─────────────────────────
_TOPO: dict = {}


def _topology() -> dict:
    """Маски P-ядер і кристала з V-Cache (hardware.cpu_topology) — один раз за запуск."""
    if "t" not in _TOPO:
        import hardware as H
        if not E.IS_WIN:
            _TOPO["t"] = {"x3d": {"vcache_mask": 0xFFFF}, "gaming": {"p_mask": 0xFFFF}}.get(E.DEMO, {})
        else:
            try:
                _TOPO["t"] = H.cpu_topology()
            except (OSError, ValueError, AttributeError):
                _TOPO["t"] = {}
    return _TOPO["t"]


def _all_mask() -> int:
    if not E.IS_WIN:
        return (1 << 24) - 1
    import hardware as H
    m = 0
    try:
        for _e, cm in H._cores():
            m |= cm
    except (OSError, ValueError, AttributeError):
        return 0
    return m


def affinity_mask(mode: str):
    """Маска логічних процесорів для режиму потоків гри або None (не застосовне на цьому процесорі — не чіпаємо)."""
    if mode not in THREADS or mode == "keep":
        return None
    full = _all_mask()
    if bin(full).count("1") < 4:
        return None  # 2–3 потоки: забрати хоч один — гірше, ніж нічого не робити
    if mode == "no_cpu0":
        return full & ~1
    topo = _topology()
    m = topo.get("p_mask") if mode == "pcores" else topo.get("vcache_mask") if mode == "vcache" else None
    return (m & full) or None if m else None


def available_threads() -> tuple:
    """Режими потоків, що мають сенс на цьому процесорі (для вибору в профілі)."""
    return tuple(m for m in THREADS if m == "keep" or affinity_mask(m))


_DEMO_AFF: dict = {}


def _set_affinity(pid: int, mask: int) -> bool:
    if not E.IS_WIN:
        _DEMO_AFF[pid] = mask
        return True
    import monitor as M
    return M.set_affinity(pid, mask)


def _under(path: str, folder: str) -> bool:
    return path.lower().startswith(folder.lower().rstrip("\\/") + "\\")


def sane_game(g) -> dict:
    """Запис бібліотеки -> перевірена копія або {}. Папка гри — абсолютна, не корінь диска й не Windows; exe — лише
    імена *.exe без шляху (не службові процеси); головний exe — у папці гри."""
    if not isinstance(g, dict):
        return {}
    key, folder, name = g.get("key"), g.get("dir"), g.get("name")
    if not (isinstance(key, str) and 0 < len(key) <= MAX_KEY and isinstance(folder, str) and isinstance(name, str)):
        return {}
    folder = folder.rstrip("\\/")
    parts = [x for x in folder.replace("/", "\\").split("\\") if x]
    if not ntpath.isabs(folder) or len(parts) < 2 or (folder.lower() + "\\").startswith(F.sys_dirs()):
        return {}
    exes = []
    for e in g.get("exes") or []:
        if (isinstance(e, str) and e.lower().endswith(".exe") and ntpath.basename(e) == e and "/" not in e
                and e.lower() not in F.SKIP_EXE and e.lower() not in exes):
            exes.append(e.lower())
    if not exes:
        return {}
    main = g.get("main") if isinstance(g.get("main"), str) else ""
    if main and not (_under(main, folder) and main.lower().endswith(".exe")):
        main = ""
    return dict(key=key, name=name[:120], dir=folder, exes=exes[:MAX_EXES], main=main)


def _library() -> dict:
    import library as LB
    out = {}
    for g in LB.games():
        s = sane_game(g)
        if s:
            out.setdefault(s["key"], s)
    return out


def library_exes() -> set:
    """Імена exe всіх ігор бібліотеки (нижній регістр)."""
    return {e for g in _library().values() for e in g.get("exes") or ()}


def profiles() -> dict:
    raw = F.CFG[CFG_KEY]
    if not isinstance(raw, dict):
        return {}
    return {k: clean(v) for k, v in raw.items() if isinstance(k, str) and 0 < len(k) <= MAX_KEY}


def profile(g: dict) -> dict:
    """Профіль гри (типовий, якщо не задано)."""
    return profiles().get((g or {}).get("key"), dict(DEFAULT))


def has_profile(g: dict) -> bool:
    p = profiles().get((g or {}).get("key"))
    return bool(p and p["enabled"] and is_set(p))


def watched() -> dict:
    """Ігри, за якими стежимо: {key: (гра, профіль)} — увімкнений профіль, що щось змінює, і гра є в бібліотеці."""
    profs = {k: p for k, p in profiles().items() if p["enabled"] and is_set(p)}
    if not profs:
        return {}
    lib = _library()
    return {k: (lib[k], p) for k, p in profs.items() if k in lib}


def _store(key: str, p) -> None:
    raw = F.CFG[CFG_KEY]
    data = {k: v for k, v in raw.items() if isinstance(k, str)} if isinstance(raw, dict) else {}
    if p is None:
        data.pop(key, None)
    else:
        data[key] = clean(p)
    F.CFG[CFG_KEY] = data


# ───────────────────────── відеокарта для exe гри (постійно, через журнал) ─────────────────────────
def gpu_id(path: str) -> str:
    return GPU_PREFIX + path.lower()


def gpu_paths(g: dict) -> list:
    """Повні шляхи exe гри для налаштування «Графіка»: головний exe і exe з бібліотеки, знайдені в папці гри."""
    out = [g["main"]] if g.get("main") else []
    if E.IS_WIN:
        import mining as MG
        if os.path.isdir(g["dir"]):
            for x in MG.scan_exes(g["dir"]):
                p = x.get("path") or ""
                if (ntpath.basename(p).lower() in g["exes"] and _under(p, g["dir"])
                        and p.lower() not in {q.lower() for q in out}):
                    out.append(p)
    return out[:MAX_EXES]


def ours_gpu(g: dict) -> list:
    """Записи журналу профілю для exe цієї гри."""
    pre = gpu_id(g["dir"]) + "\\"
    return [tid for tid in E.JOURNAL.newest_first() if tid.startswith(pre)]


def _gpu_now(path: str):
    cur = E.reg_get(E.DX_PREF, path)
    return E.kv_get(cur[1], "GpuPreference") if cur and isinstance(cur[1], str) else None


def gpu_tweak(g: dict, path: str, mode: str) -> E.Tweak:
    t = E.Tweak(gpu_id(path), "game", [E.KV(E.DX_PREF, path, "GpuPreference", GPU_VALUE[mode])], custom=True)
    t._title = tr("gprof.t_gpu", game=g["name"], exe=ntpath.basename(path), mode=tr(f"gprof.gpu.{mode}"))
    return t


def _sync_gpu(g: dict, p: dict, log) -> dict:
    """Налаштування «Графіка» для exe гри — як у профілі (вимкнений профіль — як до OptimaX)."""
    mode = p["gpu"] if p["enabled"] else "keep"
    want = GPU_VALUE.get(mode)
    paths = gpu_paths(g) if want else []
    keep = set()
    todo, undo, res = [], [], {"ok": 0, "fail": 0}
    for path in paths:
        tid = gpu_id(path)
        if E.JOURNAL.has(tid) and _gpu_now(path) == want:
            keep.add(tid)
            continue
        if E.JOURNAL.has(f"game:{path.lower()}:dgpu"):  # «Мої ігри» вже тримають це значення
            if want == "2":
                log(tr("gprof.gpu_mine", exe=ntpath.basename(path)))
            else:
                log(tr("gprof.gpu_clash", exe=ntpath.basename(path)))
                res["fail"] += 1
            continue
        mined = "gpu:" + path.lower()  # mining.gpu_id
        if E.JOURNAL.has(mined):
            if want == "2":
                log(tr("gprof.gpu_mining", exe=ntpath.basename(path)))
                continue
            undo.append(mined)  # значення переходить під профіль (як у features.set_game_option)
        if E.JOURNAL.has(tid):
            undo.append(tid)
        todo.append(gpu_tweak(g, path, mode))
    undo += [tid for tid in ours_gpu(g) if tid not in keep and tid not in undo]
    if undo:
        r = E.undo_ids(undo, log, by="gameprof")
        res["fail"] += int(r.get("partial") or 0)
        if any(E.JOURNAL.has(tid) for tid in undo):
            log(tr("gprof.gpu_undo_fail"))
            return dict(res, fail=res["fail"] + 1)
    if todo:
        r = E.apply_tweaks(todo, log, header=False, by="gameprof")
        res["ok"] += int(r.get("ok") or 0)
        res["fail"] += int(r.get("fail") or 0) + int(r.get("partial") or 0)
        if r.get("error"):
            res["error"] = r["error"]
        elif r.get("cancelled"):  # 7.9 (аудит): дію зупинили (закриття OptimaX) до зміни — 0 з N не «збережено»
            res["fail"] += max(0, len(todo) - sum(int(r.get(k) or 0) for k in ("ok", "already", "fail", "partial")))
    return res


@E._serial
def save(g: dict, prof, log) -> dict:
    """Зберегти профіль гри й одразу привести налаштування «Графіка» до нього."""
    s = sane_game(g)
    if not s:
        return {"error": "game"}
    p = clean(prof)
    _store(s["key"], p)
    res = _sync_gpu(s, p, log)
    log(tr("gprof.saved", game=s["name"]))
    return res


def igpu_games(hw: dict) -> list:
    """7.7: ноутбук із двома відеокартами — ігри бібліотеки, яким Windows не дає дискретну карту (у «Графіка» не
    «Висока продуктивність»). Такі ігри часто малює вбудована графіка — у рази повільніше. Лише головний exe (без
    сканування папок: перевірка йде у «Перевірці збірки»); профіль, де вибрано «енергозбереження» чи вимкнено,
    — вибір користувача, його не чіпаємо. -> [гра]"""
    import gpuselect as GS
    if not GS.laptop_dgpu(hw):
        return []
    profs = profiles()
    out = []
    for key, g in sorted(_library().items(), key=lambda kv: kv[1]["name"].lower()):
        p = profs.get(key)
        if not g.get("main") or (p and (not p["enabled"] or p["gpu"] == "saving")):
            continue
        if E.IS_WIN and not os.path.isfile(g["main"]):
            continue
        if GS.winpref(g["main"]) != 2:
            out.append(g)
    return out


def fix_igpu_games(hw: dict, log) -> dict:
    """7.7: «Висока продуктивність» для ігор з igpu_games — через профіль гри (журнал, відкат у «Резервних копіях»
    і прибиранням профілю). Решту налаштувань профілю не змінюємо."""
    res = {"ok": 0, "fail": 0}
    for g in igpu_games(hw):
        p = dict(profile(g), gpu="high", enabled=True)
        r = save(g, p, log) or {}
        res["ok"] += int(r.get("ok") or 0)
        res["fail"] += int(r.get("fail") or 0) + (1 if r.get("error") else 0)
    return res


@E._serial
def remove(g: dict, log) -> dict:
    """Прибрати профіль: налаштування «Графіка» — як до OptimaX, гра більше не відстежується."""
    s = sane_game(g)
    if not s:
        return {"error": "game"}
    res = _sync_gpu(s, dict(DEFAULT, enabled=False), log)
    _store(s["key"], None)
    log(tr("gprof.removed", game=s["name"]))
    return res


# ───────────────────────── схема живлення на час гри ─────────────────────────
def _power_fn(target: str):
    def fn(ctx: E.Ctx) -> None:
        log = ctx.log
        lock = E.scheme_locked()
        if lock and not (target == "high" and lock == E.HIGH_PERF):  # 7.9: до створення схеми — нічого не змінюємо
            raise E.SkipTweak(tr("v79.power_gp"))
        old = E.active_scheme()
        if not old:
            log(tr("e.scheme_unread"))
            ctx.fail("powercfg /getactivescheme")
            return
        created = False
        if target == "ultimate" and E.IS_WIN and not E.DRY_RUN:
            new, created = E.ensure_ultimate(log)
            if new == E.HIGH_PERF:
                log(tr("e.plan_fallback"))
        else:
            new = E.HIGH_PERF
        # записи відкату — до зміни; створену схему прибираємо й тоді, коли перемкнутися не вдалося (як f_ultimate)
        if created:
            ctx.undo.append({"t": "cmd", "c": f"powercfg -delete {new}"})
        if new == old:
            log(tr("gprof.power_same"))
            return
        rec = {"t": "cmd", "c": f"powercfg -setactive {old}"}
        ctx.undo.append(rec)
        rc, out = E.run(["powercfg", "-setactive", new], 15, log, stoppable=False)
        if rc != 0 and rc != E.TIMEOUT_RC and E.scheme_locked(out):  # 7.9: політику видно лише з відповіді powercfg
            ctx.undo.discard(rec)
            raise E.SkipTweak(tr("v79.power_gp"))
        if rc != 0:
            log(tr("e.plan_fail", msg=E.first_line(out)))
            ctx.fail("powercfg -setactive")
            if rc != E.TIMEOUT_RC:
                ctx.undo.discard(rec)
            return
        log(tr("gprof.power_on", plan=tr(f"gprof.power.{target}")))
    return fn


def power_tweak(target: str) -> E.Tweak:
    t = E.Tweak(POWER_ID, "game", [E.F(_power_fn(target))], custom=True)
    t._title = tr("gprof.t_power", plan=tr(f"gprof.power.{target}"))
    return t


# ───────────────────────── процеси (окремо — щоб тести могли підмінити) ─────────────────────────
_DEMO_PRIO: dict = {}


def _procs() -> list:
    return E.processes()


def _path(pid: int):
    return E.process_path(pid)


def _get_prio(pid: int) -> int:
    if not E.IS_WIN:
        return _DEMO_PRIO.get(pid, 0x20)
    import monitor as M
    return M._get_priority(pid)


def _set_prio(pid: int, cls: int) -> bool:
    if not E.IS_WIN:
        _DEMO_PRIO[pid] = cls
        return True
    import monitor as M
    return M._set_priority(pid, cls)


def _match(w: dict, procs: list) -> dict:
    """{key: {pid: ім'я}} — процеси з іменами exe ігор (без перевірки шляху)."""
    by_exe: dict = {}
    for key, (g, _p) in w.items():
        for e in g["exes"]:
            by_exe.setdefault(e, []).append(key)
    out: dict = {}
    for pid, name in procs:
        for key in by_exe.get((name or "").lower(), ()):
            out.setdefault(key, {})[pid] = name
    return out


def _verified(g: dict, pid: int) -> bool:
    """Процес справді з папки гри з бібліотеки (на Windows — за повним шляхом exe)."""
    if not E.IS_WIN:
        return True
    p = _path(pid) or ""
    return bool(p) and _under(p, g["dir"]) and not p.lower().startswith(F.sys_dirs())


def _unread(pid: int) -> bool:
    """7.9 (аудит 2): Windows не каже шляху exe (захист античиту) — невідомо, чия це гра."""
    return E.IS_WIN and not _path(pid)


def _booster_plan() -> bool:
    """Режим гри зараз тримає змінену ним схему живлення."""
    st = F.CFG["booster_state"]
    return bool(F.BOOSTER.active and isinstance(st, dict) and isinstance(st.get("plan"), str))


# ───────────────────────── сесії ─────────────────────────
class Manager:
    """Профілі запущених ігор: застосування, повернення, кілька ігор одночасно."""

    def __init__(self):
        self.lock = threading.RLock()
        self.active: dict = {}  # key -> {name, since, main, power, boost, prio: {pid: [ім'я, старий, новий]}}
        self.seen: dict = {}  # key -> pid усіх процесів з іменами exe гри на час останньої синхронізації
        self.power = None  # ціль схеми, яку вже пробували для поточного набору ігор
        self.booster_ours = False
        self.booster_shared = False  # режим увімкнули не ми, а гра з «Бібліотеки» чи знайдена сама
        self.others_hold = lambda: False  # чи тримає режим гри ще хтось (головне вікно)
        self.ready = False  # до відновлення після аварії (recover) нічого не застосовуємо
        self.retry_at = 0.0  # схему живлення повернути не вдалося — коли спробувати знову (0 — не треба)
        self.power_skip = ""  # 7.9: чому «Максимальну продуктивність» профілю пропущено (щоб писати в журнал раз)
        self.power_wait = False  # 7.3: схему профілю відклали, бо її тримав режим гри — застосуємо, коли віддасть
        self.state_error = ""
        self.snap = {}  # key -> since: готовий знімок self.active для інтерфейсу

    # ── для інтерфейсу ──
    # 7.9 (аудит): без замка — sync тримає його, поки міняє схему живлення й служби, а плитки «Бібліотеки» чекали
    # по 50 мс кожна (вікно замерзало на секунди)
    def active_keys(self) -> set:
        return set(self.snap)

    def since(self, key: str) -> int:
        return self.snap.get(key, 0)

    def _publish(self) -> None:
        self.snap = {k: int(a.get("since") or 0) for k, a in self.active.items()}  # заміною цілком

    def holds_booster(self) -> bool:
        return self.booster_ours and F.BOOSTER.active

    def busy(self) -> bool:
        """Є що повертати (закриття OptimaX)."""
        return bool(self.active or self.booster_ours or E.JOURNAL.has(POWER_ID) or GS.SCENE.applied)

    def needs_sync(self, procs=None) -> bool:
        """Дешево, у потоці інтерфейсу: чи запустилася / закрилася гра з профілем або з'явився новий її процес.
        procs — знімок процесів такту (список чи функція, що його дає), щоб не робити ще один."""
        if not self.ready or not self.lock.acquire(blocking=False):
            return False
        try:
            if self.retry_at and time.time() >= self.retry_at:
                return True
            if GS.SCENE.due():  # 7.8: минув запас часу після закриття гри — зняти її сценарії
                return True
            w = watched()
            if not w and not self.active:
                return bool(self.booster_ours or self.power)
            if (self.power_wait and not _booster_plan() or self.active and F.BOOSTER.profile_again) and not F.OWN_PLAN:
                return True
            now = time.time()  # 7.6: настала затримка профілю — застосувати пріоритет і потоки
            if any(due <= now for a in self.active.values() for _n, due in (a.get("pending") or {}).values()):
                return True
            if procs is None:
                procs = _procs
            run = _match(w, procs() if callable(procs) else procs)
            # 7.9 (аудит 2): і коли зникли процеси саме цієї гри, а лишився процес іншої з тим самим exe (hl2.exe)
            if any(k not in run or a.get("pids") and not a["pids"] & set(run[k]) for k, a in self.active.items()):
                return True
            return any(set(pids) - self.seen.get(k, set()) for k, pids in run.items())
        finally:
            self.lock.release()

    # ── синхронізація ──
    @E._serial
    def sync(self, log) -> dict:
        with self.lock:
            res = {"started": [], "ended": [], "ok": 0, "fail": 0}
            if not self.ready:
                return res
            w = watched()
            run = _match(w, _procs())
            self.seen = {k: set(p) for k, p in run.items()}
            live, unread = {}, {}
            for key, pids in run.items():
                g = w[key][0]
                ok = {pid: n for pid, n in pids.items() if _verified(g, pid)}
                known = set(ok) | (self.active.get(key) or {}).get("pids", set())
                if key in self.active and known & set(pids):
                    # 7.9 (аудит 2): античит, що стартував після лаунчера, ховає шлях exe. Поки живий хоч один процес,
                    # про який уже знаємо, такий самий за іменем процес без шляху — та сама гра (раніше профіль знімався
                    # посеред гри). Зникли всі — гру закрито; самі такі процеси не чіпаємо
                    unread[key] = {pid for pid in pids if pid not in ok and _unread(pid)}
                if ok or unread.get(key):
                    live[key] = ok
            for key in [k for k in self.active if k not in live]:
                a = self.active.pop(key)
                self._restore_prio(a, log, res)  # профіль прибрали, а гра ще працює
                self._restore_threads(a, log, res)
                self._hist(key, a)
                res["ended"].append(a["name"])
                log(tr("gprof.log_off", game=a["name"]))
            started, boost_on = [], []
            for key, pids in sorted(live.items()):
                g, p = w[key]
                a = self.active.get(key)
                if a is None:
                    a = self.active[key] = dict(name=g["name"], since=int(time.time()), main=g["main"], prio={},
                                                done=set())
                    started.append(key)
                    res["started"].append(g["name"])
                    log(tr("gprof.log_on", game=g["name"]))
                if "want_prio" in a and a["want_prio"] != p["prio"]:
                    # 7.2.2: пріоритет у профілі змінили під час гри — повертаємо поставлений нами й застосовуємо
                    # новий до всіх процесів гри (раніше новий діяв лише після перезапуску гри)
                    self._restore_prio(a, log, res)
                    a["done"] = set()
                if a.get("threads", p["threads"]) != p["threads"]:
                    # 7.9 (аудит): і потоки — раніше «не змінювати» посеред гри нічого не робило, і гра до перезапуску
                    # лишалася на обмежених ядрах
                    self._restore_threads(a, log, res)
                    a["done"] = set()
                if key not in started and p["boost"] and not a.get("boost"):
                    boost_on.append(key)  # 7.3: режим гри ввімкнули в профілі під час гри — це прохання, а не збіг
                a.update(power=p["power"], boost=p["boost"], want_prio=p["prio"], threads=p["threads"],
                         frameless=p["frameless"])
                self._cautious(g, a, p, log, res)
                new = {pid: n for pid, n in pids.items() if pid not in a["done"]}
                hidden = unread.get(key, set())
                a["done"] = set(pids) | a["done"] & hidden
                a["pids"] = set(pids) | hidden
                # 7.6: затримка після запуску — пріоритет і потоки ставимо, коли гра вже завантажилась
                pend = a.setdefault("pending", {})
                now = time.time()
                for pid, n in new.items():
                    pend[pid] = (n, now + p["delay"])
                due = {pid: n for pid, (n, t) in pend.items() if t <= now and pid in pids}
                for pid in list(pend):
                    if pid in due or pid not in pids:
                        pend.pop(pid)
                self._apply_prio(a, due, log, res)
                self._apply_threads(a, due, log, res)
            self._publish()  # до повільних powercfg і режиму гри: плитки вже знають, чий профіль діє
            self._sync_power(log, res)
            self._sync_booster(log, res, started + boost_on)
            # 7.8: сценарії гри — у тій самій черзі (після застосування профілю; кінець — після старту)
            r = GS.SCENE.sync({k: {s for s in SCENE_KEYS if w[k][1].get(s)} | ({"vivid"} if w[k][1].get("vibrance")
                                                                                not in (None, "keep") else set())
                               for k in live}, log,
                              levels={k: int(w[k][1]["vibrance"]) for k in live
                                      if w[k][1].get("vibrance") not in (None, "keep")})
            res["ok"] += r["ok"]
            res["fail"] += r["fail"]
            self._save_state(log)
            return res

    def frameless_pids(self) -> set:
        """7.10: процеси запущених ігор, чиє вікно має бути без рамки. Суворий античит — не чіпаємо."""
        return {pid for a in list(self.active.values()) if a.get("frameless") and not a.get("ac")
                for pid in a.get("pids") or ()}

    def _cautious(self, g: dict, a: dict, p: dict, log, res: dict) -> None:
        """7.8: суворий античит (anticheat.py) — процес гри не чіпаємо: ні пріоритет, ні потоки. Античит міг
        визначитися вже під час гри (служба запустилася з нею) — тоді поставлений нами пріоритет повертаємо."""
        import anticheat as AC
        ac = AC.cautious(g)
        if ac and not a.get("ac") and (PRIO_CLASS.get(p["prio"]) or p["threads"] != "keep" or a["prio"]):
            log(tr("v78ac.log_skip", game=g["name"], ac=AC.label(ac)))
            self._restore_prio(a, log, res)
            self._restore_threads(a, log, res)
        a["ac"] = ac

    def _apply_prio(self, a: dict, pids: dict, log, res: dict) -> None:
        want = PRIO_CLASS.get(a.get("want_prio"))
        if not want or a.get("ac"):  # 7.8: обережний режим — пріоритет процесу гри не змінюємо
            return
        for pid, name in sorted(pids.items()):
            old = _get_prio(pid)
            if not old:
                log(tr("gprof.prio_fail", exe=name))
                res["fail"] += 1
                continue
            if old == want:
                continue
            if old not in F.PRIORITY_CLASSES:  # realtime чи щось нестандартне — поставили не ми, не чіпаємо
                log(tr("gprof.prio_skip", exe=name))
                continue
            a["prio"][pid] = [name, old, want]
            self._save_state(log)  # запис «що повертати» — до зміни
            if _set_prio(pid, want):
                res["ok"] += 1
                log(tr("gprof.prio_set", exe=name, prio=tr(f"gprof.prio.{a['want_prio']}")))
            else:
                a["prio"].pop(pid, None)
                res["fail"] += 1
                log(tr("gprof.prio_fail", exe=name))

    def _apply_threads(self, a: dict, pids: dict, log, res: dict) -> None:
        """7.6: потоки гри. Після гри повертати нічого: маску процесу Windows забуває разом із процесом."""
        mode = a.get("threads") or "keep"
        if mode == "keep" or not pids or a.get("ac"):  # 7.8: обережний режим — спорідненість не змінюємо
            return
        mask = affinity_mask(mode)
        if not mask:
            if not a.get("threads_na"):
                a["threads_na"] = True
                log(tr("gprof.threads_na", mode=tr(f"gprof.threads.{mode}")))
            return
        import monitor as M
        for pid, name in sorted(pids.items()):
            if _set_affinity(pid, mask):
                a.setdefault("aff", {})[pid] = name
                res["ok"] += 1
                log(tr("gprof.threads_set", exe=name, cpus=M.mask_text(mask)))
            else:  # античит не дає змінювати свій процес — це не помилка OptimaX, кажемо як є
                res["fail"] += 1
                log(tr("gprof.threads_fail", exe=name))

    def _restore_prio(self, a: dict, log, res: dict) -> None:
        if not a.get("prio"):
            return
        alive = {pid: (n or "").lower() for pid, n in _procs()}
        for pid, (name, old, new) in list(a["prio"].items()):
            if alive.get(pid) == name.lower() and _get_prio(pid) == new:
                if _set_prio(pid, old):
                    log(tr("gprof.prio_back", exe=name))
                else:
                    res["fail"] += 1
                    log(tr("gprof.prio_fail", exe=name))
        a["prio"] = {}

    def _restore_threads(self, a: dict, log, res: dict) -> None:
        """7.9 (аудит): профіль змінили, прибрали чи OptimaX закривають, а гра ще працює — їй знову всі процесори."""
        aff, full = a.pop("aff", None), _all_mask()
        if not aff or not full:
            return
        import monitor as M
        alive = {pid: (n or "").lower() for pid, n in _procs()}
        for pid, name in aff.items():
            if alive.get(pid) != name.lower():
                continue
            if _set_affinity(pid, full):
                log(tr("gprof.threads_set", exe=name, cpus=M.mask_text(full)))
            else:
                res["fail"] += 1
                log(tr("gprof.threads_fail", exe=name))

    def _undo_power(self, log, res: dict) -> bool:
        if not E.JOURNAL.has(POWER_ID):
            return True
        E.undo_ids([POWER_ID], log, by="gameprof")
        if E.JOURNAL.has(POWER_ID):  # лишилося в журналі — повторимо пізніше (чи OptimaX-Rescue.cmd)
            res["fail"] += 1
            log(tr("gprof.power_undo_fail"))
            return False
        return True

    def _sync_power(self, log, res: dict) -> None:
        if F.eco_active():  # 7.6: увімкнено «Еко» — схему тримає воно (ecomode.enable уже повернуло схему профілю)
            self.power, self.power_wait = None, False
            return
        asked = {a.get("power") for a in self.active.values() if a.get("power") in POWER_RANK}
        # 7.9: Ryzen чи батарея — «Максимальної продуктивності» не вмикаємо й на прохання профілю, як і режим гри;
        # вибір у профілі лишається (на зарядці він знову діє)
        why = F.boost_power_skip() if "ultimate" in asked else ""
        if why:
            asked.discard("ultimate")
            if why != self.power_skip:
                log(tr(f"v79.power_skip_{why}"))
        self.power_skip = why
        want = max(asked, key=POWER_RANK.get, default=None)
        if want is None:
            if self.power is not None or self.retry_at:
                self._retry(self._undo_power(log, res))
            self.power, self.power_wait, F.BOOSTER.profile_again = None, False, False
            return
        if F.OWN_PLAN:
            return
        # 7.9 (аудит): схему віддали на час ваших змін живлення (release_plan) — тепер беремо знову
        again, F.BOOSTER.profile_again = F.BOOSTER.profile_again, False
        if want == self.power and not again and not (self.power_wait and not _booster_plan()):
            self.retry_at = 0.0
            return  # уже пробували (вдалося, не вдалося чи схему повернули вручну) — не повторюємо
        # інша ціль: спершу повертаємо початкову схему, потім нову. 7.2: не вдалося — self.power лишається старим,
        # тож наступна синхронізація (needs_sync через RETRY_AFTER) спробує ще раз
        if not self._retry(self._undo_power(log, res)):
            return
        self.power, self.power_wait = want, False
        # 7.9 (аудит): перевірка й зміна — під замком режиму гри. Автоматичний режим гри й профіль стартують в одному
        # такті: режим гри вмикав свою схему між перевіркою і читанням «початкової», профіль запам'ятовував її як вашу —
        # і після гри лишалася «Максимальна продуктивність»
        with F._BOOST_LOCK:
            if _booster_plan():
                # схему вже змінив режим гри — він її й поверне. 7.3: а коли вимкнеться (вручну чи з профілю) під час
                # гри — застосуємо схему профілю (раніше вона так і не вмикалася до перезапуску гри)
                self.power_wait = True
                log(tr("gprof.power_booster"))
                return
            r = E.apply_tweaks([power_tweak(want)], log, header=False, by="gameprof")
        res["ok"] += int(r.get("ok") or 0)
        res["fail"] += int(r.get("fail") or 0) + int(r.get("partial") or 0)

    def _retry(self, ok: bool) -> bool:
        self.retry_at = 0.0 if ok else time.time() + RETRY_AFTER
        return ok

    def _sync_booster(self, log, res: dict, started: list) -> None:
        want = any(a.get("boost") for a in self.active.values())
        if want and not F.BOOSTER.active:
            first = next((k for k in started if self.active[k].get("boost")), None)
            if first is None:  # режим гри вимкнули вручну під час гри — не вмикаємо знову
                return
            skip = ["prio"] if any(PRIO_CLASS.get(a.get("want_prio")) for a in self.active.values()) else []
            if E.JOURNAL.has(POWER_ID):
                skip.append("power")
            F.BOOSTER.start(log, game=self.active[first]["main"] or None, skip=tuple(skip), auto=True)
            self.booster_ours, self.booster_shared = F.BOOSTER.active, False
        elif want and not self.booster_ours and (F.CFG["booster_state"] or {}).get("auto") is True:
            # 7.9 (аудит): режим уже ввімкнувся сам для іншої гри — тепер він тримається і заради цієї
            self.booster_ours = self.booster_shared = True
        elif not want and self.booster_ours:
            if F.BOOSTER.active and not (self.booster_shared and self.others_hold()):
                res["fail"] += int((F.BOOSTER.stop(log) or {}).get("partial") or 0)
            self.booster_ours = False

    # ── закриття OptimaX і відновлення після аварії ──
    @E.shutdown_cleanup
    @E._serial
    def stop_all(self, log) -> dict:
        """OptimaX закривається: усе, що змінили профілі, — як до гри. 7.2: shutdown_cleanup — закриття програми
        (E.stop_all) уже скасувало всі дії, а цей відкат має виконатися."""
        with self.lock:
            res = {"ok": 0, "fail": 0, "ended": []}
            for key, a in list(self.active.items()):
                self._restore_prio(a, log, res)
                self._restore_threads(a, log, res)
                self._hist(key, a)
                res["ended"].append(a["name"])
            self.active.clear()
            self._publish()
            self.seen = {}
            self.power, self.power_wait = None, False
            self.retry_at = 0.0
            self._undo_power(log, res)  # не вдалося — запис лишається в журналі: наступний запуск (recover) чи Rescue
            if self.booster_ours and F.BOOSTER.active:
                F.BOOSTER.stop(log)
            self.booster_ours = False
            r = GS.SCENE.stop_all(log)  # 7.8: екрани, частота, «не гасити екран»
            res["fail"] += r["fail"]
            self._save_state(log)
            return res

    @E._serial
    def recover(self, log) -> dict:
        """Запуск OptimaX після аварії посеред гри: повернути схему живлення (журнал) і пріоритети (лише перевірені
        записи: процес той самий і досі має пріоритет, який поставив профіль)."""
        with self.lock:
            res = {"ok": 0, "fail": 0, "did": False}
            try:
                if GS.needs_recovery():  # 7.8: екрани й частота, змінені сценаріями гри
                    r = GS.SCENE.recover(log)
                    res["did"] = res["did"] or r["did"]
                    res["fail"] += r["fail"]
                if E.JOURNAL.has(POWER_ID):
                    res["did"] = True
                    self._undo_power(log, res)
                st = load_state()
                items = st.get("prio") if isinstance(st, dict) else None
                if isinstance(items, list) and items:
                    games = [g for g, _p in watched().values()]
                    alive = {pid: (n or "").lower() for pid, n in _procs()}
                    for it in items[:MAX_STATE]:
                        if not (isinstance(it, list) and len(it) == 4):
                            continue
                        pid, name, old, new = it
                        # 7.2: лише те, що профіль міг поставити сам (above / high, не normal), процесу з папки гри,
                        # який досі має саме цей пріоритет
                        if not (isinstance(pid, int) and not isinstance(pid, bool) and isinstance(name, str)
                                and old in F.PRIORITY_CLASSES and new in (PRIO_CLASS["above"], PRIO_CLASS["high"])
                                and old != new and alive.get(pid) == name.lower()):
                            continue
                        g = next((g for g in games if name.lower() in g["exes"] and _verified(g, pid)), None)
                        if g and _get_prio(pid) == new:
                            res["did"] = True
                            if _set_prio(pid, old):
                                log(tr("gprof.prio_back", exe=name))
                            else:
                                res["fail"] += 1
                if st is not None:
                    self._write_state(None, log)
            finally:
                self.ready = True
            return res

    # ── стан на диску ──
    def _save_state(self, log=None) -> None:
        prio = [[pid, n, old, new] for a in self.active.values() for pid, (n, old, new) in a["prio"].items()]
        state = None
        if self.active or self.booster_ours:
            state = {"ts": int(time.time()), "games": sorted(self.active), "prio": prio[:MAX_STATE],
                     "booster": self.booster_ours}
        self._write_state(state, log)

    def _write_state(self, state, log=None) -> None:
        if state is not None and load_state() == state:
            return
        err = write_state(state)
        if err and err != self.state_error and log:
            log(tr("gprof.state_fail", err=err))
        self.state_error = err

    def _hist(self, key: str, a: dict) -> None:
        data = hist_all()
        rows = data.get(key, [])
        rows.append([int(a.get("since") or 0), int(time.time())])
        data[key] = rows[-HIST_KEEP:]
        F.CFG[HIST_KEY] = data


def state_path() -> str:
    return os.path.join(E.admin_dir("state"), STATE_FILE)


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def write_state(state) -> str:
    """-> "" або текст помилки запису (стан без запису — після аварії пріоритет повернеться із закриттям гри)."""
    try:
        path = state_path()
        if state is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            E._write_atomic(path, state, durable=True)
        return ""
    except OSError as e:
        return f"{type(e).__name__}: {e}"


def needs_recovery() -> bool:
    st = load_state()
    return E.JOURNAL.has(POWER_ID) or bool(isinstance(st, dict) and st.get("prio")) or GS.needs_recovery()


MANAGER = Manager()


# ───────────────────────── історія FPS гри ─────────────────────────
def hist_all() -> dict:
    """Сесії ігор з активним профілем: {key: [[початок, кінець], …]} (лише цілі числа)."""
    raw = F.CFG[HIST_KEY]
    out = {}
    if isinstance(raw, dict):
        for k, rows in raw.items():
            if isinstance(k, str) and isinstance(rows, list):
                ok = [[int(r[0]), int(r[1])] for r in rows[-HIST_KEEP:] if isinstance(r, list) and len(r) == 2
                      and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in r)]
                if ok:
                    out[k] = ok
    return out


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _shared(s: dict) -> set:
    """7.9 (аудит 2): exe цієї гри, які має й гра з іншої папки (hl2.exe — Half-Life 2 і Garry's Mod)."""
    mine = set(s["exes"])
    return {e for k, o in _library().items() if k != s["key"] and o["dir"].lower() != s.get("dir", "").lower()
            for e in o["exes"] if e in mine}


def game_key(exe: str) -> str:
    """7.9 (аудит 2): ключ гри бібліотеки, чий процес exe зараз працює, — для запису FPS (row["key"]). "" — невідомо:
    шлях не читається, не наша папка або працюють дві такі гри."""
    exe = str(exe or "").lower()
    games = [g for g in _library().values() if exe in g["exes"]]
    if len(games) < 2:
        return games[0]["key"] if games else ""
    pids = [pid for pid, n in _procs() if (n or "").lower() == exe]
    keys = {g["key"] for g in games for pid in pids if E.IS_WIN and _verified(g, pid)}
    return keys.pop() if len(keys) == 1 else ""


def fps_info(g: dict) -> dict:
    """Заміри FPS цієї гри — лише справжні: тест «до/після» (fpstest, розділ «Діагностика») і фонові записи
    бібліотеки, позначені «з профілем», якщо запис зроблено, поки профіль був активний."""
    import fpstest as FT
    s = sane_game(g)
    if not s:
        return {}
    best, best_ts = None, -1
    shared = _shared(s)
    for path, t in (F.CFG["fps_tests"] or {}).items():
        if not (isinstance(path, str) and isinstance(t, dict)) or ntpath.basename(path).lower() not in s["exes"]:
            continue
        if ntpath.basename(path).lower() in shared and not _under(path, s["dir"]):
            continue  # тест зроблено в іншій грі з таким самим exe
        ts = max((_num((t.get(k) or {}).get("ts")) or 0) if isinstance(t.get(k), dict) else 0
                 for k in ("before", "after"))
        if ts > best_ts:
            best, best_ts = (path, t), ts
    out = {"path": "", "before": {}, "after": {}, "cmp": {}, "rows": []}
    if best:
        path, t = best
        b = FT.as_summary(t.get("before")) if isinstance(t.get("before"), dict) else {}
        a = FT.as_summary(t.get("after")) if isinstance(t.get("after"), dict) else {}
        b = b if _num(b.get("avg")) else {}
        a = a if _num(a.get("avg")) else {}
        out.update(path=path, before=b, after=a)
        if b and a:
            try:
                out["cmp"] = FT.compare_runs(b, a)
            except (TypeError, ValueError, KeyError):
                out["cmp"] = {}
    out["rows"] = _bg_rows(s)[-6:]
    out["real"] = real_effect(g, s)
    return out


def fps_rows(g: dict) -> tuple:
    """7.9: записи FPS для графіка «Бібліотеки»: лише того виду, що й останній, — з генерацією кадрів або без неї (FPS
    на екрані з нею й без неї не порівнюють). -> (записи від старого до нового, скільки записів іншого виду)"""
    rows = _bg_rows(sane_game(g) or {"key": "", "exes": g.get("exes") or []})
    same = [r for r in rows if r["fg"] == rows[-1]["fg"]]
    return same, len(rows) - len(same)


def _bg_rows(s: dict) -> list:
    """Фонові записи FPS бібліотеки (звичайна гра, не тест) з позначкою «з профілем»."""
    import library as LB
    spans = hist_all().get(s["key"], [])
    since = MANAGER.since(s["key"])
    if since:
        spans = spans + [[since, int(time.time())]]
    rows = []
    # 7.9 (аудит 2): історія лежить за іменем exe. Якщо таке ім'я має ще одна гра — беремо лише записи з ключем цієї
    # (row["key"], game_key); чиї старі записи без ключа, не дізнатися, і «ефект профілю» виходив із FPS іншої гри
    shared = _shared(s)
    own = [e for e in s["exes"] if e not in shared]
    hist = LB.fps_history(own) if own else []
    if shared:
        hist = sorted(hist + [r for r in LB.fps_history(sorted(shared)) if r.get("key") == s["key"]],
                      key=lambda r: _num(r.get("ts")) or 0)
    for r in hist:
        avg, ts = _num(r.get("avg")), _num(r.get("ts"))
        if not avg or avg <= 0 or not ts:
            continue
        prof = r.get("prof")
        if not isinstance(prof, bool):  # записи, зроблені ще без позначки, — за інтервалами профілю
            prof = any(a <= ts <= b for a, b in spans)
        rows.append(dict(ts=int(ts), avg=avg, low1=_num(r.get("low1")), prof=prof,
                         fg=r.get("fg") is True))
    return rows


def _median(xs: list) -> float:
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def _sd(xs: list) -> float:
    """Розкид сесій: стандартне відхилення. Із REAL_TRIM+ сесій — без явно дивних (далі 4 робастних сигм від медіани):
    медіані вони не шкодять, а розкид роздули б. За меншої кількості «дивну» від звичайної не відрізнити."""
    if len(xs) >= REAL_TRIM:
        m = _median(xs)
        lim = 4 * 1.4826 * _median([abs(x - m) for x in xs])
        xs = [x for x in xs if abs(x - m) <= lim] if lim else xs
    mean = sum(xs) / len(xs)
    return math.sqrt(sum((x - mean) ** 2 for x in xs) / max(1, len(xs) - 1))


def _margin(on: list, off: list) -> float:
    """7.9 (аудит 2): похибка різниці медіан (95 %) у частках «без профілю», як у тесті FPS (fpstest.margin). Раніше
    порогом було подвоєне медіанне відхилення: з трьох сесій воно часто майже нульове, і профіль, що нічого не міняє,
    у кожному четвертому випадку виходив «кращим» чи «гіршим». Ступені свободи — за Велчем: сесій і розкид з двох
    боків різні, і багато рівних сесій з одного боку не роблять точнішими три нерівні з іншого."""
    from abtest import MEDIAN_EFF, t95
    sa, sb = _sd(on), _sd(off)
    # де сесій менше, їхній розкид міг вийти малим випадково — беремо не менший, ніж у тієї ж гри з іншого боку
    few_a, few_b = len(on) < len(off) and sa < sb, len(off) < len(on) and sb < sa
    a, b = (sb if few_a else sa) ** 2 / len(on), (sa if few_b else sb) ** 2 / len(off)
    if few_a or few_b or not a + b:
        df = len(on) + len(off) - 2
    else:
        df = (a + b) ** 2 / (a * a / (len(on) - 1) + b * b / (len(off) - 1))
    return max(REAL_MIN, t95(df) * math.sqrt(MEDIAN_EFF * (a + b)) / _median(off))


def _plays(rows: list, exes) -> list:
    """7.9 (аудит): записи -> по одному на гру (медіани): три заміри одного вечора — та сама карта й сервер, а не три
    ігрові сесії. Одна гра — пауза до PLAY_GAP або та сама сесія бібліотеки (частину записів посеред неї відкинуто)."""
    import library as LB
    spans = LB._union((x["start"], x.get("end") or x.get("last") or x["start"])
                      for x in LB.sessions() if x["exe"] in exes)
    groups = []
    for r in rows:
        last = groups[-1][-1]["ts"] if groups else None
        if last is not None and (r["ts"] - last <= PLAY_GAP or any(a <= last and r["ts"] <= b + 60 for a, b in spans)):
            groups[-1].append(r)
        else:
            groups.append([r])
    out = []
    for x in groups:
        low = [r["low1"] for r in x if r["low1"]]
        out.append(dict(avg=_median([r["avg"] for r in x]), low1=_median(low) if low else None))
    return out


def real_effect(g: dict, s: dict = None) -> dict:
    """7.3: «що реально дало» — FPS у звичайних ігрових сесіях із профілем проти сесій без нього (фонові записи
    бібліотеки). Сцени й карти в сесіях різні, тож це не лабораторний тест: різниця вважається ефектом, лише якщо
    вона більша за похибку, яку дає розкид самих сесій (_margin, не менша за REAL_MIN). Мало записів з якогось
    боку — {} (нічого не кажемо)."""
    s = s or sane_game(g)
    if not s:
        return {}
    rows = _bg_rows(s)
    if len({r["fg"] for r in rows}) > 1:
        # 7.8: частину сесій зіграно з генерацією кадрів — FPS на екрані з нею й без неї не порівнюють; лишаємо ті,
        # що як остання сесія (записи до 7.8 — без генерації)
        rows = [r for r in rows if r["fg"] == rows[-1]["fg"]]
    on = _plays([r for r in rows if r["prof"]], s["exes"])
    off = _plays([r for r in rows if not r["prof"]], s["exes"])
    if len(on) < REAL_N or len(off) < REAL_N:
        return {}
    res = dict(n_on=len(on), n_off=len(off), avg_on=_median([r["avg"] for r in on]),
               avg_off=_median([r["avg"] for r in off]))
    lo_on = [r["low1"] for r in on if r["low1"]]
    lo_off = [r["low1"] for r in off if r["low1"]]
    if len(lo_on) >= REAL_N and len(lo_off) >= REAL_N:
        res.update(low_on=_median(lo_on), low_off=_median(lo_off))
    noise = _margin([r["avg"] for r in on], [r["avg"] for r in off])
    d = (res["avg_on"] - res["avg_off"]) / res["avg_off"]
    res.update(d_avg=round(d * 100, 1), noise=round(noise * 100, 1),
               verdict="same" if abs(d) <= noise else "better" if d > 0 else "worse")
    if "low_on" in res and res["low_off"]:
        d = (res["low_on"] - res["low_off"]) / res["low_off"]
        # 7.9 (аудит): середній FPS зріс, а 1% low провалився (гра смикається) — це не «краще». Похибка 1% low — у
        # частках базового значення, як і сама зміна: відносно вже проваленого вона завжди «більша» за будь-яке падіння
        ns = min(REAL_LOW_MAX, REAL_LOW_K * _margin(lo_on, lo_off))
        res.update(d_low=round(d * 100, 1), noise_low=round(ns * 100, 1))
        if d < 0 and -d >= ns:
            res.update(verdict="worse", low_drop=True)
    return res


def real_all() -> list:
    """«Що реально дало» по всіх іграх бібліотеки з профілем: [(гра, результат)], лише ті, де даних досить.
    7.9 (аудит): без тих, де 1% low провалився, а середній FPS — ні: картка результату показує лише середній."""
    out = []
    for g, _p in watched().values():
        r = real_effect(g)
        if r and not (r.get("low_drop") and r["d_avg"] > -(r.get("noise") or 0)):
            out.append((g, r))
    return out


def summary(p: dict) -> str:
    """«Ultimate · GPU: висока продуктивність · пріоритет: високий · режим гри»."""
    if not is_set(p):
        return tr("gprof.none")
    parts = []
    if p["power"] != "keep":
        parts.append(tr(f"gprof.power.{p['power']}"))
    if p["gpu"] != "keep":
        parts.append(tr("gprof.sum_gpu", v=tr(f"gprof.gpu.{p['gpu']}")))
    if p["prio"] != "keep":
        parts.append(tr("gprof.sum_prio", v=tr(f"gprof.prio.{p['prio']}")))
    if p.get("threads", "keep") != "keep":
        parts.append(tr("gprof.sum_threads", v=tr(f"gprof.threads.{p['threads']}")))
    if p["boost"]:
        parts.append(tr("gprof.sum_boost"))
    for k in FLAGS:  # 7.8
        if p.get(k):
            parts.append(tr(f"v78g.sum_{k}"))
    if p.get("vibrance", "keep") != "keep":  # 7.9
        parts.append(tr("v79.sum_vivid", pct=p["vibrance"]))
    if p.get("delay"):
        parts.append(tr("gprof.sum_delay", s=p["delay"]))
    text = " · ".join(parts)
    return text if p["enabled"] else tr("gprof.sum_off", v=text)
