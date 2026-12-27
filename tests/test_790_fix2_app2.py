"""7.9 (аудит 2, застосунок): режим гри без записаного стану, перезапуск, «--check-crash», сон ПК, зіпсований
settings.json, імпорт профілю, запис через .tmp, ретранслятор статистики, підпис wingetcreate."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from _util import IS_WIN, ROOT, env_for, has_qt, skip, tail
import engine as E
import features as F
import guard as G
import library as LB
import transfer as TR
import updater as U

HOUR = 3600


def quiet(*_a):
    return None


@pytest.fixture
def cfg(monkeypatch, tmp_path):
    c = F.Config(str(tmp_path / "settings.json"))
    monkeypatch.setattr(F, "CFG", c)
    monkeypatch.setattr(F.BOOSTER, "cfg", c)
    monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / "back.json")))
    return c


def load(tmp_path, data):
    p = tmp_path / "s" / "settings.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(data), encoding="utf-8")
    return F.Config(str(p))


# ───────── 1. режим гри ─────────
@pytest.fixture
def boost(cfg, monkeypatch):
    cfg["booster"] = dict(cfg["booster"], kill=False, purge=False, timer=False, bg_low=False, services=True)
    done = []

    def run(cmd, *_a, **_k):
        done.append(cmd if isinstance(cmd, str) else " ".join(cmd))
        return 0, ""
    monkeypatch.setattr(E, "run", run)
    monkeypatch.setattr(E, "active_scheme", lambda: E.BALANCED)
    monkeypatch.setattr(E, "ensure_ultimate", lambda *_a, **_k: (done.append("ultimate"), (E.HIGH_PERF, False))[1])
    monkeypatch.setattr(F, "service_running", lambda s: s == "WSearch")
    monkeypatch.setattr(F, "_set_toasts", lambda v: done.append(f"toasts {v}") or True)
    monkeypatch.setattr(F, "boost_power_skip", lambda: "")
    return done


def changes(done):
    # «ultimate» і наступний powercfg — одна зміна: схема живлення
    return sorted({"plan" if c.startswith(("powercfg", "ultimate")) else c.split()[0] for c in done
                   if c.startswith(("sc stop", "powercfg", "toasts", "ultimate"))})


def full_disk(*_a, **_k):
    raise OSError(28, "No space left on device")


def test_game_mode_changes_nothing_it_could_not_undo(cfg, boost, monkeypatch):
    real = E.SF.remove_then_create
    monkeypatch.setattr(E.SF, "remove_then_create", full_disk)
    log = []
    res = F.BOOSTER.start(log.append)
    assert res["partial"] == 1 and changes(boost) == []
    assert sum("No space left" in s for s in log) == 1
    st = cfg["booster_state"]
    assert st["plan"] is None and st["dnd"] is None and st["services"] == []
    monkeypatch.setattr(E.SF, "remove_then_create", real)
    F.BOOSTER.stop(quiet)
    del boost[:]
    assert "partial" not in F.BOOSTER.start(quiet)
    assert len(changes(boost)) == 3, boost  # схема, служба, сповіщення
    F.BOOSTER.stop(quiet)


def test_briefly_locked_settings_do_not_weaken_game_mode(cfg, boost, monkeypatch):
    real, n = E.SF.remove_then_create, []

    def locked(*a, **k):
        n.append(1)
        if len(n) == 1:
            raise PermissionError(13, "locked")
        return real(*a, **k)
    monkeypatch.setattr(E.SF, "remove_then_create", locked)
    assert "partial" not in F.BOOSTER.start(quiet) and len(changes(boost)) == 3
    F.BOOSTER.stop(quiet)


def test_deferred_service_stop_needs_a_saved_state_too(cfg, boost, monkeypatch):
    F.BOOSTER.start(quiet, auto=True)
    del boost[:]
    monkeypatch.setattr(E.SF, "remove_then_create", full_disk)
    assert F.BOOSTER.finish_deferred(quiet)["partial"] == 1 and changes(boost) == []


# ───────── 7. запис settings.json ─────────
def test_save_never_writes_through_a_planted_hard_link(cfg, tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("чужий")
    os.link(victim, cfg.path + ".tmp")
    cfg["theme"] = "light"
    assert victim.read_text() == "чужий" and F.Config(cfg.path)["theme"] == "light"


def test_lone_surrogate_does_not_break_saving(cfg):
    cfg["opt_mode"] = "a\ud800"
    assert cfg.save_error is None and F.Config(cfg.path)["opt_mode"] == "a\ud800"


# ───────── 4. час гри ─────────
@pytest.fixture
def game(cfg, monkeypatch):
    monkeypatch.setattr(LB, "known_exes", lambda: {"g.exe": "G"})
    return LB.Tracker()


def play(t, start, end, live=("g.exe",)):
    out = [t.tick(set(live), now) for now in range(start, end + 1, 12)]
    return [r for r in out if r["started"] or r["ended"]]


def test_sleep_is_not_play_time(game):
    assert play(game, 100_000, 100_000 + 1200) == [{"started": ["g.exe"], "ended": []}]
    wake = 100_000 + 1200 + 9 * HOUR
    assert play(game, wake, wake + 600) == [], "та сама гра: без нових «запустилась» і «закрилась»"
    game.tick(set(), wake + 612)
    assert LB.play_time(["g.exe"]) == 1200 + 612 and LB.session_count(["g.exe"]) == 1


def test_game_closed_during_sleep_ends_at_the_last_check(game):
    play(game, 100_000, 101_200)
    assert game.tick(set(), 101_200 + 9 * HOUR)["ended"] == ["g.exe"]
    assert LB.play_time(["g.exe"]) == 1200


def test_clock_set_back_or_forward(game):
    play(game, 1_000_000, 1_001_200)
    play(game, 900_000, 900_600)
    assert game.saved >= 900_540, "збереження «гра ще працює» не чекає, доки годинник наздожене"
    play(game, 5_000_000, 5_000_600)
    game.tick(set(), 5_000_600)
    assert 2300 <= LB.play_time(["g.exe"]) <= 2400
    assert all(s["end"] >= s["start"] for s in LB.sessions())


def test_future_timestamps_are_due(cfg):
    now = 2_000_000_000
    far = now + 400 * 86400
    assert U.due({"last_try": far, "last_check": far}, now) and not U.due({"last_try": now - 5}, now)
    assert not U.due({"last_check": now - 60}, now)
    import time
    cfg["guard_state"] = {"ts": time.time() + 9e6, "os": G.os_fingerprint(), "reverted": []}
    cfg["library"] = {"v": LB.LIBRARY_V, "ts": time.time() + 9e6}
    cfg["game_exes"] = {"ts": time.time() + 9e6, "names": []}
    assert G.due() and LB.due() and F.game_exes_due()


# ───────── 5. форма settings.json ─────────
def test_malformed_nested_values_are_dropped(tmp_path):
    good = {"id": "x", "st": "ok", "head": ["hc.x", {}], "det": [["hc.y", {"n": 1}]], "fixes": []}
    c = load(tmp_path, {
        "guard_state": {"ts": 5, "reverted": [{}, ["a"], None, "ads_tips"]}, "trial": {"ts": 5, "ids": [[], "a"]},
        "cleaner": {"standby_mb": 1e308, "free_mb": 7}, "smart_pref": {"provider": "game", "game": [[]]},
        "crash_last": {"ts": 5, "incidents": [{"ts": 1e308, "kind": "bsod"}]},
        "health_last": {"ts": 5, "score": 1, "checks": [dict(good, det=[["hc.y", 3]])]},
        "gpu_probe": {"ts": 5, "dxgi": 1e308}, "net": {"dns": 1e308, "bb": {"idle": 3}, "ts": 5},
        "bench": [{"ts": float("nan")}, {"ts": 5, "low1": [[]], "avg": 60}], "maint_last": {"ts": -1e308},
        "game_fps": {"g.exe": [{"ts": 5, "avg": "x", "low1": 3}]},
        "play": {"totals": {"g.exe": float("inf"), "h.exe": 60}}})
    assert c["guard_state"]["reverted"] == ["ads_tips"] and c["trial"]["ids"] == ["a"]
    assert c["cleaner"]["free_mb"] == 256 and c["cleaner"]["standby_mb"] == 1024
    assert c["smart_pref"] == {"provider": "game", "game": None}
    assert c["crash_last"] is c["health_last"] is c["gpu_probe"] is c["maint_last"] is None
    assert c["net"] == {"bb": {"idle": 3}, "ts": 5} and c["bench"] == [{"ts": 5, "avg": 60}]
    assert c["game_fps"] == {"g.exe": [{"ts": 5, "low1": 3}]}


def test_real_results_survive_the_shape_check(tmp_path):
    """Справжні результати перевірок (демо-залізо) форма не відкидає."""
    import crashlog as CL
    import gpuinfo as GI
    import healthcheck as HC
    data = {"health_last": HC.run_check({}), "crash_last": CL.analyze(sessions=[]),
            "bench": [{"ts": 5, "avg": 60.5, "low1": None, "gpu": "X"}],
            "net": {"dns": [{"id": "current", "name": "n", "ips": ["1.1.1.1"], "doh": None, "ms": None, "ok": 0.5}],
                    "ping": [{"host": "h", "avg": None, "min": None, "jitter": None, "loss": 100, "code": "eu"}],
                    "bb": {"idle": 9.0, "loaded": 20, "increase": 11, "mbps": 90.1, "grade": "A"}, "ts": 5}}
    assert data["health_last"]["checks"] and (IS_WIN or data["crash_last"]["incidents"])
    for demo in GI.DEMO_PROBE.values():
        assert F._shape("gpu_probe", json.loads(json.dumps(demo)))
    data = json.loads(json.dumps(data))
    c = load(tmp_path, data)
    assert {k: c[k] for k in data} == data


def _py(code: str):
    if IS_WIN:
        skip("підмінені функції — лише поза Windows")
    if not has_qt():
        skip("немає PyQt6")
    p = subprocess.run([sys.executable, "-c", "import sys; sys.argv = ['x', '--dry-run', '--lang=en']\n"
                        "import json, optimax_path, optimizer as O, features as F, engine as E\nR = {}\n" + code +
                        "\nprint('RESULT ' + json.dumps(R), flush=True)\nimport os; os._exit(0)"], cwd=ROOT,
                       env=env_for("gaming"), capture_output=True, timeout=100)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    return json.loads(line[7:])


def test_window_starts_even_if_the_banner_fails():
    """guard_refresh у конструкторі не зупиняє запуск; «Перезапустити» й «Вихід» закривають вікно ходу самі."""
    r = _py(r"""
