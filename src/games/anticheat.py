"""
OptimaX 7.8 — античит гри й обережний режим.

acready.py перевіряє, чи пустять античити гру на цьому ПК (TPM, Secure Boot…). Тут — який античит у КОНКРЕТНОЇ гри,
щоб OptimaX не чіпала процес гри, яку захищає суворий античит рівня ядра.

Як визначаємо (лише читання, нічого не запускаємо й не відкриваємо на зміну):
• за іменами файлів і папок у папці гри — тільки перелік імен, вміст не читаємо. Обхід ушир від кореня гри й папки
  exe: ≤ MAX_DEPTH рівнів і ≤ MAX_DIRS папок, без великих ресурсних папок (Content, Paks, StreamingAssets…).
  Символічні посилання й точки з'єднання не розкриваємо (рядок 5 правил: папки ігор пише будь-яка програма), вище
  кореня гри не піднімаємось («steamapps\\common», «Program Files», корінь диска — не папка гри);
• за службами й драйверами, що ЗАПУСТИЛИСЯ разом із грою: знімок запущених служб до гри й після (EnumServicesStatusExW
  через ctypes — без підпроцесів посеред гри). Vanguard (vgc / vgk) і FACEIT працюють завжди — самі по собі гру не
  визначають;
• за вбудованим списком відомих ігор (KNOWN, звірено CHECKED): де не підтверджено, що античит працює на рівні
  ядра, — «можливо рівня ядра».
Знайдене пам'ятаємо для гри в налаштуваннях бібліотеки (library.set_setting(CACHE_KEY)), тож значок у «Бібліотеці» є
ще до запуску гри, а під час гри папку не обходимо вдруге. settings.json пише будь-яка програма користувача — звідти
беремо лише id з AC і значення з білих списків.

Обережний режим (суворий античит — STRICT): OptimaX не змінює пріоритет, потоки (спорідненість) і EcoQoS процесу гри
й не завершує процесів античиту; загальносистемне (схема живлення, служби, таймер, очищення standby) лишається.
"""
from __future__ import annotations

import ctypes
import ntpath
import os
import posixpath
import re
import time

import engine as E
from i18n import tr

CHECKED = "2026-12-13"  # коли звірено KNOWN і правила імен — оновлювати разом із ними
CACHE_KEY = "anticheat"  # library.set_setting: {ключ гри: {ids, how, kernel, ts, dir}}
RESCAN_S = 7 * 24 * 3600  # знайдене в папці перевіряємо знову не частіше ніж раз на тиждень
MAX_DEPTH = 5
MAX_DIRS = 250
MAX_CACHE = 600
BEFORE_EVERY = 60  # с: знімок служб «до гри» оновлюємо, лише коли жодна гра не працює, не частіше
AGAIN_AFTER = 40  # с: другий знімок після запуску (античит, що стартує разом із грою, а не перед нею)

# kernel: True — рівня ядра (власний драйвер); False — ні. strict — обережний режим
AC = {
    "vanguard": dict(name="Riot Vanguard", kernel=True, strict=True),
    "ace": dict(name="Tencent ACE", kernel=True, strict=True),
    "hoyo": dict(name="HoYoverse (mhyprot)", kernel=True, strict=True),
    "ricochet": dict(name="RICOCHET", kernel=True, strict=True),
    "javelin": dict(name="EA Javelin", kernel=True, strict=True),
    "netease": dict(name="NetEase Anti-Cheat", kernel=True, strict=True),
    "gameguard": dict(name="nProtect GameGuard", kernel=True, strict=True),
    "xigncode": dict(name="XIGNCODE3", kernel=True, strict=True),
    "denuvo": dict(name="Denuvo Anti-Cheat", kernel=True, strict=True),
    "faceit": dict(name="FACEIT Anti-Cheat", kernel=True, strict=True),
    # 7.9 (аудит 2): драйвери EagleNT.sys, EQU8_HELPER_NN.sys, BlackCat64.sys
    "hackshield": dict(name="AhnLab HackShield", kernel=True, strict=True),
    "equ8": dict(name="EQU8", kernel=True, strict=True),
    "nexon": dict(name="Nexon Game Security (BlackCipher)", kernel=True, strict=True),
    # EAC і BattlEye: пріоритет і потоки гри змінюють і самі гравці — тут звичайний режим
    "eac": dict(name="Easy Anti-Cheat", kernel=True, strict=False),
    "battleye": dict(name="BattlEye", kernel=True, strict=False),
    "punkbuster": dict(name="PunkBuster", kernel=False, strict=False),
}
ORDER = tuple(AC)
STRICT = frozenset(k for k, v in AC.items() if v["strict"])
HOWS = ("files", "services", "known", "path")

