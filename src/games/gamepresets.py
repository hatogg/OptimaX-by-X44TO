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
• Call of Duty: Warzone / Modern Warfare 4 / Black Ops 7 / Black Ops 6 (усі через cod.exe): s.1.0.codNN.txt
  (txt0, txt1) у %LOCALAPPDATA%\Activision\Call of Duty\players (і playersBeta), у BO6 — ще Documents\Call of
  Duty\players. Рядки «Ключ@0;…;… = Значення // дозволені значення»; ключ — ім'я з номером копії (VolumetricQuality@0
  і @1). Значення переліків (Very_Low, very low, QUALITY_LOW, Off) лише знижуємо за їхнім порядком і пишемо, лише
  якщо воно є в коментарі самого рядка: інша версія гри могла перейменувати значення.
Unity свідомо не підтримується: її ігри зберігають налаштування в реєстрі під своїми назвами (PlayerPrefs) — білого
списку, однакового для всіх ігор, немає (Rust — виняток: свій текстовий client.cfg).

7.8, «Змагальний» упор — для будь-якого ПК, не лише слабкого: менша затримка й чистіша картинка без втрати деталей.
Вертикальна синхронізація — вимкнено; розмиття в русі, глибина різкості, зерно плівки, хроматична аберація й лінзові
ефекти — вимкнено, де вони є у файлі гри; NVIDIA Reflex — увімкнено там, де OptimaX знає його параметр (CS2, Call of
Duty, Battlefield; лише якщо був вимкнений, «+ Boost» лишається). Тіні, текстури, дальність — як були.
Ключ пресета «Секція|Ключ» — параметр в іншій секції ini, ніж якість (vsync у [/Script/Engine.GameUserSettings]).
Значення «@off» — «вимкнено» у формі самого файлу: False / false / 0.
Нові ігри (лише параметри, назви яких підтверджено у справжніх файлах цих ігор; ключ, якого у файлі немає, не
дописується, тож чужа версія гри просто нічого не отримує):
• Apex Legends — %USERPROFILE%\Saved Games\Respawn\Apex\local\videoconfig.txt (KeyValues, як CS2);
• PUBG і VALORANT — GameUserSettings.ini (Unreal) у %LOCALAPPDATA%\TslGame і \VALORANT (папка акаунта);
• GTA V і GTA V Enhanced — Документи\Rockstar Games\GTA V | GTAV Enhanced\settings.xml («<Ключ value="…" />»);
• Battlefield 2042 / 6 — Документи\Battlefield 2042\settings\PROFSAVE_profile і Battlefield 6\settings\<лаунчер>\
  («GstRender.Ключ значення»);
• Rainbow Six Siege — Документи\My Games\Rainbow Six - Siege\<профіль>\GameSettings.ini; якість з
  [CUSTOM_PRESET_SETTINGS] гра бере лише з пресетом Custom — інакше змінюємо тільки vsync;
