"""Повний аудит 7.9, src/gpu: ігри на майнінговій карті (Mafia: Definitive Edition), вибір карти, GPU-тест,
тюнінг, оверлей. Залізо й Windows — підмінені."""
import os
import sys
import tempfile
import time

import pytest

from _pe import write_pe
from _util import ROOT  # noqa: F401 — шляхи модулів
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import engine as E
import features as F
import gpuinfo as GI
import mining as MG
import monitor as MON

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="підмінені реєстр і залізо")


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


def _game(root, exes):
    """exes: {відносний шлях: імпорт}."""
    for rel, imps in exes.items():
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        write_pe(os.path.join(root, rel), *imps)
    return dict(name="G", store="steam", dir=str(root), risk="", anticheat="", exes=MG.scan_exes(str(root)))


@pytest.fixture
def layer(monkeypatch):
    info = dict(version="1", dir="/x", arch={"x64": {n: n for n in ("d3d9.dll", "d3d11.dll", "dxgi.dll")}})
    monkeypatch.setattr(MG, "layer_info", lambda _k: info)
    monkeypatch.setattr(MG, "probe_summary", dict)


# ───────── MF1: захист від вильотів ─────────
def test_crash_is_matched_by_full_path_and_keeps_plain_assignment(journal, cfg, monkeypatch, tmp_path):
    a = _game(tmp_path / "a", {"launcher.exe": ()})
    b = _game(tmp_path / "b", {"launcher.exe": ()})
    cfg["mining"] = {"guard_seen": int(time.time()) - 100}
    monkeypatch.setattr(MG, "touched", lambda g: True)
    struck = []
    real = MG._strike
    monkeypatch.setattr(MG, "_strike", lambda g, *x: struck.append(g["dir"]) or {})
    crash = [dict(ts=int(time.time()), app="launcher.exe", path=b["exes"][0]["path"].upper())]
    MG.guard_scan(quiet, {}, crashes=crash, games=[a, b])
    assert struck == [b["dir"]]
    monkeypatch.setattr(MG, "_apply", lambda *x: pytest.fail("призначення без шарів не чіпаємо"))
    assert real(a, "crash", "app", int(time.time()), quiet, {}) == {}
    assert "Properties[10]" in MG.APP_CRASH_PS


# ───────── MF2: чужі параметри у «Графіці» ─────────
def test_line_without_gpu_choice_is_free_and_other_keys_survive(journal, monkeypatch):
    values = {"v": "SwapEffectUpgradeEnable=1;"}
    monkeypatch.setattr(E, "reg_get", lambda p, n: ("sz", values["v"]) if p == E.DX_PREF else None)
    for v, state in (("SwapEffectUpgradeEnable=1;", "free"), ("GpuPreference=0;", "free"),
                     ("GpuPreference=1;", "user"), ("AutoHDREnable=0;GpuPreference=2;", "user")):
        values["v"] = v
        assert MG.exe_state("C:\\g\\a.exe") == state, v
    op = MG.gpu_tweak("G", "C:\\g\\a.exe", "P106").ops[0]
    assert op[0] == "kv" and op[3:] == ("GpuPreference", "2")


# ───────── MF3: API гри ─────────
def test_opengl32_does_not_override_directx11(tmp_path):
    p = write_pe(str(tmp_path / "a.exe"), "d3d11.dll", "dxgi.dll", "opengl32.dll")
    assert MG.classify(p)["api"] == "dx11"


def test_dxvk_mode_covers_own_exe_with_unknown_api(journal, cfg, layer, monkeypatch, tmp_path):
    g = _game(tmp_path / "m", {"mafiadefinitiveedition.exe": ("kernel32.dll",), "launcher.exe": ("kernel32.dll",),
                               "2K/LauncherPatcher.exe": ("kernel32.dll",)})
    p = MG.plan(g, "dxvk")
    assert not p["blocked"] and list(p["dxvk"]) == [g["dir"]]
    assert p["dxvk"][g["dir"]][1] == ["d3d11.dll", "dxgi.dll"]
    # шар у папці exe з API «other» видно для відкату
    monkeypatch.setattr(journal, "has", lambda i: i == MG.layer_id("dxvk", g["dir"]))
    assert MG.layer_folders_on(g, "dxvk") == [g["dir"]]


def test_dxvk_mode_without_any_target_is_blocked_not_applied(cfg, layer, tmp_path):
    g = _game(tmp_path / "v", {"game.exe": ("vulkan-1.dll",)})
    assert MG.plan(g, "dxvk")["blocked"] == [("dxvk", ["arch"])]


