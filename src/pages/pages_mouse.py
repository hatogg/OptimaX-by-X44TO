"""
OptimaX — розділ «Миша» (7.4: окремий пункт меню під Hardware Center): підключені миші й клавіатури, DPI і частота
(mice.py), тест частоти опитування (Raw Input через фільтр нативних подій Qt, у демо — імітований потік),
налаштування вказівника Windows із рекомендацією для ігор і перерахунок чутливості між іграми (mousetools.py). Змінюється система лише твіком disable_mouse_accel через журнал відкату.
"""
from __future__ import annotations

import time

from PyQt6.QtCore import (Qt, QTimer, QAbstractNativeEventFilter, QCoreApplication, QRectF, QPointF,
                          QRegularExpression)
from PyQt6.QtGui import QRegularExpressionValidator, QPainter, QPen, QColor, QPainterPath
from PyQt6.QtWidgets import (QDialog, QGridLayout, QSpinBox, QComboBox, QLineEdit, QWidget, QFrame, QLabel,
                             QPlainTextEdit, QSizePolicy)

import engine as E
import secfs as SF
import mousetools as MT
import mice as MC
import mouse_sino as SW
from i18n import tr
from ui_kit import (T, label, button, vbox, hbox, badge, style_badge, Ask, Ring, clear_layout, dot, card,
                    section_card, Segmented, page_header, scroller, Worker, Check, LOG)


# ───────────────────────── тест частоти опитування ─────────────────────────
class _RawFilter(QAbstractNativeEventFilter):
    """WM_INPUT з черги повідомлень Qt → RawMouse або RawKeyboard. Помилку не ховаємо: її покаже результат тесту."""

    def __init__(self, raw):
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
            vid, pid = self.raw.vidpid(self.raw.main_device())  # 7.6: якою саме мишею рухали
            self.res = dict(MT.poll_stats(self.raw.main_stream()), devices=len(self.raw.devices),
                            error=self.raw.error, vid=vid, pid=pid)  # збій розбору частини подій — показати поруч
        return self.res

    def _feed_demo(self) -> None:
        el = self._elapsed()
        self.times = [t for t in self.stream if t <= el]

    def done(self, r):
        self.finish()  # Esc / закриття вікна: реєстрацію Raw Input знімаємо завжди
        super().done(r)


def _moved(page, vid, pid) -> None:
    """7.9: рухом миші керував пристрій, який OptimaX вважала клавіатурою, — отже, це й миша. Запам'ятовуємо;
    виправлення людини не чіпаємо."""
    ms = page.ms
    if vid is None or any((d.get("vid"), d.get("pid")) == (vid, pid) for d in ms.get("devices") or []):
        return
    k = next((d for d in ms.get("keyboards") or [] if (d.get("vid"), d.get("pid")) == (vid, pid)), None)
    if k is None or MC.fix_key(k) in MC.fixes():
        return
    MC.set_fix(k, "both")
    QTimer.singleShot(0, lambda: refresh_devices(page))


def _pad_rate(page, vid, pid, hz) -> None:
    """7.6: частота з поля «Рухайте мишею тут» — у картку тієї миші (якщо вона сама частоту не повідомляє)."""
    ms = page.ms
    _moved(page, vid, pid)
    known = ms.setdefault("hz_by_dev", {})
    if known.get((vid, pid)) == hz:
        return
    known[(vid, pid)] = hz
    if any(d.get("vid") == vid and d.get("pid") == pid and not d.get("hz") for d in ms.get("devices") or []):
        QTimer.singleShot(0, lambda: show_devices(page))


def run_poll(page) -> None:
    dlg = PollDialog(page)
    dlg.exec()
    show_poll(page, dlg.finish())


def show_poll(page, res: dict) -> None:
    ms = page.ms
    ms["poll"] = res
    _moved(page, res.get("vid"), res.get("pid"))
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
    own = m.get("source") in MC.PROTOCOLS and m.get("dpi")
    tip = tr("mouse.dev.from_device") if own else tr("mouse.dev.no_protocol")
    return dpi, hz, tip


def _elide(lb, text: str, width: int) -> None:
    lb.setToolTip(text)
    lb.ensurePolished()  # 7.9 (аудит): шрифт зі стилю — до скорочення, інакше довга назва виходила ширшою
    lb.setText(lb.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width))


class ElideLabel(QLabel):
    """7.4: рядок, що скорочується «…» за доступною шириною, а не розпирає сторінку (довгі назви мишей на кшталт
    «ASUS ROG Harpe Ace Aim Lab Edition» при найменшому вікні виходили за правий край)."""

    def __init__(self, text: str, kind: str = "", style: str = ""):
        super().__init__()
        if kind:
            self.setObjectName(kind)
        if style:
            self.setStyleSheet(style)
        self.full = text
        self.setToolTip(text)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(40)
        self.setText(text)

    def resizeEvent(self, e):
        self.setText(self.fontMetrics().elidedText(self.full, Qt.TextElideMode.ElideRight, max(10, self.width())))
        super().resizeEvent(e)


