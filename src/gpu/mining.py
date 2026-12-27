"""
OptimaX — ігри на майнінговій відеокарті (P106 / P104 / P102, CMP HX).

У таких карт немає відеовиходів: монітор підключено до материнської плати, і картинку виводить вбудована
графіка. Щоб гру малювала майнінгова карта:

• DirectX 10 / 11 / 12 (більшість ігор). Windows уміє малювати на одній карті, а показувати через іншу, — треба лише
  призначити exe гри на «Високу продуктивність» (HKCU\\…\\DirectX\\UserGpuPreferences, GpuPreference=2). OptimaX сама
  знаходить встановлені ігри (Steam, Epic, GOG, Ubisoft і «Мої ігри») і призначає кожен їхній exe — з відкатом через
  журнал. Значення, яке вже хтось задав (користувач у «Графіці» чи «Мої ігри»), не чіпаємо. Монітор на другій карті
  NVIDIA для цього не годиться: офіційний драйвер дає майнінговій карті малювати лише з вбудованою Intel / AMD
  (nv_pair_state) — OptimaX про це попереджає.
• DirectX 9 / 8 і OpenGL. Вони бачать лише відеокарту, до якої підключено монітор, тож налаштування «Графіка» на них
  не діє (перевірено на P106 + HD 4000: CS:Source з «Високою продуктивністю» однаково малює HD 4000). Обхід — шар-
  перекладач у папці гри, лише за згодою й для кожної гри окремо:
    – DXVK (DirectX 9 / 8 → Vulkan; Vulkan старі вбудовані графіки на Windows не мають, тож бачить лише карту);
    – Mesa (pal1000/mesa-dist-win, драйвер d3d12: OpenGL → DirectX 12; карту обирає за змінною
      MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA).
  Бібліотеки тієї самої розрядності, що й exe (x64 чи x86). Онлайн-ігри з античитом можуть не пустити гру з чужою
  d3d9.dll / opengl32.dll. DirectX 9 видно з таблиці імпорту exe або з бібліотек рушія поруч (Source:
  bin\\shaderapidx9.dll). Ігри на Adobe AIR лишаються як є.

Шари не входять в інсталятор (десятки мегабайтів): CI перепаковує збірки mesa-dist-win і DXVK у OptimaX-Mesa-<версія>.zip
та OptimaX-DXVK-<версія>.zip (x64\\ і x86\\ + манифест із сумами) і викладає їх у реліз OptimaX поруч із
SHA256SUMS.txt. Програма завантажує архів лише після перевірки суми й розпаковує в ProgramData\\OptimaX\\<шар>,
доступ до якої лишає тільки адміністраторам і SYSTEM (у ProgramData за замовчуванням будь-хто може створювати файли).
Перед кожним копіюванням у папку гри й перед завантаженням у GPU-тест бібліотеки звіряються із сумами з манифесту.
"""
from __future__ import annotations

import functools
import glob
import hashlib
import json
import ntpath
import os
import re
import shutil
import threading
import time
import zipfile

import engine as E
from i18n import tr

PREF_HIGH = "GpuPreference=2;"
AUTO_EVERY = 15 * 60  # фонова перевірка нових ігор не частіше
MAX_EXES = 40         # exe на одну гру — більше означає, що це не гра, а збірка інструментів
MAX_DEPTH = 4         # game\bin\win64\cs2.exe, Game\Binaries\Win64\Game-Win64-Shipping.exe

ADAPTER_VAR = "MESA_D3D12_DEFAULT_ADAPTER_NAME"
ADAPTER_NAME = "NVIDIA"  # майнінгові карти, які ми розпізнаємо (P106/P104/P102, CMP HX), — усі NVIDIA
ENV_KEY = r"HKCU\Environment"
ENV_ID = "mining:mesa_env"
MESA_ARCHES = ("x64", "x86")  # розрядності шарів (Mesa, DXVK) — як у exe гри
MACHINES = {0x8664: "x64", 0x14C: "x86"}  # ARM64 та інші — без Mesa
VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,3}$")
DEMO_MESA = "26.2.0"

_LOCK = threading.Lock()  # одна зміна за раз: кнопки, фонова перевірка й Mesa пишуть той самий журнал відкату


def _exclusive(fn):
    @functools.wraps(fn)
    def run(*a, **kw):
        if not _LOCK.acquire(blocking=False):
            log = next((x for x in a if callable(x)), kw.get("log")) or (lambda *_: None)
            log(tr("mg.busy"))
            return {"busy": True}
        try:
            return fn(*a, **kw)
        finally:
            _LOCK.release()
    return run


def _dir(p: str) -> str:
    """Папка файлу — і для шляхів Windows у демо-режимі на Linux (там os.path не знає про «\\»)."""
    return ntpath.dirname(p) if "\\" in p else os.path.dirname(p)


def _base(p: str) -> str:
    return ntpath.basename(p) if "\\" in p else os.path.basename(p)


def _join(folder: str, name: str) -> str:
    return ntpath.join(folder, name) if "\\" in folder else os.path.join(folder, name)


def active(hw: dict) -> bool:
    return bool((hw or {}).get("mining_gpu"))


def model(hw: dict) -> str:
    return (hw or {}).get("mining_gpu") or "GPU"


# ───────────────────────── exe: розрядність і що він імпортує ─────────────────────────
def _u16(b: bytes, o: int) -> int:
    return int.from_bytes(b[o:o + 2], "little")


def _u32(b: bytes, o: int) -> int:
    return int.from_bytes(b[o:o + 4], "little")


def pe_info(path: str) -> tuple:
    """-> (машина: "x64" | "x86" | "" — інша чи не PE, імена DLL із таблиць імпорту — звичайної й відкладеної, у
    нижньому регістрі). Читаємо лише заголовки й самі таблиці, а не весь файл: exe ігор бувають по сотні мегабайтів."""
    try:
        with open(path, "rb") as f:
            head = f.read(1 << 16)
            if head[:2] != b"MZ" or len(head) < 0x40:
                return "", set()
            pe = _u32(head, 0x3C)
            if pe + 264 > len(head) or head[pe:pe + 4] != b"PE\0\0":
                return "", set()
            coff = pe + 4
            machine = MACHINES.get(_u16(head, coff), "")
            nsec, opt_size = _u16(head, coff + 2), _u16(head, coff + 16)
            opt = coff + 20
            magic = _u16(head, opt)
            if magic == 0x20B:
                dd = opt + 112
            elif magic == 0x10B:
                dd = opt + 96
            else:
                return machine, set()
            ndd = _u32(head, dd - 4)
            secs = []
            for i in range(min(nsec, 96)):
                s = opt + opt_size + 40 * i
                if s + 40 > len(head):
                    break
                secs.append((_u32(head, s + 12), max(_u32(head, s + 8), _u32(head, s + 16)), _u32(head, s + 20)))

            def off(rva):
                for va, size, raw in secs:
                    if va <= rva < va + size:
                        return rva - va + raw
                return None

            def at(o, n):
                f.seek(o)
                return f.read(n)

            def name(rva):
                o = off(rva)
                if o is None:
                    return ""
                return at(o, 256).split(b"\0", 1)[0].decode("ascii", "replace").strip().lower()

            def ddir(i):
                return (_u32(head, dd + 8 * i), _u32(head, dd + 8 * i + 4)) if i < ndd else (0, 0)

            out = set()
            rva, size = ddir(1)  # IMAGE_IMPORT_DESCRIPTOR: 20 байтів, Name — зміщення 12
            o = off(rva) if rva else None
            if o is not None:
                blob = at(o, min(max(size, 20), 20 * 1024))
                for i in range(0, len(blob) - 19, 20):
                    if not any(blob[i:i + 20]):
                        break
                    if _u32(blob, i + 12):
                        out.add(name(_u32(blob, i + 12)))
            rva, size = ddir(13)  # відкладений імпорт: 32 байти, DllNameRVA — зміщення 4 (якщо Attributes & 1)
            o = off(rva) if rva else None
            if o is not None:
                blob = at(o, min(max(size, 32), 32 * 512))
                for i in range(0, len(blob) - 31, 32):
                    if not any(blob[i:i + 32]):
                        break
                    if _u32(blob, i) & 1 and _u32(blob, i + 4):
                        out.add(name(_u32(blob, i + 4)))
            out.discard("")
            return machine, out
    except (OSError, ValueError, IndexError):
        return "", set()


def pe_imports(path: str) -> set:
    return pe_info(path)[1]


API_SET = ("dx9", "dx10", "dx11", "dx12", "vulkan", "gl")
DX10_PLUS = {"d3d10.dll", "d3d10_1.dll", "d3d11.dll", "d3d12.dll", "dxgi.dll"}
API_DLLS = (("dx9", {"d3d9.dll", "d3d8.dll"}), ("dx10", {"d3d10.dll", "d3d10_1.dll"}), ("dx11", {"d3d11.dll"}),
            ("dx12", {"d3d12.dll"}), ("vulkan", {"vulkan-1.dll"}), ("gl", {"opengl32.dll"}))
DX9_DLL = re.compile(r"(d3d9|dx9)", re.I)  # shaderapidx9.dll, rendersystem_dx9.dll… — рушій вантажить d3d9 сам
ENGINE_DIRS = ("", "bin", os.path.join("bin", "x64"), os.path.join("bin", "win64"))  # Source: hl2.exe + bin\*.dll


def engine_dlls(folder: str) -> tuple:
    """Бібліотеки рушія поруч з exe і в його bin\\ (так лежать ігри на Source: hl2.exe, csgo.exe, left4dead2.exe)."""
    out = []
    # 7.9 (аудит 2): бібліотека DXVK / Mesa, яку поклала сама OptimaX, — не ознака гри: з нею сусідній допоміжний exe
    # «ставав» DirectX 9 іншої розрядності, і шар то ставився, то знімався під час кожного пошуку
    ours = _laid(folder)
    for sub in ENGINE_DIRS:
        try:
            out += [f for f in os.listdir(os.path.join(folder, sub)) if f.lower().endswith(".dll")
                    and (sub or f.lower() not in ours)]
        except OSError:
            pass
    return tuple(out)


def _laid(folder: str) -> set:
    """Бібліотеки в папці, які поклала OptimaX там, де в гри їх не було."""
    return {_base(r["p"]).lower() for kind in LAYERS for r in (E.JOURNAL.get(layer_id(kind, folder)) or {}).get("undo", [])
            if r.get("t") == "file" and r.get("p") and not os.path.lexists(str(r.get("bak") or ""))}


ENGINE_LIBS = ("UnityPlayer.dll",)  # exe Unity — лише заглушка, графічні API імпортує ця бібліотека


def engine_imports(folder: str) -> set:
    out = set()
    for n in ENGINE_LIBS:
        p = os.path.join(folder, n)
        if os.path.isfile(p):
            out |= pe_imports(p)
    return out


def classify(path: str, sibling_dlls: tuple = (), engine: set = None) -> dict:
    """-> {path, api, arch}. api: dx9 (DirectX 9 / 8), dx10, dx11, dx12, gl (OpenGL), vulkan, other — не вдалося
    визначити (рушій вантажить API сам). arch: x64 / x86 / "" — для якої розрядності підходять шари."""
    arch, imps = pe_info(path)
    allimps = imps | (engine or set())
    if imps & {"d3d9.dll", "d3d8.dll"} and not imps & DX10_PLUS:
        api = "dx9"  # DirectX 9 і 8: обидва бачать лише карту з монітором, обидва перекладає DXVK
    elif "opengl32.dll" in imps and not imps & DX10_PLUS:  # 7.9 (аудит): d3d11 + opengl32 — це DirectX
        api = "gl"
    elif not imps & DX10_PLUS and any(DX9_DLL.search(d) for d in sibling_dlls):
        api = "dx9"
    elif "d3d11.dll" in allimps:
        api = "dx11"
    elif "d3d12.dll" in allimps:
        api = "dx12"
    elif allimps & {"d3d10.dll", "d3d10_1.dll"}:
        api = "dx10"
    elif "vulkan-1.dll" in allimps:
        api = "vulkan"
    elif "opengl32.dll" in allimps:
        api = "gl"
    else:
        api = "other"
    found = [a for a, dlls in API_DLLS if allimps & dlls]
    return dict(path=path, api=api, arch=arch, apis=found or [api])


def api_of(path: str, sibling_dlls: tuple = ()) -> str:
    return classify(path, sibling_dlls)["api"]


# ───────────────────────── Steam: формат VDF ─────────────────────────
_VDF_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])')


def vdf_parse(text: str) -> dict:
    """Текстовий VDF Steam (libraryfolders.vdf, appmanifest_*.acf) -> вкладені словники; ключі — у нижньому регістрі."""
    root: dict = {}
    stack, key = [root], None
    for m in _VDF_TOKEN.finditer(text or ""):
        if m.group(2) == "{":
            d: dict = {}
            stack[-1][(key or "").lower()] = d
            stack.append(d)
            key = None
        elif m.group(2) == "}":
            if len(stack) > 1:
                stack.pop()
            key = None
        else:
            s = re.sub(r"\\(.)", r"\1", m.group(1))
            if key is None:
                key = s
            else:
                stack[-1][key.lower()] = s
                key = None
    return root


def _read(path: str, limit: int = 4 << 20) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


STEAM_SKIP_IDS = {"228980", "1070560", "1391110", "1628350", "1826330", "2180100", "1493710", "1420170", "1580130",
                  "1887720", "2348590", "2805730", "3658110"}  # Steamworks Redistributables, Steam Linux Runtime, Proton
STEAM_SKIP_NAME = re.compile(r"redistributable|steam linux runtime|^proton\b|steamworks", re.I)


