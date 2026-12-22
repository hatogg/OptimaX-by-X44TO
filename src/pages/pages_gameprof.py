"""
OptimaX — вікно «Профіль гри» (Game Booster 2.0) для картки гри в «Бібліотеці» (логіка — gameprof.py).
"""
from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QFrame, QSpinBox, QWidget, QScrollArea

import anticheat as AC
import features as F
import gameprof as GP
from i18n import tr
from ui_kit import (T, label, button, vbox, hbox, badge, style_badge, Switch, Segmented, Ask, dark_titlebar,
                    fade_in_window)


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
        out.append((tr(f"gprof.real_v.{real['verdict']}", d=f"{real.get('d_avg') or 0:+.1f}",
                       m=f"{real.get('noise') or 0:.1f}"), "desc", col))
        out.append((tr("gprof.real_note"), "muted", None))
    return out


class ProfileDialog(QDialog):
    """Профіль однієї гри. Після exec(): action — "save" / "remove" / None, profile() — вибрані значення."""
    WIDTH = 640

    def __init__(self, parent, g: dict, hw: dict = None, on_fps=None):
        super().__init__(parent)
        self.g = g
        self.action = None
        self.setWindowTitle(tr("gprof.title", game=g.get("name", "")))
        self.setModal(True)
        self.setFixedWidth(self.WIDTH)
        p = GP.profile(g)
        # 7.6: вміст прокручується — з «Потоками гри» й затримкою вікно вище за екран 768–900 px, і Qt стискав
        # рядки (перемикачі ставали порожніми смугами); кнопки лишаються внизу завжди
        outer = vbox(self, (0, 0, 0, 0), 0)
        body = QWidget()
        body.setObjectName("profBody")
        body.setStyleSheet("QWidget#profBody { background: transparent; }")
        v = vbox(body, (26, 22, 26, 8), 10)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.Shape.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setStyleSheet("QScrollArea { background: transparent; } QScrollArea > QWidget > QWidget "
                         "{ background: transparent; }")
        sa.setWidget(body)
        outer.addWidget(sa, 1)
        top = hbox(spacing=8)
        top.addWidget(label(tr("gprof.title", game=g.get("name", "")), "h2", wrap=True), 1)
        self.state = badge("", "muted")
        top.addWidget(self.state, 0, Qt.AlignmentFlag.AlignTop)
        v.addLayout(top)
        v.addWidget(label(tr("gprof.sub"), "sub", wrap=True))

        r, rv, _c = self._row(tr("gprof.enabled"), tr("gprof.enabled_d"))
        self.sw_on = Switch()
        self.sw_on.set_quiet(p["enabled"])
        r.insertWidget(0, self.sw_on, 0, Qt.AlignmentFlag.AlignTop)
        v.addWidget(rv)

        self.segs = {}
        # 7.8: суворий античит — пріоритет і потоки гри неактивні (обережний режим), з поясненням чому
        self.ac = AC.cautious(g)
        self.ac_notes = []
        gpu_d = tr("gprof.gpu_d")
        try:
            import mining as MG
            if hw and MG.active(hw):
                gpu_d += " " + tr("gprof.gpu_d_mining", gpu=MG.model(hw))
        except Exception:  # noqa: BLE001 — підказка про майнінгову карту не обов'язкова
            pass
        power_d = tr("gprof.power_d")
        if F.boost_power_skip() == "ryzen":  # 7.9: чому вибране тут «Максимальна» нічого не змінить
            power_d += " " + tr("v79.why_power_ryzen")
        for key, values, title, desc in (("power", GP.POWER, "gprof.power_t", power_d),
                                         ("gpu", GP.GPU, "gprof.gpu_t", gpu_d),
                                         ("prio", GP.PRIO, "gprof.prio_t", tr("gprof.prio_d"))):
            _r, box, col = self._row(tr(title), desc)
            seg = Segmented([tr(f"gprof.{key}.{x}") for x in values])
            seg.select(values.index(p[key]))
            seg.idx = values.index(p[key])
            seg.changed.connect(lambda i, s=seg: setattr(s, "idx", i))
            col.addWidget(seg, 0, Qt.AlignmentFlag.AlignLeft)
            self.segs[key] = (seg, values)
            if key == "prio":
                self._ac_off(seg, col)
            if key == "power" and ((hw or {}).get("amd_cpu") or (hw or {}).get("laptop")):
                # 7.9 (аудит): режим гри на Ryzen «Максимальну продуктивність» не вмикає, а профіль гри мовчки вмикав.
                # Вибір лишається за людиною, але причину видно
                note = label(tr("v79.prof_laptop" if hw.get("laptop") else "v79.prof_ryzen"), "desc", wrap=True)
                note.setStyleSheet(f"color:{T['warn']};")
                col.addWidget(note)
            v.addWidget(box)

        # 7.6: потоки гри — лише режими, що мають сенс на цьому процесорі
        th = GP.available_threads()
        _r, box, col = self._row(tr("gprof.threads_t"), tr("gprof.threads_d"))
        seg = Segmented([tr(f"gprof.threads.{x}") for x in th])
        cur = p["threads"] if p["threads"] in th else "keep"
        seg.select(th.index(cur))
        seg.idx = th.index(cur)
        seg.changed.connect(lambda i, s=seg: setattr(s, "idx", i))
        col.addWidget(seg, 0, Qt.AlignmentFlag.AlignLeft)
        self.segs["threads"] = (seg, th)
        self._ac_off(seg, col)
        v.addWidget(box)
        # 7.6: затримка після запуску гри
        dr, box, col = self._row(tr("gprof.delay_t"), tr("gprof.delay_d"))
        self.delay = QSpinBox()
        self.delay.setRange(0, GP.MAX_DELAY)
        self.delay.setSuffix(" " + tr("gprof.delay_unit"))
        self.delay.setValue(int(p.get("delay") or 0))
        dr.addWidget(self.delay, 0, Qt.AlignmentFlag.AlignVCenter)
        v.addWidget(box)

        r, rv, _c = self._row(tr("gprof.boost_t"), tr("gprof.boost_d"))
        self.sw_boost = Switch()
        self.sw_boost.set_quiet(p["boost"])
        r.insertWidget(0, self.sw_boost, 0, Qt.AlignmentFlag.AlignTop)
        v.addWidget(rv)
        # 7.8: сценарії гри (gamescene.py) — що зробити з екранами й сном, поки гра працює; усе повертається після гри
        self.sw_scene = {}
        for key in GP.SCENE_KEYS:
            r, rv, _c = self._row(tr(f"v78g.sc_{key}"), tr(f"v78g.sc_{key}_d"))
            sw = Switch()
            sw.set_quiet(bool(p.get(key)))
            r.insertWidget(0, sw, 0, Qt.AlignmentFlag.AlignTop)
            self.sw_scene[key] = sw
            v.addWidget(rv)

        # 7.9: насиченість кольорів NVIDIA на час гри — лише коли є карта NVIDIA
        _r, box, col = self._row(tr("v79.vivid_t"), tr("v79.vivid_d"))
        seg = Segmented([tr("v79.vivid.keep") if x == "keep" else f"{x}%" for x in GP.VIBRANCE])
        cur = p.get("vibrance", "keep") if p.get("vibrance", "keep") in GP.VIBRANCE else "keep"
        seg.select(GP.VIBRANCE.index(cur))
        seg.idx = GP.VIBRANCE.index(cur)
        seg.changed.connect(lambda i, s=seg: setattr(s, "idx", i))
        col.addWidget(seg, 0, Qt.AlignmentFlag.AlignLeft)
        self.segs["vibrance"] = (seg, GP.VIBRANCE)
        box.setVisible(bool((hw or {}).get("nvidia")) or cur != "keep")
        v.addWidget(box)

        # FPS цієї гри — лише справжні заміри
        fh = hbox(spacing=8)
        fh.addWidget(label(tr("gprof.fps_t"), "h3"), 1)
        if on_fps:
            fh.addWidget(button(tr("gprof.fps_open"), "ghost", lambda: (self.reject(), on_fps())))
        v.addLayout(fh)
        lines = fps_lines(GP.fps_info(g))
        self.fps_labels = []
        for text, obj, col in lines or [(tr("gprof.fps_none"), "desc", None)]:
            lb = label(text, obj, wrap=True)
            if col:
                lb.setStyleSheet(f"color:{col};")
            v.addWidget(lb)
            self.fps_labels.append(lb)

        h = hbox(margins=(26, 10, 26, 20), spacing=8)
        self.btn_remove = button(tr("gprof.remove"), "ghost", self._remove)
        self.btn_remove.setVisible(GP.is_set(p) or (g.get("key") in GP.profiles()))
        h.addWidget(self.btn_remove)
        h.addStretch()
        h.addWidget(button(tr("btn.cancel"), None, self.reject))
        ok = button(tr("gprof.save"), "primary", self._save)
        ok.setDefault(True)
        h.addWidget(ok)
        outer.addLayout(h)
        self.sync_state()
        # висота — за вмістом, але не вища за екран
        scr = self.screen().availableGeometry().height() if self.screen() else 900
        body.adjustSize()
        self.resize(self.WIDTH, min(body.sizeHint().height() + 90, int(scr * 0.9)))

    def _ac_off(self, seg, col) -> None:
        """Вибір неактивний, а під ним — чому (значення в профілі лишається, але не застосовується)."""
        if not self.ac:
            return
        seg.setEnabled(False)
        seg.setToolTip(AC.tooltip(self.ac))
        note = label(tr("v78ac.prof_off", ac=AC.label(self.ac)), "desc", wrap=True)
        note.setStyleSheet(f"color:{T['warn']};")
        col.addWidget(note)
        self.ac_notes.append(note)

    def _row(self, title: str, desc: str):
        f = QFrame()
        f.setObjectName("row")
        h = hbox(f, (14, 10, 14, 10), 12)
        col = vbox(spacing=4)
        head = hbox(spacing=10)
        head.addWidget(label(title, "rowTitle"), 1)
        col.addLayout(head)
        col.addWidget(label(desc, "desc", wrap=True))
        h.addLayout(col, 1)
        return h, f, col

    def sync_state(self):
        key = self.g.get("key")
        since = GP.MANAGER.since(key)
        if since:
            style_badge(self.state, tr("gprof.badge_on"), "ok")
            self.state.setToolTip(tr("gprof.active_since", when=_when(since)))
        elif GP.has_profile(self.g):
            style_badge(self.state, tr("gprof.badge_set"), "acc")
        else:
            self.state.hide()

    def profile(self) -> dict:
        p = {k: values[seg.idx] for k, (seg, values) in self.segs.items()}
        p.update(enabled=self.sw_on.isChecked(), boost=self.sw_boost.isChecked(), delay=int(self.delay.value()))
        p.update({k: sw.isChecked() for k, sw in self.sw_scene.items()})
        return GP.clean(p)

    def _save(self):
        self.action = "save"
        self.accept()

    def _remove(self):
        if not Ask.ask(self, tr("gprof.remove"), tr("gprof.remove_q", game=self.g.get("name", "")),
                       tr("gprof.remove"), "danger"):
            return
        self.action = "remove"
        self.accept()

    def showEvent(self, e):
        dark_titlebar(self)
        fade_in_window(self)
        super().showEvent(e)
