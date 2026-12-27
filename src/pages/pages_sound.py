"""
OptimaX 7.9 — сторінка «Звук»: навушники, мікрофон, саундпад, плагіни. Логіка — у src/sound (soundcfg, soundengine,
soundboard); тут лише інтерфейс. Стан пишеться одразу, у файли двигуна — з невеликою затримкою, щоб під час руху
повзунка не перечитувати конфігурацію на кожен піксель.
"""
from __future__ import annotations

import math

import time
import uuid

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QAbstractButton, QComboBox, QDialog, QFileDialog, QFrame, QInputDialog, QLineEdit, QMenu,
                             QSizePolicy, QSlider, QWidget)

import engine as E
import hotkeys as HK
import soundboard as SB
import soundcfg as SC
import sounddev as SD
import soundengine as SE
from game_ui import HeroCard, Readout
from i18n import tr
from pages_toolhub import Tile, TileGrid
from ui_kit import (T, Ask, FlowLayout, Segmented, Switch, button, chip, clear_layout, hbox, icon_pixmap, label,
                    make_font, mix, page_header, qc, scroller, section_card, vbox)

TABS = ("out", "mic", "board", "plug")
VOICE_ICONS = {"raw": "power", "clean": "sparkle", "team": "gamepad", "stream": "monitor", "podcast": "doc",
               "host": "pulse", "noisy": "block", "mine": "wand"}
FX_ICONS = {"none": "power", "giant": "bars", "helium": "rocket", "robot": "chip", "radio": "phone",
            "megaphone": "bolt", "cave": "globe", "echo": "pulse", "demon": "moon"}


def fmt_f(f: float) -> str:
    return tr("snd.khz", v=f"{f / 1000:.1f}".rstrip("0").rstrip(".")) if f >= 1000 else tr("snd.hz", v=round(f))


def pct(x: float) -> str:
    return f"{round(x * 100)} %" if x > 0.004 else tr("snd.v.off")


def fmt_db(g: float) -> str:
    return tr("snd.db", v=f"{g:+.1f}" if abs(g) > 0.04 else "0")


class EqGraph(QWidget):
    """Крива еквалайзера. Точки — рухомі; за межами вікна нічого не рахує, малює лише коли щось змінилось."""
    changed = pyqtSignal()   # точку рухають / додали / прибрали
    picked = pyqtSignal()
    ZONES = (("sub", 20, 60), ("bass", 60, 250), ("mid", 250, 1800), ("pres", 1800, 6000), ("air", 6000, 20000))
    L, R, TOP, BOT = 40, 14, 26, 22

    def __init__(self, focus: str = "pres"):
        super().__init__()
        self.bands, self.base = [], []  # base — спільна крива, коли правимо одне вухо
        self.sel, self.drag, self.focus_zone, self.on = -1, -1, focus, True
        self.setMinimumHeight(270)
        self.setMouseTracking(True)
        self.setToolTip(tr("snd.eq_tip"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(tr("snd.o.on"))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_bands(self, bands: list, base: list = ()) -> None:
        self.bands, self.base = [list(b) for b in bands], [list(b) for b in base]
        self.sel = min(self.sel, len(self.bands) - 1)
        if self.sel < 0 and self.bands:
            self.sel = 0
        self.update()

    def x(self, f):
        return self.L + (self.width() - self.L - self.R) * math.log(f / SC.F_MIN) / math.log(SC.F_MAX / SC.F_MIN)

    def y(self, g):
        h = self.height() - self.TOP - self.BOT
        return self.TOP + h * (0.5 - g / (2 * SC.G_MAX + 2))

    def _f(self, x):
        k = (x - self.L) / max(1, self.width() - self.L - self.R)
        return min(SC.F_MAX, max(SC.F_MIN, SC.F_MIN * (SC.F_MAX / SC.F_MIN) ** k))

    def _g(self, y):
        h = self.height() - self.TOP - self.BOT
        return min(SC.G_MAX, max(-SC.G_MAX, (0.5 - (y - self.TOP) / h) * (2 * SC.G_MAX + 2)))

    def _pos(self, b):
        return QPointF(self.x(b[1]), self.y(b[2] if b[0] in ("PK", "LS", "HS") else 0))

    def _at(self, p) -> int:
        d = [(math.hypot(self._pos(b).x() - p.x(), self._pos(b).y() - p.y()), i) for i, b in enumerate(self.bands)]
        near = min(d, default=(99, -1))
        return near[1] if near[0] < 16 else -1

    def keyPressEvent(self, e):
        """Стрілки рухають вибрану точку, Page Up / Down — вибирають іншу, Delete — прибирає."""
        k, n = e.key(), len(self.bands)
        if not n or not 0 <= self.sel < n:
            return super().keyPressEvent(e)
        b = self.bands[self.sel]
        if k in (Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
            self.sel = (self.sel + (1 if k == Qt.Key.Key_PageDown else -1)) % n
            self.picked.emit()
            self.update()
            return
        if k == Qt.Key.Key_Delete:
            self.remove(self.sel)
            return
        if k in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            b[1] = round(min(SC.F_MAX, max(SC.F_MIN, b[1] * (1.03 if k == Qt.Key.Key_Right else 1 / 1.03))), 1)
        elif k in (Qt.Key.Key_Up, Qt.Key.Key_Down) and b[0] in ("PK", "LS", "HS"):
            b[2] = round(min(SC.G_MAX, max(-SC.G_MAX, b[2] + (0.5 if k == Qt.Key.Key_Up else -0.5))), 1)
        else:
            return super().keyPressEvent(e)
        self.changed.emit()
        self.update()

    def mousePressEvent(self, e):
        i = self._at(e.position())
        if e.button() == Qt.MouseButton.LeftButton and i >= 0:
            self.sel = self.drag = i
            self.picked.emit()
            self.update()

    def mouseMoveEvent(self, e):
        if self.drag < 0:
            self.setCursor(Qt.CursorShape.SizeAllCursor if self._at(e.position()) >= 0 else Qt.CursorShape.ArrowCursor)
            return
        b = self.bands[self.drag]
        b[1] = round(self._f(e.position().x()), 1)
        if b[0] in ("PK", "LS", "HS"):
            b[2] = round(self._g(e.position().y()), 1)
        self.changed.emit()
        self.update()

    def mouseReleaseEvent(self, _e):
        self.drag = -1

    def mouseDoubleClickEvent(self, e):
        i = self._at(e.position())
        if i >= 0:
            self.remove(i)
        elif len(self.bands) < SC.BANDS_MAX:
            self.bands.append(["PK", round(self._f(e.position().x()), 1), round(self._g(e.position().y()), 1), 1.0])
            self.sel = len(self.bands) - 1
            self.changed.emit()
            self.picked.emit()
            self.update()

    def remove(self, i: int) -> None:
        if 0 <= i < len(self.bands):
            self.bands.pop(i)
            self.sel, self.drag = min(self.sel, len(self.bands) - 1), -1
            self.changed.emit()
            self.picked.emit()
            self.update()

    def wheelEvent(self, e):
        i = self._at(e.position())
        if i < 0:
            e.ignore()  # не над точкою — гортаємо сторінку
            return
        self.sel = i
        b = self.bands[i]
        b[3] = round(min(10.0, max(0.2, b[3] * (1.12 if e.angleDelta().y() > 0 else 1 / 1.12))), 2)
        self.changed.emit()
        self.picked.emit()
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x0, x1 = self.L, self.width() - self.R
        y0, y1 = self.TOP, self.height() - self.BOT
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["logbg"]))
        p.drawRoundedRect(QRectF(x0, y0, x1 - x0, y1 - y0), 8, 8)
        for z, a, b in self.ZONES:
            r = QRectF(self.x(a), y0, self.x(b) - self.x(a), y1 - y0)
            if z == self.focus_zone:
                p.setBrush(qc("acc", 16))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRect(r)
            p.setFont(make_font(11))
            p.setPen(QColor(T["sub" if z == self.focus_zone else "mute"]))
            p.drawText(QRectF(r.x(), 4, r.width(), 18), Qt.AlignmentFlag.AlignCenter, tr(f"snd.z.{z}"))
        p.setFont(make_font(10, mono=True))
        for g in (-12, -6, 0, 6, 12):
            y = self.y(g)
            p.setPen(QPen(QColor(T["line3" if g == 0 else "line"]), 1))
            p.drawLine(QPointF(x0, y), QPointF(x1, y))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(0, y - 8, self.L - 8, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       f"{g:+d}" if g else "0")
        for f, t in ((50, "50"), (100, "100"), (200, "200"), (500, "500"), (1000, "1k"), (2000, "2k"), (5000, "5k"),
                     (10000, "10k")):
            x = self.x(f)
            p.setPen(QPen(QColor(T["line"]), 1))
            p.drawLine(QPointF(x, y0), QPointF(x, y1))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(x - 24, y1 + 4, 48, 14), Qt.AlignmentFlag.AlignCenter, t)
        p.setClipRect(QRectF(x0, y0, x1 - x0, y1 - y0))
        resp = SC.response(self.base + self.bands)
        path = QPainterPath()
        for i, (f, g) in enumerate(zip(SC.GRID, resp)):
            pt = QPointF(self.x(f), self.y(g))
            path.lineTo(pt) if i else path.moveTo(pt)
        fill = QPainterPath(path)
        fill.lineTo(x1, self.y(0))
        fill.lineTo(x0, self.y(0))
        p.fillPath(fill, qc("acc" if self.on else "mute", 44))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self.base:
            b = QPainterPath()
            for i, (f, g) in enumerate(zip(SC.GRID, SC.response(self.base))):
                b.lineTo(self.x(f), self.y(g)) if i else b.moveTo(self.x(f), self.y(g))
            p.setPen(QPen(QColor(T["line3"]), 1.2, Qt.PenStyle.DashLine))
            p.drawPath(b)
        p.setPen(QPen(QColor(T["acc" if self.on else "mute"]), 2.2))
        p.drawPath(path)
        p.setClipping(False)
        p.setFont(make_font(11, mono=True))
        for i, b in enumerate(self.bands):
            c = self._pos(b)
            on = i == self.sel
            p.setPen(QPen(QColor(T["acc" if self.on else "mute"]), 2))
            p.setBrush(QColor(T["acc" if on and self.on else "surf"]))
            p.drawEllipse(c, 10, 10)
            if on and self.hasFocus():
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor(T["sub"]), 1, Qt.PenStyle.DotLine))
                p.drawEllipse(c, 14, 14)
            p.setPen(QColor("#FFFFFF" if on and self.on else T["text"]))
            p.drawText(QRectF(c.x() - 10, c.y() - 10, 20, 20), Qt.AlignmentFlag.AlignCenter, str(i + 1))
        p.end()