• Rust — <гра>\cfg\client.cfg («ключ "значення"»).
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
FORMATS = ("vkv", "ini", "opt", "cod", "xml", "kv")
SEP = "|"  # «Секція|Ключ»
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
    }, comp={  # 7.8: «Змагальний» — Reflex (0 / 1 / 2 = вимк. / увімк. / + Boost) і без vsync, графіка як була
        "setting.mat_vsync": "0",
        "setting.r_low_latency": ">=1",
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
    }, comp={
        "setting.r_depth_of_field": "false",
        "setting.r_effects_bloom": "false",
        "setting.r_post_bloom": "false",
    }),
    # Minecraft Java: %APPDATA%\.minecraft\options.txt («ключ:значення»)
    "minecraft": dict(fmt="opt", section="", file="options.txt", exes=("javaw.exe", "minecraft.exe"), keys={
        "graphicsMode": "0",  # «Швидко»
        "renderDistance": "<=8",  # 7.9 (аудит): лише знижуємо — у кого було 4–6, тому «Більше FPS» додавало чанків
        "simulationDistance": "<=6",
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
    }, comp={"enableVsync": "false", "bobView": "false"}),
    # Fortnite: %LOCALAPPDATA%\FortniteGame\Saved\Config\WindowsClient\GameUserSettings.ini, [ScalabilityGroups]
    # (роздільність рендера sg.ResolutionQuality не чіпаємо — це вибір гравця)
    "fortnite": dict(fmt="ini", section="ScalabilityGroups", file="GameUserSettings.ini",
                     exes=("fortniteclient-win64-shipping.exe", "fortnitelauncher.exe"), keys={
                         "sg.ViewDistanceQuality": "<=1",  # 7.9 (аудит): «Близько» (0) не піднімаємо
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
                     comp={"/Script/FortniteGame.FortGameUserSettings|bUseVSync": "@off",
                           "/Script/FortniteGame.FortGameUserSettings|bMotionBlur": "@off"},
                     fpslimit=("/Script/FortniteGame.FortGameUserSettings", "FrameRateLimit")),
}
# 7.8: Call of Duty (Warzone, MW4, BO7, BO6). Тіні — не нижче Low: на Very_Low зникають тіні гравців за рогом (це
# інформація в грі); RendererWorkerCount, Reflex і роздільність не чіпаємо — доказу приросту немає / вибір гравця
COD_ORDER = {
    "ShadowQuality": ("Very_Low", "Low", "Medium", "High", "Very_High"),
    "ShadowFilteringQuality": ("Low", "Medium", "High"),
    "ParticleQuality": ("very low", "low", "medium", "high"),
    "AmbientLightingQuality": ("Off", "Low", "Medium", "High", "Ultra"),
    "VolumetricQuality": ("QUALITY_LOW", "QUALITY_MEDIUM", "QUALITY_HIGH", "QUALITY_VERYHIGH"),
    "SSRQuality": ("Off", "Low", "Medium", "High"),
    "NvidiaReflex": ("Disabled", "Enabled", "Enabled + Boost"),
}
PRESETS["cod"] = dict(
    fmt="cod", section="", file="s.1.0.cod26.txt",
    file_re=re.compile(r"^s\.1\.[01]\.(bt\.)?cod2[4-9]\.txt[01]?$", re.I),
    exes=("cod.exe",) + tuple(f"cod2{i}-cod.exe" for i in range(4, 10)),
    keys={
        "ShadowQuality@0": "<=Low",
        "ShadowFilteringQuality@0": "<=Low",
        "ParticleQuality@0": "<=very low",
        "AmbientLightingQuality@0": "<=Off",
        "VolumetricQuality@0": "<=QUALITY_LOW",
        "VolumetricQuality@1": "<=QUALITY_LOW",
        "SSRQuality@0": "<=Off",
        "SSRQuality@1": "<=Off",
        "VSync@0": "disabled",
    },
    balance={
        "ShadowQuality@0": "<=Medium",
        "ParticleQuality@0": "<=low",
        "AmbientLightingQuality@0": "<=Off",
        "VolumetricQuality@0": "<=QUALITY_LOW",
        "VolumetricQuality@1": "<=QUALITY_LOW",
        "SSRQuality@0": "<=Off",
        "SSRQuality@1": "<=Off",
    },
    # 7.8: «Змагальний» — лише vsync і Reflex («+ Boost» лишається; значення — лише з коментаря рядка)
    comp={"VSync@0": "disabled", "NvidiaReflex@0": ">=Enabled"},
    # мало відеопам'яті: нижчі текстури (тут більше число = нижча роздільність) і нижча ціль VRAM — менше фризів від
    # підвантаження з пам'яті ПК; у «Більше FPS» — теж
    tex={"TextureQuality@0": ">=2", "VideoMemoryScaleMP@0": "<=0.70"}, tex_modes=("fps", "balance"),
    order=COD_ORDER, range=(0, 3), num_range=(0.0, 2.0),
    fpslimit=("", "MaxFpsInGame@0"), cap_on=("CapFps@0", "true"), cap_int=True, cap_range=(30, 300),
    val=re.compile(r"^[A-Za-z0-9_.\-%+]{1,32}( [A-Za-z0-9_.\-%+]{1,16}){0,3}$"),
)
ORDER = ("cs2", "deadlock", "fortnite", "minecraft", "cod", "apex", "pubg", "valorant", "gta5", "battlefield", "r6",
         "rust")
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
    comp={"/Script/Engine.GameUserSettings|bUseVSync": "@off"}, ue=True,
    fpslimit=("/Script/Engine.GameUserSettings", "FrameRateLimit"))
# 7.8: Unreal-ігри зі сталою папкою в %LOCALAPPDATA% — пресет працює й без Бібліотеки
PRESETS["pubg"] = dict(UNREAL, exes=("tslgame.exe",), ue_name="TslGame")
PRESETS["valorant"] = dict(UNREAL, exes=("valorant.exe", "valorant-win64-shipping.exe"), ue_name="VALORANT")
# Apex Legends (Source): videoconfig.txt. Тіні сонця (csm_enabled) не вимикаємо — тінь гравця за рогом — інформація
PRESETS["apex"] = dict(fmt="vkv", section="", file="videoconfig.txt", exes=("r5apex.exe", "r5apex_dx12.exe"), keys={
    "setting.ssao_enabled": "0",
    "setting.volumetric_lighting": "0",
    "setting.shadow_enable": "0",  # динамічні тіні від прожекторів
    "setting.csm_cascade_res": "<=512",
    "setting.cl_ragdoll_maxcount": "0",
    "setting.mat_antialias_mode": "0",
    "setting.mat_depthfeather_enable": "0",
    "setting.mat_vsync_mode": "0",
}, balance={
    "setting.ssao_enabled": "0",
    "setting.volumetric_lighting": "0",
    "setting.shadow_enable": "0",
}, comp={  # аудит 7.8: лише затримка — об'ємне світло (якість) «Змагальний» не чіпає
    "setting.mat_vsync_mode": "0",
}, range=(0, 4096))
# GTA V і GTA V Enhanced: settings.xml. DoF — «false» у старій версії й «0» в Enhanced («@off» бере форму файлу)
PRESETS["gta5"] = dict(fmt="xml", section="", file="settings.xml",
                       exes=("gta5.exe", "gta5_enhanced.exe", "playgtav.exe"), keys={
                           "ShadowQuality": "<=0",
                           "ReflectionQuality": "<=0",
                           "ReflectionMSAA": "<=0",
                           "SSAO": "<=0",
                           "GrassQuality": "<=0",
                           "ParticleQuality": "<=0",
                           "WaterQuality": "<=0",
                           "PostFX": "<=0",
                           "Tessellation": "<=0",
                           "MSAA": "<=0",
                           "DoF": "@off",
                           "MotionBlurStrength": "0.000000",
                           "VSync": "0",
                       }, balance={
                           "ShadowQuality": "<=1",
                           "ReflectionQuality": "<=1",
                           "GrassQuality": "<=1",
                           "PostFX": "<=1",
                           "MSAA": "<=0",
                           "DoF": "@off",
                           "MotionBlurStrength": "0.000000",
                       }, comp={
                           "VSync": "0",
                           "DoF": "@off",
                           "MotionBlurStrength": "0.000000",
                       }, tex={"TextureQuality": "<=1"}, range=(0, 8))  # 7.9 (аудит): MSAA буває x8
