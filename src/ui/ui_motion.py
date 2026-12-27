"""
OptimaX — рух і нові елементи інтерфейсу (6.13): плавні переходи між сторінками, бічне меню, що розгортається при
наведенні, скляні вікна дій поверх програми, заставка, кругове перемикання теми, живі графіки,
кільце-шкала, анімована галочка й лічильники, що «набігають».

Усе малюється QPainter-ом і бере кольори з ui_kit.T під час малювання — тож і світла, і темна теми працюють без
перебудови віджетів. Тривалість кожної анімації — через ui_kit.dur(): з вимкненими «Плавними анімаціями» все
відбувається одразу.
"""
from __future__ import annotations

import math

from PyQt6.QtCore import (Qt, QTimer, QVariantAnimation, QEasingCurve, QRectF, QPointF, QPoint, QRect, QSize,
                          pyqtSignal, QEventLoop)
from PyQt6.QtGui import QColor, QPainter, QPen, QPainterPath, QFont, QLinearGradient, QPixmap, QConicalGradient
from PyQt6.QtWidgets import (QWidget, QFrame, QStackedWidget, QAbstractButton, QGraphicsOpacityEffect, QLabel,
                             QSizePolicy, QApplication)

import ui_kit as UK
from ui_kit import T, qc, make_font, mix, icon_pixmap, logo_pixmap, vbox, hbox, dur

OUT = QEasingCurve.Type.OutCubic
INOUT = QEasingCurve.Type.InOutCubic


# ───────────────────────── анімація значення ─────────────────────────
class Anim:
    """Одна анімація числа на віджет: to(1.0) — плавно, з поточного значення. setter(v) кличеться на кожен кадр."""

    def __init__(self, owner, setter, ms: int = 300, curve=OUT, value: float = 0.0):
        self.value = float(value)
        self.ms = ms
        self._setter = setter
        self._done = None
        self.a = QVariantAnimation(owner)
        self.a.setEasingCurve(curve)
        self.a.valueChanged.connect(self._on)
        self.a.finished.connect(self._fin)

    def _on(self, v):
        self.value = float(v)
        self._setter(self.value)

    def _fin(self):
        cb, self._done = self._done, None
        if cb:
            cb()

    def to(self, end: float, start: float = None, ms: int = None, done=None, curve=None) -> None:
        self.a.stop()
        self._done = done
        s = self.value if start is None else float(start)
        d = dur(self.ms if ms is None else ms)
        if d <= 0 or abs(s - end) < 1e-9:
            self._on(end)
            self._fin()
            return
        if curve is not None:
            self.a.setEasingCurve(curve)
        self.a.setStartValue(s)
        self.a.setEndValue(float(end))
        self.a.setDuration(d)
        self.a.start()

    def set(self, v: float) -> None:
        self.a.stop()
        self._on(v)

    @property
    def running(self) -> bool:
        return self.a.state() == QVariantAnimation.State.Running


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def level_color(frac: float) -> QColor:
    """Колір навантаження: спокійно — акцент/м'ятний, багато — жовтий, критично — червоний."""
    return QColor(T["bad"] if frac >= 0.9 else T["warn"] if frac >= 0.8 else T["ok"])


# ───────────────────────── переходи між сторінками ─────────────────────────
class _Transition(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        # 6.14: перехід зафарбовує все сам — Qt не перемальовує на кожному кадрі сторінку під ним (з живими графіками)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.old = self.new = None
        self.t = 1.0
        self.anim = Anim(self, self._step, 300, OUT)
        self.hide()

    def start(self, old: QPixmap, new: QPixmap) -> None:
        self.old, self.new = old, new
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.anim.to(1.0, 0.0, done=self._end)

    def _step(self, t):
        self.t = t
        self.update()

    def _end(self):
        self.hide()
        self.old = self.new = None

    def paintEvent(self, _):
        if self.old is None:
            return
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(T["bg"]))
        t = self.t
        p.setOpacity(max(0.0, 1.0 - t * 1.6))
        p.drawPixmap(QPointF(0, -10 * t), self.old)
        p.setOpacity(min(1.0, t * 1.25))
        p.drawPixmap(QPointF(0, 18 * (1 - t)), self.new)


class FadeStack(QStackedWidget):
    """QStackedWidget з переходом: стара сторінка тане й зсувається вгору, нова підіймається знизу."""

    def __init__(self):
        super().__init__()
        self._tr = _Transition(self)

    def setCurrentWidget(self, w):
        old = self.currentWidget()
        animate = (old is not None and old is not w and self.isVisible() and UK.MOTION["on"]
                   and self.width() > 50 and self.indexOf(w) >= 0)
        if not animate:
            return super().setCurrentWidget(w)
        pm_old = old.grab()
        super().setCurrentWidget(w)
        self._tr.start(pm_old, w.grab())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._tr.setGeometry(self.rect())

    @property
    def animating(self) -> bool:
        """Іде перехід між сторінками — важку роботу в потоці інтерфейсу краще відкласти (Main._build_pages)."""
        return self._tr.anim.running


# ───────────────────────── бічне меню ─────────────────────────
RAIL_MIN, RAIL_MAX = 76, 252


class _RailPart(QWidget):
    """Частина меню, що знає, наскільки меню розгорнуте (rail.k від 0 до 1)."""

    def __init__(self, rail):
        super().__init__()
        self.rail = rail

    @property
    def k(self) -> float:
        return self.rail.k


class Brand(_RailPart):
    def __init__(self, rail, name: str, by: str, tag: str = ""):
        super().__init__(rail)
        self.name, self.by, self.tag = name, by, tag
        self.logo = logo_pixmap(36)
        self.setFixedHeight(48)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        cy = self.height() / 2
        p.drawPixmap(QPointF(8, cy - 18), self.logo)
        if self.k <= 0.02:
            return
        p.setOpacity(self.k)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(16, QFont.Weight.Medium))
        p.drawText(QRectF(56, cy - 20, 200, 22), Qt.AlignmentFlag.AlignVCenter, self.name)
        p.setPen(QColor(T["mute"]))
        p.setFont(make_font(11))
        p.drawText(QRectF(56, cy + 2, 200, 16), Qt.AlignmentFlag.AlignVCenter, self.tag or self.by)