app = O.QApplication(sys.argv)
O.BR.install = lambda *a, **k: None
real = O.Main.guard_refresh
def boom(self): raise TypeError("x")
O.Main.guard_refresh = boom
w = O.Main()
O.Main.guard_refresh = real
R["started"] = w.guard_refresh.__name__
import time
def shown(res, restart):
    seen = []
    def look():
        for d in w.findChildren(O.RunDialog):
            if d.finished_ok and d.isVisible():
                seen.append(d.outcome)
                d.accept()
    t = O.QTimer(); t.timeout.connect(look); t.start(700)
    d = w._run_auto("t", lambda log, p: res, restart)
    t.stop()
    return seen
R["ok"] = shown({"ok": True}, False)
R["bad"] = shown({"ok": False, "partial": 1}, False)
R["bad_restart"] = shown({"ok": False, "partial": 1}, True)
""")
    assert r == {"started": "guard_refresh", "ok": [], "bad": ["partial"], "bad_restart": []}


# ───────── 3. «--check-crash» ─────────
def test_check_crash_leaves_the_running_copy_alone():
    r = _py(r"""
import lifecycle as L, rescue as RS
did = []
crash = [None]
RS.sync = lambda *a: did.append("sync")
def check(force=False):
    F.CFG["safety"] = {"ts": 1, "checked": True}  # як _stop_watch
    return crash[0]
