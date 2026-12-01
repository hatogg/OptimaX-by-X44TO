"""
OptimaX — Hardware Center, розділ «Миша». Логіка — у mousetools.py; тут інтерфейс: тест частоти опитування (Raw Input
через фільтр нативних подій Qt, у демо — імітований потік), налаштування вказівника Windows із рекомендацією для ігор
і перерахунок чутливості між іграми. Змінюється система лише твіком disable_mouse_accel через журнал відкату.
"""
from __future__ import annotations

import time

from PyQt6.QtCore import Qt, QTimer, QAbstractNativeEventFilter, QCoreApplication, QRectF, QPointF
from PyQt6.QtGui import QDoubleValidator, QPainter, QPen, QColor, QPainterPath
from PyQt6.QtWidgets import (QDialog, QGridLayout, QSpinBox, QComboBox, QLineEdit, QWidget, QFrame,
                             QStackedWidget)

import engine as E
import secfs as SF
import mousetools as MT
import mice as MC
from i18n import tr
from ui_kit import (T, label, button, vbox, hbox, badge, style_badge, Ask, Ring, clear_layout, dot, FlowLayout,
                    LOG)


# ───────────────────────── тест частоти опитування ─────────────────────────
class _RawFilter(QAbstractNativeEventFilter):
    """WM_INPUT з черги повідомлень Qt → RawMouse. Помилку не ховаємо: її покаже результат тесту."""

    def __init__(self, raw: MT.RawMouse):
        super().__init__()
        import ctypes.wintypes as W
        self.raw = raw
        self.MSG = W.MSG

    def nativeEventFilter(self, event_type, message):
        try:
            if bytes(event_type) == b"windows_generic_MSG" and message:
                m = self.MSG.from_address(int(message))
                if m.message == MT.WM_INPUT:
                    self.raw.on_input(m.lParam or 0)
        except Exception as e:  # виняток у віртуальному методі Qt закрив би програму — записуємо в результат
            self.raw.error = self.raw.error or f"{type(e).__name__}: {e}"
        return False, 0


class PollDialog(QDialog):
    """Тест триває SECONDS від першого руху; далі — статистика mousetools.poll_stats()."""

    SECONDS = 5.0
    MAX_WAIT = 30.0  # без руху довше — завершити з чесним «замало подій»
    SPEED = 1.0  # демо: прискорення віртуального часу (тести інтерфейсу)

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("mouse.poll.dlg"))
        self.setModal(True)
        self.setMinimumSize(520, 280)
        v = vbox(self, (24, 22, 24, 18), 12)
        v.addWidget(label(tr("mouse.poll.dlg"), "h2"))
        v.addWidget(label(tr("mouse.poll.hint", s=int(self.SECONDS)), "sub", wrap=True))
        self.state = label(tr("mouse.poll.wait"), "h3")
        v.addWidget(self.state, 1)
        h = hbox(spacing=8)
        h.addStretch()
        h.addWidget(button(tr("mouse.poll.stop"), "primary", self.accept))
        v.addLayout(h)
        self.demo = not E.IS_WIN
        self.res = None
        self.opened = time.perf_counter()
        self.t0 = None
        self.raw = None
        self.flt = None
        self.times = []
        if self.demo:
            self.stream = MT.demo_stream(MT.demo_rate(), self.SECONDS + 0.5)
            self.t0 = self.opened
        else:
            self.raw = MT.RawMouse()
            if self.raw.start(int(self.winId())):
                self.flt = _RawFilter(self.raw)
                QCoreApplication.instance().installNativeEventFilter(self.flt)
        self.timer = QTimer(self)
        self.timer.setInterval(100)  # лише підпис; події рахує фільтр — частіше оновлювати нема чого
        self.timer.timeout.connect(self._tick)
        self.timer.start()

    def _elapsed(self) -> float:
        return (time.perf_counter() - self.t0) * (self.SPEED if self.demo else 1.0) if self.t0 else 0.0

    def _tick(self) -> None:
        if self.res is not None:
            return
        if self.demo:
            self._feed_demo()
            n = len(self.times)
        else:
            if self.raw.error and not self.raw.registered:
                self.accept()
                return
            n = self.raw.count()
            if n and self.t0 is None:
                self.t0 = time.perf_counter()
        if self.t0 is None:
            if time.perf_counter() - self.opened > self.MAX_WAIT:
                self.accept()
            return
        left = self.SECONDS - self._elapsed()
        self.state.setText(tr("mouse.poll.live", n=n, s=max(0, round(left, 1))))
        if left <= 0:
            self.accept()

    def finish(self) -> dict:
        """Зупинити збір і порахувати (повторний виклик повертає той самий результат)."""
        if self.res is not None:
            return self.res
        self.timer.stop()
        if self.demo:
            self._feed_demo()
            self.res = dict(MT.poll_stats(self.times), demo=True, devices=1)
            return self.res
        if self.flt is not None:
            QCoreApplication.instance().removeNativeEventFilter(self.flt)
            self.flt = None
        self.raw.stop()
        if not self.raw.devices and self.raw.error:
            self.res = {"ok": False, "reason": "noraw", "error": self.raw.error}
        elif not self.raw.devices and self.raw.absolute:
            self.res = {"ok": False, "reason": "absolute"}
        else:
            self.res = dict(MT.poll_stats(self.raw.main_stream()), devices=len(self.raw.devices),
                            error=self.raw.error)  # збій розбору частини подій — показати поруч із цифрою
        return self.res

    def _feed_demo(self) -> None:
        el = self._elapsed()
        self.times = [t for t in self.stream if t <= el]

    def done(self, r):
        self.finish()  # Esc / закриття вікна: реєстрацію Raw Input знімаємо завжди
        super().done(r)


def run_poll(page) -> None:
    dlg = PollDialog(page)
    dlg.exec()
    show_poll(page, dlg.finish())


