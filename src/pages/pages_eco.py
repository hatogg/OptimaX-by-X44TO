"""
OptimaX 7.6 — сторінка «Еко»: один перемикач «Еко» / «Продуктивність» для роботи від зарядної станції чи ДБЖ,
налаштування того, що робить Еко, і швидке перемикання (ярлики, гаряча клавіша, автоматично від батареї).
Логіка — в ecomode.py; тут лише інтерфейс.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QSpinBox

import ecomode as ECO
import features as F
import hotkeys as HK
import power as PW
from i18n import tr
from game_ui import HeroCard, keycaps
from ui_kit import (label, button, card, card_head, vbox, hbox, badge, style_badge, scroller, page_header, section_card,
                    Switch)


def _switch_row(text: str, on: bool, cb, desc: str = None):
    r = hbox(margins=(14, 4, 14, 4), spacing=12)
    sw = Switch()
    sw.set_quiet(bool(on))
    sw.clicked.connect(cb)
    r.addWidget(sw, 0, Qt.AlignmentFlag.AlignTop)
    tv = vbox(spacing=2)
    tv.addWidget(label(text, "rowTitle"))
    if desc:
        tv.addWidget(label(desc, "desc", wrap=True))
    r.addLayout(tv, 1)
    return r, sw


def _spin(lo: int, hi: int, value: int, step: int = 5) -> QSpinBox:
    sp = QSpinBox()
    sp.setRange(lo, hi)
    sp.setSingleStep(step)
    sp.setSuffix(" %")
    sp.setValue(int(value))
    return sp


class EcoPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self._links = None  # ярлики вже створено (задача планувальника є)
        outer = vbox(self)
        outer.addWidget(page_header(tr("eco.title"), tr("eco.sub")))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)

        # стан і головна кнопка
        top = self.hero = HeroCard()
        tv = vbox(top, (24, 20, 24, 20), 10)
        th = hbox(spacing=10)
        self.state_t = label("", "h1")
        th.addWidget(self.state_t)
        self.state_b = badge("")
        th.addWidget(self.state_b, 0, Qt.AlignmentFlag.AlignVCenter)
        th.addStretch()
        tv.addLayout(th)
        self.state_d = label("", "sub", wrap=True)
        tv.addWidget(self.state_d)
        self.does = label("", "desc", wrap=True)
        tv.addWidget(self.does)
        bh = hbox(spacing=10)
        self.btn = button("", "primary", self.toggle)
        self.btn.setMinimumWidth(240)
        bh.addWidget(self.btn)
        bh.addStretch()
        tv.addLayout(bh)
        v.addWidget(top)

        # що робить Еко
        s = ECO.settings()
        sc, sv = section_card(tr("eco.set_t"), tr("eco.set_d"), "sliders")
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        r.addWidget(label(tr("eco.cpu_max"), "rowTitle"), 1)
        self.sp_cpu = _spin(ECO.CPU_MIN, ECO.CPU_MAX, s["cpu_max"])
        self.sp_cpu.valueChanged.connect(lambda x: self._save(cpu_max=int(x)))
        r.addWidget(self.sp_cpu)
        sv.addLayout(r)
        row, self.sw_turbo = _switch_row(tr("eco.turbo"), s["turbo_off"], lambda on: self._save(turbo_off=on),
                                         tr("eco.turbo_d"))
        sv.addLayout(row)
        row, self.sw_gpu = _switch_row(tr("eco.gpu"), s["gpu_limit"], lambda on: self._save(gpu_limit=on),
                                       tr("eco.gpu_d"))
        self.sp_gpu = _spin(ECO.GPU_MIN, ECO.GPU_MAX, s["gpu_pct"])
        self.sp_gpu.valueChanged.connect(lambda x: self._save(gpu_pct=int(x)))
        row.addWidget(self.sp_gpu, 0, Qt.AlignmentFlag.AlignTop)
        sv.addLayout(row)
        row, self.sw_bg = _switch_row(tr("eco.bg"), s["pause_bg"], lambda on: self._save(pause_bg=on),
                                      tr("eco.bg_d"))
        sv.addLayout(row)
        row, self.sw_hz = _switch_row(tr("eco.hz60"), s["hz60"], lambda on: self._save(hz60=on), tr("eco.hz60_d"))
        sv.addLayout(row)
        self.next_note = label(tr("eco.next"), "warnNote", wrap=True)
        self.next_note.setContentsMargins(14, 4, 14, 8)
        sv.addWidget(self.next_note)
        v.addWidget(sc)

        # швидке перемикання
        qc, qv = section_card(tr("eco.quick_t"), tr("eco.quick_d"), "bolt")
        kr = hbox(margins=(14, 4, 14, 4), spacing=12)
        kr.addWidget(keycaps(tuple(HK.label("eco").split("+"))))
        self.hk_note = label("", "desc", wrap=True)
        kr.addWidget(self.hk_note, 1)
        qv.addLayout(kr)
        lr = hbox(margins=(14, 6, 14, 4), spacing=10)
        self.btn_lnk = button(tr("eco.lnk_make"), None, self.make_links)
        lr.addWidget(self.btn_lnk)
        self.btn_unlnk = button(tr("eco.lnk_remove"), "ghost", self.remove_links)
        lr.addWidget(self.btn_unlnk)
        lr.addStretch()
        qv.addLayout(lr)
        self.lnk_note = label(tr("eco.lnk_d"), "desc", wrap=True)
        self.lnk_note.setContentsMargins(14, 2, 14, 6)
        qv.addWidget(self.lnk_note)
        row, self.sw_auto = _switch_row(tr("eco.auto"), s["auto"], self.set_auto, tr("eco.auto_d"))
        qv.addLayout(row)
        self.src_note = label("", "desc", wrap=True)
        self.src_note.setContentsMargins(14, 2, 14, 8)
        qv.addWidget(self.src_note)
        v.addWidget(qc)

        tip = card()
        tpv = vbox(tip, (22, 14, 22, 14), 6)
        tpv.addLayout(card_head(tr("eco.tip_t"), tr("eco.tip_d"), "leaf"))
        v.addWidget(tip)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.sync()

    # ── дії ──
    def toggle(self):
        self.main.set_eco(not F.eco_active())

    def _save(self, **kw):
        ECO.save(F.CFG, **kw)
        self.sync()

    def set_auto(self, on: bool):
        ECO.save(F.CFG, auto=bool(on))
        self.main.eco_auto.last = None
        self.main.toast(tr("eco.auto_on") if on else tr("eco.auto_off"))
        self.sync()

    def make_links(self):
        self.main.run_quick(tr("eco.lnk_make"), lambda log, p: {"ok": ECO.create_shortcuts(log)}, busy=self.btn_lnk,
                            ok_msg=tr("eco.lnk_done"), on_done=self._links_done)

    def remove_links(self):
        self.main.run_quick(tr("eco.lnk_remove"), lambda log, p: {"ok": ECO.remove_shortcuts(log)},
                            busy=self.btn_unlnk, ok_msg=tr("eco.lnk_removed"), on_done=self._links_done)

    def _links_done(self, _res):
        self._links = None
        self.sync()

    # ── стан ──
    def on_show(self):
        self.sync()

    def sync(self):
        on = F.eco_active()
        st = ECO.state()
        self.hero.set_on(on)
        self.state_t.setText(tr("eco.state_on") if on else tr("eco.state_off"))
        style_badge(self.state_b, tr("eco.b_auto") if on and st.get("auto") else tr("eco.b_on") if on
                    else tr("eco.b_off"), "ok" if on else "muted")
        self.state_d.setText(tr("eco.state_on_d") if on else tr("eco.state_off_d"))
        lines = [tr(k, **kw) for k, kw in ECO.summary()]
        g = st.get("gpu") if isinstance(st.get("gpu"), dict) else {}
        if on and g.get("set") is not None:
            lines.append(tr("eco.gpu_now", prev=g.get("prev"), new=g.get("set"),
                            unit=ECO.unit_text(g.get("unit"))))
        self.does.setText("· " + "\n· ".join(lines))
        self.btn.setText(tr("eco.btn_off") if on else tr("eco.btn_on"))
        self.btn.setEnabled(not getattr(self.main, "_eco_busy", False))
        self.next_note.setVisible(on)
        self.sp_gpu.setEnabled(self.sw_gpu.isChecked())
        self.hk_note.setText(tr("eco.hk") if F.CFG["hotkeys"] else tr("eco.hk_off"))
        if self._links is None:  # schtasks /Query — один раз, а не при кожному показі сторінки
            # 7.8 (аудит): у фоні — до 10 с у потоці вікна на слабкому ПК; поки що «ярликів немає»
            self._links = False

            def got(r):
                self._links = bool(r) if not isinstance(r, dict) else False
                self.sync()
            self.main.run_quick("eco", lambda log, p: bool(ECO.shortcuts_exist()), silent=True, on_done=got)
        exists = self._links
        self.btn_unlnk.setVisible(bool(exists))
        self.btn_lnk.setText(tr("eco.lnk_again") if exists else tr("eco.lnk_make"))
        ps = PW.status()
        src = tr("eco.src_dc", pct=ps["pct"] if ps["pct"] is not None else "—") if not ps["ac"] else tr("eco.src_ac")
        self.src_note.setText(src + " " + (tr("eco.src_bat") if ps["battery"] else tr("eco.src_nobat")))
