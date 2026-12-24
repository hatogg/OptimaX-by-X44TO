"""
OptimaX — розділ «Датчики» в Hardware Center: таблиця показників за пристроями (поточне / мін / макс / середнє), як
в AIDA64 «Датчики» чи HWiNFO «Sensors only». Кнопки: скинути мін/макс, запис у CSV. Пороги температур зі
сповіщенням (з гістерезисом — без спаму).

7.1.1-правило продуктивності: опитування раз на секунду лише поки розділ на екрані й вікно не згорнуте. Виняток —
увімкнений запис у CSV (користувач сам попросив писати, зокрема під час гри зі згорнутим вікном): тоді опитування
триває, а таблиця не перемальовується, поки її не видно; сповіщення тоді йдуть у трей (Main.toast).
Читання — у фоновому потоці (sensors.Hub.read), щоб повільне джерело не гальмувало інтерфейс.
"""
from __future__ import annotations

import os
import threading
import time

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QApplication, QFileDialog, QSpinBox, QWidget

import features as F
import sensors as S
from i18n import tr
from ui_kit import LOG, T, Ask, FlowLayout, Segmented, Switch, button, hbox, label, make_font, section_card, vbox

LIMIT_KEYS = ("cpu", "gpu", "ssd", "hdd")


# ───────────────────────── 7.7: шкали й графіки ─────────────────────────
# Плитка «Датчики» показувала лише таблицю. Тепер зверху — картка на пристрій: дугові шкали температури й
# завантаження (колір — за порогом сповіщень), решта показників рядками з одиницями, заповнення пам'яті смугою і
# графік за останні 2 хвилини. Таблиця з мін/макс/середнім лишилась — перемикач «Шкали / Таблиця».
AL_R = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
AL_L = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
AL_C = Qt.AlignmentFlag.AlignCenter
TEMP_LO = 20.0  # °C: нижній край шкали температури


def temp_key(v, limit) -> str:
    """Колір температури: до порога-12 — норма, ближче — увага, від порога — погано."""
    if v is None:
        return "line3"
    return "bad" if v >= limit else "warn" if v >= limit - 12 else "ok"


def temp_frac(v, limit) -> float:
    if v is None:
        return 0.0
    return max(0.0, min(1.0, (v - TEMP_LO) / max(1.0, limit + 10 - TEMP_LO)))


def num(v, unit: str) -> str:
    return S.fmt(v, unit) if v is not None else "—"