def show_poll(page, res: dict) -> None:
    ms = page.ms
    ms["poll"] = res
    if ms.get("devices"):
        show_devices(page)  # 7.4: виміряна частота — і в картці миші, якщо пристрій її не повідомляє
    clear_layout(ms["poll_notes"])
    ms["poll_btn"].setText(tr("mouse.poll.again"))
    notes = []
    if res.get("ok"):
        ms["poll_hz"].setText(tr("mouse.poll.hz", hz=res["median_hz"]))
        style_badge(ms["poll_badge"], tr("mouse.poll.nearest", hz=res["nearest"]),
                    "warn" if res.get("low") or res["stability"] < 70 else "ok")
        ms["poll_badge"].show()
        ms["poll_ring"].set_value(res["stability"] / 100.0, T["acc"])
        ms["poll_ring"].show()
        rows = [(tr("mouse.poll.median"), tr("mouse.poll.hz", hz=res["median_hz"])),
                (tr("mouse.poll.avg"), tr("mouse.poll.hz", hz=res["avg_hz"])),
                (tr("mouse.poll.stability"), tr("mouse.poll.stability_v", p=res["stability"])),
                (tr("mouse.poll.events"), str(res["events"])),
                (tr("mouse.poll.active"), tr("mouse.poll.active_v", s=round(res["active_s"], 1))),
                (tr("mouse.poll.devices"), str(res.get("devices") or 1))]
        if res.get("low"):
            notes.append(("warn", tr("mouse.poll.low", hz=res["nearest"])))
        if res["stability"] < 70:
            notes.append(("warn", tr("mouse.poll.unstable")))
        if res["nearest"] >= 4000:
            notes.append(("sub", tr("mouse.poll.high")))
        if res.get("error"):
            notes.append(("warn", tr("mouse.poll.noraw", err=res["error"])))
    else:
        ms["poll_hz"].setText("—")
        ms["poll_badge"].hide()
        ms["poll_ring"].hide()
        rows = []
        if res.get("reason") == "noraw":
            notes.append(("bad", tr("mouse.poll.noraw", err=res.get("error") or "?")))
        elif res.get("reason") == "absolute":
            notes.append(("warn", tr("mouse.poll.absolute")))
        else:
            notes.append(("warn", tr("mouse.poll.few", n=res.get("events", 0),
                                     s=round(res.get("active_s") or 0, 1))))
    if res.get("demo"):
        notes.append(("sub", tr("mouse.poll.demo")))
    _kv(ms["poll_kv"], rows)
    for kind, text in notes:
        r = hbox(spacing=8)
        r.addWidget(dot(T[kind]), 0, Qt.AlignmentFlag.AlignTop)
        r.addWidget(label(text, "desc", wrap=True), 1)
        ms["poll_notes"].addLayout(r)


def _kv(grid: QGridLayout, rows) -> None:
    for i in range(grid.count()):
        w = grid.itemAt(i).widget()
        if w is not None:
            w.hide()  # deleteLater спрацює лише в циклі подій — старі рядки не мають просвічувати до того
    clear_layout(grid)
    for i, (k, v) in enumerate(rows):
        r, c = divmod(i, 2)
        grid.addWidget(label(k, "muted"), r, c * 2)
        grid.addWidget(label(v, "rowTitle"), r, c * 2 + 1)


# ───────────────────────── налаштування Windows ─────────────────────────
def sync_settings(page) -> None:
    ms = page.ms
    s = MT.read_settings()
    ms["settings"] = s
    if s["speed"]:
        sp = tr("mouse.win.speed_v", v=s["speed"], n=s["notch"], m=f"{s['mult']:.2f}")
    else:
        sp = tr("hwc.na")
    if s["accel"] is None:
        ac = tr("hwc.na")
    elif s["accel"]:
        ac = tr("mouse.win.accel_on", s=s["mouse_speed"], a=s["t1"] if s["t1"] is not None else "?",
                b=s["t2"] if s["t2"] is not None else "?")
    else:
        ac = tr("mouse.win.accel_off")
    ms["speed_v"].setText(sp)
    ms["accel_v"].setText(ac)
    style_badge(ms["speed_b"], tr("mouse.win.ok" if s["speed_ok"] else "mouse.win.differs"),
                "ok" if s["speed_ok"] else "warn")
    style_badge(ms["accel_b"], tr("mouse.win.ok" if s["accel_ok"] else "mouse.win.differs"),
                "ok" if s["accel_ok"] else "warn")
    applied = E.JOURNAL.has(MT.ACCEL_TWEAK)
    ms["applied"].setVisible(applied)
    ms["undo_btn"].setVisible(applied)
    ms["apply_btn"].setEnabled(not s["ok"])


def apply_rec(page) -> None:
    t = E.BY_ID[MT.ACCEL_TWEAK]
    if not Ask.ask(page, t.title, tr("mouse.win.apply_q"), tr("btn.apply")):
        return
    hw = page.main.hw or {}
    page.main.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw),
                        busy=page.ms["apply_btn"], on_done=lambda _r: sync_settings(page))


def undo_rec(page) -> None:
    t = E.BY_ID[MT.ACCEL_TWEAK]
    page.main.run_quick(t.title, lambda log, p: E.undo_or_default(t, log), busy=page.ms["undo_btn"],
                        on_done=lambda _r: sync_settings(page), ok_msg=tr("toast.off", what=t.title))


# ───────────────────────── перерахунок чутливості ─────────────────────────
def fmt_sens(x: float) -> str:
    return f"{x:.3f}".rstrip("0").rstrip(".") if x else "0"


def _float(text: str) -> float:
    try:
        return float(text.replace(",", ".").strip())
    except ValueError:
        return 0.0


def update_conv(page) -> None:
    ms = page.ms
    dpi = ms["dpi"].value()
    sens = _float(ms["sens"].text())
    src, dst = ms["from"].currentData(), ms["to"].currentData()
    if dpi <= 0 or sens <= 0 or not src or not dst:
        ms["conv_out"].setText(tr("mouse.conv.bad"))
        _kv(ms["conv_kv"], [])
        return
    r = MT.convert(dpi, sens, src, dst)
    ms["conv_out"].setText(tr("mouse.conv.result", s=fmt_sens(r["sens"])))
    _kv(ms["conv_kv"], [(tr("mouse.conv.cm"), f"{r['cm360']:.1f}"), (tr("mouse.conv.in"), f"{r['in360']:.1f}"),
                        (tr("mouse.conv.edpi", game=MT.GAMES[src][0]), f"{r['edpi']:g}"),
                        (tr("mouse.conv.edpi", game=MT.GAMES[dst][0]), f"{r['dst_edpi']:.0f}")])
    ms["conv"] = r


def _grid() -> QGridLayout:
    g = QGridLayout()
    g.setContentsMargins(14, 4, 14, 6)
    g.setHorizontalSpacing(18)
    g.setVerticalSpacing(6)
    for c in (1, 3):
        g.setColumnStretch(c, 1)
    return g


# ───────────────────────── розділ ─────────────────────────
# ───────────────────────── підключені миші (7.4) ─────────────────────────
class MouseGlyph(QWidget):
    """Власний малюнок миші (не фото виробника): корпус, колесо, позначка акцентним кольором."""

    def __init__(self, size: int = 96):
        super().__init__()
        self.setFixedSize(size, int(size * 1.25))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        body = QRectF(w * 0.22, h * 0.08, w * 0.56, h * 0.84)
        path = QPainterPath()
        path.addRoundedRect(body, body.width() / 2, body.width() / 2)
        p.fillPath(path, QColor("#0E0E10"))
        p.setPen(QPen(QColor(T["line3"]), 1.5))
        p.drawPath(path)
        cx, split = int(body.center().x()), int(body.top() + body.height() * .38)
        p.drawLine(cx, int(body.top()), cx, split)  # дві кнопки
        p.drawLine(int(body.left()), split, int(body.right()), split)
        wheel = QRectF(body.center().x() - w * .035, body.top() + body.height() * .1, w * .07, body.height() * .16)
        p.setBrush(QColor(T["line3"]))
        p.drawRoundedRect(wheel, w * .035, w * .035)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["acc"]))
        r = w * .05
        p.drawEllipse(QRectF(body.center().x() - r, body.top() + body.height() * .72, 2 * r, 2 * r))
        p.end()


