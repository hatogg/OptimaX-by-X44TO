"""Нічний аудит 7.9, src/gpu: вентилятори, відкат на картах без обмеження частоти, вибір карти AMD, підсумок
GPU-тесту, резервна копія кешу шейдерів, відкат режиму гри й захист від вильотів. NVML / ADLX — підмінені."""
import ctypes
import json
import os
import subprocess
import sys
import tempfile

import pytest

from _util import ROOT
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import engine as E
import features as F
import gpubench as GB
import gpudiag as GD
import gputune as GT
import mining as MG


def quiet(*_a):
    return None


@pytest.fixture
def journal(monkeypatch, tmp_path):
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    return j


@pytest.fixture
def cfg(monkeypatch, tmp_path):
    c = F.Config(str(tmp_path / "settings.json"))
    monkeypatch.setattr(F, "CFG", c)
    return c


# ───────── вентилятори ─────────
def test_one_sensor_glitch_does_not_pin_fans_at_full_speed():
    c = GT.FanCurve(GT.CURVE_PRESETS["balanced"])
    c.update(50)
    assert c.update(None) == 100  # датчик мовчить — на повну
    assert c.update(50) < 60      # датчик знову є — швидкість за кривою


class _Pascal:
    """NVML на Pascal (P106-100): ліміт потужності є, обмеження частоти — NOT_SUPPORTED (воно від Volta)."""

    def __init__(self, fans=0):
        self.limit, self.fans = 90000, fans

    def nvmlDeviceResetGpuLockedClocks(self, _h):
        return fans_na

    def nvmlDeviceSetGpuLockedClocks(self, _h, _a, _b):
        return fans_na

    def nvmlDeviceSetDefaultFanSpeed_v2(self, _h, _i):
        return fans_na

    def nvmlDeviceSetFanControlPolicy(self, _h, _i, _p):
        return fans_na

    def nvmlDeviceSetPowerManagementLimit(self, _h, v):
        self.limit = v.value
        return 0

    def nvmlDeviceGetPowerManagementLimit(self, _h, ref):
        ref._obj.value = self.limit
        return 0


fans_na = GT.NVML_NOT_SUPPORTED


def _pascal(fans=0):
    t = GT.NvmlTuner.__new__(GT.NvmlTuner)
    GT.Tuner.__init__(t)
    t.name, t.uuid, t.nv, t.h = "NVIDIA P106-100", "", None, None
    t.lib, t.fan_count, t._fans_set = _Pascal(), fans, set()
    t.caps = dict(power=dict(unit="W", min=60, max=120, default=120, cur=90), clock=dict(max=1911, min=300, cur=None))
    t.caps["offset"] = dict(min=-200, max=1200, cur=0)  # читається, а функцій запису в драйвері немає
    if fans:
        t.caps["fan"] = dict(count=fans, min=0, max=100, mode="manual", auto=True)
    return t


def test_reset_succeeds_where_clock_lock_does_not_exist():
    t = _pascal()
    assert t.restore(dict(power=120, offset=0, clock=None)) is True
    assert t.lib.limit == 120000
    assert _pascal().clock_cap(None) is True    # «без обмеження» — вже так
    assert _pascal().clock_cap(1500) is False   # а поставити обмеження не вдалося — чесно


def test_reset_succeeds_when_driver_cannot_control_untouched_fans():
    assert _pascal(fans=1).fan_auto() is True
    t = _pascal(fans=1)
    t._fans_set.add(0)  # швидкість змінювали — неповернутий вентилятор лишається невдачею
    assert t.fan_auto() is False


# ───────── вибір карти ─────────
def test_adlx_tuner_prefers_discrete_card(monkeypatch):
    cards = {1: (b"AMD Radeon(TM) Graphics", 512), 2: (b"AMD Radeon RX 7800 XT", 16368)}

    def vcall(obj, index, _res, argtypes, *args):
        me = getattr(obj, "value", obj)
        if me == 100 and index in (GT.SYS_GET_GPUS, GT.SYS_TUNING):
            args[0]._obj.value = 50 if index == GT.SYS_GET_GPUS else 60
        elif me == 100:
            return GT.ADLX_NOT_SUPPORTED
        elif me == 50 and index == GT.LIST_SIZE:
            return 2
        elif me == 50 and index == GT.GPULIST_AT:
            args[1]._obj.value = args[0] + 1
        elif me in cards and index == GT.GPU_NAME:
            args[0]._obj.value = cards[me][0]
        elif me in cards and index == GT.GPU_TOTAL_VRAM:
            args[0]._obj.value = cards[me][1]
        return 0
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(GT, "adlx_acquire", lambda: (object(), ctypes.c_void_p(100)))
    monkeypatch.setattr(GT, "adlx_release", lambda: None)
    monkeypatch.setattr(GT, "_vcall", vcall)
    monkeypatch.setattr(GT.AdlxTuner, "_probe", lambda self: None)
    assert GT.AdlxTuner("").name == "AMD Radeon RX 7800 XT"
    assert GT.AdlxTuner("Radeon(TM) Graphics").index == 0  # названа карта важливіша за обсяг пам'яті
    assert GT.AdlxTuner(index=0).index == 0                # і точний номер


