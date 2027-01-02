"""
OptimaX — вікно FPS-оверлея і його керування (Qt). Логіка кадрів, визначення гри й звіт сесії — overlay.py.

OverlayController живе, поки працює програма: раз на 250 мс дивиться, яке вікно на передньому плані; якщо це гра —
запускає PresentMon для її процесу, датчики раз на секунду, показує оверлей на моніторі гри; гра закрилася чи пішла
з переднього плану — ховає. Гарячі клавіші — окремий набір (hotkeys.Listener з власною таблицею): показати/сховати і
почати/зупинити запис сесії.
"""
from __future__ import annotations

import ctypes
import threading
import time

from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, QObject, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QFont, QGuiApplication
from PyQt6.QtWidgets import QWidget

import engine as E
import features as F
import overlay as OV
from i18n import tr
from ui_kit import LOG, even_spacing

COLORS = {"main": QColor("#FFFFFF"), "dim": QColor("#C9D1E3"), "warn": QColor("#FFC24D")}
WS_EX = 0x00080000 | 0x00000020 | 0x00000008 | 0x00000080 | 0x08000000  # LAYERED|TRANSPARENT|TOPMOST|TOOLWINDOW|NOACTIVATE


def _drop_orphans() -> None:
    try:
        import fpstest as FT
        OV.cleanup_orphans(FT.find_presentmon())
    except Exception as e:  # noqa: BLE001 — прибирання не заважає оверлею, але й не мовчить
        LOG.write(tr("e.err", err=f"overlay: {type(e).__name__}: {e}"))


class FlipBreaker(QWidget):
    """7.7: вікно 2×2 пікселі поверх повноекранної гри на майнінговій карті (mining.flip_target): майже прозоре,
    пропускає кліки, не активується й не видно в Alt+Tab. Сам факт вікна поверх гри вимикає прямий режим виводу
    (Independent Flip), у якому гра впирається в 60 FPS."""

    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.resize(2, 2)
        self.mon = None
        self.styled = False

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 2))  # не 0: повністю прозоре вікно Windows може не рахувати
        p.end()

    def place(self, mon) -> None:
        """Показати в правому нижньому куті монітора mon (фізичні пікселі, як їх дає GetMonitorInfo) і поставити
        нагору. Викликається щотакту, поки гра на екрані."""
        if not self.isVisible():
            self.show()
        self.mon = mon
        if not E.IS_WIN:
            return
        try:
            u = ctypes.windll.user32
            hwnd = int(self.winId())
            if not self.styled:
                get, set_ = u.GetWindowLongPtrW, u.SetWindowLongPtrW
                get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
                set_.restype, set_.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
                set_(hwnd, -20, get(hwnd, -20) | WS_EX)  # GWL_EXSTYLE
                self.styled = True
            u.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
            # HWND_TOPMOST, фізичні координати (Qt рахує в логічних — при масштабі 125 % кут з'їхав би),
            # SWP_NOACTIVATE | SWP_SHOWWINDOW
            if not u.SetWindowPos(hwnd, ctypes.c_void_p(-1), mon[2] - 2, mon[3] - 2, 2, 2, 0x0010 | 0x0040):
                self._fail(f"SetWindowPos {ctypes.GetLastError()}")
        except Exception as e:  # noqa: BLE001 — не мовчки: без вікна над грою ліміт 60 FPS повертається
            self._fail(f"{type(e).__name__}: {e}")

    def _fail(self, what: str) -> None:
        if not getattr(self, "_warned", False):  # раз за запуск, а не щотакту
            self._warned = True
            LOG.write(f"  flip: {what}"[:200])

    def drop(self) -> None:
        self.mon = None
        self.hide()


class OverlayWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.lines = []
        self.graph = []
        self.rec = False
        self.scale = 1.0
        self.opacity = 0.85
        self.styled = False
        self.anchor = None  # (ширина, висота) -> (x, y) для вибраного кута екрана

    def apply_styles(self) -> None:
        """Стилі Windows поверх прапорців Qt: пропускати кліки, не активуватися, не бути в Alt+Tab."""
        if not E.IS_WIN or self.styled:
            return
        try:
            u = ctypes.windll.user32
            hwnd = int(self.winId())
            get, set_ = u.GetWindowLongPtrW, u.SetWindowLongPtrW
            get.restype, get.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int]
            set_.restype, set_.argtypes = ctypes.c_ssize_t, [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            set_(hwnd, -20, get(hwnd, -20) | WS_EX)  # GWL_EXSTYLE
            self.styled = True
        except Exception:
            pass

    def keep_on_top(self) -> None:
        if not E.IS_WIN:
            return
        try:
            u = ctypes.windll.user32
            u.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
            # HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
            u.SetWindowPos(int(self.winId()), ctypes.c_void_p(-1), 0, 0, 0, 0, 0x0002 | 0x0001 | 0x0010)
        except Exception:
            pass

    def set_content(self, lines: list, graph: list, rec: bool) -> None:
        self.lines, self.graph, self.rec = lines, graph, rec
        fm_h = int(19 * self.scale)
        w = int(250 * self.scale)
        h = int(12 * self.scale) * 2 + fm_h * len(lines) + (int(46 * self.scale) if graph else 0)
        if (self.width(), self.height()) != (w, h):
            self.resize(w, h)
            if self.anchor:  # 7.4: у нижніх кутах вікно росте вгору, а не з'їжджає за край екрана
                self.move(*self.anchor(w, h))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(8, 10, 18, int(200 * self.opacity)))
        p.drawRoundedRect(r, 9 * self.scale, 9 * self.scale)
        pad = 10 * self.scale
        y = pad
        for i, (text, kind) in enumerate(self.lines):
            f = even_spacing(QFont("Segoe UI"))
            f.setPixelSize(int((17 if i == 0 else 12) * self.scale))
            if i == 0:
                f.setWeight(QFont.Weight.Bold)
            p.setFont(f)
            p.setPen(COLORS.get(kind, COLORS["dim"]))
            h = 19 * self.scale
            box = QRectF(pad, y, r.width() - 2 * pad - (14 * self.scale if i == 0 and self.rec else 0), h)
            # 7.4: оверлей фіксованої ширини — довгий рядок скорочуємо «…», а не обрізаємо посеред слова
            text = p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, int(box.width()))
            p.drawText(box, int(Qt.AlignmentFlag.AlignVCenter), text)
            y += h
        if self.rec:
            p.setBrush(QColor("#FF4D5E"))
            p.drawEllipse(QPointF(r.width() - pad - 4, pad + 9 * self.scale), 4 * self.scale, 4 * self.scale)
        if self.graph:
            gh = 38 * self.scale
            gr = QRectF(pad, y + 4 * self.scale, r.width() - 2 * pad, gh)
            vals = self.graph
            hi = max(max(vals), 1.0)
            path = QPainterPath()
            for i, v in enumerate(vals):
                pt = QPointF(gr.left() + gr.width() * i / max(1, len(vals) - 1), gr.bottom() - gr.height() * v / hi)
                path.moveTo(pt) if i == 0 else path.lineTo(pt)
            p.setPen(QPen(QColor("#7AA2FF"), 1.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        p.end()


class OverlayController(QObject):
    hotkey = pyqtSignal(str)
    notify = pyqtSignal(str, str)

    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.win = None
        self.stream = None
        self.game = {}
        self.sensors = None
        self.slog = None  # 7.10: «Чому був фриз» (stutters.Log)
        self.last_s = {}
        self.next_sensor = 0.0
        self.seen_since = 0.0
        self.mode_before = ""
        self.flip_warned = set()
        self.excl_warned = set()
        self.rec = None  # {t0, frames, samples, recorder}
        self.gpu_name = ""
        self.cpu_state = None
        self.cpu_self = None
        self.hk = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.hotkey.connect(self._hotkey)
        self.notify.connect(lambda text, kind: self.main.toast(text, kind))
        self.known = set()
        self.known_ts = 0.0
        self.restarts = 0
        self.away_since = 0.0
        self.tick_err = ""

    @property
    def cfg(self) -> dict:
        return dict(F.CFG["overlay"] or {})

    def set_enabled(self, on: bool, hint: bool = True) -> list:
        c = self.cfg
        c["enabled"] = on
        F.CFG["overlay"] = c
        if on:
            self.timer.start(OV.UPDATE_MS)
            if hint and OV.fso_hint(E.JOURNAL.has(OV.FSO_ID)):  # 7.8: сам нічого не відкочуємо — лише кажемо, що й де
                self.notify.emit(tr("v78g.ov_fso"), "warn")
            return self.start_hotkeys()
        self.timer.stop()
        self.hide()
        self.stop_hotkeys()
        return []

    def start(self) -> None:
        if E.IS_WIN:  # 7.9 (аудит): сесії ETW, що лишилися після аварійного завершення
            threading.Thread(target=_drop_orphans, name="OptimaX overlay orphans", daemon=True).start()
        if self.cfg.get("enabled"):
            self.set_enabled(True, hint=False)  # 7.8: підказку про FSO — коли вмикає користувач (і в грі)

    # ── гарячі клавіші ──
    def hotkey_table(self) -> dict:
        i = int(self.cfg.get("hotkey") or 0) % len(OV.HOTKEY_PRESETS)
        t1, m1, v1, t2, m2, v2 = OV.HOTKEY_PRESETS[i]
        return {11: ("overlay", m1, v1, t1), 12: ("overlay_rec", m2, v2, t2)}

    def start_hotkeys(self) -> list:
        import hotkeys as HK
        self.stop_hotkeys()
        self.hk = HK.Listener(self.hotkey.emit, self.hotkey_table())
        busy = self.hk.start()
        if busy:
            self.notify.emit(tr("ov.hk_busy", keys=", ".join(t for a, _m, _v, t in self.hotkey_table().values()
                                                               if a in busy)), "warn")
        return busy

    def stop_hotkeys(self) -> None:
        if self.hk:
            self.hk.stop()
            self.hk = None

    def _ac_strict(self, game: dict) -> bool:
        """7.8: чи захищає гру суворий античит (anticheat.py) — один раз на процес гри."""
        pid = game.get("pid")
        got = getattr(self, "_ac_seen", None)
        if not got or got[0] != pid:
            import anticheat as AC
            got = self._ac_seen = (pid, bool(AC.for_exe(game.get("path") or game.get("exe") or "")))
        return got[1]

    def _hotkey(self, action: str) -> None:
        if action == "overlay":
            c = self.cfg
            c["hidden"] = not c.get("hidden")
            F.CFG["overlay"] = c
            if c["hidden"]:
                self.hide(keep_stream=True)
        elif action == "overlay_rec":
            self.toggle_record()

    # ── цикл ──
    def tick(self) -> None:
        # 7.6: помилка в одному такті (датчик, PresentMon, вікно) не зупиняє оверлей назавжди — пишемо в журнал один раз
        try:
            self._tick()
        except Exception as e:  # noqa: BLE001
            msg = f"{type(e).__name__}: {e}"
            if msg != self.tick_err:
                self.tick_err = msg
                LOG.write(tr("e.err", err=f"overlay: {msg}"))

    def _tick(self) -> None:
        c = self.cfg
        if OV.PAUSED.is_set():  # іде замір FPS (fpstest): оверлей не має на нього впливати
            if self.win and self.win.isVisible():
                self.win.hide()
            return
        if time.time() - self.known_ts > 60:
            self.known, self.known_ts = OV.known_games(), time.time()
        fg = OV.foreground() if E.IS_WIN else (self.game or {})
        game = fg if fg and OV.is_game(fg, self.known, c) else {}
        if game and F.CFG["ac_cautious_overlay"] is True and self._ac_strict(game):
            game = {}  # 7.8: користувач попросив не показувати оверлей над іграми із суворим античитом
        if self.rec is not None and self.stream and not self.stream.game_alive():
            # 7.4: гру закрили — запис сесії зупиняємо й зберігаємо (PresentMon тепер не завершується разом із грою)
            self.toggle_record()
        if not game:
            if self.game and fg and fg.get("pid") == self.game.get("pid"):
                return  # те саме вікно гри на мить не на весь екран (зміна роздільності) — нічого не міняємо
            if self.game:
                # 7.6: гра пішла з переднього плану (Alt+Tab, інша програма) — ховаємо лише вікно.
                # PresentMon і датчики працюють далі, поки гра жива: після повернення FPS видно одразу, а не через
                # перезапуск і кілька секунд «—»
                if self.win and self.win.isVisible():
                    self.win.hide()
                self.away_since = self.away_since or time.time()
                alive = bool(self.stream) and self.stream.game_alive()
                if self.rec is None and (not alive or time.time() - self.away_since > OV.AWAY_KEEP_S):
                    self.hide()
            return
        self.away_since = 0.0
        if game.get("pid") != self.game.get("pid"):
            if self.rec is not None:  # 7.4: запущено іншу гру — спершу зберегти сесію першої, а не загубити її
                self.toggle_record()
            self.switch(game)
        self._revive()
        if time.time() >= self.next_sensor:
            self.next_sensor = time.time() + OV.SENSOR_S
            self.last_s = self.sensors.sample(1.0) if self.sensors else {}
            if self.sensors:
                # 7.1.1: Sensors.sample() дописує кожен замір у samples, а оверлей їх не читає — за довгу гру список
                # ріс без меж; лишаємо останню хвилину
                del self.sensors.samples[:-60]
            if self.slog and self.stream:
                with self.stream.lock:
                    frames = list(self.stream.frames)
                self.slog.tick(frames, self.last_s)
            if self.rec is not None:
                self.rec["samples"].append(dict(self.last_s, t=round(time.time() - self.rec["t0"], 1)))
                # 6.17: запис фону — раз на PM.INTERVAL (2 с), як вважає procmon.analyze; щосекундні заміри
                # подвоювали час і обсяг диска в сесії
                if self.rec.get("recorder") and time.time() >= self.rec.get("next_pm", 0.0):
                    import procmon as PM
                    self.rec["next_pm"] = time.time() + PM.INTERVAL
                    self.rec["recorder"].sample()
            pct, self.cpu_state = OV.self_cpu_percent(self.cpu_state)
            if pct is not None:
                self.cpu_self = pct
        st = self.stream.stats() if self.stream else {}
        mode = self.stream.mode if self.stream else ""
        if not self.win or not self.win.isVisible():
            if mode and not self.mode_before:
                self.mode_before = mode
            if time.time() - self.seen_since < OV.SHOW_DELAY_S or c.get("hidden"):
                return
            self.show_on(game)
        elif self.mode_before and mode and OV.flip_downgrade(self.mode_before, mode) and \
                game["exe"] not in self.flip_warned:
            self.flip_warned.add(game["exe"])
            self.notify.emit(tr("ov.flip", game=game["exe"]), "warn")
        if mode and OV.is_exclusive(mode) and game["exe"] not in self.excl_warned:
            self.excl_warned.add(game["exe"])
            # 7.8: монопольний режим через вимкнену FSO — підказка, де її повернути
            fso = OV.fso_hint(E.JOURNAL.has(OV.FSO_ID), mode)
            self.notify.emit(tr("v78g.ov_fso_game", game=game["exe"]) if fso else tr("ov.exclusive", game=game["exe"]),
                             "warn")
        if not self.gpu_name and E.IS_WIN and time.time() - self.seen_since > 8:
            # 7.9 (аудит): перелік бібліотек процесу гри із суворим античитом не знімаємо (обережний режим)
            self.gpu_name = ("" if self._ac_strict(game) else OV.render_gpu(game["pid"])) or " "
            if self.sensors and self.gpu_name.strip():
                self.sensors.use_gpu(self.gpu_name.strip())
        extra = dict(gpu=self.gpu_name.strip(), mode=mode)
        if self.stream:  # 7.4: чому FPS немає / чиї кадри показуємо
            extra.update(pm_err=self.stream.error, source=self.stream.source,
                         waiting=time.time() - self.seen_since < OV.NO_FRAMES_S + 1)
        elif E.IS_WIN:
            extra["pm_err"] = "nopm"
        if c.get("ping"):  # 7.8: пінг до сервера гри; пошук сервера й пінг — у власному потоці gameserver
            import gameserver as GS
            GS.WATCH.ensure(game.get("exe", ""), game.get("pid", 0), prefer=True)
            extra["ping"] = GS.overlay_line(GS.WATCH.status(game.get("exe", "")))
        lines = OV.overlay_lines(c.get("mode", "standard"), st, self.last_s, extra)
        graph = self.stream.series(160) if (self.stream and c.get("mode") == "extended") else []
        self.win.set_content(lines, graph, self.rec is not None)
        self.win.keep_on_top()

    def _revive(self) -> None:
        """7.4: PresentMon завершився посеред гри — запустити знову (не частіше ніж раз на 10 с, до 3 разів на гру);
        запис сесії переходить у новий потік."""
        s = self.stream
        if not isinstance(s, OV.Stream) or s.alive or self.restarts >= 3 or time.time() - s.started < 10:
            return
        self.restarts += 1
        try:
            new = OV.Stream(s.pm, s.pid, s.exe)
        except OSError as e:
            LOG.write(tr("e.err", err=e))
            return
        with s.lock:
            rec, s.recording = s.recording, None
        new.recording = rec
        s.stop()
        self.stream = new

    def switch(self, game: dict) -> None:
        self.hide()
        self.game = game
        self.restarts = 0
        self.seen_since = time.time()
        self.mode_before = ""
        self.gpu_name = ""
        import fpstest as FT
        import hwtests as HT
        pm = FT.find_presentmon() if E.IS_WIN else ""
        try:
            self.stream = OV.Stream(pm, game["pid"], game.get("exe", "")) if pm else \
                (OV.DemoStream() if not E.IS_WIN else None)
        except OSError as e:
            LOG.write(tr("e.err", err=e))
            self.stream = None
        if E.IS_WIN and not pm and "pm" not in self.excl_warned:
            self.excl_warned.add("pm")
            self.notify.emit(tr("ov.no_pm"), "warn")
        self.sensors = HT.Sensors(self.main.hw or {}, gpu=True, disk=True)
        import stutters as ST
        self.slog = ST.Log(game.get("exe", "")) if self.stream else None

    def show_on(self, game: dict) -> None:
        c = self.cfg
        if self.win is None:
            self.win = OverlayWindow()
        self.win.scale = max(0.6, min(2.0, (c.get("size") or 100) / 100))
        self.win.opacity = max(0.2, min(1.0, (c.get("opacity") or 85) / 100))
        geo = self._screen_geo(game.get("monitor"))
        margin = int(14 * self.win.scale)
        corner = c.get("corner", "tl")

        def anchor(w, h):
            x = geo.left() + margin if corner in ("tl", "bl") else geo.right() - w - margin
            y = geo.top() + margin if corner in ("tl", "tr") else geo.bottom() - h - margin
            return x, y
        self.win.anchor = anchor
        self.win.set_content(OV.overlay_lines(c.get("mode", "standard"), {}, {}, {}), [], False)
        self.win.move(*anchor(self.win.width(), self.win.height()))
        self.win.show()
        self.win.apply_styles()

    @staticmethod
    def _screen_geo(mon):
        screens = QGuiApplication.screens()
        if mon:
            cx, cy = (mon[0] + mon[2]) // 2, (mon[1] + mon[3]) // 2
            for s in screens:
                g = s.geometry()
                dpr = s.devicePixelRatio()
                if g.left() <= cx < g.left() + g.width() * dpr and g.top() <= cy < g.top() + g.height() * dpr:
                    return g
        return (QGuiApplication.primaryScreen() or screens[0]).geometry()

    def hide(self, keep_stream: bool = False) -> None:
        if self.win:
            self.win.hide()
        if not keep_stream and self.rec is not None:
            # 7.8 (аудит): оверлей вимкнули, гра закрилась чи змінилась посеред запису — зберегти записане (раніше потік
            # кадрів зупинявся разом із записом, а procmon-рекордер лишався відкритим)
            self.toggle_record()
        if not keep_stream:
            if self.slog:
                self.slog.save()
            self.slog = None
            if self.stream:
                self.stream.stop()
            self.stream = None
            if self.sensors:
                self.sensors.close()
            self.sensors = None
            self.game = {}

    # ── запис сесії ──
    def toggle_record(self, wait: bool = False) -> None:
        """wait — зберегти тут же (закриття OptimaX: фоновий потік обірвався б посеред запису CSV)."""
        import procmon as PM
        if self.rec is None:
            if not self.stream:
                self.notify.emit(tr("ov.rec_no_game"), "warn")
                return
            self.rec = dict(t0=time.time(), samples=[], game=self.game.get("exe", ""),
                            recorder=PM.Recorder(self.game.get("exe", ""), manual=True))
            with self.stream.lock:  # 6.17: потік кадрів читає recording під цим же замком
                self.stream.recording = []
            self.rec["next_pm"] = 0.0
            self.notify.emit(tr("ov.rec_on"), "ok")
            return
        rec, self.rec = self.rec, None
        frames = []
        if self.stream:
            with self.stream.lock:
                frames = list(self.stream.recording or [])
                self.stream.recording = None
        if len(frames) < 30:
            if rec.get("recorder"):
                rec["recorder"].close()
            self.notify.emit(tr("ov.rec_short"), "warn")
            return

        def work():
            # 7.5.1: підсумок і CSV з кожним кадром — у фоні: після кількагодинної гри це мільйони кадрів, і в потоці
            # інтерфейсу OptimaX (разом з оверлеєм) на кілька секунд «не відповідав»
            try:
                procs = rec["recorder"].finish(PM.per_second(frames, rec["recorder"].t0)) if rec.get("recorder") else {}
                rep = OV.session_report(frames, rec["samples"], rec["game"], rec["t0"], procs)
                path = OV.save_session(rep, frames)
                sess = list(F.CFG["overlay_sessions"] or [])
                sess.append(dict(path=path, game=rec["game"], ts=int(rec["t0"]), stats=rep["stats"],
                                 diag=[d["key"] for d in rep["diag"]]))
                F.CFG["overlay_sessions"] = sess[-30:]
                PM.save_session(F.CFG, procs)
                self.notify.emit(tr("ov.rec_saved", fps=rep["stats"].get("avg", 0), low=rep["stats"].get("low1", 0)),
                                 "ok")
            except Exception as e:  # noqa: BLE001
                LOG.write(tr("e.err", err=f"{type(e).__name__}: {e}"))
                # 7.9 (аудит): запис утрачено — людина чекає на «збережено» і має про це знати
                self.notify.emit(tr("toast.failed", what=tr("ov.sessions")), "bad")
        if wait:
            work()
            return
        threading.Thread(target=work, name="overlay-session", daemon=True).start()

    def shutdown(self) -> None:
        self.timer.stop()
        if self.rec is not None:  # аудит: запис, що йде під час закриття, — дописати до кінця, а не обірвати
            self.toggle_record(wait=True)
        self.hide()
        self.stop_hotkeys()
