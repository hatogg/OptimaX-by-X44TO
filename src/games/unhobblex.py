"""
OptimaX 7.9 — UnhobbleX (https://github.com/villevu/UnhobbleX, ліцензія MIT): PhysX старих ігор на всіх ядрах.

Ігри близько 2010 року (Borderlands 2, Metro 2033 / Last Light, Batman: Arkham, Mafia II, Mirror's Edge) рахують
CPU-фізику PhysX (уламки, рідини, тканини) на одному ядрі, і у важких сценах одне ядро тримає всю гру. UnhobbleX
кладе в папку гри свій PhysXLoader.dll, що розкладає ту саму фізику на інші ядра (у README автора: Metro: Last Light
16 → 245 FPS, Borderlands 2 37 → 73 у тій самій сцені).

Що робить OptimaX, а що — сама UnhobbleX:
• OptimaX знаходить підтримувані ігри в «Бібліотеці», показує, чи UnhobbleX уже налаштовано (резервна копія
  PhysXLoader.dll.orig поруч із грою), завантажує UnhobbleX і запускає її панель.
• Файли гри змінює лише панель UnhobbleX (налаштування гри, режими, «Remove UnhobbleX» повертає оригінал) — у неї
  власні перевірки збірок PhysX: невідому збірку вона не чіпає.

Межа довіри (OptimaX працює з правами адміністратора, панель запускається з ними ж):
• архів — лише незмінний офіційний реліз UnhobbleX, звірений із сумою, вписаною тут (UPSTREAM_SHA256), звідки б він
  не прийшов: з релізу OptimaX (OptimaX-UnhobbleX-<версія>.zip — та сама копія, U.release_url) чи файлом, який
  користувач вибрав сам;
• розпаковуються лише файли зі списку сум усередині цього архіву (SHA256SUMS.txt), кожен звіряється; шляхи — лише
  відносні, без «..»;
• папка — ProgramData\\OptimaX\\unhobblex (писати можуть лише адміністратори, mining.layer_root); перед кожним
  запуском усі файли ще раз звіряються із сумами;
• панель працює зі звичайними правами користувача (E.start_as_user), а не з правами OptimaX: вона читає файли з папок
  ігор, куди пише будь-яка програма користувача (бібліотеки Steam), і розпаковує інсталятор PhysX гри через
  msiexec /a — з правами адміністратора підкинутий у папку гри інсталятор виконався б від імені адміністратора
  (аудит 7.9). Так її й задумав автор; дані панелі — у %LOCALAPPDATA%\\UnhobbleX користувача (UNHOBBLEX_DATA).
"""
from __future__ import annotations

import glob
import hashlib
import io
import os
import re
import shutil
import zipfile

import engine as E
from i18n import tr

VERSION = "0.0.1"
UPSTREAM_ZIP = f"UnhobbleX-{VERSION}-windows.zip"
UPSTREAM_SHA256 = "46e1ce3998a229af370c0710384691eaee100159986ad80e6fffaf47052d2462"
EXE_SHA256 = "183ac30189e6f185f773e595e8efcf0ebf867267ccefd3300ceb63e7e13a32da"
LOADER_SHA256 = "96002cad648f0dc7ff82ba2f22104d1df9c4eac2bec7f1321f79190da6653a14"
RELEASES = "https://github.com/villevu/UnhobbleX/releases"
EXE, LOADER, SUMS = "UnhobbleX.exe", "UnhobbleX-files/loader/PhysXLoader.dll", "SHA256SUMS.txt"
MAX_FILE = 64 << 20
NAME_RE = re.compile(r"^[A-Za-z0-9_.\- ]+(/[A-Za-z0-9_.\- ]+)*$")
KIND = "unhobblex"