class TrailPad(QFrame):
    """«Рухайте мишею тут»: слід із точок — кожна точка — один звіт миші (Raw Input), тож на 1000 Гц слід густий, на
    125 Гц — рідкий. Звичайні події вікна Qt приходять з частотою екрана, тому вони — лише запасний шлях (демо)."""
    KEEP = 0.7  # с сліду

    MEASURE_S = 3.0  # 7.6: скільки секунд руху тримати для заміру частоти

    def __init__(self, on_rate=None):
        super().__init__()
        self.on_rate = on_rate  # 7.6: (vid, pid, Гц) — частота миші, якою рухали над полем
        self.hist = {}  # дескриптор пристрою -> мітки за MEASURE_S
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
        self.hist = {}

    def _measure(self) -> None:
        if not self.hist or self.raw is None:
            return
        h = max(self.hist, key=lambda k: len(self.hist[k]))
        res = MT.poll_stats(self.hist[h])
        if res.get("ok") and res.get("stability", 0) >= 70:
            vid, pid = self.raw.vidpid(h)
            if vid is not None:
                self.on_rate(vid, pid, res["nearest"])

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
        if self.raw is not None:  # 7.5.1: слідові мітки RawMouse не потрібні — на 8 кГц вони росли б без меж
            if self.on_rate is not None:  # 7.6: але для заміру частоти — останні MEASURE_S секунд кожного пристрою
                old = time.perf_counter() - self.MEASURE_S
                for h, ts in self.raw.devices.items():
                    keep = [t for t in self.hist.get(h, []) if t >= old] + ts
                    self.hist[h] = keep
                self._measure()
            self.raw.devices.clear()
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
    """Шкала DPI 50…8000 (логарифмічна, як у програмах мишей) з позначкою поточного значення. 7.4: миша з
    сенсором понад 8000 DPI (Razer, ATK, ASUS) — шкала до її стелі."""
    MARKS = (50, 400, 800, 1600, 3200, 8000)  # 6400 і 8000 на логарифмічній шкалі злипаються
    MAGNET = (400, 800, 1200, 1600, 3200, 6400)  # 7.4: популярні значення «прилипають» у межах MAGNET_PX
    MAGNET_PX = 7
    FINE_PX = 8  # Shift: один крок миші на стільки пікселів — точне налаштування

    def __init__(self, dpi=None, snap=None, on_move=None, on_release=None, fine=None, top: int = 8000):
        super().__init__()
        self.dpi = dpi
        self.top = max(8000, int(top or 8000))
        if self.top > 8000:  # 8000 і стеля поруч злипаються — лишаємо стелю
            self.MARKS = tuple(x for x in self.MARKS if x < 8000 or self.top >= 16000) + (self.top,)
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
        lo, hi = math.log(50), math.log(self.top)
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
        lo, hi = math.log(50), math.log(self.top)
        return 10 + (self.width() - 20) * (math.log(min(max(v, 50), self.top)) - lo) / (hi - lo)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(T["line3"]), 1))
        v = 50
        while v <= self.top:
            x = self._x(v)
            tall = v in self.MARKS
            p.drawLine(QPointF(x, 22 - (8 if tall else 4)), QPointF(x, 22))
            v = v + 50 if v < 1000 else v + 200 if v < 8000 else v + 1000
        p.setPen(QColor(T["sub"]))
        for m in self.MARKS:
            x = min(max(self._x(m), 24), self.width() - 24)  # крайні підписи — у межах віджета
            p.drawText(QRectF(x - 24, 28, 48, 18), Qt.AlignmentFlag.AlignCenter,
                       str(m) if m < 10000 else f"{m // 1000}K")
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


PROTO_NAME = {"hidpp": "HID++", "atk": "ATK", "razer": "Razer", "asus": "ASUS", "rapoo": "Rapoo", "sino": "SinoWealth"}


class DeviceRow(QFrame):
    """7.4: рядок у переліку «Ваші пристрої»: малюнок, назва, коротко про стан; вибраний — з рамкою акценту."""

    def __init__(self, title: str, line: str, glyph: QWidget, selected: bool, on_click):
        super().__init__()
        self.setObjectName("row")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_click = on_click
        h = hbox(self, (10, 8, 10, 8), 10)
        h.addWidget(glyph, 0, Qt.AlignmentFlag.AlignVCenter)
        col = vbox(spacing=2)
        name = label("", "rowTitle")
        _elide(name, title, 180)
        col.addWidget(name)
        col.addWidget(label(line, "desc"))
        h.addLayout(col, 1)
        if selected:
            self.setStyleSheet(f"QFrame#row{{border:1px solid {T['acc_line']};background:{T['hover']};}}")
        # 7.9 (аудит 2): рядок натискався лише мишею, а на цій сторінці мишу якраз і налаштовують
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(title)
        self.setAccessibleDescription(line)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QTimer.singleShot(0, self.on_click)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.hasFocus():
            _focus_ring(self)

    def mouseReleaseEvent(self, e):
        hit = e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint())
        super().mouseReleaseEvent(e)
        if hit:  # після обробки події: обробник перебудовує перелік разом із цим рядком
            QTimer.singleShot(0, self.on_click)


def _focus_ring(w: QWidget) -> None:
    p = QPainter(w)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(T["acc_h"]), 1.4))
    p.drawRoundedRect(QRectF(w.rect()).adjusted(1, 1, -1, -1), 10, 10)
    p.end()


def short_hz(hz: int) -> str:
    return f"{hz // 1000}K" if hz >= 1000 and hz % 1000 == 0 else str(hz)


