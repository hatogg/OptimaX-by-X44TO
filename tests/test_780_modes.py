"""7.8: «Змагальний» режим для будь-якого ПК і нові ігри (Apex, PUBG, VALORANT, GTA V, Battlefield 2042 / 6,
Rainbow Six Siege, Rust). Лише наявні ключі, «вимкнено» у формі самого файлу, Reflex лише вмикається (Boost лишається),
ключі в інших секціях ini, відкат рівно до старих значень, файли лише зі своїх місць, вибір гри на картці Бібліотеки."""
import os
import tempfile

from _util import ROOT  # noqa: F401 — папки модулів у sys.path

import engine as E
import gamepresets as GP

APEX = ('"VideoConfig"\r\n{\r\n\t"setting.mat_vsync_mode"\t\t"2"\r\n\t"setting.csm_enabled"\t\t"1"\r\n'
        '\t"setting.csm_cascade_res"\t\t"2048"\r\n\t"setting.volumetric_lighting"\t\t"1"\r\n'
        '\t"setting.ssao_enabled"\t\t"1"\r\n}\r\n')
BF = ("GstRender.AmbientOcclusion 2\nGstRender.FilmGrain 1\nGstRender.MotionBlurWorld 0.500000\n"
      "GstRender.NvidiaReflex 2\nGstRender.FieldOfViewVertical 89.000000\n")
GTA = ('<?xml version="1.0" encoding="UTF-8"?>\n<Settings>\n  <graphics>\n    <ShadowQuality value="2" />\n'
       '    <DoF value="1" />\n    <MotionBlurStrength value="0.300000" />\n  </graphics>\n  <video>\n'
       '    <VSync value="1" />\n  </video>\n</Settings>\n')
R6 = ("[DISPLAY_SETTINGS]\n;VSync => 0 disabled / 1 frame / 2 frames\nVSync=1\n[QUALITY_SETTINGS]\n"
      "QualityPresetName=High\n[CUSTOM_PRESET_SETTINGS]\nShadow=2\nLOD=2\nMotionBlur=1\nLensEffects=1\n")
RUST = ('effects.motionblur "True"\ngraphics.dof "True"\ngraphics.shadowquality "3"\ngraphics.vsync "1"\n'
        'client.camoffset "(0.0, 1.0, 0.0)"\ngraphics.drawdistance "2500"\n')
UE = ("[ScalabilityGroups]\r\nsg.ShadowQuality=3\r\nsg.TextureQuality=3\r\n[/Script/Engine.GameUserSettings]\r\n"
      "bUseVSync=True\r\nFrameRateLimit=0.000000\r\n")


class Ctx:
    def __init__(self):
        self.undo, self.lines = [], []

    def log(self, *a):
        self.lines.append(" ".join(map(str, a)))


