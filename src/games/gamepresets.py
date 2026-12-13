r"""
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

7.8: не лише три гри.
• Будь-яка гра на Unreal Engine 4/5 з бібліотеки: рушій видно з папки установки (<Проєкт>\Binaries\Win64 поруч з
  Engine\ або *.pak у <Проєкт>\Content\Paks), файл — %LOCALAPPDATA%\<назва>\Saved\Config\<платформа>\
  GameUserSettings.ini, секція [ScalabilityGroups]. Значення sg.* — цілі 0..4 (Low, Medium, High, Epic, Cinematic);
  інше (нецілі, від'ємні, «авто») не чіпаємо. Значення лише знижуємо — гра, де вже стоїть нижче, не стає важчою.
  Fortnite має свій пресет — загальний Unreal його не дублює.
• Deadlock (Source 2): video.txt у Steam\userdata\<акаунт>\1422450\local\cfg або в папці гри
  game\citadel\cfg — найсвіжіший.
• Упор на гру: «Більше FPS» (як у 7.7), «Баланс» (лише найдорожче з найменшою втратою вигляду: тіні, ефекти й
  постобробка, освітлення й відображення; текстури — лише коли відеопам'яті мало), «Якість» (нічого не змінює).
• Ліміт FPS трохи нижче частоти монітора (частота − 3, не менше 30) — окремо, за замовчуванням вимкнено; лише якщо
  в грі є такий параметр (Unreal: FrameRateLimit).
Unity свідомо не підтримується: її ігри зберігають налаштування в реєстрі під своїми назвами (PlayerPrefs) — білого
списку, однакового для всіх ігор, немає.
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
    }, balance={  # 7.8: «Баланс» — «<=N»: знизити до N, якщо вище; нижче — лишити
        "setting.videocfg_shadow_quality": "<=1",
        "setting.videocfg_particle_detail": "<=1",
        "setting.videocfg_ao_detail": "<=1",
    }, tex={"setting.videocfg_texture_detail": "<=1"}),
    # 7.8: Deadlock (Source 2): video.txt — KeyValues, як у CS2. Лише параметри, назви яких підтверджено у справжніх
    # файлах гри; якість тіней там — кілька службових параметрів без однієї шкали, тож її не чіпаємо, як і
    # роздільність, масштаб рендера й згладжування
    "deadlock": dict(fmt="vkv", section="", file="video.txt", exes=("deadlock.exe", "project8.exe"), keys={
        "setting.r_citadel_ssao_quality": "0",
        "setting.r_citadel_distancefield_ao_quality": "0",
        "setting.r_citadel_distancefield_reflections": "false",
        "setting.r_citadel_distancefield_shadows": "false",
        "setting.r_screen_space_shadows": "false",
        "setting.r_effects_bloom": "false",
        "setting.r_post_bloom": "false",
        "setting.r_depth_of_field": "false",
        "setting.r_arealights": "false",
        "setting.r_particle_depth_feathering": "false",
        "setting.r_citadel_half_res_noisy_effects": "true",
    }, balance={
        "setting.r_citadel_distancefield_ao_quality": "<=0",
        "setting.r_citadel_distancefield_reflections": "false",
        "setting.r_screen_space_shadows": "false",
        "setting.r_depth_of_field": "false",
        "setting.r_citadel_half_res_noisy_effects": "true",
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
    }, balance={  # «Чудово» (Fabulous, 2) — дорога постобробка; частинки: 0 — усі, 2 — мінімум (більше — легше)
        "graphicsMode": "<=1",
        "particles": ">=1",
        "entityShadows": "false",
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
                     }, balance=dict.fromkeys(("sg.ShadowQuality", "sg.PostProcessQuality", "sg.EffectsQuality",
                                               "sg.GlobalIlluminationQuality", "sg.ReflectionQuality"), "<=1"),
                     tex={"sg.TextureQuality": "<=1"}, range=(0, 4),
                     fpslimit=("/Script/FortniteGame.FortGameUserSettings", "FrameRateLimit")),
}
ORDER = ("cs2", "deadlock", "fortnite", "minecraft")
# 7.8: загальний пресет для ігор на Unreal Engine 4/5 (gid «ue.<Проєкт>»). «Більше FPS» — як у Fortnite, але лише
# знижуючи; дальність — не нижче 1: на 0 об'єкти зникають просто перед гравцем
UNREAL = dict(fmt="ini", section="ScalabilityGroups", file="GameUserSettings.ini", exes=(), keys={
    "sg.ViewDistanceQuality": "<=1",
    "sg.AntiAliasingQuality": "<=0",
    "sg.ShadowQuality": "<=0",
    "sg.GlobalIlluminationQuality": "<=0",
    "sg.ReflectionQuality": "<=0",
    "sg.PostProcessQuality": "<=0",
    "sg.TextureQuality": "<=0",
    "sg.EffectsQuality": "<=0",
    "sg.FoliageQuality": "<=0",
    "sg.ShadingQuality": "<=0",
}, balance=dict(PRESETS["fortnite"]["balance"]), tex={"sg.TextureQuality": "<=1"}, range=(0, 4),
    fpslimit=("/Script/Engine.GameUserSettings", "FrameRateLimit"))
MODES = ("fps", "balance", "quality")
LOW_VRAM_MB = 4096  # «Баланс» знижує текстури лише нижче цього — орієнтир, а не замір
FPS_MARGIN, FPS_MIN = 3, 30
UE_GID = re.compile(r"^ue\.[A-Za-z0-9_\-]{1,64}$")
UE_PROJ = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
UE_NAME = re.compile(r"^[A-Za-z0-9_\-][A-Za-z0-9 _.\-]{0,63}$")
UE_ACCT = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")
UE_PLATS = ("Windows", "WindowsNoEditor", "WindowsClient")
EXE_RE = re.compile(r"^[a-z0-9 _.\-]{1,64}\.exe$")
SPECIAL_PROJECTS = {"fortnitegame"}  # свій пресет — загальний Unreal їх не бере
DEADLOCK_APPID = "1422450"
_UE: dict = {}  # gid -> {"name", "exes"}: ігри на Unreal, знайдені available()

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


# ───────────────────────── 7.8: що саме змінити (упор, ліміт FPS) ─────────────────────────
def preset(gid: str):
    """Пресет гри: спеціальний (PRESETS) чи загальний Unreal для «ue.<Проєкт>»; None — невідома гра."""
    if not isinstance(gid, str):
        return None
    return PRESETS.get(gid) or (UNREAL if UE_GID.match(gid) else None)


def section_of(p: dict, key: str) -> str:
    lim = p.get("fpslimit")
    return lim[0] if lim and key == lim[1] else p["section"]


def allowed_keys(p: dict) -> set:
    """Білий список ключів пресета — для запису відкату: усі упори, текстури й ліміт FPS."""
    keys = set(p["keys"]) | set(p.get("balance") or ()) | set(p.get("tex") or ())
    if p.get("fpslimit"):
        keys.add(p["fpslimit"][1])
    return keys


def fps_cap(hz) -> int:
    """Ліміт FPS для монітора з частотою hz: на 3 кадри нижче (не менше 30); 0 — частота невідома."""
    try:
        hz = int(hz or 0)
    except (TypeError, ValueError):
        return 0
    return max(FPS_MIN, hz - FPS_MARGIN) if 0 < hz <= 1000 else 0


def _int(v: str):
    return int(v) if re.fullmatch(r"-?\d{1,4}", v or "") else None


def target(spec: str, cur: str, rng=None):
    """Нове значення ключа: «<=N» — знизити до N (вище не піднімаємо), «>=N» — підняти до N (для параметрів, де
    більше = легше), інше — саме це значення. None — не чіпати (не ціле чи поза межами rng)."""
    if spec[:2] in ("<=", ">="):
        n, c = int(spec[2:]), _int(cur)
        if c is None or (rng and not rng[0] <= c <= rng[1]):
            return None
        return str(min(c, n) if spec[:2] == "<=" else max(c, n))
    return spec


def plan(text: str, p: dict, mode: str = "fps", low_vram: bool = False, cap: int = 0) -> dict:
    """-> {ключ: нове значення} лише для ключів, що є у файлі й справді зміняться. Старе значення, яке не пройшло б
    перевірку запису відкату (лапки, пробіли), не чіпаємо — його не було б як повернути."""
    specs = dict(p["keys"]) if mode == "fps" else dict(p.get("balance") or {}) if mode == "balance" else {}
    if mode == "balance" and low_vram:  # текстури — лише коли відеопам'яті мало: інакше вони майже не важать для FPS
        specs.update(p.get("tex") or {})
    vals = {}
    for sec in {p["section"]} | ({p["fpslimit"][0]} if p.get("fpslimit") else set()):
        vals[sec] = get_values(text, p["fmt"], sec)
    out = {}
    for k, spec in specs.items():
        cur = vals[p["section"]].get(k)
        if cur is None or not VAL_RE.match(cur):
            continue
        new = target(spec, cur, p.get("range"))
        if new is not None and new != cur:
            out[k] = new
    lim = p.get("fpslimit")
    if cap and lim:
        cur = vals[lim[0]].get(lim[1])
        try:
            f = float(cur) if cur is not None and VAL_RE.match(cur) else -1.0
        except ValueError:
            f = -1.0
        # 0 — без ліміту; нижчий ліміт, який гравець поставив сам, лишаємо — він і так суворіший
        if f == 0 or f > cap and f <= 1000:
            out[lim[1]] = f"{cap:.6f}"  # як пише сам Unreal
    return out


def apply_kv(text: str, p: dict, kv: dict) -> tuple:
    """set_values для кількох секцій (ліміт FPS — в іншій секції, ніж якість). -> (текст, {ключ: старе})."""
    old = {}
    by_sec: dict = {}
    for k, v in kv.items():
        by_sec.setdefault(section_of(p, k), {})[k] = v
    for sec, part in by_sec.items():
        text, o = set_values(text, p["fmt"], sec, part)
        old.update(o)
    return text, old


def has_fps_key(gid: str, paths) -> bool:
    """Чи є в грі параметр ліміту FPS (без нього пункт не показуємо)."""
    p = preset(gid)
    lim = p and p.get("fpslimit")
    if not lim:
        return False
    for path in paths or ():
        try:
            if lim[1] in get_values(read(path)[0], p["fmt"], lim[0]):
                return True
        except (OSError, ValueError):
            continue
    return False


def vram_mb(hw: dict = None, probe: dict = None) -> int:
    """Відеопам'ять карти, на якій грають (МБ; 0 — невідомо): DXGI з кешу gpuinfo.probe (без нового запуску
    перевірки), інакше — hardware (hw["gpus"])."""
    import gpuselect as GS
    if probe is None:
        import features as F
        probe = F.CFG["gpu_probe"]
    a = GS.high_performance(GS.adapters(probe)) if isinstance(probe, dict) and probe.get("dxgi") else {}
    mb = a.get("vram_mb") if isinstance(a, dict) else 0
    if isinstance(mb, (int, float)) and mb > 0:
        return int(mb)
    gpus = [g for g in (hw or {}).get("gpus") or [] if isinstance(g, (list, tuple)) and len(g) >= 2
            and isinstance(g[1], (int, float))]
    return int(max([g[1] for g in gpus] or [0]) * 1024)


def low_vram(hw: dict = None, probe: dict = None) -> bool:
    """Мало відеопам'яті (< 4 ГБ). Невідомо — вважаємо, що вистачає: без даних текстури не чіпаємо."""
    mb = vram_mb(hw, probe)
    return 0 < mb < LOW_VRAM_MB


