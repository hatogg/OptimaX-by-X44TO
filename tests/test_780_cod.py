"""7.8: пресет налаштувань Call of Duty (Warzone / MW4 / BO7 / BO6): s.1.0.codNN.txt, рядки «Ключ@0;…;… = Значення //
дозволені значення». Лише знижуємо, лише значення з коментаря рядка, решта файлу — байт у байт."""
import os
import re
import sys
import tempfile

from _util import ROOT

sys.path.insert(0, ROOT)
import gamepresets as GP  # noqa: E402

SAMPLE = "\r\n".join([
    "// system settings version.",
    "Version@0;3110;3110 = 7",
    "",
    "// Graphics",
    "ShadowQuality@0;9104;21811 = High // Very_Low, Low, Medium, High, Very_High",
    "ShadowFilteringQuality@0;4416;8873 = Medium // Low, Medium, High",
    "ParticleQuality@0;6421;7742 = high // very low, low, medium, high",
    "AmbientLightingQuality@0;6122;1150 = Ultra // Off, Low, Medium, High, Ultra",
    "VolumetricQuality@0;2111;9922 = QUALITY_HIGH // QUALITY_LOW, QUALITY_MEDIUM, QUALITY_HIGH, QUALITY_VERYHIGH",
    "VolumetricQuality@1;2111;9923 = QUALITY_VERYHIGH // QUALITY_LOW, QUALITY_MEDIUM, QUALITY_HIGH, QUALITY_VERYHIGH",
    "SSRQuality@0;5521;4410 = High // Off, Low, Medium, High",
    "SSRQuality@1;5521;4411 = Medium // Off, Low, Medium, High",
    "VSync@0;7713;1120 = 100% // disabled, 100%, 50%, 33%, 25%",
    "TextureQuality@0;1302;5541 = 0 // 0 to 3",
    "VideoMemoryScaleMP@0;8812;3310 = 0.850000 // 0.0 to 2.0",
    "CapFps@0;4111;2203 = false // true, false",
    "MaxFpsInGame@0;4112;2204 = 250 // 30 to 300",
    "RendererWorkerCount@0;1;2 = 16 // -1 to 16",
    "",
])
COD = GP.PRESETS["cod"]


def test_walk_reads_keys_with_copy_index():
    vals = GP.get_values(SAMPLE, "cod")
    assert vals["VolumetricQuality@0"] == "QUALITY_HIGH" and vals["VolumetricQuality@1"] == "QUALITY_VERYHIGH"
    assert vals["ParticleQuality@0"] == "high" and vals["VSync@0"] == "100%"
    assert "Version@0" in vals and not any(k.startswith("//") for k in vals)


def test_fps_plan_only_lowers_and_keeps_player_shadows():
    out = GP.plan(SAMPLE, COD, "fps")
    assert out == {"ShadowQuality@0": "Low", "ShadowFilteringQuality@0": "Low", "ParticleQuality@0": "very low",
                   "AmbientLightingQuality@0": "Off", "VolumetricQuality@0": "QUALITY_LOW",
                   "VolumetricQuality@1": "QUALITY_LOW", "SSRQuality@0": "Off", "SSRQuality@1": "Off",
                   "VSync@0": "disabled"}
    # уже нижче — не піднімаємо (Very_Low лишається)
    low = SAMPLE.replace("ShadowQuality@0;9104;21811 = High", "ShadowQuality@0;9104;21811 = Very_Low")
    assert "ShadowQuality@0" not in GP.plan(low, COD, "fps")
    # RendererWorkerCount і роздільність не чіпаємо
    assert "RendererWorkerCount@0" not in out


def test_low_vram_textures_and_vram_target():
    out = GP.plan(SAMPLE, COD, "fps", low_vram=True)
    assert out["TextureQuality@0"] == "2" and out["VideoMemoryScaleMP@0"] == "0.700000"
    assert "TextureQuality@0" not in GP.plan(SAMPLE, COD, "fps", low_vram=False)


