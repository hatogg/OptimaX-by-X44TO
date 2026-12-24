"""
OptimaX 7.9 — рушій гри за файлами в її папці: Unity, Unreal, Source, Godot, CryEngine, XNA, MonoGame, GameMaker…

Навіщо: за рушієм видно, чим гра насправді малює, коли таблиця імпорту exe цього не каже (exe — заглушка, а графічну
бібліотеку вантажить рушій) або каже не те (старий exe Unity імпортує opengl32.dll, хоча малює на DirectX). Від цього
залежить, на чому запускати гру на майнінговій карті (mining.candidates).

Лише читання й лише файли гри: імена в кількох папках, заголовки, рядки в exe. Нічого не запускається. Рушій — підказка,
а не вирок: чи справді гра малює на потрібній карті, показує перевірка під час гри (gpuinfo.check).
"""
from __future__ import annotations

import mmap
import ntpath
import os
import re

UNITY_VER = re.compile(rb"\b(\d{1,4}\.\d{1,2}\.\d{1,3})[abfpx]\d+")
MAX_DIRS = 8          # папок exe на одну гру
MAX_NAMES = 4000      # імен на папку
MAX_DLLS = 80         # бібліотек поруч з exe, чиї таблиці імпорту читаємо
MAX_SCAN = 256 << 20  # більший exe на рядки не читаємо
# функція, яку гра шукає в графічній бібліотеці на ім'я (GetProcAddress) -> API. Порядок — як у mining.classify
API_CALLS = (("dx11", b"D3D11CreateDevice"), ("dx12", b"D3D12CreateDevice"), ("dx10", b"D3D10CreateDevice"),
             ("dx9", b"Direct3DCreate9"), ("dx9", b"Direct3DCreate8"), ("vulkan", b"vkGetInstanceProcAddr"),
             ("gl", b"wglCreateContext"))
API_ORDER = ("dx11", "dx12", "dx10", "dx9", "vulkan", "gl")
# чужі бібліотеки поруч з exe: їхній DirectX — не API гри (оверлеї, відео, DLSS / FSR / XeSS, вбудований браузер)
FOREIGN_DLL = re.compile(
    r"^(d3d|dxgi|dxc|dxil|vulkan|opengl32|nv|sl\.|ffx|amd_|ags|atig|atia|xess|libxess|xefx|xell|igxess|steam|eos|"
    r"galaxy|bink|gfsdk|physx|libcef|libegl|libgles|chrome|cef|renderdoc|reshade|discord|overlay|gameoverlay|uplay|upc|"
    r"streamline|aftermath|openvr|oculus|ovr|libvlc|mf|media|qt\d|sdl\d?|glew|glfw|libgallium)", re.I)
_SEEN: dict = {}  # (exe, розмір, час) -> API за рядками: фоновий пошук щочверть години не перечитує сотні мегабайтів


def _names(folder: str) -> dict:
    """Імена в папці: нижній регістр -> як на диску ({} — папки немає)."""
    out = {}
    try:
        with os.scandir(folder) as it:
            for e in it:
                out[e.name.lower()] = e.name
                if len(out) >= MAX_NAMES:
                    break
    except OSError:
        pass
    return out


def _head(path: str, n: int = 8192) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read(n)
    except OSError:
        return b""


def _stem(path: str) -> str:
    return ntpath.splitext(ntpath.basename(path.replace("/", "\\")))[0]


def _major(ver: str) -> int:
    m = re.match(r"\d+", ver or "")
    return int(m.group()) if m else 0


def unity(folder: str, names: dict, exe: str):
    """Unity: UnityPlayer.dll (з 2017.2) або <гра>_Data поруч з exe. Версія — на початку файлу з налаштуваннями гри."""
    player = "unityplayer.dll" in names
    data = names.get(_stem(exe).lower() + "_data")
    if not data and not player:
        return None
    ver = ""
    if data:
        base = os.path.join(folder, data)
        for n in ("globalgamemanagers", "data.unity3d", "mainData"):
            m = UNITY_VER.search(_head(os.path.join(base, n)))
            if m:
                ver = m.group(1).decode()
                break
        else:
            if not player and not os.path.isdir(os.path.join(base, "Managed")):
                return None  # «game_data» буває не лише в Unity
    # до Unity 5 типовим був DirectX 9; далі — DirectX 11. Версії немає й exe старого вигляду — не вгадуємо
    api = "dx9" if ver and _major(ver) < 5 else "dx11" if ver or player else ""
    return dict(engine="Unity", ver=".".join(ver.split(".")[:2]), api=api, sure=bool(api))