class NavCap(_RailPart):
    """Заголовок групи меню: розгорнуте — підпис, згорнуте — коротка риска."""

    def __init__(self, rail, text: str):
        super().__init__(rail)
        self._text = text
        self.setFixedHeight(24)

    def text(self) -> str:
        return self._text

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = self.k
        if k < 0.98:
            p.setOpacity(1 - k)
            p.setPen(QPen(QColor(T["line2"]), 1.4))
            y = self.height() / 2 + 2
            p.drawLine(QPointF(18, y), QPointF(34, y))
        if k > 0.02:
            p.setOpacity(k)
            p.setPen(QColor(T["mute"]))
            p.setFont(make_font(12))  # 6.18: звичайний регістр без розрядки
            p.drawText(QRectF(14, 6, self.width() - 20, self.height() - 6), Qt.AlignmentFlag.AlignVCenter,
                       self._text)


class NavItem(QAbstractButton):
    """Пункт меню: іконка завжди на місці, підпис з'являється, коли меню розгортається."""

    def __init__(self, rail, text: str, icon: str):
        super().__init__()
        self.rail = rail
        self.icon_name = icon
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.hov = 0.0
        self._ha = Anim(self, self._set_hov, 160)
        self._cache = {}

    def _set_hov(self, v):
        self.hov = v
        self.update()

    def enterEvent(self, e):
        self._ha.to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._ha.to(0.0)
        super().leaveEvent(e)

    def _icon(self, color: QColor) -> QPixmap:
        key = color.name()
        pm = self._cache.get(key)
        if pm is None:
            if len(self._cache) > 24:
                self._cache.clear()
            pm = self._cache[key] = icon_pixmap(self.icon_name, key, 20)
        return pm

    def moveEvent(self, e):
        super().moveEvent(e)
        if self.isChecked():
            self.rail.snap_indicator()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.isChecked():
            self.rail.snap_indicator()

    def sizeHint(self):
        return QSize(RAIL_MAX - 24, 36)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0, 1, 0, -1)
        on = self.isChecked()
        if self.hov > 0.01 and not on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qc("hover", int(255 * self.hov)))
            p.drawRoundedRect(r, 10, 10)
        if on:
            col = QColor(T["text"])
        else:
            col = mix(QColor(T["sub"]), QColor(T["text"]), self.hov)
        p.drawPixmap(QPointF(16, r.center().y() - 10), self._icon(col))
        k = self.rail.k
        if k > 0.02:
            p.setOpacity(k)
            p.setPen(QColor(T["text"]) if on else col)
            p.setFont(make_font(14, QFont.Weight.Medium if on else QFont.Weight.Normal))
            p.drawText(QRectF(50 - 8 * (1 - k), r.top(), r.width() - 56, r.height()), Qt.AlignmentFlag.AlignVCenter,
                       self.text())
            p.setOpacity(1.0)
        if self.hasFocus():
            p.setPen(QPen(QColor(T["acc_h"]), 1.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(0.7, 0.7, -0.7, -0.7), 10, 10)


class NavIndicator(QWidget):
    """Підсвітка вибраного пункту: переїжджає між пунктами, а не перестрибує."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._from = self._to = QRectF()
        self.anim = Anim(self, self._step, 320, OUT)

    def move_to(self, rect: QRect, animate: bool = True) -> None:
        target = QRectF(rect).adjusted(0, 1, 0, -1)
        cur = QRectF(self.geometry())
        if not animate or not self.isVisible() or cur.isEmpty():
            self.anim.set(1.0)
            self._from = self._to = target
            self.setGeometry(target.toRect())
            self.show()
            self.lower()
            return
        self._from, self._to = cur, target
        self.anim.to(1.0, 0.0)

    def _step(self, t):
        a, b = self._from, self._to
        r = QRectF(lerp(a.x(), b.x(), t), lerp(a.y(), b.y(), t), lerp(a.width(), b.width(), t),
                   lerp(a.height(), b.height(), t))
        self.setGeometry(r.toRect())
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        # 6.18: вибраний пункт — сходинка поверхні з тонкою лінією, червона лише риска зліва
        p.setPen(QPen(QColor(T["line2"]), 1))
        p.setBrush(QColor(T["surf2"]))
        p.drawRoundedRect(r, 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["acc"]))
        p.drawRoundedRect(QRectF(0, r.center().y() - 8, 3, 16), 1.5, 1.5)


class StatusLine(_RailPart):
    """Крапка стану й підпис (режим перегляду, права адміністратора, режим гри, версія)."""

    def __init__(self, rail, color_key: str = None, text: str = ""):
        super().__init__(rail)
        self.color_key = color_key
        self._text = text
        self.setFixedHeight(22)

    def setText(self, text: str) -> None:
        self._text = text
        self.update()

    def text(self) -> str:
        return self._text

    def set_color(self, key: str) -> None:
        self.color_key = key
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cy = self.height() / 2
        if self.color_key:
            c = QColor(T[self.color_key])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(26, cy), 3.6, 3.6)
        if self.rail.k > 0.02:
            p.setOpacity(self.rail.k)
            p.setPen(QColor(T["mute"]))
            p.setFont(make_font(12))
            x = 42 if self.color_key else 16
            p.drawText(QRectF(x, 0, self.width() - x - 4, self.height()), Qt.AlignmentFlag.AlignVCenter,
                       self._text)


class RailButton(QAbstractButton):
    """Кнопка внизу меню (закріпити меню, оновлення): у згорнутому меню — лише іконка."""

    def __init__(self, rail, icon: str, text: str = "", accent: bool = False):
        super().__init__()
        self.rail = rail
        self.icon_name = icon
        self.accent = accent
        self.flip = False
        self.setText(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(36 if accent else 32)
        self.hov = 0.0
        self._ha = Anim(self, self._set_hov, 150)

    def _set_hov(self, v):
        self.hov = v
        self.update()

    def enterEvent(self, e):
        self._ha.to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._ha.to(0.0)
        super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.accent:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(mix(QColor(T["acc"]), QColor(T["acc_fh"]), self.hov))
            p.drawRoundedRect(r, 10, 10)
            col = QColor("#FFFFFF")
        else:
            if self.hov > 0.01:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(qc("hover", int(255 * self.hov)))
                p.drawRoundedRect(r, 10, 10)
            col = mix(QColor(T["mute"]), QColor(T["text"]), self.hov)
        pm = icon_pixmap(self.icon_name, col.name(), 18)
        cy = r.center().y()
        p.save()
        p.translate(26, cy)
        if self.flip:
            p.rotate(180)
        p.drawPixmap(QPointF(-9, -9), pm)
        p.restore()
        if self.rail.k > 0.02 and self.text():
            p.setOpacity(self.rail.k)
            p.setPen(col)
            p.setFont(make_font(13, QFont.Weight.Medium if self.accent else QFont.Weight.Normal))
            p.drawText(QRectF(48, 0, r.width() - 52, r.height()), Qt.AlignmentFlag.AlignVCenter, self.text())


def fit_nav(area) -> None:
    """7.9 (аудит 2): у низькому вікні пункти меню трохи нижчі (36 → не менше 30), щоб «Налаштування» було видно без
    прокрутки. Рахуємо з підписами груп повної висоти — під час розгортання меню пункти не змінюють розміру."""
    nav = area.widget()
    lay = nav.layout() if nav is not None else None
    if lay is None:
        return
    shown = [w for w in (lay.itemAt(i).widget() for i in range(lay.count())) if w is not None and not w.isHidden()]
    items = [w for w in shown if isinstance(w, NavItem)]
    if not items:
        return
    rest = 24 * (len(shown) - len(items)) + lay.spacing() * len(shown)
    h = max(30, min(36, (area.height() - rest) // len(items)))
    for w in items:
        if w.height() != h or w.minimumHeight() != h:
            w.setFixedHeight(h)


class ScrollFade(QWidget):
    """Згасання біля краю прокручуваного меню: видно, що нижче (чи вище) є ще пункти."""

    def __init__(self, area, bottom: bool = True):
        super().__init__(area)
        self.area = area
        self.bottom = bottom
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        sb = area.verticalScrollBar()
        sb.valueChanged.connect(self.sync)
        sb.rangeChanged.connect(lambda *_: self.sync())
        self.sync()

    def sync(self, *_):
        fit_nav(self.area)
        sb = self.area.verticalScrollBar()
        more = sb.value() < sb.maximum() if self.bottom else sb.value() > sb.minimum()
        h = 28
        self.setGeometry(0, self.area.height() - h if self.bottom else 0, self.area.width(), h)
        self.setVisible(more)
        self.raise_()

    def paintEvent(self, _):
        p = QPainter(self)
        g = QLinearGradient(0, 0, 0, self.height())
        a, b = (qc("side", 0), qc("side", 255)) if self.bottom else (qc("side", 255), qc("side", 0))
        g.setColorAt(0, a)
        g.setColorAt(1, b)
        p.fillRect(self.rect(), g)


class RailShadow(QWidget):
    """Тінь праворуч від розгорнутого меню, що лежить поверх сторінки."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.k = 0.0

    def paintEvent(self, _):
        if self.k <= 0.01:
            return
        p = QPainter(self)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0, qc("shade", int((150 if UK.is_dark() else 80) * self.k)))
        g.setColorAt(1, qc("shade", 0))
        p.fillRect(self.rect(), g)