def fmt_hz(hz) -> str:
    return tr("mouse.dev.khz", v=hz // 1000) if hz and hz >= 1000 and hz % 1000 == 0 else tr("mouse.poll.hz", hz=hz)


def device_lines(m: dict, measured=None) -> tuple:
    """Картка миші: (DPI, частота, підказка) — лише те, що пристрій сказав сам або що виміряно."""
    dpi = tr("mouse.dev.dpi", v=m["dpi"]) if m.get("dpi") else tr("mouse.dev.dpi_na")
    if m.get("hz"):
        hz = fmt_hz(m["hz"])
    elif measured:
        hz = tr("mouse.dev.measured", hz=fmt_hz(measured))
    else:
        hz = tr("mouse.dev.hz_na")
    tip = tr("mouse.dev.from_device") if m.get("source") in MC.PROTOCOLS else tr("mouse.dev.no_protocol")
    return dpi, hz, tip


def _elide(lb, text: str, width: int) -> None:
    lb.setToolTip(text)
    lb.setText(lb.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width))


class MouseCard(QFrame):
    """Велика картка миші в переліку: малюнок, назва, «під'єднано · виробник», DPI і частота. Клік — налаштування."""

    def __init__(self, m: dict, measured, on_open):
        super().__init__()
        self.setObjectName("card")
        self.setFixedWidth(300)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_open = lambda: on_open(m)
        v = vbox(self, (14, 14, 14, 14), 8)
        pic = QFrame()
        pic.setObjectName("row")
        pic.setFixedHeight(220)
        ph = hbox(pic, (0, 0, 0, 0), 0)
        ph.addStretch()
        ph.addWidget(MouseGlyph(130), 0, Qt.AlignmentFlag.AlignVCenter)
        ph.addStretch()
        v.addWidget(pic)
        name = label("", "h2")
        v.addWidget(name)
        _elide(name, m["name"], 270)
        st = hbox(spacing=6)
        st.addWidget(dot(T["ok"], 8))
        st.addWidget(label(tr("mouse.dev.connected", vendor=m["vendor"]), "desc"))
        st.addStretch()
        v.addLayout(st)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background:{T['line2']};")
        v.addWidget(line)
        dpi, hz, tip = device_lines(m, measured)
        row = hbox(spacing=18)
        for t in (dpi, hz):
            row.addWidget(label(t, "h3"))
        row.addStretch()
        v.addLayout(row)
        self.setToolTip(tip)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.on_open()
        super().mouseReleaseEvent(e)


class TrailPad(QFrame):
    """«Рухайте мишею тут»: слід із точок — кожна точка — один звіт миші (Raw Input), тож на 1000 Гц слід густий, на
    125 Гц — рідкий. Звичайні події вікна Qt приходять з частотою екрана, тому вони — лише запасний шлях (демо)."""
    KEEP = 0.7  # с сліду

    def __init__(self):
        super().__init__()
        self.setObjectName("trailPad")
        self.setStyleSheet(f"QFrame#trailPad{{background:{T['bg']};border:1px solid {T['line2']};border-radius:12px;}}")
        self.setMinimumSize(420, 380)
        self.setMouseTracking(True)
        self.pts = []  # (x, y, t)
        self.pos = None
        self.raw = None
        self.flt = None
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)
        # 7.3: сторінку пристрою перебудовують (clear_layout → deleteLater) і тоді, коли курсор над полем, — без
        # hideEvent. Фільтр подій і реєстрація Raw Input лишалися б до кінця роботи OptimaX
        state = self.__dict__
        self.destroyed.connect(lambda *_: TrailPad._release(state))

    # Raw Input — лише поки курсор над полем: рух в інших програмах не записуємо
    def enterEvent(self, e):
        self.pos = e.position()
        if E.IS_WIN and self.raw is None:
            self.raw = MT.RawMouse()
            if self.raw.start(int(self.window().winId())):
                self.raw.on_move = self._raw_move
                self.flt = _RawFilter(self.raw)
                QCoreApplication.instance().installNativeEventFilter(self.flt)
            else:
                self.raw = None
        self.timer.start()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._stop_raw()
        super().leaveEvent(e)

    def hideEvent(self, e):
        self._stop_raw()
        super().hideEvent(e)

    def _stop_raw(self):
        TrailPad._release(self.__dict__)

    @staticmethod
    def _release(state: dict) -> None:
        """Без звертання до самого віджета — на destroyed він уже видалений."""
        flt, raw = state.get("flt"), state.get("raw")
        state["flt"] = state["raw"] = None
        if flt is not None:
            app = QCoreApplication.instance()
            if app is not None:
                app.removeNativeEventFilter(flt)
        if raw is not None:
            raw.stop()

    def _raw_move(self, dx, dy, t):
        if self.pos is None:
            return
        x = min(max(self.pos.x() + dx, 0), self.width())
        y = min(max(self.pos.y() + dy, 0), self.height())
        self.pos = QPointF(x, y)
        self.pts.append((x, y, t))

    def mouseMoveEvent(self, e):
        if self.raw is None:  # демо / Raw Input недоступний
            self.pos = e.position()
            self.pts.append((self.pos.x(), self.pos.y(), time.perf_counter()))
            self.timer.start()
        super().mouseMoveEvent(e)

    def _tick(self):
        cut = time.perf_counter() - self.KEEP
        self.pts = [p for p in self.pts if p[2] >= cut]
        if not self.pts and self.raw is None:
            self.timer.stop()
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor(T["sub"]))
        p.drawText(QRectF(18, 14, self.width() - 36, 24), Qt.AlignmentFlag.AlignLeft, tr("mouse.pad.hint"))
        now = time.perf_counter()
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, t in self.pts:
            a = max(0.0, 1.0 - (now - t) / self.KEEP)
            c = QColor(T["acc"])
            c.setAlphaF(0.15 + 0.85 * a)
            p.setBrush(c)
            r = 1.6 + 1.6 * a
            p.drawEllipse(QPointF(x, y), r, r)
        p.end()


