"""7.7: ноутбук — ігри без дискретної відеокарти (gameprof.igpu_games / fix_igpu_games), «Режим живлення» Windows
(laptop_power_mode), перевірки збірки laptop_power / laptop_gpu. Кожен сценарій — в окремому процесі з тимчасовою
APPDATA (демо-залізо ноутбука)."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, skip, tail

CODE = r"""
import json, sys
sys.argv = ["x"]
import optimax_path
import engine as E, features as F, gameprof as GP, gpuselect as GS, hardware as H
R = {}
hw = H.detect_hw()
LIB = {
    "a": dict(key="a", name="Alpha", dir="D:\\Games\\Alpha", exes=["alpha.exe"], main="D:\\Games\\Alpha\\alpha.exe"),
    "b": dict(key="b", name="Beta", dir="D:\\Games\\Beta", exes=["beta.exe"], main="D:\\Games\\Beta\\beta.exe"),
    "c": dict(key="c", name="Gamma", dir="D:\\Games\\Gamma", exes=["gamma.exe"], main="D:\\Games\\Gamma\\gamma.exe"),
    "d": dict(key="d", name="Delta", dir="D:\\Games\\Delta", exes=["delta.exe"], main=""),
    "e": dict(key="e", name="Eps", dir="D:\\Games\\Eps", exes=["eps.exe"], main="D:\\Games\\Eps\\eps.exe"),
}
GP._library = lambda: {k: dict(v) for k, v in LIB.items()}
PREF = {"d:\\games\\beta\\beta.exe": 2}
GS.winpref = lambda exe=None: PREF.get((exe or "").lower(), 0)
F.CFG[GP.CFG_KEY] = {"c": {"gpu": "saving"}, "e": {"enabled": False, "gpu": "keep"}, "a": {"prio": "high"}}
R["dgpu"] = GS.laptop_dgpu(hw)
R["igpu"] = [g["key"] for g in GP.igpu_games(hw)]
R["desktop"] = [g["key"] for g in GP.igpu_games(dict(hw, laptop=False))]
log = []
R["fix"] = GP.fix_igpu_games(hw, lambda *a: log.append(" ".join(map(str, a))))
R["prof_a"] = GP.profiles().get("a")
R["prof_c"] = GP.profiles().get("c")
checks = {c["id"]: c for c in H.build_check(hw, [])}
R["c_power"] = [checks.get("laptop_power", {}).get("level"), list(checks.get("laptop_power", {}).get("fix") or [])]
R["c_gpu"] = [checks.get("laptop_gpu", {}).get("level"), list(checks.get("laptop_gpu", {}).get("fix") or [])]
import power
power._demo["ac"] = False
checks = {c["id"]: c for c in H.build_check(hw, [])}
R["c_battery"] = checks.get("laptop_power", {}).get("level")
power._demo["ac"] = True
t = E.BY_ID["laptop_power_mode"]
R["pm_group"] = [t.group, t.needs, "T" in t.p]
r = E.apply_tweaks([t], lambda *a: None, header=False, hw=hw)
R["pm_journal"] = E.JOURNAL.has("laptop_power_mode")
ent = E.JOURNAL.get("laptop_power_mode") or {}
R["pm_undo"] = [u.get("t") for u in ent.get("undo") or []]
R["pm_valid"] = all(E.valid_undo(u) for u in ent.get("undo") or [])
try:
    E.overlay_undo_ps("x'; Remove-Item C:\\ -Recurse; '")
    R["bad_guid"] = "accepted"
except ValueError:
    R["bad_guid"] = "rejected"
R["ps"] = E.overlay_undo_ps(E.OVERLAY_SAVER)
print("RESULT " + json.dumps(R, default=str))
"""


def _run() -> dict:
    if IS_WIN:
        skip("demo hardware runs only outside Windows")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="ox77_"), OPTIMAX_DEMO="laptop", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1", QT_QPA_PLATFORM="offscreen")
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    return json.loads(line[7:])


_R = {}


def report() -> dict:
    if "r" not in _R:
        _R["r"] = _run()
    return _R["r"]


def test_igpu_games_only_unassigned_and_not_user_choices():
    r = report()
    assert r["dgpu"], "the demo laptop has a discrete GPU"
    # Beta вже на дискретній, Gamma — «енергозбереження» користувача, Delta — без головного exe, Eps — профіль вимкнено
    assert r["igpu"] == ["a"], r["igpu"]
    assert r["desktop"] == [], "desktops are not checked"


def test_fix_keeps_the_rest_of_the_profile():
    r = report()
    assert r["fix"]["fail"] == 0, r["fix"]
    assert r["prof_a"]["gpu"] == "high" and r["prof_a"]["prio"] == "high" and r["prof_a"]["enabled"] is True
    assert r["prof_c"]["gpu"] == "saving", "the user's own choice stays"


def test_build_checks_for_laptop():
    r = report()
    assert r["c_power"] == ["warn", ["tweak", "laptop_power_mode"]], r["c_power"]
    assert r["c_gpu"] == ["warn", ["action", "igpu_games"]], r["c_gpu"]
    assert r["c_battery"] == "info", "on battery — a hint to plug in, not a change"


def test_power_mode_tweak_has_valid_undo():
    r = report()
    assert r["pm_group"] == ["laptop", "battery", True]
    assert r["pm_journal"] and r["pm_undo"] == ["ps"] and r["pm_valid"], r
    assert r["bad_guid"] == "rejected"
    assert "961cc777-2547-4f9d-8174-7d86181b8a7a" in r["ps"] and "PowerLineStatus" in r["ps"]
