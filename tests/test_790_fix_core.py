"""7.9 (аудит): злиття «Моїх ігор» із грою лаунчера чи папки, аварійний відкат звуку, Rescue посеред роботи програми,
видалення OptimaX і вимкнення Windows посеред гри."""
import ctypes
import os
import subprocess
import sys

import pytest

from _pe import write_pe
from _util import ROOT

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "scripts"))
import engine as E  # noqa: E402
import features as F  # noqa: E402
import gameprof as GP  # noqa: E402
import lifecycle as L  # noqa: E402
import mining as MG  # noqa: E402
import rescue as RS  # noqa: E402
from test_790_steamname import pc  # noqa: E402,F401  (справжній discover() над текою Steam)

GUID = "{0123abcd-0000-4000-8000-000000000001}"
FXKEY = "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\MMDevices\\Audio\\Render\\" + GUID + "\\FxProperties"
FXN = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},5"
BAL, ULT, SAVER = E.BALANCED, "deadbeef-0000-4000-8000-000000000002", "a1841308-3541-4fab-bc81-f71556f20b4a"
quiet = lambda *_a: None  # noqa: E731


def mk(tmp, rel):
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    write_pe(str(p), "d3d11.dll")
    return str(p)


@pytest.fixture
def journal(tmp_path, monkeypatch):
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    monkeypatch.setattr(RS, "rescue_dir", lambda: str(tmp_path))
    return j


# ───────── «Моя гра» = гра лаунчера чи папки ─────────
def _dxvk_conf(pc, monkeypatch, journal, **prof):  # noqa: F811
    _tmp, _folder, exe = pc
    old = os.path.dirname(exe)
    F.CFG["mining"] = {"profiles": {old.lower(): dict({"mode": "dxvk", "by": "user", "conf": True}, **prof)}}
    journal.put(MG.CONF_PREFIX + old.lower(), [{"t": "ps", "c": ""}])
    journal.put(MG.layer_id("dxvk", old), [{"t": "ps", "c": ""}])
    monkeypatch.setattr(MG, "nv_pair_state", lambda pr=None: {"state": "na"})
    monkeypatch.setattr(E, "apply_tweaks", lambda *a, **k: {"ok": 0})
    return MG.discover()[0], MG.CONF_PREFIX + old.lower()


def test_dxvk_conf_record_is_found_after_the_key_changed(pc, journal, monkeypatch):  # noqa: F811
    g, old_id = _dxvk_conf(pc, monkeypatch, journal, uncap=True)
    assert g["store"] == "steam" and MG.conf_id(g) == old_id
    MG._assign(quiet, {"mining_gpu": "P106-100"}, [g])
    assert MG.conf_wanted(g) and MG.profile(g)["conf"], "«без ліміту» не вимкнулося саме"
    assert MG._strike(g, "pc", "power", 9999999999, quiet, {})["step"] == "uncap"  # захист від вильотів бачить запис
    assert not journal.has(old_id) and MG.profile(g)["uncap"] is False


def test_reset_removes_both_conf_records(pc, journal, monkeypatch):  # noqa: F811
    g, old_id = _dxvk_conf(pc, monkeypatch, journal)
    journal.put(MG.CONF_PREFIX + MG.game_key(g), [{"t": "ps", "c": ""}])  # 7.8 вела одну гру двома записами
    assert MG.conf_id(g) == MG.CONF_PREFIX + MG.game_key(g)
    assert not MG.reset_game(g, quiet).get("fail")
    assert journal.count() == 0 and not MG.touched(g)


def test_uncap_lost_by_the_test_build_comes_back(pc, journal, monkeypatch):  # noqa: F811
    g, _ = _dxvk_conf(pc, monkeypatch, journal, uncap=False, conf=False)
    MG._assign(quiet, {"mining_gpu": "P106-100"}, [g])
    assert MG.conf_wanted(g) and MG.profile(g)["conf"]


def test_uncap_removed_by_the_crash_guard_stays_removed(pc, journal, monkeypatch):  # noqa: F811
    g, _ = _dxvk_conf(pc, monkeypatch, journal, uncap=False, guard={"ts": 5, "step": "uncap"})
    MG._assign(quiet, {"mining_gpu": "P106-100"}, [g])
    assert not MG.conf_wanted(g)