class DpiRuler(QWidget):
    """Шкала DPI 50…8000 (логарифмічна, як у програмах мишей) з позначкою поточного значення."""
    MARKS = (50, 400, 800, 1600, 3200, 8000)  # 6400 і 8000 на логарифмічній шкалі злипаються
    MAGNET = (400, 800, 1200, 1600, 3200, 6400)  # 7.4: популярні значення «прилипають» у межах MAGNET_PX
    MAGNET_PX = 7
    FINE_PX = 8  # Shift: один крок миші на стільки пікселів — точне налаштування

    def __init__(self, dpi=None, snap=None, on_move=None, on_release=None, fine=None):
        super().__init__()
        self.dpi = dpi
        self.fine = fine  # (значення, угору?) -> сусіднє значення, яке миша приймає
        self.snap, self.on_move, self.on_release = snap, on_move, on_release  # 7.4: повзунок, якщо миша дозволяє
        self.setFixedHeight(56)
        self.setMinimumWidth(320)
        if snap:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _value(self, x: float) -> int:
        import math
        for v in self.MAGNET:  # прилипання до популярних, якщо миша їх приймає
            if abs(self._x(v) - x) <= self.MAGNET_PX and self.snap(v) == v:
                return v
        lo, hi = math.log(50), math.log(8000)
        f = min(max((x - 10) / max(1, self.width() - 20), 0.0), 1.0)
        return self.snap(math.exp(lo + f * (hi - lo)))

    def mousePressEvent(self, e):
        self._press = (e.position().x(), self.dpi)
        if not e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        if self.snap and e.buttons() & Qt.MouseButton.LeftButton:
            x0, d0 = getattr(self, "_press", (None, None))
            if e.modifiers() & Qt.KeyboardModifier.ShiftModifier and d0 and self.fine:
                # Shift — точно: кожні FINE_PX пікселів — один крок миші від значення на початку
                steps = int((e.position().x() - x0) / self.FINE_PX)
                v = d0
                for _ in range(abs(steps)):
                    v = self.fine(v, steps > 0)
                self.dpi = v
            else:
                self.dpi = self._value(e.position().x())
            self.update()
            if self.on_move:
                self.on_move(self.dpi)

    def mouseReleaseEvent(self, e):
        if self.snap and e.button() == Qt.MouseButton.LeftButton and self.on_release:
            self.on_release(self.dpi)

    def keyPressEvent(self, e):
        """Стрілки — крок за кроком (без миші, яку саме налаштовують)."""
        if not self.snap or not self.dpi:
            return super().keyPressEvent(e)
        d = {Qt.Key.Key_Left: -1, Qt.Key.Key_Down: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: 1}.get(e.key())
        if d is None:
            return super().keyPressEvent(e)
        self.dpi = self.fine(self.dpi, d > 0) if self.fine else self.snap(self.dpi + 50 * d)
        self.update()
        if self.on_move:
            self.on_move(self.dpi)
        if self.on_release:
            self.on_release(self.dpi)

    def _x(self, v: float) -> float:
        import math
        lo, hi = math.log(50), math.log(8000)
        return 10 + (self.width() - 20) * (math.log(min(max(v, 50), 8000)) - lo) / (hi - lo)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(T["line3"]), 1))
        v = 50
        while v <= 8000:
            x = self._x(v)
            tall = v in self.MARKS
            p.drawLine(QPointF(x, 22 - (8 if tall else 4)), QPointF(x, 22))
            v = v + 50 if v < 1000 else v + 200
        p.setPen(QColor(T["sub"]))
        for m in self.MARKS:
            x = min(max(self._x(m), 24), self.width() - 24)  # крайні підписи — у межах віджета
            p.drawText(QRectF(x - 24, 28, 48, 18), Qt.AlignmentFlag.AlignCenter, str(m))
        if self.dpi:
            x = self._x(self.dpi)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["acc"]))
            p.drawRoundedRect(QRectF(x - 2, 2, 4, 22), 2, 2)
        p.end()


class KeyboardGlyph(QWidget):
    """Власний малюнок клавіатури: корпус і ряди клавіш, одна — акцентна."""

    def __init__(self, width: int = 200):
        super().__init__()
        self.setFixedSize(width, int(width * 0.42))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        body = QRectF(2, 2, w - 4, h - 4)
        p.setPen(QPen(QColor(T["line3"]), 1.5))
        p.setBrush(QColor("#0E0E10"))
        p.drawRoundedRect(body, 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        cols, rows, gap = 14, 5, 3
        kw = (body.width() - 16 - gap * (cols - 1)) / cols
        kh = (body.height() - 16 - gap * (rows - 1)) / rows
        for r_ in range(rows):
            for c_ in range(cols):
                if r_ == rows - 1 and 3 < c_ < 10:
                    if c_ == 4:  # пробіл
                        p.setBrush(QColor(T["line2"]))
                        p.drawRoundedRect(QRectF(body.left() + 8 + c_ * (kw + gap), body.top() + 8 + r_ * (kh + gap),
                                                 kw * 6 + gap * 5, kh), 3, 3)
                    continue
                p.setBrush(QColor(T["acc"] if (r_, c_) == (0, 0) else T["line2"]))
                p.drawRoundedRect(QRectF(body.left() + 8 + c_ * (kw + gap), body.top() + 8 + r_ * (kh + gap), kw, kh),
                                  3, 3)
        p.end()


class KeyboardCard(QFrame):
    """Картка клавіатури: малюнок, назва, «під'єднано · виробник», підключення й частота (якщо клавіатура каже)."""

    def __init__(self, k: dict, on_test):
        super().__init__()
        self.setObjectName("card")
        self.setFixedWidth(300)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_test = on_test
        v = vbox(self, (14, 14, 14, 14), 8)
        pic = QFrame()
        pic.setObjectName("row")
        pic.setFixedHeight(140)
        ph = hbox(pic, (0, 0, 0, 0), 0)
        ph.addStretch()
        ph.addWidget(KeyboardGlyph(220), 0, Qt.AlignmentFlag.AlignVCenter)
        ph.addStretch()
        v.addWidget(pic)
        name = label("", "h2")
        v.addWidget(name)
        _elide(name, k["name"], 270)
        st = hbox(spacing=6)
        st.addWidget(dot(T["ok"], 8))
        st.addWidget(label(tr("mouse.dev.connected", vendor=k["vendor"]), "desc"))
        st.addStretch()
        v.addLayout(st)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background:{T['line2']};")
        v.addWidget(line)
        row = hbox(spacing=18)
        row.addWidget(label(tr("kbd.bus.ps2") if k.get("bus") == "ps2" else tr("kbd.bus.usb"), "h3"))
        if k.get("hz"):
            row.addWidget(label(fmt_hz(k["hz"]), "h3"))
        row.addStretch()
        v.addLayout(row)
        self.setToolTip(tr("kbd.click"))

    def mouseReleaseEvent(self, e):
        hit = e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint())
        super().mouseReleaseEvent(e)
        if hit:  # 7.3: модальний тест — після обробки події: поки він відкритий, картку можуть перебудувати
            QTimer.singleShot(0, self.on_test)


def _key_test(page) -> None:
    KeyTestDialog(page).exec()


def show_keyboards(page) -> None:
    ms = page.ms
    clear_layout(ms["kbd_box"])
    kbs = ms.get("keyboards") or []
    if not kbs:
        ms["kbd_box"].addWidget(label(tr("kbd.none"), "desc", wrap=True))
    for k in kbs:
        ms["kbd_box"].addWidget(KeyboardCard(k, lambda: _key_test(page)))


