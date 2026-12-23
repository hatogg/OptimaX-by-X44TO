"""
OptimaX 7.6 — «Оптимізація Steam».

Що OptimaX змінює сам (через журнал відкату):
• запуск Steam разом із Windows — значення «Steam» у HKCU\\...\\Run (видалення з відкатом: журнал зберігає рядок).

Чого OptimaX сам не змінює: налаштування клієнта Steam (оверлей, завантаження під час гри, бібліотека) лежать у
його власних файлах (localconfig.vdf), які Steam перезаписує, поки працює, і синхронізує з хмарою. Правити їх
навмисно не беремося — натомість кожен пункт відкриває потрібну сторінку налаштувань Steam (steam://settings/…,
документований протокол Valve) з поясненням, що там вимкнути і навіщо.

Під час гри фонові процеси Steam (steamwebhelper) отримують нижчий пріоритет — це робить режим гри (features).
"""
from __future__ import annotations

import os

import engine as E
import features as F
from i18n import tr

RUN_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "Steam"
STEAM_KEY = r"HKCU\Software\Valve\Steam"
AUTOSTART_ID = "steam:autostart"
# пункт -> сторінка налаштувань Steam (steam://settings/<сторінка>; None — загальне вікно налаштувань)
ITEMS = (("overlay", "ingame"), ("downloads", "downloads"), ("shaders", "downloads"), ("webgpu", "interface"),
         ("library", None))
PAGES = {"ingame", "downloads", "interface", "account", "friends", "voice"}


def steam_exe() -> str:
    """Шлях до steam.exe (лише для показу) або ""."""
    if not E.IS_WIN:
        return r"C:\Program Files (x86)\Steam\steam.exe"
    v = E.reg_get(STEAM_KEY, "SteamExe")
    p = str(v[1]).replace("/", "\\") if v and v[1] else ""
    return p if p.lower().endswith("steam.exe") and os.path.isfile(p) else ""


def autostart() -> bool:
    if not E.IS_WIN:
        return not E.JOURNAL.has(AUTOSTART_ID)
    # 7.9 (аудит): і вимкнене в «Диспетчері завдань» чи на сторінці «Автозапуск» (StartupApproved) — вимкнене
    return E.reg_get(RUN_KEY, RUN_VALUE) is not None and F._approved_state("HKCU", "Run", RUN_VALUE)


def autostart_tweak() -> E.Tweak:
    t = E.Tweak(AUTOSTART_ID, "steam", [E.RD(RUN_KEY, RUN_VALUE)], custom=True)
    t._title = tr("stm.journal")
    return t


def set_autostart(on: bool, log) -> dict:
    """off — прибрати з автозапуску через журнал; on — повернути (відкат запису журналу)."""
    if on:
        if E.JOURNAL.has(AUTOSTART_ID):
            E.undo_ids([AUTOSTART_ID], log)
            if E.JOURNAL.has(AUTOSTART_ID):
                return {"ok": 0, "fail": 1}
        # повертати нічого (вимкнули в самому Steam) або Windows досі тримає вимкненим — не «Готово»
        return {"ok": 1} if autostart() else {"error": tr("v78.stm_auto_off")}
    if not autostart():
        return {"ok": 1}
    return E.apply_tweaks([autostart_tweak()], log, header=False)


def settings_url(page) -> str:
    return f"steam://settings/{page}" if page in PAGES else "steam://open/settings"


def running() -> bool:
    return any((n or "").lower() == "steam.exe" for _, n in E.processes())
