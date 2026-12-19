"""7.8: пресети ігор не лише для трьох ігор — Unreal Engine 4/5 з бібліотеки (проєкт за папкою установки, найсвіжіший
GameUserSettings.ini у %LOCALAPPDATA%), Deadlock, упор «Більше FPS» / «Баланс» / «Якість», ліміт FPS = Гц − 3.
Лише наявні ключі, цілі значення в межах, відкат рівно до старих значень, посилання на шляху не розкриваються."""
import os
import tempfile
import time

from _util import ROOT, skip  # noqa: F401 — папки модулів у sys.path

import engine as E
import gamepresets as GP

UE_INI = ("[/Script/Engine.GameUserSettings]\r\nbUseVSync=False\r\nFrameRateLimit=0.000000\r\n\r\n"
          "[ScalabilityGroups]\r\nsg.ResolutionQuality=100\r\nsg.ViewDistanceQuality=3\r\nsg.AntiAliasingQuality=3\r\n"
          "sg.ShadowQuality=3\r\nsg.GlobalIlluminationQuality=2\r\nsg.ReflectionQuality=0\r\n"
          "sg.PostProcessQuality=4\r\nsg.TextureQuality=3\r\nsg.EffectsQuality=3\r\nsg.FoliageQuality=3\r\n"
          "sg.ShadingQuality=3\r\n")
DL = ('"video.cfg"\n{\n\t"setting.defaultres"\t\t"1920"\n\t"setting.r_citadel_ssao_quality"\t\t"2"\n'
      '\t"setting.r_citadel_distancefield_reflections"\t\t"true"\n\t"setting.r_depth_of_field"\t\t"true"\n}\n')


class Ctx:
    def __init__(self):
        self.undo, self.lines = [], []

    def log(self, *a):
        self.lines.append(" ".join(map(str, a)))


