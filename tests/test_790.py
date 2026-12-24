"""7.9: відгуки користувачів — «Ще змін: N» з переліком, режим гри на Ryzen і від батареї, таймер без конфлікту з
оптимізацією, стрім (OBS) не приглушується, насиченість кольорів NVIDIA на час гри, UnhobbleX (лише офіційний архів)."""
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile

from _util import ROOT, env_for, tail

sys.path.insert(0, ROOT)
import vibrance as VB  # noqa: E402
import unhobblex as UX  # noqa: E402


# демо-поведінка й на справжній Windows (CI): нічого на машині не змінюється
PRE = """
import sys
sys.argv = ["x", "--dry-run", "--lang=en"]
import optimax_path
import engine as E
E.IS_WIN = False
E.DRY_RUN = True
"""


def _run(code: str, demo: str = "gaming") -> dict:
    p = subprocess.run([sys.executable, "-c", PRE + code], cwd=ROOT, env=env_for(demo), capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    return json.loads(line[7:])


# ── 1. «Ще змін: N» ──
def test_analysis_lists_which_changes_are_left():
    r = _run("""
import json, optimax_path
import engine as E, hardware as H
hw = H.detect_hw()
an = H.analyze(hw)
print("RESULT " + json.dumps({"left": an["left"], "ids": an["left_ids"], "rec": an["recommended"],
                              "applied": [i for i in an["left_ids"] if E.probe(E.BY_ID[i])]}))
""")
    assert len(r["ids"]) == r["left"] > 0
    assert set(r["ids"]) <= set(r["rec"])
    assert r["applied"] == [], "у переліку — лише те, що ще не діє"


# ── 5. режим гри: Ultimate Performance на Ryzen і від батареї ──
def test_game_mode_keeps_power_plan_on_ryzen_and_battery():
    r = _run("""
import json, optimax_path
import engine as E, features as F, power as PW
out = {}
F.note_hw({"amd_cpu": True})
out["ryzen"] = F.boost_power_skip()
F.note_hw({"amd_cpu": False})
out["intel"] = F.boost_power_skip()
PW._demo["ac"] = False
out["battery"] = F.boost_power_skip()
PW._demo["ac"] = True
F.note_hw({"amd_cpu": True})
logs = []
F.BOOSTER.start(logs.append)
out["plan"] = F.CFG["booster_state"].get("plan")
out["log"] = "\\n".join(map(str, logs))
F.BOOSTER.stop(logs.append)
print("RESULT " + json.dumps(out))
""")
    assert r["ryzen"] == "ryzen" and r["intel"] == "" and r["battery"] == "battery"
    assert r["plan"] is None, "на Ryzen режим гри не перемикає схему живлення"
    assert "Ryzen" in r["log"]


def test_timer_reason_matches_windows_version():
    r = _run("""
import json, optimax_path
import engine as E, features as F
from i18n import tr
E.IS_WIN = True
def why(build, reg):
    E.win_build, E.reg_get = lambda: build, lambda *a: reg
    return F.boost_timer_why()
out = [why(18363, None), why(19045, None), why(19045, ("dword", 1)), why(22631, None), why(22631, ("dword", 0)),
       why(26100, ("dword", 1))]
print("RESULT " + json.dumps({"why": out, "t": [tr("v79.why_timer_win10"), tr("v79.why_timer_win11")]}))
""")
    assert r["why"] == ["", "win10", "win10", "win11", "win11", ""]
    assert "Precise 0.5 ms timer" in r["t"][1] and "optimization" not in r["t"][0], "на Windows 10 її не пропонуємо"


def test_game_profile_skips_ultimate_on_ryzen_and_battery():
    r = _run("""
import json, optimax_path
import engine as E, features as F, gameprof as GP, power as PW
out, applied = {}, []
E.apply_tweaks = lambda items, log, **k: applied.append(items[0].title) or {"ok": 1}
M = GP.MANAGER
def go(amd, ac, *powers):
    F.note_hw({"amd_cpu": amd})
    PW._demo["ac"] = ac
    M.active = {str(i): {"power": p} for i, p in enumerate(powers)}
    logs, n = [], len(applied)
    for _ in range(2):
        M._sync_power(logs.append, {"ok": 0, "fail": 0})
    return [applied[n:], M.power, logs]
out["ryzen"] = go(True, True, "ultimate")
out["ryzen_high"] = go(True, True, "ultimate", "high")
out["battery"] = go(False, False, "ultimate")
out["intel"] = go(False, True, "ultimate")
print("RESULT " + json.dumps(out))
""")
    assert r["ryzen"][:2] == [[], None] and len(r["ryzen"][2]) == 1 and "Ryzen" in r["ryzen"][2][0]
    assert len(r["ryzen_high"][0]) == 1 and r["ryzen_high"][1] == "high", "«Висока» іншої гри лишається чинною"
    assert r["battery"][:2] == [[], None] and "battery" in r["battery"][2][0]
    assert len(r["intel"][0]) == 1 and r["intel"][1] == "ultimate"


def test_group_policy_power_lock_is_a_skip_not_a_failure():
    r = _run("""
import json, optimax_path
import engine as E, gameprof as GP
E.DRY_RUN, E.is_admin = False, lambda: True
E.active_scheme = lambda: E.BALANCED
MSG = "Group policy override settings exist for this power scheme or power setting."
cmds, out, pol = [], {}, [None]
E.reg_get = lambda *a: pol[0]
def run(c, *a, **k):
    cmds.append(c)
    return (1, MSG) if "-setactive" in c else (0, "")
E.run = run
def go(target):
    cmds.clear()
    logs = []
    x = E.run_tweak(GP.power_tweak(target), E.Ctx(logs.append))
    return [x, list(cmds), logs, E.JOURNAL.has(GP.POWER_ID)]
out["answer"] = go("high")
pol[0] = ("REG_SZ", E.BALANCED)
out["locked"] = go("ultimate")
MSG, pol[0] = "Access denied", None
out["other"] = go("high")
print("RESULT " + json.dumps(out))
""")
    assert r["answer"][0] is None and len(r["answer"][1]) == 1 and "Group Policy" in r["answer"][2][-1]
    assert r["locked"][0] is None and r["locked"][1] == [], "закріплено — схему навіть не створюємо"
    assert r["other"][0] is False, "інша відмова powercfg — і далі помилка"
    assert not (r["answer"][3] or r["locked"][3] or r["other"][3])


def test_fps_chart_scale_change_and_frame_generation():
    r = _run("""
import json, optimax_path
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import features as F, gameprof as GP, pages_library as PL
g = {"exes": ["cs2.exe"]}
def row(ts, avg, low, fg=False):
    return dict(ts=ts, avg=avg, low1=low, fg=fg)
F.CFG["game_fps"] = {"cs2.exe": [row(1, 90, 60), row(2, 170, 120, True), row(3, 100, 60), row(4, "x", None)]}
rows, other = GP.fps_rows(g)
w = PL.FpsBars()
w.set_rows([dict(r, ts=r["ts"] * 90000) for r in rows] * 6)
w.resize(700, 236)
n = len(w.shown())
w.resize(200, 236)
F.CFG["game_fps"] = {}
print("RESULT " + json.dumps({
    "scale": [PL.fps_scale(x) for x in (0.5, 60, 164, 300, 1000)], "avg": [x["avg"] for x in rows], "other": other,
    "change": PL.fps_change(rows), "one": PL.fps_change(rows[:1]), "n": [n, len(w.shown())],
    "ok": not w.grab().isNull(), "empty": GP.fps_rows(g)}))
""")
    assert r["scale"] == [[5, 5], [20, 60], [50, 200], [100, 300], [250, 1000]]
    assert r["avg"] == [90, 100] and r["other"] == 1, "генерація кадрів — окремо, зіпсований запис пропущено"
    assert "average FPS +10 (11%)" in r["change"] and "1% low unchanged" in r["change"] and r["one"] == ""
    assert r["n"] == [8, 1] and r["ok"] and r["empty"] == [[], 0]


# ── 6. таймер 0.5 мс: оптимізація й режим гри не конфліктують ──
def test_game_mode_does_not_release_timer_held_by_optimization():
    r = _run("""
import json, optimax_path
import engine as E, features as F
calls = []
E.set_timer_resolution = lambda on: calls.append(on) or True
E.JOURNAL.has = (lambda orig: lambda i: True if i == "timer_resolution" else orig(i))(E.JOURNAL.has)
logs = []
F.BOOSTER.start(logs.append)
st = dict(F.CFG["booster_state"])
F.BOOSTER.stop(logs.append)
print("RESULT " + json.dumps({"calls": calls, "timer": st.get("timer"), "wanted": F.timer_held_by_tweak(),
                              "log": "\\n".join(map(str, logs))}))
""")
    assert r["wanted"] is True
    assert r["timer"] is False and r["calls"] == [], "таймер тримає оптимізація — режим гри його не чіпає"
    assert "0.5" in r["log"]


# ── 7. стрім ──
def test_streaming_apps_are_protected():
    import features as F
    import monitor as M
    assert {"obs64.exe", "streamer.bot.exe"} <= F.STREAM_APPS
    assert {"chrome.exe", "telegram.exe"} <= F.STREAM_KEEP <= {n.lower() for n in F.BG_LOW}
    assert {"obs64.exe", "obs-browser-page.exe", "obs-ffmpeg-mux.exe", "chatterino.exe"} <= M.PROTECTED


# ── 8. насиченість кольорів NVIDIA ──
def test_vibrance_percent_maps_like_nvidia_app():
    assert VB.to_level(50, -63, 0, 63) == 0
    assert VB.to_level(100, -63, 0, 63) == 63
    assert VB.to_level(0, -63, 0, 63) == -63
    assert VB.to_level(90, -63, 0, 63) == 50
    assert VB.to_level(100, 0, 0, 63) == 63 and VB.to_level(30, 0, 0, 63) == 0  # старий інтерфейс: 0…63
    for pct in (0, 25, 50, 60, 90, 100):
        assert VB.to_pct(VB.to_level(pct, -63, 0, 63), -63, 0, 63) == pct
    assert VB.valid_items([[0, 10, 50], [1, "x", 2], [99, 1, 2], [0, True, 1]]) == [[0, 10, 50]]


def test_vibrance_scene_applies_and_restores_after_game_and_crash():
    r = _run("""
import json, optimax_path
import gamescene as GS, vibrance as VB
logs = []
VB._DEMO[0]["cur"] = 13  # «60 %» у NVIDIA App
s = GS.Scenes()
s.sync({"g": {"vivid"}}, logs.append, now=0, levels={"g": 90})
during = VB._DEMO[0]["cur"]
saved = GS.load_state()
s.sync({}, logs.append, now=1000)
s.sync({}, logs.append, now=1100)  # минув запас часу після закриття гри (GRACE_S)
after = VB._DEMO[0]["cur"]
# вручну змінили посеред гри — не повертаємо
s.sync({"g": {"vivid"}}, logs.append, now=2000, levels={"g": 100})
VB._DEMO[0]["cur"] = 20
s.sync({}, logs.append, now=3000)
s.sync({}, logs.append, now=3100)
manual = VB._DEMO[0]["cur"]
# аварія OptimaX посеред гри: наступний запуск повертає з позначки
VB._DEMO[0]["cur"] = 13
s2 = GS.Scenes()
s2.sync({"g": {"vivid"}}, logs.append, now=0, levels={"g": 100})
need = GS.needs_recovery()
GS.Scenes().recover(logs.append)
print("RESULT " + json.dumps({"during": during, "after": after, "saved": saved, "manual": manual, "need": need,
                              "recovered": VB._DEMO[0]["cur"], "left": GS.load_state()}))
""")
    assert r["during"] == VB.to_level(90, -63, 0, 63)
    assert r["saved"]["vivid"] == [[0, 13, r["during"]]], "що повертати — у позначці до зміни"
    assert r["after"] == 13
    assert r["manual"] == 20
    assert r["need"] is True and r["recovered"] == 13 and r["left"] is None


def test_profile_keeps_only_known_vibrance_values():
    import gameprof as GP
    assert GP.clean({"vibrance": "90"})["vibrance"] == "90"
    assert GP.clean({"vibrance": "150"})["vibrance"] == "keep"
    assert GP.clean({"vibrance": 90})["vibrance"] == "keep"
    assert GP.is_set(dict(GP.DEFAULT, vibrance="100"))


# ── UnhobbleX ──
def test_unhobblex_supported_games():
    assert UX.supported({"appid": "49520", "exes": []})["name"] == "Borderlands 2"
    assert UX.supported({"appid": "50280", "exes": ["mafia2.exe"]})["name"] == "Mafia II Public Demo"
    assert UX.supported({"appid": "", "exes": ["mafia2.exe"]})["name"] == "Mafia II"
    assert UX.supported({"appid": "730", "exes": ["cs2.exe"]}) is None


def test_unhobblex_state_from_backup(tmp_path):
    g = {"appid": "49520", "dir": str(tmp_path), "exes": ["borderlands2.exe"]}
    assert UX.state(g) == "off"
    d = tmp_path / "Binaries" / "Win32"
    d.mkdir(parents=True)
    (d / "PhysXLoader.dll.orig").write_bytes(b"x")
    assert UX.state(g) == "on"


def _fake_release(files: dict) -> bytes:
    sums = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in files.items())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, b in files.items():
            z.writestr(f"UnhobbleX-{UX.VERSION}/{n}", b)
        z.writestr(f"UnhobbleX-{UX.VERSION}/SHA256SUMS.txt", sums)
    return buf.getvalue()


