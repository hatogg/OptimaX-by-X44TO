"""
OptimaX 7.9 — спільний вигляд сторінок: шапка зі шкалою (HeroCard), заголовки груп, показники; для «Ігор» і
«Бібліотеки» — шапка режиму гри, шапка вибраної гри, заглушка обкладинки. Графіт і один червоний акцент: червоним —
лише дія й те, що справді ввімкнено, цифри — моноширинні, як на приладі.
Лише малювання й розкладка; що робити — вирішують сторінки (pages_tools.GamesPage, pages_library.LibraryPage).
"""
from __future__ import annotations

import re
import time

from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer
from PyQt6.QtGui import (QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                         QRadialGradient)
from PyQt6.QtWidgets import QFrame, QLabel, QSizePolicy, QWidget

import ui_motion as UM
from i18n import tr
from ui_kit import MONO_CSS, T, hbox, is_dark, label, make_font, qc, tip_text, vbox

RADIUS = 16


def initials(name: str) -> str:
    """Монограма гри: «Counter-Strike 2» -> «CS», «Fortnite» -> «FO», «7 Days to Die» -> «7D»."""
    words = [w for w in re.split(r"[^\w]+", name or "", flags=re.UNICODE) if w]
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def cover_art(name: str, w: int, h: int, icon: QPixmap = None) -> QPixmap:
    """Заглушка обкладинки: графіт, монограма (чи значок гри) й поділки шкали. Однакова в обох темах, як і справжні
    обкладинки; назва — поруч, підписом картки."""
    pm = QPixmap(w * 2, h * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, w, h), 10, 10)
    p.setClipPath(clip)
    g = QLinearGradient(0, 0, w * 0.6, h)
    g.setColorAt(0, QColor("#2C2C31"))
    g.setColorAt(1, QColor("#151517"))
    p.fillRect(QRectF(0, 0, w, h), g)
    glow = QRadialGradient(QPointF(w * 0.92, h * 0.04), h * 0.55)
    glow.setColorAt(0, QColor(255, 255, 255, 26))
    glow.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(0, 0, w, h), glow)
    p.setPen(QColor("#83838C"))
    p.setFont(make_font(int(w * 0.36), QFont.Weight.Medium, mono=True))
    if icon is not None and not icon.isNull():
        p.drawPixmap(int(w / 2 - 24), int(h * 0.46 - 24), icon)
    else:
        p.drawText(QRectF(0, h * 0.26, w, h * 0.4), Qt.AlignmentFlag.AlignCenter, initials(name))
    x, i = 14.0, 0
    while x < w - 14:  # поділки: перша — акцент
        p.setPen(QPen(QColor("#D92D3A") if i == 0 else QColor(255, 255, 255, 46 if i % 5 == 0 else 24), 1.4))
        p.drawLine(QPointF(x, h - 20), QPointF(x, h - (12 if i % 5 else 9)))
        x += 6
        i += 1
    p.end()
    return pm


def wrap_lines(text: str, font: QFont, width: float, lines: int = 2) -> list:
    """Текст -> не більше lines рядків за шириною; що не влізло — «…» в останньому."""
    m = QFontMetricsF(font)
    out, cur, words = [], "", (text or "").split()
    for i, word in enumerate(words):
        nxt = f"{cur} {word}".strip()
        if cur and m.horizontalAdvance(nxt) > width:
            if len(out) == lines - 1:
                rest = " ".join([cur] + words[i:])
                return out + [m.elidedText(rest, Qt.TextElideMode.ElideRight, width)]
            out.append(cur)
            cur = word
        else:
            cur = nxt
    return (out + [m.elidedText(cur, Qt.TextElideMode.ElideRight, width)]) if cur else out


class GroupHead(QWidget):
    """Заголовок групи: підпис, тонка лінія, лічильник моноширинним («3 / 4»)."""

    def __init__(self, title: str, count: str = ""):
        super().__init__()
        h = hbox(self, (0, 8, 0, 0), 12)
        h.addWidget(label(title.upper(), "micro"))
        ln = QFrame()
        ln.setObjectName("gline")
        ln.setFixedHeight(1)
        h.addWidget(ln, 1)
        self.count = label(count, "gcount")
        self.count.setVisible(bool(count))
        h.addWidget(self.count)

    def set_count(self, text: str) -> None:
        self.count.setText(text)
        self.count.setVisible(bool(text))


class Readout(QWidget):
    """Показник приладу: дрібний підпис і велике моноширинне значення."""

    def __init__(self, caption: str, value: str = "—", px: int = 20, mono: bool = True):
        super().__init__()
        v = vbox(self, spacing=2)
        v.addWidget(label(caption, "micro"))
        self.value = QLabel(value)
        self.value.setTextFormat(Qt.TextFormat.PlainText)  # 7.9 (аудит): тут і назви ігор — не HTML
        self.value.setStyleSheet((MONO_CSS if mono else "") + f" color:{T['text']}; font-size:{px}px;")
        v.addWidget(self.value)
        self.full = value
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def set(self, text: str, max_w: int = 0) -> None:
        self.full = text
        self.value.setToolTip("")
        if max_w:
            t = self.value.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, max_w)
            if t != text:
                self.value.setToolTip(tip_text(text))
            text = t
        self.value.setText(text)


