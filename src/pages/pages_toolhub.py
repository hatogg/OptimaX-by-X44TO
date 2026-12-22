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
from game_ui import GroupHead, wrap_lines
from ui_kit import T, qc, mix, vbox, hbox, page_header, scroller, icon_pixmap, make_font, Segmented
import ui_motion as UM

# (група, [(ідентифікатор, іконка, куди веде, ключ назви)])
# 7.8: 32 плитки — забагато. Схожі інструменти злиті в одну плитку з вкладками (TABS); «Мережа» — пункт меню,
# «Блок реклами» — вкладка «Мережі»
# 7.9: групи впорядковано — по чотири плитки в ряд, без самотніх у кінці: «Затримки» й «Перевірка перед покупкою» —
# до решти перевірок, «Звіти» — до Windows; у кожної плитки свій значок
GROUPS = (
    ("games", [("gameready", "check", ("page", "gameready"), "tools.t.gameready"),
               ("bottleneck", "bars", ("page", "bottleneck"), "v78t.t.bottleneck"),
               ("overlay", "phone", ("hwc", "overlay"), "v78t.t.overlay"),
               ("steam", "library", ("page", "steam"), "tools.t.steam")]),
    ("hw", [("overview", "hwc", ("hwc", "overview"), "v78t.t.overview"),
            ("sensors", "thermo", ("hwc", "sensors"), "hwc.sec.sensors"),
            ("cpu", "chip", ("hwc", "cpu"), "hwc.sec.cpu"),
            ("gpu", "gpu", ("hwc", "gpu"), "v78t.t.gpu"),
            ("ram", "ram", ("hwc", "ram"), "hwc.sec.ram"),
            ("storage", "disk", ("hwc", "storage"), "hwc.sec.storage"),
            ("display", "monitor", ("hwc", "display"), "hwc.sec.display"),
            ("devices", "mouse", ("page", "mouse"), "v78t.t.devices"),
            ("laptop", "laptop", ("page", "laptop"), "nav.laptop")]),
    ("tune", [("build", "shield", ("hwc", "build"), "v78t.t.build"),
              ("latency", "timer", ("hwc", "latency"), "hwc.sec.latency"),
              ("gputune", "gauge", ("hwc", "gputune"), "tools.t.gputune"),
              ("inspect", "search", ("hwc", "inspect"), "hwc.sec.inspect")]),
    ("sys", [("cleanup", "broom", ("page", "cleanup"), "nav.cleanup"),
             ("apps", "box", ("page", "apps"), "v78t.t.apps"),
             ("windiag", "pulse", ("hwc", "windiag"), "v78t.t.windiag"),
             ("reports", "doc", ("hwc", "reports"), "hwc.sec.reports")]),
)
# 7.8: злита плитка -> вкладки ((куди веде, ключ підпису)). Вкладка — та сама сторінка чи розділ Hardware Center, що
# й раніше, тож старі переходи (Main.go / open_hwc) ведуть туди ж, а перемикач у шапці показує сусідні вкладки
TABS = {
    "bottleneck": ((("page", "bottleneck"), "tools.t.bottleneck"), (("hwc", "procs"), "hwc.sec.procs")),
    "overlay": ((("hwc", "overlay"), "hwc.sec.overlay"), (("page", "phone"), "ph.title")),
    "overview": ((("hwc", "overview"), "hwc.sec.overview"), (("hwc", "info"), "hwc.sec.info")),
    "gpu": ((("hwc", "gpu"), "hwc.sec.gpu"), (("hwc", "vram"), "hwc.sec.vram")),
    "devices": ((("page", "mouse"), "nav.mouse"), (("hwc", "peripherals"), "hwc.sec.peripherals")),
    "build": ((("hwc", "build"), "hwc.sec.build"), (("hwc", "stress"), "hwc.sec.stress")),
    "apps": ((("page", "apps"), "nav.apps"), (("page", "startup"), "nav.startup")),
    "windiag": ((("hwc", "windiag"), "hwc.sec.windiag"), (("hwc", "boot"), "hwc.sec.boot")),
}
GROUP_TITLE = {"games": "tools.g.games", "hw": "tools.g.hw", "tune": "v79g.g_tune", "sys": "v78t.g.sys"}
TAB_OF = {tg: (tid, i) for tid, tabs in TABS.items() for i, (tg, _k) in enumerate(tabs)}
# 7.8: сторінки, яких більше немає окремо: ключ -> (сторінка, вкладка). Main.go("adblock") відкриває «Мережу» на
# вкладці «Блок реклами», Main.pages["adblock"] — вбудована сторінка блоку реклами (трей, фонові дії)
PAGE_ALIASES = {"adblock": ("network", "adblock"),
                "devices": ("games", "irq")}  # 7.9: MSI Mode і переривання — у розділі «Ігри»
