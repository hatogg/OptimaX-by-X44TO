"""
OptimaX — нові сторінки: Діагностика («Чому лагає?», тест FPS, звіт), Мережа (DNS, пінг, bufferbloat),
Програми (оновлення та встановлення через winget), а також вкладки «Що займає місце» і «Старі драйвери».
"""
from __future__ import annotations

import ntpath
import os
import subprocess
from datetime import datetime

from PyQt6 import sip
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QWidget, QFrame, QLabel, QGridLayout, QProgressBar, QMenu, QLineEdit, QFileDialog

import apps as A
import engine as E
import features as F
import fpstest as FT
import gpudiag as GD
import monitor as M
import netlab as N
import report as RP
import secfs as SF
import wingetfix as WF
from i18n import tr
from game_ui import GroupHead, HeroCard
from ui_kit import (T, label, button, card,
                     vbox, hbox, badge, style_badge, dot, scroller, page_header, clear_layout,
                    section_card, Switch, Check, Segmented, chip, Ask, RunDialog, LogView, Spark, Worker, LOG, tip_text)

LEVEL_COLOR = {"bad": "bad", "warn": "warn", "info": "acc2", "ok": "ok"}


def page_body(margins=(32, 4, 32, 24), spacing=14):
    body = QWidget()
    return body, vbox(body, margins, spacing)


def log_strip(outer, height: int = 100):
    lw = QWidget()
    lv = vbox(lw, (32, 4, 32, 16), 6)
    lv.addWidget(GroupHead(tr("log.title")))
    lv.addWidget(LogView(height))
    outer.addWidget(lw)


class Busy:
    """Прогрес фонової задачі всередині картки: підпис, смужка і кнопка «Зупинити»."""

    def __init__(self, main, lay, margins=(14, 4, 14, 6)):
        self.main = main
        self.box = QWidget()
        v = vbox(self.box, margins, 6)
        top = hbox(spacing=10)
        self.lbl = label("", "desc", wrap=True)
        top.addWidget(self.lbl, 1)
        self.btn = button(tr("run.stop"), "ghost", self.stop)
        top.addWidget(self.btn)
        v.addLayout(top)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        v.addWidget(self.bar)
        self.box.hide()
        lay.addWidget(self.box)
        self.worker = None

    @property
    def running(self) -> bool:
        return self.worker is not None

    def start(self, job, on_done, text: str) -> bool:
        if self.worker is not None:
            self.main.toast(tr("busy.wait"), "warn")
            return False
        self.lbl.setText(text)
        self.bar.setRange(0, 0)
        self.box.show()
        w = Worker(job)
        self.worker = w
        w.log.connect(LOG.write)
        w.progress.connect(self._progress)
        w.result.connect(lambda res: self._done(res, on_done))
        self.main._workers.add(w)
        w.finished.connect(lambda: self.main._workers.discard(w))
        w.start()
        return True

    def _progress(self, i: int, total: int, text: str):
        if total:
            self.bar.setRange(0, total)
            self.bar.setValue(min(i, total))
        if text:
            self.lbl.setText(text)

    def _done(self, res, cb):
        self.worker = None
        self.box.hide()
        if isinstance(res, dict) and res.get("error"):
            self.main.toast(tr("toast.failed", what=res["error"][:80]), "bad")
        cb(res)

    def stop(self):
        if self.worker is not None:
            self.worker.stop()  # лише ця дія, а не всі фонові
        self.lbl.setText(tr("run.stopping_text"))


def finding_row(main, f: dict) -> QFrame:
    row = QFrame()
    row.setObjectName("row")
    h = hbox(row, (14, 10, 14, 10), 12)
    h.addWidget(dot(T[LEVEL_COLOR[f["level"]]], 10), 0, Qt.AlignmentFlag.AlignTop)
    v = vbox(spacing=2)
    v.addWidget(label(tr(f"diag.f.{f['key']}.t", **f.get("kw", {})), "rowTitle", wrap=True))
    v.addWidget(label(tr(f"diag.f.{f['key']}.d", **f.get("kw", {})), "desc", wrap=True))
    h.addLayout(v, 1)
    fix = f.get("fix")
    if fix:
        kind, val = fix
        b = button(tr(f"fix.{kind}"))
        b.clicked.connect(lambda _=False: main.do_fix(kind, val, b))
        h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
    return row


