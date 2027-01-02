"""
OptimaX — сторінки інструментів: Ігри, Ноутбук, Очищення, Автозавантаження, Резервні копії, Налаштування, а також
перевірка збірки (BuildCheck) для розділу Hardware Center.
"""
from __future__ import annotations

import os
import subprocess
from datetime import datetime

from PyQt6.QtCore import Qt, QFileInfo, QRectF, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QWidget, QFrame, QFileDialog, QFileIconProvider, QLabel, QMenu, QScrollArea,
                             QSpinBox, QStackedWidget, QComboBox, QGridLayout)

import engine as E
import features as F
import freezecatch as FZ
import game_ui as GU
import guard as G
import hardware as H
import hotkeys as HK
import i18n
import lifecycle as L
import mining as MG
import power as PW
import secfs as SF
import whatsnew as WN
import ui_motion as UM
import updater as U
from i18n import tr
from pages_optimize import TweakRow
import ui_kit as UK
from ui_kit import (T, label, button, card, card_head,
                     vbox, hbox, badge, make_font, dot, scroller, page_header, bottom_bar,
                    clear_layout, section_card, Switch, Check, Ring, OptionCard, Segmented, chip, Ask, RunDialog,
                    LogView, png_icon, APP_DIR, LOG, tip_text, Columns)

AFTERBURNER_URL = "https://www.msi.com/Landing/afterburner/graphics-cards"
SOURCE_URL = "https://github.com/hatogg/OptimaX-by-X44TO"  # 7.4: сирці й ліцензії (AGPL-3.0)


PROFILES = ("custom", "latency", "stable")  # профілі режиму гри (features.BOOST_PROFILES)


def page_body(margins=(32, 4, 32, 24), spacing=14):
    body = QWidget()
    v = vbox(body, margins, spacing)
    return body, v


class ActionRow(QFrame):
    def __init__(self, title: str, desc: str, run, btn_text: str = None):
        super().__init__()
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        h = hbox(self, (14, 10, 14, 10), 14)
        v = vbox(spacing=3)
        v.addWidget(label(title, "rowTitle"))
        v.addWidget(label(desc, "desc", wrap=True))
        h.addLayout(v, 1)
        self.btn = button(btn_text or tr("btn.run"))
        self.btn.setFixedWidth(124)
        self.btn.clicked.connect(lambda _=False: run(self.btn))
        h.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignVCenter)


def toggle_row(main, t: E.Tweak, rows: list, title: str = None) -> TweakRow:
    """Рядок, що застосовує або відкочує твік одразу при перемиканні."""
    row = TweakRow(t, title=title, impact=False)
    row.clicked.connect(lambda on, r=row: main.toggle_tweak(r, on))
    rows.append(row)
    return row


def sync_toggles(rows: list, hw: dict) -> None:
    for row in rows:
        if hw:
            row.set_compat(*E.compat(row.t, hw))
        row.sw.set_quiet(E.probe(row.t))
        row.applied.hide()


# ───────────────────────── Ігри ─────────────────────────
# 7.9: перемикачі режиму гри — групами за змістом (раніше 14 плиток ішли одним списком у порядку появи у версіях)
BOOST_GROUPS = (("speed", ("power", "timer", "purge", "prio_all")),
                ("quiet", ("services", "kill", "bg_low", "balance")),
                ("focus", ("dnd", "winkey", "wu_hold")),
                ("auto", ("auto", "found", "balance_always")))
BOOST_ICONS = {"power": "bolt", "timer": "timer", "purge": "ram", "prio_all": "rocket", "services": "gear",
               "kill": "block", "bg_low": "bars", "balance": "sliders", "dnd": "moon", "winkey": "grid",
               "wu_hold": "download", "auto": "gamepad", "found": "search", "balance_always": "cores"}
BOOST_SHORT = ("prio_all", "bg_low", "balance", "winkey", "wu_hold", "auto", "found", "balance_always")


class GameRow(QFrame):
    def __init__(self, g: dict, page):
        super().__init__()
        self.g, self.page = g, page
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        v = vbox(self, (14, 10, 14, 10), 6)
        top = hbox(spacing=12)
        self.av = QLabel()  # 7.9: мініатюра гри — рядки легше розрізнити, ніж за самими шляхами
        self.retheme()
        top.addWidget(self.av)
        tv = vbox(spacing=1)
        tv.addWidget(label(F.game_name(g["path"]), "rowTitle"))
        p = label(g["path"], "muted")
        p.setToolTip(tip_text(g["path"]))
        tv.addWidget(p)
        top.addLayout(tv, 1)
        self.btn_prof = button("", "ghost", self._profile_menu)
        self.btn_prof.setToolTip(tr("games.prof.tip"))
        self._sync_prof()
        top.addWidget(self.btn_prof)
        top.addWidget(button(tr("games.remove"), "ghost", lambda: page.remove(g["path"])))
        v.addLayout(top)
        chips = hbox(spacing=6)
        self.chips = {}
        for opt in ("prio", "dgpu", "fso", "cores", "boost"):
            c = chip(tr(f"games.opt.{opt}"))
            c.setToolTip(tr(f"games.opt.{opt}.tip"))
            c.setChecked(bool(g.get(opt)))
            c.clicked.connect(lambda on, o=opt: page.set_option(self, o, on))
            chips.addWidget(c)
            self.chips[opt] = c
        chips.addStretch()
        v.addLayout(chips)

    def retheme(self):
        self.av.setPixmap(avatar(F.game_name(self.g["path"]), self.g["path"]))

    def _sync_prof(self):
        p = self.g.get("profile") or ""
        self.btn_prof.setText(tr("games.prof", name=tr(f"g.prof.{p}") if p in PROFILES else tr("games.prof.global")))

    def _profile_menu(self):
        m = QMenu(self)
        for p in ("",) + PROFILES[1:]:
            name = tr(f"g.prof.{p}") if p else tr("games.prof.global")
            a = m.addAction(("✓  " if (self.g.get("profile") or "") == p else "    ") + name)
            a.triggered.connect(lambda _=False, p=p: self._set_prof(p))
        m.exec(self.btn_prof.mapToGlobal(self.btn_prof.rect().bottomLeft()))
        old, self.menu = getattr(self, "menu", None), m  # 7.5.1: попереднє меню не живе до кінця роботи
        if old is not None and old is not m:
            old.deleteLater()

    def _set_prof(self, p: str):
        F.update_game(self.g["path"], profile=p)
        self.g["profile"] = p
        self._sync_prof()

    def set_hw(self, hw: dict):
        ok = bool(hw.get("multi_gpu") or hw.get("laptop"))
        self.chips["dgpu"].setEnabled(ok or self.chips["dgpu"].isChecked())
        if not ok:
            self.chips["dgpu"].setToolTip(tr("games.opt.dgpu.na"))
        mode = hw.get("cores_mode")
        self.chips["cores"].setEnabled(bool(mode) or self.chips["cores"].isChecked())
        self.chips["cores"].setToolTip(tr(f"games.opt.cores.tip.{mode}") if mode else tr("games.opt.cores.na"))


def avatar(name: str, path: str = "", size: int = 40) -> QPixmap:
    """Мініатюра гри: значок її exe, а якщо файла немає — монограма на графіті."""
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(T["line2"]), 1))
    p.setBrush(QColor(T["surf2"]))
    p.drawRoundedRect(QRectF(0.5, 0.5, size - 1, size - 1), 10, 10)
    ic = QFileIconProvider().icon(QFileInfo(path)).pixmap(24, 24) if path and os.path.isfile(path) else None
    if ic is not None and not ic.isNull():
        p.drawPixmap((size - 24) // 2, (size - 24) // 2, ic)
    else:
        p.setPen(QColor(T["sub"]))
        p.setFont(make_font(14, QFont.Weight.Medium, mono=True))
        p.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, GU.initials(name))
    p.end()
    return pm


from pages_mining import MiningCard  # noqa: E402,F401  (розділ майнінгової карти)