# сторінки, що живуть під «Інструментами»: у меню їх немає, у шапці — «←» назад до плиток
TOOL_PAGES = {"hwcenter"} | {t[2][1] for _, tiles in GROUPS for t in tiles if t[2][0] == "page"} | \
    {tg[1] for tg in TAB_OF if tg[0] == "page"}


def tile_desc_key(tid: str) -> str:
    """Опис плитки: у злитої — свій (v78t.d.*), у решти — як і раніше (tools.d.*)."""
    return f"v78t.d.{tid}" if tid in TABS else f"tools.d.{tid}"


def open_target(main, target: tuple) -> None:
    kind, key = target
    if kind == "hwc":
        main.open_hwc(key)
    else:
        main.go(key)


def _tab_holder(header) -> QWidget:
    """Місце для перемикачів вкладок у шапці — одне на шапку (у шапці Hardware Center перемикачі всіх його злитих
    плиток, видно один)."""
    holder = header.__dict__.get("_v78_holder")
    if holder is None:
        holder = header._v78_holder = QWidget()
        hbox(holder)
        lay = header.layout()
        right = lay.count() > 2  # праворуч у шапці вже є кнопка (як «Оновити» в автозапуску)
        # угорі, на рівні назви: під назвою в сторінок різний опис (1–3 рядки), і внизу перемикач стрибав би
        # між вкладками. Кнопка справа — у тому ж рядку, з відступом
        lay.insertWidget(2, holder, 0, Qt.AlignmentFlag.AlignTop)
        if right:
            lay.insertSpacing(3, 10)
            for j in range(4, lay.count()):
                if lay.itemAt(j).widget() is not None:
                    lay.setAlignment(lay.itemAt(j).widget(), Qt.AlignmentFlag.AlignTop)
    return holder


def sync_tabs(main, header, target: tuple) -> None:
    """7.8: перемикач вкладок злитої плитки в шапці сторінки (як у «Очищенні»): назва шапки — назва плитки, вибрана
    вкладка — ця сторінка чи розділ. Для сторінок поза злитими плитками перемикачі ховаються."""
    hit = TAB_OF.get(tuple(target))
    bars = header.__dict__.setdefault("_v78_tabs", {})
    for tid, seg in bars.items():
        seg.setVisible(bool(hit) and tid == hit[0])
    if not hit:
        return
    tid, i = hit
    seg = bars.get(tid)
    if seg is None:
        # «&» у підписі кнопки Qt сприймає як гарячу клавішу
        seg = Segmented([tr(k).replace("&&", "&").replace("&", "&&") for _tg, k in TABS[tid]], shrink=True)
        seg.setAccessibleName(tr(f"v78t.t.{tid}"))
        seg.changed.connect(lambda j, t=tid: open_target(main, TABS[t][j][0]))
        _tab_holder(header).layout().addWidget(seg)
        bars[tid] = seg
    seg.select(i)
    seg.show()
    header.title_lbl.setText(tr(f"v78t.t.{tid}"))


TILE_W, TILE_H, GAP = 232, 136, 14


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
        self._paint_desc(p, r)
        p.end()

    def _paint_desc(self, p: QPainter, r: QRectF) -> None:
        """7.9: опис — до двох рядків: в одному більшість описів обрізалися трьома крапками."""
        text, color = self.desc_line()
        f = make_font(12)
        p.setPen(QColor(T.get(color, T["sub"])))
        p.setFont(f)
        for i, line in enumerate(wrap_lines(text, f, r.width() - 32)):
            p.drawText(QRectF(18, 89 + 16 * i, r.width() - 32, 17),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, line)

    def desc_line(self) -> tuple:
        """Рядок під назвою: (текст, колір)."""
        return self.desc, "sub"


