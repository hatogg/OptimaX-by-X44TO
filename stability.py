"""
OptimaX 7.5 — профілі стабільності: готові набори вже наявних тестів Hardware Center одним запуском.

• «Швидкий» (15 хв), «Стандарт» (1 год), «Нічний» (8 год). Фази по черзі: процесор + оперативна пам'ять разом (так
  навантажується й контролер пам'яті), потім відеокарта (стрес-тест OptimaX із перевіркою кадрів), потім відеопам'ять.
• Кожна фаза — ті самі процеси тестів (hwtests, gpubench, vramtest) з їхніми перевірками; датчики й аварійна зупинка
  на 95 °C процесора / 92 °C відеокарти — як у звичайному стрес-тесті (pages_hwcenter.TestBox).
• Перша ж помилка (неправильний результат, падіння процесу тесту) зупиняє профіль: «Помилка на N-й хвилині».
  Після останньої фази — нові події WHEA-Logger у журналі Windows за час профілю (апаратні помилки, зокрема виправлені).
• Карта для GPU-фаз — та сама, що вибрана для GPU-тесту (gpuselect), щоб тест не пішов на вбудовану графіку.

Чесні межі: це не заміна Prime95 / y-cruncher / TestMem5 — тест процесора без AVX-навантаження, пам'ять перевіряється
лише та, що виділена процесу. Так і пишемо в підсумку.
"""
from __future__ import annotations

import os
import threading
import time

import engine as E
from i18n import tr

PROFILES = {
    # профіль -> [(фаза, хвилин)]; сума = заявлена тривалість
    "quick": (("cpu_ram", 6), ("gpu", 6), ("vram", 3)),
    "standard": (("cpu_ram", 25), ("gpu", 25), ("vram", 10)),
    "night": (("cpu_ram", 200), ("gpu", 200), ("vram", 80)),
}
ORDER = ("quick", "standard", "night")
RAM_PCT = 25  # частка доступної пам'яті для RAM-фази: процесорові й Windows теж треба
RUNNING = ("starting", "allocating", "running", "warmup")
STOP_WAIT = 30.0  # с: стільки чекаємо, поки зупинені процеси фази закриються, далі — наступна фаза все одно


def minutes(profile: str) -> int:
    return sum(m for _p, m in PROFILES[profile])


def _failure_of(part: str, st: dict) -> str:
    """Стан процесу тесту -> вид збою: crash | errors | error | "" (усе гаразд)."""
    s = st.get("state")
    res = st.get("result") or {}
    if s == "crash" or (part == "gpu" and res.get("verdict") == "crash"):
        return "crash"
    if st.get("errors") or (part == "gpu" and (res.get("errors") or res.get("verdict") == "errors")):
        return "errors"
    if s == "error":
        return "error"
    return ""


