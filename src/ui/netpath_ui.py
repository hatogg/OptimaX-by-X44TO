"""
OptimaX 7.8 — картка «Шлях до інтернету» вгорі сторінки «Мережа»: карта маршруту ПК → роутер → провайдер → … → ціль.

Вигляд — вертикальна «карта метро»: кожен вузол — станція з іконкою типу (ПК, роутер, провайдер, магістраль, сервер
гри чи інтернет), адресою, пінгом (медіана), внеском відносно попереднього вузла, джитером, втратами і графіком пінгу
за останню хвилину. Лінія між станціями — кольору внеску (ok / warn / bad за порогами netpath.THRESH), найгірший
відрізок підсвічено червоним акцентом X44TO, по лінії біжать легкі «пакети». Над картою — підсумок: пінг до цілі, смуга
внеску зон (Wi-Fi / роутер, провайдер, магістраль) і діагноз простими словами.

Усе малюється QPainter-ом і бере кольори з ui_kit.T під час малювання (обидві теми без перебудови). Статичний шар
карти кешується в картинку раз на оновлення даних; кадри анімації (≤30 FPS, лише поки картку видно й «Плавні анімації»
увімкнені) домальовують поверх лише пакети. Заміри (netpath.Probe) ідуть, лише поки картку видно і вікно не згорнуте.
"""
from __future__ import annotations

import math

from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, QEvent, QElapsedTimer, QSize
from PyQt6.QtGui import QColor, QPainter, QPen, QPainterPath, QFont, QPixmap, QLinearGradient
from PyQt6.QtWidgets import QFrame, QWidget, QSizePolicy, QToolTip

import engine as E
import netpath as NP
import ui_kit as UK
from i18n import tr
from ui_kit import T, make_font, vbox, hbox, label, button, badge, style_badge, Segmented

AL_L = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
AL_R = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
AL_C = Qt.AlignmentFlag.AlignCenter
FPS_MS = 33           # ≤30 кадрів на секунду
ROW_H = 54
HEAD_H = 24
RAIL_X = 24           # центр лінії маршруту
ST_R = 14             # радіус станції
COLS = (("ping", 66), ("add", 62), ("jit", 58), ("loss", 50))  # колонки праворуч (ширина)


def level_key(lv) -> str:
    return lv if lv in ("ok", "warn", "bad") else "line3"


def _color(key: str, alpha: int = 255) -> QColor:
    c = QColor(T[key])
    c.setAlpha(alpha)
    return c


# ───────────────────────── векторні іконки (сітка 24×24, як ui_kit.icon_pixmap) ─────────────────────────
def icon_path(kind: str) -> tuple:
    """-> (контур, [точки-заливки]). Однакова вага ліній: усі малюються одним пером у сітці 24×24."""
    p, dots = QPainterPath(), []
    if kind == "pc":  # монітор на ніжці
        p.addRoundedRect(QRectF(3, 4, 18, 12.5), 2, 2)
        p.moveTo(12, 16.5); p.lineTo(12, 19.8); p.moveTo(8.3, 20); p.lineTo(15.7, 20)
    elif kind == "router":  # корпус, дві антени, індикатори
        p.addRoundedRect(QRectF(3, 12.5, 18, 7), 2, 2)
        p.moveTo(7, 12.5); p.lineTo(5.4, 5.2); p.moveTo(17, 12.5); p.lineTo(18.6, 5.2)
        p.moveTo(13.5, 16); p.lineTo(17.5, 16)
        dots = [(6.8, 16), (9.6, 16)]
    elif kind == "isp":  # вежа провайдера з хвилями
        p.moveTo(12, 8); p.lineTo(8, 21); p.moveTo(12, 8); p.lineTo(16, 21)
        p.moveTo(9.9, 14.5); p.lineTo(14.1, 14.5); p.moveTo(9, 17.8); p.lineTo(15, 17.8)
        for r in (3.6, 6.4):
            rect = QRectF(12 - r, 6 - r, 2 * r, 2 * r)
            p.arcMoveTo(rect, 140); p.arcTo(rect, 140, 80)
            p.arcMoveTo(rect, -40); p.arcTo(rect, -40, 80)
        dots = [(12, 6)]
    elif kind == "far":  # магістраль: вузол із трьома з'єднаннями
        p.addEllipse(QPointF(12, 12), 3, 3)
        for x, y in ((4.5, 6), (19.5, 6), (12, 21)):
            p.addEllipse(QPointF(x, y), 1.8, 1.8)
        p.moveTo(9.6, 10.2); p.lineTo(6, 7.1); p.moveTo(14.4, 10.2); p.lineTo(18, 7.1)
        p.moveTo(12, 15); p.lineTo(12, 19.2)
    elif kind == "server":  # дві стійки сервера
        p.addRoundedRect(QRectF(4, 4.5, 16, 6.5), 1.8, 1.8)
        p.addRoundedRect(QRectF(4, 13, 16, 6.5), 1.8, 1.8)
        p.moveTo(11, 7.75); p.lineTo(16.5, 7.75); p.moveTo(11, 16.25); p.lineTo(16.5, 16.25)
        dots = [(7.4, 7.75), (7.4, 16.25)]
    else:  # інтернет: глобус
        p.addEllipse(QPointF(12, 12), 8.5, 8.5)
        p.moveTo(3.5, 12); p.lineTo(20.5, 12)
        p.moveTo(12, 3.5); p.cubicTo(7.8, 7.5, 7.8, 16.5, 12, 20.5)
        p.moveTo(12, 3.5); p.cubicTo(16.2, 7.5, 16.2, 16.5, 12, 20.5)
    return p, dots