def choice(gid: str) -> tuple:
    """Збережений вибір для гри -> (упор, ліміт FPS). settings.json — дані: лише відомі значення."""
    import library as LB
    raw = LB.setting("gpresets")
    c = raw.get(gid) if isinstance(raw, dict) else None
    c = c if isinstance(c, dict) else {}
    return (c["m"] if c.get("m") in MODES else "fps"), c.get("cap") is True


def set_choice(gid: str, mode: str = None, cap: bool = None) -> None:
    import library as LB
    if not preset(gid):
        return
    raw = LB.setting("gpresets")
    data = {k: v for k, v in raw.items() if preset(k) and isinstance(v, dict)} if isinstance(raw, dict) else {}
    cur = dict(data.get(gid) or {})
    if mode in MODES:
        cur["m"] = mode
    if isinstance(cap, bool):
        cur["cap"] = cap
    data[gid] = cur
    LB.set_setting("gpresets", dict(list(data.items())[-200:]))


def game_name(gid: str) -> str:
    if gid == "deadlock":
        return tr("v78p.g.deadlock")
    if gid in PRESETS:
        return tr(f"gp.g.{gid}")
    return str((_UE.get(gid) or {}).get("name") or gid[3:])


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


def _parts(path: str) -> list:
    return [x for x in re.split(r"[\\/]+", path) if x]