def stat_cell(grid: QGridLayout, i: int, caption: str, value: str, cols: int = 4):
    w = QWidget()
    v = vbox(w, spacing=1)
    v.addWidget(label(caption, "muted"))
    v.addWidget(label(value, "value"))
    grid.addWidget(w, i // cols, i % cols)


# ───────────────────────── Діагностика ─────────────────────────
class DiagnosePage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.diagnose"), tr("diag.sub")))
        body, v = page_body()

        v.addWidget(GroupHead(tr("v79g.g_health")))
        # 6.16: «Здоров'я ПК» — загальна перевірка Windows з оцінкою; далі «Чому лагає?» — про продуктивність
        import pages_health as PHC
        self.health = PHC.HealthCard(main, v, page=self)
        v.addWidget(GroupHead(tr("v79g.g_ingame")))
        # «Чому лагає?» — головний інструмент продуктивності
        dc = HeroCard()
        dv = vbox(dc, (24, 20, 24, 20), 12)
        dv.addWidget(label(tr("diag.title"), "h1"))
        dv.addWidget(label(tr("diag.text"), "sub", wrap=True))
        steps = hbox(spacing=18)
        for i in (1, 2, 3):
            s = hbox(spacing=8)
            num = label(str(i), "stepNum")
            num.setFixedSize(24, 24)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s.addWidget(num)
            s.addWidget(label(tr(f"diag.step{i}"), "desc", wrap=True), 1)
            steps.addLayout(s, 1)
        dv.addLayout(steps)
        row = hbox(spacing=10)
        row.addWidget(label(tr("diag.duration"), "desc"))
        self.dur = Segmented([tr("u.sec_n", n=30), tr("u.sec_n", n=60), tr("u.sec_n", n=120)])
        self.dur.select(1)
        self.dur_i = 1
        self.dur.changed.connect(lambda i: setattr(self, "dur_i", i))
        row.addWidget(self.dur)
        row.addStretch()
        self.btn_diag = button(tr("diag.start"), "primary", self.start_diag)
        row.addWidget(self.btn_diag)
        dv.addLayout(row)
        self.busy_diag = Busy(main, dv, (0, 4, 0, 0))
        v.addWidget(dc)
        self.res_card, rv = section_card(tr("diag.result"), "", "gauge")
        self.res_head = label("", "desc", wrap=True)
        self.res_head.setContentsMargins(14, 0, 14, 4)
        rv.addWidget(self.res_head)
        self.res_limit = label("", "h3", wrap=True)  # головне обмеження продуктивності
        self.res_limit.setContentsMargins(14, 2, 14, 6)
        rv.addWidget(self.res_limit)
        self.res_adv = label("", "desc", wrap=True)  # що дає FPS саме за цього обмеження
        self.res_adv.setContentsMargins(14, 0, 14, 8)
        rv.addWidget(self.res_adv)
        self.res_box = vbox(spacing=2)
        rv.addLayout(self.res_box)
        self.stat_grid = QGridLayout()
        self.stat_grid.setContentsMargins(14, 8, 14, 8)
        self.stat_grid.setHorizontalSpacing(18)
        self.stat_grid.setVerticalSpacing(10)
        rv.addLayout(self.stat_grid)
        # GPU Bottleneck History: попередні заміри — що обмежувало, FPS, на якій карті малювала гра
        self.hist_title = label(tr("hist.title"), "h3")
        self.hist_title.setContentsMargins(14, 8, 14, 2)
        rv.addWidget(self.hist_title)
        self.hist_note = label("", "desc", wrap=True)
        self.hist_note.setContentsMargins(14, 0, 14, 2)
        rv.addWidget(self.hist_note)
        self.hist_grid = QGridLayout()
        self.hist_grid.setContentsMargins(14, 2, 14, 10)
        self.hist_grid.setHorizontalSpacing(16)
        self.hist_grid.setVerticalSpacing(4)
        rv.addLayout(self.hist_grid)
        self.res_card.hide()
        v.addWidget(self.res_card)

        # тест FPS
        fc, fv = section_card(tr("fps.title"), tr("fps.sub"), "bars")
        self.pm_line = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.pm_state = label("", "desc", wrap=True)
        self.pm_line.addWidget(self.pm_state, 1)
        self.btn_pm = button(tr("fps.get_pm"), None, self.get_pm)
        self.pm_line.addWidget(self.btn_pm)
        fv.addLayout(self.pm_line)
        g = hbox(margins=(14, 4, 14, 4), spacing=10)
        self.btn_game = button(tr("fps.pick_game"), None, self.pick_game)
        g.addWidget(self.btn_game)
        self.fdur = Segmented([tr("u.sec_n", n=30), tr("u.sec_n", n=60)])
        self.fdur_i = 0
        self.fdur.changed.connect(lambda i: setattr(self, "fdur_i", i))
        g.addWidget(self.fdur)
        # кількість прогонів: медіана 3–5 замірів відсіює випадкові результати
        self.fruns = Segmented([tr("fps.runs_3"), tr("fps.runs_5")])
        self.fruns_i = 0
        self.fruns.changed.connect(lambda i: setattr(self, "fruns_i", i))
        self.fruns.setToolTip(tr("fps.runs_tip"))
        g.addWidget(self.fruns)
        g.addStretch()
        self.btn_before = button(tr("fps.run_before"), None, lambda: self.run_fps("before"))
        self.btn_after = button(tr("fps.run_after"), "primary", lambda: self.run_fps("after"))
        g.addWidget(self.btn_before)
        g.addWidget(self.btn_after)
        fv.addLayout(g)
        self.busy_fps = Busy(main, fv)
        self.fps_grid = QGridLayout()
        self.fps_grid.setContentsMargins(14, 6, 14, 6)
        self.fps_grid.setHorizontalSpacing(24)
        self.fps_grid.setVerticalSpacing(6)
        fv.addLayout(self.fps_grid)
        self.chart = Spark(130)
        ch = hbox(margins=(14, 2, 14, 4))
        ch.addWidget(self.chart)
        fv.addLayout(ch)
        self.legend = label("", "muted")
        self.legend.setContentsMargins(14, 0, 14, 0)
        fv.addWidget(self.legend)
        self.fps_limit = label("", "desc", wrap=True)
        self.fps_limit.setContentsMargins(14, 0, 14, 0)
        fv.addWidget(self.fps_limit)
        vr = hbox(margins=(14, 6, 14, 8), spacing=10)
        self.verdict = label("", "h3", wrap=True)
        vr.addWidget(self.verdict, 1)
        self.btn_revert = button(tr("fps.revert"), "danger", self.revert_between)
        self.btn_revert.hide()
        vr.addWidget(self.btn_revert)
        fv.addLayout(vr)
        v.addWidget(fc)

        v.addWidget(GroupHead(tr("v79g.g_crash")))
        # «Чому впав комп?» і «Чому зависає?» (pages_life.py) — після головного, а не над ним. 7.7: монітор на
        # телефоні переїхав у «Інструменти» (PhonePage)
        import pages_life as PL
        self.crash = PL.CrashCard(main, v)
        self.freeze = PL.FreezeCard(main, v)
        v.addStretch()
        self.scroll = scroller(body)
        outer.addWidget(self.scroll, 1)
        log_strip(outer)
        self.game = None
        if F.CFG["diag_last"]:
            self.show_result(F.CFG["diag_last"])
        self.refresh_fps()

    def focus_crash(self) -> None:
        """Банер «комп впав» на головній веде сюди: картка збоїв унизу сторінки, тож прокручуємо до неї."""
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(self.crash.card, 0, 40))

    def focus_freeze(self) -> None:
        """Сповіщення про зловлений фриз веде сюди — до картки «Чому зависає?»."""
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(self.freeze.card, 0, 40))

    # ── «Чому лагає?» ──
    def start_diag(self):
        secs = (30, 60, 120)[self.dur_i]
        hw = self.main.hw or {}
        import hardware as H

        def job(log, prog):
            log(f"[►] {tr('diag.title')}")
            return M.lag_diagnosis(hw, secs, log, prog, gpu_temp=H.gpu_temp)
        self.busy_diag.start(job, self._diag_done, tr("diag.collecting", s=secs))

    def _diag_done(self, res):
        if not isinstance(res, dict) or "findings" not in res:
            return
        F.CFG["diag_last"] = res
        GD.add_history(res)
        self.show_result(res)
        self.main.toast(tr("diag.ready"))

    def show_result(self, res: dict):
        self.res_card.show()
        st = res.get("stats", {})
        self.res_head.setText(tr("diag.head", game=res.get("game") or tr("diag.game_unknown"), n=res.get("n", 0)))
        set_limit_label(self.res_limit, res.get("bottleneck"))
        adv = LIMIT_ADVICE.get((res.get("bottleneck") or {}).get("main"), ())
        self.res_adv.setText("\n".join("• " + tr(k) for k in adv))
        self.res_adv.setVisible(bool(adv))
        clear_layout(self.res_box)
        for f in res.get("findings", []):
            self.res_box.addWidget(finding_row(self.main, f))
        clear_layout(self.stat_grid)
        fmt = lambda v, u="%": "—" if v is None else f"{v:.0f}{u}"  # noqa: E731
        cells = [(tr("diag.s.cpu"), fmt(st.get("cpu"))), (tr("diag.s.core"), fmt(st.get("core_max"))),
                 (tr("diag.s.gpu"), fmt(st.get("gpu"))),
                 (tr("diag.s.ram"), "—" if st.get("avail_mb") is None else tr("u.gb", v=f"{st['avail_mb'] / 1024:.1f}")),
                 (tr("diag.s.vram"), "—" if not st.get("vram_used") else
                  f"{st['vram_used']:.1f} / {st.get('vram_total') or '?'} GB"),
                 (tr("diag.s.disk"), fmt(st.get("disk"))), (tr("diag.s.temp"), fmt(st.get("temp_max"), "°C")),
                 (tr("diag.s.gpu_t"), fmt(st.get("gpu_t_max"), "°C"))]
        for i, (c, val) in enumerate(cells):
            stat_cell(self.stat_grid, i, c, val)
        fr = res.get("frames") or {}
        rd = res.get("render") or {}
        pc = res.get("pcie") or {}
        if fr.get("avg"):
            cells += [(tr("diag.s.fps"), f"{fr['avg']:.0f}"), ("1% low", f"{fr.get('low1') or 0:.0f}"),
                      (tr("diag.s.stutter"), f"{fr.get('stutters_pm') or 0:.1f}")]
            if fr.get("fg") and fr.get("game_avg"):  # 7.8: генерація кадрів — FPS самої гри окремо
                cells.append((tr("v78f.game_fps"), f"{fr['game_avg']:.0f} · ×{fr.get('fg_ratio') or 0:.1f}"))
        if pc.get("load_gen"):
            cells.append((tr("diag.s.pcie"), f"{pc['load_gen']}.0 x{pc.get('load_width') or '?'} · {pc.get('share', 0)}%"))
        if st.get("gpu_power"):
            cells.append((tr("diag.s.power"), f"{st['gpu_power']:.0f} W"))
        if rd.get("verdict") in ("mining", "igpu", "warp"):
            cells.append((tr("diag.s.render"), tr(f"diag.render.{rd['verdict']}")))
        for i, (c, val) in enumerate(cells[8:], 8):
            stat_cell(self.stat_grid, i, c, val)
        top = st.get("top_bg") or []
        if top:
            n = (len(cells) + 3) // 4 * 4
            stat_cell(self.stat_grid, n, tr("diag.s.bg"), ", ".join(f"{n} {p:.0f}%" for n, p in top[:3]), 4)
        self.show_history(res.get("game"))

    def show_history(self, game: str = None):
        clear_layout(self.hist_grid)
        hist = GD.history()
        self.hist_title.setVisible(len(hist) > 1)
        self.hist_note.setVisible(len(hist) > 1)
        if len(hist) <= 1:
            return
        reg = GD.regression(GD.history(game) if game else hist)
        self.hist_note.setText(tr("hist.regress", game=reg["game"], metric=tr(f"hist.m.{reg['metric']}"),
                                  was=reg["was"], now=reg["now"], pct=reg["pct"]) if reg else tr("hist.note"))
        heads = (tr("hist.when"), tr("hist.game"), tr("hist.limit"), "CPU / GPU", "FPS / 1%", tr("diag.s.render"))
        for j, h in enumerate(heads):
            self.hist_grid.addWidget(label(h, "muted"), 0, j)
        for i, h in enumerate(reversed(hist[-8:]), 1):
            fps = f"{h['avg']:.0f} / {h.get('low1') or 0:.0f}" if h.get("avg") else "—"
            vals = (datetime.fromtimestamp(h.get("ts") or 0).strftime("%d.%m %H:%M"), h.get("game") or "—",
                    tr(f"lim.{h['main']}") if h.get("main") in M.LIMITS + ("mixed",) else "—",
                    f"{h.get('cpu') or 0:.0f}% / {h.get('gpu') or 0:.0f}%", fps,
                    tr(f"diag.render.{h['render']}") if h.get("render") in ("mining", "igpu", "warp") else "—")
            for j, val in enumerate(vals):
                self.hist_grid.addWidget(label(str(val), "desc"), i, j)
        self.hist_grid.setColumnStretch(len(heads), 1)

    # ── тест FPS ──
    def refresh_fps(self):
        pm = FT.find_presentmon()
        self.pm_state.setText(tr("fps.pm_ok") if pm else tr("fps.pm_missing"))
        self.btn_pm.setVisible(not pm)
        for b in (self.btn_before, self.btn_after):
            b.setEnabled(bool(pm and self.game))
        self.btn_game.setText(tr("fps.game", name=F.game_name(self.game)) if self.game else tr("fps.pick_game"))
        clear_layout(self.fps_grid)
        t = (F.CFG["fps_tests"] or {}).get((self.game or "").lower(), {}) if self.game else {}
        b, a = FT.as_summary(t.get("before")), FT.as_summary(t.get("after"))
        cmp_ = FT.compare_runs(b, a)
        heads = ("", tr("fps.before_n", n=b.get("runs", 0)) if b else tr("fps.before"),
                 tr("fps.after_n", n=a.get("runs", 0)) if a else tr("fps.after"), tr("fps.change") if cmp_ else "")
        for j, h in enumerate(heads):
            self.fps_grid.addWidget(label(h, "muted"), 0, j)

        def cell(r, k):
            if not r or r.get(k) is None:
                return "—"
            v = r[k]
            sp = (r.get("spread") or {}).get(k)
            return f"{v}  ±{sp * 100:.1f}%" if sp is not None and k in FT.METRICS else str(v)
        rows = [("avg", tr("fps.avg")), ("low1", "1% low"), ("low01", "0.1% low"), ("stutters_pm", tr("fps.stutters_pm")),
                ("smooth", tr("fps.smooth"))]
        if (b or {}).get("fg") or (a or {}).get("fg"):  # 7.8: генерація кадрів — і FPS самої гри
            rows.insert(1, ("game_avg", tr("v78f.game_fps")))
        if (b or {}).get("click_ms") or (a or {}).get("click_ms"):  # 7.10: лише коли за замір натискали мишу
            rows.append(("click_ms", tr("fps.click")))
        for i, (k, cap) in enumerate(rows, 1):
            self.fps_grid.addWidget(label(cap, "desc"), i, 0)
            for j, r in enumerate((b, a), 1):
                self.fps_grid.addWidget(label(cell(r, k), "rowTitle"), i, j)
            m = (cmp_.get("metrics") or {}).get(k) if cmp_ else None
            if m:  # зміна ± похибка; кольором — лише те, що більше за похибку
                d = label(tr("fps.delta", d=f"{m['d']:+.1f}", m=f"{m['margin']:.1f}"), "desc")
                d.setStyleSheet(f"color:{T['ok'] if m['dir'] > 0 else T['bad'] if m['dir'] < 0 else T['sub']};")
                d.setToolTip(tr("fps.sig") if m["sig"] else tr("fps.not_sig"))
                self.fps_grid.addWidget(d, i, 3)
            elif cmp_ and k == "smooth" and cmp_.get("d_smooth") is not None:
                self.fps_grid.addWidget(label(f"{cmp_['d_smooth']:+.1f}", "desc"), i, 3)
            elif cmp_ and k == "click_ms" and cmp_.get("d_click") is not None:
                d = label(tr("fps.click_d", d=f"{cmp_['d_click']:+.1f}"), "desc")
                col = ("ok" if cmp_["d_click"] < 0 else "bad") if cmp_["click_sig"] else "sub"
                d.setStyleSheet(f"color:{T[col]};")
                d.setToolTip(tr("fps.sig") if cmp_["click_sig"] else tr("fps.not_sig"))
                self.fps_grid.addWidget(d, i, 3)
            elif cmp_ and k == "stutters_pm" and "d_stutter_pm" in cmp_:
                self.fps_grid.addWidget(label(f"{cmp_['d_stutter_pm']:+.1f}", "desc"), i, 3)
        self.fps_grid.setColumnStretch(4, 1)
        self.chart.set_series([(b.get("series", []) if b else [], T["mute"]), (a.get("series", []) if a else [],
                                                                               T["acc"])])
        self.legend.setText(tr("fps.legend") if (a or b) else "")
        last = a if a.get("bottleneck") else b
        set_limit_label(self.fps_limit, last.get("bottleneck") if last else None, during_fps=True)
        self.btn_revert.hide()
        if cmp_.get("incompatible"):
            # 7.8: генерація кадрів в одному замірі була, в іншому — ні: приріст не рахуємо
            self.verdict.setText(tr("v78f.mismatch", b=self._fg_word(b), a=self._fg_word(a)))
            self.verdict.setStyleSheet(f"color:{T['warn']};")
        elif cmp_:
            col = {"better": T["ok"], "same": T["sub"], "worse": T["bad"]}[cmp_["verdict"]]
            text = tr(f"fps.v2.{cmp_['verdict']}", avg=f"{cmp_['d_avg']:+.1f}", low=f"{cmp_['d_low']:+.1f}",
                      m=f"{cmp_['m_avg']:.1f}")
            if cmp_.get("d_smooth") is not None and abs(cmp_["d_smooth"]) >= 2:
                text += " " + tr("fps.smooth_up" if cmp_["d_smooth"] > 0 else "fps.smooth_down",
                                 d=f"{abs(cmp_['d_smooth']):.0f}")
            if cmp_["confidence"] == "low":
                text += "\n" + tr("fps.low_conf")
            self.verdict.setText(text)
            self.verdict.setStyleSheet(f"color:{col};")
            if cmp_["verdict"] == "worse" and FT.changes_between(b["ts"], a["ts"]):
                self.btn_revert.show()
        else:
            self.verdict.setText(tr("fps.hint") if self.game else "")
            self.verdict.setStyleSheet("")

    @staticmethod
    def _fg_word(m: dict) -> str:
        fg = (m or {}).get("fg")
        if (m or {}).get("fg_mixed"):
            return tr("v78f.fg_mixed")
        return tr("v78f.fg_on") if fg else tr("v78f.fg_off") if fg is False else tr("v78f.fg_unknown")

    def get_pm(self):
        if not Ask.ask(self, tr("fps.get_pm"), tr("fps.get_pm_q"), tr("fps.download")):
            return

        def done(res):
            if isinstance(res, str):
                self.main.toast(tr("fps.downloaded"))
            elif isinstance(res, dict) and res.get("error"):
                if Ask.ask(self, tr("fps.dl_fail_t"), tr("fps.dl_fail_d"), tr("fps.open_page")):
                    SF.open_external(FT.RELEASES_PAGE)
            self.refresh_fps()
        self.main.run_quick("PresentMon", lambda log, p: FT.download_presentmon(log), busy=self.btn_pm, on_done=done,
                            silent=True)

    def pick_game(self):
        m = QMenu(self)
        seen = set()
        for g in F.CFG["games"] or []:
            seen.add(g["path"].lower())
            m.addAction(F.game_name(g["path"])).triggered.connect(lambda _=False, p=g["path"]: self._set_game(p))
        run = [(n, p) for n, p in F.running_apps() if p.lower() not in seen]
        if run:
            m.addSeparator()
            for name, path in run[:25]:
                m.addAction(f"{name}    {path}").triggered.connect(lambda _=False, p=path: self._set_game(p))
        if not (F.CFG["games"] or run):
            Ask.info(self, tr("games.running_none_t"), tr("fps.no_games"))
            return
        m.exec(self.btn_game.mapToGlobal(self.btn_game.rect().bottomLeft()))
        old, self.menu = getattr(self, "menu", None), m  # 7.5.1: попереднє меню не живе до кінця роботи
        if old is not None and old is not m:
            old.deleteLater()

    def _set_game(self, path: str):
        self.game = path
        self.refresh_fps()

    def run_fps(self, which: str):
        if not self.game:
            return
        exe = ntpath.basename(self.game)
        secs = (30, 60)[self.fdur_i]
        runs = (3, 5)[self.fruns_i]
        if not Ask.ask(self, tr(f"fps.run_{which}"), tr("fps.run_q", game=F.game_name(self.game), s=secs) + "\n\n" +
                       tr("fps.runs_q", n=runs, total=FT_minutes(secs, runs)), tr("fps.start")):
            return

        hw = self.main.hw or {}
        game = self.game  # 7.5.1: гру могли змінити посеред запису — результат належить тій, яку міряли

        def job(log, prog):
            log(f"[►] {tr('fps.title')}: {exe} ({tr('fps.' + which)})")
            return FT.capture_runs(exe, secs, runs, log, prog, hw=hw)

        def done(res):
            if isinstance(res, dict) and res.get("avg"):
                tests = F.CFG["fps_tests"] or {}
                t = tests.setdefault(game.lower(), {})
                t[which] = res
                if which == "before":
                    t.pop("after", None)
                F.CFG["fps_tests"] = tests
                self.main.toast(tr("fps.saved", avg=res["avg"]))
                if which == "after" and t.get("before"):  # 7.6: пара «до/після» — анонімно, лише за згодою
                    import telemetry as TM
                    TM.offer(self.main, "fps", {"before": t["before"], "after": res, "game": game}, LOG.write)
            self.refresh_fps()
        self.busy_fps.start(job, done, tr("fps.recording", s=secs * runs))

    def revert_between(self):
        t = (F.CFG["fps_tests"] or {}).get((self.game or "").lower(), {})
        if not (t.get("before") and t.get("after")):
            return
        ids = FT.changes_between(t["before"]["ts"], t["after"]["ts"])
        if not ids or not Ask.ask(self, tr("fps.revert"), tr("fps.revert_q", n=len(ids)), tr("bk.undo"), "danger"):
            return
        RunDialog(self.main, tr("bk.undo_title"), lambda log, prog: E.undo_ids(ids, log, prog)).exec()
        self.main.refresh_all()


