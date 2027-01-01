"""
OptimaX — сторінки «Аналіз» і «Оптимізація» (майстер, експертне меню, перегляд змін).
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (QWidget, QFrame, QLabel, QLineEdit, QStackedWidget, QGridLayout, QProgressBar,
                             QSizePolicy)

import engine as E
import features as F
import hardware as H
import modes as MD
import sharecard as SC
from i18n import tr
import ui_kit as UKX
import ui_motion as UM
from game_ui import GroupHead, HeroCard, Readout, ScoreHero
from pages_toolhub import TILE_H, Tile
from ui_kit import (T, IMPACT_COLOR, IconChip, card_head, label, button, card, vbox, hbox, badge, style_badge, dot,
                     scroller, page_header,
                    section_card, bottom_bar, clear_layout, Switch, Ring, ProfileCard, OptionCard, Segmented, chip,
                    Ask, icon_pixmap, FlowLayout)


# ───────────────────────── рядок оптимізації ─────────────────────────
class TweakRow(QFrame):
    """Назва, позначки, статус, пояснення, «що саме зміниться», перемикач."""
    toggled = pyqtSignal(bool)
    clicked = pyqtSignal(bool)

    def __init__(self, t: E.Tweak, title: str = None, details: bool = True, impact: bool = True):
        super().__init__()
        self.t = t
        self.key = f"{t.title} {t.desc}".lower()
        self.state = "ok"
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        outer = vbox(self, (14, 10, 14, 10), 4)
        top = hbox(spacing=8)
        if impact:
            d = dot(T[IMPACT_COLOR[t.impact]], 8)
            d.setToolTip(tr(f"impact.{t.impact}"))
            top.addWidget(d)
        top.addWidget(label(title or t.title, "rowTitle"))
        for text, kind in t.badges():
            top.addWidget(badge(text, kind))
        self.applied = badge(tr("chip.applied"), "ok")
        self.applied.hide()
        top.addWidget(self.applied)
        top.addStretch()
        self.btn_details = None
        if details and t.ops:
            self.btn_details = button(tr("opt.details"), "ghost", self._toggle_details)
            top.addWidget(self.btn_details)
        self.sw = Switch()
        self.sw.setAccessibleName(title or t.title)
        self.sw.toggled.connect(self.toggled.emit)
        self.sw.clicked.connect(self.clicked.emit)
        top.addWidget(self.sw)
        outer.addLayout(top)
        self.desc = label(t.desc, "desc", wrap=True)
        outer.addWidget(self.desc)
        self.note = label("", "warnNote", wrap=True)
        self.note.setContentsMargins(0, 0, 0, 0)
        self.note.setStyleSheet("padding:0;")
        self.note.hide()
        outer.addWidget(self.note)
        self.details = None

    def _toggle_details(self):
        if self.details is None:
            self.details = label("\n".join(E.describe_ops(self.t)) or "—", "mono", wrap=True)
            self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.layout().addWidget(self.details)
            self.details.hide()
        show = self.details.isHidden()
        self.details.setVisible(show)
        self.btn_details.setText(tr("opt.hide_details") if show else tr("opt.details"))

    def set_compat(self, state: str, reason: str) -> None:
        self.state = state
        blocked = state in ("na", "block")
        self.sw.setEnabled(not blocked)
        if blocked and self.sw.isChecked():
            self.sw.setChecked(False)
        self.note.setVisible(bool(reason))
        color = T["bad"] if state == "block" else T["warn"] if state == "warn" else T["mute"]
        self.note.setStyleSheet(f"padding:0;color:{color};font-size:12px;")
        self.note.setText(("⛔ " if state == "block" else "⚠ " if state == "warn" else "") + reason)
        self.setCursor(Qt.CursorShape.ArrowCursor if blocked else Qt.CursorShape.PointingHandCursor)

    def refresh_applied(self) -> None:
        self.applied.setVisible(self.t.reversible and E.probe(self.t))

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()) \
                and self.isEnabled() and self.sw.isEnabled():
            self.sw.click()
        super().mouseReleaseEvent(e)

    def isChecked(self) -> bool:
        return self.sw.isChecked()

    def setChecked(self, on: bool) -> None:
        if self.sw.isEnabled() or not on:
            self.sw.setChecked(on)


GROUP_ICON = {"perf": "bolt", "gaming": "gamepad", "hw": "chip", "net": "globe", "laptop": "laptop", "lite": "leaf",
              "svc": "gear", "ai": "sparkle", "privacy": "shield", "explorer": "library", "visual": "palette",
              "wu": "download", "audio": "pulse", "system": "hwc", "space": "disk", "maint": "broom", "metro": "box"}


class Section(QFrame):
    changed = pyqtSignal()

    def __init__(self, gid: str, tweaks):
        super().__init__()
        self.gid = gid
        self.setObjectName("card")
        v = vbox(self, (8, 14, 8, 8), 2)
        h = card_head(tr(f"grp.{gid}"), tr(f"grp.{gid}.d"), GROUP_ICON.get(gid, "sliders"), (14, 0, 8, 8))
        self.cnt = label("", "gcount")
        h.addWidget(self.cnt)
        if gid == "metro":
            self.btn_junk = button(tr("v79.junk"), "ghost", self._junk)
            self.btn_junk.setToolTip(tr("v79.junk_d"))
            h.addWidget(self.btn_junk)
        self.btn = button(tr("opt.select_all"), "ghost", self._bulk)
        h.addWidget(self.btn)
        v.addLayout(h)
        self.rows = [TweakRow(t) for t in tweaks]
        for r in self.rows:
            r.toggled.connect(self._row_changed)
            v.addWidget(r)
        if gid == "metro":
            v.addWidget(label(tr("opt.metro_note"), "warnNote", wrap=True))
        self.update_count()

    def _row_changed(self, _=None):
        self.update_count()
        self.changed.emit()

    def visible_rows(self):
        return [r for r in self.rows if not r.isHidden() and r.sw.isEnabled()]

    def update_count(self):
        n = sum(r.isChecked() for r in self.rows)
        self.cnt.setText(tr("opt.count", n=n, total=len(self.rows)))
        vis = self.visible_rows()
        self.btn.setText(tr("opt.clear_all") if vis and all(r.isChecked() for r in vis) else tr("opt.select_all"))

    def _bulk(self):
        vis = self.visible_rows()
        on = not all(r.isChecked() for r in vis)
        for r in vis:
            r.setChecked(on)

    def _junk(self):
        ids = set(E.junk_apps())
        for r in self.visible_rows():
            if r.t.id in ids:
                r.setChecked(True)

    def filter(self, q: str) -> int:
        shown = 0
        for r in self.rows:
            m = not q or q in r.key
            r.setHidden(not m)
            shown += m
        self.update_count()
        return shown


# ───────────────────────── експертне меню ─────────────────────────
class ExpertView(QWidget):
    changed = pyqtSignal()

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.profile = None
        self.rows: dict = {}
        self.sections: list = []
        self.group = None
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        pr = hbox(spacing=10)
        self.pcards = {}
        for pd in E.PROFILES:
            c = ProfileCard(pd)
            c.clicked.connect(lambda _=False, k=pd["key"]: self.apply_profile(k))
            pr.addWidget(c)
            self.pcards[pd["key"]] = c
        v.addLayout(pr)
        self.pdesc = label(tr("opt.profile_hint"), "note", wrap=True)
        v.addWidget(self.pdesc)
        legend = hbox(spacing=14)
        for imp in ("habits", "medium", "safe"):
            legend.addWidget(dot(T[IMPACT_COLOR[imp]], 8))
            legend.addWidget(label(tr(f"impact.{imp}"), "muted"))
        legend.addStretch()
        v.addLayout(legend)
        self.chips = {}
        # чипи двома частинами: «Швидкість» (видно в замірах) і «Зручність і приватність» (не про FPS)
        # разові дії (maint) — лише на сторінці «Очищення»: це не налаштування, які вмикають і відкочують
        kinds = {k: [g for g in gs if g != "maint"] for k, gs in E.GROUP_KINDS.items()}
        for kind, gids in kinds.items():
            roww = QWidget()
            fl = FlowLayout(roww)
            fl.setContentsMargins(0, 0, 0, 0)
            if kind == "speed":
                c = chip(tr("opt.all"))
                c.clicked.connect(lambda _=False: self.set_group(None))
                fl.addWidget(c)
                self.chips[None] = c
            cap = label(tr(f"kind.{kind}"), "muted")
            cap.setContentsMargins(8, 6, 4, 0)
            fl.addWidget(cap)
            for gid in gids:
                c = chip(tr(f"grp.{gid}"))
                c.clicked.connect(lambda _=False, g=gid: self.set_group(g))
                fl.addWidget(c)
                self.chips[gid] = c
            v.addWidget(roww)
        self.chips[None].setChecked(True)
        self.kind_heads = {}
        for gid in sum(kinds.values(), []):
            kind = E.group_kind(gid)
            if kind not in self.kind_heads:  # заголовок частини перед її першою групою
                hw_ = QWidget()
                hv = vbox(hw_, (0, 10, 0, 0), 2)
                hv.addWidget(label(tr(f"kind.{kind}"), "h1"))
                hv.addWidget(label(tr(f"kind.{kind}.d"), "sub", wrap=True))
                v.addWidget(hw_)
                self.kind_heads[kind] = hw_
            # прибрані в 6.9 — лише якщо вже застосовані: видно, що це, і що краще відкотити (у «Резервних копіях»)
            # кольори виділення (custom) — не перемикачі: застосовані раніше видно й відкочуються в «Резервних копіях»
            items = [t for t in E.TWEAKS if t.group == gid and not t.custom and (not t.retired or E.JOURNAL.has(t.id))]
            sec = Section(gid, items)
            sec.changed.connect(self._changed)
            for r in sec.rows:
                self.rows[r.t.id] = r
                r.clicked.connect(lambda on, tid=r.t.id: self._user_toggled(tid, on))
            self.sections.append(sec)
            v.addWidget(sec)
        self.empty = label(tr("opt.nothing_found"), "sub")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.hide()
        v.addWidget(self.empty)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        bar, bh = bottom_bar()
        self.count = label("", "sub")
        bh.addWidget(self.count)
        bh.addStretch()
        self.btn_clear = button(tr("opt.clear_all"), None, self.clear)
        bh.addWidget(self.btn_clear)
        self.btn_review = button(tr("opt.review"), "primary", lambda: page.show_review(self.selected(), "expert"))
        bh.addWidget(self.btn_review)
        outer.addWidget(bar)
        self.query = ""
        self.refresh_applied()
        self._changed()

    def selected(self):
        return [tid for tid, r in self.rows.items() if r.isChecked()]

    def _user_toggled(self, tid: str, on: bool):
        """Увімкнули пункт, що суперечить уже вибраному (наприклад, «Тихий режим» і «Агресивний Turbo»), —
        вимикаємо інший, щоб в одному пакеті не опинилися зміни, які перезаписують одна одну."""
        if not on:
            return
        for other in sorted(E.conflicts_of(tid)):
            r = self.rows.get(other)
            if r and r.isChecked():
                r.setChecked(False)
                self.page.main.toast(tr("opt.conflict_off", title=E.entry_title(tid), other=E.entry_title(other)),
                                     "warn")

    def set_selected(self, ids) -> None:
        wanted = set(ids)
        for tid, r in self.rows.items():
            r.setChecked(tid in wanted)
        self._changed()

    def _changed(self):
        n = len(self.selected())
        self.count.setText(tr("opt.selected", n=n, total=len(self.rows)))
        self.btn_review.setEnabled(n > 0)
        self.btn_clear.setEnabled(n > 0)
        self.btn_review.setText(tr("opt.review_n", n=n) if n else tr("opt.review"))
        self.changed.emit()

    def clear(self):
        self.profile = None
        for r in self.rows.values():
            r.setChecked(False)
        self._mark_profiles()

    def _mark_profiles(self):
        for k, c in self.pcards.items():
            c.set_active(k == self.profile)
        if self.profile:
            self.pdesc.setText(tr(f"prof.{self.profile}.desc"))
            self.pdesc.setStyleSheet(f"border-left:3px solid {T['acc']};")
        else:
            self.pdesc.setText(tr("opt.profile_hint"))
            self.pdesc.setStyleSheet("")

    def apply_profile(self, key: str):
        if self.profile == key:
            self.clear()
            return
        if not self.page.main.hw:  # 7.9 (аудит): без заліза профіль відмітив би ноутбуку «максимум процесора»
            self.page.main.toast(tr("home.analyzing"), "warn")
            return
        self.profile = key
        hw = getattr(self, "hw", None) or {}
        skipped = 0
        for r in self.rows.values():
            want = key in r.t.p and r.state not in ("na", "block")
            # 7.9: профіль вибирає лише те, що ще не діє, і те, що автоматичний план узяв би на цьому залізі
            # (на Ryzen — без «Максимальної продуктивності» й заборони паркування ядер: E.auto_ok)
            if want and ((r.t.reversible and E.probe(r.t)) or not E.auto_ok(r.t, hw)):
                want = False
                skipped += 1
            r.setChecked(want)
        self._mark_profiles()
        if skipped:
            self.pdesc.setText(self.pdesc.text() + "\n" + tr("v79.prof_skipped", n=skipped))
        self._changed()

    def set_group(self, gid):
        self.group = gid
        for g, c in self.chips.items():
            c.setChecked(g == gid)
        self._apply_filter()

    def filter_text(self, text: str):
        self.query = text.strip().lower()
        self._apply_filter()

    def _apply_filter(self):
        shown = 0
        kinds = set()
        for sec in self.sections:
            n = sec.filter(self.query)
            vis = n > 0 and (self.group is None or self.group == sec.gid)
            sec.setHidden(not vis)
            shown += n if vis else 0
            if vis:
                kinds.add(E.group_kind(sec.gid))
        for kind, head in self.kind_heads.items():
            head.setVisible(kind in kinds)
        self.empty.setVisible(shown == 0)

    def refresh_applied(self):
        for r in self.rows.values():
            r.refresh_applied()

    def set_hw(self, hw: dict):
        self.hw = hw or {}
        for r in self.rows.values():
            r.set_compat(*E.compat(r.t, hw))
        rec = hw.get("profile")
        for k, c in self.pcards.items():
            c.set_recommended(k == rec)
        for sec in self.sections:
            sec.update_count()
        self._changed()


# ───────────────────────── режими ─────────────────────────
MODE_ICON = {"safe": "shield", "gaming": "gamepad", "lowend": "chip", "manual": "sliders"}


class ModeCard(QFrame):
    """Режим: назва, для кого, скільки змін підходить саме цьому ПК, кнопка «Переглянути план»."""

    def __init__(self, view, mode: str):
        super().__init__()
        self.view, self.mode = view, mode
        self.setObjectName("card")
        v = vbox(self, (22, 18, 22, 18), 8)
        top = hbox(spacing=10)
        self.chip = IconChip(MODE_ICON[mode])
        top.addWidget(self.chip)
        top.addWidget(label(tr(f"mode.{mode}.t"), "h2"))
        self.rec = badge(tr("mode.rec"), "ok")
        self.rec.hide()
        top.addWidget(self.rec)
        top.addStretch()
        v.addLayout(top)
        v.addWidget(label(tr(f"mode.{mode}.sub"), "rowTitle", wrap=True))
        v.addWidget(label(tr(f"mode.{mode}.d"), "desc", wrap=True))
        self.count = label("", "muted", wrap=True)
        v.addWidget(self.count)
        v.addStretch()
        b = hbox(spacing=8)
        self.btn = button(tr("mode.open_expert") if mode == "manual" else tr("mode.view"), None,
                          lambda: view.choose(mode))
        b.addWidget(self.btn)
        self.btn_why = button("", "ghost", lambda: view.show_why(mode))
        self.btn_why.hide()
        b.addWidget(self.btn_why)
        b.addStretch()
        v.addLayout(b)

    def set_plan(self, p: dict, recommended: bool):
        self.rec.setVisible(recommended)
        self.chip.set_on(recommended)
        # 6.18: одна основна (червона) кнопка на екрані — у рекомендованого режиму, решта — звичайні
        self.btn.setObjectName("primary" if recommended and self.mode != "manual" else "")
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)
        if self.mode == "manual":
            self.count.setText(tr("mode.manual.count"))
            return
        text = tr("mode.count", n=len(p["ids"]))
        if p.get("proven"):
            text += " · " + tr("mode.proven", n=len(p["proven"]))
        if p.get("pack"):
            text += " · " + tr("mode.pack", n=len(p["pack"]))
        if p.get("smart"):
            text += "\n" + tr("mode.smart_note")
        self.count.setText(text)
        self.btn.setEnabled(bool(p["ids"]))
        self.btn_why.setVisible(bool(p["excluded"]))
        self.btn_why.setText(tr("mode.why", n=len(p["excluded"])))


class ModesView(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.plans = {}
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        lr = hbox(spacing=10)
        self.limit = label("", "desc", wrap=True)
        lr.addWidget(self.limit, 1)
        lr.addWidget(button(tr("mode.diag_btn"), "ghost", lambda: page.main.go("diagnose")))
        v.addLayout(lr)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        self.cards = {}
        for i, m in enumerate(MD.MODES):
            c = ModeCard(self, m)
            self.cards[m] = c
            grid.addWidget(c, i // 2, i % 2)
        v.addLayout(grid)
        self.why_card, wv = section_card(tr("mode.why_t"), tr("mode.why_sub"), "search")
        self.why_box = vbox(spacing=2)
        wv.addLayout(self.why_box)
        self.why_card.hide()
        v.addWidget(self.why_card)
        v.addStretch(1)  # 7.9: увесь запас висоти — вниз; без ваги картки режимів розтягувалися порожнечею
        outer.addWidget(scroller(body), 1)

    def refresh(self, hw: dict = None):
        hw = hw or self.page.main.hw or {}
        bn = MD.latest_bottleneck()
        applied = list(E.JOURNAL.data["applied"])
        self.plans = {m: MD.plan(m, hw, bn, applied=applied) for m in MD.MODES}
        rec = MD.recommended(hw) if hw else None
        for m, c in self.cards.items():
            c.set_plan(self.plans[m], m == rec)
        main = (self.plans.get("gaming") or {}).get("limit")
        if main:
            self.limit.setText(tr("mode.limit", what=tr(f"lim.{main}")))
        elif bn.get("main"):
            self.limit.setText(tr("mode.limit_weak", what=tr(f"lim.{bn['main']}")))
        else:
            self.limit.setText(tr("mode.limit_none"))

    def choose(self, mode: str):
        F.CFG["opt_mode"] = mode
        if mode == "manual":
            self.page.expert.clear()
            self.page.set_mode(2)
            return
        if not self.page.main.hw:  # 7.9 (аудит): без заліза план вважав би ноутбук настільним ПК
            self.page.main.toast(tr("home.analyzing"), "warn")
            return
        p = self.plans.get(mode) or MD.plan(mode, self.page.main.hw)
        self.page.show_review(p["ids"], "modes")
        self.page.review.sw_smart.set_quiet(bool(p.get("smart")))
        self.page.review.sw_trial.set_quiet(False)

    def show_why(self, mode: str):
        p = self.plans.get(mode) or {}
        clear_layout(self.why_box)
        head = label(tr(f"mode.{mode}.t"), "rowTitle")
        head.setContentsMargins(14, 0, 14, 4)
        self.why_box.addWidget(head)
        for e in p.get("excluded", [])[:40]:
            r = hbox(margins=(14, 2, 14, 2), spacing=10)
            r.addWidget(dot(T["warn"] if e["why"] in ("harmful", "hot", "conflict") else T["mute"], 8), 0,
                        Qt.AlignmentFlag.AlignVCenter)
            r.addWidget(label(E.entry_title(e["id"]), "rowTitle"))
            kw = dict(e.get("kw") or {})
            if "limit" in kw:
                kw["limit"] = tr(f"lim.{kw['limit']}")
            if "other" in kw:
                kw["other"] = E.entry_title(kw["other"])
            r.addWidget(label(tr(f"why.{e['why']}", **kw), "desc", wrap=True), 1)
            self.why_box.addLayout(r)
        self.why_card.show()


# ───────────────────────── майстер ─────────────────────────
class WizardView(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.ans = F.wizard_defaults({})
        self.i = 0
        self.picked = set()  # питання, на які людина відповіла сама
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 8, 32, 24), 14)
        top = hbox(spacing=10)
        self.step = label("", "muted")
        top.addWidget(self.step)
        top.addStretch()
        v.addLayout(top)
        self.prog = QProgressBar()
        self.prog.setTextVisible(False)
        self.prog.setFixedHeight(6)
        v.addWidget(self.prog)
        v.addSpacing(6)
        self.q = label("", "h1", wrap=True)
        v.addWidget(self.q)
        self.hint = label("", "sub", wrap=True)
        v.addWidget(self.hint)
        v.addSpacing(4)
        self.opts_box = vbox(spacing=10)
        v.addLayout(self.opts_box)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        bar, bh = bottom_bar()
        self.btn_back = button(tr("btn.back"), None, self.back)
        bh.addWidget(self.btn_back)
        bh.addStretch()
        self.btn_next = button(tr("btn.next"), "primary", self.next)
        bh.addWidget(self.btn_next)
        outer.addWidget(bar)
        self.cards = []

    def steps(self):
        res = []
        for q in F.WIZARD:
            cond = q.get("when")
            if cond and self.ans.get(cond[0]) not in cond[1]:
                continue
            res.append(q)
        return res

    def start(self, hw: dict):
        self.ans = F.wizard_defaults(hw or {})
        self.hw = hw or {}
        self.picked = set()
        self.i = 0
        self.render()

    def set_hw(self, hw: dict):
        # 7.9 (аудит): аналіз закінчився посеред майстра — нові типові відповіді, але вибране людиною й крок лишаються
        self.hw = hw or {}
        self.ans = {**F.wizard_defaults(self.hw), **{k: self.ans[k] for k in self.picked}}
        self.render()

    def render(self):
        steps = self.steps()
        self.i = max(0, min(self.i, len(steps) - 1))
        q = steps[self.i]
        qid = q["id"]
        self.step.setText(tr("wz.step", i=self.i + 1, n=len(steps)))
        self.prog.setRange(0, len(steps))
        self.prog.setValue(self.i + 1)
        self.q.setText(tr(f"wz.{qid}.q"))
        hint = tr(f"wz.{qid}.h")
        if qid == "device" and getattr(self, "hw", None):
            hint = tr("wz.device.detected", dev=tr(f"wz.device.{self.hw.get('device', 'gaming')}")) + " " + hint
        self.hint.setText(hint)
        clear_layout(self.opts_box)
        self.cards = []
        multi = q.get("multi", False)
        cur = self.ans.get(qid)
        for opt in q["opts"]:
            c = OptionCard(tr(f"wz.{qid}.{opt}"), tr(f"wz.{qid}.{opt}.d"), multi)
            c.setChecked(opt in (cur or []) if multi else opt == cur)
            c.clicked.connect(lambda _=False, o=opt, m=multi, q_=qid: self.pick(q_, o, m))
            self.opts_box.addWidget(c)
            self.cards.append((opt, c))
        self.btn_back.setEnabled(self.i > 0)
        self.btn_next.setText(tr("wz.make_plan") if self.i == len(steps) - 1 else tr("btn.next"))

    def pick(self, qid: str, opt: str, multi: bool):
        self.picked.add(qid)
        if multi:
            cur = set(self.ans.get(qid) or [])
            cur.symmetric_difference_update({opt})
            self.ans[qid] = sorted(cur)
        else:
            self.ans[qid] = opt
        for o, c in self.cards:
            c.setChecked(o in self.ans[qid] if multi else o == self.ans[qid])

    def back(self):
        self.i -= 1
        self.render()

    def next(self):
        if self.i >= len(self.steps()) - 1:
            if not self.page.main.hw:  # 7.9 (аудит): як у режимах — без аналізу плану немає
                self.page.main.toast(tr("home.analyzing"), "warn")
                return
            self.page.show_review(F.build_plan(self.ans, self.page.main.hw), "wizard")
            return
        self.i += 1
        self.render()


# ───────────────────────── перегляд змін ─────────────────────────
class ReviewRow(QFrame):
    def __init__(self, t: E.Tweak, hw: dict, conflict: str = None):
        super().__init__()
        self.t = t
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        h = hbox(self, (14, 10, 14, 10), 14)
        v = vbox(spacing=3)
        top = hbox(spacing=8)
        top.addWidget(label(t.title, "rowTitle"))
        for text, kind in t.badges():
            top.addWidget(badge(text, kind))
        top.addStretch()
        v.addLayout(top)
        v.addWidget(label(t.desc, "desc", wrap=True))
        state, reason = E.compat(t, hw)
        if reason:
            n = label(("⚠ " if state == "warn" else "") + reason, "desc", wrap=True)
            n.setStyleSheet(f"color:{T['warn']};")
            v.addWidget(n)
        if conflict:  # суперечить уже застосованому чи вибраному вище — у пакеті буде пропущено
            n = label("⊘ " + tr("rv.conflict", other=E.entry_title(conflict)), "desc", wrap=True)
            n.setStyleSheet(f"color:{T['warn']};")
            v.addWidget(n)
        # 7.9: уже застосовано (план майстра, режим, профіль) — видно одразу, і повторно не застосовується
        self.done = bool(t.reversible and E.probe(t))
        if self.done:
            top.insertWidget(top.count() - 1, badge(tr("chip.applied"), "ok"))
            v.addWidget(label(tr("v79.rv_done"), "desc", wrap=True))
        h.addLayout(v, 1)
        self.sw = Switch()
        self.sw.setAccessibleName(t.title)
        self.sw.set_quiet(not conflict and not self.done)
        self.sw.setEnabled(not self.done)
        h.addWidget(self.sw, 0, Qt.AlignmentFlag.AlignVCenter)
        if self.done:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()) \
                and self.sw.isEnabled():
            self.sw.click()
        super().mouseReleaseEvent(e)


class ReviewView(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.source = "expert"
        self.rows = []
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)
        v.addWidget(label(tr("rv.title"), "h2"))
        v.addWidget(label(tr("rv.sub"), "sub", wrap=True))
        self.legend = hbox(spacing=14)
        v.addLayout(self.legend)
        self.sections = {}
        for imp in ("habits", "medium", "safe"):
            c = card()
            cv = vbox(c, (8, 14, 8, 8), 2)
            head = hbox(margins=(14, 0, 14, 6), spacing=10)
            head.addWidget(dot(T[IMPACT_COLOR[imp]], 10))
            head.addWidget(label(tr(f"rv.{imp}"), "h2"))
            head.addStretch()
            cv.addLayout(head)
            sub = label(tr(f"rv.{imp}.d"), "desc", wrap=True)
            sub.setContentsMargins(14, 0, 14, 6)
            cv.addWidget(sub)
            box = vbox(spacing=2)
            cv.addLayout(box)
            v.addWidget(c)
            self.sections[imp] = (c, box)
        opts = card()
        ov = vbox(opts, (22, 16, 22, 16), 10)
        ov.addWidget(label(tr("rv.options"), "h2"))
        r1 = hbox(spacing=12)
        self.sw_rp = Switch()
        self.sw_rp.set_quiet(True)
        r1.addWidget(self.sw_rp)
        r1.addWidget(label(tr("rv.restore_point"), "rowTitle"), 1)
        ov.addLayout(r1)
        r2 = hbox(spacing=12)
        self.sw_sfc = Switch()
        r2.addWidget(self.sw_sfc)
        r2.addWidget(label(tr("rv.sfc"), "rowTitle"), 1)
        ov.addLayout(r2)
        r3 = hbox(spacing=12)
        self.sw_trial = Switch()
        r3.addWidget(self.sw_trial)
        tv = vbox(spacing=1)
        tv.addWidget(label(tr("rv.trial"), "rowTitle"))
        tv.addWidget(label(tr("rv.trial_d"), "desc", wrap=True))
        r3.addLayout(tv, 1)
        ov.addLayout(r3)
        r4 = hbox(spacing=12)
        self.sw_smart = Switch()
        r4.addWidget(self.sw_smart)
        sv = vbox(spacing=1)
        sv.addWidget(label(tr("rv.smart"), "rowTitle"))
        sv.addWidget(label(tr("rv.smart_d"), "desc", wrap=True))
        r4.addLayout(sv, 1)
        ov.addLayout(r4)
        self.sw_smart.toggled.connect(lambda on: on and self.sw_trial.set_quiet(False))
        self.sw_trial.toggled.connect(lambda on: on and self.sw_smart.set_quiet(False))
        ov.addWidget(label(tr("rv.backup_note"), "desc", wrap=True))
        v.addWidget(opts)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        bar, bh = bottom_bar()
        bh.addWidget(button(tr("btn.back"), None, lambda: page.back_from_review()))
        bh.addStretch()
        self.count = label("", "sub")
        bh.addWidget(self.count)
        self.btn_apply = button(tr("rv.apply"), "primary", self.apply)
        bh.addWidget(self.btn_apply)
        outer.addWidget(bar)

    def set_plan(self, ids, source: str, hw: dict):
        self.source = source
        self.rows = []
        for imp, (c, box) in self.sections.items():
            clear_layout(box)
        counts = {"habits": 0, "medium": 0, "safe": 0}
        clash = dict(E.resolve_conflicts([i for i in ids if i in E.BY_ID])[1])
        for tid in ids:
            t = E.BY_ID.get(tid)
            if not t:
                continue
            r = ReviewRow(t, hw, clash.get(tid))
            r.sw.toggled.connect(lambda _=False: self._count())
            self.sections[t.impact][1].addWidget(r)
            self.rows.append(r)
            counts[t.impact] += 1
        for imp, (c, _box) in self.sections.items():
            c.setVisible(counts[imp] > 0)
        clear_layout(self.legend)
        for imp in ("habits", "medium", "safe"):
            self.legend.addWidget(dot(T[IMPACT_COLOR[imp]], 8))
            self.legend.addWidget(label(f"{tr('rv.' + imp)}: {counts[imp]}", "muted"))
        done = sum(1 for r in self.rows if r.done)
        if done:  # 7.9: скільки з плану вже діє
            self.legend.addWidget(label(tr("v79.rv_done_n", n=done), "muted"))
        self.legend.addStretch()
        self._count()

    def selected(self):
        return [r.t.id for r in self.rows if r.sw.isChecked()]

    def refresh_applied(self):
        """7.9 (аудит): після застосування чи відкату — нові позначки «Застосовано»; решта вибору лишається."""
        if all(r.done == bool(r.t.reversible and E.probe(r.t)) for r in self.rows):
            return
        keep = {r.t.id: r.sw.isChecked() for r in self.rows if not r.done}
        self.set_plan([r.t.id for r in self.rows], self.source, self.page.main.hw or {})
        for r in self.rows:
            if not r.done and r.t.id in keep:
                r.sw.set_quiet(keep[r.t.id])
        self._count()

    def _count(self):
        n = len(self.selected())
        self.count.setText(tr("rv.count", n=n))
        self.btn_apply.setEnabled(n > 0)
        self.btn_apply.setText(tr("rv.apply_n", n=n) if n else tr("rv.apply"))

    def apply(self):
        self.page.main.start_apply(self.selected(), self.sw_rp.isChecked(), self.sw_sfc.isChecked(),
                                   trial=self.sw_trial.isChecked(), smart=self.sw_smart.isChecked())


class OptimizePage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        self.seg = Segmented([tr("opt.mode_modes"), tr("opt.mode_wizard"), tr("opt.mode_expert")])
        self.seg.changed.connect(self.set_mode)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("opt.search"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(240)
        right = QWidget()
        rh = hbox(right, spacing=10)
        rh.addWidget(self.search)
        rh.addWidget(self.seg)
        outer.addWidget(page_header(tr("nav.optimize"), tr("opt.sub"), right))
        self.stack = QStackedWidget()
        self.modes = ModesView(self)
        self.wizard = WizardView(self)
        # 6.14: експертне меню (≈130 рядків, найважча частина вікна) будується при першому зверненні, а не під час
        # запуску: на слабкому ноутбуці це ≈1 с, коли інтерфейс не відповідає. До того на його місці — порожня заглушка.
        self._expert = None
        self._expert_slot = QWidget()
        self.review = ReviewView(self)
        for w in (self.modes, self.wizard, self._expert_slot, self.review):
            self.stack.addWidget(w)
        outer.addWidget(self.stack, 1)
        self.search.textChanged.connect(self._search)
        self.mode = 0
        self.set_mode(0)

    @property
    def expert(self) -> "ExpertView":
        if self._expert is None:
            ex = ExpertView(self)
            i = self.stack.indexOf(self._expert_slot)
            self.stack.insertWidget(i, ex)
            self.stack.removeWidget(self._expert_slot)
            self._expert_slot.deleteLater()
            self._expert = ex
            if self.main.hw:
                ex.set_hw(self.main.hw)
        return self._expert

    # вкладки: 0 — режими, 1 — майстер, 2 — експерт
    def _search(self, text: str):
        if text and self.mode != 2:
            self.seg.select(2)
            self.set_mode(2)
        self.expert.filter_text(text)

    def set_mode(self, i: int):
        self.mode = i
        self.seg.select(i)
        self.stack.setCurrentWidget(self.expert if i == 2 else (self.modes, self.wizard)[i])
        self.search.setVisible(i == 2)
        if i == 0:
            self.modes.refresh()
        elif i == 1:
            self.wizard.start(self.main.hw)

    def show_review(self, ids, source: str):
        if not ids:
            Ask.info(self, tr("rv.empty_t"), tr("rv.empty_d"))
            return
        self.review.set_plan(ids, source, self.main.hw or {})
        self.stack.setCurrentWidget(self.review)
        self.search.hide()

    def back_from_review(self):
        if self.review.source == "home":  # 7.9 (аудит): прийшли з «Ще змін: N» — назад на дашборд, а не в «Експерт»
            self.set_mode(0)
            self.main.go("home")
            return
        if self.review.source == "wizard":  # 7.9 (аудит): без set_mode — той починає майстер спочатку
            self.stack.setCurrentWidget(self.wizard)
            self.wizard.i = len(self.wizard.steps()) - 1
            self.wizard.render()
            return
        self.set_mode({"modes": 0}.get(self.review.source, 2))

    def open_profile(self, key: str):
        """Відкрити експертне меню з відміченим профілем."""
        self.set_mode(2)
        if self.expert.profile != key:
            self.expert.apply_profile(key)

    def set_hw(self, hw: dict):
        if self._expert is not None:  # ще не збудоване — отримає залізо під час побудови
            self._expert.set_hw(hw)
        if self.mode == 0 and self.stack.currentWidget() is self.modes:
            self.modes.refresh(hw)
        if self.mode == 1:
            self.wizard.set_hw(hw)

    def refresh(self):
        if self._expert is not None:  # ще не збудоване — стан застосованих прочитає під час побудови
            self._expert.refresh_applied()
        if self.stack.currentWidget() is self.modes:
            self.modes.refresh()
        elif self.stack.currentWidget() is self.review:
            self.review.refresh_applied()


# ───────────────────────── сторінка «Аналіз» ─────────────────────────
class AxisTile(Tile):
    """7.9: складова оцінки плиткою, як в «Іграх»: значок, бали праворуч, назва, що саме. Червоні значок і риска зліва —
    лише там, де є що покращити; натискання веде туди, де це роблять (go), а без go плитка не натискається."""

    def __init__(self, icon: str, title: str):
        super().__init__("", icon, title, "")
        self.go, self.v, self.weak = None, 0.0, False
        self._k = 0.0
        self._ka = UM.Anim(self, self._set_k, 1000, UM.OUT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(TILE_H)
        self.setMinimumWidth(120)
        self.clicked.connect(lambda: self.go and self.go())
        self.set_axis(None, "")

    def _set_k(self, k: float) -> None:
        self._k = k
        self.update()

    def set_axis(self, v, desc: str, go=None, tip: str = "") -> None:
        """v — частка 0…1 (None — ще рахуємо)."""
        self.v, self.desc, self.go = v, desc, go
        self.weak = v is not None and v * 100 < SCORE_ZONES[1][0]
        self.setCursor(Qt.CursorShape.PointingHandCursor if go else Qt.CursorShape.ArrowCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus if go else Qt.FocusPolicy.NoFocus)
        self.setToolTip(tip or desc)
        self.setAccessibleName(self.title if v is None else f"{self.title}: {round(v * 100)}")
        self.setAccessibleDescription(tip or desc)
        self._ka.to(1.0, 0.0) if v is not None else self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k, hov = self._k if self.weak else 0.0, self.hov if self.go else 0.0
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        edge = UKX.mix(QColor(T["line"]), QColor(T["line3"]), max(hov, 0.45 * k))
        p.setPen(QPen(QColor(T["acc"]) if self.hasFocus() else edge, 1.2))
        p.setBrush(UKX.mix(QColor(T["surf"]), QColor(T["hover"]), max(hov * 0.6, 0.18 * k)))
        p.drawRoundedRect(r, 14, 14)
        p.setPen(Qt.PenStyle.NoPen)
        if k > 0.01:
            p.setBrush(QColor(T["acc"]))
            p.drawRoundedRect(QRectF(1, r.center().y() - 14 * k, 3, 28 * k), 1.5, 1.5)
        ib = QRectF(18, 18, 40, 40)
        p.setBrush(QColor(T["surf2"]))
        p.drawRoundedRect(ib, 10, 10)
        p.setBrush(UKX.qc("acc", int(38 * k)))
        p.drawRoundedRect(ib, 10, 10)
        p.drawPixmap(27, 27, icon_pixmap(self.icon_name, T["acc_h"] if k > 0.5 else T["sub"], 22))
        p.setPen(QColor(T["text"]))
        p.setFont(UKX.make_font(22, mono=True))
        p.drawText(QRectF(60, 18, r.width() - 76, 40), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   "—" if self.v is None else f"{self.v * 100 * self._k:.0f}")
        p.setFont(UKX.make_font(15, QFont.Weight.DemiBold))
        p.drawText(QRectF(18, 66, r.width() - 30, 22), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(self.title, Qt.TextElideMode.ElideRight, int(r.width() - 30)))
        self._paint_desc(p, r)
        p.end()


METRIC_ROWS = [("boot_ms", "ba.boot", True), ("processes", "ba.processes", True), ("services", "ba.services", True),
               ("ram_used_gb", "ba.ram", True), ("startup", "ba.startup", True), ("disk_free_gb", "ba.disk", False)]


def fmt_metric(key: str, v) -> str:
    if v is None:
        return "—"
    if key == "boot_ms":
        return tr("u.sec", v=f"{v / 1000:.1f}")
    if key in ("ram_used_gb", "disk_free_gb"):
        return tr("u.gb", v=f"{v:.1f}")
    return str(int(v))


def perf_axes(hw: dict, an: dict, checks: list, stats: dict) -> list:
    """Складові оцінки продуктивності (плитки на головній): [(ключ, частка 0…1)]. Лише те, що OptimaX справді
    перевірив: застосовані рекомендовані оптимізації, приватність, перевірка збірки, баланс заліза, пам'ять, диск."""
    warns = len([c for c in checks if c["level"] == "warn"])
    infos = len([c for c in checks if c["level"] == "info"])
    build = max(0.0, 1.0 - 0.18 * warns - 0.05 * infos)
    balance = 1.0 if an.get("neck") == "none" else 0.55
    load = stats.get("ram", 0.5)
    mem = max(0.2, 1.0 - max(0.0, load - 0.55) * 1.6)
    if (hw.get("ram_gb") or 16) < 7.5:
        mem = min(mem, 0.45)
    disk = 1.0
    if stats.get("disk_total"):
        disk = max(0.15, min(1.0, stats["disk_free"] / stats["disk_total"] * 4))
    if hw.get("hdd"):
        disk = min(disk, 0.55)
    return [("opt", an["opt"] / 100), ("privacy", an["privacy"] / 100), ("build", build), ("balance", balance),
            ("memory", mem), ("disk", disk)]