class Level(QWidget):
    """Рівень −60…0 дБ поділками, як шкала в шапці."""

    def __init__(self):
        super().__init__()
        self.v = 0.0
        self.setFixedHeight(16)
        self.setMinimumWidth(120)

    def put(self, amp: float) -> None:
        k = min(1.0, max(0.0, 1 + 20 * math.log10(max(amp, 1e-4)) / 60))
        v = max(k, self.v - 0.05)
        if abs(v - self.v) > 0.003:
            self.v = v
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        n = max(12, self.width() // 6)
        for i in range(n):
            k = i / n
            on = k < self.v
            p.setPen(QPen(QColor(T["bad" if k > 0.95 else "acc"]) if on else QColor(T["line2"]), 2))
            x = 1 + i * 6
            p.drawLine(QPointF(x, 14), QPointF(x, 3 if i % 5 == 0 else 6))
        p.end()


class Param(QWidget):
    """Повзунок: назва, пояснення, значення моноширинним."""
    moved = pyqtSignal(float)

    def __init__(self, title: str, lo: float, hi: float, fmt, desc: str = "", log: bool = False, steps: int = 200):
        super().__init__()
        self.lo, self.hi, self.fmt, self.log, self.steps = lo, hi, fmt, log, steps
        v = vbox(self, spacing=4)
        h = hbox(spacing=8)
        h.addWidget(label(title, "rowTitle"))
        h.addStretch()
        self.val = label("", "gcount")
        h.addWidget(self.val)
        v.addLayout(h)
        self.s = QSlider(Qt.Orientation.Horizontal)
        self.s.setRange(0, steps)
        self.s.setAccessibleName(title)
        self.s.wheelEvent = lambda e: e.ignore()  # гортання сторінки не має змінювати звук
        v.addWidget(self.s)
        if desc:
            v.addWidget(label(desc, "desc", wrap=True))
        self.s.valueChanged.connect(self._moved)

    def value(self) -> float:
        k = self.s.value() / self.steps
        return self.lo * (self.hi / self.lo) ** k if self.log else self.lo + (self.hi - self.lo) * k

    def set(self, v: float) -> None:
        k = math.log(v / self.lo) / math.log(self.hi / self.lo) if self.log else (v - self.lo) / (self.hi - self.lo)
        self.s.blockSignals(True)
        self.s.setValue(round(min(1.0, max(0.0, k)) * self.steps))
        self.s.blockSignals(False)
        self.val.setText(self.fmt(v))

    def _moved(self, _v):
        v = self.value()
        self.val.setText(self.fmt(v))
        self.moved.emit(v)


class PickTile(Tile):
    """Плитка вибору: одна з кількох. Вибрана — з червоною рискою, як розділ у меню."""

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.isChecked():
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            p.setPen(QPen(QColor(T["acc"]), 1.6))
            p.setBrush(qc("acc", 14))
            p.drawRoundedRect(r, 14, 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["acc"]))
            p.drawRoundedRect(QRectF(1, r.center().y() - 14, 3, 28), 1.5, 1.5)
            p.end()


class BandPanel(QWidget):
    """Крива й керування вибраною точкою — для навушників і для мікрофона."""
    changed = pyqtSignal()

    def __init__(self, focus: str = "pres"):
        super().__init__()
        v = vbox(self, spacing=12)
        self.g = EqGraph(focus)
        v.addWidget(self.g)
        h = hbox(spacing=12)
        self.kind = Segmented([tr(f"snd.k.{k}") for k in SC.KINDS], shrink=True)
        h.addWidget(self.kind)
        h.addStretch()
        self.rm = button(tr("snd.reset_band"), "ghost", lambda: self.g.remove(self.g.sel))
        h.addWidget(self.rm)
        v.addLayout(h)
        row = hbox(spacing=24)
        self.f = Param(tr("snd.f"), SC.F_MIN, SC.F_MAX, fmt_f, log=True, steps=400)
        self.gain = Param(tr("snd.gain"), -SC.G_MAX, SC.G_MAX, fmt_db, steps=300)
        self.q = Param(tr("snd.q"), 0.2, 10, lambda x: f"{x:.2f}", log=True)
        for w in (self.f, self.gain, self.q):
            row.addWidget(w, 1)
        v.addLayout(row)
        self.g.changed.connect(self._graph)
        self.g.picked.connect(self.sync)
        self.kind.changed.connect(lambda i: self._set(0, SC.KINDS[i]))
        for i, w in ((1, self.f), (2, self.gain), (3, self.q)):
            w.moved.connect(lambda x, i=i: self._set(i, round(x, 1 if i < 3 else 2)))

    def _graph(self):
        self.sync()
        self.changed.emit()

    def _set(self, i: int, v) -> None:
        if 0 <= self.g.sel < len(self.g.bands):
            self.g.bands[self.g.sel][i] = v
            self.g.update()
            self.changed.emit()

    def set_bands(self, bands, base=()) -> None:
        self.g.set_bands(bands, base)
        self.sync()

    def sync(self) -> None:
        ok = 0 <= self.g.sel < len(self.g.bands)
        for w in (self.kind, self.f, self.gain, self.q, self.rm):
            w.setEnabled(ok)
        if ok:
            k, f, g, q = self.g.bands[self.g.sel]
            self.kind.select(SC.KINDS.index(k))
            self.f.set(f)
            self.gain.set(g)
            self.gain.setEnabled(k in ("PK", "LS", "HS"))
            self.q.set(q)


