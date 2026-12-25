"""
OptimaX — керування відеокартою: кулери й андервольт через офіційні бібліотеки виробників, без драйвера ядра.

• NVIDIA — NVML (nvml.dll, ставиться разом із драйвером): швидкість вентиляторів (крива OptimaX або фіксована),
  ліміт потужності, обмеження частоти ядра й зсув кривої частота-напруга. Андервольт = обмеження частоти + зсув
  угору: та сама частота при меншій напрузі (так само роблять «плоскою» криву в MSI Afterburner). Саму криву NVIDIA
  відкриває лише недокументованими функціями — їх OptimaX не використовує.
• AMD — ADLX (amdadlx64.dll, ставиться з драйвером Adrenalin): крива вентилятора (точки «температура → швидкість»,
  виконує сам драйвер), ліміт потужності, максимальна частота й напруга (RDNA 2 і новіші).
• Intel та інші — нічого не змінюємо й кажемо чому.

Безпека (те, без чого цього розділу не було б):
• Нічого не змінюється без «Застосувати». Перед першою зміною запам'ятовуємо заводські значення; «Скинути», відкат
  у журналі OptimaX і OptimaX-Rescue.cmd повертають саме їх (запис журналу — OptimaX.exe --gpu-reset).
• Крива вентиляторів NVIDIA працює, поки працює OptimaX. Якщо програма закриється чи впаде, сторожовий процес
  поверне вентилятори драйверу. Від FAN_FORCE_TEMP °C вентилятори на 100 % незалежно від кривої; нижче FAN_MIN_SAFE %
  крива не опускається.
• Перед зміною частоти чи напруги ставимо позначку «перевіряється». Якщо програма чи система впала, поки позначка
  стоїть, під час наступного запуску OptimaX повертає заводські значення й не застосовує профіль автоматично.
• Автопідбір андервольту: кожен крок — стрес-тест відеокарти з порівнянням контрольного кадру до біта; помилка чи
  збій — відступ на TUNE_BACKOFF_STEPS кроки й фінальна перевірка.
• NVIDIA скидає ці налаштування після перезавантаження; «застосовувати під час запуску» дозволено лише профілю, який
  пройшов перевірку стабільності.
"""
from __future__ import annotations

import optimax_path  # корінь репозиторію (запуск із вихідного коду)
import ctypes
import json
import os
import subprocess
import sys
import threading
import time

import engine as E
from i18n import tr

FAN_MIN_SAFE = 30          # % — нижче крива OptimaX не опускається (тиша нижче — лише в режимі «Авто» драйвера)
FAN_FORCE_TEMP = 85        # °C — від цієї температури вентилятори на 100 % незалежно від кривої
FAN_HYST = 3               # °C — знижуємо швидкість, лише коли стало холодніше на стільки
FAN_STEP_MIN = 2           # % — дрібніші зміни драйверу не надсилаємо
FAN_TICK = 1.0             # с між оновленнями кривої
FAN_FAILS = 3              # стільки помилок поспіль — і вентилятори повертаються драйверу
CURVE_PRESETS = {"quiet": [(40, 30), (60, 40), (70, 55), (78, 75), (85, 100)],
                 "balanced": [(40, 35), (55, 45), (65, 60), (75, 80), (85, 100)],
                 "cool": [(35, 40), (50, 55), (60, 70), (70, 90), (80, 100)]}
POWER_MIN_PCT = 50         # ліміт потужності — не нижче половини стандартного, хоч би що дозволяв драйвер
CONFIRM_SECONDS = 180      # стільки працювати без збою після зміни частоти/напруги, щоб зняти позначку «перевіряється»
TUNE_STEP_MHZ = 30         # NVIDIA: крок зсуву частоти під час автопідбору
TUNE_STEP_MV = 10          # AMD: крок зниження напруги
TUNE_STEP_SECONDS = 90     # стрес-тест на кожному кроці
TUNE_VERIFY_SECONDS = 300  # фінальна перевірка
TUNE_BACKOFF_STEPS = 2     # запас стабільності: на стільки кроків назад від першого збою
TUNE_MAX_STEPS = 12
VENDOR_NAMES = {"nvidia": "NVIDIA", "amd": "AMD"}


# ───────────────────────── крива вентиляторів ─────────────────────────
def curve_normalize(points) -> list:
    """[(°C, %)] -> відсортовані точки або ValueError: щонайменше 2 точки, температури 20…100 різні, швидкість 0…100
    і не спадає з температурою."""
    try:
        pts = sorted((int(round(float(t))), int(round(float(s)))) for t, s in points)
    except (TypeError, ValueError):
        raise ValueError("curve")
    if len(pts) < 2 or len({t for t, _ in pts}) != len(pts):
        raise ValueError("curve")
    for (t, s) in pts:
        if not (20 <= t <= 100 and 0 <= s <= 100):
            raise ValueError("curve")
    if any(b[1] < a[1] for a, b in zip(pts, pts[1:])):
        raise ValueError("curve")
    return pts


def curve_speed(points, temp: float) -> float:
    """Лінійна інтерполяція між точками; нижче першої — швидкість першої, вище останньої — останньої."""
    pts = list(points)
    if temp <= pts[0][0]:
        return float(pts[0][1])
    for (t0, s0), (t1, s1) in zip(pts, pts[1:]):
        if temp <= t1:
            return s0 + (s1 - s0) * (temp - t0) / float(t1 - t0)
    return float(pts[-1][1])