# ───────────────────────── скляне вікно поверх програми ─────────────────────────
def blurred(pm: QPixmap, factor: int = 10) -> QPixmap:
    """Швидке розмиття: зменшити й збільшити назад зі згладжуванням (двічі — м'якше)."""
    if pm.isNull():
        return pm
    w, h = pm.width(), pm.height()
    small = pm.scaled(max(1, w // factor), max(1, h // factor), Qt.AspectRatioMode.IgnoreAspectRatio,
                      Qt.TransformationMode.SmoothTransformation)
    mid = small.scaled(max(1, w // 3), max(1, h // 3), Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation)
    out = mid.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    out.setDevicePixelRatio(pm.devicePixelRatio())
    return out


class GlassSheet(QWidget):
    """Модальне «скляне» вікно всередині головного: розмитий і притемнений фон, картка виїжджає й проявляється.
    Наповнення — у self.body (QVBoxLayout). close_sheet() ховає з анімацією."""
    closed = pyqtSignal()

    def __init__(self, host: QWidget, width: int = 460, closable: bool = True):
        super().__init__(host)
        self.host = host
        self.closable = closable
        self.t = 0.0
        self.bg = None
        self._back = None
        self.card = QFrame(self)
        self.card.setObjectName("glass")
        self.card.setFixedWidth(width)
        self.body = vbox(self.card, (26, 24, 26, 22), 12)
        self.eff = QGraphicsOpacityEffect(self.card)
        self.eff.setOpacity(0.0)
        self.card.setGraphicsEffect(self.eff)
        self.anim = Anim(self, self._step, 340, OUT)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()

    def open(self) -> None:
        self.bg = blurred(self.host.grab())
        self.setGeometry(self.host.rect())
        self.raise_()
        self.show()
        self._back = self.host.focusWidget()
        self.setFocus()
        self._place()
        self.anim.to(1.0, 0.0)

    def close_sheet(self) -> None:
        self.anim.to(0.0, ms=240, done=self._gone, curve=QEasingCurve.Type.InCubic)

    def _gone(self):
        self.hide()
        try:  # 7.9 (аудит 2): фокус — туди, де був до вікна
            if self._back is not None and self._back.isVisible():
                self._back.setFocus()
        except RuntimeError:  # той віджет уже видалено
            pass
        self.closed.emit()
        self.deleteLater()

    def _step(self, t):
        self.t = t
        self.eff.setOpacity(t)
        self.raise_()
        self._place()
        self.update()

    def _place(self):
        self.card.adjustSize()
        cw, ch = self.card.width(), self.card.sizeHint().height()
        self.card.resize(cw, ch)
        x = (self.width() - cw) // 2
        y = (self.height() - ch) // 2 + int(22 * (1 - self.t))
        self.card.move(x, y)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and self.closable:
            self.close_sheet()
        e.accept()  # 7.9 (аудит 2): як і клік — до сторінки під склом клавіші не доходять

    def focusNextPrevChild(self, forward: bool) -> bool:
        """7.9 (аудит 2): Tab ходить лише карткою вікна: раніше фокус ішов на сторінку під склом, і пробіл натискав
        там невидимі кнопки."""
        items, w = [], self.nextInFocusChain()
        while w is not None and w is not self:
            if (self.card.isAncestorOf(w) and w.isVisibleTo(self) and w.isEnabled()
                    and w.focusPolicy() & Qt.FocusPolicy.TabFocus):
                items.append(w)
            w = w.nextInFocusChain()
        if not items:
            self.setFocus()
            return True
        cur = self.focusWidget()
        i = items.index(cur) + (1 if forward else -1) if cur in items else 0 if forward else -1
        items[i % len(items)].setFocus(Qt.FocusReason.TabFocusReason if forward else
                                       Qt.FocusReason.BacktabFocusReason)
        return True

    def mousePressEvent(self, e):
        e.accept()  # під склом нічого не натискається

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.bg is not None:
            p.setOpacity(self.t)
            p.drawPixmap(self.rect(), self.bg)
            p.setOpacity(1.0)
        p.fillRect(self.rect(), qc("shade", int((150 if UK.is_dark() else 70) * self.t)))
        # м'яка нейтральна тінь під карткою (6.18: без кольорового світіння)
        cr = QRectF(self.card.geometry())
        p.setPen(Qt.PenStyle.NoPen)
        base = 16 if UK.is_dark() else 5
        for i in range(8):
            p.setBrush(qc("shade", int(base * self.t * (1 - i / 8))))
            d = 2 + i * 4
            p.drawRoundedRect(cr.adjusted(-d, -d + 12, d, d + 16), 16 + d, 16 + d)


# ───────────────────────── кругове перемикання теми ─────────────────────────
class ThemeReveal(QWidget):
    """Знімок вікна в старій темі, у якому розростається коло з новою темою."""

    def __init__(self, host: QWidget, old: QPixmap, origin: QPoint):
        super().__init__(host)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.old = old
        self.origin = QPointF(origin)
        self.r = 0.0
        self.setGeometry(host.rect())
        corners = [QPointF(0, 0), QPointF(self.width(), 0), QPointF(0, self.height()),
                   QPointF(self.width(), self.height())]
        self.r_max = max(math.hypot(c.x() - self.origin.x(), c.y() - self.origin.y()) for c in corners) + 4
        self.anim = Anim(self, self._step, 620, INOUT)
        self.raise_()
        self.show()

    def start(self) -> None:
        self.raise_()
        self.anim.to(1.0, 0.0, done=self.deleteLater)

    def _step(self, t):
        self.r = self.r_max * t
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)
        path.addRect(QRectF(self.rect()))
        path.addEllipse(self.origin, self.r, self.r)
        p.setClipPath(path)
        p.drawPixmap(0, 0, self.old)
        p.setClipping(False)
        if 0 < self.r < self.r_max:
            p.setPen(QPen(QColor(T["line3"]), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(self.origin, self.r, self.r)


def reveal_theme(window: QWidget, name: str, origin: QPoint = None) -> None:
    """Перемкнути тему з круговою анімацією від точки origin (координати вікна)."""
    if not UK.MOTION["on"] or not window.isVisible():
        UK.set_theme(name)
        return
    old = window.grab()
    ov = ThemeReveal(window, old, origin or QPoint(window.width() // 2, window.height() // 2))
    QApplication.processEvents()
    UK.set_theme(name)
    ov.start()


# ───────────────────────── заставка ─────────────────────────
def _span(t: float, a: float, b: float) -> float:
    """Частина спільного часу t від a до b як власний відрізок 0…1 з м'яким кінцем."""
    x = max(0.0, min(1.0, (t - a) / (b - a)))
    return 1 - (1 - x) ** 3


class Splash(QWidget):
    """Заставка під час запуску (7.9): нерівний графік часу кадру вирівнюється, червоніє й складається в «X».
    Головне вікно будується в потоці інтерфейсу, тож після вступу кадри завмирають: останній кадр — завершений
    логотип, а не смужка, що зупинилась посередині. finish(window) — плавно передає місце головному вікну."""
    MS = 600  # вікно починає будуватися лише після вступу: довше — довше чекати
    N = 96    # точок графіка
    ARM = 33.0  # пів сторони «X»

    def __init__(self, title: str, sub: str):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
                         | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(480, 320)
        self.title, self.sub = title, sub
        self.t = 0.0    # вступ
        self.out = 0.0  # передача місця вікну
        seed, self.noise = 11, []
        for i in range(self.N):  # той самий «запис» щоразу: рівніший що далі, з трьома фризами на початку
            seed = seed * 16807 % 2147483647
            calm = max(0.0, 1 - i / (self.N * 0.62))
            spike = {9: 34, 21: 46, 34: 28}.get(i, 0)
            self.noise.append(((seed / 2147483647 - 0.5) * 22 + spike) * calm)
        self.anim = Anim(self, self._intro, self.MS, QEasingCurve.Type.Linear)
        scr = QApplication.primaryScreen()
        if scr:
            g = scr.availableGeometry()
            self.move(g.center() - QPoint(self.width() // 2, self.height() // 2))

    def _intro(self, t):
        self.t = t
        self.update()

    def play(self, then) -> None:
        self.show()
        self.anim.to(1.0, 0.0, done=lambda: QTimer.singleShot(40, then))

    def finish(self, window: QWidget) -> None:
        window.setWindowOpacity(0.0)
        window.show()
        # 6.14: перший кадр головного вікна й черга подій після його створення (розкладка, перше малювання, таймери
        # з конструктора) — ≈0,1 с на слабкому ПК. Обробляємо їх, поки вікно ще прозоре, а заставка на місці;
        # інакше вони з'їдали перший кадр передачі, і вона помітно смикалась.
        window.repaint()
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        self._handed = False

        def step(v):
            if not self._handed:
                self.out = v
                self.update()
                self.setWindowOpacity(1 - v)
                window.setWindowOpacity(v)

        def done():
            if self._handed:
                return
            self._handed = True
            self._out.a.stop()  # жодного кроку після передачі: запізнілий крок лишив би вікно напівпрозорим
            window.setWindowOpacity(1.0)
            self.close()
            self.deleteLater()
        # 6.13.1: анімацію тримаємо в self. Як локальну змінну Python знищував її одразу після виходу з finish(),
        # її кроки більше не викликалися — головне вікно лишалося повністю прозорим, а заставка висіла зверху
        # («програма зависла на завантаженні»).
        self._out = Anim(self, step, 420, INOUT)  # м'який початок і кінець — без різкого спалаху вікна
        self._out.to(1.0, 0.0, done=done)
        # запасний шлях: вікно з'явиться, навіть якщо анімація не дійшла до кінця (потік інтерфейсу одразу після
        # появи вікна буває зайнятий кілька секунд — тоді цей таймер спрацьовує раніше за анімацію)
        QTimer.singleShot(1500, done)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(10, 10, -10, -10)
        p.setOpacity(_span(self.t, 0.0, 0.22))
        p.setPen(QPen(QColor(T["line2"]), 1))
        p.setBrush(QColor(T["surf"]))
        p.drawRoundedRect(r, 16, 16)
        c = QPointF(r.center().x(), r.top() + 112)
        self._paint_mark(p, r, c)
        k = _span(self.t, 0.66, 1.0)
        p.setOpacity(k)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(26, QFont.Weight.Medium))
        p.drawText(QRectF(r.left(), r.top() + 184 + 10 * (1 - k), r.width(), 34), Qt.AlignmentFlag.AlignCenter,
                   self.title)
        p.setPen(QColor(T["mute"]))
        p.setFont(make_font(12))
        p.drawText(QRectF(r.left(), r.top() + 220 + 10 * (1 - k), r.width(), 18), Qt.AlignmentFlag.AlignCenter,
                   self.sub)
        self._paint_ticks(p, r)

    def _paint_mark(self, p: QPainter, r: QRectF, c: QPointF) -> None:
        """Графік -> червона риска «X», поверх неї — світла."""
        drawn = _span(self.t, 0.04, 0.46)
        fold = _span(self.t, 0.40, 0.80)
        cross = _span(self.t, 0.66, 0.96)
        arm, left, w = self.ARM, r.left() + 1, r.width() - 2
        pts = []
        for i in range(max(2, round(self.N * drawn))):
            u = i / (self.N - 1)
            x0, y0 = left + w * u, c.y() - self.noise[i] * (1 - fold) ** 3
            x1, y1 = c.x() + arm * (2 * u - 1), c.y() + arm * (1 - 2 * u)
            pts.append(QPointF(x0 + (x1 - x0) * fold, y0 + (y1 - y0) * fold))
        p.save()
        p.setClipRect(r.adjusted(1, 1, -1, -1))
        p.translate(c)
        p.scale(1 + 0.16 * self.out, 1 + 0.16 * self.out)  # знак трохи наближається, поки проступає вікно
        p.translate(-c.x(), -c.y())
        # сірий початок запису -> червоний рівний кінець; складаючись, уся риска червоніє
        g = QLinearGradient(left, 0, left + w, 0)
        red = QColor(T["acc"])
        g.setColorAt(0.0, mix(QColor(T["mute"]), red, fold))
        g.setColorAt(0.62, red)
        pen = QPen(g, 2.2 + 14.8 * fold)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath(pts[0])
        for q in pts[1:]:
            path.lineTo(q)
        p.drawPath(path)
        if cross > 0:
            pen = QPen(QColor(T["text"]), 17)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            d = 2 * arm * cross
            p.drawLine(QPointF(c.x() - arm, c.y() - arm), QPointF(c.x() - arm + d, c.y() - arm + d))
        p.restore()

    def _paint_ticks(self, p: QPainter, r: QRectF) -> None:
        """Шкала приладу внизу: засвічується разом зі вступом."""
        n, step = 41, 6
        x0, y = r.center().x() - (n - 1) * step / 2, r.bottom() - 24
        lit = _span(self.t, 0.1, 1.0) * n
        p.setOpacity(_span(self.t, 0.0, 0.3))
        for i in range(n):
            p.setPen(QPen(QColor(T["acc"] if i < lit else T["line2"]), 1.4))
            p.drawLine(QPointF(x0 + i * step, y), QPointF(x0 + i * step, y - (10 if i % 10 == 0 else 6)))


# ───────────────────────── лічильник ─────────────────────────
class CountLabel(QLabel):
    """Число, що «набігає» до нового значення. fmt(v) -> текст."""

    def __init__(self, fmt=lambda v: f"{v:.0f}", obj: str = None, ms: int = 900):
        super().__init__(fmt(0))
        if obj:
            self.setObjectName(obj)
        self.fmt = fmt
        self.target = None
        self.anim = Anim(self, lambda v: self.setText(self.fmt(v)), ms, OUT)

    def set_value(self, v: float, animate: bool = True) -> None:
        self.target = v
        if animate:
            self.anim.to(float(v))
        else:
            self.anim.set(float(v))


# ───────────────────────── шкала-кільце ─────────────────────────
class Gauge(QWidget):
    """Кільце з поділок (як шкала приладу): поділки до значення — кольором рівня, по центру — відсотки й підпис."""

    def __init__(self, size: int = 168, caption: str = "", ticks: int = 54):
        super().__init__()
        self.setFixedSize(size, size)
        self.caption = caption
        self.ticks = ticks
        self.v = 0.0
        self.color_key = None  # None — колір за рівнем
        self.anim = Anim(self, self._set, 900, OUT)

    def _set(self, v):
        self.v = v
        self.update()

    def set_value(self, frac: float, animate: bool = True, ms: int = None) -> None:
        frac = max(0.0, min(1.0, frac))
        if animate:
            self.anim.to(frac, ms=ms)
        else:
            self.anim.set(frac)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        c = QPointF(w / 2, w / 2)
        r_out, r_in = w / 2 - 6, w / 2 - 22
        start, span = 225.0, 270.0  # від лівого низу за годинниковою стрілкою
        lit = self.v * self.ticks
        hi = QColor(T[self.color_key]) if self.color_key else level_color(self.v)
        for i in range(self.ticks):
            a = math.radians(start - span * i / (self.ticks - 1))
            ca, sa = math.cos(a), -math.sin(a)
            p1 = QPointF(c.x() + r_in * ca, c.y() + r_in * sa)
            p2 = QPointF(c.x() + r_out * ca, c.y() + r_out * sa)
            if i < lit:
                col = QColor(hi)
                frac_on = min(1.0, lit - i)
                col.setAlpha(int(255 * (0.35 + 0.65 * frac_on)))
                pen = QPen(col, 3.2)
            else:
                pen = QPen(QColor(T["line2"]), 3.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(p1, p2)
        p.setPen(QColor(T["text"]))
        num = f"{round(self.v * 100)}"
        f = make_font(int(w * 0.22), QFont.Weight.Medium, mono=True)
        p.setFont(f)
        fm = p.fontMetrics()
        nw = fm.horizontalAdvance(num)
        f2 = make_font(int(w * 0.1), QFont.Weight.Normal, mono=True)
        p.setFont(f2)
        pw = p.fontMetrics().horizontalAdvance("%")
        x0 = c.x() - (nw + pw + 2) / 2
        p.setFont(f)
        p.drawText(QRectF(x0, c.y() - w * 0.2, nw + 2, w * 0.3), Qt.AlignmentFlag.AlignVCenter, num)
        p.setFont(f2)
        p.setPen(QColor(T["mute"]))
        p.drawText(QRectF(x0 + nw + 2, c.y() - w * 0.14, pw + 2, w * 0.3), Qt.AlignmentFlag.AlignVCenter, "%")
        if self.caption:
            p.setPen(QColor(T["mute"]))
            p.setFont(make_font(12))
            p.drawText(QRectF(10, c.y() + w * 0.12, w - 20, 18), Qt.AlignmentFlag.AlignCenter, self.caption)


# ───────────────────────── живий графік ─────────────────────────
class LiveGraph(QWidget):
    """Площа під лінією за останні N замірів, з плавним прокручуванням до нового значення.
    values — частки 0…1 (або абсолютні з max_value)."""

    def __init__(self, n: int = 40, height: int = 120, color_key: str = "acc", grid: bool = True,
                 max_value: float = 1.0):
        super().__init__()
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.n = n
        self.vals = []
        self.color_key = color_key
        self.grid = grid
        self.max_value = max_value
        self.shift = 0.0
        self.anim = Anim(self, self._set_shift, 700, QEasingCurve.Type.OutQuad)

    def _set_shift(self, v):
        self.shift = v
        self.update()

    def push(self, v: float) -> None:
        self.vals.append(float(v))
        del self.vals[:-(self.n + 2)]
        self.anim.to(0.0, 1.0)

    def set_values(self, vals) -> None:
        self.vals = [float(v) for v in vals][-(self.n + 2):]
        self.shift = 0.0
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 4, -1, -1)
        if self.grid:
            p.setPen(QPen(QColor(T["line"]), 1, Qt.PenStyle.DashLine))
            for k in range(1, 4):
                y = r.top() + r.height() * k / 4
                p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
        vals = self.vals[-(self.n + 1):]
        if len(vals) < 2:
            return
        step = r.width() / (self.n - 1)
        off = self.shift * step
        top = self.max_value or 1.0
        pts = []
        for i, v in enumerate(vals):
            x = r.right() - (len(vals) - 1 - i) * step + off
            y = r.bottom() - r.height() * max(0.0, min(1.0, v / top))
            pts.append(QPointF(x, y))
        line = QPainterPath(pts[0])
        for a, b in zip(pts, pts[1:]):  # згладжування: кубічні криві між точками
            mx = (a.x() + b.x()) / 2
            line.cubicTo(QPointF(mx, a.y()), QPointF(mx, b.y()), b)
        p.setClipRect(r)
        area = QPainterPath(line)
        area.lineTo(pts[-1].x(), r.bottom())
        area.lineTo(pts[0].x(), r.bottom())
        area.closeSubpath()
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, qc(self.color_key, 44 if UK.is_dark() else 36))
        g.setColorAt(1, qc(self.color_key, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawPath(area)
        pen = QPen(QColor(T[self.color_key]), 2)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(line)
        last = pts[-1]
        if last.x() <= r.right() + 0.5:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T[self.color_key]))
            p.drawEllipse(last, 3, 3)


# ───────────────────────── галочка успіху ─────────────────────────
class CheckBurst(QWidget):
    """Коло, що наповнюється, і галочка, що малюється штрихом, — плюс короткий спалах."""

    def __init__(self, size: int = 64, color_key: str = "ok"):
        super().__init__()
        self.setFixedSize(size, size)
        self.color_key = color_key
        self.t = 0.0
        self.anim = Anim(self, self._set, 800, OUT)

    def _set(self, t):
        self.t = t
        self.update()

    def play(self) -> None:
        self.anim.to(1.0, 0.0)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = self.width()
        c = QPointF(s / 2, s / 2)
        col = QColor(T[self.color_key])
        t = self.t
        # спалах
        if 0.2 < t < 1.0:
            k = (t - 0.2) / 0.8
            p.setPen(QPen(qc(self.color_key, int(160 * (1 - k))), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, s * 0.3 + s * 0.2 * k, s * 0.3 + s * 0.2 * k)
        a = min(1.0, t / 0.45)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc(self.color_key, int(60 * a)))
        p.drawEllipse(c, s * 0.42 * a, s * 0.42 * a)
        p.setBrush(col)
        p.drawEllipse(c, s * 0.3 * a, s * 0.3 * a)
        k = max(0.0, min(1.0, (t - 0.35) / 0.5))
        if k > 0:
            path = QPainterPath(QPointF(s * 0.37, s * 0.51))
            path.lineTo(QPointF(s * 0.46, s * 0.6))
            path.lineTo(QPointF(s * 0.64, s * 0.41))
            pen = QPen(QColor(T["bg"] if UK.is_dark() else "#FFFFFF"), s * 0.055)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            total = path.length()
            pen.setDashPattern([total * k / pen.widthF(), 1000])
            p.setPen(pen)
            p.drawPath(path)


class Spinner(QWidget):
    """Маленьке кільце очікування."""

    def __init__(self, size: int = 18, color_key: str = "acc"):
        super().__init__()
        self.setFixedSize(size, size)
        self.color_key = color_key
        self.a = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self):
        self.timer.start(16)
        self.show()

    def stop(self):
        self.timer.stop()

    def _tick(self):
        self.a = (self.a + 7) % 360
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        p.setPen(QPen(QColor(T["line2"]), 2))
        p.drawEllipse(r)
        g = QConicalGradient(r.center(), -self.a)
        g.setColorAt(0, QColor(T[self.color_key]))
        g.setColorAt(0.7, qc(self.color_key, 0))
        pen = QPen(g, 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(r, int(-self.a * 16), 270 * 16)


# ───────────────────────── картки головної ─────────────────────────
class ActionTile(QAbstractButton):
    """Швидка дія: іконка в червоному квадраті (як плитки «Інструментів»), назва, пояснення; при наведенні — підйом."""

    def __init__(self, icon: str, title: str, desc: str):
        super().__init__()
        self.icon_name, self.title, self.desc = icon, title, desc
        self.badge = ""
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMinimumHeight(70)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.hov = 0.0
        self._ha = Anim(self, self._set, 200)

    def setText(self, text):  # для доступності й тестів: text() — назва
        super().setText(text)

    def set_badge(self, text: str) -> None:
        self.badge = text
        self.update()

    def _set(self, v):
        self.hov = v
        self.update()

    def enterEvent(self, e):
        self._ha.to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._ha.to(0.0)
        super().leaveEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        h = self.hov
        r = QRectF(self.rect()).adjusted(1, 2 - 2 * h, -1, -1 - 2 * h)
        p.setPen(QPen(mix(QColor(T["line"]), QColor(T["line3"]), h), 1))
        p.setBrush(mix(QColor(T["surf"]), QColor(T["surf2"]), h))
        p.drawRoundedRect(r, 14, 14)
        box = QRectF(r.left() + 14, r.center().y() - 18, 36, 36)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc("acc", 34 + int(30 * h)))
        p.drawRoundedRect(box, 10, 10)
        p.drawPixmap(QPointF(box.center().x() - 9, box.center().y() - 9),
                     icon_pixmap(self.icon_name, T["acc_h"] if h else T["acc"], 18))
        x = box.right() + 12
        # 7.9: на вужчій плитці «УВІМК.» налазило на назву («Вимкнути режим гри») — тоді лишається сама крапка
        tight = False
        if self.badge:
            p.setFont(make_font(14, QFont.Weight.Medium))
            tw = p.fontMetrics().horizontalAdvance(self.title)
            p.setFont(make_font(11))
            tight = x + tw + 24 > r.right() - 14 - p.fontMetrics().horizontalAdvance(self.badge)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(14, QFont.Weight.Medium))
        # 7.9 (аудит): із закріпленим меню довга назва обривалася посеред літери — «…», як у плиток «Інструментів»
        p.drawText(QRectF(x, r.top() + 13, r.width() - x - 14, 20), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideRight, int(r.width() - x - 14)))
        p.setPen(QColor(T["sub"]))
        p.setFont(make_font(12))
        fm = p.fontMetrics()
        p.drawText(QRectF(x, r.top() + 34, r.width() - x - 16, 18), Qt.AlignmentFlag.AlignVCenter,
                   fm.elidedText(self.desc, Qt.TextElideMode.ElideRight, int(r.width() - x + r.left() - 16)))
        if self.badge:  # стан (наприклад, режим гри увімкнено): крапка ok і тихий текст
            p.setFont(make_font(11))
            bw = 0 if tight else p.fontMetrics().horizontalAdvance(self.badge)
            bx = r.right() - bw - 14
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["ok"]))
            p.drawEllipse(QPointF(bx - 8, r.top() + 19), 3, 3)
            if not tight:
                p.setPen(QColor(T["sub"]))
                p.drawText(QRectF(bx, r.top() + 10, bw + 2, 18), Qt.AlignmentFlag.AlignVCenter, self.badge)
        if self.hasFocus():
            p.setPen(QPen(QColor(T["acc_h"]), 1.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(0.7, 0.7, -0.7, -0.7), 14, 14)


class MetricTile(QFrame):
    """Живий показник: іконка й назва, число з одиницею (моно, як на приладі), підпис і графік за останні хвилини.
    color_key — колір графіка: нейтральний, доки показник у нормі; warn / bad — коли ні."""

    def __init__(self, icon: str, caption: str, color_key: str = "dim", unit: str = "%", n: int = 40):
        super().__init__()
        self.setObjectName("card")
        self.icon_name, self.caption, self.color_key, self.unit = icon, caption, color_key, unit
        self.setMinimumHeight(118)
        v = vbox(self, (16, 14, 16, 10), 4)
        top = hbox(spacing=8)
        self.ico = QLabel()
        self.ico.setFixedSize(24, 24)
        top.addWidget(self.ico)
        cap = QLabel(caption)
        cap.setObjectName("h3")
        top.addWidget(cap, 1)
        self.num = CountLabel(lambda v: f"{v:.0f}", ms=700)
        self.num.setStyleSheet(f"{UK.MONO_CSS} font-size: 22px; font-weight: 500;")
        top.addWidget(self.num)
        self.unit_lbl = QLabel(unit)
        self.unit_lbl.setObjectName("muted")
        top.addWidget(self.unit_lbl, 0, Qt.AlignmentFlag.AlignBottom)
        v.addLayout(top)
        self.detail = QLabel("")
        self.detail.setTextFormat(Qt.TextFormat.PlainText)  # 7.9 (аудит): тут назви заліза
        self.detail.setObjectName("desc")
        v.addWidget(self.detail)
        self.graph = LiveGraph(n, 40, color_key, grid=False)
        v.addWidget(self.graph, 1)
        self.retheme()

    def retheme(self):
        self.ico.setPixmap(icon_pixmap(self.icon_name, T["sub"], 18))
        self.graph.color_key = self.color_key

    def set_color(self, key: str) -> None:
        if key != self.color_key:
            self.color_key = key
            self.retheme()

    def push(self, value: float, frac: float = None, text: str = None) -> None:
        """value — число на картці; frac — висота на графіку (0…1)."""
        self.num.set_value(value)
        self.graph.push(value / 100 if frac is None else frac)
        if text is not None:
            self.detail.setText(text)


# ───────────────────────── вибір теми в налаштуваннях ─────────────────────────
class ThemeCard(QAbstractButton):
    """Картка теми з мініатюрою вікна в її кольорах. name: system | dark | light."""

    def __init__(self, name: str, title: str):
        super().__init__()
        self.name, self.title = name, title
        self.setText(title)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(132)
        self.setMinimumWidth(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.hov = 0.0
        self._ha = Anim(self, self._set, 160)

    def _set(self, v):
        self.hov = v
        self.update()

    def enterEvent(self, e):
        self._ha.to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._ha.to(0.0)
        super().leaveEvent(e)

    @staticmethod
    def _mini(p: QPainter, r: QRectF, pal: dict) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["bg"]))
        p.drawRoundedRect(r, 8, 8)
        side = QRectF(r.left(), r.top(), r.width() * 0.22, r.height())
        p.setBrush(QColor(pal["side"]))
        p.drawRoundedRect(side, 8, 8)
        p.drawRect(QRectF(side.right() - 8, side.top(), 8, side.height()))
        for i in range(4):
            p.setBrush(QColor(pal["acc"] if i == 0 else pal["line2"]))
            p.drawRoundedRect(QRectF(side.left() + 6, side.top() + 10 + i * 11, side.width() - 12, 5), 2.5, 2.5)
        x0 = side.right() + 8
        hero = QRectF(x0, r.top() + 9, r.right() - x0 - 8, r.height() * 0.42)
        p.setBrush(QColor(pal["surf"]))
        p.drawRoundedRect(hero, 5, 5)
        n = 12
        bw = (hero.width() * 0.55) / n
        for i in range(n):
            h = (hero.height() - 12) * (0.2 + 0.8 * (i + 1) / n)
            p.setBrush(QColor(pal["acc"] if i < n * 0.6 else pal["line2"]))
            p.drawRect(QRectF(hero.left() + 8 + i * bw, hero.bottom() - 6 - h, bw - 1.2, h))
        y = hero.bottom() + 6
        tw = (r.right() - x0 - 8 - 12) / 3
        for i in range(3):
            p.setBrush(QColor(pal["surf"]))
            p.drawRoundedRect(QRectF(x0 + i * (tw + 6), y, tw, r.bottom() - y - 8), 4, 4)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        on = self.isChecked()
        p.setPen(QPen(QColor(T["acc"]) if on else mix(QColor(T["line"]), QColor(T["line3"]), self.hov),
                      2 if on else 1))
        p.setBrush(QColor(T["surf"]))
        p.drawRoundedRect(r, 14, 14)
        prev = QRectF(r.left() + 10, r.top() + 10, r.width() - 20, r.height() - 46)
        if self.name == "system":
            p.save()
            clip = QPainterPath()
            clip.moveTo(prev.topLeft())
            clip.lineTo(prev.topRight())
            clip.lineTo(prev.bottomLeft())
            clip.closeSubpath()
            p.setClipPath(clip)
            self._mini(p, prev, UK.THEMES["dark"])
            p.restore()
            p.save()
            clip = QPainterPath()
            clip.moveTo(prev.topRight())
            clip.lineTo(prev.bottomRight())
            clip.lineTo(prev.bottomLeft())
            clip.closeSubpath()
            p.setClipPath(clip)
            self._mini(p, prev, UK.THEMES["light"])
            p.restore()
        else:
            self._mini(p, prev, UK.THEMES[self.name])
        p.setPen(QPen(QColor(T["line"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(prev, 8, 8)
        cy = r.bottom() - 18
        p.setPen(QPen(QColor(T["acc"]) if on else QColor(T["line3"]), 1.6))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(r.left() + 20, cy), 7, 7)
        if on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["acc"]))
            p.drawEllipse(QPointF(r.left() + 20, cy), 4, 4)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(13, QFont.Weight.Medium if on else QFont.Weight.Normal))
        p.drawText(QRectF(r.left() + 34, cy - 10, r.width() - 40, 20), Qt.AlignmentFlag.AlignVCenter, self.title)


# ───────────────────────── сніг (7.5.2) ─────────────────────────
def snow_season(today=None) -> bool:
    """Зима: з 1 грудня до кінця лютого."""
    import datetime
    return (today or datetime.date.today()).month in (12, 1, 2)


class SnowLayer(QWidget):
    """Легкий сніг поверх вікна. Мишу не ловить. Щоб не їсти процесор, перемальовує лише клаптики навколо сніжинок,
    а не все вікно, і стоїть на паузі, коли вікно згорнуте, сховане в трей чи неактивне (зокрема під час гри)."""

    FPS_MS = 66  # 15 кадрів/с — для повільного снігу досить (7.9: удвічі менше перемальовувань)
    IDLE_MS = 700  # на паузі лише перевіряємо, чи вікно знову активне
    AREA_PER_FLAKE = 34000  # 1280×840 ≈ 31 сніжинка — «трохи», а не хуртовина
    MAX_FLAKES = 110

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        import random
        import time
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._rnd = random.Random()
        self._clock = time.monotonic
        self._last = self._clock()
        self.flakes: list = []  # [x, y, r, vy, phase, sway, alpha]
        self.running = False
        self.paused = False
        self.force_active = False  # тести й демо-відео: не чекати активного вікна
        self.dirty_area = 0  # площа останнього перемальовування (тест: сніг не перемальовує все вікно)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.hide()
        parent.installEventFilter(self)

    # ── увімкнення ──
    def set_on(self, on: bool) -> None:
        self.running = bool(on)
        if self.running:
            self.setGeometry(self.parentWidget().rect())
            self._fill()
            self.raise_()
            self.show()
            self._last = self._clock()
            self.paused = False
            self.timer.start(self.FPS_MS)
        else:
            self.timer.stop()
            self.flakes = []
            self.hide()

    def _count(self) -> int:
        return max(12, min(self.MAX_FLAKES, self.width() * self.height() // self.AREA_PER_FLAKE))

    def _new(self, top: bool = False) -> list:
        r = self._rnd.uniform(1.2, 3.2)
        y = -r - self._rnd.uniform(0, 40) if top else self._rnd.uniform(0, max(1, self.height()))
        return [self._rnd.uniform(0, max(1, self.width())), y, r, 16 + r * 11, self._rnd.uniform(0, 6.28),
                self._rnd.uniform(5, 16), self._rnd.uniform(0.35, 0.85)]

    def _fill(self) -> None:
        self.flakes = [self._new() for _ in range(self._count())]

    def active(self) -> bool:
        if self.force_active:
            return True
        w = self.window()
        return w.isVisible() and not w.isMinimized() and w.isActiveWindow()

    @staticmethod
    def _rect(f) -> QRect:
        d = int(f[2]) + 3
        x = f[0] + math.sin(f[4]) * f[5]
        return QRect(int(x) - d, int(f[1]) - d, 2 * d + 1, 2 * d + 1)

    def step(self, dt: float):
        """Зсуває сніжинки на dt секунд -> ділянки, які треба перемалювати."""
        h = self.height()
        dirty = []
        for f in self.flakes:
            dirty.append(self._rect(f))
            f[1] += f[3] * dt
            f[4] += dt * 0.9
            if f[1] - f[2] > h:
                f[:] = self._new(top=True)
            dirty.append(self._rect(f))
        return dirty

    def _tick(self) -> None:
        now = self._clock()
        dt, self._last = min(0.1, now - self._last), now
        if not self.active():
            if not self.paused:
                self.paused = True
                self.timer.setInterval(self.IDLE_MS)
            return
        if self.paused:  # повернулися до вікна — без стрибка сніжинок за час паузи
            self.paused = False
            self.timer.setInterval(self.FPS_MS)
            return
        rects = self.step(dt)
        self.dirty_area = sum(r.width() * r.height() for r in rects)
        for r in rects:
            self.update(r)

    def eventFilter(self, obj, ev):
        if obj is self.parentWidget() and ev.type() == ev.Type.Resize and self.running:
            self.setGeometry(obj.rect())
            n = self._count()
            if len(self.flakes) < n:
                self.flakes += [self._new() for _ in range(n - len(self.flakes))]
            else:
                del self.flakes[n:]
            self.raise_()
        return False

    def paintEvent(self, e):
        if not self.flakes:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        dark = QColor(T["bg"]).lightness() < 128
        base = QColor("#FFFFFF") if dark else QColor("#9DB2C7")  # на світлій темі білий сніг не видно
        clip = e.rect()
        for f in self.flakes:
            r = self._rect(f)
            if not clip.intersects(r):
                continue
            c = QColor(base)
            c.setAlphaF(f[6])
            p.setBrush(c)
            p.drawEllipse(QPointF(f[0] + math.sin(f[4]) * f[5], f[1]), f[2], f[2])
        p.end()