def put(path, text, enc="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode(enc))
    return path


def test_modes_and_names():
    assert GP.MODES == ("fps", "balance", "comp", "quality")
    for gid in GP.ORDER:
        p = GP.PRESETS[gid]
        assert p["fmt"] in GP.FORMATS and p["keys"] and p.get("comp"), gid
        assert GP.game_name(gid) and not GP.game_name(gid).startswith("v78"), gid
    assert GP.UNREAL.get("comp")


def test_competitive_keeps_detail_and_only_switches_latency_and_blur():
    plan = GP.plan(APEX, GP.PRESETS["apex"], "comp")
    assert plan == {"setting.mat_vsync_mode": "0"}  # аудит 7.8: об'ємне світло — якість, «Змагальний» не чіпає
    bf = GP.plan(BF, GP.PRESETS["battlefield"], "comp")
    assert bf == {"GstRender.FilmGrain": "0", "GstRender.MotionBlurWorld": "0.000000"}  # Reflex 2 (+Boost) лишається
    assert "GstRender.AmbientOcclusion" not in bf and "GstRender.FieldOfViewVertical" not in bf
    bf_off = GP.plan(BF.replace("NvidiaReflex 2", "NvidiaReflex 0"), GP.PRESETS["battlefield"], "comp")
    assert bf_off["GstRender.NvidiaReflex"] == "1"
    cs = GP.plan('"setting.mat_vsync"\t"1"\n"setting.r_low_latency"\t"0"\n"setting.videocfg_shadow_quality"\t"3"\n',
                 GP.PRESETS["cs2"], "comp")
    assert cs == {"setting.mat_vsync": "0", "setting.r_low_latency": "1"}
    cod = "NvidiaReflex@0;3;4 = Enabled + Boost // Disabled, Enabled, Enabled + Boost\n"
    assert GP.plan(cod, GP.PRESETS["cod"], "comp") == {}
    assert GP.plan(cod.replace("= Enabled + Boost", "= Disabled"), GP.PRESETS["cod"], "comp") == {
        "NvidiaReflex@0": "Enabled"}


def test_off_takes_the_files_own_form():
    assert GP.plan(RUST, GP.PRESETS["rust"], "comp") == {"effects.motionblur": "False", "graphics.dof": "False",
                                                         "graphics.vsync": "0"}
    gta = GP.plan(GTA, GP.PRESETS["gta5"], "comp")
    assert gta == {"VSync": "0", "DoF": "0", "MotionBlurStrength": "0.000000"}
    assert GP.plan(GTA.replace('"1" />\n    <Motion', '"true" />\n    <Motion'), GP.PRESETS["gta5"],
                   "comp")["DoF"] == "false"
    assert GP.target("@off", "True") == "False" and GP.target("@off", "TRUE") == "FALSE"
    assert GP.target("@off", "5") is None and GP.target("@off", "Auto") is None


def test_unreal_vsync_lives_in_another_section():
    plan = GP.plan(UE, GP.UNREAL, "comp")
    assert plan == {"/Script/Engine.GameUserSettings|bUseVSync": "False"}
    text, old = GP.apply_kv(UE, GP.UNREAL, plan)
    assert "bUseVSync=False\r\n" in text and "sg.ShadowQuality=3" in text
    assert old == {"/Script/Engine.GameUserSettings|bUseVSync": "True"}
    assert GP.apply_kv(text, GP.UNREAL, old)[0] == UE


def test_rainbow_six_quality_only_with_custom_preset():
    p = GP.PRESETS["r6"]
    assert GP.plan(R6, p, "fps") == {"DISPLAY_SETTINGS|VSync": "0"}
    custom = R6.replace("=High", "=Custom")
    plan = GP.plan(custom, p, "fps")
    assert plan == {"Shadow": "0", "MotionBlur": "0", "LensEffects": "0", "DISPLAY_SETTINGS|VSync": "0"}
    text, old = GP.apply_kv(custom, p, plan)
    assert "LOD=2" in text and ";VSync => 0 disabled" in text
    assert GP.apply_kv(text, p, old)[0] == custom


def test_new_formats_keep_other_lines_byte_exact():
    for gid, text in (("battlefield", BF), ("rust", RUST), ("gta5", GTA), ("apex", APEX)):
        p = GP.PRESETS[gid]
        new, old = GP.apply_kv(text, p, GP.plan(text, p, "fps"))
        assert old and new != text, gid
        assert GP.apply_kv(new, p, old)[0] == text, gid
    assert 'client.camoffset "(0.0, 1.0, 0.0)"' in GP.apply_kv(RUST, GP.PRESETS["rust"],
                                                                GP.plan(RUST, GP.PRESETS["rust"], "fps"))[0]


def test_files_only_from_their_own_places(monkeypatch):
    home = tempfile.mkdtemp(prefix="oxhome_")
    monkeypatch.setenv("USERPROFILE", home)
    monkeypatch.setattr(E, "IS_WIN", True)
    apex = put(os.path.join(home, "Saved Games", "Respawn", "Apex", "local", "videoconfig.txt"), APEX)
    bf = put(os.path.join(home, "Documents", "Battlefield 6", "settings", "steam", "PROFSAVE_profile"), BF)
    put(os.path.join(home, "Documents", "Battlefield 6", "settings", "other", "PROFSAVE_profile"), BF)
    r6a = put(os.path.join(home, "Documents", "My Games", "Rainbow Six - Siege", "0a1b2c3d-1111", "GameSettings.ini"),
              R6)
    put(os.path.join(home, "Documents", "My Games", "Rainbow Six - Siege", "..bad", "GameSettings.ini"), R6)
    assert GP.files("apex") == [apex]
    assert GP.files("battlefield") == [bf]
    assert GP.files("r6") == [r6a]
    assert not GP.safe_path(os.path.join(home, "Desktop", "videoconfig.txt"), "apex")
    assert not GP.safe_path(os.path.join(home, "Saved Games", "Respawn", "Apex", "local", "..", "local",
                                         "videoconfig.txt"), "apex")


def test_apply_and_undo_roundtrip(monkeypatch):
    home = tempfile.mkdtemp(prefix="oxhome_")
    monkeypatch.setenv("USERPROFILE", home)
    monkeypatch.setattr(E, "IS_WIN", True)
    path = put(os.path.join(home, "Documents", "Rockstar Games", "GTAV Enhanced", "settings.xml"), GTA)
    ctx = Ctx()
    GP.apply_file(path, "gta5", ctx, "comp")
    rec = ctx.undo[0]
    assert E.valid_undo(rec) and rec["kv"] == {"VSync": "1", "DoF": "1", "MotionBlurStrength": "0.300000"}
    assert '<ShadowQuality value="2" />' in GP.read(path)[0]
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "processes", lambda: [(1, "explorer.exe")])
    E._undo_record(rec, ctx.log)
    assert GP.read(path)[0] == GTA
    # запис відкату з ключем «Секція|Ключ» теж проходить перевірку журналу
    assert GP.valid_rec({"t": "gcfg", "g": "ue.X", "p": r"C:\x\GameUserSettings.ini",
                         "kv": {"/Script/Engine.GameUserSettings|bUseVSync": "True"}})
    assert not GP.valid_rec({"t": "gcfg", "g": "rust", "p": r"C:\x\client.cfg", "kv": {"global.god": "True"}})


def test_library_game_maps_to_its_preset():
    assert GP.for_game({"appid": "252490", "exes": []}) == "rust"
    assert GP.for_game({"appid": "730", "exes": ["cs2.exe"]}) == "cs2"
    assert GP.for_game({"exes": ["r5apex.exe"]}) == "apex"
    assert GP.for_game({"exes": ["valorant-win64-shipping.exe"]}) == "valorant"
    assert GP.for_game({"exes": ["tslgame.exe"]}) == "pubg"
    assert GP.for_game({"exes": ["gta5_enhanced.exe"]}) == "gta5"
    assert GP.for_game({"exes": ["cod.exe"]}) == "cod"
    assert GP.for_game({"exes": ["javaw.exe"]}) == ""  # не лише Minecraft
    assert GP.for_game({"exes": ["notepad.exe"]}) == ""