# (а) імена в папці гри: (регулярний вираз, id, що це: dir / file / any)
NAME_RULES = tuple((re.compile(rx, re.I), ac, kind) for rx, ac, kind in (
    (r"^easyanticheat(_eos)?$", "eac", "dir"),
    (r"^easyanticheat(_eos)?[\w.-]*\.(exe|sys|dll)$", "eac", "file"),
    (r"^start_protected_game\.exe$", "eac", "file"),
    (r"^battleye$", "battleye", "dir"),
    (r"^(beservice[\w.-]*\.exe|bedaisy\.sys|beclient(_x64)?\.dll)$", "battleye", "file"),
    (r"^anticheatexpert$", "ace", "dir"),
    (r"^(ace-[a-z0-9]+\.sys|sguard(64)?\.exe)$", "ace", "file"),
    (r"^(mhyprot\d*\.sys|hoyokprotect\.sys)$", "hoyo", "file"),
    (r"^gameguard$", "gameguard", "dir"),
    (r"^(gameguard|gamemon(64)?|npgamemon)\.des$", "gameguard", "file"),  # GameGuard.des лежить поруч з exe
    (r"^hshield$", "hackshield", "dir"),
    (r"^(ehsvc\.dll|hsinst\.dll|eagle(nt|x64)\.sys)$", "hackshield", "file"),
    (r"^equ8$", "equ8", "dir"),
    (r"^(equ8_conf\.json|equ8_helper_\d+\.sys)$", "equ8", "file"),
    (r"^blackcipher$", "nexon", "dir"),
    (r"^(black(cipher|call)(64)?\.aes|blackcat64\.sys)$", "nexon", "file"),
    (r"^xigncode3?$", "xigncode", "dir"),
    (r"^(xhunter1\.sys|x3\.xem)$", "xigncode", "file"),
    (r"^randgrid\.sys$", "ricochet", "file"),
    (r"^eaanticheat$", "javelin", "dir"),
    (r"^eaanticheat[\w.-]*\.(exe|sys|dll)$", "javelin", "file"),
    (r"^neacsafe\d*\.sys$", "netease", "file"),
    (r"^(pbsvc(\.exe)?|pnkbstr[ab]\.exe)$", "punkbuster", "file"),
    (r"^denuvo[ _-]?anti[ _-]?cheat", "denuvo", "any"),
))
# великі ресурсні папки: імен античиту в них немає, а файлів — десятки тисяч
SKIP_DIRS = frozenset({
    "content", "paks", "streamingassets", "movies", "movie", "video", "videos", "audio", "sound", "sounds", "music",
    "wwise", "textures", "shadercache", "shaders", "localization", "locales", "maps", "levels", "saved", "logs",
    "crashes", "screenshots", "_commonredist", "commonredist", "redist", "directx", "dotnet", "vcredist", "mods",
    "workshop", "replays", "demos", "cache", "shadercache.v2", "gamedata", "assets",
})
# папки, що містять ігри, а не є грою: вище за них обхід не піднімається, а як корінь їх не беремо
CONTAINERS = frozenset({
    "steamapps", "common", "steamlibrary", "program files", "program files (x86)", "epic games", "games",
    "gog games", "gog galaxy", "ubisoft", "ubisoft game launcher", "windowsapps", "xboxgames", "users",
    "riot games", "origin games", "ea games", "electronic arts", "battle.net", "downloads", "desktop", "documents",
})
# папки з exe, з яких піднімаємося до кореня гри («Мої ігри» знають лише exe): Binaries\Win64, bin\x64…
BIN_DIRS = frozenset({"bin", "bin64", "bin32", "binaries", "win64", "win32", "x64", "x86", "x86_64", "retail",
                      "shipping", "client"})