# ── короткий текстовий звіт для форуму чи майстра (розділ «Звіти») ──
def _sections(main):
    return RP.sections(main.hw, main.checks, main.analysis)


def save_text_report(main):
    path, _ = QFileDialog.getSaveFileName(main, tr("rep.save"), RP.default_name(), "HTML (*.html)")
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(RP.to_html(_sections(main)))
        main.toast(tr("rep.saved"))
        if E.IS_WIN:
            SF.open_external(path)
    except OSError as e:
        Ask.info(main, tr("rep.save"), str(e))


def copy_text_report(main):
    QGuiApplication.clipboard().setText(RP.to_text(_sections(main)))
    main.toast(tr("rep.copied"))


LIMIT_ADVICE = {"gpu": tuple(f"bn.adv.gpu.{i}" for i in (1, 2, 3, 4)),
                "cpu": tuple(f"bn.adv.cpu.{i}" for i in (1, 2, 3, 4, 5)),
                "none": tuple(f"bn.adv.cap.{i}" for i in (1, 2, 3)), "mixed": ("bn.adv.mixed.1", "bn.adv.mixed.2")}
LIMIT_KIND = {"thermal": "bad", "ram": "bad", "disk": "warn", "cpu": "warn", "gpu": "ok", "power": "warn",
              "none": "sub", "mixed": "sub"}