# ───────── MF4: порада ─────────
def test_recommends_dxvk_after_check_shows_integrated(journal, cfg, tmp_path):
    g = _game(tmp_path / "d", {"game.exe": ("d3d11.dll",)})
    assert MG.recommend(g)["mode"] == "native"
    MG.set_profile(g, checks=[dict(verdict="igpu", mode="native")])
    assert MG.recommend(g) == dict(mode="dxvk", why=["igpu"])


def test_mafia_definitive_edition_is_in_the_database(cfg, tmp_path):
    g = _game(tmp_path / "m", {"launcher.exe": (), "mafiadefinitiveedition.exe": ("d3d11.dll",)})
    rec = MG.recommend(g)
    assert rec == dict(mode="dxvk", why=["db"])


# ───────── MF5: перевірка рендерингу ─────────
def test_check_prefers_the_process_that_renders_on_the_mining_card(monkeypatch):
    nv = "0x0_0x1"
    igpu = [("d3d11.dll", "C:\\Windows\\a"), ("igd10umd64.dll", "x")]
    dgpu = [("d3d11.dll", "C:\\Windows\\a"), ("nvwgf2umx.dll", "x")]

    class Mon:
        def sample(self, _p, _fg):
            return dict(fg=True, eng={nv: {"3d": 97.0, "copy": 1.0, "other": 0}}, vram={}, shared={})

        def close(self):
            pass

    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(GI, "pids_of", lambda _n: {1, 2})
    monkeypatch.setattr(GI, "RenderMonitor", Mon)
    monkeypatch.setattr(GI, "guarded", lambda _pid: False)
    monkeypatch.setattr(GI, "process_modules", lambda pid: igpu if pid == 1 else dgpu)
    monkeypatch.setattr(GI.time, "sleep", lambda _s: None)
    monkeypatch.setattr(MON, "foreground_process", lambda: "game.exe")
    monkeypatch.setattr(MON, "foreground_pid", lambda: 1)
    assert GI.check({"game.exe"}, nv, 2)["verdict"] == "mining"


# ───────── G2: античит глибоко в папці гри ─────────
def test_deep_anticheat_blocks_layers(cfg, layer, tmp_path):
    g = _game(tmp_path / "ark", {"ShooterGame/Binaries/Win64/ShooterGame.exe": ("d3d11.dll",)})
    be = tmp_path / "ark/ShooterGame/Binaries/Win64/BattlEye"
    be.mkdir()
    (be / "BEService_x64.exe").write_bytes(b"x")
    MG._AC_SEEN.clear()
    p = MG.plan(g, "dxvk")
    assert not p["dxvk"] and p["blocked"] == [("dxvk", ["anticheat"])]


# ───────── Xbox / Game Pass ─────────
def test_xbox_games_are_found(tmp_path):
    c = tmp_path / "XboxGames" / "Forza" / "Content"
    c.mkdir(parents=True)
    (c / "MicrosoftGame.Config").write_text("x")
    (tmp_path / "XboxGames" / "GameSave").mkdir()
    assert MG.xbox_games([str(tmp_path)]) == [dict(name="Forza", store="other", dir=str(c))]


# ───────── G1: датчики без 2×20 мс на шині ─────────
def test_nvml_read_asks_pcie_throughput_only_on_demand():
    import gpubench as GB
    calls = []

    class Lib:
        def __getattr__(self, name):
            def fn(*_a):
                calls.append(name)
                return 3
            return fn

    nv = GB.Nvml()
    nv.lib = Lib()
    nv.read()
    assert "nvmlDeviceGetPcieThroughput" not in calls
    nv.read(pcie=True)
    assert calls.count("nvmlDeviceGetPcieThroughput") == 2


def test_sensor_loop_runs_until_stopped():
    import threading

    import gpubench as GB
    stop, seen = threading.Event(), []
    GB.sensor_loop(lambda: seen.append(1) or len(seen) == 3 and stop.set(), stop, 0)
    assert len(seen) == 3


# ───────── тюнінг відеокарти ─────────
import gputune as GT  # noqa: E402


class _Run:
    stopped = False

    def stop(self):
        self.stopped = True


@pytest.fixture
def tune(monkeypatch, cfg, journal, tmp_path):
    s = GT.Session()
    monkeypatch.setattr(GT, "SESSION", s)
    monkeypatch.setattr(GT, "_stock_path", lambda: str(tmp_path / "stock.json"))
    t = GT.DemoTuner("nvidia", "NVIDIA GeForce RTX 4070")
    monkeypatch.setattr(GT, "open_tuner", lambda *a: t)
    return s, t, cfg


def test_clean_exit_clears_apply_mark_only(tune):
    s, t, cfg = tune
    GT.mark_pending(cfg, t, "apply")
    GT.on_quit()
    assert "pending" not in GT.state(cfg)


