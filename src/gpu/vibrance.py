"""
OptimaX 7.9 — насиченість кольорів NVIDIA (Digital Vibrance) на час гри.

Те, що користувачі роблять вручну в NVIDIA App («Цифрова яскравість» 90–100 % перед грою і назад 60 % після), — у
профілі гри (gameprof.py, сценарій «vivid» у gamescene.py): гра запустилась — насиченість стає вибраною, гра
закрилась — повертається та, що була до гри.

NVAPI (nvapi64.dll лише з System32 — межа довіри, як у nvdrs.py): NvAPI_EnumNvidiaDisplayHandle перелічує екрани,
підключені до карти NVIDIA; NvAPI_GetDVCInfoEx / NvAPI_SetDVCLevelEx читають і ставлять рівень (старі драйвери —
NvAPI_GetDVCInfo / NvAPI_SetDVCLevel). Рівні драйвер дає діапазоном min…max із типовим default: «50 %» у NVIDIA App —
це default, «100 %» — max, «0 %» — min, тож відсотки переводимо за цими трьома точками, а не за сталими числами.

Насиченість — налаштування драйвера, не реєстру: журнал відкату й OptimaX-Rescue.cmd її не повертають. Тому що
повертати, лежить у позначці сценаріїв (gamescene.json, захищена папка) ДО зміни: OptimaX впала посеред гри — наступний
запуск поверне. Якщо за час гри насиченість змінили не ми (вручну в NVIDIA App) — не чіпаємо.
Екран, підключений до вбудованої графіки (майнінгова карта без виходів), NVAPI не бачить — тоді «недоступно».
"""
from __future__ import annotations

import ctypes
import os

import engine as E

QI = {"Initialize": 0x0150E828, "EnumNvidiaDisplayHandle": 0x9ABDD40D, "GetDVCInfoEx": 0x0E45002D,
      "SetDVCLevelEx": 0x4A82C2B1, "GetDVCInfo": 0x4085DE45, "SetDVCLevel": 0x172409B4}
OK, END_ENUMERATION = 0, -7
MAX_DISPLAYS = 16
LEVELS = (70, 80, 90, 100)  # що можна вибрати в профілі гри, % як у NVIDIA App


class DVC_EX(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("currentLevel", ctypes.c_int32), ("minLevel", ctypes.c_int32),
                ("maxLevel", ctypes.c_int32), ("defaultLevel", ctypes.c_int32)]


class DVC(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("currentLevel", ctypes.c_uint32), ("minLevel", ctypes.c_uint32),
                ("maxLevel", ctypes.c_uint32)]


def _ver(struct, n: int = 1) -> int:
    return ctypes.sizeof(struct) | (n << 16)


def to_level(pct: int, lo: int, default: int, hi: int) -> int:
    """Відсоток NVIDIA App -> рівень драйвера: 0 % = min, 50 % = default, 100 % = max."""
    pct = max(0, min(100, int(pct)))
    if pct >= 50:
        return int(round(default + (hi - default) * (pct - 50) / 50))
    return int(round(lo + (default - lo) * pct / 50))


def to_pct(level: int, lo: int, default: int, hi: int) -> int:
    if level >= default:
        return 50 + int(round(50 * (level - default) / (hi - default))) if hi > default else 50
    return int(round(50 * (level - lo) / (default - lo))) if default > lo else 0


# ── демо (не Windows): уявний монітор NVIDIA з типовими для NVIDIA App рівнями ──
_DEMO = {0: {"cur": 0, "min": -63, "max": 63, "default": 0}}