def steam_root() -> str:
    for path, name in ((r"HKCU\Software\Valve\Steam", "SteamPath"),
                       (r"HKLM\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                       (r"HKLM\SOFTWARE\Valve\Steam", "InstallPath")):
        v = E.reg_get(path, name)
        if v and str(v[1]).strip():
            return os.path.normpath(str(v[1]).strip())
    return ""


def steam_games(root: str = None) -> list:
    root = steam_root() if root is None else root
    if not root:
        return []
    libs = [root]
    lf = vdf_parse(_read(os.path.join(root, "steamapps", "libraryfolders.vdf")))
    lf = lf.get("libraryfolders") or {}
    for k, v in lf.items():
        if k.isdigit():
            p = v.get("path") if isinstance(v, dict) else v
            if p:
                libs.append(os.path.normpath(p))
    out, seen = [], set()
    for lib in libs:
        if lib.lower() in seen:
            continue
        seen.add(lib.lower())
        pattern = os.path.join(glob.escape(os.path.join(lib, "steamapps")), "appmanifest_*.acf")  # «D:\Games [SSD]»
        for acf in sorted(glob.glob(pattern)):
            st = vdf_parse(_read(acf, 1 << 20)).get("appstate") or {}
            appid, name, inst = str(st.get("appid") or ""), st.get("name") or "", st.get("installdir") or ""
            if not inst or appid in STEAM_SKIP_IDS or STEAM_SKIP_NAME.search(name):
                continue
            # 7.4: installdir — дані з теки Steam, куди пише звичайна програма: абсолютний шлях чи «..» підмінив би
            # теку гри на будь-яку іншу (а з неї беруться exe для пріоритету й призначення відеокарти)
            if os.path.isabs(inst) or ntpath.isabs(inst) or ".." in inst.replace("/", "\\").split("\\"):
                continue
            d = os.path.join(lib, "steamapps", "common", inst)
            if os.path.isdir(d):
                out.append(dict(name=name or inst, store="steam", dir=d, appid=appid))
    return out


def epic_games(folder: str = None) -> list:
    folder = folder or os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "Epic", "EpicGamesLauncher",
                                    "Data", "Manifests")
    out = []
    for item in sorted(glob.glob(os.path.join(glob.escape(folder), "*.item"))):
        try:
            m = json.loads(_read(item, 1 << 20))
        except ValueError:
            continue
        cats = [str(c).lower() for c in m.get("AppCategories") or []]
        if m.get("bIsIncompleteInstall") or (cats and "games" not in cats):
            continue  # недовстановлене, рушії (Unreal Engine) і плагіни
        d = m.get("InstallLocation") or ""
        if d and os.path.isdir(d):
            exe = str(m.get("LaunchExecutable") or "")
            # 7.5.1: маніфест Epic пише звичайна програма — exe гри лише всередині її теки (як installdir у Steam)
            if os.path.isabs(exe) or ntpath.isabs(exe) or ".." in exe.replace("/", "\\").split("\\"):
                exe = ""
            out.append(dict(name=m.get("DisplayName") or os.path.basename(d), store="epic", dir=os.path.normpath(d),
                            main=os.path.normpath(os.path.join(d, exe)) if exe else "", epic=m.get("AppName") or ""))
    return out


def gog_games() -> list:
    out = []
    base = r"HKLM\SOFTWARE\WOW6432Node\GOG.com\Games"
    for sub in E.reg_subkeys(base):
        key = f"{base}\\{sub}"
        d = E.reg_get(key, "path")
        if d and os.path.isdir(str(d[1])):
            n = E.reg_get(key, "gameName")
            exe = E.reg_get(key, "exe")
            out.append(dict(name=str(n[1]) if n else os.path.basename(str(d[1])), store="gog",
                            dir=os.path.normpath(str(d[1])), main=str(exe[1]) if exe else ""))
    return out


def ubisoft_games() -> list:
    out = []
    base = r"HKLM\SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"
    for sub in E.reg_subkeys(base):
        d = E.reg_get(f"{base}\\{sub}", "InstallDir")
        if d and os.path.isdir(str(d[1])):
            p = os.path.normpath(str(d[1]))
            out.append(dict(name=os.path.basename(p), store="ubisoft", dir=p, ubi=sub if sub.isdigit() else ""))
    return out


def xbox_games(roots: list = None) -> list:
    """Xbox / Game Pass: <диск>:\\XboxGames\\<Гра>\\Content з MicrosoftGame.Config."""
    out = []
    for root in (_fixed_drives() if roots is None else roots):
        for p in _children(os.path.join(root, "XboxGames")):
            content = os.path.join(p, "Content")
            if os.path.isfile(os.path.join(content, "MicrosoftGame.Config")):
                out.append(dict(name=os.path.basename(p), store="other", dir=content))
    return out


# 7.9 (аудит 2): мережевий шлях чи шлях пристрою (\\сервер\ресурс, //сервер, \\?\, \??\). settings.json пише будь-яка
# програма, а вже сама перевірка «чи є файл» відправила б чужому серверу NTLM-відбиток із процесу з правами адміністратора
_REMOTE = re.compile(r"\\|/[/\\?]")


def my_games() -> list:
    """«Мої ігри» OptimaX: тут відомий сам exe, папку не скануємо."""
    import features as F
    out = []
    for g in F.CFG["games"] or []:
        p = g.get("path") or ""
        if p.lower().endswith(".exe") and not _REMOTE.match(p) and os.path.isfile(p):
            out.append(dict(name=F.game_name(p), store="mine", dir=os.path.dirname(p), exes=[p]))
    return out


# ───────────────────────── 7.8: ігри поза лаунчерами ─────────────────────────
# Steam / Epic / GOG / Ubisoft знаходили не все: ігри з власним інсталятором (Riot, EA, Battle.net, Rockstar, окремі
# ігри на кшталт Standoff 2), розпаковані в D:\Games, перенесені з іншого диска. Без них не працювали ні призначення
# на майнінгову карту, ні «без ліміту 60 FPS», ні автоматичний режим гри. Тепер — ще три джерела: записи «Програми та
# засоби» Windows, папки на корені дисків і в D:\Games-подібних папках, і ігри, які OptimaX побачила запущеними на
# весь екран. Папку вважаємо грою лише за ознаками рушія чи ігрових даних, а не за самим exe з DirectX: його мають і
# браузери, і OBS.
GAME_DLLS = {"unityplayer.dll", "gameassembly.dll", "steam_api.dll", "steam_api64.dll", "eossdk-win64-shipping.dll",
             "eossdk-win32-shipping.dll", "galaxy.dll", "galaxy64.dll", "binkw32.dll", "binkw64.dll", "bink2w32.dll",
             "bink2w64.dll", "fmod.dll", "fmod64.dll", "fmodex.dll", "fmodex64.dll", "fmodstudio.dll",
             "fmodstudio64.dll"}
GAME_DATA_EXT = (".pak", ".vpk", ".ucas", ".utoc", ".bundle", ".assets", ".rpf", ".forge", ".bsa", ".ba2", ".wad",
                 ".pck", ".unity3d", ".resource")
# Chromium / CEF / Electron: їхні resources.pak — не ігрові дані
CHROMIUM = {"chrome_100_percent.pak", "libcef.dll", "chrome_elf.dll", "v8_context_snapshot.bin", "app.asar",
            "electron.asar", "snapshot_blob.bin"}
GAMES_PARENT = re.compile(r"^(games|игры|ігри|igry|ihry|my games|portable games)$", re.I)
ROOT_SKIP = {"windows", "windows.old", "program files", "program files (x86)", "programdata", "users", "documents and "
             "settings", "$recycle.bin", "system volume information", "recovery", "perflogs", "msocache", "intel",
             "amd", "nvidia", "drivers", "boot", "efi", "config.msi", "onedrivetemp", "$windows.~bt", "$windows.~ws",
             "$winreagent", "$sysreset", "inetpub", "xboxgames", "optimax", "steamlibrary", "steam",
             "epic games", "gog games", "gog galaxy"}  # бібліотеки лаунчерів — їхні джерела вище
UNINSTALL_KEYS = (r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                  r"HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
                  r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")
MAX_UNINSTALL = 800
MAX_CHILDREN = 80   # папок на один корінь диска чи папку ігор
AUTO_KEEP = 200     # ігор, побачених запущеними
SEEN_V = 2          # версія джерел пошуку для «нових ігор» (mining.new_games)


def looks_like_game(folder: str) -> bool:
    """Ознаки гри в папці або на рівень нижче: бібліотеки рушія (Unity, Steam, EOS, GOG, Bink, FMOD), папка
    Engine\\ від Unreal поруч з exe чи великі архіви ігрових даних. Лише імена файлів — без читання вмісту.
    7.8 (аудит): архіви даних (.pak тощо) — не ознака, якщо поруч Chromium / Electron (resources.pak є в Chrome, Edge,
    Discord, VS Code, Spotify, лаунчерах): інакше браузери йшли б на майнінгову карту й у режим гри. Рушій гри
    (UnityPlayer, steam_api, Engine\\) важить більше: гра з вбудованим браузером лишається грою."""
    try:
        top = os.listdir(folder)
    except OSError:
        return False
    if len(top) > 3000:
        return False
    names = {n.lower() for n in top}
    if names & GAME_DLLS:
        return True
    if "engine" in names and any(n.endswith(".exe") for n in names):
        return True  # Unreal: Game.exe + Engine\ + Game\Binaries\Win64\Game-Win64-Shipping.exe
    deep = set()
    try:
        with os.scandir(folder) as it:
            subs = [e for _, e in zip(range(200), it)]
    except OSError:
        return False
    for e in [x for x in subs if x.is_dir(follow_symlinks=False)][:40]:
        if e.name.lower().endswith("_data") and os.path.isfile(os.path.join(e.path, "globalgamemanagers")):
            return True  # Unity: Game_Data\globalgamemanagers
        try:
            with os.scandir(e.path) as it:
                inner = {x.name.lower() for _, x in zip(range(500), it)}
        except OSError:
            continue
        if inner & GAME_DLLS:
            return True
        deep |= inner
    if (names | deep) & CHROMIUM:
        return False
    return any(n.endswith(GAME_DATA_EXT) for n in names | deep)


def uninstall_games() -> list:
    """Ігри з «Програм та засобів» Windows: власні інсталятори (Riot, EA, Battle.net, Rockstar, окремі ігри)."""
    out, n = [], 0
    for base in UNINSTALL_KEYS:
        for sub in E.reg_subkeys(base):
            n += 1
            if n > MAX_UNINSTALL:
                return out
            key = f"{base}\\{sub}"
            sysc = E.reg_get(key, "SystemComponent")
            if sysc and sysc[1] == 1:
                continue
            d = E.reg_get(key, "InstallLocation")
            path = os.path.normpath(str(d[1]).strip().strip('"')) if d and str(d[1]).strip() else ""
            if not path or len(path) <= 3 or not os.path.isdir(path):
                continue
            if os.path.basename(path).lower() in ROOT_SKIP or not looks_like_game(path):
                continue
            name = E.reg_get(key, "DisplayName")
            out.append(dict(name=str(name[1]).strip() if name and str(name[1]).strip() else os.path.basename(path),
                            store="other", dir=path))
    return out


def _fixed_drives() -> list:
    if not E.IS_WIN:
        return []
    import ctypes
    import string
    k = ctypes.windll.kernel32
    mask = k.GetLogicalDrives()
    return [f"{ch}:\\" for i, ch in enumerate(string.ascii_uppercase)
            if mask & (1 << i) and k.GetDriveTypeW(f"{ch}:\\") == 3]  # DRIVE_FIXED


def _children(folder: str) -> list:
    try:
        names = sorted(os.listdir(folder), key=str.lower)
    except OSError:
        return []
    out = []
    for n in names:
        p = os.path.join(folder, n)
        if n.startswith((".", "$")) or n.lower() in ROOT_SKIP or not os.path.isdir(p):
            continue
        out.append(p)
        if len(out) >= MAX_CHILDREN:
            break
    return out


def folder_games(roots: list = None) -> list:
    """Ігри в папках на корені дисків (D:\\Standoff 2) і в папках ігор (D:\\Games\\…, «Игры», «Ігри»)."""
    out = []
    for root in (_fixed_drives() if roots is None else roots):
        for p in _children(root):
            if GAMES_PARENT.match(os.path.basename(p)):
                out += [dict(name=os.path.basename(c), store="other", dir=c) for c in _children(p)
                        if looks_like_game(c)]
            elif looks_like_game(p):
                out.append(dict(name=os.path.basename(p), store="other", dir=p))
    return out


def _holds_exe(d: str, exes) -> bool:
    """Тека d (нижній регістр) містить один із уже побачених exe — отже це корінь гри, яку вже додало раніше джерело."""
    return any(e.startswith(d + "\\") or e.startswith(d + "/") for e in exes)


# 7.9 (аудит): поля профілю, що описують вибір режиму, — лише разом: «by» чи «crashed» від одного запису поруч із
# режимом іншого перетворили б вибір людини на автоматичний
MODE_KEYS = ("mode", "by", "prev", "applied", "why", "crashed")


def _join_profiles(old: dict, new: dict) -> dict:
    """Два профілі карти однієї гри — в один. Режим, який вибрала людина, важить більше за підбір OptimaX і за запис
    без режиму ({name, checks} з'являється вже після першої перевірки); решту полів лише доповнюємо."""
    def chosen(p):
        return p.get("mode") in MODES and p.get("by") != "auto"
    win, lose = (old, new) if chosen(old) and not chosen(new) else (new, old)
    if win.get("mode") in MODES:
        lose = {k: v for k, v in lose.items() if k not in MODE_KEYS}
    res = {**lose, **win}
    if new.get("name"):
        res["name"] = new["name"]
    return res


def _move_profile(old: str, new: str) -> None:
    """Дані гри (режим карти, «Профіль гри», коли він діяв) — зі старого ключа-папки на новий. «Профіль гри», який на
    новому ключі вже є, не чіпаємо."""
    import features as F
    import gameprof as GP
    if old == new:
        return
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})
        profs = m.get("profiles")
        if isinstance(profs, dict) and old in profs:
            profs = dict(profs)
            a, b = profs.pop(old), profs.get(new)
            profs[new] = _join_profiles(a if isinstance(a, dict) else {}, b if isinstance(b, dict) else {})
            F.CFG["mining"] = dict(m, profiles=profs)
        gp = F.CFG["game_profiles"]
        if isinstance(gp, dict) and old in gp and new not in gp:
            F.CFG["game_profiles"] = {new if k == old else k: v for k, v in gp.items()}
        # 7.9 (аудит): без цих проміжків «що реально дало» забувало всі сесії, зіграні з профілем до злиття
        hist = GP.hist_all()
        if old in hist:
            hist[new] = sorted(hist.pop(old) + hist.get(new, []))[-GP.HIST_KEEP:]
            F.CFG[GP.HIST_KEY] = hist
        # 7.9 (аудит 2): записи FPS теж пам'ятають свою гру (row["key"])
        fps = F.CFG["game_fps"]
        if isinstance(fps, dict) and any(r.get("key") == old for v in fps.values() for r in v):
            F.CFG["game_fps"] = {e: [dict(r, key=new) if r.get("key") == old else r for r in v] for e, v in fps.items()}


def _shelf(d: str, exes: list) -> bool:
    """Тека d — не гра, а полиця з кількома іграми (D:\\Stuff\\<гра>). exes — додані вручну exe, що лежать у ній. Ознаки:
    вони в різних підтеках (навіть якщо поруч валяються інсталятори, як у «Завантаженнях») або поруч немає жодного exe,
    а підтека сама схожа на гру. Рушій просто в теці — це таки гра."""
    try:
        names = {n.lower() for n in os.listdir(d)}
    except OSError:
        return False
    loose = any(n.endswith(".exe") for n in names)
    if names & GAME_DLLS or ("engine" in names and loose):
        return False
    parts = [re.split(r"[\\/]", p[len(d.rstrip("\\/")) + 1:]) for p in exes]
    subs = {x[0].lower() for x in parts if len(x) > 1}
    return len(subs) > 1 or not loose and any(looks_like_game(os.path.join(d, s)) for s in subs)


def _join_mine(g: dict, games: list) -> bool:
    """7.9: exe з «Моїх ігор» лежить у грі, яку знайшов лаунчер чи пошук, — та сама гра: назва, обкладинка й запуск —
    звідти («ARC Raiders», а не «PioneerGame»), а вибраний користувачем exe додаємо до неї. -> чи приєднали."""
    p = g["exes"][0]
    host = next((h for h in games if h.get("store") != "mine" and _holds_exe(game_key(h), (p.lower(),))), None)
    if not host:
        return False
    if not any(x["path"].lower() == p.lower() for x in host["exes"]):
        d = os.path.dirname(p)
        host["exes"].append(classify(p, engine_dlls(d), engine_imports(d)))
    host["own"] = host.get("own", []) + [p.lower()]
    if not host.get("main") and not LAUNCHER_RE.search(_base(p)):
        host["main"] = p
    _move_profile(game_key(g), game_key(host))
    return True


def _game_root(d: str) -> str:
    """7.8 (аудит): корінь гри для exe з глибини (…\\Game\\Binaries\\Win64): найближча з 4 батьківських папок,
    що схожа на гру (не вище — там уже «D:\\Games» з іншими іграми); немає такої — сама папка exe."""
    if looks_like_game(d):
        return d
    cur = d
    for _ in range(4):
        up = os.path.dirname(cur)
        if not up or up == cur or len(up) <= 3 or GAMES_PARENT.match(os.path.basename(up)):
            break
        if looks_like_game(up):
            return up
        cur = up
    return d


def seen_games() -> list:
    """Ігри, які OptimaX бачила запущеними на весь екран (remember_seen) — exe відомий, папку не скануємо."""
    import features as F
    out = []
    for _key, p in sorted(((F.CFG["mining"] or {}).get("auto_exes") or {}).items()):
        if isinstance(p, str) and p.lower().endswith(".exe") and not _REMOTE.match(p) and os.path.isfile(p):
            out.append(dict(name=F.game_name(p), store="auto", dir=os.path.dirname(p), exes=[p]))
    return out


def _browser_shell(folder: str) -> bool:
    """Поруч з exe — Chromium / Electron і жодної бібліотеки ігрового рушія."""
    try:
        names = {n.lower() for _, n in zip(range(3000), os.listdir(folder))}
    except OSError:
        return False
    return bool(names & CHROMIUM) and not names & GAME_DLLS


def remember_seen(path: str) -> bool:
    """Повноекранну програму малює майнінгова карта (чи вона з папки ігор) — запам'ятовуємо як гру. -> нова?"""
    import features as F
    exe = ntpath.basename(path or "").lower()
    if not exe.endswith(".exe"):
        return False
    # 7.8 (аудит): ключ — увесь шлях (game.exe, client.exe, launcher.exe бувають у багатьох ігор: друга з тим самим
    # ім'ям раніше не запам'ятовувалась); читання й запис — під замком налаштувань (пише й фоновий потік)
    key = path.lower()
    if _browser_shell(ntpath.dirname(path)):
        # 7.8 (аудит): Electron / CEF-програма (Discord, VS Code, лаунчер) у папці ігор — не гра: інакше вона
        # потрапила б в автоматичний режим гри (закриття фонових програм, пріоритет) і на майнінгову карту
        return False
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})
        seen = {k: v for k, v in (m.get("auto_exes") or {}).items() if isinstance(k, str) and isinstance(v, str)}
        if key in seen or any(v.lower() == key for v in seen.values()):
            return False
        seen[key] = path
        m["auto_exes"] = dict(list(seen.items())[-AUTO_KEEP:])
        m["last_scan"] = 0  # пошук і призначення ігор (якщо ввімкнено) — на найближчому фоновому такті
        F.CFG["mining"] = m
    return True


