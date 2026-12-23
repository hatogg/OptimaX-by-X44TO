"""7.9 (нічний аудит): пресети ігор, winget і DirectX — випадки, які раніше давали хибний результат."""
import os

import pytest

from _util import ROOT  # noqa: F401 — папки модулів у sys.path

import apps as A
import benchtools as B
import dxruntime as DX
import engine as E
import gamepresets as GP


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))
    return path


@pytest.fixture
def win(monkeypatch, tmp_path):
    """Реальний запис у файли й журнал — у тимчасовій папці."""
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / "back.json")))
    monkeypatch.setattr(E, "processes", lambda: [(1, "explorer.exe")])
    monkeypatch.setattr(E, "is_admin", lambda: True)
    return tmp_path


def test_more_fps_never_raises_distance():
    low = "renderDistance:4\nsimulationDistance:5\n"
    assert GP.plan(low, GP.PRESETS["minecraft"], "fps") == {}
    high = "renderDistance:16\nsimulationDistance:12\n"
    assert GP.plan(high, GP.PRESETS["minecraft"], "fps") == {"renderDistance": "8", "simulationDistance": "6"}
    fn = "[ScalabilityGroups]\nsg.ViewDistanceQuality={}\n"
    assert GP.plan(fn.format(0), GP.PRESETS["fortnite"], "fps") == {}
    assert GP.plan(fn.format(3), GP.PRESETS["fortnite"], "fps") == {"sg.ViewDistanceQuality": "1"}


def test_second_apply_is_refused_and_first_undo_survives(win):
    src = "graphicsMode:2\nparticles:0\nentityShadows:true\nrenderDistance:16\n"
    path = put(str(win / "options.txt"), src)
    log = []
    assert E.apply_tweaks([GP.preset_tweak("minecraft", [path], "balance")], log.append, header=False)["ok"] == 1
    after = GP.read(path)[0]
    r = E.apply_tweaks([GP.preset_tweak("minecraft", [path], "fps")], log.append, header=False)
    assert r["fail"] == 1 and "TypeError" not in "\n".join(log)
    assert GP.read(path)[0] == after
    E.undo_ids([GP.PREFIX + "minecraft"], log.append)
    assert GP.read(path)[0] == src and not E.JOURNAL.has(GP.PREFIX + "minecraft")


def test_rust_undo_works_after_game_left_library(win, monkeypatch):
    monkeypatch.setattr(GP, "_steam_dir", lambda: "")
    monkeypatch.setattr(GP, "rust_dirs", lambda: [])  # гру видалили: у Бібліотеці її немає, client.cfg лишився
    path = put(str(win / "SteamLibrary" / "steamapps" / "common" / "Rust" / "cfg" / "client.cfg"),
               'graphics.vsync "0"\n')
    GP.restore({"t": "gcfg", "g": "rust", "p": path, "kv": {"graphics.vsync": "1"}}, lambda *_: None)
    assert GP.read(path)[0] == 'graphics.vsync "1"\n'
    other = put(str(win / "x" / "Rust" / "cfg" / "client.cfg"), 'graphics.vsync "0"\n')
    assert not GP.safe_path(other, "rust")


def test_winget_already_newest_is_not_a_failure(monkeypatch):
    # Popen.returncode на Windows — DWORD без знака
    monkeypatch.setattr(A, "winget_path", lambda: "winget")
    monkeypatch.setattr(E, "run", lambda *a, **k: (0x8A15002B, "No newer package versions are available"))
    assert A._winget_job([("7zip.7zip", "7-Zip")], lambda *_: None, None, "install") == {"ok": 1, "fail": 0}
    monkeypatch.setattr(B, "find_exe", lambda item: None)
    monkeypatch.setattr(B, "DEMO_INSTALLED", set())
    assert B.install(B.BY_ID["cdm"], lambda *_: None)["ok"] is True
    monkeypatch.setattr(E, "run", lambda *a, **k: (0x8A150011, "hash mismatch"))
    assert A._winget_job([("7zip.7zip", "7-Zip")], lambda *_: None, None, "install")["fail"] == 1


def test_failed_update_check_is_not_all_fresh(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(A, "winget_path", lambda: "winget")
    for rc in (E.TIMEOUT_RC, 0x8A15000F):
        monkeypatch.setattr(E, "run", lambda *a, _rc=rc, **k: (_rc, "[TIMEOUT]"))
        with pytest.raises(RuntimeError):
            A.list_upgrades(lambda *_: None)
    E.CANCEL.set()
    try:
        monkeypatch.setattr(E, "run", lambda *a, **k: (E.TIMEOUT_RC, ""))
        with pytest.raises(RuntimeError, match=E.tr("e.stopped").strip()[:8]):  # «Зупинити» — не «код -999»
            A.list_upgrades(lambda *_: None)
    finally:
        E.CANCEL.clear()
    for rc in (0, 0x8A15002B, 0x8A150014):
        monkeypatch.setattr(E, "run", lambda *a, _rc=rc, **k: (_rc, ""))
        assert A.list_upgrades(lambda *_: None) == []


def test_directx_stop_while_unpacking_does_not_run_setup(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "admin_dir", lambda sub, **k: str(tmp_path))
    monkeypatch.setattr(DX, "missing", lambda: ["d3dx9_43.dll"])
    monkeypatch.setattr(DX, "microsoft_signed", lambda p: True)
    monkeypatch.setattr(DX, "_download", lambda dest, log, progress: open(dest, "wb").close())

    def run(cmd, *a, **k):
        calls.append(os.path.basename(cmd[0]))
        if cmd[-1].startswith("/T:"):  # частину файлів уже розпаковано, коли натиснули «Зупинити»
            open(os.path.join(cmd[-1][3:], "DXSETUP.exe"), "wb").close()
            E.CANCEL.set()
            return E.TIMEOUT_RC, "[CANCELLED]"
        return 0, ""
    monkeypatch.setattr(E, "run", run)
    try:
        with pytest.raises(RuntimeError):
            DX.install(lambda *_: None)
    finally:
        E.CANCEL.clear()
    assert calls == ["directx_Jun2010_redist.exe"] and os.listdir(tmp_path) == []
