"""7.7: гра на майнінговій карті через DXVK без ліміту кадрів (dxvk.conf), без VSync-off драйвера NVIDIA тестової
збірки, і захист від падінь (крок назад для гри після перезавантаження ПК чи падіння гри)."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, skip, tail

SCRIPTS = os.path.join(ROOT, "tests", "scripts")
_CACHE = {}


def fake() -> dict:
    if IS_WIN:
        skip("fake Windows runs only outside Windows")
    if "r" not in _CACHE:
        out = tempfile.mkdtemp(prefix="ox77c_")
        env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "dxvkconf_fake.py"),
                   PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                           env=env, capture_output=True, timeout=600)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        path = os.path.join(out, "dxvkconf.json")
        assert p.returncode == 0 and os.path.exists(path), tail(text)
        with open(path, encoding="utf-8") as f:
            _CACHE["r"] = json.load(f)
    return _CACHE["r"]


def test_conf_text_uncaps_and_spares_a_thread_on_weak_cpus():
    r = fake()
    for k in ("text4", "text8"):
        assert "dxgi.syncInterval = 0" in r[k] and "d3d9.presentInterval = 0" in r[k] and "\r" not in r[k]
        assert r[k].startswith("# OptimaX")
    assert "dxvk.numCompilerThreads = 3" in r["text4"] and "numCompilerThreads" not in r["text8"]


def test_test_build_driver_vsync_off_is_undone():
    r = fake()
    assert r["nv_before"] is True and r["nv_after"] is False and r["nv_reg"] is None


def test_conf_goes_with_dxvk_next_to_exe_and_in_game_root():
    r = fake()
    assert r["classic_conf"] and "syncInterval = 0" in r["classic_conf"]
    assert r["old_conf"] == [True, False], "a game added by hand: its folder is the exe's folder"
    assert r["store_dests"] == [os.path.join("bin", "dxvk.conf"), "dxvk.conf"], \
        "DXVK reads dxvk.conf from the working directory — next to the exe and in the game root"
    assert r["mine_conf"] == "d3d9.samplerAnisotropy = 16\n" and r["mine_kept_log"], "a foreign dxvk.conf stays"
    assert r["ids"] == ["dxvkconf", "dxvkconf"] and r["valid"]


def test_guard_steps_back_uncap_then_original():
    r = fake()
    assert r["first"] == {"acted": []} and r["seen_set"], "crashes before this version don't count"
    assert r["button"] == {"acted": []}, "holding the power button is not the game's fault"
    assert r["pc"]["acted"] == [{"game": "Classic", "step": "uncap", "why": "pc"}]
    a = r["after_pc"]
    assert a["conf"] is None and a["d3d9"] == "dxvk x86 d3d9.dll" and a["uncap"] is False and a["mode"] == "auto"
    assert r["assign_keeps_off"] is None, "background assign doesn't bring the frame cap removal back"
    assert r["crash"]["acted"][0]["step"] == "original" and r["crash"]["acted"][0]["why"] == "crash"
    c = r["after_crash"]
    assert c == {"d3d9": None, "mode": "original", "guard": "original"}, c
    assert r["old_crash"] == {"acted": []} and r["stranger"] == {"acted": []}
    assert r["power_no_conf"] == {"acted": []}, "a blackout alone doesn't return a game to original"
    assert r["older_than_mode"] == {"acted": []} and r["old_mode"] == "native", "crash before the mode choice"


def test_choosing_the_mode_again_restores_and_revert_cleans_up():
    r = fake()
    assert r["back"] == {"conf": True, "uncap": True, "mode": "auto"}
    assert r["user_undo"] == {"conf": None, "uncap": False}, "a dxvk.conf the user undid isn't put back"
    assert r["left"] == [], r["left"]
    assert r["final"] == [None, None, None, "d3d9.samplerAnisotropy = 16\n"]