def put(path, text="", enc="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode(enc))
    return path


def ue_game(root, proj="FactoryGame", engine=True, paks=False):
    d = os.path.join(root, "Satisfactory")
    if engine:
        os.makedirs(os.path.join(d, "Engine", "Binaries", "Win64"))
        os.makedirs(os.path.join(d, proj, "Binaries", "Win64"))
    if paks:
        put(os.path.join(d, proj, "Content", "Paks", proj + "-Windows.pak"))
    os.makedirs(os.path.join(d, "_CommonRedist"), exist_ok=True)
    return d


def test_unreal_project_from_install_tree():
    root = tempfile.mkdtemp(prefix="oxue_")
    d = ue_game(root)
    assert GP.unreal_project(d, ["factorygame-win64-shipping.exe"]) == "FactoryGame"
    assert GP.unreal_project(ue_game(tempfile.mkdtemp(), "Phoenix", engine=False, paks=True)) == "Phoenix"
    only_engine = os.path.join(tempfile.mkdtemp(), "G")
    os.makedirs(os.path.join(only_engine, "Engine", "Binaries", "Win64"))
    assert GP.unreal_project(only_engine) == "", "the engine itself is not a project"
    plain = os.path.join(tempfile.mkdtemp(), "Source2Game")
    os.makedirs(os.path.join(plain, "game", "bin", "win64"))
    assert GP.unreal_project(plain) == ""
    # кілька кандидатів — той, чий exe є в грі
    os.makedirs(os.path.join(d, "AnotherProj", "Binaries", "Win64"))
    assert GP.unreal_project(d, ["factorygame-win64-shipping.exe"]) == "FactoryGame"
    assert GP.unreal_names("FactoryGame", d, ["factorygame-win64-shipping.exe", "factorygame.exe"]) == \
        ["FactoryGame", "Satisfactory"]


def test_freshest_game_user_settings_incl_account_folder():
    local = tempfile.mkdtemp(prefix="oxla_")
    cfg = os.path.join(local, "ShooterGame", "Saved", "Config")
    a = put(os.path.join(cfg, "Windows", "GameUserSettings.ini"), UE_INI)
    b = put(os.path.join(cfg, "WindowsNoEditor", "GameUserSettings.ini"), UE_INI)
    c = put(os.path.join(cfg, "a1b2c3d4-ef56-eu", "Windows", "GameUserSettings.ini"), UE_INI)
    put(os.path.join(cfg, "Windows", "Engine.ini"), UE_INI)
    put(os.path.join(cfg, "Empty", "Windows", "GameUserSettings.ini"), "[Other]\nx=1\n")
    now = time.time()
    for p, age in ((a, 300), (b, 200), (c, 10)):
        os.utime(p, (now - age, now - age))
    assert GP.unreal_files(local, ["ShooterGame"]) == [c]
    os.utime(a, (now, now))
    assert GP.unreal_files(local, ["ShooterGame"]) == [a]
    assert GP.unreal_files(local, ["NoSuchGame"]) == []
    assert GP.ue_location_ok(c, local) and GP.ue_location_ok(a, local)
    assert not GP.ue_location_ok(os.path.join(tempfile.mkdtemp(), "X", "Saved", "Config", "Windows",
                                              "GameUserSettings.ini"), local), "outside %LOCALAPPDATA%"
    assert not GP.ue_location_ok(os.path.join(cfg, "Windows", "Engine.ini"), local)
    assert not GP.ue_location_ok(os.path.join(local, "..", "X", "Saved", "Config", "Windows",
                                              "GameUserSettings.ini"), local)


def test_only_existing_keys_and_bounds():
    text = "[ScalabilityGroups]\nsg.ShadowQuality=3\nsg.EffectsQuality=7\nsg.FoliageQuality=2.5\n" \
           "sg.TextureQuality=-1\nsg.ReflectionQuality=0\nsg.ViewDistanceQuality=0\n"
    plan = GP.plan(text, GP.UNREAL, "fps")
    assert plan == {"sg.ShadowQuality": "0"}, plan  # 7, 2.5, -1 — поза межами; 0 не піднімаємо
    new, old = GP.apply_kv(text, GP.UNREAL, plan)
    assert old == {"sg.ShadowQuality": "3"} and "sg.AntiAliasingQuality" not in new, "no keys are added"
    assert GP.target("<=1", "4", (0, 4)) == "1" and GP.target("<=1", "5", (0, 4)) is None
    assert GP.target(">=1", "0") == "1" and GP.target("<=1", "x") is None


def test_balance_leaves_textures_and_distance():
    bal = GP.plan(UE_INI, GP.UNREAL, "balance", low_vram=False)
    assert bal == {"sg.ShadowQuality": "1", "sg.GlobalIlluminationQuality": "1", "sg.PostProcessQuality": "1",
                   "sg.EffectsQuality": "1"}, bal
    assert "sg.TextureQuality" not in bal and "sg.ViewDistanceQuality" not in bal
    low = GP.plan(UE_INI, GP.UNREAL, "balance", low_vram=True)
    assert low["sg.TextureQuality"] == "1" and "sg.ViewDistanceQuality" not in low
    assert GP.plan(UE_INI, GP.UNREAL, "quality") == {}
    fps = GP.plan(UE_INI, GP.UNREAL, "fps")
    assert fps["sg.ViewDistanceQuality"] == "1" and fps["sg.TextureQuality"] == "0" and "FrameRateLimit" not in fps
    # те саме для спеціальних пресетів: «Баланс» CS2 не чіпає текстур, Minecraft — частинки лише «менше»
    cs2 = '"video.cfg"\n{\n\t"setting.videocfg_shadow_quality"\t\t"3"\n\t"setting.videocfg_texture_detail"\t\t"2"\n}\n'
    assert GP.plan(cs2, GP.PRESETS["cs2"], "balance") == {"setting.videocfg_shadow_quality": "1"}
    mc = "graphicsMode:2\nparticles:0\nrenderDistance:16\n"
    assert GP.plan(mc, GP.PRESETS["minecraft"], "balance") == {"graphicsMode": "1", "particles": "1"}


def test_vram_threshold():
    assert GP.low_vram({"gpus": [("GTX 1050", 2.0, "")]}, probe={})
    assert not GP.low_vram({"gpus": [("RTX 4070", 12.0, "")]}, probe={})
    assert not GP.low_vram({}, probe={}), "unknown VRAM — textures are left alone"
    probe = {"dxgi": [dict(name="NVIDIA GeForce GTX 1650", ven=0x10DE, dev=0x1F82, vram_mb=3900, outputs=1)]}
    assert GP.vram_mb({"gpus": [("x", 12.0, "")]}, probe) == 3900


def test_fortnite_keeps_its_own_preset():
    root = tempfile.mkdtemp(prefix="oxfn_")
    local = tempfile.mkdtemp(prefix="oxla_")
    fn_dir = os.path.join(root, "Fortnite")
    os.makedirs(os.path.join(fn_dir, "Engine", "Binaries", "Win64"))
    os.makedirs(os.path.join(fn_dir, "FortniteGame", "Binaries", "Win64"))
    put(os.path.join(local, "FortniteGame", "Saved", "Config", "WindowsClient", "GameUserSettings.ini"), UE_INI)
    sat = ue_game(root)
    put(os.path.join(local, "FactoryGame", "Saved", "Config", "Windows", "GameUserSettings.ini"), UE_INI)
    games = [dict(dir=fn_dir, name="Fortnite", exes=["fortniteclient-win64-shipping.exe"]),
             dict(dir=fn_dir, name="Fortnite (copy)", exes=["other.exe"]),
             dict(dir=sat, name="Satisfactory", exes=["factorygame-win64-shipping.exe"])]
    got = GP.unreal_games(games, local)
    assert [(g, n) for g, _fs, n, _x in got] == [("ue.FactoryGame", "Satisfactory")]
    assert GP.preset("fortnite") is GP.PRESETS["fortnite"] and GP.preset("ue.FactoryGame") is GP.UNREAL
    assert GP.preset("ue.../x") is None and GP.preset("unknowngame") is None  # 7.8: valorant — уже свій пресет


def test_deadlock_paths():
    steam = tempfile.mkdtemp(prefix="oxst_")
    a = put(os.path.join(steam, "userdata", "111", "1422450", "local", "cfg", "video.txt"), DL)
    b = put(os.path.join(steam, "userdata", "222", "1422450", "local", "cfg", "video.txt"), DL)
    put(os.path.join(steam, "userdata", "evil", "1422450", "local", "cfg", "video.txt"), DL)
    game = tempfile.mkdtemp(prefix="oxdl_")
    c = put(os.path.join(game, "game", "citadel", "cfg", "video.txt"), DL)
    now = time.time()
    for p, age in ((a, 100), (b, 50), (c, 500)):
        os.utime(p, (now - age, now - age))
    found = GP.deadlock_files(steam, [game])
    assert sorted(found) == sorted([a, b, c])
    assert GP.freshest(found) == [b]
    assert not GP.safe_path(put(os.path.join(tempfile.mkdtemp(), "cfg", "video.txt"), DL), "deadlock")
    assert not GP.safe_path(os.path.join(steam, "userdata", "evil", "1422450", "local", "cfg", "video.txt"),
                            "deadlock")
    plan = GP.plan(DL, GP.PRESETS["deadlock"], "fps")
    assert plan == {"setting.r_citadel_ssao_quality": "0", "setting.r_citadel_distancefield_reflections": "false",
                    "setting.r_depth_of_field": "false"}
    assert GP.plan(DL, GP.PRESETS["deadlock"], "balance") == {
        "setting.r_citadel_distancefield_reflections": "false", "setting.r_depth_of_field": "false"}


def test_restore_returns_exactly_old_values(monkeypatch):
    local = tempfile.mkdtemp(prefix="oxla_")
    monkeypatch.setenv("LOCALAPPDATA", local)
    path = put(os.path.join(local, "FactoryGame", "Saved", "Config", "Windows", "GameUserSettings.ini"), UE_INI,
               "utf-16")
    monkeypatch.setitem(GP._UE, "ue.FactoryGame", {"name": "Satisfactory", "exes": ["factorygame.exe"],
                                                   "files": [path]})
    ctx = Ctx()
    GP.apply_file(path, "ue.FactoryGame", ctx, "balance", low_vram=True, cap=GP.fps_cap(165))
    rec = ctx.undo[0]
    assert E.valid_undo(rec) and rec["x"] == ["factorygame.exe"]
    text, enc = GP.read(path)
    assert enc == "utf-16" and "FrameRateLimit=162.000000" in text and "sg.TextureQuality=1" in text
    assert rec["kv"]["FrameRateLimit"] == "0.000000" and rec["kv"]["sg.ShadowQuality"] == "3"
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "processes", lambda: [(1, "explorer.exe")])
    E._undo_record(rec, ctx.log)
    assert GP.read(path) == (UE_INI, "utf-16"), "byte-exact old values back"
    # гра запущена — відкат не пише (на виході вона записала б своє)
    GP.apply_file(path, "ue.FactoryGame", ctx, "fps")
    monkeypatch.setattr(E, "processes", lambda: [(1, "FactoryGame.exe")])
    try:
        E._undo_record(ctx.undo[-1], ctx.log)
        raise AssertionError("restore must refuse while the game is running")
    except RuntimeError:
        pass