class ReportCard(QWidget):
    """7.9: звіт після останньої гри (gamereport.py) з вибором, кого приглушувати наступного разу. Гри ще не було —
    картки немає."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.box = vbox(self, spacing=14)
        self.refresh()

    def refresh(self) -> None:
        import gamereport as GR
        import library as LB
        clear_layout(self.box)
        r = GR.last()
        self.setVisible(bool(r))
        if not r:
            return
        self.box.addWidget(GU.GroupHead(tr("v79r.group")))
        when = datetime.fromtimestamp(r["start"]).strftime("%d.%m %H:%M")
        c, v = section_card(r["name"], tr("v79r.when", when=when, dur=LB.fmt_hours(int(r["end"] - r["start"]))), "bars")
        fps = r["fps"]
        row = hbox(margins=(14, 4, 14, 8), spacing=36)
        for key, val, fmt in (("fps", fps.get("avg"), "{:.0f}"), ("low", fps.get("low1"), "{:.0f}"),
                              ("stut", fps.get("stutters_pm"), "{:.1f}"), ("usual", fps.get("usual"), "{:.0f}")):
            if val is not None or key in ("fps", "low"):
                row.addWidget(GU.Readout(tr(f"v79r.{key}"), "—" if val is None else fmt.format(val), 24))
        row.addStretch()
        v.addLayout(row)
        src = fps.get("src")
        lines = [tr(f"v79r.src_{src}", n=fps.get("n") or 1) if src in ("session", "sample") else tr("v79r.src_none"),
                 self._boost(r["boost"])]
        if r["freezes"]:
            lines.append(tr("v79r.fz", what=", ".join(
                f"{tr('fz.short.' + k)} — {n}" for k, n in r["freezes"].items() if k in FZ.ORDER)))
        if not r["bg"]:
            lines.append(tr("v79r.bg_na" if r["bg"] is None else "v79r.bg_none"))
        t = label("\n".join(lines), "desc", wrap=True)
        t.setContentsMargins(14, 0, 14, 8)
        v.addWidget(t)
        self._stutters(v, r.get("stutters"))
        for p in r["bg"] or []:
            v.addWidget(self._app(p, r["exes"]))
        self.box.addWidget(c)

    @staticmethod
    def _stutters(v, st) -> None:
        """7.10: «Чому був фриз» — скільки фризів на кожну причину, найдовші поіменно й що робити з головною."""
        box = vbox(margins=(14, 4, 14, 10), spacing=3)
        box.addWidget(label(tr("stut.t"), "rowTitle"))
        if not st:
            text = [tr("stut.na")]
        elif not st["causes"]:
            text = [tr("stut.none")]
        else:
            by = sorted(st["causes"].items(), key=lambda kv: -kv[1])
            text = [tr("stut.sum", n=sum(st["causes"].values()),
                       what=", ".join(f"{tr('stut.c.' + c)} — {n}" for c, n in by))]
            text += ["   " + tr("stut.one", at=datetime.fromtimestamp(t).strftime("%H:%M:%S"), ms=ms,
                                what=tr("stut.c." + c)) for t, ms, c in st["top"]]
            text.append(tr("stut.do." + next((c for c, _n in by if c != "unknown"), "unknown")))
        box.addWidget(label("\n".join(text), "desc", wrap=True))
        v.addLayout(box)

    @staticmethod
    def _boost(b) -> str:
        if not b:
            return tr("v79r.boost_off")
        what = [tr("v79r.b_power")] if b.get("power") else []
        what += [tr(f"v79r.b_{k}", n=b[k]) for k in ("services", "bg") if b[k]]
        what += [tr(f"v79r.b_{k}") for k in ("prio", "dnd") if b.get(k)]
        return tr("v79r.boost", what=", ".join(what) or tr("v79r.b_none"))

    def _app(self, p: dict, exes: list) -> QFrame:
        import bgrules as BR
        mode = BR.mode_of(exes, p["name"])
        f = QFrame()
        f.setObjectName("row")
        h = hbox(f, (14, 8, 14, 8), 12)
        tv = vbox(spacing=2)
        tv.addWidget(label(p["name"], "rowTitle"))
        sub = [tr("v79r.cpu", cpu=p["cpu"])] + ([tr("v79r.suspect")] if p.get("suspect") else []) + \
            ([tr("v79r.m_never")] if mode == "never" else [])
        tv.addWidget(label(" · ".join(sub), "desc", wrap=True))
        h.addLayout(tv, 1)
        if mode in ("low", "keep"):
            h.addWidget(badge(tr(f"v79r.m_{mode}"), "ok" if mode == "low" else "muted"))
        if mode != "never":
            to = "keep" if mode == "low" else "low"
            h.addWidget(button(tr(f"v79r.do_{to}"), None, lambda: self._set(exes, p["name"], to)))
        return f

    def _set(self, exes: list, name: str, mode: str) -> None:
        import bgrules as BR
        BR.set_rule(exes, name, mode)
        main = self.page.main
        if mode == "low" and not F.boost_options().get("bg_low"):
            main.toast(tr("v79r.need_opt"), "warn")
        else:
            main.toast(tr(f"v79r.set_{mode}", app=name))
        QTimer.singleShot(0, self.refresh)  # не з обробника кнопки, яку refresh() видаляє


class GamesPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.games"), tr("games.sub")))
        body, v = page_body()

        # режим гри. 7.6: перемикачі — плитками (pages_toolhub.ToggleTile), як «Інструменти»
        # 7.9: шапка з показниками (скільки опцій діє, яка гра, скільки часу) і поділками, що загоряються
        from pages_toolhub import TileGrid
        self.hero = GU.GameHero()
        brow = self.hero.row
        self.btn = button(tr("g.btn_on"), "primary", main.toggle_booster)
        self.btn.setMinimumWidth(190)
        brow.addWidget(self.btn)
        caps = GU.keycaps(("Ctrl", "Alt", "G"))
        caps.setToolTip(tr("v79g.hotkey"))
        brow.addWidget(caps, 0, Qt.AlignmentFlag.AlignVCenter)
        self.hot_l = label(tr("v79g.hotkey"), "desc")
        brow.addWidget(self.hot_l, 0, Qt.AlignmentFlag.AlignVCenter)
        brow.addStretch()
        brow.addWidget(label(tr("g.profile"), "desc"))
        self.prof = Segmented([tr("g.prof.custom"), tr("g.prof.latency"), tr("g.prof.stable")], shrink=True)
        self.prof.setToolTip(tr("g.prof.tip"))
        for b in self.prof.btns:  # власні підказки кнопок (повний підпис) не мають ховати пояснення профілів
            b.setToolTip(f"{b.full}\n{tr('g.prof.tip')}")
        self.prof.select(PROFILES.index(F.boost_profile()))
        self.prof.changed.connect(self._set_profile)
        brow.addWidget(self.prof)
        v.addWidget(self.hero)
        self.report = ReportCard(self)  # 7.9: звіт після останньої гри
        v.addWidget(self.report)
        self.opt_sw = {}
        for key in ("power", "services", "kill", "purge", "timer", "dnd", "balance", "bg_low", "winkey", "auto"):
            t = self._tile(key, tr(f"g.opt.{key}"), tr(f"g.opt.{key}.d"))
            t.set_quiet(bool(F.CFG["booster"].get(key)))
            t.clicked.connect(lambda on, k=key: self._set_opt(k, on))
            self.opt_sw[key] = t
        self.found_sw = self._tile("found", tr("v79g.t.found"), tr("g.opt.found.d"))
        self.found_sw.set_quiet(bool(F.CFG["booster"].get("found")))
        self.found_sw.clicked.connect(self._set_found)
        # 7.4: балансувальник фону не лише в режимі гри
        self.always_sw = self._tile("balance_always", tr("g.opt.balance_always"), tr("g.opt.balance_always.d"))
        self.always_sw.set_quiet(bool(F.CFG["booster"].get("balance_always")))
        self.always_sw.clicked.connect(self._set_always)
        self.prio_all_sw = self._tile("prio_all", tr("g.opt.prio_all"), tr("g.opt.prio_all.d"))
        self.prio_all_sw.set_quiet(bool(F.CFG["games_prio_all"]))  # 7.4: високий пріоритет усім іграм — IFEO
        self.prio_all_sw.clicked.connect(self._set_prio_all)
        # 7.8: Windows Update на час гри — сторож служб і період активності (wuhold.py)
        self.wu_sw = self._tile("wu_hold", tr("v78g.opt_wu"), tr("v78g.opt_wu_d"))
        self.wu_sw.set_quiet(bool(F.CFG["booster"].get("wu_hold")))
        self.wu_sw.clicked.connect(lambda on: self._set_opt("wu_hold", bool(on)))
        self.all_sw = dict(self.opt_sw, found=self.found_sw, balance_always=self.always_sw, prio_all=self.prio_all_sw,
                           wu_hold=self.wu_sw)
        self.opt_note = label("", "desc", wrap=True)
        self.opt_note.hide()
        v.addWidget(self.opt_note)
        self.groups = {}
        for gid, keys in BOOST_GROUPS:
            head = GU.GroupHead(tr(f"v79g.g_{gid}"))
            v.addWidget(head)
            v.addWidget(TileGrid([self.all_sw[k] for k in keys]))
            self.groups[gid] = head
        for t in self.all_sw.values():
            t.toggled.connect(lambda _on: self._count())
        self._sync_profile()
        # 7.9: переривання й MSI Mode — тут, а не в «Інструментах → Пристрої»
        from pages_devctl import IrqPanel
        self.irq = IrqPanel(main)
        v.addWidget(self.irq)

        # майнінгова карта без відеовиходів: розділ з'являється, щойно залізо визначено (set_hw)
        self.mining = None
        self.mining_box = vbox()
        v.addLayout(self.mining_box)

        # мої ігри
        self.my_head = GU.GroupHead(tr("v79g.g_my"))
        v.addWidget(self.my_head)
        gc, gv = section_card(tr("games.my"), tr("games.my_d"), "gamepad")
        self.games_box = vbox(spacing=2)
        gv.addLayout(self.games_box)
        self.games_empty = label(tr("games.empty"), "sub", wrap=True)
        self.games_empty.setContentsMargins(14, 6, 14, 10)
        gv.addWidget(self.games_empty)
        ab = hbox(margins=(14, 6, 14, 6), spacing=8)
        ab.addWidget(button(tr("games.add_file"), None, self.add_file))
        self.btn_running = button(tr("games.add_running"), None, self.add_running)
        ab.addWidget(self.btn_running)
        ab.addStretch()
        gv.addLayout(ab)
        v.addWidget(gc)

        v.addStretch()
        outer.addWidget(scroller(body), 1)
        lw = QWidget()
        lv = vbox(lw, (32, 4, 32, 16), 6)
        lv.addWidget(GU.GroupHead(tr("log.title")))
        lv.addWidget(LogView(76))  # 7.9: нижчий — більше місця плиткам на малому екрані
        outer.addWidget(lw)
        self.rows = []
        self.reload()
        self.update_state()
        if main.hw:
            self._mining_card(main.hw)

    def resizeEvent(self, e):
        # 7.9 (аудит): із закріпленим меню чи в найменшому вікні шапка була ширша за сторінку, і разом із нею за правий
        # край виходили всі плитки з перемикачами (прокрутки вбік тут немає) — пояснення клавіш тоді лише в підказці
        self.hot_l.setVisible(e.size().width() >= 1160)
        super().resizeEvent(e)

    @staticmethod
    def _tile(key: str, title: str, full: str):
        """Плитка-перемикач: на ній — короткий опис (якщо повний не влазить у два рядки), повний — у підказці."""
        from pages_toolhub import ToggleTile
        t = ToggleTile(key, BOOST_ICONS[key], title, tr(f"v79g.o.{key}") if key in BOOST_SHORT else full)
        t.tip = full
        t.setToolTip(full)
        return t

    def _mining_card(self, hw: dict):
        if self.mining is None and MG.active(hw):
            self.mining = MiningCard(self.main, hw)
            self.mining_box.addWidget(self.mining)

    def _set_opt(self, key: str, on: bool):
        b = F.CFG["booster"]
        b[key] = on
        if key in F.BOOST_KEYS and F.boost_profile() != "custom" and F.BOOST_PROFILES[F.boost_profile()][key] != on:
            b["profile"] = "custom"  # перемикач змінено вручну — це вже власний набір
            self.prof.select(0)
        F.CFG["booster"] = b
        if key == "winkey" and E.IS_WIN and F.GameBooster().active:  # режим гри вже йде — одразу, без перезапуску
            import winkey as WK
            WK.BLOCKER.start() if on else WK.BLOCKER.stop()
        self._sync_profile()

    def _set_profile(self, i: int):
        b = F.CFG["booster"]
        b["profile"] = PROFILES[i]
        F.CFG["booster"] = b
        self._sync_profile()
        self.main.toast(tr("g.prof_set", name=tr(f"g.prof.{PROFILES[i]}")))

    def _set_prio_all(self, on: bool):
        F.CFG["games_prio_all"] = bool(on)
        F.CFG["games_prio_done"] = []  # 7.4: увімкнули наново — пріоритет знову всім іграм, і відкоченим раніше
        self.main.sync_prio_all(force=True)

    def _set_always(self, on: bool):
        b = F.CFG["booster"]
        b["balance_always"] = bool(on)
        F.CFG["booster"] = b

    def _set_found(self, on: bool):
        b = F.CFG["booster"]
        b["found"] = on
        F.CFG["booster"] = b
        if on and F.game_exes_due():
            F.mark_game_exes()
            import mining as MGx
            self.main.run_quick("games", lambda log, p: F.remember_game_exes(MGx.discover()), silent=True)

    def _sync_profile(self):
        opts = F.boost_options()
        prof = F.boost_profile()
        for k, sw in self.opt_sw.items():
            if k in F.BOOST_KEYS:
                sw.set_quiet(bool(opts.get(k)))
                sw.setToolTip(tr("g.prof.locked", name=tr(f"g.prof.{prof}")) if prof != "custom" else sw.tip)
        self._count()

    def _count(self):
        """7.9: лічильники груп і шапки — скільки опцій увімкнено й справді діє на цьому ПК."""
        live = {k: t.works() for k, t in self.all_sw.items()}
        for gid, keys in BOOST_GROUPS:
            self.groups[gid].set_count(f"{sum(live[k] for k in keys)} / {len(keys)}")
        what = [k for gid, keys in BOOST_GROUPS if gid != "auto" for k in keys]
        self.hero.r_opts.set(f"{sum(live[k] for k in what)} / {len(what)}")

    def show_tab(self, key: str) -> None:
        """7.9: Main.go("devices") — відкрити тут переривання й прокрутити до них."""
        if key != "irq":
            return
        self.irq.open()
        area = self.findChild(QScrollArea)
        if area is not None:
            QTimer.singleShot(0, lambda: area.ensureWidgetVisible(self.irq, 0, 24))

    def sync_notes(self):
        """7.9: чесно на плитках режиму гри — що з увімкненого на цьому ПК не діятиме і чому."""
        why = F.boost_power_skip()
        self.hero.sub.setText(tr("v79g.sub_nopower") if why else tr("g.sub"))
        self.opt_sw["power"].set_note(tr(f"v79.tile_power_{why}") if why else "", "warn", idle=True)
        # оптимізація тримає таймер, а Windows обмежує його самою OptimaX — це не «уже діє»
        useless = not F.boost_timer_useful()
        held = F.timer_held_by_tweak() and not useless
        note = "v79.tile_timer_held" if held else "v79.tile_timer_useless" if useless else ""
        self.opt_sw["timer"].set_note(tr(note) if note else "", "ok" if held else "warn", idle=useless)
        timer = F.boost_timer_why()  # а чому саме — повним текстом над плитками
        full = ([tr(f"v79.why_power_{why}")] if why else []) + ([tr(f"v79.why_timer_{timer}")] if timer else [])
        self.opt_note.setText("\n".join(full))
        self.opt_note.setVisible(bool(full))

    @staticmethod
    def _game_title(path: str) -> str:
        """Назва гри з «Бібліотеки», а немає — з імені exe."""
        import library as LB
        return LB.known_exes().get(os.path.basename(path.replace("\\", "/")).lower()) or F.game_name(path)

    def on_show(self):
        self.irq.sync()

    def update_state(self):
        self.sync_notes()
        self._count()
        on = F.BOOSTER.active
        st = F.CFG["booster_state"] if isinstance(F.CFG["booster_state"], dict) else {}
        # режим увімкнули кнопкою чи гру знайдено в Steam — у стані гри немає: показуємо ту, що зараз працює
        ts, game = st.get("ts"), st.get("game") or (next(iter(self.main.tracker.active), "") if on else "")
        self.hero.set_state(on, int(ts) if isinstance(ts, (int, float)) and not isinstance(ts, bool) else 0,
                            self._game_title(game) if isinstance(game, str) and game else "")
        self.btn.setText(tr("g.btn_off") if on else tr("g.btn_on"))
        self.btn.setObjectName("" if on else "primary")  # 7.9: про роботу каже шапка — кнопка «Вимкнути» спокійна
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)

    def reload(self):
        """Після імпорту профілю: перемикачі режиму гри й «Мої ігри» — з налаштувань."""
        b = F.CFG["booster"]
        for k, sw in dict(self.opt_sw, found=self.found_sw, balance_always=self.always_sw, wu_hold=self.wu_sw).items():
            sw.set_quiet(bool(b.get(k)))
        self.prof.select(PROFILES.index(F.boost_profile()))
        self._sync_profile()
        self.fill_games()

    def fill_games(self):
        clear_layout(self.games_box)
        self.rows = []
        for g in F.CFG["games"] or []:
            r = GameRow(g, self)
            if self.main.hw:
                r.set_hw(self.main.hw)
            self.games_box.addWidget(r)
            self.rows.append(r)
        self.games_empty.setVisible(not self.rows)
        self.my_head.set_count(str(len(self.rows)) if self.rows else "")

    def set_hw(self, hw: dict):
        for r in self.rows:
            r.set_hw(hw)
        self._mining_card(hw)

    def add_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("games.pick"), "", tr("games.filter"))
        if path:
            self._add(os.path.normpath(path))

    def add_running(self):
        apps = F.running_apps()
        if not apps:
            Ask.info(self, tr("games.running_none_t"), tr("games.running_none_d"))
            return
        m = QMenu(self)
        for name, path in apps[:40]:
            act = m.addAction(f"{name}    {path}")
            act.triggered.connect(lambda _=False, p=path: self._add(p))
        m.exec(self.btn_running.mapToGlobal(self.btn_running.rect().bottomLeft()))
        m.deleteLater()  # 7.5.1: меню з батьком після exec() саме не звільняється

    def _add(self, path: str):
        if F.add_game(path):
            self.reload()
            self.main.toast(tr("games.added", name=F.game_name(path)))
        else:
            self.main.toast(tr("games.exists"), "warn")

    def remove(self, path: str):
        def done(r):
            self.reload()
            if UK.outcome(r)[0] == "ok":  # 7.8 (аудит): «вилучено» — лише якщо зміни гри справді відкочено
                self.main.toast(tr("games.removed"))
            else:
                self.main.toast(tr("toast.failed", what=F.game_name(path)), "bad")
        self.main.run_quick(F.game_name(path), lambda log, p: F.remove_game(path, log), silent=True, on_done=done)

    def set_option(self, row: GameRow, opt: str, on: bool):
        path = row.g["path"]
        if on and opt == "prio":
            import anticheat as AC
            ac = AC.for_exe(path)
            if ac:  # 7.8 (аудит): суворий античит — високий пріоритет недоступний (обережний режим)
                row.chips[opt].setChecked(False)
                self.main.toast(tr("v78ac.prio_off", ac=AC.label(ac)), "warn")
                return
        if opt in ("boost", "cores"):  # лише позначки — без зміни системи
            F.update_game(path, **{opt: on})
            row.g[opt] = on
        if opt == "boost":
            return
        if opt == "cores":
            mode = (self.main.hw or {}).get("cores_mode")
            self.main.toast(tr("games.cores_on", mode=tr(f"cores.mode.{mode}")) if on and mode else
                            tr("games.cores_off"))
            return
        row.chips[opt].setEnabled(False)

        def done(r):
            # 7.8 (аудит): опцію зберігаємо лише після успіху; збій — перемикач назад, а не «увімкнено» в налаштуваннях
            ok = UK.outcome(r)[0] == "ok"
            if ok:
                F.update_game(path, **{opt: on})
                row.g[opt] = on
            try:
                row.chips[opt].setEnabled(True)
                if not ok:
                    row.chips[opt].setChecked(not on)
            except RuntimeError:
                pass
        self.main.run_quick(f"{F.game_name(path)}: {tr('games.opt.' + opt)}",
                            lambda log, p: F.set_game_option(path, opt, on, log), on_done=done,
                            ok_msg=tr("games.opt_on" if on else "games.opt_off", opt=tr("games.opt." + opt)))


# ───────────────────────── Перевірка збірки (розділ Hardware Center) ─────────────────────────
class CheckRow(QFrame):
    def __init__(self, c: dict, main):
        super().__init__()
        self.setObjectName("row")
        h = hbox(self, (14, 10, 14, 10), 12)
        h.addWidget(dot(T[{"warn": "warn", "info": "acc2", "ok": "ok"}[c["level"]]], 10), 0,
                    Qt.AlignmentFlag.AlignTop)
        v = vbox(spacing=2)
        v.addWidget(label(c["title"], "rowTitle", wrap=True))
        if c["detail"]:
            v.addWidget(label(c["detail"], "desc", wrap=True))
        h.addLayout(v, 1)
        fix = c.get("fix")
        if fix and c["level"] != "ok":
            kind, val = fix
            b = button(tr(f"fix.{kind}"))
            b.clicked.connect(lambda _=False: main.do_fix(kind, val, b))
            h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)


# вимір DPC/ISR для вибору ядра: що довше, то точніше (рідкісні піки Wi-Fi, ACPI, USB встигають з'явитися)
IRQ_MEASURE_CHOICES = (30, 120, 300)
IRQ_MEASURE_S = 120
IRQ_LOST_MAX = 0.5  # % загублених подій ETW, після якого результат не пропонуємо застосувати
# мережеві карти розкидають переривання по ядрах самі (RSS) — одне ядро їм шкодить; 7.4: + USB-контролери (миша)
IRQ_CLASSES = ("Display", "USB")


def _dur(s: int) -> str:
    return tr("u.sec_n", n=s) if s < 60 else tr("u.min_n", n=s // 60)


class MsiRow(QFrame):
    def __init__(self, d: dict, page):
        super().__init__()
        self.d = d
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        h = hbox(self, (14, 9, 14, 9), 12)
        v = vbox(spacing=2)
        top = hbox(spacing=8)
        top.addWidget(label(d["name"], "rowTitle"))
        top.addWidget(badge(tr(f"msi.cls.{d['cls']}"), "muted"))
        msi_ok = d.get("msi_ok", True)  # 7.4: USB-контролер — лише прив'язка до ядра, без перемикача MSI
        if msi_ok:
            state = "default" if d["msi"] is None else "on" if d["msi"] else "off"
            top.addWidget(badge(tr(f"msi.{state}"), "ok" if state == "on" else "muted"))
        if d.get("mouse"):
            top.addWidget(badge(tr("irq.mouse"), "ok"))
        top.addStretch()
        v.addLayout(top)
        self.irq = None
        if d["cls"] in IRQ_CLASSES and page.cpus:
            v.addLayout(self._irq_line(d, page))
        h.addLayout(v, 1)
        self.sw = Switch()
        self.sw.set_quiet(bool(d["msi"]))
        self.sw.clicked.connect(lambda on: page.set_msi(self, on))
        h.addWidget(self.sw)
        self.sw.setVisible(msi_ok)

    def _irq_line(self, d: dict, page):
        """7.3: прив'язка переривань пристрою до ядра (Interrupt Affinity Policy)."""
        line = hbox(spacing=8)
        line.addWidget(label(tr("irq.label"), "sub"))
        cb = QComboBox()
        cb.addItem(tr("irq.auto"), None)
        # 7.4.1: рекомендації для всіх пристроїв роздаються разом і різні (irq_plan); без плану — з урахуванням ядер,
        # уже зайнятих іншими пристроями
        rec = d["rec"] if "rec" in d else \
            H.irq_recommended([c for c in page.cpus if c["cpu"] not in (d.get("others") or [])], full=page.cpus)
        guard = H.irq_guard(page.cpus)
        for c in page.cpus:
            if guard or not H._irq_ok(c):  # 7.4.1: ядро 0 і E-ядра не пропонуємо; мало ядер — лише «Авто»
                continue
            text = tr("irq.cpu", cpu=c["cpu"], core=c["core"])
            if c["kind"]:
                text += f" · {c['kind']}"
            if c["cpu"] == rec:
                text += " · " + tr("irq.rec")
            cb.addItem(text, c["cpu"])
        cur = d.get("irq")
        if cur:
            i = cb.findData(cur[0]) if len(cur) == 1 else -1
            if i < 0:  # прив'язка не нашою рукою (кілька ядер чи другий потік SMT) — показуємо як є
                cb.addItem(tr("irq.custom", cpus=", ".join(map(str, cur))), "keep")
                i = cb.count() - 1
            cb.setCurrentIndex(i)
        cb.setToolTip(tr("irq.tip_usb" if d["cls"] == "USB" else "irq.tip"))
        cb.activated.connect(lambda i: page.set_irq(self, cb.itemData(i)))
        cb.setMinimumWidth(150)  # 7.9: інакше на вузькому вікні рядок розпирав усю сторінку «Ігри»
        self.irq = cb
        line.addWidget(cb)
        self.pick = button(tr("irq.pick"), "ghost", lambda: page.pick_menu(self))
        self.pick.setToolTip(tr("irq.pick_tip"))
        line.addWidget(self.pick)
        if guard:
            self.pick.setVisible(False)
            cb.setToolTip(tr("irq.few", n=H.IRQ_MIN_CORES))
            line.addWidget(label(tr("irq.few", n=H.IRQ_MIN_CORES), "sub", wrap=True), 1)
        if d.get("stale"):  # 7.4.1: прив'язка до процесора, якого зараз немає
            line.addWidget(badge(tr("irq.stale"), "warn"))
        if getattr(page, "show_prio", False):  # 7.6: пріоритет переривань — у «Керуванні пристроями»
            line.addSpacing(10)
            line.addWidget(label(tr("dev.prio"), "sub"))
            pc = QComboBox()
            for val in (None, 1, 2, 3):
                pc.addItem(tr(f"dev.prio.{val or 0}"), val)
            pc.setCurrentIndex(max(0, pc.findData(d.get("prio"))))
            pc.setToolTip(tr("dev.prio_tip"))
            pc.activated.connect(lambda i: page.set_prio(self, pc.itemData(i)))
            pc.setMinimumWidth(110)
            line.addWidget(pc)
        line.addStretch()
        return line


