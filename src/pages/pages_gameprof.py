"""
OptimaX — «Профіль гри» (Game Booster 2.0) на картці гри в «Бібліотеці» (логіка — gameprof.py).
"""
from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QComboBox, QFrame, QSizePolicy, QSpinBox, QWidget

import anticheat as AC
import features as F
import gameprof as GP
from i18n import tr
from ui_kit import T, label, button, vbox, hbox, badge, style_badge, Switch, Ask, qc


def _f(v) -> str:
    return f"{v:.0f}" if isinstance(v, (int, float)) and not isinstance(v, bool) else "—"


def _when(ts) -> str:
    try:
        return datetime.fromtimestamp(int(ts)).strftime("%d.%m %H:%M")
    except (TypeError, ValueError, OverflowError, OSError):
        return "—"


def fps_lines(info: dict) -> list:
    """Рядки панелі FPS: [(текст, стиль, колір або None)] — лише з наявних замірів."""
    out = []
    b, a, cmp_ = info.get("before") or {}, info.get("after") or {}, info.get("cmp") or {}
    for what, r in (("gprof.fps_before", b), ("gprof.fps_after", a)):
        if r:
            out.append((tr("gprof.fps_side", what=tr(what), avg=_f(r.get("avg")), low=_f(r.get("low1")),
                           when=_when(r.get("ts"))), "rowTitle", None))
    if cmp_.get("verdict") in ("better", "same", "worse"):
        col = {"better": T["ok"], "same": T["sub"], "worse": T["bad"]}[cmp_["verdict"]]
        out.append((tr(f"gprof.fps_v.{cmp_['verdict']}", d=f"{cmp_.get('d_avg') or 0:+.1f}"), "desc", col))
    elif cmp_.get("incompatible"):  # 7.8: генерація кадрів лише в одному із замірів — приріст не рахуємо
        out.append((tr("v78f.mismatch_short"), "desc", T["warn"]))
    rows = info.get("rows") or []
    if rows:
        out.append((tr("gprof.fps_bg"), "muted", None))
        for r in reversed(rows):
            text = tr("gprof.fps_row", when=_when(r["ts"]), avg=_f(r.get("avg")), low=_f(r.get("low1")))
            if r.get("prof"):
                text += "  · " + tr("gprof.fps_prof")
            out.append((text, "desc", T["acc"] if r.get("prof") else None))
    real = info.get("real") or {}
    if real.get("verdict") in ("better", "same", "worse"):  # 7.3: «що реально дало»
        out.append((tr("gprof.real_t"), "muted", None))
        for what, side in (("gprof.real_off", "off"), ("gprof.real_on", "on")):
            out.append((tr("gprof.real_side", what=tr(what), avg=_f(real.get(f"avg_{side}")),
                           low=_f(real.get(f"low_{side}")), n=real.get(f"n_{side}", 0)), "rowTitle", None))
        col = {"better": T["ok"], "same": T["sub"], "worse": T["bad"]}[real["verdict"]]
        if real.get("low_drop"):  # 7.9 (аудит): кажемо, що саме гірше, — середній FPS міг і зрости
            text = tr("v79.real_low", d=f"{real.get('d_avg') or 0:+.1f}", low=f"{real.get('d_low') or 0:+.1f}",
                      m=f"{real.get('noise_low') or 0:.1f}")
        else:
            text = tr(f"gprof.real_v.{real['verdict']}", d=f"{real.get('d_avg') or 0:+.1f}",
                      m=f"{real.get('noise') or 0:.1f}")
        out.append((text, "desc", col))
        out.append((tr("gprof.real_note"), "muted", None))
    return out


class _Combo(QComboBox):
    """Список, що не змінюється коліщатком: картка гри стоїть на сторінці, яку гортають."""

    def wheelEvent(self, e):
        e.ignore()


class _Spin(QSpinBox):
    def wheelEvent(self, e):
        e.ignore()


