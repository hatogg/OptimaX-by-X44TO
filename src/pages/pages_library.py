"""
OptimaX — сторінка «Бібліотека»: ігри з обкладинками, запуск, час гри й історія FPS (логіка — library.py).
"""
from __future__ import annotations

import os
from datetime import datetime

from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import Qt, QEvent, QObject, QPointF, QRectF, QFileInfo, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QWidget, QFrame, QLabel, QGridLayout, QFileIconProvider, QFileDialog, QLineEdit,
                             QSizePolicy, QToolTip)

import acready as AR
import anticheat as AC
import engine as E
import features as F
import secfs as SF
import fpstest as FT
import game_ui as GU
import gameprof as GP
import gamepresets as GPR
import library as LB
import pages_gameprof as PGP
import unhobblex as UX
from i18n import tr
import ui_kit as UK
from ui_kit import (MONO_CSS, T, label, button, card, vbox, hbox, badge, style_badge, scroller, page_header, Switch,
                    Ask, Segmented, make_font, tip_text)

TILE_W, TILE_H = 150, 225


class NameLabel(QLabel):
    """7.9 (аудит 2): назва гри заголовком картки: переноситься, а слово, довше за саму картку, скорочується «…» —
    назва без пробілів розпирала сторінку за правий край вікна."""

    def __init__(self):
        super().__init__()
        self.setObjectName("h1")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setMinimumWidth(160)
        self.full = ""

    def set_name(self, text: str) -> None:
        self.full = text
        self._cut()

    def _cut(self) -> None:
        fm, w = self.fontMetrics(), max(40, self.width() - 2)
        text = " ".join(fm.elidedText(x, Qt.TextElideMode.ElideRight, w) for x in self.full.split())
        self.setToolTip(tip_text(self.full) if "…" in text and "…" not in self.full else "")
        if text != self.text():
            self.setText(text)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._cut()


_COVERS: dict = {}


def placeholder(g: dict, w: int, h: int) -> QPixmap:
    """Обкладинки немає: графіт, значок exe або монограма, назва гри (game_ui.cover_art). 7.9: раніше — градієнт
    випадкового відтінку, і бібліотека без обкладинок виглядала строкатою."""
    main, icon = g.get("main") or "", None
    if main and os.path.isfile(main):
        icon = QFileIconProvider().icon(QFileInfo(main)).pixmap(48, 48)
    return GU.cover_art(g["name"], w, h, icon)


class _CoverLoader(QObject):
    """7.8 (аудит): пошук обкладинки (обхід librarycache Steam — тисячі файлів) і декодування JPEG — у фоні, а не в
    потоці вікна: з великою бібліотекою на HDD «Бібліотека» відкривалася секундами. Один потік — індекс обкладинок
    Steam (library._cover_state) будується без гонок. Поки завантажується — заглушка."""
    ready = pyqtSignal(object, object)  # ключ, QImage (або None)

    def __init__(self):
        super().__init__()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="covers")
        self.waiting: dict = {}  # ключ -> [зворотні виклики]
        self.ready.connect(self._done)

    def request(self, g: dict, w: int, h: int, cb) -> None:
        key = (g["key"], w, h)
        if key in self.waiting:
            self.waiting[key].append(cb)
            return
        self.waiting[key] = [cb]
        self.pool.submit(self._load, key, dict(g))

    def _load(self, key, g):
        img = None
        try:
            path = LB.cover(g) if E.IS_WIN else ""
            if path:
                q = QImage(path)
                img = None if q.isNull() else q
        except Exception:  # noqa: BLE001 — зламаний файл обкладинки: лишається заглушка
            img = None
        self.ready.emit(key, img)

    def _done(self, key, img):
        cbs = self.waiting.pop(key, [])
        if img is None:
            # аудит 7.8: обкладинки немає — запам'ятовуємо заглушку, щоб кожне оновлення плиток не шукало її знову
            ph = _COVERS.get(("ph",) + key)
            if ph is not None:
                _COVERS[key] = ph
            return
        _, w, h = key
        scaled = QPixmap.fromImage(img).scaled(w * 2, h * 2, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                               Qt.TransformationMode.SmoothTransformation)
        x, y = (scaled.width() - w * 2) // 2, (scaled.height() - h * 2) // 2
        out = scaled.copy(x, y, w * 2, h * 2)
        out.setDevicePixelRatio(2)
        _COVERS[key] = out
        for cb in cbs:
            try:
                cb(out)
            except RuntimeError:  # плитку вже прибрано (оновлення бібліотеки)
                pass


_LOADER = None


def cover_pixmap(g: dict, w: int = TILE_W, h: int = TILE_H, on_ready=None) -> QPixmap:
    """Обкладинка з кешу; якщо її ще немає — заглушка зараз, а справжня — у on_ready(pixmap), коли знайдеться."""
    global _LOADER
    key = (g["key"], w, h)
    if key in _COVERS:
        return _COVERS[key]
    ph = _COVERS.get(("ph",) + key)
    if ph is None:
        ph = _COVERS[("ph",) + key] = placeholder(g, w, h)
    if E.IS_WIN and on_ready is not None and str(g.get("appid") or "").isdigit():
        if _LOADER is None:
            _LOADER = _CoverLoader()
        _LOADER.request(g, w, h, on_ready)
    return ph


def sync_ac_badge(lb, g: dict, short: bool = False) -> None:
    """7.8: античит гри (anticheat.py): «Античит: Riot Vanguard (рівня ядра) — обережний режим» з підказкою, що саме
    OptimaX не робить. short — лише назва (плитка)."""
    d = AC.info(g)
    if not d:
        lb.hide()
        return
    style_badge(lb, d["name"] if short else AC.label(d), "warn" if d["strict"] else "muted")
    lb.setToolTip(AC.label(d) + "\n" + AC.tooltip(d))
    lb.show()


