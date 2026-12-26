"""
OptimaX — Smart Background Process Monitor: які процеси забирали ресурси під час гри.

Поки працює гра з бібліотеки (library.Tracker) або під час ручного запису, раз на 2 секунди знімаємо по кожному процесу:
частку процесора, робочий набір пам'яті, швидкість читання й запису диска (GetProcessIoCounters), 3D-навантаження
відеокарти (лічильники «GPU Engine» за PID, лише WDDM 2.0+), а також мережу всієї системи (по процесах Windows без ETW
її не дає — так і пишемо). Після гри — підсумок: хто навантажував систему, скільки, чи були піки диска, чи збігалися
піки фону з падіннями FPS (якщо в цей час писалися кадри PresentMon) і хто з них може бути причиною фризів.

Чого модуль не робить ніколи: не називає процес шкідливим чи непотрібним за навантаженням, не завершує процеси сам.
Рекомендації — лише варіанти для людини: залишити, закрити вручну, вимкнути автозапуск, додати виняток (антивірус),
перевірити програму детальніше. Системні процеси Windows — лише «залишити» чи «виняток».
"""
from __future__ import annotations

import ctypes
import threading
import time

import engine as E
from i18n import tr

INTERVAL = 2.0
KEEP_SESSIONS = 20
MAX_SAMPLES = 3600  # 2 години по 2 секунди
HEAVY_AVG = 4.0       # % усього процесора в середньому
SPIKE_CPU = 20.0      # % усього процесора за вимір — пік
SPIKE_IO_MBS = 40.0   # МБ/с диска за вимір — пік
HEAVY_RAM_MB = 1500
CRITICAL = {"system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe",
            "svchost.exe", "dwm.exe", "fontdrvhost.exe", "msmpeng.exe", "audiodg.exe", "memory compression",
            "secure system", "conhost.exe", "sihost.exe", "ctfmon.exe", "spoolsv.exe", "wudfhost.exe",
            "searchindexer.exe", "nissrv.exe", "securityhealthservice.exe", "explorer.exe"}
ANTIVIRUS = {"msmpeng.exe", "nissrv.exe", "avp.exe", "avastsvc.exe", "ekrn.exe", "bdservicehost.exe", "mbamservice.exe"}
SKIP = {"idle", "system idle process", "optimax.exe", "optimax-sound.exe", "python.exe", "pythonw.exe", "presentmon.exe"}
DEMO_BG = {"laptop": [("MsMpEng.exe", 9.0, 6.0, 410), ("OneDrive.exe", 3.5, 14.0, 220), ("chrome.exe", 4.2, 0.4, 1650)],
           "gaming": [("chrome.exe", 3.1, 0.2, 1900), ("Discord.exe", 1.6, 0.1, 420), ("steamwebhelper.exe", 1.1, 0.0, 380)],
           "old": [("MsMpEng.exe", 14.0, 9.0, 300), ("SearchIndexer.exe", 6.5, 22.0, 120), ("OneDrive.exe", 5.0, 18.0, 180)]}


class _IO(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOps", "WriteOps", "OtherOps", "ReadBytes", "WriteBytes",
                                                  "OtherBytes")]