def _godot_header(b: bytes):
    if len(b) < 16 or b[:4] != b"GDPC":
        return None
    major, minor = int.from_bytes(b[8:12], "little"), int.from_bytes(b[12:16], "little")
    if not 1 <= major <= 9 or minor > 99:
        return None
    # Godot 4 типово малює на Vulkan (Forward+), хоча exe імпортує й opengl32.dll: спершу напряму, Mesa — якщо ні
    return dict(engine="Godot", ver=f"{major}.{minor}", api="gl" if major < 4 else "vulkan", sure=major < 4,
                order=("native", "opengl") if major >= 4 else None)


def godot(folder: str, names: dict, exe: str):
    pck = names.get(_stem(exe).lower() + ".pck")
    if pck:
        return _godot_header(_head(os.path.join(folder, pck), 16))
    try:  # архів гри, дописаний у кінець exe: … 8 байтів розміру + «GDPC»
        with open(exe, "rb") as f:
            f.seek(-12, os.SEEK_END)
            end = f.tell()
            tail = f.read(12)
            size = int.from_bytes(tail[:8], "little")
            if tail[8:] != b"GDPC" or not 0 < size <= end:
                return None
            f.seek(end - size)
            return _godot_header(f.read(16))
    except (OSError, ValueError):
        return None


def dotnet(folder: str, names: dict, exe: str):
    """Ігри на .NET: exe імпортує лише mscoree.dll, а графіку вантажить бібліотека."""
    if "fna.dll" in names:
        return dict(engine="FNA", api="")
    if "monogame.framework.dll" in names:
        api = "dx11" if "sharpdx.direct3d11.dll" in names else "gl" if names.keys() & {"sdl2.dll", "opentk.dll"} else ""
        return dict(engine="MonoGame", api=api, sure=bool(api))
    if b"Microsoft.Xna.Framework" in _head(exe, 16 << 20):
        return dict(engine="XNA", api="dx9", sure=True)  # XNA 3 / 4 — завжди DirectX 9
    return None


def beside(folder: str, names: dict, exe: str, imports: set):
    """Рушій за файлами поруч з exe."""
    got = unity(folder, names, exe) or godot(folder, names, exe)
    if got:
        return got
    if "mscoree.dll" in imports or names.keys() & {"fna.dll", "monogame.framework.dll"}:
        got = dotnet(folder, names, exe)
        if got:
            return got
    if "engine2.dll" in names:
        return dict(engine="Source 2", api="dx11" if "rendersystemdx11.dll" in names else "")
    if "hw.dll" in names and names.keys() & {"hl.exe", "valve"}:
        return dict(engine="GoldSrc", api="gl")
    if "love.dll" in names:
        return dict(engine="LÖVE", api="gl", sure=True)
    cry = [n for n in names if n.startswith("cryrender") and n.endswith(".dll")]
    if cry or "crysystem.dll" in names:
        api = next((a for a, k in (("dx11", "d3d11"), ("dx12", "d3d12"), ("dx10", "d3d10"), ("dx9", "d3d9"))
                    if any(k in n for n in cry)), "")
        return dict(engine="CryEngine", api=api)
    if "data.win" in names:
        return dict(engine="GameMaker", api="")
    if any(re.match(r"rgss\d+\w*\.dll$", n) for n in names):
        return dict(engine="RPG Maker", api="")
    if "nw.dll" in names or ("resources" in names and os.path.isfile(os.path.join(folder, "resources", "app.asar"))):
        return dict(engine="Chromium", api="", order=("native",))  # NW.js / Electron: шар — не для браузера
    if "renpy" in names:
        return dict(engine="Ren'Py", api="", order=("native",))
    return None


def _sub(folder: str, *parts: str) -> dict:
    """Імена у вкладеній папці без огляду на регістр."""
    for p in parts:
        n = _names(folder).get(p)
        if not n:
            return {}
        folder = os.path.join(folder, n)
    return _names(folder)


