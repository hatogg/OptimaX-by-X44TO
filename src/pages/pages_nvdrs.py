"""
OptimaX 7.5 — вікно «Драйвер NVIDIA» для гри з «Бібліотеки» (логіка — nvdrs.py).
"""
from __future__ import annotations

import ntpath

from PyQt6.QtWidgets import QComboBox, QDialog, QFrame

import engine as E
import nvdrs as NV
from i18n import tr
from ui_kit import label, button, vbox, hbox, Ask, Worker, dark_titlebar, fade_in_window


def game_exe(g: dict) -> str:
    """exe гри для профілю драйвера (лише ім'я файлу — так NVIDIA впізнає гру)."""
    main = g.get("main") if isinstance(g.get("main"), str) else ""
    exe = ntpath.basename(main)
    return exe if NV.exe_ok(exe) else ""


class NvProfileDialog(QDialog):
    """Після exec(): action — "apply" / "restore" / None, wanted — {параметр: значення}."""
    WIDTH = 660
    COMBO_W = 250

    def __init__(self, parent, g: dict, exe: str):
        super().__init__(parent)
        self.exe = exe
        self.path = g.get("main") if isinstance(g.get("main"), str) else ""
        self.g = g
        self.action = None
        self.wanted = {}
        self.setWindowTitle(tr("nvp.title", game=g.get("name", "")))
        self.setModal(True)
        self.setFixedWidth(self.WIDTH)
        v = vbox(self, (26, 22, 26, 20), 10)
        v.addWidget(label(tr("nvp.title", game=g.get("name", "")), "h2", wrap=True))
        v.addWidget(label(tr("nvp.sub"), "sub", wrap=True))
        v.addWidget(label(tr("nvp.exe", exe=exe), "desc"))
        # 7.5 (аудит): база драйвера читається у фоні — завантаження профілів може тривати, вікно не замерзає
        self.prof_l = label(tr("nvp.reading"), "desc", wrap=True)
        v.addWidget(self.prof_l)
        self.cur_l = {}
        self.segs = {}
        for key in NV.ORDER:
            box = QFrame()
            box.setObjectName("row")
            col = vbox(box, (14, 10, 14, 10), 4)
            col.addWidget(label(tr(f"nvp.k.{key}"), "rowTitle", wrap=True))
            col.addWidget(label(tr(f"nvp.d.{key}"), "desc", wrap=True))
            h = hbox(spacing=12)
            opts = NV.choices(key)
            cb = QComboBox()
            cb.addItems([tr("nvp.keep")] + [t for _v, t in opts])
            cb.setFixedWidth(self.COMBO_W)
            h.addWidget(cb)
            cl = label("", "muted", wrap=True)
            h.addWidget(cl, 1)
            self.cur_l[key] = cl
            col.addLayout(h)
            self.segs[key] = (cb, [None] + [x for x, _t in opts])
            v.addWidget(box)
        # 7.5.3: «Розумний ліміт» — ліміт кадрів із заміру цієї гри (1% low + 15%) і максимальна продуктивність
        self.smart_l = label("", "desc", wrap=True)
        self.smart_l.setVisible(False)
        v.addWidget(self.smart_l)
        v.addSpacing(6)
        h = hbox(spacing=8)
        h.addWidget(button(tr("nvp.smart"), "ghost", self._smart))
        self.btn_restore = button(tr("nvp.restore"), "ghost", self._restore)
        self.btn_restore.setVisible(E.JOURNAL.has(NV.tweak_id(exe)))
        h.addWidget(self.btn_restore)
        h.addStretch()
        h.addWidget(button(tr("btn.cancel"), None, self.reject))
        ok = button(tr("nvp.apply"), "primary", self._apply)
        ok.setDefault(True)
        h.addWidget(ok)
        v.addLayout(h)
        self._w = Worker(lambda log, p: NV.read(exe, self.path))
        self._w.result.connect(self._read_done)
        self._w.start()

    def _read_done(self, cur):
        if not isinstance(cur, dict) or "values" not in cur:
            err = cur.get("error") if isinstance(cur, dict) else "?"
            self.prof_l.setText(tr("nvp.read_err", err=str(err)[:160]))
            return
        self.prof_l.setText(tr("nvp.profile", prof=cur["profile"]) if cur["profile"] else tr("nvp.no_profile"))
        for key, cl in self.cur_l.items():
            val = cur["values"].get(key)
            cl.setText(tr("nvp.cur", v=NV.label(key, val)) if val is not None else tr("nvp.cur_none"))

    def done(self, r):
        w = getattr(self, "_w", None)
        if w is not None and w.isRunning():
            w.wait(5000)  # потік читання не має пережити вікно
        super().done(r)

    def selected(self) -> dict:
        out = {}
        for key, (cb, values) in self.segs.items():
            i = cb.currentIndex()
            val = values[i] if 0 <= i < len(values) else None
            if val is not None:
                out[key] = val
        return out

    def _smart(self):
        import library as LB
        sm = NV.smart_from_history(LB.fps_history(self.g.get("exes") or [self.exe.lower()]))
        self.smart_l.setVisible(True)
        if not sm:
            self.smart_l.setText(tr("nvp.smart_none"))
            return
        cb, values = self.segs["fps"]
        if sm["cap"] not in values:
            cb.addItem(NV.label("fps", sm["cap"]))
            values.append(sm["cap"])
        cb.setCurrentIndex(values.index(sm["cap"]))
        pcb, pvalues = self.segs["power"]
        pcb.setCurrentIndex(pvalues.index(NV.SETTINGS["power"][1]["max"]))
        self.smart_l.setText(tr("nvp.smart_set", cap=sm["cap"], low=sm["low1"], avg=sm["avg"], n=sm["runs"]))

    def _apply(self):
        self.wanted = self.selected()
        if not self.wanted:
            Ask.info(self, tr("nvp.btn"), tr("nvp.nothing"))
            return
        self.action = "apply"
        self.accept()

    def _restore(self):
        self.action = "restore"
        self.accept()

    def showEvent(self, e):
        dark_titlebar(self)
        super().showEvent(e)
        # вікно з фіксованою шириною: висоту з перенесеними описами Qt сам не перераховує (heightForWidth)
        lay = self.layout()
        if lay is not None and lay.hasHeightForWidth():
            self.setMinimumHeight(lay.totalHeightForWidth(self.WIDTH))
        fade_in_window(self)