class Api:
    def __init__(self):
        if not E.IS_WIN:
            raise OSError("nvapi")
        import secfs as SF
        path = os.path.join(SF.system_dir(), "nvapi64.dll")  # межа довіри: лише з System32
        if not os.path.isfile(path):
            raise OSError("nvapi64.dll")
        self.dll = ctypes.CDLL(path)
        qi = self.dll.nvapi_QueryInterface
        qi.restype = ctypes.c_void_p
        qi.argtypes = [ctypes.c_uint32]
        self._qi = qi
        self.f = {}
        if self._fn("Initialize", [])() != OK:
            raise OSError("NvAPI_Initialize")

    def _fn(self, name: str, argtypes):
        if name not in self.f:
            addr = self._qi(QI[name])
            self.f[name] = ctypes.CFUNCTYPE(ctypes.c_int, *argtypes)(addr) if addr else None
        return self.f[name]

    def displays(self) -> list:
        enum = self._fn("EnumNvidiaDisplayHandle", [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)])
        out = []
        if enum is None:
            return out
        for i in range(MAX_DISPLAYS):
            h = ctypes.c_void_p()
            if enum(i, ctypes.byref(h)) != OK:
                break  # END_ENUMERATION чи помилка — далі екранів немає
            out.append(h)
        return out

    def get(self, h) -> dict:
        fn = self._fn("GetDVCInfoEx", [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DVC_EX)])
        if fn is not None:
            d = DVC_EX(version=_ver(DVC_EX))
            if fn(h, 0, ctypes.byref(d)) == OK:
                return {"cur": d.currentLevel, "min": d.minLevel, "max": d.maxLevel, "default": d.defaultLevel,
                        "ex": True}
        fn = self._fn("GetDVCInfo", [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DVC)])
        if fn is not None:
            d = DVC(version=_ver(DVC))
            if fn(h, 0, ctypes.byref(d)) == OK:  # старий інтерфейс: 0 — типова (50 %), max — 100 %
                return {"cur": int(d.currentLevel), "min": int(d.minLevel), "max": int(d.maxLevel),
                        "default": int(d.minLevel), "ex": False}
        return {}

    def set(self, h, info: dict, level: int) -> bool:
        if info.get("ex"):
            fn = self._fn("SetDVCLevelEx", [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DVC_EX)])
            if fn is None:
                return False
            d = DVC_EX(version=_ver(DVC_EX), currentLevel=level, minLevel=info["min"], maxLevel=info["max"],
                       defaultLevel=info["default"])
            return fn(h, 0, ctypes.byref(d)) == OK
        fn = self._fn("SetDVCLevel", [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32])
        return fn is not None and fn(h, 0, max(0, level)) == OK


def _valid(info) -> bool:
    return isinstance(info, dict) and all(isinstance(info.get(k), int) and not isinstance(info.get(k), bool)
                                          for k in ("cur", "min", "max", "default")) \
        and info["min"] <= info["default"] <= info["max"] and info["min"] < info["max"]


def read_all() -> list:
    """[(номер екрана, {cur, min, max, default, ex})] екранів на карті NVIDIA. [] — немає / NVAPI недоступний."""
    if not E.IS_WIN or E.DRY_RUN:
        return [(i, dict(d)) for i, d in _DEMO.items()]
    try:
        api = Api()
        return [(i, info) for i, h in enumerate(api.displays()) if _valid(info := api.get(h))]
    except (OSError, AttributeError, ValueError):
        return []


def available() -> bool:
    return bool(read_all())


def plan(pct: int) -> list:
    """[[номер екрана, старий рівень, новий рівень]] для вибраної насиченості (екрани, де вже стоїть потрібне, — без
    запису). Що повертати, сценарій зберігає ДО set_levels."""
    out = []
    for i, info in read_all():
        new = to_level(pct, info["min"], info["default"], info["max"])
        if new != info["cur"]:
            out.append([i, info["cur"], new])
    return out


def set_levels(items: list, back: bool = False) -> list:
    """Поставити рівні: back=False — новий (items[i][2]), True — старий (items[i][1]); при поверненні — лише якщо зараз
    стоїть наш новий (змінили вручну — лишаємо). -> записи, які НЕ вдалося виконати."""
    failed = []
    if not E.IS_WIN or E.DRY_RUN:
        for i, old, new in items:
            if i in _DEMO and (not back or _DEMO[i]["cur"] == new):
                _DEMO[i]["cur"] = old if back else new
        return failed
    try:
        api = Api()
        handles = api.displays()
    except (OSError, AttributeError, ValueError):
        return list(items)
    for it in items:
        i, old, new = it
        if not (0 <= i < len(handles)):
            continue  # екрана вже немає (від'єднали) — повертати нікуди
        info = api.get(handles[i])
        if not _valid(info):
            failed.append(it)
            continue
        if back and info["cur"] != new:
            continue  # за час гри насиченість змінили не ми — лишаємо як є
        want = old if back else new
        if not (info["min"] <= want <= info["max"]) or not api.set(handles[i], info, want):
            failed.append(it)
    return failed


def valid_items(items) -> list:
    """Записи з позначки (захищена папка, але перевіряємо й тип): [[номер, старий, новий]]."""
    out = []
    for it in items if isinstance(items, list) else []:
        if isinstance(it, list) and len(it) == 3 and all(isinstance(x, int) and not isinstance(x, bool) for x in it) \
                and 0 <= it[0] < MAX_DISPLAYS and all(-1000 <= x <= 1000 for x in it[1:]):
            out.append(list(it))
    return out