# Battlefield 2042 і 6: PROFSAVE_profile. Назви різних частин серії різні — у файлі є лише свої, решта не пишеться
_BF_POST = {"GstRender.MotionBlurEnabled": "0", "GstRender.MotionBlurWorld": "0.000000",
            "GstRender.MotionBlurWeapon": "0.000000", "GstRender.WeaponDOF": "0", "GstRender.FilmGrain": "0",
            "GstRender.ChromaticAberration": "0", "GstRender.LensDistortion": "0"}
PRESETS["battlefield"] = dict(fmt="kv", section="", file="PROFSAVE_profile", exes=("bf2042.exe", "bf6.exe"), keys=dict({
    "GstRender.AmbientOcclusion": "<=0",
    "GstRender.EffectsQuality": "<=0",
    "GstRender.LightingQuality": "<=0",
    "GstRender.ShadowQuality": "<=0",
    "GstRender.SunShadowQuality": "<=0",
    "GstRender.LocalLightShadowQuality": "<=0",
    "GstRender.PostProcessQuality": "<=0",
    "GstRender.TerrainQuality": "<=0",
    "GstRender.VSyncEnabled": "0",
}, **_BF_POST), balance=dict({
    "GstRender.AmbientOcclusion": "<=1",
    "GstRender.EffectsQuality": "<=1",
    "GstRender.LightingQuality": "<=1",
    "GstRender.ShadowQuality": "<=1",
    "GstRender.SunShadowQuality": "<=1",
    "GstRender.LocalLightShadowQuality": "<=1",
    "GstRender.PostProcessQuality": "<=1",
}, **_BF_POST), comp=dict({
    "GstRender.VSyncEnabled": "0",
    "GstRender.NvidiaReflex": ">=1",  # 2042: 0 / 1 / 2 — вимк. / увімк. / + Boost
    "GstRender.NvidiaLowLatency": ">=1",  # 6: те саме
}, **_BF_POST), range=(0, 5))
# Rainbow Six Siege: GameSettings.ini. Якість — у [CUSTOM_PRESET_SETTINGS], і гра бере її лише з пресетом Custom
_R6Q = "CUSTOM_PRESET_SETTINGS"
PRESETS["r6"] = dict(fmt="ini", section=_R6Q, file="GameSettings.ini",
                     exes=("rainbowsix.exe", "rainbowsix_vulkan.exe", "rainbowsix_be.exe", "rainbowsix_dx11.exe"),
                     keys={"Shadow": "<=0", "Reflection": "<=0", "AO": "<=0", "Shading": "<=0", "MotionBlur": "0",
                           "LensEffects": "0", "DepthOfField": "0", "DISPLAY_SETTINGS|VSync": "0"},
                     balance={"Reflection": "<=0", "AO": "<=0", "MotionBlur": "0", "LensEffects": "0",
                              "DepthOfField": "0"},
                     comp={"MotionBlur": "0", "LensEffects": "0", "DepthOfField": "0", "DISPLAY_SETTINGS|VSync": "0"},
                     needs=("QUALITY_SETTINGS|QualityPresetName", "Custom", _R6Q), range=(0, 4))
