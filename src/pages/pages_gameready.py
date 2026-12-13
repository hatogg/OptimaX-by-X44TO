"""
OptimaX 7.6 — плитка «Готовність до ігор». Логіка — gameready.py (лише читання); встановлення компонентів — winget
(apps.install) з білого списку gameready.PKG; перевірки заліза — рядки «Перевірки збірки» (pages_tools.CheckRow)
з їхніми кнопками «Виправити».
"""
from __future__ import annotations

import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QWidget, QFrame, QDialog

import features as F
import engine as E
import gamepresets as GP
import gameready as GR
import pages_tools as PT
from i18n import tr
from ui_kit import T, label, button, vbox, hbox, dot, badge, style_badge, clear_layout, section_card, page_header, \
    scroller, Ask, dark_titlebar, fade_in_window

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
        # 7.8: частота екранів — нижча за максимальну при поточній роздільності (display.py)
        c4, cv4 = section_card(tr("v78g.hz_card"), tr("v78g.hz_card_d"))
        self.hz_box = vbox(spacing=2)
        cv4.addLayout(self.hz_box)
        v.addWidget(c4)
        # 7.7: пресети налаштувань ігор для слабкого ПК (gamepresets)
        c3, cv3 = section_card(tr("gp.card"), tr("gp.card_d"))
        self.gp_box = vbox(spacing=2)
        cv3.addLayout(self.gp_box)
        v.addWidget(c3)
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
        self.scan_presets()
        self.scan_displays()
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

    # ── 7.7: пресети ігор ──
    def scan_presets(self):
        """Пошук файлів налаштувань і що в них ще не на мінімумі — у фоні (диск, реєстр)."""
        self.main.run_quick("presets", lambda log, p: [(gid, fs, GP.pending(gid, fs)) for gid, fs in GP.available()],
                            silent=True, on_done=self.fill_presets)

    def fill_presets(self, res):
        clear_layout(self.gp_box)
        if not isinstance(res, list):
            return
        if not res:
            self.gp_box.addWidget(self._muted(tr("gp.none")))
        for gid, _fs, n in res:
            self.gp_box.addWidget(self._preset_row(gid, n))

    def _preset_row(self, gid: str, n: int) -> QFrame:
        f = QFrame()
        f.setObjectName("row")
        h = hbox(f, (14, 10, 14, 10), 12)
        mine = E.JOURNAL.has(GP.PREFIX + gid)
        h.addWidget(dot(T["ok" if mine or not n else "warn"], 10), 0, Qt.AlignmentFlag.AlignVCenter)
        vv = vbox(spacing=2)
        vv.addWidget(label(tr(f"gp.g.{gid}"), "rowTitle"))
        state = "gp.state_applied" if mine else "gp.state_n" if n else "gp.state_done"
        vv.addWidget(label(tr(state, n=n), "desc"))
        h.addLayout(vv, 1)
        if mine:
            b = button(tr("gp.undo"))
            b.clicked.connect(lambda _=False, g=gid, bb=b: self.undo_preset(g, bb))
            h.addWidget(b)
        elif n:
            b = button(tr("gp.apply"), "primary")
            b.clicked.connect(lambda _=False, g=gid, bb=b: self.apply_preset(g, bb))
            h.addWidget(b)
        return f

    def apply_preset(self, gid: str, btn):
        t = GP.preset_tweak(gid)
        if not Ask.ask(self, t.title, tr("gp.card_d"), tr("gp.apply")):
            return
        hw = self.main.hw or {}
        self.main.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw), busy=btn,
                            on_done=lambda _r: self.scan_presets())

    def undo_preset(self, gid: str, btn):
        self.main.run_quick(tr(f"gp.g.{gid}"), lambda log, p: E.undo_ids([GP.PREFIX + gid], log), busy=btn,
                            on_done=lambda _r: self.scan_presets())

    # ── 7.8: частота екранів ──
    def scan_displays(self):
        import display as D
        self.main.run_quick("display", lambda log, p: D.displays(), silent=True, on_done=self.fill_displays)

    def fill_displays(self, res):
        clear_layout(self.hz_box)
        if not isinstance(res, list) or not res:
            self.hz_box.addWidget(self._muted(tr("v78g.hz_none")))
            return
        import display as D
        for d in res:
            f = QFrame()
            f.setObjectName("row")
            h = hbox(f, (14, 10, 14, 10), 12)
            low = D.hz_lower(d["cur"], d["max"])
            h.addWidget(dot(T["warn" if low else "ok"], 10), 0, Qt.AlignmentFlag.AlignVCenter)
            vv = vbox(spacing=2)
            title = d["label"] + (" · " + tr("v78g.hz_primary") if d["primary"] else "")
            vv.addWidget(label(title, "rowTitle"))
            vv.addWidget(label(tr("v78g.hz_row_low" if low else "v78g.hz_row_ok", cur=d["cur"], max=d["max"]),
                               "desc", wrap=True))
            h.addLayout(vv, 1)
            if low:
                b = button(tr("v78g.hz_raise"), "primary")
                b.clicked.connect(lambda _=False, dev=d["device"], bb=b: self.raise_hz(dev, bb))
                h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            self.hz_box.addWidget(f)

    def raise_hz(self, device: str, btn):
        """Спершу пробно (без реєстру), потім «Залишити?» на KEEP_S секунд: без відповіді чи «Ні» — назад."""
        import display as D

        def tried(r):
            if not (isinstance(r, dict) and r.get("ok")):
                self.main.toast(tr("v78g.hz_try_fail"), "warn")
                self.scan_displays()
                return
            keep = KeepDialog(self, r["old"], r["new"]).exec() == QDialog.DialogCode.Accepted
            job = (lambda log, p: D.keep_pending(log)) if keep else (lambda log, p: D.revert_pending(log))

            def done(rr):
                kept = keep and isinstance(rr, dict) and bool(rr.get("ok"))
                if kept:
                    self.main.toast(tr("v78g.hz_kept_toast", hz=r["new"]))
                elif isinstance(rr, dict) and rr.get("partial"):  # чесно: повернути не вдалося
                    self.main.toast(tr("v78g.hz_back_fail_toast", hz=r["old"]), "bad")
                else:
                    self.main.toast(tr("v78g.hz_back_toast", hz=r["old"]), "warn")
                self.scan_displays()
            self.main.run_quick(tr("v78g.hz_card"), job, silent=True, on_done=done)
        self.main.run_quick(tr("v78g.hz_card"), lambda log, p: D.raise_rate(device, log), busy=btn, silent=True,
                            on_done=tried)