# (б) служби й драйвери, що запускаються разом із грою (імена в нижньому регістрі)
SERVICE_RULES = tuple((re.compile(rx, re.I), ac) for rx, ac in (
    (r"^easyanticheat(_eos)?(sys)?$", "eac"),
    (r"^(beservice|bedaisy)$", "battleye"),
    (r"^(ace-[a-z0-9]+|anticheatexpert.*)$", "ace"),
    (r"^(mhyprot\d*|hoyokprotect)$", "hoyo"),
    (r"^eaanticheat", "javelin"),
    (r"^neacsafe\d*$", "netease"),
    (r"^xhunter1$", "xigncode"),
    (r"^(npggsvc|gameguard)$", "gameguard"),
    (r"^(pnkbstr[ab]|pbsvc)$", "punkbuster"),
    (r"^equ8(_helper)?_\d+$", "equ8"),
    (r"randgrid", "ricochet"),
    (r"^denuvo.*anti.?cheat", "denuvo"),
))
# працюють завжди (з Windows чи з клієнтом), а не з конкретною грою — у різниці знімків не рахуються
ALWAYS_ON = frozenset({"vgk", "vgc", "faceit", "faceitservice", "faceitac"})

# процеси античитів (нижній регістр): ніколи не завершуємо й не змінюємо їм пріоритет (monitor.PROTECTED)
AC_PROCS = frozenset({
    "easyanticheat.exe", "easyanticheat_eos.exe", "start_protected_game.exe", "eac_launcher.exe",
    "beservice.exe", "beservice_x64.exe", "sguard64.exe", "sguardsvc64.exe", "ace-tray.exe",
    "eaanticheat.gameservice.exe", "eaanticheat.gameservicelauncher.exe", "gamemon.des", "gamemon64.des",
    "pnkbstra.exe", "pnkbstrb.exe", "vgc.exe", "vgtray.exe", "faceit.exe", "faceitclient.exe", "faceitservice.exe",
    "neacclient.exe", "xxd-0.xem", "blackcipher.aes", "blackcipher64.aes",
})

# (в) відомі ігри: (регулярний вираз по шляхах гри в нижньому регістрі, id, kernel: True — рівня ядра; None — можливо)
KNOWN = tuple((re.compile(rx), ac, kernel) for rx, ac, kernel in (
    # Riot: VALORANT і League of Legends — Vanguard (драйвер vgk стоїть у системі, не в папці гри)
    (r"\\riot games\\(valorant|league of legends)\\|\\(valorant(-win64-shipping)?|league of legends)\.exe$",
     "vanguard", True),
    # 7.8 (аудит): і codNN-cod.exe (BO6 / BO7 / MW4) — як у gamepresets
    (r"\\call of duty( hq)?\\|\\(cod|cod2\d|cod2\d-cod|modernwarfare|blackops\w*|boct)\.exe$", "ricochet", True),
    (r"\\apex legends\\|\\r5apex(_dx12)?\.exe$", "eac", True),
    (r"\\fortnite\\|\\fortniteclient-win64-shipping(_eac(_eos)?)?\.exe$", "eac", True),
    (r"\\(eldenring|rustclient|deadbydaylight-win64-shipping|lostark)\.exe$", "eac", True),
    (r"\\(haloinfinite|huntgame)\.exe$", "eac", None),
    (r"\\pubg\\|\\tslgame(_be)?\.exe$", "battleye", True),
    (r"\\rainbowsix(_be|_vulkan)?\.exe$|\\tom clancy's rainbow six siege\\", "battleye", True),
    (r"\\(dayz_be|arma3_be|escapefromtarkov(_be)?|destiny2)\.exe$", "battleye", True),
    (r"\\(gta5|gta5_enhanced|playgtav)\.exe$", "battleye", True),
    (r"\\delta ?force\\|\\deltaforceclient(-win64-shipping)?\.exe$", "ace", True),
    (r"\\(genshinimpact|yuanshen|starrail|zenlesszonezero)\.exe$", "hoyo", True),
    (r"\\(bf6|bf2042|fc2[4-9])\.exe$|\\battlefield (6|2042)\\", "javelin", True),
    (r"\\marvel ?rivals\\|\\marvel-win64-shipping\.exe$", "netease", True),
))


