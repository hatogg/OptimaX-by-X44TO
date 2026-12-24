"""
OptimaX 7.5 — картка «Готовність до античитів» на сторінці «Готовність до ігор». Логіка — acready.py (лише читання).
"""
from __future__ import annotations

import time

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QWidget

import acready as AC
import features as F
from i18n import tr
from ui_kit import T, label, button, vbox, hbox, dot, badge, clear_layout, section_card, FlowLayout

DOT = {AC.BAD: "bad", AC.WARN: "warn", AC.OK: "ok", AC.INFO: "acc2", AC.UNKNOWN: "mute"}


def item_text(feat: str, need: str, st: str) -> str:
    """«Secure Boot — потрібно ввімкнути. Що зробити: …» лише для того, що заважає або може знадобитися."""
    head = tr(f"ac.need.{need}.{st}" if st in (AC.BAD, AC.WARN, AC.INFO, AC.UNKNOWN) else "ac.need.ok",
              f=tr(f"ac.f.{feat}"))
    return head if st == AC.UNKNOWN else f"{head} {AC.how_to(feat)}"


class AnticheatCard:
    def __init__(self, main, lay):
        self.main = main
        self.res = None
        self.card, v = section_card(tr("ac.title"), tr("ac.sub"), "shield")
        top = hbox(margins=(14, 4, 14, 6), spacing=8)
        self.summary = label(tr("ac.never"), "desc", wrap=True)
        top.addWidget(self.summary, 1)
        self.btn = button(tr("ac.check"), "primary", self.check)
        top.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(top)
        self.box = vbox(spacing=2)
        v.addLayout(self.box)
        self.note = label(tr("ac.checked", d=AC.CHECKED), "desc", wrap=True)
        self.note.setContentsMargins(14, 6, 14, 4)
        v.addWidget(self.note)
        lay.addWidget(self.card)
        last = AC.from_cache(F.CFG["ac_last"])  # стан перераховуємо самі — settings.json не довіряємо
        if last:
            self.show(last)

    def check(self):
        self.main.run_quick(tr("ac.title"), lambda log, p: AC.run_check(log), busy=self.btn, silent=True,
                            on_done=self._done)

    def _done(self, res):
        if isinstance(res, dict) and isinstance(res.get("rows"), list):
            F.CFG["ac_last"] = res
            self.show(res)
        else:  # перевірка не відбулася — кажемо про це, а не мовчимо
            err = res.get("error") if isinstance(res, dict) else "?"
            self.summary.setText(tr("ac.failed", err=str(err)[:160]))
            self.main.toast(tr("ac.failed", err=str(err)[:80]), "warn")

    def show(self, res: dict):
        self.res = res
        ready, bad, unk, inst = AC.summary(res)
        ts = int(res.get("ts") or 0)
        when = time.strftime("%d.%m.%Y %H:%M", time.localtime(ts)) if ts > 0 else "—"
        text = tr("ac.summary", ok=ready, bad=bad, unk=unk, inst=inst, when=when)
        if res.get("admin") is False:
            text += " " + tr("ac.not_admin")
        self.summary.setText(text)
        clear_layout(self.box)
        for r in res["rows"]:
            if r.get("id") in AC.BY_ID:
                self.box.addWidget(self.row(r))

    def row(self, r: dict) -> QFrame:
        fr = QFrame()
        fr.setObjectName("row")
        h = hbox(fr, (14, 10, 14, 10), 12)
        st = r.get("st") if r.get("st") in DOT else AC.UNKNOWN
        h.addWidget(dot(T[DOT[st]], 10), 0, Qt.AlignmentFlag.AlignTop)
        v = vbox(spacing=3)
        th = hbox(spacing=8)
        th.addWidget(label(f"{AC.BY_ID[r['id']]['name']} — {tr('ac.st.' + st)}", "rowTitle", wrap=True), 1)
        if r.get("installed"):
            th.addWidget(badge(tr("ac.installed"), "acc"))
        v.addLayout(th)
        v.addWidget(label(AC.BY_ID[r["id"]]["games"], "desc", wrap=True))
        lines = [item_text(f, n, s) for f, n, s in r.get("items") or []
                 if f in AC.FEATURES and s in (AC.BAD, AC.WARN, AC.INFO, AC.UNKNOWN)]
        if r.get("ours"):
            lines.append(tr("ac.ours"))
        if lines:
            lb = label("\n".join("• " + x for x in lines), "desc", wrap=True)
            lb.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            v.addWidget(lb)
        w = QWidget()
        fl = FlowLayout(w, 8, 6)
        fl.setContentsMargins(0, 4, 0, 0)
        feats = {f for f, _n, s in r.get("items") or [] if s != AC.OK}
        if feats & AC.CORE_ISOLATION:
            b = button(tr("ac.open_sec"), None)
            b.clicked.connect(lambda: self.main.do_fix("settings", AC.SETTINGS_URI))
            fl.addWidget(b)
        if r.get("ours"):
            b = button(tr("ac.open_backup"), None)
            b.clicked.connect(lambda: self.main.go("backup"))
            fl.addWidget(b)
        # джерело — лише з коду OptimaX (AC.BY_ID), не з settings.json
        for i, url in enumerate(AC.BY_ID[r["id"]]["src"]):
            b = button(tr("ac.src", n=i + 1), "ghost")
            b.clicked.connect(lambda _=False, u=url: self.main.do_fix("url", u))
            fl.addWidget(b)
        v.addWidget(w)
        h.addLayout(v, 1)
        return fr