def keycaps(keys: tuple) -> QWidget:
    """Комбінація клавіш клавішами, а не текстом."""
    w = QWidget()
    h = hbox(w, spacing=4)
    for k in keys:
        c = QLabel(k)
        c.setStyleSheet(f"{MONO_CSS} color:{T['sub']}; font-size:11px; background:{T['surf2']}; "
                        f"border:1px solid {T['line2']}; border-bottom:2px solid {T['line2']}; border-radius:5px; "
                        "padding:2px 6px;")
        h.addWidget(c)
    h.addStretch()
    return w


class HeroCard(QFrame):
    """Головна картка сторінки: поділки шкали внизу. Червоним вони світяться, лише коли є що показати: set_on — щось
    увімкнено (рамка й світіння теж акцентні), set_level — рівень 0…1 (наприклад, зайнята пам'ять)."""
    TICKS = 72
    FOOT = 14  # місце під шкалу

    def __init__(self):
        super().__init__()
        self._k = self._glow = 0.0
        self.anim = UM.Anim(self, self._set_k, 700)
        self.lit = False
        self.setContentsMargins(0, 0, 0, self.FOOT)

    def _set_k(self, v: float) -> None:
        self._k = v
        self._glow = v if self.lit else 0.0
        self.update()

    def set_on(self, on: bool) -> None:
        if on != self.lit:
            self.lit = on
            self.anim.to(1.0 if on else 0.0)

    def set_level(self, v: float) -> None:
        v = min(1.0, max(0.0, float(v or 0)))
        if abs(v - self._k) > 0.002:
            self.anim.to(v)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RADIUS, RADIUS)
        p.fillPath(path, QColor(T["surf"]))
        if self._glow > 0.01:
            g = QRadialGradient(QPointF(r.left() + 40, r.bottom()), r.width() * 0.6)
            g.setColorAt(0, qc("acc", int(56 * self._glow)))
            g.setColorAt(1, qc("acc", 0))
            p.fillPath(path, g)
        p.setPen(QPen(QColor(T["acc_line" if self._glow > 0.01 else "line2"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        self._paint_ticks(p, r)
        p.end()

    def _paint_ticks(self, p: QPainter, r: QRectF) -> None:
        x0, x1, y = 26.0, r.width() - 26.0, r.bottom() - 13
        lit = self._k * self.TICKS
        for i in range(self.TICKS + 1):
            x = x0 + (x1 - x0) * i / self.TICKS
            big = i % 6 == 0
            p.setPen(QPen(QColor(T["acc"]) if i < lit else QColor(T["line3" if big else "line2"]), 1.6))
            p.drawLine(QPointF(x, y), QPointF(x, y - (11 if big else 6)))


class ScoreHero(HeroCard):
    """Шапка дашборда — та сама, що й у «Режиму гри»: одна поділка — один бал. Червоні — ваша оцінка, бліді — куди
    вона дійде після оптимізації; під шкалою — зони оцінки, поточна підсвічена. zones: [(з якого бала, назва)]."""
    FOOT = 74

    def __init__(self, zones):
        super().__init__()
        self.zones = list(zones)
        self.score = self.after = None
        self.anim.ms = 1300
        self.body = vbox(self, (26, 22, 26, 14), 16)
        self.top = hbox(spacing=24)
        self.body.addLayout(self.top)
        self.row = hbox(spacing=12)
        self.body.addLayout(self.row)

    def _set_k(self, v: float) -> None:
        self._k = v
        self._glow = min(1.0, v * 100 / self.score) if self.score else 0.0
        self.update()

    def set_score(self, score: int, after: int = None) -> None:
        """after — оцінка після оптимізації (None або не більша за score — без блідих поділок)."""
        self.score = max(0, min(100, int(score)))
        self.after = min(100, after) if after is not None and after > self.score else None
        self.anim.to(self.score / 100, 0.0)

    def zone(self) -> int:
        """Номер зони, у якій оцінка (-1 — оцінки ще немає)."""
        if self.score is None:
            return -1
        return max(i for i, (start, _) in enumerate(self.zones) if self.score >= start)

    def _paint_ticks(self, p: QPainter, r: QRectF) -> None:
        x0, step, y = 26.0, (r.width() - 52.0) / 100, r.bottom() - 30
        lit = self._k * 100
        done = self.score is not None and lit >= self.score - 0.01  # заповнилась — видно й прогноз
        for i in range(101):
            x, big = x0 + step * i, i % 10 == 0
            h, wide, col = 20 if big else 12, 1.8, T["line3" if big else "line2"]
            if i <= lit and lit > 0:
                col = T["acc"]
                if done and i == self.score:
                    h, wide, col = 28, 2.6, T["acc_h"]
            elif done and self.after is not None and i <= self.after:
                col = T["acc_line"]
                if i == self.after:
                    h, wide, col = 28, 2.2, T["acc_h"]
            p.setPen(QPen(QColor(col), wide))
            p.drawLine(QPointF(x, y), QPointF(x, y - h))
        num, word, cur = make_font(11, mono=True), make_font(12), self.zone()
        if done and self.after is not None:
            p.setFont(num)
            p.setPen(QColor(T["acc_h"]))
            p.drawText(QRectF(x0 + step * self.after - 20, y - 44, 40, 14), Qt.AlignmentFlag.AlignCenter,
                       str(self.after))
        for i, (start, name) in enumerate(self.zones):
            x = x0 + step * start
            end = self.zones[i + 1][0] if i + 1 < len(self.zones) else 100
            nw = QFontMetricsF(num).horizontalAdvance(str(start)) + 6
            p.setFont(num)
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(x, y + 6, nw, 16), Qt.AlignmentFlag.AlignVCenter, str(start))
            room = step * (end - start) - nw - 6
            p.setFont(word)
            p.setPen(QColor(T["text" if i == cur else "mute"]))
            p.drawText(QRectF(x + nw, y + 6, room, 16), Qt.AlignmentFlag.AlignVCenter,
                       QFontMetricsF(word).elidedText(name, Qt.TextElideMode.ElideRight, room))


class GameHero(HeroCard):
    """Шапка режиму гри. Увімкнено — поділки внизу загоряються червоним зліва направо, рамка й світіння — акцентні."""

    def __init__(self):
        super().__init__()
        self.on = False
        self.since = 0
        self.body = vbox(self, (26, 22, 26, 20), 16)
        top = hbox(spacing=24)
        tv = vbox(spacing=4)
        self.title = label(tr("v79g.off"), "h1")
        tv.addWidget(self.title)
        self.sub = label(tr("g.sub"), "sub", wrap=True)
        tv.addWidget(self.sub)
        top.addLayout(tv, 1)
        self.r_opts = Readout(tr("v79g.r_opts"))
        self.r_game = Readout(tr("v79g.r_game"), mono=False)
        self.r_time = Readout(tr("v79g.r_time"))
        for r in (self.r_opts, self.r_game, self.r_time):
            top.addWidget(r, 0, Qt.AlignmentFlag.AlignTop)
        self.body.addLayout(top)
        self.row = hbox(spacing=12)
        self.body.addLayout(self.row)
        self.clock = QTimer(self)
        self.clock.setInterval(1000)
        self.clock.timeout.connect(self._tick)

    def set_state(self, on: bool, since: int = 0, game: str = "") -> None:
        self.on, self.since = on, since if on else 0
        self.title.setText(tr("v79g.on") if on else tr("v79g.off"))
        self.r_game.set(game or "—", 190)
        self._tick()
        self.set_on(on)
        self._sync_clock()

    def _tick(self) -> None:
        s = max(0, int(time.time()) - self.since) if self.on and self.since else None
        self.r_time.set("—" if s is None else f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}")

    def _sync_clock(self) -> None:
        run = self.on and self.isVisible()
        if run != self.clock.isActive():
            self.clock.start() if run else self.clock.stop()

    def showEvent(self, e):
        super().showEvent(e)
        self._tick()
        self._sync_clock()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.clock.stop()  # згорнуто чи інша сторінка — секунди не рахуємо


class CoverHero(QFrame):
    """Шапка вибраної гри: розмита обкладинка тлом (приглушена, щоб текст читався в обох темах)."""

    def __init__(self):
        super().__init__()
        self._bg = None

    def set_cover(self, pm: QPixmap) -> None:
        self._bg = UM.blurred(pm, 14) if pm is not None and not pm.isNull() else None
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RADIUS, RADIUS)
        p.setClipPath(path)
        p.fillRect(r, QColor(T["surf"]))
        if self._bg is not None:
            src = QRectF(self._bg.rect())
            k = max(r.width() / src.width(), r.height() / src.height())
            w, h = r.width() / k, r.height() / k
            p.drawPixmap(r, self._bg, QRectF((src.width() - w) / 2, (src.height() - h) / 2, w, h))
            g = QLinearGradient(r.left(), 0, r.right(), 0)
            dark = is_dark()  # у світлій темі обкладинка (зазвичай темна) приглушується сильніше
            g.setColorAt(0, qc("surf", 205 if dark else 228))
            g.setColorAt(1, qc("surf", 240 if dark else 250))
            p.fillRect(r, g)
        p.setClipping(False)
        p.setPen(QPen(QColor(T["line2"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()