class Run:
    """Профіль стабільності як один «процес тесту» для TestBox: poll() / stop() / cleanup().

    starter(part, seconds) -> запущений тест (hwtests.start / gpubench.start / vramtest.start); підмінюється в тестах.
    whea_reader(since_ts) -> {n, fatal} — нові апаратні помилки за час профілю."""

    def __init__(self, profile: str, starter, whea_reader=None, clock=time.time):
        self.profile = profile if profile in PROFILES else "quick"
        self.phases = list(PROFILES[self.profile])
        self.starter = starter
        self.whea_reader = whea_reader
        self.clock = clock
        self.t0 = clock()
        self.ts = int(time.time())
        self.i = -1
        self.children = {}
        self.phase_t0 = 0.0
        self.stopping_at = 0.0  # фаза вичерпала час — чекаємо, поки її процеси закриються
        self.failures = []  # [{part, kind, minute}]
        self.errors_soft = []  # [{part, error}] — частина не змогла запуститися (не апаратний збій)
        self.parts = {}  # part -> останній стан (для підсумку)
        self.user_stop = False
        self.ran = set()  # частини, що справді йшли (стан running) — без жодної «стабільно» не буває
        self.state = "running"
        self.whea = None
        self._whea_thread = None
        self.phase_s = 0
        self._next_phase()

    # ── фази ──
    def _next_phase(self) -> None:
        self.i += 1
        self.children = {}
        self.stopping_at = 0.0
        if self.i >= len(self.phases):
            self._finish()
            return
        name, mins = self.phases[self.i]
        self.phase_t0 = self.clock()
        self.phase_s = mins * 60
        for part in (("cpu", "ram") if name == "cpu_ram" else (name,)):
            self._start(part)

    def _start(self, part: str) -> None:
        left = max(1, int(self.phase_s - (self.clock() - self.phase_t0)))
        try:
            run = self.starter(part, left)
        except Exception as e:  # тест не запустився (немає OpenGL, мало пам'яті) — це не збій заліза
            self.errors_soft.append(dict(part=part, error=f"{type(e).__name__}: {e}"[:200]))
            return
        if run is None:
            self.errors_soft.append(dict(part=part, error="n/a"))
            return
        self.children[part] = run

    def _stop_children(self) -> None:
        for r in self.children.values():
            try:
                r.stop()
            except Exception:
                pass

    def _cleanup_children(self) -> None:
        for r in self.children.values():
            try:
                r.cleanup()
            except Exception:
                pass

    def _finish(self) -> None:
        if self.user_stop or self.failures or not self.whea_reader:
            self.state = "cancelled" if self.user_stop and not self.failures else "done"
            return
        self.state = "running"  # остання дія — прочитати журнал Windows (у фоні: PowerShell — кілька секунд)
        since = self.ts

        def job():
            try:
                self.whea = self.whea_reader(since) or dict(error="?")
            except Exception as e:  # журнал не прочитався — це не «0 помилок»
                self.whea = dict(error=f"{type(e).__name__}: {e}"[:200])
        self._whea_thread = threading.Thread(target=job, daemon=True)
        self._whea_thread.start()

    # ── інтерфейс процесу тесту ──
    @property
    def elapsed(self) -> float:
        return self.clock() - self.t0

    def poll(self) -> dict:
        if self._whea_thread is not None:
            if not self._whea_thread.is_alive():
                self._whea_thread = None
                self.state = "done"
            return self.snapshot()
        if self.state != "running" or self.i >= len(self.phases):
            return self.snapshot()
        name, _m = self.phases[self.i]
        now = self.clock()
        for part, r in list(self.children.items()):
            st = r.poll() or {}
            self.parts[part] = st
            if st.get("state") == "running":
                self.ran.add(part)
            if st.get("state") == "cancelled" and not self.stopping_at and not self.user_stop:
                # 7.5: тест зупинили не ми (закрили вікно GPU-тесту, Esc) — профіль не пройдено, а перервано
                self.user_stop = True
                self._stop_children()
                self.stopping_at = now
            self._check_part(part, st, now)
            kind = _failure_of(part, st)
            if kind in ("crash", "errors") and not any(f["part"] == part for f in self.failures):
                if not (kind == "crash" and (self.stopping_at or self.user_stop)):  # зупинили ми — не збій
                    self.failures.append(dict(part=part, kind=kind, minute=max(1, int(self.elapsed // 60) + 1)))
                    self._stop_children()
                    self.stopping_at = self.stopping_at or now
            elif kind == "error" and not any(e["part"] == part for e in self.errors_soft):
                self.errors_soft.append(dict(part=part, error=str(st.get("error") or "?")[:200]))
        running = {p: r for p, r in self.children.items() if (self.parts.get(p) or {}).get("state") in RUNNING}
        if self.failures or self.user_stop:
            if not running or (self.stopping_at and now - self.stopping_at > STOP_WAIT):
                self._cleanup_children()
                self.children = {}
                self.i = len(self.phases)
                self._finish()
            return self.snapshot()
        over = now - self.phase_t0 >= self.phase_s
        if over and not self.stopping_at:
            self.stopping_at = now
            self._stop_children()
        vr = self.parts.get("vram") or {}
        if (name == "vram" and not over and "vram" in self.children and vr.get("state") == "done" and vr.get("mb")
                and vr.get("render_match") != "other" and now - self.phase_t0 < self.phase_s - 30):
            # відеопам'ять перевіряється проходами: прохід закінчився, а час фази ні — ще один
            self.children.pop("vram").cleanup()
            self.parts.pop("vram", None)
            self._start("vram")
            return self.snapshot()
        if not running or (self.stopping_at and now - self.stopping_at > STOP_WAIT):
            self._cleanup_children()
            self._next_phase()
        return self.snapshot()

    def _soft(self, part: str, error: str) -> None:
        if not any(e["part"] == part for e in self.errors_soft):
            self.errors_soft.append(dict(part=part, error=error))

    def _check_part(self, part: str, st: dict, now: float) -> None:
        """Частина йшла, але не так: не та карта, нічого не перевірено, закінчилася задовго до кінця фази."""
        res = st.get("result") or {}
        if part == "gpu":
            # 7.5: не та карта видно ще під час тесту (gpubench пише idle_gpu / render_match одразу після старту)
            idle = st.get("idle_gpu") or res.get("idle_gpu")
            wrong = st.get("render_match") == "other" or (res.get("gpu_check") or {}).get("status") == "wrong"
            if idle or wrong:
                self._soft("gpu", tr("stb.wrong_gpu", gpu=st.get("gpu") or res.get("gpu") or "?"))
        if part == "vram" and st.get("state") == "done":
            if not st.get("mb"):
                self._soft("vram", tr("hwc.f.nothing_tested"))
            elif st.get("render_match") == "other":
                self._soft("vram", tr("stb.wrong_gpu", gpu=st.get("renderer") or "?"))
        if (st.get("state") == "done" and part in ("cpu", "gpu") and not self.stopping_at
                and now - self.phase_t0 < self.phase_s - 90):
            self._soft(part, tr("stb.early"))  # процес тесту закінчився сам задовго до кінця фази

    def snapshot(self) -> dict:
        i = min(self.i, len(self.phases) - 1)
        return dict(state=self.state, kind="stability", profile=self.profile, t=round(self.elapsed, 1),
                    duration=minutes(self.profile) * 60, phase=self.phases[i][0] if self.i < len(self.phases) else "",
                    phase_i=self.i, phases=[p for p, _m in self.phases], failures=list(self.failures),
                    errors_soft=list(self.errors_soft), whea=self.whea, ran=sorted(self.ran),
                    parts={k: {kk: v.get(kk) for kk in ("state", "errors", "t", "renderer")} for k, v in
                           self.parts.items()})

    @property
    def alive(self) -> bool:
        return self.state == "running"

    def stop(self) -> None:
        """Зупинка: користувач або аварійна за температурою (TestBox)."""
        self.user_stop = True
        self._stop_children()
        self.stopping_at = self.stopping_at or self.clock()

    def cleanup(self) -> None:
        self._cleanup_children()


# ───────────────────────── запуск частин ─────────────────────────
def vram_total_mb(hw: dict, plan: dict) -> int:
    """Обсяг пам'яті вибраної карти (як у тесті VRAM): без нього драйвер без NVX/ATI meminfo дав би лише 64 МБ."""
    for n, vr, _ in (hw or {}).get("gpus") or []:
        if not plan or n == plan.get("name"):
            try:
                return int(float(vr) * 1024)
            except (TypeError, ValueError):
                return 0
    return 0


def make_starter(hw: dict, plan: dict):
    """Справжні тести (або демо поза Windows): процесор на всіх потоках, пам'ять — RAM_PCT доступної, відеокарта —
    стрес-тест OptimaX на вибраній карті, відеопам'ять — 50% вільної."""
    import gpubench as GB
    import hwtests as HT
    import vramtest as VT
    plan = plan or {}

    def start(part: str, seconds: int):
        if part == "cpu":
            return HT.start("cpu", dict(threads=os.cpu_count() or 1, seconds=seconds))
        if part == "ram":
            avail = HT.mem_available_mb() or float((hw or {}).get("ram_gb") or 8) * 1024 * 0.5  # демо: як у розділі RAM
            mb = HT.ram_plan(avail, RAM_PCT)
            if not mb:
                raise RuntimeError(tr("hwc.ram.too_little"))
            return HT.start("ram", dict(mb=mb, passes=10000))  # проходи без кінця — фаза сама зупинить за часом
        if part == "gpu":
            # точна тривалість фази в секундах: хвилини, округлені вниз, закінчували фазу на хвилину раніше
            return GB.start("1080p", "stress", max(1, seconds // 60), seconds=seconds, adapter=plan or None)
        if part == "vram":
            return VT.start(50, plan or None, vram_total_mb(hw, plan), plan.get("kind") == "igpu")
        return None
    return start


def read_whea(since_ts: int) -> dict:
    """Нові події WHEA-Logger з початку профілю: {n, fatal}."""
    import crashlog as CL
    if not E.IS_WIN:
        return dict(n=0, fatal=0)  # демо-журнал має старі WHEA, а не нові
    days = max(1, int((time.time() - since_ts) // 86400) + 1)
    data = E.ps_json(CL.EVENTS_PS.format(days=days), 60)
    if data is None:  # PowerShell не відповів / заблокований — «помилок немає» сказати не можемо
        raise RuntimeError("event log")
    ev = [e for e in E.as_list(data) if isinstance(e, dict) and int(e.get("ts") or 0) >= since_ts]
    return CL.hardware_errors(ev) or dict(n=0, fatal=0)


# ───────────────────────── підсумок ─────────────────────────
def result(state: dict, samples: list, danger: str, hw: dict) -> dict:
    import hwtests as HT
    f = []
    statuses = []
    fails = state.get("failures") or []
    if danger:
        f.append((HT.FAIL, "hwc.f.overheat_stop", dict(what=tr(f"hwc.dev.{danger}"))))
        statuses.append(HT.FAIL)
    for x in fails:
        f.append((HT.FAIL, f"stb.f.{x['kind']}", dict(what=tr(f"stb.part.{x['part']}"), m=x["minute"])))
        statuses.append(HT.FAIL)
    for x in state.get("errors_soft") or []:
        f.append((HT.WARN, "stb.f.skip", dict(what=tr(f"stb.part.{x['part']}"), err=x.get("error") or "?")))
        statuses.append(HT.WARN)
    w = state.get("whea") or {}
    if w.get("error"):
        f.append((HT.WARN, "stb.f.whea_err", dict(err=w["error"])))
        statuses.append(HT.WARN)
    elif w.get("fatal"):
        f.append((HT.FAIL, "stb.f.whea_fatal", dict(n=w["fatal"])))
        statuses.append(HT.FAIL)
    elif w.get("n"):
        f.append((HT.WARN, "stb.f.whea", dict(n=w["n"])))
        statuses.append(HT.WARN)
    f += HT.cpu_findings(samples, int((hw or {}).get("mhz") or 0)) + HT.gpu_findings(samples)
    f.append(("info", "stb.f.limits", {}))
    st = HT.worst(statuses + [HT.status_of(f)])
    if state.get("state") == "cancelled" and st in (HT.PASS, HT.WARN) and not danger:
        st = HT.SKIPPED
    if not state.get("ran") and not fails and not danger:
        st = HT.NA  # жодна частина так і не запрацювала — це не «з зауваженнями», а «не перевірено»
    prof = state.get("profile") or "quick"
    first = min((x["minute"] for x in fails), default=0)
    summary = tr("stb.sum.fail_at", m=first) if first else tr(f"stb.sum.{st}", p=tr(f"stb.p.{prof}"))
    temps, tsrc = HT.cpu_temps(samples)
    gtemps = [s.get("gpu_temp") for s in samples if s.get("gpu_temp") is not None]
    rows = [("stb.r.profile", tr(f"stb.p.{prof}")), ("hwc.r.duration", tr("u.min_n", n=int((state.get("t") or 0) // 60))),
            ("stb.r.first_error", tr("stb.r.minute", m=first) if first else None),
            ("stb.r.whea", w.get("n", 0) if (state.get("whea") is not None and not w.get("error")) else None),
            ("hwc.r.temp_max", HT.temp_text(max(temps), tsrc) if temps else None),
            ("hwc.r.gpu_temp_max", f"{max(gtemps):.0f} °C" if gtemps else None)]
    return HT.result("stability", st, summary, rows=rows, findings=f, profile=prof, fail_minute=first,
                     series=dict(temp=HT.temp_series(samples), gpu_temp=[s.get("gpu_temp") for s in samples],
                                 mhz=[s.get("mhz") for s in samples]))


def describe(state: dict, sample: dict) -> tuple:
    """Рядок прогресу для TestBox: фаза, хвилини, температури."""
    import hwtests as HT
    ph = state.get("phase") or ""
    parts = [tr("stb.phase", i=min(int(state.get("phase_i", 0)) + 1, len(state.get("phases") or [1])),
                n=len(state.get("phases") or [1]), what=tr(f"stb.ph.{ph}") if ph else tr("stb.ph.whea"))]
    if sample.get("temp") is not None:
        parts.append(HT.live_temp(sample))
    if sample.get("gpu_temp") is not None:
        parts.append(f"GPU {sample['gpu_temp']:.0f} °C")
    return " · ".join(parts), float(state.get("t") or 0), float(state.get("duration") or 1)
