"""
OptimaX 7.6 — плитка «Керування пристроями»: MSI Mode, прив'язка переривань до ядра й пріоритет переривань для
відеокарти, мережі, звуку й USB. Раніше MSI Mode жив у «Перевірці збірки»; логіка та сама (pages_tools.BuildCheck,
hardware.set_msi / set_irq / set_irq_prio) — усе через журнал відкату, діє після перезавантаження.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QFrame

import engine as E
import hardware as H
import pages_tools as PT
from i18n import tr
from ui_kit import T, badge, button, clear_layout, dot, hbox, label, section_card, vbox, page_header, scroller


class DevicesPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("tools.t.devices"), tr("dev.sub")))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        note = QFrame()
        note.setObjectName("bannerInfo")
        nv = vbox(note, (18, 12, 18, 12), 3)
        nv.addWidget(label(tr("dev.note_t"), "h3"))
        nv.addWidget(label(tr("dev.note_d"), "desc", wrap=True))
        v.addWidget(note)
        sc, sv = section_card(tr("v79.sh_t"), tr("v79.sh_d"), "chip")
        self.shooter = vbox(margins=(14, 2, 14, 10), spacing=8)
        self.shooter.addWidget(label(tr("hw.detecting"), "muted"))
        sv.addLayout(self.shooter)
        v.addWidget(sc)
        self.ctl = PT.BuildCheck(main, v, parts=("msi",))
        self.ctl.on_devices = self.fill_shooter
        v.addStretch()
        outer.addWidget(scroller(body), 1)

    def fill_shooter(self, devs: list, cpus: list) -> None:
        """7.9: «Переривання для шутерів» — що і на яке ядро переїде саме на цьому процесорі, і одна кнопка."""
        clear_layout(self.shooter)
        s = H.irq_shooter(devs, cpus)
        if s["why"]:
            self.shooter.addWidget(label(tr(f"v79.sh_{s['why']}", n=H.IRQ_SHOOTER_CORES), "desc", wrap=True))
        else:
            self.shooter.addWidget(label(tr(f"v79.sh_{s['kind']}"), "desc", wrap=True))
        core = {c["cpu"]: c for c in cpus}
        todo = [(d, cpu) for d, cpu in s["plan"] if d.get("irq") != [cpu]]
        for d, cpu in s["plan"]:
            done = d.get("irq") == [cpu]
            r = hbox(spacing=10)
            r.addWidget(dot(T["ok" if done else "acc2"], 8), 0, Qt.AlignmentFlag.AlignVCenter)
            r.addWidget(label(d["name"], "rowTitle", wrap=True), 1)
            if d.get("mouse"):
                r.addWidget(badge(tr("irq.mouse"), "muted"))
            r.addWidget(label(tr("irq.cpu", cpu=cpu, core=core[cpu]["core"]), "mono"))
            self.shooter.addLayout(r)
        mine = [(d, None) for d in devs if E.JOURNAL.has("irq:" + d["id"])]
        row = hbox(spacing=10)
        if todo:
            self.btn_shooter = button(tr("v79.sh_apply"), "primary", lambda: self._irq(todo, self.btn_shooter))
            row.addWidget(self.btn_shooter)
        elif s["plan"]:
            row.addWidget(badge(tr("v79.sh_done"), "ok"))
        if mine:
            self.btn_undo = button(tr("v79.sh_undo"), None, lambda: self._irq(mine, self.btn_undo))
            row.addWidget(self.btn_undo)
        row.addWidget(button(tr("v79.sh_test"), "ghost", lambda: self.main.open_hwc("latency")))
        row.addStretch()
        self.shooter.addLayout(row)

    def _irq(self, pairs: list, btn) -> None:
        self.main.run_quick(tr("v79.sh_t"), lambda log, p: H.set_irq_many(pairs, log), busy=btn,
                            ok_msg=tr("irq.changed"), on_done=lambda _r: self.ctl.load_msi())

    def on_show(self):
        self.ctl.on_show()