class TileGrid(QWidget):
    """Плитки рівними колонками на всю ширину. 7.9: колонок рівно стільки, щоб рядів було найменше, а останній не
    лишався з однією плиткою (5 плиток — 3 і 2, а не 4 і 1); неповний останній ряд — на всю ширину."""

    def __init__(self, tiles: list):
        super().__init__()
        self.tiles = tiles
        for t in tiles:
            t.setParent(self)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def visible_tiles(self) -> list:
        return [t for t in self.tiles if not t.isHidden()]

    def _cols(self, width: int, n: int = None) -> int:
        n = len(self.visible_tiles()) if n is None else n
        most = max(2, (width + GAP) // (TILE_W + GAP))
        if n < 1:
            return most
        rows = (n + most - 1) // most
        return (n + rows - 1) // rows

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
        ts = self.visible_tiles()
        for start in range(0, len(ts), cols):
            row = ts[start:start + cols]
            tw = (w - GAP * (len(row) - 1)) / len(row)
            for j, t in enumerate(row):
                x = round((tw + GAP) * j)
                t.setGeometry(x, (TILE_H + GAP) * (start // cols), round((tw + GAP) * j + tw) - x, TILE_H)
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
            v.addWidget(GroupHead(tr(GROUP_TITLE[gid])))
            tiles = []
            for tid, ic, target, title_key in items:
                t = Tile(tid, ic, tr(title_key).replace("&&", "&"), tr(tile_desc_key(tid)))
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
        open_target(self.main, target)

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
    """7.6: плитка-перемикач режиму гри — та сама плитка, але з перемикачем у куті. Сумісна з Switch: clicked(bool),
    set_quiet(on), isChecked(). 7.9: увімкнена — червоні лише значок, перемикач і риска зліва (як вибраний розділ у
    меню); червона рамка на кожній із дюжини плиток нічого не виділяла. Вимкнена — приглушена."""

    def __init__(self, tid: str, icon: str, title: str, desc: str):
        super().__init__(tid, icon, title, desc)
        self.setCheckable(True)
        self.note, self.note_kind, self.idle = "", "sub", False
        self._k = 0.0
        self._ka = UM.Anim(self, self._set_k, 180)
        self.toggled.connect(lambda on: self._ka.to(1.0 if on else 0.0))

    def set_note(self, text: str, kind: str = "sub", idle: bool = False) -> None:
        """7.9: примітка — замість опису під назвою: у правому куті плитки вже стоїть перемикач, і текст обрізався
        під ним (фото з Ryzen 5 5600). idle — опція ввімкнена, але тут не діє: плитка не світиться як робоча."""
        self.note, self.note_kind, self.idle = text or "", kind, bool(text) and idle
        self.setAccessibleDescription(self.note or self.desc)
        self.update()

    def desc_line(self) -> tuple:
        return (self.note, self.note_kind) if self.note else super().desc_line()

    def works(self) -> bool:
        """Увімкнено й справді діє на цьому ПК."""
        return self.isChecked() and not self.idle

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

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        k = 0.0 if self.idle else self._k
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        edge = QColor(T["acc"]) if self.hasFocus() else mix(QColor(T["line"]), QColor(T["line3"]),
                                                            max(self.hov, 0.45 * k))
        p.setPen(QPen(edge, 1.2))
        p.setBrush(mix(QColor(T["surf"]), QColor(T["hover"]), max(self.hov * 0.6, 0.18 * k)))
        p.drawRoundedRect(r, 14, 14)
        p.setPen(Qt.PenStyle.NoPen)
        if k > 0.01:  # риска ввімкненого зліва, як у вибраного розділу меню
            p.setBrush(QColor(T["acc"]))
            h = 28 * k
            p.drawRoundedRect(QRectF(1, r.center().y() - h / 2, 3, h), 1.5, 1.5)
        ib = QRectF(18, 18, 40, 40)
        p.setBrush(QColor(T["surf2"]))
        p.drawRoundedRect(ib, 10, 10)
        p.setBrush(qc("acc", int(38 * k)))
        p.drawRoundedRect(ib, 10, 10)
        p.drawPixmap(int(ib.x() + 9), int(ib.y() + 9), icon_pixmap(self.icon_name, T["acc_h"] if k > 0.5 else T["sub"],
                                                                  22))
        # перемикач у правому верхньому куті
        w, h = 38.0, 22.0
        s = QRectF(self.width() - w - 16, 18, w, h)
        p.setBrush(mix(QColor(T["line3"]), QColor(T["mute" if self.idle else "acc"]), self._k))
        p.drawRoundedRect(s, h / 2, h / 2)
        p.setBrush(QColor("#FFFFFF"))
        d = h - 6
        p.drawEllipse(QRectF(s.left() + 3 + (w - d - 6) * self._k, s.top() + 3, d, d))
        p.setPen(mix(QColor(T["sub"]), QColor(T["text"]), max(k, self.hov)))
        f = make_font(15, QFont.Weight.DemiBold)
        p.setFont(f)
        p.drawText(QRectF(18, 66, r.width() - 30, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideRight, int(r.width() - 30)))
        self._paint_desc(p, r)
        p.end()