class ProfilePanel(QFrame):
    """7.9: профіль гри просто на її картці (раніше — окреме вікно). Зміни зберігаються одразу, по одній за раз:
    save(g, профіль або None — видалити, готово)."""
    WIDTH = 430
    PAUSE = 400  # мс: кілька змін поспіль (затримка стрілками) — один запис

    def __init__(self, save=None, on_fps=None):
        super().__init__()
        self.setObjectName("profPanel")
        self.retheme()
        self.save = save
        self.g, self.ac = {}, {}
        self._new = False  # гра ще без профілю
        self._todo = {}  # ключ -> (гра, профіль): змінено, але ще не записано
        self._now = {}  # те, що записується зараз
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.PAUSE)
        self._timer.timeout.connect(self._pump)

        v = vbox(self, (16, 14, 16, 14), 8)
        top = hbox(spacing=10)
        title = label(tr("gprof.title_short"), "h3")
        title.setToolTip(tr("gprof.sub"))
        top.addWidget(title)
        self.state = badge("", "muted")
        top.addWidget(self.state)
        top.addStretch()
        self.sw_on = Switch()
        self.sw_on.setToolTip(tr("gprof.enabled") + "\n" + tr("gprof.enabled_d"))
        self.sw_on.setAccessibleName(tr("gprof.enabled"))
        self.sw_on.clicked.connect(self._switched)
        top.addWidget(self.sw_on)
        v.addLayout(top)
        v.addWidget(label(tr("v79.prof_auto"), "desc", wrap=True))

        self.boxes, self.titles, self.rows = {}, {}, {}
        th = GP.available_threads()  # 7.6: лише режими, що мають сенс на цьому процесорі
        for key, values, names, t in (
                ("power", GP.POWER, [tr(f"gprof.power.{x}") for x in GP.POWER], "gprof.power_t"),
                ("gpu", GP.GPU, [tr(f"gprof.gpu.{x}") for x in GP.GPU], "gprof.gpu_t"),
                ("prio", GP.PRIO, [tr(f"gprof.prio.{x}") for x in GP.PRIO], "gprof.prio_t"),
                ("threads", th, [tr(f"gprof.threads.{x}") for x in th], "gprof.threads_t"),
                ("vibrance", GP.VIBRANCE, [tr("v79.vivid.keep") if x == "keep" else f"{x}%" for x in GP.VIBRANCE],
                 "v79.vivid_t")):
            cb = _Combo()
            cb.addItems(names)
            cb.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            cb.activated.connect(self._edited)
            self._row(v, key, tr(t), cb)
            self.boxes[key] = (cb, values)
            if key == "power":
                # 7.9 (аудит): на Ryzen і ноутбуці «Максимальна продуктивність» зазвичай шкодить — вибір лишається
                # за людиною, але причину видно
                self.power_note = self._note(v)
            if key == "threads":
                self.delay = _Spin()
                self.delay.setRange(0, GP.MAX_DELAY)
                self.delay.setSuffix(" " + tr("gprof.delay_unit"))
                self.delay.valueChanged.connect(self._edited)
                self._row(v, "delay", tr("gprof.delay_t"), self.delay)
                # 7.8: суворий античит — пріоритет і потоки гри неактивні (обережний режим), з поясненням чому
                self.ac_note = self._note(v)
        self._tip("prio", tr("gprof.prio_d"))
        self._tip("threads", tr("gprof.threads_d"))
        self._tip("delay", tr("gprof.delay_d"))
        self._tip("vibrance", tr("v79.vivid_d"))

        # режим гри й сценарії (gamescene.py): екрани, сон, частота — усе повертається після гри
        self.sw = {}
        for key, t in [("boost", "gprof.boost_t")] + [(k, f"v78g.sc_{k}") for k in GP.SCENE_KEYS]:
            sw = Switch()
            sw.clicked.connect(self._edited)
            self._row(v, key, tr(t), sw)
            self._tip(key, tr("gprof.boost_d" if key == "boost" else f"v78g.sc_{key}_d"))
            self.sw[key] = sw

        self.fps_box = vbox(spacing=3)
        self.fps_labels = []
        v.addLayout(self.fps_box)
        h = hbox(spacing=8)
        self.btn_remove = button(tr("gprof.remove"), "ghost", self._remove)
        h.addWidget(self.btn_remove)
        h.addStretch()
        if on_fps:
            h.addWidget(button(tr("gprof.fps_open"), "ghost", lambda: on_fps(self.g)))
        v.addLayout(h)
        v.addStretch()

    def retheme(self) -> None:
        """7.9 (аудит): rgba() ui_kit.remap_widget не перефарбовує — після зміни теми наживо тло лишалося старим."""
        c = qc("surf", 150)
        self.setStyleSheet(f"QFrame#profPanel {{ background: rgba({c.red()},{c.green()},{c.blue()},{c.alpha()}); "
                           f"border: 1px solid {T['line2']}; border-radius: 14px; }}"
                           f"QFrame#profPanel QLabel#rowTitle:disabled {{ color: {T['mute']}; }}")

    # ── будова ──
    def _row(self, v, key: str, title: str, w) -> None:
        box = QWidget()
        h = hbox(box, spacing=12)
        lb = label(title, "rowTitle", wrap=True)
        switch = isinstance(w, Switch)
        h.addWidget(lb, 1 if switch else 3)
        h.addWidget(w, 0 if switch else 5, Qt.AlignmentFlag.AlignVCenter)
        w.setAccessibleName(title)
        v.addWidget(box)
        self.titles[key], self.rows[key] = lb, box

    @staticmethod
    def _note(v):
        lb = label("", "desc", wrap=True)
        lb.setStyleSheet(f"color:{T['warn']};")
        lb.hide()
        v.addWidget(lb)
        return lb

    def _tip(self, key: str, text: str) -> None:
        self.rows[key].setToolTip(text)

    # ── гра ──
    def load(self, g: dict, hw: dict = None) -> None:
        """Показати профіль гри. Щойно змінене, але ще не записане, — важливіше за файл налаштувань."""
        hw = hw or {}
        self.g = g
        key = g.get("key")
        held = self._todo.get(key) or self._now.get(key)
        p = held[1] if held else GP.profiles().get(key)
        self._new = p is None
        p = p or dict(GP.DEFAULT)
        for k, (cb, values) in self.boxes.items():
            cb.setCurrentIndex(values.index(p[k]) if p.get(k) in values else 0)
        # 7.9 (аудит 2): профілю ще немає — вимикач вимкнений: увімкнений казав, що щось уже діє
        self.sw_on.set_quiet(p["enabled"] and not self._new)
        for k, sw in self.sw.items():
            sw.set_quiet(bool(p.get(k)))
        self.delay.blockSignals(True)
        self.delay.setValue(int(p.get("delay") or 0))
        self.delay.blockSignals(False)
        self.rows["vibrance"].setVisible(bool(hw.get("nvidia")) or p["vibrance"] != "keep")

        power_d, gpu_d = tr("gprof.power_d"), tr("gprof.gpu_d")
        if F.boost_power_skip() == "ryzen":  # чому вибране тут «Максимальна» нічого не змінить
            power_d += " " + tr("v79.why_power_ryzen")
        try:
            import mining as MG
            if hw and MG.active(hw):
                gpu_d += " " + tr("gprof.gpu_d_mining", gpu=MG.model(hw))
        except Exception:  # noqa: BLE001 — підказка про майнінгову карту не обов'язкова
            pass
        self._tip("power", power_d)
        self._tip("gpu", gpu_d)
        self.power_note.setText(tr("v79.prof_laptop") if hw.get("laptop") else tr("v79.prof_ryzen")
                                if hw.get("amd_cpu") and "ryzen" in str(hw.get("cpu")).lower() else "")
        self.ac = AC.cautious(g)
        for k in ("prio", "threads"):
            self.boxes[k][0].setEnabled(not self.ac)
            self.boxes[k][0].setToolTip(AC.tooltip(self.ac) if self.ac else "")
        self.delay.setEnabled(not self.ac)  # затримка стосується лише пріоритету й потоків
        self.ac_note.setText(tr("v78ac.prof_off", ac=self.ac["name"]) if self.ac else "")
        self.ac_note.setVisible(bool(self.ac))
        self._fill_fps()
        self.sync_state()

    def _fill_fps(self) -> None:
        """Що дав профіль: «до / після» і звичайні сесії. Самі заміри — на графіку картки."""
        for lb in self.fps_labels:
            lb.hide()
            self.fps_box.removeWidget(lb)
            lb.deleteLater()
        self.fps_labels = []
        for text, obj, col in fps_lines(dict(GP.fps_info(self.g), rows=[])):
            lb = label(text, "desc" if obj == "rowTitle" else obj, wrap=True)
            if col:
                lb.setStyleSheet(f"color:{col};")
            self.fps_box.addWidget(lb)
            self.fps_labels.append(lb)

    def sync_state(self) -> None:
        since = GP.MANAGER.since(self.g.get("key"))
        self.state.setVisible(bool(since))
        if since:
            style_badge(self.state, tr("gprof.badge_on"), "ok")
            self.state.setToolTip(tr("gprof.active_since", when=_when(since)))
        cb, values = self.boxes["power"]
        # 7.9 (аудит 2): збережений профіль вимкнено — його поля бліді й неактивні: зараз вони нічого не роблять
        for box in self.rows.values():
            box.setEnabled(self._new or self.sw_on.isChecked())
        self.power_note.setVisible(bool(self.power_note.text()) and values[cb.currentIndex()] == "ultimate")
        key = self.g.get("key")
        held = self._todo.get(key) or self._now.get(key)
        self.btn_remove.setVisible(bool(held[1]) if held else key in GP.profiles())

    def profile(self) -> dict:
        p = {k: values[cb.currentIndex()] for k, (cb, values) in self.boxes.items()}
        p.update(enabled=self.sw_on.isChecked(), delay=int(self.delay.value()))
        p.update({k: sw.isChecked() for k, sw in self.sw.items()})
        return GP.clean(p)

    # ── збереження ──
    def _switched(self, *_a) -> None:
        self._new = False
        self._edited()

    def _edited(self, *_a) -> None:
        if self._new:  # перша зміна створює ввімкнений профіль
            self._new = False
            self.sw_on.set_quiet(True)
        self._todo[self.g["key"]] = (self.g, self.profile())
        self.sync_state()
        self._timer.start()

    def _remove(self) -> None:
        g = self.g
        if not Ask.ask(self, tr("gprof.remove"), tr("gprof.remove_q", game=g.get("name", "")), tr("gprof.remove"),
                       "danger"):
            return
        self._todo[g["key"]] = (g, None)
        self._pump()

    def _pump(self) -> None:
        """Записати наступний профіль. Лише один запис водночас: інакше старіший міг би закінчитися останнім."""
        if self._now or not self._todo or not self.save:
            return
        key = next(iter(self._todo))
        self._now = {key: self._todo.pop(key)}

        def done():
            self._now = {}
            self._pump()
        self.save(*self._now[key], done)

    def take(self) -> list:
        """7.9 (аудит): закриття OptimaX — забрати незаписані зміни [(гра, профіль)], щоб записати їх одразу. Із тим, що
        записується зараз: повтор нічого не змінює, зате закриття дочекається й його."""
        self._timer.stop()
        out = [*self._now.values(), *self._todo.values()]
        self._todo = {}
        return out

    def hideEvent(self, e):
        self._pump()  # пішли зі сторінки одразу після зміни — не чекаємо паузи
        super().hideEvent(e)