def draw_arc(p: QPainter, c: QPointF, r: float, frac: float, color: QColor, width: float = 7.0) -> None:
    """Дуга-шкала на 270° (від лівого низу за годинниковою): доріжка й заповнення."""
    rect = QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r)
    pen = QPen(QColor(T["line2"]), width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(rect, 225 * 16, -270 * 16)
    if frac > 0.004:
        pen.setColor(color)
        p.setPen(pen)
        p.drawArc(rect, 225 * 16, -int(270 * 16 * min(1.0, frac)))


def draw_gauge(p: QPainter, box: QRectF, frac: float, color: QColor, value: str, unit: str, caption: str,
               note: str = "") -> None:
    """Шкала в box: дуга, число з одиницею в центрі, підпис під дугою (і дрібна примітка — «макс 69»)."""
    size = min(box.width(), box.height() - 30)
    r = size / 2 - 5
    c = QPointF(box.center().x(), box.top() + size / 2)
    draw_arc(p, c, r, frac, color, max(5.0, size * 0.065))
    p.setPen(QColor(T["text"]))
    p.setFont(make_font(max(13, int(size * 0.2)), QFont.Weight.Medium, mono=True))
    p.drawText(QRectF(c.x() - r, c.y() - size * 0.2, 2 * r, size * 0.3), AL_C, value)
    p.setPen(QColor(T["mute"]))
    p.setFont(make_font(max(10, int(size * 0.1))))
    p.drawText(QRectF(c.x() - r, c.y() + size * 0.08, 2 * r, size * 0.16), AL_C, unit)
    p.setPen(QColor(T["sub"]))
    p.setFont(make_font(12))
    w = box.width() + 12
    if p.fontMetrics().horizontalAdvance(caption) > w:  # 7.9: «Теплова зона ACPI» обрізалася з обох боків
        p.setFont(make_font(11))
        w = box.width() + 24
        caption = p.fontMetrics().elidedText(caption, Qt.TextElideMode.ElideRight, int(w))
    p.drawText(QRectF(box.center().x() - w / 2, box.top() + size - 2, w, 16), AL_C, caption)
    if note:
        p.setPen(QColor(T["mute"]))
        p.setFont(make_font(11))
        p.drawText(QRectF(box.left() - 6, box.top() + size + 13, box.width() + 12, 15), AL_C, note)


def draw_bar(p: QPainter, r: QRectF, frac: float, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(T["line2"]))
    p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
    if frac > 0:
        p.setBrush(color)
        p.drawRoundedRect(QRectF(r.left(), r.top(), max(r.height(), r.width() * min(1.0, frac)), r.height()),
                          r.height() / 2, r.height() / 2)


def draw_spark(p: QPainter, r: QRectF, series: list, n: int) -> None:
    """Графік за останні n замірів: series — [(значення (None — розрив), колір, низ, верх, заливка?)]."""
    p.setPen(QPen(QColor(T["line"]), 1, Qt.PenStyle.DashLine))
    for k in (0, 1, 2):
        y = r.top() + r.height() * k / 2
        p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
    step = r.width() / max(1, n - 1)
    for vals, col, lo, hi, fill in series:
        vals = list(vals)[-n:]
        x0 = r.right() - (len(vals) - 1) * step
        runs, cur = [], []
        for i, v in enumerate(vals):
            if v is None:
                if cur:
                    runs.append(cur)
                cur = []
                continue
            f = max(0.0, min(1.0, (v - lo) / max(1e-6, hi - lo)))
            cur.append(QPointF(x0 + i * step, r.bottom() - r.height() * f))
        if cur:
            runs.append(cur)
        for pts in runs:
            if len(pts) < 2:
                continue
            path = QPainterPath(pts[0])
            for q in pts[1:]:
                path.lineTo(q)
            if fill:
                area = QPainterPath(path)
                area.lineTo(pts[-1].x(), r.bottom())
                area.lineTo(pts[0].x(), r.bottom())
                area.closeSubpath()
                g = QLinearGradient(0, r.top(), 0, r.bottom())
                c1, c2 = QColor(col), QColor(col)
                c1.setAlpha(70)
                c2.setAlpha(0)
                g.setColorAt(0, c1)
                g.setColorAt(1, c2)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(g)
                p.drawPath(area)
            pen = QPen(col, 1.8)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)


def legend(p: QPainter, x: float, y: float, items: list) -> None:
    p.setFont(make_font(11))
    for text, col in items:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        p.drawEllipse(QRectF(x, y + 4, 7, 7))
        p.setPen(QColor(T["mute"]))
        w = p.fontMetrics().horizontalAdvance(text)
        p.drawText(QRectF(x + 11, y, w + 4, 15), AL_L, text)
        x += w + 26


# які показники групи — на шкалах (температура, завантаження), решта — рядками
GAUGE_TEMP = ("temp", "core_max", "hotspot", "acpi")
LOAD_KEY = "dim"  # завантаження — нейтральним: 90 % у грі — норма, а не тривога (тривога — лише температура)
BIG_KINDS = ("cpu", "gpu")


def card_parts(g: dict, rows: list) -> tuple:
    """-> (температура, завантаження, [інші]) для картки пристрою."""
    by = {r["id"].split(".", 1)[1]: r for r in rows}
    temp = next((by[k] for k in GAUGE_TEMP if k in by and (by[k]["value"] is not None or k == "temp")), None)
    load = by.get("load")
    rest = [r for r in rows if r is not temp and r is not load]
    return temp, load, rest