def _num(v, default):
    """7.8 (аудит): скінченне число зі знімка / профілю (settings.json — дані) або default."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return x if x == x and abs(x) < 1e7 else default


class FanCurve:
    """Крива з гістерезисом і запобіжниками: від FAN_FORCE_TEMP — 100 %, не нижче FAN_MIN_SAFE і меж драйвера; вгору —
    одразу, вниз — лише коли охололо на FAN_HYST °C від температури, за якої швидкість востаннє підняли."""

    def __init__(self, points, lo: int = 0, hi: int = 100):
        self.points = curve_normalize(points)
        self.lo, self.hi = max(0, int(lo)), min(100, int(hi or 100))
        self.speed = None
        self.temp_at = None

    def target(self, temp: float) -> int:
        if temp is None:
            return self.hi  # датчик не відповів — безпечніше на повну
        want = 100.0 if temp >= FAN_FORCE_TEMP else max(curve_speed(self.points, temp), FAN_MIN_SAFE)
        want = int(round(min(self.hi, max(self.lo, want))))
        # 7.9 (аудит): temp_at None — швидкість підняв один збій датчика (100 %), а не нагрів: відлічувати гістерезис
        # ні від чого. Раніше порівняння «temp > temp − 3» було істинним завжди, і вентилятори застрягали на 100 %
        if self.speed is not None and want < self.speed and self.temp_at is not None \
                and temp > self.temp_at - FAN_HYST:
            return self.speed
        return want

    def update(self, temp: float):
        """-> нова швидкість, якщо її треба надіслати драйверу, інакше None. Дрібні зміни (менше FAN_STEP_MIN) не
        надсилаємо, крім виходу на межу (мінімум, максимум, 100 %)."""
        want = self.target(temp)
        if self.speed is not None:
            if want == self.speed:
                return None
            if abs(want - self.speed) < FAN_STEP_MIN and want not in (self.lo, self.hi, 100):
                return None
        self.speed, self.temp_at = want, temp
        return want


def resample(points, temps) -> list:
    """Крива OptimaX -> точки драйвера AMD (у нього їх фіксована кількість) за заданими температурами."""
    pts = curve_normalize(points)
    out = []
    for t in temps:
        s = 100 if t >= FAN_FORCE_TEMP else max(FAN_MIN_SAFE, curve_speed(pts, t))
        out.append((int(t), int(round(min(100, s)))))
    for i in range(1, len(out)):  # не спадає
        if out[i][1] < out[i - 1][1]:
            out[i] = (out[i][0], out[i - 1][1])
    return out


def spread_temps(lo: int, hi: int, n: int, first: int = 40, last: int = FAN_FORCE_TEMP) -> list:
    """n температур для точок драйвера між first і last у межах, які дозволяє драйвер."""
    a, b = max(lo, first), min(hi, last)
    if n <= 1 or b <= a:
        return [a] * max(1, n)
    return [int(round(a + (b - a) * i / (n - 1))) for i in range(n)]


# ───────────────────────── бекенди ─────────────────────────
class Tuner:
    """Спільний вигляд будь-якої відеокарти. caps — що вміє, why — чому ні (ключі рядків)."""

    vendor = ""

    def __init__(self):
        self.name = ""
        self.index = 0
        self.caps = {}
        self.why = {}
        self.last_error = ""

    @property
    def key(self) -> str:
        return f"{self.vendor}:{self.index}:{self.name}"

    def ok(self) -> bool:
        return bool(self.name)

    def read(self) -> dict:
        return {}

    def snapshot(self) -> dict:
        """Поточні значення всього, що OptimaX може змінити, — щоб потім повернути саме їх."""
        return {}

    def restore(self, snap: dict) -> bool:
        return True

    def reset(self) -> bool:
        return True

    def fan_set(self, pct: int) -> bool:
        return False

    def fan_auto(self) -> bool:
        return True

    def fan_curve_native(self, points) -> bool:
        return False

    def power_set(self, value: int) -> bool:
        return False

    def clock_cap(self, mhz) -> bool:
        return False

    def offset_set(self, mhz: int) -> bool:
        return False

    def voltage_set(self, mv: int) -> bool:
        return False

    def close(self) -> None:
        pass


# ── NVIDIA: NVML ──
NVML_OK, NVML_NOT_SUPPORTED, NVML_NO_PERMISSION, NVML_NO_FUNCTION = 0, 3, 4, 13
NVML_CLOCK_GRAPHICS = 0
NVML_ARCH_VOLTA = 5  # NVML_DEVICE_ARCH_VOLTA (Pascal — 4)
NVML_FAN_AUTO, NVML_FAN_MANUAL = 0, 1
NVML_CLOCK_OFFSET_V1 = 0x1000018
NVML_FAN_SPEED_INFO_V1 = 0x100000C


class _ClockOffset(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint), ("type", ctypes.c_uint), ("pstate", ctypes.c_uint),
                ("clockOffsetMHz", ctypes.c_int), ("minClockOffsetMHz", ctypes.c_int),
                ("maxClockOffsetMHz", ctypes.c_int)]


class _FanSpeedInfo(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint), ("fan", ctypes.c_uint), ("speed", ctypes.c_uint)]


def nvml_why(rc: int) -> str:
    return {NVML_NOT_SUPPORTED: "gt.why.unsupported", NVML_NO_PERMISSION: "gt.why.admin",
            NVML_NO_FUNCTION: "gt.why.old_driver"}.get(rc, "gt.why.error")


class NvmlTuner(Tuner):
    """NVIDIA через NVML. Кожен виклик повертає код NVML; «не підтримується» для конкретної функції вимикає лише її."""

    vendor = "nvidia"

    def __init__(self, name: str = "", index: int = None, uuid: str = ""):
        super().__init__()
        import gpubench as GB
        self.fan_count = 0
        self._fans_set = set()
        self.uuid = ""
        # 7.1.1: index / uuid — саме та карта (дві однакові P106 мають однакову назву, і за назвою бралась перша)
        self.nv = GB.Nvml(name, index=index, uuid=uuid)
        if not self.nv.ok:
            return
        self.lib, self.h, self.index = self.nv.lib, self.nv.h, self.nv.index
        self.name = self.nv.name()
        self.uuid = self.nv.uuid()
        self._probe()

    def _fn(self, name: str):
        return getattr(self.lib, name, None)

    def _call(self, name: str, *args) -> int:
        fn = self._fn(name)
        if fn is None:
            return NVML_NO_FUNCTION
        try:
            return int(fn(self.h, *args))
        except Exception:
            return -1

    def _u(self, name: str, *pre):
        v = ctypes.c_uint(0)
        rc = self._call(name, *pre, ctypes.byref(v))
        return (int(v.value) if rc == NVML_OK else None), rc

    def _probe(self) -> None:
        c, why = {}, {}
        n, rc = self._u("nvmlDeviceGetNumFans")
        self.fan_count = int(n or 0)
        if n:
            lo, hi = ctypes.c_uint(0), ctypes.c_uint(100)
            if self._call("nvmlDeviceGetMinMaxFanSpeed", ctypes.byref(lo), ctypes.byref(hi)) != NVML_OK:
                lo, hi = ctypes.c_uint(0), ctypes.c_uint(100)
            pol, prc = self._u("nvmlDeviceGetFanControlPolicy_v2", 0)
            c["fan"] = dict(count=n, min=int(lo.value), max=int(hi.value) or 100, mode="manual",
                            auto=pol in (None, NVML_FAN_AUTO))
            if self._fn("nvmlDeviceSetFanSpeed_v2") is None:
                del c["fan"]
                why["fan"] = "gt.why.old_driver"
        else:
            why["fan"] = "gt.why.no_fans" if rc == NVML_OK else nvml_why(rc)
        lo, hi = ctypes.c_uint(0), ctypes.c_uint(0)
        rc = self._call("nvmlDeviceGetPowerManagementLimitConstraints", ctypes.byref(lo), ctypes.byref(hi))
        dflt, _ = self._u("nvmlDeviceGetPowerManagementDefaultLimit")
        cur, _ = self._u("nvmlDeviceGetPowerManagementLimit")
        if rc == NVML_OK and hi.value and dflt:
            floor = max(int(lo.value), int(dflt * POWER_MIN_PCT / 100))
            # 7.1.1: межі — всередину дозволеного драйвером діапазону (мінімум угору, максимум униз): round() міг дати
            # 1 Вт нижче підлоги POWER_MIN_PCT чи вище межі драйвера, і така зміна не застосовувалась
            # 7.9 (аудит): mw і default_mw — щоб відкат повертав 151.5 Вт, а не 151
            c["power"] = dict(unit="W", min=-(-int(floor) // 1000), max=int(hi.value) // 1000,
                              default=round(dflt / 1000), cur=round((cur or dflt) / 1000),
                              mw=(floor, int(hi.value)), default_mw=dflt)
            if c["power"]["max"] <= c["power"]["min"]:
                del c["power"]
                why["power"] = "gt.why.locked"
        else:
            why["power"] = nvml_why(rc)
        mx, rc = self._u("nvmlDeviceGetMaxClockInfo", NVML_CLOCK_GRAPHICS)
        # 7.9 (аудит): обмеження частоти є лише від Volta (архітектура 5): на Pascal функція в nvml.dll теж є, а
        # виклик відмовляє — і автопідбір пропонувався, щоб упасти на першому ж кроці. Не визначили — як раніше
        arch, _rc = self._u("nvmlDeviceGetArchitecture")
        if mx and self._fn("nvmlDeviceSetGpuLockedClocks") and not (arch is not None and arch < NVML_ARCH_VOLTA):
            c["clock"] = dict(max=mx, min=min(300, mx), cur=None)
            # 7.5.1: MaxClockInfo — верх кривої напруга/частота, вище за паспортний boost: обмеження ним нічого не
            # обмежує, і «андервольт» зсувом ставав розгоном. Для андервольту — паспортна найвища частота карти
            boost, _rc = self._u("nvmlDeviceGetClock", ctypes.c_uint(NVML_CLOCK_GRAPHICS), ctypes.c_uint(3))
            if boost and min(300, mx) < boost <= mx:  # 3 = NVML_CLOCK_ID_CUSTOMER_BOOST_MAX
                c["clock"]["boost"] = boost
        else:
            why["clock"] = nvml_why(rc if not mx else NVML_NO_FUNCTION)
        rng = self._offset_range()
        if rng:
            c["offset"] = dict(min=rng[0], max=rng[1], cur=self._offset_get() or 0)
        else:
            why["offset"] = "gt.why.unsupported"
        why["voltage"] = "gt.why.nv_voltage"
        self.caps, self.why = c, why

    # зсув кривої частота-напруга: новіша функція (R555+) або старша
    def _offset_range(self):
        lo, hi = ctypes.c_int(0), ctypes.c_int(0)
        if self._call("nvmlDeviceGetGpcClkMinMaxVfOffset", ctypes.byref(lo), ctypes.byref(hi)) == NVML_OK \
                and hi.value > lo.value:
            return int(lo.value), int(hi.value)
        info = _ClockOffset(NVML_CLOCK_OFFSET_V1, NVML_CLOCK_GRAPHICS, 0, 0, 0, 0)
        if self._call("nvmlDeviceGetClockOffsets", ctypes.byref(info)) == NVML_OK \
                and info.maxClockOffsetMHz > info.minClockOffsetMHz:
            return int(info.minClockOffsetMHz), int(info.maxClockOffsetMHz)
        return None

    def _offset_get(self):
        v = ctypes.c_int(0)
        if self._call("nvmlDeviceGetGpcClkVfOffset", ctypes.byref(v)) == NVML_OK:
            return int(v.value)
        info = _ClockOffset(NVML_CLOCK_OFFSET_V1, NVML_CLOCK_GRAPHICS, 0, 0, 0, 0)
        if self._call("nvmlDeviceGetClockOffsets", ctypes.byref(info)) == NVML_OK:
            return int(info.clockOffsetMHz)
        return None

    def read(self) -> dict:
        out = dict(self.nv.read()) if self.nv.ok else {}
        fan = self.caps.get("fan")
        if fan:
            speeds = [self._u("nvmlDeviceGetFanSpeed_v2", i)[0] for i in range(fan["count"])]
            speeds = [s for s in speeds if s is not None]
            if speeds:
                out["fan"] = round(sum(speeds) / len(speeds))
            info = _FanSpeedInfo(NVML_FAN_SPEED_INFO_V1, 0, 0)
            if self._call("nvmlDeviceGetFanSpeedRPM", ctypes.byref(info)) == NVML_OK:
                out["rpm"] = int(info.speed)
            pol, _ = self._u("nvmlDeviceGetFanControlPolicy_v2", 0)
            if pol is not None:
                out["fan_auto"] = pol == NVML_FAN_AUTO
        cur, _ = self._u("nvmlDeviceGetPowerManagementLimit")
        if cur:
            out["power_limit"] = round(cur / 1000)
        off = self._offset_get() if "offset" in self.caps else None
        if off is not None:
            out["offset"] = off
        return out

    def _err(self, what: str, rc: int) -> bool:
        if rc != NVML_OK:
            self.last_error = f"{what}: {tr(nvml_why(rc))} ({rc})"
            if rc in (NVML_NOT_SUPPORTED, NVML_NO_FUNCTION) and what in self.caps:
                self.caps.pop(what, None)
                self.why[what] = nvml_why(rc)
        return rc == NVML_OK

    def fan_set(self, pct: int) -> bool:
        fan = self.caps.get("fan")
        if not fan:
            return False
        pct = int(min(fan["max"], max(fan["min"], pct)))
        ok = True
        for i in range(fan["count"]):
            rc = self._call("nvmlDeviceSetFanSpeed_v2", i, pct)
            if rc not in (NVML_NOT_SUPPORTED, NVML_NO_FUNCTION):  # 7.1.1: його потім обов'язково повертаємо драйверу
                self._fans_set.add(i)
            ok = self._err("fan", rc) and ok
        return ok

    def fan_auto(self) -> bool:
        # 7.1.1: «не підтримується» на вентиляторі 1 прибирало caps["fan"], і тоді fan_auto не скидав нічого й казав
        # «вдалося», хоч вентилятор 0 лишався на фіксованій швидкості. Тепер — усі вентилятори, яких торкались
        # (і всі, поки керування підтримується); False, якщо хоч один не повернувся драйверу.
        fans = set(self._fans_set)
        if self.caps.get("fan"):
            fans |= set(range(self.fan_count or self.caps["fan"].get("count") or 0))
        ok = True
        for i in sorted(fans):
            rc = self._call("nvmlDeviceSetDefaultFanSpeed_v2", i)
            # повідомляли, що «типова швидкість» не завжди повертає автоматичну криву — ставимо й саму політику
            rc2 = self._call("nvmlDeviceSetFanControlPolicy", i, NVML_FAN_AUTO)
            if rc == NVML_OK or rc2 == NVML_OK:
                self._fans_set.discard(i)
            elif i not in self._fans_set and {rc, rc2} <= {NVML_NOT_SUPPORTED, NVML_NO_FUNCTION}:
                continue  # 7.9 (аудит): драйвер ним не керує (Kepler: GT 710), і ми не міняли — нема чого повертати
            else:
                ok = False
        return ok

    def power_set(self, watts: int) -> bool:
        p = self.caps.get("power")
        if not p:
            return False
        lo, hi = p.get("mw") or (p["min"] * 1000, p["max"] * 1000)
        mw = int(min(hi, max(lo, round(watts * 1000))))
        w = mw / 1000
        if not self._err("power", self._call("nvmlDeviceSetPowerManagementLimit", ctypes.c_uint(mw))):
            return False
        cur, _ = self._u("nvmlDeviceGetPowerManagementLimit")
        return cur is not None and abs(cur / 1000 - w) <= 1

    def clock_cap(self, mhz) -> bool:
        c = self.caps.get("clock")
        if not c:
            return False
        if mhz is None:
            rc = self._call("nvmlDeviceResetGpuLockedClocks")
            # 7.9 (аудит): обмеження частоти NVML дає від Volta; на Pascal (GTX 10xx, P106) його й поставити не можна,
            # тож знімати нема чого. Раніше це була «невдача»: --gpu-reset завжди повертав 1, і запис журналу не зникав
            return self._err("clock", rc) or rc in (NVML_NOT_SUPPORTED, NVML_NO_FUNCTION)
        mhz = int(min(c["max"], max(c["min"], mhz)))
        return self._err("clock", self._call("nvmlDeviceSetGpuLockedClocks", ctypes.c_uint(c["min"]),
                                             ctypes.c_uint(mhz)))

    def offset_set(self, mhz: int) -> bool:
        o = self.caps.get("offset")
        if not o:
            return False
        mhz = int(min(o["max"], max(o["min"], mhz)))
        rc = self._call("nvmlDeviceSetGpcClkVfOffset", ctypes.c_int(mhz))
        if rc in (NVML_NO_FUNCTION, NVML_NOT_SUPPORTED):
            info = _ClockOffset(NVML_CLOCK_OFFSET_V1, NVML_CLOCK_GRAPHICS, 0, mhz, 0, 0)
            rc = self._call("nvmlDeviceSetClockOffsets", ctypes.byref(info))
        if not self._err("offset", rc):
            return False
        return self._offset_get() == mhz

    def snapshot(self) -> dict:
        r = self.read()
        cur, _ = self._u("nvmlDeviceGetPowerManagementLimit")
        return dict(power=cur / 1000 if cur else None, offset=r.get("offset"), clock=None)

    def restore(self, snap: dict) -> bool:
        ok = self.fan_auto()
        if "clock" in self.caps:
            ok = self.clock_cap(None) and ok
        # 7.8 (аудит): знімок — із settings.json (дані): зсув частоти лише в межах, які дає сама OptimaX (OFFSET_LIMIT),
        # а не весь діапазон драйвера; нечисло — заводське значення, а не виняток посеред відновлення
        if "offset" in self.caps:
            off = _num(snap.get("offset"), 0)
            # 7.9 (аудит): «не підтримується» прибирає можливість із caps (_err) — змінити її ми не могли, це не невдача
            ok = (self.offset_set(int(min(OFFSET_LIMIT, max(-OFFSET_LIMIT, off)))) or "offset" not in self.caps) and ok
        if "power" in self.caps:
            w = _num(snap.get("power"), self.caps["power"]["default"])
            ok = (self.power_set(w) or "power" not in self.caps) and ok
        return ok

    def reset(self) -> bool:
        p = self.caps.get("power") or {}
        return self.restore(dict(power=p["default_mw"] / 1000 if p.get("default_mw") else p.get("default"), offset=0))

    def close(self) -> None:
        if getattr(self, "nv", None):
            self.nv.close()


# ── AMD: ADLX ──
ADLX_OK, ADLX_NOT_SUPPORTED, ADLX_RESET_NEEDED = 0, 12, 18
ADLX_OK_CODES = (0, 1)  # ADLX_OK, ADLX_ALREADY_ENABLED


class _IntRange(ctypes.Structure):
    _fields_ = [("minValue", ctypes.c_int), ("maxValue", ctypes.c_int), ("step", ctypes.c_int)]


def _vcall(obj, index: int, restype, argtypes, *args):
    """Виклик методу інтерфейсу ADLX за номером у таблиці методів (порядок — з заголовків ADLX SDK 2.0)."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    return proto(vtbl[index])(obj, *args)


