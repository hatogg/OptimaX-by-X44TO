# -*- coding: utf-8 -*-
"""
OptimaX by X44TO — оптимізація Windows 10 / 11 для ігрових ПК, ноутбуків і старих комп'ютерів.

Запуск:   python optimizer.py             — програма сама попросить права адміністратора
          python optimizer.py --dry-run   — перегляд: нічого не змінює в системі
          python optimizer.py --tray      — запуск згорнутим у трей (так стартує автозапуск)
          python optimizer.py --lang=uk   — мова інтерфейсу: uk або en
          python optimizer.py --profile=eco|perf — «Еко» / «Продуктивність» (ярлики 7.6; працює й у запущеній копії)
          python optimizer.py --selftest=report.json [--selftest-ui] — самоперевірка, нічого не змінює
"""
from __future__ import annotations

import optimax_path  # noqa: F401  (7.5.3: модулі лежать у папках core/, ui/, pages/… — додає їх у sys.path)
import ctypes
import ntpath
import os
import subprocess
import sys
import threading
import time

if __name__ == "__main__":
    # службові процеси без головного вікна: DNS-фільтр (від імені SYSTEM) і вікно тесту відеокарти
    if "--dns-service" in sys.argv:
        import adblock
        sys.exit(adblock.service_main(sys.argv))
    if "--gpu-bench" in sys.argv:
        import gpubench
        sys.exit(gpubench.run_child(sys.argv))
    if "--gpu-probe" in sys.argv:  # що бачать DirectX і Vulkan — окремим процесом, щоб збій драйвера не закрив програму
        import gpuinfo
        sys.exit(gpuinfo.probe_child(sys.argv))
    if any(a.startswith("--hw-test=") for a in sys.argv):  # Hardware Center: тест процесора, пам'яті чи диска
        import hwtests
        sys.exit(hwtests.child_main(sys.argv))
    if "--vram-test" in sys.argv:  # Hardware Center: перевірка відеопам'яті на вибраній карті
        import vramtest
        sys.exit(vramtest.run_child(sys.argv))
    if "--freeze-watch" in sys.argv:  # «Чому зависає?»: ловець фризів — окремий процес без Qt і без GIL інтерфейсу
        import freezecatch
        sys.exit(freezecatch.watch_main(sys.argv))
    if "--gpu-watchdog" in sys.argv:  # кулери відеокарти: повернути вентилятори драйверу, якщо OptimaX зникла
        import gputune
        sys.exit(gputune.watchdog_main(sys.argv))
    if "--gpu-reset" in sys.argv:  # запис журналу й OptimaX-Rescue.cmd: заводські налаштування відеокарти
        import gputune
        sys.exit(gputune.reset_main(sys.argv))
    if any(a == "--selftest" or a.startswith("--selftest=") for a in sys.argv):
        import selftest  # самоперевірка збірки (CI): тимчасові налаштування й режим перегляду — до імпорту engine
        selftest.prepare(sys.argv)

from PyQt6.QtCore import Qt, QTimer, QRectF, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QApplication, QWidget, QFrame, QPushButton, QButtonGroup, QSystemTrayIcon, QMenu,
                             QFileDialog, QScrollArea)

import engine as E
import secfs as SF
import features as F
import guard as G
import gputune as GT
import hardware as H
import hotkeys as HK
import lifecycle as L
import mining as MG
import monitor as M
import power as PW
import adblock as AB
import rescue as RS
import baseline as BL  # noqa: F401  (знімок початкових налаштувань перед першою зміною)
import bugreport as BR
import crashlog as CL
import ecomode as ECO
import freezecatch as FZ
import gameprof as GP
import gameserver as GSV
import wuhold as WU
import library as LB
import phonemon as PH
import updater as U
import whatsnew as WN
from i18n import tr
from pages_extra import DiagnosePage, NetworkPage, AppsPage
from pages_lab import BenchPage
from pages_hwcenter import HwCenterPage
from pages_mouse import MousePage
from pages_toolhub import ToolsPage, TOOL_PAGES, PAGE_ALIASES, sync_tabs
from pages_gameready import GameReadyPage
from pages_steam import SteamPage
from pages_life import PhonePage
from pages_sound import SoundPage
import sharecard as SC
import smart_ui as SM
from pages_optimize import OptimizePage, HomePage
from pages_library import LibraryPage
from pages_memory import MemoryPage
from pages_eco import EcoPage
import pages_life as PL
from pages_tools import (GamesPage, LaptopPage, CleanupPage, StartupPage, BackupPage,
                         SettingsPage)
import ui_kit as UK
import ui_motion as UM
from ui_kit import (make_font, hbox, styled, logo_pixmap, Toast, Worker, Ask, RunDialog, LOG, dark_titlebar)

ADMIN = E.is_admin()

NAV = [
    ("nav.g.optimize", [("home", "pulse", "nav.home"), ("optimize", "wand", "nav.optimize"),
                        ("memory", "ram", "nav.memory"), ("eco", "leaf", "nav.eco"),
                        ("library", "library", "nav.library"), ("games", "gamepad", "nav.games"),
                        ("diagnose", "gauge", "nav.diagnose"),
                        ("bench", "bolt", "nav.bench")]),
    # «Ноутбук» видно лише на ноутбуках (nav_visible);
    # перемикачі колишньої сторінки «Вигляд» — у групі «Вигляд» експертного меню
    # «Залізо» (перевірка збірки, MSI Mode, розгін) — тепер розділ Hardware Center
    # 7.6: Hardware Center, «Миша», «Ноутбук» і всі інструменти — плитки однієї сторінки «Інструменти»
    # (pages_toolhub.py); у меню їх немає, у шапці їхніх сторінок — «←» до плиток
    # 7.8: «Мережа» — знову пункт меню (з вкладкою «Блок реклами»), а не плитка «Інструментів»
    ("nav.g.tools", [("tools", "grid", "nav.tools"), ("sound", "sound", "nav.sound"),
                     ("network", "globe", "nav.network")]),
    ("nav.g.system", [("backup", "shield", "nav.backup"), ("settings", "gear", "nav.settings")]),
]


def relaunch(admin: bool = True, extra=()) -> bool:
    """Перезапуск програми (з UAC, якщо admin=True)."""
    if not E.IS_WIN:
        return False
    keep = [a for a in sys.argv[1:] if not a.startswith("--lang=") and a not in ("--restarted", "--trial", "--check-crash")]
    if getattr(sys, "frozen", False):
        exe, args = sys.executable, keep
    else:
        exe = sys.executable
        pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(pyw):
            exe = pyw
        args = [os.path.abspath(sys.argv[0])] + keep
    args += list(extra)
    try:
        r = ctypes.windll.shell32.ShellExecuteW(None, "runas" if admin else "open", exe,
                                                subprocess.list2cmdline(args), None, 1)
        return r > 32
    except Exception:
        return False


class Pages(dict):
    """Сторінки головного вікна, що створюються за першим зверненням (self.pages["games"]) або фоном
    (Main._build_pages). Звичайні dict-операції бачать лише вже створені сторінки."""

    def __init__(self, make, specs, aliases=None):
        super().__init__()
        self._make = make
        self._specs = dict(specs)
        self._alias = dict(aliases or {})  # 7.8: ключ -> функція(pages): сторінка, вбудована в іншу

    def __missing__(self, key):
        if key in self._alias:  # не зберігаємо: це не окрема сторінка головного вікна
            return self._alias[key](self)
        if key not in self._specs:
            raise KeyError(key)
        page = self._make(key, self._specs[key])
        self[key] = page
        return page

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def next_missing(self):
        return next((k for k in self._specs if k not in self), None)

    def built(self, key):
        """Сторінка, якщо її вже збудовано, інакше None (не будує). Для оновлень стану: нова сторінка й так читає
        поточний стан під час побудови."""
        return dict.get(self, key)