@pytest.mark.parametrize("old,new,mode,auto", [
    ({"mode": "original", "by": "user"}, {"name": "ARC Raiders", "checks": [1]}, "original", False),
    ({"mode": "dxvk"}, {"mode": "native", "by": "auto", "why": "none"}, "dxvk", False),  # до 7.9 поля by не було
    ({"mode": "native", "by": "auto"}, {"mode": "original"}, "original", False),
    ({"mode": "dxvk", "by": "user"}, {"mode": "original", "by": "user"}, "original", False),
    ({"mode": "dxvk", "by": "auto"}, {"checks": [1]}, "dxvk", True),
])
def test_users_mode_survives_the_merge(pc, old, new, mode, auto):  # noqa: F811
    _, folder, exe = pc
    F.CFG["mining"] = {"profiles": {os.path.dirname(exe).lower(): dict(old, uncap=False), folder.lower(): new}}
    g = MG.discover()[0]
    p = MG.profile(g)
    assert (MG.current_mode(g), MG.auto_by(g)) == (mode, auto)
    assert p["uncap"] is False and p.get("checks") == new.get("checks") and list(MG.profiles()) == [folder.lower()]


def test_profile_sessions_move_with_the_key(pc):  # noqa: F811
    _, folder, exe = pc
    old = os.path.dirname(exe).lower()
    was = F.CFG[GP.HIST_KEY]
    try:
        F.CFG[GP.HIST_KEY] = {old: [[i, i + 1] for i in range(100, 130, 2)], folder.lower(): [[1, 2], [300, 301]] * 5}
        MG.discover()
        h = F.CFG[GP.HIST_KEY]
        assert list(h) == [folder.lower()] and len(h[folder.lower()]) == GP.HIST_KEEP
        assert h[folder.lower()] == sorted(h[folder.lower()]) and [128, 129] in h[folder.lower()]
    finally:
        F.CFG[GP.HIST_KEY] = was


@pytest.mark.parametrize("src", ["folder_games", "uninstall_games"])
def test_own_exe_joins_a_game_found_outside_launchers(pc, monkeypatch, src):  # noqa: F811
    tmp, _, _ = pc
    root = tmp / "Games" / "Foo"
    mk(tmp, "Games/Foo/Foo.exe")
    (root / "Engine").mkdir()
    deep = mk(tmp, "Games/Foo/Foo/Binaries/Win64/Foo-Win64-Shipping.exe")
    monkeypatch.setattr(MG, src, lambda roots=None: [dict(name="Foo Online", store="other", dir=str(root))])
    F.CFG["mining"] = {"profiles": {str(root).lower(): {"mode": "original", "by": "user"}}}
    F.CFG["game_profiles"] = {str(root).lower(): {"power": "high"}}
    F.add_game(deep)
    g, = [g for g in MG.discover() if "foo" in g["name"].lower()]
    assert (g["name"], g["store"], MG.current_mode(g), len(g["exes"])) == ("Foo Online", "other", "original", 2)
    assert MG.game_key(g) in F.CFG["game_profiles"] and g["main"] == deep


def test_shelf_of_games_does_not_swallow_own_games(pc, monkeypatch):  # noqa: F811
    tmp, _, _ = pc
    for n in ("Aaa", "Bbb"):
        F.add_game(mk(tmp, f"Stuff/{n}/{n}.exe"))
        (tmp / "Stuff" / n / "UnityPlayer.dll").write_bytes(b"")
    monkeypatch.setattr(MG, "folder_games", lambda: MG_FOLDER([str(tmp)]))
    assert [g["name"] for g in MG.discover()] == ["Aaa", "ARC Raiders", "Bbb"]


MG_FOLDER = MG.folder_games


def test_own_games_do_not_depend_on_the_order(pc):  # noqa: F811
    tmp, _, _ = pc
    for rel in ("Own/Deep/Other.exe", "Own/Solo.exe"):  # test_790_steamname: навпаки
        F.add_game(mk(tmp, rel))
    assert [g["name"] for g in MG.discover()] == ["ARC Raiders", "Other", "Solo"]


@pytest.mark.parametrize("loose", [True, False])
def test_own_games_on_a_shelf_stay_separate(pc, monkeypatch, loose):  # noqa: F811
    """«Завантаження» з двома доданими іграми — дві гри зі своїми режимами, хоч поруч і лежать інсталятори."""
    tmp, _, _ = pc
    root = os.path.join(tmp, "Shelf")
    a, b = mk(tmp, "Shelf/GameA/a.exe"), mk(tmp, "Shelf/GameB/x/b.exe")
    if loose:
        mk(tmp, "Shelf/7z.exe")
    monkeypatch.setattr(MG, "folder_games", lambda: [dict(name="Shelf", store="other", dir=root)])
    F.add_game(a)
    F.add_game(b)
    keys = [os.path.dirname(p).lower() for p in (a, b)]
    F.CFG["mining"] = {"profiles": {keys[0]: {"mode": "original", "by": "user"}, keys[1]: {"mode": "dxvk", "by": "user"}}}
    for _ in range(2):
        names = [g["name"] for g in MG.discover()]
        assert "Shelf" not in names and len(names) == 3, names  # + ARC Raiders
        assert [F.CFG["mining"]["profiles"][k]["mode"] for k in keys] == ["original", "dxvk"]