def test_unhobblex_accepts_only_the_pinned_archive(tmp_path, monkeypatch):
    import mining as MG
    monkeypatch.setattr(MG, "layer_root", lambda kind: str(tmp_path / kind))
    files = {UX.EXE: b"exe", UX.LOADER: b"dll", "README.md": b"readme"}
    data = _fake_release(files)
    try:
        UX.install_zip(data, lambda *_: None)
        assert False, "архів не з вписаною сумою не приймається"
    except RuntimeError:
        pass
    monkeypatch.setattr(UX, "UPSTREAM_SHA256", hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(UX, "EXE_SHA256", hashlib.sha256(b"exe").hexdigest())
    monkeypatch.setattr(UX, "LOADER_SHA256", hashlib.sha256(b"dll").hexdigest())
    UX.install_zip(data, lambda *_: None)
    assert UX.installed() and UX.verify_all()
    (tmp_path / "unhobblex" / UX.VERSION / "README.md").write_bytes(b"changed")
    assert not UX.verify_all(), "змінений файл — панель не запускається"


def test_unhobblex_rejects_paths_outside_its_folder(tmp_path, monkeypatch):
    import mining as MG
    monkeypatch.setattr(MG, "layer_root", lambda kind: str(tmp_path / kind))
    data = _fake_release({UX.EXE: b"exe", UX.LOADER: b"dll", "../evil.dll": b"x"})
    monkeypatch.setattr(UX, "UPSTREAM_SHA256", hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(UX, "EXE_SHA256", hashlib.sha256(b"exe").hexdigest())
    monkeypatch.setattr(UX, "LOADER_SHA256", hashlib.sha256(b"dll").hexdigest())
    try:
        UX.install_zip(data, lambda *_: None)
        assert False
    except RuntimeError:
        pass
    assert not os.path.exists(tmp_path / "evil.dll") and not os.path.exists(tmp_path / "unhobblex" / "evil.dll")


def test_unhobblex_release_script_pins_the_same_archive():
    import importlib.util
    spec = importlib.util.spec_from_file_location("release_py", os.path.join(ROOT, "packaging", "release.py"))
    rel = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rel)
    assert rel.UNHOBBLEX_VERSION == UX.VERSION and rel.UNHOBBLEX_SHA256 == UX.UPSTREAM_SHA256


def test_game_mode_notes_are_not_drawn_under_the_switch():
    """Фото з Ryzen 5 5600: «На Ryzen не вмика…» і «…dows діє лише на Op…» обрізались під перемикачем плитки."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtGui import QFontMetrics
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    import i18n
    import pages_toolhub as TH
    from ui_kit import make_font
    t = TH.ToggleTile("power", "bolt", "Максимальне живлення", "План на час гри.")
    t.set_quiet(True)
    t.set_note("На Ryzen не вмикається", "warn", idle=True)
    assert t.stat == "" and t.idle and t.desc_line() == ("На Ryzen не вмикається", "warn")
    t.set_note("")
    assert not t.idle and t.desc_line()[0] == "План на час гри."
    m = QFontMetrics(make_font(12))
    if m.horizontalAdvance("i") == m.horizontalAdvance("W"):
        return  # Windows без екрана (CI): шрифтів немає, кожна літера — квадрат, ширину не перевірити
    for k in ("v79.tile_power_ryzen", "v79.tile_power_battery", "v79.tile_timer_held", "v79.tile_timer_useless"):
        for s in i18n.STR[k]:  # найвужча плитка: примітка влазить без «…»
            assert m.horizontalAdvance(s) <= TH.TILE_W - 32, (k, s, m.horizontalAdvance(s))
    assert app