def set_limit_label(lbl, bn: dict, during_fps: bool = False) -> None:
    """«Головне обмеження: процесор — 85% часу» з поясненням, що з цим робити."""
    if not bn or not bn.get("main"):
        lbl.hide()
        return
    key = bn["main"]
    text = tr("lim.head_fps" if during_fps else "lim.head", what=tr(f"lim.{key}"), pct=bn.get("share", 0))
    if bn.get("second"):
        text += " " + tr("lim.second", what=tr(f"lim.{bn['second']}"))
    lbl.setText(text + "\n" + tr(f"lim.{key}.d"))
    col = {"bad": T["bad"], "warn": T["warn"], "ok": T["ok"], "sub": T["sub"]}[LIMIT_KIND.get(key, "sub")]
    lbl.setStyleSheet(f"color:{col};")
    lbl.show()


def FT_minutes(secs: int, runs: int) -> str:
    """Скільки триватиме серія замірів (разом із паузами між прогонами), у хвилинах."""
    return f"{(secs * runs + 4 * (runs - 1)) / 60:.0f}"


# ───────────────────────── Мережа ─────────────────────────
DEFAULT_REGIONS = ["eu-central-1", "eu-north-1", "eu-west-1", "eu-west-2", "eu-west-3", "eu-south-1"]


def ms_text(v) -> str:
    return "—" if v is None else tr("u.ms", v=f"{v:.0f}")


class NetworkPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.network"), tr("net.sub")))
        body, v = page_body()
        # 7.8: карта маршруту ПК → роутер → провайдер → … → ціль: де саме виникає затримка (netpath_ui).
        # Заміри картка запускає й зупиняє сама — у своїх showEvent/hideEvent.
        import netpath_ui as NPUI
        self._netpath = NPUI.NetPathCard(main)
        v.addWidget(self._netpath)
        v.addWidget(GroupHead(tr("v79g.g_net")))

        # DNS
        dc, dv = section_card(tr("net.dns.title"), tr("net.dns.sub"), "search")
        r = hbox(margins=(14, 0, 14, 4), spacing=12)
        self.btn_dns = button(tr("net.dns.test"), "primary", self.test_dns)
        r.addWidget(self.btn_dns)
        self.sw_doh = Switch()
        self.sw_doh.setAccessibleName(tr("net.dns.doh"))
        self.sw_doh.set_quiet(True)
        r.addWidget(self.sw_doh)
        r.addWidget(label(tr("net.dns.doh"), "desc", wrap=True), 1)
        self.btn_dns_undo = button(tr("net.dns.restore"), "ghost", self.restore_dns)
        r.addWidget(self.btn_dns_undo)
        dv.addLayout(r)
        self.busy_dns = Busy(main, dv)
        self.dns_box = vbox(spacing=2)
        dv.addLayout(self.dns_box)
        v.addWidget(dc)

        # пінг
        pc, pv = section_card(tr("net.ping.title"), tr("net.ping.sub"), "pulse")
        self.region_chips = {}
        rows = [N.REGIONS[:6], N.REGIONS[6:]]
        for part in rows:
            rh = hbox(margins=(14, 2, 14, 2), spacing=6)
            for code in part:
                c = chip(tr(f"net.r.{code}"))
                c.setChecked(code in DEFAULT_REGIONS)
                rh.addWidget(c)
                self.region_chips[code] = c
            rh.addStretch()
            pv.addLayout(rh)
        pr = hbox(margins=(14, 6, 14, 4), spacing=10)
        self.btn_ping = button(tr("net.ping.run"), "primary", self.run_ping)
        pr.addWidget(self.btn_ping)
        pr.addStretch()
        self.host = QLineEdit()
        self.host.setPlaceholderText(tr("net.ping.custom_ph"))
        self.host.setFixedWidth(260)
        pr.addWidget(self.host)
        pr.addWidget(button(tr("net.ping.custom"), None, self.run_custom))
        pv.addLayout(pr)
        self.busy_ping = Busy(main, pv)
        self.ping_box = vbox(spacing=2)
        pv.addLayout(self.ping_box)
        v.addWidget(pc)
        self._build_servers(v)  # 7.8: сервери ігор і пінг до них (gameserver)

        # bufferbloat
        bc, bv = section_card(tr("net.bb.title"), tr("net.bb.sub"), "gauge")
        br = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.btn_bb = button(tr("net.bb.run"), "primary", self.run_bb)
        br.addWidget(self.btn_bb)
        br.addStretch()
        bv.addLayout(br)
        self.busy_bb = Busy(main, bv)
        self.bb_res = QWidget()
        bh = hbox(self.bb_res, (14, 6, 14, 10), 20)
        self.bb_grade = label("—", "display")
        self.bb_grade.setFixedWidth(84)
        self.bb_grade.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bh.addWidget(self.bb_grade)
        bt = vbox(spacing=4)
        self.bb_line = label("", "rowTitle", wrap=True)
        self.bb_tip = label("", "desc", wrap=True)
        bt.addWidget(self.bb_line)
        bt.addWidget(self.bb_tip)
        bh.addLayout(bt, 1)
        self.bb_res.hide()
        bv.addWidget(self.bb_res)
        v.addWidget(bc)

        tc = card()
        tv = vbox(tc, (22, 16, 22, 16), 6)
        tv.addWidget(label(tr("net.tweaks_t"), "h3"))
        tv.addWidget(label(tr("net.tweaks_d"), "desc", wrap=True))
        tv.addWidget(button(tr("net.tweaks_btn"), "ghost", self.open_tweaks), 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(tc)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        log_strip(outer)
        net = F.CFG["net"] or {}
        if net.get("dns"):
            self.fill_dns(net["dns"])
        if net.get("ping"):
            self.fill_ping(net["ping"])
        if net.get("bb"):
            self.fill_bb(net["bb"])
        self.sync()
        self._build_tabs()  # 7.8: вкладки «Мережа» / «Блок реклами» — останнім, коли решта сторінки вже на місці

    def sync(self):
        self.btn_dns_undo.setVisible(E.JOURNAL.has("dns"))
        win11 = (self.main.hw or {}).get("build", E.win_build()) >= 22000
        self.sw_doh.setEnabled(win11)
        if not win11:
            self.sw_doh.set_quiet(False)

    # ── DNS ──
    def test_dns(self):
        def done(res):
            if isinstance(res, list):
                N.save(F.CFG, "dns", res)
                self.fill_dns(res)
        self.busy_dns.start(lambda log, p: (log(f"[►] {tr('net.dns.title')}"), N.dns_benchmark(log, p))[1], done,
                            tr("net.dns.testing", name="…"))

    def fill_dns(self, res: list):
        clear_layout(self.dns_box)
        best = next((r for r in res if r.get("ms") is not None), None)
        cur_ms = next((r["ms"] for r in res if r["id"] == "current"), None)
        for r in res:
            row = QFrame()
            row.setObjectName("row")
            h = hbox(row, (14, 8, 14, 8), 12)
            tv = vbox(spacing=1)
            top = hbox(spacing=8)
            top.addWidget(label(r["name"], "rowTitle"))
            if r is best:
                top.addWidget(badge(tr("net.dns.best"), "ok"))
            if r["id"] == "current":
                top.addWidget(badge(tr("net.dns.yours"), "muted"))
            top.addStretch()
            tv.addLayout(top)
            tv.addWidget(label(" · ".join(r["ips"]), "muted"))
            h.addLayout(tv, 1)
            ok = r.get("ok", 0)
            h.addWidget(label(ms_text(r.get("ms")), "value"))
            h.addWidget(label(tr("net.dns.ok", pct=round(ok * 100)), "desc"))
            if r["id"] != "current":
                b = button(tr("net.dns.use"), "primary" if r is best else None)
                b.clicked.connect(lambda _=False, rr=r, bb=b: self.use_dns(rr, bb))
                h.addWidget(b)
            self.dns_box.addWidget(row)
        if best and cur_ms and best["id"] != "current":
            note = label(tr("net.dns.gain", name=best["name"], ms=f"{cur_ms - best['ms']:.0f}"), "desc", wrap=True)
            note.setContentsMargins(14, 4, 14, 6)
            self.dns_box.addWidget(note)

    def use_dns(self, r: dict, btn):
        prov = next((p for p in N.DNS_PROVIDERS if p["id"] == r["id"]), None)
        if not prov:
            return
        import adblock as AB
        ab = AB.Backend(F.CFG)
        if ab.mode == "filter":  # DNS-ом керує фільтр реклами — міняємо сервер, куди він пересилає запити
            if prov["id"] in AB.UPSTREAMS:
                # 7.5.1: підсумок — коли збереження справді завершилося, і з його результатом
                self.main.run_quick(prov["name"], lambda log, p: ab.save(upstream=prov["id"]), busy=btn,
                                    ok_msg=tr("ab.upstream_set", name=prov["name"]))
            else:
                self.main.toast(tr("ab.net_conflict"), "warn")
            return
        t = N.dns_tweak(prov, self.sw_doh.isChecked() and self.sw_doh.isEnabled())
        self.main.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False), busy=btn,
                            on_done=lambda _r: self.sync(), ok_msg=tr("net.dns.applied", name=prov["name"]))

    def restore_dns(self):
        self.main.run_quick(tr("net.dns.restore"), lambda log, p: E.undo_ids(["dns"], log), busy=self.btn_dns_undo,
                            on_done=lambda _r: self.sync(), ok_msg=tr("net.dns.restored"))

    # ── пінг ──
    def run_ping(self):
        codes = [c for c, ch in self.region_chips.items() if ch.isChecked()]

        def done(res):
            if isinstance(res, list):
                N.save(F.CFG, "ping", res)
                self.fill_ping(res)
        self.busy_ping.start(lambda log, p: (log(f"[►] {tr('net.ping.title')}"), N.ping_regions(codes, log, p))[1],
                             done, tr("net.ping.testing", name="…"))

    def run_custom(self):
        host = self.host.text().strip()
        if not host:
            return

        def done(res):
            if isinstance(res, dict) and "avg" in res:
                cur = [r for r in (F.CFG["net"] or {}).get("ping", []) if r.get("code") != "custom"]
                res["name"] = host
                cur.append(res)
                N.save(F.CFG, "ping", cur)
                self.fill_ping(cur)
        self.busy_ping.start(lambda log, p: N.ping_custom(host, log), done, tr("net.ping.testing", name=host))

    def fill_ping(self, res: list):
        clear_layout(self.ping_box)
        worst = max([r["avg"] for r in res if r.get("avg")] or [1])
        for r in res:
            row = QFrame()
            row.setObjectName("row")
            h = hbox(row, (14, 6, 14, 6), 12)
            name = r.get("name") or tr(f"net.r.{r['code']}")
            nl = label(name + (f"  ·  {tr('net.ping.base')}" if r.get("baseline") else ""), "rowTitle")
            nl.setFixedWidth(260)
            h.addWidget(nl)
            bar = QProgressBar()
            bar.setObjectName("sizebar")
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            bar.setRange(0, 1000)
            avg = r.get("avg")
            bar.setValue(int(1000 * (avg or 0) / worst))
            col = T["ok"] if (avg or 999) < 50 else T["warn"] if (avg or 999) < 100 else T["bad"]
            bar.setStyleSheet(f"QProgressBar::chunk {{ background:{col}; border-radius:3px; }}")
            h.addWidget(bar, 1)
            h.addWidget(label(ms_text(avg), "value"))
            h.addWidget(label(tr("net.ping.jl", j=f"{r['jitter']:.0f}" if r.get("jitter") is not None else "—",
                                 l=r.get("loss", 0)), "desc"))
            self.ping_box.addWidget(row)

    # ── сервери ігор (7.8, gameserver) ──
    def _build_servers(self, v):
        import gameserver as GS
        sc, sv = section_card(tr("v78n.title"), tr("v78n.sub"), "gamepad")
        r = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.sw_srv = Switch()
        self.sw_srv.set_quiet(GS.enabled())
        self.sw_srv.toggled.connect(lambda on: GS.set_enabled(bool(on)))
        r.addWidget(self.sw_srv)
        r.addWidget(label(tr("v78n.enable"), "rowTitle", wrap=True), 1)
        sv.addLayout(r)
        notes = ([tr("v78n.weak")] if GS.weak_cpu() else []) + ([] if E.is_admin() else [tr("v78n.admin_note")])
        if notes:
            n = label("\n".join(notes), "desc", wrap=True)
            n.setContentsMargins(14, 2, 14, 4)
            sv.addWidget(n)
        self.srv_box = vbox(spacing=2)
        sv.addLayout(self.srv_box)
        v.addWidget(sc)
        self.srv_live, self.srv_sig = {}, None
        self.fill_servers()
        self.srv_timer = QTimer(self)
        self.srv_timer.timeout.connect(self.sync_servers)
        self.srv_timer.setInterval(2000)  # 7.8 (аудит): запускається в showEvent, на прихованій сторінці стоїть

    def showEvent(self, e):
        super().showEvent(e)
        if not self.srv_timer.isActive():
            self.srv_timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.srv_timer.stop()

    def fill_servers(self):
        import gameserver as GS
        import library as LB
        clear_layout(self.srv_box)
        self.srv_live, self._srv_live_on = {}, ""
        mem = GS.memory()
        self.srv_sig = sorted((k, e["addr"], e["port"]) for k, e in mem.items())
        if not mem:
            n = label(tr("v78n.empty"), "desc", wrap=True)
            n.setContentsMargins(14, 4, 14, 6)
            self.srv_box.addWidget(n)
            return
        names = LB.known_exes()
        for exe, e in sorted(mem.items(), key=lambda kv: -kv[1].get("seen", 0)):
            row = QFrame()
            row.setObjectName("row")
            h = hbox(row, (14, 8, 14, 8), 12)
            tv = vbox(spacing=1)
            tv.addWidget(label(LB.exe_title(exe, names), "rowTitle"))
            when = datetime.fromtimestamp(e["seen"]).strftime("%d.%m %H:%M") if e.get("seen") else "—"
            sub = tr("v78n.line", ep=GS.endpoint(e["addr"], e["port"]), proto=e["proto"].upper(), when=when)
            if e.get("ping") is not None:
                sub += " · " + tr("v78n.median", ms=f"{e['ping']:.0f}")
            tv.addWidget(label(sub, "muted"))
            if e.get("approx"):
                tv.addWidget(label(tr("v78n.via_hop", hop=e["hop"]), "desc", wrap=True))
            h.addLayout(tv, 1)
            val = label("—", "value")
            h.addWidget(val)
            b = button(tr("v78n.check"))
            b.clicked.connect(lambda _=False, ee=e, vl=val, bb=b: self.check_server(ee, vl, bb))
            h.addWidget(b)
            self.srv_live[exe] = val
            self.srv_box.addWidget(row)

    def sync_servers(self):
        """Раз на 2 с, лише коли сторінку видно: новий сервер у пам'яті — перебудувати список; гра йде — пінг зараз."""
        if not self.isVisible():
            return
        import gameserver as GS
        if sorted((k, e["addr"], e["port"]) for k, e in GS.memory().items()) != self.srv_sig:
            self.fill_servers()
        st = GS.WATCH.status()
        live = (st.get("exe") or "") if st.get("state") == "found" else ""
        val = self.srv_live.get(live)
        if val is not None:
            val.setText(GS.overlay_line(st)[0])
            val.setToolTip(tr("v78n.live"))
        # 7.8 (аудит): гру закрили чи сервер змінився — «зараз у грі» з останнім пінгом не лишається на екрані
        prev = getattr(self, "_srv_live_on", "")
        if prev and prev != live and self.srv_live.get(prev) is not None:
            self.srv_live[prev].setText("—")
            self.srv_live[prev].setToolTip("")
        self._srv_live_on = live

    def check_server(self, e: dict, val, btn):
        import gameserver as GS

        def done(r):
            if not isinstance(r, dict) or r.get("error"):
                self.main.toast(tr("toast.failed", what=tr("v78n.check")), "bad")  # 7.9 (аудит): не мовчки
                return
            if sip.isdeleted(val):  # 7.9 (аудит): список перебудували, поки йшов пінг, — рядка вже немає
                return
            if r.get("ms") is None:
                val.setText(tr("v78n.res_none"))
            else:
                val.setText(tr("v78n.res_approx" if r.get("approx") else "v78n.res_ok", ms=f"{r['ms']:.0f}",
                               ok=r["ok"], n=r["sent"]))
            val.setToolTip("")
        self.main.run_quick(tr("v78n.check"), lambda log, p: GS.check(e, 5, log), busy=btn, silent=True, on_done=done)

    # ── bufferbloat ──
    def run_bb(self):
        def done(res):
            if isinstance(res, dict) and res.get("grade"):
                N.save(F.CFG, "bb", res)
                self.fill_bb(res)
        self.busy_bb.start(lambda log, p: (log(f"[►] {tr('net.bb.title')}"), N.bufferbloat(log, p))[1], done,
                           tr("net.bb.idle"))

    def fill_bb(self, r: dict):
        self.bb_res.show()
        g = r["grade"]
        col = T["ok"] if g in ("A+", "A") else T["warn"] if g in ("B", "C") else T["bad"]
        self.bb_grade.setText(g)
        self.bb_grade.setStyleSheet(f"color:{col};")
        self.bb_line.setText(tr("net.bb.line", idle=f"{r['idle']:.0f}", loaded=f"{r['loaded']:.0f}",
                                inc=f"{r['increase']:.0f}", mbps=f"{r['mbps']:.0f}"))
        self.bb_tip.setText(tr("net.bb.tip_good") if g in ("A+", "A") else tr("net.bb.tip_bad"))

    def open_tweaks(self):
        self.main.open_expert()
        self.main.pages["optimize"].expert.set_group("net")

    # ── 7.8: вкладка «Блок реклами» (раніше — окрема плитка «Інструментів»). Хто ввімкнув блокування, має змогу
    # його вимкнути, тож сторінка лишилась, лише вбудована сюди ──
    TABS = ("network", "adblock")

    def _build_tabs(self):
        outer = self.layout()
        self.header = outer.itemAt(0).widget()
        # усе між шапкою й журналом — вкладка «Мережа» (хоч би що додали на сторінку згодом)
        self._net_parts = [outer.itemAt(i).widget() for i in range(1, outer.count() - 1) if outer.itemAt(i).widget()]
        self._ab = None
        self.tab = "network"
        self.tabs = Segmented([tr("v78t.net.tab"), tr("v78t.net.ab_tab")])
        self.tabs.changed.connect(lambda i: self.show_tab(self.TABS[i]))
        self.header.layout().addWidget(self.tabs, 0, Qt.AlignmentFlag.AlignTop)  # опис під назвою у вкладок різний

    def adblock_page(self):
        """Сторінка блоку реклами — будується за першим зверненням (вкладка, трей, Main.pages["adblock"])."""
        if self._ab is None:
            from pages_lab import AdblockPage  # pages_lab сам імпортує pages_extra
            self._ab = AdblockPage(self.main, embedded=True)
            self._ab.hide()
            outer = self.layout()
            outer.insertWidget(outer.count() - 1, self._ab, 1)  # над журналом, який спільний для обох вкладок
        return self._ab

    def show_tab(self, tab: str) -> None:
        ab = tab == "adblock"
        page = self.adblock_page() if ab else self._ab
        self.tab = tab
        self.tabs.select(self.TABS.index(tab))
        for w in self._net_parts:
            w.setVisible(not ab)
        if page is not None:
            page.setVisible(ab)
        self.header.sub_lbl.setText(tr("ab.sub" if ab else "net.sub"))
        if ab and self.isVisible():
            page.on_show()

    def on_show(self):
        if self.tab == "adblock" and self._ab is not None:
            self._ab.on_show()