AXIS_ICONS = {"opt": "bolt", "privacy": "shield", "build": "check", "balance": "sliders", "memory": "ram",
              "disk": "disk"}
SCORE_WEIGHTS = {"opt": 0.35, "privacy": 0.10, "build": 0.20, "balance": 0.15, "memory": 0.10, "disk": 0.10}


SCORE_ZONES = ((0, "low"), (65, "good"), (85, "great"))  # від якої оцінки який висновок


def perf_score(axes: list) -> int:
    return round(100 * sum(SCORE_WEIGHTS[k] * v for k, v in axes))


def plan_left(hw: dict, an: dict) -> list:
    """7.9 (аудит 2): що лишилося застосувати з плану, який відкриває «Оптимізувати» (Main.quick_optimize). Раніше
    «Ще змін» рахувалися з іншого переліку (analyze), і кнопка поруч показувала інше число."""
    mode = MD.for_purpose(F.CFG["purpose"], hw) or "gaming"
    ids = MD.plan(mode, hw, applied=list(E.JOURNAL.data["applied"]))["ids"]
    known, left = set(an.get("recommended") or []), set(an.get("left_ids") or [])
    return [i for i in ids if (i in left if i in known else not E.probe(E.BY_ID[i]))]


def score_after(axes: list, left_ids: list, an: dict = None):
    """7.9: якою стане оцінка, якщо застосувати решту рекомендованих змін (None — змін не лишилося). Рахує лише те, що
    вони справді змінюють: оптимізацію й свою частку приватності; збірка, баланс, пам'ять і диск — як є.
    7.9 (аудит 2): an — аналіз: рекомендоване, чого в плані немає, так і лишиться, тож 100 за оптимізацію не буде."""
    if not left_ids:
        return None
    priv = [t.id for t in E.TWEAKS if t.group == "privacy"]
    gain = len(set(priv) & set(left_ids)) / len(priv) if priv else 0.0
    rec = (an or {}).get("recommended") or []
    opt = 1 - len(set(an["left_ids"]) - set(left_ids)) / len(rec) if rec else 1.0
    return perf_score([(k, max(v, opt) if k == "opt" else min(1.0, v + gain) if k == "privacy" else v) for k, v in axes])


