"""
OptimaX — сторінка «Бібліотека»: ігри з обкладинками, запуск, час гри й історія FPS (логіка — library.py).
"""
from __future__ import annotations

import os
from datetime import datetime

from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import Qt, QObject, QRectF, QFileInfo, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPixmap, QLinearGradient, QFont
from PyQt6.QtWidgets import QWidget, QFrame, QLabel, QGridLayout, QFileIconProvider, QFileDialog

import anticheat as AC
import engine as E
import secfs as SF
import fpstest as FT
import gameprof as GP
import gamepresets as GPR
import library as LB
import unhobblex as UX
from i18n import tr
from ui_kit import (T, label, button, card, vbox, hbox, badge, style_badge, scroller, page_header, Switch, Spark, Ask,
                    make_font, Segmented)

TILE_W, TILE_H = 150, 225
_COVERS: dict = {}


def placeholder(g: dict, w: int, h: int) -> QPixmap:
    """Обкладинки немає: градієнт, іконка exe і назва гри."""
    pm = QPixmap(w * 2, h * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    hue = sum(map(ord, g["name"])) % 360
    grad = QLinearGradient(0, 0, w, h)
    grad.setColorAt(0, QColor.fromHsl(hue, 90, 70))
    grad.setColorAt(1, QColor.fromHsl((hue + 40) % 360, 80, 28))
    p.setBrush(grad)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(0, 0, w, h), 10, 10)
    main = g.get("main") or ""
    if main and os.path.isfile(main):
        ic = QFileIconProvider().icon(QFileInfo(main)).pixmap(48, 48)
        if not ic.isNull():
            p.drawPixmap(int(w / 2 - 24), int(h * 0.30), ic)
    p.setPen(QColor("#FFFFFF"))
    f = make_font(14, QFont.Weight.Medium)
    p.setFont(f)
    flags = (Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop).value | Qt.TextFlag.TextWordWrap.value
    p.drawText(QRectF(10, h * 0.55, w - 20, h * 0.4), flags, g["name"])
    p.end()
    return pm


class _CoverLoader(QObject):
    """7.8 (аудит): пошук обкладинки (обхід librarycache Steam — тисячі файлів) і декодування JPEG — у фоні, а не в
    потоці вікна: з великою бібліотекою на HDD «Бібліотека» відкривалася секундами. Один потік — індекс обкладинок
    Steam (library._cover_state) будується без гонок. Поки завантажується — заглушка."""
    ready = pyqtSignal(object, object)  # ключ, QImage (або None)

    def __init__(self):
        super().__init__()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="covers")
        self.waiting: dict = {}  # ключ -> [зворотні виклики]
        self.ready.connect(self._done)

    def request(self, g: dict, w: int, h: int, cb) -> None:
        key = (g["key"], w, h)
        if key in self.waiting:
            self.waiting[key].append(cb)
            return
        self.waiting[key] = [cb]
        self.pool.submit(self._load, key, dict(g))

    def _load(self, key, g):
        img = None
        try:
            path = LB.cover(g) if E.IS_WIN else ""
            if path:
                q = QImage(path)
                img = None if q.isNull() else q
        except Exception:  # noqa: BLE001 — зламаний файл обкладинки: лишається заглушка
            img = None
        self.ready.emit(key, img)

    def _done(self, key, img):
        cbs = self.waiting.pop(key, [])
        if img is None:
            # аудит 7.8: обкладинки немає — запам'ятовуємо заглушку, щоб кожне оновлення плиток не шукало її знову
            ph = _COVERS.get(("ph",) + key)
            if ph is not None:
                _COVERS[key] = ph
            return
        _, w, h = key
        scaled = QPixmap.fromImage(img).scaled(w * 2, h * 2, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                               Qt.TransformationMode.SmoothTransformation)
        x, y = (scaled.width() - w * 2) // 2, (scaled.height() - h * 2) // 2
        out = scaled.copy(x, y, w * 2, h * 2)
        out.setDevicePixelRatio(2)
        _COVERS[key] = out
        for cb in cbs:
            try:
                cb(out)
            except RuntimeError:  # плитку вже прибрано (оновлення бібліотеки)
                pass