class SensorBoard(QWidget):
    """Картки пристроїв, намальовані одним віджетом: великі (процесор, відеокарти) — по дві в ряд на широкому
    вікні, малі (пам'ять, диски, плата) — рядком плиток."""
    BIG_H, SMALL_H, SMALL_W, GAP = 252, 150, 250, 12

    def __init__(self):
        super().__init__()
        self.groups, self.stats, self.hist, self.limits, self.hot = [], {}, {}, {}, set()
        self.rects = []
        self.setAccessibleName(tr("sn.view.meters"))

    def set(self, groups: list, stats: dict, hist: dict, limits: dict, hot: set) -> None:
        self.groups, self.stats, self.hist, self.limits, self.hot = groups, stats, hist, limits, hot
        self._layout()
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._layout()

    def _layout(self) -> None:
        w = max(300, self.width())
        big = [x for x in self.groups if x[0]["kind"] in BIG_KINDS]
        small = [x for x in self.groups if x[0]["kind"] not in BIG_KINDS]
        cols = 2 if w >= 860 and len(big) > 1 else 1
        bw = (w - self.GAP * (cols - 1)) / cols
        rects, y = [], 0.0
        for i, gr in enumerate(big):
            c = i % cols
            if c == 0 and i:
                y += self.BIG_H + self.GAP
            rects.append((gr, QRectF(c * (bw + self.GAP), y, bw, self.BIG_H)))
        if big:
            y += self.BIG_H + self.GAP
        scols = max(1, min(len(small) or 1, int((w + self.GAP) // (self.SMALL_W + self.GAP))))
        sw = (w - self.GAP * (scols - 1)) / scols
        for i, gr in enumerate(small):
            c = i % scols
            if c == 0 and i:
                y += self.SMALL_H + self.GAP
            rects.append((gr, QRectF(c * (sw + self.GAP), y, sw, self.SMALL_H)))
        if small:
            y += self.SMALL_H
        self.rects = rects
        h = int(max(0, y)) + 2
        if self.height() != h:
            self.setFixedHeight(h)

    def _limit(self, g: dict) -> float:
        k = g["kind"]
        return float(self.limits.get(k) or S.DEFAULT_LIMITS.get(k) or 90)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for (g, rows), r in self.rects:
            self._card(p, g, rows, r.adjusted(0.5, 0.5, -0.5, -0.5))

    def _card(self, p: QPainter, g: dict, rows: list, r: QRectF) -> None:
        hot = any(x["id"] in self.hot for x in rows)
        p.setPen(QPen(QColor(T["bad_line" if hot else "line"]), 1))
        p.setBrush(QColor(T["surf2"]))
        p.drawRoundedRect(r, 14, 14)
        p.setFont(make_font(14, QFont.Weight.Medium))
        p.setPen(QColor(T["text"]))
        kind = tr(f"sn.k.{g['kind']}")
        p.setFont(make_font(11))
        kw = p.fontMetrics().horizontalAdvance(kind) + 16
        chip = QRectF(r.right() - 14 - kw, r.top() + 13, kw, 20)
        p.setPen(QPen(QColor(T["line2"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(chip, 10, 10)
        p.setPen(QColor(T["sub"]))
        p.drawText(chip, AL_C, kind)
        p.setFont(make_font(14, QFont.Weight.Medium))
        p.setPen(QColor(T["text"]))
        tw = chip.left() - r.left() - 30
        p.drawText(QRectF(r.left() + 16, r.top() + 10, tw, 26), AL_L,
                   p.fontMetrics().elidedText(g["title"], Qt.TextElideMode.ElideRight, int(tw)))
        temp, load, rest = card_parts(g, rows)
        if g["kind"] in BIG_KINDS:
            self._big(p, g, temp, load, rest, r)
        else:
            self._small(p, g, temp, load, rest, r)

    def _temp_gauge(self, p, g, temp, box, size_note=True):
        lim = self._limit(g)
        v = temp["value"] if temp else None
        st = self.stats.get(temp["id"]) if temp else None
        note = tr("sn.max_note", v=num(st.max, "c")) if size_note and st and st.max is not None else ""
        draw_gauge(p, box, temp_frac(v, lim), QColor(T[temp_key(v, lim)]), num(v, "c"), "°C",
                   tr("sn.r.temp") if not temp or temp["key"] == "sn.r.temp" else tr(temp["key"]), note)

    def _load_gauge(self, p, load, box):
        v = load["value"] if load else None
        st = self.stats.get(load["id"]) if load else None
        note = tr("sn.avg_note", v=num(st.avg, "pct")) if st and st.avg is not None else ""
        draw_gauge(p, box, (v or 0) / 100, QColor(T[LOAD_KEY]), num(v, "pct"), "%", tr("sn.r.load"), note)

    def _rows(self, p: QPainter, rest: list, x: float, y: float, w: float, max_rows: int) -> None:
        for r in rest[:max_rows]:
            v = r["value"]
            p.setFont(make_font(12))
            p.setPen(QColor(T["bad"] if r["id"] in self.hot else T["mute"]))
            name = tr(r["key"]) + (f" {r['sub']}" if r.get("sub") and not r.get("total") else "")
            vt = f"{num(v, r['unit'])} {S.unit_text(r['unit'])}" if v is not None else "—"
            if r.get("total"):
                vt = f"{num(v, r['unit'])} / {r['total']:.0f} {S.unit_text(r['unit'])}" if v is not None else "—"
            p.setFont(make_font(13, mono=True))
            vw = p.fontMetrics().horizontalAdvance(vt) + 4
            p.setPen(QColor(T["text"]))
            p.drawText(QRectF(x + w - vw, y, vw, 20), AL_R, vt)
            p.setFont(make_font(12))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(x, y, w - vw - 8, 20), AL_L,
                       p.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, int(w - vw - 8)))
            y += 20
            if r.get("total") and v is not None:
                frac = v / float(r["total"]) if r["total"] else 0
                draw_bar(p, QRectF(x, y, w, 4), frac, QColor(T["bad" if frac >= 0.95 else "warn" if frac >= 0.85
                                                                   else "acc2"]))
                y += 8
            y += 4

    def _big(self, p, g, temp, load, rest, r: QRectF) -> None:
        gs = 116
        top = r.top() + 44
        self._temp_gauge(p, g, temp, QRectF(r.left() + 18, top, gs, gs + 30))
        if load is not None:
            self._load_gauge(p, load, QRectF(r.left() + 30 + gs, top, gs, gs + 30))
        x = r.left() + 30 + gs + (gs + 16 if load is not None else 0) + 8
        self._rows(p, rest, x, top + 2, r.right() - 18 - x, 6)
        # графік: температура (колір стану) і завантаження (акцент) за останні 2 хв
        sp = QRectF(r.left() + 18, r.bottom() - 52, r.width() - 36, 34)
        lim = self._limit(g)
        series = []
        if load is not None:
            series.append((self.hist.get(load["id"], ()), QColor(T[LOAD_KEY]), 0.0, 100.0, True))
        if temp is not None:
            series.append((self.hist.get(temp["id"], ()), QColor(T[temp_key(temp["value"], lim)]), TEMP_LO,
                           lim + 10, False))
        draw_spark(p, sp, series, S.HISTORY)
        items = []
        if temp is not None:
            items.append((tr("sn.r.temp"), QColor(T[temp_key(temp["value"], lim)])))
        if load is not None:
            items.append((tr("sn.r.load"), QColor(T[LOAD_KEY])))
        legend(p, r.left() + 18, r.bottom() - 17, items)
        p.setPen(QColor(T["mute"]))
        p.setFont(make_font(11))
        p.drawText(QRectF(r.right() - 120, r.bottom() - 17, 102, 15), AL_R, tr("sn.span"))

    def _small(self, p, g, temp, load, rest, r: QRectF) -> None:
        gs = 84
        top = r.top() + 42
        main = temp if temp is not None else load
        if main is temp and temp is not None:
            self._temp_gauge(p, g, temp, QRectF(r.left() + 14, top, gs, gs + 18), size_note=False)
            others = [x for x in rest + ([load] if load else [])]
        elif load is not None:
            self._load_gauge(p, load, QRectF(r.left() + 14, top, gs, gs + 18))
            others = rest
        else:
            others = rest
        x = r.left() + (gs + 26 if main is not None else 16)
        st = self.stats.get(main["id"]) if main is not None else None
        if st and st.min is not None and main is temp:
            p.setFont(make_font(12))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(x, top + 4, r.right() - 14 - x, 18), AL_L,
                       tr("sn.minmax", lo=num(st.min, "c"), hi=num(st.max, "c")))
            top += 24
        self._rows(p, others, x, top + 4, r.right() - 14 - x, 3)


class SensorTable(QWidget):
    """Намальована таблиця: заголовок групи (пристрій), під ним показники; числа — моноширинним шрифтом із
    одиницями, перевищений поріг — червоним."""
    ROW, HEAD, GROUP = 26, 30, 34
    COLS = ("cur", "min", "max", "avg")

    def __init__(self):
        super().__init__()
        self.groups, self.stats, self.hot = [], {}, set()
        self.setMinimumHeight(self.HEAD)
        self.setAccessibleName(tr("sn.title"))

    def set(self, groups: list, stats: dict, hot: set) -> None:
        self.groups, self.stats, self.hot = groups, stats, hot
        h = self.HEAD + sum(self.GROUP + self.ROW * len(rows) for _g, rows in groups) + 4
        if self.height() != h:
            self.setFixedHeight(h)
        self.update()

    def col_x(self, w: float) -> list:
        num = 96 if w > 640 else 78
        right = w - 10
        xs = []
        for k in reversed(self.COLS):
            right -= num
            xs.append((k, right, num))
        return list(reversed(xs))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        cols = self.col_x(w)
        name_w = cols[0][1] - 28
        al_r = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        al_l = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        p.setFont(make_font(12))
        p.setPen(QColor(T["mute"]))
        p.drawText(QRectF(12, 0, name_w, self.HEAD), al_l, tr("sn.col.name"))
        for k, x, cw in cols:
            p.drawText(QRectF(x, 0, cw - 6, self.HEAD), al_r, tr(f"sn.col.{k}"))
        p.setPen(QPen(QColor(T["line2"]), 1))
        p.drawLine(0, self.HEAD - 1, w, self.HEAD - 1)
        mono, sans, head = make_font(13, mono=True), make_font(13), make_font(13, QFont.Weight.Medium)
        small = make_font(11)
        y = self.HEAD
        for g, rows in self.groups:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T["surf2"]))
            p.drawRoundedRect(QRectF(2, y + 4, w - 4, self.GROUP - 6), 8, 8)
            p.setPen(QColor(T["text"]))
            p.setFont(head)
            kind = tr(f"sn.k.{g['kind']}")
            p.drawText(QRectF(12, y + 4, w - 24, self.GROUP - 6), al_l,
                       p.fontMetrics().elidedText(g["title"], Qt.TextElideMode.ElideRight, int(w * 0.7)))
            p.setFont(small)
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(12, y + 4, w - 24, self.GROUP - 6), al_r, kind)
            y += self.GROUP
            for r in rows:
                st = self.stats.get(r["id"]) or S.Stat()
                hot = r["id"] in self.hot
                if hot:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(T["bad_bg"]))
                    p.drawRect(QRectF(0, y, w, self.ROW))
                    p.setBrush(QColor(T["bad"]))
                    p.drawEllipse(QRectF(10, y + self.ROW / 2 - 3, 6, 6))
                p.setFont(sans)
                p.setPen(QColor(T["text"] if not hot else T["bad"]))
                p.drawText(QRectF(24, y, name_w, self.ROW), al_l,
                           p.fontMetrics().elidedText(S.name_text(r), Qt.TextElideMode.ElideRight, int(name_w)))
                unit = S.unit_text(r["unit"])
                p.setFont(mono)
                for k, x, cw in cols:
                    v = st.cur if k == "cur" else st.min if k == "min" else st.max if k == "max" else st.avg
                    text = S.fmt(v, r["unit"])
                    text = f"{text} {unit}" if v is not None else text
                    p.setPen(QColor(T["bad"] if hot and k == "cur" else T["text"] if k == "cur" else T["sub"]))
                    p.drawText(QRectF(x, y, cw - 6, self.ROW), al_r, text)
                y += self.ROW