class Main(QWidget):
    hotkey_pressed = pyqtSignal(str)  # з потоку гарячих клавіш у головний потік
    error_caught = pyqtSignal(str, bool)  # необроблена помилка (з будь-якого потоку) -> вікно звіту в потоці інтерфейсу

    def __init__(self, start_hidden: bool = False):
        super().__init__()
        styled(self, "root")
        self.setWindowTitle(f"{E.APP_TITLE} {E.VERSION}" + (f"  —  {tr('app.preview')}" if E.DRY_RUN else ""))
        self.setWindowIcon(QIcon(logo_pixmap(64)))
        # 7.5.1: мінімум — не більший за екран: на консолях (1080p при 150 %) і ноутбуках 1366×768 вікно 1100×720
        # не вміщалося, і нижні кнопки («Застосувати…») опинялися під панеллю задач
        scr = QApplication.primaryScreen()
        av = scr.availableGeometry() if scr and QApplication.platformName() != "offscreen" else None
        mw, mh = (min(1100, av.width() - 16), min(720, av.height() - 48)) if av else (1100, 720)
        mw, mh = max(800, mw), max(560, mh)
        if av:  # 7.6: великий «Масштаб інтерфейсу» на малому екрані — мінімум теж не більший за екран
            mw, mh = min(mw, av.width() - 16), min(mh, av.height() - 48)
        self.setMinimumSize(mw, mh)
        self.resize(min(1280, av.width() - 16) if av else 1280, min(840, av.height() - 48) if av else 840)
        self.hw = None
        self.analysis = None
        self.checks = []
        self.restore_done = False
        self.quitting = False
        self._updating = False  # 7.9 (аудит): ставиться оновлення — закриття без запитань
        self.start_hidden = start_hidden
        self._workers: set = set()
        self._titled = False
        self.purges = 0
        self.auto_boost = False
        self._restarting = False  # закриваємось заради нової копії (restart_app)
        self._boost_stopping = 0  # скільки вимкнень режиму гри саме виконується
        GP.MANAGER.others_hold = lambda: bool(self.lib_boost) or self._auto_wants()
        self.lib_boost = None  # {names, new, ts, seen} — режим гри, увімкнений запуском із «Бібліотеки»
        self._render_seen = {}  # exe -> коли помітили запуск гри (None — уже перевірено)
        self.tracker = LB.Tracker()
        self._ticks = 0
        self._fps_try = {}  # exe -> коли востаннє пробували записати FPS
        self._gp_busy = False  # профілі ігор (gameprof.py): синхронізація вже йде у фоні
        native = BR.native_crash()
        # через чергу подій: вікно звіту не відкривається всередині обробника помилки чи з фонового потоку
        self.error_caught.connect(lambda trace, nat: PL.ask_report(self, trace, nat), Qt.ConnectionType.QueuedConnection)
        BR.install(self.error_caught.emit)
        LB.close_lost()
        self.balancer = M.Balancer(store=M.save_lowered)
        try:  # OptimaX аварійно завершився з приглушеними процесами — повертаємо їм пріоритет
            M.Balancer.recover(M.load_lowered(), LOG.write)
        except Exception as e:  # noqa: BLE001 — відновлення не має зупинити запуск
            LOG.write(f"  balancer: {type(e).__name__}: {e}")
        M.save_lowered([])
        self.cores = M.GameCores()
        self.rfp = PW.RefreshByPower()
        self.eco_auto = ECO.AutoSwitch()  # 7.6: «Еко» від батареї (ДБЖ через USB, ноутбук)
        self._eco_busy = False
        self.hk_busy = []
        self.hk = HK.Listener(self.hotkey_pressed.emit)
        self.hotkey_pressed.connect(self._hotkey)
        self.update_info = U.cached(F.CFG["updates"])  # знайдена раніше версія не зникає до наступної перевірки
        self._upd_busy = False
        self.crash = None  # збій після останніх змін (аварійний відкат)
        self.interrupted = None  # пакет змін, який обірвало аварійне завершення OptimaX
        self.crash_prompt = "--check-crash" in sys.argv
        # друга копія програми просить показати це вікно. 7.4: сервер (і QtNetwork, ~0.3 с) — після першого кадру;
        # копія, запущена в цю мить, просто не достукається й закриється (м'ютекс уже наш)
        self.ipc = None
        QTimer.singleShot(0, self._start_ipc)

        h = hbox(self)
        self.rail_space = QWidget()  # місце під згорнуте (або закріплене) меню; саме меню лежить поверх сторінок
        h.addWidget(self.rail_space)
        self.stack = UM.FadeStack()
        h.addWidget(self.stack, 1)
        self.rail_shadow = UM.RailShadow(self)
        self._sidebar()
        self.pages = Pages(self._make_page, (
            ("home", HomePage), ("optimize", OptimizePage), ("memory", MemoryPage), ("eco", EcoPage),
            ("library", LibraryPage),
            ("games", GamesPage),
            ("diagnose", DiagnosePage), ("bench", BenchPage), ("tools", ToolsPage), ("hwcenter", HwCenterPage),
            ("gameready", GameReadyPage), ("steam", SteamPage),
            ("phone", PhonePage),
            ("mouse", MousePage), ("laptop", LaptopPage), ("network", NetworkPage), ("sound", SoundPage),
            ("cleanup", CleanupPage),
            ("apps", AppsPage), ("startup", StartupPage), ("backup", BackupPage),
            ("settings", SettingsPage)),
            # 7.8: «Блок реклами» — вкладка «Мережі»; трей і фонові дії звертаються до неї як і раніше
            {"adblock": lambda pages: pages["network"].adblock_page()})
        self.pages["home"]  # головна — одразу; решта добудовується після показу вікна (_build_pages)
        self.snow = UM.SnowLayer(self)  # 7.5.2: сніг узимку; тост і скляні вікна з'являються поверх нього
        self.sync_snow()
        self._toast = Toast(self)
        self._tray()
        self.go("home")
        UK.THEME_BUS.changed.connect(self._on_theme)
        try:
            QApplication.styleHints().colorSchemeChanged.connect(self._system_scheme_changed)
        except Exception:
            pass
        QTimer.singleShot(self.BUILD_DELAY_MS, self._build_pages)
        QTimer.singleShot(6000, self._sound_start)
        # FPS-оверлей в іграх (overlay_ui) і запис фонових процесів під час ігор (procmon)
        from overlay_ui import OverlayController
        self.overlay = OverlayController(self)
        self.overlay.start()
        self.pm_rec = {}  # exe гри -> procmon.Recorder
        import gameserver as GS  # 7.8: сесії журналу мережі, які лишила OptimaX після аварії
        GS.cleanup_orphans_async(LOG.write)
        self.pm_timer = QTimer(self)
        self.pm_timer.timeout.connect(self._pm_tick)

        self.bg_timer = QTimer(self)
        self.bg_timer.timeout.connect(self._background_tick)
        self.bg_timer.start(4000)
        self.guard_timer = QTimer(self)
        self.guard_timer.timeout.connect(self._guard_tick)
        self.guard_timer.start(30 * 60 * 1000)
        if F.timer_held_by_tweak():  # 7.9: і коли таймер тримає застосована оптимізація timer_resolution (після перезапуску)
            E.set_timer_resolution(True)
        # минулого разу програма закрилася з увімкненим режимом гри. 7.8: або лишився зсунутий ним період
        # активності Windows Update (wuhold.py) — stop поверне і його
        if F.CFG["booster_state"] or WU.pending():
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.stop(log), ok_msg=tr("g.recovered"))
        import display as DSP
        if DSP.pending():  # 7.8: OptimaX закрилася, поки чекала «Залишити нову частоту?» — повертаємо попередню
            self.run_quick(tr("v78g.hz_card"), lambda log, p: DSP.revert_pending(log), silent=True)
        # профілі ігор: минулого разу OptimaX закрилася посеред гри з профілем — повертаємо схему й пріоритети, і
        # лише потім профілі знову застосовуються (MANAGER.ready)
        if GP.needs_recovery():
            self.run_quick(tr("gprof.title_short"), lambda log, p: GP.MANAGER.recover(log), silent=True,
                           on_done=lambda r: self.toast(tr("gprof.recovered"), "ok" if isinstance(r, dict) and
                                                        not r.get("fail") else "warn")
                           if isinstance(r, dict) and r.get("did") else None)
        else:
            GP.MANAGER.ready = True
        lim = F.CFG["charge_limit"]
        if lim and lim.get("method"):  # частина ноутбуків скидає ліміт після перезавантаження
            self.run_quick("charge", lambda log, p: PW.set_charge_limit(lim["method"], lim["pct"], log), silent=True)
        if F.CFG["hotkeys"]:
            self.set_hotkeys(True, quiet=True)
        # минулого разу OptimaX закрилася аварійно посеред змін: повертаємо «напівзастосоване» й питаємо про пакет
        self.run_quick(tr("rec.title"), lambda log, p: RS.recover_on_start(log), silent=True,
                       on_done=self._recovered)
        # кулери й андервольт відеокарти: збій після зміни частоти чи напруги — заводські значення й без
        # автозастосування; інакше — перевірений профіль, якщо його просили застосовувати під час запуску
        gst = F.CFG["gpu_tune"] or {}
        if gst.get("pending") or (gst.get("on_start") and gst.get("profile") and GT.enabled(F.CFG)):
            self.run_quick("gpu", lambda log, p: GT.startup(F.CFG, log), silent=True, on_done=self._gpu_started)
        # 7.6: «Еко» ввімкнено, а драйвер відеокарти після перезавантаження скинув ліміт потужності — ставимо знову
        if F.eco_active() or F.CFG["eco_state"]:
            self.run_quick("eco", lambda log, p: ECO.startup(F.CFG, log), silent=True,
                           on_done=lambda _r: self.update_eco_ui())
        # задачі з правами адміністратора, які старіші версії створили для портативного exe, — прибрати (6.7)
        self.run_quick("tasks", lambda log, p: F.audit_tasks(log), silent=True)
        broken = len(E.legacy_to_repair())
        if broken:  # зміни старіших версій, які виявилися шкідливими (служби ноутбука тощо), — повертаємо з журналу
            self.run_quick(tr("svc.repair_t"), lambda log, p: E.repair_legacy(log),
                           ok_msg=tr("svc.repaired", n=broken))
        self.detect()
        try:  # 7.9 (аудит 2): банер головної не має зупиняти запуск — інакше OptimaX не відкрилася б ніколи
            self.guard_refresh()
        except Exception as e:  # noqa: BLE001
            LOG.write(f"  banner: {type(e).__name__}: {e}")
        # Оновлення перевіряємо окремо від аналізу заліза (раніше перевірка чекала на нього, а якщо аналіз
        # не вдавався — не відбувалася зовсім) і далі щогодини: програма місяцями живе в треї.
        self.upd_timer = QTimer(self)
        self.upd_timer.timeout.connect(lambda: self.check_updates(auto=True))
        self.upd_timer.start(60 * 60 * 1000)
        QTimer.singleShot(8000, lambda: self.check_updates(auto=True, startup=True))
        if G.trial_state() and G.trial_state()[0] == "decide":
            QTimer.singleShot(1500, self.ask_trial)
        self.apply_simple(bool(F.CFG["simple_ui"]))
        # 7.8: знайомство — лише на першому запуску (оновлення зі старих версій його не показують)
        self._ob_start = False
        # перший запуск одразу в трей (автозапуск) — знайомство, коли вікно вперше відкриють (showEvent)
        self._ob_pending = bool(F.CFG["first_run"] and not F.CFG["onboarded"])
        if self._ob_pending and not start_hidden:
            self._ob_pending = False
            QTimer.singleShot(900, self.show_onboarding)
        if native:  # минулого разу сама OptimaX закрилася аварійно — запропонувати звіт
            QTimer.singleShot(4000, lambda: PL.ask_report(self, native, True))
        self._whats_new = WN.pending()
        if self._whats_new and not start_hidden:
            QTimer.singleShot(2500, self.show_whats_new)
        if (F.CFG["phone"] or {}).get("enabled"):
            self.run_quick("phone", lambda log, p: PH.MONITOR.start(log), silent=True,
                           on_done=lambda _r: self.pages["phone"].card.sync())
        self._fz_mtime = None  # freezes.json ловця фризів: перечитуємо, лише коли файл змінився
        if (F.CFG["freeze"] or {}).get("enabled"):
            self.run_quick("freeze", lambda log, p: FZ.CATCHER.start(log), silent=True,
                           on_done=lambda _r: self.pages["diagnose"].freeze.sync_switch()
                           if "diagnose" in self.pages else None)

    def _freeze_tick(self):
        """Ловець фризів дописав freezes.json — оновити картку й розповісти про новий фриз (банер і сповіщення)."""
        if not FZ.CATCHER.running:  # нові фризи пише лише працюючий ловець
            return
        m = FZ.list_mtime()
        if m == self._fz_mtime:
            return
        self._fz_mtime = m
        cfg = dict(F.CFG["freeze"] or {})
        fr = FZ.load(cfg.get("cleared", 0))
        new = FZ.new_since(fr, cfg.get("seen", 0))
        if fr:
            F.CFG["freeze"] = dict(cfg, seen=max(int(f.get("end") or 0) for f in fr))
        if "diagnose" in self.pages:
            self.pages["diagnose"].freeze.refresh(fr)
        if not new:
            return
        f = new[0]
        text = tr("fz.toast", dur=PL.fz_dur(f.get("dur")), cause=tr(f"fz.short.{f.get('cat') or 'unknown'}"))
        home = self.pages["home"]
        if home.banner.isHidden():  # не isVisible: поки відкрита інша сторінка, «видимих» банерів на головній немає
            home.set_banner("pc_freeze", tr("fz.banner_t"), text,
                            (tr("crash.banner_btn"), lambda: (home.set_banner(None), self.go("diagnose"),
                                                              self.pages["diagnose"].focus_freeze())),
                            (tr("btn.close"), lambda: home.set_banner(None)))
        self.toast(text, "warn")

    def crash_scan(self):
        """Після запуску: чи не було аварійного перезавантаження, про яке ще не розповіли (і яке не пов'язане зі
        змінами OptimaX — про ті вже питає аварійний відкат)."""
        if self.quitting:
            return
        hw = self.hw or {}

        def job(log, p):
            if MG.active(hw):  # 7.7 (аудит): VSync-off тестової збірки — відкотити одразу, а не лише під час пошуку ігор
                MG.undo_test_build(log)
            res = CL.analyze(days=7, mining=bool(hw.get("mining_gpu")))
            if MG.active(hw) and isinstance(res, dict):  # 7.7: захист від падінь гри на майнінговій карті
                res["mguard"] = MG.guard_scan(log, hw, res.get("incidents") or ())
            return res

        def done(res):
            if not isinstance(res, dict) or "incidents" not in res:
                return
            self._mguard_done(res.get("mguard"))
            new = CL.new_since(res, int(F.CFG["crash_seen"] or 0))
            if res["incidents"]:
                F.CFG["crash_seen"] = max(i["ts"] for i in res["incidents"])
            if not new or self.crash:
                return
            F.CFG["crash_last"] = dict(res, days=7)
            dg = self.pages["diagnose"]  # 7.9 (аудит): сторінку будуємо, лише коли є що показати
            dg.crash.show(F.CFG["crash_last"])
            inc = new[0]
            title, _text = CL.explain(inc)
            home = self.pages["home"]
            # 7.1.1: isHidden, а не isVisible (як у _freeze_tick): поки головна не на екрані, isVisible() хибне й для
            # показаного банера — і збій затирав банер обірваного пакета, пробного періоду, захисту чи оновлення
            if home.banner.isHidden():
                home.set_banner("pc_crash", tr("crash.banner_t"), title + (" · " + tr("crash.game", game=inc["game"])
                                                                          if inc.get("game") else ""),
                                (tr("crash.banner_btn"), lambda: (self.guard_refresh(), self.go("diagnose"),
                                                                  dg.focus_crash())),
                                (tr("btn.close"), self.guard_refresh))
            if not self.isVisible():
                self.toast(tr("crash.banner_t"), "warn")
        self.run_quick("crash", job, silent=True, on_done=done)

    def _flip_tick(self):
        """7.7: повноекранна гра на майнінговій карті — вікно-піксель поверх неї (без ліміту 60 FPS)."""
        import overlay as OV
        import borderless as BL
        unlock = bool(self.hw and MG.active(self.hw) and MG.unlock_on())
        pids = GP.MANAGER.frameless_pids()
        fg = OV.foreground() if unlock or pids else {}
        if (pids or BL.KEEPER.done) and BL.KEEPER.tick(fg, pids):  # 7.10: вікно без рамки — з профілю гри
            LOG.write(tr("v78g.frameless_on", game=fg.get("exe") or "?"))
        fg = fg if unlock else {}
        mon = None
        if fg.get("full"):
            if time.time() - getattr(self, "_known_ts", 0) > 60:  # список ігор — не частіше разу на хвилину
                self._known_games, self._known_ts = OV.known_games(), time.time()
            exe = fg.get("exe", "").lower()
            # 7.8: і гра поза бібліотекою — якщо її малює майнінгова карта (автовиявлення); браузери, плеєри й
            # лаунчери (overlay.NEVER) — ніколи
            if exe and (exe in self._known_games or exe not in OV.NEVER):
                # яка карта малює гру — раз на процес (бібліотеки процесу, overlay.render_gpu)
                cache = self.__dict__.setdefault("_flip_render", {})
                # 7.8 (аудит): «невідомо» ("") — гра ще не завантажила драйвер відеокарти; перепитуємо раз на ~12 с,
                # а не тримаємо порожню відповідь до кінця процесу (тоді автовиявлення так і не спрацювало б). Не
                # більше 5 разів: процес під захистом античиту не дає списку бібліотек, і знімок щоразу коштував би
                # ~0,1 с потоку інтерфейсу до кінця гри
                stale = (cache.get(fg["pid"]) == "" and time.time() - cache.get("_ts", 0) > 12
                         and cache.get("_tries", 0) < 5)
                if fg["pid"] not in cache or stale:
                    if not stale:
                        cache.clear()
                    import anticheat as AC
                    # суворий античит (обережний режим 7.8: процес гри не відкриваємо) — список бібліотек не читаємо
                    strict = bool(AC.for_exe(fg.get("path") or exe))
                    cache[fg["pid"]] = "" if strict else OV.render_gpu(fg["pid"])
                    cache["_ts"], cache["_tries"] = time.time(), 5 if strict else cache.get("_tries", 0) + stale
                    if cache[fg["pid"]] or not stale:
                        self._flip_note(fg, cache[fg["pid"]])
                    self._flip_learn(fg, exe, cache[fg["pid"]])
                # 7.8 (аудит): невідома програма — лише коли _flip_learn визнав її грою за папкою (тоді вона в
                # _known_games): відеоплеєр чи слайд-шоу поза overlay.NEVER не отримують зайвого кадру затримки
                mon = MG.flip_target(fg, self._known_games, self.hw, cache[fg["pid"]])
        fb = getattr(self, "_flipper", None)
        if mon is None:
            if fb is not None and fb.mon is not None:
                fb.drop()
            return
        if fb is None:
            import overlay_ui as OU
            fb = self._flipper = OU.FlipBreaker()
        # 7.7 (аудит): щотакту — і знову нагору: гра з WS_EX_TOPMOST, активована пізніше, стала б над вікном
        fb.place(mon)

    def _boost_toast(self, r, key: str) -> None:
        """7.8 (аудит): автоматичний режим гри — зелене повідомлення лише після успіху, збій — так і кажемо."""
        if UK.outcome(r)[0] == "ok":
            self.toast(tr(key))
        else:
            self.toast(tr("toast.failed", what=tr("g.title")), "warn")

    def _flip_learn(self, fg: dict, exe: str, render: str) -> None:
        """7.8: невідома програма на весь екран, яку малює відеокарта, з папки, схожої на гру, — запам'ятовуємо як гру
        (раз на процес). Пошук ігор після її закриття додасть її в бібліотеку й режим гри, а якщо її малювала
        вбудована графіка — призначить на майнінгову карту. Відеоплеєри на весь екран теж малює карта, тому — лише за
        папкою. 7.8 (огляд): папку читаємо у фоні — на HDD це до 41 читання каталогу, і вікно смикалося б на старті
        гри."""
        import overlay as OV
        path = fg.get("path") or ""
        if not render or exe in self._known_games or not path:
            return

        def job(_log, _p):
            return bool((OV.in_game_dir(path) or MG.looks_like_game(ntpath.dirname(path))) and MG.remember_seen(path))

        def done(new):
            if new is True:
                self._known_games.add(exe)
                LOG.write(tr("v78s.auto_game", game=path))
                F.CFG["game_exes"] = dict(F.CFG["game_exes"] or {}, ts=0)  # пошук ігор — коли гру закриють
        self.run_quick("games", job, silent=True, on_done=done)

    def _game_now(self, procs) -> bool:
        """7.8 (огляд): чи йде гра — режим гри, відома гра серед процесів або гра на весь екран над майнінговою
        картою. Тоді пошук ігор (обхід дисків, читання exe) чекає: на HDD і слабкому процесорі він дав би фризи."""
        if F.BOOSTER.active:
            return True
        fb = getattr(self, "_flipper", None)
        if fb is not None and fb.mon is not None:
            return True
        if time.time() - getattr(self, "_known_ts", 0) > 60:
            import overlay as OV
            self._known_games, self._known_ts = OV.known_games(), time.time()
        return bool({(n or "").lower() for _, n in procs()} & self._known_games)

    def _flip_note(self, fg: dict, render: str) -> None:
        """7.8: у журнал — раз на процес гри на весь екран: яка карта її малює. Так видно, чому 60 FPS лишилися
        (гру малює вбудована графіка — тоді вікно-піксель не допоможе, потрібне призначення на майнінгову карту)."""
        LOG.write(tr("v78s.flip_note", game=fg.get("exe") or "?", gpu=render or "?"))

    def _mguard_done(self, r):
        """7.7: захист від падінь зробив крок назад для гри на майнінговій карті — сказати, що й чому."""
        acted = (r or {}).get("acted") if isinstance(r, dict) else None
        if not acted:
            return
        for a in acted:
            self.toast(MG.guard_text(a), "bad" if a.get("fail") else "warn")
        card = self.pages["games"].mining
        if card:
            card.refresh_rows()

    def _mguard_ended(self, ended):
        """7.7: гру на майнінговій карті закрили — чи не впала вона (Application Error)."""
        card = self.pages["games"].mining
        games = card.games if card else []
        exes = {ntpath.basename(x["path"]).lower() for g in games for x in g["exes"]}
        if not ended or not self.hw or not MG.active(self.hw) or not exes & {e.lower() for e in ended}:
            return
        hw = self.hw
        # подію Application Error Windows пише за кілька секунд після падіння — перевіряємо трохи згодом
        QTimer.singleShot(15000, lambda: None if self.quitting else self.run_quick(
            "guard", lambda log, p: MG.after_game(log, hw, games, ended), silent=True, on_done=self._mguard_done))

    # ── простий вигляд, «Що нового», бібліотека ──
    SIMPLE_NAV = ("home", "eco", "library", "games", "diagnose", "backup", "settings")  # 7.6: «Еко» — і в простому

    def open_hwc(self, section: str) -> None:
        """Hardware Center на потрібному розділі (кнопки «Усі перевірки», «Стрес-тест» тощо)."""
        self.go("hwcenter")
        self.pages["hwcenter"].show_section(section)

    def nav_visible(self, key: str) -> bool:
        """Пункт меню видно: у простому вигляді — лише головне; «Ноутбук» — лише на ноутбуці (поки залізо не
        визначене, пункт лишається, щоб нічого не зникало через збій аналізу)."""
        if F.CFG["simple_ui"] and key not in self.SIMPLE_NAV:
            return False
        # 7.8: у простому вигляді для навчання й роботи — без ігрових розділів (менше пунктів меню)
        if F.CFG["simple_ui"] and F.CFG["purpose"] == "work" and key in ("library", "games"):
            return False
        if key == "laptop" and isinstance(self.hw, dict) and self.hw.get("cpu") and not self.hw.get("laptop"):
            return False
        return True

    def refresh_nav(self) -> None:
        for i, key in enumerate(self.nav_keys):
            self.nav.button(i).setVisible(self.nav_visible(key))
        for cap, keys in self.nav_caps:
            cap.setVisible(any(self.nav_visible(k) for k in keys))
        QTimer.singleShot(0, self.snap_indicator)

    def apply_simple(self, on: bool):
        """Простий вигляд: у меню лише головне, на головній — оцінка, одна кнопка й проблеми з «Виправити»."""
        F.CFG["simple_ui"] = bool(on)
        # 7.8: у простому вигляді пункт меню — «Головна», а не «Дашборд»
        self.nav.button(self.nav_keys.index("home")).setText(tr("home.s.head") if on else tr("nav.home"))
        self.refresh_nav()
        self.pages["home"].set_simple(on)
        st = self.pages.built("settings")  # ще не збудована — сама прочитає налаштування (не будуємо заради цього)
        if st is not None and hasattr(st, "sw_simple"):
            st.sw_simple.set_quiet(bool(on))

    def show_onboarding(self):
        """7.8: знайомство (onboarding.py). Нічого не змінює в системі — лише вигляд, мета й, за бажання, перехід до
        плану «Прискорити ПК» з переглядом змін."""
        import onboarding as OB
        if self.quitting:
            return
        if not self.isVisible():  # вікно сховали в трей до показу — знайомство, коли його відкриють знову
            self._ob_pending = True
            return
        if QApplication.activeModalWidget() is not None:  # інше вікно (звіт про збій тощо) — після нього
            QTimer.singleShot(1500, self.show_onboarding)
            return
        dlg = self._ob_dlg = OB.OnboardDialog(self, self.hw)
        try:
            dlg.exec()
        finally:
            self._ob_dlg = None
        F.CFG["onboarded"] = True
        res = dlg.result_data
        if not res:
            return
        F.CFG["purpose"] = res["purpose"]
        self.apply_simple(res["simple"])
        if res["simple"] and not self.rail_pinned:  # меню з підписами, а не самі значки
            self.pin_rail(True)
        if not res["start"]:
            return
        if self.hw:
            self.quick_optimize()
        else:
            self._ob_start = True
            self.toast(tr("ob.wait"))

    def show_whats_new(self):
        if not self._whats_new:
            return
        v, self._whats_new = self._whats_new, ""
        PL.show_whats_new(self, v)

    def quick_optimize(self):
        """Одна кнопка простого вигляду: план рекомендованого режиму у «Перегляді змін» (застосування — там)."""
        import modes as MD
        if not self.hw:
            self.toast(tr("home.analyzing"), "warn")
            return
        self.go("optimize")
        op = self.pages["optimize"]
        op.set_mode(0)
        # 7.8: за відповіддю знайомства — для навчання й роботи обережний план, а не ігровий
        op.modes.choose(MD.for_purpose(F.CFG["purpose"], self.hw) or "gaming")

    def launch_game(self, g: dict, btn=None):
        """Запуск із «Бібліотеки»: режим гри (якщо ввімкнено) — до запуску, вимкнеться сам, коли гра закриється."""
        main_exe = g.get("main") or ""
        # гра з профілем: режим гри вмикає (чи ні) сам профіль, коли гра запуститься (gameprof.py)
        exes = set(g.get("exes") or [])
        if not LB.setting("boost", True) or GP.has_profile(g):
            pass
        elif F.BOOSTER.active and (self.auto_boost or GP.MANAGER.holds_booster()):
            # 7.9 (аудит): режим уже ввімкнено сам для іншої гри — тримаємо його й для цієї: раніше він вимикався, коли
            # закривали першу, і для другої вже не вмикався
            if not self.auto_boost:  # увімкнув профіль іншої гри: коли її закриють, режим лишиться для цієї
                self.auto_boost = GP.MANAGER.booster_shared = True
            old = self.lib_boost or {"names": set()}
            self.lib_boost = {"names": old["names"] | exes, "new": exes, "ts": time.time(), "seen": False}
        elif not F.BOOSTER.active or self._boost_stopping:  # режим саме вимикається — start() дочекається й увімкне знову
            self.lib_boost = {"names": exes, "new": exes, "ts": time.time(), "seen": False}
            self.auto_boost = True
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.start(log, game=main_exe or None, auto=True),
                           silent=True,
                           on_done=lambda _r: self.update_booster_ui())
        self.run_quick(g["name"], lambda log, p: LB.launch(g, log), busy=btn, silent=True,
                       on_done=lambda r: self.toast(tr("lib.started", game=g["name"]) if isinstance(r, dict) and
                                                    r.get("ok") else tr("lib.start_fail", game=g["name"]),
                                                    "ok" if isinstance(r, dict) and r.get("ok") else "bad"))

    def _ac_tick(self, res: dict):
        """7.8: античит гри за службами, що запустилися разом із нею (anticheat.py). Знімок «до» — коли жодна гра не
        працює, «після» — у момент запуску (і ще раз за 40 с на ПК з > 4 потоками). Лише ctypes, без підпроцесів."""
        import anticheat as AC
        if not self.tracker.active:
            AC.WATCH.idle()
            return
        found = {}
        if res["started"]:
            started = set(res["started"])
            keys = [g["key"] for g in LB.games() if isinstance(g, dict) and set(g.get("exes") or ()) & started]
            found = AC.WATCH.started(keys, others=bool(set(self.tracker.active) - started))
        found.update(AC.WATCH.tick())
        if not found:
            return
        for g, d in AC.on_services(found, LB.games()):
            LOG.write(tr("v78ac.log_found", game=g.get("name", ""), ac=AC.label(d)))
            if d.get("strict"):
                self.toast(tr("v78ac.toast_found", game=g.get("name", ""), ac=AC.label(d)), "warn")
                self.gameprof_tick(force=True)  # профіль гри: пріоритет і потоки — назад, далі обережний режим
                if F.BOOSTER.active:  # 7.8 (аудит): і пріоритет, який поставив режим гри
                    self._ac_release(list(g.get("exes") or []), tr("v78ac.log_boost", game=g.get("name", ""),
                                                                   ac=AC.label(d)))

    def _ac_release(self, exes: list, note: str):
        def job(log, p):
            log(note)
            return {"ok": True, "returned": F.BOOSTER.release_prio(exes, log)}
        self.run_quick(tr("g.title"), job, silent=True)

    def _library_tick(self, names: set):
        """Сесії ігор (час гри, «що працювало під час збою»), режим гри від «Бібліотеки» і запис FPS."""
        res = self.tracker.tick(names)
        try:
            self._ac_tick(res)
        except Exception as e:  # noqa: BLE001 — визначення античиту не має зупиняти облік ігор
            LOG.write(f"  anticheat: {type(e).__name__}: {e}")
        self._pm_sessions(res)
        for exe in res["started"]:  # 7.8: сервер гри й пінг до нього (gameserver: короткі вікна ETW, свій потік)
            import gameserver as GS
            GS.WATCH.ensure(exe)
        if res["started"]:
            self._hz_check()
        if res["started"] and not GSV.weak_cpu() or res["ended"] and not self.tracker.active:
            self._mouse_battery(again=not res["started"])
        if res["ended"]:
            self._mguard_ended(res["ended"])
            import gamereport as GR
            done = GR.finished(res["ended"], self.tracker.active, LB.sessions())
            if done:  # за кілька секунд: оверлей дописує свій запис, режим гри вимикається
                QTimer.singleShot(self.REPORT_DELAY_MS, lambda: self._game_report(done))
        if res["started"] or res["ended"]:
            self._sound_game()
            lib = self.pages.built("library")  # 7.9 (аудит): get() будував сторінку саме в мить запуску гри
            if lib and lib.isVisible():
                lib.on_show()
            if F.BOOSTER.active:  # назва гри в шапці режиму гри
                self.update_booster_ui()
        lb = self.lib_boost
        if lb:
            on = bool(names & lb["names"])
            lb["seen"] = lb["seen"] or bool(names & lb["new"])
            if not on and (lb["seen"] or time.time() - lb["ts"] > 600):
                self.lib_boost = None
                if F.BOOSTER.active and self.auto_boost and not self._auto_wants() and not GP.MANAGER.holds_booster():
                    self._auto_stop()
        # 7.9 (аудит): на процесорі до 4 потоків фоновий запис посеред гри коштував би їй кадрів
        if not LB.setting("fps", True) or self._busy() or GSV.weak_cpu():
            return
        import fpstest as FT
        real = (M.foreground_process() or "") if E.IS_WIN else next(iter(self.tracker.active), "")
        fg = real.lower()  # ключі — малими; PresentMon отримує ім'я як є
        if not fg or fg not in self.tracker.active or not FT.find_presentmon():
            return
        if not LB.fps_due(fg, self.tracker.started_at(fg), self._fps_try.get(fg, 0)):
            return
        # 7.9 (аудит): дії у вікнах виконання _busy() не бачить — другий запис кадрів псував би їхні заміри
        if any(d.worker.isRunning() for d in self.findChildren(RunDialog)):
            return
        self._fps_try[fg] = time.time()

        def job(log, p):
            try:
                res = FT.capture(real, LB.FPS_SECONDS, log, None, pause_overlay=False)
            except FT.CaptureDiscarded as e:
                log(f"  {e}")
                return {}
            LB.add_fps(fg, res)
            return res
        self.run_quick("FPS", job, silent=True)

    def _auto_wants(self) -> bool:
        """Працює гра, для якої режим гри вмикається сам (і людина його для неї не вимкнула)."""
        return bool(F.CFG["booster"].get("auto")
                    and set(getattr(self, "_boost_running", ())) - getattr(self, "_boost_declined", set()))

    def _auto_stop(self) -> None:
        self.auto_boost = False
        self._boost_stopping += 1

        def done(r):
            self._boost_stopping -= 1
            self.update_booster_ui()
            if not F.BOOSTER.active:
                self._boost_toast(r, "g.auto_off")
        self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.stop(log), silent=True, on_done=done)

    def _pm_sessions(self, res: dict):
        """Фонові процеси під час гри (procmon): запис від запуску гри до її закриття, потім — підсумок."""
        import procmon as PM
        import gameserver as GS
        if F.CFG["pm_auto"]:
            for exe in res.get("started") or []:
                # 7.9 (аудит): гра з двома exe — один запис на гру, а не по одному на кожен
                rec = next((r for r in self.pm_rec.values() if exe in r.exes), None)
                if rec is not None:
                    if any(ntpath.basename(g.get("main") or "").lower() == exe for g in LB.games()):
                        rec.game = exe  # лаунчер стартував першим — у звіті має бути сама гра
                else:  # ≤4 потоки — без опитування всіх процесів у грі: лише знімки до й після
                    self.pm_rec[exe] = PM.Recorder(exe) if not GS.weak_cpu() else PM.LightRecorder(exe)
        for exe in res.get("ended") or []:
            key = next((k for k, r in self.pm_rec.items() if exe in r.exes), None)
            if key is None or self.pm_rec[key].exes & set(self.tracker.active):
                continue  # гра ще працює під іншим своїм exe
            rec = self.pm_rec.pop(key)
            sess = rec.finish(None)  # FPS по секундах є лише в записах FPS-оверлея (там і зіставлення з піками)
            if sess.get("seconds", 0) >= 60:
                PM.save_session(F.CFG, sess)
                import hwtests as HT
                HT.save(F.CFG, PM.session_result(sess))
        polled = any(isinstance(r, PM.Recorder) for r in self.pm_rec.values())
        if polled and not self.pm_timer.isActive():
            self.pm_timer.start(int(PM.INTERVAL * 1000))
        elif not polled and self.pm_timer.isActive():
            self.pm_timer.stop()

    def _sound_game(self):
        """7.9: «Звук» → «Пресет під гру»: на час гри — її пресет, потім — ваш. Збережений вибір не змінюється."""
        import soundcfg as SC
        import soundengine as SE
        name = next((SC.EXES[e] for e in self.tracker.active if e in SC.EXES), "")
        playing = bool(self.tracker.active)
        if name == SE.GAME and playing == SE.PLAYING[0]:
            return
        s, old = SE.state(), SE.GAME
        was = SE.effective(s)
        SE.GAME, SE.PLAYING[0] = name, playing
        if not s["on"] or SE.effective(s) == was or not SE.is_on():
            return
        self.run_quick(tr("nav.sound"), lambda log, p: SE.apply(SE.effective(SE.state()), log), silent=True)
        if self.pages.built("sound"):
            self.pages["sound"].show_game()
        if name and name != old and s["auto"]:
            self.toast(tr("snd.auto_on", name=tr(f"snd.p.{name}")))

    def _sound_devices(self):
        """7.9: під'єднали радіо- чи Bluetooth-навушники — «Звук» діє й на них, без кнопок."""
        import soundengine as SE
        if self.quitting or getattr(self, "_snd_busy", False) or not SE.is_on():
            return
        SE.follow_volume()  # 7.10: динамічний бас
        # 7.9 (аудит): посеред гри — рідше, а на процесорі до 4 потоків — після неї
        if self.tracker.active and (GSV.weak_cpu() or self._ticks % 4):
            return
        self._snd_busy = True

        def done(r):
            self._snd_busy = False
            if not isinstance(r, dict) or not any(r.get(k) for k in ("new", "wait", "bad")):
                return
            if self.pages.built("sound"):
                self.pages["sound"].on_show()
            if r["new"]:
                self.toast(tr("snd.joined", names=", ".join(r["new"])))
            elif r.get("wait"):
                self.toast(tr("snd.joined_wait", names=", ".join(r["wait"])))
            else:
                self.toast(tr("snd.dev_bad", names=", ".join(r["bad"])), "warn")
        self.run_quick(tr("nav.sound"), lambda log, p: SE.adopt(log, lambda: bool(self.tracker.active)), silent=True,
                       quiet=True, on_done=done)

    def _sound_start(self):
        """Після запуску: модуль міг оновитися разом з OptimaX, а минулого разу міг лишитися пресет гри."""
        import soundengine as SE
        if self.quitting:
            return

        def job(log, _p):
            SE.drop_clips()
            if not SE.status()["active"]:
                SE.drop_records()
                return []
            SE.forget_probe()
            SE.prepare(log)
            SE.apply(SE.effective(SE.state()), log)
            return SE.lost()

        def done(names):
            if names and isinstance(names, list):
                self.toast(tr("snd.lost", names=", ".join(names)), "warn")
        self.run_quick(tr("nav.sound"), job, silent=True, on_done=done)

    REPORT_DELAY_MS = 8000

    def _game_report(self, done: list):
        """7.9: звіт після гри — картка на сторінці «Ігри» (gamereport.py)."""
        import gamereport as GR
        if self.quitting:
            return
        for name, exes, start, end in done:
            rep = GR.build(name, exes, start, end)
            GR.save(rep)
            if end - start >= GR.TOAST_S:
                fps = rep["fps"].get("avg")
                self.toast(tr("v79r.toast_fps", game=name, fps=round(fps)) if fps else tr("v79r.toast", game=name))
        if self.pages.built("games"):
            self.pages["games"].report.refresh()

    def _pm_tick(self):
        # 7.5.1: замір — OpenProcess для кожного процесу й лічильники PDH — у фоновому потоці, а не в інтерфейсі
        # посеред гри; новий замір не починаємо, поки не закінчився попередній
        th = getattr(self, "_pm_thread", None)
        if th is not None and th.is_alive():
            return
        recs = [r for r in self.pm_rec.values() if hasattr(r, "sample")]

        def work():
            for rec in recs:
                try:
                    rec.sample()
                except Exception as e:  # запис фону не повинен ламати програму
                    LOG.write(f"  procmon: {type(e).__name__}: {e}")
        self._pm_thread = threading.Thread(target=work, name="procmon", daemon=True)
        self._pm_thread.start()

    # ── бічне меню ──
    def _sidebar(self) -> QFrame:
        """Бічне меню (6.13): згорнуте — лише іконки, при наведенні плавно розгортається поверх сторінки;
        кнопкою внизу його можна закріпити розгорнутим. Вибраний пункт підсвічується «плашкою», що переїжджає."""
        side = QFrame(self)
        side.setObjectName("side")
        self.side = side
        self.k = 0.0  # 0 — згорнуте, 1 — розгорнуте
        self.rail_pinned = bool(F.CFG["rail_pinned"])
        v = UK.vbox(side, (12, 16, 12, 12), 2)
        v.addWidget(UM.Brand(self, E.APP_NAME, f"by {E.AUTHOR}", f"v{E.VERSION} · by {E.AUTHOR}"))
        v.addSpacing(8)
        nav_w = QWidget()
        nav_w.setObjectName("sideNav")
        self.nav_w = nav_w
        nv = UK.vbox(nav_w, (0, 0, 0, 0), 1)
        self.nav_ind = UM.NavIndicator(nav_w)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.Shape.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setWidget(nav_w)
        sa.viewport().setAutoFillBackground(False)
        self.nav = QButtonGroup(self)
        self.nav.setExclusive(True)
        self.nav_keys = []
        self.nav_caps = []  # [(заголовок групи, [ключі])] — для простого вигляду
        for cap, items in NAV:
            cl = UM.NavCap(self, tr(cap))
            nv.addWidget(cl)
            self.nav_caps.append((cl, [k for k, _, _ in items]))
            for key, ic, text in items:
                b = UM.NavItem(self, tr(text), ic)
                self.nav.addButton(b, len(self.nav_keys))
                self.nav_keys.append(key)
                nv.addWidget(b)
        nv.addStretch()
        v.addWidget(sa, 1)
        self.nav_fades = (UM.ScrollFade(sa, True), UM.ScrollFade(sa, False))
        sa.installEventFilter(self)
        self.nav_area = sa
        self.nav.idClicked.connect(lambda i: self.go(self.nav_keys[i]))
        v.addSpacing(6)
        kind, text = (("warn", tr("app.preview")) if E.DRY_RUN else
                      ("ok", tr("app.admin")) if ADMIN else ("bad", tr("app.no_admin")))
        v.addWidget(UM.StatusLine(self, kind, text))
        self.boost_dot = UM.StatusLine(self, "ok", tr("g.on"))
        v.addWidget(self.boost_dot)
        self.boost_dot.hide()
        v.addSpacing(4)
        self.upd_side = UM.RailButton(self, "download", "", accent=True)  # видно на кожній сторінці
        self.upd_side.clicked.connect(self.install_update)
        self.upd_side.hide()
        v.addWidget(self.upd_side)
        self.btn_theme = UM.RailButton(self, "moon", "")
        self.btn_theme.clicked.connect(lambda: self.toggle_theme(self.btn_theme))
        v.addWidget(self.btn_theme)
        self.btn_pin = UM.RailButton(self, "panel", "")
        self.btn_pin.clicked.connect(lambda: self.pin_rail(not self.rail_pinned))
        v.addWidget(self.btn_pin)
        self._rail_texts()
        self.rail_anim = UM.Anim(self, self._rail_step, 260, UM.OUT)
        self.rail_open = QTimer(self)
        self.rail_open.setSingleShot(True)
        self.rail_open.timeout.connect(lambda: self.rail_anim.to(1.0))
        self.rail_close = QTimer(self)
        self.rail_close.setSingleShot(True)
        self.rail_close.timeout.connect(lambda: self.rail_anim.to(0.0) if not self.rail_pinned else None)
        side.installEventFilter(self)
        self._rail_step(1.0 if self.rail_pinned else 0.0)
        return side

    # ── бічне меню ──
    def _rail_texts(self):
        dark = UK.is_dark()
        self.btn_theme.icon_name = "sun" if dark else "moon"
        self.btn_theme.setText(tr("theme.to_light") if dark else tr("theme.to_dark"))
        self.btn_pin.flip = self.rail_pinned
        self.btn_pin.setText(tr("rail.unpin") if self.rail_pinned else tr("rail.pin"))
        self.btn_pin.update()
        self.btn_theme.update()

    def _rail_step(self, k: float):
        self.k = k
        w = int(UM.RAIL_MIN + (UM.RAIL_MAX - UM.RAIL_MIN) * k)
        self.side.setGeometry(0, 0, w, self.height())
        self.rail_space.setFixedWidth(UM.RAIL_MAX if self.rail_pinned else UM.RAIL_MIN)
        self.rail_shadow.k = 0.0 if self.rail_pinned else k
        self.rail_shadow.setGeometry(w, 0, 30, self.height())
        self.rail_shadow.setVisible(self.rail_shadow.k > 0.01)
        for cap, _keys in self.nav_caps:  # згорнуте меню: замість підписів груп — короткі риски, тож тісніше
            cap.setFixedHeight(int(14 + 10 * k))
        for wd in self.side.findChildren(QWidget):
            if isinstance(wd, (UM.NavItem, UM.NavCap, UM.Brand, UM.StatusLine, UM.RailButton)):
                wd.update()

    def pin_rail(self, on: bool):
        self.rail_pinned = bool(on)
        F.CFG["rail_pinned"] = self.rail_pinned
        self._rail_texts()
        self.rail_anim.to(1.0 if on else 0.0)
        st = self.pages.get("settings") if hasattr(self, "pages") else None
        if st is not None and hasattr(st, "sw_rail"):
            st.sw_rail.set_quiet(self.rail_pinned)

    def eventFilter(self, obj, ev):
        if obj is getattr(self, "nav_area", None) and ev.type() == ev.Type.Resize:
            for f in self.nav_fades:
                f.sync()
        if obj is getattr(self, "side", None) and not self.rail_pinned:
            t = ev.type()
            if t == ev.Type.Enter:
                self.rail_close.stop()
                if self.k < 1.0:
                    self.rail_open.start(110)
            elif t == ev.Type.Leave:
                self.rail_open.stop()
                self.rail_close.start(160)
        return super().eventFilter(obj, ev)

    def snap_indicator(self):
        b = self.nav.checkedButton()
        if b is not None and b.isVisible():
            self.nav_ind.move_to(b.geometry(), animate=self.nav_ind.anim.running)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "side"):
            self._rail_step(self.k)

    # ── тема ──
    def toggle_theme(self, origin_widget=None):
        new = "light" if UK.is_dark() else "dark"
        self.set_theme_pref(new, origin_widget)

    def set_theme_pref(self, pref: str, origin_widget=None):
        """pref: system | dark | light. Перемикання — з колом, що розходиться від кнопки."""
        F.CFG["theme"] = pref
        name = UK.resolve_theme(pref)
        origin = None
        if origin_widget is not None and origin_widget.isVisible():
            origin = origin_widget.mapTo(self, origin_widget.rect().center())
        if name != UK.THEME["name"]:
            UM.reveal_theme(self, name, origin)
        self._rail_texts()
        st = self.pages.get("settings")
        if st is not None and hasattr(st, "sync_theme"):
            st.sync_theme()

    def _system_scheme_changed(self, *_):
        if (F.CFG["theme"] or "system") == "system":
            self.set_theme_pref("system")

    def _on_theme(self, _name):
        self._rail_texts()  # сторінки й віджети з retheme() перефарбовує сам ui_kit.set_theme

    def set_motion(self, on: bool):
        F.CFG["motion"] = bool(on)
        UK.MOTION["on"] = bool(on)
        self.sync_snow()

    def set_snow(self, on: bool):
        F.CFG["snow"] = bool(on)
        self.sync_snow()

    def sync_snow(self):
        """7.5.2: сніг — лише взимку, з увімкненим перемикачем і «Плавними анімаціями»."""
        on = F.CFG["snow"] is not False and F.CFG["motion"] is not False and UM.snow_season()
        if on != self.snow.running:
            self.snow.set_on(on)

    def free_memory(self):
        """Швидка дія «Звільнити пам'ять»: сторінка «Пам'ять» і одразу звільнення."""
        self.go("memory")
        QTimer.singleShot(UK.dur(320) + 30, self.pages["memory"].start_clean)

    # Що сторінка має отримати від головного вікна, коли залізо вже визначене (_hw_ready). 6.14: сторінку, якої ще
    # немає, заради цього не будуємо — вона отримає те саме під час побудови (_make_page).
    HW_SYNC = (("optimize", lambda p, w: p.set_hw(w.hw)), ("laptop", lambda p, w: p.set_hw(w.hw)),
               ("tools", lambda p, w: p.set_hw(w.hw)),
               ("games", lambda p, w: p.set_hw(w.hw)), ("hwcenter", lambda p, w: p.set_hw(w.hw)),
               ("bench", lambda p, w: p.sync_mesa()), ("cleanup", lambda p, w: p.sync()),
               ("network", lambda p, w: p.sync()), ("library", lambda p, w: p.hw_ready()))

    def _make_page(self, key: str, cls):
        page = cls(self)
        self.stack.addWidget(styled(page, "page"))
        if key == "settings":
            page.set_hk_state(getattr(self, "hk_busy", []))
        if self.hw is not None:
            for k, sync in self.HW_SYNC:
                if k == key:
                    sync(page, self)
        return page

    # 6.14: фонова побудова сторінок починається, коли вікно вже з'явилося й відповідає, і йде з паузами:
    # раніше вона збігалася з появою вікна, і інтерфейс кілька секунд майже не реагував. Сторінка, до якої
    # звернулися раніше, як і досі, будується в момент звернення.
    BUILD_DELAY_MS = 1500
    BUILD_GAP_MS = 40
    BUILD_QUIET_S = 0.6  # після переходу між сторінками стільки не будуємо: побудова (до 0,3 с) рвала б анімацію

    def _build_pages(self):
        """По одній сторінці за раз: вікно з головною з'являється одразу, а не після створення всіх сторінок (6.9)."""
        key = self.pages.next_missing()
        if not key:
            return
        # 7.1.1: вікно в треї (автозапуск --tray) — сторінки не будуємо: ~15 сторінок і їхні конструктори (winget,
        # таймери) працювали б для вікна, якого ніхто не бачить. Продовжимо з showEvent; сторінку, до якої
        # звернеться трей чи фонова дія, Pages збудує на вимогу.
        if not self.isVisible():
            self._build_waiting = True
            return
        if self.stack.animating or time.monotonic() - getattr(self, "_last_nav", 0.0) < self.BUILD_QUIET_S:
            QTimer.singleShot(150, self._build_pages)  # іде перехід — сторінку збудуємо, коли він закінчиться
            return
        self.pages[key]
        QTimer.singleShot(self.BUILD_GAP_MS, self._build_pages)

    def go(self, key: str):
        if key in PAGE_ALIASES:  # 7.8: «Блок реклами» — сторінка «Мережа» на потрібній вкладці
            parent, tab = PAGE_ALIASES[key]
            self.go(parent)
            self.pages[parent].show_tab(tab)
            return
        self._last_nav = time.monotonic()
        # 7.6: сторінки інструментів у меню не мають свого пункту — підсвічуємо «Інструменти»
        idx = self.nav_keys.index(key if key in self.nav_keys else "tools")
        self.stack.setCurrentWidget(self.pages[key])
        self._sync_back(key)
        btn = self.nav.button(idx)
        btn.setChecked(True)
        if btn.isVisible():
            self.nav_ind.move_to(btn.geometry())
        page = self.pages[key]
        if hasattr(page, "on_show"):
            page.on_show()
        if key == "backup":
            page.reload()

    def _sync_back(self, key: str) -> None:
        """7.6: «←» у шапці сторінки — лише коли сторінку відкрито з «Інструментів»."""
        from PyQt6.QtWidgets import QPushButton as _B
        for b in self.pages[key].findChildren(_B, "pageBack"):
            if not b.property("wired"):
                b.setProperty("wired", True)
                b.clicked.connect(lambda: self.go("tools"))
            b.setVisible(key in TOOL_PAGES)
        if key in TOOL_PAGES and key != "hwcenter":  # 7.8: вкладки злитої плитки (Hardware Center веде їх сам)
            for h in self.pages[key].findChildren(QWidget, "pageHeader"):
                sync_tabs(self, h, ("page", key))

    # ── трей ──
    def _tray(self):
        self.tray = QSystemTrayIcon(QIcon(logo_pixmap(32)), self)
        self.tray.setToolTip(E.APP_TITLE)
        m = QMenu()
        m.addAction(tr("tray.open")).triggered.connect(self.show_window)
        self.tray_boost = m.addAction(tr("g.btn_on"))
        self.tray_boost.triggered.connect(self.toggle_booster)
        self.tray_eco = m.addAction(tr("eco.btn_off") if F.eco_active() else tr("eco.btn_on"))
        self.tray_eco.triggered.connect(lambda: self.set_eco(not F.eco_active()))
        m.addAction(tr("tray.clean_ram")).triggered.connect(
            lambda: self.run_action(E.ACTION_BY_ID["fu_memory"], None))
        self.tray_ab = m.addAction(tr("ab.tray_pause"))
        self.tray_ab.triggered.connect(lambda: self.pages["adblock"]._pause(300))
        self.tray_ab.setVisible(AB.Backend(F.CFG).mode == "filter")
        m.addSeparator()
        m.addAction(tr("tray.quit")).triggered.connect(self.quit_app)
        self.tray_menu = m
        self.tray.setContextMenu(m)
        self.tray.messageClicked.connect(self.show_window)
        self.tray.activated.connect(lambda reason: self.show_window()
                                    if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()
        self._taskbar = self._taskbar_hwnd()
        if self.start_hidden:
            # 7.4: автозапуск (--tray) іде ще до того, як панель задач готова приймати значки: Shell_NotifyIcon
            # тоді мовчки не додає значок, а TaskbarCreated від Провідника до процесу адміністратора не доходить
            # (UIPI) — OptimaX працює, але відкрити його нема з чого. Тому кілька разів додаємо значок заново.
            for ms in (5000, 20000, 60000):
                QTimer.singleShot(ms, self._tray_readd)

    @staticmethod
    def _taskbar_hwnd() -> int:
        if not E.IS_WIN:
            return 0
        try:
            return int(ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None) or 0)
        except (AttributeError, OSError):
            return 0

    def _tray_watch(self) -> None:
        """7.4: панель задач з'явилась чи Провідник перезапустився (інше вікно Shell_TrayWnd) — значок у треї
        додаємо заново: повідомлення TaskbarCreated процес адміністратора може й не отримати."""
        h = self._taskbar_hwnd()
        if h != self._taskbar:
            self._taskbar = h
            if h:
                QTimer.singleShot(1500, self._tray_readd)  # дати панелі задач добудуватись

    def _tray_readd(self) -> None:
        if self.quitting or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray.hide()
        self.tray.show()

    def _start_ipc(self):
        if self.ipc is None:
            self.ipc = L.start_server(self.show_window, self.eco_command)

    PURGE_COOLDOWN_S = 300  # 7.3: не частіше
    GAME_LOAD_S = 120       # 7.3: перші 2 хвилини гри — завантаження: кеш її файлів не чіпаємо

    def _games_loading(self, games: list, procs) -> bool:
        """7.3: чи вантажиться зараз гра (перші GAME_LOAD_S після появи її процесу). Чистильник пам'яті раніше
        очищав standby кожні 4 с, поки вільної пам'яті мало, — а під час завантаження гри її мало завжди: кеш щойно
        прочитаних файлів гри зникав знову й знову, і всі ігри вантажились довше. Тепер — не частіше ніж раз на
        5 хвилин і не в перші 2 хвилини після запуску гри."""
        now = time.monotonic()
        names = self._game_names(games)
        running = {(n or "").lower() for _, n in procs()} & names
        seen = getattr(self, "_game_seen", {})
        seen = {n: seen.get(n, now) for n in running}  # коли кожну з запущених ігор побачили вперше
        self._game_seen = seen
        return any(now - t < self.GAME_LOAD_S for t in seen.values())

    def sync_prio_all(self, force: bool = False) -> None:
        """7.4: «Високий пріоритет усім іграм» — привести записи IFEO у відповідність до бібліотеки (нова гра в
        Steam — і їй теж; вимкнули — відкат усіх)."""
        if getattr(self, "_prio_all_busy", False):
            # 7.4: перемикач змінили, поки синхронізація ще писала записи, — після неї ще раз, з новим станом
            self._prio_all_again = bool(getattr(self, "_prio_all_again", None)) or force
            return
        names = self._game_names(F.CFG["games"] or [])
        add, drop = F.prio_all_state(names)
        if not (add or drop):
            if force and F.CFG["games_prio_all"]:
                self.toast(tr("g.prio_all.none"))
            return
        self._prio_all_busy = True

        def done(r):
            self._prio_all_busy = False
            again = getattr(self, "_prio_all_again", None)
            self._prio_all_again = None
            if isinstance(r, dict) and (r.get("added") or r.get("removed")) and not force:
                # примусова (з перемикача) показує свій підсумок у run_quick — без другого сповіщення
                self.toast(tr("g.prio_all.done", added=r.get("added", 0), removed=r.get("removed", 0)))
            if again is not None:
                self.sync_prio_all(force=again)
        self.run_quick(tr("g.opt.prio_all"), lambda log, p: F.sync_prio_all(names, log), silent=not force,
                       on_done=done)

    def _game_names(self, games: list) -> set:
        """7.3: усі відомі exe ігор — балансувальник не має приглушити саму гру. Раніше — лише «Мої ігри», тож гра,
        запущена з «Бібліотеки» чи знайдена в Steam / Epic, отримувала нижчий пріоритет на весь сеанс."""
        names = {ntpath.basename(g["path"]).lower() for g in games if g.get("path")}
        names |= {str(n).lower() for n in (self.lib_boost or {}).get("names") or ()}
        names |= {str(n).lower() for n in (F.CFG["game_exes"] or {}).get("names") or ()}
        try:
            names |= GP.library_exes()
        except Exception as e:  # бібліотека не прочиталася — лишаються інші джерела
            LOG.write(f"  balancer: {type(e).__name__}: {e}")
        return names

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if getattr(self, "_whats_new", ""):
            QTimer.singleShot(800, self.show_whats_new)

    def quit_app(self):
        self.quitting = True
        self.close()

    # ── сповіщення ──
    def toast(self, text: str, kind: str = "ok"):
        # 7.9 (аудит): згорнуте вікно Qt теж вважає видимим — повідомлення лишалося в ньому непоміченим
        if (not self.isVisible() or self.isMinimized()) and self.tray.isVisible():
            self.tray.showMessage(E.APP_TITLE, text, QSystemTrayIcon.MessageIcon.Information, 3000)
            return
        self._toast.show_msg(text, kind, QRectF(self.stack.geometry()))

    # ── фонові задачі ──
    def _busy(self) -> bool:
        """Чи виконується дія, з якою не варто починати фонову роботу. Опитування пристроїв «Звуку» йде щотакту: поки
        воно рахувалося, з увімкненим «Звуком» не працювали запис FPS, пошук нових ігор і перевірка карти P106."""
        return any(not getattr(w, "quiet", False) for w in list(self._workers))

    def run_quick(self, title: str, job, busy: QPushButton = None, on_done=None, ok_msg: str = None,
                  silent: bool = False, quiet: bool = False):
        """Коротка дія у фоні; журнал — у спільний лог, підсумок — спливаючим повідомленням."""
        if busy:
            # 7.9 (аудит): дві дії поспіль з однією кнопкою — друга запам'ятовувала вже «Виконується…», і підпис лишався
            # таким назавжди. Справжній підпис бере перша дія, повертає остання
            n = busy.property("ox_busy") or 0
            if not n:
                busy.setProperty("ox_text", busy.text())
            busy.setProperty("ox_busy", n + 1)
            busy.setEnabled(False)
            busy.setText(tr("btn.working"))
        w = Worker(job)
        w.quiet = quiet  # 7.9 (аудит): регулярне опитування — не «OptimaX зайнята» (_busy)
        w.log.connect(LOG.write)

        def finished(res):
            if busy:
                try:
                    left = busy.property("ox_busy") - 1
                    busy.setProperty("ox_busy", left)
                    if not left:
                        busy.setEnabled(True)
                        busy.setText(busy.property("ox_text"))
                except RuntimeError:
                    pass
            if on_done:
                on_done(res)
            if not silent:
                st, _n = UK.outcome(res, w.cancelled)
                if st == "error" or (st == "partial" and isinstance(res, dict) and not res.get("partial")
                                     and not res.get("ok")):
                    msg, kind = tr("toast.failed", what=title), "bad"  # нічого не вдалося
                elif st == "partial":
                    msg, kind = tr("toast.partial", what=title), "warn"
                elif st == "stopped":
                    msg, kind = tr("toast.stopped", what=title), "warn"
                else:
                    msg, kind = ok_msg or tr("toast.done", what=title), "ok"
                if E.DRY_RUN and kind == "ok":
                    msg += " " + tr("toast.preview")
                self.toast(msg, kind)
                self.refresh_all()

        def reap():
            w.wait()
            self._workers.discard(w)
        w.result.connect(finished)
        w.finished.connect(reap)
        self._workers.add(w)
        w.start()

    def detect(self):
        self.pages["home"].set_analyzing()

        def job(log, p):
            hw = H.detect_hw(cache=True)  # після першого запуску з моменту перезавантаження — без PowerShell
            return {"hw": hw, "an": H.analyze(hw), "checks": H.build_check(hw, F.CFG["games"]), "gpu_t": H.gpu_temp()}
        self.run_quick("hw", job, silent=True, on_done=self._hw_ready)

    def run_analysis(self):
        if not self.hw:
            self.detect()
            return
        self.pages["home"].set_analyzing()
        hw = self.hw
        self.run_quick("analysis", lambda log, p: {"hw": hw, "an": H.analyze(hw),
                                                    "checks": H.build_check(hw, F.CFG["games"]),
                                                    "gpu_t": H.gpu_temp()},
                       silent=True, on_done=self._hw_ready)

    def _hw_ready(self, res):
        if not isinstance(res, dict) or "hw" not in res:
            self.pages["home"].an_state.setText(tr("home.analysis_fail"))
            self.pages["home"].score_verdict.setText("—")  # 7.9 (аудит): інакше заголовок лишався «зачекайте»
            self.pages["home"].btn_an.setEnabled(True)
            return
        self.hw, self.analysis, self.checks = res["hw"], res["an"], res["checks"]
        F.note_hw(self.hw)  # 7.9: режиму гри — Ryzen / ноутбук без власного читання заліза
        self.pages["home"].set_analysis(self.hw, self.analysis, self.checks)
        self.pages["home"].set_gpu_temp(res.get("gpu_t"))
        for key, sync in self.HW_SYNC:  # лише вже збудовані; решта отримає залізо під час побудови
            if key in self.pages:
                sync(self.pages[key], self)
        self.refresh_nav()  # «Ноутбук» ховається на настільному ПК
        self.refresh_live()
        self._guard_tick()
        if not getattr(self, "_safety_checked", False):
            # 7.9: перевірка після змін (запис Rescue.cmd і журнал подій через PowerShell) — раз на запуск, а не після
            # кожного «Оновити аналіз»; після нових змін її запускає саме застосування
            self._safety_checked = True
            self.safety_check(prompt=self.crash_prompt)
        if not getattr(self, "_mem_asked", False) and F.CFG["mem_check"] and SM.mem_due(self.hw):
            self._mem_asked = True  # 7.10: увімкнули XMP чи додали планку — замір «після», раз на запуск
            QTimer.singleShot(3000, lambda: None if self.quitting else SM.mem_resume(self))
        if not getattr(self, "_crash_scanned", False):  # 7.8 (аудит): раз на запуск, а не після кожного аналізу
            self._crash_scanned = True
            QTimer.singleShot(6000, self.crash_scan)
        try:  # 7.4.1: прив'язка переривань до процесора, якого вже немає (у BIOS вимкнули ядра чи SMT)
            stale = H.irq_stale()
        except Exception as e:  # noqa: BLE001 — перевірка необов'язкова, але помилку видно в журналі
            LOG.write(tr("e.err", err=e))
            stale = []
        if stale:
            self.toast(tr("irq.stale_toast", n=len(stale)), kind="warn")
        self._auto_gpu_pref()
        if AB.Backend(F.CFG).mode == "filter":  # після оновлення програми чи збою фільтр має знову працювати
            self.run_quick("adblock", lambda log, p: AB.Backend(F.CFG).ensure_running(log), silent=True)
        elif AB.dns_pending():  # 7.9 (аудит): фільтр вимкнено, а DNS повернуто не всім адаптерам
            self.run_quick("adblock", lambda log, p: AB.Backend(F.CFG).restore_pending(log), silent=True)
        if F.CFG["first_run"]:
            F.CFG["first_run"] = False
            self.collect_metrics(snapshot=True, quiet=True)
        else:
            self.collect_metrics(quiet=True)
        if getattr(self, "_ob_dlg", None) is not None:  # 7.8: знайомство відкрите — мета наперед за залізом
            self._ob_dlg.set_hw(self.hw)
        if self._ob_start:  # 7.8: у знайомстві натиснули «Показати, що покращити», поки аналіз ще йшов
            self._ob_start = False
            QTimer.singleShot(300, self.quick_optimize)

    def _auto_gpu_pref(self):
        """7.5.3: ноутбук із двома відеокартами — OptimaX сама просить у Windows «Високу продуктивність» для себе
        (через журнал, відкочується в «Резервних копіях»), щоб GPU-тест і оверлей працювали на дискретній карті."""
        import gpuselect as GS
        if not ADMIN:
            return
        gpu = GS.auto_pref(self.hw, F.CFG["auto_gpu_pref"] or "")
        if not gpu:
            return
        F.CFG["auto_gpu_pref"] = GS.exe_path()  # раз для цього exe: відкотили — вдруге не виставляємо
        t = GS.pref_tweak()

        def done(res):
            ok = isinstance(res, dict) and res.get("ok") and not res.get("fail") and not res.get("partial")
            self.toast(tr("gs.auto_on", gpu=gpu) if ok else tr("gs.auto_fail"), kind="ok" if ok else "warn")
        self.run_quick("gpu-pref", lambda log, p: E.apply_tweaks([t], log, header=False), silent=True, on_done=done)

    def refresh_live(self):
        """6.14: фоном прочитати справжній стан (мережеві адаптери, живлення, задачі, програми) і показати
        «вже застосовано» й там, де зміну зробили вручну. Лише якщо знімок застарів і ще не читається."""
        if E.LIVE is not None or getattr(self, "_live_busy", False):
            return
        self._live_busy = True

        def done(_r):
            self._live_busy = False
            for key, method in (("optimize", "refresh"), ("laptop", "sync"), ("cleanup", "sync")):
                page = self.pages.built(key)
                if page is not None:
                    getattr(page, method)()
        self.run_quick("live", lambda log, p: E.refresh_live_state(), silent=True, on_done=done)

    def collect_metrics(self, snapshot: bool = False, quiet: bool = False):
        def job(log, p):
            items = F.startup_items()
            return H.collect_metrics(sum(1 for i in items if i["enabled"]))

        def done(m):
            if not isinstance(m, dict) or m.get("error"):
                return
            if snapshot or not F.CFG["snapshot"]:
                F.CFG["snapshot"] = m
            self.pages["home"].set_metrics(m)
            if not quiet:
                self.toast(tr("ba.updated"))
        self.run_quick("metrics", job, silent=True, on_done=done)

    def refresh_all(self):
        # лише збудовані сторінки: нова сторінка й так читає поточний стан під час побудови
        for key, method in (("optimize", "refresh"), ("backup", "reload"), ("laptop", "sync"), ("cleanup", "sync"),
                            ("network", "sync")):
            if key in self.pages:
                getattr(self.pages[key], method)()
        self.refresh_live()
        self.update_booster_ui()
        self.guard_refresh()
        self.tray_ab.setVisible(AB.Backend(F.CFG).mode == "filter")

    def _background_tick(self):
        E.sync_timezone()  # 7.9: дешево (два виклики Windows), доки пояс не змінився
        if self.quitting:  # 7.8 (аудит): програма закривається — нових дій не починаємо
            return
        self._ticks += 1
        self._tray_watch()
        self._sound_devices()
        err = F.CFG.take_save_error()  # 6.14: налаштування не записуються (диск повний, немає доступу)
        if err:
            LOG.write(f"  settings.json: {err}")
            self.toast(tr("cfg.save_fail"), "bad")
        try:  # відеокарта: зміну частоти/напруги пережили без збою; запис журналу відкотили — карта вже заводська
            GT.confirm_stable(F.CFG)
            if GT.sync_with_journal(F.CFG):
                GT.SESSION.stop_fans()
                if self.pages.built("hwcenter"):
                    self.pages["hwcenter"].gpu_tune_sync()
        except Exception as e:
            LOG.write(f"  gpu: {type(e).__name__}: {e}")
        if self._ticks % 15 == 0 and F.BOOSTER.left_due():
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.retry_left(log), silent=True)
        try:
            self._flip_tick()
        except Exception as e:
            LOG.write(f"  flip: {type(e).__name__}: {e}")
        names = None
        snap = {}

        def procs():  # 7.2: один знімок процесів на такт — для бібліотеки, режиму гри й профілів ігор
            if "p" not in snap:
                snap["p"] = E.processes()
            return snap["p"]
        if self._ticks % 3 == 0:  # бібліотека: сесії ігор, режим гри від запуску, FPS
            names = {(n or "").lower() for _, n in procs()}
            try:
                self._library_tick(names)
            except Exception as e:  # облік ігор не повинен зупиняти решту фонових перевірок
                LOG.write(f"  library: {type(e).__name__}: {e}")
        if self._ticks % 5 == 0:  # «Чому зависає?»: чи не зловив ловець новий фриз
            try:
                self._freeze_tick()
            except Exception as e:
                LOG.write(f"  freeze: {type(e).__name__}: {e}")
        # автоматичний режим гри
        if F.CFG["booster"].get("auto"):
            names = names if names is not None else {(n or "").lower() for _, n in procs()}
            mine = {ntpath.basename(g["path"]).lower(): g["path"] for g in F.CFG["games"] or [] if g.get("boost")}
            found = {}
            if F.CFG["booster"].get("found"):  # Game Booster 2.0: і ігри, знайдені в Steam / Epic / GOG / Ubisoft
                found = {n: n for n in (F.CFG["game_exes"] or {}).get("names") or []}
            wanted = {**found, **mine}
            running = sorted(names & set(wanted))
            # 7.5.1: користувач сам вимкнув режим гри, поки гра працює, — не вмикаємо його знову, доки ці ігри не закриють
            declined = getattr(self, "_boost_declined", set())
            if declined:
                declined &= set(running)
                self._boost_declined = declined
            game_on = bool(running) and not (set(running) <= declined)
            self._boost_running = running
            if game_on and not F.BOOSTER.active:
                self.auto_boost = True
                game = wanted[running[0]] if running[0] in mine else None
                self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.start(log, game=game, auto=True), silent=True,
                               on_done=lambda r: (self.update_booster_ui(), self._boost_toast(r, "g.auto_on")))
            elif (not game_on and F.BOOSTER.active and self.auto_boost and not self.lib_boost
                  and not GP.MANAGER.holds_booster()):
                self._auto_stop()
        # 7.4: нові ігри в бібліотеці — раз на ~5 хв; і вимкненому, поки в журналі ще є його записи (вимкнули
        # посеред першої синхронізації, налаштування скинулися) — щоб їх прибрати
        if (F.CFG["games_prio_all"] or F.prio_all_applied()) and self._ticks % 75 == 10:
            self.sync_prio_all()
        # 7.3: відкладені важкі дії режиму гри — коли гра вже завантажилась
        if F.BOOSTER.active and F.BOOSTER.deferred_due() and not getattr(self, "_boost_deferring", False):
            self._boost_deferring = True
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.finish_deferred(log), silent=True,
                           on_done=lambda _r: setattr(self, "_boost_deferring", False))
        if F.BOOSTER.prio_due(procs):
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.prio_late(log), silent=True)
        if F.BOOSTER.active and F.BOOSTER.plan_again_due() and not getattr(self, "_boost_deferring", False):
            self._boost_deferring = True
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.plan_again(log), silent=True,
                           on_done=lambda _r: setattr(self, "_boost_deferring", False))
        # 7.8: служби Windows Update, які Windows знову запустила посеред гри (раз на 2 хв, лише ctypes)
        if F.BOOSTER.active and F.BOOSTER.wu_due() and not getattr(self, "_wu_busy", False):
            self._wu_busy = True
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.wu_watch(log), silent=True,
                           on_done=lambda _r: setattr(self, "_wu_busy", False))
        # 7.9: фонові програми, що з'явилися посеред гри, — теж тихіше (раз на хвилину, зі знімка цього такту)
        if (F.BOOSTER.active and self.tracker.active and not getattr(self, "_bg_busy", False)
                and F.BOOSTER.bg_due(set(self.tracker.active), procs())):
            self._bg_busy = True
            exes = set(self.tracker.active)
            self.run_quick(tr("g.title"), lambda log, p: F.BOOSTER.bg_watch(exes, log), silent=True,
                           on_done=lambda _r: setattr(self, "_bg_busy", False))
        try:  # профілі ігор: гра з профілем запустилася чи закрилася
            self.gameprof_tick(procs=procs)
        except Exception as e:
            LOG.write(f"  gameprof: {type(e).__name__}: {e}")
        # фоновий чистильник пам'яті
        c = F.CFG["cleaner"]
        games = F.CFG["games"] or []
        if c.get("enabled"):
            info = H.memory_lists()
            loading = self._games_loading(games, procs)
            if (info["standby_mb"] >= c.get("standby_mb", 1024) and info["free_mb"] <= c.get("free_mb", 1024)
                    and not loading and time.monotonic() - getattr(self, "_purged_at", -1e9) >= self.PURGE_COOLDOWN_S):
                # 7.5.1: очищення кількох ГБ резервного списку триває до секунди — у фоні, щоб не смикався інтерфейс
                # і оверлей посеред гри
                self._purged_at = time.monotonic()
                mb = info["standby_mb"]

                def purged(r):
                    if r is True:
                        self.purges += 1
                        LOG.write(tr("mc.purged", mb=mb))
                self.run_quick(tr("mc.title"), lambda log, p: E.purge_standby(), silent=True, on_done=purged)
            if self.pages.built("memory"):
                self.pages["memory"].set_cleaner_status(info, self.purges)
        # ядра для ігор
        if self.hw and any(g.get("cores") for g in games):
            self.cores.tick(games, self.hw, LOG.write)
        # балансувальник фону: на час гри або (7.4) завжди — тоді лише коли процесора не вистачає. 7.3: усі відомі ігри
        # 7.9 (аудит): на процесорі до 4 потоків опитування всіх процесів посеред гри саме забирало кадри — там фон
        # приглушує лише «Тихіший фон» (раз, а не щотакту)
        game_bal = F.BOOSTER.active and F.CFG["booster"].get("balance") and not GSV.weak_cpu()
        if game_bal or F.CFG["booster"].get("balance_always"):
            self.balancer.tick(self._game_names(games), LOG.write, fg_pid=M.foreground_pid(), busy_only=not game_bal,
                               procs=procs())
        elif self.balancer.lowered:
            self.balancer.restore_all(LOG.write)
        # частота екрана від живлення
        if self.hw and self.hw.get("battery"):
            self.rfp.tick(F.CFG["refresh_power"], LOG.write)
        # 7.6: «Еко» від батареї — зникло світло, ПК працює від ДБЖ (Windows бачить його як батарею)
        if not self._eco_busy:
            want = self.eco_auto.tick(F.CFG)
            if want:
                self.set_eco(want == "eco", auto=True)
            elif F.CFG["eco_state"] and not F.eco_active() and not E.JOURNAL.op() and self._ticks % 15 == 7:
                # Еко відкотили на сторінці «Резервні копії» — повернути й ліміт відеокарти та частоту екрана
                self._eco_busy = True
                self.run_quick("eco", lambda log, p: ECO.startup(F.CFG, log), silent=True,
                               on_done=lambda _r: (setattr(self, "_eco_busy", False), self.update_eco_ui()))
        # майнінгова карта: нові ігри — на неї (раз на 15 хвилин, якщо ввімкнено). Лише коли нічого іншого не
        # працює: оптимізація, відкат чи розумна оптимізація пишуть той самий журнал відкату
        if (self.hw and MG.active(self.hw) and MG.auto_due(F.CFG) and not self._busy() and not MG.busy()
                and QApplication.activeModalWidget() is None and not E.JOURNAL.op() and not self._game_now(procs)):
            MG.mark_scan(F.CFG)
            hw = self.hw
            card = self.pages["games"].mining

            def job(log, p):
                games = MG.discover()
                fresh = MG.new_games(games)
                res = MG.assign(log, hw, games)
                if not res.get("busy"):
                    res["pick"] = MG.autopick_all(log, hw, games)
                    res.update(list=games, scanned=True, fresh=[g["name"] for g in fresh])
                LB.refresh(games)
                return res

            def done(r):
                if card:
                    card._listed(r)
                fresh = (r or {}).get("fresh") if isinstance(r, dict) else None
                if fresh:
                    self.toast(tr("mg.new_games", n=len(fresh), names=", ".join(fresh[:3])))
            self.run_quick(tr("mg.title", gpu=MG.model(hw)), job, silent=True, on_done=done)
        elif (F.CFG["booster"].get("found") and F.game_exes_due() and not self._busy()
              and QApplication.activeModalWidget() is None and not self._game_now(procs)):
            F.mark_game_exes()
            self.run_quick("games", lambda log, p: LB.refresh(), silent=True)
        # майнінгова карта: на якій карті насправді малює запущена гра (раз за запуск гри, через 40 с після старту)
        if self.hw and MG.active(self.hw) and (F.CFG["mining"] or {}).get("check", True):
            self._render_watch(names)

    def _hz_check(self):
        """7.8: гра запустилась — чи не працює основний екран (чи екран гри) на нижчій частоті, ніж може. Лише ctypes,
        у фоні; про той самий екран — не частіше разу на добу."""
        if getattr(self, "_hz_busy", False):
            return
        self._hz_busy = True
        warned = dict(F.CFG["hz_warned"] or {})

        def job(log, p):
            import display as D
            return D.low_rate(not PW.on_ac(), warned, game_device=D.foreground_device())

        def done(r):
            self._hz_busy = False
            if not isinstance(r, list) or not r:
                return
            import display as D
            w = {k: v for k, v in (F.CFG["hz_warned"] or {}).items() if D.valid_device(k)}
            for d in r[:2]:
                w[d["key"]] = int(time.time())
                msg = tr("v78g.hz_low", name=d["label"], cur=d["cur"], max=d["max"])
                LOG.write("  " + msg)
                self.toast(msg, "warn")
            F.CFG["hz_warned"] = w
        self.run_quick("display", job, silent=True, on_done=done)

    def _mouse_battery(self, again: bool = False):
        """7.10: гра запустилась чи закрилась — чи не сідає бездротова миша. На старті — не частіше разу на 6 годин;
        після гри (again) — ще раз: саме тоді є час поставити її на зарядку."""
        now = time.time()
        if getattr(self, "_bat_busy", False) or not again and now - getattr(self, "_bat_told", 0) < 6 * 3600:
            return
        self._bat_busy = True

        def done(r):
            self._bat_busy = False
            if isinstance(r, list) and r:
                self._bat_told = now
                text = tr("mouse.low_after" if again else "mouse.low", name=r[0][0], n=r[0][1])
                if not self.isActiveWindow() and self.tray.isVisible():  # на передньому плані гра, а не OptimaX
                    self.tray.showMessage(E.APP_TITLE, text, QSystemTrayIcon.MessageIcon.Warning, 5000)
                else:
                    self.toast(text, "warn")

        def job(_log, _p):
            import mice as MC
            return MC.low_batteries()
        self.run_quick("mouse", job, silent=True, on_done=done)

    def gameprof_tick(self, force: bool = False, procs=None):
        """Профілі ігор: дешева перевірка в потоці інтерфейсу, зміни — у фоні й лише тоді, коли щось змінилося.
        procs — знімок процесів цього такту (список або функція, що його дає)."""
        if self.quitting:
            return
        if self._gp_busy or not GP.MANAGER.ready or not (force or GP.MANAGER.needs_sync(procs)):
            return
        self._gp_busy = True

        def done(r):
            self._gp_busy = False
            if not isinstance(r, dict):
                return
            for name in r.get("started") or []:
                self.toast(tr("gprof.toast_fail" if r.get("fail") else "gprof.toast_on", game=name),
                           "warn" if r.get("fail") else "ok")
            for name in r.get("ended") or []:
                self.toast(tr("gprof.toast_off", game=name))
            if r.get("started") or r.get("ended"):
                self.update_booster_ui()
                lib = self.pages.built("library")  # 7.9 (аудит): get() будував сторінку посеред запуску гри
                if lib and lib.isVisible():
                    lib.on_show()
        self.run_quick(tr("gprof.title_short"), lambda log, p: GP.MANAGER.sync(log), silent=True, on_done=done)

    def open_fps_test(self, g: dict):
        """Тест FPS «до/після» для гри з «Бібліотеки» (розділ «Діагностика»)."""
        self.go("diagnose")
        if g.get("main"):
            self.pages["diagnose"]._set_game(g["main"])

    def _render_watch(self, names=None):
        card = self.pages["games"].mining
        games = card.games if card else []
        if not games or self._busy() or MG.busy():
            return
        names = names if names is not None else F.running_game_names()
        now = time.time()
        seen = self._render_seen
        for n in list(seen):
            if n not in names:
                seen.pop(n, None)  # гру закрили — наступний запуск перевіримо знову
        g = next((g for g in games for x in g["exes"] if ntpath.basename(x["path"]).lower() in names
                  and (x["api"] != "other" or x is MG.main_exe(g))), None)
        if not g:
            return
        exe = next(ntpath.basename(x["path"]).lower() for x in g["exes"] if ntpath.basename(x["path"]).lower() in names)
        first = seen.setdefault(exe, now)
        if first is None or now - first < 40:
            return
        seen[exe] = None  # перевірено в цьому запуску гри
        hw = self.hw
        exes = {ntpath.basename(x["path"]) for x in g["exes"]}

        def job(log, p):
            import gpuinfo as GI
            pr = GI.probe(quiet=True)  # 7.8 (аудит): гра вже йде — без нового процесу перевірки DirectX
            if pr is None:
                return {}
            s = GI.summary(pr)
            res = GI.check(exes, s.get("luid") or "", 5, game_dir=g["dir"],
                           display_vendor=s.get("display_vendor") or "")
            if res.get("verdict") in ("mining", "igpu", "warp"):
                MG.record_check(g, res)
                # 7.9: режим підбирає OptimaX, і є що спробувати далі
                res["next"] = MG.profile(g).get("by") == "auto" and MG.pick(g)["mode"] != MG.current_mode(g)
            return res

        def done(res):
            if not isinstance(res, dict):
                return
            if card:
                card.refresh_rows()
            if res.get("verdict") in ("igpu", "warp"):
                key = "gr.auto_next" if res.get("next") else "gr.auto_igpu"
                self.toast(tr(key, game=g["name"], gpu=MG.model(hw)), "warn")
        self.run_quick("render", job, silent=True, on_done=done)

    # ── дії ──
    def toggle_booster(self):
        if F.BOOSTER.active:
            if self.auto_boost:  # 7.5.1: вимкнули вручну режим, що ввімкнувся сам, — запам'ятати, для яких ігор
                self._boost_declined = set(getattr(self, "_boost_running", ()) or ())
            self.auto_boost = False
            job, msg = (lambda log, p: F.BOOSTER.stop(log)), tr("g.stopped")
        else:
            job, msg = (lambda log, p: F.BOOSTER.start(log)), tr("g.started")
        self.run_quick(tr("g.title"), job, ok_msg=msg, on_done=lambda _r: self.update_booster_ui())

    # ── «Еко» / «Продуктивність» (7.6) ──
    def set_eco(self, on: bool, auto: bool = False):
        if self._eco_busy or on == F.eco_active():
            self.update_eco_ui()
            return
        self._eco_busy = True
        self.update_eco_ui()
        job = (lambda log, p: ECO.enable(F.CFG, log, auto=auto)) if on else (lambda log, p: ECO.disable(F.CFG, log))

        def done(_r):
            self._eco_busy = False
            self.update_eco_ui()
        ok = (tr("eco.auto_started") if auto else tr("eco.started")) if on else tr("eco.stopped")
        self.run_quick(tr("eco.title"), job, ok_msg=ok, on_done=done)

    def eco_command(self, name: str):
        """Друга копія (ярлик «Еко» / «Продуктивність», задача планувальника) — перемкнути, вікно не показувати."""
        if name in ECO.PROFILES:
            self.set_eco(name == "eco")

    def update_eco_ui(self):
        on = F.eco_active()
        self.tray_eco.setText(tr("eco.btn_off") if on else tr("eco.btn_on"))
        if self.pages.built("eco"):
            self.pages["eco"].sync()

    def update_booster_ui(self):
        on = F.BOOSTER.active
        if self.pages.built("games"):
            self.pages["games"].update_state()
        self.pages["home"].update_booster()
        self.tray_boost.setText(tr("g.btn_off") if on else tr("g.btn_on"))
        self.boost_dot.setVisible(on)

    def toggle_tweak(self, row, on: bool):
        t = row.t
        row.setEnabled(False)
        hw = self.hw or {}
        job = (lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw)) if on else \
            (lambda log, p: E.undo_or_default(t, log))

        def done(_r):
            try:
                row.setEnabled(True)
            except RuntimeError:
                pass
        self.run_quick(t.title, job, on_done=done, ok_msg=tr("toast.on" if on else "toast.off", what=t.title))

    def run_action(self, a, busy, on_done=None):
        hw = self.hw or {}
        self.run_quick(a.title, lambda log, p: E.run_action(a, log, hw), busy=busy, on_done=on_done)

    def run_tweak_once(self, t, busy, on_done=None):
        hw = self.hw or {}
        self.run_quick(t.title, lambda log, p: E.apply_tweaks([t], log, header=False, hw=hw), busy=busy,
                       on_done=on_done)

    def _fixed(self, res):
        # 7.9 (аудит): повторний аналіз — коли зміна вже завершилась і справді щось зробила
        if isinstance(res, dict) and (res.get("ok") or res.get("partial")):
            self.run_analysis()

    def do_fix(self, kind: str, val: str, btn=None):
        if kind == "tweak":
            t = E.BY_ID[val]
            if Ask.ask(self, t.title, t.desc, tr("btn.apply")):
                self.run_tweak_once(t, btn, on_done=self._fixed)
        elif kind == "action":
            self.run_action(E.ACTION_BY_ID[val], btn, on_done=self._fixed)
        elif kind == "url":
            # 7.3: знахідка могла прийти з settings.json — лише https і лише обробником користувача
            if str(val).lower().startswith("https://"):
                SF.open_external(val)
        elif kind == "settings":
            if not str(val).lower().startswith("ms-settings:"):  # не шлях і не програма з settings.json
                return
            if E.IS_WIN:
                SF.open_external(val)
            else:
                self.toast(tr("toast.preview_only"), "warn")
        elif kind == "page":
            self.go(val)
        elif kind == "hint":
            Ask.info(self, tr(f"hint.{val}.t"), tr(f"hint.{val}.d", model=MG.model(self.hw or {})))
        elif kind == "mining":  # «Чому лагає?»: гра малює не на майнінговій карті — до її рядка й вибору режиму
            self.go("games")
            card = self.pages["games"].mining
            row = card.find_row(val) if card else None
            if row:
                card.mode_menu(row)
            else:
                Ask.info(self, tr("hint.mining.t"), tr("gr.not_listed", exe=val or "?"))
        elif kind == "booster":
            b = F.CFG["booster"]
            b[val] = True
            F.CFG["booster"] = b
            self.pages["games"].opt_sw[val].set_quiet(True)
            self.toast(tr("g.opt_enabled", opt=tr(f"g.opt.{val}")))

    def open_wizard(self):
        self.go("optimize")
        self.pages["optimize"].set_mode(1)

    def open_expert(self):
        self.go("optimize")
        self.pages["optimize"].set_mode(2)

    def open_profile(self, key: str):
        self.go("optimize")
        self.pages["optimize"].open_profile(key)

    def start_apply(self, ids, restore_point: bool, sfc: bool, trial: bool = False, smart: bool = False):
        if not ids:
            return
        if smart:
            self.start_smart(ids, restore_point)
            return
        hw = self.hw or {}
        need_snapshot = not F.CFG["snapshot"]
        before = set(E.JOURNAL.data["applied"])

        def job(log, prog):
            if need_snapshot:
                items = F.startup_items()
                F.CFG["snapshot"] = H.collect_metrics(sum(1 for i in items if i["enabled"]))
            res = E.run_selected(ids, log, prog, sfc, hw=hw, restore_point=restore_point and not self.restore_done)
            RS.record_batch(before, "apply", log)
            if trial:
                old = (F.CFG["trial"] or {}).get("ids", [])
                new = [i for i in ids if E.JOURNAL.has(i) and i not in before]
                G.start_trial(list(dict.fromkeys(old + new)), log)
            return res
        dlg = RunDialog(self, tr("rv.run_title"), job)
        dlg.exec()
        if dlg.res.get("restore_point"):  # аудит 7.9: лише справді створена; інакше спробуємо перед наступними змінами
            self.restore_done = True
        self.refresh_all()
        self.run_analysis()
        self.go("home")

    # ── пробний режим ──
    def ask_trial(self):
        st = G.trial_state()
        if not st or st[0] != "decide":
            return
        self.show_window()
        dlg = Ask(self, tr("trial.ask_t"), tr("trial.ask_d", n=len(st[1].get("ids", []))), tr("trial.keep"),
                  tr("trial.revert"), "good")
        QTimer.singleShot(120_000, dlg.reject)  # без відповіді — відкочуємо, як і обіцяли
        self.end_trial(dlg.exec() == Ask.DialogCode.Accepted)

    def end_trial(self, keep: bool):
        if keep:
            self.run_quick(tr("trial.title"), lambda log, p: G.end_trial(True, log), ok_msg=tr("trial.kept"),
                           on_done=lambda _r: self.guard_refresh())
            return
        RunDialog(self, tr("trial.revert"), lambda log, prog: G.end_trial(False, log, prog)).exec()
        self.refresh_all()

    # ── сторож налаштувань ──
    def _guard_tick(self):
        if G.load_maintenance():  # 7.9 (аудит): підсумок обслуговування за розкладом (окремий процес)
            self.guard_refresh()
            if self.pages.built("settings"):
                self.pages["settings"].sync_sched()
        if (F.CFG["guard"] or {}).get("enabled", True) and E.JOURNAL.count() and G.due():
            self.guard_check()

    def guard_check(self, manual: bool = False, btn=None):
        def done(res):
            ids = res.get("reverted", []) if isinstance(res, dict) else []
            self.guard_refresh()
            if ids:
                self.toast(tr("guard.found", n=len(ids)), "warn")
            elif manual:
                self.toast(tr("guard.clean"))
        self.run_quick(tr("guard.title"), lambda log, p: G.run_check(log), busy=btn, silent=True, on_done=done)

    def guard_reapply(self):
        ids = [i for i in ((F.CFG["guard_state"] or {}).get("reverted") or []) if E.JOURNAL.has(i)]
        if not ids:
            return
        RunDialog(self, tr("guard.reapply"), lambda log, prog: G.reapply(ids, log, prog)).exec()
        self.refresh_all()

    def guard_forget(self):
        ids = [i for i in ((F.CFG["guard_state"] or {}).get("reverted") or []) if E.JOURNAL.has(i)]
        if not ids or not Ask.ask(self, tr("guard.forget_q", n=len(ids)), tr("guard.forget_d"), tr("guard.forget")):
            return
        n = G.forget(ids, LOG.write)
        self.toast(tr("guard.forgotten", n=n))
        self.guard_refresh()
        self.refresh_all()

    def guard_refresh(self):
        home = self.pages["home"]
        st = G.trial_state()
        rev = [i for i in ((F.CFG["guard_state"] or {}).get("reverted") or []) if E.JOURNAL.has(i)]
        cr = self.crash
        if cr and any(E.JOURNAL.has(i) for i in cr["ids"]):
            home.set_banner("crash", tr("rs.banner_t", when=time.strftime("%d.%m %H:%M", time.localtime(cr["ts"]))),
                            tr("rs.banner_d", what=RS.describe(cr["kinds"])),
                            (tr("rs.revert", n=len(cr["ids"])), self.rescue_revert),
                            (tr("rs.not_us"), self.rescue_dismiss))
        elif self._interrupted_ids():
            undo = (self.interrupted.get("op") or {}).get("kind") == "undo"
            n = len(self._interrupted_ids())
            when = time.strftime("%d.%m %H:%M", time.localtime((self.interrupted.get("op") or {}).get("ts", 0)))
            home.set_banner("crash", tr("rec.undo_t" if undo else "rec.apply_t", when=when),
                            tr("rec.undo_d" if undo else "rec.apply_d", n=n),
                            (tr("rec.finish" if undo else "rec.revert", n=n), self.interrupted_revert),
                            (tr("rec.keep"), self.interrupted_dismiss))
        elif E.JOURNAL.problem == "lost":
            home.set_banner("guard", tr("rec.lost_t"), tr("rec.lost_d"),
                            (tr("rec.lost_check"), lambda: self.go("backup")), None)
        elif E.JOURNAL.unreadable:  # 7.5.1: журнал недоступний — «змін немає» було б неправдою
            home.set_banner("guard", tr("rec.locked_t"), tr("rec.locked_d"), None, None)
        elif st:
            n = len(st[1].get("ids", []))
            home.set_banner("trial", tr("trial.title"), tr(f"trial.{st[0]}", n=n),
                            (tr("trial.keep"), lambda: self.end_trial(True)),
                            (tr("trial.revert"), lambda: self.end_trial(False)))
        elif rev and G.looks_like_restore(rev):  # відновлення системи: спершу пропонуємо забути, а не застосувати
            home.set_banner("guard", tr("guard.restore_t", n=len(rev)), tr("guard.restore_d"),
                            (tr("guard.forget"), self.guard_forget), (tr("guard.reapply"), self.guard_reapply))
        elif rev:
            home.set_banner("guard", tr("guard.banner_t", n=len(rev)), tr("guard.banner_d"),
                            (tr("guard.reapply"), self.guard_reapply), (tr("guard.details"), lambda: self.go("backup")))
        elif self.update_info and not U.snoozed(F.CFG["updates"], self.update_info["version"]):
            home.set_banner("update", tr("upd.banner_t", v=U.shown(self.update_info["version"])), tr("upd.banner_d"),
                            (tr("upd.install"), self.install_update), (tr("upd.later"), self.skip_update))
        else:
            home.set_banner(None)
        self.upd_side.setVisible(bool(self.update_info))
        if self.update_info:
            self.upd_side.setText(tr("upd.side", v=U.shown(self.update_info["version"])))
        if self.pages.built("backup"):
            self.pages["backup"].reload_guard()

    # ── аварійний відкат ──
    def safety_check(self, prompt: bool = False, manual: bool = False, btn=None):
        def job(log, p):
            gone = RS.sync()  # що повернув OptimaX-Rescue.cmd, поки програма не працювала
            RS.write_rescue()
            return {"gone": gone, "crash": RS.check(force=manual)}

        def done(res):
            if not isinstance(res, dict):
                return
            if res.get("gone"):
                self.toast(tr("rs.synced", n=len(res["gone"])), "warn")
                self.refresh_all()
            self.crash = res.get("crash")
            self.guard_refresh()
            if self.pages.built("backup"):
                self.pages["backup"].sync_rescue()
            if self.crash and prompt:
                self.show_window()
                QTimer.singleShot(400, self.ask_crash)
            elif manual:
                self.toast(tr("rs.found") if self.crash else tr("rs.clean"), "warn" if self.crash else "ok")
        self.run_quick(tr("rs.title"), job, busy=btn, silent=True, on_done=done)

    # ── аварійне завершення самої OptimaX ──
    def _recovered(self, res):
        if not isinstance(res, dict):
            return
        if res.get("tweak"):
            self.toast(tr("rec.tweak_done", title=E.entry_title(res["tweak"])), "warn")
        if E.JOURNAL.problem == "restored":
            self.toast(tr("rec.restored"), "warn")
        elif F.CFG.problem:  # 6.14: settings.json був пошкоджений — не мовчимо про це
            self.toast(tr(f"cfg.{F.CFG.problem}"), "warn")
        self.interrupted = res if res.get("ids") else None
        self.guard_refresh()
        if res.get("tweak"):
            self.refresh_all()

    def _gpu_started(self, res):
        if not isinstance(res, dict):
            return
        if res.get("crashed"):
            self.toast(tr("gt.crashed_toast"), "warn")
        elif res.get("applied"):
            GT.startup_fans(F.CFG)
            self.toast(tr("gt.applied_toast"))
        if self.pages.built("hwcenter"):
            self.pages["hwcenter"].gpu_tune_sync()

    def _interrupted_ids(self) -> list:
        return [i for i in (self.interrupted or {}).get("ids") or [] if E.JOURNAL.has(i)]

    def interrupted_revert(self):
        ids = self._interrupted_ids()
        if ids:
            dlg = RunDialog(self, tr("rs.title"), lambda log, prog: E.undo_ids(ids, log, prog))
            dlg.exec()
            # 7.8 (аудит): зупинено чи частина не відкотилась — банер лишається, щоб повторити, а не зникав мовчки
            if getattr(dlg, "outcome", "ok") != "ok":
                self.refresh_all()
                return
        E.JOURNAL.end_op()
        self.interrupted = None
        self.refresh_all()

    def interrupted_dismiss(self):
        E.JOURNAL.end_op()
        self.interrupted = None
        self.guard_refresh()
        self.toast(tr("rec.kept"))

    def ask_crash(self):
        cr = self.crash
        if not cr:
            return
        text = tr("rs.ask_d", when=time.strftime("%d.%m.%Y %H:%M", time.localtime(cr["ts"])),
                  what=RS.describe(cr["kinds"]), n=len(cr["ids"]))
        if Ask.ask(self, tr("rs.ask_t"), text, tr("rs.revert", n=len(cr["ids"])), "danger"):
            self.rescue_revert()

    def rescue_revert(self):
        dlg = RunDialog(self, tr("rs.title"), lambda log, prog: RS.revert(log, prog))
        dlg.exec()
        if getattr(dlg, "outcome", "ok") == "ok":  # 7.8 (аудит): див. interrupted_revert
            self.crash = None
        self.refresh_all()

    def rescue_dismiss(self):
        # 7.1.1: RS.dismiss видаляє задачу «OptimaX Safety» (schtasks, до 20 с) — фоном, не в потоці інтерфейсу
        self.crash = None
        self.guard_refresh()
        self.run_quick("rescue", lambda log, p: RS.dismiss(), silent=True,
                       on_done=lambda _r: self.toast(tr("rs.dismissed")))

    # ── розумна оптимізація ──
    def start_smart(self, ids, restore_point: bool = True):
        s = SM.new_session(ids, "new", self.hw)
        if not (s.live or s.boot):
            self.toast(tr("sm.no_perf"), "warn")
            self.start_apply(ids, restore_point, False)
            return
        if not SM.first_things(self):  # 7.10: спершу те, що дає більше за всі зміни Windows
            return
        SM.SmartDialog(self, s, restore_point and not self.restore_done).exec()
        self.refresh_all()
        self.run_analysis()
        self.pages["bench"].smart.sync()

    def smart_audit(self):
        s = SM.new_session((), "audit", self.hw)
        if not s.live:
            self.toast(tr("sm.audit_none"), "warn")
            return
        if not Ask.ask(self, tr("sm.audit_t"), tr("sm.audit_q", n=len(s.live)), tr("sm.audit_btn")):
            return
        SM.SmartDialog(self, s).exec()
        self.refresh_all()
        self.pages["bench"].smart.sync()

    def open_smart_plan(self):
        if not self.hw:  # 7.9 (аудит): без аналізу заліза ноутбук вважався б настільним ПК
            self.toast(tr("home.analyzing"), "warn")
            return
        key = (self.hw or {}).get("profile") or "M"
        self.open_profile(key)
        opt = self.pages["optimize"]
        opt.show_review(opt.expert.selected(), "expert")
        opt.review.sw_smart.set_quiet(True)
        opt.review.sw_trial.set_quiet(False)

    def resume_smart(self):
        d = F.CFG["smart"]
        if not d:
            # 7.1.1: schtasks /Delete (до 20 с) — фоном: під час запуску це блокувало вікно
            self.run_quick("smart", lambda log, p: SM.set_resume_task(False), silent=True)
            return
        try:
            s = SM.AB.Session.from_dict(d)
        except Exception:
            F.CFG["smart"] = None
            # 7.9 (аудит): і задачу — інакше OptimaX відкривалася б під час кожного входу у Windows
            self.run_quick("smart", lambda log, p: SM.set_resume_task(False), silent=True)
            return
        if (s.pending or {}).get("do") == "reboot" and G.boot_time() < s.ts:
            return  # ще не перезавантажувались
        self.show_window()
        if not Ask.ask(self, tr("sm.resume_t"), tr("sm.resume_q"), tr("sm.resume_btn")):
            F.CFG["smart"] = None
            missing = SM.to_restore(s)  # 7.5.1: тимчасово відкочені на час пошуку зміни — повернути, а не загубити
            hw = self.hw or {}

            def job(log, p):
                SM.set_resume_task(False)
                if missing:
                    return SM.restore(missing, log, p, hw)
            self.run_quick("smart", job, silent=not missing)  # 7.1.1: фоном
            return
        if (s.pending or {}).get("do") == "reboot":
            s.ok()
        SM.SmartDialog(self, s).exec()
        self.refresh_all()

    def share_result(self):
        SC.ShareDialog(self).exec()

    # ── оновлення ──
    def check_updates(self, auto: bool = False, btn=None, startup: bool = False):
        cfg = F.CFG["updates"] or {}
        if not U.enabled() or (auto and not cfg.get("auto", True)):
            return
        if (auto and not U.due(cfg)) or self._upd_busy:
            if startup:
                self.notify_update(startup=True)  # версію знайшли раніше, а перевіряти ще зарано
            return
        self._upd_busy = True
        chan = U.channel(cfg)

        def done(info):
            self._upd_busy = False
            if U.channel(F.CFG["updates"]) != chan:  # 7.2: канал змінили під час перевірки — результат уже не той
                self.check_updates(auto=auto, btn=btn, startup=startup)
                return
            c = dict(F.CFG["updates"] or {})
            now = int(time.time())
            c["last_try"] = now
            if isinstance(info, dict) and info.get("error") and not info.get("version"):
                F.CFG["updates"] = c  # невдала спроба: last_check не чіпаємо, повторимо за пів години
                if self.pages.built("settings"):
                    self.pages["settings"].sync_updates(failed=True)
                if not auto:
                    self.toast(tr("upd.fail"), "bad")
                elif startup:
                    self.notify_update(startup=True)
                return
            c["last_check"] = now
            c["latest"] = info if isinstance(info, dict) and info.get("version") else None
            F.CFG["updates"] = c
            self.update_info = c["latest"]
            if self.pages.built("settings"):
                self.pages["settings"].sync_updates()
            self.guard_refresh()
            if not auto:
                self.toast(tr("upd.found", v=U.shown(self.update_info["version"])) if self.update_info
                           else tr("upd.none"),
                           "warn" if self.update_info else "ok")
            else:
                self.notify_update(startup=startup)
        self.run_quick(tr("upd.title"), lambda log, p: U.check(log, chan), busy=btn, silent=True, on_done=done)

    def notify_update(self, startup: bool = False):
        """Спливаюче повідомлення про нову версію: під час запуску програми й один раз для кожної нової версії."""
        info = self.update_info
        c = dict(F.CFG["updates"] or {})
        if not info or U.snoozed(c, info["version"]) or (not startup and c.get("notified") == info["version"]):
            return
        c["notified"] = info["version"]
        F.CFG["updates"] = c
        if self.isVisible():
            self.toast(tr("upd.banner_t", v=U.shown(info["version"])), "warn")
        elif self.tray.isVisible():
            self.tray.showMessage(E.APP_TITLE, tr("upd.banner_t", v=U.shown(info["version"])) + "\n" + tr("upd.tray_d"),
                                  QSystemTrayIcon.MessageIcon.Information, 10000)

    def install_update(self):
        info = self.update_info
        if not info:
            return
        # 6.17: дані з кешу (settings.json) адреси файлу не мають — download_job бере реліз з GitHub заново.
        # Сторінку в браузері відкриваємо лише тоді, коли свіжа перевірка не знайшла файлу для цього ПК.
        if not info.get("url") and info.get("kind") and E.IS_WIN:
            SF.open_external(U.release_page(info.get("page")))
            return
        new, cur = U.shown(info["version"]), U.shown(E.VERSION)
        text = tr("upd.ask_d", v=new, cur=cur) + ("\n\n" + tr("ch.ask_beta") if U.is_beta(info["version"]) else "")
        text += ("\n\n" + info["notes"]) if info.get("notes") else ""
        if not Ask.ask(self, tr("upd.ask_t", v=new), text, tr("upd.install")):
            return
        dlg = RunDialog(self, tr("upd.title"), lambda log, prog: U.download_job(info, log, prog))
        dlg.exec()
        path = dlg.res.get("path")
        kind = dlg.res.get("kind")
        # 7.9 (аудит): до запуску інсталятора — повернути режим гри й дочекатися дій: він чекає недовго, а вікно,
        # яке після нього щось питає чи чекає «Закрити», лишало OptimaX не оновленою й не запущеною
        ready = bool(path) and info.get("kind", "setup") == "setup"
        stopped = self._quiet_for_update() if ready else []
        if stopped is None:
            self.toast(tr("upd.cancelled"), "warn")
            return
        launched = U.launch(path, info.get("kind", "setup"))
        if ready and not (launched and info.get("kind") == "setup"):
            self._resume_after_update(stopped)
        if launched and info.get("kind") == "setup":
            self.quit_app()  # інсталятор замінить файли й запустить нову версію
        elif not E.IS_WIN or E.DRY_RUN:
            self.toast(tr("toast.preview_only"), "warn")
        elif kind == "cancelled" or dlg.worker.cancelled:
            self.toast(tr("upd.cancelled"), "warn")  # 6.14: зупинка — не «файл не пройшов перевірку»
        elif kind == "network" and not U.LAST_ERROR:
            if Ask.ask(self, tr("upd.net_fail_t"), tr("upd.net_fail_d", why=dlg.res.get("error") or "?"),
                       tr("fps.open_page")):
                SF.open_external(info.get("page") or "")
        elif dlg.res.get("error") or U.LAST_ERROR:
            # файл не пройшов перевірку (сума, підпис) — не запускаємо, пропонуємо сторінку релізу
            why = U.LAST_ERROR or dlg.res.get("error")
            if Ask.ask(self, tr("vf.fail_t"), tr("vf.fail_d", why=why), tr("fps.open_page")):
                SF.open_external(info.get("page") or "")

    def _run_auto(self, title: str, job, always: bool = False) -> RunDialog:
        """Вікно ходу, яке закривається саме: після успіху, а з always — і після збою."""
        dlg = RunDialog(self, title, job)
        auto = QTimer(dlg)
        auto.timeout.connect(lambda: dlg.finished_ok and (always or dlg.outcome == "ok") and dlg.accept())
        auto.start(100)
        dlg.exec()
        return dlg

    def _quiet_for_update(self):
        """Зупинити фонові такти, дочекатися дій, вимкнути профілі ігор і режим гри; вікно ходу закривається саме.
        -> зупинені таймери або None (натиснули «Зупинити»)."""
        self._updating = self.quitting = True
        timers = [t for t in (getattr(self, n, None) for n in ("bg_timer", "guard_timer", "upd_timer", "pm_timer"))
                  if t is not None and t.isActive()]
        for t in timers:
            t.stop()
        running = list(self._workers)

        def job(log, p):
            for w in running:
                while not w.wait(200):
                    if E.CANCEL.is_set():
                        return {"cancelled": True}
            if GP.MANAGER.busy():
                GP.MANAGER.stop_all(log)
            if F.BOOSTER.active:
                F.BOOSTER.stop(log)
            return {"ok": True}
        dlg = self._run_auto(tr("upd.title"), job, always=True)
        if dlg.res.get("ok") and not dlg.worker.cancelled:
            return timers
        self._resume_after_update(timers)
        return None

    def _resume_after_update(self, timers):
        self._updating = self.quitting = False
        for t in timers:
            t.start()

    def skip_update(self):
        """«Пізніше»: ховає банер і сповіщення про цю версію на добу (раніше — назавжди)."""
        c = dict(F.CFG["updates"] or {})
        c.pop("skip", None)
        c["snooze"] = {"v": (self.update_info or {}).get("version"), "until": int(time.time()) + U.SNOOZE}
        F.CFG["updates"] = c
        self.guard_refresh()

    # ── гарячі клавіші ──
    def set_hotkeys(self, on: bool, quiet: bool = False):
        F.CFG["hotkeys"] = on
        if on:
            self.hk_busy = self.hk.start()
        else:
            self.hk.stop()
            self.hk_busy = []
        if self.pages.built("settings"):  # ще не збудована — отримає стан під час побудови (_make_page)
            self.pages["settings"].set_hk_state(self.hk_busy)
        if not quiet:
            self.toast(tr("hk.on") if on else tr("hk.off"))

    def _hotkey(self, action: str):
        if action == "boost":
            self.toggle_booster()
        elif action == "clean":
            self.run_action(E.ACTION_BY_ID["fu_memory"], None)
        elif action == "eco":
            self.set_eco(not F.eco_active())

    def create_restore_point(self, btn):
        def done(res):
            ok = isinstance(res, dict) and res.get("ok")
            self.restore_done = self.restore_done or bool(ok)
            if not ok:
                Ask.info(self, tr("rp.fail_t"), tr("rp.fail_d"))
        self.run_quick(tr("home.restore_point"), lambda log, p: E.create_restore_point(log), busy=btn, on_done=done,
                       ok_msg=tr("rp.ok"))

    def export_profile(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("bk.export"), "OptimaX-profile.json", "JSON (*.json)")
        if not path:
            return
        opt = self.pages["optimize"].expert
        try:
            F.export_profile(path, opt.selected(), opt.profile)
            self.toast(tr("bk.exported"))
        except OSError as e:
            Ask.info(self, tr("bk.export"), str(e))

    def import_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("bk.import"), "", "JSON (*.json)")
        if not path:
            return
        try:
            data = F.import_profile(path)
        except Exception as e:
            Ask.info(self, tr("bk.import"), str(e))
            return
        self.pages["games"].reload()
        self.open_expert()
        expert = self.pages["optimize"].expert
        expert.set_selected(data.get("selected", []))
        text, skipped = tr("bk.imported", n=len(expert.selected())), data.get("skipped_games")
        if skipped:  # 7.9 (аудит 2)
            text += "\n" + tr("a2.import_skipped", n=skipped)
        self.toast(text, "warn" if skipped else "ok")

    def restart_app(self):
        if E.IS_WIN and relaunch(not E.DRY_RUN and ADMIN, ("--restarted",)):
            self._restarting = True
            self.quit_app()
        else:
            self.toast(tr("set.restart_manual"), "warn")

    # ── події вікна ──
    def showEvent(self, e):
        if not self._titled:
            self._titled = True
            dark_titlebar(self)
        super().showEvent(e)
        if getattr(self, "_build_waiting", False):  # 7.1.1: фонова побудова чекала, поки вікно покажуть
            self._build_waiting = False
            QTimer.singleShot(self.BUILD_DELAY_MS, self._build_pages)
        if getattr(self, "_ob_pending", False):  # 7.8: перший запуск був у трей — знайомство зараз
            self._ob_pending = False
            QTimer.singleShot(900, self.show_onboarding)

    def hideEvent(self, e):
        super().hideEvent(e)
        # тема, змінена наживо, стоїть на рівні вікон; поки вікно в треї — перебудувати стиль усієї програми
        QTimer.singleShot(300, lambda: UK.flush_app_theme() if not self.isVisible() else None)

    def closeEvent(self, e):
        if not self.quitting and F.CFG["close_to_tray"] and self.tray.isVisible():
            e.ignore()
            self.hide()
            if not F.CFG["tray_hint_shown"]:
                F.CFG["tray_hint_shown"] = True
                self.tray.showMessage(E.APP_TITLE, tr("tray.hint"), QSystemTrayIcon.MessageIcon.Information, 4000)
            return
        lib = self.pages.built("library")
        if lib:
            lib.flush_profiles()
        running = [w for w in self._workers if w.isRunning()]
        # 7.9 (аудит): і дії у вікнах виконання (застосування, відкат) — «Вихід» із трею не обриває їх мовчки
        dialogs = [d.worker for d in self.findChildren(RunDialog) if d.worker.isRunning()]
        if (running or dialogs) and not self._updating and not Ask.ask(self, tr("app.busy_t"), tr("app.busy_d"),
                                                                       tr("btn.close"), "danger"):
            self.quitting = self._restarting = False
            e.ignore()
            return
        # 7.8 (аудит): далі — вкладені вікна (RunDialog), у яких таймери далі б'ють: фоновий такт міг знову ввімкнути
        # режим гри (сповіщення, схема живлення) вже після того, як закриття його вимкнуло
        self.quitting = True
        for t in (self.bg_timer, self.guard_timer, self.upd_timer, self.pm_timer):
            try:
                t.stop()
            except (AttributeError, RuntimeError):
                pass
        if self.pages.built("sound"):
            self.pages["sound"].close_sound()
        else:
            import soundengine as SE
            SE.leave_game()
        E.stop_all()  # закриття програми — скасувати всі дії, а не лише одну
        for w in running:
            w.wait(3000)
        for w in dialogs:
            w.wait(30000)  # поточний крок зміни системи — довести до кінця
        # 7.9 (аудит): «Звук» саме перезапускає службу звуку Windows — вихід посередині лишив би ПК без звуку
        restarting = getattr(sys.modules.get("soundengine"), "RESTARTING", None)
        until = time.monotonic() + 30
        while restarting is not None and restarting.is_set() and time.monotonic() < until:
            time.sleep(0.05)
        if GP.MANAGER.busy():  # профілі ігор: схема живлення, пріоритети й режим гри, які вони ввімкнули
            # 7.9 (аудит 2): вікно закривається саме — нова копія після «Перезапустити» чекає недовго, а «Закрити» ніхто
            # не натискав. Щось не повернулося — лишаємо його на екрані, але не під час перезапуску
            self._run_auto(tr("gprof.title_short"), lambda log, p: GP.MANAGER.stop_all(log), self._restarting)
        if F.BOOSTER.active:
            # 6.17: до 9 × net start по 30 с — не в потоці інтерфейсу (вікно «Не відповідає»), а з видимим ходом
            # 7.2: shutdown_cleanup — E.stop_all() вище скасував усі дії, а повернути режим гри треба
            self._run_auto(tr("g.title"), E.shutdown_cleanup(lambda log, p: F.BOOSTER.stop(log)), self._restarting)
        self.balancer.restore_all(LOG.write)
        try:  # 7.9 (аудит): «60 Гц на батареї» — повернути вашу частоту, без OptimaX її ніхто не поверне
            PW.restore_user_rate(LOG.write)
        except Exception as ex:  # noqa: BLE001
            LOG.write(tr("e.err", err=f"refresh rate: {type(ex).__name__}: {ex}"))
        self.hk.stop()
        try:
            self.overlay.shutdown()
        except Exception:
            pass
        try:  # 7.8: вікно журналу мережі (сервер гри) — зупинити сесію ETW, а не лишити її після виходу
            import gameserver as GS
            GS.WATCH.shutdown()
        except Exception as ex:  # noqa: BLE001 — закриття не зупиняємо; лишену сесію прибере наступний запуск
            LOG.write(tr("e.err", err=f"gameserver: {type(ex).__name__}: {ex}"))
        try:
            PH.MONITOR.stop(remember=False)  # сервер зупиняється, а ввімкненим лишається до наступного запуску
        except Exception:
            pass
        try:
            FZ.CATCHER.stop(remember=False)  # ловець зупиняється разом із програмою, а ввімкненим лишається
        except Exception:
            pass
        try:
            GT.on_quit()
        except Exception:
            pass
        try:
            GT.SESSION.close()  # крива вентиляторів NVIDIA працює лише з OptimaX — вентилятори знову драйверу
        except Exception:
            pass
        self.tray.hide()
        BR.clean_exit()
        e.accept()
        QApplication.instance().quit()


