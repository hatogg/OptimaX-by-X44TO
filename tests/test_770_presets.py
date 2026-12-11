"""7.7: пресети налаштувань ігор (gamepresets): розбір трьох форматів, зміна лише наявних ключів, запис відкату до
зміни, відкат лише змінених параметрів (решта — як після гри), підкинуті записи журналу, посилання на шляху."""
import os
import tempfile

from _util import ROOT, skip  # noqa: F401 — папки модулів у sys.path

import engine as E
import gamepresets as GP

CS2 = ('"video.cfg"\r\n{\r\n\t"Version"\t\t"15"\r\n\t"setting.videocfg_shadow_quality"\t\t"3"\r\n'
       '\t"setting.shaderquality"\t\t"1"\r\n\t"setting.msaa_samples"\t\t"4"\r\n\t"setting.mat_vsync"\t\t"0"\r\n'
       '\t"setting.videocfg_dynamic_shadows"\t\t"1"\r\n\t"setting.defaultres"\t\t"1920"\r\n}\r\n')
MC = "version:3700\ngraphicsMode:1\nrenderDistance:16\nparticles:0\nentityShadows:true\nlang:uk_ua\n"
FN = ("[ScalabilityGroups]\nsg.ResolutionQuality=100.000000\nsg.ShadowQuality=3\nsg.TextureQuality=2\n\n"
      "[Other]\nsg.ShadowQuality=9\n")


class Ctx:
    def __init__(self):
        self.undo, self.lines = [], []

    def log(self, *a):
        self.lines.append(" ".join(map(str, a)))


def tmpfile(name, text, enc="utf-8"):
    d = tempfile.mkdtemp(prefix="oxgp_")
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(text.encode(enc))
    return p


def test_set_values_only_existing_keys_and_keeps_layout():
    new, old = GP.set_values(CS2, "vkv", "", GP.PRESETS["cs2"]["keys"])
    assert old == {"setting.videocfg_shadow_quality": "3", "setting.shaderquality": "1", "setting.msaa_samples": "4"}
    vals = GP.get_values(new, "vkv")
    assert vals["setting.videocfg_shadow_quality"] == "0" and vals["setting.videocfg_dynamic_shadows"] == "1"
    assert "setting.videocfg_ao_detail" not in vals, "keys that aren't in the file are not added"
    assert new.count("\r\n") == CS2.count("\r\n") and vals["setting.defaultres"] == "1920"


def test_ini_section_and_opt_format():
    new, old = GP.set_values(FN, "ini", "ScalabilityGroups", GP.PRESETS["fortnite"]["keys"])
    assert old == {"sg.ShadowQuality": "3", "sg.TextureQuality": "2"}
    assert "sg.ShadowQuality=9" in new and "sg.ResolutionQuality=100.000000" in new, "other sections untouched"
    new, old = GP.set_values(MC, "opt", "", GP.PRESETS["minecraft"]["keys"])
    assert old == {"graphicsMode": "1", "renderDistance": "16", "particles": "0", "entityShadows": "true"}
    assert "lang:uk_ua" in new and "graphicsMode:0" in new


def test_apply_then_restore_only_changed_keys(monkeypatch):
    path = tmpfile("cs2_video.txt", CS2)
    ctx = Ctx()
    GP.apply_file(path, "cs2", ctx)
    assert len(ctx.undo) == 1 and E.valid_undo(ctx.undo[0])
    # гравець потім сам змінив у грі інший параметр — відкат його не чіпає
    text, enc = GP.read(path)
    GP.write(path, text.replace('"setting.mat_vsync"\t\t"0"', '"setting.mat_vsync"\t\t"1"'), enc)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(GP, "running", lambda gid: False)
    E._undo_record(ctx.undo[0], ctx.log)
    vals = GP.get_values(GP.read(path)[0], "vkv")
    assert vals["setting.videocfg_shadow_quality"] == "3" and vals["setting.msaa_samples"] == "4"
    assert vals["setting.mat_vsync"] == "1"
    again = Ctx()
    GP.apply_file(path, "cs2", again)
    GP.apply_file(path, "cs2", again)
    assert len(again.undo) == 1, "second run changes nothing and adds no undo record"


def test_utf16_and_bom_round_trip():
    path = tmpfile("GameUserSettings.ini", FN, "utf-16")
    ctx = Ctx()
    GP.apply_file(path, "fortnite", ctx)
    text, enc = GP.read(path)
    assert enc == "utf-16" and "sg.ShadowQuality=0" in text


def test_forged_records_and_wrong_files_rejected():
    good = {"t": "gcfg", "g": "cs2", "p": "C:\\Steam\\userdata\\1\\730\\local\\cfg\\cs2_video.txt",
            "kv": {"setting.shaderquality": "1"}}
    assert E.valid_undo(good)
    assert not E.valid_undo(dict(good, p="C:\\Windows\\System32\\drivers\\etc\\hosts"))
    assert not E.valid_undo(dict(good, kv={"setting.shaderquality": '1"\n"x" "y'}))
    assert not E.valid_undo(dict(good, kv={"evil.key": "1"}))
    assert not E.valid_undo(dict(good, g="valorant"))
    assert not GP.safe_path(tmpfile("autoexec.cfg", "x"), "cs2"), "only the game's own settings file"


def test_link_on_the_path_is_refused():
    real = tempfile.mkdtemp(prefix="oxgp_real_")
    with open(os.path.join(real, "options.txt"), "w") as f:
        f.write(MC)
    link = os.path.join(tempfile.mkdtemp(prefix="oxgp_l_"), "mc")
    try:
        os.symlink(real, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        skip("symlinks are not allowed here")
    assert not GP.safe_path(os.path.join(link, "options.txt"), "minecraft")
    assert GP.safe_path(os.path.join(real, "options.txt"), "minecraft")


def test_pending_counts_only_what_apply_would_change():
    odd = CS2.replace('"setting.shaderquality"\t\t"1"', '"setting.shaderquality"\t\t"1 2"')
    path = tmpfile("cs2_video.txt", odd)
    n = GP.pending("cs2", [path])
    ctx = Ctx()
    GP.apply_file(path, "cs2", ctx)
    assert n == len(ctx.undo[0]["kv"]) == 2 and GP.pending("cs2", [path]) == 0