class BuildCheck:
    """Перевірка збірки з кнопками «Виправити», особливості платформи, MSI Mode й розгін відеокарти через MSI Afterburner.
    Раніше це була окрема сторінка «Залізо», яка дублювала Hardware Center; тепер — його розділ «Перевірка збірки»
    (pages_hwcenter._build_build). Характеристики — у розділі «Залізо» Hardware Center."""

    def __init__(self, main, v, parts=("checks", "msi", "oc")):
        """7.6: parts — що будувати: «Перевірка збірки» — checks і oc, плитка «Керування пристроями» — msi (з
        пріоритетом переривань)."""
        self.main = main
        self.page = v.parentWidget()
        self.parts = parts
        self.show_prio = parts == ("msi",)
        self.msi_rows = []
        self.cpus = []
        self.irq_run = None  # (процес виміру DPC/ISR, рядок, таймер)
        self.msi_loaded = False
        self.on_devices = None  # 7.9: кому ще показати прочитані пристрої (картка «Переривання для шутерів»)
        if "checks" in parts:
            self.notes = vbox(spacing=10)
            v.addLayout(self.notes)
            cc, cv = section_card(tr("hw.checks"), tr("hw.checks_d"), "check")
            self.check_box = vbox(spacing=2)
            cv.addLayout(self.check_box)
            v.addWidget(cc)
        if "msi" in parts:
            mc, mv = section_card(tr("msi.title"), tr("msi.sub"), "chip")
            self.msi_box = vbox(spacing=2)
            mv.addLayout(self.msi_box)
            self.msi_load = button(tr("msi.load"), "ghost", self.load_msi)
            mv.addWidget(self.msi_load, 0, Qt.AlignmentFlag.AlignLeft)
            v.addWidget(mc)
        elif "checks" in parts:  # 7.6: MSI Mode і переривання — тепер плитка «Керування пристроями»
            row = hbox(margins=(2, 0, 2, 0), spacing=8)
            row.addWidget(label(tr("dev.moved"), "desc", wrap=True), 1)
            row.addWidget(button(tr("dev.open"), "ghost", lambda: main.go("devices")))
            v.addLayout(row)
        if "oc" in parts:
            self._build_oc(v)
        if main.hw and "checks" in parts:
            self.set_hw(main.hw, main.checks or [])

    def _build_oc(self, v):
        oc = card()
        ov = vbox(oc, (22, 14, 22, 18), 8)
        ov.addLayout(card_head(tr("oc.title"), tr("oc.sub"), "gauge"))
        steps = vbox(spacing=4)
        for i in (1, 2, 3, 4):
            steps.addWidget(label(f"{i}. " + tr(f"oc.step{i}"), "desc", wrap=True))
        ov.addLayout(steps)
        bh = hbox(spacing=10)
        btn_msi = button("MSI Afterburner", "primary", self.open_afterburner)
        icon = png_icon("msi.png")
        if icon:
            btn_msi.setIcon(icon)
        bh.addWidget(btn_msi)
        bh.addWidget(button(tr("oc.stress"), None, lambda: self.main.open_hwc("stress")))
        bh.addStretch()
        ov.addLayout(bh)
        v.addWidget(oc)

    def set_hw(self, hw: dict, checks: list):
        if "checks" not in self.parts:
            return
        clear_layout(self.notes)
        for key in ("x3d_dual", "amd_cpu", "hybrid", "xeon", "old", "handheld", "laptop"):
            # у двокристальних X3D своя картка; 7.9 (аудит 2): AMD — це ще й FX та Athlon, а картка про Ryzen
            if key == "amd_cpu" and (hw.get("x3d_dual") or "ryzen" not in str(hw.get("cpu")).lower()):
                continue
            if key in ("hybrid", "xeon") and hw.get("laptop"):
                # 7.9: «Ігри на P-ядрах» і агресивний Turbo на ноутбуці забирають вати у відеокарти
                continue
            if hw.get(key) and not (key == "laptop" and hw.get("handheld")):
                f = QFrame()
                f.setObjectName("bannerWarn" if key in ("x3d_dual", "old") else "bannerInfo")
                fh = vbox(f, (18, 12, 18, 12), 3)
                fh.addWidget(label(tr(f"plat.{key}.t"), "h3"))
                fh.addWidget(label(tr(f"plat.{key}.d"), "desc", wrap=True))
                self.notes.addWidget(f)
        clear_layout(self.check_box)
        for c in sorted(checks or [], key=lambda c: {"warn": 0, "info": 1, "ok": 2}[c["level"]]):
            self.check_box.addWidget(CheckRow(c, self.main))
        if not checks:
            self.check_box.addWidget(label(tr("hw.detecting"), "muted"))

    def on_show(self):
        if "msi" in self.parts and not self.msi_loaded:
            self.load_msi()

    def load_msi(self):
        self.msi_loaded = True
        self.msi_load.setEnabled(False)
        self.main.run_quick("MSI Mode", lambda log, p: {"devs": H.msi_devices(), "cpus": H.irq_cpus(H.core_perf())},
                            silent=True,
                            on_done=self._fill_msi)

    def _fill_msi(self, res):
        devs = res.get("devs") if isinstance(res, dict) else res
        self.cpus = (res.get("cpus") or []) if isinstance(res, dict) else []
        self.msi_load.setEnabled(True)
        self.msi_load.setText(tr("msi.reload"))
        clear_layout(self.msi_box)
        self.msi_rows = []
        devs = devs if isinstance(devs, list) else []
        for d in devs:  # 7.4: ядра, уже зайняті іншими пристроями, — щоб не радити те саме ядро відеокарті й миші
            d["others"] = [c for o in devs if o is not d for c in (o.get("irq") or [])]
        # 7.4.1: рекомендації — разом і різні (поки нічого не прив'язано, і відеокарті, і миші радилось ядро 1)
        plan = H.irq_plan([d for d in devs if d.get("cls") in IRQ_CLASSES], self.cpus) if self.cpus else {}
        have = 0
        for c in self.cpus:
            have |= int(c.get("mask") or 0)
        for d in devs:
            if d["id"] in plan:
                d["rec"] = plan[d["id"]]
            d["stale"] = bool(have) and any(not have >> c & 1 for c in (d.get("irq") or []))
        for d in devs:
            r = MsiRow(d, self)
            self.msi_box.addWidget(r)
            self.msi_rows.append(r)
        if not self.msi_rows:
            lb = label(tr("msi.none"), "sub")
            lb.setContentsMargins(14, 4, 14, 8)
            self.msi_box.addWidget(lb)
        if self.on_devices:
            self.on_devices(devs, self.cpus)
        if self.irq_run:  # 7.3: список перебудовано посеред виміру — вимір веде новий рядок того самого пристрою
            proc, old, timer = self.irq_run
            new = next((r for r in self.msi_rows if r.d["id"] == old.d["id"] and getattr(r, "pick", None)), None)
            if new is not None:
                self.irq_run = (proc, new, timer)
            for r in self.msi_rows:
                if getattr(r, "pick", None):
                    r.pick.setEnabled(False)

    def set_msi(self, row: MsiRow, on: bool):
        self.main.run_quick(row.d["name"], lambda log, p: H.set_msi(row.d, on, log), ok_msg=tr("msi.changed"),
                            on_done=lambda _r: self.load_msi())

    def set_prio(self, row: MsiRow, prio):
        """7.6: пріоритет переривань пристрою (DevicePriority) — через журнал, діє після перезавантаження."""
        if prio == row.d.get("prio"):
            return
        self.main.run_quick(row.d["name"], lambda log, p: H.set_irq_prio(row.d, prio, log), ok_msg=tr("irq.changed"),
                            on_done=lambda _r: self.load_msi())

    def set_irq(self, row: MsiRow, cpu):
        if cpu == "keep" or [cpu] == (row.d.get("irq") or [None]):
            return  # вибрано те, що й так стоїть
        self.main.run_quick(row.d["name"], lambda log, p: H.set_irq(row.d, cpu, log), ok_msg=tr("irq.changed"),
                            on_done=lambda _r: self.load_msi())

    def pick_menu(self, row: MsiRow):
        """Тривалість виміру: 30 с — швидко, 2 хв — рекомендовано, 5 хв — найточніше."""
        if self.irq_run:
            return
        # 7.9 (аудит): батько — сторінка, а не кнопка рядка: перелік перебудовували, поки меню відкрите, і m зникало
        m = QMenu(self.page)
        for s in IRQ_MEASURE_CHOICES:
            key = "irq.dur_rec" if s == IRQ_MEASURE_S else "irq.dur_best" if s == max(IRQ_MEASURE_CHOICES) \
                else "irq.dur"
            m.addAction(tr(key, t=_dur(s)), lambda s=s: self.pick_irq(row, s))
        m.exec(row.pick.mapToGlobal(row.pick.rect().bottomLeft()))
        m.deleteLater()  # 7.5.1: меню з батьком після exec() саме не звільняється

    def pick_irq(self, row: MsiRow, seconds: int = IRQ_MEASURE_S):
        """7.3: виміряти DPC/ISR кожного ядра (ETW, як у «Тесті затримки») і запропонувати найтихіше."""
        import hwtests as HT
        if self.irq_run:
            return
        if E.IS_WIN and not E.is_admin():
            Ask.info(self.page, tr("irq.pick_t"), tr("irq.need_admin"))
            return
        # 7.4: для USB-контролера власних DPC не виключаємо — usbxhci спільний для всіх контролерів (див. latencytest)
        args = dict(seconds=seconds, purpose="irq", own="none" if row.d["cls"] == "USB" else "gpu")
        e_cpus = [c["cpu"] for c in self.cpus if c["kind"] == "E"]
        if e_cpus:
            args["pin"] = e_cpus[-1]
        proc = HT.start("latency_etw", args)
        timer = QTimer(self.page)
        self.irq_seconds = seconds
        self.irq_run = (proc, row, timer)
        for r in self.msi_rows:
            if getattr(r, "pick", None):
                r.pick.setEnabled(False)
        timer.timeout.connect(self._poll_irq)
        timer.start(500)
        self._poll_irq()

    def _poll_irq(self):
        proc, row, timer = self.irq_run
        st = proc.poll()
        state = st.get("state")
        if state in (None, "starting", "running"):
            try:
                row.pick.setText(tr("irq.measuring", t=int(st.get("t") or 0), n=self.irq_seconds))
            except RuntimeError:  # список MSI перебудовано під час виміру — старий рядок уже видалено
                pass
            return
        timer.stop()
        timer.deleteLater()  # 7.5.1: новий таймер на кожен вимір — старий звільняємо
        self.irq_run = None
        if hasattr(proc, "cleanup"):
            proc.cleanup()
        for r in self.msi_rows:
            if getattr(r, "pick", None):
                r.pick.setEnabled(True)
                r.pick.setText(tr("irq.pick"))
        lost = int(st.get("events_lost") or 0) + int(st.get("buffers_lost") or 0) * 1000
        # 7.4: ядра, до яких уже прив'язано інший пристрій (відеокарта ↔ миша), — в кінець списку
        avoid = [c for r in self.msi_rows if r is not row and getattr(r, "irq", None) for c in (r.d.get("irq") or [])]
        res = H.irq_rank(self.cpus, st.get("cores") or [], float(st.get("t") or st.get("seconds") or 0),
                         lost=lost, events=int(st.get("events") or 0), avoid=avoid)
        rank = res["rank"]
        if state != "done" or not rank:
            err = st.get("error") or state
            Ask.info(self.page, tr("irq.pick_t"), tr("irq.need_admin") if err == "admin" else
                     tr("irq.pick_fail", e=err))
            return
        LOG.write(f"[IRQ] {self.irq_seconds} s, lost {res['lost_pct']} %: " + "; ".join(
            f"CPU {r['cpu']} {r['share']:.4f}±{r['err']:.4f} % p99.9 {r['p999']} max {r['max_us']}" for r in rank))
        best = rank[0]
        lines = [tr("irq.rank_row", cpu=r["cpu"], core=r["core"], pct=f"{r['share']:.3f}", err=f"{r['err']:.3f}",
                    p=round(r["p999"]), mx=round(r["max_us"])) + (" · " + tr("irq.taken") if r.get("taken") else "")
                 for r in rank[:5]]
        why = tr("irq.sure") if res["confident"] else tr("irq.tie", cpus=", ".join(map(str, res["tie"])))
        text = tr("irq.pick_d_usb" if row.d["cls"] == "USB" else "irq.pick_d", cpu=best["cpu"], dev=row.d["name"]) + "\n\n" + "\n".join(lines) + "\n\n" + why
        if res["lost_pct"] > IRQ_LOST_MAX:  # частину подій загублено — результат неповний, не пропонуємо
            Ask.info(self.page, tr("irq.pick_t"), text + "\n\n" + tr("irq.lost", p=res["lost_pct"]))
            return
        if res["lost_pct"]:
            text += "\n" + tr("irq.lost_few", p=res["lost_pct"])
        if [best["cpu"]] == (row.d.get("irq") or [None]):
            Ask.info(self.page, tr("irq.pick_t"), text + "\n\n" + tr("irq.already", dev=row.d["name"]))
            return
        if Ask.ask(self.page, tr("irq.pick_t"), text, tr("irq.bind", cpu=best["cpu"])):
            self.set_irq(row, best["cpu"])

    def open_afterburner(self):
        cands = [os.path.join(APP_DIR, d, "MSIAfterburner.exe") for d in ("MSI", "msi")]
        for env in ("ProgramFiles(x86)", "ProgramFiles"):
            if os.environ.get(env):
                cands.append(os.path.join(os.environ[env], "MSI Afterburner", "MSIAfterburner.exe"))
        for d in ("MSI", "msi"):
            folder = os.path.join(APP_DIR, d)
            if os.path.isdir(folder):
                cands += [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.lower().endswith(".exe")]
        for c in cands:
            if os.path.isfile(c):
                try:
                    import benchtools as BT
                    # 7.3: сам exe, не через обробник із реєстру (startfile). Аудит 7.9: з правами адміністратора —
                    # лише з Program Files; копію OptimaX поза ним (і папку MSI поруч) може підмінити будь-хто —
                    # такий exe відкриває Провідник від імені користувача (права питає UAC)
                    if BT.trusted(c):
                        subprocess.Popen([c])
                    elif not SF.open_external(c):
                        raise OSError(c)
                    self.main.toast(tr("oc.ab_start"))
                except Exception as e:
                    Ask.info(self.page, tr("oc.ab_fail"), str(e))
                return
        if Ask.ask(self.page, tr("oc.ab_none_t"), tr("oc.ab_none_d"), tr("oc.ab_open")):
            SF.open_external(AFTERBURNER_URL)


