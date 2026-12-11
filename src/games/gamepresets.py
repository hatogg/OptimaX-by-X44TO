"""
OptimaX 7.7 — пресети налаштувань ігор для слабкого ПК.

На слабкому залізі найбільше FPS дають не зміни Windows, а налаштування самої гри: тіні, деталі, згладжування.
OptimaX ставить їх на мінімум у файлі налаштувань гри — з відкатом кожного параметра.

Як це працює:
• лише ключі з білого списку PRESETS і лише ті, що вже є у файлі (нових рядків не дописуємо — інша версія гри
  могла їх перейменувати); значення — константи звідси, а не з settings.json;
• запис відкату — до зміни: тип «gcfg» у журналі = шлях, формат і старі значення саме цих ключів. Відкат повертає
  лише їх, тож налаштування, які користувач змінив у грі після OptimaX, лишаються (на відміну від копії файлу,
  яку гра переписує під час кожного запуску);
• гра має бути закрита: інакше на виході вона запише свої старі налаштування поверх;
• межа довіри: шлях до Steam — з HKCU (його пише будь-яка програма), тож файл перевіряється: точна назва й місце,
  без посилань (junction / symlink) на шляху, не в системній папці. Пишемо через тимчасовий файл поруч.

OptimaX-Rescue.cmd ці записи не повертає (без Python формат не розібрати) — вони не впливають на роботу Windows.
"""
from __future__ import annotations

import glob
import ntpath
import os
import re

import engine as E
import secfs as SF
from i18n import tr

PREFIX = "gpreset:"
FORMATS = ("vkv", "ini", "opt")
KEY_RE = re.compile(r"^[A-Za-z0-9_.]{1,64}$")
VAL_RE = re.compile(r"^[A-Za-z0-9_.\-]{0,32}$")
SECTION_RE = re.compile(r"^[A-Za-z0-9_./ ]{0,64}$")
MAX_BYTES = 512 * 1024
PRESETS = {
    # Counter-Strike 2: Steam\userdata\<акаунт>\730\local\cfg\cs2_video.txt (KeyValues Valve). Тіні гравців
    # (videocfg_dynamic_shadows) не чіпаємо — це інформація в грі; FSR і роздільність — вибір гравця
    "cs2": dict(fmt="vkv", section="", file="cs2_video.txt", exes=("cs2.exe",), keys={
        "setting.videocfg_shadow_quality": "0",
        "setting.videocfg_texture_detail": "0",
        "setting.r_texturefilteringquality": "0",
        "setting.shaderquality": "0",
        "setting.videocfg_particle_detail": "0",
        "setting.videocfg_ao_detail": "0",
        "setting.videocfg_hdr_detail": "3",  # «Продуктивність»
        "setting.msaa_samples": "0",
        "setting.r_csgo_cmaa_enable": "0",
        "setting.mat_vsync": "0",
        "setting.r_low_latency": "1",
    }),
    # Minecraft Java: %APPDATA%\.minecraft\options.txt («ключ:значення»)
    "minecraft": dict(fmt="opt", section="", file="options.txt", exes=("javaw.exe", "minecraft.exe"), keys={
        "graphicsMode": "0",  # «Швидко»
        "renderDistance": "8",
        "simulationDistance": "6",
        "particles": "2",  # «Мінімум»
        "entityShadows": "false",
        "ao": "false",
        "biomeBlendRadius": "0",
        "mipmapLevels": "0",
        "enableVsync": "false",
    }),
    # Fortnite: %LOCALAPPDATA%\FortniteGame\Saved\Config\WindowsClient\GameUserSettings.ini, [ScalabilityGroups]
    # (роздільність рендера sg.ResolutionQuality не чіпаємо — це вибір гравця)
    "fortnite": dict(fmt="ini", section="ScalabilityGroups", file="GameUserSettings.ini",
                     exes=("fortniteclient-win64-shipping.exe", "fortnitelauncher.exe"), keys={
                         "sg.ViewDistanceQuality": "1",
                         "sg.AntiAliasingQuality": "0",
                         "sg.ShadowQuality": "0",
                         "sg.GlobalIlluminationQuality": "0",
                         "sg.ReflectionQuality": "0",
                         "sg.PostProcessQuality": "0",
                         "sg.TextureQuality": "0",
                         "sg.EffectsQuality": "0",
                         "sg.FoliageQuality": "0",
                         "sg.ShadingQuality": "0",
                     }),
}
ORDER = ("cs2", "fortnite", "minecraft")

_VKV = re.compile(r'^(\s*"([^"\r\n]+)"\s+")([^"\r\n]*)(".*)$')
_INI = re.compile(r"^(\s*([^=;#\[\]\s][^=\r\n]*?)\s*=\s*)([^\r\n]*?)(\s*)$")
_OPT = re.compile(r"^(([A-Za-z0-9_.]+):)([^\r\n]*?)(\s*)$")
_SECT = re.compile(r"^\s*\[([^\]\r\n]*)\]\s*$")