SKIP_DIRS = {"_commonredist", "commonredist", "redist", "_redist", "redistributables", "redistributable", "__installer",
             "installer", "installers", "directx", "dxsetup", "vcredist", "dotnet", "support", "prereq", "prereqs",
             "prerequisites", "easyanticheat", "battleye", "crashreporter", "crashpad", "uninstall", "__overlay",
             "eac", "anticheat"}
SKIP_EXE = re.compile(
    r"^(unins\d*|uninstall.*|setup.*|install(er)?\b.*|vc_?redist.*|dxsetup|dxwebsetup|dotnet.*|ndp\d.*|"
    r"ue\d?prereqsetup.*|.*crash.*|easyanticheat.*|eac_?launcher|beservice.*|battleye.*|cefsharp\..*|"
    r"qtwebengineprocess|.*webhelper.*|.*updater.*|.*redist.*|oalinst|physx.*|dxdiag|touchup|cleanup|"
    r"notification_helper|vcpkgsrv|gamelaunchhelper|7za?)\.exe$", re.I)


def scan_exes(folder: str) -> list:
    """exe гри в папці (до MAX_DEPTH рівнів), без інсталяторів, перерозподілюваних пакетів і звітів про збої.
    -> [{path, api, arch}] — спершу ближчі до кореня."""
    found = []
    root_depth = folder.rstrip("\\/").count(os.sep)
    for dp, dns, fns in os.walk(folder):
        depth = dp.rstrip("\\/").count(os.sep) - root_depth
        dns[:] = sorted(d for d in dns if d.lower() not in SKIP_DIRS and depth < MAX_DEPTH)
        for fn in sorted(fns):
            if fn.lower().endswith(".exe") and not SKIP_EXE.match(fn):
                found.append((depth, os.path.join(dp, fn)))
        if len(found) > MAX_EXES * 4:
            break
    found.sort(key=lambda x: (x[0], x[1].lower()))
    dlls: dict = {}
    eng: dict = {}
    out = []
    for _, p in found[:MAX_EXES]:
        d = os.path.dirname(p)
        if d not in dlls:
            dlls[d], eng[d] = engine_dlls(d), engine_imports(d)
        out.append(classify(p, dlls[d], eng[d]))
    return out


def _risky_folder(folder: str) -> str:
    """Adobe AIR — на майнінгових картах ті самі сині екрани, що й старі ігри DirectX 9."""
    if os.path.isdir(os.path.join(folder, "Adobe AIR")) or os.path.isfile(os.path.join(folder, "Adobe AIR.dll")):
        return "air"
    return ""


def discover() -> list:
    """Встановлені ігри з exe й тим, що вони використовують. -> [{name, store, dir, exes: [{path, api, arch}], risk}]"""
    if not E.IS_WIN:
        return demo_games()
    games, seen, seen_exes = [], set(), set()
    try:
        services = system_services()  # 6.17: системні драйвери античитів — один раз на весь пошук
    except Exception:  # noqa: BLE001 — без реєстру лишається пошук по папці гри
        services = set()
    # 7.8: і ігри поза лаунчерами — «Програми та засоби», папки на дисках, побачені запущеними (спершу лаунчери: у
    # них точніші назва й запуск, а та сама папка вдруге не береться)
    # 7.8 (аудит): побачені запущеними — останніми: exe з папки гри, яку знайшло інше джерело, — та сама гра (інакше
    # двійник без профілю обходив би «Оригінал» і захист від вильотів)
    import overlay as OV
    never = OV.NEVER
    # 7.9: «Мої ігри» — після лаунчерів (_join_mine). 7.9 (аудит): і після пошуку по папках та «Програм та засобів»:
    # інакше гра Riot, EA чи розпакована, щойно її exe додали вручну, губила назву, решту exe і свій профіль
    for src in (steam_games, epic_games, gog_games, ubisoft_games, xbox_games, uninstall_games, folder_games, my_games,
                seen_games):
        try:
            items = src()
        except Exception:
            items = []
        if src is my_games:
            # полиця з іграми, а не гра: точніший запис — вибраний людиною (двійник обходив би його режим)
            own = [p for g in items for p in g["exes"]]
            for h in [h for h in games if h.get("store") == "other" and _shelf(
                    h["dir"], [p for p in own if _holds_exe(game_key(h), (p.lower(),))])]:
                games.remove(h)
                seen.discard(game_key(h))
            seen_exes = {x["path"].lower() for h in games for x in h["exes"]}
        for g in items:
            if src is my_games and _join_mine(g, games):
                continue
            key = g["dir"].lower().rstrip("\\/")
            if src is my_games:
                # 7.9 (аудит): гру додала людина — її тека може містити іншу «мою» гру (порядок додавання нічого не
                # вирішує), а папка, де пошук не знайшов жодного exe, її не закриває
                if any(game_key(h) == key for h in games):
                    continue
            # 7.9 (аудит): folder_games / uninstall_games дають корінь гри; якщо він містить уже доданий exe — та сама
            # гра, не дублюємо (беремо перший, точніший запис)
            elif key in seen or _holds_exe(key, seen_exes):
                continue
            if src is seen_games:
                exe = (g.get("exes") or [""])[0].lower()
                if any(exe.startswith(d + "\\") for d in seen):
                    continue
                g["dir"] = _game_root(g["dir"])  # античит і ризик — з кореня гри, не з папки exe (Binaries\Win64)
                key = g["dir"].lower().rstrip("\\/")
                if key in seen:
                    continue
            seen.add(key)
            if "exes" in g:
                g["exes"] = [classify(p, engine_dlls(os.path.dirname(p)), engine_imports(os.path.dirname(p)))
                             for p in g["exes"]]
            else:
                g["exes"] = scan_exes(g["dir"])
                main = g.get("main") or ""
                if main and os.path.isfile(main) and not any(x["path"].lower() == main.lower() for x in g["exes"]):
                    g["exes"].insert(0, classify(main, engine_dlls(os.path.dirname(main)),
                                                 engine_imports(os.path.dirname(main))))
            # 7.8 (аудит): браузери, плеєри, лаунчери (overlay.NEVER) — не exe гри, навіть у її папці
            g["exes"] = [x for x in g["exes"] if ntpath.basename(x["path"]).lower() not in never]
            g["risk"] = _risky_folder(g["dir"])
            g["anticheat"] = anticheat(g["dir"]) or system_anticheat(g, services)
            if g["exes"]:
                refine(g)
                games.append(g)
                seen_exes.update(x["path"].lower() for x in g["exes"])  # щоб корінь тієї ж гри далі не став дублем
    vac = steam_vac({str(g["appid"]) for g in games if g.get("appid")})
    for g in games:
        g["vac"] = str(g.get("appid") or "") in vac
        ac_found(g)  # обхід папок — тут, у фоні, а не коли сторінка малює рядок гри
        for kind in LAYERS:
            for d in layer_folders_on(g, kind):
                layer_live(kind, d)  # і суми бібліотек (Mesa — десятки мегабайтів)
    return sorted(games, key=lambda g: g["name"].lower())


# античит Valve (VAC) у файлах гри не видно — такі ігри знаємо за номером у Steam: сама OptimaX бібліотек їм не додає
# (запасний перелік: точну відповідь дає vac_app() з кешу Steam)
VAC_APPS = {"10", "20", "30", "40", "50", "60", "70", "80", "240", "300", "320", "360", "440", "500", "550", "570",
            "730", "1200", "1250", "4000", "10190", "35450", "42690", "42710", "202990", "212910", "232090", "222880"}
_VAC = [None, frozenset()]  # (шлях, час і розмір файлу, які ігри шукали), знайдені


def steam_vac(ids: set) -> frozenset:
    """Які з цих ігор мають у Steam позначку «Valve Anti-Cheat» (category_8) — з appcache\\appinfo.vdf самої Steam:
    сервери цих ігор карають за чужу d3d9.dll, а у файлах гри VAC не видно. Не прочитався — порожньо."""
    import struct
    root = steam_root()
    path = os.path.join(root, "appcache", "appinfo.vdf") if root else ""
    out = set()
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size, frozenset(ids))
        if _VAC[0] == key:
            return _VAC[1]
        with open(path, "rb") as f:
            magic, _uni = struct.unpack("<II", f.read(8))
            ver = magic & 0xFF
            if magic >> 8 != 0x075644 or not 0x27 <= ver <= 0x29:
                return frozenset()
            name = b"category_8\0"
            if ver == 0x29:  # назви полів — окремою таблицею в кінці файлу
                pos = struct.unpack("<q", f.read(8))[0]
                f.seek(pos)
                names = f.read(32 << 20)[4:].split(b"\0")
                f.seek(16)
                if name[:-1] not in names:
                    return frozenset()
                name = struct.pack("<I", names.index(name[:-1]))
            for _ in range(200_000):
                head = f.read(8)
                if len(head) < 8:
                    break
                app, size = struct.unpack("<II", head)
                if not app:
                    break
                if str(app) in ids:
                    data = f.read(size)
                    if b"\2" + name + b"\1\0\0\0" in data or b"\1" + name + b"1\0" in data:
                        out.add(str(app))
                else:
                    f.seek(size, 1)
    except (OSError, ValueError, struct.error):
        return frozenset()
    _VAC[:] = [key, frozenset(out)]
    return _VAC[1]


def vac_app(g: dict) -> bool:
    app = str(g.get("appid") or "")
    return bool(app) and (app in VAC_APPS or bool(g.get("vac")))


def main_exe(g: dict) -> dict:
    """Власний exe гри: з бази сумісності, інакше головний, інакше найбільший; лаунчери не рахуються. {} — невідомо."""
    import gamedb as DB
    exes = [x for x in g["exes"] if x.get("arch") in MESA_ARCHES]
    known = DB.builtin(g).get("exe", "").lower()
    own = [x for x in exes if known and _base(x["path"]).lower() == known]
    if not own:
        exes = [x for x in exes if not LAUNCHER_RE.search(_base(x["path"]))]
        main = str(g.get("main") or "").lower()
        own = [x for x in exes if x["path"].lower() == main]
        if not own and exes:
            big = max(exes, key=lambda x: _size(x["path"]))
            own = [big] if _size(big["path"]) else exes if len(exes) == 1 else []
    return own[0] if own else {}


def refine(g: dict) -> dict:
    """7.9: рушій гри (g["engine"]) і справжній API головного exe, коли таблиця імпорту його не каже: з рушія,
    бібліотек поруч і рядків exe; а якщо гру вже перевіряли — той, на якому вона малювала насправді."""
    import gameengine as GE
    own = main_exe(g)
    first = [own["path"]] if own else []
    try:
        eng = GE.detect(g["dir"], first + [x["path"] for x in g["exes"] if x["path"] not in first], pe_imports)
        seen = profile(g).get("api")
        if own and (own["api"] == "other" or (own["api"] == "gl" and eng.get("sure"))):
            api = eng["api"] if eng.get("sure") else ""
            if not api and own["api"] == "other":
                api = seen if seen in API_SET else GE.find_api(own["path"], eng, pe_imports)
            if api and api != own["api"]:
                own.update(api=api, guessed=True)
    except Exception:  # noqa: BLE001 — дивні файли однієї гри не мають зірвати пошук решти
        eng = {}
    if eng:
        g.update(engine=eng["engine"], engine_ver=eng["ver"], order=eng["order"])
    return g


def demo_games() -> list:
    root = r"C:\Program Files (x86)\Steam\steamapps\common"
    return [
        dict(name="Counter-Strike 2", store="steam", dir=root + r"\Counter-Strike Global Offensive", risk="", appid="730",
             exes=[dict(path=root + r"\Counter-Strike Global Offensive\game\bin\win64\cs2.exe", api="dx11",
                        arch="x64")]),
        dict(name="Fortnite", store="epic", dir=r"C:\Program Files\Epic Games\Fortnite", risk="", anticheat="EasyAntiCheat",
             exes=[dict(path=r"C:\Program Files\Epic Games\Fortnite\FortniteGame\Binaries\Win64\FortniteClient-Win64-"
                             r"Shipping.exe", api="dx11", arch="x64", apis=["dx11", "dx12"]),
                   dict(path=r"C:\Program Files\Epic Games\Fortnite\FortniteGame\Binaries\Win64\FortniteLauncher.exe",
                        api="other", arch="x64")]),
        dict(name="Half-Life", store="steam", dir=root + r"\Half-Life", risk="",
             exes=[dict(path=root + r"\Half-Life\hl.exe", api="gl", arch="x86")]),
        dict(name="Grand Theft Auto: San Andreas", store="steam", dir=root + r"\Grand Theft Auto San Andreas",
             risk="", exes=[dict(path=root + r"\Grand Theft Auto San Andreas\gta_sa.exe", api="dx9", arch="x86")]),
    ]


# ───────────────────────── призначення ігор на майнінгову карту ─────────────────────────
def gpu_id(exe: str) -> str:
    return "gpu:" + exe.lower()


def exe_state(exe: str) -> str:
    """ours — призначила OptimaX тут; user — вибір уже зроблено (у «Графіці» Windows чи «Мої ігри»): не чіпаємо;
    free — ще ніхто не вибирав."""
    if E.JOURNAL.has(gpu_id(exe)):
        return "ours"
    cur = E.reg_get(E.DX_PREF, exe)
    # 7.9 (аудит): рядок лише з AutoHDR чи «оптимізаціями віконних ігор» (або GpuPreference=0) — карту ще не вибирали
    if cur is None or (isinstance(cur[1], str) and E.kv_get(cur[1], "GpuPreference") in (None, "0")):
        return "free"
    return "user"


def gpu_tweak(game: str, exe: str, gpu: str) -> E.Tweak:
    # 7.9 (аудит): лише параметр GpuPreference — решта параметрів рядка лишається
    t = E.Tweak(gpu_id(exe), "game", [E.KV(E.DX_PREF, exe, "GpuPreference", PREF_HIGH.strip(";").split("=")[1])])
    t._title = tr("mg.t_gpu", game=game, exe=_base(exe), gpu=gpu)
    return t


# ───────────────────────── 7.7: DXVK без ліміту кадрів ─────────────────────────
# Тестова збірка 7.7 вимикала VSync у профілі драйвера NVIDIA для exe гри на майнінговій карті. На P106-100 + HD 4000
# гра з цим профілем впала, а ПК перезавантажився (Kernel-Power 41). Цей шлях прибрано (записи mining:nv:* тестової
# збірки assign відкочує); без ліміту 60 FPS тепер — через DXVK, з яким та сама гра на тому самому ПК працює.
NV_PREFIX = "mining:nv:"  # лише щоб відкотити записи тестової збірки
CONF_PREFIX = "mining:dxvkconf:"  # «mining:» — і «Повернути все» (our_ids) його прибирає
CONF_NAME = "dxvk.conf"
CONF_MARK = "# OptimaX"


def conf_ids(g: dict) -> list:
    """Записи dxvk.conf цієї гри в журналі. 7.9 (аудит): ключ гри змінюється, коли «Моя гра» виявляється грою лаунчера,
    а запис журналу лишається під текою exe — інакше його не бачили ні захист від вильотів, ні «Видалити профіль»."""
    keys = [game_key(g)] + [_dir(x["path"]).lower().rstrip("\\/") for x in g.get("exes") or []]
    return [CONF_PREFIX + k for k in dict.fromkeys(keys) if E.JOURNAL.has(CONF_PREFIX + k)]


def conf_id(g: dict) -> str:
    return (conf_ids(g) or [CONF_PREFIX + game_key(g)])[0]


def conf_text(threads: int = None) -> str:
    """dxvk.conf для гри на майнінговій карті.
    • dxgi.syncInterval / d3d9.presentInterval = 0 — VSync вимкнено, навіть якщо гра його вмикає: без ліміту 60 FPS.
      Монітор 60 Гц однаково показує до 60 кадрів: вищий FPS дає меншу затримку, а карта працює на 100%.
    • dxvk.numCompilerThreads — на процесорі з ≤ 4 потоками компіляція шейдерів лишає грі один потік (за
      замовчуванням DXVK бере всі)."""
    threads = threads or os.cpu_count() or 4
    lines = [f"{CONF_MARK} {E.VERSION}: гра на майнінговій карті через DXVK, без ліміту кадрів.",
             "# Прибрати: OptimaX → Майнінгова карта → режим гри або «Повернути все».",
             "dxgi.syncInterval = 0", "d3d9.presentInterval = 0"]
    if threads <= 4:
        lines.append(f"dxvk.numCompilerThreads = {max(1, threads - 1)}")
    return "\n".join(lines) + "\n"