# номери методів (ADLX SDK 2.0, C-таблиці *Vtbl): система не лічить посилань — у неї GetGPUs = 1
SYS_GET_GPUS, SYS_TUNING, SYS_PERF = 1, 8, 9
I_RELEASE, I_QUERY = 1, 2
LIST_SIZE, GPULIST_AT = 3, 11
GPU_NAME, GPU_UNIQUE_ID = 7, 18
TS_IS_FACTORY, TS_RESET, TS_SUP_GFX, TS_SUP_FAN, TS_SUP_POWER = 4, 5, 8, 10, 11
TS_GET_GFX, TS_GET_FAN, TS_GET_POWER = 14, 16, 17
FAN_RANGES, FAN_STATES, FAN_EMPTY, FAN_VALID, FAN_SET = 3, 4, 5, 6, 7
FAN_SUP_ZERO, FAN_GET_ZERO, FAN_SET_ZERO = 8, 9, 10
FLIST_AT = 11
FSTATE_GET_SPEED, FSTATE_SET_SPEED, FSTATE_GET_TEMP, FSTATE_SET_TEMP = 3, 4, 5, 6
GFX2_MAXF_RANGE, GFX2_MAXF_GET, GFX2_MAXF_SET, GFX2_V_RANGE, GFX2_V_GET, GFX2_V_SET = 6, 7, 8, 9, 10, 11
PWR_RANGE, PWR_GET, PWR_SET = 3, 4, 5
PERF_CUR_GPU = 18
MET_USAGE, MET_CLOCK, MET_TEMP, MET_HOTSPOT, MET_POWER, MET_BOARD_POWER, MET_FAN = 4, 5, 7, 8, 9, 10, 11


GPU_TOTAL_VRAM = 11
_ADLX_LOCK = threading.RLock()
_ADLX = {"dll": None, "sys": None, "n": 0}


def adlx_acquire():
    """7.4: один сеанс ADLX на процес — (dll, system) або (None, None). ADLXTerminate завершує сеанс для всіх, хто
    ним користується (подальший виклик — збій драйвера), тож налаштування відеокарти й датчик температури на
    головній ділять один сеанс, а завершується він, коли його відпустив останній."""
    with _ADLX_LOCK:
        if _ADLX["sys"] is None:
            import secfs as SF
            # 7.4: повний шлях у System32 (туди її ставить драйвер AMD): за коротким ім'ям Windows спершу шукає в
            # папці програми й поточній — підкладена DLL завантажилася б у процес адміністратора
            path = os.path.join(SF.system_dir(), "amdadlx64.dll") if SF.system_dir() else ""
            if not path or not os.path.isfile(path):
                return None, None
            try:
                dll = ctypes.CDLL(path)
            except OSError:
                return None, None
            ver = ctypes.c_uint64(0)
            q = getattr(dll, "ADLXQueryFullVersion", None)
            if q is None or int(q(ctypes.byref(ver))) not in ADLX_OK_CODES:
                return None, None
            init = dll.ADLXInitialize
            init.argtypes = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_void_p)]
            sysp = ctypes.c_void_p()
            if int(init(ver.value, ctypes.byref(sysp))) not in ADLX_OK_CODES or not sysp:
                return None, None
            _ADLX.update(dll=dll, sys=sysp)
        _ADLX["n"] += 1
        return _ADLX["dll"], _ADLX["sys"]


def adlx_release() -> None:
    with _ADLX_LOCK:
        if _ADLX["n"] <= 0:
            return
        _ADLX["n"] -= 1
        if _ADLX["n"] == 0 and _ADLX["sys"] is not None:
            try:
                _ADLX["dll"].ADLXTerminate()
            except OSError:
                pass  # драйвер уже вивантажено — сеансу й так немає
            _ADLX.update(dll=None, sys=None)


def adlx_metrics(perf, gpu) -> dict:
    """Поточні показники карти (IADLXGPUMetrics): температура, найгарячіша точка, споживання, завантаження,
    частота, оберти вентилятора. Що драйвер не дав — немає в словнику."""
    out = {}
    m = ctypes.c_void_p()
    if int(_vcall(perf, PERF_CUR_GPU, ctypes.c_int, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)], gpu,
                  ctypes.byref(m))) not in ADLX_OK_CODES or not m:
        return out
    try:
        for key, idx, kind in (("temp", MET_TEMP, "d"), ("hotspot", MET_HOTSPOT, "d"), ("power", MET_POWER, "d"),
                               ("util", MET_USAGE, "d"), ("clock", MET_CLOCK, "i"), ("rpm", MET_FAN, "i")):
            v = ctypes.c_double(0) if kind == "d" else ctypes.c_int(0)
            if int(_vcall(m, idx, ctypes.c_int, [ctypes.POINTER(type(v))], ctypes.byref(v))) in ADLX_OK_CODES:
                out[key] = round(v.value, 1) if kind == "d" else int(v.value)
    finally:
        _vcall(m, I_RELEASE, ctypes.c_long, [])
    return out


class AdlxMonitor:
    """7.4: лише читання показників AMD (без служб налаштування): температура для головної, датчиків і «Чому
    лагає?». Карта — за назвою, інакше з найбільшою відеопам'яттю (дискретна, а не вбудована в процесор)."""

    def __init__(self, name: str = ""):
        self.ok, self.name, self.gpu, self.perf, self._refs, self._held = False, "", None, None, [], False
        if not E.IS_WIN:
            return
        try:
            self._init(name)
        except Exception as e:  # noqa: BLE001 — несподіванка ADLX: датчика просто немає, програма живе далі
            self.last_error = f"{type(e).__name__}: {e}"
            self.close()

    def _init(self, want: str) -> None:
        _dll, sysp = adlx_acquire()
        if not sysp:
            return
        self._held = True
        lst = ctypes.c_void_p()
        if int(_vcall(sysp, SYS_GET_GPUS, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                      ctypes.byref(lst))) not in ADLX_OK_CODES:
            return
        self._refs.append(lst)
        best = None
        for i in range(min(int(_vcall(lst, LIST_SIZE, ctypes.c_uint, [])), 8)):
            g = ctypes.c_void_p()
            if int(_vcall(lst, GPULIST_AT, ctypes.c_int, [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)], i,
                          ctypes.byref(g))) not in ADLX_OK_CODES:
                continue
            self._refs.append(g)
            nm, vram = ctypes.c_char_p(), ctypes.c_uint(0)
            _vcall(g, GPU_NAME, ctypes.c_int, [ctypes.POINTER(ctypes.c_char_p)], ctypes.byref(nm))
            _vcall(g, GPU_TOTAL_VRAM, ctypes.c_int, [ctypes.POINTER(ctypes.c_uint)], ctypes.byref(vram))
            name = (nm.value or b"").decode("utf-8", "replace")
            score = (bool(want) and want.lower() in name.lower(), int(vram.value))
            if best is None or score > best[0]:
                best = (score, g, name)
        if not best:
            return
        perf = ctypes.c_void_p()
        if int(_vcall(sysp, SYS_PERF, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                      ctypes.byref(perf))) not in ADLX_OK_CODES or not perf:
            return
        self._refs.append(perf)
        self.perf, self.gpu, self.name, self.ok = perf, best[1], best[2], True

    def read(self) -> dict:
        if not self.ok:
            return {}
        with _ADLX_LOCK:
            return adlx_metrics(self.perf, self.gpu)

    def close(self) -> None:
        with _ADLX_LOCK:
            for r in reversed(self._refs):
                try:
                    if r:
                        _vcall(r, I_RELEASE, ctypes.c_long, [])
                except OSError:
                    pass
            self._refs, self.ok = [], False
            if self._held:
                self._held = False
                adlx_release()


