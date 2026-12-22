"""
OptimaX 7.6 — плитка «Що обмежує FPS» (bottleneck.py): вимір під час гри, висновок і що з ним робити, розклад ядер.
"""
from __future__ import annotations

import time

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget

import bottleneck as BN
import features as F
from i18n import tr
from game_ui import HeroCard
from ui_kit import label, button, vbox, hbox, badge, style_badge, clear_layout, section_card, page_header, scroller, \
    Segmented

TONE = {"gpu": "ok", "cpu": "warn", "cap": "acc", "mixed": "muted", "idle": "muted"}


class BottleneckPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("tools.t.bottleneck"), tr("bn.sub")))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)

        c = HeroCard()
        cv = vbox(c, (24, 20, 24, 20), 10)
        head = hbox(spacing=10)
        self.title = label(tr("bn.never_t"), "h1")
        head.addWidget(self.title, 1)
        self.state = badge(tr("bn.never"), "muted")
        head.addWidget(self.state, 0, Qt.AlignmentFlag.AlignTop)
        cv.addLayout(head)
        self.desc = label(tr("bn.never_d"), "sub", wrap=True)
        cv.addWidget(self.desc)
        self.nums = label("", "mono")
        self.nums.hide()  # до першого заміру цифр немає
        cv.addWidget(self.nums)
        row = hbox(spacing=10)
        row.addWidget(label(tr("bn.dur"), "desc"))
        self.dur = Segmented([tr("u.sec_n", n=20), tr("u.sec_n", n=60)])
        row.addWidget(self.dur)
        row.addStretch()
        self.btn = button(tr("bn.start"), "primary", self.start)
        row.addWidget(self.btn)
        cv.addLayout(row)
        cv.addWidget(label(tr("bn.how"), "desc", wrap=True))
        v.addWidget(c)

        tc, tv = section_card(tr("bn.advice"), tr("bn.advice_d"), "wand")
        self.adv = vbox(spacing=4)
        self.adv.setContentsMargins(14, 4, 14, 10)
        tv.addLayout(self.adv)
        v.addWidget(tc)

        kc, kv = section_card(tr("bn.cores"), tr("bn.cores_d"), "cores")
        self.cores = vbox(spacing=4)
        self.cores.setContentsMargins(14, 4, 14, 10)
        kv.addLayout(self.cores)
        v.addWidget(kc)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        last = BN.from_cache(F.CFG["bottleneck_last"])
        if last:
            self.show(last)
        else:
            self._advice(None)
        self.set_hw(main.hw)

    def on_show(self):
        self.set_hw(self.main.hw)

    def set_hw(self, hw):
        clear_layout(self.cores)
        if not isinstance(hw, dict) or not hw.get("cpu"):
            self.cores.addWidget(label(tr("hw.detecting"), "muted"))
            return
        t = BN.topology(hw)
        self.cores.addWidget(label(hw.get("cpu", ""), "rowTitle"))
        line = tr("bn.topo_h", p=t["p"], e=t["e"], t=t["threads"]) if t["hybrid"] else \
            tr("bn.topo", p=t["p"], t=t["threads"])
        self.cores.addWidget(label(line, "desc", wrap=True))
        key = "bn.sched.x3d" if t["x3d_dual"] else "bn.sched.hybrid" if t["hybrid"] else "bn.sched.plain"
        self.cores.addWidget(label(tr(key), "desc", wrap=True))

    def start(self):
        secs = 60 if self.dur.btns[1].isChecked() else 20
        self.main.run_quick(tr("tools.t.bottleneck"),
                            lambda log, p: BN.measure(self.main.hw or {}, log, p, seconds=secs),
                            busy=self.btn, silent=True, on_done=self._done)

    def _done(self, res):
        if isinstance(res, dict) and res.get("verdict") in BN.VERDICTS:
            F.CFG["bottleneck_last"] = res
            self.show(BN.from_cache(res))
            self.main.toast(tr(f"bn.v.{res['verdict']}.t"))
        else:
            no_gpu = isinstance(res, dict) and res.get("error") == "no_gpu"
            style_badge(self.state, tr("bn.no_gpu_badge" if no_gpu else "bn.failed"), "warn")

    def show(self, r: dict):
        vd = r["verdict"]
        self.title.setText(tr(f"bn.v.{vd}.t"))
        self.desc.setText(tr(f"bn.v.{vd}.d"))
        style_badge(self.state, tr(f"bn.v.{vd}.short"), TONE.get(vd, "muted"))
        when = time.strftime("%d.%m %H:%M", time.localtime(r.get("ts") or 0)) if r.get("ts") else ""
        self.nums.setText(tr("bn.nums", gpu=r.get("gpu", 0), core=r.get("core", 0), cpu=r.get("cpu", 0),
                             n=r.get("n", 0)) + (f"  ·  {when}" if when else ""))
        self.nums.show()
        self._advice(vd)

    def _advice(self, vd):
        clear_layout(self.adv)
        keys = {"gpu": (1, 2, 3, 4), "cpu": (1, 2, 3, 4, 5), "cap": (1, 2, 3), "mixed": (1, 2), "idle": (1,)}
        if vd is None:
            self.adv.addWidget(label(tr("bn.adv.none"), "sub", wrap=True))
            return
        for i in keys.get(vd, ()):
            row = hbox(spacing=8)
            row.addWidget(label("•", "sub"), 0, Qt.AlignmentFlag.AlignTop)
            row.addWidget(label(tr(f"bn.adv.{vd}.{i}"), "desc", wrap=True), 1)
            self.adv.addLayout(row)
        if vd == "cpu":
            b = button(tr("bn.go_ready"), "ghost", lambda: self.main.go("gameready"))
            self.adv.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
