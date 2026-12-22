"""7.6: чесна картка «Мій ПК» (похибка, головна відеокарта), відкат реєстру, який уже повернули, PrtSc і Win через
Raw Input, частота миші за VID/PID, «Готовність до ігор», «Що обмежує FPS», потоки гри, автозапуск Steam, пріоритет
переривань і нижчий пріоритет фону в режимі гри."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, cases

sys.path.insert(0, ROOT)
import engine as E  # noqa: E402
import features as F  # noqa: E402


# ── картка «Мій ПК» ──
def test_main_gpu_is_discrete_not_first():
    import hardware as H
    hw = {"gpus": [("Intel(R) UHD Graphics 770", 2.0), ("AMD Radeon RX 7800 XT", 16.0)]}
    assert H.main_gpu(hw) == "AMD Radeon RX 7800 XT"
    assert H.main_gpu({"gpus": [("Intel(R) UHD Graphics 770", 2.0)]}) == "Intel(R) UHD Graphics 770"
    assert H.main_gpu({}) == ""


def test_share_card_hides_gain_within_noise():
    import sharecard as SC
    old = (F.CFG["smart_last"], F.CFG["fps_tests"], F.CFG["bench"])
    try:
        F.CFG["fps_tests"], F.CFG["bench"] = {}, []
        # звіт користувача: GPU-тест 788 → 825 (+4.7 %) при похибці 5 % — це не приріст
        F.CFG["smart_last"] = {"base": {"avg": 788}, "final": {"avg": 825}, "measures": 8, "removed": [],
                               "significant": False, "margin": 5.0}
        h = SC.hero_candidates()[0]
        assert h["same"] and h["noise"] == 5.0
        F.CFG["smart_last"] = {"base": {"avg": 100}, "final": {"avg": 101}, "measures": 8, "removed": []}
        assert SC.hero_candidates()[0]["same"]  # без відомої похибки — щонайменше 2 %
        F.CFG["smart_last"] = {"base": {"avg": 100}, "final": {"avg": 115}, "measures": 8, "removed": [],
                               "significant": True, "margin": 3.0}
        assert not SC.hero_candidates()[0]["same"]
    finally:
        F.CFG["smart_last"], F.CFG["fps_tests"], F.CFG["bench"] = old


# ── відкат реєстру ──
def test_undo_reg_already_restored_is_done(monkeypatch):
    """Після «Відновлення системи» значення вже початкове: відкат не пише (і не падає на захищеному розділі)."""
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "reg_get", lambda p, n: (4, 1))

    def denied(*_a):
        raise PermissionError(5, "Access is denied")
    monkeypatch.setattr(E, "reg_set", denied)
    E._undo_record({"t": "reg", "p": r"HKLM\SOFTWARE\Policies\Microsoft\Dsh", "n": "AllowNewsAndInterests",
                    "old": [4, 1]}, lambda *_: None)


def test_undo_reg_restores_exact_case(monkeypatch):
    """CI (set_photo_viewer): «SOFTWARE\\…» замість «Software\\…» — не «вже як було», відкат має записати точне."""
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "reg_get", lambda p, n: (1, r"SOFTWARE\X"))
    wrote = []
    monkeypatch.setattr(E, "reg_set", lambda p, n, v, t: wrote.append(v))
    E._undo_record({"t": "reg", "p": r"HKLM\SOFTWARE\RegisteredApplications", "n": "Windows Photo Viewer",
                    "old": [1, r"Software\X"]}, lambda *_: None)
    assert wrote == [r"Software\X"]


def test_undo_reg_denied_is_readable(monkeypatch):
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "reg_get", lambda p, n: (4, 0))

    def denied(*_a):
        raise PermissionError(5, "Access is denied")
    monkeypatch.setattr(E, "reg_set", denied)
    try:
        E._undo_record({"t": "reg", "p": r"HKLM\SOFTWARE\Policies\Microsoft\Dsh", "n": "AllowNewsAndInterests",
                        "old": [4, 1]}, lambda *_: None)
    except RuntimeError as e:
        assert "PermissionError" not in str(e) and "AllowNewsAndInterests" in str(e)
    else:
        raise AssertionError("denied write must stay a failed step")


# ── клавіатура й миша ──
def test_raw_keys_prtsc_and_win():
    import mousetools as MT
    assert MT.raw_key(0x2C, 0) == (0x137, True)  # PrtSc натиснуто
    assert MT.raw_key(0x2C, MT.RI_KEY_BREAK) == (0x137, False)
    assert MT.raw_key(0x5B, 0) == (0x15B, True) and MT.raw_key(0x5C, 1) == (0x15C, False)
    assert MT.raw_key(0x41, 0) is None  # решту дає Qt — не подвоюємо


def test_vidpid_from_raw_path():
    import mousetools as MT
    assert MT.parse_vidpid(r"\\?\HID#VID_24AE&PID_4057&MI_00#7&2b6&0&0000#{378de44c}") == (0x24AE, 0x4057)
    assert MT.parse_vidpid("") == (None, None)


def test_measured_rate_by_device():
    import pages_mouse as PM

    class P:
        ms = {"devices": [{"vid": 1, "pid": 2}, {"vid": 3, "pid": 4}], "hz_by_dev": {(3, 4): 1000},
              "poll": {"ok": True, "nearest": 500, "vid": 1, "pid": 2}}
    assert PM._measured(P, {"vid": 3, "pid": 4}) == 1000  # з поля руху
    assert PM._measured(P, {"vid": 1, "pid": 2}) == 500  # з тесту частоти — саме цієї миші
    P.ms["poll"] = {"ok": True, "nearest": 500, "vid": 9, "pid": 9}
    assert PM._measured(P, {"vid": 1, "pid": 2}) is None  # рухали іншою мишею — чужої частоти не показуємо


# ── «Готовність до ігор» ──
def test_gameready_runtimes_and_cache():
    import gameready as GR
    rows = GR.check_runtimes()
    assert [r["id"] for r in rows] == list(GR.RUNTIMES)
    for r in rows:
        assert r["st"] in GR.LEVELS
        if r["fix"] and r["fix"][0] == "winget":
            assert r["fix"][1] in GR.PKG.values()
    res = GR.run_check(lambda *_: None, [{"id": "xmp", "level": "warn"}, {"id": "trim", "level": "warn"}])
    assert res["checks"] == ["xmp:warn"]
    assert GR.issues_count(res) == sum(r["st"] in ("warn", "bad") for r in rows) + 1
    # підкинутий settings.json: невідомі id і «пакети» відкидаються
    bad = {"rows": [{"id": "vc64", "st": "warn", "fix": ["winget", "Evil.Package"]},
                    {"id": "../x", "st": "ok"}], "checks": [1, "xmp:warn"], "ts": "x"}
    c = GR.from_cache(bad)
    assert [r["id"] for r in c["rows"]] == ["vc64"] and c["rows"][0]["fix"] == ("winget", GR.PKG["vc64"])
    assert c["checks"] == ["xmp:warn"] and c["ts"] == 0


# ── «Що обмежує FPS» ──
@cases("gpu,core,cpu,want", ((97, 55, 30, "gpu"), (62, 95, 45, "cpu"), (45, 50, 30, "cap"), (5, 8, 6, "idle"),
                             (82, 80, 50, "mixed")))
def test_bottleneck_verdict(gpu, core, cpu, want):
    import bottleneck as BN
    assert BN.verdict(gpu, core, cpu) == want


def test_bottleneck_uses_busiest_core():
    """14 потоків, ігрове ядро 100 %, решта простоює: загальне — низьке, а висновок — процесор."""
    import bottleneck as BN
    s = [{"gpu": 60.0, "cores": [100.0] + [10.0] * 13} for _ in range(10)]
    r = BN.summarize(s)
    assert r["verdict"] == "cpu" and r["cpu"] < 20 and r["core"] == 100
    assert BN.core_busy([(0, 0), (0, 0)], [(50, 100), (100, 100)]) == [50.0, 0.0]
    assert BN.from_cache({"verdict": "rm -rf"}) is None
    assert BN.from_cache({"verdict": "gpu", "gpu": "x", "n": True})["gpu"] == 0


# ── потоки гри ──
def test_game_threads_profile():
    import gameprof as GP
    p = GP.clean({"threads": "no_cpu0", "delay": 30})
    assert p["threads"] == "no_cpu0" and p["delay"] == 30 and GP.is_set(p)
    p = GP.clean({"threads": "realtime", "delay": 10**6})
    assert p["threads"] == "keep" and p["delay"] == 0
    m = GP.affinity_mask("no_cpu0")
    assert m and not m & 1
    assert GP.affinity_mask("keep") is None
    assert "keep" in GP.available_threads()


# ── Steam ──
def test_steam_settings_urls_whitelisted():
    import steamopt as ST
    assert ST.settings_url("ingame") == "steam://settings/ingame"
    assert ST.settings_url("../../evil") == "steam://open/settings"
    t = ST.autostart_tweak()
    assert t.ops == [("regdel", ST.RUN_KEY, "Steam")] and t.reversible


# ── пріоритет переривань ──
def test_irq_prio_tweak_values():
    import hardware as H
    t = H.irq_prio_tweak({"id": r"PCI\VEN_1002&DEV_747E\4&1", "name": "RX 7800 XT"}, 3)
    assert t.ops[0][2] == "DevicePriority" and t.ops[0][3] == 3 and t.reboot
    try:
        H.irq_prio_tweak({"id": "x", "name": "y"}, 7)
    except ValueError:
        pass
    else:
        raise AssertionError("only 1–3")


# ── режим гри: тихіший фон ──
def test_bg_low_in_profiles_and_restore_is_guarded():
    assert "bg_low" in F.BOOST_KEYS
    assert all(p.get("bg_low") for p in F.BOOST_PROFILES.values())
    assert "discord.exe" not in {n.lower() for n in F.BG_LOW}  # голос не чіпаємо


# ── анонімні результати тестів ──
def test_stats_off_without_relay_and_consent(monkeypatch):
    import telemetry as TM
    asked = []

    class Main:
        hw = {}
    monkeypatch.setattr(TM, "RELAY_URL", "")
    TM.offer(Main(), "smart", {"base": {"avg": 1}, "final": {"avg": 2}})
    assert not TM.enabled() and F.CFG["share_results"] is None  # без ретранслятора — навіть не питаємо
    monkeypatch.setattr(TM, "RELAY_URL", "https://relay.example/v1/result")
    import ui_kit as UK
    monkeypatch.setattr(UK.Ask, "ask", staticmethod(lambda *a, **k: asked.append(a[2]) or False))
    sent = []
    monkeypatch.setattr(TM, "send", lambda p, log=None: sent.append(p))
    try:
        TM.offer(Main(), "smart", {"base": {"avg": 788}, "final": {"avg": 825}, "margin": 5.0, "significant": False})
        assert len(asked) == 1 and '"cpu"' in asked[0] and F.CFG["share_results"] is False and not sent
        TM.offer(Main(), "smart", {"base": {"avg": 788}, "final": {"avg": 825}})
        assert len(asked) == 1 and not sent  # відмову пам'ятаємо — більше не питаємо
        TM.set_consent(True)
        TM.offer(Main(), "smart", {"base": {"avg": 788}, "final": {"avg": 825}})
        assert len(sent) == 1
    finally:
        F.CFG["share_results"] = None


def test_stats_payload_is_anonymous():
    import json
    import telemetry as TM
    hw = {"cpu": "Intel(R) Core(TM) i5-14600K", "gpus": [("Intel UHD Graphics 770", 2), ("AMD Radeon RX 7800 XT", 16)],
          "ram_gb": 31.8, "build": 26300, "user": "Richard", "pc_name": "DESKTOP-RICHARD"}
    p = TM.payload("smart", hw, {"base": {"avg": 788, "low1": 600}, "final": {"avg": 825, "low1": 610},
                                 "game": r"C:\Users\Richard\Games\cs2.exe", "margin": 5.0, "significant": False,
                                 "removed": ["timer_res", "../../x"], "kept": ["a", "b"], "measures": 8})
    raw = json.dumps(p, ensure_ascii=False)
    assert "Richard" not in raw and "DESKTOP" not in raw and "Users" not in raw
    assert p["game"] == "cs2.exe" and p["gpu"] == "AMD Radeon RX 7800 XT" and p["ram"] == 32 and p["os"] == 26300
    assert p["removed"] == ["timer_res"] and p["kept"] == 2 and p["pct"] == 4.7
    assert set(p) <= {"v", "app", "os", "cpu", "gpu", "ram", "kind", "game", "mode", "before", "after", "pct",
                      "margin", "sig", "measures", "removed", "kept", "res", "reverted", "laptop", "ac"}
    assert TM.payload("fps", hw, {"before": {"avg": 100}}) is None  # нема «після» — нічого
    assert TM.payload("evil", hw, {}) is None
    b = TM.payload("bench", hw, {"score": 12345, "delta": 2.5, "preset": "1080p"})
    assert b["after"] == {"score": 12345.0} and b["pct"] == 2.5



def test_stats_79_laptop_verdict_and_worker():
    """7.9: ноутбук і живлення, вердикт, відкочені зміни; записи нової й старої версій проходять ретранслятор."""
    import json
    import shutil
    import subprocess
    import telemetry as TM
    import power as PW
    from pathlib import Path
    hw = {"cpu": "Intel Core Ultra 7 255HX", "gpus": [("NVIDIA GeForce RTX 5060 Laptop GPU", 8)], "ram_gb": 32,
          "build": 26100, "laptop": True}
    p = TM.payload("smart", hw, {"base": {"avg": 100, "low1": 60}, "final": {"avg": 57, "low1": 40}, "margin": 4.0,
                                 "significant": True, "result": "unexplained", "reverted": 34, "kept": [],
                                 "measures": 6})
    assert p["laptop"] is True and p["ac"] is PW.on_ac() and p["res"] == "unexplained" and p["reverted"] == 34
    d = TM.payload("fps", dict(hw, laptop=False), {"before": {"avg": 100, "runs": 3}, "after": {"avg": 70, "runs": 3},
                                                   "game": "cs2.exe"})
    assert d["laptop"] is False and "ac" not in d and d["res"] == "worse" and d["sig"] is True and d["pct"] == -30.0
    node = shutil.which("node")
    if not node:
        return
    src = (Path(__file__).resolve().parents[1] / "tools/stats-relay/worker.js").read_text(encoding="utf-8")
    old = {k: v for k, v in p.items() if k not in ("res", "reverted", "laptop", "ac")}
    js = src.replace("export default", "const worker =") + (
        "\nfor (const p of " + json.dumps([p, d, old]) + ") console.log(message(validate(p)) + '\\n====');")
    out = subprocess.run([node, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr
    new, desk, legacy = out.stdout.split("====")[:3]
    assert "Ноутбук" in new and "(-43%)" in new and "відкочено 34" in new and "❌ гірше" in new
    assert "Ноутбук" not in desk and "гірше" in desk and "Ноутбук" not in legacy and "undefined" not in legacy


def test_stats_send_retries_only_temporary_errors(monkeypatch):
    import urllib.error
    import telemetry as TM
    calls = []
    todo = []

    def fake(req, timeout=0):
        calls.append(1)
        raise todo.pop(0)
    monkeypatch.setattr(TM, "RETRY_S", (0, 0))
    monkeypatch.setattr(TM.E, "IS_WIN", True)
    monkeypatch.setattr(TM.E, "DRY_RUN", False)
    monkeypatch.setattr(TM.urllib.request, "urlopen", fake)

    def tries(*errors):
        calls.clear()
        todo[:] = errors
        TM.send({"v": 1}).join(10)
        return len(calls)

    def http(code):
        return urllib.error.HTTPError(TM.RELAY_URL, code, "x", {}, None)
    try:
        TM.set_consent(False)
        assert tries(OSError()) == 0  # без згоди — жодного запиту
        TM.set_consent(True)
        assert tries(*[urllib.error.URLError("no net")] * 3) == 3
        assert tries(http(502), http(422)) == 2  # формат відхилено — далі не пробуємо
        assert tries(TimeoutError()) == 1  # запис міг дійти — без дубля
    finally:
        F.CFG["share_results"] = None


def test_fn_lights_from_media_keys():
    import mousetools as MT
    import pages_mouse as PM
    assert MT.raw_key(0xAD, 0) == (0x2AD, True) and MT.raw_key(0xAF, MT.RI_KEY_BREAK) == (0x2AF, False)
    codes = {k[5] for k in PM.KEYS}
    assert MT.FN_SC in codes and 0x2AD in codes and 0x15C not in codes
    st = PM.KeyState()
    st.press(0x2AE, 0.0)
    assert MT.FN_SC in st.down and MT.FN_SC in st.tested and st.max_down == 1
    st.release(0x2AE, 0.1)
    assert MT.FN_SC not in st.down and MT.FN_SC in st.tested
    assert PM.key_label(0x2B3) == "Fn + Play" and PM.key_label(0x15C) == "Win"


def test_overlay_fps_from_frame_times_not_arrival():
    """7.6: рядки PresentMon приходять пачками — FPS рахується з часу кадрів, а не з моменту читання."""
    import overlay as OV
    burst = [(100.0, 16.6)] * 60  # 60 кадрів по 16.6 мс прочитано за одну мить
    assert 59 <= OV.window_stats(burst, 100.2)["fps"] <= 61
    assert OV.window_stats(burst, 102.0)["fps"] == 0  # давно нічого — гра не малює


def test_overlay_windowed_game_from_game_folder():
    import overlay as OV
    mon = (0, 0, 1920, 1080)
    g = dict(exe="indie.exe", path=r"D:\SteamLibrary\steamapps\common\Indie\indie.exe", rect=(100, 50, 1700, 1000),
             monitor=mon, full=False)
    assert OV.is_game(g, set(), {})
    assert not OV.is_game(dict(g, rect=(0, 0, 800, 600)), set(), {}), "мале вікно — не гра"
    assert not OV.is_game(dict(g, path=r"C:\Tools\indie.exe"), set(), {})
    assert not OV.is_game(dict(g, exe="riotclientux.exe", path=r"C:\Riot Games\Riot Client\RiotClientUx.exe"),
                          set(), {}), "лаунчер — не гра"


def test_overlay_keeps_stream_on_alt_tab(monkeypatch):
    """7.6: Alt+Tab ховає лише вікно; PresentMon не перезапускається, поки гра жива."""
    import engine as E
    import overlay as OV
    import overlay_ui as OU
    from PyQt6.QtCore import QObject

    class FakeStream:
        stopped = False
        alive_game = True

        def game_alive(self):
            return self.alive_game

        def stop(self):
            self.stopped = True

    ctl = OU.OverlayController(QObject())
    st = FakeStream()
    ctl.game, ctl.stream = dict(pid=42, exe="game.exe"), st
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(OV, "foreground", lambda: dict(pid=7, exe="explorer.exe", full=True))
    ctl._tick()
    assert not st.stopped and ctl.game.get("pid") == 42 and ctl.stream is st
    st.alive_game = False
    ctl._tick()
    assert st.stopped and ctl.stream is None and ctl.game == {}


def test_winkey_block_only_real_win_in_game():
    import winkey as WK
    assert WK.should_block(0x5B, 0, True) and WK.should_block(0x5C, 0, True)
    assert not WK.should_block(0x5B, 0, False), "поза грою Win працює"
    assert not WK.should_block(0x5B, WK.LLKHF_INJECTED, True), "програмні натискання не чіпаємо"
    assert not WK.should_block(0x41, 0, True)
    assert F.CFG["booster"].get("winkey") is False and "winkey" not in F.BOOST_KEYS
    b = WK.Blocker(probe=lambda: True)
    assert b.front is False  # гачок лише читає прапорець; рахує його окремий потік _watch
    import engine as E
    if E.IS_WIN:  # справжня Windows (CI): гачок ставиться й знімається
        assert b.start() is True and b.active
        b.stop()
        assert not b.active
    else:
        assert b.start() is False and not b.active  # поза Windows гачка немає


def test_gameready_cache_keeps_fix_buttons():
    """Аудит 7.6: кеш не губить кнопки підкачки й .NET."""
    import gameready as GR
    raw = {"rows": [{"id": "pagefile", "st": "warn", "value": "off"}, {"id": "dotnet", "st": "warn"},
                    {"id": "vc64", "st": "warn"}, {"id": "dx9", "st": "ok"}], "checks": [], "ts": 1}
    fx = {r["id"]: r["fix"] for r in GR.from_cache(raw)["rows"]}
    assert fx["pagefile"][0] == "settings" and fx["dotnet"][0] == "url" and fx["vc64"] == ("winget", GR.PKG["vc64"])
    assert fx["dx9"] is None


def test_bottleneck_no_gpu_gives_no_verdict(monkeypatch):
    """Аудит 7.6: без завантаження відеокарти — помилка, а не вигаданий «процесор»."""
    import bottleneck as BN
    import engine as E
    import sensors as SN

    class Hub:
        def __init__(self, hw):
            pass

        def read(self):
            return [{"id": "gpu0.load", "gkind": "gpu", "value": None}]

        def close(self):
            pass

    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(SN, "Hub", Hub)
    monkeypatch.setattr(BN, "core_times", lambda: [(0, 0)] * 4)
    monkeypatch.setattr(BN, "SAMPLE_S", 0)
    assert BN.measure({}, lambda *_: None, seconds=2, wait=0) == {"error": "no_gpu"}


def test_overlay_not_over_vm_or_rdp():
    import overlay as OV
    for exe in ("virtualboxvm.exe", "mstsc.exe", "vmware.exe"):
        assert not OV.is_game(dict(exe=exe, full=True), set(), {})


def test_ui_scale_only_known_values():
    old = F.CFG["ui_scale"]
    try:
        for bad in (175, "150", True, None, -5):
            F.CFG["ui_scale"] = bad
            assert F.ui_scale() == 100
        env = {}
        F.CFG["ui_scale"] = 125
        F.apply_ui_scale(env)
        assert env == {"QT_SCALE_FACTOR": "1.25"}
        env = {"QT_SCALE_FACTOR": "2"}  # свою змінну користувача не чіпаємо
        F.apply_ui_scale(env)
        assert env["QT_SCALE_FACTOR"] == "2"
        F.CFG["ui_scale"] = 100
        env = {}
        F.apply_ui_scale(env)
        assert env == {}
    finally:
        F.CFG["ui_scale"] = old