def sync_profile_badge(lb, g: dict) -> None:
    """Позначка профілю гри: «● Профіль активний» (гра запущена, профіль застосовано), «Профіль» або нічого."""
    if g.get("key") in GP.MANAGER.active_keys():
        style_badge(lb, tr("gprof.badge_on"), "ok")
    elif GP.has_profile(g):
        style_badge(lb, tr("gprof.badge_set"), "acc")
    else:
        lb.hide()
        return
    lb.show()


class GameTile(QFrame):
    """Картка гри. 7.9: вибрана — в акцентній рамці, FPS — моноширинним прямо на обкладинці, вибір і з клавіатури."""
    clicked = pyqtSignal(object)

    def __init__(self, g: dict):
        super().__init__()
        self.g = g
        self.on = False
        self.setObjectName("row")
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(g["name"])
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(TILE_W + 16)
        v = vbox(self, (8, 8, 8, 8), 4)
        self.img = QLabel()
        self.img.setFixedSize(TILE_W, TILE_H)
        self.img.setPixmap(cover_pixmap(g, on_ready=self.img.setPixmap))
        v.addWidget(self.img)
        self.fps = QLabel(self.img)
        self.fps.setStyleSheet(f"{MONO_CSS} color:#F1F1F3; background:rgba(10,10,12,205); font-size:11px; "
                               "border-radius:6px; padding:3px 7px;")
        self.fps.move(8, 8)
        name = label(g["name"], "rowTitle")
        name.setFixedWidth(TILE_W)
        name.ensurePolished()  # 7.9 (аудит): шрифт зі стилю — до скорочення, інакше «…» і кінець назви обрізались
        name.setText(name.fontMetrics().elidedText(g["name"], Qt.TextElideMode.ElideRight, TILE_W))
        name.setToolTip(tip_text(g["name"]))
        v.addWidget(name)
        self.sub = label("", "muted")
        v.addWidget(self.sub)
        self.prof = badge("", "muted")  # профіль гри: є / активний зараз (gameprof.py)
        v.addWidget(self.prof)
        self.ac = badge("", "muted")  # 7.8: античит гри
        v.addWidget(self.ac)
        self.sync()

    def sync(self):
        t = LB.play_time(self.g["exes"])
        fps = LB.fps_history(self.g["exes"])
        avg = fps[-1].get("avg") if fps else None
        self.fps.setText(f"{avg:.0f} FPS" if avg else "")
        self.fps.setVisible(bool(avg))
        self.fps.adjustSize()
        store = tr(f"mg.store.{self.g.get('store') or 'other'}")
        self.sub.setText(" · ".join([store] + ([LB.fmt_hours(t)] if t else [])))
        sync_profile_badge(self.prof, self.g)
        sync_ac_badge(self.ac, self.g, short=True)

    def set_on(self, on: bool) -> None:
        if on != self.on:
            self.on = on
            self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.on or self.hasFocus():
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor(T["acc"] if self.on else T["line3"]), 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)
            p.end()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self.g)
        else:
            super().keyPressEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.g)
        super().mouseReleaseEvent(e)