# ───────────────────────── Ноутбук ─────────────────────────
def battery_result(b: dict) -> dict:
    """Знос і цикли батареї -> результат «battery» для звіту про залізо."""
    import hwtests as HT
    wear = b.get("wear") or 0
    st = HT.FAIL if wear >= 40 else HT.WARN if wear >= 20 else HT.PASS
    f = [(st, "hwc.f.battery_wear", dict(w=round(wear)))] if st != HT.PASS else []
    if b.get("cycles") and b["cycles"] >= 800:
        f.append((HT.WARN, "hwc.f.battery_cycles", dict(n=b["cycles"])))
        st = HT.worst([st, HT.WARN])
    from pages_hwcenter import HwCenterPage
    return HT.result("battery", st, tr(f"hwc.lap.sum.{st}", w=round(wear)), rows=HwCenterPage.battery_rows(b),
                     findings=f, wear=wear, cycles=b.get("cycles"))


class LaptopPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.rows = []
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.laptop"), tr("lp.sub")))
        body, v = page_body()
        self.banner = QFrame()
        self.banner.setObjectName("bannerInfo")
        bv = vbox(self.banner, (18, 12, 18, 12), 3)
        bv.addWidget(label(tr("lp.no_battery_t"), "h3"))
        bv.addWidget(label(tr("lp.no_battery_d"), "desc", wrap=True))
        self.banner.hide()
        v.addWidget(self.banner)
        bc = card()
        bh = hbox(bc, (22, 18, 22, 18), 18)
        self.ring = Ring(T["ok"], 96, 8, 20)
        bh.addWidget(self.ring)
        bt = vbox(spacing=4)
        bt.addWidget(label(tr("lp.battery"), "h2"))
        self.bat_text = label(tr("lp.battery_wait"), "sub", wrap=True)
        bt.addWidget(self.bat_text)
        self.info = label("", "desc", wrap=True)
        bt.addWidget(self.info)
        br = hbox(spacing=8)
        br.addWidget(button(tr("lp.refresh"), None, self.load_battery))
        self.btn_full_report = button(tr("lp.full_report"), "ghost", self.full_report)
        br.addWidget(self.btn_full_report)
        br.addStretch()
        bt.addLayout(br)
        bh.addLayout(bt, 1)
        v.addWidget(bc)
        pc, pv = section_card(tr("lp.power"), tr("lp.power_d"), "bolt")
        for t in E.TWEAKS:
            if t.group == "laptop":
                pv.addWidget(toggle_row(main, t, self.rows))
        pv.addWidget(toggle_row(main, E.BY_ID["hybrid_cores"], self.rows))
        v.addWidget(pc)
        self.rfp_card, rv = section_card(tr("rfp.title"), tr("rfp.sub"), "monitor")
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_rfp = Switch()
        self.sw_rfp.set_quiet(bool(F.CFG["refresh_power"].get("enabled")))
        self.sw_rfp.clicked.connect(self.set_rfp)
        r.addWidget(self.sw_rfp)
        r.addWidget(label(tr("rfp.enable"), "rowTitle"), 1)
        r.addWidget(label(tr("rfp.battery_hz"), "desc"))
        self.spin_hz = QSpinBox()
        self.spin_hz.setRange(30, 240)
        self.spin_hz.setSingleStep(10)
        self.spin_hz.setSuffix(" " + tr("u.hz"))
        self.spin_hz.setValue(int(F.CFG["refresh_power"].get("battery_hz") or 60))
        self.spin_hz.valueChanged.connect(self.set_hz)
        r.addWidget(self.spin_hz)
        rv.addLayout(r)
        self.rfp_state = label("", "desc", wrap=True)
        self.rfp_state.setContentsMargins(14, 2, 14, 8)
        rv.addWidget(self.rfp_state)
        v.addWidget(self.rfp_card)
        self.chg_card, cv = section_card(tr("chg.title"), tr("chg.sub"), "power")
        self.chg_box = vbox(margins=(14, 2, 14, 8), spacing=8)
        cv.addLayout(self.chg_box)
        v.addWidget(self.chg_card)
        tip = card()
        tv = vbox(tip, (22, 14, 22, 14), 6)
        tv.addLayout(card_head(tr("lp.dgpu_t"), tr("lp.dgpu_d"), "gpu"))
        tv.addWidget(button(tr("lp.dgpu_btn"), "ghost", lambda: main.go("games")), 0, Qt.AlignmentFlag.AlignLeft)
        v.addWidget(tip)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.loaded = False

    def set_hw(self, hw: dict):
        self.banner.setVisible(not hw.get("battery"))
        sync_toggles(self.rows, hw)
        for c in (self.rfp_card, self.chg_card):
            c.setVisible(bool(hw.get("battery")))
        self.sync_rfp()
        if hw.get("battery"):
            self.main.run_quick("charge", lambda log, p: PW.charge_method(hw) or "", silent=True,
                                on_done=lambda m: self.fill_charge(hw, m if isinstance(m, str) else ""))

    def sync(self):
        sync_toggles(self.rows, self.main.hw or {})
        self.sync_rfp()

    # ── частота екрана від живлення ──
    def set_rfp(self, on: bool):
        c = F.CFG["refresh_power"]
        c["enabled"] = on
        F.CFG["refresh_power"] = c
        self.main.rfp.last = None
        self.main.toast(tr("rfp.on") if on else tr("rfp.off"))
        if not on:
            rates = PW.rates()
            if rates:
                PW.set_rate(max(rates))
        self.main._background_tick()
        self.sync_rfp()

    def set_hz(self, hz: int):
        c = F.CFG["refresh_power"]
        c["battery_hz"] = int(hz)
        F.CFG["refresh_power"] = c
        self.main.rfp.last = None

    def sync_rfp(self):
        self.sw_rfp.set_quiet(bool(F.CFG["refresh_power"].get("enabled")))
        self.spin_hz.setValue(int(F.CFG["refresh_power"].get("battery_hz") or 60))
        rates = PW.rates()
        self.rfp_state.setText(tr("rfp.state", hz=PW.current_rate(), src=tr("rfp.ac" if PW.on_ac() else "rfp.dc"),
                                  rates=", ".join(map(str, rates)) or "—"))

    # ── ліміт заряду ──
    def fill_charge(self, hw: dict, method: str):
        clear_layout(self.chg_box)
        self.chg_method = method
        if not method:
            self.chg_box.addWidget(label(tr(f"chg.hint.{PW.vendor_key(hw)}"), "desc", wrap=True))
            return
        cur = (F.CFG["charge_limit"] or {}).get("pct", 100)
        r = hbox(spacing=12)
        r.addWidget(label(tr("chg.limit"), "rowTitle"))
        self.chg_seg = Segmented(["60%", "80%", "100%"])
        self.chg_vals = [60, 80, 100]
        self.chg_seg.select(self.chg_vals.index(cur) if cur in self.chg_vals else 2)
        self.chg_pick = self.chg_vals.index(cur) if cur in self.chg_vals else 2
        self.chg_seg.changed.connect(lambda i: setattr(self, "chg_pick", i))
        r.addWidget(self.chg_seg)
        r.addStretch()
        self.btn_chg = button(tr("btn.apply"), "primary", self.apply_charge)
        r.addWidget(self.btn_chg)
        self.chg_box.addLayout(r)
        self.chg_box.addWidget(label(tr(f"chg.note.{method}"), "desc", wrap=True))

    def apply_charge(self):
        pct = self.chg_vals[self.chg_pick]
        method = self.chg_method

        def job(log, p):
            res = PW.set_charge_limit(method, pct, log)
            if res.get("ok"):
                F.CFG["charge_limit"] = None if pct >= 100 else dict(method=method, pct=pct)
            return res
        self.main.run_quick(tr("chg.title"), job, busy=self.btn_chg, ok_msg=tr("chg.limit_set", pct=pct))

    def on_show(self):
        self.sync_rfp()  # зарядку могли від'єднати, а налаштування — імпортувати
        if not self.loaded:
            self.load_battery()

    def load_battery(self):
        self.loaded = True
        self.main.run_quick(tr("lp.battery"), lambda log, p: H.battery_report(), silent=True, on_done=self._fill)

    def _fill(self, bats):
        if not isinstance(bats, list) or not bats:
            self.ring.text = "—"
            self.ring.set_value(0)
            self.bat_text.setText(tr("lp.battery_none"))
            return
        b = max(bats, key=lambda x: x.get("wear") or 0)  # дві батареї — гірша
        import hwtests as HT
        HT.save(F.CFG, battery_result(b))  # для «Звітів»
        health = max(0.0, 100 - b["wear"])
        self.ring.text = f"{health:.0f}%"
        self.ring.set_value(health / 100, T["ok"] if health >= 80 else T["warn"] if health >= 60 else T["bad"])
        self.bat_text.setText(tr("lp.battery_text", name=b["name"], full=f"{b['full'] / 1000:.1f}",
                                 design=f"{b['design'] / 1000:.1f}", wear=f"{b['wear']:.0f}",
                                 cycles=b["cycles"] or "—"))
        self.sync_info()

    def sync_info(self):
        """Стан ноутбука: живлення, дві відеокарти, тротлінг і температура з останнього тесту процесора."""
        import gpubench as GB
        import gpuselect as GS
        import hwtests as HT
        ads = GS.adapters(GS.cached_probe() or {})
        last = F.CFG["hwc_last"] or {}
        cpu = last.get("cpu_stress") or last.get("cpu_multi") or {}
        thr = [HT.finding_str(f) for f in cpu.get("findings") or []
               if f[1] in ("hwc.f.thermal", "hwc.f.power_limit", "hwc.f.clock_drop")]
        rows = [("hwc.lap.power", tr("gs.on_battery") if GB.power_state() == "battery" else tr("hwc.lap.ac")),
                ("hwc.lap.hybrid", " + ".join(f"{a['name']} ({tr('gs.kind.' + a['kind'])})" for a in ads)
                 if len(ads) > 1 else None),
                ("hwc.lap.throttle", "; ".join(thr) if thr else tr("hwc.lap.no_throttle") if cpu else None),
                ("hwc.lap.temp", HT.temp_text(cpu["temp_max"], cpu.get("temp_src")) if cpu.get("temp_max") else None)]
        self.info.setText("\n".join(f"{tr(k)}: {val}" for k, val in rows if val))

    def full_report(self):
        if not E.IS_WIN:
            self.main.toast(tr("toast.preview_only"), "warn")
            return
        # 7.1.1: powercfg /batteryreport (до 40 с) — фоном, а не в потоці інтерфейсу після натискання
        def done(path):
            if isinstance(path, str) and os.path.exists(path):
                SF.open_external(path)
            else:  # 7.9 (аудит): Windows не дала звіту — раніше кнопка мовчки нічого не робила
                self.main.toast(tr("toast.failed", what=tr("lp.full_report")), "bad")
        self.main.run_quick(tr("lp.full_report"), lambda log, p: H.battery_html_report(), busy=self.btn_full_report,
                            silent=True, on_done=done)


