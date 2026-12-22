"""
OptimaX 7.6 — «Готовність до ігор»: чи є все, без чого ігри не запускаються або працюють гірше, ніж могли б.

Лише читання. Дві частини:
• компоненти Windows — Visual C++ 2015–2022 (x64 і x86), DirectX 9–11 (d3dx9_43 / xinput1_3 з пакета June 2010,
  яких немає в Windows і без яких падають старі ігри), .NET Framework 4.8, файл підкачки (без нього ігри падають
  на «недостатньо пам'яті», навіть коли її вдосталь);
• залізо й Windows — ті самі перевірки, що й у «Перевірці збірки» (XMP, Resizable BAR, частота монітора, VBS, HAGS,
  режим гри, схема живлення, лінія PCIe, драйвер відеокарти, ігри на HDD): їх рахує hardware.build_checks,
  тут лише вибираємо ті, що стосуються ігор.

Виправлення компонентів — встановлення з winget (apps.install), лише з білого списку пакетів PKG; підкачка —
кнопка до налаштувань Windows. Результат кешується в settings.json лише як статуси з білих списків (from_cache).
"""
from __future__ import annotations

import os
import time

import engine as E
from i18n import tr

OK, WARN, BAD, INFO = "ok", "warn", "bad", "info"
LEVELS = (OK, WARN, BAD, INFO)
# компонент -> пакет winget, яким його можна поставити (лише ці — з білого списку apps.CATALOG)
PKG = {"vc64": "Microsoft.VCRedist.2015+.x64", "vc86": "Microsoft.VCRedist.2015+.x86", "dx9": "Microsoft.DirectX"}
RUNTIMES = ("vc64", "vc86", "dx9", "dotnet", "pagefile")
# перевірки збірки, що стосуються ігор (hardware.build_checks)
GAME_CHECKS = ("laptop_power", "laptop_gpu", "laptop_cpu", "ucode_raptor", "ucode_arrow", "arrow_win", "zen_bp",
               "x3d_driver",
               "xmp", "rebar", "refresh", "display", "vbs", "hags", "gamemode", "power", "pcie", "driver",
               "games_hdd", "thermal", "mining")
VC_KEY = r"HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\{arch}"
VC_KEY_WOW = r"HKLM\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\{arch}"
NET_KEY = r"HKLM\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full"
NET48 = 528040  # Release .NET Framework 4.8
MM_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
DX_FILES = ("d3dx9_43.dll", "xinput1_3.dll", "d3dx11_43.dll")
DEMO = {"vc64": (OK, "14.40"), "vc86": (WARN, ""), "dx9": (WARN, "xinput1_3.dll"), "dotnet": (OK, "4.8.1"),
        "pagefile": (OK, "auto")}


def _vc(arch: str):
    for tpl in (VC_KEY, VC_KEY_WOW):
        inst = E.reg_get(tpl.format(arch=arch), "Installed")
        if inst and str(inst[1]) == "1":
            ver = E.reg_get(tpl.format(arch=arch), "Version")
            return OK, str(ver[1]).lstrip("v")[:16] if ver else ""
    return WARN, ""


def _dx9():
    win = os.environ.get("WINDIR") or r"C:\Windows"
    dirs = [os.path.join(win, "System32")]
    if os.path.isdir(os.path.join(win, "SysWOW64")):
        dirs.append(os.path.join(win, "SysWOW64"))  # 32-бітні ігри (більшість старих) беруть звідси
    missing = [f for d in dirs for f in DX_FILES if not os.path.isfile(os.path.join(d, f))]
    return (OK, "") if not missing else (WARN, str(len(missing)))


def _dotnet():
    v = E.reg_get(NET_KEY, "Release")
    try:
        rel = int(v[1]) if v else 0
    except (TypeError, ValueError):
        rel = 0
    if rel >= 533320:
        return OK, "4.8.1"
    if rel >= NET48:
        return OK, "4.8"
    return (INFO, "") if rel else (WARN, "")