_LOADER = None


def cover_pixmap(g: dict, w: int = TILE_W, h: int = TILE_H, on_ready=None) -> QPixmap:
    """Обкладинка з кешу; якщо її ще немає — заглушка зараз, а справжня — у on_ready(pixmap), коли знайдеться."""
    global _LOADER
    key = (g["key"], w, h)
    if key in _COVERS:
        return _COVERS[key]
    ph = _COVERS.get(("ph",) + key)
    if ph is None:
        ph = _COVERS[("ph",) + key] = placeholder(g, w, h)
    if E.IS_WIN and on_ready is not None and str(g.get("appid") or "").isdigit():
        if _LOADER is None:
            _LOADER = _CoverLoader()
        _LOADER.request(g, w, h, on_ready)
    return ph


def sync_ac_badge(lb, g: dict, short: bool = False) -> None:
    """7.8: античит гри (anticheat.py): «Античит: Riot Vanguard (рівня ядра) — обережний режим» з підказкою, що саме
    OptimaX не робить. short — лише назва (плитка)."""
    d = AC.info(g)
    if not d:
        lb.hide()
        return
    style_badge(lb, d["name"] if short else AC.label(d), "warn" if d["strict"] else "muted")
    lb.setToolTip(AC.label(d) + "\n" + AC.tooltip(d))
    lb.show()


def sync_profile_badge(lb, g: dict) -> None:
    """Позначка профілю гри: «● Профіль активний» (гра запущена, профіль застосовано), «Профіль» або нічого."""
    if g.get("key") in GP.MANAGER.active_keys():
        style_badge(lb, tr("gprof.badge_on"), "ok")
    elif GP.has_profile(g):
        style_badge(lb, tr("gprof.badge_set"), "acc")
    else:
        lb.hide()
        return
    lb.show()


class GameTile(QFrame):
    clicked = pyqtSignal(object)

    def __init__(self, g: dict):
        super().__init__()
        self.g = g
        self.setObjectName("row")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(TILE_W + 16)
        v = vbox(self, (8, 8, 8, 8), 4)
        self.img = QLabel()
        self.img.setFixedSize(TILE_W, TILE_H)
        self.img.setPixmap(cover_pixmap(g, on_ready=self.img.setPixmap))
        v.addWidget(self.img)
        name = label(g["name"], "rowTitle")
        name.setFixedWidth(TILE_W)
        name.setToolTip(g["name"])
        v.addWidget(name)
        self.sub = label("", "muted")
        v.addWidget(self.sub)
        self.prof = badge("", "muted")  # профіль гри: є / активний зараз (gameprof.py)
        v.addWidget(self.prof)
        self.ac = badge("", "muted")  # 7.8: античит гри
        v.addWidget(self.ac)
        self.sync()

    def sync(self):
        t = LB.play_time(self.g["exes"])
        fps = LB.fps_history(self.g["exes"])
        parts = [LB.fmt_hours(t)] if t else []
        if fps and fps[-1].get("avg"):
            parts.append(f"{fps[-1]['avg']:.0f} FPS")
        self.sub.setText(" · ".join(parts) or tr(f"mg.store.{self.g['store']}"))
        sync_profile_badge(self.prof, self.g)
        sync_ac_badge(self.ac, self.g, short=True)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.g)
        super().mouseReleaseEvent(e)


class LibraryPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.tiles = []
        self.sel = None
        outer = vbox(self)
        right = QWidget()
        rh = hbox(right, spacing=10)
        self.btn_refresh = button(tr("lib.refresh"), "ghost", self.refresh)
        rh.addWidget(self.btn_refresh)
        outer.addWidget(page_header(tr("nav.library"), tr("lib.sub"), right))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)

        # обрана гра
        self.det = card("cardAccent")
        dh = hbox(self.det, (20, 18, 20, 18), 18)
        self.det_img = QLabel()
        self.det_img.setFixedSize(170, 255)
        dh.addWidget(self.det_img, 0, Qt.AlignmentFlag.AlignTop)
        dv = vbox(spacing=6)
        top = hbox(spacing=8)
        self.det_name = label("", "h1", wrap=True)
        top.addWidget(self.det_name, 1)
        self.det_prof = badge("", "muted")
        top.addWidget(self.det_prof, 0, Qt.AlignmentFlag.AlignTop)
        self.det_store = badge("", "muted")
        top.addWidget(self.det_store, 0, Qt.AlignmentFlag.AlignTop)
        dv.addLayout(top)
        self.det_info = label("", "desc", wrap=True)
        dv.addWidget(self.det_info)
        ah = hbox(spacing=8)
        self.det_ac = badge("", "muted")  # 7.8: античит гри й обережний режим (підказка — що OptimaX не робить)
        ah.addWidget(self.det_ac)
        ah.addStretch()
        dv.addLayout(ah)
        bh = hbox(spacing=8)
        self.btn_play = button(tr("lib.play"), "primary", self.play)
        self.btn_play.setMinimumWidth(140)
        bh.addWidget(self.btn_play)
        self.btn_folder = button(tr("lib.folder"), "ghost", self.open_folder)
        bh.addWidget(self.btn_folder)
        self.btn_profile = button(tr("gprof.btn"), "ghost", self.open_profile)
        bh.addWidget(self.btn_profile)
        self.btn_mining = button(tr("lib.mining"), "ghost", self.open_mining)
        bh.addWidget(self.btn_mining)
        self.btn_nvdrs = button(tr("nvp.btn"), "ghost", self.open_nvdrs)  # 7.5: профіль драйвера NVIDIA
        bh.addWidget(self.btn_nvdrs)
        bh.addStretch()
        dv.addLayout(bh)
        self.det_mining = label("", "desc", wrap=True)
        dv.addWidget(self.det_mining)
        # 7.9: UnhobbleX — PhysX старих ігор на всіх ядрах (unhobblex.py)
        self.ux_box = QWidget()
        uv = vbox(self.ux_box, (0, 4, 0, 4), 6)
        uv.addWidget(label(tr("v79.ux_card"), "h3"))
        uh = hbox(spacing=10)
        self.ux_state = label("", "desc", wrap=True)
        uh.addWidget(self.ux_state, 1)
        self.btn_ux = button(tr("v79.ux_open"), "ghost", self.open_unhobblex)
        uh.addWidget(self.btn_ux, 0, Qt.AlignmentFlag.AlignTop)
        uv.addLayout(uh)
        self.ux_box.hide()
        dv.addWidget(self.ux_box)
        # 7.8: режим гри — налаштування у файлі самої гри (gamepresets); той самий вибір, що й у «Готовності до ігор»
        self.gm_box = QWidget()
        gv = vbox(self.gm_box, (0, 4, 0, 4), 6)
        gv.addWidget(label(tr("v78m.card"), "h3"))
        gh = hbox(spacing=10)
        self.gm_seg = Segmented([tr(f"v78p.m.{m}") for m in GPR.MODES], shrink=True)
        self.gm_seg.changed.connect(self._gm_mode)
        gh.addWidget(self.gm_seg)
        self.gm_btn = button(tr("gp.apply"), "primary", self._gm_action)
        gh.addWidget(self.gm_btn)
        gh.addStretch()
        gv.addLayout(gh)
        self.gm_state = label("", "desc", wrap=True)
        gv.addWidget(self.gm_state)
        self.gm_box.hide()
        dv.addWidget(self.gm_box)
        self.gm = {}
        dv.addWidget(label(tr("lib.fps_title"), "h3"))
        self.chart = Spark(110, "FPS")
        dv.addWidget(self.chart)
        self.det_fps = label("", "desc", wrap=True)
        dv.addWidget(self.det_fps)
        dv.addStretch()
        dh.addLayout(dv, 1)
        self.det.hide()
        v.addWidget(self.det)

        # налаштування
        opts = card()
        ov = vbox(opts, (20, 14, 20, 14), 8)
        for key, default in (("boost", True), ("fps", True)):
            r = hbox(spacing=12)
            sw = Switch()
            sw.set_quiet(bool(LB.setting(key, default)))
            sw.clicked.connect(lambda on, k=key: self._set(k, on))
            r.addWidget(sw, 0, Qt.AlignmentFlag.AlignTop)
            tv = vbox(spacing=1)
            tv.addWidget(label(tr(f"lib.opt.{key}"), "rowTitle"))
            tv.addWidget(label(tr(f"lib.opt.{key}.d"), "desc", wrap=True))
            r.addLayout(tv, 1)
            ov.addLayout(r)
            setattr(self, f"sw_{key}", sw)
        pr = hbox(spacing=10)
        self.pm_state = label("", "desc", wrap=True)
        pr.addWidget(self.pm_state, 1)
        self.btn_pm = button(tr("fps.get_pm"), None, self.get_pm)
        pr.addWidget(self.btn_pm)
        ov.addLayout(pr)
        v.addWidget(opts)

        # плитки
        self.empty = label(tr("lib.empty"), "sub", wrap=True)
        v.addWidget(self.empty)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        gw = QWidget()
        gw.setLayout(self.grid)
        v.addWidget(gw)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.cols = 5
        self.sync_pm()
        self.show_games(LB.games())
        if not LB.games() or LB.due():
            self.refresh(silent=True)

    # ── список ──
    def refresh(self, silent: bool = False):
        self.main.run_quick(tr("nav.library"), lambda log, p: {"games": LB.refresh()}, silent=True,
                            busy=None if silent else self.btn_refresh,
                            on_done=lambda r: self.show_games((r or {}).get("games") if isinstance(r, dict) else None))

    def order(self, games: list) -> list:
        return sorted(games, key=lambda g: (-LB.last_played(g["exes"]), g["name"].lower()))

    def show_games(self, games):
        if games is None:
            return
        while self.grid.count():
            it = self.grid.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.tiles = []
        for i, g in enumerate(self.order(games)):
            t = GameTile(g)
            t.clicked.connect(self.select)
            self.grid.addWidget(t, i // self.cols, i % self.cols, Qt.AlignmentFlag.AlignTop)
            self.tiles.append(t)
        self.grid.setColumnStretch(self.cols, 1)
        self.empty.setVisible(not games)
        if self.sel:
            g = next((x for x in games if x["key"] == self.sel["key"]), None)
            if g:
                self.select(g)

    def resizeEvent(self, e):
        cols = max(2, (self.width() - 90) // (TILE_W + 28))
        if cols != self.cols and self.tiles:
            self.cols = cols
            for i, t in enumerate(self.tiles):
                self.grid.addWidget(t, i // cols, i % cols, Qt.AlignmentFlag.AlignTop)
        else:
            self.cols = cols
        super().resizeEvent(e)

    def on_show(self):
        for t in self.tiles:
            t.sync()
        self.sync_pm()
        if self.sel:
            self.select(self.sel)

    # ── обрана гра ──
    def select(self, g: dict):
        self.sel = g
        self.det.show()
        key = g.get("key")

        def got(pm):
            if self.sel is not None and self.sel.get("key") == key:
                self.det_img.setPixmap(pm)
        self.det_img.setPixmap(cover_pixmap(g, 170, 255, on_ready=got))
        self.det_name.setText(g["name"])
        self.det_store.setText(tr(f"mg.store.{g['store']}"))
        t = LB.play_time(g["exes"])
        last = LB.last_played(g["exes"])
        n = sum(1 for s in LB.sessions() if s.get("exe") in g["exes"])
        info = [tr("lib.time", t=LB.fmt_hours(t)) if t else tr("lib.never")]
        if last:
            info.append(tr("lib.last", when=datetime.fromtimestamp(last).strftime("%d.%m.%Y %H:%M")))
        if n:
            info.append(tr("lib.sessions", n=n))
        if g.get("anticheat") and not AC.info(g):  # 7.8: інакше — окремий значок нижче
            info.append(tr("lib.anticheat", name=g["anticheat"]))
        if GP.has_profile(g):
            info.append(tr("gprof.title_short") + ": " + GP.summary(GP.profile(g)))
        self.det_info.setText(" · ".join(info))
        sync_profile_badge(self.det_prof, g)
        sync_ac_badge(self.det_ac, g)
        self.gm_scan(g)
        self.sync_ux(g)
        self.btn_profile.setEnabled(bool(GP.sane_game(g)))
        self.btn_play.setEnabled(bool(LB.launch_target(g)))
        hist = LB.fps_history(g["exes"])
        self.chart.set_series([([r["avg"] for r in hist if r.get("avg")], T["acc"]),
                               ([r["low1"] for r in hist if r.get("low1")], T["warn"])])
        if hist:
            r = hist[-1]
            text = tr("lib.fps_last", avg=f"{r.get('avg') or 0:.0f}", low=f"{r.get('low1') or 0:.0f}",
                      st=f"{r.get('stutters_pm') or 0:.1f}", n=len(hist),
                      when=datetime.fromtimestamp(r["ts"]).strftime("%d.%m %H:%M"))
            if r.get("fg") and r.get("game_avg"):  # 7.8: генерація кадрів — і FPS самої гри
                text += " · " + tr("v78f.lib_fg", game=f"{r['game_avg']:.0f}")
            self.det_fps.setText(text)
        else:
            self.det_fps.setText(tr("lib.fps_none") if FT.find_presentmon() else tr("lib.fps_need_pm"))
        import pages_nvdrs as PNV
        self.btn_nvdrs.setVisible(bool((self.main.hw or {}).get("nvidia")) and bool(PNV.game_exe(g)))
        mining = self.main.hw and self.main.hw.get("mining_gpu")
        self.btn_mining.setVisible(bool(mining))
        self.det_mining.setVisible(bool(mining))
        if mining:
            import gamedb as DB
            import mining as MG
            mg = next((x for x in (self.main.pages["games"].mining.games if self.main.pages["games"].mining else [])
                       if MG.game_key(x) == g["key"]), None)
            if mg:
                last_chk = DB.verified(mg)
                text = tr("lib.mode", mode=tr(f"mg.mode.{MG.current_mode(mg)}"))
                if last_chk.get("verdict") in ("mining", "igpu", "warp"):
                    text += " · " + tr(f"diag.render.{last_chk['verdict']}")
                self.det_mining.setText(text)
            else:
                self.det_mining.setText("")

    # ── 7.8: режим гри (gamepresets) ──
    def _gm_hw(self) -> tuple:
        hw = self.main.hw or {}
        hz = (hw.get("refresh") or (0, 0))[0] if isinstance(hw.get("refresh"), (list, tuple)) else 0
        return GPR.low_vram(hw), hz

    def gm_scan(self, g: dict = None):
        """Стан режиму для обраної гри — у фоні (пошук файлу налаштувань, читання)."""
        g = g or self.sel
        if not g:
            return
        low, hz = self._gm_hw()
        key = g.get("key")
        if not self.gm or self.gm.get("key") != key:
            # аудит: поки шукаємо файл нової гри, стан попередньої не показуємо й не застосовуємо — кнопка
            # «Застосувати» інакше змінила б налаштування не тієї гри
            self.gm = {}
            self.gm_box.hide()
        # аудит 7.8: кожен пошук — зі своїм номером; відповідь старішого (прийшла пізніше за новіший) відкидаємо
        self._gm_seq = seq = getattr(self, "_gm_seq", 0) + 1
        self.main.run_quick("gmode", lambda log, p: GPR.game_state(g, low, hz), silent=True,
                            on_done=lambda r, k=key, n=seq: self._gm_fill(r, k, n))

    def _gm_fill(self, r, key, seq=None):
        if not self.sel or self.sel.get("key") != key:
            return  # поки шукали, вибрали іншу гру
        if seq is not None and seq != getattr(self, "_gm_seq", seq):
            return  # уже є новіший пошук (змінили режим) — ця відповідь застаріла
        self.gm = dict(r, key=key) if isinstance(r, dict) and r else {}
        if not self.gm:
            self.gm_box.hide()
            return
        st = self.gm
        self.gm_seg.select(GPR.MODES.index(st["mode"]) if st["mode"] in GPR.MODES else 0)
        self.gm_seg.setEnabled(not st["mine"])
        self.gm_seg.setToolTip(tr("v78p.locked") if st["mine"] else "")
        if st["mine"]:
            text, btn = tr("v78m.applied"), tr("gp.undo")
        elif not st["files"]:
            text, btn = tr("v78m.nofile"), ""
        elif st["running"]:
            text, btn = tr("v78m.running"), ""
        elif st["mode"] == "quality":
            text, btn = tr("v78p.state_quality"), ""
        elif st["n"]:
            text, btn = tr("v78m.n", n=st["n"]), tr("gp.apply")
        else:
            text, btn = tr("v78m.done"), ""
        self.gm_state.setText(text)
        self.gm_btn.setVisible(bool(btn))
        self.gm_btn.setText(btn or tr("gp.apply"))
        self.gm_box.show()

    def _gm_mode(self, i: int):
        if not self.gm or self.gm.get("mine") or not 0 <= i < len(GPR.MODES):
            return
        GPR.set_choice(self.gm["gid"], mode=GPR.MODES[i])
        # аудит 7.8: до нової відповіді «Застосувати» не працює — інакше застосувався б режим попереднього пошуку
        self.gm = dict(self.gm, mode=GPR.MODES[i], n=0)
        self.gm_btn.setVisible(False)
        self.gm_scan()

    def _gm_action(self):
        st = self.gm
        if not st:
            return
        gid = st["gid"]
        if st["mine"]:
            self.main.run_quick(st["name"], lambda log, p: E.undo_ids([GPR.PREFIX + gid], log), busy=self.gm_btn,
                                on_done=lambda _r: self.gm_scan())
            return
        low, _hz = self._gm_hw()
        mode, cap = st["mode"], st.get("cap") or 0
        t = GPR.preset_tweak(gid, mode=mode, low_vram=low, cap=cap)
        fps = GPR.shown_cap(gid, cap)
        text = tr(f"v78p.ask.{mode}") + (" " + tr("v78p.ask_cap", fps=fps) if cap else "") + " " + tr("v78p.ask_tail")
        if not Ask.ask(self, t.title, text, tr("gp.apply")):
            return
        hw = self.main.hw or {}
        self.main.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw), busy=self.gm_btn,
                            on_done=lambda _r: self.gm_scan())

    def play(self):
        g = self.sel
        if not g:
            return
        self.main.launch_game(g, self.btn_play)

    def open_profile(self):
        """«Профіль»: вікно профілю гри; збереження й відкат налаштування «Графіка» — у фоні, через журнал."""
        import pages_gameprof as PG
        g = self.sel
        if not g or not GP.sane_game(g):
            return
        dlg = PG.ProfileDialog(self, g, self.main.hw, on_fps=lambda: self.main.open_fps_test(g))
        self.main.profile_dialog = dlg  # для перевірки інтерфейсу (ui_smoke)
        if dlg.exec() != dlg.DialogCode.Accepted or not dlg.action:
            return
        if dlg.action == "remove":
            job = lambda log, p: GP.remove(g, log)  # noqa: E731
        else:
            prof = dlg.profile()
            job = lambda log, p: GP.save(g, prof, log)  # noqa: E731

        def done(_r):
            self.main.gameprof_tick(force=True)  # профіль змінено під час гри — одразу звіряємо
            self.on_show()
        self.main.run_quick(tr("gprof.title", game=g["name"]), job, busy=self.btn_profile, on_done=done)

    # ── 7.9: UnhobbleX ──
    def sync_ux(self, g: dict) -> None:
        st = UX.state(g)
        self.ux_box.setVisible(bool(st))
        if not st:
            return
        text = tr(f"v79.ux_{st}")
        if (self.main.hw or {}).get("nvidia"):
            text += " " + tr("v79.ux_nvidia")
        self.ux_state.setText(text)
        self.btn_ux.setText(tr("v79.ux_open") if UX.installed() or not E.IS_WIN else tr("v79.ux_get"))

    def open_unhobblex(self):
        g = self.sel
        if not g or not UX.supported(g):
            return
        if UX.installed() or not E.IS_WIN or E.DRY_RUN:
            self._ux_launch()
            return
        if not Ask.ask(self, tr("v79.ux_card"), tr("v79.ux_get_q", v=UX.VERSION), tr("v79.ux_get")):
            return

        def installed(r):
            self.sync_ux(g)
            if isinstance(r, dict) and r.get("ok"):
                self._ux_launch()

        def done(res):
            if isinstance(res, dict) and res.get("ok"):
                installed(res)
                return
            # у релізі OptimaX архіву ще немає чи завантаження не вдалося — архів зі сторінки автора, вибраний вручну
            if Ask.ask(self, tr("v79.ux_card"), tr("v79.ux_pick_q", url=UX.RELEASES, name=UX.UPSTREAM_ZIP),
                       tr("v79.ux_pick")):
                path, _ = QFileDialog.getOpenFileName(self, tr("v79.ux_pick"), "", "ZIP (*.zip)")
                if path:
                    self.main.run_quick("UnhobbleX", lambda log, p: {"ok": bool(UX.install_file(path, log))},
                                        busy=self.btn_ux, on_done=installed)
        self.main.run_quick("UnhobbleX", lambda log, p: {"ok": bool(UX.download(log, p))}, busy=self.btn_ux,
                            silent=True, on_done=done)

    def _ux_launch(self):
        def done(r):
            if not (isinstance(r, dict) and r.get("ok")):
                self.main.toast(tr("v79.ux_changed"), "bad")
        self.main.run_quick("UnhobbleX", lambda log, p: {"ok": UX.launch(log)}, busy=self.btn_ux, silent=True,
                            on_done=done)

    def open_nvdrs(self):
        """7.5: «Драйвер NVIDIA» — профіль драйвера для гри; зміна й відкат — у фоні, через журнал."""
        import nvdrs as NV
        import pages_nvdrs as PNV
        g = self.sel
        exe = PNV.game_exe(g) if g else ""
        if not exe:
            return
        dlg = PNV.NvProfileDialog(self, g, exe)
        self.main.nvdrs_dialog = dlg  # для перевірки інтерфейсу
        if dlg.exec() != dlg.DialogCode.Accepted or not dlg.action:
            return
        if dlg.action == "restore":
            job = lambda log, p: E.undo_ids([NV.tweak_id(exe)], log)  # noqa: E731
        else:
            t = NV.change_tweak(exe, dlg.wanted, path=dlg.path)
            job = lambda log, p: E.apply_tweaks([t], log, header=False)  # noqa: E731
        self.main.run_quick(tr("nvp.title", game=g["name"]), job, busy=self.btn_nvdrs)

    def open_folder(self):
        if self.sel and E.IS_WIN and not E.DRY_RUN:
            d = str(self.sel.get("dir") or "")  # 7.3: з settings.json — лише справжня папка, обробником користувача
            if os.path.isdir(d) and not SF.is_reparse(d):
                SF.open_external(d)

    def open_mining(self):
        if not self.sel:
            return
        self.main.go("games")
        card_ = self.main.pages["games"].mining
        row = next((r for r in (card_.rows if card_ else []) if r.g["dir"].lower().rstrip("\\/") == self.sel["key"]),
                   None)
        if row:
            card_.mode_menu(row)

    # ── налаштування ──
    def _set(self, key: str, on: bool):
        LB.set_setting(key, on)
        if key == "fps" and on and not FT.find_presentmon():
            self.main.toast(tr("lib.fps_need_pm"), "warn")

    def sync_pm(self):
        pm = FT.find_presentmon()
        self.pm_state.setText(tr("fps.pm_ok") if pm else tr("fps.pm_missing"))
        self.btn_pm.setVisible(not pm)

    def get_pm(self):
        if not Ask.ask(self, tr("fps.get_pm"), tr("fps.get_pm_q"), tr("fps.download")):
            return
        self.main.run_quick("PresentMon", lambda log, p: FT.download_presentmon(log), busy=self.btn_pm, silent=True,
                            on_done=lambda _r: self.sync_pm())