def test_exit_during_autotune_restores_factory(tune):
    s, t, cfg = tune
    s.tuner = t
    GT.remember_original(cfg, t)
    t.offset_set(150)
    GT.mark_pending(cfg, t, "tune")
    st = GT.state(cfg)
    st["tuning"] = dict(key=t.key)
    GT.save_state(cfg, st)
    s.run = run = _Run()
    GT.on_quit()
    assert run.stopped and t.snapshot()["offset"] == 0
    assert not {"pending", "tuning"} & set(GT.state(cfg))


def test_startup_skips_profile_of_another_card(tune, monkeypatch):
    s, t, cfg = tune
    cfg["gpu_tune"] = dict(enabled=True, on_start=True, profile=dict(gpu="nvidia:0:Old card", verified=1, offset=150))
    monkeypatch.setattr(GT, "apply_profile", lambda *a: pytest.fail("чужий профіль"))
    assert GT.startup(cfg)["applied"] is False
    assert GT.state(cfg)["on_start"] is False


def test_same_card_under_another_name_keeps_the_session(tune, monkeypatch):
    s, t, cfg = tune
    s.tuner = t
    other = GT.DemoTuner("nvidia", "NVIDIA GeForce RTX 4070")
    monkeypatch.setattr(GT, "open_tuner", lambda *a: other)
    assert s.open("NVIDIA P106-100") is t


def test_amd_auto_fan_uses_trusted_stock_only(tune, monkeypatch):
    s, t, cfg = tune
    a = GT.DemoTuner("amd", "Radeon")
    a.caps["fan"]["mode"] = "native"
    s.tuner = a
    cfg["gpu_tune"] = dict(orig={a.key: dict(fan="підкинута крива")})
    sent = []
    monkeypatch.setattr(a, "restore", lambda snap: sent.append(snap) or True)
    monkeypatch.setattr(GT, "trusted_stock", lambda _t: dict(fan="заводська"))
    assert s.set_fans(cfg, "auto") and sent == [dict(fan="заводська")]


class _Lib:
    """NVML: ліміт 151.5 Вт, функція обмеження частоти є, архітектура — arch."""

    def __init__(self, arch):
        self.arch, self.limit = arch, 151500

    def nvmlDeviceGetArchitecture(self, _h, ref):
        ref._obj.value = self.arch
        return 0

    def nvmlDeviceGetPowerManagementLimitConstraints(self, _h, lo, hi):
        lo._obj.value, hi._obj.value = 60000, 151500
        return 0

    def nvmlDeviceGetPowerManagementDefaultLimit(self, _h, ref):
        ref._obj.value = 151500
        return 0

    def nvmlDeviceGetPowerManagementLimit(self, _h, ref):
        ref._obj.value = self.limit
        return 0

    def nvmlDeviceSetPowerManagementLimit(self, _h, mw):
        self.limit = mw.value
        return 0

    def nvmlDeviceGetMaxClockInfo(self, _h, _k, ref):
        ref._obj.value = 1911
        return 0

    def nvmlDeviceSetGpuLockedClocks(self, *_a):
        return 0


def _nvml(arch):
    t = GT.NvmlTuner.__new__(GT.NvmlTuner)
    GT.Tuner.__init__(t)
    t.name, t.h, t.fan_count, t._fans_set, t.lib = "P106-100", None, 0, set(), _Lib(arch)
    t.nv = type("N", (), {"ok": False})()
    t._probe()
    return t


def test_clock_cap_is_not_offered_on_pascal():
    assert "clock" not in _nvml(4).caps
    assert "clock" in _nvml(5).caps


def test_power_limit_rolls_back_to_the_milliwatt():
    t = _nvml(4)
    snap = t.snapshot()
    assert t.power_set(90) and t.lib.limit == 90000
    assert t.restore(snap) and t.lib.limit == 151500
    assert t.power_set(90) and t.reset() and t.lib.limit == 151500


def test_reset_of_a_card_that_is_gone_succeeds(monkeypatch):
    class Gone:
        def __init__(self, *a, **kw):
            pass

        def ok(self):
            return False

        def close(self):
            pass

    monkeypatch.setattr(GT, "NvmlTuner", Gone)
    monkeypatch.setattr(E, "pnp_devices", lambda *_a: [{"id": "PCI\\VEN_1002&DEV_1"}])
    assert GT.reset_main(["--vendor=nvidia", "--index=0"]) == 0
    monkeypatch.setattr(E, "pnp_devices", lambda *_a: [])
    assert GT.reset_main(["--vendor=nvidia", "--index=0"]) == 2