def draw_icon(p: QPainter, kind: str, c: QPointF, size: float, color: QColor) -> None:
    path, dots = icon_path(kind)
    p.save()
    p.translate(c.x() - size / 2, c.y() - size / 2)
    p.scale(size / 24, size / 24)
    pen = QPen(color, 1.9)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    for x, y in dots:
        p.drawEllipse(QPointF(x, y), 1.15, 1.15)
    p.restore()


def node_icon(n: dict) -> str:
    role = n.get("role")
    if role == "end":
        return "server" if n.get("kind") == "server" else "inet"
    return role if role in ("pc", "router", "isp", "far") else "far"


def node_title(n: dict) -> str:
    role = n.get("role")
    if role == "end":
        return n.get("label") or tr("v78np.n.inet")
    return tr({"pc": "v78np.n.pc", "router": "v78np.n.router", "isp": "v78np.n.isp"}.get(role, "v78np.n.far"))


def link_text(link: dict) -> str:
    kind = (link or {}).get("kind")
    if not kind:
        return "—"
    parts = [tr(f"v78np.u.{kind}")]
    if kind == "wifi":
        if link.get("band"):
            parts.append(tr("v78np.u.band", b=link["band"]))
        if link.get("signal") is not None:
            parts.append(tr("v78np.u.signal", q=link["signal"]))
    return " · ".join(parts)