def test_fps_limit_is_hz_minus_3_and_only_if_key_exists():
    assert (GP.fps_cap(165), GP.fps_cap(60), GP.fps_cap(30), GP.fps_cap(0), GP.fps_cap(None)) == (162, 57, 30, 0, 0)
    no_key = "[/Script/Engine.GameUserSettings]\nbUseVSync=False\n[ScalabilityGroups]\nsg.ShadowQuality=0\n"
    assert GP.plan(no_key, GP.UNREAL, "quality", cap=162) == {}
    assert GP.plan(UE_INI, GP.UNREAL, "quality", cap=162) == {"FrameRateLimit": "162.000000"}
    assert GP.plan(UE_INI, GP.UNREAL, "quality", cap=0) == {}, "off by default"
    lower = UE_INI.replace("FrameRateLimit=0.000000", "FrameRateLimit=60.000000")
    assert GP.plan(lower, GP.UNREAL, "quality", cap=162) == {}, "a stricter limit set by the player stays"
    other = UE_INI.replace("[/Script/Engine.GameUserSettings]", "[/Script/Other.Settings]")
    assert GP.plan(other, GP.UNREAL, "quality", cap=162) == {}, "only in its own section"
    assert GP.plan(DL, GP.PRESETS["deadlock"], "quality", cap=162) == {}
    p = put(os.path.join(tempfile.mkdtemp(), "GameUserSettings.ini"), UE_INI)
    assert GP.has_fps_key("ue.X", [p]) and not GP.has_fps_key("deadlock", [p])