# ───────────────────────── чисті функції ─────────────────────────
def order(ids) -> list:
    """id античитів без повторів: спершу суворі, далі — за порядком AC."""
    ids = {i for i in ids or () if i in AC}
    return sorted(ids, key=lambda i: (i not in STRICT, ORDER.index(i)))


def from_names(entries) -> set:
    """[(ім'я, це папка)] -> id античитів за іменами (лише імена, вміст файлів не читаємо)."""
    out = set()
    for name, is_dir in entries:
        for rx, ac, kind in NAME_RULES:
            if (kind == "any" or (kind == "dir") == bool(is_dir)) and rx.search(name):
                out.add(ac)
    return out


def from_services(names) -> set:
    out = set()
    for n in names or ():
        n = str(n).lower()
        if n in ALWAYS_ON:
            continue
        for rx, ac in SERVICE_RULES:
            if rx.search(n):
                out.add(ac)
    return out


def new_services(before, after) -> set:
    """Служби, що запустилися разом із грою: є в знімку «після», немає в «до». Завжди ввімкнені — не ознака."""
    before = {str(x).lower() for x in before or ()}
    return from_services({str(x).lower() for x in after or ()} - before)


def _paths(g: dict) -> list:
    """Шляхи гри в нижньому регістрі з «\\» для KNOWN: папка, головний exe та імена exe."""
    out = []
    d = str(g.get("dir") or "")
    if d:
        out.append(d.lower().replace("/", "\\").rstrip("\\") + "\\")
    if g.get("main"):
        out.append(str(g["main"]).lower().replace("/", "\\"))
    for x in g.get("exes") or ():
        if isinstance(x, str) and x:
            out.append("\\" + ntpath.basename(x.replace("/", "\\")).lower())
    return out


def from_known(g: dict) -> dict:
    """{id: kernel} за списком відомих ігор (без звертання до диска)."""
    out = {}
    paths = _paths(g)
    for rx, ac, kernel in KNOWN:
        if any(rx.search(p) for p in paths) and out.get(ac) is not True:
            out[ac] = kernel
    return out


def _join(root: str):
    return ntpath.join if "\\" in root or ":" in root else posixpath.join


def _dkey(d) -> str:
    """7.8 (аудит): папка гри для порівняння записів кешу. Профілі ігор (gameprof.sane_game) знімають кінцевий «\\»,
    а бібліотека — ні: без цього та сама гра була «суворою» на значку й «звичайною» для профілю."""
    return str(d or "").lower().replace("/", "\\").rstrip("\\")


def _is_container(path: str) -> bool:
    parts = [x for x in re.split(r"[\\/]+", path) if x]
    if len(parts) < 2:
        return True  # корінь диска («C:») чи папка в корені Unix-подібної ФС (лише тести)
    return parts[-1].lower() in CONTAINERS


def root_ok(path: str) -> bool:
    """Чи може ця папка бути коренем гри: абсолютна, не корінь диска, не Windows і не папка з іграми."""
    if not isinstance(path, str) or not path or "\x00" in path:
        return False
    if not (ntpath.isabs(path) and ":" in path[:3]) and not path.startswith("/"):
        return False
    low = path.lower().replace("/", "\\").rstrip("\\") + "\\"
    try:
        import features as F
        if low.startswith(F.sys_dirs()):
            return False
    except Exception:  # noqa: BLE001 — без features (чисті тести) лишається перевірка імен
        if low.startswith("c:\\windows\\"):
            return False
    return not _is_container(path)


def game_root(g: dict) -> tuple:
    """(корінь гри, папка головного exe) або ("", ""). Корінь — папка установки з бібліотеки; для «Моїх ігор»
    (відомий лише exe) — піднімаємося з папки exe через типові Binaries\\Win64, bin\\x64…, але не вище кореня."""
    d = str(g.get("dir") or "").rstrip("\\/")
    main = str(g.get("main") or "")
    sep = _join(d or main)
    split = ntpath if sep is ntpath.join else posixpath
    exe_dir = split.dirname(main) if main else ""
    root = d if root_ok(d) else (exe_dir if root_ok(exe_dir) else "")
    if not root:
        return "", ""
    prev = ""
    for _ in range(4):
        name = split.basename(root).lower()
        if not (name in BIN_DIRS or prev == "binaries"):
            break
        parent = split.dirname(root)
        if not root_ok(parent) or parent == root:
            break
        prev, root = name, parent
    if exe_dir and not (exe_dir.lower() + "\\").replace("/", "\\").startswith(
            (root.lower() + "\\").replace("/", "\\")):
        exe_dir = ""
    return root, exe_dir