def conf_wanted(g: dict) -> bool:
    """Без ліміту кадрів — за замовчуванням так; ні — якщо захист від падінь уже прибрав його для цієї гри."""
    import features as F
    return bool((F.CFG["mining"] or {}).get("dxvk_uncap", True)) and profile(g).get("uncap", True) is not False


def conf_source(log=lambda *_: None) -> str:
    """Готовий dxvk.conf у папці шару (ProgramData\\OptimaX\\dxvk — писати туди може лише адміністратор): звідти його
    копіює FILE через журнал. Переписуємо, лише якщо вміст інший."""
    root = layer_root("dxvk")
    _secure(root, log)
    path = os.path.join(root, CONF_NAME)
    data = conf_text().encode("utf-8")
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return path
    except OSError:
        pass
    with open(path, "wb") as f:  # лише \n: так DXVK розбирає рядки напевно
        f.write(data)
    return path


def _foreign_conf(path: str) -> bool:
    """У папці гри вже лежить чужий dxvk.conf (користувача чи гри) — його не замінюємо."""
    try:
        with open(path, "rb") as f:
            return not f.read(64).startswith(CONF_MARK.encode())
    except OSError:
        return False


def conf_tweak(g: dict, folders: list, log) -> E.Tweak:
    """dxvk.conf для гри з DXVK. DXVK читає його з робочої папки процесу, а не з папки exe, тому кладемо і поруч з
    exe, і в корінь гри (з нього лаунчери зазвичай і запускають). None — класти нікуди (усюди чужі dxvk.conf)."""
    dests, ops = [], []
    for d in list(folders) + [g.get("dir") or ""]:
        if d and d.lower().rstrip("\\/") not in dests:
            dests.append(d.lower().rstrip("\\/"))
            dest = _join(d, CONF_NAME)
            if _foreign_conf(dest):
                log(tr("mg.conf_kept", path=dest))
            else:
                ops.append(dest)
    if not ops:
        return None
    src = conf_source(log)
    t = E.Tweak(conf_id(g), "game", [E.FILE(src, dest) for dest in ops])
    t._title = tr("mg.t_conf", game=g["name"])
    return t


# ───────────────────────── монітор на другій NVIDIA (P106 + GT 710) ─────────────────────────
# Монітор на вбудованій графіці: Windows сама вважає її енергоощадною, а майнінгову карту — високопродуктивною, тож
# GpuPreference=2 веде гру на майнінгову карту. Монітор на другій карті NVIDIA — інша річ: офіційний драйвер NVIDIA
# дає майнінговій карті малювати лише в парі з вбудованою графікою Intel / AMD. Поруч з іншою NVIDIA вона працює в
# режимі TCC (лише обчислення, DirectX її не бачить), а переведена в WDDM (nvidia-smi -dm 0) зупиняється з кодом 43.
# EnableMsHybrid (1 — майнінговій, 2 — карті з монітором) цього не змінює: перевірено на P106-100 + GT 710 з драйвером
# 472.12. Тож OptimaX тут нічого не пише в розділи драйверів, а чесно каже, що ця пара для ігор не працює, і що робити.
NV_PAIR_VENDORS = ("nvidia",)
_DEV_RE = re.compile(r"ven_([0-9a-f]{4})&dev_([0-9a-f]{4})", re.I)


def class_keys() -> list:
    """Розділи драйверів відеокарт: [{sub, path, desc, ven, dev}]. Розділи без PCI-ідентифікатора (стандартний
    адаптер Microsoft, віддалений робочий стіл) пропускаємо. Лише читання."""
    out = []
    for sub in E.reg_subkeys(E.GPU_CLASS):
        if not sub.isdigit():
            continue
        path = E.GPU_CLASS + "\\" + sub
        mid, desc = (E.reg_get(path, n) for n in ("MatchingDeviceId", "DriverDesc"))
        m = _DEV_RE.search(str(mid[1]) if mid else "")
        if not m:
            continue
        out.append(dict(sub=sub, path=path, desc=str(desc[1]) if desc else "", ven=int(m.group(1), 16),
                        dev=int(m.group(2), 16)))
    return out


def nv_pair(pr: dict, keys: list = None) -> dict:
    """Майнінгова карта NVIDIA, а монітор — на іншій карті NVIDIA. -> {render, display: адаптери, vendor} або {}.
    DirectX майнінгової карти тут зазвичай не бачить (TCC / код 43) — тоді вона знаходиться за PCI ID серед розділів
    драйверів (keys — class_keys()), без LUID."""
    import gpuinfo as GI
    pr = pr or {}
    m, d = GI.mining_adapter(pr), GI.display_adapter(pr)
    if not d:
        return {}
    if not m or not GI.headless(m):
        keys = class_keys() if keys is None else keys
        k = next((k for k in keys if GI.headless(dict(ven=k["ven"], dev=k["dev"], name=k["desc"]))), None)
        if not k:
            return {}
        m = dict(name=k["desc"] or "GPU", ven=k["ven"], dev=k["dev"], luid="")
    if m.get("luid") and m.get("luid") == d.get("luid"):
        return {}
    vendor = GI.VENDOR_IDS.get(d.get("ven"), "")
    if vendor not in NV_PAIR_VENDORS or GI.VENDOR_IDS.get(m.get("ven")) != vendor:
        return {}
    return dict(render=m, display=d, vendor=vendor)


def nv_pair_state(pr: dict = None) -> dict:
    """-> {state: "na" | "nvpair", render, display, visible}: visible — чи бачить майнінгову карту DirectX."""
    import gpuselect as GS
    pr = pr if pr is not None else GS.cached_probe()
    pair = nv_pair(pr)
    if not pair:
        return dict(state="na")
    return dict(state="nvpair", render=pair["render"].get("name", ""), display=pair["display"].get("name", ""),
                visible=bool(pair["render"].get("luid")))


# ───────────────────────── шари-перекладачі: Mesa (OpenGL) і DXVK (DirectX 9) ─────────────────────────
# OpenGL і DirectX 9 бачать лише відеокарту, до якої підключено монітор, тож «Висока продуктивність» на них не діє.
# Шар поруч з exe перекладає їх на API, що вміє вибрати іншу карту: Mesa — OpenGL → DirectX 12 (адаптер — за
# MESA_D3D12_DEFAULT_ADAPTER_NAME і налаштуванням «Графіка»), DXVK — DirectX 9 / 8 → Vulkan (вбудована графіка старих
# поколінь Vulkan на Windows не має, тож Vulkan бачить лише майнінгову карту).
LAYERS = {
    "mesa": dict(files=("opengl32.dll", "libgallium_wgl.dll", "libglapi.dll", "dxil.dll"),
                 required=("opengl32.dll", "libgallium_wgl.dll"), api="gl", prefix="glmesa:",
                 asset=re.compile(r"^OptimaX-Mesa-(\d+(?:\.\d+)*)\.zip$", re.I)),
    "dxvk": dict(files=("d3d9.dll", "d3d8.dll", "dxgi.dll", "d3d11.dll", "d3d10core.dll"), required=("d3d9.dll",),
                 api="dx9", prefix="dxvk:",
                 asset=re.compile(r"^OptimaX-DXVK-(\d+(?:\.\d+)*)\.zip$", re.I)),
}
MESA_FILES = LAYERS["mesa"]["files"]
DXVK_FILES = LAYERS["dxvk"]["files"]
DEMO_VERSION = {"mesa": DEMO_MESA, "dxvk": "2.6.2"}
# які бібліотеки DXVK потрібні грі на якому API: DirectX 9 / 8 — d3d9 (+ d3d8); DirectX 10 / 11 — dxgi + d3d11 + d3d10core
DXVK_SETS = {"dx9": ("d3d9.dll", "d3d8.dll"), "dx10": ("dxgi.dll", "d3d11.dll", "d3d10core.dll"),
             "dx11": ("dxgi.dll", "d3d11.dll", "d3d10core.dll")}
DXVK_NEEDS = {"dx9": ("d3d9.dll",), "dx10": ("dxgi.dll", "d3d11.dll"), "dx11": ("dxgi.dll", "d3d11.dll")}
DX_APIS = ("dx9", "dx10", "dx11")


def layer_id(kind: str, folder: str) -> str:
    return LAYERS[kind]["prefix"] + folder.lower().rstrip("\\/")


def mesa_id(folder: str) -> str:
    return layer_id("mesa", folder)


def layer_targets(g: dict, kind: str, apis: tuple = None) -> list:
    """Куди класти шар: [(папка exe, розрядність)] для exe з його API (gl — Mesa, dx9 — DXVK; apis — інший набір,
    наприклад DXVK і для DirectX 10 / 11), x64 / x86. Бібліотеки — поруч з exe і тієї ж розрядності: 64-бітна
    opengl32.dll чи d3d9.dll поруч із 32-бітною грою не дасть їй запуститися. Для гри на Source exe лежить у корені, а
    d3d9 вантажить bin\\shaderapidx9.dll — Windows однаково шукає d3d9.dll спершу поруч з exe."""
    if g.get("risk"):
        return []
    apis = apis or (LAYERS[kind]["api"],)
    out, folders = [], {}
    for x in g["exes"]:
        if x["api"] in apis and x.get("arch") in MESA_ARCHES:
            folders.setdefault(_dir(x["path"]).lower(), []).append(x)
    for users in folders.values():
        # 7.9 (аудит 2): у папці вміщується бібліотека лише однієї розрядності. cstrike.exe + cstrike_win64.exe: гра, яку
        # ця бібліотека не влаштовує, не запуститься взагалі — тож такій папці шару не даємо. Лаунчер — не гра
        own = [x for x in users if not LAUNCHER_RE.search(_base(x["path"]))] or users
        arch = own[0]["arch"]
        if any(x["arch"] != arch for x in own) or _other_arch(g, kind, own):
            arch = _sure_arch(g, kind, own)
        if arch:
            out.append((_dir(own[0]["path"]), arch))
    return out


def _layer_dlls(kind: str, own: list) -> set:
    apis = {x["api"] for x in own}
    if apis & {"dx10", "dx11"}:
        apis |= {"dx10", "dx11", "dx12"}  # dxgi.dll у них спільна
    return {n for a in apis for n in DXVK_SETS.get(a, ())} if kind == "dxvk" else {"opengl32.dll"}


def _sure_arch(g: dict, kind: str, own: list) -> str:
    """Поруч exe обох розрядностей: чия бібліотека потрібна напевно — хто імпортує її сам або грає на UnityPlayer тієї ж
    розрядності. Допоміжний config.exe, API якого лише припущено за сусідніми файлами, грі не заважає. "" — не ясно."""
    dlls, folder = _layer_dlls(kind, own), _dir(own[0]["path"])
    unity = {pe_info(os.path.join(folder, n))[0] for n in ENGINE_LIBS if os.path.isfile(os.path.join(folder, n))}
    sure = {x["arch"] for x in g["exes"] if x.get("arch") in MESA_ARCHES and _dir(x["path"]).lower() == folder.lower()
            and (pe_imports(x["path"]) & dlls or x["arch"] in unity)}
    return sure.pop() if len(sure) == 1 and sure <= {x["arch"] for x in own} else ""


def _other_arch(g: dict, kind: str, own: list) -> bool:
    """Чи є поруч exe іншої розрядності, який візьме ті самі бібліотеки. Лаунчер заважає, лише якщо імпортує їх сам."""
    apis = {x["api"] for x in own}
    if apis & {"dx10", "dx11"}:
        apis |= {"dx10", "dx11", "dx12"}
    dlls = _layer_dlls(kind, own)
    folder, arch = _dir(own[0]["path"]).lower(), own[0]["arch"]
    for x in g["exes"]:
        if (x.get("arch") not in MESA_ARCHES or x["arch"] == arch or _dir(x["path"]).lower() != folder
                or not apis & {x["api"], *(x.get("apis") or ())}):
            continue
        if not LAUNCHER_RE.search(_base(x["path"])) or pe_imports(x["path"]) & dlls:
            return True
    return False


def gl_targets(g: dict) -> list:
    return layer_targets(g, "mesa")


def gl_folders(g: dict) -> list:
    return [d for d, _ in layer_targets(g, "mesa")]


def layer_live(kind: str, folder: str) -> bool:
    """7.9 (аудит 2): шар справді лежить у папці, а не лише записаний у журналі. Перевстановлення гри, антивірус чи
    перевірка файлів Steam прибирають або замінюють наші бібліотеки, а запис лишається."""
    e = E.JOURNAL.get(layer_id(kind, folder))
    if not e:
        return False
    for rec in e.get("undo", []) if not E.DRY_RUN else ():  # у демо файли не копіюються
        if rec.get("t") != "file":
            continue
        try:
            if rec.get("sha") and _sha(rec["p"]) != rec["sha"]:
                return False
        except (FileNotFoundError, NotADirectoryError):
            return False
        except OSError:
            pass  # файл є, але зайнятий — не привід вважати його зниклим
    return True


def layer_on(g: dict, kind: str) -> bool:
    folders = [d for d, _ in layer_targets(g, kind)]
    if folders:
        return all(layer_live(kind, d) for d in folders)
    return any(layer_live(kind, d) for d in layer_folders_on(g, kind))


def layer_folders_on(g: dict, kind: str) -> list:
    """Папки гри, куди OptimaX уже поклала шар."""
    # 7.9 (аудит): за журналом, а не за API exe — у режимі DXVK шар кладуть і поруч з exe, чий API не визначено
    out = {}
    for x in g["exes"]:
        d = _dir(x["path"])
        if E.JOURNAL.has(layer_id(kind, d)):
            out.setdefault(d.lower(), d)
    return list(out.values())


def game_status(g: dict) -> dict:
    """Підсумок для рядка гри: on — скільки exe малює майнінгова карта; kept — вибір користувача; dx9 — DirectX 9 /
    Adobe AIR (Windows їх не перемикає); gl — OpenGL-exe; gl_na / dx9_na — exe, для яких шару немає (ARM64…);
    mesa / dxvk — шар уже в усіх папках гри."""
    st = dict(on=0, kept=0, free=0, dx9=0, gl=0, gl_na=0, dx9_na=0, total=len(g["exes"]))
    for x in g["exes"]:
        if g.get("risk") or x["api"] == "dx9":
            st["dx9"] += 1
            if not g.get("risk") and x.get("arch") not in MESA_ARCHES:
                st["dx9_na"] += 1
            continue
        if x["api"] == "gl":
            st["gl"] += 1
            if x.get("arch") not in MESA_ARCHES:
                st["gl_na"] += 1
        s = exe_state(x["path"])
        st["on" if s == "ours" else "kept" if s == "user" else "free"] += 1
    st["mesa"] = layer_on(g, "mesa")
    st["dxvk"] = layer_on(g, "dxvk")
    st["dxvk_dx11"] = any(layer_live("dxvk", d) for d, _ in layer_targets(g, "dxvk", ("dx10", "dx11")))
    st["mode"] = current_mode(g)
    return st


def assign(log, hw: dict, games: list = None, pr: dict = None) -> dict:
    """7.8 (аудит): пошук ігор (довгий, по дисках) — поза замком змін; саме призначення — під CHANGE_LOCK, щоб
    «Відкотити все» не встигло пройти між читанням стану й записом (і призначення не повернулося одразу після нього)."""
    return _assign(log, hw, discover() if games is None else games, pr)


