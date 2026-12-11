"""
OptimaX 7.6 — «Що обмежує FPS»: під час гри міряє завантаження відеокарти й найзавантаженішого ядра процесора і
каже, що впирається: відеокарта, процесор (один-два ігрові потоки) чи обмеження кадрів (V-Sync, ліміт FPS у грі,
частота монітора). Лише читання: нічого не змінює.

Чому найзавантаженіше ядро, а не загальне завантаження: гра впирається в головний потік. На 14 потоках
i5-14600K загальне завантаження може бути 25 %, а ігрове ядро — 100 %; загальне завантаження цього не покаже.

Плюс розклад ядер: скільки P- і E-ядер, чи є двокристальний X3D — щоб було видно, куди Windows ставить гру.

Завантаження ядер — NtQuerySystemInformation(SystemProcessorPerformanceInformation): час простою, ядра й
користувача кожного логічного процесора; відеокарта — ті самі джерела, що й у «Датчиках» (sensors.Hub).
"""
from __future__ import annotations

import ctypes
import math
import time

import engine as E

VERDICTS = ("gpu", "cpu", "cap", "mixed", "idle")
GPU_BOUND = 92  # % — відеокарта зайнята повністю
GPU_FREE = 85  # % — у відеокарти є запас
CORE_BOUND = 88  # % — найзавантаженіше ядро впирається
LOW = 70  # % — і відеокарта, і ядра відпочивають: FPS тримає ліміт
IDLE = 20  # % — гри, схоже, немає
SAMPLE_S = 1.0
DEFAULT_S = 20
WAIT_S = 10  # секунд, щоб перейти в гру після натискання


class _PERF(ctypes.Structure):
    _fields_ = [("IdleTime", ctypes.c_longlong), ("KernelTime", ctypes.c_longlong), ("UserTime", ctypes.c_longlong),
                ("DpcTime", ctypes.c_longlong), ("InterruptTime", ctypes.c_longlong),
                ("InterruptCount", ctypes.c_ulong)]


def core_times():
    """-> [(простій, усього)] на кожен логічний процесор (у 100-нс одиницях) або None."""
    if not E.IS_WIN:
        return None
    try:
        n = 256
        buf = (_PERF * n)()
        ret = ctypes.c_ulong(0)
        st = ctypes.windll.ntdll.NtQuerySystemInformation(8, ctypes.byref(buf), ctypes.sizeof(buf), ctypes.byref(ret))
        if st != 0:
            return None
        cnt = ret.value // ctypes.sizeof(_PERF)
        # KernelTime включає IdleTime
        return [(buf[i].IdleTime, buf[i].KernelTime + buf[i].UserTime) for i in range(cnt)]
    except (AttributeError, OSError, ValueError):
        return None


def core_busy(prev, cur) -> list:
    """Завантаження кожного логічного процесора між двома знімками core_times, %."""
    out = []
    for (i0, t0), (i1, t1) in zip(prev or [], cur or []):
        dt = t1 - t0
        out.append(max(0.0, min(100.0, 100.0 * (1 - (i1 - i0) / dt))) if dt > 0 else 0.0)
    return out


def verdict(gpu: float, core: float, cpu: float) -> str:
    """gpu — середнє завантаження відеокарти; core — середнє найзавантаженішого ядра; cpu — загальне, %."""
    if gpu < IDLE and cpu < IDLE:
        return "idle"
    if gpu >= GPU_BOUND:
        return "gpu"
    if core >= CORE_BOUND and gpu < GPU_FREE:
        return "cpu"
    if gpu < LOW and core < LOW:
        return "cap"
    return "mixed"


def _mean(xs) -> float:
    xs = [x for x in xs if x is not None and not math.isnan(x)]
    return sum(xs) / len(xs) if xs else 0.0


def _p90(xs) -> float:
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(len(xs) * 0.9))] if xs else 0.0


def summarize(samples: list) -> dict:
    """samples — [{gpu, cores: [...]}] -> {verdict, gpu, core, cpu, n}."""
    gpu = _mean([s.get("gpu") for s in samples])
    core = _mean([max(s["cores"]) for s in samples if s.get("cores")])
    cpu = _mean([sum(s["cores"]) / len(s["cores"]) for s in samples if s.get("cores")])
    return dict(verdict=verdict(gpu, core, cpu), gpu=round(gpu), core=round(core), core_p90=round(_p90(
        [max(s["cores"]) for s in samples if s.get("cores")])), cpu=round(cpu), n=len(samples))