# ───────────────────────── Програми ─────────────────────────
class PickRow(QFrame):
    def __init__(self, title: str, sub: str, tag: str = None, tag_kind: str = "muted", on_toggle=None,
                 wrap: bool = False):
        super().__init__()
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        h = hbox(self, (14, 8, 14, 8), 12)
        self.check = Check()
        if on_toggle:
            self.check.toggled.connect(lambda _: on_toggle())
        h.addWidget(self.check, 0, Qt.AlignmentFlag.AlignVCenter)
        v = vbox(spacing=1)
        top = hbox(spacing=8)
        top.addWidget(label(title, "rowTitle"))
        self.tag = badge(tag or "", tag_kind)
        self.tag.setVisible(bool(tag))
        top.addWidget(self.tag)
        top.addStretch()
        v.addLayout(top)
        if sub:
            v.addWidget(label(sub, "muted", wrap=wrap))
        h.addLayout(v, 1)

    def mouseReleaseEvent(self, e):
        # 7.9 (аудит): toggle() діє й на вимкнену позначку — вже встановлену програму клік по рядку вибирав знову
        if e.button() == Qt.MouseButton.LeftButton and self.check.isEnabled() and \
                self.rect().contains(e.position().toPoint()):
            self.check.toggle()
        super().mouseReleaseEvent(e)


class AppsPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.apps"), tr("apps.sub")))
        body, v = page_body()
        self.no_wg = QFrame()
        self.no_wg.setObjectName("bannerWarn")
        nv = vbox(self.no_wg, (18, 12, 18, 12), 4)
        nv.addWidget(label(tr("apps.no_winget"), "h3"))
        nv.addWidget(label(tr("wg.banner_d"), "desc", wrap=True))
        # 7.2: «Відновити winget» — OptimaX сама реєструє чи встановлює «Інсталятор програм» (wingetfix.py)
        wr = hbox(spacing=8)
        wr.addWidget(button(tr("wg.btn"), "primary", self.restore_winget))
        wr.addWidget(button(tr("apps.get_winget"), "ghost", lambda: SF.open_external(
            "ms-windows-store://pdp/?productid=9NBLGGH4NNS1")))
        wr.addStretch()
        nv.addLayout(wr)
        # 7.1.1: пошук winget — PowerShell Get-AppxPackage до 30 с; раніше він ішов у потоці інтерфейсу під час
        # фонової побудови сторінок (і під час автозапуску в трей). Тепер — фоном, банер з'явиться за результатом.
        self.no_wg.setVisible(False)
        main.run_quick("winget", lambda log, p: A.winget_path(), silent=True,
                       on_done=lambda r: self.no_wg.setVisible(not (isinstance(r, str) and r)))
        v.addWidget(self.no_wg)

        uc, uv = section_card(tr("apps.upd"), tr("apps.upd_d"), "download")
        ur = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.btn_check = button(tr("apps.check"), "primary", self.check_updates)
        ur.addWidget(self.btn_check)
        ur.addStretch()
        self.upd_count = label("", "desc")
        ur.addWidget(self.upd_count)
        self.btn_upd_sel = button(tr("apps.upd_sel"), None, self.update_selected)
        self.btn_upd_all = button(tr("apps.upd_all"), None, self.update_all)
        for b in (self.btn_upd_sel, self.btn_upd_all):
            b.setEnabled(False)
            ur.addWidget(b)
        uv.addLayout(ur)
        self.busy_upd = Busy(main, uv)
        self.upd_box = vbox(spacing=2)
        uv.addLayout(self.upd_box)
        v.addWidget(uc)

        ic, iv = section_card(tr("apps.inst"), tr("apps.inst_d"), "box")
        self.inst_rows = []
        cols = hbox(margins=(6, 0, 6, 0), spacing=10)
        col_l, col_r = vbox(spacing=2), vbox(spacing=2)
        for n, (cat, items) in enumerate(A.CATALOG):
            col = col_l if n % 2 == 0 else col_r
            cap = label(tr(f"apps.cat.{cat}"), "h3")
            cap.setContentsMargins(8, 8, 8, 2)
            col.addWidget(cap)
            for pkg, name in items:
                r = PickRow(name, pkg, on_toggle=self._count_inst)
                r.pkg, r.name = pkg, name
                col.addWidget(r)
                self.inst_rows.append(r)
        col_l.addStretch()
        col_r.addStretch()
        cols.addLayout(col_l, 1)
        cols.addLayout(col_r, 1)
        iv.addLayout(cols)
        ir = hbox(margins=(14, 8, 14, 6), spacing=10)
        self.inst_state = label(tr("apps.inst_state"), "desc")
        ir.addWidget(self.inst_state, 1)
        self.btn_scan = button(tr("apps.scan"), "ghost", self.scan_installed)
        ir.addWidget(self.btn_scan)
        self.btn_inst = button(tr("apps.install"), "primary", self.install_selected)
        self.btn_inst.setEnabled(False)
        ir.addWidget(self.btn_inst)
        iv.addLayout(ir)
        v.addWidget(ic)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        log_strip(outer)
        self.upd_rows = []
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.scan_installed()

    def restore_winget(self):
        def done(res):
            if isinstance(res, dict) and res.get("ok"):
                self.no_wg.setVisible(False)
                self.scan_installed()
        WF.offer(self.main, done)

    # ── оновлення ──
    def check_updates(self):
        def done(res):
            if isinstance(res, list):
                self.fill_updates(res)
        self.busy_upd.start(lambda log, p: A.list_upgrades(log), done, tr("apps.checking"))

    def fill_updates(self, ups: list):
        clear_layout(self.upd_box)
        self.upd_rows = []
        for u in ups:
            r = PickRow(u["name"], f"{u['id']}   {u['version']} → {u['available']}", on_toggle=self._count_upd)
            r.check.setChecked(True)
            r.u = u
            self.upd_box.addWidget(r)
            self.upd_rows.append(r)
        if not ups:
            lb = label(tr("apps.all_fresh"), "sub")
            lb.setContentsMargins(14, 4, 14, 8)
            self.upd_box.addWidget(lb)
        self.btn_upd_all.setEnabled(bool(ups))
        self._count_upd()

    def _count_upd(self):
        n = sum(r.check.isChecked() for r in self.upd_rows)
        self.upd_count.setText(tr("opt.count", n=n, total=len(self.upd_rows)) if self.upd_rows else "")
        self.btn_upd_sel.setEnabled(n > 0)
        self.btn_upd_sel.setText(tr("apps.upd_sel_n", n=n) if n else tr("apps.upd_sel"))

    def update_selected(self):
        items = [(r.u["id"], r.u["name"]) for r in self.upd_rows if r.check.isChecked()]
        self._run_upgrade(items)

    def update_all(self):
        self._run_upgrade([(r.u["id"], r.u["name"]) for r in self.upd_rows])

    def _run_upgrade(self, items):
        if not items:
            return
        RunDialog(self.main, tr("apps.upd_title"), lambda log, prog: A.upgrade(items, log, prog)).exec()
        self.check_updates()

    # ── встановлення ──
    def scan_installed(self):
        ids = [r.pkg for r in self.inst_rows]

        def done(res):
            if isinstance(res, set):
                for r in self.inst_rows:
                    r.installed = r.pkg in res
                    r.check.setEnabled(not r.installed)
                    r.tag.setVisible(r.installed)
                    if r.installed:
                        style_badge(r.tag, tr("apps.installed"), "ok")
                        r.check.setChecked(False)
                n = len(res)
                self.inst_state.setText(tr("apps.inst_found", n=n, total=len(ids)))
        self.main.run_quick(tr("apps.scan"), lambda log, p: A.installed_ids(ids), busy=self.btn_scan, silent=True,
                            on_done=done)

    def _count_inst(self):
        n = sum(r.check.isChecked() for r in self.inst_rows)
        self.btn_inst.setEnabled(n > 0)
        self.btn_inst.setText(tr("apps.install_n", n=n) if n else tr("apps.install"))

    def install_selected(self):
        items = [(r.pkg, r.name) for r in self.inst_rows if r.check.isChecked()]
        if not items:
            return
        RunDialog(self.main, tr("apps.inst_title"), lambda log, prog: A.install(items, log, prog)).exec()
        for r in self.inst_rows:
            r.check.setChecked(False)
        self.scan_installed()