def _measured(page):
    ms = page.ms
    mice = ms.get("devices") or []
    poll = ms.get("poll") or {}
    # виміряна частота — лише коли миша одна: тест не знає, якою з кількох мишей рухали
    return poll.get("nearest") if poll.get("ok") and len(mice) == 1 else None


def refresh_devices(page) -> None:
    import mice as MC
    ms = page.ms
    if ms.get("dev_busy"):
        ms["rescan"] = True  # 7.3: зміна завершилась посеред сканування — після нього ще раз, інакше показ застаріє
        return
    ms["dev_busy"] = True
    ms["rescan"] = False
    ms["dev_btn"].setEnabled(False)
    for box in (ms["dev_box"], ms["kbd_box"]):
        clear_layout(box)
        box.addWidget(label(tr("mouse.dev.scanning"), "muted"))

    def done(res):
        ms["dev_busy"] = False
        ms["dev_btn"].setEnabled(True)
        res = res if isinstance(res, dict) and "mice" in res else {}
        ms["devices"] = res.get("mice") or []
        ms["keyboards"] = res.get("keyboards") or []
        if ms.pop("rescan", False):
            refresh_devices(page)
            return
        show_devices(page)
        show_keyboards(page)
    page.run_bg(lambda log, p: MC.scan_all(), done)


def show_devices(page) -> None:
    ms = page.ms
    clear_layout(ms["dev_box"])
    mice = ms.get("devices") or []
    if not mice:
        ms["dev_box"].addWidget(label(tr("mouse.dev.none"), "desc", wrap=True))
    for m in mice:
        ms["dev_box"].addWidget(MouseCard(m, None if m.get("hz") else _measured(page), lambda d: open_device(page, d)))
    if ms.get("open_key"):
        cur = next((m for m in mice if m["key"] == ms["open_key"]), None)
        if cur:
            open_device(page, cur)
        else:
            close_device(page)


def open_device(page, m: dict) -> None:
    ms = page.ms
    ms["open_key"] = m["key"]
    box = ms["detail_box"]
    clear_layout(box)
    top = hbox(spacing=10)
    top.addWidget(button(tr("mouse.dev.back"), "ghost", lambda: close_device(page)))
    top.addStretch()
    top.addWidget(button(tr("mouse.dev.check"), None, lambda: run_poll(page)))
    box.addLayout(top)
    head = hbox(spacing=10)
    name = label("", "h1")
    _elide(name, m["name"], 640)
    head.addWidget(name)
    head.addWidget(dot(T["ok"], 10), 0, Qt.AlignmentFlag.AlignVCenter)
    head.addStretch()
    box.addLayout(head)
    body = hbox(spacing=18)
    body.addWidget(TrailPad(), 3)
    side = vbox(spacing=10)
    can = can_write(m)
    side.addWidget(label(tr("mouse.dev.dpi_t"), "muted"))
    if not can["dpi"]:
        side.addWidget(DpiRuler(m.get("dpi")))
        side.addWidget(label(tr("mouse.dev.dpi", v=m["dpi"]) if m.get("dpi") else tr("mouse.dev.dpi_na"), "h3"))
    else:
        # 7.4: точне налаштування — повзунок (прилипає до 400/800/1600/3200, Shift — по одному кроку), поле для
        # точного числа й кнопки −/+ на один крок, який приймає миша
        lo, hi = MC.dpi_range(m)
        spin = QSpinBox()
        spin.setRange(lo, hi)
        spin.setSuffix(" DPI")
        spin.setValue(m["dpi"])
        spin.setKeyboardTracking(False)  # застосовуємо після Enter / виходу з поля, а не на кожну цифру
        spin.setFixedWidth(140)
        spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        pend = QTimer(spin)
        pend.setSingleShot(True)
        pend.setInterval(450)  # кілька натискань −/+ поспіль — одна зміна

        def set_val(v, apply_now=False):
            v = MC.snap_dpi(m, v)
            spin.blockSignals(True)
            spin.setValue(v)
            spin.blockSignals(False)
            ruler.dpi = v
            ruler.update()
            if apply_now:
                pend.stop()
                change(page, m, dpi=v)
            else:
                pend.start()
        pend.timeout.connect(lambda: change(page, m, dpi=spin.value()))
        ruler = DpiRuler(m.get("dpi"), snap=lambda v: MC.snap_dpi(m, v), fine=lambda v, up: MC.dpi_step(m, v, up),
                         on_move=lambda v: set_val(v) or pend.stop(), on_release=lambda v: set_val(v, True))
        ruler.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        spin.valueChanged.connect(lambda v: set_val(v, True))
        side.addWidget(ruler)
        row = hbox(spacing=8)
        row.addWidget(button("−", "ghost", lambda: set_val(MC.dpi_step(m, spin.value(), False))))
        row.addWidget(spin)
        row.addWidget(button("+", "ghost", lambda: set_val(MC.dpi_step(m, spin.value(), True))))
        row.addStretch()
        side.addLayout(row)
        side.addWidget(label(tr("mouse.set.drag"), "muted", wrap=True))
    side.addSpacing(10)
    side.addWidget(label(tr("mouse.dev.poll_t"), "muted"))
    hz = m.get("hz") or _measured(page)
    big = label(str(hz) if hz else "—", "h1")
    big.setStyleSheet("font-size:64px;font-weight:700;")
    hzrow = hbox(spacing=6)
    hzrow.addWidget(big)
    hzrow.addWidget(label(tr("mouse.dev.hz_unit") + ("" if m.get("hz") or not hz else " · " + tr("mouse.dev.meas")),
                          "muted"), 0, Qt.AlignmentFlag.AlignBottom)
    hzrow.addStretch()
    side.addLayout(hzrow)
    chips = hbox(spacing=6)
    for rate in (m.get("rates") if can["hz"] else None) or (125, 250, 500, 1000):
        if can["hz"]:  # 7.4: частоти, які миша сама назвала підтримуваними
            # поточна — акцентна (клік по ній нічого не робить: change() пропускає те саме значення)
            chips.addWidget(button(f"{rate}", None if rate == m.get("hz") else "ghost",
                                   lambda r=rate: change(page, m, hz=r)))
        else:
            chips.addWidget(badge(f"{rate}", "acc" if rate == m.get("hz") else "muted"))
    chips.addStretch()
    side.addLayout(chips)
    side.addWidget(label(tr("mouse.dev.higher"), "desc", wrap=True))
    side.addSpacing(10)
    ms["set_status"] = label(ms.pop("set_msg", ""), "desc", wrap=True)  # підсумок останньої зміни — і після
    # перечитування миші (сторінка перебудовується)
    side.addWidget(ms["set_status"])
    if m.get("source") not in MC.PROTOCOLS:
        side.addWidget(label(tr("mouse.dev.no_protocol"), "muted", wrap=True))
        # 7.4: інші бренди — відкритий браузерний центр OpenMouse (OptimaX лише відкриває сторінку)
        side.addWidget(button(tr("mouse.om.open"), None, lambda: open_openmouse()), 0, Qt.AlignmentFlag.AlignLeft)
        side.addWidget(label(tr("mouse.om.d"), "desc", wrap=True))
    elif not (can["dpi"] or can["hz"]):
        side.addWidget(label(tr("mouse.dev.readonly"), "muted", wrap=True))
    elif m.get("source") == "atk":  # 7.4: протокол ATK / VXE — значення в пам'яті миші
        side.addWidget(label(tr("mouse.atk.note") if can["dpi"] else tr("mouse.atk.no_sensor"), "muted", wrap=True))
    elif m.get("source") == "razer":  # 7.4: протокол Razer; модель, якої OpenMouse ще не перевіряв, — так і кажемо
        side.addWidget(label(tr("mouse.razer.note") if m.get("verified") else tr("mouse.razer.untested"), "muted",
                             wrap=True))
    else:
        side.addWidget(label(tr("mouse.set.mode_host") if m.get("mode") == MC.HOST else
                             tr("mouse.set.mode_onboard"), "muted", wrap=True))
    if E.JOURNAL.has(MC.tweak_id(m)):
        side.addWidget(button(tr("mouse.set.revert"), "ghost", lambda: revert(page, m)), 0,
                       Qt.AlignmentFlag.AlignLeft)
    side.addStretch()
    sw = QWidget()
    sw.setLayout(side)
    sw.setMinimumWidth(340)
    sw.setMaximumWidth(460)
    body.addWidget(sw, 2)
    box.addLayout(body)
    ms["stack"].setCurrentIndex(1)