class AdlxTuner(Tuner):
    """AMD через ADLX. Крива вентилятора — у драйвері (працює й без OptimaX), тому сторож тут не потрібен."""

    vendor = "amd"

    def __init__(self, name: str = "", index: int = None):
        super().__init__()
        self.dll = self.sys = self.gpu = self.ts = self.fan_i = self.gfx = self.pwr = self.perf = None
        self._refs = []
        self._held = False
        if not E.IS_WIN:
            return
        try:
            self._init(name, index)
        except Exception as e:  # будь-яка несподіванка ADLX — карта просто «не підтримується», програма живе далі
            self.last_error = f"{type(e).__name__}: {e}"
            self.close()
            self.name = ""

    def _ok(self, rc) -> bool:
        return int(rc) in ADLX_OK_CODES

    def _init(self, want: str, want_index: int = None) -> None:
        self.dll, sysp = adlx_acquire()  # 7.4: спільний сеанс із датчиком температури (AdlxMonitor)
        if not sysp:
            return
        self._held = True
        self.sys = sysp
        lst = ctypes.c_void_p()
        if not self._ok(_vcall(self.sys, SYS_GET_GPUS, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                               ctypes.byref(lst))):
            return
        self._refs.append(lst)
        n = _vcall(lst, LIST_SIZE, ctypes.c_uint, [])
        best = top = None
        for i in range(min(int(n), 8)):
            g = ctypes.c_void_p()
            if not self._ok(_vcall(lst, GPULIST_AT, ctypes.c_int, [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)],
                                   i, ctypes.byref(g))):
                continue
            self._refs.append(g)
            nm = ctypes.c_char_p()
            _vcall(g, GPU_NAME, ctypes.c_int, [ctypes.POINTER(ctypes.c_char_p)], ctypes.byref(nm))
            name = (nm.value or b"").decode("utf-8", "replace")
            if want_index is not None:
                if i == want_index:
                    best = (i, g, name)
            else:
                # 7.9 (аудит): як у AdlxMonitor — збіг назви, далі найбільша відеопам'ять. Раніше без назви (Еко)
                # бралася перша в переліку: на Ryzen із графікою це могла бути вбудована, а не Radeon RX
                vram = ctypes.c_uint(0)
                _vcall(g, GPU_TOTAL_VRAM, ctypes.c_int, [ctypes.POINTER(ctypes.c_uint)], ctypes.byref(vram))
                score = (bool(want) and want.lower() in name.lower(), int(vram.value))
                if top is None or score > top:
                    top, best = score, (i, g, name)
        if not best:
            return
        self.index, self.gpu, self.name = best
        ts = ctypes.c_void_p()
        if not self._ok(_vcall(self.sys, SYS_TUNING, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                               ctypes.byref(ts))):
            self.why = {k: "gt.why.unsupported" for k in ("fan", "power", "clock", "voltage")}
            return
        self.ts = ts
        self._refs.append(ts)
        perf = ctypes.c_void_p()
        if self._ok(_vcall(self.sys, SYS_PERF, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(perf))):
            self.perf = perf
            self._refs.append(perf)
        self._probe()

    def _supported(self, idx: int) -> bool:
        b = ctypes.c_uint8(0)
        return self._ok(_vcall(self.ts, idx, ctypes.c_int, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8)],
                               self.gpu, ctypes.byref(b))) and bool(b.value)

    def _iface(self, getter: int, iid: str):
        base = ctypes.c_void_p()
        if not self._ok(_vcall(self.ts, getter, ctypes.c_int, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                               self.gpu, ctypes.byref(base))) or not base:
            return None
        self._refs.append(base)
        out = ctypes.c_void_p()
        if not self._ok(_vcall(base, I_QUERY, ctypes.c_int, [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                               iid, ctypes.byref(out))) or not out:
            return None
        self._refs.append(out)
        return out

    def _range(self, obj, idx: int):
        r = _IntRange()
        if self._ok(_vcall(obj, idx, ctypes.c_int, [ctypes.POINTER(_IntRange)], ctypes.byref(r))):
            return int(r.minValue), int(r.maxValue), int(r.step or 1)
        return None

    def _geti(self, obj, idx: int):
        v = ctypes.c_int(0)
        return int(v.value) if self._ok(_vcall(obj, idx, ctypes.c_int, [ctypes.POINTER(ctypes.c_int)],
                                               ctypes.byref(v))) else None

    def _seti(self, obj, idx: int, value: int) -> int:
        return int(_vcall(obj, idx, ctypes.c_int, [ctypes.c_int], int(value)))

    def _probe(self) -> None:
        c, why = {}, {}
        if self._supported(TS_SUP_FAN):
            self.fan_i = self._iface(TS_GET_FAN, "IADLXManualFanTuning")
        if self.fan_i:
            sp, tp = _IntRange(), _IntRange()
            if self._ok(_vcall(self.fan_i, FAN_RANGES, ctypes.c_int, [ctypes.POINTER(_IntRange)] * 2,
                               ctypes.byref(sp), ctypes.byref(tp))):
                pts = self._fan_states()
                c["fan"] = dict(count=1, min=int(sp.minValue), max=int(sp.maxValue), tmin=int(tp.minValue),
                                tmax=int(tp.maxValue), points=len(pts), mode="native", auto=None)
        if "fan" not in c:
            why["fan"] = "gt.why.unsupported"
        if self._supported(TS_SUP_POWER):
            self.pwr = self._iface(TS_GET_POWER, "IADLXManualPowerTuning")
        rng = self._range(self.pwr, PWR_RANGE) if self.pwr else None
        if rng:
            c["power"] = dict(unit="%", min=rng[0], max=rng[1], default=0, cur=self._geti(self.pwr, PWR_GET))
        else:
            why["power"] = "gt.why.unsupported"
        if self._supported(TS_SUP_GFX):
            self.gfx = self._iface(TS_GET_GFX, "IADLXManualGraphicsTuning2")
        f = self._range(self.gfx, GFX2_MAXF_RANGE) if self.gfx else None
        v = self._range(self.gfx, GFX2_V_RANGE) if self.gfx else None
        if f:
            c["maxfreq"] = dict(min=f[0], max=f[1], step=f[2], cur=self._geti(self.gfx, GFX2_MAXF_GET))
        else:
            why["clock"] = "gt.why.amd_old" if self._supported(TS_SUP_GFX) else "gt.why.unsupported"
        if v:
            c["voltage"] = dict(min=v[0], max=v[1], step=v[2], cur=self._geti(self.gfx, GFX2_V_GET))
        else:
            why["voltage"] = "gt.why.amd_old" if self._supported(TS_SUP_GFX) else "gt.why.unsupported"
        why["offset"] = "gt.why.amd_offset"
        self.caps, self.why = c, why

    def _fan_states(self) -> list:
        lst = ctypes.c_void_p()
        if not self.fan_i or not self._ok(_vcall(self.fan_i, FAN_STATES, ctypes.c_int,
                                                 [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(lst))):
            return []
        out = []
        try:
            n = int(_vcall(lst, LIST_SIZE, ctypes.c_uint, []))
            for i in range(min(n, 16)):
                st = ctypes.c_void_p()
                if not self._ok(_vcall(lst, FLIST_AT, ctypes.c_int, [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)],
                                       i, ctypes.byref(st))):
                    continue
                t, s = self._geti(st, FSTATE_GET_TEMP), self._geti(st, FSTATE_GET_SPEED)
                _vcall(st, I_RELEASE, ctypes.c_long, [])
                out.append((t, s))
        finally:
            _vcall(lst, I_RELEASE, ctypes.c_long, [])
        return out

    def fan_curve_native(self, points) -> bool:
        """Точки кривої -> стани вентилятора драйвера (стільки ж, скільки їх у драйвера), перевірка драйвером, запис."""
        fan = self.caps.get("fan")
        if not fan:
            return False
        lst = ctypes.c_void_p()
        if not self._ok(_vcall(self.fan_i, FAN_EMPTY, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                               ctypes.byref(lst))):
            return False
        try:
            n = int(_vcall(lst, LIST_SIZE, ctypes.c_uint, []))
            pts = resample(points, spread_temps(fan["tmin"], fan["tmax"], n))
            if not n or len(pts) != n:
                return False
            for i, (t, s) in enumerate(pts):
                st = ctypes.c_void_p()
                if not self._ok(_vcall(lst, FLIST_AT, ctypes.c_int, [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)],
                                       i, ctypes.byref(st))):
                    return False
                self._seti(st, FSTATE_SET_TEMP, min(fan["tmax"], max(fan["tmin"], t)))
                self._seti(st, FSTATE_SET_SPEED, min(fan["max"], max(fan["min"], s)))
                _vcall(st, I_RELEASE, ctypes.c_long, [])
            bad = ctypes.c_int(-1)
            if not self._ok(_vcall(self.fan_i, FAN_VALID, ctypes.c_int, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)],
                                   lst, ctypes.byref(bad))):  # драйвер не прийняв точки — нічого не записуємо
                self.last_error = f"fan curve point {bad.value}"
                return False
            rc = int(_vcall(self.fan_i, FAN_SET, ctypes.c_int, [ctypes.c_void_p], lst))
            if rc == ADLX_RESET_NEEDED:
                self.last_error = tr("gt.why.amd_auto")
            return self._ok(rc)
        finally:
            _vcall(lst, I_RELEASE, ctypes.c_long, [])

    def fan_auto(self) -> bool:
        return True  # «Авто» для AMD — повернути заводську криву (restore / reset)

    def power_set(self, pct: int) -> bool:
        p = self.caps.get("power")
        if not p:
            return False
        return self._ok(self._seti(self.pwr, PWR_SET, int(min(p["max"], max(p["min"], pct)))))

    def clock_cap(self, mhz) -> bool:
        """Найвища частота. None — нічого не змінювати: верх діапазону драйвера — це вже розгін, а не заводське
        значення; заводське повертає restore() із запам'ятованого знімка."""
        f = self.caps.get("maxfreq")
        if not f:
            return False
        if mhz is None:
            return True
        return self._ok(self._seti(self.gfx, GFX2_MAXF_SET, int(min(f["max"], max(f["min"], mhz)))))

    def voltage_set(self, mv: int) -> bool:
        v = self.caps.get("voltage")
        if not v:
            return False
        return self._ok(self._seti(self.gfx, GFX2_V_SET, int(min(v["max"], max(v["min"], mv)))))

    def read(self) -> dict:
        if not (self.perf and self.gpu):
            return {}
        with _ADLX_LOCK:
            out = adlx_metrics(self.perf, self.gpu)
        if self.pwr:
            out["power_limit"] = self._geti(self.pwr, PWR_GET)
        if self.gfx and "voltage" in self.caps:
            out["voltage_set"] = self._geti(self.gfx, GFX2_V_GET)
        return out

    def snapshot(self) -> dict:
        return dict(fan=self._fan_states() if self.fan_i else [],
                    power=self._geti(self.pwr, PWR_GET) if self.pwr else None,
                    maxfreq=self._geti(self.gfx, GFX2_MAXF_GET) if self.gfx and "maxfreq" in self.caps else None,
                    voltage=self._geti(self.gfx, GFX2_V_GET) if self.gfx and "voltage" in self.caps else None)

    def restore(self, snap: dict) -> bool:
        ok = True
        # 7.8 (аудит): нечислові значення зі settings.json — заводське скидання замість винятку посеред відновлення
        if any(snap.get(k) is not None and _num(snap.get(k), None) is None for k in ("voltage", "maxfreq", "power")):
            return self.reset()
        if snap.get("voltage") is not None:
            ok = self.voltage_set(int(_num(snap["voltage"], 0))) and ok
        if snap.get("maxfreq") is not None:
            ok = self.clock_cap(int(_num(snap["maxfreq"], 0))) and ok
        if snap.get("power") is not None:
            ok = self.power_set(int(_num(snap["power"], 0))) and ok
        fan = [p for p in snap.get("fan") or [] if p[0] is not None and p[1] is not None]
        if fan and self.caps.get("fan"):
            ok = self._fan_exact(fan) and ok
        return ok

    def _fan_exact(self, pts) -> bool:
        fan = self.caps.get("fan") or {}
        try:
            # 7.1.1: знімок лежить у settings.json (дані, які могла змінити будь-яка програма) — лише числа в межах
            # драйвера, і перед записом точки перевіряє сам драйвер (FAN_VALID), як і для кривої користувача
            pts = [(int(min(fan["tmax"], max(fan["tmin"], int(t)))), int(min(fan["max"], max(fan["min"], int(s)))))
                   for t, s in pts]
        except (TypeError, ValueError, KeyError):
            return False
        lst = ctypes.c_void_p()
        if not self._ok(_vcall(self.fan_i, FAN_EMPTY, ctypes.c_int, [ctypes.POINTER(ctypes.c_void_p)],
                               ctypes.byref(lst))):
            return False
        try:
            n = int(_vcall(lst, LIST_SIZE, ctypes.c_uint, []))
            if n != len(pts):
                return False
            for i, (t, s) in enumerate(pts):
                st = ctypes.c_void_p()
                if not self._ok(_vcall(lst, FLIST_AT, ctypes.c_int, [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)],
                                       i, ctypes.byref(st))):
                    return False
                self._seti(st, FSTATE_SET_TEMP, t)
                self._seti(st, FSTATE_SET_SPEED, s)
                _vcall(st, I_RELEASE, ctypes.c_long, [])
            bad = ctypes.c_int(-1)
            if not self._ok(_vcall(self.fan_i, FAN_VALID, ctypes.c_int, [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)],
                                   lst, ctypes.byref(bad))):
                self.last_error = f"fan curve point {bad.value}"
                return False
            return self._ok(_vcall(self.fan_i, FAN_SET, ctypes.c_int, [ctypes.c_void_p], lst))
        finally:
            _vcall(lst, I_RELEASE, ctypes.c_long, [])

    def reset(self) -> bool:
        """Заводські налаштування розгону цієї карти (те саме, що «Скинути» в Adrenalin)."""
        if not (self.ts and self.gpu):
            return False
        return self._ok(_vcall(self.ts, TS_RESET, ctypes.c_int, [ctypes.c_void_p], self.gpu))

    def close(self) -> None:
        for r in reversed(self._refs):
            try:
                if r:
                    _vcall(r, I_RELEASE, ctypes.c_long, [])
            except Exception:
                pass
        self._refs = []
        if self._held:  # 7.4: сеанс спільний — завершує його останній, хто відпустив
            self._held = False
            adlx_release()
        self.sys = None