def scan(root: str, listdir, exe_dir: str = "", max_depth: int = MAX_DEPTH, max_dirs: int = MAX_DIRS) -> dict:
    """Обхід ушир. listdir(path) -> [(ім'я, це папка, це посилання / точка з'єднання)]. Посилання не розкриваємо й
    не рахуємо. -> {ids, dirs, cut: обхід урізано межею}."""
    join = _join(root)
    found, seen, n, cut = set(), set(), 0, False
    queue = [(exe_dir, 0)] if exe_dir and exe_dir.lower() != root.lower() else []
    queue.append((root, 0))
    i = 0
    while i < len(queue):
        path, depth = queue[i]
        i += 1
        key = path.lower()
        if key in seen:
            continue
        if n >= max_dirs:
            cut = True
            break
        seen.add(key)
        n += 1
        entries = []
        for name, is_dir, is_link in listdir(path):
            if is_link:
                continue  # 7.8: посилання й точки з'єднання в папках ігор не розкриваємо
            entries.append((name, is_dir))
            if is_dir and name.lower() not in SKIP_DIRS and not name.lower().endswith("_data"):
                if depth + 1 <= max_depth:
                    queue.append((join(path, name), depth + 1))
                else:
                    cut = True
        found |= from_names(entries)
    return dict(ids=found, dirs=n, cut=cut)


def detect(g: dict, listdir=None, now: float = None) -> dict:
    """Повне визначення (папка гри + відомі ігри) -> запис кешу {ids, how, kernel, ts, dir}."""
    listdir = listdir or _listdir
    known = from_known(g)
    root, exe_dir = game_root(g)
    files = set()
    if root and not _reparse(root, listdir):
        if exe_dir and _link_between(root, exe_dir, listdir):
            exe_dir = ""  # 7.8 (аудит): папка exe за посиланням усередині гри — її не відкриваємо (лише корінь)
        files = scan(root, listdir, exe_dir)["ids"]
    ids = order(set(known) | files)
    how = ""
    kernel = None
    if ids:
        top = ids[0]
        how = "files" if top in files else "known"
        if top == "vanguard" and how == "known":
            how = "path"
        kernel = AC[top]["kernel"] if top in files or known.get(top) else (None if AC[top]["kernel"] else False)
    return dict(ids=ids, how=how, kernel=kernel, ts=int(now or time.time()), dir=_dkey(g.get("dir")))


def merge_services(rec: dict, ids) -> dict:
    """Додати ознаку «служба запустилася з грою» до запису кешу."""
    rec = dict(rec or {})
    old = list(rec.get("ids") or [])
    add = [i for i in order(ids) if i not in old]
    if not add:
        return rec
    new = order(old + add)
    rec["ids"] = new
    if new[0] in add:
        rec["how"] = "services"
        rec["kernel"] = AC[new[0]]["kernel"]
    rec.setdefault("ts", int(time.time()))
    return rec


def sane(rec) -> dict:
    """Запис кешу з settings.json -> лише значення з білих списків або {}."""
    if not isinstance(rec, dict):
        return {}
    ids = order([i for i in rec.get("ids") or [] if isinstance(i, str)]) if isinstance(rec.get("ids"), list) else []
    how = rec.get("how") if rec.get("how") in HOWS else ""
    kernel = rec.get("kernel") if rec.get("kernel") in (True, False, None) else None
    ts = rec.get("ts") if isinstance(rec.get("ts"), int) and not isinstance(rec.get("ts"), bool) else 0
    d = rec.get("dir") if isinstance(rec.get("dir"), str) else ""
    if ids and not how:
        return {}
    return dict(ids=ids, how=how, kernel=kernel, ts=ts, dir=d[:400])


def describe(rec: dict) -> dict:
    """Запис -> {id, name, kernel, strict, how} головного античиту або {}."""
    rec = rec or {}
    ids = rec.get("ids") or []
    if not ids or ids[0] not in AC:
        return {}
    a = ids[0]
    return dict(id=a, name=AC[a]["name"], kernel=rec.get("kernel"), strict=a in STRICT, how=rec.get("how") or "",
                ids=list(ids))


