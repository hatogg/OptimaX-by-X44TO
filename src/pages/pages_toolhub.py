"""
OptimaX 7.6 — «Інструменти»: усі інструменти плитками замість Hardware Center із вкладками і окремих пунктів меню.

Плитка — іконка, назва, один рядок опису й (для деяких) живий стан: скільки проблем знайшла «Готовність до ігор»,
що обмежує FPS тощо. Натискання відкриває сторінку інструмента; у її шапці — «←» назад до плиток (Main.go).
Плитка веде або на окрему сторінку ("page", ключ), або на розділ Hardware Center ("hwc", розділ).
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, QRectF, QSize, pyqtSignal
from PyQt6.QtGui import QPainter, QPen, QColor, QFont
from PyQt6.QtWidgets import QWidget, QAbstractButton, QSizePolicy

from i18n import tr
from ui_kit import T, qc, mix, label, vbox, page_header, scroller, icon_pixmap, make_font
import ui_motion as UM

# (група, [(ідентифікатор, іконка, куди веде, ключ назви)])
GROUPS = (
    ("games", [("gameready", "check", ("page", "gameready"), "tools.t.gameready"),
               ("bottleneck", "bars", ("page", "bottleneck"), "tools.t.bottleneck"),
               ("steam", "library", ("page", "steam"), "tools.t.steam"),
               ("overlay", "monitor", ("hwc", "overlay"), "hwc.sec.overlay"),
               ("procs", "list", ("hwc", "procs"), "hwc.sec.procs"),
               ("latency", "timer", ("hwc", "latency"), "hwc.sec.latency"),
               ("phone", "phone", ("page", "phone"), "ph.title")]),  # 7.7: з «Діагностики»
    ("hw", [("overview", "hwc", ("hwc", "overview"), "hwc.sec.overview"),
            ("sensors", "thermo", ("hwc", "sensors"), "hwc.sec.sensors"),
            ("cpu", "chip", ("hwc", "cpu"), "hwc.sec.cpu"),
            ("gpu", "monitor", ("hwc", "gpu"), "hwc.sec.gpu"),
            ("ram", "ram", ("hwc", "ram"), "hwc.sec.ram"),
            ("vram", "ram", ("hwc", "vram"), "hwc.sec.vram"),
            ("storage", "disk", ("hwc", "storage"), "hwc.sec.storage"),
            ("display", "monitor", ("hwc", "display"), "hwc.sec.display"),
            ("devices", "sliders", ("page", "devices"), "tools.t.devices"),
            ("build", "shield", ("hwc", "build"), "hwc.sec.build"),
            ("gputune", "gauge", ("hwc", "gputune"), "tools.t.gputune"),
            ("stress", "bolt", ("hwc", "stress"), "hwc.sec.stress"),
            ("mouse", "mouse", ("page", "mouse"), "nav.mouse"),
            ("peripherals", "sliders", ("hwc", "peripherals"), "hwc.sec.peripherals"),
            ("laptop", "laptop", ("page", "laptop"), "nav.laptop"),
            ("info", "hwc", ("hwc", "info"), "hwc.sec.info")]),
    ("sys", [("cleanup", "broom", ("page", "cleanup"), "nav.cleanup"),
             ("startup", "rocket", ("page", "startup"), "nav.startup"),
             ("apps", "box", ("page", "apps"), "nav.apps"),
             ("network", "globe", ("page", "network"), "nav.network"),
             ("adblock", "block", ("page", "adblock"), "nav.adblock"),
             ("windiag", "pulse", ("hwc", "windiag"), "hwc.sec.windiag"),
             ("boot", "power", ("hwc", "boot"), "hwc.sec.boot"),
             ("inspect", "search", ("hwc", "inspect"), "hwc.sec.inspect"),
             ("reports", "doc", ("hwc", "reports"), "hwc.sec.reports")]),
)
# сторінки, що живуть під «Інструментами»: у меню їх немає, у шапці — «←» назад до плиток
TOOL_PAGES = {"hwcenter"} | {t[2][1] for _, tiles in GROUPS for t in tiles if t[2][0] == "page"}
TILE_W, TILE_H, GAP = 232, 124, 14


class Tile(QAbstractButton):
    """Плитка інструмента в стилі OptimaX: графіт, тонка рамка, іконка в червоному акценті; наведення — рамка й
    іконка яскравішають. stat — короткий живий стан у правому верхньому куті (необов'язково)."""

    def __init__(self, tid: str, icon: str, title: str, desc: str):
        super().__init__()
        self.tid, self.icon_name, self.title, self.desc = tid, icon, title, desc
        self.stat, self.stat_kind = "", "sub"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(title)
        self.setToolTip(desc)
        self.hov = 0.0
        self._ha = UM.Anim(self, self._set_hov, 160)

    def sizeHint(self):
        return QSize(TILE_W, TILE_H)

    def set_stat(self, text: str, kind: str = "sub") -> None:
        self.stat, self.stat_kind = text or "", kind
        self.update()

    def _set_hov(self, v):
        self.hov = v
        self.update()

    def enterEvent(self, e):
        self._ha.to(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._ha.to(0.0)
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        bg = mix(QColor(T["surf"]), QColor(T["hover"]), self.hov * 0.6)
        edge = QColor(T["acc"] if self.hasFocus() else T["line2"])
        if self.hov and not self.hasFocus():
            edge = QColor(T["acc_line"])
        p.setPen(QPen(edge, 1.2))
        p.setBrush(bg)
        p.drawRoundedRect(r, 14, 14)
        # іконка в акцентному квадраті
        ib = QRectF(18, 18, 40, 40)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qc("acc", 34 + int(30 * self.hov)))
        p.drawRoundedRect(ib, 10, 10)
        p.drawPixmap(int(ib.x() + 9), int(ib.y() + 9), icon_pixmap(self.icon_name, T["acc_h"] if self.hov else T["acc"],
                                                                  22))
        if self.stat:
            p.setFont(make_font(12, QFont.Weight.Medium, mono=True))
            p.setPen(QColor(T.get(self.stat_kind, T["sub"])))
            p.drawText(QRectF(66, 18, r.width() - 82, 22), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       self.stat)
        p.setPen(QColor(T["text"]))
        p.setFont(make_font(15, QFont.Weight.DemiBold))
        p.drawText(QRectF(18, 66, r.width() - 30, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideRight, int(r.width() - 30)))
        p.setPen(QColor(T["sub"]))
        p.setFont(make_font(12))
        p.drawText(QRectF(18, 89, r.width() - 30, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.desc, Qt.TextElideMode.ElideRight, int(r.width() - 30)))
        p.end()


class TileGrid(QWidget):
    """Плитки рівними колонками на всю ширину: скільки влазить, стільки й колонок (не менше двох)."""

    def __init__(self, tiles: list):
        super().__init__()
        self.tiles = tiles
        for t in tiles:
            t.setParent(self)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def visible_tiles(self) -> list:
        return [t for t in self.tiles if not t.isHidden()]

    def _cols(self, width: int) -> int:
        return max(2, (width + GAP) // (TILE_W + GAP))

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w: int) -> int:
        n = len(self.visible_tiles())
        rows = (n + self._cols(w) - 1) // self._cols(w)
        return max(0, rows * TILE_H + (rows - 1) * GAP)

    def sizeHint(self):
        return QSize(TILE_W * 3 + GAP * 2, self.heightForWidth(TILE_W * 3 + GAP * 2))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.relayout()

    def relayout(self) -> None:
        w = max(self.width(), TILE_W * 2 + GAP)
        cols = self._cols(w)
        tw = (w - GAP * (cols - 1)) // cols
        for i, t in enumerate(self.visible_tiles()):
            t.setGeometry((tw + GAP) * (i % cols), (TILE_H + GAP) * (i // cols), tw, TILE_H)
        h = self.heightForWidth(w)
        if self.minimumHeight() != h:
            self.setMinimumHeight(h)


class ToolsPage(QWidget):
    opened = pyqtSignal(str)

    def __init__(self, main):
        super().__init__()
        self.main = main
        self.tiles, self.grids = {}, []
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.tools"), tr("tools.sub")))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 10)
        for gid, items in GROUPS:
            v.addWidget(label(tr(f"tools.g.{gid}"), "micro"))
            tiles = []
            for tid, ic, target, title_key in items:
                t = Tile(tid, ic, tr(title_key).replace("&&", "&"), tr(f"tools.d.{tid}"))
                t.clicked.connect(lambda _=False, tg=target, i=tid: self.open(tg, i))
                self.tiles[tid] = t
                tiles.append(t)
            grid = TileGrid(tiles)
            self.grids.append(grid)
            v.addWidget(grid)
            v.addSpacing(8)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.set_hw(getattr(main, "hw", None))

    def open(self, target: tuple, tid: str) -> None:
        self.opened.emit(tid)
        kind, key = target
        if kind == "hwc":
            self.main.open_hwc(key)
        else:
            self.main.go(key)

    def set_hw(self, hw) -> None:
        """«Ноутбук» — лише на ноутбуці (поки залізо не визначене, плитка лишається)."""
        lap = self.tiles.get("laptop")
        if lap is not None:
            lap.setHidden(isinstance(hw, dict) and bool(hw.get("cpu")) and not hw.get("laptop"))
        for g in self.grids:
            g.relayout()
            g.updateGeometry()

    def on_show(self):
        # живий стан плиток — з останніх результатів (нічого не запускаємо). Кеш із settings.json перевіряють
        # from_cache / issues_count / cached_verdict: чужі дані там відкидаються, тож винятку тут не буває
        import gameready as GR
        import bottleneck as BN
        n = GR.issues_count(GR.cached())
        if n is not None:
            self.tiles["gameready"].set_stat(tr("tools.s.issues", n=n) if n else tr("tools.s.ready"),
                                             "warn" if n else "ok")
        v = BN.cached_verdict()
        if v:
            self.tiles["bottleneck"].set_stat(tr(f"bn.v.{v}.short"), "acc")


class ToggleTile(Tile):
    """7.6: плитка-перемикач режиму гри — та сама плитка, але з перемикачем у куті й підсвіченою рамкою, коли
    увімкнено. Сумісна з Switch: clicked(bool), set_quiet(on), isChecked()."""

    def __init__(self, tid: str, icon: str, title: str, desc: str):
        super().__init__(tid, icon, title, desc)
        self.setCheckable(True)
        self._k = 0.0
        self._ka = UM.Anim(self, self._set_k, 180)
        self.toggled.connect(lambda on: self._ka.to(1.0 if on else 0.0))

    def _set_k(self, v):
        self._k = v
        self.update()

    def set_quiet(self, on: bool) -> None:
        self.blockSignals(True)
        self.setChecked(bool(on))
        self.blockSignals(False)
        self._ka.a.stop()
        self._ka.value = self._k = 1.0 if on else 0.0
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        # рамка увімкненої плитки — акцентна
        if self._k > 0.01:
            c = QColor(T["acc"])
            c.setAlphaF(0.85 * self._k)
            p.setPen(QPen(c, 1.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 14, 14)
        # перемикач у правому верхньому куті
        w, h = 38.0, 22.0
        r = QRectF(self.width() - w - 16, 18, w, h)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(mix(QColor(T["line3"]), QColor(T["acc"]), self._k))
        p.drawRoundedRect(r, h / 2, h / 2)
        p.setBrush(QColor("#FFFFFF"))
        d = h - 6
        x = r.left() + 3 + (w - d - 6) * self._k
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))
        p.end()
