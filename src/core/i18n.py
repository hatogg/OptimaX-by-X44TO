"""
OptimaX — переклади: українська й англійська.

Рядки зберігаються як кортежі (uk, en), тексти змін — (uk назва, uk опис, en назва, en опис). Мова береться з
налаштувань, ключа --lang=xx або з мови Windows. Зміна мови застосовується після перезапуску програми.
7.6: російської мови в OptimaX більше немає. Збережене раніше «ru» (налаштування, інсталятор, --lang=ru) і
російська мова Windows відкривають програму українською.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys

LANGS = (("uk", "Українська"), ("en", "English"), ("fr", "Français"), ("zh", "中文"),
         ("hi", "हिन्दी"), ("pl", "Polski"))
_IDX = {"uk": 0, "en": 1}  # розкладка кортежів (uk, en); решта мов — шар EXTRA з відкотом на en
_OLD = {"ru": "uk"}  # 7.6: мова, якої більше немає -> якою відкривати
_CODES = {c for c, _ in LANGS}  # усі доступні мови (uk, en і шар fr/zh/hi/pl)
APPDATA = os.environ.get("APPDATA") or os.path.expanduser("~")
CONFIG_PATH = os.path.join(APPDATA, "OptimaX", "settings.json")


def system_language() -> str:
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        # 7.6: російська Windows — українською; 7.9.1: французька, китайська, гінді, польська
        return {0x22: "uk", 0x19: "uk", 0x0C: "fr", 0x04: "zh", 0x39: "hi", 0x15: "pl"}.get(lid, "en")
    except Exception:
        env = (os.environ.get("LANG") or "").lower()
        for pre, code in (("uk", "uk"), ("ru", "uk"), ("fr", "fr"), ("zh", "zh"), ("hi", "hi"), ("pl", "pl")):
            if env.startswith(pre):
                return code
        return "en"


def _known(v):
    """Код мови, якою відкривати: свій, або заміна старого («ru» -> «uk»), або None."""
    v = _OLD.get(v, v)
    return v if v in _CODES else None


def _initial() -> str:
    for a in sys.argv:
        if a.startswith("--lang=") and _known(a[7:]):
            return _known(a[7:])
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            v = _known(json.load(f).get("language"))
        if v:
            return v
    except Exception:
        pass
    sysl = system_language()
    if sysl not in _IDX:
        return sysl  # fr/zh/hi/pl: інсталятор їх не пропонує (знає лише uk/en), тож система важливіша
    try:  # мову, вибрану в інсталяторі (uk/en), він записує сюди
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\X44TO\OptimaX") as k:
            v = _known(winreg.QueryValueEx(k, "Language")[0])
        if v:
            return v
    except Exception:
        pass
    return sysl


LANG = _initial()
STR: dict = {}
TWEAK_TEXT: dict = {}
EXTRA: dict = {}      # {lang: {key: text}} — переклади інтерфейсу поверх (uk, en)
EXTRA_TW: dict = {}   # {lang: {tweak_id: (назва, опис)}}


def set_language(code: str) -> None:
    """Для тестів і попереднього перегляду; інтерфейс перебудовується лише після перезапуску."""
    global LANG
    if _known(code):
        LANG = _known(code)


def tr(key: str, **kw) -> str:
    v = STR.get(key)
    if v is None:
        text = key
    elif LANG in _IDX:
        text = v[_IDX[LANG]] or v[1] or v[0]
    else:  # fr / zh / hi / pl: переклад із шару, інакше англійська
        text = EXTRA.get(LANG, {}).get(key) or v[1] or v[0]
    if kw:
        try:
            text = text.format(**kw)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def tweak_text(tid: str) -> tuple:
    v = TWEAK_TEXT.get(tid)
    if not v:
        return tid, ""
    if LANG not in _IDX:
        t = EXTRA_TW.get(LANG, {}).get(tid)
        return (t[0] or v[2], t[1] or v[3]) if t else (v[2], v[3])
    i = _IDX[LANG]
    return v[2 * i] or v[2], v[2 * i + 1] or v[3]


def _load() -> None:
    from lang_engine import STRINGS as eng
    from lang_ui import STRINGS as ui
    from lang_extra import STRINGS as extra
    from lang_setup import STRINGS as setup
    from lang_lab import STRINGS as lab
    from lang_safe import STRINGS as safe
    from lang_v64 import STRINGS as v64
    from lang_mining import STRINGS as mining
    from lang_gpu import STRINGS as gpu
    from lang_life import STRINGS as life
    from lang_hwc import STRINGS as hwc
    from lang_hwc2 import STRINGS as hwc2
    from lang_v613 import STRINGS as v613
    from lang_tune import STRINGS as tune
    from lang_health import STRINGS as health
    from lang_channel import STRINGS as channel
    from lang_winget import STRINGS as winget
    from lang_gpuz import STRINGS as gpuz
    from lang_mouse import STRINGS as mouse
    from lang_gameprof import STRINGS as gameprof
    from lang_sensors import STRINGS as sensors
    from lang_v75 import STRINGS as v75
    from lang_eco import STRINGS as eco
    from lang_v76 import STRINGS as v76
    from lang_v77 import STRINGS as v77
    from lang_v78_frames import STRINGS as v78_frames
    from lang_v78_ac import STRINGS as v78_ac
    from lang_v78_game import STRINGS as v78_game
    from lang_v78_net import STRINGS as v78_net
    from lang_v78_presets import STRINGS as v78_presets
    from lang_v78_netpath import STRINGS as v78_netpath
    from lang_v78_tools import STRINGS as v78_tools
    from lang_v78_smart import STRINGS as v78_smart
    from lang_v78_start import STRINGS as v78_start
    from lang_v79 import STRINGS as v79
    from lang_sound import STRINGS as sound
    from lang_more import EXTRA as more, EXTRA_TW as more_tw
    from lang_tweaks import TEXTS
    STR.update(eng)
    STR.update(ui)
    STR.update(extra)
    STR.update(setup)
    STR.update(lab)
    STR.update(safe)
    STR.update(v64)
    STR.update(mining)
    STR.update(gpu)
    STR.update(life)
    STR.update(hwc)
    STR.update(hwc2)
    STR.update(v613)
    STR.update(tune)
    STR.update(health)
    STR.update(channel)
    STR.update(winget)
    STR.update(gpuz)
    STR.update(mouse)
    STR.update(gameprof)
    STR.update(sensors)
    STR.update(v75)
    STR.update(eco)
    STR.update(v76)
    STR.update(v77)
    STR.update(v78_frames)
    STR.update(v78_ac)
    STR.update(v78_game)
    STR.update(v78_net)
    STR.update(v78_presets)
    STR.update(v78_netpath)
    STR.update(v78_tools)
    STR.update(v78_smart)
    STR.update(v78_start)
    STR.update(v79)
    STR.update(sound)
    TWEAK_TEXT.update(TEXTS)
    EXTRA.update(more)
    EXTRA_TW.update(more_tw)


_load()