def test_links_are_not_followed():
    real = tempfile.mkdtemp(prefix="oxreal_")
    proj = os.path.join(real, "Proj")
    os.makedirs(os.path.join(proj, "Binaries", "Win64"))
    game = os.path.join(tempfile.mkdtemp(prefix="oxg_"), "Game")
    os.makedirs(os.path.join(game, "Engine"))
    try:
        os.symlink(proj, os.path.join(game, "Proj"), target_is_directory=True)
    except (OSError, NotImplementedError):
        skip("symlinks are not allowed here")
    assert GP.unreal_project(game) == "", "a project behind a link is not opened"
    local = tempfile.mkdtemp(prefix="oxla_")
    other = tempfile.mkdtemp(prefix="oxother_")
    put(os.path.join(other, "Saved", "Config", "Windows", "GameUserSettings.ini"), UE_INI)
    os.symlink(other, os.path.join(local, "Proj"), target_is_directory=True)
    assert GP.unreal_files(local, ["Proj"]) == []
    steam = tempfile.mkdtemp(prefix="oxst_")
    acc = tempfile.mkdtemp(prefix="oxacc_")
    put(os.path.join(acc, "1422450", "local", "cfg", "video.txt"), DL)
    os.makedirs(os.path.join(steam, "userdata"))
    os.symlink(acc, os.path.join(steam, "userdata", "333"), target_is_directory=True)
    assert GP.deadlock_files(steam) == []