def test_idle_nvidia_is_normal_when_tuning_radeon(monkeypatch):
    monkeypatch.setattr(GT.SESSION, "tuner", None)
    amd = dict(state="done", result=dict(idle_gpu="NVIDIA P106-100", renderer="AMD Radeon RX 6800"))
    assert GT.run_ok(amd, "amd") == (True, "")
    assert GT.run_ok(amd, "nvidia") == (False, "gt.tune.wrong_gpu")
    intel = dict(state="done", result=dict(idle_gpu="NVIDIA P106-100", renderer="Intel(R) HD Graphics 4000"))
    assert GT.run_ok(intel, "amd") == (False, "gt.tune.wrong_gpu")
    monkeypatch.setattr(GT.SESSION, "tuner", GT.DemoTuner("amd"))  # сторінка перевірки викликає без vendor
    assert GT.run_ok(amd) == (True, "")


# ───────── підсумок GPU-тесту ─────────
def test_final_result_survives_a_locked_file(monkeypatch, tmp_path):
    out, real, n = str(tmp_path / "r.json"), os.replace, [0]

    def busy(a, b):
        n[0] += 1
        if n[0] <= 2:
            raise PermissionError(5, "Access is denied")
        real(a, b)
    monkeypatch.setattr(os, "replace", busy)
    GB._write(out, dict(state="done"), final=True)
    with open(out, encoding="utf-8") as f:
        assert json.load(f)["state"] == "done"


CHILD = r"""
import json, os, sys
sys.path[:0] = [sys.argv[1]]
import optimax_path
from PyQt6 import QtOpenGL
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QRasterWindow
class Win(QRasterWindow):  # вікно без OpenGL: initializeGL викликається, як у QOpenGLWindow, після показу
    def showEvent(self, e):
        QTimer.singleShot(0, self.initializeGL)
    def context(self):
        return self
QtOpenGL.QOpenGLWindow = Win
import gpubench as GB
def boom(*_a):
    raise RuntimeError("GLSL: boom")
GB.GL = boom
GB.run_child(["x", "--out=" + sys.argv[2]])
"""


def test_scene_error_is_not_reported_as_cancelled(tmp_path):
    pytest.importorskip("PyQt6.QtOpenGL")
    script, out = tmp_path / "child.py", tmp_path / "out.json"
    script.write_text(CHILD, encoding="utf-8")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", APPDATA=str(tmp_path))
    p = subprocess.run([sys.executable, str(script), ROOT, str(out)], env=env, timeout=90,
                       capture_output=True, text=True)
    res = json.loads(out.read_text(encoding="utf-8"))
    assert (res["state"], res.get("error")) == ("error", "GLSL: boom"), p.stderr[-800:]


# ───────── кеш шейдерів ─────────
def test_locked_cache_leaves_previous_backup_visible(monkeypatch, tmp_path):
    old = tmp_path / "b" / "100" / "0"
    old.mkdir(parents=True)
    (old / "x.bin").write_bytes(b"1234")
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "busy.bin").write_bytes(b"1")

    def locked(*_a):
        raise PermissionError(32, "in use")
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(GD, "backup_dir", lambda: str(tmp_path / "b"))
    monkeypatch.setattr(GD, "shader_dirs", lambda: [str(cache)])
    monkeypatch.setattr(GD, "_safe_cache_dir", lambda _p: True)
    monkeypatch.setattr(GD.shutil, "move", locked)
    r = GD.shader_backup_clear(quiet)
    assert (r["moved"], r["skipped"]) == (0, 1) and (cache / "busy.bin").exists()
    assert GD.last_backup()["ts"] == 100


# ───────── майнінгова карта: режим гри й захист ─────────
GAME = dict(name="Old", dir=r"C:\G\Old", risk="", exes=[dict(path=r"C:\G\Old\old.exe", api="dx9", arch="x86")])


def _with_layer(journal):
    tid = MG.layer_id("dxvk", r"C:\G\Old")
    journal.put(tid, [{"t": "file", "p": r"C:\G\Old\d3d9.dll", "b": None}], title="DXVK", group="game")
    return tid


def test_mode_is_not_applied_when_layer_could_not_be_removed(journal, cfg, monkeypatch):
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "_rollback", lambda undo, *_a: list(undo))  # гра запущена — файли зайняті
    tid = _with_layer(journal)
    MG.set_profile(GAME, mode="auto")
    r = MG.apply_mode(GAME, "original", quiet, {"mining_gpu": "P106-100"})
    assert journal.has(tid) and r.get("fail") and r.get("rolled_back")
    assert MG.current_mode(GAME) == "auto"
    assert MG.reset_game(GAME, quiet).get("fail") and MG.profile(GAME).get("mode") == "auto"
    monkeypatch.setattr(E, "_rollback", lambda *_a: [])  # гру закрили — тепер вдається
    assert not MG.apply_mode(GAME, "original", quiet, {"mining_gpu": "P106-100"}).get("fail")
    assert MG.current_mode(GAME) == "original" and not journal.has(tid)


def test_crash_guard_waits_while_another_change_runs(journal, cfg, monkeypatch):
    _with_layer(journal)
    cfg["mining"] = dict(cfg["mining"] or {}, guard_seen=100)
    struck = []
    monkeypatch.setattr(MG, "_strike", lambda g, *_a: struck.append(g["name"]) or {})
    crash = [dict(ts=200, app="old.exe")]
    assert MG._LOCK.acquire(blocking=False)
    try:
        assert MG._int("5") == 5
        assert MG.guard_scan(quiet, {}, crashes=crash, games=[GAME]) == {"acted": []}
    finally:
        MG._LOCK.release()
    assert not struck and cfg["mining"]["guard_seen"] == 100  # збій перевіримо наступного разу
    MG.guard_scan(quiet, {}, crashes=crash, games=[GAME])
    assert struck == ["Old"] and cfg["mining"]["guard_seen"] == 200