class SoundTile(QAbstractButton):
    """Звук саундпада: назва, тривалість, клавіша; поки грає — заповнюється."""
    W, H = 190, 74
    assign = pyqtSignal()

    def __init__(self, x: dict):
        super().__init__()
        self.chip = QRectF()
        self.x, self.t0 = x, 0.0
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(x["name"])
        self.setToolTip(tr("snd.sb.how"))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 12, 12)
        p.fillPath(path, mix(QColor(T["surf2"]), QColor(T["hover"]), 0.8 if self.underMouse() else 0.0))
        if self.t0:
            k = min(1.0, (time.monotonic() - self.t0) / max(0.1, self.x["sec"]))
            p.setClipPath(path)
            p.fillRect(QRectF(r.x(), r.y(), r.width() * k, r.height()), qc("acc", 46))
            p.setClipping(False)
        p.setPen(QPen(QColor(T["acc" if self.t0 or self.hasFocus() else "line2"]), 1.2))
        p.drawPath(path)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(14))
        p.drawText(QRectF(14, 12, r.width() - 26, 22), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.x["name"], Qt.TextElideMode.ElideRight, int(r.width() - 26)))
        p.setFont(make_font(11, mono=True))
        p.setPen(QColor(T["mute"]))
        s = int(round(self.x["sec"]))
        p.drawText(QRectF(14, 42, 60, 18), Qt.AlignmentFlag.AlignVCenter, f"{s // 60}:{s % 60:02d}")
        key = SB.key_text(self.x["key"]) or tr("snd.sb.key_none")
        w = p.fontMetrics().horizontalAdvance(key) + 14
        self.chip = k = QRectF(r.right() - w - 12, 42, w, 20)
        p.setPen(QPen(QColor(T["line3" if self.x["key"] else "line2"]), 1))
        p.setBrush(QColor(T["surf"]))
        p.drawRoundedRect(k, 5, 5)
        p.setPen(QColor(T["sub" if self.x["key"] else "mute"]))
        p.drawText(k, Qt.AlignmentFlag.AlignCenter, key)
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.chip.contains(e.position()):
            self.assign.emit()  # 7.9: клавіша — натисканням на неї, а не лише з меню правої кнопки
            return
        super().mousePressEvent(e)


class KeyDialog(QDialog):
    """Чекає на одну клавішу. key — результат для soundcfg.clean_key."""

    def __init__(self, parent, name: str, check, has: bool = False):
        super().__init__(parent)
        self.key, self.check = None, check
        self.setWindowTitle(E.APP_TITLE)
        self.setMinimumWidth(460)
        v = vbox(self, (24, 22, 24, 20), 10)
        v.addWidget(label(tr("snd.sb.key_t", name=name), "h2", wrap=True))
        v.addWidget(label(tr("snd.sb.key_d"), "sub", wrap=True))
        self.err = label("", "warnNote", wrap=True)
        v.addWidget(self.err)
        h = hbox()
        if has:  # accept без клавіші — прибрати призначену
            b = button(tr("snd.sb.key_off"), "ghost", self.accept)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            h.addWidget(b)
        h.addStretch()
        b = button(tr("btn.cancel"), None, self.reject)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        h.addWidget(b)
        v.addLayout(h)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        if e.key() in (Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Shift, Qt.Key.Key_Meta, Qt.Key.Key_AltGr):
            return
        m = e.modifiers()
        mods = sum(bit for bit, q in ((2, Qt.KeyboardModifier.ControlModifier), (1, Qt.KeyboardModifier.AltModifier),
                                      (4, Qt.KeyboardModifier.ShiftModifier)) if m & q)
        vk = e.nativeVirtualKey() if E.IS_WIN else 0
        if not vk:
            k = e.key()
            f1 = Qt.Key.Key_F1.value
            vk = 0x70 + k - f1 if f1 <= k <= f1 + 23 else k if 0x30 <= k <= 0x5A else 0
        key = SC.clean_key([mods, int(vk)])
        bad = "snd.sb.key_bad" if not key else "snd.sb.key_taken" if self.check(key) else ""
        if bad:
            self.err.setText(tr(bad))
            return
        self.key = key
        self.accept()


