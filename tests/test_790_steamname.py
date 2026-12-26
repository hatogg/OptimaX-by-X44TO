"""7.9: гра і в Steam, і в «Моїх іграх» — один запис із назвою Steam («ARC Raiders», а не «PioneerGame»)."""
import os
import sys

import pytest

from _pe import write_pe
from _util import ROOT

sys.path.insert(0, ROOT)
import engine as E  # noqa: E402
import features as F  # noqa: E402
import library as LB  # noqa: E402
import mining as MG  # noqa: E402

KEYS = ("games", "mining", "game_profiles", "library")


@pytest.fixture
def pc(tmp_path, monkeypatch):
    """Справжній discover() над текою Steam: реєстр і диски підмінено, пошук, злиття й бібліотека — справжні."""
    old = {k: F.CFG[k] for k in KEYS}
    steam = tmp_path / "Steam"
    game = steam / "steamapps" / "common" / "ARC Raiders"
    exe = game / "PioneerGame" / "Binaries" / "Win64" / "PioneerGame.exe"
    exe.parent.mkdir(parents=True)
    (game / "Engine").mkdir()
    write_pe(str(exe), "kernel32.dll")  # API не видно («other») — exe користувача однаково лишається в грі
    write_pe(str(game / "Start.exe"), "d3d11.dll")
    (steam / "steamapps" / "appmanifest_1808500.acf").write_text(
        '"AppState"\n{\n"appid" "1808500"\n"name" "ARC Raiders"\n"installdir" "ARC Raiders"\n}\n', encoding="utf-8")
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(MG, "steam_root", lambda: str(steam))
    monkeypatch.setattr(MG, "system_services", set)
    for n in ("epic_games", "gog_games", "ubisoft_games", "xbox_games", "uninstall_games", "folder_games"):
        monkeypatch.setattr(MG, n, list)
    for k in KEYS:
        F.CFG[k] = [] if k == "games" else {}
    F.add_game(str(exe))
    yield tmp_path, str(game), str(exe)
    monkeypatch.undo()
    for k, v in old.items():
        F.CFG[k] = v


def test_steam_name_wins_and_no_twin(pc):
    _, folder, exe = pc
    F.CFG["mining"] = {"profiles": {os.path.dirname(exe).lower(): {"mode": "direct", "by": "user"}}}
    F.CFG["game_profiles"] = {os.path.dirname(exe).lower(): {"power": "high"}}
    gs = MG.discover()
    assert [(g["name"], g["store"], g["appid"]) for g in gs] == [("ARC Raiders", "steam", "1808500")]
    e = LB.entry(gs[0])
    assert "pioneergame.exe" in e["exes"] and e["main"] == exe and LB.launch_target(e) == "steam://rungameid/1808500"
    key = MG.game_key(gs[0])
    assert key == folder.lower()
    assert MG.profile(gs[0])["mode"] == "direct" and F.CFG["game_profiles"] == {key: {"power": "high"}}, "профіль — далі"
    F.CFG["library"] = {"games": [e]}
    assert F.game_name(exe) == "ARC Raiders" and LB.known_exes()["pioneergame.exe"] == "ARC Raiders"
    assert F.game_name(folder + " 2/PioneerGame.exe") == "PioneerGame", "сусідня тека — інша гра"


def test_old_list_is_reread_after_update(pc):
    F.CFG["library"] = {"ts": 4e9, "games": []}  # список старої збірки, ще «свіжий»
    assert LB.due()
    assert [g["name"] for g in LB.refresh()] == ["ARC Raiders"] and not LB.due()


def test_own_steam_profile_is_kept(pc):
    _, folder, exe = pc
    F.CFG["game_profiles"] = {os.path.dirname(exe).lower(): {"power": "high"}, folder.lower(): {"power": "ultimate"}}
    MG.discover()
    assert F.CFG["game_profiles"][folder.lower()] == {"power": "ultimate"}


def test_game_outside_steam_stays(pc):
    tmp, _, _ = pc
    for rel in ("Own/Solo.exe", "Own/Deep/Other.exe"):  # одна «моя» тека в іншій — дві гри, не зливаємо
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        write_pe(str(p), "d3d11.dll")
        F.add_game(str(p))
    assert [g["name"] for g in MG.discover()] == ["ARC Raiders", "Other", "Solo"]