def apply_theme(app: QApplication) -> None:
    """Стиль, шрифт і палітра (6.13: темна, світла або як у Windows) перед створенням вікон."""
    app.setStyle("Fusion")
    app.setFont(make_font(13))
    UK.MOTION["on"] = F.CFG["motion"] is not False
    UK.set_theme(UK.resolve_theme(F.CFG["theme"] or "system"), app)
    UK.apply_app_theme(app)


def maintenance_main() -> int:
    """Запуск із планувальника: тихе обслуговування без вікна."""
    import time as _t
    F.CFG.readonly = True  # 7.9 (аудит): окремий процес не переписує settings.json запущеного вікна
    if G.game_running():  # посеред гри не чистимо — наступного разу
        return 0
    lines = []
    G.run_maintenance(lines.append)
    try:
        G.save_maintenance()
        os.makedirs(E.DATA_DIR, exist_ok=True)
        with open(os.path.join(E.admin_dir("state"), "maintenance-last.txt"), "w", encoding="utf-8") as f:
            f.write(_t.strftime("%Y-%m-%d %H:%M") + "\n" + "\n".join(map(str, lines)) + "\n")
    except OSError:
        pass
    return 0


def release_instance() -> None:
    """Відпустити м'ютекс, узятий L.acquire_instance, — щоб звичайний запуск не бачив «уже працює»."""
    if E.IS_WIN:
        k32 = ctypes.windll.kernel32
        for h in L._handles:
            k32.ReleaseMutex(ctypes.c_void_p(h))
            k32.CloseHandle(ctypes.c_void_p(h))
    L._handles.clear()