# Rust: cfg\client.cfg («ключ "значення"»). Тіні гравців (shadowquality) — не нижче 0; дальність не чіпаємо
PRESETS["rust"] = dict(fmt="kv", section="", file="client.cfg", exes=("rustclient.exe",), keys={
    "effects.ao": "@off",
    "effects.bloom": "@off",
    "effects.lensdirt": "@off",
    "effects.shafts": "@off",
    "effects.motionblur": "@off",
    "graphics.dof": "@off",
    "graphics.contactshadows": "@off",
    "graphics.grassshadows": "@off",
    "graphics.shadowquality": "<=0",
    "graphics.shadowlights": "<=0",
    "water.quality": "<=0",
    "water.reflections": "<=0",
    "graphics.vsync": "0",
}, balance={
    "effects.ao": "@off",
    "effects.motionblur": "@off",
    "graphics.dof": "@off",
    "effects.lensdirt": "@off",
    "graphics.contactshadows": "@off",
    "water.reflections": "<=1",
    "graphics.shadowlights": "<=1",
}, comp={
    "effects.motionblur": "@off",
    "graphics.dof": "@off",
    "effects.lensdirt": "@off",
    "effects.vignet": "@off",
    "graphics.vsync": "0",
}, range=(0, 10))
MODES = ("fps", "balance", "comp", "quality")
LOW_VRAM_MB = 4096  # «Баланс» знижує текстури лише нижче цього — орієнтир, а не замір
FPS_MARGIN, FPS_MIN = 3, 30
UE_GID = re.compile(r"^ue\.[A-Za-z0-9_\-]{1,64}$")
UE_PROJ = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
UE_NAME = re.compile(r"^[A-Za-z0-9_\-][A-Za-z0-9 _.\-]{0,63}$")
UE_ACCT = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")
UE_PLATS = ("Windows", "WindowsNoEditor", "WindowsClient")
EXE_RE = re.compile(r"^[a-z0-9 _.\-]{1,64}\.exe$")
SPECIAL_PROJECTS = {"fortnitegame", "tslgame"}  # свій пресет — загальний Unreal їх не бере
RUST_APPID = "252490"
BF_LAUNCHERS = ("steam", "ea", "origin", "epic")
R6_PROFILE = re.compile(r"^[0-9A-Fa-f][0-9A-Fa-f\-]{7,63}$")
DEADLOCK_APPID = "1422450"
NEW_GAMES = ("apex", "pubg", "valorant", "gta5", "battlefield", "r6", "rust")  # 7.8: назви — lang_v78_modes
_UE: dict = {}  # gid -> {"name", "exes"}: ігри на Unreal, знайдені available()

_VKV = re.compile(r'^(\s*"([^"\r\n]+)"\s+")([^"\r\n]*)(".*)$')
_INI = re.compile(r"^(\s*([^=;#\[\]\s][^=\r\n]*?)\s*=\s*)([^\r\n]*?)(\s*)$")
_OPT = re.compile(r"^(([A-Za-z0-9_.]+):)([^\r\n]*?)(\s*)$")
_SECT = re.compile(r"^\s*\[([^\]\r\n]*)\]\s*$")
# 7.8: Call of Duty — «Ключ@0;123;456 = Значення // коментар»; ключ для пресета — «Ключ@0» (номер копії)
_COD = re.compile(r"^(\s*([A-Za-z0-9_]{1,64})@(\d{1,3})((?:;\d{1,12}){0,4})\s*=\s*)([^\r\n]*?)(\s*(?://[^\r\n]*)?)$")
# 7.8: GTA V — «<Ключ value="…" />»; Battlefield — «GstRender.Ключ значення»; Rust — «ключ "значення"»
_XML = re.compile(r'^(\s*<([A-Za-z0-9_]{1,64})\s+value=")([^"\r\n]*)("\s*/>.*)$')
_KV = re.compile(r'^(\s*([A-Za-z0-9_][A-Za-z0-9_.]{0,79})[ \t]+"?)([^"\r\n]*?)("?[ \t]*)$')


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
        if fmt == "cod":
            m = _COD.match(body)
            if m and not body.lstrip().startswith("//"):
                yield i, f"{m.group(2)}@{m.group(3)}", m.group(1), m.group(5), m.group(6)
            continue
        m = {"vkv": _VKV, "ini": _INI, "opt": _OPT, "xml": _XML, "kv": _KV}[fmt].match(body)
        if m:
            yield i, m.group(2).strip(), m.group(1), m.group(3), m.group(4)


def cod_comments(text: str) -> dict:
    """7.8: Call of Duty — {ключ: коментар рядка} (там гра перелічує дозволені значення)."""
    return {key: end.strip()[2:].strip() for _i, key, _p, _v, end in _walk(text, "cod", "") if end.strip()}


def _listed(value: str, comment: str) -> bool:
    """Значення є серед дозволених у коментарі рядка (окремим словом чи фразою, з урахуванням регістру)."""
    if not comment:
        return False
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(value) + r"(?![A-Za-z0-9_])", comment) is not None


def val_re(p: dict):
    return p.get("val") or VAL_RE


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


def split_key(p: dict, key: str) -> tuple:
    """Ключ пресета -> (секція, ключ у файлі). «Секція|Ключ» — параметр в іншій секції (7.8); ліміт FPS — у своїй."""
    if SEP in key:
        sec, real = key.split(SEP, 1)
        return sec, real
    lim = p.get("fpslimit")
    return (lim[0] if lim and key == lim[1] else p["section"]), key


def section_of(p: dict, key: str) -> str:
    return split_key(p, key)[0]


def is_ue(p) -> bool:
    return bool(p) and bool(p.get("ue"))