def test_luid_of_a_probe_from_before_reboot_is_dropped(monkeypatch, cfg):
    import gpuselect as GS
    pr = dict(ts=100, dxgi=[dict(name="AMD Radeon(TM) Graphics", luid="0x1", vendor_id=0x1002, device_id=1,
                                 subsys=1, vram_mb=512)])
    seen = []
    monkeypatch.setattr(GS, "plan", lambda t, ads, *a: seen.append(ads[0].get("luid")) or {})
    for boot in (0.0, 1000.0):
        monkeypatch.setattr(GI, "boot_time", lambda boot=boot: boot)
        GS.selection({}, pr, choice="auto")
    assert seen == ["0x1", ""]


# ───────── сторінка тюнінгу ─────────
def test_failed_verify_stops_fans_first_and_done_tune_restarts_them(tune, monkeypatch):
    import pages_gputune as PG
    s, t, cfg = tune
    monkeypatch.setattr(F, "CFG", cfg)
    order = []
    monkeypatch.setattr(PG.GT.SESSION, "stop_fans", lambda: order.append("stop"))
    monkeypatch.setattr(PG.GT, "restore_original", lambda *a: order.append("restore"))
    monkeypatch.setattr(PG, "_fill", lambda *a: None)

    class Any:
        def __getattr__(self, _n):
            return lambda *a, **kw: None

    page = type("P", (), dict(gt=dict(samples=[]), gt_progress=Any(), main=Any(), gt_result=Any()))()
    run = type("R", (), dict(cleanup=lambda self: None))()
    PG._verify_done(page, t, run, dict(state="error"))
    assert order == ["stop", "restore"]

    cfg["gpu_tune"] = dict(profile=dict(gpu=t.key, fan=dict(mode="curve", curve=[[40, 30], [80, 90]])))
    fans = []
    monkeypatch.setattr(PG.GT.SESSION, "set_fans", lambda _c, mode, *a: fans.append(mode))
    monkeypatch.setattr(PG, "label", lambda *a: None)
    monkeypatch.setattr(PG, "clear_layout", lambda *a: None)
    PG._finish_tune(page, type("T", (), dict(t=t, result=dict(how="done", value=30), _label=lambda s, v: ""))())
    assert fans == ["curve"]


# ───────── оверлей ─────────
import overlay as OV  # noqa: E402


def test_orphaned_overlay_etw_sessions_are_found():
    names = ["OptimaXOverlay123_1", "OptimaXOverlay45_2", "OptimaXNet45_1", "OptimaXOverlay7_1", "Other"]
    assert OV.orphan_sessions(names, {100123}, 7) == ["OptimaXOverlay45_2"]


def test_maximised_captioned_window_is_not_fullscreen():
    mon, over = (0, 0, 1920, 1080), (-8, -8, 1928, 1088)
    assert not OV.is_fullscreen(over, mon, True, OV.WS_CAPTION)
    assert OV.is_fullscreen(mon, mon, False, 0)
    assert OV.is_fullscreen(mon, mon, True, 0x80000000)  # WS_POPUP без заголовка


def test_session_is_not_written_through_a_link(monkeypatch, tmp_path):
    (tmp_path / "other").mkdir()
    os.symlink(tmp_path / "other", tmp_path / "sessions")
    monkeypatch.setattr(OV, "SESSIONS_DIR", str(tmp_path / "sessions"))
    with pytest.raises(OSError):
        OV.save_session(dict(start=1, game="a.exe"), [])
    assert not os.listdir(tmp_path / "other")


def test_no_module_snapshot_of_a_strict_anticheat_game():
    src = open(os.path.join(ROOT, "src", "ui", "overlay_ui.py"), encoding="utf-8").read()
    assert '"" if self._ac_strict(game) else OV.render_gpu' in src


def test_fan_apply_waits_for_other_changes(tune, monkeypatch):
    import threading

    import pages_gputune as PG
    s, t, cfg = tune
    s.tuner = t
    monkeypatch.setattr(F, "CFG", cfg)
    monkeypatch.setattr(PG.GT.SESSION, "set_fans", lambda *a: pytest.fail("інша зміна ще йде"))
    held, release = threading.Event(), threading.Event()

    def other():
        with E.CHANGE_LOCK:
            held.set()
            release.wait(5)

    th = threading.Thread(target=other)
    th.start()
    held.wait(5)
    btn = type("B", (), dict(isChecked=lambda self: True))()
    fixed = type("S", (), dict(value=lambda self: 50))()
    toast = type("M", (), dict(toast=lambda self, *a: None))()
    page = type("P", (), dict(gt_fan_mode=type("F", (), dict(btns=[btn]))(), gt_fixed=fixed, main=toast))()
    try:
        PG.apply_fans(page)
    finally:
        release.set()
        th.join()