def label(info: dict) -> str:
    """«Античит: Riot Vanguard (рівня ядра) — обережний режим»."""
    if not info:
        return ""
    k = info.get("kernel")
    lvl = tr("v78ac.kernel") if k is True else tr("v78ac.kernel_maybe") if k is None else ""
    text = tr("v78ac.label", name=info["name"]) + (f" ({lvl})" if lvl else "")
    return text + (" — " + tr("v78ac.cautious") if info.get("strict") else "")


def tooltip(info: dict) -> str:
    if not info:
        return ""
    parts = [tr(f"v78ac.how.{info.get('how') or 'known'}", date=CHECKED)]
    parts.append(tr("v78ac.tip_strict") if info.get("strict") else tr("v78ac.tip_normal"))
    return "\n".join(parts)


# ───────────────────────── кеш (налаштування бібліотеки) ─────────────────────────
def _cache() -> dict:
    import library as LB
    raw = LB.setting(CACHE_KEY, {})
    if not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items() if isinstance(k, str) and 0 < len(k) <= 400 and isinstance(v, dict)}


def cached(g: dict) -> dict:
    key = (g or {}).get("key")
    if not isinstance(key, str):
        return {}
    rec = sane(_cache().get(key))
    if rec and rec["dir"] and _dkey(rec["dir"]) != _dkey(g.get("dir")):
        return {}  # гру перевстановили в іншу папку — запис уже не про неї
    return rec


def _entry(g: dict, rec: dict) -> dict:
    return sane(rec) or dict(ids=[], how="", kernel=None, ts=int(time.time()), dir=_dkey(g.get("dir")))


def _store(new: dict) -> None:
    """Записи {ключ гри: запис} — у кеш одним збереженням settings.json (свіжий кеш + нові записи)."""
    import features as F
    import library as LB
    if not new:
        return
    with F.CFG.lock:  # 7.8 (аудит): кеш пишуть потік інтерфейсу й фонове оновлення бібліотеки — без втрат
        data = _cache()
        data.update(new)
        if len(data) > MAX_CACHE:
            for k in sorted(data, key=lambda k: data[k].get("ts") or 0)[:len(data) - MAX_CACHE]:
                data.pop(k, None)
        LB.set_setting(CACHE_KEY, data)


def remember(g: dict, rec: dict) -> None:
    key = (g or {}).get("key")
    if not isinstance(key, str) or not key:
        return
    _store({key: _entry(g, rec)})


def info(g: dict) -> dict:
    """Головний античит гри: з кешу, а якщо гру ще не перевіряли — за відомими іграми (без диска)."""
    if not isinstance(g, dict):
        return {}
    rec = cached(g)
    if not rec or not rec.get("ids"):
        known = from_known(g)
        ids = order(known)
        if ids:
            a = ids[0]
            how = "path" if a == "vanguard" else "known"
            return describe(dict(ids=ids, how=how, kernel=known[a] if AC[a]["kernel"] else False))
    return describe(rec)


def cautious(g: dict) -> dict:
    """Суворий античит -> опис (обережний режим), інакше {}."""
    d = info(g)
    return d if d.get("strict") else {}


def _library_game_for(path: str):
    import library as LB
    low = str(path or "").lower().replace("/", "\\")
    exe = ntpath.basename(low)
    best = None
    for g in LB.games():
        if not isinstance(g, dict) or not isinstance(g.get("dir"), str):
            continue
        if str(g.get("main") or "").lower() == low:
            return g
        d = g["dir"].lower().rstrip("\\/") + "\\"
        if low.startswith(d) and exe in (g.get("exes") or []):
            best = best or g
    return best


def for_exe(path: str) -> dict:
    """Обережний режим для exe гри (повний шлях або лише ім'я): опис суворого античиту або {}."""
    if not isinstance(path, str) or not path:
        return {}
    try:
        g = _library_game_for(path)
    except Exception:  # noqa: BLE001 — бібліотека не прочиталась: лишаються відомі ігри
        g = None
    if g:
        return cautious(g)
    p = path.replace("/", "\\")
    return cautious(dict(dir=ntpath.dirname(p), main=p if "\\" in p else "", exes=[ntpath.basename(p)]))