def deadlock_tail(path: str) -> bool:
    r"""video.txt саме Deadlock: …\userdata\<акаунт>\1422450\local\cfg або …\game\citadel\cfg."""
    pp = [x.lower() for x in _parts(path)]
    if pp[-4:] == ["game", "citadel", "cfg", "video.txt"]:
        return True
    return (len(pp) >= 7 and pp[-4:] == [DEADLOCK_APPID, "local", "cfg", "video.txt"] and pp[-6] == "userdata"
            and re.fullmatch(r"\d{1,12}", pp[-5]) is not None)


def ue_location_ok(path: str, local: str = None) -> bool:
    r"""7.8: файл Unreal лежить саме в %LOCALAPPDATA% цього користувача: <назва>\Saved\Config\<платформа>\ чи
    <назва>\Saved\Config\<акаунт>\Windows\, з точною назвою. %LOCALAPPDATA% — змінна середовища (дані), тож ні
    «..», ні інша папка не проходять."""
    local = os.environ.get("LOCALAPPDATA") or "" if local is None else local
    if not local or not os.path.isabs(local) or not os.path.isabs(path):
        return False
    try:
        rel = os.path.relpath(os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(local)))
    except ValueError:  # інший диск
        return False
    pp = _parts(rel)
    low = [x.lower() for x in pp]
    if len(pp) not in (5, 6) or ".." in pp or low[-1] != UNREAL["file"].lower() or low[1:3] != ["saved", "config"]:
        return False
    name = pp[0]
    if not UE_NAME.match(name) or name.endswith((".", " ")):
        return False
    if len(pp) == 5:
        return low[3] in {x.lower() for x in UE_PLATS}
    return UE_ACCT.match(pp[3]) is not None and low[4] == "windows"