# ── демо й тести ──
class DemoTuner(Tuner):
    """Відеокарта для демо поза Windows і для тестів: проста теплова модель, усі налаштування, збій вище порогу
    зсуву/нижче порогу напруги (unstable_at) — так перевіряється автопідбір."""

    def __init__(self, vendor: str = "nvidia", name: str = "", unstable_at: int = 165):
        super().__init__()
        self.vendor = vendor
        self.name = name or ("NVIDIA GeForce RTX 4070 (demo)" if vendor == "nvidia" else "AMD Radeon RX 7800 XT (demo)")
        self.unstable_at = unstable_at
        self.temp, self.load = 45.0, 0.0
        self.fan, self.fan_manual = 30, False
        self.calls = []
        if vendor == "nvidia":
            self.caps = dict(fan=dict(count=2, min=30, max=100, mode="manual", auto=True),
                             power=dict(unit="W", min=100, max=240, default=200, cur=200),
                             clock=dict(max=2610, min=300, cur=None), offset=dict(min=-1000, max=1000, cur=0))
            self.why = dict(voltage="gt.why.nv_voltage")
            self.state = dict(power=200, offset=0, clock=None)
        else:
            self.caps = dict(fan=dict(count=1, min=20, max=100, tmin=25, tmax=95, points=5, mode="native", auto=None),
                             power=dict(unit="%", min=-10, max=15, default=0, cur=0),
                             maxfreq=dict(min=500, max=2600, step=1, cur=2430),
                             voltage=dict(min=700, max=1150, step=5, cur=1150))
            self.why = dict(offset="gt.why.amd_offset")
            self.state = dict(power=0, maxfreq=2430, voltage=1150, fan=[(40, 25), (55, 35), (70, 50), (80, 70),
                                                                        (90, 100)])

    def stable(self) -> bool:
        if self.vendor == "nvidia":
            return self.state["offset"] < self.unstable_at
        return self.state["voltage"] > 1150 - self.unstable_at

    def read(self) -> dict:
        watts = 200.0 * (0.25 + 0.75 * self.load)
        if self.vendor == "nvidia":
            watts *= max(0.6, 1 - self.state["offset"] / 1000.0) if self.state["clock"] else 1.0
            watts = min(watts, self.state["power"])
        else:
            watts *= (self.state["voltage"] / 1150.0) ** 2
        target = 35 + watts * 0.28 - self.fan * 0.12
        self.temp += (target - self.temp) * 0.3
        if not self.fan_manual:
            self.fan = int(min(100, max(30, (self.temp - 30) * 1.6)))
        out = dict(temp=round(self.temp, 1), fan=self.fan, rpm=self.fan * 30, power=round(watts, 1),
                   clock=2610 if not self.state.get("clock") else self.state["clock"], util=int(self.load * 100),
                   fan_auto=not self.fan_manual, power_limit=self.state["power"])
        if self.vendor == "nvidia":
            out["offset"] = self.state["offset"]
        return out

    def fan_set(self, pct: int) -> bool:
        self.calls.append(("fan", pct))
        self.fan, self.fan_manual = int(pct), True
        return True

    def fan_auto(self) -> bool:
        self.calls.append(("fan_auto",))
        self.fan_manual = False
        return True

    def fan_curve_native(self, points) -> bool:
        if self.vendor != "amd":
            return False
        f = self.caps["fan"]
        self.state["fan"] = resample(points, spread_temps(f["tmin"], f["tmax"], f["points"]))
        self.calls.append(("curve", tuple(self.state["fan"])))
        return True

    def power_set(self, value: int) -> bool:
        p = self.caps["power"]
        self.state["power"] = int(min(p["max"], max(p["min"], value)))
        self.calls.append(("power", self.state["power"]))
        return True

    def clock_cap(self, mhz) -> bool:
        if self.vendor == "nvidia":
            self.state["clock"] = mhz
        elif mhz is not None:  # як і AdlxTuner: None для AMD — нічого не змінювати
            self.state["maxfreq"] = mhz
        self.calls.append(("clock", mhz))
        return True

    def offset_set(self, mhz: int) -> bool:
        if self.vendor != "nvidia":
            return False
        self.state["offset"] = int(mhz)
        self.calls.append(("offset", mhz))
        return True

    def voltage_set(self, mv: int) -> bool:
        if self.vendor != "amd":
            return False
        v = self.caps["voltage"]
        self.state["voltage"] = int(min(v["max"], max(v["min"], mv)))
        self.calls.append(("voltage", self.state["voltage"]))
        return True

    def snapshot(self) -> dict:
        return dict(self.state)

    def restore(self, snap: dict) -> bool:
        self.fan_auto()
        self.state.update({k: v for k, v in snap.items() if k in self.state})
        self.calls.append(("restore",))
        return True

    def reset(self) -> bool:
        if self.vendor == "nvidia":
            return self.restore(dict(power=self.caps["power"]["default"], offset=0, clock=None))
        return self.restore(dict(power=0, maxfreq=2430, voltage=1150))


def open_tuner(gpu_name: str = "", vendor: str = "", index: int = None) -> Tuner:
    """Відеокарта, якою можна керувати: NVIDIA (NVML), AMD (ADLX); поза Windows — демо. Нічого не знайдено —
    порожній Tuner (ok() == False), причину видно в why. vendor + index — саме та карта (ключ Tuner.key)."""
    if not E.IS_WIN:
        return DemoTuner(vendor or ("amd" if "amd" in (gpu_name or "").lower() or "radeon" in (gpu_name or "").lower()
                                    else "nvidia"), gpu_name)
    low = (gpu_name or "").lower()
    order = (AdlxTuner, NvmlTuner) if ("amd" in low or "radeon" in low) else (NvmlTuner, AdlxTuner)
    if vendor in ("nvidia", "amd"):
        order = (NvmlTuner,) if vendor == "nvidia" else (AdlxTuner,)
    for cls in order:
        try:
            t = cls(gpu_name, index=index) if index is not None else cls(gpu_name)
        except Exception:
            continue
        if t.ok():
            return t
        t.close()
    t = Tuner()
    t.why = {k: "gt.why.no_gpu" for k in ("fan", "power", "clock", "voltage", "offset")}
    return t


# ───────────────────────── стан, журнал, запуск ─────────────────────────
JOURNAL_PREFIX = "gpu.tune:"


def journal_id(t: Tuner) -> str:
    return f"{JOURNAL_PREFIX}{t.vendor}:{t.index}"


def _reset_args(t: Tuner) -> list:
    args = ["--gpu-reset", f"--vendor={t.vendor}", f"--index={int(t.index)}"]
    uuid = getattr(t, "uuid", "") or ""
    if uuid and all(c.isalnum() or c == "-" for c in uuid):
        args.append(f"--uuid={uuid}")
    return args


def reset_command(t: Tuner) -> str:
    """Скрипт PowerShell для запису журналу (тип ps): OptimaX сама повертає заводські значення цієї карти (і з
    OptimaX-Rescue.cmd). 7.1.1: раніше це був рядок для cmd /c із list2cmdline — шлях без пробілів не брався в
    лапки, тож «C:\\Users\\Tom&Jerry\\…» розривав команду на дві (а % підставляв змінні). Тут шлях і аргументи —
    рядки PowerShell (E._psq), запуск — Process.Start без оболонки, з очікуванням коду завершення."""
    import gpubench as GB
    cmd = GB.self_command()
    exe, args = cmd[0], subprocess.list2cmdline(cmd[1:] + _reset_args(t))
    return ("$i=New-Object Diagnostics.ProcessStartInfo;"
            f"$i.FileName={E._psq(exe)};$i.Arguments={E._psq(args)};$i.UseShellExecute=$false;"
            "$p=[Diagnostics.Process]::Start($i);$p.WaitForExit();exit $p.ExitCode")


TEST_MODE = True  # 6.15: розділ у тестовому режимі — вмикається лише самим користувачем (enabled у налаштуваннях)


def state(cfg) -> dict:
    return dict(cfg["gpu_tune"] or {})


def enabled(cfg) -> bool:
    """Тестовий режим: поки користувач не ввімкнув розділ, OptimaX не завантажує NVML / ADLX і нічого не застосовує."""
    return not TEST_MODE or bool(state(cfg).get("enabled"))


# МГц: межа зсуву частоти NVIDIA для профілю з settings.json — найбільше, що дають повзунок (300) чи автопідбір
OFFSET_LIMIT = max(300, TUNE_STEP_MHZ * TUNE_MAX_STEPS)


def save_state(cfg, st: dict) -> None:
    cfg["gpu_tune"] = st


STOCK_FILE = "gpu_stock.json"


def _stock_path() -> str:
    return os.path.join(E.admin_dir("state"), STOCK_FILE)