def strict_exes() -> set:
    """Імена exe ігор бібліотеки із суворим античитом (нижній регістр)."""
    import library as LB
    out = set()
    for g in LB.games():
        if isinstance(g, dict) and cautious(g):
            out |= {str(x).lower() for x in g.get("exes") or [] if isinstance(x, str)}
    return out


def refresh_all(games: list, listdir=None, now: float = None) -> int:
    """Перевірити папки ігор, які ще не перевіряли (чи давно). -> скільки перевірено. Поки працює гра, папки не
    обходимо зовсім (диск і процесор — їй; на слабкому ПК це й поготів) — наступного оновлення бібліотеки, а до того
    діє список відомих ігор."""
    now = now or time.time()
    if _game_running():
        return 0
    data = _cache()
    new = {}
    for g in games or []:
        if not isinstance(g, dict) or not isinstance(g.get("key"), str) or not g["key"]:
            continue
        old = sane(data.get(g["key"]))
        if old and _dkey(old["dir"]) == _dkey(g.get("dir")) and now - old["ts"] < RESCAN_S:
            continue
        # 7.8 (аудит): гру запустили посеред обходу (десятки ігор, сотні папок) — зупиняємось одразу, а не після
        # останньої гри; знайдене досі зберігаємо
        if new and _game_running():
            break
        rec = detect(g, listdir, now)
        if old and old.get("how") == "services":  # ознака зі служб лишається, папка її не скасовує
            rec = merge_services(rec, old["ids"])
        new[g["key"]] = _entry(g, rec)
    # 7.8 (аудит): одне збереження settings.json на весь обхід, а не по одному (з fsync) на кожну гру
    _store(new)
    return len(new)


def _game_running() -> bool:
    import library as LB
    try:
        return any(not s.get("end") for s in LB.sessions() if isinstance(s, dict))
    except Exception:  # noqa: BLE001
        return False


# ───────────────────────── Windows: файли й служби ─────────────────────────
def _junction(entry) -> bool:
    j = getattr(entry, "is_junction", None)  # Python 3.12+
    try:
        if j and j():
            return True
        attrs = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return True  # не змогли перевірити — не заходимо
    return bool(attrs & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _listdir(path: str) -> list:
    out = []
    try:
        with os.scandir(path) as it:
            for e in it:
                try:
                    link = e.is_symlink() or _junction(e)
                    is_dir = (not link) and e.is_dir(follow_symlinks=False)
                except OSError:
                    continue
                out.append((e.name, is_dir, link))
    except OSError:
        return []
    return out


def _reparse(path: str, listdir) -> bool:
    """Сам корінь гри — посилання чи точка з'єднання: не обходимо (лишаються відомі ігри й служби)."""
    if listdir is not _listdir:
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return True
    import stat
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _link_between(root: str, exe_dir: str, listdir) -> bool:
    """7.8 (аудит): чи є посилання / точка з'єднання на шляху від кореня гри до папки exe (scan починає з неї
    напряму, тож без цього Binaries\\Win64-посилання вело б у чужу папку). Не перевірити — вважаємо, що є."""
    split = ntpath if _join(root) is ntpath.join else posixpath
    rel = exe_dir[len(root):].replace("\\", "/").strip("/")
    path = root
    for part in [x for x in rel.split("/") if x]:
        if part == "..":
            return True
        parent, path = path, split.join(path, part)
        if listdir is _listdir:
            if _reparse(path, listdir):
                return True
            continue
        # підставний listdir (тести): посилання — те, що позначив батьківський перелік
        if any(e[0].lower() == part.lower() and e[2] for e in listdir(parent)):
            return True
    return False


DEMO_RUNNING = ("audiosrv", "dhcp", "dnscache", "wlansvc", "vgk")


class _SSP(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulong) for n in ("type", "state", "accepted", "exit", "svc_exit", "checkpoint", "wait",
                                              "pid", "flags")]


class _ESSP(ctypes.Structure):
    _fields_ = [("name", ctypes.c_wchar_p), ("display", ctypes.c_wchar_p), ("st", _SSP)]


