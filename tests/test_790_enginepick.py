"""7.9: рушій гри за файлами й автоматичний підбір режиму на майнінговій карті."""
import json
import os
import struct
import subprocess
import sys
import tempfile

import pytest

from _pe import write_pe
from _util import ROOT, SCRIPTS, tail

sys.path.insert(0, ROOT)
import mining as MG  # noqa: E402
import gameengine as GE  # noqa: E402

_CACHE = {}


def fake() -> dict:
    if "r" not in _CACHE:
        with tempfile.TemporaryDirectory(prefix="oxpick_") as out:
            env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "enginepick_fake.py"),
                       PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                               env=env, capture_output=True, timeout=600)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
        assert p.returncode == 0 and line, tail(text)
        _CACHE["r"] = json.loads(line[7:])
    return _CACHE["r"]


def make(root, files):
    for rel, data in files.items():
        p = os.path.join(str(root), *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if isinstance(data, tuple):
            write_pe(p, *data)
        else:
            with open(p, "wb") as f:
                f.write(data)


@pytest.mark.parametrize("files, exe, engine, api", [
    ({"G.exe": ("kernel32.dll",), "G_Data/mainData": b"\0" * 20 + b"4.7.2f1\0"}, "G.exe", "Unity 4.7", "dx9"),
    ({"G.exe": ("kernel32.dll",), "UnityPlayer.dll": b"", "G_Data/data.unity3d": b"UnityFS\0\0\0\0\x086000.0.23f1\0"},
     "G.exe", "Unity 6000.0", "dx11"),
    ({"G.exe": (), "P/Binaries/Win64/P-Win64-Shipping.exe": ("d3d11.dll",), "Engine/Binaries/x": b"",
      "P/Content/Paks/p.pak": b""}, "P/Binaries/Win64/P-Win64-Shipping.exe", "Unreal Engine 4/5", "dx11"),
    ({"Binaries/Win32/G.exe": ("d3d9.dll",), "Engine/Config/x": b"", "GGame/CookedPC/x": b""}, "Binaries/Win32/G.exe",
     "Unreal Engine 3", "dx9"),
    ({"hl2.exe": (), "bin/engine.dll": b"", "bin/shaderapidx9.dll": b""}, "hl2.exe", "Source", "dx9"),
    ({"bin/win64/g.exe": (), "bin/win64/engine2.dll": b"", "bin/win64/rendersystemdx11.dll": b""}, "bin/win64/g.exe",
     "Source 2", "dx11"),
    ({"G.exe": ("opengl32.dll",), "G.pck": b"GDPC" + struct.pack("<IIII", 1, 3, 5, 0)}, "G.exe", "Godot 3.5", "gl"),
    ({"Bin64/G.exe": (), "Bin64/CryRenderD3D11.dll": b""}, "Bin64/G.exe", "CryEngine", "dx11"),
    ({"G.exe": ("mscoree.dll",), "MonoGame.Framework.dll": b"", "SDL2.dll": b""}, "G.exe", "MonoGame", "gl"),
    ({"G.exe": ("love.dll",), "love.dll": b""}, "G.exe", "LÖVE", "gl"),
    ({"bin/G.exe": ("dxgi.dll",), "common.rpf": b""}, "bin/G.exe", "RAGE", ""),
    ({"G.exe": ("kernel32.dll",), "game_data/x": b""}, "G.exe", "", ""),
])
def test_engine_is_known_by_its_files(tmp_path, files, exe, engine, api):
    make(tmp_path, files)
    r = GE.detect(str(tmp_path), [os.path.join(str(tmp_path), *exe.split("/"))], MG.pe_imports)
    assert (f"{r.get('engine', '')} {r.get('ver', '')}".strip(), r.get("api", "")) == (engine, api), r


def test_embedded_godot_archive_and_junk(tmp_path):
    pck = b"GDPC" + struct.pack("<IIII", 2, 4, 3, 0) + b"x" * 100
    make(tmp_path, {"a.exe": b"MZ" + b"\0" * 500 + pck + struct.pack("<Q", len(pck)) + b"GDPC",
                    "b.exe": b"MZ" + b"\0" * 9 + struct.pack("<Q", 1 << 60) + b"GDPC", "c.exe": b""})
    got = [GE.detect(str(tmp_path), [str(tmp_path / n)]) for n in ("a.exe", "b.exe", "c.exe", "missing.exe")]
    assert got[0]["engine"] == "Godot" and got[0]["ver"] == "4.3" and got[0]["order"] == ("native", "opengl")
    assert got[1:] == [{}, {}, {}]


def test_api_of_a_stub_exe_comes_from_its_own_libraries_not_from_overlays(tmp_path):
    make(tmp_path, {"g.exe": ("kernel32.dll",), "renderer.dll": ("d3d9.dll",), "nvngx_dlss.dll": ("d3d11.dll",),
                    "steam_api64.dll": ("d3d12.dll",)})
    assert GE.find_api(str(tmp_path / "g.exe"), {}, MG.pe_imports) == "dx9"
    make(tmp_path / "s", {"g.exe": b"MZ" + b"\0" * 90 + b"D3D11CreateDevice\0Direct3DCreate9\0"})
    assert GE.find_api(str(tmp_path / "s" / "g.exe"), {}, MG.pe_imports) == "dx11"
    make(tmp_path / "n", {"g.exe": b"MZ" + b"\0" * 90})
    assert GE.find_api(str(tmp_path / "n" / "g.exe"), {}, MG.pe_imports) == ""


def test_real_api_is_taken_only_when_unambiguous():
    assert MG.drawn_api(dict(apis=["dx9"])) == "dx9"
    assert MG.drawn_api(dict(apis=["dx9", "vulkan"], layer="dxvk")) == "dx9"
    assert MG.drawn_api(dict(apis=["dx9", "dx11"])) == "" and MG.drawn_api("DirectX 9") == ""


def test_modes_are_picked_by_engine_and_applied():
    s = fake()["state"]
    assert (s["NewUnity"]["engine"], s["NewUnity"]["mode"]) == ("Unity 2021.3", "native")
    assert (s["OldUnity"]["api"], s["OldUnity"]["mode"], s["OldUnity"]["dlls"]) == ("dx11", "native", []), \
        "opengl32.dll in an old Unity exe is not a reason for Mesa"
    for n in ("Xna", "Hidden"):
        assert (s[n]["api"], s[n]["mode"], s[n]["dlls"]) == ("dx9", "auto", ["d3d8.dll", "d3d9.dll"]), n
    assert s["Guarded"]["dlls"] == [] and s["Guarded"]["why"] == "anticheat"
    assert s["Mine"]["mode"] == "original" and s["Mine"]["by"] == "user", "the user's choice stays"
    assert fake()["again"] == 0


def test_without_dxvk_nothing_breaks_and_it_says_what_is_missing():
    r = fake()
    assert r["no_layer"]["need"] == ["dxvk"] and not r["no_layer"]["failed"]
    assert r["no_layer_state"]["Xna"]["why"] == "layer"


def test_next_mode_after_a_failed_check_or_crash():
    r = fake()
    assert r["mining_stays"]["mode"] == "native" and not r["mining_stays"]["acted"]
    assert r["igpu_next"]["acted"] == [["next", "igpu", "dxvk"]] and "dxgi.dll" in r["igpu_next"]["dlls"]
    assert r["igpu_path"] == "DirectX 11 · Intel", "the check row shows words, not a raw dict"
    assert r["crash_uncap"]["acted"] == [["uncap", "crash", None]]
    assert r["crash_back"]["acted"] == [["none", "crash", "native"]] and r["crash_back"]["dlls"] == []
    assert r["godot_next"]["mode"] == "opengl" and r["godot_next"]["dlls"] == ["opengl32.dll"]
    assert r["user_kept"]["mode"] == "original" and not r["user_kept"]["acted"]
    assert r["force"]["mode"] == "native" and r["force"]["by"] == "auto"


def test_revert_all_removes_picked_modes_and_stops_picking():
    r = fake()
    assert r["left"] == [] and r["auto_off"] is False
    assert all(not g["by"] and not g["dlls"] for g in r["reverted"].values()), r["reverted"]