@_exclusive
@E._serial
def _assign(log, hw: dict, games: list = None, pr: dict = None) -> dict:
    """Призначає всі ще не призначені exe ігор на майнінгову карту. DirectX 9 і Adobe AIR пропускаємо: Windows їх на
    карту без виходів не перенесе (DirectX 9 бачить лише карту з монітором) — для DirectX 9 є DXVK.
    Монітор на другій NVIDIA (nv_pair_state): призначення однаково робимо — запрацюють, щойно монітор перейде на
    вбудовану графіку, — але в журнал пишемо, що зараз ігри малюватиме карта з монітором."""
    gpu = model(hw)
    games = discover() if games is None else games
    todo, res = [], dict(games=len(games), assigned=0, already=0, kept=0, dx9=0, gl=0, failed=0)
    pair = nv_pair_state(pr)
    if pair["state"] == "nvpair":
        res["nvpair"] = True
        log(tr("mg.nvpair_log", gpu=pair["render"] or gpu, display=pair["display"]))
    for g in games:
        if current_mode(g) == "original":
            res["original"] = res.get("original", 0) + 1
            continue  # «Оригінал»: користувач просив нічого в цій грі не змінювати
        if any(x["api"] == "gl" for x in g["exes"]):
            res["gl"] += 1
        for x in g["exes"]:
            if g.get("risk") or x["api"] == "dx9":
                res["dx9"] += 1
                continue
            s = exe_state(x["path"])
            if s == "ours":
                res["already"] += 1
            elif s == "user":
                res["kept"] += 1
            else:
                todo.append(gpu_tweak(g["name"], x["path"], gpu))
    if todo:
        r = E.apply_tweaks(todo, log, header=False, by="mining")
        res["assigned"], res["failed"] = r.get("ok", 0), r.get("fail", 0)
        if r.get("error"):
            res["error"] = r["error"]
    # 7.7: записи тестової збірки (VSync вимкнено в профілі драйвера NVIDIA) — з ними гра падала, відкочуємо
    nv_left = [i for i in E.JOURNAL.newest_first() if i.startswith(NV_PREFIX)]
    if nv_left:
        r = E.undo_ids(nv_left, log, by="mining")
        if r.get("undone"):
            log(tr("mg.nv_undone", n=r["undone"]))
    # 7.7: ігри, яким DXVK поклали раніше, — ще й dxvk.conf без ліміту кадрів
    conf, cg = [], {}
    for g in games:
        folders = [d for d in layer_folders_on(g, "dxvk") if layer_live("dxvk", d)]
        # 7.9 (аудит): тестова збірка 7.9 не бачила запису під старим ключем і вважала, що користувач його відкотив.
        # Захист від вильотів спершу відкочує запис, тож «вимкнено» із живим записом буває лише через цю помилку
        if folders and conf_ids(g) and profile(g).get("uncap") is False and not profile(g).get("guard"):
            set_profile(g, uncap=True, conf=True)
        if not folders or current_mode(g) not in ("auto", "dxvk") or not conf_wanted(g) or E.JOURNAL.has(conf_id(g)):
            continue
        if profile(g).get("conf"):
            # 7.7 (аудит): dxvk.conf був, а запису вже немає — користувач сам відкотив його («Резервні копії»).
            # Не повертаємо його мовчки за 15 хвилин: «без ліміту» для гри — вимкнено, доки не вибере режим знову
            set_profile(g, uncap=False, conf=False)
            continue
        t = conf_tweak(g, folders, log)
        if t is not None:
            conf.append(t)
            cg[t.id] = g
    if conf:
        res["conf"] = E.apply_tweaks(conf, log, header=False, by="mining").get("ok", 0)
        for tid, g in cg.items():
            if E.JOURNAL.has(tid):
                set_profile(g, conf=True, applied=int(time.time()))
    log(tr("mg.summary", games=res["games"], n=res["assigned"], already=res["already"], kept=res["kept"],
           dx9=res["dx9"], gpu=gpu))
    return res


def our_ids() -> list:
    prefixes = ("gpu:", "mining:") + tuple(v["prefix"] for v in LAYERS.values())
    return [tid for tid in E.JOURNAL.newest_first() if tid.startswith(prefixes)]


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def revert(log) -> dict:
    ids = our_ids()
    if not ids:
        log(tr("mg.nothing"))
        return {"undone": 0}
    res = E.undo_ids(ids, log, by="mining")
    # 7.9: підібрані режими прибрано разом зі змінами — інакше в рядку гри лишався б «DXVK», якого вже немає
    import features as F
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})
        m["profiles"] = {k: {f: v for f, v in p.items() if f not in ("mode", "by", "why")}
                         if isinstance(p, dict) and p.get("by") == "auto" else p for k, p in profiles().items()}
        m["auto"] = False  # інакше фоновий підбір за чверть години повернув би все назад
        F.CFG["mining"] = m
    return res


def auto_due(cfg, now: float = None) -> bool:
    m = cfg["mining"] or {}
    return bool(m.get("auto")) and (now or time.time()) - float(m.get("last_scan") or 0) >= AUTO_EVERY


def mark_scan(cfg) -> None:
    cfg.merge("mining", {"last_scan": int(time.time())})


def busy() -> bool:
    return _LOCK.locked()


# ───────────────────────── файли шарів: завантаження, перевірка, розпакування ─────────────────────────
def layer_root(kind: str) -> str:
    """OptimaX з правами адміністратора копіює ці бібліотеки в папки ігор (а Mesa ще й вантажить у GPU-тест) — тож
    вони лежать у ProgramData, і доступ до папки лишаємо тільки адміністраторам і SYSTEM (за замовчуванням у
    підпапках ProgramData будь-який користувач може створювати файли й папки — підкинути свої бібліотеки)."""
    if E.IS_WIN and not E.DRY_RUN and E.is_admin():
        import secfs as SF
        return os.path.join(SF.data_root(), kind)
    return os.path.join(E.DATA_DIR, kind)


def mesa_root() -> str:
    return layer_root("mesa")


def _secure(path: str, log=lambda *_: None) -> None:
    """Власник — адміністратори, запис — лише адміністраторам і SYSTEM, решта лише читає (secfs.secure_dir: заодно
    відкладає посилання, підкинуте на місце папки, і забирає папку, яку хтось створив наперед)."""
    if E.IS_WIN and not E.DRY_RUN and E.is_admin():
        import secfs as SF
        SF.secure_dir(path, users_read=True, log=log)
    else:
        os.makedirs(path, exist_ok=True)


def _vt(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


_HASHES: dict = {}  # шлях -> (розмір, mtime, sha256): перевірка викликається часто, а бібліотеки — десятки мегабайтів


def _sha(path: str) -> str:
    st = os.stat(path)
    key = (st.st_size, st.st_mtime_ns)
    got = _HASHES.get(path)
    if got and got[:2] == key:
        return got[2]
    h = E.file_sha256(path)
    _HASHES[path] = (*key, h)
    return h


def verified_files(folder: str, arch: str, kind: str = "mesa") -> dict:
    """Бібліотеки шару розрядності arch з папки версії, звірені із сумами з її манифесту (mesa.json / dxvk.json):
    {ім'я: шлях}. Будь-яка невідповідність (файл підмінено, зіпсовано) — {}: такому шару не довіряємо зовсім."""
    lay = LAYERS[kind]
    try:
        with open(os.path.join(folder, f"{kind}.json"), encoding="utf-8") as f:
            man = json.load(f)
        files = man.get("files") or {}
        out = {}
        for n in lay["files"]:
            sha = files.get(f"{arch}/{n}")
            if not sha:
                continue
            p = os.path.join(folder, arch, n)
            if _sha(p) != str(sha).lower():
                return {}
            out[n] = p
        return out if all(n in out for n in lay["required"]) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def layer_info(kind: str) -> dict:
    """Розпакований і перевірений шар: {version, dir, arch: {"x64": {ім'я: шлях}, "x86": {…}}} або None."""
    best = None
    for man in glob.glob(os.path.join(glob.escape(layer_root(kind)), "*", f"{kind}.json")):
        folder = os.path.dirname(man)
        ver = os.path.basename(folder)
        if not VERSION_RE.match(ver):
            continue  # недорозпакована (*.part) чи чужа папка
        try:
            with open(man, encoding="utf-8") as f:
                listed = {k.split("/")[0] for k in (json.load(f).get("files") or {})}
        except (OSError, ValueError, AttributeError):
            continue
        arches = {a: v for a in MESA_ARCHES if a in listed and (v := verified_files(folder, a, kind))}
        if len(arches) != len(listed & set(MESA_ARCHES)):
            continue  # хоч один файл не збігся із сумою — цій версії не довіряємо зовсім
        if arches and (best is None or _vt(ver) > _vt(best["version"])):
            best = dict(version=ver, dir=folder, arch=arches)
    return best


def mesa_info() -> dict:
    return layer_info("mesa")


def install_zip(path: str, log, kind: str = "mesa") -> dict:
    """Розпаковує перевірений архів OptimaX-Mesa-*.zip / OptimaX-DXVK-*.zip: лише відомі бібліотеки (x64/…, x86/…),
    кожна — за сумою з манифесту всередині архіву."""
    lay = LAYERS[kind]
    allowed = {f"{a}/{n}" for a in MESA_ARCHES for n in lay["files"]}
    with zipfile.ZipFile(path) as z:
        man = json.loads(z.read(f"{kind}.json").decode("utf-8"))
        version = str(man.get(kind) or "")
        if not VERSION_RE.match(version):
            raise RuntimeError(tr("mg.layer_bad", name=f"{kind}.json"))
        root = layer_root(kind)
        _secure(root, log)
        dest = os.path.join(root, version)
        tmp = dest + ".part"
        shutil.rmtree(tmp, ignore_errors=True)
        files = {}
        for name, sha in (man.get("files") or {}).items():
            key = name.replace("\\", "/").lower()
            if key not in allowed:  # лише відомі імена: ні шляхів за межі папки, ні сторонніх файлів
                continue
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() != str(sha).lower():
                shutil.rmtree(tmp, ignore_errors=True)
                raise RuntimeError(tr("mg.layer_bad", name=name))
            arch, n = key.split("/")
            os.makedirs(os.path.join(tmp, arch), exist_ok=True)
            with open(os.path.join(tmp, arch, n), "wb") as f:
                f.write(data)
            files[key] = str(sha).lower()
    with open(os.path.join(tmp, f"{kind}.json"), "w", encoding="utf-8") as f:
        json.dump(dict(man, files=files), f, indent=1)
    if not any(verified_files(tmp, a, kind) for a in MESA_ARCHES):
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError(tr("mg.layer_bad", name=", ".join(lay["required"])))
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(tmp, dest)
    log(tr("mg.layer_ready", what=LAYER_NAMES[kind], v=version))
    return layer_info(kind)


LAYER_NAMES = {"mesa": "Mesa", "dxvk": "DXVK"}


def find_asset(log, kind: str = "mesa") -> dict:
    """Архів шару (7.9: чи UnhobbleX, unhobblex.py) в одному з останніх релізів OptimaX."""
    import updater as U
    import verify as V
    rx, what = _ASSETS[kind] if kind in _ASSETS else (LAYERS[kind]["asset"], LAYER_NAMES[kind])
    if not U.UPDATE_REPO:
        raise RuntimeError(tr("mg.layer_not_found", what=what))
    rels = json.loads(U.fetch_text(f"https://api.github.com/repos/{U.UPDATE_REPO}/releases?per_page=10", 1 << 22))
    for rel in rels if isinstance(rels, list) else []:
        if rel.get("draft"):
            continue
        assets = rel.get("assets") or []
        a = next((a for a in assets if rx.match(a.get("name") or "")), None)
        if a:
            sums = next((x for x in assets if x.get("name") == U.SUMS_NAME), None)
            return dict(name=a["name"], url=a["browser_download_url"], size=a.get("size") or 0,
                        sha256=V.digest_of(a), sums_url=sums["browser_download_url"] if sums else "",
                        version=rx.match(a["name"]).group(1))
    raise RuntimeError(tr("mg.layer_not_found", what=what))


# 7.9: інші архіви з релізу OptimaX, що завантажуються тим самим шляхом: вид -> (шаблон імені, назва для повідомлень)
_ASSETS = {"unhobblex": (re.compile(r"^OptimaX-UnhobbleX-(\d+\.\d+\.\d+)\.zip$"), "UnhobbleX")}


def install_layer(kind: str, log, progress=None) -> dict:
    if not E.IS_WIN or E.DRY_RUN:
        return _demo_layer(kind, log)
    import updater as U
    info = find_asset(log, kind)
    log(tr("mg.mesa_dl", name=info["name"], mb=f"{info['size'] / 2**20:.0f}"))
    path = U.download(info, log, progress, publisher="")  # zip без підпису: перевіряємо суму з релізу
    try:
        return install_zip(path, log, kind)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _demo_layer(kind: str, log) -> dict:
    ver = DEMO_VERSION[kind]
    dest = os.path.join(layer_root(kind), ver)
    files = {}
    for arch in MESA_ARCHES:
        os.makedirs(os.path.join(dest, arch), exist_ok=True)
        for n in LAYERS[kind]["files"]:
            data = f"demo {arch} {n}".encode()
            with open(os.path.join(dest, arch, n), "wb") as f:
                f.write(data)
            files[f"{arch}/{n}"] = hashlib.sha256(data).hexdigest()
    with open(os.path.join(dest, f"{kind}.json"), "w", encoding="utf-8") as f:
        json.dump({kind: ver, "files": files}, f)
    log("  [dry-run] " + tr("mg.layer_ready", what=LAYER_NAMES[kind], v=ver))
    return layer_info(kind)


# ───────────────────────── шари в папках ігор ─────────────────────────
def gl_driver() -> str:
    """Чим Mesa малює OpenGL: d3d12 (за замовчуванням, OpenGL → DirectX 12) або zink (OpenGL → Vulkan, експериментально)."""
    import features as F
    d = str((F.CFG["mining"] or {}).get("gl_driver") or "d3d12")
    return d if d in ("d3d12", "zink") else "d3d12"


def env_tweak() -> E.Tweak:
    ops = [E.R(ENV_KEY, ADAPTER_VAR, ADAPTER_NAME, "sz")]
    if gl_driver() == "zink":
        ops.append(E.R(ENV_KEY, "GALLIUM_DRIVER", "zink", "sz"))
    t = E.Tweak(ENV_ID, "game", ops + [E.X("env")])
    t._title = tr("mg.t_env_zink" if gl_driver() == "zink" else "mg.t_env")
    return t


def _files_for(kind: str, files: dict, apis: tuple) -> dict:
    """Лише ті бібліотеки шару, які потрібні цим API: DirectX 9 — d3d9 / d3d8, DirectX 10 / 11 — dxgi, d3d11, d3d10core
    (зайва dxgi.dll поруч із грою на DirectX 9 нічого не дає, а запуск лаунчера чи оверлея може зламати)."""
    if kind != "dxvk":
        return files
    names = {n for a in apis for n in DXVK_SETS.get(a, ())}
    return {n: p for n, p in files.items() if n in names}


def layer_tweak(kind: str, game: str, folder: str, files: dict) -> E.Tweak:
    """files: {ім'я: шлях} — щойно звірені із сумами (verified_files)."""
    ops = [E.FILE(files[n], _join(folder, n)) for n in LAYERS[kind]["files"] if n in files]
    t = E.Tweak(layer_id(kind, folder), "game", ops)
    t._title = tr("mg.t_layer", what=LAYER_NAMES[kind], game=game, folder=_base(folder) or folder)
    return t


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def enable_layer(kind: str, g: dict, log, hw: dict) -> dict:
    """Гру — на майнінгову карту через шар: бібліотеки потрібної розрядності в папку гри (для Mesa — ще й змінна з
    назвою карти), і самі exe — на «Високу продуктивність» (за цим Windows ставить карту першою для DirectX 12 і
    Vulkan, на яких працюють Mesa й DXVK)."""
    info = layer_info(kind)  # саме тут суми звіряються ще раз — безпосередньо перед копіюванням
    if not info:
        return {"ok": 0, "error": "no_layer"}
    items = [] if kind != "mesa" or E.JOURNAL.has(ENV_ID) else [env_tweak()]
    items += [layer_tweak(kind, g["name"], d, _files_for(kind, info["arch"][a], ("dx9",)))
              for d, a in layer_targets(g, kind) if a in info["arch"] and not E.JOURNAL.has(layer_id(kind, d))]
    items += [gpu_tweak(g["name"], x["path"], model(hw)) for x in g["exes"]
              if x["api"] == LAYERS[kind]["api"] and x.get("arch") in info["arch"] and exe_state(x["path"]) == "free"]
    if not items:
        return {"ok": 0}
    res = E.apply_tweaks(items, log, header=False, by="mining")
    log(tr("mg.layer_on", what=LAYER_NAMES[kind], game=g["name"]))
    return res


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def disable_layer(kind: str, g: dict, log) -> dict:
    ids = [layer_id(kind, d) for d in layer_folders_on(g, kind)]
    # і призначення exe цієї гри, які зробив шар: без нього DirectX 9 / OpenGL на «Високу продуктивність» не зважає
    api = LAYERS[kind]["api"]
    ids += [gpu_id(x["path"]) for x in g["exes"] if x["api"] == api and kind == "dxvk" and E.JOURNAL.has(gpu_id(x["path"]))]
    if kind == "dxvk":
        ids[:0] = conf_ids(g)
    res = E.undo_ids(ids, log, by="mining") if ids else {"undone": 0}
    if kind == "mesa" and E.JOURNAL.has(ENV_ID) and not any(t.startswith("glmesa:") for t in E.JOURNAL.newest_first()):
        E.undo_ids([ENV_ID], log, by="mining")  # більше жодної гри з Mesa — прибираємо й змінну
    return res



def bench_mesa(hw: dict) -> str:
    """Папка версії Mesa для GPU-тесту OptimaX (він на OpenGL, x64) — щоб тест малювала майнінгова карта."""
    if not active(hw) or not E.IS_WIN:
        return ""
    info = mesa_info()
    return info["dir"] if info and "x64" in info["arch"] else ""


# ───────────────────────── античит ─────────────────────────
ANTICHEAT = {"easyanticheat": "EasyAntiCheat", "easyanticheat_eos": "EasyAntiCheat", "battleye": "BattlEye",
             "beservice.exe": "BattlEye", "beservice_x64.exe": "BattlEye", "xigncode": "XIGNCODE3",
             "xigncode3": "XIGNCODE3", "gameguard": "GameGuard", "npgamemon.des": "GameGuard",
             "pnkbstra.exe": "PunkBuster", "pnkbstrb.exe": "PunkBuster", "eac_launcher.exe": "EasyAntiCheat",
             "start_protected_game.exe": "EasyAntiCheat", "vgc.exe": "Vanguard", "vgk.sys": "Vanguard",
             "faceitclient": "FACEIT", "anticheatexpert": "ACE"}
# 6.17: античити, яких немає в ANTICHEAT дослівно, — за початком імені файлу чи теки (EA Javelin, Tencent ACE,
# NetEase, FACEIT, Denuvo Anti-Cheat). DXVK / Mesa кладуть dxgi.dll / d3d11.dll / opengl32.dll поруч з exe — для цих
# античитів це «стороння бібліотека в процесі гри», тобто ризик бану, а не лише «гра не запуститься».
ANTICHEAT_RE = (
    (re.compile(r"^(eaanticheat|eaac)", re.I), "EA Javelin"),
    (re.compile(r"^(anticheatexpert|ace-[a-z0-9]+\.(sys|dll|exe)$)", re.I), "ACE"),
    (re.compile(r"^neac(safe|client)", re.I), "NetEase"),
    (re.compile(r"^faceit", re.I), "FACEIT"),
    (re.compile(r"^denuvo[ _-]?anti[ _-]?cheat", re.I), "Denuvo Anti-Cheat"),
)


def _ac_name(n: str, is_dir: bool = False) -> str:
    hit = ANTICHEAT.get(n.lower())
    if hit:
        return hit
    for rx, name in ANTICHEAT_RE:
        if rx.match(n):
            return name
    # 7.9 (аудит 2): решта — за переліком anticheat.py: два окремі списки розходилися (GameGuard.des, HackShield…)
    import anticheat as AC
    ids = AC.order(AC.from_names([(n, is_dir)]))
    return AC.AC[ids[0]]["name"] if ids else ""


def anticheat(folder: str) -> str:
    """Назва античиту в папці гри (до двох рівнів углиб) або "". Таким іграм не кладемо чужі d3d9/d3d11/opengl32.dll:
    античит може не пустити гру або, гірше, вважати це втручанням."""
    root_depth = folder.rstrip("\\/").count(os.sep)
    try:
        for dp, dns, fns in os.walk(folder):
            depth = dp.rstrip("\\/").count(os.sep) - root_depth
            for i, n in enumerate(list(dns) + list(fns)):
                hit = _ac_name(n, i < len(dns))
                if hit:
                    return hit
            if depth >= 2:
                dns[:] = []
    except OSError:
        pass
    return ""


# 6.17: драйвери / служби античитів, встановлені в систему, а не в папку гри (Vanguard — у Program Files\Riot Vanguard,
# FACEIT AC — у Program Files\FACEIT AC тощо). Служба сама по собі не каже, яку гру вона захищає, тому це лише
# ДОДАТКОВА ознака: спрацьовує тільки для гри, чия папка / exe явно належать до цього античиту (owner — регулярний
# вираз по шляху в нижньому регістрі). Так системний Vanguard блокує шари лише для ігор Riot, а не для всіх.
SYSTEM_ANTICHEAT = (
    (("vgk", "vgc"), "Vanguard", re.compile(r"\\riot games\\|valorant|leagueclient|league of legends|riotclient")),
    (("EAAntiCheatService",), "EA Javelin",
     re.compile(r"\\ea games\\|\\electronic arts\\|\\origin games\\|\\ea app\\|bf2042|battlefield|fc2[4-9]|"
                r"madden|nhl2[4-9]|ea sports")),
    (("FACEIT",), "FACEIT", re.compile(r"\\(cs2|csgo)\.exe$|counter-strike global offensive")),
    (("ACE-BASE",), "ACE", re.compile(r"\\tencent\\|wegame|delta ?force|deltaforce")),
    (("NeacSafe64",), "NetEase", re.compile(r"\\netease\\|marvel ?rivals|marvel-win64")),
    (("BEService",), "BattlEye", re.compile(r"\\(gta5|gta5_enhanced|tslgame|rainbowsix_be|dayz_be|arma3_be)\.exe$|"
                                            r"pubg|rainbow six siege")),
    (("EasyAntiCheat", "EasyAntiCheat_EOS"), "EasyAntiCheat",
     re.compile(r"\\(fortniteclient-win64-shipping|r5apex|r5apex_dx12)\.exe$|\\fortnite\\|apex legends")),
)
SERVICES_KEY = r"HKLM\SYSTEM\CurrentControlSet\Services"


def system_services() -> set:
    """Які зі служб SYSTEM_ANTICHEAT встановлено (назви в нижньому регістрі). Поза Windows — порожньо."""
    if not E.IS_WIN:
        return set()
    out = set()
    for svcs, _n, _rx in SYSTEM_ANTICHEAT:
        for s in svcs:
            if E.reg_get(f"{SERVICES_KEY}\\{s}", "Start") is not None or E.reg_get(f"{SERVICES_KEY}\\{s}",
                                                                                     "ImagePath") is not None:
                out.add(s.lower())
    return out


def system_anticheat(g: dict, services: set = None) -> str:
    """Античит із системної служби, якщо ця гра явно його (папка, exe) — або ""."""
    services = system_services() if services is None else services
    if not services:
        return ""
    paths = [str(g.get("dir") or "")] + [str(x.get("path") if isinstance(x, dict) else x or "")
                                          for x in g.get("exes") or []] + [str(g.get("main") or "")]
    paths = [p.lower().replace("/", "\\") for p in paths if p]
    for svcs, name, owner in SYSTEM_ANTICHEAT:
        if any(s.lower() in services for s in svcs) and any(owner.search(p) for p in paths):
            return name
    return ""


# ───────────────────────── режими рендерингу для кожної гри ─────────────────────────
# auto     — найкращий сумісний спосіб: DirectX 10–12 і Vulkan — напряму на карту («Висока продуктивність»); DirectX 9 —
#            через DXVK; OpenGL — через Mesa. Шар — лише якщо він завантажений і перевірений, exe потрібної розрядності, а
#            в грі немає античиту; інакше — як є, з поясненням чому.
# native   — лише «Висока продуктивність» для exe (без шарів). DirectX 9 і OpenGL так на карту без монітора не перейдуть.
# dxvk     — DXVK і для DirectX 10 / 11 (якщо напряму гра потрапляє на вбудовану — наприклад, у повноекранному режимі).
# opengl   — OpenGL через Mesa (d3d12 або Zink — див. gl_driver); DirectX — напряму.
# original — жодних змін OptimaX у цій грі (і фонове призначення її оминає).
MODES = ("auto", "native", "dxvk", "opengl", "original")
KEEP_CHECKS = 5
PICK_WHY = ("user", "db", "engine", "dx9", "gl", "direct", "igpu", "anticheat", "air", "works", "none", "layer",
            "blocked", "online")  # пояснення підбору (mg.rec.*)


def game_key(g: dict) -> str:
    return g["dir"].lower().rstrip("\\/")


def profiles() -> dict:
    import features as F
    p = (F.CFG["mining"] or {}).get("profiles")
    return dict(p) if isinstance(p, dict) else {}


def profile(g: dict) -> dict:
    p = profiles().get(game_key(g))
    return dict(p) if isinstance(p, dict) else {}  # 7.8 (аудит): settings.json — дані


def set_profile(g: dict, **kw) -> dict:
    import features as F
    with F.CFG.lock:  # 7.8 (аудит): пишуть і фонові потоки
        m = dict(F.CFG["mining"] or {})
        profs = dict(m.get("profiles") or {})
        p = dict(profs.get(game_key(g)) or {}) if isinstance(profs.get(game_key(g)), dict) else {}
        p.update(kw, name=g["name"])
        profs[game_key(g)] = p
        m["profiles"] = profs
        F.CFG["mining"] = m
    return p


def drop_profile(g: dict) -> None:
    import features as F
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})
        profs = dict(m.get("profiles") or {})
        profs.pop(game_key(g), None)
        m["profiles"] = profs
        F.CFG["mining"] = m