def fps_scale(top: float) -> tuple:
    """7.9: шкала FPS від нуля: круглий крок, 3–5 поділок. -> (крок, верх шкали)"""
    step = next((s * k for k in (1, 10, 100, 1000) for s in (5, 10, 20, 25) if top <= s * k * 4), 25000)
    return step, step * max(1, -int(-top // step))


def fps_change(rows: list) -> str:
    """7.9: останній замір проти попереднього — числами. Сцени в грі різні, про це пише сусідній рядок."""
    if len(rows) < 2:
        return ""
    old, new = rows[-2], rows[-1]
    parts = []
    for key, name in (("avg", "v79.fps_avg"), ("low1", "v79.fps_low")):
        a, b = old.get(key), new.get(key)
        if a and b:
            d = round(b) - round(a)
            parts.append(f"{tr(name)} " + (tr("v79.fps_same") if not d else
                                           f"{'+' if d > 0 else '−'}{abs(d)} ({abs(d) / a * 100:.0f}%)"))
    return tr("v79.fps_change", what=", ".join(parts)) if parts else ""


class FpsBars(QWidget):
    """7.9: FPS за останні заміри — пара стовпців на кожен запис (середній FPS і 1% low) з числами, датою й позначкою
    профілю. Стовпці завжди від нуля: зрізана шкала роздувала б різницю між 160 і 164 (до 7.9 тут були дві лінії)."""
    COL, BAR, LEFT, TOP = 78, 24, 44, 52

    def __init__(self):
        super().__init__()
        self.rows, self.marks = [], False
        self.setFixedHeight(236)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_rows(self, rows: list) -> None:
        self.rows = list(rows)
        self.marks = any(r["prof"] for r in rows)  # профілю ще не було — рядка «без профілю» під кожним не пишемо
        self.setAccessibleName(tr("lib.fps_title"))
        self.setAccessibleDescription("; ".join(self.tip(r).replace("\n", ", ") for r in self.rows[-8:]))
        self.setVisible(bool(rows))
        self.update()

    def shown(self) -> list:
        """Скільки останніх замірів влазить так, щоб підписи не злилися (не більше 8)."""
        return self.rows[-max(1, min(8, int((self.width() - self.LEFT - 12) // self.COL))):]

    def col_w(self) -> float:
        """Стовпці розходяться на всю ширину графіка, але не далі, ніж пара читається разом із сусідніми."""
        return min(150.0, max(self.COL, (self.width() - self.LEFT - 12) / max(1, len(self.shown()))))

    def tip(self, r: dict) -> str:
        out = [datetime.fromtimestamp(r["ts"]).strftime("%d.%m.%Y %H:%M"), f"{tr('v79.fps_avg')}: {r['avg']:.0f} FPS"]
        if r.get("low1"):
            out.append(f"{tr('v79.fps_low')}: {r['low1']:.0f} FPS")
        if self.marks:
            out.append(tr("v79.fps_prof" if r["prof"] else "v79.fps_noprof"))
        return "\n".join(out)

    def event(self, e):
        if e.type() == QEvent.Type.ToolTip:
            rows = self.shown()
            i = int((e.pos().x() - self.LEFT) // self.col_w())
            QToolTip.showText(e.globalPos(), self.tip(rows[i]) if 0 <= i < len(rows) else "", self)
            return True
        return super().event(e)

    def paintEvent(self, _e):
        rows = self.shown()
        if not rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = float(self.width())
        p.setPen(QPen(QColor(T["line"]), 1))
        p.setBrush(QColor(T["logbg"]))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 10, 10)
        left, mid = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, Qt.AlignmentFlag.AlignCenter
        # легенда
        p.setFont(make_font(11))
        x = 14.0
        for col, key in (("acc", "v79.fps_avg"), ("mute", "v79.fps_low")):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(T[col]))
            p.drawRoundedRect(QRectF(x, 13, 10, 10), 2, 2)
            p.setPen(QColor(T["sub"]))
            p.drawText(QRectF(x + 16, 8, 200, 20), left, tr(key))
            x += 16 + p.fontMetrics().horizontalAdvance(tr(key)) + 20
        # шкала від нуля
        base = self.height() - (56.0 if self.marks else 42.0)
        step, top = fps_scale(max(max(r["avg"], r.get("low1") or 0) for r in rows))
        h = base - self.TOP
        p.setFont(make_font(10, mono=True))
        for v in range(0, int(top) + 1, int(step)):
            y = base - h * v / top
            p.setPen(QPen(QColor(T["line3" if not v else "line"]), 1))
            p.drawLine(QPointF(self.LEFT, y), QPointF(w - 12, y))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(4, y - 8, self.LEFT - 12, 16),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(v))
        col_w = self.col_w()
        for i, r in enumerate(rows):
            cx = round(self.LEFT + col_w * (i + 0.5))  # цілі пікселі: інакше на стовпці видно сходинку
            for dx, key, col, ink in ((-self.BAR - 2, "avg", "acc", "text"), (2, "low1", "mute", "sub")):
                v = r.get(key)
                if not v:
                    continue
                bh = max(2.0, h * v / top)
                box = QRectF(cx + dx, base - bh, self.BAR, bh)
                path = QPainterPath()  # заокруглений лише верх: низ стоїть на нулі
                path.setFillRule(Qt.FillRule.WindingFill)
                path.addRoundedRect(box, min(4.0, bh / 2), min(4.0, bh / 2))
                path.addRect(box.adjusted(0, bh / 2, 0, 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(T[col]))
                p.drawPath(path)
                p.setPen(QColor(T[ink]))
                p.setFont(make_font(12, QFont.Weight.DemiBold if key == "avg" else QFont.Weight.Normal, mono=True))
                p.drawText(QRectF(box.x() - 8, box.y() - 18, self.BAR + 16, 16), mid, f"{v:.0f}")
            when = datetime.fromtimestamp(r["ts"])
            cell = QRectF(cx - self.COL / 2, base + 5, self.COL, 15)
            p.setFont(make_font(10, mono=True))
            p.setPen(QColor(T["sub"]))
            p.drawText(cell, mid, when.strftime("%d.%m"))
            p.setPen(QColor(T["mute"]))
            p.drawText(cell.translated(0, 14), mid, when.strftime("%H:%M"))
            if self.marks:
                p.setFont(make_font(10))
                p.setPen(QColor(T["text" if r["prof"] else "mute"]))
                p.drawText(cell.translated(0, 29), mid, tr("v79.fps_prof" if r["prof"] else "v79.fps_noprof"))
        p.end()


class LibraryPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.tiles = []
        self.sel = None
        outer = vbox(self)
        right = QWidget()
        rh = hbox(right, spacing=10)
        self.find = QLineEdit()  # 7.9: пошук гри
        self.find.setPlaceholderText(tr("v79g.lib_find"))
        self.find.setClearButtonEnabled(True)
        self.find.setFixedWidth(220)
        self.find.textChanged.connect(lambda _t: self._place())
        rh.addWidget(self.find)
        self.btn_refresh = button(tr("lib.refresh"), "ghost", self.refresh)
        rh.addWidget(self.btn_refresh)
        outer.addWidget(page_header(tr("nav.library"), tr("lib.sub"), right))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)

        # обрана гра
        self.det = GU.CoverHero()
        self.det_lay = QGridLayout(self.det)
        self.det_lay.setContentsMargins(22, 20, 22, 20)
        self.det_lay.setSpacing(22)
        self.det_lay.setColumnStretch(1, 1)
        self.det_lay.setRowStretch(1, 1)  # висока панель профілю не розсуває верх картки й графік
        self.det_img = QLabel()
        self.det_img.setFixedSize(170, 255)
        self.det_lay.addWidget(self.det_img, 0, 0, Qt.AlignmentFlag.AlignTop)
        dv = vbox(spacing=8)
        top = hbox(spacing=8)
        self.det_name = NameLabel()
        top.addWidget(self.det_name, 1)
        self.det_prof = badge("", "muted")
        top.addWidget(self.det_prof, 0, Qt.AlignmentFlag.AlignTop)
        self.det_store = badge("", "muted")
        top.addWidget(self.det_store, 0, Qt.AlignmentFlag.AlignTop)
        dv.addLayout(top)
        self.det_info = label("", "desc", wrap=True)
        dv.addWidget(self.det_info)
        # 7.9: головне — показниками, а не одним рядком через крапку
        sh = hbox(margins=(0, 4, 0, 6), spacing=34)
        self.stat = {k: GU.Readout(tr(f"v79g.s_{k}")) for k in ("time", "last", "fps", "low")}
        for w in self.stat.values():
            sh.addWidget(w)
        sh.addStretch()
        dv.addLayout(sh)
        ah = hbox(spacing=8)
        self.det_ac = badge("", "muted")  # 7.8: античит гри й обережний режим (підказка — що OptimaX не робить)
        ah.addWidget(self.det_ac)
        self.det_ready = label("", "desc", wrap=True)  # 7.9: чи пустить античит цю гру на цьому ПК (acready.py)
        ah.addWidget(self.det_ready, 1)
        self.btn_ready = button(tr("v79a.fix"), "ghost", lambda: self.main.go("gameready"))
        ah.addWidget(self.btn_ready)
        dv.addLayout(ah)
        bh = hbox(spacing=8)
        self.btn_play = button(tr("lib.play"), "primary", self.play)
        self.btn_play.setMinimumWidth(140)
        bh.addWidget(self.btn_play)
        self.btn_folder = button(tr("lib.folder"), "ghost", self.open_folder)
        bh.addWidget(self.btn_folder)
        self.btn_mining = button(tr("lib.mining"), "ghost", self.open_mining)
        bh.addWidget(self.btn_mining)
        self.btn_nvdrs = button(tr("nvp.btn"), "ghost", self.open_nvdrs)  # 7.5: профіль драйвера NVIDIA
        bh.addWidget(self.btn_nvdrs)
        bh.addStretch()
        dv.addLayout(bh)
        self.det_mining = label("", "desc", wrap=True)
        dv.addWidget(self.det_mining)
        # 7.9: UnhobbleX — PhysX старих ігор на всіх ядрах (unhobblex.py)
        self.ux_box = QWidget()
        uv = vbox(self.ux_box, (0, 4, 0, 4), 6)
        uv.addWidget(label(tr("v79.ux_card"), "h3"))
        uh = hbox(spacing=10)
        self.ux_state = label("", "desc", wrap=True)
        uh.addWidget(self.ux_state, 1)
        self.btn_ux = button(tr("v79.ux_open"), "ghost", self.open_unhobblex)
        uh.addWidget(self.btn_ux, 0, Qt.AlignmentFlag.AlignTop)
        uv.addLayout(uh)
        self.ux_box.hide()
        dv.addWidget(self.ux_box)
        # 7.8: режим гри — налаштування у файлі самої гри (gamepresets)
        self.gm_box = QWidget()
        gv = vbox(self.gm_box, (0, 4, 0, 4), 6)
        gv.addWidget(label(tr("v78m.card"), "h3"))
        gh = hbox(spacing=10)
        self.gm_seg = Segmented([tr(f"v78p.m.{m}") for m in GPR.MODES], shrink=True)
        self.gm_seg.changed.connect(self._gm_mode)
        gh.addWidget(self.gm_seg)
        self.gm_btn = button(tr("gp.apply"), "primary", self._gm_action)
        gh.addWidget(self.gm_btn)
        gh.addStretch()
        gv.addLayout(gh)
        self.gm_state = label("", "desc", wrap=True)
        gv.addWidget(self.gm_state)
        self.gm_cap_box = QWidget()
        ch = hbox(self.gm_cap_box, spacing=12)
        self.gm_cap = Switch()
        self.gm_cap.clicked.connect(self._gm_set_cap)
        ch.addWidget(self.gm_cap, 0, Qt.AlignmentFlag.AlignTop)
        cv = vbox(spacing=1)
        self.gm_cap_t = label("", "rowTitle")
        self.gm_cap_d = label("", "desc", wrap=True)
        cv.addWidget(self.gm_cap_t)
        cv.addWidget(self.gm_cap_d)
        ch.addLayout(cv, 1)
        gv.addWidget(self.gm_cap_box)
        self.gm_note = label("", "desc", wrap=True)  # що робить вибраний режим; усі разом — у підказці
        gv.addWidget(self.gm_note)
        self.gm_box.hide()
        dv.addWidget(self.gm_box)
        self.gm = {}
        self._ready_asked = False
        dv.addStretch()
        fv = vbox(spacing=8)  # графік — на всю ширину, і під обкладинкою
        fv.addWidget(label(tr("lib.fps_title"), "h3"))
        self.chart = FpsBars()
        fv.addWidget(self.chart)
        self.det_fps = label("", "desc", wrap=True)
        fv.addWidget(self.det_fps)
        fv.addStretch()
        self.det_lay.addLayout(dv, 0, 1)
        self.det_lay.addLayout(fv, 1, 0, 1, 2)
        self.det_main = dv
        # 7.9: профіль гри — просто на картці, праворуч; у вузькому вікні — під рештою
        self.prof = PGP.ProfilePanel(save=self.save_profile, on_fps=lambda g: self.main.open_fps_test(g))
        self.prof_side = None
        self.det.hide()
        v.addWidget(self.det)

        # усі ігри. 7.9: одразу під вибраною — раніше між ними стояли налаштування, і список починався за екраном
        self.head = GU.GroupHead(tr("v79g.lib_all"))
        v.addWidget(self.head)
        self.empty = label(tr("lib.empty"), "sub", wrap=True)
        v.addWidget(self.empty)
        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setVerticalSpacing(14)
        self.grid_w = QWidget()
        self.grid_w.setLayout(self.grid)
        v.addWidget(self.grid_w)

        # налаштування
        v.addWidget(GU.GroupHead(tr("v79g.lib_opts")))
        opts = card()
        ov = vbox(opts, (20, 14, 20, 14), 8)
        for key, default in (("boost", True), ("fps", True)):
            r = hbox(spacing=12)
            sw = Switch()
            sw.set_quiet(bool(LB.setting(key, default)))
            sw.clicked.connect(lambda on, k=key: self._set(k, on))
            r.addWidget(sw, 0, Qt.AlignmentFlag.AlignTop)
            tv = vbox(spacing=1)
            tv.addWidget(label(tr(f"lib.opt.{key}"), "rowTitle"))
            tv.addWidget(label(tr(f"lib.opt.{key}.d"), "desc", wrap=True))
            r.addLayout(tv, 1)
            ov.addLayout(r)
            setattr(self, f"sw_{key}", sw)
        pr = hbox(spacing=10)
        self.pm_state = label("", "desc", wrap=True)
        pr.addWidget(self.pm_state, 1)
        self.btn_pm = button(tr("fps.get_pm"), None, self.get_pm)
        pr.addWidget(self.btn_pm)
        ov.addLayout(pr)
        v.addWidget(opts)
        import pages_gameready as PGR
        self.presets = PGR.PresetsCard(main, v)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.cols = 5
        self.sync_pm()
        self.show_games(LB.games())
        # 7.9 (аудит): сторінку може побудувати такт саме на старті гри — повний обхід дисків тоді гальмував би її
        playing = getattr(getattr(main, "tracker", None), "active", None) or F.BOOSTER.active
        if not playing and (not LB.games() or LB.due()):
            self.refresh(silent=True)

    # ── список ──
    def refresh(self, silent: bool = False):
        self.main.run_quick(tr("nav.library"), lambda log, p: {"games": LB.refresh()}, silent=True,
                            busy=None if silent else self.btn_refresh,
                            on_done=lambda r: self.show_games((r or {}).get("games") if isinstance(r, dict) else None))

    def order(self, games: list) -> list:
        return sorted(games, key=lambda g: (-LB.last_played(g["exes"]), g["name"].lower()))

    def show_games(self, games):
        if games is None:
            return
        while self.grid.count():
            self.grid.takeAt(0)
        for t in self.tiles:  # 7.9 (аудит): і сховані пошуком — у сітці їх немає
            t.hide()  # до видалення стара картка лишалася видимою під новою
            t.deleteLater()
        self.tiles = []
        for g in self.order(games):
            t = GameTile(g)
            t.clicked.connect(self.select)
            self.tiles.append(t)
        self._place()
        if self.sel:
            g = next((x for x in games if x["key"] == self.sel["key"]), None)
            if g:
                self.select(g)
            else:  # 7.9 (аудит): гру видалили — її картка з робочими кнопками не лишається
                self.sel = None
                self.det.hide()

    def hw_ready(self) -> None:
        """7.9 (аудит): гру вибрали ще до визначення заліза — рядок насиченості й кнопка NVIDIA з'являться одразу."""
        if self.sel and self.isVisible():
            self.select(self.sel)

    def flush_profiles(self) -> None:
        """7.9 (аудит): вихід одразу після зміни профілю — записати його до скасування дій (E.stop_all), інакше
        налаштування «Графіка» не застосовувалося, а профіль казав, що так."""
        todo = self.prof.take()
        if not todo:
            return
        before = set(self.main._workers)

        def job(log, _p):
            res = [GP.save(g, p, log) if p else GP.remove(g, log) for g, p in todo]
            return {"fail": sum(int(r.get("fail") or 0) + bool(r.get("error")) for r in res)}
        self.main.run_quick(tr("gprof.title_short"), job, silent=True,
                            on_done=lambda _r: self.main.gameprof_tick(force=True))
        for w in set(self.main._workers) - before:
            w.wait(5000)  # не встиг — closeEvent побачить його серед дій, що виконуються, і запитає

    def _place(self) -> None:
        """Розкласти картки (лише ті, що відповідають пошуку). 7.9: проміжки — такі, щоб ряд займав усю ширину."""
        find = self.find.text().strip().lower()
        shown = [t for t in self.tiles if find in t.g["name"].lower()]
        for t in self.tiles:
            self.grid.removeWidget(t)
            if t not in shown:
                t.hide()
        tw, room = TILE_W + 16, max(0, self.width() - 64 - 12)  # поля сторінки й місце під смугу прокрутки
        self.cols = max(2, (room + 12) // (tw + 12))
        gap = (room - self.cols * tw) // (self.cols - 1)
        self.grid.setHorizontalSpacing(max(8, min(34, gap)))
        for i in range(self.grid.columnCount()):
            self.grid.setColumnStretch(i, 0)
        for i, t in enumerate(shown):
            self.grid.addWidget(t, i // self.cols, i % self.cols, Qt.AlignmentFlag.AlignTop)
            t.show()
        self.grid.setColumnStretch(self.cols, 1)
        self.empty.setText(tr("v79g.lib_none") if self.tiles else tr("lib.empty"))
        self.empty.setVisible(not shown)
        self.head.set_count(f"{len(shown)} / {len(self.tiles)}" if find else str(len(self.tiles)) if self.tiles else "")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place()
        self._place_profile()

    def _place_profile(self) -> None:
        # 7.9 (аудит 2): select() щойно показав чи сховав кнопки — без перерахунку мінімум ще від попередньої гри, і
        # панель перестрибувала з-під графіка праворуч лише з другого натискання
        self.det_main.invalidate()
        self.det_main.activate()
        # поля сторінки й смуга прокрутки; поля картки, обкладинка й два проміжки; кнопок у різних ігор різна кількість
        room = self.width() - 64 - 12 - 44 - 170 - 44 - PGP.ProfilePanel.WIDTH
        side = room >= max(400, self.det_main.minimumSize().width())
        if side == self.prof_side:
            return
        self.prof_side = side
        self.det_lay.removeWidget(self.prof)
        if side:
            self.prof.setFixedWidth(PGP.ProfilePanel.WIDTH)
            self.det_lay.addWidget(self.prof, 0, 2, 2, 1, Qt.AlignmentFlag.AlignTop)
        else:
            self.prof.setMinimumWidth(0)
            self.prof.setMaximumWidth(16777215)
            self.det_lay.addWidget(self.prof, 2, 0, 1, 2)

    def on_show(self):
        for t in self.tiles:
            t.sync()
        self.sync_pm()
        self.presets.scan_presets()
        if self.sel:
            self.select(self.sel)

    # ── обрана гра ──
    def select(self, g: dict):
        self.sel = g
        self.det.show()
        key = g.get("key")

        def got(pm):
            if self.sel is not None and self.sel.get("key") == key:
                self.det_img.setPixmap(pm)
                self.det.set_cover(pm)
        pm0 = cover_pixmap(g, 170, 255, on_ready=got)
        self.det_img.setPixmap(pm0)
        self.det.set_cover(pm0)
        for t in self.tiles:
            t.set_on(t.g.get("key") == key)
        self.det_name.set_name(g["name"])
        self.det_store.setText(tr(f"mg.store.{g.get('store') or 'other'}"))
        t = LB.play_time(g["exes"])
        last = LB.last_played(g["exes"])
        n = LB.session_count(g["exes"])
        self.stat["time"].set(LB.fmt_hours(t) if t else "—")
        self.stat["last"].set(datetime.fromtimestamp(last).strftime("%d.%m %H:%M") if last else "—")
        info = [] if t else [tr("lib.never")]
        if n:
            info.append(tr("lib.sessions", n=n))
        if g.get("anticheat") and not AC.info(g):  # 7.8: інакше — окремий значок нижче
            info.append(tr("lib.anticheat", name=g["anticheat"]))
        self.det_info.setText(" · ".join(info))
        self.det_info.setVisible(bool(info))
        sync_profile_badge(self.det_prof, g)
        sync_ac_badge(self.det_ac, g)
        self.sync_ready(g)
        self.gm_scan(g)
        self.sync_ux(g)
        ok = bool(GP.sane_game(g))
        self.prof.setVisible(ok)
        if ok:
            self.prof.load(g, self.main.hw)
        self.btn_play.setEnabled(bool(LB.launch_target(g)))
        hist = LB.fps_history(g["exes"])
        for k, src in (("fps", "avg"), ("low", "low1")):
            val = hist[-1].get(src) if hist else None
            self.stat[k].set(f"{val:.0f}" if val else "—")
        rows, other = GP.fps_rows(g)
        self.chart.set_rows(rows)
        if hist:
            r = hist[-1]
            text = tr("lib.fps_last", avg=f"{r.get('avg') or 0:.0f}", low=f"{r.get('low1') or 0:.0f}",
                      st=f"{r.get('stutters_pm') or 0:.1f}", n=len(hist),
                      when=datetime.fromtimestamp(r["ts"]).strftime("%d.%m %H:%M"))
            if r.get("fg") and r.get("game_avg"):  # 7.8: генерація кадрів — і FPS самої гри
                text += " · " + tr("v78f.lib_fg", game=f"{r['game_avg']:.0f}")
            # 7.9: зміна до попереднього — словами й числами; записи іншого виду (генерація кадрів) не порівнюємо
            more = [fps_change(rows), tr("v79.fps_scenes") if len(rows) > 1 else ""]
            if other:
                more.append(tr("v79.fps_other_nofg" if rows[-1]["fg"] else "v79.fps_other_fg", n=other))
            self.det_fps.setText("\n".join([text] + [x for x in more if x]))
        else:
            self.det_fps.setText(tr("lib.fps_none") if FT.find_presentmon() else tr("lib.fps_need_pm"))
        import pages_nvdrs as PNV
        self.btn_nvdrs.setVisible(bool((self.main.hw or {}).get("nvidia")) and bool(PNV.game_exe(g)))
        mining = self.main.hw and self.main.hw.get("mining_gpu")
        self.btn_mining.setVisible(bool(mining))
        self.det_mining.setVisible(bool(mining))
        if mining:
            import gamedb as DB
            import mining as MG
            mg = next((x for x in (self.main.pages["games"].mining.games if self.main.pages["games"].mining else [])
                       if MG.game_key(x) == g["key"]), None)
            if mg:
                last_chk = DB.verified(mg)
                text = tr("lib.mode", mode=tr(f"mg.mode.{MG.current_mode(mg)}"))
                if last_chk.get("verdict") in ("mining", "igpu", "warp"):
                    text += " · " + tr(f"diag.render.{last_chk['verdict']}")
                self.det_mining.setText(text)
            else:
                self.det_mining.setText("")
        self._place_profile()

    # ── 7.9: чи пустить античит (acready) ──
    def sync_ready(self, g: dict) -> None:
        """Рядок біля значка античита. Стан системи читаємо раз за запуск OptimaX і не під час гри: Secure Boot і TPM
        без перезавантаження не змінюються."""
        ids = AC.info(g).get("ids") or []
        st, text = AR.game_line(AR.for_game(AR.from_cache(F.CFG["ac_last"]), g["name"], ids))
        self.det_ready.setText(text)
        col = {AR.BAD: "bad", AR.WARN: "warn"}.get(st)
        self.det_ready.setStyleSheet(f"color: {T[col]};" if col else "")
        self.btn_ready.setVisible(st in (AR.BAD, AR.WARN))
        playing = getattr(getattr(self.main, "tracker", None), "active", None) or F.BOOSTER.active
        # FACEIT з'ясовується лише перевіркою, тож для CS2 запускаємо її й без відомого античита
        if self._ready_asked or playing or not AR.ids_for_game(g["name"], ids, {"faceit"}):
            return
        self._ready_asked = True

        def done(res):
            if not AR.readable(res):  # PowerShell не відповів — попередній результат лишаємо, спробуємо ще
                self._ready_asked = False
            else:
                F.CFG["ac_last"] = res
                if self.sel:
                    self.sync_ready(self.sel)
        self.main.run_quick(tr("ac.title"), lambda log, p: AR.run_check(), silent=True, on_done=done)

    # ── 7.8: режим гри (gamepresets) ──
    def _gm_hw(self) -> tuple:
        hw = self.main.hw or {}
        hz = (hw.get("refresh") or (0, 0))[0] if isinstance(hw.get("refresh"), (list, tuple)) else 0
        return GPR.low_vram(hw), hz

    def gm_scan(self, g: dict = None):
        """Стан режиму для обраної гри — у фоні (пошук файлу налаштувань, читання)."""
        g = g or self.sel
        if not g:
            return
        low, hz = self._gm_hw()
        key = g.get("key")
        if not self.gm or self.gm.get("key") != key:
            # аудит: поки шукаємо файл нової гри, стан попередньої не показуємо й не застосовуємо — кнопка
            # «Застосувати» інакше змінила б налаштування не тієї гри
            self.gm = {}
            self.gm_box.hide()
        # аудит 7.8: кожен пошук — зі своїм номером; відповідь старішого (прийшла пізніше за новіший) відкидаємо
        self._gm_seq = seq = getattr(self, "_gm_seq", 0) + 1
        self.main.run_quick("gmode", lambda log, p: GPR.game_state(g, low, hz), silent=True,
                            on_done=lambda r, k=key, n=seq: self._gm_fill(r, k, n))

    def _gm_fill(self, r, key, seq=None):
        if not self.sel or self.sel.get("key") != key:
            return  # поки шукали, вибрали іншу гру
        if seq is not None and seq != getattr(self, "_gm_seq", seq):
            return  # уже є новіший пошук (змінили режим) — ця відповідь застаріла
        self.gm = dict(r, key=key) if isinstance(r, dict) and r else {}
        if not self.gm:
            self.gm_box.hide()
            return
        st = self.gm
        self.gm_seg.select(GPR.MODES.index(st["mode"]) if st["mode"] in GPR.MODES else 0)
        self.gm_seg.setEnabled(not st["mine"])
        self.gm_seg.setToolTip(tr("v78p.locked" if st["mine"] else "v78p.explain"))
        if st["mine"]:
            text, btn = tr("v78m.applied"), tr("gp.undo")
        elif not st["files"]:
            text, btn = tr("v78m.nofile"), ""
        elif st["running"]:
            text, btn = tr("v78m.running"), ""
        elif st["n"]:  # зокрема «Якість» із самим лише лімітом FPS
            text, btn = tr("v78m.n", n=st["n"]), tr("gp.apply")
        elif st["mode"] == "quality":
            text, btn = tr("v78p.state_quality"), ""
        else:
            text, btn = tr("v78m.done"), ""
        self.gm_state.setText(text)
        self.gm_btn.setVisible(bool(btn))
        self.gm_btn.setText(btn or tr("gp.apply"))
        low, hz = self._gm_hw()
        cap, mb = st.get("max_cap") or 0, GPR.vram_mb(self.main.hw or {})
        self.gm_cap_box.setVisible(bool(st.get("has_lim")))
        self.gm_cap.set_quiet(bool(st.get("lim")) and bool(cap))
        self.gm_cap.setEnabled(bool(cap) and not st["mine"])
        self.gm_cap_t.setText(tr("v78p.cap", fps=cap) if cap else tr("v78p.cap_off"))
        self.gm_cap_d.setText(tr("v78p.cap_d", fps=cap, hz=hz) if cap else tr("v78p.cap_nohz"))
        tex = "v78p.tex_low" if low else "v78p.tex_ok" if mb else "v78p.tex_unk"
        about_tex = st.get("tex") and st["mode"] == "balance"
        self.gm_note.setText(tr(f"v78p.ask.{st['mode']}") + (" " + tr(tex, mb=mb) if about_tex else ""))
        self.gm_box.show()

    def _gm_mode(self, i: int):
        if not self.gm or self.gm.get("mine") or not 0 <= i < len(GPR.MODES):
            return
        GPR.set_choice(self.gm["gid"], mode=GPR.MODES[i])
        # аудит 7.8: до нової відповіді «Застосувати» не працює — інакше застосувався б режим попереднього пошуку
        self.gm = dict(self.gm, mode=GPR.MODES[i], n=0)
        self.gm_btn.setVisible(False)
        self.gm_scan()

    def _gm_set_cap(self, on: bool):
        if not self.gm or self.gm.get("mine"):
            return
        GPR.set_choice(self.gm["gid"], cap=bool(on))
        self.gm = dict(self.gm, n=0)  # до нової відповіді «Застосувати» не працює, як і в _gm_mode
        self.gm_btn.setVisible(False)
        self.gm_scan()

    def _gm_action(self):
        st = self.gm
        if not st:
            return
        gid = st["gid"]
        if st["mine"]:
            self.main.run_quick(st["name"], lambda log, p: E.undo_ids([GPR.PREFIX + gid], log), busy=self.gm_btn,
                                on_done=lambda _r: self.gm_scan())
            return
        low, _hz = self._gm_hw()
        mode, cap = st["mode"], st.get("cap") or 0
        t = GPR.preset_tweak(gid, mode=mode, low_vram=low, cap=cap)
        fps = GPR.shown_cap(gid, cap)
        text = tr(f"v78p.ask.{mode}") + (" " + tr("v78p.ask_cap", fps=fps) if cap else "") + " " + tr("v78p.ask_tail")
        if not Ask.ask(self, t.title, text, tr("gp.apply")):
            return
        hw = self.main.hw or {}
        self.main.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw), busy=self.gm_btn,
                            on_done=lambda _r: self.gm_scan())

    def play(self):
        g = self.sel
        if not g:
            return
        self.main.launch_game(g, self.btn_play)

    def save_profile(self, g: dict, prof, ready) -> None:
        """Записати профіль гри (None — видалити) з відкатом налаштування «Графіка» — у фоні, через журнал."""
        title = tr("gprof.title", game=g["name"])

        def done(r):
            ready()
            st, _n = UK.outcome(r)
            if st in ("error", "partial"):
                self.main.toast(tr("toast.failed" if st == "error" else "toast.partial", what=title),
                                "bad" if st == "error" else "warn")
            self.main.gameprof_tick(force=True)  # профіль змінено під час гри — одразу звіряємо
            for t in self.tiles:
                t.sync()
            if self.sel and self.sel.get("key") == g["key"]:
                sync_profile_badge(self.det_prof, self.sel)
                self.prof.load(self.sel, self.main.hw)
        self.main.run_quick(title, lambda log, p: GP.save(g, prof, log) if prof else GP.remove(g, log), silent=True,
                            on_done=done)

    # ── 7.9: UnhobbleX ──
    def sync_ux(self, g: dict) -> None:
        st = UX.state(g)
        self.ux_box.setVisible(bool(st))
        if not st:
            return
        text = tr(f"v79.ux_{st}")
        if (self.main.hw or {}).get("nvidia"):
            text += " " + tr("v79.ux_nvidia")
        self.ux_state.setText(text)
        self.btn_ux.setText(tr("v79.ux_open") if UX.installed() or not E.IS_WIN else tr("v79.ux_get"))

    def open_unhobblex(self):
        g = self.sel
        if not g or not UX.supported(g):
            return
        if UX.installed() or not E.IS_WIN or E.DRY_RUN:
            self._ux_launch()
            return
        if not Ask.ask(self, tr("v79.ux_card"), tr("v79.ux_get_q", v=UX.VERSION), tr("v79.ux_get")):
            return

        def installed(r):
            if self.sel:  # 7.9 (аудит): поки завантажували, вибрали іншу гру — її картка, а не блок попередньої
                self.sync_ux(self.sel)
            if isinstance(r, dict) and r.get("ok"):
                self._ux_launch()

        def done(res):
            if isinstance(res, dict) and res.get("ok"):
                installed(res)
                return
            # у релізі OptimaX архіву ще немає чи завантаження не вдалося — архів зі сторінки автора, вибраний вручну
            if Ask.ask(self, tr("v79.ux_card"), tr("v79.ux_pick_q", url=UX.RELEASES, name=UX.UPSTREAM_ZIP),
                       tr("v79.ux_pick")):
                path, _ = QFileDialog.getOpenFileName(self, tr("v79.ux_pick"), "", "ZIP (*.zip)")
                if path:
                    self.main.run_quick("UnhobbleX", lambda log, p: {"ok": bool(UX.install_file(path, log))},
                                        busy=self.btn_ux, on_done=installed)
        self.main.run_quick("UnhobbleX", lambda log, p: {"ok": bool(UX.download(log, p))}, busy=self.btn_ux,
                            silent=True, on_done=done)

    def _ux_launch(self):
        def done(r):
            if not (isinstance(r, dict) and r.get("ok")):
                # 7.9 (аудит): справжня причина — раніше «файли змінено» писало й тоді, коли панель не запустилась
                self.main.toast((r.get("error") if isinstance(r, dict) else "") or tr("v79.ux_start_fail"), "bad")
        self.main.run_quick("UnhobbleX", lambda log, p: {"ok": UX.launch(log)}, busy=self.btn_ux, silent=True,
                            on_done=done)

    def open_nvdrs(self):
        """7.5: «Драйвер NVIDIA» — профіль драйвера для гри; зміна й відкат — у фоні, через журнал."""
        import nvdrs as NV
        import pages_nvdrs as PNV
        g = self.sel
        exe = PNV.game_exe(g) if g else ""
        if not exe:
            return
        dlg = PNV.NvProfileDialog(self, g, exe)
        self.main.nvdrs_dialog = dlg  # для перевірки інтерфейсу
        if dlg.exec() != dlg.DialogCode.Accepted or not dlg.action:
            return
        if dlg.action == "restore":
            job = lambda log, p: E.undo_ids([NV.tweak_id(exe)], log)  # noqa: E731
        else:
            t = NV.change_tweak(exe, dlg.wanted, path=dlg.path)
            job = lambda log, p: E.apply_tweaks([t], log, header=False)  # noqa: E731
        self.main.run_quick(tr("nvp.title", game=g["name"]), job, busy=self.btn_nvdrs)

    def open_folder(self):
        if self.sel and E.IS_WIN and not E.DRY_RUN:
            d = str(self.sel.get("dir") or "")  # 7.3: з settings.json — лише справжня папка, обробником користувача
            if os.path.isdir(d) and not SF.is_reparse(d):
                SF.open_external(d)

    def open_mining(self):
        if not self.sel:
            return
        self.main.go("games")
        card_ = self.main.pages["games"].mining
        row = next((r for r in (card_.rows if card_ else []) if r.g["dir"].lower().rstrip("\\/") == self.sel["key"]),
                   None)
        if row:
            card_.mode_menu(row)

    # ── налаштування ──
    def _set(self, key: str, on: bool):
        LB.set_setting(key, on)
        if key == "fps" and on and not FT.find_presentmon():
            self.main.toast(tr("lib.fps_need_pm"), "warn")

    def sync_pm(self):
        pm = FT.find_presentmon()
        self.pm_state.setText(tr("fps.pm_ok") if pm else tr("fps.pm_missing"))
        self.btn_pm.setVisible(not pm)

    def get_pm(self):
        if not Ask.ask(self, tr("fps.get_pm"), tr("fps.get_pm_q"), tr("fps.download")):
            return
        self.main.run_quick("PresentMon", lambda log, p: FT.download_presentmon(log), busy=self.btn_pm, silent=True,
                            on_done=lambda _r: self.sync_pm())