class RateBars(QWidget):
    """7.4: частота опитування стовпчиками — що вищий, то частіше; поточна — акцентна. on_pick — клік змінює (лише
    коли миша сама назвала свої частоти й уміє їх ставити), інакше — лише показ."""

    def __init__(self, rates, current, on_pick=None):
        super().__init__()
        self.rates, self.cur, self.on_pick, self.hover = list(rates), current, on_pick, -1
        self.setMinimumHeight(128)
        self.setMouseTracking(True)
        self.setAccessibleName(tr("mouse.ui.rate"))
        self.setAccessibleDescription(fmt_hz(current) if current else "")
        if on_pick:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def keyPressEvent(self, e):
        """7.9 (аудит 2): з клавіатури — стрілками вибрати стовпчик, Enter чи пробілом застосувати."""
        d = {Qt.Key.Key_Left: -1, Qt.Key.Key_Down: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: 1}.get(e.key())
        if not self.on_pick or not self.rates:
            super().keyPressEvent(e)
        elif d is not None:
            at = self.hover if self.hover >= 0 else self.rates.index(self.cur) if self.cur in self.rates else -1
            self.hover = min(len(self.rates) - 1, max(0, at + d))
            self.setAccessibleDescription(fmt_hz(self.rates[self.hover]))
            self.update()
        elif e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.hover >= 0 and self.rates[self.hover] != self.cur:
                self.on_pick(self.rates[self.hover])
        else:
            super().keyPressEvent(e)

    def focusOutEvent(self, e):
        self.hover = -1
        super().focusOutEvent(e)

    def _slot(self, i: int) -> QRectF:
        w = self.width() / max(1, len(self.rates))
        return QRectF(i * w, 0, w, self.height())

    def _at(self, x: float) -> int:
        n = len(self.rates)
        return min(n - 1, max(0, int(x / max(1.0, self.width() / max(1, n))))) if n else -1

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        n, hh = len(self.rates), self.height()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["surf2"]))
        p.drawRoundedRect(QRectF(0, 0, self.width(), hh), 10, 10)
        lab, top = 24, 12
        room = hh - lab - top
        for i, r in enumerate(self.rates):
            s = self._slot(i)
            on = r == self.cur
            if on:
                p.setBrush(QColor(T["hover"]))
                p.drawRoundedRect(s.adjusted(5, 5, -5, -5), 8, 8)
            bh = room * (0.2 + 0.8 * (i + 1) / n)
            bw = min(30.0, s.width() * 0.36)
            col = T["acc"] if on else (T["line3"] if i == self.hover and self.on_pick else T["line2"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(col))
            p.drawRoundedRect(QRectF(s.center().x() - bw / 2, top + room - bh, bw, bh), 4, 4)
            p.setPen(QColor(T["text"] if on else T["sub"]))
            p.drawText(QRectF(s.left(), hh - lab, s.width(), lab - 4), Qt.AlignmentFlag.AlignCenter, short_hz(r))
        p.end()
        if self.hasFocus():
            _focus_ring(self)

    def mouseMoveEvent(self, e):
        i = self._at(e.position().x())
        if i != self.hover:
            self.hover = i
            self.update()

    def leaveEvent(self, _e):
        self.hover = -1
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.on_pick or e.button() != Qt.MouseButton.LeftButton or not self.rect().contains(
                e.position().toPoint()):
            return
        i = self._at(e.position().x())
        if 0 <= i < len(self.rates) and self.rates[i] != self.cur:
            self.on_pick(self.rates[i])


def _key_test(page) -> None:
    KeyTestDialog(page).exec()


def show_keyboards(page) -> None:
    """7.4: клавіатури — рядками в переліку «Ваші пристрої»; клік — тест клавіш із розкладкою."""
    ms = page.ms
    clear_layout(ms["kbd_box"])
    kbs = ms.get("keyboards") or []
    if not kbs:
        ms["kbd_box"].addWidget(label(tr("kbd.none"), "desc", wrap=True))
    for k in kbs:
        line = tr({"ps2": "kbd.bus.ps2", "bt": "v79m.bt"}.get(k.get("bus"), "kbd.bus.usb"))
        if k.get("unsure"):
            line = tr("v79m.unsure")
        if k.get("hz"):
            line += " · " + fmt_hz(k["hz"])
        row = DeviceRow(k["name"], line, KeyboardGlyph(40), False, lambda: _key_test(page))
        row.setToolTip(tr("kbd.click"))
        ms["kbd_box"].addWidget(row)


def _measured(page, m: dict = None):
    ms = page.ms
    mice = ms.get("devices") or []
    if m is not None and m.get("twin"):  # 7.9: дві однакові миші — за кодом не видно, котрою рухали
        return None
    # 7.6: заміри за VID/PID миші (Raw Input знає, якою рухали) — і на ПК з кількома мишами (G703 + Rapoo);
    # частоту рахує й поле «Рухайте мишею тут» саме, без окремого тесту
    if m is not None and m.get("vid") is not None:
        got = (ms.get("hz_by_dev") or {}).get((m.get("vid"), m.get("pid")))
        if got:
            return got
    poll = ms.get("poll") or {}
    if poll.get("ok") and m is not None and poll.get("vid") is not None:
        return poll.get("nearest") if (poll.get("vid"), poll.get("pid")) == (m.get("vid"), m.get("pid")) else None
    # без VID/PID — лише коли миша одна: тест не знає, якою з кількох мишей рухали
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
        ms["pending"] = {}  # 7.4: картки знову показують те, що в миші насправді
        if ms.pop("rescan", False):
            refresh_devices(page)
            return
        show_devices(page)
        show_keyboards(page)
    page.run_bg(lambda log, p: MC.scan_all(), done)


def show_devices(page) -> None:
    """Перелік мишей у колонці «Ваші пристрої» і вибрана миша праворуч (за замовчуванням — перша)."""
    ms = page.ms
    mice = ms.get("devices") or []
    cur = next((m for m in mice if m["key"] == ms.get("open_key")), mice[0] if mice else None)
    ms["open_key"] = cur["key"] if cur else None
    # 7.9 (аудит 2): вибрали клавіатурою — перелік перебудовано, фокус лишається на вибраному рядку
    keep = any(r.hasFocus() for r in page.findChildren(DeviceRow))
    clear_layout(ms["dev_box"])
    if not mice:
        ms["dev_box"].addWidget(label(tr("mouse.dev.none"), "desc", wrap=True))
    for m in mice:
        dpi, hz, tip = device_lines(m, None if m.get("hz") else _measured(page, m))
        line = tr("v79m.unsure") if m.get("unsure") else f"{hz} · {dpi}"
        row = DeviceRow(m["name"], line, MouseGlyph(28), m is cur, lambda d=m: open_device(page, d))
        row.setToolTip(tip)
        ms["dev_box"].addWidget(row)
        if keep and m is cur:
            row.setFocus(Qt.FocusReason.OtherFocusReason)
    if cur:
        open_device(page, cur)
    else:
        _empty(page)


def _empty(page) -> None:
    ms = page.ms
    for box in (ms["hero_box"], ms["detail_box"]):
        clear_layout(box)
    c = card("card")
    v = vbox(c, (22, 22, 22, 22), 8)
    v.addWidget(label(tr("mouse.ui.none_t"), "h2"))
    v.addWidget(label(tr("mouse.dev.none"), "desc", wrap=True))
    ms["hero_box"].addWidget(c)


def open_device(page, m: dict) -> None:
    """Вибрана миша: шапка (назва, стан, частота, DPI, батарея) і вкладка «Продуктивність» — чутливість, частота
    опитування, стан змін."""
    ms = page.ms
    if ms.get("open_key") != m["key"]:
        ms["open_key"] = m["key"]
        show_devices(page)  # підсвітити вибрану в переліку
        return
    clear_layout(ms["hero_box"])
    ms["hero_box"].addWidget(_hero(page, m))
    box = ms["detail_box"]
    clear_layout(box)
    can = can_write(m)
    box.addWidget(_sens_card(page, m, can))
    box.addWidget(_rate_card(page, m, can))
    box.addWidget(_control_card(page, m, can))


def _num(v) -> str:
    return f"{v:,}".replace(",", " ")  # 1 600 — вузький нерозривний пробіл між тисячами


def _stat(value: str, unit: str) -> QWidget:
    w = QWidget()
    h = hbox(w, (0, 0, 0, 0), 5)
    h.addWidget(label(value, "h3"))
    h.addWidget(label(unit, "muted"), 0, Qt.AlignmentFlag.AlignBottom)
    return w


def _hero(page, m: dict) -> QFrame:
    c = card("card")
    h = hbox(c, (20, 20, 20, 20), 22)
    pic = QFrame()
    pic.setObjectName("row")
    pic.setFixedSize(176, 176)
    ph = hbox(pic, (0, 0, 0, 0), 0)
    ph.addStretch()
    ph.addWidget(MouseGlyph(104), 0, Qt.AlignmentFlag.AlignVCenter)
    ph.addStretch()
    h.addWidget(pic, 0, Qt.AlignmentFlag.AlignTop)
    col = vbox(spacing=8)
    col.addWidget(ElideLabel(tr("mouse.ui.crumb", name=m["name"]), "desc"))
    col.addWidget(ElideLabel(m["name"], "h1", "font-size:30px;font-weight:700;"))
    st = hbox(spacing=8)
    st.addWidget(dot(T["ok"], 8), 0, Qt.AlignmentFlag.AlignVCenter)
    proto = PROTO_NAME.get(m.get("source"))
    via = tr("mouse.ui.via", p=proto) if proto else tr("v79m.via_bt" if m.get("bus") == "bt" else "mouse.ui.via_hid")
    # 7.9 (аудит 2): довгий рядок стану розпирав сторінку у вузькому вікні — скорочується, як і назва
    st.addWidget(ElideLabel(" · ".join((tr("mouse.ui.connected"), m["vendor"], via)), "sub"), 1)
    col.addLayout(st)
    col.addSpacing(6)
    stats = hbox(spacing=26)
    hz = m.get("hz") or _measured(page, m)
    stats.addWidget(_stat(("" if m.get("hz") or not hz else "≈") + (_num(hz) if hz else "—"),
                          tr("mouse.dev.hz_unit")))
    stats.addWidget(_stat(_num(m["dpi"]) if m.get("dpi") else "—", "DPI"))
    if m.get("battery") is not None:
        stats.addWidget(_stat(f"{m['battery']} %", tr("mouse.ui.battery")))
    stats.addStretch()
    col.addLayout(stats)
    col.addStretch()
    h.addLayout(col, 1)
    return c


def _card_head(title: str, big: QLabel, unit: str = "") -> tuple:
    c = card("card")
    v = vbox(c, (20, 18, 20, 18), 12)
    hd = hbox(spacing=10)
    hd.addWidget(label(title, "h2"), 0, Qt.AlignmentFlag.AlignVCenter)
    hd.addStretch()
    big.setStyleSheet("font-size:30px;font-weight:700;")
    hd.addWidget(big, 0, Qt.AlignmentFlag.AlignVCenter)
    if unit:
        u = label(unit, "muted")
        u.setStyleSheet(f"color:{T['acc_h']};font-weight:600;")
        hd.addWidget(u, 0, Qt.AlignmentFlag.AlignBottom)
    v.addLayout(hd)
    return c, v


def _sens_card(page, m: dict, can: dict) -> QFrame:
    big = label(_num(m["dpi"]) if m.get("dpi") else "—", "h1")
    c, v = _card_head(tr("mouse.ui.sens"), big, "DPI")
    if not can["dpi"]:
        v.addWidget(DpiRuler(m.get("dpi"), top=m.get("dpi") or 8000))
        v.addWidget(label(tr("mouse.ui.sens_ro") if m.get("dpi") else tr("mouse.dev.dpi_na_d"), "desc", wrap=True))
        return c
    # точне налаштування — повзунок (прилипає до 400/800/1600/3200, Shift — по одному кроку), поле для точного
    # числа й кнопки −/+ на один крок, який приймає миша
    lo, hi = MC.dpi_range(m)
    spin = QSpinBox()
    spin.setRange(lo, hi)
    spin.setSuffix(" DPI")
    spin.setAccessibleName("DPI")
    spin.setValue(m["dpi"])
    spin.setKeyboardTracking(False)  # застосовуємо після Enter / виходу з поля, а не на кожну цифру
    spin.setFixedWidth(140)
    spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
    pend = QTimer(spin)
    pend.setSingleShot(True)
    pend.setInterval(450)  # кілька натискань −/+ поспіль — одна зміна

    def set_val(val, apply_now=False):
        val = MC.snap_dpi(m, val)
        spin.blockSignals(True)
        spin.setValue(val)
        spin.blockSignals(False)
        ruler.dpi = val
        ruler.update()
        big.setText(_num(val))
        if apply_now:
            pend.stop()
            change(page, m, dpi=val)
        else:
            pend.start()
    pend.timeout.connect(lambda: change(page, m, dpi=spin.value()))
    ruler = DpiRuler(m.get("dpi"), snap=lambda x: MC.snap_dpi(m, x), fine=lambda x, up: MC.dpi_step(m, x, up),
                     on_move=lambda x: set_val(x) or pend.stop(), on_release=lambda x: set_val(x, True), top=hi)
    ruler.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    spin.valueChanged.connect(lambda x: set_val(x, True))
    v.addWidget(ruler)
    row = hbox(spacing=8)
    row.addWidget(button("−", "ghost", lambda: set_val(MC.dpi_step(m, spin.value(), False))))
    row.addWidget(spin)
    row.addWidget(button("+", "ghost", lambda: set_val(MC.dpi_step(m, spin.value(), True))))
    row.addStretch()
    row.addWidget(label(tr("mouse.ui.range", lo=_num(lo), hi=_num(hi)), "muted"), 0, Qt.AlignmentFlag.AlignVCenter)
    v.addLayout(row)
    v.addWidget(label(tr("mouse.set.drag"), "desc", wrap=True))
    return c


def _rate_card(page, m: dict, can: dict) -> QFrame:
    hz = m.get("hz") or _measured(page, m)
    big = label(_num(hz) if hz else "—", "h1")
    unit = tr("mouse.dev.hz_unit") + ("" if m.get("hz") or not hz else " · " + tr("mouse.dev.meas"))
    c, v = _card_head(tr("mouse.ui.rate"), big, unit)
    rates = (m.get("rates") if can["hz"] else None) or (125, 250, 500, 1000)
    if hz and hz not in rates:  # 7.9: Rapoo на 4000 Гц — без цього жоден стовпчик не світився
        rates = sorted({*rates, hz})
    # 7.4: стовпчики — частоти, які миша сама назвала; клік змінює (через журнал), поточна — акцентна
    v.addWidget(RateBars(rates, m.get("hz") or hz, (lambda r: change(page, m, hz=r)) if can["hz"] else None))
    v.addWidget(label(tr("mouse.ui.rate_d") if can["hz"] else tr("mouse.ui.rate_ro"), "desc", wrap=True))
    return c


def _control_card(page, m: dict, can: dict) -> QFrame:
    c = card("card")
    v = vbox(c, (20, 16, 20, 16), 8)
    v.addWidget(label(tr("mouse.ui.ctl"), "h3"))
    page.ms["set_status"] = label(page.ms.pop("set_msg", ""), "desc", wrap=True)  # підсумок останньої зміни —
    # і після перечитування миші (картку перебудовано)
    v.addWidget(page.ms["set_status"])
    if m.get("twin"):
        v.addWidget(label(tr("v79m.twin"), "muted", wrap=True))
    elif m.get("source") in ("rapoo", "sino"):
        fw = m.get("raw", "").split(":")[0]
        key = "asleep" if not m.get("hz") else "read_part" if fw and fw not in SW.FIRMWARE else "read_ok"
        v.addWidget(label(tr(f"v79m.{key}"), "muted", wrap=True))
    elif m.get("source") not in MC.PROTOCOLS:
        v.addWidget(label(tr("mouse.dev.no_protocol"), "muted", wrap=True))
        # інші бренди — відкритий браузерний центр OpenMouse (OptimaX лише відкриває сторінку)
        v.addWidget(button(tr("mouse.om.open"), None, lambda: open_openmouse()), 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(label(tr("mouse.om.d"), "desc", wrap=True))
    elif not (can["dpi"] or can["hz"]):
        v.addWidget(label(tr("mouse.dev.readonly"), "muted", wrap=True))
    elif m.get("source") == "atk":  # протокол ATK / VXE — значення в пам'яті миші
        v.addWidget(label(tr("mouse.atk.note") if can["dpi"] else tr("mouse.atk.no_sensor"), "muted", wrap=True))
    elif m.get("source") == "razer":  # протокол Razer; модель, якої OpenMouse ще не перевіряв, — так і кажемо
        v.addWidget(label(tr("mouse.razer.note") if m.get("verified") else tr("mouse.razer.untested"), "muted",
                          wrap=True))
    elif m.get("source") == "asus":  # 7.4: протокол ASUS; неперевірена модель — так і кажемо
        v.addWidget(label(tr("mouse.asus.note") + ("" if m.get("verified") else " " + tr("mouse.asus.untested")),
                          "muted", wrap=True))
    else:
        v.addWidget(label(tr("mouse.set.mode_host") if m.get("mode") == MC.HOST else
                          tr("mouse.set.mode_onboard"), "muted", wrap=True))
    if E.JOURNAL.has(MC.tweak_id(m)) and not m.get("twin"):
        v.addWidget(button(tr("mouse.set.revert"), "ghost", lambda: revert(page, m)), 0, Qt.AlignmentFlag.AlignLeft)
    return c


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
    ok = m.get("source") in MC.PROTOCOLS and not m.get("twin")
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
    ms = page.ms
    # 7.4: порівнюємо з останнім запитаним, а не зі значенням картки до пересканування: 800 → 1600 → знову 800
    # до оновлення картки інакше тихо загубилося б
    cur = dict(m, **(ms.setdefault("pending", {}).get(m["key"]) or {}))
    if (dpi is None or dpi == cur.get("dpi")) and (hz is None or hz == cur.get("hz")):
        return
    want = ms["pending"].setdefault(m["key"], {})
    if dpi is not None:
        want["dpi"] = dpi
    if hz is not None:
        want["hz"] = hz
    if ms.get("set_status") is not None:
        ms["set_status"].setText(tr("mouse.set.applying"))
    page.run_bg(lambda log, p: MC.apply_change(m, log, dpi=dpi, hz=hz), lambda res: _after_change(page, res))


def revert(page, m: dict) -> None:
    page.run_bg(lambda log, p: E.undo_ids([MC.tweak_id(m)], log), lambda res: _after_change(page, res))


class FixDialog(QDialog):
    """7.9: «Неправильно визначило?» — що це за пристрій насправді; за галочкою — анонімний звіт автору."""

    def __init__(self, page, devices: list):
        super().__init__(page)
        self.setWindowTitle(E.APP_TITLE)
        self.setMinimumWidth(520)
        self.devices = devices
        v = vbox(self, (26, 24, 26, 20), 10)
        v.addWidget(label(tr("v79m.wrong"), "h2"))
        v.addWidget(label(tr("v79m.fix_d"), "sub", wrap=True))
        self.dev = QComboBox()
        for d in devices:
            self.dev.addItem(f"{d['name']} · {MC.fix_key(d)}")
        v.addWidget(self.dev)
        self.kind = Segmented([tr(f"v79m.k_{k}") for k in MC.FIX_KINDS])
        v.addWidget(self.kind, 0, Qt.AlignmentFlag.AlignLeft)
        self.brand = QComboBox()
        self.brand.setEditable(True)
        self.brand.addItems(sorted(MC.BRANDS, key=str.lower))
        self.name = QLineEdit()
        for w, hint in ((self.brand.lineEdit(), "v79m.brand"), (self.name, "v79m.model")):
            w.setMaxLength(MC.MAX_LABEL)
            w.setPlaceholderText(tr(hint))
        v.addWidget(self.brand)
        v.addWidget(self.name)
        # 7.9 (аудит 2): «галочка» OptimaX — системну на темному тлі майже не видно; напис теж перемикає її
        self.share = Check()
        self.share.setAccessibleName(tr("v79m.share"))
        self.share_row = QWidget()
        sh = hbox(self.share_row, spacing=10)
        sh.addWidget(self.share, 0, Qt.AlignmentFlag.AlignTop)
        text = label(tr("v79m.share"), wrap=True)
        text.setCursor(Qt.CursorShape.PointingHandCursor)
        text.mouseReleaseEvent = lambda e: self.share.click() if e.button() == Qt.MouseButton.LeftButton else None
        sh.addWidget(text, 1)
        self.what = QPlainTextEdit()  # з прокруткою: у миші буває й 16 інтерфейсів
        self.what.setObjectName("log")
        self.what.setReadOnly(True)
        self.what.setFixedHeight(190)
        self.what.hide()
        v.addWidget(self.share_row)
        v.addWidget(self.what)
        h = hbox(spacing=8)
        self.auto = button(tr("v79m.auto"), "ghost", self._auto)
        h.addWidget(self.auto)
        h.addStretch()
        h.addWidget(button(tr("btn.cancel"), None, self.reject))
        ok = button(tr("v79m.save"), "primary", self._save)
        ok.setDefault(True)
        h.addWidget(ok)
        v.addLayout(h)
        self.dev.currentIndexChanged.connect(lambda _i: self._load())
        for sig in (self.kind.changed, self.brand.editTextChanged, self.name.textChanged, self.share.toggled):
            sig.connect(lambda *_: self._sync())
        self._load()

    def _load(self) -> None:
        d = self.devices[self.dev.currentIndex()]
        f = MC.fixes().get(MC.fix_key(d))
        self.kind.select(MC.FIX_KINDS.index(f["kind"] if f else "both" if d.get("unsure") else d["kind"]))
        self.brand.setEditText(d["vendor"] if d["vendor"] in MC.BRANDS or f and f["vendor"] else "")
        # назву Bluetooth-пристрою дає людина («Миша Олени») — сама собою в звіт автору вона не потрапляє
        self.name.setText("" if d.get("bus") == "bt" and not (f and f["name"]) else d["name"])
        self.shown = self.brand.currentText(), self.name.text(), f or {}
        self.auto.setVisible(f is not None)
        self._sync()

    def _answer(self) -> tuple:
        kind = next(k for k, b in zip(MC.FIX_KINDS, self.kind.btns) if b.isChecked())
        return self.devices[self.dev.currentIndex()], kind, self.brand.currentText(), self.name.text()

    def _payload(self) -> dict:
        import telemetry as TM
        return TM.device_payload(*self._answer())

    def _sync(self) -> None:
        import telemetry as TM
        self.share_row.setVisible(TM.enabled())
        self.what.setVisible(self.share.isChecked())
        if self.share.isChecked():
            self.what.setPlainText(TM.preview(self._payload()))
        QTimer.singleShot(0, self._fit)

    def _fit(self) -> None:
        self.layout().activate()
        self.resize(self.width(), self.layout().totalHeightForWidth(self.width()))

    def _save(self) -> None:
        if self.share.isChecked():
            import telemetry as TM
            TM.send(self._payload(), LOG.write, asked=True)
        d, kind, brand, name = self._answer()
        brand0, name0, f = self.shown
        # незмінене поле — не виправлення: інакше «2.4G Receiver» лишився б і тоді, коли миша прокинеться й назветься
        MC.set_fix(d, kind, f.get("vendor", "") if brand == brand0 else brand,
                   f.get("name", "") if name == name0 else name)
        self.accept()

    def _auto(self) -> None:
        MC.set_fix(self.devices[self.dev.currentIndex()])
        self.accept()


def fix_device(page) -> None:
    ms, seen, devices = page.ms, set(), []
    for d in (ms.get("devices") or []) + (ms.get("keyboards") or []):
        if (d["vid"] or d["pid"]) and MC.fix_key(d) not in seen:  # PS/2 коду не має — виправляти нічого
            seen.add(MC.fix_key(d))
            devices.append(d)
    if not devices:
        page.main.toast(tr("mouse.dev.none"), "warn")
        return
    if FixDialog(page, devices).exec() == QDialog.DialogCode.Accepted:
        refresh_devices(page)


def _tab(page, i: int) -> None:
    ms = page.ms
    ms["tab"] = i
    ms["tabs"].select(i)
    for j, w in enumerate(ms["panes"]):
        w.setVisible(j == i)


def build(page, v) -> None:
    """7.4: окремий розділ «Миша»: ліворуч — ваші пристрої (миші й клавіатури), праворуч — вибрана миша з
    вкладками «Продуктивність» (DPI, частота), «Перевірка» (слід і тест частоти), «Windows» (вказівник) і
    «Чутливість в іграх» (перерахунок)."""
    ms = page.ms = {"tab": 0}
    row = hbox(spacing=18)
    rail = card("card")
    rail.setFixedWidth(290)
    rv = vbox(rail, (14, 16, 14, 16), 8)
    rv.addWidget(label(tr("mouse.ui.yours"), "micro"))
    ms["dev_box"] = vbox(spacing=6)
    rv.addLayout(ms["dev_box"])
    rv.addSpacing(10)
    rv.addWidget(label(tr("mouse.ui.kbds"), "micro"))
    ms["kbd_box"] = vbox(spacing=6)
    rv.addLayout(ms["kbd_box"])
    rv.addSpacing(10)
    ms["dev_btn"] = button(tr("mouse.dev.refresh"), "ghost", lambda: refresh_devices(page))
    rv.addWidget(ms["dev_btn"], 0, Qt.AlignmentFlag.AlignLeft)
    ms["fix_btn"] = button(tr("v79m.wrong"), "ghost", lambda: fix_device(page))
    rv.addWidget(ms["fix_btn"], 0, Qt.AlignmentFlag.AlignLeft)
    rv.addWidget(label(tr("mouse.dev.note"), "desc", wrap=True))
    row.addWidget(rail, 0, Qt.AlignmentFlag.AlignTop)
    right = vbox(spacing=16)
    ms["hero_box"] = vbox(spacing=0)
    right.addLayout(ms["hero_box"])
    ms["tabs"] = Segmented([tr(f"mouse.ui.t_{k}") for k in ("perf", "test", "win", "conv")], shrink=True)
    ms["tabs"].changed.connect(lambda i: _tab(page, i))
    right.addWidget(ms["tabs"], 0, Qt.AlignmentFlag.AlignLeft)
    panes = []
    for fill in (None, _build_test, _build_win, _build_conv):
        w = QWidget()
        pv = vbox(w, (0, 0, 0, 0), 16)
        if fill is None:
            ms["detail_box"] = pv
        else:
            fill(page, pv)
        right.addWidget(w)
        panes.append(w)
    ms["panes"] = panes
    right.addStretch()
    row.addLayout(right, 1)
    v.addLayout(row)
    _tab(page, 0)
    refresh_devices(page)


def _build_test(page, v) -> None:
    ms = page.ms
    c, cv = page.section(v, tr("mouse.ui.trail"), tr("mouse.ui.trail_d"), "mouse")
    pad = hbox(margins=(14, 4, 14, 10))
    pad.addWidget(TrailPad(lambda vid, pid, hz: _pad_rate(page, vid, pid, hz)), 1)
    cv.addLayout(pad)
    # частота опитування
    c, cv = page.section(v, tr("mouse.poll.title"), tr("mouse.poll.sub"), "timer")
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


def _build_win(page, v) -> None:
    ms = page.ms
    c, cv = page.section(v, tr("mouse.win.title"), tr("mouse.win.sub"), "monitor")
    for key in ("speed", "accel"):
        row = vbox(margins=(14, 4, 14, 4), spacing=2)
        h = hbox(spacing=10)
        h.addWidget(label(tr(f"mouse.win.{key}"), "rowTitle", wrap=True), 1)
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


def _build_conv(page, v) -> None:
    ms = page.ms
    c, cv = page.section(v, tr("mouse.conv.title"), tr("mouse.conv.sub"), "gamepad")
    g = _grid()
    ms["dpi"] = QSpinBox()
    ms["dpi"].setRange(50, 64000)
    ms["dpi"].setSingleStep(50)
    ms["dpi"].setValue(800)
    ms["sens"] = QLineEdit("1")
    # 7.9 (аудит): QDoubleValidator з локаллю «кома» відкидав крапку — «0.35» ставало «035», тобто 35
    ms["sens"].setValidator(QRegularExpressionValidator(QRegularExpression(r"[0-9]{0,4}([.,][0-9]{0,4})?")))
    ms["from"], ms["to"] = QComboBox(), QComboBox()
    for cb in (ms["from"], ms["to"]):
        for gid, (name, _yaw) in MT.GAMES.items():
            cb.addItem(name, gid)
        # 7.9 (аудит 2): ширина за колонкою, а не за найдовшою назвою гри — інакше сторінка ширша за вікно
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(8)
    ms["to"].setCurrentIndex(list(MT.GAMES).index("valorant"))
    for i, (key, w) in enumerate((("dpi", ms["dpi"]), ("sens", ms["sens"]), ("from", ms["from"]),
                                  ("to", ms["to"]))):
        r, cc = divmod(i, 2)
        g.addWidget(label(tr(f"mouse.conv.{key}"), "muted", wrap=True), r, cc * 2)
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


class MousePage(QWidget):
    """7.4: «Миша» — окремий пункт меню під Hardware Center (раніше — розділ усередині нього)."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 0, 32, 24), 16)
        v.addWidget(page_header(tr("mouse.page.title"), tr("mouse.page.sub")))
        v.itemAt(0).widget().layout().setContentsMargins(0, 24, 0, 0)
        build(self, v)
        v.addStretch()
        outer.addWidget(scroller(body), 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        for k in ("speed_v", "accel_v"):  # 7.9 (аудит 2): у вузькому вікні значення — у два рядки, а не за край
            self.ms[k].setWordWrap(self.width() < 1000)

    def section(self, v, title: str, sub: str = None, icon: str = None):
        c, cv = section_card(title, sub, icon)
        v.addWidget(c)
        return c, cv

    def _note(self, text: str):
        n = label(text, "desc", wrap=True)
        n.setContentsMargins(14, 0, 14, 4)
        return n

    def run_bg(self, job, done) -> Worker:
        w = Worker(job)
        w.log.connect(LOG.write)
        w.result.connect(done)
        self.main._workers.add(w)
        w.finished.connect(lambda: self.main._workers.discard(w))
        w.start()
        return w

    def on_show(self):
        show(self)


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
                 ("F12", 0x58), 0.5, ("PrtSc", 0x137), ("ScrLk", 0x46), ("Pause", 0x45), 0.5] +
                 # 7.6: медіа-клавіші (на більшості клавіатур — Fn+F1…F12) над цифровим блоком
                 [(MT.MEDIA_KEYS[vk], MT.media_sc(vk)) for vk in (0xAD, 0xAE, 0xAF, 0xB3)])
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
                          ("Alt", 0x138, 1.25), ("Fn", MT.FN_SC, 1.25), ("Menu", 0x15D, 1.25), ("Ctrl", 0x11D, 1.25),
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
# 7.6: медіа-клавіші Qt -> віртуальний код Windows (коди тесту 0x200 | VK однакові й для Raw Input, і для Qt)
_QT_MEDIA = {Qt.Key.Key_VolumeMute.value: 0xAD, Qt.Key.Key_VolumeDown.value: 0xAE, Qt.Key.Key_VolumeUp.value: 0xAF,
             Qt.Key.Key_MediaNext.value: 0xB0, Qt.Key.Key_MediaPrevious.value: 0xB1, Qt.Key.Key_MediaStop.value: 0xB2,
             Qt.Key.Key_MediaTogglePlayPause.value: 0xB3, Qt.Key.Key_MediaPlay.value: 0xB3,
             Qt.Key.Key_LaunchMail.value: 0xB4, Qt.Key.Key_Calculator.value: 0xB7, Qt.Key.Key_HomePage.value: 0xAC,
             Qt.Key.Key_Search.value: 0xAA, Qt.Key.Key_Back.value: 0xA6, Qt.Key.Key_Forward.value: 0xA7,
             Qt.Key.Key_Refresh.value: 0xA8, Qt.Key.Key_Favorites.value: 0xAB}


EXTENDED_MOD = 0x01000000  # біт розширеної клавіші (KF_EXTENDED << 16) у nativeModifiers Qt під Windows


def sc_from_native(raw: int, mods: int = 0) -> int:
    """Скан-код set 1 з розширеним бітом 0x100 — з nativeScanCode / nativeModifiers події Qt.

    7.5.2: Qt з 6.7 віддає розширену клавішу як 0xE0xx, а не 0x1xx; маска 0x1FF цю ознаку губила, і Home/End,
    PgUp/PgDn, Ins/Del, стрілки, правий Ctrl/Alt світили цифровий блок і ліві клавіші (звіт: Hator HTK-520)."""
    raw = int(raw or 0)
    sc = raw & 0xFF
    if not sc:
        return 0
    ext = bool(raw & 0x100) or (raw & 0xFF00) == 0xE000 or bool(int(mods or 0) & EXTENDED_MOD)
    return sc | (0x100 if ext else 0)


def scan_code(e) -> int:
    """Скан-код клавіші події Qt (Windows: nativeScanCode з бітом розширеної клавіші 0x100)."""
    vk = _QT_MEDIA.get(e.key())
    if vk:
        return MT.media_sc(vk)
    if E.IS_WIN:
        try:
            mods = e.nativeModifiers()
        except (AttributeError, RuntimeError):
            mods = 0
        sc = sc_from_native(e.nativeScanCode(), mods)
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
        if MT.is_fn_layer(sc):  # медіа-клавіша прийшла — значить, Fn (через яку вона натиснута) працює
            self.down.add(MT.FN_SC)
            self.tested.add(MT.FN_SC)
        self.max_down = max(self.max_down, len(self.down - {MT.FN_SC}))
        self.last = sc

    def release(self, sc: int, t: float) -> None:
        self.down.discard(sc)
        self.tested.add(sc)  # PrtSc: Windows програмам часто шле лише відпускання
        if MT.is_fn_layer(sc):
            self.tested.add(MT.FN_SC)
            if not any(MT.is_fn_layer(k) for k in self.down):
                self.down.discard(MT.FN_SC)
        self.released_at[sc] = t

    def reset(self) -> None:
        self.__init__()


def key_label(sc: int) -> str:
    if MT.is_fn_layer(sc):
        return "Fn + " + MT.MEDIA_KEYS.get(sc & 0xFF, f"0x{sc & 0xFF:X}")
    if sc == 0x15C:  # правий Win (на більшості клавіатур на його місці Fn)
        return "Win"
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
        self.raw = self.raw_filter = None
        self._sync()

    def showEvent(self, e):
        super().showEvent(e)
        # 7.6: PrtSc (у Windows 11 його забирають «Ножиці») і Win — через Raw Input; решту дає Qt
        if E.IS_WIN and self.raw is None:
            self.raw = MT.RawKeyboard(self._raw_key)
            if self.raw.start(int(self.winId())):
                self.raw_filter = _RawFilter(self.raw)
                QCoreApplication.instance().installNativeEventFilter(self.raw_filter)

    def done(self, r):
        if self.raw is not None:
            if self.raw_filter is not None:
                QCoreApplication.instance().removeNativeEventFilter(self.raw_filter)
            self.raw.stop()
            self.raw = self.raw_filter = None
        super().done(r)

    def _raw_key(self, sc: int, down: bool):
        (self.st.press if down else self.st.release)(sc, time.perf_counter())
        self._sync()

    def _reset(self):
        self.st.reset()
        self._sync()

    def _sync(self):
        total = len({k[5] for k in KEYS})
        n = len(self.st.tested & {k[5] for k in KEYS})
        self.info.setText(tr("kbt.count", n=n, total=total, now=len(self.st.down - {MT.FN_SC}), max=self.st.max_down))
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
