"""
OptimaX 7.6 — плитка «Готовність до ігор». Логіка — gameready.py (лише читання); встановлення компонентів — winget
(apps.install) з білого списку gameready.PKG; перевірки заліза — рядки «Перевірки збірки» (pages_tools.CheckRow)
з їхніми кнопками «Виправити».
"""
from __future__ import annotations

import time

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QFrame

import features as F
import gameready as GR
import pages_tools as PT
from i18n import tr
from ui_kit import T, label, button, vbox, hbox, dot, badge, style_badge, clear_layout, section_card, page_header, \
    scroller, Ask

KIND = {GR.OK: "ok", GR.WARN: "warn", GR.BAD: "bad", GR.INFO: "acc"}


class GameReadyPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.res = None
        outer = vbox(self)
        top = hbox(spacing=8)
        self.state = badge(tr("grd.never"), "muted")
        top.addWidget(self.state)
        self.btn = button(tr("grd.check"), "primary", self.check)
        top.addWidget(self.btn)
        right = QWidget()
        right.setLayout(top)
        outer.addWidget(page_header(tr("tools.t.gameready"), tr("grd.sub"), right))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        c, cv = section_card(tr("grd.rt"), tr("grd.rt_d"))
        self.rt_box = vbox(spacing=2)
        cv.addLayout(self.rt_box)
        v.addWidget(c)
        c2, cv2 = section_card(tr("grd.hw"), tr("grd.hw_d"))
        self.hw_box = vbox(spacing=2)
        cv2.addLayout(self.hw_box)
        v.addWidget(c2)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        last = GR.cached()
        if last:
            self.show(last)
        else:
            self.rt_box.addWidget(self._muted(tr("grd.never_d")))
        self.fill_checks()

    @staticmethod
    def _muted(text: str):
        lb = label(text, "sub", wrap=True)
        lb.setContentsMargins(14, 6, 14, 8)
        return lb

    def on_show(self):
        self.fill_checks()
        if self.res is None or time.time() - (self.res.get("ts") or 0) > 3600:
            self.check()

    def check(self):
        self.btn.setEnabled(False)
        self.main.run_quick(tr("tools.t.gameready"), lambda log, p: GR.run_check(log, self.main.checks or []),
                            busy=self.btn, silent=True, on_done=self._done)

    def _done(self, res):
        self.btn.setEnabled(True)
        if isinstance(res, dict) and isinstance(res.get("rows"), list):
            F.CFG["gameready_last"] = res
            self.show(GR.from_cache(res))
            self.fill_checks()
        else:
            err = res.get("error") if isinstance(res, dict) else "?"
            style_badge(self.state, tr("grd.failed"), "warn")
            self.main.toast(tr("grd.failed") + f": {str(err)[:80]}", "warn")

    def show(self, res: dict):
        self.res = res
        clear_layout(self.rt_box)
        for r in res["rows"]:
            self.rt_box.addWidget(self._row(r))
        n = GR.issues_count(res) or 0
        style_badge(self.state, tr("tools.s.issues", n=n) if n else tr("tools.s.ready"), "warn" if n else "ok")

    def _row(self, r: dict) -> QFrame:
        f = QFrame()
        f.setObjectName("row")
        h = hbox(f, (14, 10, 14, 10), 12)
        h.addWidget(dot(T[KIND.get(r["st"], "sub")], 10), 0, Qt.AlignmentFlag.AlignTop)
        v = vbox(spacing=2)
        title = tr(f"grd.r.{r['id']}")
        if r.get("value") and r["st"] == GR.OK:
            title += f" · {r['value']}"
        v.addWidget(label(title, "rowTitle"))
        v.addWidget(label(tr(f"grd.r.{r['id']}.{r['st']}", v=r.get("value") or ""), "desc", wrap=True))
        h.addLayout(v, 1)
        fix = r.get("fix")
        if fix:
            kind, val = fix
            b = button(tr("grd.install") if kind == "winget" else tr("fix.settings") if kind == "settings"
                       else tr("grd.open"))
            b.clicked.connect(lambda _=False, k=kind, x=val, bb=b, rid=r["id"]: self.fix(k, x, bb, rid))
            h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        return f

    def fix(self, kind: str, val: str, btn, rid: str):
        if kind != "winget":
            self.main.do_fix(kind, val, btn)
            return
        if val not in GR.PKG.values():  # лише пакети з білого списку
            return
        name = tr(f"grd.r.{rid}")
        if not Ask.ask(self, name, tr("grd.install_q", name=name), tr("grd.install")):
            return
        import apps as A
        self.main.run_quick(name, lambda log, p: A.install([(val, name)], log, p), busy=btn,
                            on_done=lambda _r: self.check())

    def fill_checks(self):
        clear_layout(self.hw_box)
        rows = GR.game_checks(self.main.checks or [])
        for c in sorted(rows, key=lambda c: {"warn": 0, "info": 1, "ok": 2}.get(c["level"], 3)):
            self.hw_box.addWidget(PT.CheckRow(c, self.main))
        if not rows:
            self.hw_box.addWidget(self._muted(tr("hw.detecting")))