def allowed_keys(p: dict) -> set:
    """Білий список ключів пресета — для запису відкату: усі упори, текстури й ліміт FPS."""
    keys = set(p["keys"]) | set(p.get("balance") or ()) | set(p.get("tex") or ()) | set(p.get("comp") or ())
    if p.get("fpslimit"):
        keys.add(p["fpslimit"][1])
    if p.get("cap_on"):
        keys.add(p["cap_on"][0])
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
    більше = легше), «@off» — «вимкнено» у формі файлу (False / false / FALSE / 0), інше — саме це значення. None — не
    чіпати (не ціле чи поза межами rng)."""
    if spec == "@off":
        low = (cur or "").lower()
        if low in ("true", "false"):
            return "FALSE" if cur.isupper() else "False" if cur[:1].isupper() else "false"
        return "0" if _int(cur) is not None and 0 <= _int(cur) <= 1 else None
    if spec[:2] in ("<=", ">="):
        n, c = int(spec[2:]), _int(cur)
        if c is None or (rng and not rng[0] <= c <= rng[1]):
            return None
        return str(min(c, n) if spec[:2] == "<=" else max(c, n))
    return spec


def plan(text: str, p: dict, mode: str = "fps", low_vram: bool = False, cap: int = 0) -> dict:
    """-> {ключ: нове значення} лише для ключів, що є у файлі й справді зміняться. Старе значення, яке не пройшло б
    перевірку запису відкату (лапки, пробіли), не чіпаємо — його не було б як повернути."""
    specs = {"fps": p["keys"], "balance": p.get("balance"), "comp": p.get("comp")}.get(mode) or {}
    specs = dict(specs)
    # текстури — лише коли відеопам'яті мало: інакше вони майже не важать для FPS (7.8: Call of Duty — і в «Більше FPS»)
    if low_vram and mode in p.get("tex_modes", ("balance",)):
        specs.update(p.get("tex") or {})
    need = p.get("needs")
    secs = {p["section"]} | ({p["fpslimit"][0]} if p.get("fpslimit") else set())
    secs |= {split_key(p, k)[0] for k in specs} | ({split_key(p, need[0])[0]} if need else set())
    vals = {sec: get_values(text, p["fmt"], sec) for sec in secs}
    if need:
        # 7.8: Rainbow Six — якість із [CUSTOM_PRESET_SETTINGS] діє лише з пресетом Custom; інакше її не чіпаємо
        nsec, nkey = split_key(p, need[0])
        if vals[nsec].get(nkey) != need[1]:
            specs = {k: v for k, v in specs.items() if split_key(p, k)[0].lower() != need[2].lower()}
    out = {}
    vre = val_re(p)
    notes = cod_comments(text) if p["fmt"] == "cod" else {}
    for k, spec in specs.items():
        sec, real = split_key(p, k)
        cur = vals[sec].get(real)
        if cur is None or not vre.match(cur):
            continue
        new = cod_target(p, k, spec, cur) if p["fmt"] == "cod" else target(spec, cur, p.get("range"))
        if new is not None and new != cur:
            # аудит 7.8: «is None» — нуль («0.000000») теж число, а не значення переліку
            if p["fmt"] == "cod" and _number(new) is None and not _listed(new, notes.get(k, "")):
                continue  # 7.8: значення, якого гра в цьому рядку не перелічує, не пишемо
            out[k] = new
    lim = p.get("fpslimit")
    if cap and lim:
        cur = vals[lim[0]].get(lim[1])
        try:
            f = float(cur) if cur is not None and VAL_RE.match(cur) else -1.0
        except ValueError:
            f = -1.0
        # 0 — без ліміту; нижчий ліміт, який гравець поставив сам, лишаємо — він і так суворіший
        if p.get("cap_int"):  # 7.8: Call of Duty — ціле в межах гри; і сам ліміт треба ввімкнути (CapFps)
            lo, hi = p.get("cap_range") or (FPS_MIN, 1000)
            c = min(max(cap, lo), hi)
            on = p.get("cap_on")
            off = bool(on) and vals[lim[0]].get(on[0]) not in (None, on[1])
            # ліміт вимкнено — старе число гравець не вибирав як ліміт: ставимо наше й вмикаємо (аудит 7.8: хоч би яке
            # воно було, і 0); увімкнено — лише знижуємо (свій суворіший ліміт гравець лишає; 0 — без ліміту)
            if 0 <= f <= 1000 and (off or f == 0 or (f >= lo and f > c)):
                if f != c:
                    out[lim[1]] = str(c)
                if off:
                    out[on[0]] = on[1]
        elif f == 0 or f > cap and f <= 1000:
            out[lim[1]] = f"{cap:.6f}"  # як пише сам Unreal
    return out


def shown_cap(gid: str, cap: int) -> int:
    """Аудит 7.8: ліміт FPS, який справді буде записано (Call of Duty — у межах гри, 30…300), — для тексту
    підтвердження, щоб на моніторі понад 303 Гц не обіцяти «частота − 3», а записати 300."""
    p = preset(gid) or {}
    if cap and p.get("cap_int"):
        lo, hi = p.get("cap_range") or (FPS_MIN, 1000)
        return int(min(max(cap, lo), hi))
    return cap


def has_tex(gid: str) -> bool:
    """Аудит 7.8: чи «Баланс» цієї гри взагалі має текстури (примітку про відеопам'ять — лише тоді)."""
    return bool((preset(gid) or {}).get("tex"))


def _number(v: str):
    """Число з рядка Call of Duty (ціле чи дробове) або None."""
    try:
        return float(v) if re.fullmatch(r"-?\d{1,4}(\.\d{1,6})?", v or "") else None
    except ValueError:
        return None


def cod_target(p: dict, key: str, spec: str, cur: str):
    """7.8: нове значення ключа Call of Duty. Переліки — за порядком COD_ORDER (лише нижче, вище не піднімаємо;
    невідоме поточне значення — не чіпаємо); числа — «<=N» / «>=N» у межах гри (дробові — як пише гра: 0.700000);
    інше — саме це значення."""
    name = key.split("@", 1)[0]
    order = (p.get("order") or {}).get(name)
    if spec[:2] in ("<=", ">=") and order:
        want = spec[2:]
        if cur not in order or want not in order:
            return None
        pick = min if spec[:2] == "<=" else max  # 7.8: «>=» — підняти (Reflex: увімкнути, «+ Boost» лишити)
        return order[pick(order.index(cur), order.index(want))]
    if spec[:2] in ("<=", ">="):
        n, c = _number(spec[2:]), _number(cur)
        if n is None or c is None:
            return None
        integer = "." not in spec and "." not in cur
        lo, hi = p.get("range") if integer else p.get("num_range") or (0.0, 2.0)
        if not lo <= c <= hi:
            return None
        v = min(c, n) if spec[:2] == "<=" else max(c, n)
        return str(int(v)) if integer else f"{v:.6f}"
    return spec


def apply_kv(text: str, p: dict, kv: dict) -> tuple:
    """set_values для кількох секцій (ліміт FPS — в іншій секції, ніж якість). -> (текст, {ключ: старе})."""
    old = {}
    by_sec: dict = {}
    names: dict = {}
    for k, v in kv.items():
        sec, real = split_key(p, k)
        by_sec.setdefault(sec, {})[real] = v
        names[(sec, real)] = k
    for sec, part in by_sec.items():
        text, o = set_values(text, p["fmt"], sec, part)
        old.update({names[(sec, real)]: v for real, v in o.items()})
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
    if gid == "cod":
        return tr("v78c.g.cod")
    if gid in NEW_GAMES:
        return tr(f"v78m.g.{gid}")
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
    if raw[:2] == b"\xfe\xff":  # аудит 7.8: big-endian — назад так само, а не в порядку байтів цього ПК
        return raw[2:].decode("utf-16-be"), "utf-16-be"
    if raw[:2] == b"\xff\xfe":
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


def file_ok(p: dict, path: str) -> bool:
    """Точна назва файлу пресета (Call of Duty — s.1.0.codNN.txt з варіантами txt0 / txt1 і бетою)."""
    name = ntpath.basename(path.replace("/", "\\"))
    return bool(p["file_re"].match(name)) if p.get("file_re") else name.lower() == p["file"].lower()


def cod_roots() -> list:
    """Папки налаштувань Call of Duty цього користувача (змінні середовища — дані, тож шлях потім перевіряється)."""
    out = []
    local, home = os.environ.get("LOCALAPPDATA") or "", os.environ.get("USERPROFILE") or ""
    if local and os.path.isabs(local):
        out += [os.path.join(local, "Activision", "Call of Duty", d) for d in ("players", "playersBeta")]
    # 7.9 (аудит): «Документи» перенесено на інший диск чи в локалізований OneDrive — як в інших іграх, docs_roots
    out += [os.path.join(d, "Call of Duty", "players") for d in docs_roots()]
    return out


def cod_location_ok(path: str) -> bool:
    """Файл Call of Duty лежить прямо в одній із cod_roots (без вкладених папок і «..»)."""
    d = os.path.normcase(os.path.abspath(os.path.dirname(path)))
    return any(d == os.path.normcase(os.path.abspath(r)) for r in cod_roots()) and ".." not in _parts(path)


def safe_path(path: str, gid: str) -> bool:
    """Файл саме цієї гри: точна назва, абсолютний шлях, не посилання й без посилань на шляху, не системна папка."""
    p = preset(gid)
    if not p or not isinstance(path, str) or not (ntpath.isabs(path) or os.path.isabs(path)):
        return False
    if not file_ok(p, path):
        return False
    if gid == "cod" and not cod_location_ok(path):
        return False
    if gid == "deadlock" and not deadlock_tail(path):  # 7.8: «video.txt» — надто загальна назва
        return False
    if is_ue(p) and not ue_location_ok(path):
        return False
    if p.get("ue_name") and not _ue_named(path, p["ue_name"]):
        return False
    if gid in FIXED_PLACES and not fixed_location_ok(gid, path):
        return False
    if SF.system_target(path) or SF.is_reparse(path) or E._has_link(os.path.dirname(path)):
        return False
    return True


def _ue_named(path: str, name: str, local: str = None) -> bool:
    """7.8: GameUserSettings.ini саме цієї Unreal-гри: перша папка під %LOCALAPPDATA% — її назва (TslGame, VALORANT)."""
    local = os.environ.get("LOCALAPPDATA") or "" if local is None else local
    if not local or not os.path.isabs(local):
        return False
    try:
        rel = os.path.relpath(os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(local)))
    except ValueError:
        return False
    pp = _parts(rel)
    return bool(pp) and pp[0].lower() == name.lower()