def test_journal_records_and_saved_choice(monkeypatch):
    good = {"t": "gcfg", "g": "ue.FactoryGame", "x": ["factorygame.exe"],
            "p": "C:\\Users\\u\\AppData\\Local\\FactoryGame\\Saved\\Config\\Windows\\GameUserSettings.ini",
            "kv": {"sg.ShadowQuality": "3", "FrameRateLimit": "0.000000"}}
    assert E.valid_undo(good)
    assert not E.valid_undo(dict(good, kv={"r.Evil": "1"}))
    assert not E.valid_undo(dict(good, g="ue.a\\b"))
    assert not E.valid_undo(dict(good, x=["..\\cmd.exe"]))
    assert not E.valid_undo(dict(good, p="C:\\Windows\\win.ini"))
    dl = {"t": "gcfg", "g": "deadlock", "p": "D:\\Steam\\userdata\\1\\1422450\\local\\cfg\\video.txt",
          "kv": {"setting.r_depth_of_field": "true"}}
    assert E.valid_undo(dl) and not E.valid_undo(dict(dl, p="D:\\x\\video.txt"))
    import library as LB
    store = {"gpresets": {"cs2": {"m": "rm -rf", "cap": "yes"}, "evil": {"m": "fps"}}}
    monkeypatch.setattr(LB, "setting", lambda k, d=None: store.get(k, d))
    monkeypatch.setattr(LB, "set_setting", lambda k, v: store.__setitem__(k, v))
    assert GP.choice("cs2") == ("fps", False) and GP.choice("deadlock") == ("fps", False)
    GP.set_choice("ue.FactoryGame", mode="balance")
    GP.set_choice("ue.FactoryGame", cap=True)
    assert GP.choice("ue.FactoryGame") == ("balance", True)
    assert "evil" not in store["gpresets"]


def test_read_only_file_is_left_alone(monkeypatch):
    """Аудит 7.8: файл, заблокований «лише для читання» (щоб гра не перезаписувала), не змінюємо й кажемо прямо —
    без запису відкату й без GameUserSettings.ini.optimax-tmp поруч."""
    local = tempfile.mkdtemp(prefix="oxla_")
    monkeypatch.setenv("LOCALAPPDATA", local)
    path = put(os.path.join(local, "FactoryGame", "Saved", "Config", "Windows", "GameUserSettings.ini"), UE_INI)
    monkeypatch.setitem(GP._UE, "ue.FactoryGame", {"name": "S", "exes": ["factorygame.exe"], "files": [path]})
    os.chmod(path, 0o444)
    ctx = Ctx()
    try:
        try:
            GP.apply_file(path, "ue.FactoryGame", ctx, "fps")
            raise AssertionError("a read-only file must not be rewritten")
        except RuntimeError as e:
            assert path in str(e)
        assert ctx.undo == [] and GP.read(path)[0] == UE_INI
        assert not os.path.exists(path + ".optimax-tmp")
    finally:
        os.chmod(path, 0o644)
    # заміна не вдалася (файл зайняла гра, антивірус) — тимчасовий файл прибираємо, помилку не ховаємо
    real = os.replace

    def busy(a, b):
        raise PermissionError(13, "busy")
    monkeypatch.setattr(os, "replace", busy)
    try:
        GP.write(path, "x", "utf-8")
        raise AssertionError("the error must surface")
    except PermissionError:
        pass
    monkeypatch.setattr(os, "replace", real)
    assert not os.path.exists(path + ".optimax-tmp") and GP.read(path)[0] == UE_INI