def test_value_missing_from_line_comment_is_not_written():
    """Інша версія гри перейменувала значення (у коментарі немає «Off») — рядок не змінюється."""
    renamed = SAMPLE.replace("// Off, Low, Medium, High, Ultra", "// Disabled, Low, Medium, High, Ultra")
    assert "AmbientLightingQuality@0" not in GP.plan(renamed, COD, "fps")
    nocomment = re.sub(r"(SSRQuality@0;5521;4410 = High) //[^\r]*", r"\1", SAMPLE)
    out = GP.plan(nocomment, COD, "fps")
    assert "SSRQuality@0" not in out and out["SSRQuality@1"] == "Off"


def test_fps_cap_turns_on_capfps():
    out = GP.plan(SAMPLE, COD, "quality", cap=57)
    assert out == {"MaxFpsInGame@0": "57", "CapFps@0": "true"}
    on = SAMPLE.replace("CapFps@0;4111;2203 = false", "CapFps@0;4111;2203 = true").replace("= 250 //", "= 50 //")
    assert GP.plan(on, COD, "quality", cap=57) == {}  # свій суворіший ліміт гравця лишається
    # аудит 7.8: ліміт вимкнено, а число 0 чи менше за 30 — ставимо наш і вмикаємо (раніше мовчки пропускали,
    # хоча підтвердження обіцяло «Ліміт FPS»); увімкнено з 0 (без ліміту) — теж ставимо
    zero = SAMPLE.replace("= 250 //", "= 0 //")
    assert GP.plan(zero, COD, "quality", cap=141) == {"MaxFpsInGame@0": "141", "CapFps@0": "true"}
    assert GP.plan(zero.replace("2203 = false", "2203 = true"), COD, "quality", cap=141) == {"MaxFpsInGame@0": "141"}
    assert GP.shown_cap("cod", 357) == 300 and GP.shown_cap("cod", 141) == 141


def test_apply_and_restore_roundtrip_keeps_everything_else():
    out = GP.plan(SAMPLE, COD, "fps", low_vram=True, cap=141)
    new, old = GP.apply_kv(SAMPLE, COD, out)
    assert set(old) == set(out)
    assert new.count("\r\n") == SAMPLE.count("\r\n")
    assert "ShadowQuality@0;9104;21811 = Low // Very_Low, Low, Medium, High, Very_High" in new
    back, _ = GP.apply_kv(new, COD, old)
    assert back == SAMPLE
    rec = {"t": "gcfg", "g": "cod", "p": r"C:\Users\u\AppData\Local\Activision\Call of Duty\players\s.1.0.cod26.txt",
           "kv": old}
    assert GP.valid_rec(rec)
    assert not GP.valid_rec(dict(rec, kv={"RendererWorkerCount@0": "4"}))  # не з білого списку
    assert not GP.valid_rec(dict(rec, p=r"C:\x\settings.txt"))


def test_file_names_and_location():
    for n in ("s.1.0.cod26.txt", "s.1.0.cod25.txt0", "s.1.0.cod25.txt1", "s.1.1.bt.cod26.txt", "S.1.0.COD24.TXT"):
        assert GP.file_ok(COD, "C:\\x\\" + n), n
    for n in ("s.1.0.cod23.txt", "options.4.cod23.cst", "s.1.0.cod26.txt.bak", "g.cod26.1.0.l.txt"):
        assert not GP.file_ok(COD, "C:\\x\\" + n), n
    local = tempfile.mkdtemp(prefix="oxcod_")
    old = os.environ.get("LOCALAPPDATA")
    os.environ["LOCALAPPDATA"] = local
    try:
        good = os.path.join(local, "Activision", "Call of Duty", "players", "s.1.0.cod26.txt")
        assert GP.cod_location_ok(good)
        assert not GP.cod_location_ok(os.path.join(local, "Activision", "Call of Duty", "players", "x",
                                                   "s.1.0.cod26.txt"))
        assert not GP.cod_location_ok(os.path.join(local, "Other", "s.1.0.cod26.txt"))
    finally:
        if old is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = old


def test_cod_listed_with_its_exes():
    assert "cod" in GP.ORDER and "cod.exe" in GP.exes_of("cod") and "cod26-cod.exe" in GP.exes_of("cod")
    assert GP.game_name("cod").startswith("Call of Duty")
