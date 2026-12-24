"""
OptimaX — паспорт відеокарт у розділі «Відеокарта» Hardware Center, як у GPU-Z.

Зверху — вибір адаптера (якщо їх кілька: вбудована з монітором + майнінгова, ноутбук з Optimus), далі сітка груп
«Пристрій / Шина / Пам'ять / Частоти й датчики / Графічні API» моноширинним шрифтом і висновки (лінія PCIe нижче
максимуму, Resizable BAR, звідки датчики). Частоти, температура, завантаження й поточна лінія PCIe карти NVIDIA
оновлюються раз на 2 с у фоновому потоці, поки розділ на екрані. Невідоме — «—», а не здогадка.
Дані — gpuz.collect у фоновому потоці; «Копіювати звіт» кладе текст у буфер.
"""
from __future__ import annotations

import collections

from PyQt6.QtCore import QEvent, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QGuiApplication, QPainter
from PyQt6.QtWidgets import QFrame, QGridLayout, QWidget

import engine as E
import gpuz as GZ
import pages_sensors as PS
import sensors as S
from i18n import tr
from ui_kit import MONO_CSS, T, button, clear_layout, dot, hbox, label, make_font, Segmented, vbox

LEVEL_COLOR = {"ok": "ok", "warn": "warn", "info": "sub"}
LIVE_MS = 2000


HIST = 60  # замірів на графіку (2 хв при оновленні раз на 2 с)