def check_crash_main() -> bool:
    """Задача «OptimaX Safety» після входу в Windows. True — запускати вікно (був збій), False — нічого показувати.
    7.9 (аудит 2): коли OptimaX уже працює, журнал і settings.json — її: тут лише читаємо, а про збій просимо
    показати її вікно. М'ютекс — тільки на час запису: журнал подій Windows читається довго, і OptimaX, яку саме
    відкривають, вирішила б, що вона вже запущена."""
    alone = L.acquire_instance()
    if alone:
        RS.sync()
    release_instance()
    F.CFG.readonly = True  # поки читали журнал подій, могло відкритися вікно — його налаштувань не перезаписуємо
    crash = RS.check()
    F.CFG.readonly = False
    if alone:
        return bool(crash or E.JOURNAL.op() or E.JOURNAL.interrupted())
    if crash:
        app = QApplication(sys.argv)  # для QLocalSocket
        app.setApplicationName(E.APP_NAME)
        L.notify_running()
    return False


def main():
    import selftest
    if selftest.wanted(sys.argv):
        sys.exit(selftest.main(sys.argv, ui_factory=lambda: (Main, apply_theme)))
    if "--maintenance" in sys.argv:
        sys.exit(maintenance_main())
    if "--check-crash" in sys.argv:  # задача «OptimaX Safety» після змін: вікно — лише якщо був збій
        if not check_crash_main():
            sys.exit(0)
    code = L.run_cli(sys.argv)  # службові режими інсталятора: --uninstall, --set-autostart …
    if code is not None:
        sys.exit(code)
    if E.IS_WIN:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("X44TO.OptimaX")
        except Exception:
            pass
        if not E.DRY_RUN and not ADMIN and relaunch(True):
            sys.exit(0)
    F.apply_ui_scale()  # 7.6: «Масштаб інтерфейсу» — лише до створення QApplication
    E.sync_timezone()
    app = QApplication(sys.argv)
    app.setApplicationName(E.APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    profile = ECO.profile_arg(sys.argv)  # 7.6: ярлик «Еко» / «Продуктивність»
    # 7.9 (аудит 2): 40, а не 10 с — попередня копія ще повертає режим гри (служби, схема живлення)
    if not L.acquire_instance(40.0 if "--restarted" in sys.argv else 0.0):
        # OptimaX уже працює — показуємо його вікно. 7.3: і якщо він не відповідає, друга копія НЕ відкривається:
        # два процеси з одним журналом відкату переписали б записи один одного. 7.6: ярлик — лише команда
        if not L.notify_running(msg=f"profile:{profile}".encode() if profile else b"show"):
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(None, E.APP_TITLE, tr("lc.busy"))
        sys.exit(0)
    # 7.9 (аудит): Windows вимикається посеред гри — closeEvent із вікнами ходу тут не встигає
    app.commitDataRequest.connect(lambda _m: F.BOOSTER.session_end())
    apply_theme(app)
    tray_start = "--tray" in sys.argv or bool(profile)  # ярлик запускає OptimaX у трей і лише перемикає режим
    holder = {}

    def build():
        try:
            w = holder["w"] = Main(start_hidden=tray_start)
        except Exception:
            if splash is not None:  # 6.13.1: помилка під час створення вікна не лишає заставку висіти назавжди
                splash.close()
                # 7.5.1: з заставки build() іде з таймера — виняток там лише звітується, а процес без вікна й значка
                # лишався б тримати «вже запущено»: звіт про помилку покаже обробник, а програма завершиться
                QTimer.singleShot(0, lambda: QApplication.instance().exit(1))
            raise
        if not tray_start:
            if splash is not None:
                splash.finish(w)
            else:
                w.show()
        if F.CFG["smart"]:  # розумна оптимізація чекала перезавантаження
            QTimer.singleShot(2500, w.resume_smart)
        if profile:
            QTimer.singleShot(1500, lambda: w.eco_command(profile))
    splash = None
    if not tray_start and UK.MOTION["on"] and F.CFG["splash"] is not False:
        splash = UM.Splash(E.APP_NAME, tr("splash.sub"))
        splash.play(build)
    else:
        build()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