class KeepDialog(QDialog):
    """«Залишити нову частоту?» з відліком: немає відповіді за display.KEEP_S секунд — повертаємо попередню (екран
    міг погаснути на непідтримуваній частоті, і користувач кнопки просто не бачить)."""

    def __init__(self, parent, old: int, new: int):
        super().__init__(parent)
        import display as D
        import engine as E
        self.setWindowTitle(E.APP_TITLE)
        self.setModal(True)
        self.setMinimumWidth(480)
        self.left = D.KEEP_S
        v = vbox(self, (26, 24, 26, 20), 10)
        v.addWidget(label(tr("v78g.hz_keep_t", hz=new), "h2", wrap=True))
        v.addWidget(label(tr("v78g.hz_keep_d", old=old, new=new), "sub", wrap=True))
        v.addSpacing(10)
        h = hbox(spacing=8)
        h.addStretch()
        self.no = button("", None, self.reject)
        h.addWidget(self.no)
        ok = button(tr("v78g.hz_keep_yes"), "primary", self.accept)
        h.addWidget(ok)
        v.addLayout(h)
        self.no.setDefault(True)  # Enter наосліп (екран погас) — повернути, а не залишити
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self._tick()
        self.timer.start(1000)

    def _tick(self):
        if self.left <= 0:
            self.timer.stop()
            self.reject()
            return
        self.no.setText(tr("v78g.hz_keep_no", s=self.left))
        self.left -= 1

    def showEvent(self, e):
        dark_titlebar(self)
        fade_in_window(self)
        super().showEvent(e)
