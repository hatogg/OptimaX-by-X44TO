"""
OptimaX 7.5.3 — «Прогрів гри» для HDD.

Гра на жорсткому диску посеред раунду дочитує текстури, звуки й моделі, а голівка диска не встигає — фриз. Прогрів
перед матчем просто читає файли потрібних карт: Windows кладе прочитане у свій кеш файлів (standby), і гра бере їх
уже з ОЗП. Нічого в системі не змінюється — лише читання, тож і відкочувати нічого (кеш Windows сама віддає
іншим програмам, коли пам'ять потрібна).

Поки що — CS2: карти лежать окремими файлами game/csgo/maps/*.vpk, плюс спільний покажчик pak01_dir.vpk.
Шлях до гри — з settings.json (дані, а не команда): читаємо лише звичайні файли всередині папки гри, без
посилань і точок підключення.
"""
from __future__ import annotations

import ntpath
import os
import time

import engine as E
import secfs as SF
from i18n import tr

CHUNK = 4 * 2**20
RESERVE_MB = 2048  # стільки вільної пам'яті лишаємо самій грі й Windows
MAX_SHARE = 0.5  # і не більше половини ОЗП
MAX_MAPS = 64
MAP_EXT = ".vpk"
DEMO_MAPS = [("de_mirage", 612), ("de_inferno", 540), ("de_dust2", 380), ("de_nuke", 701), ("de_ancient", 655),
             ("de_anubis", 590), ("de_vertigo", 520), ("de_overpass", 830), ("de_train", 610), ("cs_office", 310)]


def cs2_root(game_dir: str) -> str:
    """Папка game/csgo, якщо це CS2, інакше ""."""
    if not isinstance(game_dir, str) or not game_dir or "\x00" in game_dir or len(game_dir) > 1000:
        return ""
    if not E.IS_WIN:
        return ntpath.join(game_dir, "game", "csgo") if "counter-strike" in game_dir.lower() else ""
    root = os.path.join(game_dir, "game", "csgo")
    return root if os.path.isdir(os.path.join(root, "maps")) and not SF.is_reparse(root) else ""


def _inside(path: str, folder: str) -> bool:
    try:
        return SF.is_under(os.path.realpath(path), os.path.realpath(folder))
    except (OSError, ValueError):
        return False


def maps(root: str) -> list:
    """[{name, files: [шляхи], mb}] — карти CS2, згруповані за назвою: підфайли карти (de_mirage_*.vpk) гра читає
    разом із нею."""
    if not root:
        return []
    if not E.IS_WIN:
        return [dict(name=n, files=[], mb=mb) for n, mb in DEMO_MAPS]
    folder = os.path.join(root, "maps")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    files = {}
    for f in names:
        p = os.path.join(folder, f)
        if not f.lower().endswith(MAP_EXT) or not os.path.isfile(p) or SF.is_reparse(p) or not _inside(p, folder):
            continue
        files[f[:-len(MAP_EXT)].lower()] = p
    out = []
    for base in sorted(files):
        if not any(base.startswith(o + "_") for o in files if o != base):  # головний файл карти
            group = [files[o] for o in files if o == base or o.startswith(base + "_")]
            mb = sum(os.path.getsize(p) for p in group) // 2**20
            out.append(dict(name=base, files=group, mb=mb))
    return out[:MAX_MAPS]


def common(root: str) -> list:
    """Спільні файли, які гра читає для будь-якої карти: покажчик архівів."""
    if not root or not E.IS_WIN:
        return []
    p = os.path.join(root, "pak01_dir.vpk")
    return [p] if os.path.isfile(p) and not SF.is_reparse(p) and _inside(p, root) else []


def budget_mb(mem: dict) -> int:
    """Скільки можна прогріти: вільне й кеш (standby) мінус запас, але не більше половини ОЗП."""
    avail = int(mem.get("free_mb") or 0) + int(mem.get("standby_mb") or 0)
    return max(0, min(avail - RESERVE_MB, int(int(mem.get("total_mb") or 0) * MAX_SHARE)))


def on_hdd(path: str, hw: dict) -> bool:
    letter = (path or "")[:1].upper()
    return bool(letter) and any(d.get("media") == "HDD" and letter in [str(x).upper() for x in d.get("letters") or []]
                                for d in (hw or {}).get("disks") or [])


def warm(root: str, chosen: list, log, progress=None) -> dict:
    """Читає файли вибраних карт і спільні файли. -> {mb, files, seconds, skipped}."""
    import hardware as H
    by = {m["name"]: m for m in maps(root)}
    picked = [by[n] for n in chosen if n in by]
    budget = budget_mb(H.memory_lists())
    plan, total = [], 0
    skipped = []
    for m in picked:
        if total + m["mb"] > budget:
            skipped.append(m["name"])
            continue
        plan.append(m)
        total += m["mb"]
    if skipped:
        log(tr("wu.skip_mem", maps=", ".join(skipped), mb=budget))
    files = common(root) + [p for m in plan for p in m["files"]]
    t0 = time.time()
    done = 0
    buf = bytearray(CHUNK)
    if not E.IS_WIN:
        for i, m in enumerate(plan):
            if E.CANCEL.is_set():
                raise RuntimeError(tr("e.stopped").strip())
            if progress:
                progress(i, len(plan), m["name"])
            done += m["mb"] * 2**20
    for p in files:
        if E.CANCEL.is_set():
            raise RuntimeError(tr("e.stopped").strip())
        if progress:
            progress(done // 2**20, max(1, total), ntpath.basename(p))
        try:
            with open(p, "rb", buffering=0) as f:
                while True:
                    n = f.readinto(buf)
                    if not n:
                        break
                    done += n
                    if E.CANCEL.is_set():
                        raise RuntimeError(tr("e.stopped").strip())
        except OSError as e:  # файл зайнятий оновленням Steam тощо — решта прогрівається
            log(tr("wu.read_err", f=ntpath.basename(p), err=str(e)[:120]))
    secs = round(time.time() - t0, 1)
    mb = done // 2**20
    log(tr("wu.done", mb=mb, n=len(plan), s=secs))
    return dict(mb=mb, maps=[m["name"] for m in plan], seconds=secs, skipped=skipped)