class _PMC(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


def _proc_counters(pid: int):
    """-> (робочий набір, байтів прочитано, байтів записано) або None (захищений процес)."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.GetProcessIoCounters.argtypes = [ctypes.c_void_p, ctypes.POINTER(_IO)]
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        io = _IO()
        pm = _PMC()
        pm.cb = ctypes.sizeof(pm)
        ws = 0
        try:
            psapi = ctypes.windll.psapi
            psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PMC), ctypes.c_ulong]
            if psapi.GetProcessMemoryInfo(h, ctypes.byref(pm), pm.cb):
                ws = pm.WorkingSetSize
        except Exception:
            pass
        if not k32.GetProcessIoCounters(h, ctypes.byref(io)):
            return ws, 0, 0
        return ws, io.ReadBytes, io.WriteBytes
    finally:
        k32.CloseHandle(h)


def game_exes(exe: str) -> set:
    """7.9 (аудит): гра з двома exe (лаунчер античиту й сама гра) потрапляла у власний список «хто заважав»."""
    import library as LB
    return LB.same_game(exe)


class Recorder:
    """Запис фону: start(exe гри) — далі sample() раз на INTERVAL — finish() -> сесія для звіту."""

    def __init__(self, game: str = "", manual: bool = False):
        self.game = (game or "").lower()
        self.exes = game_exes(self.game)
        self.manual = manual
        self.t0 = time.time()
        self.samples = []  # [{t, procs: {name: (cpu%, ram_mb, io_mbs, gpu%)}, net_kbs, game_cpu}]
        self.prev_io = {}
        self.prev_t = None
        self.cpu = None
        self.pdh = None
        self.i = 0
        self.lock = threading.Lock()  # 7.5.1: заміри йдуть у фоновому потоці, а завершення — з інтерфейсу
        self.closed = False
        if E.IS_WIN:
            import monitor as M
            self.cpu = M.ProcSampler()
            self.cpu.sample()
            self.pdh = M.Pdh(None, {"net": r"\Network Interface(*)\Bytes Total/sec",
                                    "eng": r"\GPU Engine(*engtype_3D)\Utilization Percentage"})

    def sample(self) -> dict:
        with self.lock:
            # 7.9 (аудит): після межі — не опитуємо процеси в грі заради заміру, який однаково викинемо
            if self.closed or len(self.samples) >= MAX_SAMPLES:
                return {}
            self.i += 1
            if not E.IS_WIN:
                s = _demo_sample(self.game, self.i)
            else:
                s = self._real()
            s["t"] = round(time.time() - self.t0, 1)
            self.samples.append(s)
            return s

    def _real(self) -> dict:
        import gpuinfo as GI
        now = time.perf_counter()
        cpu = self.cpu.sample()  # {pid: (name, частка 0…1)}
        d = self.pdh.collect() if self.pdh else {}
        gpu = {}
        for inst, val in (d.get("eng") or {}).items():
            m = GI.ENGINE_RE.search(inst or "")
            if m:
                gpu[int(m.group(1))] = gpu.get(int(m.group(1)), 0.0) + float(val or 0)
        span = (now - self.prev_t) if self.prev_t else None
        procs = {}
        game_cpu = 0.0
        cur_io = {}
        for pid, (name, share) in cpu.items():
            n = (name or "").lower()
            if n in SKIP:
                continue
            c = _proc_counters(pid)
            ws = rd = wr = 0
            if c:
                ws, rd, wr = c
                cur_io[pid] = (n, rd + wr)
            io = 0.0
            old = self.prev_io.get(pid)
            if span and old and old[0] == n and c:
                io = max(0.0, (rd + wr - old[1]) / span / 2**20)
            p = procs.setdefault(n, [0.0, 0.0, 0.0, 0.0])
            p[0] += share * 100
            p[1] += ws / 2**20
            p[2] += io
            p[3] += gpu.get(pid, 0.0)
            if n in self.exes:
                game_cpu += share * 100
        self.prev_io, self.prev_t = cur_io, now
        net = sum((d.get("net") or {}).values()) / 1024 if d.get("net") else None
        # 7.9 (аудит): «тихі» процеси не зберігаємо — у підсумок вони не потрапляють, а за 2 год це ~130 МБ ОЗП
        return dict(procs={k: tuple(round(x, 2) for x in v) for k, v in procs.items() if not _quiet(*v)}, net_kbs=net,
                    game_cpu=round(game_cpu, 1))

    def close(self) -> None:
        with self.lock:
            self.closed = True
            if self.pdh:
                self.pdh.close()
                self.pdh = None

    def finish(self, fps_series: list = None) -> dict:
        self.close()
        return analyze(self.samples, self.game, fps_series, manual=self.manual, start=int(self.t0),
                       startup=startup_names(), exes=self.exes)


class LightRecorder:
    """7.9: запис фону для слабких процесорів (≤ 4 потоки): два знімки — на початку гри й після неї, а посеред гри
    нічого не опитуємо. Дає лише середнє за всю гру (процесорний час Windows і так рахує сама); піків і збігу з
    падіннями FPS тут немає, і сесія так і позначена (light)."""

    def __init__(self, game: str = ""):
        self.game = (game or "").lower()
        self.exes = game_exes(self.game)
        self.t0 = time.time()
        self.before = self._snap()

    @staticmethod
    def _snap() -> dict:
        """{pid: (ім'я, створено, процесорний час у 100 нс, робочий набір, байти диска)}"""
        if not E.IS_WIN:
            return {}
        import monitor as M
        out = {}
        for pid, name in E.processes():
            t = M._proc_times(pid) if pid not in (0, 4) else None
            if t:
                c = _proc_counters(pid) or (0, 0, 0)
                out[pid] = ((name or "").lower(), t[0], t[1], c[0], c[1] + c[2])
        return out

    def close(self) -> None:
        pass

    def finish(self, fps_series: list = None) -> dict:
        import monitor as M
        seconds = max(1.0, time.time() - self.t0)
        if E.IS_WIN:
            procs = light_usage(self.before, self._snap(), seconds, M.cpu_count())
        else:
            procs = _demo_sample(self.game, 1)["procs"]
        s = analyze([dict(procs=procs, net_kbs=None, t=seconds)], self.game, start=int(self.t0),
                    startup=startup_names(), exes=self.exes)
        for p in s["processes"]:
            p.update(spikes=0, io_mb=round(procs[p["name"]][2] * seconds))
        return dict(s, seconds=round(seconds), light=True, fps=False, drops=0)


def light_usage(before: dict, after: dict, seconds: float, cpus: int) -> dict:
    """Два знімки -> {ім'я: (середній % усього процесора, МБ пам'яті, МБ/с диска, 0)}. Процес, що з'явився посеред
    гри, — з нуля; той самий номер, але інший час створення — інший процес. Хто закрився до кінця гри, не видно."""
    out = {}
    for pid, (name, born, cpu, ws, io) in after.items():
        if name in SKIP:
            continue
        old = before.get(pid)
        c0, io0 = (old[2], old[4]) if old and old[:2] == (name, born) else (0, 0)
        p = out.setdefault(name, [0.0, 0.0, 0.0, 0.0])
        p[0] += max(0, cpu - c0) / 1e7 / seconds / max(1, cpus) * 100
        p[1] += ws / 2**20
        p[2] += max(0, io - io0) / 2**20 / seconds
    return {k: tuple(round(x, 2) for x in v) for k, v in out.items() if not _quiet(*v)}


def _quiet(cpu: float, ram: float, io: float, gpu: float) -> bool:
    return cpu < 0.1 and io < 1 and gpu < 1 and ram < HEAVY_RAM_MB


def per_second(frames: list, t0: float) -> list:
    """Кадри запису оверлея [(час, …)] -> FPS кожної секунди від t0 (початку запису фону); None — кадрів не було.
    Перша й остання секунди з кадрами неповні — не рахуються."""
    n = {}
    for f in frames or []:
        sec = int(f[0] - t0)
        if sec >= 0:
            n[sec] = n.get(sec, 0) + 1
    if len(n) < 3:
        return []
    first, last = min(n), max(n)
    return [n.get(i) if first < i < last else None for i in range(last + 1)]


def _demo_sample(game: str, i: int) -> dict:
    import math
    import random
    rnd = random.Random(i * 13)
    procs = {(game or "cs2.exe"): (38.0 + rnd.uniform(-4, 4), 5200.0, 1.0, 92.0)}
    for name, cpu, io, ram in DEMO_BG.get(E.DEMO, DEMO_BG["gaming"]):
        spike = 4.0 if (name.lower() in ("msmpeng.exe", "onedrive.exe") and i % 15 in (7, 8)) else 1.0
        procs[name.lower()] = (round(cpu * spike * (1 + 0.2 * math.sin(i)), 2), float(ram), round(io * spike, 2), 0.0)
    return dict(procs=procs, net_kbs=120.0 + rnd.uniform(0, 40), game_cpu=procs[(game or "cs2.exe")][0])


def kind_of(name: str, startup: set = None) -> str:
    n = (name or "").lower()
    if n in ANTIVIRUS:
        return "antivirus"
    if n in CRITICAL:
        return "system"
    if startup and n in startup:
        return "startup"
    return "app"


def advice_for(kind: str, heavy_reason: str) -> list:
    """Варіанти для людини — ключі pm.a.*. Нічого не виконується автоматично."""
    if kind == "system":
        return ["keep"]
    if kind == "antivirus":
        return ["keep", "exclude"]
    if kind == "startup":
        return ["close", "autostart", "inspect"]
    return ["close", "inspect"] if heavy_reason else ["keep"]


def _drops(fps: list) -> set:
    """Секунди (індекси), де FPS упав нижче 70% медіани."""
    vals = [v for v in fps or [] if v]
    if len(vals) < 10:
        return set()
    med = sorted(vals)[len(vals) // 2]
    return {i for i, v in enumerate(fps) if v and v < med * 0.7}


def analyze(samples: list, game: str = "", fps_series: list = None, manual: bool = False, start: int = 0,
            startup: set = None, exes: set = None) -> dict:
    """exes — усі exe самої гри (за замовчуванням лише game).
    Підсумок сесії: {processes: [{name, kind, avg_cpu, max_cpu, spikes, ram_mb, io_mb, io_spikes, gpu, overlap,
    suspect, reason, advice}], seconds, game, net_avg_kbs}."""
    n = len(samples)
    stats = {}
    for i, s in enumerate(samples):
        for name, (cpu, ram, io, gpu) in (s.get("procs") or {}).items():
            st = stats.setdefault(name, dict(cpu=[], ram=[], io=0.0, gpu=[], spikes=set(), io_spikes=set()))
            st["cpu"].append(cpu)
            st["ram"].append(ram)
            st["io"] += io * INTERVAL
            st["gpu"].append(gpu)
            if cpu >= SPIKE_CPU:
                st["spikes"].add(i)
            if io >= SPIKE_IO_MBS:
                st["io_spikes"].add(i)
    # кадри PresentMon (FPS по секундах) -> найгірша секунда між попереднім і цим заміром. 7.9 (аудит): за часом
    # заміру (s["t"]), а не за номером: в оверлеї заміри йдуть рідше, ніж раз на INTERVAL
    coarse, prev = [], 0.0
    for i, s in enumerate(samples):
        t = s.get("t") or (i + 1) * INTERVAL
        span = (fps_series or [])[int(round(max(prev, t - 2 * INTERVAL))):int(round(t))]
        coarse.append(min((v for v in span if v), default=None))
        prev = t
    drops = _drops(coarse)
    out = []
    for name, st in stats.items():
        if name == (game or "").lower() or name in (exes or ()):
            continue
        avg = sum(st["cpu"]) / max(1, n)
        ram = max(st["ram"] or [0])
        reason = ""
        if avg >= HEAVY_AVG:
            reason = "cpu"
        elif len(st["spikes"]) >= 3:
            reason = "spikes"
        elif len(st["io_spikes"]) >= 2:
            reason = "disk"
        elif ram >= HEAVY_RAM_MB:
            reason = "ram"
        if not reason:
            continue
        overlap = 0.0
        busy = st["spikes"] | st["io_spikes"]
        if drops and busy:
            overlap = round(len(busy & drops) / len(drops), 2)
        kind = kind_of(name, startup)
        suspect = overlap >= 0.3 and len(busy & drops) >= 2
        out.append(dict(name=name, kind=kind, avg_cpu=round(avg, 1), max_cpu=round(max(st["cpu"] or [0]), 1),
                        spikes=len(st["spikes"]), ram_mb=round(ram), io_mb=round(st["io"]), io_spikes=len(st["io_spikes"]),
                        gpu=round(sum(st["gpu"]) / max(1, n), 1), overlap=overlap, suspect=suspect, reason=reason,
                        advice=advice_for(kind, reason)))
    out.sort(key=lambda p: (not p["suspect"], -(p["avg_cpu"] + p["spikes"] * 2 + p["io_spikes"] * 2)))
    nets = [s["net_kbs"] for s in samples if s.get("net_kbs") is not None]
    return dict(game=game, manual=manual, start=start or int(time.time()), seconds=round(n * INTERVAL),
                processes=out[:15], drops=len(drops), net_avg_kbs=round(sum(nets) / len(nets), 1) if nets else None,
                fps=any(v is not None for v in coarse))


def save_session(cfg, sess: dict) -> list:
    hist = list(cfg["pm_sessions"] or [])
    hist.append(sess)
    cfg["pm_sessions"] = hist[-KEEP_SESSIONS:]
    return hist


def startup_names() -> set:
    """exe програм з автозапуску (ключі Run у реєстрі) — щоб порадити «вимкнути автозапуск», а не «закрити».
    Лише реєстр: швидко, без PowerShell (виклик — наприкінці гри, у потоці інтерфейсу)."""
    if not E.IS_WIN:
        return {"onedrive.exe", "discord.exe"}
    try:
        import features as F
        import ntpath
        out = set()
        for hive, path, _sub, _src in F.RUN_SOURCES:
            for name, val, _t in E.reg_values(f"{hive}\\{path}"):
                exe = ntpath.basename(F._exe_from_cmd(str(val))).lower()
                if exe:
                    out.add(exe)
        return out
    except Exception:
        return set()


def session_result(sess: dict) -> dict:
    import hwtests as HT
    procs = sess.get("processes") or []
    sus = [p for p in procs if p["suspect"]]
    f = []
    for p in procs[:6]:
        key = "pm.f.suspect" if p["suspect"] else "pm.f.cpu_avg" if sess.get("light") and p["reason"] == "cpu" else \
            f"pm.f.{p['reason']}"
        f.append((HT.WARN if p["suspect"] else "info", key, dict(name=p["name"], cpu=p["avg_cpu"], mx=p["max_cpu"],
                                                                 ram=p["ram_mb"], io=p["io_mb"], ov=round(p["overlap"] * 100))))
    if not sess.get("fps"):
        f.append(("info", "pm.f.no_fps", {}))
    f.append(("info", "pm.f.net", {}))
    # 7.9 (аудит): без кадрів «фон не заважав» ніхто не перевіряв
    st = HT.WARN if sus else HT.PASS if sess.get("fps") or not procs else HT.NA
    rows = [("pm.r.game", sess.get("game") or tr("pm.manual")), ("hwc.r.duration", f"{sess.get('seconds', 0)} {tr('hwc.u.s')}"),
            ("pm.r.heavy", len(procs)), ("pm.r.suspects", len(sus)), ("pm.r.drops", sess.get("drops") if sess.get("fps") else None),
            ("pm.r.net", f"{sess['net_avg_kbs']} KB/s" if sess.get("net_avg_kbs") is not None else None)]
    summary = tr("pm.sum.nofps" if st == HT.NA else f"pm.sum.{st}", n=len(procs), s=len(sus))
    return HT.result("procs", st, summary, rows=rows, findings=f, session=sess)