def _stock_all() -> dict:
    try:
        with open(_stock_path(), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def trusted_stock(t: Tuner):
    """7.8 (аудит): заводські значення карти з %ProgramData%\\OptimaX\\state (пише лише OptimaX з правами
    адміністратора, знято з драйвера перед першою зміною). Копія в settings.json — лише для показу: будь-яка програма
    користувача могла вписати туди «заводську» напругу на верху діапазону драйвера, і відновлення чи межа
    андервольту з неї давали б перенапругу. -> dict або None."""
    snap = _stock_all().get(t.key)
    return snap if isinstance(snap, dict) else None


def _stock_put(t: Tuner, snap) -> None:
    d = _stock_all()
    if snap is None:
        if d.pop(t.key, None) is None:
            return
    elif t.key in d:
        return
    else:
        d[t.key] = snap
    try:
        E._write_atomic(_stock_path(), d, durable=True)
    except (OSError, ValueError):
        pass


def _stock_limit(t: Tuner, field: str):
    """Межа для значення з settings.json: заводське із захищеної копії, інакше — те, що драйвер показує зараз
    (не вище за поточне — без захищеної копії «заводське» не відоме)."""
    src = trusted_stock(t)
    if src is None:
        try:
            src = t.snapshot()
        except Exception:
            src = {}
    return _num((src or {}).get(field), None)


def remember_original(cfg, t: Tuner) -> dict:
    """Заводські (до OptimaX) значення карти — лише перед першою зміною; повторні зміни їх не перезаписують.
    Запис журналу «OptimaX.exe --gpu-reset» — щоб відкат усього й OptimaX-Rescue.cmd повертали карту."""
    st = state(cfg)
    orig = dict(st.get("orig") or {})
    if t.key not in orig:
        orig[t.key] = t.snapshot()
        st["orig"] = orig
        save_state(cfg, st)
        _stock_put(t, orig[t.key])
    tid = journal_id(t)
    if not E.DRY_RUN and not E.JOURNAL.has(tid):
        try:
            E.JOURNAL.put(tid, [{"t": "ps", "c": reset_command(t)}], title=tr("gt.journal", gpu=t.name),
                          group="gpu")
        except Exception as e:  # журнал недоступний — змін не робимо (без запису їх не було б як повернути)
            raise RuntimeError(tr("gt.err.journal", e=e))
    return orig[t.key]


_MARKED = [False]  # позначку «перевіряється» поставив саме цей запуск OptimaX


def mark_pending(cfg, t: Tuner, what: str) -> None:
    st = state(cfg)
    st["pending"] = dict(key=t.key, what=what, ts=int(time.time()))
    _MARKED[0] = True
    save_state(cfg, st)


def clear_pending(cfg) -> None:
    st = state(cfg)
    if st.pop("pending", None) is not None:
        save_state(cfg, st)


def restore_snapshot(t: Tuner, from_settings):
    """Що відновлювати: захищена копія; без неї AMD — заводське скидання драйвера (напруга й частота зі settings.json
    не перевірні), NVIDIA — копія з settings.json (зсув і потужність там обмежені при відновленні)."""
    snap = trusted_stock(t)
    if snap is not None:
        return snap
    return None if t.vendor == "amd" else from_settings


def restore_original(cfg, t: Tuner, drop_journal: bool = True) -> bool:
    """Повернути заводські значення карти (із запам'ятованих, інакше — типові драйвера) і прибрати запис журналу."""
    st = state(cfg)
    snap = restore_snapshot(t, (st.get("orig") or {}).get(t.key))
    ok = t.restore(snap) if snap else t.reset()
    if ok:
        _stock_put(t, None)
        st.get("orig", {}).pop(t.key, None)
        st.pop("pending", None)
        st.pop("tuning", None)  # 7.5.1: інакше позначка «йде перевірка» після закриття посеред неї лишалася назавжди
        st["active"] = False
        save_state(cfg, st)
        if drop_journal and not E.DRY_RUN and E.JOURNAL.has(journal_id(t)):
            try:
                E.JOURNAL.pop(journal_id(t))
            except Exception:
                pass
    return ok


def apply_profile(cfg, t: Tuner, prof: dict, log=lambda *_: None) -> dict:
    """Застосувати профіль: потужність, обмеження частоти, зсув / напруга, крива вентилятора драйвера (AMD).
    Крива вентилятора NVIDIA — FanController (працює, поки працює OptimaX). -> {що: True/False}."""
    res = {}
    remember_original(cfg, t)
    risky = any(prof.get(k) not in (None, 0) for k in ("offset", "voltage")) or prof.get("clock") is not None
    if risky:
        mark_pending(cfg, t, "apply")
    # 7.8 (аудит): числа профілю (settings.json — дані) — через _num: рядок чи список раніше валив застосування
    # профілю посередині, коли частину вже змінено
    if prof.get("power") is not None and "power" in t.caps:
        pw = _num(prof["power"], None)
        res["power"] = pw is not None and t.power_set(int(pw))
    if "clock" in prof and ("clock" in t.caps or "maxfreq" in t.caps):
        ck = prof.get("clock")
        ck = None if ck is None else _num(ck, None)
        res["clock"] = (ck is not None or prof.get("clock") is None) and t.clock_cap(None if ck is None else int(ck))
    if prof.get("offset") is not None and "offset" in t.caps:
        # 7.5.1: профіль лежить у settings.json, який може переписати будь-яка програма користувача, а застосовує його
        # адміністратор під час запуску — не більше, ніж дають повзунок сторінки чи автопідбір
        res["offset"] = t.offset_set(max(-OFFSET_LIMIT, min(OFFSET_LIMIT, int(_num(prof["offset"], 0)))))
    if prof.get("voltage") is not None and "voltage" in t.caps:
        # 7.8 (аудит): лише андервольт — не вище заводської напруги (верх діапазону драйвера AMD — уже перенапруга)
        # Межа — із захищеної копії (trusted_stock), а не з settings.json: туди «заводську» напругу могла вписати
        # будь-яка програма користувача
        mv = _num(prof["voltage"], None)
        stock = _stock_limit(t, "voltage")
        if mv is not None and stock:
            mv = min(mv, stock)
        res["voltage"] = mv is not None and t.voltage_set(int(mv))
    fan = prof.get("fan") or {}
    if fan.get("mode") in ("curve", "fixed") and (t.caps.get("fan") or {}).get("mode") == "native":
        pts = fan.get("curve") if fan["mode"] == "curve" else [(40, fan.get("fixed") or 50),
                                                               (FAN_FORCE_TEMP - 1, fan.get("fixed") or 50)]
        res["fan"] = t.fan_curve_native(pts or CURVE_PRESETS["balanced"])
    st = state(cfg)
    st.update(active=True, profile=dict(prof, gpu=t.key), applied_ts=int(time.time()))
    save_state(cfg, st)
    for k, ok in res.items():
        log(("  ✓ " if ok else "  ✗ ") + tr(f"gt.part.{k}") + ("" if ok else f" — {t.last_error}"))
    return res


def uv_cap(t: Tuner) -> int:
    """Межа частоти для андервольту NVIDIA зсувом: паспортний boost, якщо драйвер його дав, інакше — найвища."""
    c = t.caps["clock"]
    return int(c.get("boost") or c["max"])


def profile_live(t: Tuner, prof: dict) -> bool:
    """7.5.1: чи стоять на карті зараз значення профілю (зсув, напруга, потужність). Перевіряти стабільність має сенс
    лише тоді: після збою чи перезавантаження карта на заводських, а повзунки показують профіль."""
    try:
        snap = t.snapshot() or {}
    except Exception:
        return False
    for k in ("offset", "voltage", "power"):
        want, have = prof.get(k), snap.get(k)
        if want is not None and have is not None and abs(int(want) - int(have)) > 1:
            return False
    return True


def confirm_stable(cfg) -> bool:
    """Позначку «перевіряється» знімаємо, коли після зміни минуло CONFIRM_SECONDS без збою."""
    st = state(cfg)
    p = st.get("pending")
    # 7.9 (аудит): позначку з минулого запуску лишаємо для startup(): після збою драйвер ще міг бути не готовий, вона
    # ставала «стабільно», і той самий андервольт, що звалив ПК, застосовувався знову
    if p and _MARKED[0] and not st.get("tuning") and time.time() - (p.get("ts") or 0) >= CONFIRM_SECONDS:
        clear_pending(cfg)
        return True
    return False


def startup(cfg, log=lambda *_: None) -> dict:
    """Під час запуску OptimaX: якщо минулого разу зміну частоти/напруги не підтвердили (збій) — заводські значення
    й без автозастосування; інакше, якщо ввімкнено й профіль перевірено, — застосувати профіль.
    -> {"crashed": bool, "applied": bool, "tuner": Tuner|None}"""
    st = state(cfg)
    out = dict(crashed=False, applied=False, tuner=None)
    if not st.get("pending") and not (st.get("on_start") and st.get("profile") and enabled(cfg)):
        return out
    prof = st.get("profile") or {}
    # 7.1.1: після збою — саме та карта, яку змінювали (позначка «перевіряється»), а не карта з профілю
    key = (st.get("pending") or {}).get("key") or prof.get("gpu") or "::"
    vendor, idx, name = (str(key).split(":", 2) + ["", ""])[:3]
    t = SESSION.open(name, vendor=vendor, index=int(idx) if idx.isdigit() else None)
    out["tuner"] = t
    if not t.ok():
        return out
    if st.get("pending"):
        out["crashed"] = True
        restore_original(cfg, t)
        st = state(cfg)
        st["on_start"] = False
        save_state(cfg, st)
        log(tr("gt.log.crashed"))
        return out
    if prof.get("gpu") and t.key != prof["gpu"]:
        # 7.9 (аудит): під тим самим номером уже інша карта — чужий «перевірений» андервольт і ліміт їй не годяться
        st["on_start"] = False
        save_state(cfg, st)
        log(tr("gt.log.other_card"))
        return out
    if st.get("on_start") and prof.get("verified"):
        apply_profile(cfg, t, prof, log)
        out["applied"] = True
    return out


PCI_VENDOR = {"nvidia": "VEN_10DE", "amd": "VEN_1002"}


def _vendor_gone(vendor: str) -> bool:
    """У PnP є відеокарти, але жодної цього виробника. Перелік не прочитався — «не знаємо», тобто False."""
    if vendor not in PCI_VENDOR:
        return False
    ids = [str(d.get("id") or "").upper() for d in E.pnp_devices(("Display",))]
    return bool(ids) and not any(PCI_VENDOR[vendor] in i for i in ids)


def reset_main(argv) -> int:
    """OptimaX.exe --gpu-reset --vendor=… --index=… — запис журналу й OptimaX-Rescue.cmd: заводські значення карти.
    Налаштування OptimaX тут лише читаються (заводські значення); стан «активно» прибере сама програма, побачивши,
    що запису журналу більше немає."""
    a = {k[2:]: v for k, _, v in (x.partition("=") for x in argv) if k.startswith("--")}
    vendor, index = a.get("vendor", ""), int(a.get("index") or 0)
    import features as F
    t = None
    try:
        if vendor == "amd":
            t = AdlxTuner(index=index)
        elif vendor == "nvidia":
            # 7.1.1: за номером NVML (і UUID), а не за назвою — з двома однаковими картами назва вела на першу.
            # UUID не знайшовся (карту замінили) — заводські значення тому, що стоїть під цим номером.
            t = NvmlTuner(index=index, uuid=a.get("uuid", ""))
            if not t.ok() and a.get("uuid"):
                t.close()
                t = NvmlTuner(index=index)
        if t is None or not t.ok():
            # 7.9 (аудит): карту замінили на іншого виробника — скидати нічого, інакше запис журналу не зникне ніколи
            return 0 if _vendor_gone(vendor) else 2
        snap = restore_snapshot(t, ((F.CFG["gpu_tune"] or {}).get("orig") or {}).get(t.key))
        return 0 if (t.restore(snap) if snap else t.reset()) else 1
    finally:
        if t is not None:
            t.close()


def sync_with_journal(cfg) -> bool:
    """Запис журналу відкотили (відкат усього, OptimaX-Rescue.cmd) — значить, карта вже заводська: стан «активно»,
    профіль під час запуску й запам'ятовані значення прибираємо. -> True, якщо щось змінилося."""
    st = state(cfg)
    if not st.get("active") or E.DRY_RUN:  # у режимі перегляду записів журналу немає й не має бути
        return False
    if any(tid.startswith(JOURNAL_PREFIX) for tid in E.JOURNAL.newest_first()):
        return False
    st.update(active=False, on_start=False, orig={})
    st.pop("pending", None)
    save_state(cfg, st)
    try:  # карту вже повернув відкат — захищені копії більше не потрібні
        os.remove(_stock_path())
    except OSError:
        pass
    return True


# ───────────────────────── вентилятори NVIDIA: крива й сторож ─────────────────────────
class FanController:
    """Крива OptimaX для карт, де драйвер сам кривої не тримає (NVIDIA): раз на FAN_TICK с — температура -> швидкість.
    Будь-яка помилка FAN_FAILS разів поспіль, зупинка чи закриття програми — вентилятори повертаються драйверу.
    Сторожовий процес (--gpu-watchdog) робить те саме, якщо OptimaX зникла, не встигнувши цього зробити."""

    def __init__(self, tuner: Tuner, curve=None, fixed: int = None, watchdog: bool = True):
        fan = tuner.caps.get("fan") or {}
        self.t = tuner
        self.curve = FanCurve(curve, fan.get("min", 0), fan.get("max", 100)) if curve else None
        self.fixed = None if fixed is None else int(min(fan.get("max", 100), max(FAN_MIN_SAFE, fixed)))
        if self.curve is None and self.fixed is None:
            raise ValueError("curve or fixed")
        self.sent = None
        self.stop_ev = threading.Event()
        self.thread = None
        self.fails = 0
        self.last = {}
        self.error = ""
        self.wd = None
        self.use_watchdog = watchdog and E.IS_WIN and tuner.vendor == "nvidia"

    @property
    def running(self) -> bool:
        return bool(self.thread and self.thread.is_alive())

    def start(self) -> None:
        if self.use_watchdog:
            self.wd = start_watchdog(self.t)
        self.thread = threading.Thread(target=self._loop, name="OptimaX-fan", daemon=True)
        self.thread.start()

    def step(self) -> None:
        """Один крок (і для тестів): фіксована швидкість чи крива; від FAN_FORCE_TEMP — 100 % в обох режимах."""
        r = self.t.read()
        self.last = r
        temp = r.get("temp")
        if self.curve is not None:
            speed = self.curve.update(temp)
        else:
            want = 100 if temp is None or temp >= FAN_FORCE_TEMP else self.fixed
            speed = None if want == self.sent else want
        if speed is not None:
            if not self.t.fan_set(speed):
                raise RuntimeError(self.t.last_error or "fan_set")
            self.sent = speed

    def _loop(self) -> None:
        try:
            while not self.stop_ev.is_set():
                try:
                    self.step()
                    self.fails = 0
                except Exception as e:
                    self.fails += 1
                    self.error = str(e)[:200]
                    if self.fails >= FAN_FAILS:
                        break
                self.stop_ev.wait(FAN_TICK)
        finally:
            self.t.fan_auto()
            stop_watchdog(self.wd)
            self.wd = None

    def stop(self, wait: float = 3.0) -> None:
        self.stop_ev.set()
        if self.thread:
            self.thread.join(wait)
        if self.thread is None or not self.thread.is_alive():
            stop_watchdog(self.wd)
            self.wd = None


def start_watchdog(t: Tuner):
    """Окремий процес: чекає, доки OptimaX завершиться, і тоді повертає вентилятори NVIDIA драйверу."""
    import gpubench as GB
    cmd = GB.self_command() + ["--gpu-watchdog", f"--parent={os.getpid()}", f"--name={t.name}",
                               f"--index={int(t.index)}"]
    uuid = getattr(t, "uuid", "") or ""
    if uuid and all(c.isalnum() or c == "-" for c in uuid):
        cmd.append(f"--uuid={uuid}")
    here = None if getattr(sys, "frozen", False) else optimax_path.ROOT
    try:
        return subprocess.Popen(cmd, cwd=here, creationflags=E.CREATE_NO_WINDOW if E.IS_WIN else 0,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def stop_watchdog(proc) -> None:
    if proc is None:
        return
    try:
        proc.kill()
        proc.wait(3)
    except Exception:
        pass


def watchdog_main(argv) -> int:
    """OptimaX.exe --gpu-watchdog --parent=<pid> --name=<карта>: чекає на завершення OptimaX, тоді — вентилятори
    драйверу. Батьківський процес, зупиняючи криву нормально, сам повертає вентилятори й завершує сторожа."""
    a = {k[2:]: v for k, _, v in (x.partition("=") for x in argv) if k.startswith("--")}
    pid = int(a.get("parent") or 0) & 0xFFFFFFFF
    if E.IS_WIN and pid:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = ctypes.c_void_p
        k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k32.WaitForSingleObject.restype = ctypes.c_uint32
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        h = k32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if h:
            while k32.WaitForSingleObject(h, 1000) == 0x102:  # WAIT_TIMEOUT — OptimaX ще працює; інше — завершилась
                pass
            k32.CloseHandle(ctypes.c_void_p(h))
    # 7.1.1: та сама карта за номером і UUID (стара команда без них — за назвою, як раніше)
    idx = a.get("index", "")
    t = NvmlTuner(index=int(idx), uuid=a.get("uuid", "")) if idx.isdigit() else NvmlTuner(a.get("name") or "")
    try:
        return 0 if t.ok() and t.fan_auto() else 1
    finally:
        t.close()


class Session:
    """Відеокарта на рівні програми: одна відкрита карта, режим вентиляторів, завершення разом з OptimaX."""

    def __init__(self):
        self.tuner = None
        self.fans = None
        self.run = None  # стрес-тест перевірки чи автопідбору, що зараз іде (для on_quit)
        self.lock = threading.RLock()

    def open(self, gpu_name: str = "", vendor: str = "", index: int = None) -> Tuner:
        with self.lock:
            other = self.tuner is not None and self.tuner.ok() and (
                (gpu_name and gpu_name.lower() not in (self.tuner.name or "").lower())
                or (index is not None and (self.tuner.vendor, self.tuner.index) != (vendor, index)))
            # 7.5.1: карту не відкрито (NVML ще не готовий під час входу, карту замінили) — пробуємо ще раз, а не
            # тримаємо порожній Tuner до кінця роботи
            if self.tuner is None or other or not self.tuner.ok():
                new = None
                if other:
                    # 7.9 (аудит): DXGI і NVML звуть ту саму карту по-різному («GTX 1060 6GB» / «P106-100») — закриття
                    # сеансу мовчки зупиняло криву вентиляторів. Спершу відкриваємо й порівнюємо ключ
                    new = open_tuner(gpu_name, vendor, index) if index is not None else open_tuner(gpu_name)
                    if new.ok() and new.key == self.tuner.key:
                        new.close()
                        return self.tuner
                self.close()
                if new is None:
                    new = open_tuner(gpu_name, vendor, index) if index is not None else open_tuner(gpu_name)
                self.tuner = new
            return self.tuner

    def set_fans(self, cfg, mode: str, curve=None, fixed: int = None) -> bool:
        """auto — драйверу; curve / fixed — NVIDIA: крива OptimaX у потоці + сторож; AMD: точки драйвера."""
        with self.lock:
            t = self.tuner
            if t is None or not t.ok() or "fan" not in t.caps:
                return False
            self.stop_fans()
            native = t.caps["fan"].get("mode") == "native"
            if mode == "auto":
                if native:
                    # 7.9 (аудит): заводська крива — лише із захищеної копії; settings.json переписує будь-хто
                    snap = (trusted_stock(t) or {}).get("fan")
                    if snap:
                        return t.restore(dict(fan=snap))
                    # копії немає: якщо ми нічого не міняли — вже «Авто», інакше чесно «не вдалося» (є «Скинути»)
                    return not (state(cfg).get("orig") or {}).get(t.key)
                return t.fan_auto()
            remember_original(cfg, t)
            if native:
                pts = curve if mode == "curve" else [(40, fixed), (FAN_FORCE_TEMP - 1, fixed)]
                return t.fan_curve_native(pts or CURVE_PRESETS["balanced"])
            self.fans = FanController(t, curve=curve if mode == "curve" else None,
                                      fixed=fixed if mode == "fixed" else None)
            self.fans.start()
            return True

    def stop_fans(self) -> None:
        with self.lock:
            if self.fans is not None:
                self.fans.stop()
                self.fans = None

    def fans_running(self) -> bool:
        return bool(self.fans and self.fans.running)

    def close(self) -> None:
        with self.lock:
            self.stop_fans()
            if self.tuner is not None:
                self.tuner.close()
                self.tuner = None


SESSION = Session()


def on_quit() -> None:
    """Чисте закриття OptimaX. Перевірка чи автопідбір ще йдуть — зупинити й повернути заводські значення (інакше
    зсув, що саме перевірявся, лишався на карті). Інакше позначку «перевіряється» знімаємо: збою не було, а наступний
    запуск раніше казав «був збій» і вимикав автозастосування."""
    import features as F
    run, SESSION.run = SESSION.run, None
    if run is not None:
        run.stop()
    st = state(F.CFG)
    tuning = st.get("tuning")
    if not tuning:
        if _MARKED[0] and (st.get("pending") or {}).get("what") == "apply":
            clear_pending(F.CFG)
        return
    vendor, idx, name = (str(tuning.get("key") or "::").split(":", 2) + ["", ""])[:3]
    SESSION.stop_fans()
    t = SESSION.open(name, vendor=vendor, index=int(idx) if idx.isdigit() else None)
    if not t.ok():
        return  # позначки лишаються — наступний запуск поверне заводські
    locked = E.CHANGE_LOCK.acquire(timeout=5)  # відкат важливіший: не дочекались — однаково повертаємо
    try:
        restore_original(F.CFG, t)
    finally:
        if locked:
            E.CHANGE_LOCK.release()


def startup_fans(cfg) -> bool:
    """Після startup(): крива вентиляторів NVIDIA з профілю, якщо профіль застосовано під час запуску."""
    st = state(cfg)
    prof = st.get("profile") or {}
    fan = prof.get("fan") or {}
    if not (st.get("active") and st.get("on_start") and fan.get("mode") in ("curve", "fixed")):
        return False
    t = SESSION.open((prof.get("gpu") or "::").split(":", 2)[-1])
    if not t.ok() or (t.caps.get("fan") or {}).get("mode") == "native":
        return False  # AMD: точки вже в драйвері
    return SESSION.set_fans(cfg, fan["mode"], fan.get("curve"), fan.get("fixed"))


# ───────────────────────── автопідбір андервольту ─────────────────────────
TUNE_HANG_GRACE = 120  # с понад тривалість кроку: тест так і не завершився — вважаємо збоєм (зависання драйвера)


def wrong_gpu(res: dict, vendor: str = "") -> bool:
    """7.1.1: стрес-тест малювала не та карта, яку налаштовуємо: NVIDIA простоювала (idle_gpu), OpenGL віддав іншу
    карту (render_match == other) чи лічильники GPU Engine показали іншу (gpu_check: wrong)."""
    res = res or {}
    idle = bool(res.get("idle_gpu"))
    if idle and vendor == "amd":
        # 7.9 (аудит): налаштовуємо Radeon, а в ПК є ще й NVIDIA — її простій під час тесту Radeon і є нормою; без
        # цього автопідбір і перевірка на такому ПК завжди закінчувалися «тест малювала інша карта»
        import gpuselect as GS
        idle = GS.gl_vendor(res.get("renderer") or "") != "amd"
    return idle or res.get("render_match") == "other" or \
        (res.get("gpu_check") or {}).get("status") == "wrong"


def run_ok(st: dict, vendor: str = "") -> tuple:
    """Підсумок стрес-тесту для автопідбору й перевірки -> (стабільно?, причина невдачі або "").
    vendor — чию карту налаштовуємо; без нього — відкрита карта сеансу (SESSION)."""
    res = (st or {}).get("result") or {}
    vendor = vendor or getattr(SESSION.tuner, "vendor", "")
    if (st or {}).get("state") == "done" and wrong_gpu(res, vendor):
        return False, "gt.tune.wrong_gpu"
    ok = (st or {}).get("state") == "done" and res.get("verdict") not in ("errors", "crash") and not res.get("errors")
    return ok, ""


class AutoTune:
    """Пошук андервольту кроками зі стрес-тестом на кожному.

    NVIDIA: частота обмежена заводською найвищою (продуктивність та сама), зсув кривої росте на TUNE_STEP_MHZ —
    чим більший зсув, тим нижча напруга на цій частоті. AMD: напруга знижується на TUNE_STEP_MV. Перша помилка
    (кадр не збігся до біта, збій тесту чи драйвера) — відступ на TUNE_BACKOFF_STEPS кроки й фінальна перевірка
    TUNE_VERIFY_SECONDS. Будь-що пішло не так — заводські значення.

    run_fn(seconds) -> об'єкт тесту з poll()/stop()/cleanup() (gpubench.start); tick() викликає інтерфейс."""

    def __init__(self, cfg, tuner: Tuner, run_fn, log=lambda *_: None, step_s: int = TUNE_STEP_SECONDS,
                 verify_s: int = TUNE_VERIFY_SECONDS):
        self.cfg, self.t, self.run_fn, self.log = cfg, tuner, run_fn, log
        self.step_s, self.verify_s = step_s, verify_s
        self.kind = "offset" if "offset" in tuner.caps and "clock" in tuner.caps else \
            "voltage" if "voltage" in tuner.caps else ""
        self.phase = "idle"   # baseline -> step -> verify -> done | failed | cancelled
        self.value = 0        # поточний зсув (МГц) або зниження напруги (мВ)
        self.good = 0
        self.steps = []       # [{value, ok, power, temp, score}]
        self.run = None
        self.samples = []
        self.result = None
        self.stopped = False
        self.base_mv = 0

    @property
    def supported(self) -> bool:
        return bool(self.kind)

    def _apply(self, value: int) -> bool:
        if self.kind == "offset":
            return self.t.clock_cap(uv_cap(self.t)) and self.t.offset_set(value)
        return self.t.voltage_set(self.base_mv - value)

    def start(self) -> None:
        """Заводські значення (з них — базовий замір), позначка «перевіряється», перший стрес-тест."""
        if not self.supported:
            raise RuntimeError(tr("gt.tune.unsupported"))
        orig = remember_original(self.cfg, self.t) or {}
        v = self.t.caps.get("voltage") or {}
        self.base_mv = int(_num(orig.get("voltage"), 0) or v.get("cur") or v.get("max") or 0)
        st = state(self.cfg)
        st["tuning"] = dict(key=self.t.key, ts=int(time.time()))
        save_state(self.cfg, st)
        mark_pending(self.cfg, self.t, "tune")
        if not self._apply(0):
            self._finish("failed", why="gt.tune.apply_bad")
            return
        self.phase = "baseline"
        SESSION.run = self
        try:
            self._launch(self.step_s)
        except Exception:
            # 7.8 (аудит): тест не запустився (exe переміщено, антивірус) — не лишаємо карту з обмеженою частотою й
            # позначкою «перевіряється» до наступного запуску
            self._finish("failed", why="gt.tune.apply_bad")
            raise

    def _launch(self, seconds: int) -> None:
        self.samples = []
        self.launched, self.launch_s = time.time(), seconds
        self.run = self.run_fn(seconds)

    def stop(self) -> None:
        self.stopped = True
        if self.run is not None:
            try:
                self.run.stop()
            except Exception:
                pass

    def tick(self) -> str:
        """-> фаза. Читає датчики (потужність, температура) і стан тесту; перехід до наступного кроку — тут."""
        if self.phase in ("idle", "done", "failed", "cancelled"):
            return self.phase
        try:
            r = self.t.read()
            if r:
                self.samples.append(r)
        except Exception:
            pass
        st = self.run.poll() if self.run else {"state": "error"}
        if st.get("state") in ("starting", "running", "warmup", "allocating"):
            # 7.1.1: тест не завершився й через тривалість + TUNE_HANG_GRACE — зависання, а не «ще йде»: зупиняємо
            # і рахуємо збоєм (далі — як після будь-якого збою: відступ або заводські значення)
            if self.stopped or time.time() - getattr(self, "launched", time.time()) <= \
                    getattr(self, "launch_s", 0) + TUNE_HANG_GRACE:
                return self.phase
            try:
                self.run.stop()
            except Exception:
                pass
            st = dict(state="crash", hang=True, result=dict(verdict="crash", hang=True))
        try:
            self.run.cleanup()
        except Exception:
            pass
        res = st.get("result") or {}
        ok, why = run_ok(st, self.t.vendor)
        if self.stopped or st.get("state") == "cancelled":
            return self._finish("cancelled")
        rec = dict(value=self.value, ok=ok, power=_avg(self.samples, "power"), temp=_max(self.samples, "temp"),
                   score=res.get("score") or res.get("avg"))
        self.steps.append(rec)
        self.log(tr("gt.tune.step", v=self._label(self.value), st=tr("gt.tune.ok" if ok else "gt.tune.bad")))
        if why:
            # 7.1.1: тест малювала інша карта — про стабільність цієї він нічого не каже: не «перевірено», а заводські
            return self._finish("failed", why=why)
        if self.phase == "baseline":
            if not ok:
                return self._finish("failed", why="gt.tune.base_bad")
            return self._next(TUNE_STEP_MHZ if self.kind == "offset" else TUNE_STEP_MV)
        if self.phase == "step":
            if ok:
                self.good = self.value
                if len(self.steps) - 1 >= TUNE_MAX_STEPS:
                    return self._verify()
                return self._next(self.value + (TUNE_STEP_MHZ if self.kind == "offset" else TUNE_STEP_MV))
            return self._verify(backoff=True)
        if self.phase == "verify":
            if ok:
                return self._finish("done")
            return self._finish("failed", why="gt.tune.verify_bad")
        return self.phase

    def _label(self, v: int) -> str:
        return f"+{v} MHz" if self.kind == "offset" else f"−{v} mV"

    def _next(self, value: int) -> str:
        self.value = value
        if not self._apply(value):
            return self._finish("failed", why="gt.tune.apply_bad")
        self.phase = "step"
        self._launch(self.step_s)
        return self.phase

    def _verify(self, backoff: bool = False) -> str:
        """Збій на кроці v — перевіряємо v − TUNE_BACKOFF_STEPS кроків; збою не було (досягли TUNE_MAX_STEPS) — на
        крок нижче останнього вдалого. Запас потрібен: короткий стрес-тест ловить не всі нестабільності."""
        step = TUNE_STEP_MHZ if self.kind == "offset" else TUNE_STEP_MV
        final = self.value - TUNE_BACKOFF_STEPS * step if backoff else self.good - step
        if final <= 0:
            return self._finish("failed", why="gt.tune.no_margin")
        self.value = final
        if not self._apply(final):
            return self._finish("failed", why="gt.tune.apply_bad")
        self.phase = "verify"
        self._launch(self.verify_s)
        return self.phase

    def _finish(self, how: str, why: str = "") -> str:
        self.phase = how
        if SESSION.run is self:
            SESSION.run = None
        st = state(self.cfg)
        st.pop("tuning", None)
        save_state(self.cfg, st)
        base = self.steps[0] if self.steps else {}
        final = self.steps[-1] if self.steps else {}
        if how == "done":
            st = state(self.cfg)
            old = st.get("profile") or {}
            prof = dict(old) if old.get("gpu") == self.t.key else {}  # крива й потужність користувача лишаються
            if self.kind == "offset":
                prof.update(clock=uv_cap(self.t), offset=self.value)
            else:
                prof.update(voltage=self.base_mv - self.value)
            prof.update(gpu=self.t.key, verified=int(time.time()), auto=True)
            st.update(active=True, profile=prof, applied_ts=int(time.time()))
            save_state(self.cfg, st)
            clear_pending(self.cfg)
            self.log(tr("gt.tune.done", v=self._label(self.value)))
        else:
            restore_original(self.cfg, self.t)
            if why:
                self.log(tr(why))
        self.result = dict(how=how, why=why, kind=self.kind, value=self.value if how == "done" else 0,
                           power_before=base.get("power"), power_after=final.get("power") if how == "done" else None,
                           temp_before=base.get("temp"), temp_after=final.get("temp") if how == "done" else None,
                           score_before=base.get("score"), score_after=final.get("score") if how == "done" else None,
                           steps=list(self.steps))
        return how


def _avg(samples, key):
    v = [s[key] for s in samples if s.get(key) is not None]
    return round(sum(v) / len(v), 1) if v else None


def _max(samples, key):
    v = [s[key] for s in samples if s.get(key) is not None]
    return max(v) if v else None


def describe_caps(t: Tuner) -> list:
    """[(що, підтримується, пояснення)] — для інтерфейсу й звіту тестерів."""
    out = []
    for k in ("fan", "power", "clock", "offset", "voltage"):
        have = k in t.caps or (k == "clock" and "maxfreq" in t.caps)
        out.append((k, have, "" if have else tr(t.why.get(k) or "gt.why.unsupported")))
    return out