def open_openmouse() -> None:
    target = MC.openmouse_target()
    if not E.IS_WIN:
        LOG.write(f"  [demo] {target}")
        return
    if not SF.open_external(target):
        LOG.write(tr("e.err", err=target))


def can_write(m: dict) -> dict:
    """Що можна змінювати: миша з HID++, ATK чи Razer (7.4), яка назвала підтримувані значення (ATK — коли відомий
    сенсор)."""
    ok = m.get("source") in MC.PROTOCOLS
    return {"dpi": bool(ok and m.get("dpi") and m.get("dpis")), "hz": bool(ok and m.get("hz") and m.get("rates"))}


def _after_change(page, res) -> None:
    ms = page.ms
    if not isinstance(res, dict):
        ok = False
    elif "undone" in res:  # відкат: undo_ids
        ok = bool(res.get("undone")) and not res.get("partial")
    else:  # apply_tweaks
        ok = bool(res.get("ok")) and not res.get("fail") and not res.get("partial") and not res.get("error")
    ms["set_msg"] = tr("mouse.set.done") if ok else tr("mouse.set.failed")
    if ms.get("set_status") is not None:
        try:
            ms["set_status"].setText(ms["set_msg"])
        except RuntimeError:  # сторінку вже перебудовано
            pass
    refresh_devices(page)  # перечитати з миші: показуємо те, що в ній насправді


def change(page, m: dict, dpi: int = None, hz: int = None) -> None:
    """7.4: зміна DPI / частоти — у фоні, через журнал (одна зміна за раз — CHANGE_LOCK в apply_tweaks)."""
    if (dpi is None or dpi == m.get("dpi")) and (hz is None or hz == m.get("hz")):
        return
    ms = page.ms
    if ms.get("set_status") is not None:
        ms["set_status"].setText(tr("mouse.set.applying"))
    page.run_bg(lambda log, p: MC.apply_change(m, log, dpi=dpi, hz=hz), lambda res: _after_change(page, res))


def revert(page, m: dict) -> None:
    page.run_bg(lambda log, p: E.undo_ids([MC.tweak_id(m)], log), lambda res: _after_change(page, res))


def close_device(page) -> None:
    page.ms["open_key"] = None
    page.ms["stack"].setCurrentIndex(0)
    clear_layout(page.ms["detail_box"])


def build(page, v) -> None:
    ms = page.ms = {}
    # підключені миші: перелік карток → клік → сторінка миші (як у програмах мишей)
    c, cv = page.section(v, tr("mouse.dev.title"), tr("mouse.dev.sub"))
    ms["stack"] = QStackedWidget()
    lst = QWidget()
    lv = vbox(lst, (14, 4, 14, 4), 8)
    ms["dev_box"] = FlowLayout(None, 16, 16)  # кілька мишей — з перенесенням рядка
    lv.addLayout(ms["dev_box"])
    br = hbox(spacing=8)
    br.addWidget(label(tr("mouse.dev.note"), "muted", wrap=True), 1)
    ms["dev_btn"] = button(tr("mouse.dev.refresh"), "ghost", lambda: refresh_devices(page))
    br.addWidget(ms["dev_btn"], 0, Qt.AlignmentFlag.AlignTop)
    lv.addLayout(br)
    det = QWidget()
    ms["detail_box"] = vbox(det, (14, 4, 14, 8), 12)
    ms["stack"].addWidget(lst)
    ms["stack"].addWidget(det)
    cv.addWidget(ms["stack"])
    # 7.4: клавіатури — у тому самому скануванні
    kc, kcv = page.section(v, tr("kbd.title"), tr("kbd.sub"))
    kw = QWidget()
    kl = vbox(kw, (14, 4, 14, 4), 8)
    ms["kbd_box"] = FlowLayout(None, 16, 16)
    kl.addLayout(ms["kbd_box"])
    kl.addWidget(label(tr("kbd.note"), "muted", wrap=True))
    kcv.addWidget(kw)
    refresh_devices(page)
    # частота опитування
    c, cv = page.section(v, tr("mouse.poll.title"), tr("mouse.poll.sub"))
    head = hbox(margins=(14, 4, 14, 4), spacing=14)
    ms["poll_ring"] = Ring(T["acc"], 64, 6, 14)
    ms["poll_ring"].hide()
    head.addWidget(ms["poll_ring"])
    col = vbox(spacing=4)
    ms["poll_hz"] = label(tr("mouse.poll.none"), "h2")
    col.addWidget(ms["poll_hz"])
    ms["poll_badge"] = badge("", "muted")
    ms["poll_badge"].hide()
    col.addWidget(ms["poll_badge"])
    head.addLayout(col)
    head.addStretch(1)
    ms["poll_btn"] = button(tr("mouse.poll.run"), "primary", lambda: run_poll(page))
    head.addWidget(ms["poll_btn"], 0, Qt.AlignmentFlag.AlignVCenter)
    cv.addLayout(head)
    ms["poll_kv"] = _grid()
    cv.addLayout(ms["poll_kv"])
    ms["poll_notes"] = vbox(margins=(14, 2, 14, 4), spacing=4)
    cv.addLayout(ms["poll_notes"])

    # налаштування Windows
    c, cv = page.section(v, tr("mouse.win.title"), tr("mouse.win.sub"))
    for key in ("speed", "accel"):
        row = vbox(margins=(14, 4, 14, 4), spacing=2)
        h = hbox(spacing=10)
        h.addWidget(label(tr(f"mouse.win.{key}"), "rowTitle"))
        h.addStretch()
        ms[f"{key}_v"] = label("", "mono")
        h.addWidget(ms[f"{key}_v"])
        ms[f"{key}_b"] = badge("", "muted")
        h.addWidget(ms[f"{key}_b"])
        row.addLayout(h)
        row.addWidget(label(tr(f"mouse.win.{key}_d"), "desc", wrap=True))
        cv.addLayout(row)
    cv.addWidget(page._note(tr("mouse.win.rec")))
    ms["applied"] = page._note(tr("mouse.win.applied"))
    cv.addWidget(ms["applied"])
    br = hbox(margins=(14, 4, 14, 4), spacing=8)
    br.addStretch()
    ms["undo_btn"] = button(tr("mouse.win.undo"), "ghost", lambda: undo_rec(page))
    br.addWidget(ms["undo_btn"])
    ms["apply_btn"] = button(tr("mouse.win.apply"), "primary", lambda: apply_rec(page))
    br.addWidget(ms["apply_btn"])
    cv.addLayout(br)
    sync_settings(page)

    # перерахунок чутливості
    c, cv = page.section(v, tr("mouse.conv.title"), tr("mouse.conv.sub"))
    g = _grid()
    ms["dpi"] = QSpinBox()
    ms["dpi"].setRange(50, 64000)
    ms["dpi"].setSingleStep(50)
    ms["dpi"].setValue(800)
    ms["sens"] = QLineEdit("1")
    ms["sens"].setValidator(QDoubleValidator(0.0, 1000.0, 4))
    ms["from"], ms["to"] = QComboBox(), QComboBox()
    for cb in (ms["from"], ms["to"]):
        for gid, (name, _yaw) in MT.GAMES.items():
            cb.addItem(name, gid)
    ms["to"].setCurrentIndex(list(MT.GAMES).index("valorant"))
    for i, (key, w) in enumerate((("dpi", ms["dpi"]), ("sens", ms["sens"]), ("from", ms["from"]),
                                  ("to", ms["to"]))):
        r, cc = divmod(i, 2)
        g.addWidget(label(tr(f"mouse.conv.{key}"), "muted"), r, cc * 2)
        g.addWidget(w, r, cc * 2 + 1)
    cv.addLayout(g)
    ms["conv_out"] = label("", "h3")
    ms["conv_out"].setContentsMargins(14, 6, 14, 0)
    cv.addWidget(ms["conv_out"])
    ms["conv_kv"] = _grid()
    cv.addLayout(ms["conv_kv"])
    ms["dpi"].valueChanged.connect(lambda _v: update_conv(page))
    ms["sens"].textChanged.connect(lambda _t: update_conv(page))
    ms["from"].currentIndexChanged.connect(lambda _i: update_conv(page))
    ms["to"].currentIndexChanged.connect(lambda _i: update_conv(page))
    update_conv(page)