def _gpu_load(rows: list):
    """Найбільше завантаження серед відеокарт (грає та, що найзайнятіша)."""
    vals = [r["value"] for r in rows if str(r.get("id", "")).endswith(".load") and r.get("gkind") == "gpu"
            and isinstance(r.get("value"), (int, float))]
    return max(vals) if vals else None


def _demo_samples(n: int) -> list:
    import random
    rnd = random.Random(7)
    kind = {"old": "cpu", "laptop": "cap"}.get(E.DEMO, "gpu")
    out = []
    for _ in range(n):
        if kind == "cpu":
            cores = [rnd.uniform(88, 100), rnd.uniform(60, 80), rnd.uniform(50, 70), rnd.uniform(40, 60)]
            g = rnd.uniform(55, 75)
        elif kind == "cap":
            cores = [rnd.uniform(30, 50) for _ in range(8)]
            g = rnd.uniform(40, 60)
        else:
            cores = [rnd.uniform(55, 75)] + [rnd.uniform(20, 45) for _ in range(13)]
            g = rnd.uniform(96, 99)
        out.append({"gpu": g, "cores": cores})
    return out


def measure(hw: dict, log, progress=None, seconds: int = DEFAULT_S, wait: int = WAIT_S, cancel=None) -> dict:
    """Чекає wait секунд (перейти в гру), потім seconds секунд міряє. -> summarize(...) + ts, або {error}."""
    from i18n import tr
    cancel = cancel or E.CANCEL
    total = wait + seconds
    for i in range(wait):
        if cancel.is_set():
            return {"error": "stopped"}
        if progress:
            progress(i, total, tr("bn.wait", s=wait - i))
        time.sleep(0 if not E.IS_WIN else 1)
    if not E.IS_WIN:
        res = summarize(_demo_samples(seconds))
        res["ts"] = int(time.time())
        return res
    import sensors as SN
    hub = SN.Hub(hw)
    samples = []
    try:
        prev = core_times()
        hub.read()  # перший знімок лічильників PDH — точка відліку
        for i in range(seconds):
            if cancel.is_set():
                break
            time.sleep(SAMPLE_S)
            cur = core_times()
            rows = hub.read()
            samples.append({"gpu": _gpu_load(rows), "cores": core_busy(prev, cur)})
            prev = cur
            if progress:
                progress(wait + i + 1, total, tr("bn.measuring", s=seconds - i - 1))
    finally:
        hub.close()
    if not samples:
        return {"error": "stopped"}
    if all(s.get("gpu") is None for s in samples):
        # 7.6 (аудит): без завантаження відеокарти висновок «процесор» чи «ліміт кадрів» був би вигаданим
        log(tr("bn.no_gpu"))
        return {"error": "no_gpu"}
    res = summarize(samples)
    res["ts"] = int(time.time())
    log(f"[bottleneck] {res}")
    return res


# ───────────────────────── розклад ядер ─────────────────────────
def topology(hw: dict) -> dict:
    """-> {threads, p, e, smt, x3d_dual, hybrid} для показу «куди Windows ставить гру»."""
    import hardware as H
    cpus = H.irq_cpus()
    p = sum(1 for c in cpus if c.get("kind") in ("P", ""))
    e = sum(1 for c in cpus if c.get("kind") == "E")
    threads = int(hw.get("threads") or 0) or len(cpus)
    return dict(threads=threads, p=p or int(hw.get("p_cores") or hw.get("cores") or 0),
                e=e or int(hw.get("e_cores") or 0), hybrid=bool(e or hw.get("hybrid")),
                x3d_dual=bool(hw.get("x3d_dual")), x3d=bool(hw.get("x3d")), smt=threads > (p + e) if (p + e) else False)


def from_cache(raw):
    if not isinstance(raw, dict) or raw.get("verdict") not in VERDICTS:
        return None
    out = {"verdict": raw["verdict"]}
    for k in ("gpu", "core", "core_p90", "cpu", "n", "ts"):
        v = raw.get(k)
        out[k] = int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 10**10 else 0
    return out


def cached_verdict():
    import features as F
    c = from_cache(F.CFG["bottleneck_last"])
    return c["verdict"] if c and c["verdict"] != "idle" else None