# ───────────────────────── Очищення та виправлення ─────────────────────────
def hiberfil_gb() -> float:
    try:
        return os.path.getsize(os.path.join(os.environ.get("SystemDrive", "C:") + "\\", "hiberfil.sys")) / 2**30
    except OSError:
        return 0.0


# 7.9 (аудит 2): дії без відкату, після яких чогось уже не повернути, — спершу запитати. Питає сама сторінка:
# очищення за розкладом і решта автоматичних шляхів іде повз неї.
ASK_FIRST = ("fu_net", "clean_winsxs", "fix_wu", "clean_registry", "fix_errors")


class CleanupPage(QWidget):
    def __init__(self, main):
        super().__init__()
        from pages_extra import DiskView, DriversView
        self.main = main
        outer = vbox(self)
        self.seg = Segmented([tr("cl.tab.clean"), tr("cl.tab.disk"), tr("cl.tab.drivers")])
        self.seg.changed.connect(self.set_tab)
        outer.addWidget(page_header(tr("nav.cleanup"), tr("cl.sub"), self.seg))
        self.stack = QStackedWidget()
        body, v = page_body()
        left = vbox(spacing=14)
        right = vbox(spacing=14)
        c1, c1v = section_card(tr("cl.clean"), tr("cl.clean_d"), "broom")
        c2, c2v = section_card(tr("cl.fix"), tr("cl.fix_d"), "gear")
        for a in E.ACTIONS:
            if a.id == "fu_memory":  # сторінка «Пам'ять»
                continue
            row = ActionRow(a.title, a.desc, lambda b, a=a: self._ask(a) and main.run_action(a, b))
            (c1v if a.kind == "clean" else c2v).addWidget(row)
        left.addWidget(c1)
        right.addWidget(c2)
        c3, c3v = section_card(tr("cl.space"), tr("cl.space_d"), "disk")
        self.hib = label("", "desc", wrap=True)
        self.hib.setContentsMargins(14, 0, 14, 4)
        c3v.addWidget(self.hib)
        # самі перемикачі — в експертному меню, як і решта змін з відкатом
        bh = hbox(margins=(14, 4, 14, 8))
        bh.addWidget(button(tr("cl.space_btn"), None, self.open_space))
        bh.addStretch()
        c3v.addLayout(bh)
        left.addWidget(c3)
        c4, c4v = section_card(tr("cl.maint"), tr("cl.maint_d"), "check")
        have = {a.title for a in E.ACTIONS}
        for t in E.TWEAKS:
            # 7.9 (аудит): «Очистити оперативну пам'ять» і «Глибоке очищення сміття» вже є в «Очищенні» ліворуч
            if t.group == "maint" and t.title not in have:
                c4v.addWidget(ActionRow(t.title, t.desc,
                                        lambda b, t=t: self._ask(t) and main.run_tweak_once(t, b)))
        right.addWidget(c4)
        left.addStretch()
        right.addStretch()
        v.addWidget(Columns([left, right]))
        v.addStretch()
        self.disk = DiskView(main)
        self.drivers = DriversView(main)
        for w in (body, self.disk, self.drivers):
            self.stack.addWidget(scroller(w))
        outer.addWidget(self.stack, 1)
        lw = QWidget()
        lv = vbox(lw, (32, 4, 32, 16), 6)
        lv.addWidget(GU.GroupHead(tr("log.title")))
        lv.addWidget(LogView(100))
        outer.addWidget(lw)
        self.sync()

    def set_tab(self, i: int):
        self.seg.select(i)
        self.stack.setCurrentIndex(i)

    def _ask(self, a) -> bool:
        return a.id not in ASK_FIRST or Ask.ask(self, a.title, tr(f"cl.ask.{a.id}"), tr("btn.run"))

    def open_space(self):
        self.main.open_expert()
        self.main.pages["optimize"].expert.set_group("space")

    def sync(self):
        gb = hiberfil_gb()
        self.hib.setText(tr("cl.hiberfil", gb=f"{gb:.1f}") if gb else "")
        self.hib.setVisible(bool(gb))