def test_own_game_in_a_folder_without_found_exe(pc, monkeypatch):  # noqa: F811
    tmp, _, _ = pc
    p = mk(tmp, "Bar/setup_bar.exe")  # пошук такі імена оминає (SKIP_EXE), а людина додала саме його
    monkeypatch.setattr(MG, "folder_games", lambda: [dict(name="Bar", store="other", dir=os.path.dirname(p))])
    F.add_game(p)
    assert "Setup_bar" in [g["name"] for g in MG.discover()]


# ───────── OptimaX-Rescue.cmd: звук ─────────
def ps_of(line):
    from _boot_ps import ps_code
    return ps_code(line)


@pytest.fixture(autouse=True)
def _boot_ps(monkeypatch):
    """ps_code із tests/scripts/_boot.py — без самого _boot (він підмінив би APPDATA цього процесу)."""
    import re
    import types
    with open(os.path.join(ROOT, "tests", "scripts", "_boot.py"), encoding="utf-8") as f:
        src = f.read()
    m = types.ModuleType("_boot_ps")
    exec(re.search(r"def ps_code.*", src, re.S).group(0), m.__dict__)
    monkeypatch.setitem(sys.modules, "_boot_ps", m)


@pytest.mark.parametrize("old", [None, [1, "{AAAAAAAA-0000-4000-8000-000000000001}"], [4, 1], [7, ["{C18E2F7E}"] * 12]])
def test_rescue_audio_key_is_a_plain_honest_try(old):
    """Без Add-Type і підняття прав: антивірус видалив би файл разом з усім аварійним відкатом."""
    for name in (FXN, E.FX_DISABLE):
        rec = {"t": "reg", "p": FXKEY, "n": name, "old": old}
        assert E.valid_undo(rec)
        line, = RS.undo_lines(rec)
        code = ps_of(line)
        assert "Add-Type" not in code and "Privilege" not in code and "Bypass" not in line and len(line) < 8191
        dev = FXKEY[len("HKLM\\"):-len("\\FxProperties")]
        # пристрою вже немає — вихід до будь-якого запису
        assert code.index(f"OpenSubKey('{dev}')) {{ exit 0 }}") < code.index("CreateSubKey" if old else "$true)")
        assert ("$k.SetValue($n," if old else "$k.DeleteValue($n,$false)") in code
    assert RS.undo_lines({"t": "reg", "p": r"HKLM\SOFTWARE\X", "n": "V", "old": None})[0].startswith("reg delete ")


def test_rescue_keeps_the_engine_when_a_device_failed(journal):
    dev = "sound:dev:out:" + GUID.strip("{}")
    journal.put(dev, [{"t": "reg", "p": FXKEY, "n": FXN, "old": None}])
    journal.data["applied"][dev]["ts"] -= 86400  # пристрій — у старішому пакеті, двигун — в останньому
    journal.put("sound:engine", [{"t": "cmd", "c": 'regsvr32 /u /s "C:\\ProgramData\\OptimaX\\sound\\engine\\E.dll"'}])
    s = RS.build_script(journal)
    order = {tid: i for i, tid in enumerate(journal.newest_first())}
    for label in ("last", "all"):
        block = s.split(f"\r\n:{label}\r\n")[1].split("goto finish")[0]
        assert block.index(f"call :x{order[dev]}\r\n") < block.index(f"call :x{order['sound:engine']}\r\n"), label
    d = s.split(f"\r\n:x{order[dev]}\r\n")[1].split("\r\n:x")[0]
    e = s.split(f"\r\n:x{order['sound:engine']}\r\n")[1].split("\r\n:x")[0]
    assert "if not %FAIL%==%XF% set SNDBAD=1\r\nif not %FAIL%==%XF% set AUDBAD=1\r\nif not %FAIL%==%XF% exit /b 0" in d
    guard = next(x for x in e.split("\r\n") if x.startswith("if defined SNDBAD ("))
    assert "set /a FAIL+=1" in guard and "failed.txt" in guard and "exit /b 0)" in guard
    assert e.index(guard) < e.index("regsvr32") and "set SNDBAD=\r\n" in s
    assert "if not %FAIL%==%XF% set AUDBAD=1" in d and "if defined AUDBAD echo" in s
    assert max(map(len, s.split("\r\n"))) < 8191


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell і реєстр Windows")
def test_rescue_audio_step_runs_on_real_windows():
    """Пристрою немає — успіх і жодного нового розділу; пристрій є — або повернуто, або чесна відмова."""
    def step(rec):
        return subprocess.run(RS.undo_lines(rec)[0], shell=True, capture_output=True, text=True, timeout=120).returncode
    gone = FXKEY.replace("0123abcd", "0ca0ca0d")
    assert step({"t": "reg", "p": gone, "n": FXN, "old": [4, 7]}) == 0
    assert not E._reg_has(gone.rsplit("\\", 1)[0])