def current_mode(g: dict) -> str:
    """Режим із профілю; без профілю (ігри, налаштовані до 6.5) — за тим, що вже зроблено: шар є — auto, інакше native."""
    m = profile(g).get("mode")
    if m in MODES:
        return m
    return "auto" if layer_folders_on(g, "dxvk") or layer_folders_on(g, "mesa") else "native"


def record_check(g: dict, res: dict) -> dict:
    """Результат перевірки рендерингу — у профіль гри (останні KEEP_CHECKS) і в базу сумісності."""
    checks = list(profile(g).get("checks") or [])
    path = res.get("path")
    # 7.9: шлях — словами: у рядку гри показувався сирий словник {'apis': [...], 'layer': …}
    rec = dict(ts=int(time.time()), mode=current_mode(g), verdict=res.get("verdict"),
               path=res.get("path_text") or (path if isinstance(path, str) else ""),
               d3=res.get("mining_3d"), vram=res.get("vram_mb"), exe=res.get("exe", ""))
    checks.append(rec)
    kw = dict(checks=checks[-KEEP_CHECKS:])
    api = drawn_api(path)
    if api:
        kw["api"] = api
    return set_profile(g, **kw)


def drawn_api(path) -> str:
    """На чому гра малювала під час перевірки — лише коли це однозначно: поруч із DirectX 11 у процесі часто є й
    d3d9.dll чи opengl32.dll (відео, оверлеї)."""
    apis = path.get("apis") if isinstance(path, dict) else None
    apis = [a for a in apis or [] if a in API_SET and not (a == "vulkan" and path.get("layer"))]
    return apis[0] if len(apis) == 1 else ""


def probe_summary() -> dict:
    """Що показала перевірка DirectX / Vulkan ({} — її ще не було). probed — перевірка була."""
    import gpuinfo as GI
    import features as F
    pr = F.CFG["gpu_probe"]
    return dict(GI.summary(pr), probed=True) if isinstance(pr, dict) and "dxgi" in pr else {}


_AC_SEEN: dict = {}  # папка гри -> (коли, чи знайдено): plan() кличуть по кілька разів із потоку інтерфейсу
_AC_TTL = 600
LAUNCHER_RE = re.compile(r"launcher|patcher|crash|report", re.I)


def ac_found(g: dict) -> bool:
    """Античит за сканером «Бібліотеки» (anticheat.py): він заходить глибше (Game\\Binaries\\Win64\\BattlEye) і
    знає більше імен, ніж anticheat() вище."""
    import anticheat as AC
    key, now = game_key(g), time.monotonic()
    hit = _AC_SEEN.get(key)
    if not hit or now - hit[0] > _AC_TTL and threading.current_thread() is not threading.main_thread():
        exes = [x["path"] for x in g.get("exes") or []]
        rec = AC.detect(dict(dir=g["dir"], main=g.get("main") or (exes[0] if exes else ""),
                             exes=[_base(p) for p in exes]))
        hit = _AC_SEEN[key] = (now, bool(rec.get("ids")))
    return hit[1]


def protected(g: dict) -> bool:
    return bool(g.get("anticheat")) or ac_found(g)


def ac_layered(g: dict) -> bool:
    """7.9 (аудит 2): у грі є античит (його могло принести й оновлення), а поруч з exe лежить шар — ризик бану."""
    return any(layer_live(k, d) for k in LAYERS for d in layer_folders_on(g, k)) and protected(g)