class SensorsPanel(QWidget):
    """page — HwCenterPage (main: toast, hw)."""
    got = pyqtSignal(object)

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.hub = S.Hub(page.main.hw or {})
        self.alerts = S.Alerts()
        self.limits = S.load_limits(F.CFG)
        self.rec = None
        self.rec_cols = []
        self._job = None
        self._hw_seen = bool(page.main.hw)
        self._restart = False  # 7.2: залізо визначилось — новий Hub, щойно поточне читання закінчиться
        self._win = None
        self.got.connect(self._consume)
        v = vbox(self, spacing=12)
        c, cv = section_card(tr("sn.title"), tr("sn.sub"), "thermo")
        bar = hbox(margins=(14, 4, 14, 6), spacing=8)
        self.btn_reset = button(tr("sn.reset"), None, self.reset)
        bar.addWidget(self.btn_reset)
        self.btn_rec = button(tr("sn.rec"), "primary", self.toggle_record)
        bar.addWidget(self.btn_rec)
        self.rec_state = label("", "muted")
        bar.addWidget(self.rec_state, 1)
        cv.addLayout(bar)
        self.view = Segmented([tr("sn.view.meters"), tr("sn.view.table")])
        self.view.select(1 if (F.CFG["sensor_view"] or "meters") == "table" else 0)
        self.view.changed.connect(self._view)
        bar.addWidget(self.view)
        self.banner = label("", "warnNote", wrap=True)
        self.banner.hide()
        cv.addWidget(self.banner)
        self.board = SensorBoard()
        self.table = SensorTable()
        tw = QWidget()
        th = vbox(tw, (14, 4, 14, 8), 0)
        th.addWidget(self.board)
        th.addWidget(self.table)
        cv.addWidget(tw)
        self._view(1 if (F.CFG["sensor_view"] or "meters") == "table" else 0, save=False)
        self.note = label("", "desc", wrap=True)
        self.note.setContentsMargins(14, 0, 14, 4)
        self.note.hide()
        cv.addWidget(self.note)
        cv.addWidget(self._muted(tr("sn.note.pause")))
        v.addWidget(c)
        v.addWidget(self._alerts_card())
        self.timer = QTimer(self)
        self.timer.setInterval(S.INTERVAL_MS)
        self.timer.timeout.connect(self._tick)
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.shutdown)

    def _view(self, i: int, save: bool = True) -> None:
        """7.7: «Шкали» (картки зі шкалами й графіками) або «Таблиця» (мін / макс / середнє)."""
        self.board.setVisible(i == 0)
        self.table.setVisible(i == 1)
        if save:
            F.CFG["sensor_view"] = "table" if i == 1 else "meters"

    @staticmethod
    def _muted(text: str):
        lb = label(text, "muted", wrap=True)
        lb.setContentsMargins(14, 0, 14, 6)
        return lb

    def _alerts_card(self):
        c, cv = section_card(tr("sn.al.title"), tr("sn.al.sub", h=f"{S.HYSTERESIS:.0f}", n=S.HOLD), "pulse")
        row = hbox(margins=(14, 4, 14, 4), spacing=10)
        self.al_on = Switch()
        self.al_on.setChecked(self.limits["on"])
        self.al_on.toggled.connect(lambda _on: self._save_limits())
        row.addWidget(self.al_on)
        row.addWidget(label(tr("sn.al.on"), "desc"))
        row.addStretch()
        cv.addLayout(row)
        grid = FlowLayout(hspacing=16, vspacing=8)
        grid.setContentsMargins(14, 2, 14, 8)
        self.spins = {}
        for k in LIMIT_KEYS:
            pair = QWidget()
            ph = hbox(pair, (0, 0, 0, 0), 10)
            ph.addWidget(label(tr(f"sn.al.{k}"), "desc"))
            sp = QSpinBox()
            lo, hi = S.LIMIT_RANGE[k]
            sp.setRange(lo, hi)
            sp.setSuffix(" °C")
            sp.setValue(self.limits[k])
            sp.valueChanged.connect(lambda _v: self.save_timer.start())
            ph.addWidget(sp)
            self.spins[k] = sp
            grid.addWidget(pair)
        self.btn_defaults = button(tr("sn.al.defaults"), "ghost", self._defaults)
        grid.addWidget(self.btn_defaults)
        cv.addLayout(grid)
        self.save_timer = QTimer(self)  # налаштування — не на кожен крок стрілки лічильника
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(600)
        self.save_timer.timeout.connect(self._save_limits)
        return c

    def _defaults(self):
        for k, sp in self.spins.items():
            sp.setValue(S.DEFAULT_LIMITS[k])
        self._save_limits()

    def _save_limits(self):
        d = {"on": self.al_on.isChecked(), **{k: sp.value() for k, sp in self.spins.items()}}
        F.CFG["sensor_alerts"] = d
        self.limits = S.load_limits(F.CFG)
        if not self.limits["on"]:
            self.alerts.reset()

    # ── опитування ──
    def _active(self) -> bool:
        return self.rec is not None or (self.isVisible() and not self.window().isMinimized())

    def _resume(self) -> None:
        if not self.timer.isActive() and self._active():
            self.timer.start()
            self._tick()

    def showEvent(self, e):
        super().showEvent(e)
        win = self.window()
        if win is not self and win is not self._win:
            # 7.2: згорнуте вікно лишає isVisible() — сам таймер не мав би тікати; стан вікна чуємо фільтром
            if self._win is not None:
                self._win.removeEventFilter(self)
            self._win = win
            win.installEventFilter(self)
        self._resume()

    def hideEvent(self, e):
        super().hideEvent(e)
        if self.rec is None:
            self.timer.stop()

    def eventFilter(self, obj, e):
        if obj is self._win and e.type() == QEvent.Type.WindowStateChange:
            if self._win.isMinimized():
                if self.rec is None:
                    self.timer.stop()
            elif self.isVisible():
                self._resume()
        return False

    def _tick(self) -> None:
        if not self._active():
            if self.rec is None:
                self.timer.stop()
            return
        if not self._hw_seen and self.page.main.hw:  # залізо визначилось після відкриття розділу
            self._hw_seen = True
            self._restart = True
        if self._job is not None and self._job.is_alive():
            return  # попереднє читання ще йде (повільне джерело) — пропускаємо такт, а не множимо потоки
        if self._restart:
            self._restart_hub()
        self._job = threading.Thread(target=self._read, daemon=True, name="optimax-sensors")
        self._job.start()

    def _restart_hub(self) -> None:
        """Лише коли фонового читання немає (див. _tick): Hub не закривається посеред читання."""
        self._restart = False
        self.hub.close()
        self.hub = S.Hub(self.page.main.hw or {})

    def _read(self) -> None:
        hub = self.hub
        try:
            res = hub.read()
        except Exception as e:  # noqa: BLE001 — не мовчимо: у журнал, а таблиця лишається «—»
            res = e
        try:
            self.got.emit((hub, res))
        except RuntimeError:
            pass  # панель уже знищено (вихід із програми)

    def _consume(self, item) -> None:
        hub, res = item
        if hub is not self.hub:
            return
        if isinstance(res, Exception):
            LOG.write(f"[!] {tr('sn.title')}: {type(res).__name__}: {res}"[:200])
            return
        rows = self.hub.feed(res)
        now = time.time()
        if self.limits["on"]:
            raised, cleared = self.alerts.update(rows, self.limits)
            for r, lim in raised:
                msg = tr("sn.al.raised", what=f"{r['gtitle']} — {S.name_text(r)}", v=S.fmt(r["value"], "c"), lim=lim)
                LOG.write(f"[!] {msg}")
                self.page.main.toast(msg, "bad")
            for r in cleared:
                LOG.write(tr("sn.al.cleared", what=f"{r['gtitle']} — {S.name_text(r)}", v=S.fmt(r["value"], "c")))
        if self.rec is not None:
            self._write_record(now)
        if self.isVisible() and not self.window().isMinimized():
            self._render(rows)

    def _render(self, rows: list) -> None:
        hot = set(self.alerts.active) if self.limits["on"] else set()
        groups = S.group_rows(rows)
        self.table.set(groups, self.hub.stats, hot)
        self.board.set(groups, self.hub.stats, self.hub.hist, self.limits, hot)
        if hot:
            what = [f"{r['gtitle']} — {S.fmt(r['value'], 'c')} °C" for r in rows if r["id"] in hot]
            self.banner.setText(tr("sn.al.banner", what="; ".join(what)))
        self.banner.setVisible(bool(hot))
        cpu_t = next((r for r in rows if r["id"] == "cpu.temp"), None)
        st = self.hub.stats.get("cpu.temp")
        no_temp = cpu_t is not None and cpu_t["value"] is None and not (st and st.n)
        self.note.setText(tr("sn.note.cpu_temp") if no_temp else "")
        self.note.setVisible(no_temp)

    # ── кнопки ──
    def reset(self) -> None:
        self.hub.reset()
        self._render(self.hub.rows)
        LOG.write(tr("sn.log.reset"))

    def toggle_record(self) -> None:
        if self.rec is not None:
            self.stop_record()
            return
        if not self.hub.rows:
            Ask.info(self, tr("sn.title"), tr("sn.rec_wait"))
            return
        name = time.strftime("OptimaX-sensors-%Y%m%d-%H%M%S.csv")
        path, _ = QFileDialog.getSaveFileName(self, tr("sn.rec"), name, "CSV (*.csv)")
        if not path:
            return
        cols = [(r["id"], r["gtitle"], S.name_text(r), r["unit"]) for r in self.hub.rows]
        try:
            self.rec = S.CsvLog(path, cols)
        except PermissionError:
            Ask.info(self, tr("sn.rec"), tr("sn.rec_refused"))
            return
        except OSError as e:
            Ask.info(self, tr("sn.rec"), tr("sn.rec_err", err=str(e)))
            return
        LOG.write(tr("sn.log.rec_on", path=path))
        self.btn_rec.setText(tr("sn.rec_stop"))
        self.btn_rec.setObjectName("danger")
        self.btn_rec.style().polish(self.btn_rec)
        self._rec_label()

    def _write_record(self, ts: float) -> None:
        try:
            self.rec.write(ts, {r["id"]: r["value"] for r in self.hub.rows})
        except OSError as e:  # диск заповнено / флешку вийняли — кажемо, а не пишемо «записано»
            LOG.write(tr("sn.rec_err", err=str(e)))
            self.page.main.toast(tr("sn.rec_err", err=str(e))[:120], "bad")
            self.stop_record(failed=True)
            return
        self._rec_label()

    def _rec_label(self) -> None:
        if self.rec is not None:
            self.rec_state.setText(tr("sn.rec_on", file=os.path.basename(self.rec.path), n=self.rec.rows))

    def stop_record(self, failed: bool = False) -> None:
        rec, self.rec = self.rec, None
        if rec is None:
            return
        try:
            rec.close()
        except OSError as e:
            failed = True
            LOG.write(tr("sn.rec_err", err=str(e)))
        if not failed:
            LOG.write(tr("sn.log.rec_off", path=rec.path, n=rec.rows))
            self.page.main.toast(tr("sn.rec_saved", n=rec.rows))
        self.btn_rec.setText(tr("sn.rec"))
        self.btn_rec.setObjectName("primary")
        self.btn_rec.style().polish(self.btn_rec)
        self.rec_state.setText("")
        if not self._active():  # сховано чи згорнуто — без запису опитування не потрібне
            self.timer.stop()

    def shutdown(self) -> None:
        self.timer.stop()
        self.stop_record()
        if self._job is not None and self._job.is_alive():
            self._job.join(2.0)
        self.hub.close()  # читання ще йде — джерела закриє сам потік, коли дочитає (Hub.close)