class GpuHero(QWidget):
    """7.7: живі показники карти шкалами — температура, завантаження, частоти ядра й пам'яті (частка від максимуму
    карти), праворуч споживання, вентилятор, відеопам'ять і лінія PCIe смугами, унизу графік за 2 хвилини."""
    H = 214

    def __init__(self):
        super().__init__()
        self.a, self.lv = {}, {}
        self.temp, self.load = collections.deque(maxlen=HIST), collections.deque(maxlen=HIST)
        self.setFixedHeight(self.H)
        self.setAccessibleName(tr("gz.g.sensors"))

    def reset(self) -> None:
        self.temp.clear()
        self.load.clear()

    def set(self, a: dict, lv: dict) -> None:
        self.a, self.lv = a or {}, lv or {}
        self.temp.append(self.lv.get("temp"))
        self.load.append(self.lv.get("util"))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a, lv = self.a, self.lv
        w = self.width()
        lim = float(S.DEFAULT_LIMITS["gpu"])
        right_w = max(230.0, w * 0.32)
        gw = (w - right_w - 24) / 4
        gs = max(84.0, min(124.0, gw - 10))
        top = 4.0

        def frac(v, hi):
            return max(0.0, min(1.0, v / hi)) if v is not None and hi else 0.0
        t = lv.get("temp")
        gauges = [(PS.temp_frac(t, lim), QColor(T[PS.temp_key(t, lim)]), PS.num(t, "c"), "°C", tr("sn.r.temp")),
                  (frac(lv.get("util"), 100), QColor(T[PS.LOAD_KEY]), PS.num(lv.get("util"), "pct"), "%",
                   tr("sn.r.load")),
                  (frac(lv.get("clock"), a.get("max_clock")), QColor(T["acc2"]), PS.num(lv.get("clock"), "mhz"),
                   S.unit_text("mhz"), tr("sn.r.core_clock")),
                  (frac(lv.get("mem_clock"), a.get("max_mem_clock")), QColor(T["acc2"]),
                   PS.num(lv.get("mem_clock"), "mhz"), S.unit_text("mhz"), tr("sn.r.mem_clock"))]
        for i, (f, col, val, unit, cap) in enumerate(gauges):
            box = QRectF(i * gw + (gw - gs) / 2, top, gs, gs + 30)
            PS.draw_gauge(p, box, f, col, val, unit, cap)
        # праворуч: споживання, вентилятор, відеопам'ять, лінія PCIe
        x = w - right_w
        y = top + 2
        rows = [(tr("sn.r.power"), f"{PS.num(lv.get('power'), 'w')} {S.unit_text('w')}" if lv.get("power") is not None
                 else "—", None),
                (tr("sn.r.fan"), f"{lv['fan']} %" if lv.get("fan") is not None else "—", None)]
        vt = lv.get("vram_total") or a.get("vram_mb")
        if lv.get("vram_used") is not None and vt:
            rows.append((tr("sn.r.vram"), f"{lv['vram_used']} / {vt} {S.unit_text('mb')}", lv["vram_used"] / vt))
        lk = GZ.current_link(a, lv)
        cur, mx = GZ.fmt_link(lk.get("cs"), lk.get("cw")), GZ.fmt_link(lk.get("ms"), lk.get("mw"))
        if cur:
            # пропускна здатність лінії: GT/s покоління × ширина (1.1 x16 = 40, 4.0 x16 = 256)
            bw = lambda s, n: float(GZ.PCIE_GT.get(GZ._int(s), 0)) * (GZ._int(n) or 0)  # noqa: E731
            rows.append((tr("gz.bus_cur"), cur, bw(lk.get("cs"), lk.get("cw")) / bw(lk.get("ms"), lk.get("mw"))
                         if bw(lk.get("ms"), lk.get("mw")) else None))
            if mx and mx != cur:
                rows.append((tr("gz.bus_max"), mx, None))
        for name, val, f in rows:
            p.setFont(make_font(13, mono=True))
            vw = p.fontMetrics().horizontalAdvance(val) + 4
            p.setPen(QColor(T["text"]))
            p.drawText(QRectF(w - vw, y, vw, 20), PS.AL_R, val)
            p.setFont(make_font(12))
            p.setPen(QColor(T["mute"]))
            p.drawText(QRectF(x, y, right_w - vw - 8, 20), PS.AL_L,
                       p.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, int(right_w - vw - 8)))
            y += 21
            if f is not None:
                PS.draw_bar(p, QRectF(x, y, right_w, 4), f, QColor(T["bad" if f >= 0.95 else "warn" if f >= 0.85
                                                                     else "acc2"]))
                y += 9
            y += 4
        # графік за 2 хвилини
        sp = QRectF(0, self.H - 56, w, 36)
        tcol = QColor(T[PS.temp_key(t, lim)])
        PS.draw_spark(p, sp, [(self.load, QColor(T[PS.LOAD_KEY]), 0.0, 100.0, True),
                              (self.temp, tcol, PS.TEMP_LO, lim + 10, False)], HIST)
        PS.legend(p, 0, self.H - 17, [(tr("sn.r.temp"), tcol), (tr("sn.r.load"), QColor(T[PS.LOAD_KEY]))])
        p.setPen(QColor(T["mute"]))
        p.setFont(make_font(11))
        p.drawText(QRectF(w - 140, self.H - 17, 140, 15), PS.AL_R, tr("sn.span"))