# ───────────────────────── Автозавантаження ─────────────────────────
class StartupRow(QFrame):
    def __init__(self, item: dict, page):
        super().__init__()
        self.item = item
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        h = hbox(self, (14, 9, 14, 9), 12)
        self.sw = Switch()
        self.sw.set_quiet(item["enabled"])
        self.sw.clicked.connect(lambda on: page.toggle(self, on))
        h.addWidget(self.sw)
        v = vbox(spacing=2)
        top = hbox(spacing=8)
        top.addWidget(label(item["name"], "rowTitle"))
        top.addWidget(badge(tr(item["src"]), "muted"))
        top.addStretch()
        v.addLayout(top)
        cmd = label(item["cmd"], "muted")
        cmd.setToolTip(tip_text(item["cmd"]))
        v.addWidget(cmd)
        h.addLayout(v, 1)
        if item.get("file"):
            h.addWidget(button(tr("st.locate"), "ghost", lambda: page.locate(item)))


class StartupPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.startup"), tr("st.sub"), button(tr("st.refresh"), None, self.load)))
        body, v = page_body()
        self.summary = label(tr("st.loading"), "sub")
        v.addWidget(self.summary)
        c = card()
        cv = vbox(c, (8, 8, 8, 8), 2)
        self.box = vbox(spacing=2)
        cv.addLayout(self.box)
        v.addWidget(c)
        v.addWidget(label(tr("st.note"), "desc", wrap=True))
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.loaded = False
        self.rows = []

    def on_show(self):
        if not self.loaded:
            self.load()

    def load(self):
        self.loaded = True
        self.summary.setText(tr("st.loading"))
        self.main.run_quick(tr("nav.startup"), lambda log, p: F.startup_items(), silent=True, on_done=self._fill)

    def _fill(self, items):
        clear_layout(self.box)
        self.rows = []
        items = items if isinstance(items, list) else []
        for it in items:
            r = StartupRow(it, self)
            self.box.addWidget(r)
            self.rows.append(r)
        self._summary()

    def _summary(self):
        on = sum(r.sw.isChecked() for r in self.rows)
        self.summary.setText(tr("st.summary", on=on, total=len(self.rows)) if self.rows else tr("st.empty"))

    def toggle(self, row: StartupRow, on: bool):
        def done(res):
            if row not in self.rows:  # 7.9 (аудит): «Оновити» під час зміни прибрало рядок — читаємо список наново
                self.load()
                return
            if isinstance(res, dict) and not res.get("ok"):
                row.sw.set_quiet(not on)
            row.item["enabled"] = row.sw.isChecked()
            self._summary()
        self.main.run_quick(row.item["name"], lambda log, p: F.set_startup(row.item, on, log), on_done=done,
                            ok_msg=tr("st.on" if on else "st.off", name=row.item["name"]))

    def locate(self, item: dict):
        path = item.get("file") or ""
        if E.IS_WIN and os.path.exists(path):
            subprocess.Popen([SF.explorer_exe(), "/select,", path])  # 7.1.1: повний шлях, не за ім'ям
        else:
            self.main.toast(tr("st.no_file"), "warn")


# ───────────────────────── Резервні копії ─────────────────────────
class BackupRow(QFrame):
    def __init__(self, tid: str, entry: dict, page):
        super().__init__()
        self.tid = tid
        self.title = E.entry_title(tid)
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        h = hbox(self, (14, 10, 10, 10), 14)
        self.check = Check()
        self.check.toggled.connect(lambda _: page.update_count())
        h.addWidget(self.check, 0, Qt.AlignmentFlag.AlignVCenter)
        v = vbox(spacing=2)
        top = hbox(spacing=8)
        top.addWidget(label(self.title, "rowTitle"))
        t = E.BY_ID.get(tid)
        if (t and t.reboot) or tid.startswith(("msi:", "irq:")):
            top.addWidget(badge(tr("b.reboot"), "muted"))
        if t and t.retired:  # 6.9: OptimaX цю зміну більше не пропонує — радимо відкотити
            rb = badge(tr("b.retired"), "bad")
            rb.setToolTip(tr("retired.note", why=tr(f"retired.{t.retired}")))
            top.addWidget(rb)
        if entry.get("partial"):  # відкат пройшов не повністю — кроки, що лишилися, можна повторити
            pb = badge(tr("bk.partial"), "warn")
            pb.setToolTip(tr("bk.partial_d"))
            top.addWidget(pb)
        top.addStretch()
        v.addLayout(top)
        when = datetime.fromtimestamp(entry.get("ts", 0)).strftime("%d.%m.%Y, %H:%M")
        gid = t.group if t else entry.get("group", "")
        group = tr(f"grp.{gid}") if gid and f"grp.{gid}" in i18n.STR else ""
        v.addWidget(label(tr("bk.when_group", group=group, when=when) if group else tr("bk.when", when=when), "desc"))
        h.addLayout(v, 1)
        self.btn = button(tr("bk.undo_one"), "ghost")
        self.btn.clicked.connect(lambda _=False: page.undo_single(self))
        h.addWidget(self.btn, 0, Qt.AlignmentFlag.AlignVCenter)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.check.toggle()
        super().mouseReleaseEvent(e)


class BackupPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.rows = []
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.backup"), tr("bk.sub")))
        body, v = page_body()
        self.trial_banner = QFrame()
        self.trial_banner.setObjectName("bannerInfo")
        tb = hbox(self.trial_banner, (18, 12, 18, 12), 12)
        tbv = vbox(spacing=3)
        tbv.addWidget(label(tr("trial.title"), "h3"))
        self.trial_text = label("", "desc", wrap=True)
        tbv.addWidget(self.trial_text)
        tb.addLayout(tbv, 1)
        self.btn_keep = button(tr("trial.keep"), "good", lambda: main.end_trial(True))
        self.btn_drop = button(tr("trial.revert"), None, lambda: main.end_trial(False))
        tb.addWidget(self.btn_keep, 0, Qt.AlignmentFlag.AlignVCenter)
        tb.addWidget(self.btn_drop, 0, Qt.AlignmentFlag.AlignVCenter)
        self.trial_banner.hide()
        v.addWidget(self.trial_banner)
        v.addWidget(GU.GroupHead(tr("v79g.g_safe")))
        gc, gv = section_card(tr("guard.title"), tr("guard.sub"), "shield")
        gr = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_guard = Switch()
        self.sw_guard.set_quiet(bool(F.CFG["guard"].get("enabled", True)))
        self.sw_guard.clicked.connect(self.set_guard)
        gr.addWidget(self.sw_guard)
        gr.addWidget(label(tr("guard.enable"), "rowTitle"), 1)
        self.btn_gcheck = button(tr("guard.check"), None, lambda: main.guard_check(manual=True, btn=self.btn_gcheck))
        gr.addWidget(self.btn_gcheck)
        gv.addLayout(gr)
        self.guard_state = label("", "desc", wrap=True)
        self.guard_state.setContentsMargins(14, 2, 14, 4)
        gv.addWidget(self.guard_state)
        self.guard_box = vbox(spacing=2)
        gv.addLayout(self.guard_box)
        self.btn_reapply = button(tr("guard.reapply"), "primary", main.guard_reapply)
        rr = hbox(margins=(14, 4, 14, 8))
        rr.addWidget(self.btn_reapply)
        rr.addStretch()
        gv.addLayout(rr)
        v.addWidget(gc)
        rp = card()
        rv = vbox(rp, (22, 14, 22, 18), 10)
        rv.addLayout(card_head(tr("bk.rp"), tr("bk.rp_d"), "shield"))
        rv.addStretch()
        rh = hbox(spacing=8)
        self.btn_rp = button(tr("home.restore_point"), None, lambda: main.create_restore_point(self.btn_rp))
        rh.addWidget(self.btn_rp)
        rh.addWidget(button(tr("bk.rstrui"), None, self.open_rstrui))
        rh.addStretch()
        rv.addLayout(rh)
        pf = card()
        pv = vbox(pf, (22, 14, 22, 18), 10)
        pv.addLayout(card_head(tr("bk.profiles"), tr("bk.profiles_d"), "doc"))
        pv.addStretch()
        ph = hbox(spacing=8)
        ph.addWidget(button(tr("bk.export"), None, main.export_profile))
        ph.addWidget(button(tr("bk.import"), None, main.import_profile))
        ph.addStretch()
        pv.addLayout(ph)
        v.addWidget(Columns([rp, pf]))
        rc = card()
        rcv = vbox(rc, (22, 14, 22, 18), 8)
        rcv.addLayout(card_head(tr("rs.title"), tr("rs.card_d"), "back"))
        self.rescue_state = label("", "muted", wrap=True)
        rcv.addWidget(self.rescue_state)
        rch = hbox(spacing=8)
        self.btn_rcheck = button(tr("rs.check"), None, lambda: main.safety_check(manual=True, btn=self.btn_rcheck))
        rch.addWidget(self.btn_rcheck)
        rch.addWidget(button(tr("rs.open"), None, self.open_rescue))
        rch.addWidget(button(tr("rs.howto"), "ghost", lambda: Ask.info(self, tr("rs.howto_t"), tr("rs.howto_d"))))
        rch.addStretch()
        rcv.addLayout(rch)
        v.addWidget(rc)
        # знімок початкових налаштувань: запасний відкат, якщо журнал загубився
        bc = card()
        bcv = vbox(bc, (22, 14, 22, 18), 8)
        bcv.addLayout(card_head(tr("bl.title"), tr("bl.card_d"), "search"))
        self.bl_state = label("", "muted", wrap=True)
        bcv.addWidget(self.bl_state)
        self.bl_box = vbox(spacing=2)
        bcv.addLayout(self.bl_box)
        bch = hbox(spacing=8)
        self.btn_blcheck = button(tr("bl.check"), None, self.check_baseline)
        bch.addWidget(self.btn_blcheck)
        self.btn_blrestore = button(tr("bl.restore"), "primary", self.restore_baseline)
        self.btn_blrestore.hide()
        bch.addWidget(self.btn_blrestore)
        bch.addStretch()
        bcv.addLayout(bch)
        v.addWidget(bc)
        self.orphans = []
        self.j_head = GU.GroupHead(tr("bk.journal"))
        v.addWidget(self.j_head)
        v.addWidget(label(tr("bk.journal_d"), "desc", wrap=True))
        self.list_card = card()
        self.list_lay = vbox(self.list_card, (8, 8, 8, 8), 2)
        v.addWidget(self.list_card)
        self.empty = card()
        ev = vbox(self.empty, (28, 24, 28, 24), 6)
        ev.addWidget(label(tr("bk.empty_t"), "h2"))
        ev.addWidget(label(tr("bk.empty_d"), "sub", wrap=True))
        v.addWidget(self.empty)
        v.addStretch(1)
        outer.addWidget(scroller(body), 1)
        bar, bh = bottom_bar()
        self.count = label("", "sub")
        bh.addWidget(self.count)
        bh.addStretch()
        self.btn_all = button(tr("opt.select_all"), None, self.toggle_all)
        bh.addWidget(self.btn_all)
        self.btn_undo = button(tr("bk.undo"), "primary", self.undo_selected)
        bh.addWidget(self.btn_undo)
        outer.addWidget(bar)
        self.reload()

    def sync_rescue(self):
        import rescue as RS
        st = RS.state()
        when = datetime.fromtimestamp(st["updated"]).strftime("%d.%m.%Y %H:%M") if st["updated"] else "—"
        self.rescue_state.setText(tr("rs.state", n=st["n"], last=st["last"], when=when, path=st["path"]))

    def open_rescue(self):
        import rescue as RS
        path = RS.write_rescue() or RS.rescue_path()
        if E.IS_WIN:
            import subprocess
            subprocess.Popen([SF.explorer_exe(), "/select,", path])  # 7.1.1: повний шлях, не за ім'ям
        else:
            self.main.toast(tr("toast.preview_only"), "warn")

    def set_guard(self, on: bool):
        g = F.CFG["guard"]
        g["enabled"] = on
        F.CFG["guard"] = g
        self.main.toast(tr("guard.on") if on else tr("guard.off"))

    def reload_guard(self):
        self.sw_guard.set_quiet(bool(F.CFG["guard"].get("enabled", True)))  # міг змінити імпорт профілю
        st = F.CFG["guard_state"] or {}
        ids = [i for i in st.get("reverted", []) if E.JOURNAL.has(i)]
        if st.get("ts"):
            when = datetime.fromtimestamp(st["ts"]).strftime("%d.%m.%Y, %H:%M")
            self.guard_state.setText(tr("guard.state_bad" if ids else "guard.state_ok", when=when, os=st.get("os", ""),
                                        n=len(ids)))
        else:
            self.guard_state.setText(tr("guard.never"))
        clear_layout(self.guard_box)
        for tid in ids:
            r = hbox(margins=(14, 2, 14, 2), spacing=10)
            r.addWidget(dot(T["warn"], 8), 0, Qt.AlignmentFlag.AlignVCenter)
            r.addWidget(label(E.entry_title(tid), "rowTitle"), 1)
            self.guard_box.addLayout(r)
        self.btn_reapply.setVisible(bool(ids))
        self.btn_reapply.setText(tr("guard.reapply_n", n=len(ids)))
        t = G.trial_state()
        self.trial_banner.setVisible(bool(t))
        if t:
            self.trial_text.setText(tr(f"trial.{t[0]}", n=len(t[1].get("ids", []))))

    def reload(self):
        self.reload_guard()
        self.sync_rescue()
        self.sync_baseline()
        keep = {r.tid for r in self.rows if r.check.isChecked()}
        clear_layout(self.list_lay)
        self.rows = []
        for tid in E.JOURNAL.newest_first():
            r = BackupRow(tid, E.JOURNAL.get(tid) or {}, self)
            r.check.setChecked(tid in keep)
            self.rows.append(r)
            self.list_lay.addWidget(r)
        self.j_head.set_count(str(len(self.rows)) if self.rows else "")
        self.list_card.setVisible(bool(self.rows))
        self.empty.setVisible(not self.rows)
        self.update_count()

    def selected(self):
        return [r.tid for r in self.rows if r.check.isChecked()]

    def update_count(self):
        n = len(self.selected())
        self.count.setText(tr("opt.count", n=n, total=len(self.rows)) if self.rows else "")
        self.btn_undo.setEnabled(n > 0)
        self.btn_undo.setText(tr("bk.undo_n", n=n) if n else tr("bk.undo"))
        self.btn_all.setEnabled(bool(self.rows))
        self.btn_all.setText(tr("opt.clear_all") if self.rows and n == len(self.rows) else tr("opt.select_all"))

    def toggle_all(self):
        on = len(self.selected()) != len(self.rows)
        for r in self.rows:
            r.check.setChecked(on)

    def undo_selected(self):
        ids = self.selected()
        if not ids or not Ask.ask(self, tr("bk.undo_q", n=len(ids)), tr("bk.undo_text"), tr("bk.undo")):
            return
        RunDialog(self.main, tr("bk.undo_title"), lambda log, prog: E.undo_ids(ids, log, prog)).exec()
        self.main.refresh_all()

    def undo_single(self, row: BackupRow):
        self.main.run_quick(row.title, lambda log, p: E.undo_ids([row.tid], log), busy=row.btn,
                            ok_msg=tr("bk.undone", what=row.title))

    # ── знімок початкових налаштувань ──
    def sync_baseline(self):
        import baseline as BL
        st = BL.state()
        if st["exists"]:
            when = datetime.fromtimestamp(st["ts"]).strftime("%d.%m.%Y %H:%M")
            self.bl_state.setText(tr("bl.state", when=when, n=st["n"]))
        else:
            self.bl_state.setText(tr("bl.none"))
        self.btn_blcheck.setEnabled(st["exists"])

    def check_baseline(self):
        import baseline as BL
        self.main.run_quick(tr("bl.title"), lambda log, p: {"orphans": BL.orphans()}, busy=self.btn_blcheck,
                            silent=True, on_done=self._baseline_checked)

    def _baseline_checked(self, res):
        if UK.outcome(res)[0] == "error":  # 7.9 (аудит): збій перевірки — не «усе є в журналі»
            self.main.toast(tr("toast.failed", what=tr("bl.title")), "bad")
            return
        self.orphans = (res or {}).get("orphans") or [] if isinstance(res, dict) else []
        clear_layout(self.bl_box)
        titles = list(dict.fromkeys(E.entry_title(t) for o in self.orphans for t in o["tweaks"][:1]))
        for title in titles[:8]:
            r = hbox(margins=(0, 2, 0, 2), spacing=10)
            r.addWidget(dot(T["warn"], 8), 0, Qt.AlignmentFlag.AlignVCenter)
            r.addWidget(label(title, "rowTitle"), 1)
            self.bl_box.addLayout(r)
        if len(titles) > 8:
            self.bl_box.addWidget(label(tr("bl.more", n=len(titles) - 8), "muted"))
        self.btn_blrestore.setVisible(bool(self.orphans))
        self.btn_blrestore.setText(tr("bl.restore_n", n=len(self.orphans)))
        self.main.toast(tr("bl.found", n=len(self.orphans)) if self.orphans else tr("bl.clean"),
                        "warn" if self.orphans else "ok")

    def restore_baseline(self):
        import baseline as BL
        items = list(self.orphans)
        if not items or not Ask.ask(self, tr("bl.restore"), tr("bl.restore_q", n=len(items)), tr("bl.restore"),
                                    "danger"):
            return
        RunDialog(self.main, tr("bl.title"), lambda log, prog: BL.restore(items, log, prog)).exec()
        self.orphans = []
        clear_layout(self.bl_box)
        self.btn_blrestore.hide()
        self.main.refresh_all()

    def open_rstrui(self):
        if E.DRY_RUN or not E.IS_WIN:
            self.main.toast(tr("toast.preview_only"), "warn")
            return
        try:
            exe = SF.sysexe("rstrui.exe")  # 7.1.1: лише з System32 — за ім'ям шукалася б і папка програми
            if not os.path.isabs(exe):
                raise FileNotFoundError(exe)
            subprocess.Popen([exe])
        except Exception as e:
            Ask.info(self, tr("bk.rstrui_fail"), str(e))


