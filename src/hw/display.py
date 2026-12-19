"""
OptimaX 7.8 — екрани: частота оновлення й топологія (лише ctypes, без підпроцесів).

• Перевірка на старті гри: частота екрана нижча за максимальну при поточній роздільності (59.94 ≈ 60, 164.96 ≈ 165
  — одна частота; Windows у старому API показує 59.94 як 59). Вбудований екран ноутбука від батареї — не
  попереджаємо (60 Гц там часто вибір користувача чи «Еко»). Попередження — не частіше разу на добу на екран.
• «Підняти частоту»: ChangeDisplaySettingsExW спершу з CDS_TEST, потім застосування БЕЗ запису в реєстр (Windows
  після перезавантаження повернула б стару частоту сама). Позначка у файлі — до зміни: якщо OptimaX упаде, поки
  користувач вирішує «Залишити?», наступний запуск поверне попередню частоту. «Залишити» — уже з CDS_UPDATEREGISTRY
  і через журнал (відкат — PowerShell, працює й з OptimaX-Rescue.cmd).
• Топологія на час гри (сценарій профілю «лише основний екран»): збережена конфігурація QueryDisplayConfig, на час
  гри — SetDisplayConfig лише зі шляхами основного екрана (той, у кого позиція 0,0), без SDC_SAVE_TO_DATABASE: база
  Windows лишає звичне розташування, тож навіть після перезавантаження чи перепідключення екранів усе повернеться.
  Чому не SDC_TOPOLOGY_INTERNAL: на ноутбуці «internal» — вбудована панель, і для гри на зовнішньому моніторі (він
  основний) Windows вимкнула б саме його. Тож вимикаємо лише НЕ-основні екрани, хоч які вони.

Межа довіри: назви пристроїв (\\\\.\\DISPLAYn) перевіряються регулярним виразом, частоти — числа в межах; позначки
— у захищеній папці E.admin_dir("state").
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import re
import time

import engine as E
from i18n import tr

HZ_TOL = 1.5  # Гц: 59 / 59.94 / 60 і 164.96 / 165 — одна частота
WARN_EVERY = 24 * 3600
MAX_HZ = 1000
DEVICE_RE = re.compile(r"\\\\\.\\DISPLAY\d{1,2}")
PENDING_FILE = "display_pending.json"
KEEP_S = 15  # «Залишити?» — стільки секунд, далі повертаємо попередню частоту
ENUM_CURRENT = -1
DM_DISPLAYFREQUENCY = 0x400000
DM_INTERLACED = 0x2
CDS_UPDATEREGISTRY, CDS_TEST = 0x1, 0x2
DISP_CHANGE_SUCCESSFUL = 0
ATTACHED, PRIMARY, MIRROR = 0x1, 0x4, 0x8
HZ_PREFIX = "display:hz:"

# демо поза Windows: основний 144 Гц монітор працює на 60, вбудований — на 60 з 60
_DEMO = {r"\\.\DISPLAY1": {"cur": 60, "rates": [60, 120, 144], "primary": True, "internal": False,
                           "w": 2560, "h": 1440},
         r"\\.\DISPLAY2": {"cur": 60, "rates": [60], "primary": False, "internal": False, "w": 1920, "h": 1080}}


# ───────────────────────── чиста логіка (тести) ─────────────────────────
def hz_same(a, b) -> bool:
    try:
        return abs(float(a) - float(b)) <= HZ_TOL
    except (TypeError, ValueError):
        return False


def hz_lower(cur, best) -> bool:
    """Поточна частота справді нижча за максимальну (а не 59.94 проти 60)."""
    try:
        return float(best) > float(cur) and not hz_same(cur, best)
    except (TypeError, ValueError):
        return False


def norm_rates(rates) -> list:
    """Частоти без «двійників» (59 і 60 — одна, лишаємо більшу), від меншої до більшої."""
    out = []
    for r in sorted({int(x) for x in rates or [] if isinstance(x, (int, float)) and 1 < x <= MAX_HZ}):
        if out and hz_same(out[-1], r):
            out[-1] = r
        else:
            out.append(r)
    return out


def should_warn(d: dict, on_battery: bool, warned: dict, now: float) -> bool:
    """Попередити про знижену частоту цього екрана? Вбудований екран від батареї — ні; не частіше разу на добу."""
    if not hz_lower(d.get("cur"), d.get("max")):
        return False
    if d.get("internal") and on_battery:
        return False
    last = (warned or {}).get(d.get("key") or "")
    last = last if isinstance(last, (int, float)) and not isinstance(last, bool) else 0
    return now - last >= WARN_EVERY


def solo_plan(paths: list, modes: list):
    """Що лишити для «лише основний екран». paths — [{src_mode, tgt_mode}] (індекси в modes або None), modes —
    [{type: 1 джерело / 2 ціль, x, y}]. Основний — джерело з позицією (0, 0). -> (індекси шляхів, індекси режимів у
    новому порядку, {старий індекс режиму: новий}) або None (основного не знайдено чи вимикати нічого)."""
    keep = []
    for i, p in enumerate(paths):
        si = p.get("src_mode")
        m = modes[si] if isinstance(si, int) and 0 <= si < len(modes) else None
        if m and m.get("type") == 1 and m.get("x") == 0 and m.get("y") == 0:
            keep.append(i)
    if not keep or len(keep) == len(paths):
        return None
    order, remap = [], {}
    for i in keep:
        for k in ("src_mode", "tgt_mode"):
            mi = paths[i].get(k)
            if isinstance(mi, int) and 0 <= mi < len(modes) and mi not in remap:
                remap[mi] = len(order)
                order.append(mi)
    return keep, order, remap


def valid_device(name) -> bool:
    return isinstance(name, str) and bool(DEVICE_RE.fullmatch(name))


# 7.8 (аудит): \\.\DISPLAYn — номер виходу, а не монітора: після перепідключення екранів той самий номер може
# належати іншому монітору. Тож разом з номером пам'ятаємо ідентифікатор монітора (MONITOR\<модель>\{клас}\NNNN)
MONITOR_RE = re.compile(r"MONITOR\\[A-Za-z0-9_&#.\-]{1,40}\\\{[0-9A-Fa-f\-]{36}\}\\\d{1,4}")


def valid_monitor(mid) -> bool:
    return isinstance(mid, str) and bool(MONITOR_RE.fullmatch(mid))


def monitor_id(device: str) -> str:
    """Ідентифікатор монітора на виході device або "" (демо, немає монітора, не вдалося)."""
    if not E.IS_WIN or not valid_device(device):
        return ""
    try:
        import hardware as H
        dd = H.DISPLAY_DEVICEW()
        dd.cb = ctypes.sizeof(dd)
        if not ctypes.windll.user32.EnumDisplayDevicesW(device, 0, ctypes.byref(dd), 0):
            return ""
        return dd.DeviceID if valid_monitor(dd.DeviceID) else ""
    except (OSError, AttributeError):
        return ""


def locate(mid: str, device: str) -> tuple:
    """Вихід, де зараз той самий монітор -> (вихід, монітора точно немає). Ідентифікатора не записали (стара
    позначка, демо) — записаний вихід як є. Аудит: «монітора немає» — лише коли ідентифікатори моніторів справді
    прочиталися й жоден не той; не прочиталися (збій Windows, мить перепідключення) — ("", False): нічого не
    вирішуємо, спробуємо пізніше, а не викидаємо позначку з неповерненою частотою."""
    if not mid:
        return device, False
    ids = {dev: monitor_id(dev) for dev, _flags in _devices()}
    for dev, got in ids.items():
        if got == mid:
            return dev, False
    if device in ids and not ids[device]:
        return device, False  # той самий вихід на місці, лише ідентифікатор не прочитався — найімовірніше, той монітор
    return "", bool(ids) and all(ids.values())


# ───────────────────────── Windows: режими ─────────────────────────
def _dm():
    import hardware as H
    m = H.DEVMODEW()
    m.dmSize = ctypes.sizeof(m)
    return m


def _u32():
    u = ctypes.windll.user32
    u.ChangeDisplaySettingsExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                           ctypes.c_void_p]
    u.EnumDisplaySettingsW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.c_void_p]
    return u


def modes_of(device: str) -> dict:
    """{w, h, cur, rates, bpp} для екрана: частоти лише для поточної роздільності й глибини кольору."""
    if not E.IS_WIN:
        d = _DEMO.get(device) or {}
        return {"w": d.get("w", 0), "h": d.get("h", 0), "cur": d.get("cur", 0), "rates": list(d.get("rates") or []),
                "bpp": 32}
    u = _u32()
    cur = _dm()
    if not u.EnumDisplaySettingsW(device, ENUM_CURRENT, ctypes.byref(cur)):
        return {}
    rates, i = set(), 0
    m = _dm()
    while i < 2000 and u.EnumDisplaySettingsW(device, i, ctypes.byref(m)):
        if (m.dmPelsWidth == cur.dmPelsWidth and m.dmPelsHeight == cur.dmPelsHeight
                and m.dmBitsPerPel == cur.dmBitsPerPel and not (m.dmDisplayFlags & DM_INTERLACED)):
            rates.add(int(m.dmDisplayFrequency))
        i += 1
    return {"w": int(cur.dmPelsWidth), "h": int(cur.dmPelsHeight), "cur": int(cur.dmDisplayFrequency),
            "rates": sorted(rates), "bpp": int(cur.dmBitsPerPel)}


def set_rate(device: str, hz: int, persist: bool = False) -> int:
    """Частота екрана -> код DISP_CHANGE (0 — вдалося). Спершу CDS_TEST: режим, якого драйвер не приймає, навіть не
    пробуємо. persist=False — без запису в реєстр (після перезавантаження Windows повернула б попередню)."""
    if not valid_device(device) or not (isinstance(hz, int) and 1 < hz <= MAX_HZ):
        return -100
    if not E.IS_WIN or E.DRY_RUN:
        if device in _DEMO and (not E.IS_WIN):
            _DEMO[device]["cur"] = hz
        return 0
    u = _u32()
    dm = _dm()
    if not u.EnumDisplaySettingsW(device, ENUM_CURRENT, ctypes.byref(dm)):
        return -101
    dm.dmDisplayFrequency = hz
    dm.dmFields = DM_DISPLAYFREQUENCY
    rc = u.ChangeDisplaySettingsExW(device, ctypes.byref(dm), None, CDS_TEST, None)
    if rc != DISP_CHANGE_SUCCESSFUL:
        return int(rc)
    return int(u.ChangeDisplaySettingsExW(device, ctypes.byref(dm), None, CDS_UPDATEREGISTRY if persist else 0,
                                          None))


def reset_to_registry(device: str) -> bool:
    """Режим екрана — як записано в реєстрі (NULL DEVMODE): запасний шлях повернення тимчасової частоти."""
    if not valid_device(device) or not E.IS_WIN or E.DRY_RUN:
        return True
    return _u32().ChangeDisplaySettingsExW(device, None, None, 0, None) == DISP_CHANGE_SUCCESSFUL


def _devices() -> list:
    """[(\\\\.\\DISPLAYn, прапорці)] екранів на робочому столі (без дзеркальних драйверів)."""
    if not E.IS_WIN:
        return [(k, ATTACHED | (PRIMARY if v["primary"] else 0)) for k, v in _DEMO.items()]
    import hardware as H
    u = ctypes.windll.user32
    out, i = [], 0
    while i < 16:
        dd = H.DISPLAY_DEVICEW()
        dd.cb = ctypes.sizeof(dd)
        if not u.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            break
        if dd.StateFlags & ATTACHED and not dd.StateFlags & MIRROR and valid_device(dd.DeviceName):
            out.append((dd.DeviceName, dd.StateFlags))
        i += 1
    return out


def displays() -> list:
    """[{key, device, label, primary, internal, w, h, cur, max, rates}] — екрани на робочому столі."""
    internal = internal_devices()
    out = []
    for dev, flags in _devices():
        m = modes_of(dev)
        if not m:
            continue
        rates = norm_rates(m["rates"] + [m["cur"]])
        num = dev.rsplit("DISPLAY", 1)[-1]
        demo_int = (_DEMO.get(dev) or {}).get("internal") if not E.IS_WIN else False
        out.append(dict(key=dev, device=dev, label=tr("v78g.hz_screen", n=num, w=m["w"], h=m["h"]),
                        primary=bool(flags & PRIMARY), internal=bool(demo_int or dev in internal),
                        w=m["w"], h=m["h"], cur=m["cur"], max=max(rates) if rates else m["cur"], rates=rates))
    return out


class _MI(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", ctypes.c_long * 4), ("rcWork", ctypes.c_long * 4),
                ("dwFlags", ctypes.c_ulong), ("szDevice", ctypes.c_wchar * 32)]


def foreground_device() -> str:
    """Екран, на якому зараз вікно на передньому плані (гра, що щойно запустилась), або ""."""
    if not E.IS_WIN:
        return ""
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.MonitorFromWindow.restype = ctypes.c_void_p
    u.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    hwnd = u.GetForegroundWindow()
    if not hwnd:
        return ""
    mon = u.MonitorFromWindow(hwnd, 0)  # MONITOR_DEFAULTTONULL
    if not mon:
        return ""
    mi = _MI()
    mi.cbSize = ctypes.sizeof(mi)
    if not u.GetMonitorInfoW(mon, ctypes.byref(mi)):
        return ""
    return mi.szDevice if valid_device(mi.szDevice) else ""


def low_rate(on_battery: bool, warned: dict, now: float = None, game_device: str = "") -> list:
    """Старт гри: екрани (основний і екран гри), де частота нижча за максимальну і про які сьогодні ще не казали."""
    now = time.time() if now is None else now
    return [d for d in displays() if (d["primary"] or d["device"] == game_device)
            and should_warn(d, on_battery, warned, now)]


# ───────────────────────── «Підняти частоту» з підтвердженням ─────────────────────────
def _state_path(name: str) -> str:
    return os.path.join(E.admin_dir("state"), name)


def _read(name: str):
    try:
        with open(_state_path(name), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def _write(name: str, data) -> str:
    try:
        p = _state_path(name)
        if data is None:
            if os.path.exists(p):
                os.remove(p)
        else:
            E._write_atomic(p, data, durable=True)
        return ""
    except OSError as e:
        return f"{type(e).__name__}: {e}"


def pending():
    """Позначка «частоту піднято, чекаємо відповіді» — лише перевірені поля, або None."""
    d = _read(PENDING_FILE)
    if not d or not valid_device(d.get("device")):
        return None
    old, new = d.get("old"), d.get("new")
    if not all(isinstance(x, int) and not isinstance(x, bool) and 1 < x <= MAX_HZ for x in (old, new)):
        return None
    return {"device": d["device"], "old": old, "new": new, "ts": d.get("ts") if isinstance(d.get("ts"), int) else 0,
            "mid": d["mid"] if valid_monitor(d.get("mid")) else ""}


def raise_rate(device: str, log) -> dict:
    """Тимчасово (без реєстру) — максимальна частота при поточній роздільності. -> {ok, old, new} або {error}."""
    if not valid_device(device):
        return {"error": "device"}
    m = modes_of(device)
    rates = norm_rates((m or {}).get("rates") or [])
    if not m or not rates or not hz_lower(m["cur"], max(rates)):
        return {"error": "same"}
    old, new = int(m["cur"]), int(max(rates))
    err = _write(PENDING_FILE, {"device": device, "old": old, "new": new, "ts": int(time.time()),
                                "mid": monitor_id(device)})  # до зміни
    if err:
        log(tr("v78g.hz_mark_fail", err=err))
        return {"error": "mark"}
    rc = set_rate(device, new, persist=False)
    if rc != DISP_CHANGE_SUCCESSFUL:
        _write(PENDING_FILE, None)
        log(tr("v78g.hz_fail", hz=new, rc=rc))
        return {"error": "change", "rc": rc}
    log(tr("v78g.hz_try", old=old, new=new))
    return {"ok": 1, "old": old, "new": new, "device": device}


def revert_pending(log) -> dict:
    """«Ні», немає відповіді за KEEP_S чи OptimaX упала, поки чекала: повернути попередню частоту."""
    p = pending()
    if not p:
        _write(PENDING_FILE, None)
        return {"did": False}
    dev, gone = locate(p["mid"], p["device"])
    if gone:  # монітор відключили: пробна частота не записана в реєстр — наступного разу Windows візьме свою
        _write(PENDING_FILE, None)
        return {"did": False, "gone": True}
    if not dev:  # монітори не прочиталися — позначка лишається, наступний запуск OptimaX поверне частоту
        log(tr("v78g.hz_back_fail", hz=p["old"], rc="?"))
        return {"did": False, "partial": 1}
    rc = set_rate(dev, p["old"], persist=False)
    ok = rc == DISP_CHANGE_SUCCESSFUL or reset_to_registry(dev)
    if not ok:
        log(tr("v78g.hz_back_fail", hz=p["old"], rc=rc))
        return {"did": False, "partial": 1}
    _write(PENDING_FILE, None)
    log(tr("v78g.hz_back", hz=p["old"]))
    return {"did": True, "ok": 1}


def undo_ps(device: str, hz: int, mid: str = "") -> str:
    """PowerShell для журналу (і OptimaX-Rescue.cmd): повернути частоту екрана з записом у реєстр. mid (7.8) —
    ідентифікатор монітора: відкат шукає вихід, де він зараз; монітора немає — нічого не робить (успіх)."""
    if not (valid_device(device) and isinstance(hz, int) and not isinstance(hz, bool) and 1 < hz <= MAX_HZ):
        raise ValueError("display / refresh rate")
    if mid and not valid_monitor(mid):
        raise ValueError("monitor id")
    return ("Add-Type -TypeDefinition @'\n"
            "using System; using System.Runtime.InteropServices;\n"
            "public static class OxHz {\n"
            " [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct DM {\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string n;\n"
            "  public short sv, dv, size, ex; public int fields, x, y, o, fo;\n"
            "  public short color, duplex, yres, tt, coll;\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string form;\n"
            "  public short lp; public int bpp, w, h, flags, freq, a1, a2, a3, a4, a5, a6, a7, a8; }\n"
            " [DllImport(\"user32.dll\", CharSet=CharSet.Unicode)]\n"
            " public static extern bool EnumDisplaySettingsW(string d, int m, ref DM dm);\n"
            " [DllImport(\"user32.dll\", CharSet=CharSet.Unicode)]\n"
            " public static extern int ChangeDisplaySettingsExW(string d, ref DM dm, IntPtr h, int f, IntPtr l);\n"
            " [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct DD { public int cb;\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string name;\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=128)] public string str; public int flags;\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=128)] public string id;\n"
            "  [MarshalAs(UnmanagedType.ByValTStr, SizeConst=128)] public string key; }\n"
            " [DllImport(\"user32.dll\", CharSet=CharSet.Unicode)]\n"
            " public static extern bool EnumDisplayDevicesW(string d, int i, ref DD dd, int f);\n"
            " public static string Find(string d, string mid) { if (mid.Length == 0) { return d; } int n = 0;\n"
            "  for (int i = 0; i < 16; i++) { DD a = new DD(); a.cb = Marshal.SizeOf(typeof(DD));\n"
            "   if (!EnumDisplayDevicesW(null, i, ref a, 0)) { break; }\n"
            "   DD b = new DD(); b.cb = Marshal.SizeOf(typeof(DD));\n"
            "   if (EnumDisplayDevicesW(a.name, 0, ref b, 0)) { n++; if (b.id == mid) { return a.name; } } }\n"
            "  return n > 0 ? \"\" : null; }\n"
            " public static int Set(string d, int hz) { DM m = new DM(); m.size = (short)Marshal.SizeOf(typeof(DM));\n"
            "  if (!EnumDisplaySettingsW(d, -1, ref m)) { return -99; }\n"
            "  m.freq = hz; m.fields = 0x400000;\n"
            "  return ChangeDisplaySettingsExW(d, ref m, IntPtr.Zero, 1, IntPtr.Zero); }\n"
            "}\n'@\n"
            # аудит: жоден монітор не прочитався — невідомо, чи монітор на місці: відкат лишається в журналі (exit 1)
            f"$d = [OxHz]::Find('{device}', '{mid}'); if ($null -eq $d) {{ exit 1 }}; if ($d -eq '') {{ exit 0 }}\n"
            f"$r = [OxHz]::Set($d, {int(hz)}); if ($r -ne 0) {{ exit 1 }}")


def keep_tweak(device: str, old: int, new: int) -> E.Tweak:
    """«Залишити»: та сама частота, тепер із записом у реєстр — через журнал (відкат — стара частота)."""
    def fn(ctx: E.Ctx) -> None:
        rec = {"t": "ps", "c": undo_ps(device, old, monitor_id(device))}
        ctx.undo.append(rec)  # запис відкату — до зміни
        rc = set_rate(device, new, persist=True)
        if rc != DISP_CHANGE_SUCCESSFUL:
            ctx.undo.discard(rec)
            ctx.log(tr("v78g.hz_fail", hz=new, rc=rc))
            ctx.fail("ChangeDisplaySettingsEx")
            return
        ctx.log(tr("v78g.hz_kept", hz=new))
    t = E.Tweak(HZ_PREFIX + device.rsplit("\\", 1)[-1].lower(), "hw", [E.F(fn)], custom=True)
    t._title = tr("v78g.hz_t", n=device.rsplit("DISPLAY", 1)[-1], hz=new)
    return t


def keep_pending(log) -> dict:
    """«Залишити» після пробного підняття: запис у реєстр через журнал і зняття позначки."""
    p = pending()
    if not p:
        return {"error": "none"}
    r = E.apply_tweaks([keep_tweak(p["device"], p["old"], p["new"])], log, header=False)
    if r.get("ok"):
        _write(PENDING_FILE, None)
    else:  # не вдалося записати — пробна частота не має лишитися поза журналом
        revert_pending(log)
    return r


# ───────────────────────── Windows: топологія (QueryDisplayConfig / SetDisplayConfig) ─────────────────────────
class _LUID(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_int32)]


class _SRC(ctypes.Structure):
    _fields_ = [("adapterId", _LUID), ("id", ctypes.c_uint32), ("modeInfoIdx", ctypes.c_uint32),
                ("statusFlags", ctypes.c_uint32)]


class _RAT(ctypes.Structure):
    _fields_ = [("num", ctypes.c_uint32), ("den", ctypes.c_uint32)]


class _TGT(ctypes.Structure):
    _fields_ = [("adapterId", _LUID), ("id", ctypes.c_uint32), ("modeInfoIdx", ctypes.c_uint32),
                ("outputTechnology", ctypes.c_uint32), ("rotation", ctypes.c_uint32), ("scaling", ctypes.c_uint32),
                ("refreshRate", _RAT), ("scanLineOrdering", ctypes.c_uint32), ("targetAvailable", ctypes.c_int32),
                ("statusFlags", ctypes.c_uint32)]


class _PATH(ctypes.Structure):
    _fields_ = [("sourceInfo", _SRC), ("targetInfo", _TGT), ("flags", ctypes.c_uint32)]


class _SRCMODE(ctypes.Structure):
    _fields_ = [("width", ctypes.c_uint32), ("height", ctypes.c_uint32), ("pixelFormat", ctypes.c_uint32),
                ("x", ctypes.c_int32), ("y", ctypes.c_int32)]


class _MU(ctypes.Union):
    _fields_ = [("source", _SRCMODE), ("raw", ctypes.c_uint64 * 6)]


class _MODE(ctypes.Structure):
    _fields_ = [("infoType", ctypes.c_uint32), ("id", ctypes.c_uint32), ("adapterId", _LUID), ("u", _MU)]


class _SRCNAME(ctypes.Structure):  # DISPLAYCONFIG_SOURCE_DEVICE_NAME
    _fields_ = [("type", ctypes.c_uint32), ("size", ctypes.c_uint32), ("adapterId", _LUID), ("id", ctypes.c_uint32),
                ("name", ctypes.c_wchar * 32)]


QDC_ONLY_ACTIVE = 0x2
SDC_TOPOLOGY_EXTEND, SDC_USE_DATABASE_CURRENT = 0x4, 0xF
SDC_USE_SUPPLIED, SDC_APPLY, SDC_ALLOW_CHANGES = 0x20, 0x80, 0x400
INVALID_IDX = 0xFFFFFFFF
INTERNAL_TECH = {6, 11, 13, 0x80000000}  # LVDS, DisplayPort / UDI вбудовані, INTERNAL
TOPO_SIZES = (ctypes.sizeof(_PATH), ctypes.sizeof(_MODE))  # (72, 64) — перевіряється тестом


def _query():
    """-> (масив шляхів, масив режимів) активної конфігурації або None."""
    u = ctypes.windll.user32
    np_, nm = ctypes.c_uint32(0), ctypes.c_uint32(0)
    for _ in range(3):  # конфігурація могла змінитися між запитом розмірів і самим запитом
        if u.GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE, ctypes.byref(np_), ctypes.byref(nm)) != 0:
            return None
        paths, modes = (_PATH * max(1, np_.value))(), (_MODE * max(1, nm.value))()
        rc = u.QueryDisplayConfig(QDC_ONLY_ACTIVE, ctypes.byref(np_), paths, ctypes.byref(nm), modes, None)
        if rc == 0:
            return paths[:np_.value], modes[:nm.value]
        if rc != 122:  # ERROR_INSUFFICIENT_BUFFER — ще раз
            return None
    return None


def _source_name(path) -> str:
    n = _SRCNAME()
    n.type, n.size = 1, ctypes.sizeof(n)  # DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME
    n.adapterId, n.id = path.sourceInfo.adapterId, path.sourceInfo.id
    return n.name if ctypes.windll.user32.DisplayConfigGetDeviceInfo(ctypes.byref(n)) == 0 else ""


def internal_devices() -> set:
    """\\\\.\\DISPLAYn вбудованих панелей (ноутбук): за типом виходу активного шляху."""
    if not E.IS_WIN:
        return set()
    try:
        q = _query()
    except (OSError, AttributeError):
        return set()
    if not q:
        return set()
    return {_source_name(p) for p in q[0] if p.targetInfo.outputTechnology in INTERNAL_TECH} - {""}


def _plan_input(paths, modes):
    def idx(i):
        return None if i == INVALID_IDX else int(i)
    pl = [{"src_mode": idx(p.sourceInfo.modeInfoIdx), "tgt_mode": idx(p.targetInfo.modeInfoIdx)} for p in paths]
    ml = [{"type": int(m.infoType), "x": int(m.u.source.x), "y": int(m.u.source.y)} for m in modes]
    return pl, ml


def save_topology():
    """Активна конфігурація для повернення -> {n, paths, modes (base64)} або None (одного екрана нема що вимикати)."""
    if not E.IS_WIN:
        return {"n": 2, "paths": "", "modes": "", "demo": True}
    q = _query()
    if not q or len(q[0]) < 2:
        return None
    paths, modes = q
    pb = b"".join(bytes(p) for p in paths)
    mb = b"".join(bytes(m) for m in modes)
    return {"n": len(paths), "paths": base64.b64encode(pb).decode("ascii"),
            "modes": base64.b64encode(mb).decode("ascii")}


def solo_primary(log) -> bool:
    """Лише основний екран: SetDisplayConfig зі шляхами основного (без запису в базу Windows)."""
    if not E.IS_WIN or E.DRY_RUN:
        log(tr("v78g.solo_on"))
        return True
    q = _query()
    if not q:
        log(tr("v78g.solo_fail", rc="query"))
        return False
    paths, modes = q
    plan = solo_plan(*_plan_input(paths, modes))
    if not plan:
        log(tr("v78g.solo_none"))
        return False
    keep, order, remap = plan
    np_, nm = (_PATH * len(keep))(), (_MODE * max(1, len(order)))()
    for j, mi in enumerate(order):
        nm[j] = modes[mi]
    for j, i in enumerate(keep):
        p = _PATH.from_buffer_copy(bytes(paths[i]))
        p.sourceInfo.modeInfoIdx = remap.get(p.sourceInfo.modeInfoIdx, INVALID_IDX)
        p.targetInfo.modeInfoIdx = remap.get(p.targetInfo.modeInfoIdx, INVALID_IDX)
        np_[j] = p
    rc = ctypes.windll.user32.SetDisplayConfig(len(keep), np_, len(order), nm,
                                               SDC_APPLY | SDC_USE_SUPPLIED | SDC_ALLOW_CHANGES)
    if rc != 0:
        log(tr("v78g.solo_fail", rc=rc))
        return False
    log(tr("v78g.solo_on"))
    return True


def restore_topology(saved, log) -> bool:
    """Повернути збережену конфігурацію; не вийшло — ту, що в базі Windows (її ми не переписували), далі —
    «Розширити»."""
    if not E.IS_WIN or E.DRY_RUN:
        log(tr("v78g.solo_back"))
        return True
    u = ctypes.windll.user32
    rc = -1
    try:
        pb = base64.b64decode(str((saved or {}).get("paths") or ""), validate=True)
        mb = base64.b64decode(str((saved or {}).get("modes") or ""), validate=True)
        ps, ms = TOPO_SIZES
        if pb and len(pb) % ps == 0 and len(mb) % ms == 0 and len(pb) // ps <= 16 and len(mb) // ms <= 64:
            np_ = (_PATH * (len(pb) // ps)).from_buffer_copy(pb)
            nm = (_MODE * max(1, len(mb) // ms)).from_buffer_copy(mb or bytes(ms))
            rc = u.SetDisplayConfig(len(pb) // ps, np_, len(mb) // ms, nm,
                                    SDC_APPLY | SDC_USE_SUPPLIED | SDC_ALLOW_CHANGES)
    except (ValueError, TypeError):
        rc = -1
    if rc != 0:
        rc = u.SetDisplayConfig(0, None, 0, None, SDC_APPLY | SDC_USE_DATABASE_CURRENT)
    if rc != 0:
        rc = u.SetDisplayConfig(0, None, 0, None, SDC_APPLY | SDC_TOPOLOGY_EXTEND)
    if rc != 0:
        log(tr("v78g.solo_back_fail", rc=rc))
        return False
    log(tr("v78g.solo_back"))
    return True