# ───────────────────────── 7.8: ігри зі сталими місцями файлів ─────────────────────────
def docs_roots() -> list:
    r"""Папки «Документи» цього користувача: відома папка Windows, %USERPROFILE%\Documents і OneDrive\Documents
    (змінні середовища — дані, тож шлях файлу потім ще перевіряється)."""
    out = []
    known = SF._known_folder("Documents")
    home = os.environ.get("USERPROFILE") or ""
    for d in [known] + ([os.path.join(home, "Documents"), os.path.join(home, "OneDrive", "Documents")]
                        if home and os.path.isabs(home) else []):
        if d and os.path.isabs(d) and os.path.normcase(d) not in {os.path.normcase(x) for x in out}:
            out.append(d)
    return out


def _saved_games() -> list:
    home = os.environ.get("USERPROFILE") or ""
    known = SF._known_folder("SavedGames")
    out = [known] if known else []
    if home and os.path.isabs(home):
        out.append(os.path.join(home, "Saved Games"))
    return out


def rust_dirs() -> list:
    """Папки установки Rust: з Бібліотеки (Steam, appid 252490) і стандартна в папці Steam."""
    out = []
    steam = _steam_dir()
    if steam:
        out.append(os.path.join(steam, "steamapps", "common", "Rust"))
    try:
        import library as LB
        out += [g["dir"] for g in LB.games() if str(g.get("appid") or "") == RUST_APPID
                and isinstance(g.get("dir"), str) and os.path.isabs(g["dir"])]
    except Exception:  # noqa: BLE001 — Бібліотека не прочиталась: лишається стандартна папка
        pass
    return out