# ───────────────────────── Що займає місце ─────────────────────────
def human(b: float) -> str:
    for unit, k in (("GB", 2**30), ("MB", 2**20), ("KB", 2**10)):
        if b >= k:
            return f"{b / k:.1f} {unit}"
    return f"{b:.0f} B"


class DiskView(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.scan = None
        self.path = None
        v = vbox(self, (32, 4, 32, 24), 14)
        c, cv = section_card(tr("disk.title"), tr("disk.sub"), "disk")
        r = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.root = QLineEdit(os.environ.get("SystemDrive", "C:") + "\\")
        self.root.setFixedWidth(260)
        r.addWidget(self.root)
        r.addWidget(button(tr("disk.pick"), None, self.pick))
        self.btn_scan = button(tr("disk.scan"), "primary", self.start)
        r.addWidget(self.btn_scan)
        r.addStretch()
        cv.addLayout(r)
        self.busy = Busy(main, cv)
        nav = hbox(margins=(14, 6, 14, 2), spacing=10)
        self.btn_up = button(tr("disk.up"), "ghost", self.up)
        self.btn_up.setEnabled(False)
        nav.addWidget(self.btn_up)
        self.crumb = label("", "rowTitle", wrap=True)
        nav.addWidget(self.crumb, 1)
        self.btn_open = button(tr("disk.open"), "ghost", lambda: self.open_path(self.path))
        self.btn_open.setEnabled(False)
        nav.addWidget(self.btn_open)
        cv.addLayout(nav)
        self.list = vbox(spacing=2)
        cv.addLayout(self.list)
        v.addWidget(c)
        fc, fv = section_card(tr("disk.files"), tr("disk.files_d"), "doc")
        self.files = vbox(spacing=2)
        fv.addLayout(self.files)
        v.addWidget(fc)
        v.addStretch()

    def pick(self):
        path = QFileDialog.getExistingDirectory(self, tr("disk.pick"), self.root.text())
        if isinstance(path, str) and path:
            self.root.setText(os.path.normpath(path))

    def start(self):
        root = self.root.text().strip() or "C:\\"

        def done(res):
            if isinstance(res, A.DiskScan):
                self.scan = res
                self.show_dir(res.root)
                self.fill_files()
                self.main.toast(tr("disk.done", n=f"{res.nfiles:,}".replace(",", " "), size=human(res.sizes.get(res.root, 0))))
        self.busy.start(lambda log, p: A.DiskScan(root).run(p), done, tr("disk.scanning", n=0, path=root))

    def show_dir(self, path: str):
        self.path = path
        sc = self.scan
        total = sc.sizes.get(path, 0) or 1
        self.crumb.setText(f"{path}   ·   {human(sc.sizes.get(path, 0))}")
        self.btn_up.setEnabled(path != sc.root)
        self.btn_open.setEnabled(True)
        clear_layout(self.list)
        items = sc.items(path)
        for p, size, is_dir in items[:40]:
            row = QFrame()
            row.setObjectName("row")
            row.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
            h = hbox(row, (14, 6, 14, 6), 12)
            name = (ntpath.basename(p.rstrip("\\")) or p) if is_dir else tr("disk.here")
            nl = label(("▸ " if is_dir and sc.children.get(p) else "") + name, "rowTitle")
            nl.setFixedWidth(300)
            h.addWidget(nl)
            bar = QProgressBar()
            bar.setObjectName("sizebar")
            bar.setTextVisible(False)
            bar.setFixedHeight(6)
            bar.setRange(0, 1000)
            bar.setValue(int(1000 * size / total))
            h.addWidget(bar, 1)
            h.addWidget(label(f"{100 * size / total:.0f}%", "desc"))
            sz = label(human(size), "value")
            sz.setFixedWidth(90)
            sz.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            h.addWidget(sz)
            if is_dir and sc.children.get(p):
                go = button(tr("disk.enter"), "ghost", lambda pp=p: self.show_dir(pp))
            else:
                go = QLabel()
            go.setFixedWidth(96)
            h.addWidget(go)
            self.list.addWidget(row)
        if not items:
            lb = label(tr("disk.empty"), "sub")
            lb.setContentsMargins(14, 4, 14, 8)
            self.list.addWidget(lb)

    def up(self):
        if self.scan and self.path and self.path != self.scan.root:
            parent = ntpath.dirname(self.path.rstrip("\\")) if "\\" in self.path else os.path.dirname(self.path)
            self.show_dir(parent if parent in self.scan.sizes else self.scan.root)

    def fill_files(self):
        clear_layout(self.files)
        for size, path in self.scan.files[:20]:
            row = QFrame()
            row.setObjectName("row")
            h = hbox(row, (14, 6, 14, 6), 12)
            pl = label(path, "desc")
            pl.setToolTip(tip_text(path))
            h.addWidget(pl, 1)
            h.addWidget(label(human(size), "value"))
            h.addWidget(button(tr("st.locate"), "ghost", lambda pp=path: self.open_path(pp, True)))
            self.files.addWidget(row)

    def open_path(self, path: str, select: bool = False):
        if not path:
            return
        if E.IS_WIN and os.path.exists(path):
            exe = SF.explorer_exe()  # 7.1.1: повний шлях — за ім'ям Windows шукала б explorer.exe і в папці програми
            subprocess.Popen([exe, "/select,", path] if select else [exe, path])
        else:
            self.main.toast(tr("toast.preview_only"), "warn")


# ───────────────────────── Старі драйвери ─────────────────────────
class DriversView(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.rows = []
        v = vbox(self, (32, 4, 32, 24), 14)
        c, cv = section_card(tr("drv.title"), tr("drv.sub"), "chip")
        r = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.btn_find = button(tr("drv.find"), "primary", self.find)
        r.addWidget(self.btn_find)
        r.addStretch()
        self.total = label("", "desc")
        r.addWidget(self.total)
        self.btn_del = button(tr("drv.delete"), "danger", self.delete)
        self.btn_del.setEnabled(False)
        r.addWidget(self.btn_del)
        cv.addLayout(r)
        self.busy = Busy(main, cv)
        self.box = vbox(spacing=2)
        cv.addLayout(self.box)
        note = label(tr("drv.note"), "desc", wrap=True)
        note.setContentsMargins(14, 6, 14, 6)
        cv.addWidget(note)
        v.addWidget(c)
        v.addStretch()

    def find(self):
        def done(res):
            if isinstance(res, list):
                self.fill(res)
        self.busy.start(lambda log, p: (log(f"[►] {tr('drv.title')}"), A.old_drivers(log))[1], done, tr("drv.searching"))

    def fill(self, items: list):
        clear_layout(self.box)
        self.rows = []
        for d in items:
            r = PickRow(f"{d['prov']} — {d['cls']}", tr("drv.row", ver=d["ver"], date=d["date"], inf=d["inf"],
                                                         orig=d["orig"]),
                        human(d["size_mb"] * 2**20) if d["size_mb"] else None, "muted", self._count)
            r.check.setChecked(True)
            r.d = d
            self.box.addWidget(r)
            self.rows.append(r)
        if not items:
            lb = label(tr("drv.none"), "sub")
            lb.setContentsMargins(14, 4, 14, 8)
            self.box.addWidget(lb)
        self._count()

    def selected(self):
        return [r.d for r in self.rows if r.check.isChecked()]

    def _count(self):
        sel = self.selected()
        mb = sum(d["size_mb"] for d in sel)
        self.total.setText(tr("drv.total", n=len(sel), size=human(mb * 2**20)) if self.rows else "")
        self.btn_del.setEnabled(bool(sel))

    def delete(self):
        sel = self.selected()
        if not sel or not Ask.ask(self, tr("drv.delete"), tr("drv.delete_q", n=len(sel)), tr("drv.delete"), "danger"):
            return
        RunDialog(self.main, tr("drv.title"), lambda log, prog: A.delete_drivers(sel, log, prog)).exec()
        self.find()