def unreal(root: str, names: dict, exes: list):
    inside = [e.replace("/", "\\").lower() for e in exes]
    if not any(re.search(r"\\binaries\\(win64|win32|wingdk)\\[^\\]+$", p) for p in inside):
        return None
    for low, n in names.items():
        if low == "engine":
            continue
        sub = _names(os.path.join(root, n))
        if any(k.startswith("cookedpc") for k in sub):
            return dict(engine="Unreal Engine 3", api="dx9")
        if "content" in sub and _sub(root, low, "content", "paks"):
            return dict(engine="Unreal Engine 4/5", api="dx11")
    if "engine" in names:
        eng = _sub(root, "engine")
        if "config" in eng and "binaries" not in eng and "content" not in eng:
            return dict(engine="Unreal Engine 3", api="dx9")
        return dict(engine="Unreal Engine 4/5", api="dx11")
    return None


def by_folder(root: str, names: dict):
    """Рушій за даними в корені гри — лише назва: API тут каже сам exe."""
    def ext(d: dict, *e) -> bool:
        return any(k.endswith(e) for k in d)
    b = _sub(root, "bin")
    if "engine.dll" in b and "shaderapidx9.dll" in b:
        return dict(engine="Source", api="dx9")
    x64 = _sub(root, "bin", "x64") if "x64" in b else {}
    if "engine.dll" in x64 and "shaderapidx9.dll" in x64:
        return dict(engine="Source", api="dx9")
    if "base.scs" in names:
        return dict(engine="Prism3D", api="")
    if names.keys() & {"common.rpf", "x64a.rpf"}:
        return dict(engine="RAGE", api="")
    if ext(names, ".forge"):
        return dict(engine="Anvil", api="")
    if _sub(root, "archive", "pc", "content"):
        return dict(engine="REDengine 4", api="")
    if any(re.match(r"content\d*\.vfx$", n) for n in names):
        return dict(engine="4A Engine", api="")
    if _sub(root, "pc", "sds_retail") or _sub(root, "pc", "sds"):
        return dict(engine="Illusion", api="")
    data = _sub(root, "data")
    if data:
        if data.keys() & {"layout.toc", "initfs_win32"}:
            return dict(engine="Frostbite", api="")
        if ext(data, ".ba2", ".bsa"):
            return dict(engine="Creation", api="")
    base = _sub(root, "base")
    if base and ext(base, ".resources", ".pk4", ".pk3"):
        return dict(engine="id Tech", api="")
    return None


def detect(root: str, exes: list, imports=lambda _p: set()) -> dict:
    """-> {engine, ver, api, sure, order} або {}. exes — шляхи exe гри (головний — першим); imports(path) — таблиця
    імпорту. api — чим рушій малює ("" — рушій цього не каже); sure — це точніше за таблицю імпорту exe; order —
    у якому порядку пробувати режими."""
    seen = {}
    for p in exes[:40]:
        d = os.path.dirname(p)
        if d.lower() not in seen and len(seen) < MAX_DIRS:
            seen[d.lower()] = (d, p)
    got = None
    for d, p in seen.values():
        got = beside(d, _names(d), p, imports(p))
        if got:
            break
    if not got:
        names = _names(root)
        got = unreal(root, names, exes) or by_folder(root, names)
    return dict(dict(ver="", api="", sure=False, order=None), **got) if got else {}


def best(apis) -> str:
    return next((a for a in API_ORDER if a in apis), "")


def dll_api(folder: str, imports) -> str:
    """Чим малюють бібліотеки самої гри поруч з exe (renderer.dll, engine.dll…), коли сам exe цього не каже."""
    import mining as MG
    found = set()
    own = [n for low, n in sorted(_names(folder).items()) if low.endswith(".dll") and not FOREIGN_DLL.match(low)]
    for n in own[:MAX_DLLS]:
        imps = imports(os.path.join(folder, n))
        found |= {a for a, dlls in MG.API_DLLS if imps & dlls}
    return best(found)


def string_api(exe: str) -> str:
    """API за іменами функцій, які exe шукає сам (LoadLibrary + GetProcAddress)."""
    try:
        st = os.stat(exe)
        if not 0 < st.st_size <= MAX_SCAN:
            return ""
        key = (exe.lower(), st.st_size, int(st.st_mtime))
        if key not in _SEEN:
            with open(exe, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
                _SEEN[key] = best({a for a, call in API_CALLS if m.find(call) >= 0})
        return _SEEN[key]
    except (OSError, ValueError):
        return ""


def find_api(exe: str, engine: dict, imports) -> str:
    """API exe, якого не видно з таблиці імпорту: рушій -> бібліотеки поруч -> рядки в exe ("" — не знаємо)."""
    if engine.get("api") and engine.get("sure"):
        return engine["api"]
    return dll_api(os.path.dirname(exe), imports) or string_api(exe) or engine.get("api") or ""