def safe_path(path: str, gid: str) -> bool:
    """Файл саме цієї гри: точна назва, абсолютний шлях, не посилання й без посилань на шляху, не системна папка."""
    p = preset(gid)
    if not p or not isinstance(path, str) or not (ntpath.isabs(path) or os.path.isabs(path)):
        return False
    if ntpath.basename(path.replace("/", "\\")).lower() != p["file"].lower():
        return False
    if gid == "deadlock" and not deadlock_tail(path):  # 7.8: «video.txt» — надто загальна назва
        return False
    if p is UNREAL and not ue_location_ok(path):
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
    if _read_only(path):
        # 7.8 (аудит): гравці блокують файл «лише для читання», щоб гра не перезаписувала свої налаштування. Атрибут
        # не знімаємо (це їхній вибір), а кажемо прямо; раніше os.replace падав «Відмовлено в доступі», а поруч
        # лишався GameUserSettings.ini.optimax-tmp
        raise RuntimeError(tr("v78p.readonly", path=path))
    with SF.remove_then_create(tmp, "wb") as f:  # чужий .tmp чи посилання на його місці не дописуємо
        f.write(text.encode(enc))
    if not _same_dir(d, real) or SF.is_reparse(path) or SF.is_reparse(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise RuntimeError(tr("gp.bad_path", path=path))
    try:
        os.replace(tmp, path)
    except OSError:  # 7.8 (аудит): не замінили — тимчасового файлу в папці гри не лишаємо
        try:
            os.remove(tmp)
        except OSError:
            pass  # головна помилка — заміна файлу: її й піднімаємо далі
        raise


def _read_only(path: str) -> bool:
    """Файл має атрибут «лише для читання» (Windows) чи без права запису (інші ОС)."""
    try:
        st = os.stat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", None)
    if attrs is not None:
        return bool(attrs & 0x1)  # FILE_ATTRIBUTE_READONLY
    return not (st.st_mode & 0o222)


def _steam_dir() -> str:
    v = E.reg_get(r"HKCU\Software\Valve\Steam", "SteamPath")
    path = str(v[1]).replace("/", "\\") if v and isinstance(v[1], str) else ""
    return path if ntpath.isabs(path) else ""


def freshest(paths) -> list:
    """[найсвіжіший файл] (за часом зміни) або []: гра пише налаштування саме туди, де грали останнім."""
    best, ts = None, -1.0
    for f in paths:
        try:
            m = os.path.getmtime(f)
        except OSError:
            continue
        if m > ts:
            best, ts = f, m
    return [best] if best else []


def deadlock_files(steam: str, game_dirs=()) -> list:
    """Кандидати video.txt Deadlock: акаунти Steam (userdata) і папка гри з бібліотеки."""
    found = []
    if steam:
        # шлях Steam — з HKCU (дані): *, ?, [ у ньому не мають ставати шаблоном
        found = glob.glob(os.path.join(glob.escape(steam), "userdata", "*", DEADLOCK_APPID, "local", "cfg",
                                       "video.txt"))
    for d in game_dirs:
        if isinstance(d, str) and os.path.isabs(d):
            found.append(os.path.join(d, "game", "citadel", "cfg", "video.txt"))
    return [f for f in found if deadlock_tail(f) and os.path.isfile(f) and safe_path(f, "deadlock")]


def _plain_dir(base: str, *parts) -> str:
    r"""base\parts… — папка без посилань на жодному кроці від base (посилання в папках ігор не розкриваємо); "" —
    ні."""
    p = base
    for x in parts:
        p = os.path.join(p, x)
        if SF.is_reparse(p) or not os.path.isdir(p):
            return ""
    return p


def _listdir(path: str, limit: int = 300) -> list:
    try:
        return sorted(os.listdir(path))[:limit]
    except OSError:
        return []


def exe_stem(exe: str) -> str:
    """«FactoryGame-Win64-Shipping.exe» -> «factorygame»."""
    n = ntpath.basename(str(exe)).lower()
    n = n[:-4] if n.endswith(".exe") else n
    for suf in ("-win64-shipping", "-wingdk-shipping", "-win64-test"):
        if n.endswith(suf):
            return n[:-len(suf)]
    return n


def unreal_project(game_dir: str, exes=()) -> str:
    r"""7.8: ім'я проєкту Unreal Engine з папки установки ("" — не Unreal). Проєкт — папка з Binaries\Win64 поруч з
    Engine\ або з *.pak у Content\Paks; сама Engine — рушій, а не проєкт. Кілька — той, чий exe у грі."""
    if not isinstance(game_dir, str) or not os.path.isdir(game_dir) or SF.is_reparse(game_dir):
        return ""
    names = _listdir(game_dir)
    engine = any(n.lower() == "engine" and _plain_dir(game_dir, n) for n in names)
    found = []
    for n in names:
        if n.lower() == "engine" or not UE_PROJ.match(n):
            continue
        if engine and _plain_dir(game_dir, n, "Binaries", "Win64"):
            found.append(n)
            continue
        paks = _plain_dir(game_dir, n, "Content", "Paks")
        if paks and any(x.lower().endswith(".pak") for x in _listdir(paks, 500)):
            found.append(n)
    stems = {exe_stem(x) for x in exes or ()}
    return next((n for n in found if n.lower() in stems), found[0] if found else "")


def unreal_names(project: str, game_dir: str, exes=()) -> list:
    """Можливі назви папки в %LOCALAPPDATA%: проєкт, папка установки, exe без -Win64-Shipping (без повторів)."""
    out, seen = [], set()
    for n in [project, ntpath.basename(str(game_dir).replace("/", "\\").rstrip("\\"))] + [exe_stem(x) for x in exes]:
        if isinstance(n, str) and UE_NAME.match(n) and not n.endswith((".", " ")) and n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return out


def unreal_files(local: str, names) -> list:
    """GameUserSettings.ini цих назв у %LOCALAPPDATA% (Windows, WindowsNoEditor, WindowsClient і варіант з папкою
    акаунта, як у VALORANT), де є хоч один ключ пресета. Найсвіжіший — гра пише туди, де грали останнім."""
    if not local or not os.path.isabs(local):
        return []
    out = []
    plats = {x.lower() for x in UE_PLATS}
    for n in names:
        cfg = _plain_dir(local, n, "Saved", "Config")
        if not cfg:
            continue
        for d in _listdir(cfg, 64):
            if d.lower() in plats:
                out.append(os.path.join(cfg, d, UNREAL["file"]))
            elif UE_ACCT.match(d) and _plain_dir(cfg, d):
                out += [os.path.join(cfg, d, w, UNREAL["file"]) for w in _listdir(os.path.join(cfg, d), 16)
                        if w.lower() == "windows"]
    good = []
    for f in out:
        if not (os.path.isfile(f) and ue_location_ok(f, local) and not SF.is_reparse(f)
                and not E._has_link(os.path.dirname(f))):
            continue
        try:
            vals = get_values(read(f)[0], "ini", UNREAL["section"])
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if any(k in vals for k in UNREAL["keys"]):
            good.append(f)
    return freshest(good)


def _special_exes() -> set:
    return {x.lower() for p in PRESETS.values() for x in p["exes"]}


def unreal_games(games: list, local: str) -> list:
    """Ігри бібліотеки на Unreal -> [(gid, файли, назва, exe)]. Fortnite (і будь-що зі своїм пресетом) — пропускаємо:
    спеціальний пресет має перевагу."""
    out, seen = [], set()
    special = _special_exes()
    for g in games or []:
        if not isinstance(g, dict) or not isinstance(g.get("dir"), str):
            continue
        exes = [x for x in g.get("exes") or [] if isinstance(x, str) and EXE_RE.match(x)][:8]
        if special & set(exes):
            continue
        proj = unreal_project(g["dir"], exes)
        if not proj or proj.lower() in SPECIAL_PROJECTS or ("ue." + proj).lower() in seen:
            continue
        fs = unreal_files(local, unreal_names(proj, g["dir"], exes))
        if fs:
            seen.add(("ue." + proj).lower())
            out.append(("ue." + proj, fs, str(g.get("name") or proj)[:80], exes))
    return out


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
    elif gid == "deadlock":
        import library as LB
        dirs = [g.get("dir") for g in LB.games() if str(g.get("appid") or "") == DEADLOCK_APPID]
        return freshest(deadlock_files(_steam_dir(), dirs))
    elif gid == "minecraft":
        found = [os.path.join(os.environ.get("APPDATA") or "", ".minecraft", "options.txt")]
    elif gid == "fortnite":
        found = [os.path.join(os.environ.get("LOCALAPPDATA") or "", "FortniteGame", "Saved", "Config",
                              "WindowsClient", "GameUserSettings.ini")]
    elif UE_GID.match(gid) and gid in _UE:
        found = list(_UE[gid].get("files") or [])
    else:
        found = []
    return sorted(f for f in found if os.path.isfile(f) and safe_path(f, gid))[:8]


def exes_of(gid: str) -> tuple:
    p = PRESETS.get(gid)
    return tuple(p["exes"]) if p else tuple((_UE.get(gid) or {}).get("exes") or ())


def running(gid: str, exes=None) -> bool:
    names = {n.lower() for n in (exes_of(gid) if exes is None else exes)}
    return bool(names) and any(str(n).lower() in names for _pid, n in E.processes())


def pending(gid: str, paths=None, mode: str = "fps", low_vram: bool = False, cap: int = 0) -> int:
    """Скільки параметрів ще зміниться в файлах гри для цього упору (0 — уже так чи файлів немає)."""
    p = preset(gid)
    n = 0
    for path in files(gid) if paths is None else paths:
        try:
            text, _enc = read(path)
        except (OSError, ValueError):
            continue
        # як і apply_file: значення, яке не пройшло б перевірку запису відкату, не змінюється — і не рахується,
        # інакше кнопка «Застосувати» не зникала б ніколи (аудит 7.7)
        n += len(plan(text, p, mode, low_vram, cap))
    return n


def available() -> list:
    """Ігри з пресетом, знайдені на цьому ПК -> [(gid, файли)]. 7.8: і ігри бібліотеки на Unreal Engine."""
    out = [(gid, fs) for gid in ORDER for fs in [files(gid)] if fs]
    if E.IS_WIN:
        import library as LB
        special = {os.path.normcase(f) for _g, fs in out for f in fs}
        for gid, fs, name, exes in unreal_games(LB.games(), os.environ.get("LOCALAPPDATA") or ""):
            fs = [f for f in fs if os.path.normcase(f) not in special]
            if fs:
                _UE[gid] = {"name": name, "exes": exes, "files": fs}
                out.append((gid, fs))
    return out


# ───────────────────────── застосування й відкат ─────────────────────────
def apply_file(path: str, gid: str, ctx, mode: str = "fps", low_vram: bool = False, cap: int = 0) -> None:
    """Один файл: запис відкату (старі значення змінюваних ключів) — до запису файлу."""
    p = preset(gid)
    if not p or not safe_path(path, gid):
        raise RuntimeError(tr("gp.bad_path", path=path))
    text, enc = read(path)
    new, old = apply_kv(text, p, plan(text, p, mode, low_vram, cap))
    if not old:
        ctx.log(tr("gp.already", path=path) if mode == "fps" and not cap else tr("v78p.nothing", path=path))
        return
    if _read_only(path):  # 7.8 (аудит): певна відмова — без запису відкату, який нічого б не повертав
        raise RuntimeError(tr("v78p.readonly", path=path))
    rec = {"t": "gcfg", "g": gid, "p": path, "kv": old}
    if p is UNREAL and exes_of(gid):
        rec["x"] = list(exes_of(gid))  # 7.8: щоб і після перезапуску відкат знав, чи гра запущена
    ctx.undo.append(rec)
    write(path, new, enc)
    ctx.log(tr("gp.done", n=len(old), path=path))


def preset_tweak(gid: str, paths=None, mode: str = "fps", low_vram: bool = False, cap: int = 0) -> E.Tweak:
    name = game_name(gid)

    def fn(ctx):
        if E.DRY_RUN:
            ctx.log(f"  [dry-run] {gid}: {mode}, cap={cap}")
            return
        if running(gid):
            ctx.log(tr("gp.running", game=name))
            ctx.fail(gid)
            return
        todo = files(gid) if paths is None else paths
        if not todo:
            ctx.log(tr("gp.no_file", game=name))
            ctx.fail(gid)
            return
        for path in todo:
            apply_file(path, gid, ctx, mode, low_vram, cap)
    t = E.Tweak(PREFIX + gid, "game", [E.F(fn)], custom=True)
    t._title = tr("gp.title", game=name) if mode == "fps" else tr("v78p.title", game=name, mode=tr(f"v78p.m.{mode}"))
    return t


def valid_rec(rec: dict) -> bool:
    """Запис відкату «gcfg» з журналу: відома гра, шлях до її файлу, ключі з її білого списку, безпечні значення."""
    gid, path, kv = rec.get("g"), rec.get("p"), rec.get("kv")
    p = preset(gid)
    if not p or not isinstance(path, str) or not isinstance(kv, dict) or not kv:
        return False
    if ntpath.basename(path.replace("/", "\\")).lower() != p["file"].lower():
        return False
    if gid == "deadlock" and not deadlock_tail(path):
        return False
    x = rec.get("x")
    if x is not None and not (isinstance(x, list) and len(x) <= 8 and all(isinstance(e, str) and EXE_RE.match(e)
                                                                           for e in x)):
        return False
    keys = allowed_keys(p)
    return all(isinstance(k, str) and k in keys and isinstance(v, str) and VAL_RE.match(v) for k, v in kv.items())


def restore(rec: dict, log) -> None:
    """Відкат: повернути старі значення лише змінених ключів. Файлу вже немає (гру видалили) — повертати нічого."""
    gid, path = rec["g"], rec["p"]
    if not os.path.exists(path):
        log(tr("gp.gone", path=path))
        return
    if E.DRY_RUN:
        log(f"  [dry-run] restore {path}")
        return
    # гра на виході запише свої значення поверх — запис лишається в журналі; exe гри на Unreal — із запису (7.8)
    if running(gid) if rec.get("x") is None else running(gid, rec["x"]):
        raise RuntimeError(tr("gp.running", game=game_name(gid)))
    if not safe_path(path, gid):
        raise RuntimeError(tr("gp.bad_path", path=path))
    text, enc = read(path)
    new, _changed = apply_kv(text, preset(gid), rec["kv"])
    if new != text:
        write(path, new, enc)