RS.check = check
L.notify_running = lambda *a, **k: did.append("show") or True
def go(alone, found):
    del did[:]
    crash[0] = found
    L.acquire_instance = lambda *a: alone
    before = F.Config()["safety"]
    res = O.check_crash_main()
    return [res, list(did), F.Config()["safety"] == before, F.CFG.readonly]
R["busy"] = go(False, None)
R["busy_crash"] = go(False, {"ts": 1})
R["alone"] = go(True, None)
R["alone_crash"] = go(True, {"ts": 1})
""")
    assert r["busy"] == [False, [], True, False] and r["busy_crash"] == [False, ["show"], True, False]
    assert r["alone"] == [False, ["sync"], True, False] and r["alone_crash"] == [True, ["sync"], True, False]


# ───────── 6. імпорт профілю ─────────
def test_import_profile_uses_the_transfer_filter(cfg, tmp_path):
    exe = tmp_path / "Game.exe"
    exe.write_bytes(b"MZ")
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"app": E.APP_NAME, "games": [
        {"path": r"\\198.51.100.7\s\g.exe"}, {"path": r"\??\UNC\h\s\g.exe"}, {"path": "C:\\b\ud800.exe"},
        {"path": str(tmp_path / "none.exe")}, 5,
        {"path": str(exe), "prio": "yes", "boost": False, "profile": [1], "evil": 1}]}))
    seen = []
    real = os.path.isfile
    os.path.isfile = lambda p: seen.append(str(p)) or real(p)
    try:
        d = F.import_profile(str(f))
    finally:
        os.path.isfile = real
    assert cfg["games"] == [{"path": str(exe), "prio": False, "dgpu": False, "fso": False, "boost": False,
                             "cores": False}]
    assert d["skipped_games"] == 5 and not [p for p in seen if p.startswith("\\")]
    assert cfg.save_error is None and not TR._local_exe(str(tmp_path / "x\ud800.exe"))


# ───────── 8–9. ретранслятор і випуск ─────────
def test_relay_junk_does_not_use_up_the_shared_limit():
    node = shutil.which("node")
    if not node:
        skip("немає node")
    src = open(os.path.join(ROOT, "tools", "stats-relay", "worker.js"), encoding="utf-8").read()
    ok = dict(v=1, app="7.9.0", os=26100, cpu="i5", gpu="g", ram=8, kind="fps", game="a.exe", after={"avg": 2})
    js = src.replace("export default", "const worker =") + """