# ───────────────────────── розбір файлів (лише ключі, решта рядків — як були) ─────────────────────────
def _walk(text: str, fmt: str, section: str):
    """-> генератор (індекс рядка, ключ, префікс, значення, кінець) для рядків «ключ — значення» потрібної секції."""
    cur = ""
    for i, line in enumerate(text.split("\n")):
        body = line[:-1] if line.endswith("\r") else line
        if fmt == "ini":
            m = _SECT.match(body)
            if m:
                cur = m.group(1).strip()
                continue
            if cur.lower() != section.lower():
                continue
        m = {"vkv": _VKV, "ini": _INI, "opt": _OPT}[fmt].match(body)
        if m:
            yield i, m.group(2).strip(), m.group(1), m.group(3), m.group(4)


def get_values(text: str, fmt: str, section: str = "") -> dict:
    out = {}
    for _i, key, _pre, val, _end in _walk(text, fmt, section):
        out.setdefault(key, val)
    return out


def set_values(text: str, fmt: str, section: str, kv: dict) -> tuple:
    """-> (новий текст, {ключ: старе значення} для змінених). Лише ключі, що вже є; перший такий рядок."""
    lines = text.split("\n")
    old, seen = {}, set()
    for i, key, pre, val, end in list(_walk(text, fmt, section)):
        if key not in kv or key in seen:
            continue
        seen.add(key)
        if val == kv[key]:
            continue
        cr = "\r" if lines[i].endswith("\r") else ""
        lines[i] = pre + kv[key] + end + cr
        old[key] = val
    return "\n".join(lines), old


# ───────────────────────── файли ─────────────────────────
def read(path: str) -> tuple:
    """-> (текст, кодування). UTF-16 з BOM буває в ini ігор на Unreal; решта — UTF-8 (з BOM чи без)."""
    if os.path.getsize(path) > MAX_BYTES:
        raise ValueError(tr("gp.too_big", path=path))
    with open(path, "rb") as f:
        raw = f.read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return raw[3:].decode("utf-8"), "utf-8-sig"
    return raw.decode("utf-8"), "utf-8"


def safe_path(path: str, gid: str) -> bool:
    """Файл саме цієї гри: точна назва, абсолютний шлях, не посилання й без посилань на шляху, не системна папка."""
    p = PRESETS.get(gid)
    if not p or not isinstance(path, str) or not (ntpath.isabs(path) or os.path.isabs(path)):
        return False
    if ntpath.basename(path.replace("/", "\\")).lower() != p["file"].lower():
        return False
    if SF.system_target(path) or SF.is_reparse(path) or E._has_link(os.path.dirname(path)):
        return False
    return True


def _same_dir(d: str, real: str) -> bool:
    return not E._has_link(d) and os.path.normcase(os.path.realpath(d)) == real