def candidates(gid: str) -> list:
    """Можливі файли налаштувань гри (ще без перевірки, що вони є)."""
    out = []
    if gid == "apex":
        out = [os.path.join(d, "Respawn", "Apex", "local", "videoconfig.txt") for d in _saved_games()]
    elif gid == "gta5":
        out = [os.path.join(d, "Rockstar Games", v, "settings.xml") for d in docs_roots()
               for v in ("GTA V", "GTAV Enhanced")]
    elif gid == "battlefield":
        for d in docs_roots():
            out.append(os.path.join(d, "Battlefield 2042", "settings", "PROFSAVE_profile"))
            out += [os.path.join(d, "Battlefield 6", "settings", x, "PROFSAVE_profile") for x in BF_LAUNCHERS]
    elif gid == "r6":
        for d in docs_roots():
            root = _plain_dir(d, "My Games", "Rainbow Six - Siege")
            if root:
                out += [os.path.join(root, n, "GameSettings.ini") for n in _listdir(root, 64) if R6_PROFILE.match(n)]
    elif gid == "rust":
        out = [os.path.join(d, "cfg", "client.cfg") for d in rust_dirs()]
    return out


FIXED_PLACES = ("apex", "gta5", "battlefield", "r6", "rust")


def fixed_location_ok(gid: str, path: str) -> bool:
    """Файл лежить саме там, де його кладе гра: один із candidates(gid), без «..»."""
    if ".." in _parts(path):
        return False
    pp = [x.lower() for x in _parts(path)]
    if gid == "rust":
        if len(pp) < 3 or pp[-3:-1] != ["rust", "cfg"]:
            return False  # папка гри з Бібліотеки — дані settings.json: лише …\Rust\cfg\client.cfg
        if pp[-5:-3] == ["steamapps", "common"]:
            # 7.9 (аудит): Rust з іншого диска видалили — у Бібліотеці її вже немає, а client.cfg Steam лишає; без
            # цього «Повернути» відмовляло б щоразу, і запис лишався б у журналі назавжди
            return True
    want = os.path.normcase(os.path.abspath(path))
    return any(os.path.normcase(os.path.abspath(c)) == want for c in candidates(gid))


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
        f.write(b"\xfe\xff" + text.encode(enc) if enc == "utf-16-be" else text.encode(enc))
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
    elif gid == "cod":
        return cod_files()
    elif is_ue(PRESETS.get(gid)) and PRESETS[gid].get("ue_name"):
        return [f for f in unreal_files(os.environ.get("LOCALAPPDATA") or "", [PRESETS[gid]["ue_name"]])
                if safe_path(f, gid)]
    elif gid in FIXED_PLACES:
        return fixed_files(gid)
    elif UE_GID.match(gid) and gid in _UE:
        found = list(_UE[gid].get("files") or [])
    else:
        found = []
    return sorted(f for f in found if os.path.isfile(f) and safe_path(f, gid))[:8]


