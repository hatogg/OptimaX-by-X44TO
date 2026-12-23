"""
OptimaX — FPS-оверлей в іграх.

Як це працює, і чого тут навмисно немає:
• Жодної DLL-ін'єкції та перехоплення Present у процесі гри: це ризик бану від античитів (Vanguard, EasyAntiCheat,
  BattlEye, FACEIT). FPS і час кадру OptimaX бере з PresentMon (ETW, відкритий інструмент Intel, MIT), який дивиться на
  події системи ззовні, як і «Чому лагає?».
• Оверлей — окреме прозоре вікно поверх гри: завжди зверху, пропускає кліки, не забирає фокус і не з'являється в Alt+Tab
  (Qt: Tool | Frameless | StaysOnTop | TransparentForInput | DoesNotAcceptFocus; Windows: WS_EX_LAYERED | TRANSPARENT |
  TOPMOST | TOOLWINDOW | NOACTIVATE). З'являється на тому моніторі, де гра.
• У справжньому монопольному повноекранному режимі (PresentMode «Hardware: Legacy Flip») зовнішнє вікно не видно — це
  визначається з подій PresentMon, і OptimaX радить безрамковий режим. Оверлей може перевести гру з Independent Flip у
  Composed: Flip (трохи більша затримка) — режим показу видно в розширеному вигляді, а зміна після появи оверлея
  записується й показується один раз.
• Гра визначається сама: вікно на передньому плані на весь монітор, процес якого є серед ігор бібліотеки / «Моїх ігор»
  або виводить кадри (PresentMon). Над браузерами, провідником і робочим столом не показується; білий і чорний списки.

Датчики — ті самі, що в Hardware Center (hwtests.Sensors: лічильники Windows і NVML), раз на секунду; числа на екрані
оновлюються 4 рази на секунду. Запис сесії (гаряча клавіша) зберігає кадри й датчики в JSON/CSV, а після зупинки —
звіт: FPS, 1% / 0.1% low, фризи, фонові процеси (procmon) і висновок «Чому лагає?» (perfdiag).
"""
from __future__ import annotations

import collections
import csv
import ctypes
import io
import itertools
import json
import os
import re
import subprocess
import threading
import time

import engine as E
from i18n import tr

MODES = ("minimal", "standard", "extended")
CORNERS = ("tl", "tr", "bl", "br")
WINDOW_S = 10.0  # FPS / 1% low / 0.1% low — за останні 10 секунд
UPDATE_MS = 250
SENSOR_S = 1.0
SHOW_DELAY_S = 1.5
AWAY_KEEP_S = 120.0  # 7.6: стільки гра може бути не на передньому плані, а її кадри все одно рахуються
HOTKEY_PRESETS = (
    ("Ctrl+Shift+F10", 0x0002 | 0x0004, 0x79, "Ctrl+Shift+F11", 0x0002 | 0x0004, 0x7A),
    ("Alt+F10", 0x0001, 0x79, "Alt+F11", 0x0001, 0x7A),
    ("Ctrl+Alt+O", 0x0002 | 0x0001, ord("O"), "Ctrl+Alt+R", 0x0002 | 0x0001, ord("R")),
)
NEVER = {"explorer.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "vivaldi.exe",
         "optimax.exe", "python.exe", "pythonw.exe", "steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe",
         "discord.exe", "obs64.exe", "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
         "lockapp.exe", "textinputhost.exe", "applicationframehost.exe", "code.exe", "devenv.exe", "taskmgr.exe",
         "vlc.exe", "mpc-hc64.exe", "mpc-hc.exe", "potplayermini64.exe", "wmplayer.exe", "video.ui.exe",
         "powerpnt.exe", "scrnsave.scr", "logonui.exe",
         # 7.6: лаунчери лежать у папках ігор — над ними оверлей не потрібен
         "riotclientux.exe", "riotclientservices.exe", "battle.net.exe", "eadesktop.exe", "origin.exe",
         "upc.exe", "ubisoftconnect.exe", "galaxyclient.exe", "rockstarlauncher.exe", "playnite.desktopapp.exe",
         # віртуальні машини й віддалений робочий стіл на весь екран — не гра (аудит 7.6)
         "virtualboxvm.exe", "virtualbox.exe", "vmware.exe", "vmware-vmx.exe", "vmconnect.exe", "mstsc.exe",
         "msrdc.exe", "anydesk.exe", "rustdesk.exe", "teamviewer.exe"}