# ───────── Rescue, поки OptimaX працює ─────────
@pytest.fixture
def two(journal, monkeypatch):
    """Дві зміни одного значення: 0 → 1 (A) → 2 (B). Rescue повернув B, OptimaX ще працює."""
    val = {"X": 1}
    p = r"HKLM\SOFTWARE\OxT"
    journal.put("A", [{"t": "reg", "p": p, "n": "X", "old": [4, 0]}])
    journal.data["applied"]["A"]["ts"] -= 86400
    journal.put("B", [{"t": "reg", "p": p, "n": "X", "old": [4, 1]}])
    monkeypatch.setattr(E, "_undo_record", lambda rec, *_a: val.update(X=rec["old"][1]))
    with open(os.path.join(RS.rescue_dir(), "done.txt"), "w") as f:
        f.write("B\n")
    return journal, val


def test_undo_after_rescue_does_not_lose_the_original(two):
    j, val = two
    assert E.undo_ids(["A"], quiet)["undone"] == 1 and val["X"] == 0
    assert j.count() == 0, "запис, який уже повернув Rescue, не лишається, щоб згодом повернути проміжне значення"


def test_undo_of_what_rescue_already_returned(two):
    j, val = two
    r = E.undo_ids(["A", "B"], quiet)
    assert (r["undone"], r["partial"], val["X"], j.count()) == (2, 0, 0, 0)


def test_defaults_do_not_overwrite_what_rescue_returned(two, monkeypatch):
    j, val = two
    t = E.Tweak("B", "perf", [E.R(r"HKLM\SOFTWARE\OxT", "X", 2)], off=[E.R(r"HKLM\SOFTWARE\OxT", "X", 9)], custom=True)
    t._title = "B"
    monkeypatch.setattr(E, "exec_op", lambda *_a: val.update(X=9))
    assert E.undo_or_default(t, quiet) == {"undone": 1, "partial": 0} and val["X"] == 1 and not j.has("B")


# ───────── видалення OptimaX і вимкнення Windows посеред гри ─────────
@pytest.fixture
def boost():
    old = {k: F.CFG[k] for k in ("booster_state", "booster_left")}
    yield
    for k, v in old.items():
        F.CFG[k] = v


@pytest.mark.parametrize("works", [True, False])
def test_uninstall_returns_what_the_game_mode_left(journal, monkeypatch, boost, works):
    F.CFG["booster_state"] = None
    F.CFG["booster_left"] = {"plan": BAL, "plan_set": ULT, "tries": 9}
    asked = []
    monkeypatch.setattr(F.BOOSTER, "_plan_back", lambda st, log: asked.append(st["plan"]) or works)
    res = L.uninstall_cleanup(False, quiet)
    assert asked == [BAL] and res["left"] == (0 if works else 1)
    assert (F.CFG["booster_left"] is None) is works


@pytest.mark.parametrize("cur,want", [(SAVER, []), (ULT, [BAL]), ("", [BAL])])
def test_shutdown_keeps_the_plan_chosen_during_the_game(journal, monkeypatch, boost, cur, want):
    F.CFG["booster_state"] = {"ts": 1, "plan": BAL, "plan_set": ULT, "services": [], "dnd": None}
    got = []
    monkeypatch.setattr(E, "active_scheme_now", lambda: cur, raising=False)
    monkeypatch.setattr(E, "set_scheme_now", lambda g: got.append(g) or True)
    F.BOOSTER.session_end()
    assert got == want


def test_active_scheme_now_off_windows():
    if not E.IS_WIN:
        assert E.active_scheme_now() == ""