globalThis.fetch = async () => new Response("{}", { status: 200 });
const post = async (body, ip) => (await worker.fetch(new Request("https://x/v1/result", { method: "POST", body,
  headers: { "content-length": String(body.length), "cf-connecting-ip": ip } }), {})).status;
const ok = %s; const out = {};
for (let i = 0; i < 500; i++) await post("{}", `10.0.${i >> 8}.${i & 255}`);
out.honest = await post(ok, "198.51.100.9");
let n = 1; while (n < 1000 && (await post(ok, `10.1.${n >> 8}.${n & 255}`)) === 204) n++;
out.shared = n;
let m = 0; while (m < 100 && (await post("{}", "198.51.100.10")) === 422) m++;
out.perIp = m;
console.log(JSON.stringify(out));
""" % json.dumps(json.dumps(ok))
    p = subprocess.run([node, "--input-type=module", "-"], input=js.encode(), capture_output=True, timeout=60)
    assert json.loads(p.stdout) == {"honest": 204, "shared": 400, "perIp": 20}, p.stderr.decode()


def test_winget_token_only_for_a_microsoft_signed_file():
    s = open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8").read()
    get, sig, use = (s.index(x) for x in (
        "wingetcreate/latest -OutFile", "Get-AuthenticodeSignature .\\wingetcreate.exe", ".\\wingetcreate.exe submit"))
    assert get < sig < use and "exit 1" in s[sig:use]
    rx = re.compile(re.search(r"-notmatch '([^']+)'", s[sig:use]).group(1))
    assert rx.search("CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US")
    assert not rx.search("CN=Microsoft Corporation, O=Evil, C=US")
