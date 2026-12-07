"""
OptimaX 7.5.3 — вікно «Прогрів гри» для гри з «Бібліотеки» (логіка — warmup.py).
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QFrame, QScrollArea, QWidget

import engine as E
import features as F
import warmup as WU
from i18n import tr
from ui_kit import label, button, vbox, hbox, Ask, Check, dark_titlebar, fade_in_window

DEFAULT_MAPS = ("de_mirage", "de_dust2", "de_inferno")
NO_SLEEP_ID = "hdd_no_sleep"


def remembered() -> list:
    v = F.CFG["warmup_maps"]
    return [x for x in v if isinstance(x, str) and len(x) < 80] if isinstance(v, list) else []


class WarmupDialog(QDialog):
    """Після exec(): chosen — [назви карт], no_sleep — чи заборонити HDD засинати (через журнал)."""
    WIDTH = 620

    def __init__(self, parent, g: dict, root: str, hw: dict, mem: dict):
        super().__init__(parent)
        self.chosen = []
        self.no_sleep = False
        self.setWindowTitle(tr("wu.title", game=g.get("name", "")))
        self.setModal(True)
        self.setFixedWidth(self.WIDTH)
        v = vbox(self, (26, 22, 26, 20), 10)
        v.addWidget(label(tr("wu.title", game=g.get("name", "")), "h2", wrap=True))
        v.addWidget(label(tr("wu.sub"), "sub", wrap=True))
        hdd = WU.on_hdd(str(g.get("dir") or ""), hw)
        v.addWidget(label(tr("wu.hdd") if hdd else tr("wu.ssd"), "desc", wrap=True))
        self.budget = WU.budget_mb(mem)
        v.addWidget(label(tr("wu.budget", mb=self.budget), "muted", wrap=True))
        self.maps = WU.maps(root)
        keep = set(remembered()) or set(DEFAULT_MAPS)
        self.checks = {}
        box = QWidget()
        lv = vbox(box, (0, 0, 0, 0), 2)
        for m in self.maps:
            row = QFrame()
            row.setObjectName("row")
            h = hbox(row, (12, 6, 12, 6), 10)
            ch = Check()
            ch.setChecked(m["name"] in keep)
            h.addWidget(ch)
            h.addWidget(label(tr("wu.map", name=m["name"], mb=m["mb"]), "desc"), 1)
            lv.addWidget(row)
            self.checks[m["name"]] = ch
        if not self.maps:
            lv.addWidget(label(tr("wu.no_maps"), "desc", wrap=True))
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setWidget(box)
        sc.setFixedHeight(260)
        v.addWidget(sc)
        self.sleep_ch = None
        if hdd and not E.JOURNAL.has(NO_SLEEP_ID):
            h = hbox(spacing=10)
            self.sleep_ch = Check()
            self.sleep_ch.setChecked(True)
            h.addWidget(self.sleep_ch)
            h.addWidget(label(tr("wu.no_sleep"), "desc", wrap=True), 1)
            v.addLayout(h)
        elif hdd:
            v.addWidget(label(tr("wu.no_sleep_on"), "muted", wrap=True))
        v.addSpacing(6)
        h = hbox(spacing=8)
        h.addStretch()
        h.addWidget(button(tr("btn.cancel"), None, self.reject))
        ok = button(tr("wu.go"), "primary", self._go)
        ok.setDefault(True)
        h.addWidget(ok)
        v.addLayout(h)

    def _go(self):
        self.chosen = [n for n, ch in self.checks.items() if ch.isChecked()]
        self.no_sleep = bool(self.sleep_ch and self.sleep_ch.isChecked())
        if not self.chosen and not self.no_sleep:
            Ask.info(self, tr("wu.btn"), tr("wu.nothing"))
            return
        F.CFG["warmup_maps"] = self.chosen
        self.accept()

    def showEvent(self, e):
        dark_titlebar(self)
        super().showEvent(e)
        lay = self.layout()
        if lay is not None and lay.hasHeightForWidth():
            self.setMinimumHeight(lay.totalHeightForWidth(self.WIDTH))
        fade_in_window(self)