# ───────────────────────── підсумок над картою ─────────────────────────
class Summary(QWidget):
    """Пінг до цілі великим моноширинним числом і смуга внеску зон (Wi-Fi / роутер, провайдер, магістраль)."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(78)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.snap, self.res = None, None

    def set_data(self, snap: dict, res: dict) -> None:
        self.snap, self.res = snap, res
        self.update()

    def paintEvent(self, _e):
        if not self.res:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        nodes, res = self.snap["nodes"], self.res
        end = nodes[-1]
        total = res["total"]
        # число
        num = NP.fmt_ms(total)
        p.setFont(make_font(36, QFont.Weight.Medium, mono=True))
        nw = p.fontMetrics().horizontalAdvance(num)
        p.setPen(_color("text") if total is not None else _color("mute"))
        p.drawText(QRectF(0, 0, nw + 4, 46), AL_L, num)
        p.setFont(make_font(14, mono=True))
        p.setPen(_color("mute"))
        p.drawText(QRectF(nw + 6, 10, 40, 34), AL_L, tr("v78np.u.ms"))
        to = tr("v78np.s.to_server" if end.get("kind") == "server" else "v78np.s.to_inet")
        cap = tr("v78np.top.to", to=to) if total is not None else tr("v78np.top.none")
        left_w = min(300.0, max(190.0, w * 0.3))
        p.setFont(make_font(12))
        p.setPen(_color("sub"))
        p.drawText(QRectF(0, 50, left_w - 12, 18), AL_L,
                   p.fontMetrics().elidedText(cap, Qt.TextElideMode.ElideRight, int(left_w - 12)))
        # смуга зон
        x0, x1 = left_w + 12, w - 2
        zones = [(zn, res["zones"][zn]) for zn in NP.ZONES + ("beyond",) if zn in res["zones"]]
        if x1 - x0 < 120 or not zones:
            return
        p.setPen(QPen(_color("line"), 1))
        p.drawLine(QPointF(left_w - 2, 6), QPointF(left_w - 2, 66))
        wz = res["biggest"]
        z = res["zones"].get(wz) if wz else None
        head = tr("v78np.top.most", z=NP.zone_name(wz, self.snap.get("link"))) if z and z["ms"] > 0 else ""
        p.setFont(make_font(13, QFont.Weight.Medium))
        p.setPen(_color("text"))
        p.drawText(QRectF(x0, 2, x1 - x0, 20), AL_L, head)
        tot = sum(max(0.0, zz["ms"]) for _zn, zz in zones) or 1.0
        bar = QRectF(x0, 31, x1 - x0, 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_color("line"))
        p.drawRoundedRect(bar, 5, 5)
        gap, x = 3.0, bar.left()
        avail = bar.width() - gap * (len(zones) - 1)
        mins = 8.0
        widths = [max(mins, avail * max(0.0, zz["ms"]) / tot) for _zn, zz in zones]
        k = avail / sum(widths)
        for (zn, zz), bw in zip(zones, widths):
            bw *= k
            r = QRectF(x, bar.top(), bw, bar.height())
            p.setBrush(self._zone_color(zn, zz, wz))
            if zn == wz and zz["level"] != "ok":
                p.setBrush(_color("acc", 70))  # проблемна зона — м'яке червоне світіння акценту
                p.drawRoundedRect(r.adjusted(-2, -3, 2, 3), 6, 6)
                p.setBrush(self._zone_color(zn, zz, wz))
            p.drawRoundedRect(r, 4, 4)
            x += bw + gap
        # легенда під смугою: «Wi-Fi 4 мс · провайдер 7 мс · …» — рядком, незалежно від ширини сегментів
        x, y = x0, 50
        for zn, zz in zones:
            name = NP.zone_name(zn, self.snap.get("link"))
            val = f"{NP.fmt_ms(zz['ms'])} {tr('v78np.u.ms')}"
            p.setFont(make_font(12))
            nwid = p.fontMetrics().horizontalAdvance(name)
            p.setFont(make_font(12, mono=True))
            vwid = p.fontMetrics().horizontalAdvance(val)
            if x + 12 + nwid + 6 + vwid > x1:
                break
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self._zone_color(zn, zz, wz))
            p.drawEllipse(QRectF(x, y + 5, 7, 7))
            p.setFont(make_font(12))
            p.setPen(_color("sub"))
            p.drawText(QRectF(x + 12, y, nwid + 2, 18), AL_L, name)
            p.setFont(make_font(12, mono=True))
            p.setPen(_color("text"))
            p.drawText(QRectF(x + 12 + nwid + 6, y, vwid + 2, 18), AL_L, val)
            x += 12 + nwid + 6 + vwid + 20


    @staticmethod
    def _zone_color(zn: str, zz: dict, big: str) -> QColor:
        """Проблемна зона — кольором рівня; коли все гаразд — найбільша зона нейтральним темнішим, решта — світлішим
        (графіт: колір лише там, де є що сказати)."""
        if zz["level"] != "ok":
            return _color(level_key(zz["level"]))
        return _color("acc2" if zn == big else "line3")


# ───────────────────────── карта маршруту ─────────────────────────
class RouteMap(QWidget):
    """Вертикальна карта маршруту: рядок на вузол (або на групу вузлів без відповіді)."""

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.snap, self.res, self.rows = None, None, []
        self._cache = None
        self.phase = 0.0
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setInterval(FPS_MS)
        self.timer.timeout.connect(self._frame)
        self.setFixedHeight(HEAD_H + ROW_H)
        UK.THEME_BUS.changed.connect(lambda _n: self.retheme())

    # ── дані ──
    def set_data(self, snap: dict, res: dict) -> None:
        self.snap, self.res = snap, res
        self.rows = NP.group_rows(snap["nodes"], res["states"])
        h = HEAD_H + ROW_H * len(self.rows) + 4
        if self.height() != h:
            self.setFixedHeight(h)
        self._cache = None
        self.update()

    def retheme(self) -> None:
        self._cache = None
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._cache = None

    def visible_targets(self) -> set:
        """TTL рядків, які видно на екрані (None — ціль): пінгуємо лише їх."""
        if not self.rows or not self.isVisible():
            return set()
        vr = self.visibleRegion().boundingRect()
        if vr.isEmpty():
            return set()
        out = set()
        for idx, (kind, ref) in enumerate(self.rows):
            y = HEAD_H + idx * ROW_H
            if y + ROW_H < vr.top() or y > vr.bottom():
                continue
            for k in (ref if kind == "group" else [ref]):
                n = self.snap["nodes"][k]
                if n.get("role") == "end":
                    out.add(None)
                elif n.get("role") != "pc":
                    out.add(n.get("ttl"))
        return out

    # ── анімація ──
    def set_animating(self, on: bool) -> None:
        on = bool(on) and UK.MOTION["on"]
        if on and not self.timer.isActive():
            self.clock.start()
            self.timer.start()
        elif not on and self.timer.isActive():
            self.timer.stop()

    def _frame(self) -> None:
        if not self.isVisible():
            self.timer.stop()
            return
        self.phase += self.clock.restart() / 1000.0
        vr = self.visibleRegion().boundingRect()
        if not vr.isEmpty():
            self.update(0, vr.top(), RAIL_X * 2 + 4, vr.height())  # пакети — лише в смузі лінії

    # ── геометрія ──
    def _cols(self) -> dict:
        w = self.width()
        right = w - 4
        out = {}
        for key, cw in reversed(COLS):
            out[key] = (right - cw, cw)
            right -= cw
        name_x = RAIL_X + ST_R + 16
        name_w = min(300.0, max(150.0, w * 0.27))
        sx0 = name_x + name_w + 12
        sw = right - 16 - sx0
        out["name"] = (name_x, name_w)
        out["spark"] = (sx0, sw) if sw >= 70 else None
        if out["spark"] is None:
            out["name"] = (name_x, max(80.0, right - 12 - name_x))
        return out

    def _row_center(self, idx: int) -> float:
        return HEAD_H + idx * ROW_H + ROW_H / 2

    def _row_of(self, k: int):
        for idx, (kind, ref) in enumerate(self.rows):
            if (kind == "node" and ref == k) or (kind == "group" and k in ref):
                return idx
        return None

    # ── малювання ──
    def paintEvent(self, _e):
        if not self.res:
            return
        dpr = self.devicePixelRatioF()
        if self._cache is None or self._cache.size() != QSize(int(self.width() * dpr), int(self.height() * dpr)):
            self._cache = QPixmap(int(self.width() * dpr), int(self.height() * dpr))
            self._cache.setDevicePixelRatio(dpr)
            self._cache.fill(Qt.GlobalColor.transparent)
            cp = QPainter(self._cache)
            cp.setRenderHint(QPainter.RenderHint.Antialiasing)
            self._paint_static(cp)
            cp.end()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.snap.get("paused"):
            p.setOpacity(0.55)
        p.drawPixmap(0, 0, self._cache)
        if not self.snap.get("paused"):
            self._paint_packets(p)

    def _paint_static(self, p: QPainter) -> None:
        cols = self._cols()
        self._paint_header(p, cols)
        self._paint_rail(p)
        for idx, (kind, ref) in enumerate(self.rows):
            y = HEAD_H + idx * ROW_H
            if idx:
                p.setPen(QPen(_color("line"), 1))
                p.drawLine(QPointF(cols["name"][0], y + 0.5), QPointF(self.width() - 4, y + 0.5))
            if kind == "group":
                self._paint_group(p, cols, y, ref)
            else:
                self._paint_node(p, cols, y, ref)

    def _paint_header(self, p: QPainter, cols: dict) -> None:
        p.setFont(make_font(11))
        p.setPen(_color("mute"))
        x, w = cols["name"]
        p.drawText(QRectF(x, 0, w, HEAD_H - 6), AL_L, tr("v78np.c.node"))
        if cols["spark"]:
            sx, sw = cols["spark"]
            p.drawText(QRectF(sx, 0, sw, HEAD_H - 6), AL_L, tr("v78np.c.spark"))
        for key, _cw in COLS:
            cx, cw = cols[key]
            p.drawText(QRectF(cx, 0, cw - 4, HEAD_H - 6), AL_R, tr(f"v78np.c.{key}"))
        p.setPen(QPen(_color("line2"), 1))
        p.drawLine(QPointF(0, HEAD_H - 0.5), QPointF(self.width(), HEAD_H - 0.5))

    def _seg_style(self, k: int):
        """Відрізок між вузлами k і k+1 -> (колір, пунктир?, підсвічений?)."""
        seg = self.res["segs"][k]
        sp = seg["span"]
        worst = self.res["worst"]
        hot = sp is not None and sp == worst and self.res["spans"][sp]["level"] != "ok"
        if sp is None:
            return _color("line3"), True, False
        return _color(level_key(seg["level"]), 235 if seg["direct"] else 170), not seg["direct"], hot

    def _paint_rail(self, p: QPainter) -> None:
        nodes = self.snap["nodes"]
        for k in range(len(nodes) - 1):
            a, b = self._row_of(k), self._row_of(k + 1)
            if a is None or b is None or a == b:
                continue
            col, dashed, hot = self._seg_style(k)
            y1 = self._row_center(a) + (ST_R + 3 if self.rows[a][0] == "node" else 8)
            y2 = self._row_center(b) - (ST_R + 3 if self.rows[b][0] == "node" else 8)
            if y2 <= y1:
                continue
            if hot:  # 7.8: найгірший відрізок — м'яке червоне світіння під лінією (акцент X44TO)
                pen = QPen(_color("acc", 80 if UK.is_dark() else 60), 9)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawLine(QPointF(RAIL_X, y1), QPointF(RAIL_X, y2))
            pen = QPen(col, 2.4 if hot else 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            if dashed:
                pen.setDashPattern([2.5, 2.5])
            p.setPen(pen)
            p.drawLine(QPointF(RAIL_X, y1), QPointF(RAIL_X, y2))

    def _station(self, p: QPainter, n: dict, cy: float, state: str, lv) -> None:
        c = QPointF(RAIL_X, cy)
        p.setBrush(_color("surf2"))
        if state == "live":
            pen = QPen(_color(level_key(lv) if n.get("role") != "pc" else "line3", 220), 1.6)
        else:
            pen = QPen(_color("line3"), 1.4)
            pen.setDashPattern([2, 2])
        p.setPen(pen)
        p.drawEllipse(c, ST_R, ST_R)
        draw_icon(p, node_icon(n), c, 19, _color("text" if state == "live" else "mute"))

    def _incoming_level(self, k: int):
        if k == 0:
            return None
        seg = self.res["segs"][k - 1]
        return seg["level"]

    def _paint_node(self, p: QPainter, cols: dict, y: float, k: int) -> None:
        n = self.snap["nodes"][k]
        state = self.res["states"][k]
        cy = y + ROW_H / 2
        self._station(p, n, cy, state, self._incoming_level(k))
        nx, nw = cols["name"]
        title = node_title(n)
        p.setFont(make_font(13, QFont.Weight.Medium))
        p.setPen(_color("text" if state != "silent" or n.get("role") == "end" else "sub"))
        p.drawText(QRectF(nx, y + 7, nw, 18), AL_L, p.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight,
                                                                               int(nw)))
        if n.get("role") == "pc":
            sub, mono = link_text(n.get("link") or self.snap.get("link")), False
        else:
            sub, mono = (("≈ " if n.get("approx") else "") + (n.get("addr") or "*")), True
        p.setFont(make_font(11, mono=mono))
        p.setPen(_color("mute"))
        p.drawText(QRectF(nx, y + 26, nw, 16), AL_L, p.fontMetrics().elidedText(sub, Qt.TextElideMode.ElideRight,
                                                                                int(nw)))
        if n.get("role") == "pc":
            return
        if cols["spark"] and state != "silent":
            self._spark(p, QRectF(cols["spark"][0], y + 9, cols["spark"][1], ROW_H - 18), n, self._incoming_level(k))
        if state == "silent":
            x0 = cols["spark"][0] if cols["spark"] else cols["ping"][0]
            p.setFont(make_font(12))
            p.setPen(_color("mute"))
            p.drawText(QRectF(x0, y, cols["loss"][0] + cols["loss"][1] - 4 - x0, ROW_H), AL_R if not cols["spark"]
                       else AL_L, tr("v78np.u.silent"))
            return
        if state == "wait":
            p.setFont(make_font(12))
            p.setPen(_color("mute"))
            cx = cols["ping"][0]
            p.drawText(QRectF(cx - 40, y, cols["ping"][1] + 36, ROW_H), AL_R, tr("v78np.u.wait"))
            return
        # пінг: число + одиниця
        px, pw = cols["ping"]
        p.setFont(make_font(11, mono=True))
        uw = p.fontMetrics().horizontalAdvance(tr("v78np.u.ms")) + 2
        p.setPen(_color("mute"))
        p.drawText(QRectF(px, y, pw - 4, ROW_H), AL_R, tr("v78np.u.ms"))
        p.setFont(make_font(15, QFont.Weight.Medium, mono=True))
        p.setPen(_color("text"))
        p.drawText(QRectF(px - 20, y, pw - 4 - uw - 3 + 20, ROW_H), AL_R, NP.fmt_ms(n.get("ms")))
        # внесок від попереднього вузла, що відповідає
        sp = next((s for s in self.res["spans"] if s[1] == k), None)
        ax, aw = cols["add"]
        if sp is not None:
            g = self.res["spans"][sp]
            p.setFont(make_font(13, mono=True))
            p.setPen(_color(level_key(g["level"]) if g["level"] != "ok" else "sub"))
            txt = "+" + NP.fmt_ms(g["ms"])
            p.drawText(QRectF(ax, y, aw - 4, ROW_H), AL_R, txt)
            if sp == self.res["worst"] and g["level"] != "ok":
                fw = p.fontMetrics().horizontalAdvance(txt)
                p.setPen(QPen(_color("acc_h"), 1.6))
                p.drawLine(QPointF(ax + aw - 4 - fw, y + ROW_H / 2 + 10), QPointF(ax + aw - 4, y + ROW_H / 2 + 10))
        # джитер і втрати — значення вузла; колір — лише там, де вони З'ЯВЛЯЮТЬСЯ (приріст відносно попереднього вузла):
        # джитер Wi-Fi тягнеться через увесь маршрут, і фарбувати кожен рядок означало б показати проблему всюди
        g = self.res["spans"].get(sp) if sp is not None else None
        p.setFont(make_font(12, mono=True))
        jx, jw = cols["jit"]
        jl = NP.level_of(g["jitter"], NP.JITTER_T) if g else "ok"
        p.setPen(_color(jl if jl != "ok" else "sub"))
        p.drawText(QRectF(jx, y, jw - 4, ROW_H), AL_R, NP.fmt_j(n.get("jitter")))
        lx, lw = cols["loss"]
        ll = NP.level_of(g["loss"], NP.LOSS_T) if g else "ok"
        p.setPen(_color(ll if ll != "ok" else "sub"))
        p.drawText(QRectF(lx, y, lw - 4, ROW_H), AL_R, NP.fmt_loss(n.get("loss")) + " %")

    def _paint_group(self, p: QPainter, cols: dict, y: float, ks: list) -> None:
        cy = y + ROW_H / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_color("line3"))
        for dy in (-7, 0, 7):
            p.drawEllipse(QPointF(RAIL_X, cy + dy), 1.8, 1.8)
        nx, nw = cols["name"]
        p.setFont(make_font(13))
        p.setPen(_color("sub"))
        p.drawText(QRectF(nx, y + 7, nw, 18), AL_L, tr("v78np.n.group", n=len(ks)))
        nodes = self.snap["nodes"]
        p.setFont(make_font(11, mono=True))
        p.setPen(_color("mute"))
        p.drawText(QRectF(nx, y + 26, nw, 16), AL_L, tr("v78np.u.hops", a=nodes[ks[0]]["ttl"], b=nodes[ks[-1]]["ttl"]))
        x0 = cols["spark"][0] if cols["spark"] else cols["ping"][0]
        p.setFont(make_font(12))
        p.drawText(QRectF(x0, y, cols["loss"][0] + cols["loss"][1] - 4 - x0, ROW_H),
                   AL_L if cols["spark"] else AL_R, tr("v78np.u.silent"))

    def _spark(self, p: QPainter, r: QRectF, n: dict, lv) -> None:
        """Графік пінгу вузла за останню хвилину; розриви — запити без відповіді (позначки внизу)."""
        vals = list(n.get("samples") or [])[-NP.WINDOW:]
        p.setPen(QPen(_color("line"), 1, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(r.left(), r.bottom()), QPointF(r.right(), r.bottom()))
        ok = [v for v in vals if v is not None]
        if len(ok) < 2:
            return
        # шкала — навколо власних значень вузла (не менше 4 мс): видно, як пінг скаче, а стабільні 0.3 мс
        # не роздуваються на всю висоту
        span = max(4.0, (max(ok) - min(ok)) * 1.4)
        lo = max(0.0, (max(ok) + min(ok)) / 2 - span / 2)
        hi = lo + span
        step = r.width() / max(1, NP.WINDOW - 1)
        x0 = r.right() - (len(vals) - 1) * step
        col = _color(level_key(lv) if lv in ("warn", "bad") else "acc2")
        runs, cur = [], []
        for i, v in enumerate(vals):
            x = x0 + i * step
            if v is None:
                if cur:
                    runs.append(cur)
                cur = []
                p.setPen(QPen(_color("bad", 200), 1.4))
                p.drawLine(QPointF(x, r.bottom() - 3), QPointF(x, r.bottom() + 1))
                continue
            cur.append(QPointF(x, r.bottom() - r.height() * max(0.0, min(1.0, (v - lo) / (hi - lo)))))
        if cur:
            runs.append(cur)
        for pts in runs:
            if len(pts) < 2:
                continue
            line = QPainterPath(pts[0])
            for q in pts[1:]:
                line.lineTo(q)
            area = QPainterPath(line)
            area.lineTo(pts[-1].x(), r.bottom())
            area.lineTo(pts[0].x(), r.bottom())
            area.closeSubpath()
            g = QLinearGradient(0, r.top(), 0, r.bottom())
            c1, c2 = QColor(col), QColor(col)
            c1.setAlpha(60 if UK.is_dark() else 45)
            c2.setAlpha(0)
            g.setColorAt(0, c1)
            g.setColorAt(1, c2)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawPath(area)
            pen = QPen(col, 1.5)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(line)

    def _paint_packets(self, p: QPainter) -> None:
        """Легкі «пакети» по лінії: по одному на відрізок між вузлами, що відповідають; що більший внесок — то
        повільніше й кольором рівня."""
        for (i, j), g in self.res["spans"].items():
            a, b = self._row_of(i), self._row_of(j)
            if a is None or b is None or a == b:
                continue
            y1 = self._row_center(a) + ST_R + 3
            y2 = self._row_center(b) - (ST_R + 3)
            if y2 <= y1:
                continue
            period = max(0.7, min(3.0, 0.7 + g["ms"] * 0.05))
            t = ((self.phase / period) + 0.37 * i) % 1.0
            a_ = math.sin(math.pi * t)
            pt = QPointF(RAIL_X, y1 + (y2 - y1) * t)
            col = _color(level_key(g["level"]))
            p.setPen(Qt.PenStyle.NoPen)
            col.setAlpha(int(60 * a_))
            p.setBrush(col)
            p.drawEllipse(pt, 5.5, 5.5)
            col.setAlpha(int(255 * a_))
            p.setBrush(col)
            p.drawEllipse(pt, 2.6, 2.6)

    # ── підказки ──
    def event(self, e):
        if e.type() == QEvent.Type.ToolTip and self.res:
            idx = int((e.pos().y() - HEAD_H) // ROW_H)
            if 0 <= idx < len(self.rows) and e.pos().y() >= HEAD_H:
                QToolTip.showText(e.globalPos(), self._tip(*self.rows[idx]), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(e)

    def _tip(self, kind: str, ref) -> str:
        nodes = self.snap["nodes"]
        if kind == "group":
            return tr("v78np.n.group", n=len(ref)) + " · " + tr("v78np.u.hops", a=nodes[ref[0]]["ttl"],
                                                                b=nodes[ref[-1]]["ttl"])
        n = nodes[ref]
        if n.get("role") == "pc":
            return tr("v78np.u.tip_pc", link=link_text(self.snap.get("link")))
        out = node_title(n) + "\n" + tr("v78np.u.tip", ttl=n.get("ttl") or "—", addr=n.get("addr") or "*",
                                        ms=NP.fmt_ms(n.get("ms")), j=NP.fmt_j(n.get("jitter")),
                                        loss=NP.fmt_loss(n.get("loss")), ok=n.get("ok", 0), sent=n.get("sent", 0))
        if n.get("kind") in ("private", "cgnat", "public", "special") and n.get("role") != "end":
            out += "\n" + tr(f"v78np.u.k.{n['kind']}")
        if n.get("approx"):
            out += "\n" + tr("v78np.u.approx")
        return out


# ───────────────────────── картка ─────────────────────────
class NetPathCard(QFrame):
    """Головна картка сторінки «Мережа». Сама запускає заміри, коли її видно, і зупиняє, коли ні."""

    def __init__(self, main=None, probe: NP.Probe = None):
        super().__init__()
        self.setObjectName("card")
        self.main = main
        self.probe = probe or NP.PROBE
        self.tick_n = 0
        self.srv = None
        self._watching = None
        v = vbox(self, (8, 14, 8, 12), 2)
        head = hbox(margins=(14, 0, 14, 6), spacing=12)
        head.addLayout(UK.card_head(tr("v78np.title"), tr("v78np.sub"), "globe"), 1)
        self.badge = badge(tr("v78np.st.wait"), "muted")
        head.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(head)
        ctl = hbox(margins=(14, 2, 14, 8), spacing=10)
        self.seg = Segmented([tr("v78np.tg.server0"), tr("v78np.tg.inet")], shrink=True)
        self.seg.changed.connect(self._pick_target)
        ctl.addWidget(self.seg)
        ctl.addStretch()
        self.btn = button(tr("v78np.retrace"), None, self._retrace)
        ctl.addWidget(self.btn)
        v.addLayout(ctl)
        self.summary = Summary()
        sw = QWidget()
        sh = vbox(sw, (14, 4, 14, 4))
        sh.addWidget(self.summary)
        v.addWidget(sw)
        dg = QWidget()
        dh = hbox(dg, (14, 4, 14, 10), 10)
        self.dot = LevelDot()
        dh.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)
        dt = vbox(spacing=2)
        self.diag = label("", "rowTitle", wrap=True)
        self.tip = label("", "desc", wrap=True)
        dt.addWidget(self.diag)
        dt.addWidget(self.tip)
        dh.addLayout(dt, 1)
        v.addWidget(dg)
        mw = QWidget()
        mh = vbox(mw, (14, 0, 14, 0))
        self.map = RouteMap()
        mh.addWidget(self.map)
        v.addWidget(mw)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh)
        self.pref = self._load_pref()
        self.refresh()

    # ── ціль ──
    @staticmethod
    def _load_pref() -> str:
        try:
            import library as LB
            v = LB.setting("np_target")
        except Exception:  # noqa: BLE001 — без бібліотеки (тести віджета) — типова ціль
            v = None
        return v if v in ("server", "inet") else "server"  # settings.json — лише два відомі значення

    def _pick_target(self, i: int) -> None:
        self.pref = "server" if i == 0 else "inet"
        try:
            import library as LB
            LB.set_setting("np_target", self.pref)
        except Exception as e:  # noqa: BLE001 — вибір лишається на цей сеанс, але збій не мовчить
            UK.LOG.write(tr("e.err", err=f"netpath: {type(e).__name__}: {e}"))
        self._sync_target()
        self.probe.retrace()
        self.refresh()

    def _sync_target(self) -> None:
        status, mem, names = {}, {}, {}
        try:
            import gameserver as GS
            import library as LB
            status, mem, names = GS.WATCH.status(), GS.memory(), LB.known_exes()
            if not E.IS_WIN:
                names = dict(NP.DEMO_NAMES, **names)  # демо-пам'ять серверів — з назвою гри
        except Exception as e:  # noqa: BLE001 — без пам'яті серверів ціль — інтернет
            UK.LOG.write(tr("e.err", err=f"netpath: {type(e).__name__}: {e}"))
        target, self.srv = NP.choose_target(self.pref, status, mem, names)
        b0 = self.seg.btns[0]
        b0.full = tr("v78np.tg.server", name=self.srv["game"]) if self.srv and self.srv["game"] else \
            tr("v78np.tg.server0")
        b0.setText(b0.full)
        b0.setEnabled(self.srv is not None)
        b0.setToolTip("" if self.srv else tr("v78np.tg.none"))
        self.seg.select(0 if target["kind"] == "server" else 1)
        self.seg.updateGeometry()
        self.probe.set_target(target)

    def _retrace(self) -> None:
        self.probe.retrace()
        self.refresh()

    # ── видимість ──
    def _active(self) -> bool:
        win = self.window()
        return self.isVisible() and not (win is not None and win.isMinimized())

    def _sync_run(self) -> None:
        """7.8: заміри й анімація — лише поки картку видно; інша сторінка, трей чи згорнуте вікно їх зупиняють."""
        if self._active():
            if not self.timer.isActive():
                self.timer.start()
            # 7.8 (аудит): пауза для гри на слабкому ПК — до старту потоку, інакше перше трасування йшло посеред гри
            self.probe.set_paused(NP.paused_for_game(self._in_game()))
            self.probe.start()
            self.refresh()
        else:
            self.timer.stop()
            self.probe.stop()
            self.map.set_animating(False)

    def showEvent(self, e):
        super().showEvent(e)
        win = self.window()
        if win is not self and self._watching is not win:
            win.installEventFilter(self)  # згортання вікна не ховає дочірні віджети — стежимо за станом вікна
            self._watching = win
        self._sync_run()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()
        self.probe.stop()
        self.map.set_animating(False)

    def eventFilter(self, obj, e):
        if obj is self._watching and e.type() == QEvent.Type.WindowStateChange:
            self._sync_run()
        return super().eventFilter(obj, e)

    def _in_game(self) -> bool:
        tracker = getattr(self.main, "tracker", None)
        if tracker is not None and getattr(tracker, "active", None):
            return True
        try:
            import features as F
            return bool(F.BOOSTER.active)
        except Exception:  # noqa: BLE001 — без налаштувань (тести) — гри немає
            return False

    # ── оновлення раз на секунду ──
    def refresh(self) -> None:
        if self.tick_n % 5 == 0:
            self._sync_target()  # сервер гри міг з'явитися чи змінитися
        self.tick_n += 1
        self.probe.set_paused(NP.paused_for_game(self._in_game()))
        if self._in_game() and not self.window().isActiveWindow():
            self.map.set_animating(False)  # 7.9 (аудит): сторінку за грою не перемальовуємо
            return
        snap = self.probe.snapshot()
        res = NP.analyze(snap["nodes"], snap["link"])
        self.summary.set_data(snap, res)
        self.map.set_data(snap, res)
        self.probe.set_visible(self.map.visible_targets())
        d = res["diag"]
        if snap.get("paused"):
            d = dict(level="muted", key="v78np.d.paused", kw={}, tip="", tip_kw={})
        elif snap.get("error"):
            d = dict(level="bad", key="v78np.d.error", kw=dict(err=snap["error"]), tip="", tip_kw={})
        self.diag.setText(NP.diag_text(d))
        tip = NP.tip_text(d)
        self.tip.setText(tip)
        self.tip.setVisible(bool(tip))
        self.dot.set_key({"muted": "line3"}.get(d["level"], d["level"]))
        if snap.get("error"):
            style_badge(self.badge, tr("v78np.st.error"), "bad")
        elif snap.get("paused"):
            style_badge(self.badge, tr("v78np.st.paused"), "warn")
        elif snap.get("demo"):
            style_badge(self.badge, tr("v78np.st.demo"), "muted")
        elif snap.get("tracing"):
            style_badge(self.badge, tr("v78np.tracing"), "muted")
        elif not snap.get("traced"):
            style_badge(self.badge, tr("v78np.st.wait"), "muted")
        else:
            style_badge(self.badge, tr("v78np.st.live"), "ok")
        self.btn.setEnabled(not snap.get("tracing") and not snap.get("demo") and not snap.get("paused"))
        self.map.set_animating(self._active() and not snap.get("paused") and bool(res["spans"]))


class LevelDot(QWidget):
    """Кольорова точка рівня діагнозу (колір — з T під час малювання, тож тема перемикається без перебудови)."""

    def __init__(self):
        super().__init__()
        self.key = "line3"
        self.setFixedSize(10, 22)

    def set_key(self, key: str) -> None:
        if key != self.key:
            self.key = key
            self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_color(self.key))
        p.drawEllipse(QPointF(5, 11.5), 4, 4)


def demo_card(scenario: str = None, main=None) -> NetPathCard:
    """Картка з демо-сценарієм (знімки, тести): cable | wifi | silent."""
    return NetPathCard(main, NP.Probe(demo=scenario or NP.demo_scenario()))