def show(page) -> None:
    if getattr(page, "ms", None):
        sync_settings(page)  # налаштування могли змінити в Панелі керування, поки розділ був закритий


# ───────────────────────── тест клавіатури з розкладкою (7.4) ─────────────────────────
def _row(y, x, keys):
    """keys — [(підпис, скан-код, ширина) | ширина-проміжок] -> [(x, y, w, h, підпис, код)] у клавішах-одиницях."""
    out = []
    for k in keys:
        if isinstance(k, (int, float)):
            x += k
            continue
        lab, sc, w = (k + (1,))[:3] if len(k) == 2 else k
        out.append((x, y, w, 1, lab, sc))
        x += w
    return out


def _layout() -> list:
    """Повнорозмірна ANSI-клавіатура за скан-кодами (set 1; 0x100 — розширений E0). Скан-код — фізичне місце
    клавіші, тож розкладка мови (UA/RU/EN) не важлива."""
    keys = []
    keys += _row(0, 0, [("Esc", 0x01), 1] + [(f"F{i}", 0x3A + i) for i in range(1, 5)] + [0.5] +
                 [(f"F{i}", 0x3A + i) for i in range(5, 9)] + [0.5] + [("F9", 0x43), ("F10", 0x44), ("F11", 0x57),
                 ("F12", 0x58), 0.5, ("PrtSc", 0x137), ("ScrLk", 0x46), ("Pause", 0x45)])
    num = "1234567890"
    keys += _row(1.5, 0, [("`", 0x29)] + [(c, 0x02 + i) for i, c in enumerate(num)] +
                 [("-", 0x0C), ("=", 0x0D), ("Backspace", 0x0E, 2), 0.5, ("Ins", 0x152), ("Home", 0x147),
                  ("PgUp", 0x149), 0.5, ("Num", 0x145), ("/", 0x135), ("*", 0x37), ("-", 0x4A)])
    keys += _row(2.5, 0, [("Tab", 0x0F, 1.5)] + [(c, 0x10 + i) for i, c in enumerate("QWERTYUIOP")] +
                 [("[", 0x1A), ("]", 0x1B), ("\\", 0x2B, 1.5), 0.5, ("Del", 0x153), ("End", 0x14F), ("PgDn", 0x151),
                  0.5, ("7", 0x47), ("8", 0x48), ("9", 0x49)])
    keys += _row(3.5, 0, [("Caps", 0x3A, 1.75)] + [(c, 0x1E + i) for i, c in enumerate("ASDFGHJKL")] +
                 [(";", 0x27), ("'", 0x28), ("Enter", 0x1C, 2.25), 4, ("4", 0x4B), ("5", 0x4C), ("6", 0x4D)])
    keys += _row(4.5, 0, [("Shift", 0x2A, 2.25)] + [(c, 0x2C + i) for i, c in enumerate("ZXCVBNM")] +
                 [(",", 0x33), (".", 0x34), ("/", 0x35), ("Shift", 0x36, 2.75), 1.5, ("↑", 0x148), 1.5,
                  ("1", 0x4F), ("2", 0x50), ("3", 0x51)])
    keys += _row(5.5, 0, [("Ctrl", 0x1D, 1.25), ("Win", 0x15B, 1.25), ("Alt", 0x38, 1.25), ("", 0x39, 6.25),
                          ("Alt", 0x138, 1.25), ("Win", 0x15C, 1.25), ("Menu", 0x15D, 1.25), ("Ctrl", 0x11D, 1.25),
                          0.5, ("←", 0x14B), ("↓", 0x150), ("→", 0x14D), 0.5, ("0", 0x52, 2), (".", 0x53)])
    keys.append((22, 2.5, 1, 2, "+", 0x4E))  # високі клавіші цифрового блоку
    keys.append((22, 4.5, 1, 2, "Enter", 0x11C))
    return keys


KEYS = _layout()
KEY_W, KEY_H = 23, 6.5  # розмір розкладки в клавішах
CHATTER_MS = 30  # повторне натискання тієї самої клавіші швидше — «дребезг» контакту, а не людина