EXCLUSIVE = ("legacy flip", "legacy copy")
SESSIONS_DIR = os.path.join(E.DATA_DIR, "sessions")
PAUSED = threading.Event()  # тест FPS «до і після» чи розумна оптимізація міряє гру: оверлей ховається, щоб не впливати


# ───────────────────────── кадри: статистика за вікно ─────────────────────────
STALE_S = 1.5  # стільки без жодного нового кадру — гра не малює: FPS 0, а не застигле число


def window_stats(frames, now: float = None) -> dict:
    """frames — [(час, мс)] або (7.8) [(час, мс між Present, мс між змінами на екрані, вид кадру)] за останні
    WINDOW_S секунд -> {fps (за ~1 с), avg, low1, low01, ft (останній кадр), fg}. При генерації кадрів (fg) усе —
    з проміжків на екрані (між Present згенеровані кадри йдуть пачками), а game_fps — FPS самої гри."""
    import fpstest as FT
    fr = list(frames)
    if not fr:
        return {}
    now = now or fr[-1][0]
    fg, _game = FT.fg_state(x[3] if len(x) > 3 else None for x in fr)
    k = 2 if fg and any(len(x) > 2 and x[2] for x in fr) else 1

    def ok(v):
        return v is not None and 0.05 < v < 1000
    ms_all = [x[k] for x in fr if ok(x[k])]
    if not ms_all:
        return {}
    s = sorted(ms_all, reverse=True)
    w1 = s[:max(1, len(s) // 100)]
    w01 = s[:max(1, len(s) // 1000)]
    span = sum(ms_all) / 1000
    # 7.6: FPS — з часу кадрів самої гри (останні ~1000 мс кадрів), а не скільки рядків PresentMon прочитано за
    # останню секунду: його вивід приходить пачками, і лічильник стрибав (0 → 300 → 40) чи показував «0»
    acc, n, n_game = 0.0, 0, 0
    for x in reversed(fr):
        n_game += len(x) > 3 and x[3] != "gen"
        if not ok(x[k]):
            continue
        acc += x[k]
        n += 1
        if acc >= 1000:
            break
    # 7.4: кадрів давно немає (гра зависла, екран завантаження, PresentMon зупинився) — 0, а не «застигле» число
    stale = now - fr[-1][0] > STALE_S
    fps = 0.0 if stale else round(n * 1000 / acc, 1)
    out = dict(fps=fps, avg=round(len(ms_all) / span, 1) if span else 0.0,
               low1=round(1000 / (sum(w1) / len(w1)), 1), low01=round(1000 / (sum(w01) / len(w01)), 1),
               ft=round(ms_all[-1], 2), fg=fg)
    if fg:
        out["game_fps"] = 0.0 if stale else round(n_game * 1000 / acc, 1)
    return out


def is_exclusive(mode: str) -> bool:
    m = (mode or "").lower()
    return any(x in m for x in EXCLUSIVE)


FSO_ID = "fso_global"  # 7.8: твік «Вимкнути Fullscreen Optimizations для всіх ігор» (engine.py)


def fso_hint(fso_off: bool, mode: str = "") -> bool:
    """7.8: показати підказку «оверлей не видно через вимкнену оптимізацію повноекранного режиму»: твік застосовано
    і (якщо режим виводу вже відомий) гра справді в монопольному повноекранному режимі."""
    return bool(fso_off) and (not mode or is_exclusive(mode))


def flip_downgrade(before: str, after: str) -> bool:
    """Гра вийшла з Independent Flip у Composed після появи оверлея."""
    return "independent flip" in (before or "").lower() and "composed" in (after or "").lower() and \
        "independent" not in (after or "").lower()


class CsvRows:
    """Рядки CSV PresentMon, що приходять потоком (--output_stdout): заголовок, потім кадри."""

    def __init__(self):
        self.cols = None
        self.idx = {}

    def feed(self, line: str):
        """-> (мс, режим показу, PID, ім'я процесу, ланцюжок показу) або None."""
        got = self.feed_frame(line)
        return got[:5] if got and got[0] is not None else None

    def feed_frame(self, line: str):
        """7.8: -> (мс між Present або None, режим показу, PID, ім'я процесу, ланцюжок показу, мс між змінами на
        екрані або None, FrameType (None — стовпця немає), MsBetweenSimulationStart (None — стовпця немає)) або None."""
        import fpstest as FT
        line = line.strip()
        if not line:
            return None
        row = next(csv.reader(io.StringIO(line)))
        if self.cols is None or (row and row[0] == "Application"):
            self.cols = {h.strip(): i for i, h in enumerate(row)}
            head = [h.strip() for h in row]
            self.idx = dict(p=FT.col_index(head, FT.PRESENT_COLS), d=FT.col_index(head, FT.DISPLAY_COLS),
                            t=FT.col_index(head, FT.FRAMETYPE_COLS), s=FT.col_index(head, FT.SIM_COLS))
            return None
        c, ix = self.cols, self.idx

        def get(i):
            return row[i] if i is not None and i < len(row) else None
        if ix.get("p") is None or ix["p"] >= len(row):
            return None
        ms, disp = FT._num(get(ix["p"])), FT._num(get(ix.get("d")))
        if ms is None and not disp:
            return None
        ftype = (get(ix["t"]) or "") if ix.get("t") is not None else None
        sim = (get(ix["s"]) or "") if ix.get("s") is not None else None
        mode = row[c["PresentMode"]] if "PresentMode" in c and c["PresentMode"] < len(row) else ""
        pid = row[c["ProcessID"]] if "ProcessID" in c and c["ProcessID"] < len(row) else ""
        app = row[c["Application"]] if "Application" in c and c["Application"] < len(row) else ""
        sc = row[c["SwapChainAddress"]] if "SwapChainAddress" in c and c["SwapChainAddress"] < len(row) else ""
        return ms, mode, pid, app, sc, disp, ftype, sim


IGNORE_SOURCES = NEVER | {"dwm.exe", "presentmon.exe", "nvcontainer.exe", "gamebar.exe", "gamebarftserver.exe"}
PICK_EVERY_S = 0.5
NO_FRAMES_S = 3.0  # стільки без кадрів від вікна гри — шукаємо, хто насправді малює


def pick_source(groups: dict, pid: int, exe: str, now: float, related=None) -> tuple:
    """7.4: чиї кадри показувати. groups — {(pid, ім'я, ланцюжок): deque[(t, мс)]}.
    1) процес вікна гри (найактивніший його ланцюжок показу); 2) процес із тим самим ім'ям exe (гра перезапустила
    себе, другий процес рендеру); 3) найактивніший процес за останні секунди, крім системних і програм зі списку
    NEVER (лаунчер тримає вікно, а малює дочірній процес). Нікого — None."""
    def live(key):
        q = groups[key]
        return sum(1 for x in q if now - x[0] <= 2.0)
    for test in (lambda k: k[0] == pid, lambda k: exe and k[1] == exe):
        keys = [k for k in groups if test(k) and live(k)]
        if keys:
            return max(keys, key=live)
    # 7.4: лише «рідні» процеси гри (related: з її теки) — інакше над грою, що на мить перестала малювати,
    # з'являлися кадри Spotify, WebView чи шпалер
    keys = [k for k in groups if k[1] not in IGNORE_SOURCES and live(k) >= 10 and (related is None or related(k[0]))]
    return max(keys, key=live) if keys else None


_OWN_SESSION = re.compile(r"^OptimaXOverlay(\d+)_\d+$")


def orphan_sessions(names: list, alive: set, own: int) -> list:
    """ETW-сесії оверлея, чий процес OptimaX уже не працює (у назві — PID % 100000)."""
    live = {p % 100000 for p in alive | {own}}
    return [n for n in names if (m := _OWN_SESSION.match(n)) and int(m.group(1)) not in live]


def cleanup_orphans(pm: str) -> int:
    """7.9 (аудит): OptimaX упала чи її зняли з увімкненим оверлеєм — PresentMon гине з нею, а його ETW-сесія
    лишається до перезавантаження, щоразу ще одна. Закриваємо тим самим PresentMon. -> скільки."""
    if not (E.IS_WIN and pm and E.is_admin()):
        return 0
    import sys
    import fpstest as FT
    import gameserver as GS
    me = os.path.basename(sys.executable).lower()
    alive = {pid for pid, name in E.processes() if (name or "").lower() == me}
    names = orphan_sessions(GS.session_names(), alive, os.getpid())
    for n in names:
        FT._end_session(pm, n)
    return len(names)


class Stream:
    """PresentMon для гри. 7.4: пише кадри всіх процесів (як «Чому лагає?»), а показує ті, що малює гра:
    вікно гри часто належить одному процесу, а кадри — іншому (лаунчер, окремий процес рендеру), і тоді
    --process_id давав порожнє «— FPS». Помилку PresentMon (немає прав, сесія не стартувала) видно в self.error."""

    _n = itertools.count(1)  # 7.7 (аудит): потоки й з інтерфейсу, й з монітора на телефоні — лічильник атомарний

    def __init__(self, pm: str, pid: int, exe: str = ""):
        import fpstest as FT
        self.pid, self.exe, self.pm = pid, (exe or "").lower(), pm
        # 7.4: своя назва ETW-сесії для кожного потоку — закриття сесії старого потоку у фоні не зачепить нового
        self.session = f"OptimaXOverlay{os.getpid() % 100000}_{next(Stream._n)}"
        self.game_dir = ""
        if E.IS_WIN:
            path = E.process_path(pid) or ""
            self.game_dir = os.path.dirname(path).lower() if path else ""
        self._paths: dict = {}
        self.groups: dict = {}
        self.sim_seen: set = set()  # 7.8: ланцюжки показу, де вже були кадри з MsBetweenSimulationStart
        self.key = None
        self.frames = collections.deque()
        self.mode = ""
        self.modes = collections.Counter()
        self.recording = None  # [(t, мс)] під час запису сесії
        self.lock = threading.Lock()
        self.err_lines = collections.deque(maxlen=6)
        self.started = time.time()
        self.proc = subprocess.Popen(
            [pm, "--output_stdout", "--no_console_stats", FT.TRACK_FG, "--stop_existing_session", "--session_name",
             self.session],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=E.CREATE_NO_WINDOW if E.IS_WIN else 0)
        # 7.5.3 (аудит): OptimaX закрилася чи впала — PresentMon оверлея завершується разом із нею (як у «Моніторі на
        # телефоні» з 7.5.1); інакше він лишався працювати у фоні без кінця
        E.bind_child(self.proc)
        self.thread = threading.Thread(target=self._read, name="OptimaX overlay frames", daemon=True)
        self.thread.start()
        threading.Thread(target=self._read_err, name="OptimaX overlay PresentMon errors", daemon=True).start()

    def _read_err(self) -> None:
        for raw in iter(self.proc.stderr.readline, b""):
            line = raw.decode("utf-8", "replace").strip()
            if line:
                self.err_lines.append(line[:200])

    def _read(self) -> None:
        import fpstest as FT
        rows = CsvRows()
        next_pick = 0.0
        for raw in iter(self.proc.stdout.readline, b""):
            got = rows.feed_frame(raw.decode("utf-8", "replace"))
            if not got:
                continue
            ms, mode, pid, app, sc, disp, ftype, sim = got
            try:
                key = (int(pid), (app or "").strip().lower(), sc)
            except ValueError:
                continue
            # 7.8: кадр гри чи згенерований — одразу, з цього ж рядка (FrameType або MsBetweenSimulationStart)
            if sim is not None and key not in self.sim_seen and (FT._num(sim) or 0) > 0:
                self.sim_seen.add(key)
            kind = FT.frame_kind(ftype, sim, key in self.sim_seen)
            now = time.time()
            with self.lock:
                q = self.groups.get(key)
                if q is None:
                    if len(self.groups) > 256:  # стільки ланцюжків показу не буває — старі прибираємо
                        for k in [k for k, v in self.groups.items() if not v or now - v[-1][0] > WINDOW_S]:
                            del self.groups[k]
                    q = self.groups[key] = collections.deque()
                q.append((now, ms, disp, kind))
                while q and now - q[0][0] > WINDOW_S:
                    q.popleft()
                if now >= next_pick:
                    next_pick = now + PICK_EVERY_S
                    self._choose(now)
                if key != self.key:
                    continue
                if mode:
                    self.mode = mode
                    self.modes[mode] += 1
                rec = self.recording  # 6.17: один раз — інтерфейс може вимкнути запис між перевіркою й записом
                if rec is not None and len(rec) < 2_000_000:
                    rec.append((round(now, 4), ms, disp, kind))

    def _choose(self, now: float) -> None:
        own = any(k[0] == self.pid and v and now - v[-1][0] <= 2.0 for k, v in self.groups.items())
        if not own and now - self.started < NO_FRAMES_S:
            return  # перші секунди чекаємо саме гру — не хапаємо кадри сторонньої програми
        key = pick_source(self.groups, self.pid, self.exe, now, self._related if self.game_dir else None)
        if key is not None and key != self.key:
            self.key = key
            self.frames = self.groups[key]
            self.mode = ""

    def _related(self, pid: int) -> bool:
        """Процес із теки гри (чи її підтеки): лаунчер тримає вікно, а малює дочірній процес рендеру."""
        if pid not in self._paths:
            path = (E.process_path(pid) or "").lower()
            self._paths[pid] = bool(path) and (os.path.dirname(path) + os.sep).startswith(self.game_dir + os.sep)
        return self._paths[pid]

    def game_alive(self) -> bool:
        """7.4: чи гра ще працює (PresentMon тепер не завершується разом із грою — стежить за всіма процесами)."""
        if not E.IS_WIN:
            return True
        path = E.process_path(self.pid)
        return bool(path) and (not self.exe or os.path.basename(path).lower() == self.exe)

    @property
    def source(self) -> str:
        """Ім'я процесу, чиї кадри показуємо (якщо це не саме вікно гри)."""
        k = self.key
        return k[1] if k and k[0] != self.pid else ""

    @property
    def error(self) -> str:
        """Чому кадрів немає: PresentMon завершився (з його повідомленням) або не має прав. "" — усе гаразд.
        7.4: PresentMon завершився — це помилка, навіть якщо в черзі ще лишилися старі кадри."""
        rc = self.proc.poll()
        if rc is not None:
            msg = next((x for x in self.err_lines if "error" in x.lower()), None) or \
                (self.err_lines[-1] if self.err_lines else f"exit {rc}")
            if "access" in msg.lower() or "denied" in msg.lower() or not E.is_admin():
                return "admin"
            return msg
        if self.frames:
            return ""
        if not E.is_admin() and time.time() - self.started > NO_FRAMES_S:
            return "admin"
        return ""

    def _trim(self, now: float) -> None:
        # 7.4: черга кадрів чиститься лише з новими кадрами того самого процесу — без них старі кадри лишались
        # і оверлей показував «застиглий» FPS
        while self.frames and now - self.frames[0][0] > WINDOW_S:
            self.frames.popleft()

    def stats(self) -> dict:
        now = time.time()
        with self.lock:
            self._trim(now)
            return window_stats(self.frames, now)

    def series(self, n: int = 240) -> list:
        with self.lock:
            self._trim(time.time())
            return frame_series(list(self.frames)[-n * 2:])[-n:]

    @property
    def alive(self) -> bool:
        return self.proc.poll() is None

    def stop(self) -> None:
        try:
            self.proc.terminate()
            self.proc.wait(timeout=3)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass
        # 7.4: TerminateProcess зупиняє лише PresentMon, а його ETW-сесія реального часу лишається в системі до
        # перезавантаження — закриваємо її тим самим PresentMon, у фоні (як fpstest)
        import fpstest as FT
        threading.Thread(target=FT._end_session, args=(self.pm, self.session), name="OptimaX overlay ETW",
                         daemon=True).start()


class DemoStream:
    """Поза Windows: кадри гри з невеликими фризами для інтерфейсу й тестів."""

    def __init__(self, pm: str = "", pid: int = 0):
        import random
        self.pid = pid
        self.rnd = random.Random(7)
        self.frames = collections.deque()
        self.mode = "Hardware: Independent Flip"
        self.modes = collections.Counter({self.mode: 1})
        self.recording = None
        self.error = ""
        self.source = ""
        self.t = time.time() - WINDOW_S
        self.lock = threading.Lock()
        self._fill()

    def _fill(self) -> None:
        now = time.time()
        base = {"laptop": 9.5, "old": 30.0}.get(E.DEMO, 6.3)
        while self.t < now:
            ms = base * self.rnd.uniform(0.92, 1.1) * (3.2 if self.rnd.random() < 0.004 else 1.0)
            self.t += ms / 1000
            self.frames.append((self.t, ms))
            if self.recording is not None:
                self.recording.append((round(self.t, 4), ms))
        while self.frames and now - self.frames[0][0] > WINDOW_S:
            self.frames.popleft()

    def stats(self) -> dict:
        self._fill()
        return window_stats(self.frames, time.time())

    def series(self, n: int = 240) -> list:
        self._fill()
        return frame_series(list(self.frames)[-n:])

    alive = True

    def game_alive(self) -> bool:
        return True

    def stop(self) -> None:
        pass


# ───────────────────────── яке вікно — гра ─────────────────────────
class _RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


class _MI(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("mon", _RECT), ("work", _RECT), ("flags", ctypes.c_ulong)]


WS_CAPTION = 0x00C00000


def is_fullscreen(rect: tuple, mon: tuple, zoomed: bool, style: int) -> bool:
    """Вікно на весь монітор. Розгорнуте вікно із заголовком (Excel на моніторі без панелі завдань) — не гра."""
    if zoomed and style & WS_CAPTION == WS_CAPTION:
        return False
    return rect[0] <= mon[0] and rect[1] <= mon[1] and rect[2] >= mon[2] and rect[3] >= mon[3]


def foreground() -> dict:
    """{pid, exe, rect: (l, t, r, b), monitor: (l, t, r, b), full: вікно на весь монітор} або {}."""
    if not E.IS_WIN:
        return {}
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = ctypes.c_void_p
    hwnd = u.GetForegroundWindow()
    if not hwnd:
        return {}
    pid = ctypes.c_ulong(0)
    u.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    r = _RECT()
    u.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(r))
    u.MonitorFromWindow.restype = ctypes.c_void_p
    mon = u.MonitorFromWindow(ctypes.c_void_p(hwnd), 2)  # MONITOR_DEFAULTTONEAREST
    mi = _MI()
    mi.cb = ctypes.sizeof(mi)
    u.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi))
    m = mi.mon
    path = E.process_path(pid.value) or ""
    exe = path.replace("/", "\\").rsplit("\\", 1)[-1].lower()
    u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u.IsZoomed.argtypes = [ctypes.c_void_p]
    full = is_fullscreen((r.l, r.t, r.r, r.b), (m.l, m.t, m.r, m.b), bool(u.IsZoomed(hwnd)),
                         u.GetWindowLongW(hwnd, -16))  # GWL_STYLE
    return dict(pid=pid.value, exe=exe, path=path, rect=(r.l, r.t, r.r, r.b), monitor=(m.l, m.t, m.r, m.b), full=full,
                hwnd=hwnd)


GAME_DIRS = ("\\steamapps\\common\\", "\\epic games\\", "\\riot games\\", "\\gog galaxy\\games\\", "\\gog games\\",
             "\\xboxgames\\", "\\ubisoft game launcher\\games\\", "\\ea games\\",
             "\\rockstar games\\", "\\games\\", "\\игры\\", "\\ігри\\")
BIG_WINDOW = 0.45  # віконна гра: вікно займає щонайменше стільки площі монітора


def in_game_dir(path: str) -> bool:
    """7.6: exe лежить у папці ігор (Steam, Epic, Riot, GOG, Xbox, Ubisoft, EA, Battle.net, Rockstar, «Games»)."""
    p = "\\" + (path or "").replace("/", "\\").lower()
    return any(m in p for m in GAME_DIRS)


def big_window(fg: dict) -> bool:
    r, m = fg.get("rect") or (0, 0, 0, 0), fg.get("monitor") or (0, 0, 0, 0)
    w, h = max(0, min(r[2], m[2]) - max(r[0], m[0])), max(0, min(r[3], m[3]) - max(r[1], m[1]))
    area = max(1, (m[2] - m[0]) * (m[3] - m[1]))
    return w * h / area >= BIG_WINDOW


def is_game(fg: dict, known: set, cfg: dict) -> bool:
    """Чи показувати оверлей над цим вікном."""
    exe = (fg or {}).get("exe") or ""
    if not exe:
        return False
    white = {x.lower() for x in cfg.get("white") or []}
    black = {x.lower() for x in cfg.get("black") or []} | NEVER
    if exe in white:
        return True
    if exe in black:
        return False
    if exe in known:
        return True
    if not cfg.get("auto", True):
        return False
    if fg.get("full"):
        return True  # невідома програма на весь монітор — найімовірніше гра
    # 7.6: гра у вікні, якої немає в бібліотеці: велике вікно програми з папки ігор
    return bool(fg.get("path")) and in_game_dir(fg["path"]) and big_window(fg)


def known_games() -> set:
    try:
        import features as F
        import library as LB
        import ntpath
        names = set(LB.known_exes())
        names |= {ntpath.basename(g["path"]).lower() for g in F.CFG["games"] or []}
        names |= set((F.CFG["game_exes"] or {}).get("names") or [])
        names |= {ntpath.basename(v) for v in ((F.CFG["mining"] or {}).get("auto_exes") or {}).values()
                  if isinstance(v, str)}  # 7.8
        return {n.lower() for n in names}
    except Exception:
        return set()


def render_gpu(pid: int) -> str:
    """Яка відеокарта малює гру: драйвер, завантажений процесом (gpuinfo.render_path), -> назва адаптера."""
    try:
        import gpuinfo as GI
        import gpuselect as GS
        path = GI.render_path(GI.process_modules(pid))
        drv = [v for v in (path.get("drivers") or {}) if v != "warp"]
        if len(drv) != 1:
            return ""
        ads = [a for a in GS.adapters(GS.cached_probe() or {}) if a.get("vendor") == drv[0]]
        return ads[0]["name"] if len(ads) == 1 else drv[0].upper()
    except Exception:
        return ""


def overlay_lines(mode: str, st: dict, s: dict, extra: dict) -> list:
    """Рядки оверлея: [(текст, колір: main | dim | warn)]."""
    def n(v, fmt="{:.0f}"):
        return "—" if v is None else fmt.format(v)
    fps = st.get("fps")
    # 7.8: генерація кадрів — «150 FPS · 75 гра (FG)»; без неї — як і раніше, без жодного «FG»
    out = [(tr("v78f.ov_fps_fg", fps=n(fps), game=n(st.get("game_fps"))) if st.get("fg") and
            st.get("game_fps") is not None else f"{n(fps)} FPS", "main")]
    if extra.get("pm_err"):  # 7.4: чому FPS немає (чи чому він більше не оновлюється) — замість мовчазного «—»
        err = extra["pm_err"]
        out.append((tr("ov.err_admin") if err == "admin" else tr("ov.no_pm_short") if err == "nopm"
                    else tr("ov.err_pm", err=err[:60]), "warn"))
    elif fps is None and extra.get("waiting"):
        out.append((tr("ov.waiting"), "dim"))
    if extra.get("source"):
        out.append((tr("ov.source", exe=extra["source"]), "dim"))
    if extra.get("ping"):  # 7.8: пінг до сервера гри (gameserver.overlay_line) — у будь-якому вигляді, якщо ввімкнено
        out.append(extra["ping"])
    if mode == "minimal":
        return out
    out.append((f"1% {n(st.get('low1'))} · 0.1% {n(st.get('low01'))} · {n(st.get('ft'), '{:.1f}')} ms", "dim"))
    cpu_t = s.get("temp") if s.get("temp_src") != "acpi" else None  # теплова зона плати — не процесор
    out.append((f"CPU {n(s.get('util'))}%" + (f" · {n(cpu_t)}°C" if cpu_t is not None else ""), "dim"))
    if s.get("gpu_util") is not None or s.get("gpu_temp") is not None:
        out.append((f"GPU {n(s.get('gpu_util'))}%" + (f" · {n(s.get('gpu_temp'))}°C" if s.get("gpu_temp") is not None
                                                       else ""), "dim"))
    if mode == "extended":
        if s.get("mhz") or s.get("gpu_clock"):
            out.append((f"{n(s.get('mhz'))} / {n(s.get('gpu_clock'))} MHz", "dim"))
        if s.get("vram_used") is not None:
            out.append((f"VRAM {s['vram_used'] / 1024:.1f}/{(s.get('vram_total') or 0) / 1024:.1f} GB", "dim"))
        if s.get("ram_used") is not None:
            out.append((f"RAM {s['ram_used']:.1f}/{s.get('ram_total') or 0:.0f} GB", "dim"))
        if s.get("gpu_power"):
            out.append((f"{s['gpu_power']:.0f} W", "dim"))
        if extra.get("gpu"):
            out.append((extra["gpu"], "dim"))
        if extra.get("mode"):
            out.append((extra["mode"], "warn" if is_exclusive(extra["mode"]) or "composed" in extra["mode"].lower()
                        else "dim"))
    return out


# ───────────────────────── запис сесії ─────────────────────────
def frame_series(frames: list) -> list:
    """7.8: кадри потоку [(час, мс[, на екрані, вид])] -> час кадру для графіка: при генерації — на екрані."""
    import fpstest as FT
    return list(_frames(frames, FT))


def _frames(frames: list, FT):
    """Кадри потоку/запису оверлея -> fpstest.Frames (з генерацією кадрів, якщо вона є)."""
    return FT.build_frames([(x[1], x[2] if len(x) > 2 else None, x[3] if len(x) > 3 else None) for x in frames])


def session_report(frames: list, samples: list, game: str, start: float, procs: dict = None) -> dict:
    """Кадри й датчики сесії -> звіт (fpstest.stats, фризи, «Чому лагає?» з perfdiag). frames — [(час, мс)] або
    (7.8) [(час, мс між Present, мс на екрані, вид кадру)]."""
    import fpstest as FT
    fr = _frames(frames, FT)
    st = FT.stats(fr) or {}
    per_sec = []
    if frames:
        t0 = frames[0][0]
        buckets = collections.defaultdict(int)
        for x in frames:
            buckets[int(x[0] - t0)] += 1
        per_sec = [buckets.get(i, 0) for i in range(int(frames[-1][0] - t0) + 1)]
    spikes = []
    if fr:
        # 7.8: фризи — та сама fpstest.stutter_index, що й у статистиці (раніше тут була своя «2.5 × медіана»)
        pos = fr.pos
        spikes = [round(frames[pos[i] if pos else i][0] - frames[0][0], 2) for i in FT.stutter_index(fr)][:200]
    import perfdiag as PD
    diag = PD.diagnose(samples, st, {}, procs or {})
    return dict(game=game, start=int(start), seconds=st.get("seconds", 0), stats={k: v for k, v in st.items()
                                                                                    if k != "series"},
                fps_series=per_sec, spikes=spikes, sensors=samples[-1800:], procs=procs or {}, diag=diag)


def save_session(rep: dict, frames: list) -> str:
    """JSON зі звітом і CSV з кадрами в %APPDATA%\\OptimaX\\sessions -> шлях до JSON."""
    import secfs as SF
    folder = SESSIONS_DIR or os.path.join(os.path.expanduser("~"), "OptimaX-sessions")
    os.makedirs(folder, exist_ok=True)
    if SF.is_reparse(folder) or SF.is_reparse(E.DATA_DIR):
        # 7.9 (аудит): папка в %APPDATA% — посилання на її місці вело б запис з правами адміністратора куди завгодно
        raise OSError(f"{folder}: reparse point")
    stem = os.path.join(folder, time.strftime("%Y%m%d-%H%M%S", time.localtime(rep.get("start") or time.time())) +
                        "-" + (rep.get("game") or "game").replace(".exe", ""))
    with SF.remove_then_create(stem + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        # 7.8: + проміжок на екрані й вид кадру (app / gen) — порожньо, якщо PresentMon їх не дає
        w.writerow(["time_s", "frametime_ms", "display_ms", "frame"])

        def r3(v):
            return "" if v is None else round(v, 3)
        t0 = frames[0][0] if frames else 0
        for x in frames:
            w.writerow([round(x[0] - t0, 4), r3(x[1]), r3(x[2] if len(x) > 2 else None), (x[3] if len(x) > 3 else
                                                                                         None) or ""])
    with SF.remove_then_create(stem + ".json", "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False)
    return stem + ".json"


def self_cpu_percent(prev: tuple = None) -> tuple:
    """Частка процесора самого OptimaX між двома викликами -> (відсоток або None, стан для наступного виклику)."""
    import monitor as M
    t = time.perf_counter()
    cur = M._proc_time(os.getpid()) if E.IS_WIN else None
    if cur is None or not prev:
        return None, (t, cur)
    dt = (t - prev[0]) * 1e7 * M.cpu_count()
    return (round(100 * (cur - prev[1]) / dt, 2) if dt > 0 and prev[1] is not None else None), (t, cur)