# Підтримувані ігри (за README і каталогом ігор UnhobbleX 0.0.1): Steam AppID, exe і папка з PhysXLoader.dll
GAMES = (
    dict(name="Borderlands 2", appid="49520", exe="borderlands2.exe", tail="Binaries\\Win32"),
    dict(name="Metro 2033", appid="43110", exe="metro2033.exe", tail=""),
    dict(name="Metro: Last Light", appid="43160", exe="metroll.exe", tail=""),
    dict(name="Mafia II", appid="50130", exe="mafia2.exe", tail="pc"),
    dict(name="Mafia II Public Demo", appid="50280", exe="mafia2.exe", tail="pc"),
    dict(name="Batman: Arkham Asylum GOTY", appid="35140", exe="shippingpc-bmgame.exe", tail="Binaries"),
    dict(name="Batman: Arkham City GOTY", appid="200260", exe="batmanac.exe", tail="Binaries\\Win32"),
    dict(name="Mirror's Edge", appid="17410", exe="mirrorsedge.exe", tail="Binaries"),
    dict(name="Cryostasis Tech Demo", appid="", exe="cryostasis.exe", tail=""),
)
BACKUPS = ("PhysXLoader.dll.orig", "PhysXLoader.dll.orig_bl2", "PhysXLoader.dll.fixphysx-added")


def supported(g: dict):
    """Гра з «Бібліотеки» -> запис GAMES або None. Спершу за Steam AppID (Mafia II і її демо мають той самий exe),
    потім за ім'ям exe."""
    appid = str((g or {}).get("appid") or "")
    if appid:
        hit = next((x for x in GAMES if x["appid"] == appid), None)
        if hit:
            return hit
    exes = {str(e).lower() for e in (g or {}).get("exes") or []}
    return next((x for x in GAMES if x["exe"] in exes and x["appid"] != "50280"), None)


def game_dir(g: dict, info: dict) -> str:
    base = str(g.get("dir") or "")
    return os.path.join(base, *info["tail"].split("\\")) if info["tail"] else base


def state(g: dict) -> str:
    """"on" — UnhobbleX у грі налаштовано (поруч із грою її резервна копія оригінального завантажувача),
    "off" — ні, "" — гра не підтримується."""
    info = supported(g)
    if not info:
        return ""
    d = game_dir(g, info)
    if d.startswith(("\\\\", "//")):  # 7.9 (аудит): мережеву папку з settings.json не відкриваємо
        return "off"
    return "on" if any(os.path.isfile(os.path.join(d, b)) for b in BACKUPS) else "off"


# ───────────────────────── файли UnhobbleX ─────────────────────────
def root() -> str:
    import mining as MG
    return MG.layer_root(KIND)


def folder() -> str:
    return os.path.join(root(), VERSION)


LAUNCHER = "OptimaX-UnhobbleX.cmd"
# запуск зі звичайними правами: задача планувальника не передає змінних середовища, тож їх ставить цей файл
# (лежить у папці, куди пише лише адміністратор; %LOCALAPPDATA% розгортається вже для користувача)
LAUNCHER_TEXT = ('@echo off\r\nset "UNHOBBLEX_DATA=%LOCALAPPDATA%\\UnhobbleX"\r\n'
                 'start "" /d "%~dp0." "%~dp0UnhobbleX.exe"\r\n')


def _sums(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]{64}) [ *]?(.+)$", line.strip())
        if m:
            out[m.group(2).strip()] = m.group(1)
    return out


def _safe(name: str) -> bool:
    return bool(NAME_RE.match(name)) and ".." not in name.split("/") and len(name) < 200


def installed() -> bool:
    """Розпакована UnhobbleX, і її exe та завантажувач збігаються із сумами, вписаними в OptimaX."""
    d = folder()
    try:
        return E.file_sha256(os.path.join(d, EXE)) == EXE_SHA256 and \
            E.file_sha256(os.path.join(d, *LOADER.split("/"))) == LOADER_SHA256
    except OSError:
        return False


def verify_all() -> bool:
    """Усі файли зі списку сум релізу — на місці й незмінні (перед запуском панелі)."""
    d = folder()
    try:
        with open(os.path.join(d, SUMS), encoding="utf-8") as f:
            sums = _sums(f.read())
    except OSError:
        return False
    if sums.get(EXE) != EXE_SHA256 or sums.get(LOADER) != LOADER_SHA256:
        return False
    for name, sha in sums.items():
        if not _safe(name):
            return False
        try:
            if E.file_sha256(os.path.join(d, *name.split("/"))) != sha:
                return False
        except OSError:
            return False
    return True