def _pagefile():
    """PagingFiles (REG_MULTI_SZ): «?:\\pagefile.sys» — автоматично, «C:\\pagefile.sys 0 0» — розмір вибирає Windows,
    порожньо — підкачку вимкнено. Без підкачки ігри з великими завантаженнями падають, навіть коли пам'яті багато."""
    v = E.reg_get(MM_KEY, "PagingFiles")
    items = [str(x).strip() for x in (v[1] if v and isinstance(v[1], (list, tuple)) else [v[1]] if v else [])]
    items = [x for x in items if x]
    if not items:
        return WARN, "off"
    if any(x.startswith("?:") for x in items):
        return OK, "auto"
    sizes = []
    for x in items:
        parts = x.split()
        if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
            sizes.append((int(parts[1]), int(parts[2])))
    if sizes and all(a == 0 and b == 0 for a, b in sizes):
        return OK, "system"
    if sizes and max(b for _, b in sizes) < 4096:
        return WARN, f"{max(b for _, b in sizes)} MB"  # замала фіксована підкачка — ігри падають на завантаженнях
    return OK, "custom"


def _fix(rid: str, st: str):
    """Чим виправити компонент: winget (лише з PKG), налаштування Windows чи сторінка завантаження. OK — нічим."""
    if st == OK:
        return None
    if rid in PKG:
        return ("winget", PKG[rid])
    return {"pagefile": ("settings", "ms-settings:about"),
            "dotnet": ("url", "https://dotnet.microsoft.com/download/dotnet-framework/net48")}.get(rid)


def check_runtimes() -> list:
    """-> [{id, st, value, fix}] для компонентів Windows."""
    if not E.IS_WIN:
        data = dict(DEMO)
    else:
        data = {"vc64": _vc("x64"), "vc86": _vc("x86"), "dx9": _dx9(), "dotnet": _dotnet(), "pagefile": _pagefile()}
    rows = []
    for rid in RUNTIMES:
        st, val = data[rid]
        rows.append(dict(id=rid, st=st, value=val, fix=_fix(rid, st)))
    return rows


def game_checks(checks: list) -> list:
    """Перевірки збірки, що стосуються ігор, у тому ж порядку, що й GAME_CHECKS."""
    order = {c: i for i, c in enumerate(GAME_CHECKS)}
    return sorted([c for c in checks or [] if isinstance(c, dict) and c.get("id") in order],
                  key=lambda c: (order[c["id"]], c.get("title", "")))


def run_check(log, checks: list) -> dict:
    rows = check_runtimes()
    for r in rows:
        log(f"  {tr('grd.r.' + r['id'])}: {r['st']} {r['value']}".rstrip())
    return {"rows": rows, "checks": [c["id"] + ":" + c["level"] for c in game_checks(checks)], "ts": int(time.time())}


def issues_count(res) -> int:
    """Скільки знайдено того, що варто виправити (None — перевірки ще не було)."""
    if not isinstance(res, dict) or not isinstance(res.get("rows"), list):
        return None
    n = sum(1 for r in res["rows"] if r.get("st") in (WARN, BAD))
    n += sum(1 for c in res.get("checks") or [] if str(c).endswith(":warn"))
    return n


def from_cache(raw):
    """settings.json пише будь-яка програма: беремо лише відомі id і статуси, fix перераховуємо самі."""
    if not isinstance(raw, dict) or not isinstance(raw.get("rows"), list):
        return None
    rows = []
    for r in raw["rows"][:len(RUNTIMES)]:
        if isinstance(r, dict) and r.get("id") in RUNTIMES and r.get("st") in LEVELS:
            val = str(r.get("value") or "")[:16]
            # 7.6 (аудит): дію перераховуємо тією ж функцією — раніше кеш губив кнопки підкачки й .NET
            rows.append(dict(id=r["id"], st=r["st"], value=val, fix=_fix(r["id"], r["st"])))
    checks = [str(c)[:24] for c in (raw.get("checks") or [])[:20] if isinstance(c, str)]
    ts = raw.get("ts") if isinstance(raw.get("ts"), int) else 0
    return {"rows": rows, "checks": checks, "ts": ts}


def cached():
    import features as F
    return from_cache(F.CFG["gameready_last"])
