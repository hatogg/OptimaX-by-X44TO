"""
OptimaX 7.6 — плитка «Керування пристроями»: MSI Mode, прив'язка переривань до ядра й пріоритет переривань для
відеокарти, мережі, звуку й USB. Раніше MSI Mode жив у «Перевірці збірки»; логіка та сама (pages_tools.BuildCheck,
hardware.set_msi / set_irq / set_irq_prio) — усе через журнал відкату, діє після перезавантаження.
"""
from __future__ import annotations

from PyQt6.QtWidgets import QWidget, QFrame

import pages_tools as PT
from i18n import tr
from ui_kit import label, vbox, page_header, scroller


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
        self.ctl = PT.BuildCheck(main, v, parts=("msi",))
        v.addStretch()
        outer.addWidget(scroller(body), 1)

    def on_show(self):
        self.ctl.on_show()
