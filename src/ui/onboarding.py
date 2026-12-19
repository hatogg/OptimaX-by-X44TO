"""
OptimaX 7.8 — знайомство на першому запуску: три кроки людською мовою.

1. Для чого комп'ютер (ігри / навчання й робота / усього потроху) — від цього залежить, який план запропонує
   «Прискорити ПК» (modes.for_purpose) і які розділи видно в простому вигляді.
2. Простий вигляд чи всі можливості.
3. Чому нічого не зламається (список змін до застосування, точка відновлення, «Повернути все», файли не
   видаляються) і одна кнопка «Показати, що покращити».

Вікно нічого не змінює в системі: лише запам'ятовує відповіді. Сам план відкривається на сторінці «Оптимізація» з
переглядом змін — застосування там, після «Так» користувача.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QLabel, QProgressBar

from i18n import tr
from ui_kit import (T, label, button, vbox, hbox, clear_layout, OptionCard, icon_pixmap, dark_titlebar,
                    fade_in_window)

PURPOSES = ("games", "work", "mix")
VIEWS = ("simple", "full")
SAFE_POINTS = ("ob.safe.1", "ob.safe.2", "ob.safe.3", "ob.safe.4")


def default_purpose(hw: dict) -> str:
    """Що вибрано наперед: ігровий ПК чи консоль — «Ігри», решта — «Усього потроху» (найобережніше)."""
    dev = (hw or {}).get("device")
    return "games" if dev in ("gaming", "handheld") else "mix"


class OnboardDialog(QDialog):
    """-> self.result_data: {purpose, simple, start} після «Показати, що покращити» чи «Пізніше»; None — пропущено."""

    def __init__(self, parent, hw: dict = None):
        super().__init__(parent)
        self.setWindowTitle(tr("ob.title"))
        self.setModal(True)
        self.setMinimumWidth(560)
        self.ans = {"purpose": default_purpose(hw), "view": "simple"}
        self.touched = False  # людина вже вибрала мету сама — аналіз заліза її не перебиває
        self.i = 0
        self.result_data = None
        v = vbox(self, (28, 22, 28, 20), 12)
        top = hbox(spacing=10)
        self.step = label("", "muted")
        top.addWidget(self.step)
        top.addStretch()
        self.btn_skip = button(tr("ob.skip"), "ghost", self.reject)
        top.addWidget(self.btn_skip)
        v.addLayout(top)
        self.prog = QProgressBar()
        self.prog.setTextVisible(False)
        self.prog.setFixedHeight(6)
        self.prog.setRange(0, 3)
        v.addWidget(self.prog)
        v.addSpacing(4)
        self.q = label("", "h1", wrap=True)
        v.addWidget(self.q)
        self.hint = label("", "sub", wrap=True)
        v.addWidget(self.hint)
        v.addSpacing(2)
        self.body = vbox(spacing=10)
        v.addLayout(self.body)
        v.addStretch(1)  # вміст — угорі: висота вікна лишається від першого кроку, кнопки не стрибають
        v.addSpacing(8)
        bar = hbox(spacing=8)
        self.btn_back = button(tr("btn.back"), None, self.back)
        bar.addWidget(self.btn_back)
        bar.addStretch()
        self.btn_later = button(tr("ob.later"), None, lambda: self.finish(False))
        bar.addWidget(self.btn_later)
        self.btn_next = button(tr("btn.next"), "primary", self.next)
        self.btn_next.setDefault(True)
        bar.addWidget(self.btn_next)
        v.addLayout(bar)
        self.cards = []
        self.render()

    def showEvent(self, e):
        dark_titlebar(self)
        fade_in_window(self)
        super().showEvent(e)

    # ── кроки ──
    def render(self):
        self.step.setText(tr("ob.step", i=self.i + 1, n=3))
        self.prog.setValue(self.i + 1)
        clear_layout(self.body)
        self.cards = []
        last = self.i == 2
        if self.i == 0:
            self._choices("purpose", PURPOSES)
        elif self.i == 1:
            self._choices("view", VIEWS)
        else:
            self.q.setText(tr("ob.safe.q"))
            self.hint.setText(tr("ob.safe.h"))
            for key in SAFE_POINTS:
                row = hbox(spacing=12)
                ic = QLabel()
                ic.setFixedSize(28, 28)
                ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
                ic.setPixmap(icon_pixmap("shield", T["ok"], 18))
                row.addWidget(ic, 0, Qt.AlignmentFlag.AlignTop)
                row.addWidget(label(tr(key), "rowTitle", wrap=True), 1)
                self.body.addLayout(row)
        self.btn_back.setVisible(self.i > 0)
        self.btn_later.setVisible(last)
        self.btn_next.setText(tr("ob.start") if last else tr("btn.next"))

    def _choices(self, qid: str, opts) -> None:
        self.q.setText(tr(f"ob.{qid}.q"))
        self.hint.setText(tr(f"ob.{qid}.h"))
        for opt in opts:
            c = OptionCard(tr(f"ob.{qid}.{opt}"), tr(f"ob.{qid}.{opt}.d"))
            c.setChecked(self.ans[qid] == opt)
            c.clicked.connect(lambda _=False, q=qid, o=opt: self.pick(q, o))
            self.body.addWidget(c)
            self.cards.append((opt, c))

    def set_hw(self, hw: dict) -> None:
        """Аналіз заліза закінчився, поки вікно відкрите (на справжньому ПК — майже завжди): мета наперед — за ним."""
        if self.touched or not hw:
            return
        self.ans["purpose"] = default_purpose(hw)
        if self.i == 0:
            for o, c in self.cards:
                c.setChecked(o == self.ans["purpose"])

    def pick(self, qid: str, opt: str) -> None:
        if qid == "purpose":
            self.touched = True
        self.ans[qid] = opt
        for o, c in self.cards:
            c.setChecked(o == opt)

    def back(self):
        self.i = max(0, self.i - 1)
        self.render()

    def next(self):
        if self.i >= 2:
            self.finish(True)
            return
        self.i += 1
        self.render()

    def finish(self, start: bool) -> None:
        self.result_data = {"purpose": self.ans["purpose"], "simple": self.ans["view"] == "simple",
                            "start": bool(start)}
        self.accept()
