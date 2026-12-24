"""
OptimaX 7.6 — «Готовність до ігор»: чи є все, без чого ігри не запускаються або працюють гірше, ніж могли б.

Лише читання. Компоненти Windows — Visual C++ 2015–2022 (x64 і x86), DirectX 9–11 (d3dx9_43 / xinput1_3 з пакета
June 2010, яких немає в Windows і без яких падають старі ігри), .NET Framework 4.8, файл підкачки (без нього ігри
падають на «недостатньо пам'яті», навіть коли її вдосталь). Залізо (XMP, ReBAR, частота) — у «Перевірці збірки».

Виправлення компонентів — apps.install (winget, а DirectX — dxruntime), лише з білого списку пакетів PKG; підкачка —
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
VC_KEY = r"HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\{arch}"
VC_KEY_WOW = r"HKLM\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\{arch}"
NET_KEY = r"HKLM\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full"
NET48 = 528040  # Release .NET Framework 4.8
MM_KEY = r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"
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
    import dxruntime as DX
    left = sorted({os.path.basename(p) for p in DX.missing()})
    return (WARN, str(len(left))) if left else (OK, "")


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
    if any(a == 0 and b == 0 for a, b in sizes):  # 7.9 (аудит): хоч один файл «за розміром системи» росте сам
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


def run_check(log) -> dict:
    rows = check_runtimes()
    for r in rows:
        log(f"  {tr('grd.r.' + r['id'])}: {r['st']} {r['value']}".rstrip())
    return {"rows": rows, "ts": int(time.time())}


def issues_count(res) -> int:
    """Скільки знайдено того, що варто виправити (None — перевірки ще не було)."""
    if not isinstance(res, dict) or not isinstance(res.get("rows"), list):
        return None
    return sum(1 for r in res["rows"] if r.get("st") in (WARN, BAD))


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
    ts = raw.get("ts") if isinstance(raw.get("ts"), int) else 0
    return {"rows": rows, "ts": ts}


def cached():
    import features as F
    return from_cache(F.CFG["gameready_last"])