def install_zip(data: bytes, log) -> str:
    """Розпакувати офіційний архів UnhobbleX (байти), звіривши його із сумою, вписаною в OptimaX. -> папка."""
    if hashlib.sha256(data).hexdigest() != UPSTREAM_SHA256:
        raise RuntimeError(tr("v79.ux_bad_zip"))
    try:
        return _unpack(data, log)
    except (KeyError, ValueError, zipfile.BadZipFile) as e:  # суму вже звірено — сюди не має дійти, але чесно
        raise RuntimeError(tr("v79.ux_bad_zip")) from e


def _unpack(data: bytes, log) -> str:
    import mining as MG
    base = root()
    MG._secure(base, log)
    dest = folder()
    tmp = dest + ".part"
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        prefix = f"UnhobbleX-{VERSION}/"
        sums_raw = z.read(prefix + SUMS)
        sums = _sums(sums_raw.decode("utf-8"))
        if sums.get(EXE) != EXE_SHA256 or sums.get(LOADER) != LOADER_SHA256:
            raise RuntimeError(tr("v79.ux_bad_zip"))
        for name, sha in sums.items():
            if not _safe(name):
                raise RuntimeError(tr("v79.ux_bad_zip"))
            info = z.getinfo(prefix + name)
            if info.file_size > MAX_FILE:
                raise RuntimeError(tr("v79.ux_bad_zip"))
            blob = z.read(info)
            if hashlib.sha256(blob).hexdigest() != sha:
                shutil.rmtree(tmp, ignore_errors=True)
                raise RuntimeError(tr("v79.ux_bad_zip"))
            out = os.path.join(tmp, *name.split("/"))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(blob)
        with open(os.path.join(tmp, SUMS), "wb") as f:
            f.write(sums_raw)
    shutil.rmtree(dest, ignore_errors=True)
    os.replace(tmp, dest)
    for old in glob.glob(os.path.join(glob.escape(base), "*")):  # попередні версії — не лишаємо поруч
        if os.path.basename(old) != VERSION and os.path.isdir(old):
            shutil.rmtree(old, ignore_errors=True)
    log(tr("v79.ux_ready", v=VERSION))
    return dest


def download(log, progress=None) -> str:
    """Архів з релізу OptimaX (його CI кладе туди незмінну копію офіційного релізу UnhobbleX)."""
    if not E.IS_WIN or E.DRY_RUN:
        return _demo_install(log)
    import mining as MG
    import updater as U
    info = MG.find_asset(log, KIND)
    log(tr("mg.mesa_dl", name=info["name"], mb=f"{info['size'] / 2**20:.0f}"))
    path = U.download(info, log, progress, publisher="")  # zip без підпису: сума з релізу + вписана в OptimaX
    try:
        with open(path, "rb") as f:
            return install_zip(f.read(), log)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def install_file(path: str, log) -> str:
    """Архів, який користувач завантажив сам зі сторінки релізів UnhobbleX: довіряємо лише вписаній сумі."""
    if not E.IS_WIN or E.DRY_RUN:
        return _demo_install(log)
    with open(path, "rb") as f:
        data = f.read(4 * MAX_FILE + 1)  # 7.9 (аудит): межа — під час читання, а не за розміром до нього
    if len(data) > 4 * MAX_FILE:
        raise RuntimeError(tr("v79.ux_bad_zip"))
    return install_zip(data, log)


def _demo_install(log) -> str:
    dest = folder()
    os.makedirs(dest, exist_ok=True)
    log("  [dry-run] " + tr("v79.ux_ready", v=VERSION))
    return dest


def launch(log) -> bool:
    """Запустити панель UnhobbleX зі звичайними правами користувача (див. межу довіри вгорі)."""
    if not E.IS_WIN or E.DRY_RUN:
        log("  [dry-run] UnhobbleX.exe")
        return True
    if not verify_all():
        raise RuntimeError(tr("v79.ux_changed"))
    import secfs as SF
    path = os.path.join(folder(), LAUNCHER)
    if SF.is_reparse(path):
        raise RuntimeError(tr("v79.ux_changed"))
    with open(path, "w", encoding="ascii", newline="") as f:  # папка лише для адміністраторів — файл наш
        f.write(LAUNCHER_TEXT)
    if not E.start_as_user(path, "", log):
        raise RuntimeError(tr("v79.ux_start_fail"))
    log(tr("v79.ux_started"))
    return True