class SoundPage(QWidget):
    ended = pyqtSignal(str)
    hot = pyqtSignal(str)

    def __init__(self, main):
        super().__init__()
        self.main = main
        self.s = SE.state()
        self.st = SE.status()
        self.player = SB.Player(self.ended.emit)
        self.keys = None
        self._seen, self._seen_t, self._busy = None, 0.0, False
        self.save_t = QTimer(self)
        self.save_t.setSingleShot(True)
        self.save_t.timeout.connect(self._flush)
        self.vol_t = QTimer(self)  # гучність — виклик Windows: не на кожен крок повзунка
        self.vol_t.setSingleShot(True)
        self.vol_t.timeout.connect(self._set_volume)
        self._vol, self._learning = {}, False
        self.dev_t = QTimer(self)
        self.dev_t.timeout.connect(self._watch_devices)
        self.tick = QTimer(self)
        self.tick.timeout.connect(self._tick)
        self.ended.connect(self._on_end)
        self.hot.connect(self._on_key)
        self.setAcceptDrops(True)
        self._unheard = ("", 0.0)  # чому саундпада не чути: причина й коли про неї сказали
        self._sent = 0.0  # коли востаннє щось змінили

        outer = vbox(self)
        self.seg = Segmented([tr(f"snd.t.{t}") for t in TABS])
        self.seg.changed.connect(lambda i: self.show_tab(TABS[i]))
        self.header = page_header(tr("nav.sound"), tr("snd.sub"), self.seg)
        outer.addWidget(self.header)
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        v.addWidget(self._hero())
        self.tabs = {}
        for t in TABS:
            w = QWidget()
            getattr(self, f"_tab_{t}")(vbox(w, spacing=14))
            w.setVisible(t == "out")
            self.tabs[t] = w
            v.addWidget(w)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.tab = "out"
        self.sync()
        self.rekey()

    # ── шапка: двигун ──
    def _hero(self):
        self.hero = HeroCard()
        v = vbox(self.hero, (24, 20, 24, 20), 10)
        h = hbox(spacing=28)
        self.h_t = label("", "h1")
        h.addWidget(self.h_t, 1)
        self.r = {k: Readout(tr(f"snd.r.{k}"), px=16) for k in ("out", "mic", "board")}
        for w in self.r.values():
            h.addWidget(w)
        v.addLayout(h)
        self.h_d = label("", "sub", wrap=True)
        v.addWidget(self.h_d)
        b = hbox(spacing=10)
        self.b_main = button("", "primary", self._main)
        self.b_main.setMinimumWidth(190)
        self.b_devs = button(tr("snd.b.devs"), None, self._devices)
        for w in (self.b_main, self.b_devs):
            b.addWidget(w)
        b.addStretch()
        v.addLayout(b)
        self.h_warn = label("", "warnNote", wrap=True)
        v.addWidget(self.h_warn)
        return self.hero

    def _job(self, job, ok: str, btn=None, then=None):
        if self._busy:
            return
        self._busy = True

        def done(r):
            self._busy = False
            r = r if isinstance(r, dict) else {"ok": False}
            self.st = SE.status()
            self.fill_devices()
            self.sync()
            good = bool(r.get("ok"))
            text = (r.get("note") or ok) if good else str(r.get("error") or tr("snd.fail"))
            self.main.toast(text, "bad" if not good else "warn" if r.get("note") else "ok")
            if then and r.get("ok"):
                then()
        def full(log, p):
            r = job(log, p)
            SE.settle()
            return r
        self.main.run_quick(tr("nav.sound"), full, busy=btn, silent=True, on_done=done)

    def _first_on(self):
        """Щойно ввімкнений двигун без жодного напряму нічого не робив би — вмикаємо обидва."""
        if not (self.s["on"] or self.s["mic_on"]):
            self.s.update(on=True, mic_on=self.st["tool"])
            self.commit()
            self.sync()

    def _main(self):
        if self.st["active"]:
            self._job(lambda log, p: SE.disable(log), tr("snd.toast_off"), self.b_main)
        else:
            self._job(lambda log, p: SE.enable(log), tr("snd.toast_on"), self.b_main, self._first_on)

    def _devices(self):
        self._job(lambda log, p: SE.enable(log), tr("snd.toast_devs"), self.b_devs, self.commit)

    # ── спільне ──
    def commit(self) -> None:
        """Зберегти стан і за мить передати двигуну."""
        self.s = SC.clean(self.s)
        now, last = time.monotonic(), self._sent
        self._sent = now
        self.save_t.start(120 if now - last < 0.3 else 0)  # натиснули раз — одразу; ведуть повзунок — не частіше

    def _flush(self) -> None:
        SE.save(self.s)
        if (self.st["active"] or SE.demo()) and not self._learning:  # під час запису «Мого голосу» обробки немає
            s = SE.effective(SC.clean(self.s))
            self.main.run_quick(tr("nav.sound"), lambda log, p: SE.apply(s, log), silent=True)
        self.show_game()

    def show_game(self) -> None:
        """Поки йде гра, звучить її пресет, а на сторінці — ваш: сказати про це."""
        on = bool(SE.GAME and self.s["on"] and self.s["auto"] and self.st["active"])
        self.game.setText(tr("snd.game_now", name=tr(f"snd.p.{SE.GAME}")) if on else "")
        self.game.setVisible(on)

    def _device_row(self, kind: str):
        h = hbox(spacing=12)
        cb = QComboBox()
        cb.setAccessibleName(tr("snd.t.out" if kind == "out" else "snd.t.mic"))
        cb.setMinimumWidth(300)
        cb.currentIndexChanged.connect(lambda i: self._pick_device(kind, cb.itemData(i)))
        h.addWidget(cb, 1)
        vol = Param(tr("snd.vol"), 0, 1, lambda x: f"{round(x * 100)} %", steps=100)
        vol.setFixedWidth(260)
        vol.moved.connect(lambda x: (self._vol.__setitem__(kind, x), self.vol_t.start(40)))
        h.addWidget(vol)
        b = button(tr("snd.fd.b"), "ghost", lambda: self._find(b))
        b.setToolTip(tr("snd.fd.tip"))
        h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        warn = label("", "warnNote", wrap=True)
        setattr(self, f"cb_{kind}", cb)
        setattr(self, f"vol_{kind}", vol)
        setattr(self, f"warn_{kind}", warn)
        return h, warn

    def _find(self, btn) -> None:
        def done(r):
            r = r if isinstance(r, dict) and r.get("text") else {"text": tr("snd.fail")}
            self.on_show()
            self.main.toast(r["text"], "ok" if r.get("ok") else "warn")
        self.main.run_quick(tr("snd.fd.b"), lambda log, p: SD.find(log), busy=btn, silent=True, on_done=done)

    def _set_volume(self) -> None:
        todo, self._vol = self._vol, {}
        for kind, x in todo.items():
            SE.volume(kind, self.s[f"{kind}_dev"], x)

    def _watch_devices(self) -> None:
        """Навушники під'єднали чи від'єднали, поки сторінка відкрита."""
        if not self._busy and not any(getattr(self, f"cb_{k}").view().isVisible() for k in ("out", "mic")):
            if {k: SE.devices(k) for k in ("out", "mic")} != self.devs:
                self.fill_devices()

    def fill_devices(self) -> None:
        self.devs = {k: SE.devices(k) for k in ("out", "mic")}
        for kind, ds in self.devs.items():
            cb = getattr(self, f"cb_{kind}")
            cb.blockSignals(True)
            cb.clear()
            cb.addItem(tr("snd.dev_all"), "")
            for d in ds:
                name = d["name"] + (f"  ·  {tr('snd.l.' + d['link'])}" if d["link"] else "")
                cb.addItem(name if d["on"] or not self.st["active"] else tr("snd.dev_off", name=name), d["id"])
            sel = self.s[f"{kind}_dev"]
            if sel and cb.findData(sel) < 0:  # вибраний пристрій від'єднано: видно це, і можна вибрати інший
                name = next((d["name"] for d in SE.devices(kind, True) if d["id"] == sel), tr(f"snd.t.{kind}"))
                cb.addItem(tr("snd.dev_away", name=name), sel)
            cb.setCurrentIndex(max(0, cb.findData(sel)))
            cb.blockSignals(False)
            self._device_state(kind)
        self.b_devs.setVisible(self.st["active"] and any(not d["on"] for ds in self.devs.values() for d in ds))

    def _device_state(self, kind: str) -> None:
        cur = self.s[f"{kind}_dev"]
        ds = [d for d in self.devs[kind] if (d["id"] == cur if cur else d["default"])]
        w = getattr(self, f"warn_{kind}")
        away = bool(cur) and not ds
        way = ds[0]["link"] if ds else ""
        call = way == "bt_call" if kind == "out" else way.startswith("bt")
        off = bool(self.st["active"] and ds and not ds[0]["on"])
        w.setText(tr("snd.dev_away_d" if away else "snd.dev_warn" if off else f"snd.bt_{kind}"))
        w.setVisible(away or off or call)
        vol = SE.volume(kind, cur)
        sl = getattr(self, f"vol_{kind}")
        sl.setEnabled(vol is not None)
        sl.set(vol or 0.0)

    def _pick_device(self, kind: str, guid) -> None:
        self.s[f"{kind}_dev"] = guid or ""
        self.commit()
        self._device_state(kind)

    def _switch(self, text: str, key: str, desc: str = ""):
        h = hbox(spacing=12)
        sw = Switch()
        sw.setAccessibleName(text)

        def flip(on):
            self.s[key] = bool(on)
            self.commit()
            self.sync()
        sw.clicked.connect(flip)
        h.addWidget(sw, 0, Qt.AlignmentFlag.AlignTop if desc else Qt.AlignmentFlag.AlignVCenter)
        t = vbox(spacing=2)
        t.addWidget(label(text, "rowTitle"))
        if desc:
            t.addWidget(label(desc, "desc", wrap=True))
        h.addLayout(t, 1)
        return h, sw

    # ── навушники ──
    def _tab_out(self, v):
        c, cv = section_card(tr("snd.t.out"), None, "sound")
        box = vbox(margins=(14, 0, 14, 10), spacing=12)
        dev, warn = self._device_row("out")
        box.addLayout(dev)
        box.addWidget(warn)
        self.game = label("", "warnNote", wrap=True)
        self.game.hide()
        box.addWidget(self.game)
        sw = hbox(spacing=24)
        a, self.sw_on = self._switch(tr("snd.o.on"), "on", tr("snd.note_eq"))
        b, self.sw_auto = self._switch(tr("snd.o.auto"), "auto", tr("snd.o.auto_d"))
        sw.addLayout(a, 1)
        sw.addLayout(b, 1)
        box.addLayout(sw)
        cv.addLayout(box)
        v.addWidget(c)

        self.chips = {}
        self.grp = Segmented([tr(f"snd.g.{g}") for g in (*SC.GROUPS, "own")])
        self.grp.changed.connect(self._show_group)
        gh = hbox(spacing=10)
        gh.addWidget(self.grp)
        gh.addStretch()
        self.b_save = button(tr("snd.save_as"), None, self._save_own)
        self.b_del = button(tr("snd.del_own"), "ghost", self._del_own)
        gh.addWidget(self.b_del)
        gh.addWidget(self.b_save)
        v.addLayout(gh)
        self.flows = {}
        for g in (*SC.GROUPS, "own"):
            w = QWidget()
            f = FlowLayout(w, 8, 8)
            f.setContentsMargins(0, 0, 0, 0)
            for name in SC.GROUPS.get(g, ()):
                f.addWidget(self._chip(name, tr(f"snd.p.{name}")))
            self.flows[g] = (w, f)
            v.addWidget(w)

        c, cv = section_card("", None)
        clear_layout(cv)
        box = vbox(margins=(16, 4, 16, 14), spacing=12)
        h = hbox(spacing=12)
        t = vbox(spacing=2)
        self.p_t = label("", "h2")
        self.p_d = label("", "desc", wrap=True)
        t.addWidget(self.p_t)
        t.addWidget(self.p_d)
        h.addLayout(t, 1)
        self.r_pre = Readout(tr("snd.pre"), px=16)
        h.addWidget(self.r_pre)
        self.ear = Segmented([tr(f"snd.ear.{e}") for e in SC.EARS])
        self.ear.setToolTip(tr("snd.ear_tip"))
        self.ear.changed.connect(self._set_ear)
        h.addWidget(self.ear)
        box.addLayout(h)
        self.eq = BandPanel()
        self.eq.changed.connect(self._eq_changed)
        box.addWidget(self.eq)
        ln = QFrame()
        ln.setObjectName("gline")
        ln.setFixedHeight(1)
        box.addWidget(ln)
        row = hbox(spacing=24)
        self.tone = {}
        for k in ("bass", "voice", "wide", "night"):
            w = Param(tr(f"snd.tn.{k}"), 0, 1, pct, steps=100)
            w.moved.connect(lambda x, k=k: self._tone(k, x))
            self.tone[k] = w
            row.addWidget(w, 1)
        box.addLayout(row)
        cv.addLayout(box)
        v.addWidget(c)

    def _chip(self, name: str, text: str):
        b = chip(text)
        b.clicked.connect(lambda _=False: self._preset(name))
        self.chips[name] = b
        return b

    def _show_group(self, i: int) -> None:
        cur = (*SC.GROUPS, "own")[i]
        for g, (w, _f) in self.flows.items():
            w.setVisible(g == cur)

    def _fill_own(self) -> None:
        _w, f = self.flows["own"]
        ids = {o["id"] for o in self.s["own"]}
        for name in [n for n in self.chips if n not in SC.PRESETS and n not in ids]:
            self.chips.pop(name).deleteLater()
        for o in self.s["own"]:
            if o["id"] not in self.chips:
                f.addWidget(self._chip(o["id"], o["name"]))

    def _preset(self, name: str) -> None:
        self.s = SC.choose_preset(self.s, name)
        self.s["on"] = True
        self.commit()
        self.sync()

    def _set_ear(self, i: int) -> None:
        self.s["ear"] = SC.EARS[i]
        self.commit()
        self.sync()

    def _eq_changed(self) -> None:
        self.s["bands"][self.s["ear"]] = [list(b) for b in self.eq.g.bands]
        if self.s["ear"] == "both":
            self.s["preset"] = "custom"
        self.commit()
        self._sync_preset()

    def _tone(self, k: str, x: float) -> None:
        self.s["tone"][k] = x
        self.commit()
        self.r_pre.set(fmt_db(SC.preamp(self.s)))

    def _save_own(self) -> None:
        name, ok = QInputDialog.getText(self, E.APP_TITLE, tr("snd.save_name"))
        name = SC._name(name, 30)
        if ok and name:
            self.add_own(name)

    def add_own(self, name: str) -> None:
        if len(self.s["own"]) >= 20:
            self.main.toast(tr("snd.own_max"), "warn")
            return
        o = dict(id=uuid.uuid4().hex[:12], name=name, bands=[list(b) for b in self.s["bands"]["both"]],
                 tone=dict(self.s["tone"]))
        self.s["own"] = self.s["own"] + [o]
        self.s["preset"] = o["id"]
        self.commit()
        self.sync()

    def _del_own(self) -> None:
        if not Ask.ask(self, tr("snd.del_t", name=self.p_t.text()), "", tr("snd.sb.del"), "danger"):
            return
        self.s["own"] = [o for o in self.s["own"] if o["id"] != self.s["preset"]]
        self.s["preset"] = "custom"
        self.commit()
        self.sync()

    def _sync_preset(self) -> None:
        name = self.s["preset"]
        own = next((o for o in self.s["own"] if o["id"] == name), None)
        for n, b in self.chips.items():
            b.setChecked(n == name)
        self.p_t.setText(own["name"] if own else tr(f"snd.p.{name}"))
        self.p_d.setText(tr("snd.d.own") if own else tr(f"snd.d.{name}"))
        self.b_del.setVisible(bool(own))
        self.b_save.setVisible(name == "custom")
        self.r_pre.set(fmt_db(SC.preamp(self.s)))

    # ── мікрофон ──
    def _tab_mic(self, v):
        c, cv = section_card(tr("snd.t.mic"), None, "pulse")
        box = vbox(margins=(14, 0, 14, 10), spacing=12)
        dev, warn = self._device_row("mic")
        box.addLayout(dev)
        box.addWidget(warn)
        h = hbox(spacing=24)
        a, self.sw_mic = self._switch(tr("snd.m.on"), "mic_on")
        h.addLayout(a)
        self.lv = {}
        for k in ("in", "out"):
            t = vbox(spacing=3)
            t.addWidget(label(tr(f"snd.m.{k}"), "muted"))
            self.lv[k] = Level()
            t.addWidget(self.lv[k])
            h.addLayout(t, 1)
        self.b_test = button(tr("snd.m.test"), None, self._test)
        self.b_test.setToolTip(tr("snd.m.test_tip"))
        self.b_test.setMinimumWidth(170)
        h.addWidget(self.b_test, 0, Qt.AlignmentFlag.AlignVCenter)
        box.addLayout(h)
        self.m_state = label(tr("snd.m.idle"), "desc", wrap=True)
        box.addWidget(self.m_state)
        cv.addLayout(box)
        v.addWidget(c)
        self.m_seg = Segmented([tr(f"snd.s.{k}") for k in ("voice", "proc", "eq", "fx")])
        h = hbox()
        h.addWidget(self.m_seg)
        h.addStretch()
        v.addLayout(h)
        # голоси
        self.vt = {}
        for n in ("clean", "team", "stream", "podcast", "host", "noisy", "mine", "raw"):
            t = PickTile(n, VOICE_ICONS[n], tr(f"snd.vc.{n}"), tr(f"snd.vc.{n}_d"))
            t.setCheckable(True)
            t.clicked.connect(lambda _=False, n=n: self._voice(n))
            self.vt[n] = t
        # обробка
        proc, pv = section_card("", None)
        clear_layout(pv)
        self.mp = {}
        spec = {"ns": (0, 1, pct), "gate": (-70, -20, lambda x: fmt_db(x) if x > -69.5 else tr("snd.v.off")),
                "agc": None, "comp": (0, 1, pct), "deess": (0, 1, pct), "warmth": (0, 1, pct),
                "lowcut": (0, 300, lambda x: fmt_f(x) if x >= 20 else tr("snd.v.off")),
                "in_gain": (-20, 30, fmt_db), "out_gain": (-20, 20, fmt_db)}
        grid = vbox(margins=(16, 8, 16, 14), spacing=18)
        row = None
        for i, (k, sp) in enumerate(spec.items()):
            if i % 3 == 0:
                row = hbox(spacing=28)
                grid.addLayout(row)
            if sp is None:
                w = QWidget()
                h = hbox(w, spacing=12)
                self.sw_agc = Switch()
                self.sw_agc.setAccessibleName(tr("snd.x.agc"))
                self.sw_agc.clicked.connect(lambda on: self._mic("agc", 1.0 if on else 0.0))
                t = vbox(spacing=2)
                t.addWidget(label(tr("snd.x.agc"), "rowTitle"))
                t.addWidget(label(tr("snd.x.agc_d"), "desc", wrap=True))
                h.addLayout(t, 1)
                h.addWidget(self.sw_agc, 0, Qt.AlignmentFlag.AlignTop)
            else:
                w = self.mp[k] = Param(tr(f"snd.x.{k}"), sp[0], sp[1], sp[2], tr(f"snd.x.{k}_d"))
                w.moved.connect(lambda x, k=k: self._mic(k, x))
            row.addWidget(w, 1)
        pv.addLayout(grid)
        # еквалайзер голосу
        eqc, ev = section_card("", None)
        clear_layout(ev)
        eb = vbox(margins=(16, 8, 16, 14))
        self.meq = BandPanel("pres")
        self.meq.changed.connect(self._mic_eq)
        eb.addWidget(self.meq)
        ev.addLayout(eb)
        # ефекти
        self.ft = {}
        for n in SC.EFFECTS:
            t = PickTile(n, FX_ICONS[n], tr(f"snd.fx.{n}"), tr(f"snd.fx.{n}_d"))
            t.setCheckable(True)
            t.clicked.connect(lambda _=False, n=n: self._effect(n))
            self.ft[n] = t
        self.m_tabs = (TileGrid(list(self.vt.values())), proc, eqc, TileGrid(list(self.ft.values())))
        for i, w in enumerate(self.m_tabs):
            w.setVisible(i == 0)
            v.addWidget(w)
        self.m_seg.changed.connect(lambda i: [w.setVisible(j == i) for j, w in enumerate(self.m_tabs)])

    def _voice(self, n: str) -> None:
        if n == "mine":
            if Ask.ask(self, tr("snd.my.t"), tr("snd.my.d"), tr("snd.my.go")):
                self._learn()
                return
            if not self.s["mine"]:
                self.sync()
                return
        self.s = SC.choose_voice(self.s, n)
        self.s["mic_on"] = True
        self.commit()
        self.sync()

    def _mic(self, k: str, x: float) -> None:
        self.s["mic"][k] = -100.0 if k == "gate" and x <= -69.5 else 0.0 if k == "lowcut" and x < 20 else x
        self.s["voice"] = "custom"
        self.commit()
        self._sync_voice()

    def _mic_eq(self) -> None:
        self.s["mic_eq"] = [list(b) for b in self.meq.g.bands]
        self.s["voice"] = "custom"
        self.commit()
        self._sync_voice()

    def _effect(self, n: str) -> None:
        self.s["effect"] = n
        self.commit()
        self.sync()

    def _sync_voice(self) -> None:
        for n, t in self.vt.items():
            t.setChecked(n == self.s["voice"])

    def _countdown(self, sec: int) -> None:
        self._left = sec

        def step():
            if self._left > 0 and not self.b_test.isEnabled():
                self.b_test.setText(tr("snd.m.test_go", n=self._left))
                self._left -= 1
                QTimer.singleShot(1000, step)
        step()

    def _record(self, sec: int, job, done) -> None:
        if not self.b_test.isEnabled():
            return
        self.b_test.setEnabled(False)
        self._countdown(sec)

        def finished(r):
            self.b_test.setEnabled(True)
            self.b_test.setText(tr("snd.m.test"))
            done(r if isinstance(r, dict) else {"ok": False})
        self.main.run_quick(tr("snd.t.mic"), job, silent=True, on_done=finished)

    def _test(self) -> None:
        f, guid = SE.path("test.oxs"), self.s["mic_dev"]

        def done(r):
            if not r.get("ok"):
                self.main.toast(tr("snd.rec_fail"), "bad")
            elif self.player.play("test", 1.0, mic=False, own=True, file=f):
                self.main.toast(tr("snd.m.test_play"))
            else:
                SE.drop_records()
                self.main.toast(tr("snd.rec_fail"), "bad")

        def job(log, p):
            SE.prepare(log)
            return SE.tool_run(["record", "5", f, guid], 20)
        self._record(5, job, done)

    def _learn(self) -> None:
        """«Мій голос»: на час запису обробку вимкнено (саундпад і решта лишаються), запис одразу видаляємо."""
        if not self.b_test.isEnabled():  # саме йде «Перевірити голос»
            self.sync()
            return
        s, f = SC.clean(self.s), SE.path("voice.oxs")
        self._learning = True

        def job(log, p):
            SE.prepare(log)
            SE.RAW[0] = True
            try:
                SE.apply(s, log)
                time.sleep(0.4)
                r = SE.tool_run(["record", "15", f, s["mic_dev"]], 30)
                return dict(SE.tool_run(["voice", f]), rec=True) if r.get("ok") else r
            finally:
                SE.RAW[0] = False
                SE.apply(SE.effective(s), log)
                SE.drop_records()

        def done(r):
            self._learning = False
            self.commit()  # зміни, які зробили під час запису
            m = SC.my_voice(r) if r.get("ok") else {}
            if not m:
                self.main.toast(tr("snd.my.fail" if r.get("rec") else "snd.rec_fail"), "bad")
                self.sync()
                return
            self.s["mine"] = m
            self.s = SC.choose_voice(SC.clean(self.s), "mine")
            self.s["mic_on"] = True
            self.commit()
            self.sync()
            self.main.toast(tr("snd.my.done"))
        self._record(15, job, done)

    # ── саундпад ──
    def _tab_board(self, v):
        c, cv = section_card(tr("snd.t.board"), tr("snd.sb.keys"), "library")
        box = vbox(margins=(14, 0, 14, 12), spacing=12)
        h = hbox(spacing=10)
        h.addWidget(button(tr("snd.sb.add"), "primary", self._add_files))
        h.addWidget(button(tr("snd.sb.stop"), None, lambda: self.player.stop()))
        self.b_stop_key = button("", "ghost", lambda: self._assign("stop", tr("snd.sb.stop")))
        self.b_stop_key.setToolTip(tr("snd.sb.stop_key"))
        h.addWidget(self.b_stop_key)
        h.addStretch()
        self.find = QLineEdit()
        self.find.setPlaceholderText(tr("snd.sb.find"))
        self.find.setClearButtonEnabled(True)
        self.find.setFixedWidth(220)
        self.find.textChanged.connect(lambda _t: self._filter())
        h.addWidget(self.find)
        box.addLayout(h)
        h = hbox(spacing=24)
        a, self.sw_hear = self._switch(tr("snd.sb.hear"), "hear")
        h.addLayout(a, 1)
        self.b_gain = Param(tr("snd.sb.gain"), -30, 12, fmt_db, steps=84)
        self.b_gain.moved.connect(self._board_gain)
        h.addWidget(self.b_gain, 1)
        box.addLayout(h)
        self.sb_warn = label("", "warnNote", wrap=True)
        self.sb_warn.hide()
        box.addWidget(self.sb_warn)
        cv.addLayout(box)
        v.addWidget(c)
        self.empty = QFrame()
        self.empty.setObjectName("tile2")
        ev = vbox(self.empty, (24, 40, 24, 40), 8)
        pic = label("")
        pic.setPixmap(icon_pixmap("library", T["mute"], 34))
        for w in (pic, label(tr("snd.sb.empty_t"), "h2"), label(tr("snd.sb.empty_d"), "sub", wrap=True)):
            w.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ev.addWidget(w)
        v.addWidget(self.empty)
        self.pads_w = QWidget()
        self.pads_l = FlowLayout(self.pads_w, 10, 10)
        self.pads_l.setContentsMargins(0, 0, 0, 0)
        v.addWidget(self.pads_w)
        self.how = label(tr("snd.sb.how"), "desc", wrap=True)
        v.addWidget(self.how)
        v.addWidget(label(tr("snd.sb.discord"), "desc", wrap=True))
        self.pads = {}

    def _board_gain(self, x: float) -> None:
        self.s["board_gain"] = x
        self.commit()

    def _fill_board(self) -> None:
        t0 = {i: p.t0 for i, p in self.pads.items()}
        for p in self.pads.values():
            p.deleteLater()
        self.pads = {}
        for x in self.s["board"]:
            p = SoundTile(x)
            p.t0 = t0.get(x["id"], 0.0)
            p.clicked.connect(lambda _=False, i=x["id"]: self.play(i, self._shift()))
            p.assign.connect(lambda x=x: self._assign(x["id"], x["name"]))
            p.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            p.customContextMenuRequested.connect(lambda pos, p=p: self._menu(p, pos))
            self.pads[x["id"]] = p
            self.pads_l.addWidget(p)
        self._filter()

    @staticmethod
    def _shift() -> bool:
        from PyQt6.QtWidgets import QApplication
        return bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)

    def _filter(self) -> None:
        q = self.find.text().strip().lower()
        for p in self.pads.values():
            p.setVisible(q in p.x["name"].lower())
        self.empty.setVisible(not self.pads)
        self.pads_w.setVisible(bool(self.pads))
        self.how.setVisible(bool(self.pads))

    def _sound(self, cid: str):
        return next((x for x in self.s["board"] if x["id"] == cid), None)

    def play(self, cid: str, only_me: bool = False) -> None:
        """Натиснули ще раз, поки грає, — зупиняємо."""
        x = self._sound(cid)
        if not x:
            return
        if cid in self.player.live:
            self.player.stop(cid)
            return
        mic = not only_me and self.st["active"] and self.s["mic_on"] and self._mic_ok()
        if not only_me and not mic:
            self.main.toast(tr("snd.sb.no_mic"), "warn")
        ok = self.player.play(cid, x["gain"], mic=mic, own=only_me or self.s["hear"] or not mic)
        if ok and cid in self.pads:
            self.pads[cid].t0 = time.monotonic()
            self.pads[cid].update()
        if ok and mic and (m := SE.meter()):
            QTimer.singleShot(600, lambda: self._heard(m[0]))

    def _heard(self, was: int) -> None:
        """Лічильник рівнів рухається, лише коли якась програма слухає мікрофон через наш модуль. Стоїть — саундпада ніхто
        не чує (Discord з «Bypass System Audio Input Processing»), а плитка грала, ніби все гаразд: кажемо чому."""
        m = SE.meter()
        if not m or m[0] != was:
            self.sb_warn.hide()
            self._unheard = ("", 0.0)
            return

        def done(r):
            if not isinstance(r, tuple):
                return
            t = tr(f"snd.sb.un_{r[0]}", name=r[1])
            self.sb_warn.setText(t)
            self.sb_warn.show()
            now = time.monotonic()
            if r[0] != self._unheard[0] or now - self._unheard[1] > 60:  # у грі — не на кожне натискання
                self._unheard = (r[0], now)
                self.main.toast(t, "warn")
        cur = self.s["mic_dev"]
        self.main.run_quick(tr("snd.t.board"), lambda log, p: SE.why_unheard(cur), silent=True, quiet=True, on_done=done)

    def _mic_ok(self) -> bool:
        cur = self.s["mic_dev"]

        def ok(ids):
            return cur in ids if cur else bool(ids)
        # 7.9 (аудит): self.devs оновлюється, лише поки сторінку видно, а клавіша працює й з трею: мікрофон, увімкнений
        # згодом, вважався відсутнім. self.devs тут не міняємо — за ним _watch_devices оновлює списки
        return ok([d["id"] for d in self.devs["mic"] if d["on"]]) or ok(SE.attached("mic"))

    def _on_end(self, cid: str) -> None:
        if cid == "test":
            SE.drop_records()
        p = self.pads.get(cid)
        if p is not None:
            p.t0 = 0.0
            p.update()

    def _add_files(self) -> None:
        fs, _ = QFileDialog.getOpenFileNames(self, tr("snd.sb.add"), "", tr("snd.sb.filter"))
        self.add_sounds(fs)

    def add_sounds(self, files: list) -> None:
        if not files:
            return
        if not SB.expand(files):
            self.main.toast(tr("snd.sb.none"), "bad")
            return
        room = 200 - len(self.s["board"])

        def done(r):
            if not isinstance(r, dict) or "added" not in r:
                self.main.toast(tr("snd.sb.fail"), "bad")
                return
            self.s["board"] = self.s["board"] + r["added"]
            self.commit()
            self.sync()
            if r["bad"]:
                name, why = r["bad"][0]
                self.main.toast(tr("snd.sb.bad", name=name, why=tr(f"snd.sb.w.{why}")), "bad")
            elif r.get("over"):
                self.main.toast(tr("snd.sb.over", n=len(r["added"])), "warn")
            elif r["added"]:
                self.main.toast(tr("snd.sb.added", n=len(r["added"])))
        self.main.run_quick(tr("snd.sb.add"), lambda log, p: SB.add(files, log, room), silent=True, on_done=done)

    def _menu(self, p: SoundTile, pos) -> None:
        cid, x = p.x["id"], p.x
        m = QMenu(self)
        m.addAction(tr("snd.sb.self")).triggered.connect(lambda: self.play(cid, True))
        m.addAction(tr("snd.sb.key")).triggered.connect(lambda: self._assign(cid, x["name"]))
        if x["key"]:
            m.addAction(tr("snd.sb.key_off")).triggered.connect(lambda: self.set_key(cid, None))
        m.addSeparator()
        for t, k in (("louder", 1.25), ("quieter", 0.8)):
            m.addAction(f"{tr('snd.sb.' + t)} ({round(x['gain'] * 100)} %)").triggered.connect(
                lambda _=False, k=k: self._edit(cid, gain=min(2.0, max(0.05, x["gain"] * k))))
        m.addAction(tr("snd.sb.rename")).triggered.connect(lambda: self._rename(cid, x["name"]))
        m.addSeparator()
        m.addAction(tr("snd.sb.del")).triggered.connect(lambda: self._ask_delete(cid, x["name"]))
        m.exec(p.mapToGlobal(pos))
        m.deleteLater()

    def _edit(self, cid: str, **kw) -> None:
        x = self._sound(cid)
        if x:
            x.update(kw)
            self._repaint(cid)
            self.commit()
            self.sync()

    def _repaint(self, cid: str) -> None:
        # 7.9 (аудит 2): плитка тримає той самий словник — sync() різниці не бачить: стара назва чи клавіша лишалася на
        # екрані, доки не наведуть мишу, а програма читання з екрана казала стару назву й далі
        p = self.pads.get(cid)
        if p is not None:
            p.setAccessibleName(p.x["name"])
            p.update()

    def _rename(self, cid: str, old: str) -> None:
        name, ok = QInputDialog.getText(self, E.APP_TITLE, tr("snd.sb.rename"), text=old)
        if ok and SC._name(name):
            self._edit(cid, name=SC._name(name))

    def _ask_delete(self, cid: str, name: str) -> None:
        if Ask.ask(self, tr("snd.del_t", name=name), "", tr("snd.sb.del"), "danger"):
            self.delete(cid)

    def delete(self, cid: str) -> None:
        self.player.stop(cid)
        self.s["board"] = [x for x in self.s["board"] if x["id"] != cid]
        SB.remove(cid)
        self.commit()
        self.sync()
        self.rekey()

    def _assign(self, cid: str, name: str) -> None:
        if self.keys:
            self.keys.stop()  # інакше вже призначену клавішу перехопив би саундпад
        x = self._sound(cid)
        d = KeyDialog(self, name, lambda k: SB.taken(self.s, k, cid), bool(x["key"] if x else self.s["stop_key"]))
        if d.exec():
            self.set_key(cid, d.key)
        else:
            self.rekey()

    def set_key(self, cid: str, key) -> None:
        if cid == "stop":
            self.s["stop_key"] = key
        elif self._sound(cid):
            self._sound(cid)["key"] = key
            self._repaint(cid)
        self.commit()
        self.sync()
        self.rekey()

    def rekey(self) -> None:
        if self.keys:
            self.keys.stop()
            self.keys = None
        t = SB.table(self.s)
        if t:
            self.keys = HK.Watcher(self.hot.emit, t)
            self.keys.start()

    def _on_key(self, cid: str) -> None:
        x = self._sound(cid)
        if SC.is_typing(self.s["stop_key"] if cid == "stop" else x and x["key"]) and not self._not_typing():
            return
        self.player.stop() if cid == "stop" else self.play(cid)

    @staticmethod
    def _not_typing() -> bool:
        """Клавіші письма (SC.is_typing) — лише в грі та в самій OptimaX: у браузері чи чаті ними пишуть."""
        from PyQt6.QtWidgets import QApplication
        import winkey as WK
        if QApplication.activeWindow() is not None:
            w = QApplication.focusWidget()
            return w is None or not w.testAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled)  # не поле вводу
        return WK.game_in_front()

    def dragEnterEvent(self, e):
        if self.tab == "board" and e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add_sounds([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    # ── плагіни ──
    def _tab_plug(self, v):
        self.pl, self._editing = {}, set()
        for i, kind in enumerate(("out", "mic")):
            c, cv = section_card(tr(f"snd.t.{kind}"), tr("snd.pl.d") if not i else None, "box")
            box = vbox(margins=(6, 0, 6, 4), spacing=2)
            cv.addLayout(box)
            h = hbox(margins=(14, 6, 14, 8), spacing=10)
            h.addWidget(button(tr("snd.pl.add"), None, lambda k=kind: self._add_plugin(k)))
            h.addStretch()
            cv.addLayout(h)
            self.pl[kind] = box
            v.addWidget(c)

    def _fill_plugins(self) -> None:
        for kind, box in self.pl.items():
            clear_layout(box)
            items = SE.plugins(kind)
            if not items:
                w = label(tr("snd.pl.none"), "sub")
                w.setContentsMargins(8, 4, 8, 4)
                box.addWidget(w)
            for i, p in enumerate(items):
                f = QFrame()
                f.setObjectName("row")
                h = hbox(f, (8, 6, 8, 6), 12)
                sw = Switch()
                sw.set_quiet(p["on"])
                sw.setAccessibleName(p["name"])
                sw.clicked.connect(lambda on, k=kind, i=i: self._plug(k, i, "on", on))
                h.addWidget(sw)
                h.addWidget(label(p["name"], "rowTitle"), 1)
                h.addWidget(button(tr("snd.pl.edit"), "ghost", lambda k=kind, n=p["name"]: self._setup_plugin(k, n)))
                if i:
                    h.addWidget(button(tr("snd.pl.up"), "ghost", lambda k=kind, i=i: self._plug(k, i, "up")))
                h.addWidget(button(tr("snd.pl.del"), "ghost", lambda k=kind, n=p["name"]: self._drop(k, n)))
                box.addWidget(f)

    def _plug(self, kind: str, i: int, what: str, on: bool = False) -> None:
        items = SE.plugins(kind)
        if i < len(items):
            if what == "up":
                items.insert(i - 1, items.pop(i))
            else:
                items[i]["on"] = bool(on)
            SE.set_plugins(kind, items)
        QTimer.singleShot(0, self._fill_plugins)

    def _setup_plugin(self, kind: str, name: str) -> None:
        if name in self._editing:
            return
        self._editing.add(name)

        def done(r):
            self._editing.discard(name)
            if not (isinstance(r, dict) and r.get("ok")):
                self.main.toast((r or {}).get("error") or tr("snd.pl_fail"), "bad")
        self.main.run_quick(tr("snd.pl.edit"), lambda log, p: SE.edit_plugin(kind, name, log), silent=True, on_done=done)

    def _drop(self, kind: str, name: str) -> None:
        SE.drop_plugin(kind, name)
        QTimer.singleShot(0, self._fill_plugins)

    def _add_plugin(self, kind: str) -> None:
        f, _ = QFileDialog.getOpenFileName(self, tr("snd.pl.add"), "", tr("snd.pl.filter"))
        if f:
            def done(r):
                r = r if isinstance(r, dict) else {}
                self._fill_plugins()
                if not r.get("ok"):
                    self.main.toast(r.get("error") or tr("snd.pl_fail"), "bad")
            self.main.run_quick(tr("snd.pl.add"), lambda log, p: SE.add_plugin(kind, f, log), silent=True, on_done=done)

    # ── стан ──
    def show_tab(self, tab: str) -> None:
        self.tab = tab if tab in TABS else "out"
        self.seg.select(TABS.index(self.tab))
        for t, w in self.tabs.items():
            w.setVisible(t == self.tab)
        if self.tab == "plug":
            self._fill_plugins()
        self._timer()

    def _timer(self) -> None:
        """Рівні й рух звуків малюємо, лише коли їх видно."""
        want = self.isVisible() and (self.tab == "mic" or self.tab == "board")
        if want != self.tick.isActive():
            self.tick.start(50) if want else self.tick.stop()

    def _tick(self) -> None:
        if self.tab == "board":
            for p in self.pads.values():
                if p.t0:
                    p.update()
            return
        m = SE.meter()
        now = time.monotonic()
        if m and m[0] != self._seen:
            if self._seen is not None:
                self._seen_t = now
            self._seen = m[0]
        live = bool(m) and now - self._seen_t < 0.6 and self._seen_t > 0
        self.lv["in"].put(m[1] if live else 0)
        self.lv["out"].put(m[2] if live else 0)
        t = tr("snd.m.live" if live else "snd.m.idle")
        if self.m_state.text() != t:
            self.m_state.setText(t)

    def showEvent(self, e):
        super().showEvent(e)
        self._timer()
        self.dev_t.start(3000)

    def hideEvent(self, e):
        super().hideEvent(e)
        self.tick.stop()
        self.dev_t.stop()

    def on_show(self) -> None:
        if self._busy:  # служба звуку саме перезапускається: читати пристрої зарано
            return
        self.st = SE.status()
        self.fill_devices()
        self.sync()

    def sync(self) -> None:
        """Усі елементи — за станом."""
        s, st = self.s, self.st
        if not hasattr(self, "devs"):
            self.fill_devices()
        key = "on" if st["active"] else "off"
        self.h_t.setText(tr(f"snd.h.{key}"))
        self.h_d.setText(tr(f"snd.h.{key}_d"))
        self.hero.set_on(st["active"])
        self.b_main.setText(tr({"on": "snd.b.off", "off": "snd.b.on"}[key]))
        self.b_main.setObjectName("" if st["active"] else "primary")
        self.b_main.style().unpolish(self.b_main)
        self.b_main.style().polish(self.b_main)
        self.b_main.setEnabled(st["engine"])
        self.h_warn.setText(tr("snd.no_tool" if st["engine"] else "snd.no_engine"))
        self.h_warn.setVisible(not (st["tool"] and st["engine"]))
        for k, f in (("out", "on"), ("mic", "mic_on")):
            self.r[k].set(tr("snd.v.on" if st["active"] and s[f] else "snd.v.off"))
        self.r["board"].set(str(len(s["board"])))
        for sw, k in ((self.sw_on, "on"), (self.sw_auto, "auto"), (self.sw_mic, "mic_on"), (self.sw_hear, "hear")):
            sw.set_quiet(s[k])
        # навушники
        self._fill_own()
        self.ear.select(SC.EARS.index(s["ear"]))
        self.eq.g.on = s["on"]
        self.eq.set_bands(s["bands"][s["ear"]], s["bands"]["both"] if s["ear"] != "both" else ())
        for k, w in self.tone.items():
            w.set(s["tone"][k])
        self._sync_preset()
        groups = (*SC.GROUPS, "own")
        if not getattr(self, "_grp_set", False):  # першого разу — група вибраного пресета, далі її вибирає людина
            self._grp_set = True
            i = next((i for i, g in enumerate(SC.GROUPS) if s["preset"] in SC.GROUPS[g]), 3 if s["own"] else 0)
            self.grp.select(i)
            self._show_group(i)
        elif s["preset"] not in SC.PRESETS and s["preset"] != "custom":
            self.grp.select(groups.index("own"))
            self._show_group(3)
        # мікрофон
        self._sync_voice()
        for k, w in self.mp.items():
            w.set(max(w.lo, s["mic"][k]))
        self.sw_agc.set_quiet(s["mic"]["agc"] > 0.5)
        self.meq.g.on = s["mic_on"]
        self.meq.set_bands(s["mic_eq"])
        for n, t in self.ft.items():
            t.setChecked(n == s["effect"])
        # саундпад
        self.b_gain.set(s["board_gain"])
        self.b_stop_key.setText(SB.key_text(s["stop_key"]) or tr("snd.sb.key_none"))
        if [p.x for p in self.pads.values()] != s["board"]:
            self._fill_board()
        self._filter()
        self.show_game()

    def close_sound(self) -> None:
        for t in (self.dev_t, self.vol_t, self.tick):
            t.stop()
        late, game = self.save_t.isActive() or self._learning, bool(SE.GAME)
        self.save_t.stop()
        SE.GAME = ""  # OptimaX закривається посеред гри — далі звучить вибір людини, а не гри
        if late:  # остання зміна — не чекаючи таймера
            SE.save(self.s)
        if (late or game) and self.st["active"]:
            SE.apply(SC.clean(self.s))
        if self.keys:
            self.keys.stop()
        self.player.close()
        SE.stop_record()