# Поза Windows (демо, тести) скан-коду Windows немає — беремо за клавішею Qt
_LETTERS = ([(c, 0x10 + i) for i, c in enumerate("QWERTYUIOP")] + [(c, 0x1E + i) for i, c in enumerate("ASDFGHJKL")]
            + [(c, 0x2C + i) for i, c in enumerate("ZXCVBNM")] + [(d, 0x02 + i) for i, d in enumerate("1234567890")])
_QT_SC = {**{getattr(Qt.Key, f"Key_{c}").value: sc for c, sc in _LETTERS},
          Qt.Key.Key_Escape.value: 0x01, Qt.Key.Key_Space.value: 0x39, Qt.Key.Key_Return.value: 0x1C,
          Qt.Key.Key_Tab.value: 0x0F, Qt.Key.Key_Backspace.value: 0x0E, Qt.Key.Key_Shift.value: 0x2A,
          Qt.Key.Key_Control.value: 0x1D, Qt.Key.Key_Alt.value: 0x38, Qt.Key.Key_Left.value: 0x14B,
          Qt.Key.Key_Right.value: 0x14D, Qt.Key.Key_Up.value: 0x148, Qt.Key.Key_Down.value: 0x150}


def scan_code(e) -> int:
    """Скан-код клавіші події Qt (Windows: nativeScanCode з бітом розширеної клавіші 0x100)."""
    if E.IS_WIN:
        sc = e.nativeScanCode() & 0x1FF
        if sc:
            return sc
    return _QT_SC.get(e.key(), 0)


class KeyState:
    """Що натиснуто зараз, що вже перевірено, скільки клавіш одночасно (ghosting / N-key rollover) і дребезг."""

    def __init__(self):
        self.down: set = set()
        self.tested: set = set()
        self.max_down = 0
        self.released_at: dict = {}
        self.chatter: dict = {}  # код -> скільки разів
        self.last = None

    def press(self, sc: int, t: float) -> None:
        if sc in self.down:
            return  # автоповтор
        rel = self.released_at.get(sc)
        if rel is not None and (t - rel) * 1000 < CHATTER_MS:
            self.chatter[sc] = self.chatter.get(sc, 0) + 1
        self.down.add(sc)
        self.tested.add(sc)
        self.max_down = max(self.max_down, len(self.down))
        self.last = sc

    def release(self, sc: int, t: float) -> None:
        self.down.discard(sc)
        self.tested.add(sc)  # PrtSc: Windows програмам часто шле лише відпускання
        self.released_at[sc] = t

    def reset(self) -> None:
        self.__init__()


def key_label(sc: int) -> str:
    return next((k[4] or "Space" for k in KEYS if k[5] == sc), f"0x{sc:X}")


class KeyboardView(QWidget):
    """Намальована клавіатура: натиснута зараз — акцентна, перевірена — зелена рамка, дребезг — попередження."""

    def __init__(self, state: KeyState):
        super().__init__()
        self.st = state
        self.setMinimumSize(760, 230)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def heightForWidth(self, w: int) -> int:
        return int(w * KEY_H / KEY_W)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        u = min(self.width() / KEY_W, self.height() / KEY_H)
        ox = (self.width() - u * KEY_W) / 2
        gap = max(2.0, u * 0.08)
        f = p.font()
        f.setPixelSize(max(9, int(u * 0.28)))
        p.setFont(f)
        for x, y, w, h, lab, sc in KEYS:
            r = QRectF(ox + x * u + gap / 2, y * u + gap / 2, w * u - gap, h * u - gap)
            if sc in self.st.down:
                bg, fg, edge = QColor(T["acc"]), QColor("#FFFFFF"), QColor(T["acc"])
            elif sc in self.st.chatter:
                bg, fg, edge = QColor(T["surf2"]), QColor(T["warn"]), QColor(T["warn"])
            elif sc in self.st.tested:
                bg, fg, edge = QColor(T["surf2"]), QColor(T["text"]), QColor(T["ok"])
            else:
                bg, fg, edge = QColor(T["surf2"]), QColor(T["sub"]), QColor(T["line2"])
            p.setPen(QPen(edge, 1.6 if sc in self.st.tested or sc in self.st.down else 1))
            p.setBrush(bg)
            p.drawRoundedRect(r, u * 0.12, u * 0.12)
            p.setPen(fg)
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, lab)
        p.end()


class KeyTestDialog(QDialog):
    """Тест клавіатури: розкладка, натискання наживо, перевірено N з M, одночасні клавіші, дребезг, коди."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("hwc.per.keyboard"))
        self.setMinimumSize(900, 470)
        self.st = KeyState()
        v = vbox(self, (22, 18, 22, 16), 10)
        v.addWidget(label(tr("kbt.hint"), "desc", wrap=True))
        self.view = KeyboardView(self.st)
        v.addWidget(self.view, 1)
        self.info = label("", "h3")
        v.addWidget(self.info)
        self.detail = label("", "muted", wrap=True)
        v.addWidget(self.detail)
        row = hbox(spacing=8)
        row.addWidget(label(tr("kbt.note"), "muted", wrap=True), 1)
        for text, fn in ((tr("kbt.reset"), self._reset), (tr("btn.ok"), self.accept)):
            b = button(text, "ghost" if fn == self._reset else "primary", fn)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Space / Enter — клавіші тесту, а не кнопки
            b.setAutoDefault(False)
            b.setDefault(False)
            row.addWidget(b, 0, Qt.AlignmentFlag.AlignBottom)
        v.addLayout(row)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._sync()

    def _reset(self):
        self.st.reset()
        self._sync()

    def _sync(self):
        total = len({k[5] for k in KEYS})
        n = len(self.st.tested & {k[5] for k in KEYS})
        self.info.setText(tr("kbt.count", n=n, total=total, now=len(self.st.down), max=self.st.max_down))
        parts = []
        if self.st.last is not None:
            parts.append(tr("kbt.last", k=key_label(self.st.last), sc=f"0x{self.st.last:03X}"))
        if self.st.chatter:
            parts.append(tr("kbt.chatter", keys=", ".join(f"{key_label(k)} ×{c}" for k, c in self.st.chatter.items()),
                            ms=CHATTER_MS))
        self.detail.setText(" · ".join(parts))
        self.view.update()

    def event(self, e):
        # Tab / Shift+Tab — теж клавіші тесту (інакше Qt перемикає ними фокус)
        if e.type() == e.Type.KeyPress and e.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.keyPressEvent(e)
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if e.isAutoRepeat():
            return
        sc = scan_code(e)
        if sc:
            self.st.press(sc, time.perf_counter())
            self._sync()
        # Esc не закриває вікно — це теж клавіша, яку перевіряють

    def keyReleaseEvent(self, e):
        if e.isAutoRepeat():
            return
        sc = scan_code(e)
        if sc:
            self.st.release(sc, time.perf_counter())
            self._sync()

    def focusOutEvent(self, e):
        self.st.down.clear()  # Alt+Tab, Win: відпускання прийде вже іншій програмі — не лишаємо «залиплих» клавіш
        self._sync()
        super().focusOutEvent(e)