def fixed_files(gid: str) -> list:
    """7.8: файли гри зі сталим місцем, де є хоч один ключ пресета (порожній чи чужий файл — ні). Rainbow Six —
    найсвіжіший профіль Ubisoft (гра пише туди, де грали останнім)."""
    p = PRESETS[gid]
    good = []
    for f in candidates(gid):
        if not (os.path.isfile(f) and safe_path(f, gid)):
            continue
        try:
            text = read(f)[0]
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        keys = {split_key(p, k) for k in allowed_keys(p)}
        if any(real in get_values(text, p["fmt"], sec) for sec, real in keys):
            good.append(f)
    good = sorted(set(good))
    return freshest(good) if gid == "r6" else good[:8]


def cod_files() -> list:
    """7.8: s.1.0.codNN.txt* найновішої гри серії, що є на ПК (у BO6 / BO7 — дві однакові копії: txt0 і txt1 —
    обидві, щоб гра не взяла неторкану). Лише файли з хоч одним ключем пресета."""
    p = PRESETS["cod"]
    found = []
    for root in cod_roots():
        if SF.is_reparse(root) or not os.path.isdir(root):
            continue
        for n in _listdir(root, 200):
            f = os.path.join(root, n)
            if p["file_re"].match(n) and os.path.isfile(f) and safe_path(f, "cod"):
                found.append(f)
    if not found:
        return []

    def num(f):
        m = re.search(r"cod(\d\d)", ntpath.basename(f).lower())
        return int(m.group(1)) if m else 0
    top = max(num(f) for f in found)
    good = []
    for f in sorted(x for x in found if num(x) == top):
        try:
            vals = get_values(read(f)[0], "cod", "")
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if any(k in vals for k in allowed_keys(p)):
            good.append(f)
    return good[:8]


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


# 7.8: гра з Бібліотеки -> її пресет (картка гри)
APPIDS = {"730": "cs2", DEADLOCK_APPID: "deadlock", RUST_APPID: "rust"}


def for_game(g: dict) -> str:
    """gid пресета для гри з Бібліотеки або "" (режимів немає). За appid Steam, за exe, інакше — Unreal з папки гри
    (диск: викликати у фоні)."""
    if not isinstance(g, dict):
        return ""
    appid = str(g.get("appid") or "")
    if appid in APPIDS:
        return APPIDS[appid]
    exes = {x.lower() for x in g.get("exes") or [] if isinstance(x, str)}
    for gid in ORDER:
        if gid != "minecraft" and exes & {e.lower() for e in PRESETS[gid]["exes"]}:  # javaw.exe — не лише Minecraft
            return gid
    if E.IS_WIN:
        got = unreal_games([g], os.environ.get("LOCALAPPDATA") or "")
        if got:
            gid, fs, name, ex = got[0]
            _UE[gid] = {"name": name, "exes": ex, "files": fs}
            return gid
    return ""


def game_state(g: dict, low_vram: bool = False, hz: int = 0) -> dict:
    """7.8: стан режиму для картки гри (у фоні): {gid, name, files, mode, n, mine, running} або {} — пресета немає."""
    gid = for_game(g)
    if not gid:
        return {}
    mode, lim = choice(gid)
    fs = files(gid)
    cap = fps_cap(hz) if lim else 0
    return dict(gid=gid, name=game_name(gid), files=fs, mode=mode, cap=cap, lim=lim, max_cap=fps_cap(hz),
                has_lim=has_fps_key(gid, fs), tex=has_tex(gid),
                n=pending(gid, fs, mode, low_vram, cap) if fs else 0, mine=E.JOURNAL.has(PREFIX + gid),
                running=running(gid) if E.IS_WIN else False)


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
    if p is UNREAL and not exes_of(gid):
        # аудит 7.8: exe гри невідомий (незвична назва) — не перевірити, чи вона запущена; запущена гра перезаписала б
        # файл при виході, тож не пишемо зовсім
        raise RuntimeError(tr("v78p.noexe"))
    rec = {"t": "gcfg", "g": gid, "p": path, "kv": old}
    if p is UNREAL and exes_of(gid):  # Unreal з Бібліотеки (pubg / valorant мають сталі exe у PRESETS)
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
        if E.JOURNAL.has(PREFIX + gid):
            # 7.9 (аудит): застосовано з іншої сторінки, а ця ще показує «Застосувати». Другий запис поверх першого
            # журнал не приймає (TypeError і відкат посеред роботи) — як і в інтерфейсі: спершу «Повернути»
            ctx.log("  ⚠ " + tr("v78p.locked"))
            ctx.fail(gid)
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
    if not file_ok(p, path):
        return False
    if gid == "deadlock" and not deadlock_tail(path):
        return False
    x = rec.get("x")
    if x is not None and not (isinstance(x, list) and len(x) <= 8 and all(isinstance(e, str) and EXE_RE.match(e)
                                                                           for e in x)):
        return False
    keys = allowed_keys(p)
    vre = val_re(p)
    return all(isinstance(k, str) and k in keys and isinstance(v, str) and vre.match(v) for k, v in kv.items())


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