def write(path: str, text: str, enc: str) -> None:
    """7.7 (аудит): OptimaX пише як адміністратор у папку, куди може писати й звичайна програма (%APPDATA%,
    userdata Steam). Між перевіркою safe_path і записом папку могли підмінити посиланням (junction) — тоді файл гри
    з чужим вмістом опинився б у Program Files. Тож шлях перевіряємо ще раз до створення тимчасового файлу і після,
    перед самою заміною; не той — тимчасовий файл прибираємо й нічого не замінюємо."""
    d = os.path.dirname(path)
    real = os.path.normcase(os.path.realpath(d))
    tmp = path + ".optimax-tmp"
    if not _same_dir(d, real) or SF.is_reparse(path):
        raise RuntimeError(tr("gp.bad_path", path=path))
    with SF.remove_then_create(tmp, "wb") as f:  # чужий .tmp чи посилання на його місці не дописуємо
        f.write(text.encode(enc))
    if not _same_dir(d, real) or SF.is_reparse(path) or SF.is_reparse(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise RuntimeError(tr("gp.bad_path", path=path))
    os.replace(tmp, path)


def _steam_dir() -> str:
    v = E.reg_get(r"HKCU\Software\Valve\Steam", "SteamPath")
    path = str(v[1]).replace("/", "\\") if v and isinstance(v[1], str) else ""
    return path if ntpath.isabs(path) else ""


def files(gid: str) -> list:
    """Файли налаштувань гри на цьому ПК (CS2 — для кожного акаунта Steam)."""
    if not E.IS_WIN:
        return []
    if gid == "cs2":
        steam = _steam_dir()
        # 7.7 (аудит): шлях Steam — з HKCU (дані користувача): *, ?, [ у ньому не мають ставати шаблоном
        found = glob.glob(os.path.join(glob.escape(steam), "userdata", "*", "730", "local", "cfg",
                                       "cs2_video.txt")) if steam else []
        found = [f for f in found if re.fullmatch(r"\d{1,12}", ntpath.basename(f.split("\\730\\")[0]))]
    elif gid == "minecraft":
        found = [os.path.join(os.environ.get("APPDATA") or "", ".minecraft", "options.txt")]
    elif gid == "fortnite":
        found = [os.path.join(os.environ.get("LOCALAPPDATA") or "", "FortniteGame", "Saved", "Config",
                              "WindowsClient", "GameUserSettings.ini")]
    else:
        found = []
    return sorted(f for f in found if os.path.isfile(f) and safe_path(f, gid))[:8]


def running(gid: str) -> bool:
    names = {n.lower() for n in PRESETS[gid]["exes"]}
    return any(str(n).lower() in names for _pid, n in E.processes())


def pending(gid: str, paths=None) -> int:
    """Скільки параметрів пресета ще не стоїть у файлах гри (0 — пресет уже діє чи файлів немає)."""
    p = PRESETS[gid]
    n = 0
    for path in files(gid) if paths is None else paths:
        try:
            text, _enc = read(path)
        except (OSError, ValueError):
            continue
        cur = get_values(text, p["fmt"], p["section"])
        # як і apply_file: значення, яке не пройшло б перевірку запису відкату, не змінюється — і не рахується,
        # інакше кнопка «Застосувати» не зникала б ніколи (аудит 7.7)
        n += sum(1 for k, v in p["keys"].items() if k in cur and cur[k] != v and VAL_RE.match(cur[k]))
    return n


def available() -> list:
    """Ігри з пресетом, знайдені на цьому ПК -> [(gid, файли)]."""
    return [(gid, fs) for gid in ORDER for fs in [files(gid)] if fs]


# ───────────────────────── застосування й відкат ─────────────────────────
def apply_file(path: str, gid: str, ctx) -> None:
    """Один файл: запис відкату (старі значення змінюваних ключів) — до запису файлу."""
    p = PRESETS[gid]
    if not safe_path(path, gid):
        raise RuntimeError(tr("gp.bad_path", path=path))
    text, enc = read(path)
    cur = get_values(text, p["fmt"], p["section"])
    # старе значення, яке не пройшло б перевірку запису відкату (лапки, пробіли), не чіпаємо — його не було б як
    # повернути
    keys = {k: v for k, v in p["keys"].items() if k in cur and VAL_RE.match(cur[k])}
    new, old = set_values(text, p["fmt"], p["section"], keys)
    if not old:
        ctx.log(tr("gp.already", path=path))
        return
    rec = {"t": "gcfg", "g": gid, "p": path, "kv": old}
    ctx.undo.append(rec)
    write(path, new, enc)
    ctx.log(tr("gp.done", n=len(old), path=path))


def preset_tweak(gid: str, paths=None) -> E.Tweak:
    def fn(ctx):
        if E.DRY_RUN:
            ctx.log(f"  [dry-run] {gid}: {len(PRESETS[gid]['keys'])} settings")
            return
        if running(gid):
            ctx.log(tr("gp.running", game=tr(f"gp.g.{gid}")))
            ctx.fail(gid)
            return
        todo = files(gid) if paths is None else paths
        if not todo:
            ctx.log(tr("gp.no_file", game=tr(f"gp.g.{gid}")))
            ctx.fail(gid)
            return
        for path in todo:
            apply_file(path, gid, ctx)
    t = E.Tweak(PREFIX + gid, "game", [E.F(fn)], custom=True)
    t._title = tr("gp.title", game=tr(f"gp.g.{gid}"))
    return t


def valid_rec(rec: dict) -> bool:
    """Запис відкату «gcfg» з журналу: відома гра, шлях до її файлу, ключі з її білого списку, безпечні значення."""
    gid, path, kv = rec.get("g"), rec.get("p"), rec.get("kv")
    if gid not in PRESETS or not isinstance(path, str) or not isinstance(kv, dict) or not kv:
        return False
    if ntpath.basename(path.replace("/", "\\")).lower() != PRESETS[gid]["file"].lower():
        return False
    return all(isinstance(k, str) and k in PRESETS[gid]["keys"] and isinstance(v, str) and VAL_RE.match(v)
               for k, v in kv.items())


def restore(rec: dict, log) -> None:
    """Відкат: повернути старі значення лише змінених ключів. Файлу вже немає (гру видалили) — повертати нічого."""
    gid, path = rec["g"], rec["p"]
    if not os.path.exists(path):
        log(tr("gp.gone", path=path))
        return
    if E.DRY_RUN:
        log(f"  [dry-run] restore {path}")
        return
    if running(gid):  # гра на виході запише свої значення поверх — запис лишається в журналі
        raise RuntimeError(tr("gp.running", game=tr(f"gp.g.{gid}")))
    if not safe_path(path, gid):
        raise RuntimeError(tr("gp.bad_path", path=path))
    p = PRESETS[gid]
    text, enc = read(path)
    new, _changed = set_values(text, p["fmt"], p["section"], rec["kv"])
    if new != text:
        write(path, new, enc)