# ───────────────────────── Налаштування ─────────────────────────
class SettingsPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        outer.addWidget(page_header(tr("nav.settings"), tr("set.sub")))
        body, v = page_body()
        v.addWidget(GU.GroupHead(tr("v79g.g_look")))
        lc, lv = section_card(tr("set.lang"), tr("set.lang_d"), "globe")
        self.lang_cards = []
        box = QGridLayout()  # 7.9 (аудит): по три в ряд і без «Інтерфейс …» — у шести в ряд обрізався навіть напис
        box.setContentsMargins(14, 4, 14, 8)
        box.setSpacing(10)
        for i, (code, name) in enumerate(i18n.LANGS):
            c = OptionCard(name, "")
            c.setMinimumHeight(48)
            c.setChecked(code == i18n.LANG)
            c.clicked.connect(lambda _=False, cd=code: self.pick_lang(cd))
            box.addWidget(c, i // 3, i % 3)
            self.lang_cards.append((code, c))
        lv.addLayout(box)
        self.lang_note = label("", "warnNote", wrap=True)
        self.lang_note.hide()
        lv.addWidget(self.lang_note)
        self.btn_restart = button(tr("set.restart"), "primary", main.restart_app)
        self.btn_restart.hide()
        rb = hbox(margins=(14, 0, 14, 8))
        rb.addWidget(self.btn_restart)
        rb.addStretch()
        lv.addLayout(rb)
        v.addWidget(lc)

        # вигляд (6.13): тема, анімації, бічне меню, заставка
        ac, avl = section_card(tr("set.look"), tr("set.look_d"), "palette")
        box = hbox(margins=(14, 4, 14, 8), spacing=12)
        self.theme_cards = []
        for name in ("system", "dark", "light"):
            c = UM.ThemeCard(name, tr(f"theme.{name}"))
            c.clicked.connect(lambda _=False, n=name, cc=c: self.pick_theme(n, cc))
            box.addWidget(c)
            self.theme_cards.append((name, c))
        avl.addLayout(box)
        for key, cb, state in (("motion", main.set_motion, F.CFG["motion"] is not False),
                               ("rail", main.pin_rail, bool(F.CFG["rail_pinned"])),
                               ("snow", main.set_snow, F.CFG["snow"] is not False),
                               ("splash", self.set_splash, F.CFG["splash"] is not False)):
            r = hbox(margins=(14, 4, 14, 4), spacing=12)
            sw = Switch()
            sw.set_quiet(state)
            sw.clicked.connect(cb)
            r.addWidget(sw)
            tv = vbox(spacing=1)
            tv.addWidget(label(tr(f"set.{key}"), "rowTitle"))
            tv.addWidget(label(tr(f"set.{key}.d"), "desc", wrap=True))
            r.addLayout(tv, 1)
            avl.addLayout(r)
            setattr(self, f"sw_{key}", sw)
        # 7.6: масштаб інтерфейсу — для 4K без масштабування Windows, маленьких ноутбуків і телевізорів
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        tv = vbox(spacing=1)
        tv.addWidget(label(tr("set.scale"), "rowTitle"))
        tv.addWidget(label(tr("set.scale.d"), "desc", wrap=True))
        r.addLayout(tv, 1)
        self.scale_seg = Segmented([tr("set.scale.auto") if s == 100 else f"{s} %" for s in F.UI_SCALES])
        self.scale_seg.select(F.UI_SCALES.index(F.ui_scale()))
        self.scale_seg.changed.connect(self.pick_scale)
        r.addWidget(self.scale_seg, 0, Qt.AlignmentFlag.AlignVCenter)
        avl.addLayout(r)
        self.scale_note = hbox(margins=(14, 0, 14, 4), spacing=10)
        self.scale_lbl = label(tr("set.scale_restart"), "warnNote", wrap=True)
        self.scale_btn = button(tr("set.restart"), "primary", main.restart_app)
        self.scale_note.addWidget(self.scale_lbl, 1)
        self.scale_note.addWidget(self.scale_btn)
        self.scale_lbl.hide()
        self.scale_btn.hide()
        avl.addLayout(self.scale_note)
        self._scale0 = F.ui_scale()
        avl.addSpacing(4)
        v.addWidget(ac)
        self.sync_theme()

        v.addWidget(GU.GroupHead(tr("v79g.g_work")))
        bc, bv = section_card(tr("set.bg"), tr("set.bg_d"), "power")
        for key, cb, state in (("tray", self.set_tray, bool(F.CFG["close_to_tray"])),
                               ("autostart", self.set_autostart, False)):
            r = hbox(margins=(14, 4, 14, 4), spacing=12)
            sw = Switch()
            sw.set_quiet(state)
            sw.clicked.connect(cb)
            r.addWidget(sw)
            tv = vbox(spacing=1)
            tv.addWidget(label(tr(f"set.{key}"), "rowTitle"))
            tv.addWidget(label(tr(f"set.{key}.d"), "desc", wrap=True))
            r.addLayout(tv, 1)
            bv.addLayout(r)
            setattr(self, f"sw_{key}", sw)
        v.addWidget(bc)
        sc, sv = section_card(tr("sched.title"), tr("sched.sub"), "timer")
        sch = F.CFG["schedule"]
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_sched = Switch()
        self.sw_sched.set_quiet(bool(sch.get("enabled")))
        self.sw_sched.clicked.connect(lambda on: self.save_schedule(on))
        r.addWidget(self.sw_sched)
        r.addWidget(label(tr("sched.enable"), "rowTitle"), 1)
        sv.addLayout(r)
        r2 = hbox(margins=(14, 4, 14, 4), spacing=10)
        r2.addWidget(label(tr("sched.day"), "desc"))
        self.day_seg = Segmented([tr(f"day.{d}") for d in range(7)])
        self.day = int(sch.get("day", 6))
        self._sched_busy, self._sched_next = False, None
        self.day_seg.select(self.day)
        self.day_seg.changed.connect(self.pick_day)
        r2.addWidget(self.day_seg)
        r2.addSpacing(10)
        r2.addWidget(label(tr("sched.hour"), "desc"))
        self.hour = QSpinBox()
        self.hour.setRange(0, 23)
        self.hour.setSuffix(":00")
        self.hour.setValue(int(sch.get("hour", 12)))
        self.hour.valueChanged.connect(lambda _v: self.save_schedule(self.sw_sched.isChecked()))
        r2.addWidget(self.hour)
        r2.addStretch()
        sv.addLayout(r2)
        r3 = hbox(margins=(14, 2, 14, 8), spacing=10)
        self.sched_state = label("", "desc", wrap=True)
        r3.addWidget(self.sched_state, 1)
        self.btn_maint = button(tr("sched.run_now"), None, self.run_maint)
        r3.addWidget(self.btn_maint)
        sv.addLayout(r3)
        v.addWidget(sc)
        hc, hv = section_card(tr("hk.title"), tr("hk.sub"), "sliders")
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_hk = Switch()
        self.sw_hk.set_quiet(bool(F.CFG["hotkeys"]))
        self.sw_hk.clicked.connect(main.set_hotkeys)
        r.addWidget(self.sw_hk)
        r.addWidget(label(tr("hk.enable"), "rowTitle"), 1)
        hv.addLayout(r)
        for action in ("boost", "clean", "eco"):
            kr = hbox(margins=(14, 2, 14, 2), spacing=12)
            kb = GU.keycaps(tuple(HK.label(action).split("+")))  # 7.9: клавішами, як у «Іграх»
            kb.setMinimumWidth(170)
            kr.addWidget(kb)
            kr.addWidget(label(tr(f"hk.{action}"), "desc"), 1)
            hv.addLayout(kr)
        self.hk_state = label("", "warnNote", wrap=True)
        self.hk_state.hide()
        hv.addWidget(self.hk_state)
        v.addWidget(hc)
        v.addWidget(GU.GroupHead(tr("v79g.g_app")))
        self.upd_card, uv = section_card(tr("upd.title"), tr("upd.sub"), "download")
        ur = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_upd = Switch()
        self.sw_upd.set_quiet(bool((F.CFG["updates"] or {}).get("auto", True)))
        self.sw_upd.clicked.connect(self.set_auto_update)
        ur.addWidget(self.sw_upd)
        ur.addWidget(label(tr("upd.auto"), "rowTitle"), 1)
        self.btn_upd = button(tr("guard.check"), None, lambda: main.check_updates(auto=False, btn=self.btn_upd))
        ur.addWidget(self.btn_upd)
        uv.addLayout(ur)
        # 7.6: анонімні результати тестів — лише за згодою; без ретранслятора в цій збірці рядка немає
        import telemetry as TM
        if TM.enabled():
            sr = hbox(margins=(14, 4, 14, 4), spacing=12)
            self.sw_stats = Switch()
            self.sw_stats.set_quiet(TM.consent() is True)
            self.sw_stats.clicked.connect(TM.set_consent)
            sr.addWidget(self.sw_stats)
            stv = vbox(spacing=1)
            stv.addWidget(label(tr("stats.set"), "rowTitle"))
            stv.addWidget(label(tr("stats.set_d"), "desc", wrap=True))
            sr.addLayout(stv, 1)
            uv.addLayout(sr)
        # 7.2: канал оновлень — «стабільний» (типово) або «бета» для тестувальників
        cr = hbox(margins=(14, 4, 14, 2), spacing=12)
        cr.addWidget(label(tr("ch.title"), "rowTitle"))
        self.chan_seg = Segmented([tr("ch.stable"), tr("ch.beta")])
        self.chan_seg.select(U.CHANNELS.index(U.channel(F.CFG["updates"])))
        self.chan_seg.changed.connect(lambda i: self.set_channel(U.CHANNELS[i]))
        cr.addWidget(self.chan_seg)
        cr.addStretch()
        uv.addLayout(cr)
        self.chan_desc = label("", "desc", wrap=True)
        self.chan_desc.setContentsMargins(14, 0, 14, 0)
        uv.addWidget(self.chan_desc)
        self.chan_note = label("", "desc", wrap=True)  # бета встановлена, а вибрано стабільний — без відкату версії
        self.chan_note.setContentsMargins(14, 2, 14, 0)
        uv.addWidget(self.chan_note)
        self.sync_channel()
        ur2 = hbox(margins=(14, 2, 14, 8), spacing=10)
        self.upd_state = label("", "desc", wrap=True)
        ur2.addWidget(self.upd_state, 1)
        self.btn_upd_install = button(tr("upd.install"), "primary", main.install_update)
        self.btn_upd_install.hide()
        ur2.addWidget(self.btn_upd_install)
        uv.addLayout(ur2)
        self.upd_card.setVisible(U.enabled())
        v.addWidget(self.upd_card)
        # вигляд, «Що нового», перенесення налаштувань, звіт про проблему
        import pages_life as PL
        xc, xv = section_card(tr("set.more"), tr("set.more_d"), "sparkle")
        r = hbox(margins=(14, 4, 14, 4), spacing=12)
        self.sw_simple = Switch()
        self.sw_simple.set_quiet(bool(F.CFG["simple_ui"]))
        self.sw_simple.clicked.connect(main.apply_simple)
        r.addWidget(self.sw_simple, 0, Qt.AlignmentFlag.AlignTop)
        tv = vbox(spacing=1)
        tv.addWidget(label(tr("set.simple"), "rowTitle"))
        tv.addWidget(label(tr("set.simple_d"), "desc", wrap=True))
        r.addLayout(tv, 1)
        xv.addLayout(r)
        xb = hbox(margins=(14, 4, 14, 10), spacing=8)
        xb.addWidget(button(tr("set.whats_new"), None, lambda: PL.show_whats_new(self, E.VERSION)))
        xb.addWidget(button(tr("ob.again"), None, main.show_onboarding))  # 7.8: знайомство ще раз
        xb.addWidget(button(tr("set.report"), None, lambda: PL.manual_report(main)))
        xb.addStretch()
        xv.addLayout(xb)
        v.addWidget(xc)
        self.transfer = PL.TransferCard(main, v)
        ac = card()
        av = vbox(ac, (22, 14, 22, 18), 8)
        av.addLayout(card_head(E.APP_TITLE, None, "hwc"))
        avr = hbox(spacing=8)
        avr.addWidget(label(tr("set.version", v=E.VERSION) + " · "
                            + tr("lc.installed" if L.is_installed() else "lc.portable"), "desc"))
        if U.is_beta(E.VERSION):  # 7.2: бета-збірку видно одразу
            avr.addWidget(badge(tr("ch.badge"), "warn"))
        avr.addStretch()
        av.addLayout(avr)
        mode = tr("set.mode.preview") if E.DRY_RUN else tr("set.mode.admin") if E.is_admin() else tr("set.mode.user")
        av.addWidget(label(mode, "desc"))
        # 7.4: AGPL-3.0 — помітне повідомлення про ліцензію, відсутність гарантій і де взяти сирці
        av.addWidget(label(tr("set.license"), "desc", wrap=True))
        av.addWidget(label(tr("legal.t"), "rowTitle"))
        av.addWidget(label(tr("legal.d"), "desc", wrap=True))
        av.addWidget(label(tr("legal.ua"), "desc", wrap=True))
        ah = hbox(spacing=8)
        ah.addWidget(button(tr("set.data"), None, self.open_data))
        ah.addWidget(button(tr("set.source"), None, lambda: SF.open_external(SOURCE_URL)))
        ah.addWidget(button(tr("set.telegram"), None, lambda: SF.open_external(WN.TELEGRAM_URL)))  # 7.4.2
        ah.addStretch()
        av.addLayout(ah)
        v.addWidget(ac)
        v.addStretch()
        outer.addWidget(scroller(body), 1)

    def on_show(self):
        self.main.run_quick("autostart", lambda log, p: F.autostart_enabled(), silent=True,
                            on_done=lambda on: self.sw_autostart.set_quiet(on is True))  # збій — словник
        self.sync_sched()
        self.sync_updates()
        if hasattr(self, "sw_stats"):  # згоду могли дати чи відкликати у вікні після тесту
            import telemetry as TM
            self.sw_stats.set_quiet(TM.consent() is True)

    def pick_day(self, i: int):
        self.day = i
        self.save_schedule(self.sw_sched.isChecked())

    def save_schedule(self, on: bool):
        # 7.9 (аудит): по одній зміні задачі: кожен крок лічильника годин запускав свій schtasks, вони йшли навипередки,
        # і в планувальнику лишалася година, яка завершилась останньою, а не вибрана
        if self._sched_busy:
            self._sched_next = on
            return
        self._sched_busy, self._sched_next = True, None
        day, hour = self.day, self.hour.value()

        def done(r):
            self._sched_busy = False
            if self._sched_next is not None:
                self.save_schedule(self._sched_next)
                return
            # 7.8 (аудит): результат — {"ok": bool}: голий False run_quick вважав успіхом і показував «Увімкнено»
            if not (isinstance(r, dict) and r.get("ok")):
                self.sw_sched.set_quiet(bool(F.CFG["schedule"].get("enabled")))
            self.sync_sched()
        self.main.run_quick(tr("sched.title"), lambda log, p: {"ok": G.set_schedule(on, day, hour, log)}, on_done=done,
                            ok_msg=tr("sched.on", day=tr(f"day.{day}"), hour=hour) if on else tr("sched.off"),
                            silent=not on and not F.CFG["schedule"].get("enabled"))

    def sync_sched(self):
        last = F.CFG["maint_last"]
        if last:
            when = datetime.fromtimestamp(last["ts"]).strftime("%d.%m.%Y, %H:%M")
            self.sched_state.setText(tr("sched.last", when=when, mb=last.get("freed_mb", 0), n=last.get("reverted", 0)))
        else:
            self.sched_state.setText(tr("sched.never"))

    def run_maint(self):
        self.main.run_quick(tr("sched.title"), lambda log, p: G.run_maintenance(log), busy=self.btn_maint,
                            on_done=lambda _r: (self.sync_sched(), self.main.guard_refresh()))

    def set_auto_update(self, on: bool):
        c = F.CFG["updates"] or {}
        c["auto"] = on
        F.CFG["updates"] = c

    def set_channel(self, chan: str):
        """7.2: інший канал — знайдене раніше оновлення вже не те; перевіряємо заново."""
        c = dict(F.CFG["updates"] or {})
        if U.channel(c) == chan:
            return
        c.update(channel=chan, latest=None, notified=None, snooze=None, last_check=0)
        F.CFG["updates"] = c
        self.main.update_info = None
        self.main.guard_refresh()
        self.sync_updates()
        self.main.toast(tr("ch.switched", ch=tr("ch.beta" if chan == "beta" else "ch.stable")))
        if U.enabled():
            self.main.check_updates(auto=False, btn=self.btn_upd)

    def sync_updates(self, failed: bool = False):
        info = self.main.update_info
        last = (F.CFG["updates"] or {}).get("last_check")
        cur = U.shown(E.VERSION)
        if failed and not info:
            self.upd_state.setText(tr("upd.state_fail", v=cur))
        elif info:
            self.upd_state.setText(tr("upd.state_new", v=U.shown(info["version"]), cur=cur))
        elif last:
            self.upd_state.setText(tr("upd.state_ok", v=cur,
                                      when=datetime.fromtimestamp(last).strftime("%d.%m.%Y, %H:%M")))
        else:
            self.upd_state.setText(tr("upd.state_never", v=cur))
        self.btn_upd_install.setVisible(bool(info))
        self.sync_channel()

    def sync_channel(self):
        chan = U.channel(F.CFG["updates"])
        self.chan_seg.select(U.CHANNELS.index(chan))
        self.chan_desc.setText(tr(f"ch.{chan}_d"))
        # бета встановлена, а канал стабільний: старішої версії не пропонуємо — пояснюємо, чого чекати
        downgrade = chan == "stable" and U.is_beta(E.VERSION)
        self.chan_note.setVisible(downgrade)
        if downgrade:
            self.chan_note.setText(tr("ch.downgrade", v=E.VERSION, base=E.VERSION.split("-")[0]))

    def set_hk_state(self, busy: list):
        self.hk_state.setVisible(bool(busy))
        if busy:
            self.hk_state.setText(tr("hk.busy", keys=", ".join(HK.label(a) for a in busy)))

    def pick_theme(self, name: str, card_w=None):
        self.main.set_theme_pref(name, card_w)
        self.sync_theme()

    def sync_theme(self):
        pref = F.CFG["theme"] or "system"
        for name, c in self.theme_cards:
            c.setChecked(name == pref)

    def set_splash(self, on: bool):
        F.CFG["splash"] = bool(on)

    def pick_lang(self, code: str):
        for c, card_ in self.lang_cards:
            card_.setChecked(c == code)
        F.CFG["language"] = code
        changed = code != i18n.LANG
        self.lang_note.setText(tr("set.lang_restart"))
        self.lang_note.setVisible(changed)
        self.btn_restart.setVisible(changed)

    def pick_scale(self, i: int):
        F.CFG["ui_scale"] = F.UI_SCALES[i]
        changed = F.UI_SCALES[i] != self._scale0
        self.scale_lbl.setVisible(changed)
        self.scale_btn.setVisible(changed)

    def set_tray(self, on: bool):
        F.CFG["close_to_tray"] = on

    def set_autostart(self, on: bool):
        def done(r):
            if not (isinstance(r, dict) and r.get("ok")):  # 7.8 (аудит): див. save_schedule
                self.sw_autostart.set_quiet(not on)
        self.main.run_quick(tr("set.autostart"), lambda log, p: {"ok": F.set_autostart(on, log)}, on_done=done,
                            ok_msg=tr("set.autostart_on" if on else "set.autostart_off"))

    def open_data(self):
        os.makedirs(E.DATA_DIR, exist_ok=True)
        if E.IS_WIN:
            SF.open_external(E.DATA_DIR)
        else:
            self.main.toast(E.DATA_DIR)
