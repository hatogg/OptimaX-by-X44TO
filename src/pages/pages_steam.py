"""
OptimaX 7.6 — плитка «Оптимізація Steam» (steamopt.py): автозапуск Steam через журнал і покроковий список того, що
вимкнути в налаштуваннях самого Steam, з кнопкою, що відкриває потрібну сторінку.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QFrame

import engine as E
import secfs as SF
import steamopt as ST
from i18n import tr
from ui_kit import (label, button, vbox, hbox, badge, style_badge, section_card, page_header, scroller, Switch,
                    tip_text)


class SteamPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        outer = vbox(self)
        self.found = badge("", "muted")
        outer.addWidget(page_header(tr("tools.t.steam"), tr("stm.sub"), self.found))
        body = QWidget()
        v = vbox(body, (32, 4, 32, 24), 14)

        c, cv = section_card(tr("stm.ours"), tr("stm.ours_d"), "wand")
        r = hbox(margins=(14, 6, 14, 6), spacing=10)
        self.sw = Switch()
        self.sw.clicked.connect(self._autostart)
        r.addWidget(self.sw)
        tv = vbox(spacing=1)
        tv.addWidget(label(tr("stm.autostart"), "rowTitle"))
        tv.addWidget(label(tr("stm.autostart_d"), "desc", wrap=True))
        r.addLayout(tv, 1)
        cv.addLayout(r)
        g = hbox(margins=(14, 2, 14, 8), spacing=10)
        g.addWidget(label(tr("stm.game_mode"), "desc", wrap=True), 1)
        g.addWidget(button(tr("stm.to_games"), "ghost", lambda: main.go("games")), 0, Qt.AlignmentFlag.AlignVCenter)
        cv.addLayout(g)
        v.addWidget(c)

        c2, cv2 = section_card(tr("stm.in_steam"), tr("stm.in_steam_d"), "library")
        for key, page in ST.ITEMS:
            f = QFrame()
            f.setObjectName("row")
            h = hbox(f, (14, 10, 14, 10), 12)
            tv2 = vbox(spacing=2)
            tv2.addWidget(label(tr(f"stm.i.{key}"), "rowTitle"))
            tv2.addWidget(label(tr(f"stm.i.{key}.d"), "desc", wrap=True))
            h.addLayout(tv2, 1)
            h.addWidget(button(tr("stm.open"), None, lambda _=False, pg=page: self.open_settings(pg)), 0,
                        Qt.AlignmentFlag.AlignVCenter)
            cv2.addWidget(f)
        v.addWidget(c2)
        v.addStretch()
        outer.addWidget(scroller(body), 1)
        self.sync()

    def on_show(self):
        self.sync()

    def sync(self):
        exe = ST.steam_exe()
        style_badge(self.found, tr("stm.found") if exe else tr("stm.not_found"), "ok" if exe else "muted")
        self.found.setToolTip(tip_text(exe))
        self.sw.set_quiet(ST.autostart())
        self.sw.setEnabled(bool(exe) or E.JOURNAL.has(ST.AUTOSTART_ID))

    def _autostart(self, on: bool):
        self.main.run_quick(tr("stm.autostart"), lambda log, p: ST.set_autostart(on, log), ok_msg=tr("stm.saved"),
                            on_done=lambda _r: self.sync())

    def open_settings(self, page):
        if not E.IS_WIN:
            self.main.toast(tr("toast.preview_only"), "warn")
            return
        SF.open_external(ST.settings_url(page))  # обробник steam:// користувача, без прав адміністратора
