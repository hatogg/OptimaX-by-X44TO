"""
OptimaX 7.6 — керування пристроями (7.9: у розділі «Ігри»): MSI Mode, прив'язка переривань до ядра й
пріоритет переривань для відеокарти, мережі, звуку й USB. Раніше MSI Mode жив у «Перевірці збірки»; логіка та сама
(pages_tools.BuildCheck, hardware.set_msi / set_irq / set_irq_prio) — усе через журнал відкату, діє після перезавантаження.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QFrame

import engine as E
import hardware as H
import pages_tools as PT
from i18n import tr
from ui_kit import T, badge, button, clear_layout, dot, hbox, label, section_card, vbox


class IrqPanel(QWidget):
    """7.9: «Переривання для шутерів» і MSI Mode прямо в розділі «Ігри» (до того — «Інструменти → Пристрої»). Пристрої
    читаємо лише після «Налаштувати»: це запит до Windows, у розділі «Ігри» щоразу він зайвий."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        v = vbox(self, (0, 0, 0, 0), 14)
        sc, sv = section_card(tr("v79.sh_t"), tr("v79.sh_d"), "chip")
        self.shooter = vbox(margins=(14, 2, 14, 10), spacing=8)
        self.btn_open = button(tr("v79.sh_open"), None, self.open)
        self.shooter.addWidget(self.btn_open, 0, Qt.AlignmentFlag.AlignLeft)
        sv.addLayout(self.shooter)
        v.addWidget(sc)
        self.seen = None  # які зміни переривань діяли, коли перелік читали; None — ще не читали
        self.more = QWidget()
        mv = vbox(self.more, (0, 0, 0, 0), 14)
        self.ctl = PT.BuildCheck(main, mv, parts=("msi",))
        self.ctl.on_devices = self.fill_shooter
        note = QFrame()
        note.setObjectName("bannerInfo")
        nv = vbox(note, (18, 12, 18, 12), 3)
        nv.addWidget(label(tr("dev.note_t"), "h3"))
        nv.addWidget(label(tr("dev.note_d"), "desc", wrap=True))
        mv.addWidget(note)
        self.more.hide()
        v.addWidget(self.more)

    def open(self) -> None:
        if self.more.isHidden():
            self.btn_open.setEnabled(False)
            self.btn_open.setText(tr("hw.detecting"))
            self.more.show()
        self.ctl.on_show()

    @staticmethod
    def _mine() -> set:
        return {i for i in E.JOURNAL.newest_first() if i.startswith(("irq:", "msi:"))}

    def sync(self) -> None:
        """7.9: ці зміни відкотили в «Резервних копіях» — перечитати, а не далі казати «вже зроблено»."""
        if self.seen is not None and self.seen != self._mine():
            self.ctl.load_msi()

    def fill_shooter(self, devs: list, cpus: list) -> None:
        """7.9: «Переривання для шутерів» — що і на яке ядро переїде саме на цьому процесорі, і одна кнопка."""
        self.seen = self._mine()
        clear_layout(self.shooter)
        if not cpus:  # 7.9 (аудит): перелік не прочитався — це не «менше 6 ядер»
            self.shooter.addWidget(label(tr("toast.failed", what=tr("v79.sh_t")), "desc", wrap=True))
            self.shooter.addWidget(button(tr("msi.reload"), None, self.ctl.load_msi), 0, Qt.AlignmentFlag.AlignLeft)
            return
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