def _size(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def dxvk_view(g: dict) -> dict:
    """Гра для явного режиму DXVK: власний exe гри з невизначеним API (вантажить d3d11 сам чи запакований) вважаємо
    DirectX 11. Власний — з бази сумісності, інакше головний, інакше найбільший; лаунчери не рахуються."""
    import gamedb as DB
    api = DB.builtin(g).get("api") or "dx11"
    own = main_exe(g)
    if api not in DX_APIS or not own or own["api"] != "other":
        return g
    return dict(g, exes=[dict(x, api=api) if x is own else x for x in g["exes"]])


def compat(g: dict, kind: str, apis: tuple = None) -> list:
    """Що заважає шару kind ("dxvk" / "mesa") у цій грі — ключі пояснень mg.why.* (порожньо — можна):
    risk (Adobe AIR), anticheat, arch (немає exe x64 / x86 з потрібним API або в папці exe обох розрядностей), no_layer
    (шар не завантажено, файли не збіглися із сумами або в архіві немає потрібних бібліотек), no_vulkan (DXVK і Zink
    працюють на Vulkan, а пристрою Vulkan на майнінговій карті не знайдено), no_d3d12 (Mesa d3d12 — на DirectX 12, а
    карта його не підтримала)."""
    out = []
    if g.get("risk"):
        return ["risk"]
    if protected(g):  # 7.9 (аудит): чужа бібліотека в захищеній грі — ризик бану
        out.append("anticheat")
    targets = layer_targets(g, kind, apis)
    if not targets:
        out.append("arch")
    info = layer_info(kind)
    if not info:
        out.append("no_layer")
    elif kind == "dxvk":
        for d, a in targets:
            need = {n for x in g["exes"] if _dir(x["path"]).lower() == d.lower() and x.get("arch") == a
                    and x["api"] in (apis or ("dx9",))
                    for n in DXVK_NEEDS.get(x["api"], ())}
            if not need <= set(info["arch"].get(a) or {}):
                out.append("no_layer")
                break
    elif any(a not in info["arch"] for _, a in targets):
        out.append("no_layer")
    pr = probe_summary()
    if pr.get("probed") and not pr.get("gpu"):
        out.append("no_gpu")  # DirectX не бачить майнінгову карту (драйвер, карта вимкнена) — шар нічого не дасть
    elif pr.get("gpu"):  # перевірка DirectX / Vulkan уже була — зважаємо на неї (без неї не забороняємо)
        if (kind == "dxvk" or (kind == "mesa" and gl_driver() == "zink")) and not pr.get("vulkan"):
            out.append("no_vulkan")
        if kind == "mesa" and gl_driver() == "d3d12" and pr.get("dx12") is False:
            out.append("no_d3d12")
    return out


def plan(g: dict, mode: str) -> dict:
    """Що зробити для режиму: gpu — exe на «Високу продуктивність»; dxvk — {папка: (розрядність, [бібліотеки])};
    mesa — {папка: розрядність}; blocked — [(шар, [причини])] — чого зробити не можна й чому."""
    res = {"gpu": [], "dxvk": {}, "mesa": {}, "blocked": [], "mode": mode}
    if mode == "original" or g.get("risk"):
        return res
    dxvk_apis = DX_APIS if mode == "dxvk" else ("dx9",)
    if mode == "dxvk":
        g = dxvk_view(g)
    # 7.9 (аудит): у режимі DXVK без жодного придатного exe — «arch» у blocked, а не мовчазне «застосовано»
    if mode == "dxvk" or (mode == "auto" and any(x["api"] == "dx9" for x in g["exes"])):
        why = compat(g, "dxvk", dxvk_apis)
        if why:
            res["blocked"].append(("dxvk", why))
        else:
            info = layer_info("dxvk")
            for d, a in layer_targets(g, "dxvk", dxvk_apis):
                apis = tuple({x["api"] for x in g["exes"] if _dir(x["path"]).lower() == d.lower()
                              and x.get("arch") == a and x["api"] in dxvk_apis})
                res["dxvk"][d] = (a, sorted(_files_for("dxvk", info["arch"][a], apis)))
    if mode in ("auto", "opengl") and any(x["api"] == "gl" for x in g["exes"]):
        why = compat(g, "mesa")
        if why:
            res["blocked"].append(("mesa", why))
        else:
            res["mesa"] = dict(layer_targets(g, "mesa"))
    layered = {d.lower() for d in list(res["dxvk"]) + list(res["mesa"])}
    for x in g["exes"]:
        if x["api"] == "dx9" and _dir(x["path"]).lower() not in layered:
            continue  # DirectX 9 без DXVK на карту без монітора не перейде — «Висока продуктивність» нічого не дасть
        res["gpu"].append(x["path"])
    return res


def _deployed(kind: str, folder: str) -> set:
    e = E.JOURNAL.get(layer_id(kind, folder)) or {}
    return {_base(r.get("p", "")).lower() for r in e.get("undo", []) if r.get("t") == "file"}


def _stale(kind: str, folder: str, want: list) -> bool:
    """Шар у папці вже є, але не той набір бібліотек (DirectX 9 → DirectX 9 + 11 і навпаки) — перекласти."""
    have = _deployed(kind, folder)
    return bool(have - set(want)) or any(n not in have and not os.path.isfile(_join(folder, n)) for n in want)


def _conf_gone(g: dict) -> bool:
    """dxvk.conf записано в журналі, а файлу вже немає. Змінений (його правила людина) — не чіпаємо."""
    return not E.DRY_RUN and any(r.get("t") == "file" and not os.path.exists(r["p"]) for i in conf_ids(g)
                                 for r in E.JOURNAL.get(i).get("undo", []))


def _apply(g: dict, mode: str, log, hw: dict) -> dict:
    p = plan(g, mode)
    undo, todo = [], []
    want_gpu = {e.lower() for e in p["gpu"]}
    for x in g["exes"]:
        if E.JOURNAL.has(gpu_id(x["path"])) and x["path"].lower() not in want_gpu:
            undo.append(gpu_id(x["path"]))
    for kind in ("dxvk", "mesa"):
        want = {d.lower(): d for d in p[kind]}
        for d in layer_folders_on(g, kind):
            # 7.9 (аудит 2): наших файлів уже немає чи на їх місці інші — спершу відкат запису (він поверне відкладений
            # оригінал або лишить новий файл гри), далі кладемо знову: той файл відкладеться як оригінал
            if (d.lower() not in want or not layer_live(kind, d)
                    or (kind == "dxvk" and _stale(kind, d, p["dxvk"][want[d.lower()]][1]))):
                undo.append(layer_id(kind, d))
    # 7.7: dxvk.conf — разом із DXVK: прибрати, якщо DXVK більше немає, змінився набір папок чи «без ліміту» вимкнено
    if E.JOURNAL.has(conf_id(g)) and (not p["dxvk"] or not conf_wanted(g)
                                      or any(i.startswith(LAYERS["dxvk"]["prefix"]) for i in undo) or _conf_gone(g)):
        undo[:0] = conf_ids(g)
    if undo:
        E.undo_ids(undo, log, by="mining")
    left = sum(E.JOURNAL.has(i) for i in undo)
    for d, (a, names) in p["dxvk"].items():
        if not E.JOURNAL.has(layer_id("dxvk", d)):
            files = layer_info("dxvk")["arch"][a]  # суми звіряються ще раз — безпосередньо перед копіюванням
            todo.append(layer_tweak("dxvk", g["name"], d, {n: v for n, v in files.items() if n in names}))
    for d, a in p["mesa"].items():
        if not E.JOURNAL.has(layer_id("mesa", d)):
            todo.append(layer_tweak("mesa", g["name"], d, layer_info("mesa")["arch"][a]))
    if p["mesa"] and not E.JOURNAL.has(ENV_ID):
        todo.insert(0, env_tweak())
    if p["dxvk"] and conf_wanted(g) and not E.JOURNAL.has(conf_id(g)):
        t = conf_tweak(g, list(p["dxvk"]), log)
        if t is not None:
            todo.append(t)
    gpu = model(hw)
    todo += [gpu_tweak(g["name"], x["path"], gpu) for x in g["exes"]
             if x["path"].lower() in want_gpu and exe_state(x["path"]) == "free"]
    res = E.apply_tweaks(todo, log, header=False, by="mining") if todo else {"ok": 0, "fail": 0}
    res["new"] = [t.id for t in todo if E.JOURNAL.has(t.id)]
    for kind in LAYERS:
        for d in p[kind]:
            layer_live(kind, d)  # суми щойно покладених файлів — тут, а не в потоці інтерфейсу
    # 7.9 (аудит): файли гри зайняті (вона запущена) — відкат частковий, шар лишився. Це невдача: інакше в інтерфейсі
    # «Оригінал» і «режим застосовано», а d3d9.dll і далі в папці гри
    res["fail"] = (res.get("fail") or 0) + left
    if bool(profile(g).get("conf")) != E.JOURNAL.has(conf_id(g)):  # 7.7: чи стоїть dxvk.conf (див. assign)
        set_profile(g, conf=E.JOURNAL.has(conf_id(g)))
    if E.JOURNAL.has(ENV_ID) and not any(t.startswith(LAYERS["mesa"]["prefix"]) for t in E.JOURNAL.newest_first()):
        E.undo_ids([ENV_ID], log, by="mining")  # жодної гри з Mesa — змінна більше не потрібна
    res.update(blocked=p["blocked"], undone=len(undo), mode=mode)
    return res


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def apply_mode(g: dict, mode: str, log, hw: dict, by: str = "user") -> dict:
    """Приводить гру до режиму: прибирає зайве (лише те, що зробила OptimaX) і додає потрібне — через журнал відкату
    (оригінальні файли гри зберігаються поруч як *.optimax-bak і повертаються під час відкату, також з
    OptimaX-Rescue.cmd). Вибір, який користувач сам зробив у «Графіці», не чіпаємо. Якщо щось не вдалося — гра
    повертається до попереднього режиму. by — хто вибрав: user чи auto (автоматичний підбір, autopick)."""
    if mode not in MODES:
        return {"ok": 0, "error": "mode"}
    prev = current_mode(g)
    old = profile(g)
    if by == "user" and old.get("uncap") is False:  # 7.7: користувач сам вибрав режим — «без ліміту», знятий захистом, повертається
        set_profile(g, uncap=True, guard=None)
    res = _apply(g, mode, log, hw)
    if res.get("fail") or res.get("error"):
        if by == "user" and old.get("uncap") is False:
            set_profile(g, uncap=False, guard=old.get("guard"))
        log(tr("mg.mode_failed", game=g["name"], mode=tr(f"mg.mode.{prev}")))
        if res.get("new"):
            E.undo_ids(res["new"], log, by="mining")
        if prev != mode:
            _apply(g, prev, log, hw)
        set_profile(g, conf=E.JOURNAL.has(conf_id(g)))  # 7.7 (аудит): прапорець — за журналом після відкату
        res["rolled_back"] = True
        return res
    set_profile(g, mode=mode, prev=prev if prev != mode else profile(g).get("prev", ""), applied=int(time.time()),
                by=by)
    log(tr("mg.mode_applied", game=g["name"], mode=tr(f"mg.mode.{mode}")))
    for kind, why in res["blocked"]:
        log(tr("mg.blocked", what=LAYER_NAMES[kind], why=", ".join(tr(f"mg.why.{w}") for w in why)))
    return res


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def reset_game(g: dict, log) -> dict:
    """Видалити профіль: усе, що OptimaX зробила для гри (шари, призначення exe), повертається, профіль стирається."""
    ids = [gpu_id(x["path"]) for x in g["exes"] if E.JOURNAL.has(gpu_id(x["path"]))]
    ids += [layer_id(k, d) for k in ("dxvk", "mesa") for d in layer_folders_on(g, k)]
    ids += conf_ids(g)
    res = E.undo_ids(ids, log, by="mining") if ids else {"undone": 0}
    if E.JOURNAL.has(ENV_ID) and not any(t.startswith(LAYERS["mesa"]["prefix"]) for t in E.JOURNAL.newest_first()):
        E.undo_ids([ENV_ID], log, by="mining")
    left = [i for i in ids if E.JOURNAL.has(i)]
    if left:  # 7.9 (аудит): щось лишилося (файли зайняті грою) — не «видалено», і профіль потрібен далі
        log(tr("toast.failed", what=g["name"]))
        return dict(res, fail=len(left))
    drop_profile(g)
    log(tr("mg.reset_done", game=g["name"]))
    return res


@_exclusive  # 7.8 (аудит): зайнято — одразу «busy»; далі кілька кроків — одна зміна системи за раз
@E._serial
def set_gl_driver(driver: str, log) -> dict:
    """OpenGL через Mesa: d3d12 (за замовчуванням) чи zink. Змінна середовища перезаписується, лише якщо Mesa вже десь
    увімкнена."""
    import features as F
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})
        m["gl_driver"] = "zink" if driver == "zink" else "d3d12"
        F.CFG["mining"] = m
    if E.JOURNAL.has(ENV_ID):
        E.undo_ids([ENV_ID], log, by="mining")
        return E.apply_tweaks([env_tweak()], log, header=False, by="mining")
    return {"ok": 1}


# ───────────────────────── 7.9: автоматичний підбір режиму ─────────────────────────
# Рушій і API гри дають порядок спроб, а вирішує факт: через 40 секунд гри перевірка (gpuinfo.check) бачить, яка карта
# малює. Не майнінгова чи гра впала — після закриття гри OptimaX переходить до наступного режиму; малює майнінгова —
# режим лишається. Режим, який вибрав користувач, підбір не змінює.
def candidates(g: dict) -> list:
    """Режими в порядку спроб: [(режим, чому — mg.rec.*)]."""
    import gamedb as DB
    known = DB.lookup(g)
    if g.get("risk"):
        return [("original", "air")]
    guarded = protected(g)
    view = g if guarded else dxvk_view(g)
    api = (main_exe(view) or {}).get("api") or "other"
    apis = {x["api"] for x in view["exes"]}
    out = []
    if known.get("mode") in MODES:
        out.append((known["mode"], "user" if known["source"] == "user" else "db"))
    if guarded:
        return out + [("native", "anticheat")]
    if online(g):  # бібліотек не радимо й тоді, коли «Напряму» не підійшов: вручну — лише на вибір людини
        return [x for x in out if x[1] == "user"] + [("native", "online")]
    if known.get("mode") == "original":
        return out
    for m in g.get("order") or ():  # рушій точно знає порядок (Godot 4: Vulkan, далі OpenGL)
        out.append((m, "engine"))
    if not g.get("order"):
        if apis & {"dx9", "gl"}:
            out.append(("auto", "dx9" if "dx9" in apis else "gl"))
        out.append(("native", "direct"))
        if api in ("dx10", "dx11"):
            out.append(("dxvk", "igpu"))
    return [(m, w) for i, (m, w) in enumerate(out) if m not in [x for x, _ in out[:i]]]


def _same(g: dict, a: str, b: str) -> bool:
    """Два режими роблять у цій грі те саме («Авто» і «Напряму» для гри на DirectX 11)."""
    pa, pb = plan(g, a), plan(g, b)
    return a == b or (not pa["blocked"] and not pb["blocked"]
                      and all(pa[k] == pb[k] for k in ("gpu", "dxvk", "mesa")))


def failed_modes(g: dict) -> dict:
    """Що вже не спрацювало на цьому ПК: {режим: igpu | warp | crash} — за останньою перевіркою режиму й падіннями."""
    p, out = profile(g), {}
    for c in p.get("checks") if isinstance(p.get("checks"), list) else ():
        if isinstance(c, dict) and c.get("mode") in MODES:
            if c.get("verdict") in ("igpu", "warp"):
                out[c["mode"]] = c["verdict"]
            elif c.get("verdict") == "mining":
                out.pop(c["mode"], None)
    for m in p.get("crashed") if isinstance(p.get("crashed"), list) else ():
        if m in MODES:
            out[m] = "crash"
    return out


def pick(g: dict) -> dict:
    """Найкращий режим, який можна застосувати зараз: {mode, why: [...], need: шар, якого бракує, tried: скільки
    режимів уже не підійшло}. Жоден не лишився — «Напряму», why = none."""
    import gamedb as DB
    known, failed = DB.lookup(g), failed_modes(g)
    if known.get("source") == "user":
        failed.pop(known.get("mode"), None)  # «працює» сказав користувач
    need, tried, stuck = "", 0, False
    for mode, why in candidates(g):
        if mode in known["bad"] or any(_same(g, mode, m) for m in failed):
            tried += 1
            continue
        blocked = plan(g, mode)["blocked"]
        if blocked and mode != "original":
            kind, reasons = blocked[0]
            if reasons == ["no_layer"]:
                need = need or kind
            stuck = stuck or "arch" in reasons
            continue
        if stuck and why == "direct":
            why = "blocked"  # 7.9 (аудит 2): DirectX 9 / OpenGL без шару — не «Windows перемикає сам»
        return dict(mode=mode, why=["layer" if need else why], need=need, tried=tried)
    return dict(mode="native", why=["none" if tried else "layer" if need else "blocked"], need=need, tried=tried)


def recommend(g: dict) -> dict:
    """Який режим порадити й чому: {mode, why: [ключі mg.rec.*]} — той самий порядок, що й у підбору; шар, якого ще
    немає, — не перешкода для поради."""
    import gamedb as DB
    known, failed = DB.lookup(g), failed_modes(g)
    if known.get("source") == "user":
        failed.pop(known.get("mode"), None)
    stuck = False
    for mode, why in candidates(g):
        if mode in known["bad"] or any(_same(g, mode, m) for m in failed):
            continue
        if why in ("dx9", "gl") and not layer_targets(g, "dxvk" if why == "dx9" else "mesa"):
            stuck = True  # 7.9 (аудит 2): шар у цю папку не покласти — не радимо режим, який нічого не змінить
            continue
        return dict(mode=mode, why=["blocked" if stuck and why == "direct" else why])
    return dict(mode="native", why=["none" if failed else "direct"])


def online(g: dict) -> bool:
    """Мережева гра, якій OptimaX сама бібліотек не додає (вручну — на вибір користувача)."""
    import gamedb as DB
    return bool(DB.builtin(g).get("online")) or vac_app(g)


def auto_by(g: dict) -> bool:
    """Режим цієї гри веде OptimaX: його ще ніхто не вибирав або вибрав підбір."""
    p = profile(g)
    return p.get("by") == "auto" or p.get("mode") not in MODES


def _running(g: dict) -> bool:
    """Гра зараз працює — її файлів не чіпаємо. Лаунчер, що висить у треї, — не гра."""
    if not E.IS_WIN:
        return False
    import gpuinfo as GI
    names = {_base(x["path"]) for x in g["exes"]}
    return bool(GI.pids_of({n for n in names if not LAUNCHER_RE.search(n)} or names))


def autopick(g: dict, log, hw: dict, force: bool = False, repair: bool = False) -> dict:
    """Підібрати режим для однієї гри. -> {mode, why, need, changed} | {kept} (вибрав користувач) | {busy} | {fail}.
    force — користувач сам попросив підібрати: попередні невдачі забуваємо. repair — повернути шар, файли якого зникли:
    лише на прохання людини, бо фоном OptimaX щочверть години сперечалася б з антивірусом, що їх видаляє."""
    # 7.9 (аудит 2): античит — раніше за все інше: гра могла отримати його з оновленням, коли DXVK уже працював
    laid = [(k, d) for k in LAYERS for d in layer_folders_on(g, k)]
    risky = bool(laid) and protected(g)
    warn = f"  ⚠ {g['name']}: " + tr("mg.why.anticheat")
    if force:
        set_profile(g, by="auto", checks=[], crashed=[], uncap=True, guard=None)
    elif not auto_by(g) or (profile(g).get("mode") not in MODES
                            and any(exe_state(x["path"]) == "user" for x in g["exes"])):
        if risky:
            log(warn)  # вибір людини не скасовуємо, але й не мовчимо (рядок гри каже те саме)
        return {"kept": True}  # режим вибрала людина або карту для гри вже вибрали в «Графіці» Windows
    cur, p = current_mode(g), profile(g)
    checks = p.get("checks") if isinstance(p.get("checks"), list) else []
    redo = force or risky or repair and any(not layer_live(k, d) for k, d in laid)
    if (not redo and checks and isinstance(checks[-1], dict) and checks[-1].get("verdict") == "mining"
            and checks[-1].get("mode") == cur and cur not in failed_modes(g)):
        return dict(mode=cur, why=["works"], changed=False)
    rec = dict(mode="native", why=["online"], need="", tried=0) if online(g) and not protected(g) else pick(g)
    if p.get("mode") == rec["mode"] and not redo:
        return dict(rec, changed=False)
    if not force and _running(g):  # закриють — наступний пошук ігор зробить те саме
        if risky:
            log(warn)
        return dict(mode=cur, why=rec["why"], need=rec["need"], changed=False, running=True)
    res = apply_mode(g, rec["mode"], log, hw, by="auto")
    if res.get("busy"):
        return res
    if res.get("fail") or res.get("error"):
        return dict(rec, fail=True)
    set_profile(g, why=rec["why"][0])
    log(tr("mg.pick_log", game=g["name"], engine=engine_text(g) or "?", mode=mode_name(g),
           why=tr(f"mg.rec.{rec['why'][0]}")))
    return dict(rec, changed=cur != rec["mode"])