class GpuzPanel(QWidget):
    """page — HwCenterPage (run_bg, main.hw)."""

    def __init__(self, page):
        super().__init__()
        self.page, self.data, self.cur, self.busy, self.live_busy = page, None, 0, False, False
        self.lives, self.values, self.notes, self._watching = {}, {}, None, None
        v = vbox(self, spacing=12)
        bar = hbox(spacing=8)
        self.picker_row = hbox(spacing=8)
        bar.addLayout(self.picker_row)
        bar.addStretch()
        self.btn_refresh = button(tr("gz.refresh"), None, self.load)
        bar.addWidget(self.btn_refresh)
        self.btn_probe = button(tr("gz.probe"), None, self.probe)
        bar.addWidget(self.btn_probe)
        self.btn_copy = button(tr("di.copy"), None, self.copy)
        bar.addWidget(self.btn_copy)
        v.addLayout(bar)
        self.body = QFrame()
        self.body.setObjectName("card")
        bv = vbox(self.body, (20, 18, 20, 16), 12)
        self.title = label(tr("gz.loading"), "h1", wrap=True)
        bv.addWidget(self.title)
        self.sub = label("", "muted", wrap=True)
        bv.addWidget(self.sub)
        self.hero = GpuHero()  # 7.7: живі показники шкалами (лише коли карта їх віддає — NVIDIA)
        self.hero.hide()
        bv.addWidget(self.hero)
        self.grid = QGridLayout()  # 7.7: групи паспорта — картками по дві в ряд
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        bv.addLayout(self.grid)
        self.find_box = vbox(spacing=6)
        bv.addLayout(self.find_box)
        v.addWidget(self.body)
        self.timer = QTimer(self)
        self.timer.setInterval(LIVE_MS)
        self.timer.timeout.connect(self._tick)

    # ── дані ──
    def load(self) -> None:
        if self.busy:
            return
        self.busy = True
        self.btn_refresh.setEnabled(False)
        hw = self.page.main.hw or {}
        self.page.run_bg(lambda log, p: GZ.collect(hw), self.fill)

    def fill(self, d) -> None:
        self.busy = False
        self.btn_refresh.setEnabled(True)
        if not isinstance(d, dict) or "error" in d:  # помилка Worker — не дані
            self.title.setText(tr("gz.failed"))
            self.sub.setText(str((d or {}).get("error") or "") if isinstance(d, dict) else "")
            self.sub.setVisible(bool(self.sub.text()))
            return
        first = self.data is None
        self.data, self.lives = d, {}
        ads = d.get("adapters") or []
        if first:  # 7.7: спершу — дискретна карта (на ПК з майнінговою — вона, а не вбудована з монітором)
            self.cur = next((i for i, a in enumerate(ads) if a.get("kind") != "igpu"), 0)
        self.cur = min(self.cur, max(0, len(ads) - 1))
        clear_layout(self.picker_row)
        if len(ads) > 1:
            seg = Segmented([a.get("name") or "?" for a in ads])
            seg.select(self.cur)
            seg.changed.connect(self._pick)
            self.picker_row.addWidget(seg)
        self.show_adapter()
        self._sync_timer()
        self._tick()

    def adapter(self) -> dict:
        ads = (self.data or {}).get("adapters") or []
        return ads[self.cur] if ads else {}

    def _pick(self, i: int) -> None:
        self.cur = i
        self.show_adapter()
        self._tick()

    # ── вигляд ──
    def show_adapter(self) -> None:
        a = self.adapter()
        clear_layout(self.grid)
        clear_layout(self.find_box)
        self.values, self.notes = {}, None
        if not a:
            self.title.setText(tr("gz.none"))
            self.sub.hide()
            return
        lv = self.lives.get(self.cur) or {}
        self.title.setText(a.get("name") or "?")
        self.sub.setText(" · ".join(x for x in (a.get("vendor"), GZ.role_text(a)) if x))
        self.sub.setVisible(bool(self.sub.text()))
        self.hero.reset()
        self.hero.setVisible(bool(lv))
        if lv:
            self.hero.set(a, lv)
        live_ok = not E.IS_WIN or a.get("nv_index") is not None
        groups = [(gk, fn(a, lv)) for gk, fn in GZ.GROUPS]
        # 7.7: група, де нічого не відомо й живих показників не буде (вбудована графіка), — не показуємо рядки «—»
        # 7.9: і окремий рядок теж: тип відеопам'яті чи дата драйвера, яких Windows не дає, — не вічне «—»
        groups = [(gk, [(k, v) for k, v in rows if v not in (None, "") or (live_ok and k in GZ.LIVE_KEYS)])
                  for gk, rows in groups]
        groups = [(gk, rows) for gk, rows in groups if rows]
        for i, (gk, rows) in enumerate(groups):
            box = QFrame()
            box.setObjectName("tile2")
            bv = vbox(box, (16, 12, 16, 12), 6)
            bv.addWidget(label(tr(gk), "h3"))
            for key, val in rows:
                row = hbox(spacing=12)
                name = label(tr(key), "muted")
                row.addWidget(name, 0, Qt.AlignmentFlag.AlignTop)
                lb = label(self._val(val), wrap=True)
                lb.setStyleSheet(f"{MONO_CSS} font-size: 13px;")
                lb.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
                lb.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                self.values[key] = lb
                row.addWidget(lb, 1)
                bv.addLayout(row)
            bv.addStretch()
            self.grid.addWidget(box, i // 2, i % 2)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self._findings(a, lv)

    @staticmethod
    def _val(v) -> str:
        return str(v) if v not in (None, "") else "—"

    def _findings(self, a: dict, lv: dict) -> None:
        notes = GZ.findings(a, lv)
        if notes == self.notes:
            return
        self.notes = notes
        clear_layout(self.find_box)
        for lvl, text in notes:
            row = hbox(spacing=8)
            row.addWidget(dot(T[LEVEL_COLOR.get(lvl, "sub")]), 0, Qt.AlignmentFlag.AlignTop)
            row.addWidget(label(text, "desc", wrap=True), 1)
            self.find_box.addLayout(row)

    # ── живі показники ──
    def _active(self) -> bool:
        return bool(self.data) and self.isVisible() and not self.window().isMinimized()

    def _sync_timer(self) -> None:
        """7.2: таймер іде лише поки розділ на екрані — інший розділ, трей чи згорнуте вікно його зупиняють."""
        if self._active():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, e):
        super().showEvent(e)
        win = self.window()
        if win is not self and self._watching is not win:
            win.installEventFilter(self)  # згортання вікна не ховає дочірні віджети — стежимо за станом вікна
            self._watching = win
        self._sync_timer()
        self._tick()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def eventFilter(self, obj, e):
        if obj is self._watching and e.type() == QEvent.Type.WindowStateChange:
            self._sync_timer()
            if self.timer.isActive():
                self._tick()
        return super().eventFilter(obj, e)

    def _tick(self) -> None:
        if self.live_busy or not self._active():
            if not self._active():
                self.timer.stop()  # запасний шлях: якщо подію згортання пропустили
            return
        a, i = self.adapter(), self.cur
        if not a or (E.IS_WIN and a.get("nv_index") is None):
            return
        self.live_busy = True
        self.page.run_bg(lambda log, p: GZ.live(a), lambda lv, i=i: self._live_done(i, lv))

    def _live_done(self, i: int, lv) -> None:
        self.live_busy = False
        if not isinstance(lv, dict) or "error" in lv or not lv:
            return
        self.lives[i] = lv
        if i != self.cur:
            return
        a = self.adapter()
        self.hero.setVisible(True)
        self.hero.set(a, lv)
        for gk, fn in GZ.GROUPS:
            for key, val in fn(a, lv):
                lb = self.values.get(key)
                if lb is not None and key in GZ.LIVE_KEYS:
                    lb.setText(self._val(val))
        self._findings(a, lv)

    # ── дії ──
    def probe(self) -> None:
        """Перевірка DirectX / Vulkan — та сама, що в «Майнінгу» й GPU-тесті (окремий процес gpuinfo.probe)."""
        import gpuinfo as GI
        self.btn_probe.setEnabled(False)
        self.btn_probe.setText(tr("gz.probing"))

        def done(_res):
            self.btn_probe.setEnabled(True)
            self.btn_probe.setText(tr("gz.probe"))
            self.load()
        self.page.run_bg(lambda log, p: GI.probe(force=True), done)

    def copy(self) -> None:
        if not self.data:
            return
        QGuiApplication.clipboard().setText(GZ.report_text(self.data, self.lives))
        self.btn_copy.setText(tr("di.copied"))
        QTimer.singleShot(1800, lambda: self.btn_copy.setText(tr("di.copy")))

    def closeEvent(self, e):
        self.timer.stop()
        super().closeEvent(e)