def running_services() -> set:
    """Запущені служби й драйвери (імена в нижньому регістрі). Один виклик EnumServicesStatusExW — без підпроцесів,
    тож його можна робити й посеред гри. Не вдалося — порожньо."""
    if not E.IS_WIN:
        return set(DEMO_RUNNING)
    out = set()
    try:
        adv = ctypes.WinDLL("advapi32", use_last_error=True)  # свій екземпляр: argtypes не заважають іншим модулям
        adv.OpenSCManagerW.restype = ctypes.c_void_p
        adv.OpenSCManagerW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong]
        adv.EnumServicesStatusExW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                                              ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                                              ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                                              ctypes.c_wchar_p]
        adv.CloseServiceHandle.argtypes = [ctypes.c_void_p]
        h = adv.OpenSCManagerW(None, None, 0x0004)  # SC_MANAGER_ENUMERATE_SERVICE
        if not h:
            return out
        try:
            resume = ctypes.c_ulong(0)
            for _ in range(8):
                need, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
                size = 256 * 1024
                buf = ctypes.create_string_buffer(size)
                # SERVICE_DRIVER | SERVICE_WIN32 (0x3B), SERVICE_ACTIVE (1), SC_ENUM_PROCESS_INFO (0)
                ok = adv.EnumServicesStatusExW(h, 0, 0x3B, 1, buf, size, ctypes.byref(need), ctypes.byref(count),
                                               ctypes.byref(resume), None)
                more = not ok and ctypes.get_last_error() == 234  # ERROR_MORE_DATA
                arr = ctypes.cast(buf, ctypes.POINTER(_ESSP * count.value)).contents if count.value else []
                out |= {str(x.name).lower() for x in arr if x.name}
                if not more:
                    break
        finally:
            adv.CloseServiceHandle(h)
    except (OSError, AttributeError, ValueError):
        return set()
    return out


class ServiceWatch:
    """Знімок служб до гри й після запуску. idle() — у фоновому такті, коли жодна гра не працює (не частіше
    BEFORE_EVERY); started(ключі) — гра запустилась; tick() — другий знімок через AGAIN_AFTER (не на слабкому ПК)."""

    def __init__(self, snapshot=None, clock=time.time, threads: int = None):
        self.snapshot = snapshot or running_services
        self.clock = clock
        self.before = None
        self.before_ts = 0.0
        self.pending = {}  # ключ гри -> коли зробити другий знімок
        self.threads = threads or os.cpu_count() or 1

    def idle(self) -> None:
        now = self.clock()
        if self.before is None or now - self.before_ts >= BEFORE_EVERY:
            self.before, self.before_ts = self.snapshot(), now
            self.pending.clear()

    def started(self, keys, others: bool = False) -> dict:
        """-> {ключ гри: {id}} — служби античитів, що запустилися з грою (порожні не повертаємо). others — уже
        працювала інша гра: нова служба могла запуститися з нею, тож нікому її не приписуємо."""
        keys = [k for k in keys or () if isinstance(k, str)]
        if self.before is None or not keys or others:
            return {}
        if self.threads > 4:
            for k in keys:
                self.pending[k] = self.clock() + AGAIN_AFTER
        return self._diff(keys)

    def tick(self) -> dict:
        now = self.clock()
        due = [k for k, t in self.pending.items() if t <= now]
        for k in due:
            self.pending.pop(k, None)
        return self._diff(due) if due and self.before is not None else {}

    def _diff(self, keys) -> dict:
        ids = new_services(self.before, self.snapshot())
        return {k: ids for k in keys} if ids else {}


WATCH = ServiceWatch()


def on_services(found: dict, games: list) -> list:
    """Результат ServiceWatch -> у кеш ігор. -> [(гра, опис головного античиту)] тих, у кого з'явився новий."""
    by_key = {g.get("key"): g for g in games or [] if isinstance(g, dict)}
    out = []
    for key, ids in (found or {}).items():
        g = by_key.get(key)
        if not g:
            continue
        old = cached(g)
        rec = merge_services(old or dict(ids=[], how="", kernel=None, ts=int(time.time()),
                                         dir=_dkey(g.get("dir"))), ids)
        if rec.get("ids") != (old or {}).get("ids"):
            remember(g, rec)
            out.append((g, info(g)))
    return out