def mode_name(g: dict, mode: str = "") -> str:
    """На чому запуститься гра — словами. «За потреби» розкриваємо: що саме стоїть у цій грі (DXVK, Mesa чи напряму)."""
    mode = mode or current_mode(g)
    if mode == "auto":
        on = [LAYER_NAMES[k] for k in ("dxvk", "mesa") if any(layer_live(k, d) for d in layer_folders_on(g, k))]
        return " + ".join(on) or tr("mg.mode.native")
    kind = {"dxvk": "dxvk", "opengl": "mesa"}.get(mode)  # 7.9 (аудит 2): бібліотеки зникли — кажемо, як є насправді
    if kind and mode == current_mode(g):
        laid = layer_folders_on(g, kind)
        if laid and not any(layer_live(kind, d) for d in laid):
            return tr("mg.mode.native")
    return tr(f"mg.mode.{mode}")


def engine_text(g: dict) -> str:
    import gamedb as DB
    name = g.get("engine") or DB.lookup(g).get("engine") or ""
    return f"{name} {g['engine_ver']}" if name and g.get("engine_ver") else name


def after_game(log, hw: dict, games: list, ended: set) -> dict:
    """Гру закрили: чи не впала вона (guard_scan) і чи малювала майнінгова карта. Ні — підбір переходить до наступного
    режиму; саме тепер, бо під час гри її файли зайняті. -> {acted: [...]}, як у guard_scan."""
    res = guard_scan(log, hw, games=games)
    names = {e.lower() for e in ended}
    acted = {a["game"] for a in res["acted"]}
    for g in games:
        if (g["name"] in acted or profile(g).get("by") != "auto" or current_mode(g) not in failed_modes(g)
                or not any(_base(x["path"]).lower() in names for x in g["exes"])):
            continue
        r = autopick(g, log, hw)
        if r.get("changed") or r.get("fail"):
            res["acted"].append(dict(game=g["name"], step="none" if r["why"] == ["none"] else "next", why="igpu",
                                     mode=r["mode"], fail=bool(r.get("fail"))))
    return res


def autopick_all(log, hw: dict, games: list, fetch: bool = False, progress=None) -> dict:
    """Підбір для всіх ігор. fetch — дозволено завантажити DXVK / Mesa з релізу OptimaX (кнопка; фон не завантажує)."""
    res = dict(picked=0, changed=0, kept=0, failed=0, need=[])
    if fetch:
        want = {pick(g)["need"] for g in games if auto_by(g) and not online(g)} - {""}
        for kind in sorted(want):
            try:
                install_layer(kind, log, progress)
            except Exception as e:  # noqa: BLE001 — без мережі підбір іде далі з тим, що є
                log(f"  ⚠ {LAYER_NAMES[kind]}: {e}")
    for g in games:
        r = autopick(g, log, hw, repair=fetch)
        if r.get("busy"):
            return dict(res, busy=True)
        res["kept"] += bool(r.get("kept"))
        res["failed"] += bool(r.get("fail"))
        res["picked"] += bool(r.get("mode")) and not r.get("fail")
        res["changed"] += bool(r.get("changed"))
        if r.get("need") and r["need"] not in res["need"]:
            res["need"].append(r["need"])
    return res


# ───────────────────────── нові ігри ─────────────────────────
def new_games(games: list) -> list:
    """Ігри, яких OptimaX ще не бачила (за папкою), — і запам'ятовує їх."""
    import features as F
    with F.CFG.lock:
        return _new_games(F, games)


def _new_games(F, games: list) -> list:
    m = dict(F.CFG["mining"] or {})
    seen = set(m.get("seen") or [])
    # перший пошук — усі ігри «нові», про них не сповіщаємо. 7.8: і перший пошук з новими джерелами (папки на дисках,
    # «Програми та засоби») — інакше після оновлення прийшло б одне довге сповіщення про ігри, що давно стоять
    old_sources = m.get("seen_v", 0) != SEEN_V
    first = not seen or old_sources
    fresh = [g for g in games if game_key(g) not in seen]
    if fresh or old_sources:
        m["seen"] = sorted(seen | {game_key(g) for g in fresh})[-2000:]
        m["seen_v"] = SEEN_V
        F.CFG["mining"] = m
    return [] if first else fresh


# ───────────────────────── 7.7: без ліміту 60 FPS у повноекранній грі ─────────────────────────
# Перевірено на P106-100 + HD 4000 (монітор 60 Гц, Unity-гра): у повноекранній грі — рівно 60 FPS, а щойно поверх гри
# з'являється будь-яке вікно — 100+. Гра на весь монітор переходить у прямий режим виводу (Independent Flip): кадр
# з майнінгової карти копіюється на карту з монітором і чекає оновлення екрана. Будь-яке вікно поверх гри повертає
# звичайне компонування Windows, де гра кадрів не чекає. Тож OptimaX тримає над грою вікно 2×2 пікселі, майже
# прозоре й без кліків. Ціна чесна: компонування додає близько кадру затримки, зате FPS не впирається в 60.
def unlock_on() -> bool:
    import features as F
    return bool((F.CFG["mining"] or {}).get("unlock60", True))


def flip_target(fg: dict, known: set, hw: dict, render: str = "", never: set = None):
    """Монітор (l, t, r, b), над яким потрібне вікно-піксель, або None: майнінгова карта є, вікно на передньому
    плані — відома гра (бібліотека, «Мої ігри», знайдені ігри) на весь монітор. render — яка карта малює гру
    (overlay.render_gpu; "" — невідомо). 7.7 (аудит): гра, яку малює не майнінгова карта, прямий режим виводу
    не гальмує — над нею вікно лише додало б кадр затримки компонування.
    7.8: never (не None) — автовиявлення: і невідома програма на весь монітор, яку малює саме майнінгова карта,
    якщо її немає в never (браузери, плеєри, лаунчери). Раніше гра поза бібліотекою лишалася з 60 FPS."""
    if not unlock_on() or not active(hw) or not fg or not fg.get("full"):
        return None
    m = model(hw).lower()
    vendor = "amd" if any(k in m for k in ("radeon", "rx ", "amd")) else "nvidia"
    if render and vendor not in render.lower():
        return None
    # монітор на другій карті NVIDIA (nv_pair): гру й так малює й показує NVIDIA — вікно лише додало б затримку
    if nv_pair_state().get("state") == "nvpair":
        return None
    exe = (fg.get("exe") or "").lower()
    if exe in known:
        return tuple(fg["monitor"])
    if never is not None and exe and exe not in never and render and vendor in render.lower():
        return tuple(fg["monitor"])
    return None


# ───────────────────────── 7.7: захист від падінь ─────────────────────────
# Гра на майнінговій карті може покласти ПК: карта без ліміту кадрів працює на 100%, і слабкий блок живлення йде в
# захист (Kernel-Power 41 без синього екрана), або падає драйвер. Після такого збою (crashlog: гра працювала, коли ПК
# перезавантажився) чи падіння самої гри (Application Error 1000) OptimaX відступає на крок для цієї гри: спершу
# прибирає «без ліміту кадрів» (dxvk.conf), а якщо його вже немає — повертає гру до оригіналу. Збій кнопкою живлення
# і збої до першого запуску цієї версії не рахуються. Повернути — вибрати режим гри ще раз.
GUARD_CATS = ("gpu", "power", "driver")  # категорії crashlog, до яких причетна відеокарта чи живлення
APP_CRASH_PS = r"""
$t=[DateTimeOffset]::FromUnixTimeSeconds({since}).LocalDateTime
try {{ $ev=Get-WinEvent -FilterHashtable @{{LogName='Application'; ProviderName='Application Error'; Id=1000;
  StartTime=$t}} -MaxEvents 50 -ErrorAction Stop }} catch {{ $ev=@() }}
@($ev | ForEach-Object {{ @{{ts=([DateTimeOffset]$_.TimeCreated).ToUnixTimeSeconds();
  app="$($_.Properties[0].Value)"; path="$($_.Properties[10].Value)"}} }}) | ConvertTo-Json -Compress
"""


def guard_on() -> bool:
    import features as F
    return bool((F.CFG["mining"] or {}).get("guard", True))


def app_crashes(since: int) -> list:
    """Падіння програм (Application Error 1000) після since: [{ts, app, path}]. exe порівнюємо в Python — у запит
    PowerShell з диска нічого не потрапляє."""
    if not E.IS_WIN:
        return []
    data = E.ps_json(APP_CRASH_PS.format(since=int(since)), 40)
    return [d for d in E.as_list(data) if isinstance(d, dict)]


def touched(g: dict) -> bool:
    """OptimaX щось змінила для цієї гри: шар, dxvk.conf чи призначення exe на майнінгову карту."""
    return bool(layer_folders_on(g, "dxvk") or layer_folders_on(g, "mesa") or E.JOURNAL.has(conf_id(g))
                or any(E.JOURNAL.has(gpu_id(x["path"])) for x in g["exes"]))


def _strike(g: dict, why: str, cat: str, ts: int, log, hw: dict) -> dict:
    """Крок назад для гри. 7.7 (аудит): профіль змінюємо лише тоді, коли відкат справді вдався, — інакше в
    інтерфейсі був би «Оригінал», а шари лишились у папці гри (фонове призначення «Оригінал» оминає)."""
    guard = dict(ts=int(ts), why=why)
    conf = conf_ids(g)
    if conf:
        r = E.undo_ids(conf, log, by="mining")
        if conf_ids(g) or r.get("partial"):
            return dict(game=g["name"], step="uncap", why=why, fail=True)
        set_profile(g, uncap=False, conf=False, guard=dict(guard, step="uncap"))
        return dict(game=g["name"], step="uncap", why=why)
    # 7.7 (аудит): раптове вимкнення без синього екрана — це й відключення світла посеред гри. Через нього лише
    # прибираємо «без ліміту», а гру до оригіналу не повертаємо
    if cat == "power":
        return {}
    prev = current_mode(g)
    if prev == "original":
        return {}
    # 7.9 (аудит): одне падіння гри без DXVK / Mesa — не привід забирати її з майнінгової карти: шарів тут немає
    if cat == "app" and not (layer_folders_on(g, "dxvk") or layer_folders_on(g, "mesa")):
        return {}
    if cat == "app" and profile(g).get("by") == "auto":  # 7.9: режим підбирає OptimaX — пробуємо наступний
        crashed = profile(g).get("crashed")
        crashed = {m for m in crashed if m in MODES} if isinstance(crashed, list) else set()
        set_profile(g, crashed=sorted(crashed | {prev}))
        rec = pick(g)
        nxt, step = rec["mode"], "none" if rec["why"] == ["none"] else "next"
        if nxt != prev:
            r = _apply(g, nxt, log, hw)
            if r.get("fail") or r.get("error"):
                return dict(game=g["name"], step=step, why=why, fail=True)
            set_profile(g, mode=nxt, prev=prev, applied=int(time.time()), why=rec["why"][0],
                        guard=dict(guard, step=step))
            return dict(game=g["name"], step=step, why=why, mode=nxt)
    r = _apply(g, "original", log, hw)
    if r.get("fail") or r.get("error") or touched(g):
        return dict(game=g["name"], step="original", why=why, fail=True)
    set_profile(g, mode="original", prev=prev, guard=dict(guard, step="original"))
    return dict(game=g["name"], step="original", why=why)


def guard_text(a: dict) -> str:
    """Що зробив захист — рядок для журналу й сповіщення."""
    return tr("mg.guard_fail" if a.get("fail") else f"mg.guard_{a['step']}", game=a["game"],
              why=tr(f"mg.guard_why_{a['why']}"), mode=tr(f"mg.mode.{a['mode']}") if a.get("mode") else "")


def _int(v) -> int:
    """Число з settings.json (дані): рядок, список чи bool — 0, а не виняток посеред фонової перевірки."""
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        return 0
    try:
        return int(float(v))
    except (TypeError, ValueError, OverflowError):
        return 0


def _norm(path: str) -> str:
    return path.replace("/", "\\").lower()


@E._serial  # 7.9 (аудит): з 7.8 обидва замки помилково стояли на _int вище, а відкат ішов без них
@_exclusive
def _guard_apply(hits: list, games: list, log, hw: dict) -> dict:
    res = {"acted": []}
    done = set()
    # 7.9 (аудит 2): лише ігри, які OptimaX змінила, — один раз на весь прохід (крок назад прибирає гру з цього переліку,
    # і наступний збій дістався б її тезці)
    ours = [g for g in games if touched(g)]
    for ts, exe, why, cat, path in sorted(hits):
        # 7.9 (аудит): є повний шлях — лише за ним: launcher.exe чи game.exe бувають у багатьох ігор
        same = [g for g in ours if any(_norm(x["path"]) == path if path else _base(x["path"]).lower() == exe
                                       for x in g["exes"])]
        # 7.9 (аудит 2): кілька ігор з однаковим exe, а шляху збій не каже — не вгадуємо: раніше страждала перша в списку
        if len(same) != 1 or game_key(same[0]) in done:
            continue
        g = same[0]
        # 7.7 (аудит): збій, старший за останній вибір режиму, — не через цей режим (гра впала в «Оригіналі»,
        # користувач потім увімкнув DXVK — і захист прибрав би щойно вибране)
        applied = _int(profile(g).get("applied"))  # 7.8 (аудит): settings.json — дані; рядок валив захист
        if ts <= applied:
            continue
        # 7.7 (аудит): той самий збій уже дав крок назад (дві перевірки одночасно — дві гри закрились поруч)
        gd = profile(g).get("guard")
        if ts <= _int(gd.get("ts") if isinstance(gd, dict) else 0):
            continue
        done.add(game_key(g))
        a = _strike(g, why, cat, ts, log, hw)
        if a:
            log(guard_text(a))
            res["acted"].append(a)
    return res


def guard_scan(log, hw: dict, incidents=(), crashes=None, games=None) -> dict:
    """Збої після попередньої перевірки (incidents — crashlog.analyze, crashes — app_crashes) -> крок назад для ігор,
    яких вони стосуються. -> {acted: [{game, step: uncap|original, why: pc|crash, fail?}]}.
    7.7 (аудит): журнал подій (PowerShell, до 40 с) і пошук ігор на диску — без блокування змін; під блокуванням —
    лише сам відкат (_guard_apply)."""
    import features as F
    res = {"acted": []}
    if not guard_on():
        return res
    m = dict(F.CFG["mining"] or {})
    seen, now = _int(m.get("guard_seen")), int(time.time())
    if not seen:  # перший запуск цієї версії: старі збої — не через неї
        F.CFG.merge("mining", {"guard_seen": now})
        return res
    def full(p) -> str:  # повний шлях, якщо він є (у сесіях бібліотеки — лише ім'я exe)
        return _norm(p) if re.search(r"[\\/]", p) else ""
    hits = [(int(i["ts"]), _base(i.get("game_exe") or "").lower(), "pc", i.get("category"), full(i["game_exe"]))
            for i in incidents or ()
            if int(i.get("ts") or 0) > seen and i.get("game_exe") and i.get("category") in GUARD_CATS]
    crashes = app_crashes(seen) if crashes is None else crashes
    hits += [(int(c.get("ts") or 0), _base(str(c.get("app") or "")).lower(), "crash", "app",
              _norm(str(c.get("path") or ""))) for c in crashes or ()
             if int(c.get("ts") or 0) > seen and c.get("app")]
    if hits:
        games = discover() if games is None else games
        res = _guard_apply(hits, games, log, hw)
        if res.get("busy"):
            return {"acted": []}  # інша зміна саме йде — ці збої перевіримо наступного разу
    with F.CFG.lock:
        m = dict(F.CFG["mining"] or {})  # _strike міг змінити профілі — беремо свіжі
        m["guard_seen"] = max([seen] + [h[0] for h in hits])
        F.CFG["mining"] = m
    return res


@E._serial
@_exclusive
def undo_test_build(log) -> dict:
    """7.7: записи тестової збірки «VSync вимкнено в профілі драйвера NVIDIA» (з ними гра падала, а ПК
    перезавантажувався) — відкотити під час запуску, а не лише під час пошуку ігор (аудит)."""
    left = [i for i in E.JOURNAL.newest_first() if i.startswith(NV_PREFIX)]
    if not left:
        return {"undone": 0}
    r = E.undo_ids(left, log, by="mining")
    if r.get("undone"):
        log(tr("mg.nv_undone", n=r["undone"]))
    return r