class HomePage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.axes = []
        self.score = None
        outer = vbox(self)
        body = QWidget()
        v = vbox(body, (32, 24, 32, 24), 16)
        self._outer_v = v

        # заголовок дашборда
        head = hbox(spacing=12)
        hv = vbox(spacing=3)
        self.h_title = label(tr("dash.title"), "h1")
        self.h_sub = label(tr("dash.sub"), "sub", wrap=True)
        hv.addWidget(self.h_title)
        hv.addWidget(self.h_sub)
        head.addLayout(hv, 1)
        self.btn_an = button(tr("home.reanalyze"), None, main.run_analysis)
        head.addWidget(self.btn_an, 0, Qt.AlignmentFlag.AlignVCenter)
        # 7.2.1: кнопка в шапці — перемикач в обидва боки. Раніше в простому вигляді вона й далі казала «Простий
        # вигляд» і нічого не робила, а «Усі можливості» губилася сірим текстом у кутку картки — люди думали, що
        # назад не повернутися.
        self.btn_view = button(tr("home.s.simple"), "ghost", lambda: main.apply_simple(not F.CFG["simple_ui"]))
        head.addWidget(self.btn_view, 0, Qt.AlignmentFlag.AlignVCenter)
        v.addLayout(head)

        # сповіщення: пробний режим і сторож налаштувань
        self.banner = QFrame()
        self.banner.setObjectName("bannerWarn")
        bh0 = hbox(self.banner, (18, 12, 18, 12), 12)
        bv0 = vbox(spacing=3)
        self.banner_t = label("", "h3")
        self.banner_d = label("", "desc", wrap=True)
        bv0.addWidget(self.banner_t)
        bv0.addWidget(self.banner_d)
        bh0.addLayout(bv0, 1)
        self.banner_b1 = button("", "primary")
        self.banner_b2 = button("", None)
        bh0.addWidget(self.banner_b1, 0, Qt.AlignmentFlag.AlignVCenter)
        bh0.addWidget(self.banner_b2, 0, Qt.AlignmentFlag.AlignVCenter)
        self.banner.hide()
        self._b1 = self._b2 = None
        self.banner_b1.clicked.connect(lambda _=False: self._b1 and self._b1())
        self.banner_b2.clicked.connect(lambda _=False: self._b2 and self._b2())
        v.addWidget(self.banner)

        # відмова від відповідальності — окремо від self.banner, щоб не заступала сповіщень про збій чи відкат.
        # Показуємо всім (і після оновлення), доки не натиснуть «Зрозуміло»; далі текст — у «Налаштуваннях»
        self.legal = QFrame()
        self.legal.setObjectName("bannerInfo")
        lh = hbox(self.legal, (18, 12, 18, 12), 12)
        lgv = vbox(spacing=3)
        lgv.addWidget(label(tr("legal.t"), "h3"))
        lgv.addWidget(label(tr("legal.d"), "desc", wrap=True))
        lgv.addWidget(label(tr("legal.ua"), "desc", wrap=True))
        lh.addLayout(lgv, 1)
        self.legal_ok = button(tr("legal.ok"), None, self.accept_legal)
        lh.addWidget(self.legal_ok, 0, Qt.AlignmentFlag.AlignVCenter)
        self.legal.setVisible(not F.CFG["disclaimer_ok"])
        v.addWidget(self.legal)

        # простий вигляд: оцінка, одна кнопка і проблеми з «Виправити»
        self.simple = HeroCard()
        sv = vbox(self.simple, (24, 20, 24, 20), 14)
        sh = hbox(spacing=18)
        self.s_ring = Ring(T["acc"], 96, 8, 20)
        sh.addWidget(self.s_ring)
        stv = vbox(spacing=4)
        stv.addWidget(label(tr("home.s.title"), "display"))
        self.s_state = label(tr("home.analyzing"), "sub", wrap=True)
        stv.addWidget(self.s_state)
        # 7.8: одна головна дія простими словами й обіцянка, що без «Так» нічого не зміниться; «Усі можливості» —
        # кнопкою в шапці, «Чому гальмує?» — серед плиток нижче
        sbh = hbox(spacing=10)
        self.s_btn = button(tr("home.s.speed"), "primary", main.quick_optimize)
        self.s_btn.setMinimumWidth(220)
        self.s_btn.setMinimumHeight(42)
        sbh.addWidget(self.s_btn)
        sbh.addStretch()
        stv.addLayout(sbh)
        stv.addWidget(label(tr("home.s.speed_d"), "desc", wrap=True))
        sh.addLayout(stv, 1)
        sv.addLayout(sh)
        self.s_problems_t = label(tr("home.s.problems"), "h3")
        sv.addWidget(self.s_problems_t)
        self.s_box = vbox(spacing=2)
        sv.addLayout(self.s_box)
        self.simple.hide()
        v.addWidget(self.simple)

        # 7.8: проста головна — що ще можна зробити (три великі плитки) і чому нічого не зламається
        self.s_next = QWidget()
        nv = vbox(self.s_next, spacing=10)
        nv.addWidget(GroupHead(tr("home.s.next")))
        self.s_tiles = hbox(spacing=12)
        nv.addLayout(self.s_tiles)
        self.s_next.hide()
        v.addWidget(self.s_next)
        self.s_safe = card()
        shv = hbox(self.s_safe, (22, 16, 22, 16), 14)
        self.s_safe_ic = QLabel()
        self.s_safe_ic.setFixedSize(40, 40)
        self.s_safe_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shv.addWidget(self.s_safe_ic, 0, Qt.AlignmentFlag.AlignTop)
        sfv = vbox(spacing=3)
        sfv.addWidget(label(tr("home.s.safe"), "h3"))
        sfv.addWidget(label(tr("home.s.safe_d"), "desc", wrap=True))
        shv.addLayout(sfv, 1)
        shv.addWidget(button(tr("home.s.safe_btn"), None, lambda: main.go("backup")), 0,
                      Qt.AlignmentFlag.AlignVCenter)
        self.s_safe.hide()
        v.addWidget(self.s_safe)

        # 7.9: оцінка — у шапці, як у «Режиму гри»: число, поділки 0…100 і прогноз; складові — плитками під нею
        self.an_card = QWidget()
        av = vbox(self.an_card, spacing=12)
        hero = self.score_hero = ScoreHero([(n, tr(f"v79.zone.{z}")) for n, z in SCORE_ZONES])
        num = hbox(spacing=6)
        self.score_lbl = UM.CountLabel(lambda x: f"{x:.0f}", "hero", 1300)
        self.score_lbl.setText("—")
        num.addWidget(self.score_lbl, 0, Qt.AlignmentFlag.AlignBottom)
        of = label(tr("dash.of100"), "muted")
        of.setContentsMargins(0, 0, 0, 12)
        num.addWidget(of, 0, Qt.AlignmentFlag.AlignBottom)
        hero.top.addLayout(num)
        tv = vbox(spacing=4)
        self.score_verdict = label(tr("home.analyzing"), "h1", wrap=True)
        tv.addWidget(self.score_verdict)
        self.an_state = label(tr("home.analyzing"), "sub", wrap=True)
        tv.addWidget(self.an_state)
        tv.addStretch()
        hero.top.addLayout(tv, 1)
        self.r_after = Readout(tr("v79.score_after"))
        self.r_left = Readout(tr("v79.score_left"))
        self.r_neck = Readout(tr("home.bottleneck"), mono=False)
        for rd in (self.r_after, self.r_left, self.r_neck):
            hero.top.addWidget(rd, 0, Qt.AlignmentFlag.AlignTop)
        self.btn_all = button(tr("dash.optimize_all"), "primary", main.quick_optimize)
        self.btn_all.setMinimumWidth(190)
        hero.row.addWidget(self.btn_all)
        self.btn_how = button(tr("dash.how"), "ghost", self.explain_score)
        hero.row.addWidget(self.btn_how)
        hero.row.addStretch()
        self.hw_line = label("", "desc")
        hero.row.addWidget(self.hw_line)
        av.addWidget(hero)
        av.addWidget(GroupHead(tr("v79.score_parts")))
        ax = hbox(spacing=12)
        self.ax_tiles = {k: AxisTile(ic, tr(f"dash.ax.{k}")) for k, ic in AXIS_ICONS.items()}
        for t in self.ax_tiles.values():
            ax.addWidget(t, 1)
        av.addLayout(ax)
        v.addWidget(self.an_card)

        # швидкі дії
        self.quick_box = QWidget()
        qv = vbox(self.quick_box, spacing=10)
        qv.addWidget(GroupHead(tr("dash.quick")))
        qh = hbox(spacing=12)
        self.q_mem = UM.ActionTile("ram", tr("dash.q.mem"), tr("dash.q.mem_d"))
        self.q_mem.clicked.connect(lambda: main.free_memory())
        self.q_clean = UM.ActionTile("broom", tr("dash.q.clean"), tr("dash.q.clean_d"))
        self.q_clean.clicked.connect(lambda: main.go("cleanup"))
        self.q_boost = UM.ActionTile("rocket", tr("g.btn_on"), tr("dash.q.boost_d"))
        self.q_boost.clicked.connect(main.toggle_booster)
        self.q_lag = UM.ActionTile("gauge", tr("dash.q.lag"), tr("dash.q.lag_d"))
        self.q_lag.clicked.connect(lambda: main.go("diagnose"))
        for t in (self.q_mem, self.q_clean, self.q_boost, self.q_lag):
            t.setText(t.title)
            qh.addWidget(t)
        qv.addLayout(qh)
        v.addWidget(self.quick_box)

        # живі показники (7.8: у простому вигляді — ні: відсотки й градуси новачкові нічого не кажуть)
        self.live_box = QWidget()
        lv = vbox(self.live_box, spacing=10)
        self.live_dot = QLabel()
        self.live_dot.setFixedSize(8, 8)
        live = GroupHead(tr("dash.live"))
        live.layout().addWidget(self.live_dot)
        lv.addWidget(live)
        stats = hbox(spacing=12)
        self.s_cpu = UM.MetricTile("chip", tr("home.cpu"))
        self.s_ram = UM.MetricTile("ram", tr("home.ram"))
        self.s_disk = UM.MetricTile("disk", tr("home.disk"))
        self.s_gpu = UM.MetricTile("thermo", tr("home.gpu_temp"), unit="°C")
        for s_ in (self.s_cpu, self.s_ram, self.s_disk, self.s_gpu):
            stats.addWidget(s_)
        lv.addLayout(stats)
        v.addWidget(self.live_box)

        # вибір шляху
        self.adv = QWidget()  # усе, чого немає в простому вигляді
        av2 = vbox(self.adv, spacing=16)
        v.addWidget(self.adv)
        v = av2
        v.addWidget(GroupHead(tr("home.choose_path")))
        paths = hbox(spacing=14)
        for key, ico, cb, obj in (("wizard", "wand", main.open_wizard, "primary"),
                                  ("expert", "sliders", main.open_expert, None)):
            c = card()
            cv = vbox(c, (22, 18, 22, 18), 8)
            top = hbox(spacing=12)
            top.addWidget(IconChip(ico, key == "wizard"))
            top.addWidget(label(tr(f"home.{key}.t"), "h2"), 1)
            cv.addLayout(top)
            cv.addWidget(label(tr(f"home.{key}.d"), "sub", wrap=True))
            cv.addStretch()
            bh = hbox()
            bh.addWidget(button(tr(f"home.{key}.btn"), obj, cb))
            bh.addStretch()
            cv.addLayout(bh)
            paths.addWidget(c, 1)
        v.addLayout(paths)
        self.rec_line = hbox(spacing=10)
        self.rec_label = label("", "sub")
        self.rec_line.addWidget(self.rec_label)
        self.btn_rec = button(tr("home.rec_open"), "ghost",
                              lambda: main.open_profile((self.main.hw or {}).get("profile", "M")))
        self.rec_line.addWidget(self.btn_rec)
        self.rec_line.addStretch()
        v.addLayout(self.rec_line)

        # пристрій і перевірка збірки
        v.addWidget(GroupHead(tr("v79g.g_pc")))
        two = hbox(spacing=14)
        dev = card()
        dv = vbox(dev, (22, 18, 22, 18), 8)
        dh = hbox(spacing=10)
        dh.addWidget(IconChip("monitor"))
        dh.addWidget(label(tr("home.device"), "h2"))
        self.dev_badge = badge("…", "acc")
        dh.addWidget(self.dev_badge)
        dh.addStretch()
        dv.addLayout(dh)
        self.dev_grid = QGridLayout()
        self.dev_grid.setHorizontalSpacing(16)
        self.dev_grid.setVerticalSpacing(8)
        dv.addLayout(self.dev_grid)
        dv.addStretch()
        two.addWidget(dev, 3)
        chk = card()
        cv = vbox(chk, (22, 18, 22, 18), 8)
        ch = hbox(spacing=10)
        ch.addWidget(IconChip("check"))
        ch.addWidget(label(tr("home.build_check"), "h2"))
        self.chk_badge = badge("…", "muted")
        ch.addWidget(self.chk_badge)
        ch.addStretch()
        cv.addLayout(ch)
        self.chk_box = vbox(spacing=6)
        cv.addLayout(self.chk_box)
        cv.addStretch()
        cv.addWidget(button(tr("home.all_checks"), "ghost", lambda: main.open_hwc("build")), 0,
                     Qt.AlignmentFlag.AlignLeft)
        two.addWidget(chk, 2)
        v.addLayout(two)

        # до і після
        ba = card()
        bv = vbox(ba, (22, 18, 22, 18), 10)
        bh = hbox(spacing=10)
        bh.addWidget(IconChip("bars"))
        bh.addWidget(label(tr("ba.title"), "h2"))
        bh.addStretch()
        bh.addWidget(button(tr("ba.refresh"), "ghost", self.refresh_metrics))
        bh.addWidget(button(tr("ba.new_snapshot"), "ghost", self.new_snapshot))
        bh.addWidget(button(tr("sc.share"), "ghost", main.share_result))
        bv.addLayout(bh)
        self.ba_grid = QGridLayout()
        self.ba_grid.setHorizontalSpacing(18)
        self.ba_grid.setVerticalSpacing(8)
        bv.addLayout(self.ba_grid)
        self.ba_note = label(tr("ba.note"), "desc", wrap=True)
        bv.addWidget(self.ba_note)
        v.addWidget(ba)
        self.ba_card = ba
        self._outer_v.addStretch()
        outer.addWidget(scroller(body), 1)

        bar, bbh = bottom_bar()
        self.btn_rp = button(tr("home.restore_point"), None, lambda: main.create_restore_point(self.btn_rp))
        bbh.addWidget(self.btn_rp)
        bbh.addStretch()
        self.btn_boost = button(tr("g.btn_on"), None, main.toggle_booster)
        bbh.addWidget(self.btn_boost)
        self.btn_start = button(tr("home.start"), "primary", main.open_wizard)
        bbh.addWidget(self.btn_start)
        outer.addWidget(bar)
        self.bottom = bar

        self.metrics = None
        self.blink = 0
        self.retheme()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        # 7.1.1: такт іде лише, поки головну видно (showEvent/hideEvent, як у «Пам'яті»): раніше він ішов і в треї
        # чи на іншій сторінці й щоразу запускав 700-мс анімації трьох плиток — ≈150 кадрів анімацій на секунду
        # без жодного глядача. Стан, потрібний іншим (режим гри), оновлює update_booster_ui, а не цей такт.
        self.tick()
        self.render_metrics()

    def showEvent(self, e):
        super().showEvent(e)
        if not self.timer.isActive():
            self.timer.start(1500)
            self.tick()  # одразу свіжі цифри, а не через 1,5 с після повернення

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def retheme(self):
        self.s_safe_ic.setPixmap(icon_pixmap("shield", T["ok"], 20))
        self.s_safe_ic.setStyleSheet(f"background:{T['surf2']};border:1px solid {T['line']};border-radius:8px;")
        self.live_dot.setStyleSheet(f"background:{T['ok']};border-radius:4px;")

    def explain_score(self):
        if not self.axes:
            return
        lines = [tr("dash.how_d")]
        for k, val in self.axes:
            lines.append(f"• {tr(f'dash.ax.{k}')}: {round(val * 100)} / 100 — {tr(f'dash.ax.{k}.d')}")
        Ask.info(self, tr("dash.how_t", n=self.score if self.score is not None else "—"), "\n".join(lines))

    def set_simple(self, on: bool):
        self.simple.setVisible(on)
        # 7.8: проста головна — своя шапка, плитки «що ще можна зробити», «нічого не зламається»; без живих
        # відсотків, «Оновити аналіз» і нижньої панелі, що дублювала кнопки
        self.h_title.setText(tr("home.s.head") if on else tr("dash.title"))
        self.h_sub.setText(tr("home.s.head_d") if on else tr("dash.sub"))
        for w in (self.s_next, self.s_safe):
            w.setVisible(on)
        for w in (self.btn_an, self.live_box, self.bottom):
            w.setVisible(not on)
        if on:
            self.fill_next()
        self.btn_view.setText(tr("home.s.full") if on else tr("home.s.simple"))
        # у простому вигляді — звичайна обведена кнопка, щоб шлях назад було видно одразу
        self.btn_view.setObjectName("" if on else "ghost")
        self.btn_view.style().unpolish(self.btn_view)
        self.btn_view.style().polish(self.btn_view)
        for w in (self.an_card, self.adv, self.ba_card, self.quick_box):
            w.setVisible(not on)

    def fill_next(self) -> None:
        """Три плитки простої головної: для ігор — режим гри, для навчання й роботи — звільнити пам'ять."""
        clear_layout(self.s_tiles)
        self.s_game = None
        m = self.main
        first = (("ram", "mem", m.free_memory) if F.CFG["purpose"] == "work" else
                 ("rocket", "game", m.toggle_booster))
        for ico, key, cb in (first, ("broom", "clean", lambda: m.go("cleanup")),
                             ("gauge", "lag", lambda: m.go("diagnose"))):
            t = UM.ActionTile(ico, tr(f"home.s.t.{key}"), tr(f"home.s.t.{key}_d"))
            t.setText(t.title)
            t.clicked.connect(lambda _=False, f=cb: f())
            self.s_tiles.addWidget(t)
            if key == "game":
                self.s_game = t
        self.update_booster()  # аудит: плитка гри — зі станом режиму гри, як і решта кнопок

    def fill_simple(self, an: dict, checks: list):
        self.s_ring.set_value(an["opt"] / 100)
        self.simple.set_level(an["opt"] / 100)
        left = len(self.left_ids)
        self.s_state.setText(tr("home.s.state2", n=an["opt"], left=left) if left else
                             tr("home.s.state_done"))
        clear_layout(self.s_box)
        probs = [c for c in checks if c["level"] == "warn"] + [c for c in checks if c["level"] == "info" and c.get("fix")]
        self.s_problems_t.setText(tr("home.s.problems") if probs else tr("home.s.no_problems"))
        for c in probs[:6]:
            r = QFrame()
            r.setObjectName("row")
            h = hbox(r, (14, 10, 14, 10), 12)
            h.addWidget(dot(T["warn"] if c["level"] == "warn" else T["acc2"], 10), 0, Qt.AlignmentFlag.AlignTop)
            tv = vbox(spacing=2)
            tv.addWidget(label(c["title"], "rowTitle", wrap=True))
            tv.addWidget(label(c.get("detail") or "", "desc", wrap=True))
            h.addLayout(tv, 1)
            fix = c.get("fix")
            if fix:
                kind, val = fix
                b = button(tr(f"fix.{kind}"))
                b.clicked.connect(lambda _=False, k=kind, vv=val, bb=b: self.main.do_fix(k, vv, bb))
                h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            self.s_box.addWidget(r)

    def accept_legal(self):
        F.CFG["disclaimer_ok"] = True
        self.legal.hide()

    def set_banner(self, kind=None, title="", text="", b1=None, b2=None):
        """kind: None — сховати; trial | guard. b1/b2: (підпис, дія)."""
        self.banner.setVisible(kind is not None)
        if kind is None:
            return
        self.banner.setObjectName("bannerInfo" if kind in ("trial", "update") else
                                  "banner" if kind == "crash" else "bannerWarn")
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)
        self.banner_t.setText(title)
        self.banner_d.setText(text)
        for btn, spec, attr in ((self.banner_b1, b1, "_b1"), (self.banner_b2, b2, "_b2")):
            btn.setVisible(bool(spec))
            if spec:
                btn.setText(spec[0])
                setattr(self, attr, spec[1])

    # ── живі показники ──
    def tick(self):
        win = self.window()
        if win.isMinimized():  # 7.1.1: згорнуте вікно дочірнім віджетам hideEvent не надсилає
            return
        if F.behind_game(self):  # 7.9 (аудит): вікно за грою — не забирати в неї кадри
            return
        s = H.sys_stats()
        self.stats = s
        self._gpu_tick()
        self.s_cpu.push(s["cpu"] * 100, s["cpu"], tr("home.cpu_d"))
        self.s_ram.push(s["ram"] * 100, s["ram"],
                        tr("home.ram_d", used=f"{s['ram'] * s['ram_total']:.1f}", total=f"{s['ram_total']:.0f}"))
        if s["disk_total"]:
            frac = 1 - s["disk_free"] / s["disk_total"]
            self.s_disk.set_color("warn" if frac >= 0.9 else "dim")
            self.s_disk.push(frac * 100, frac, tr("home.disk_d", free=f"{s['disk_free']:.0f}"))
        self.update_booster()
        self.blink ^= 1
        self.live_dot.setVisible(bool(self.blink) or not UKX.MOTION["on"])

    GPU_EVERY = 3  # 7.4: температура відеокарти — наживо, раз на кілька тактів і у фоні (перший сеанс ADLX/NVML
    # відкривається помітний час — не в потоці інтерфейсу)

    def _gpu_tick(self):
        self._gpu_n = getattr(self, "_gpu_n", 0) + 1
        if self._gpu_n % self.GPU_EVERY or getattr(self, "_gpu_busy", False) or self.main.hw is None:
            return
        self._gpu_busy = True

        def done(t):
            self._gpu_busy = False
            self.set_gpu_temp(t if isinstance(t, (int, float)) else None)
        self.main.run_quick("gpu_t", lambda log, p: H.gpu_temp(), silent=True, on_done=done)

    def set_gpu_temp(self, t):
        if t is None:
            self.s_gpu.num.anim.set(0)
            self.s_gpu.num.setText("—")
            self.s_gpu.detail.setText(tr("home.gpu_na"))
        else:
            self.s_gpu.set_color("dim" if t < 70 else "warn" if t < 83 else "bad")
            self.s_gpu.push(t, t / 100, tr("home.gpu_d"))

    def update_booster(self):
        on = F.BOOSTER.active
        self.btn_boost.setText(tr("g.btn_off") if on else tr("g.btn_on"))
        self.q_boost.title = tr("g.btn_off") if on else tr("g.btn_on")
        self.q_boost.setText(self.q_boost.title)
        self.q_boost.set_badge(tr("dash.q.boost_on") if on else "")
        # аудит 7.8: плитка простої головної — той самий перемикач; увімкнений режим вона чесно вимикає
        t = getattr(self, "s_game", None)
        if t is not None:
            t.title = tr("g.btn_off") if on else tr("home.s.t.game")
            t.desc = tr("home.s.t.game_on") if on else tr("home.s.t.game_d")
            t.setText(t.title)
            t.set_badge(tr("dash.q.boost_on") if on else "")
            t.update()

    def show_left(self, only: list = None):
        """7.9: «Ще змін: N» — які саме зміни ще не застосовано: той самий перегляд, що й перед застосуванням
        (там і застосувати, і зняти зайве)."""
        ids = [i for i in (only or getattr(self, "left_ids", [])) if i in E.BY_ID]
        if not ids:
            return
        self.main.go("optimize")
        self.main.pages["optimize"].show_review(ids, "home")

    # ── аналіз ──
    def fill_axes(self, an: dict, checks: list):
        """Плитки складових: бали, що саме і куди веде натискання."""
        s = getattr(self, "stats", None) or H.sys_stats()
        warns = len([c for c in checks if c["level"] == "warn"])
        tips = len([c for c in checks if c["level"] == "info"])
        priv = [i for i in self.left_ids if i in E.BY_ID and E.BY_ID[i].group == "privacy"]
        go = self.main.go
        about = {
            "opt": (tr("home.opt_sub", n=len(self.left_ids)), self.show_left if self.left_ids else None, tr("v79.left_tip")),
            "privacy": (tr("home.privacy_sub"), (lambda: self.show_left(priv)) if priv else None, tr("v79.left_tip")),
            "build": (tr("home.warns", n=warns) if warns else tr("home.tips", n=tips) if tips else tr("home.all_ok"),
                      lambda: self.main.open_hwc("build"), ""),
            "balance": (tr(f"neck.{an['neck']}.d"), lambda: go("diagnose"), ""),
            "memory": (tr("home.ram_d", used=f"{s['ram'] * s['ram_total']:.1f}", total=f"{s['ram_total']:.0f}")
                       if s.get("ram_total") else "", lambda: go("memory"), ""),
            "disk": (tr("home.disk_d", free=f"{s['disk_free']:.0f}") if s.get("disk_total") else "",
                     lambda: go("cleanup"), ""),
        }
        for k, val in self.axes:
            desc, act, tip = about[k]
            self.ax_tiles[k].set_axis(val, desc, act, tip if act else "")

    def set_analyzing(self):
        self.an_state.setText(tr("home.analyzing"))
        self.score_verdict.setText(tr("dash.v.wait"))
        self.btn_an.setEnabled(False)

    def set_analysis(self, hw: dict, an: dict, checks: list):
        self.btn_an.setEnabled(True)
        self.an_state.setText(tr("home.analyzed"))
        self.left_ids = plan_left(hw, an)  # одне джерело: число, плитка, прогноз оцінки й план за кнопкою
        self.fill_simple(an, checks)
        self.axes = perf_axes(hw, an, checks, getattr(self, "stats", None) or H.sys_stats())
        self.score = perf_score(self.axes)
        self.score_lbl.set_value(self.score)
        after = score_after(self.axes, self.left_ids, an)
        self.score_hero.set_score(self.score, after)
        tip = "" if after is None else tr("v79.score_after_tip", n=len(self.left_ids))
        self.score_hero.setToolTip(tip)
        self.r_after.set("—" if after is None else tr("v79.score_upto", n=after))
        self.r_left.set(str(len(self.left_ids)))
        self.r_neck.set(tr(f"neck.{an['neck']}"), 150)
        self.score_verdict.setText(tr("dash.v." + [z for n, z in SCORE_ZONES if self.score >= n][-1]))
        parts = [SC.short_cpu(hw.get("cpu", ""))]
        if hw.get("gpus"):
            parts.append(SC.short_gpu(H.main_gpu(hw)))
        if hw.get("ram_gb"):
            parts.append(tr("u.gb", v=int(round(hw["ram_gb"]))) + " RAM")
        self.hw_line.setText("  ·  ".join(x for x in parts if x))
        self.fill_axes(an, checks)
        prof = hw.get("profile", "M")
        self.rec_label.setText(tr("home.rec", prof=E.profile_name(prof)))
        style_badge(self.dev_badge, tr(f"dev.{hw.get('device', 'gaming')}"), "acc")
        clear_layout(self.dev_grid)
        gpus = ", ".join(n for n, _, _ in hw.get("gpus", []))
        cpu = hw.get("cpu", "")
        if (hw.get("sockets") or 1) > 1:
            cpu = f"{hw['sockets']} × {cpu}"
        rows = [(tr("hw.cpu"), cpu), (tr("hw.gpu"), gpus), (tr("hw.ram"), H.ram_line(hw)),
                (tr("hw.disk"), H.disk_line(hw)),
                (tr("hw.os"), f"{hw.get('os', '')}" + (f" ({hw['build']})" if hw.get("build") else ""))]
        for i, (k, val) in enumerate(rows):
            self.dev_grid.addWidget(label(k, "desc"), i, 0, Qt.AlignmentFlag.AlignTop)
            lv = label(val, "rowTitle", wrap=True)
            self.dev_grid.addWidget(lv, i, 1)
        self.dev_grid.setColumnStretch(1, 1)
        clear_layout(self.chk_box)
        warns = [c for c in checks if c["level"] == "warn"]
        infos = [c for c in checks if c["level"] == "info"]
        if warns:
            style_badge(self.chk_badge, tr("home.warns", n=len(warns)), "warn")
        elif infos:
            style_badge(self.chk_badge, tr("home.tips", n=len(infos)), "acc")
        else:
            style_badge(self.chk_badge, tr("home.all_ok"), "ok")
        shown = (warns + infos)[:4] or [c for c in checks if c["level"] == "ok"][:4]
        for c in shown:
            r = hbox(spacing=10)
            r.addWidget(dot(T[{"warn": "warn", "info": "acc2", "ok": "ok"}[c["level"]]], 8), 0,
                        Qt.AlignmentFlag.AlignVCenter)
            r.addWidget(label(c["title"], "rowTitle", wrap=True), 1)
            self.chk_box.addLayout(r)

    # ── до/після ──
    def refresh_metrics(self):
        self.main.collect_metrics()

    def new_snapshot(self):
        if self.metrics:
            F.CFG["snapshot"] = self.metrics
            self.render_metrics()
            self.main.toast(tr("ba.saved"))
        else:
            self.main.collect_metrics(snapshot=True)

    def set_metrics(self, m: dict):
        self.metrics = m
        self.render_metrics()

    def render_metrics(self):
        clear_layout(self.ba_grid)
        before = F.CFG["snapshot"] or {}
        now = self.metrics or {}
        for j, h in enumerate(("", tr("ba.before"), tr("ba.now"), tr("ba.change"))):
            self.ba_grid.addWidget(label(h, "muted"), 0, j)
        for i, (key, cap, lower_better) in enumerate(METRIC_ROWS, 1):
            b, n = before.get(key), now.get(key)
            self.ba_grid.addWidget(label(tr(cap), "desc"), i, 0)
            self.ba_grid.addWidget(label(fmt_metric(key, b), "rowTitle"), i, 1)
            self.ba_grid.addWidget(label(fmt_metric(key, n), "rowTitle"), i, 2)
            ch = "—"
            col = T["mute"]
            if b is not None and b == n:
                ch = "0%"
            elif b not in (None, 0) and n is not None:
                diff = (n - b) / b * 100
                ch = "≈ 0%"  # 7.9: обидва заміри є — це «без змін», а не «—», ніби даних немає
                if abs(diff) >= 1:
                    good = diff < 0 if lower_better else diff > 0
                    ch = f"{diff:+.0f}%"
                    col = T["ok"] if good else T["bad"]
            lb = label(ch, "rowTitle")
            lb.setStyleSheet(f"color:{col};")
            self.ba_grid.addWidget(lb, i, 3)
        self.ba_grid.setColumnStretch(0, 1)
        when = before.get("ts")
        if when:
            from datetime import datetime
            self.ba_note.setText(tr("ba.note_when", when=datetime.fromtimestamp(when).strftime("%d.%m.%Y %H:%M")))
