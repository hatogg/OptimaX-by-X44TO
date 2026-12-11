"""Проба (CI, справжня Windows): чи блокує закріплена політикою схема powercfg -setactive після оновлення групових
політик, і що знімає блок."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, skip, tail

CODE = r"""
import json, sys, time, ctypes
sys.argv = ["x"]
import optimax_path
import engine as E
K = E.LOCK_KEY
R = {"start": E.active_scheme()}
def pol():
    v = E.reg_get(K, "ActivePowerScheme")
    return v[1] if v else None
def sa(g):
    rc, out = E.run(["powercfg", "-setactive", g], 15)
    return [rc, out.strip()[:90], E.active_scheme()]
def gpu():
    t = time.time()
    rc, out = E.run(["gpupdate", "/target:computer", "/force", "/wait:120"], 180)
    return [rc, round(time.time() - t, 1)]
ult, _ = E.ensure_ultimate()
R["ult"] = ult
R["sa_ult"] = sa(ult)
E.reg_set(K, "ActivePowerScheme", ult, "sz")
R["sa_bal_no_refresh"] = sa(E.BALANCED)
R["sa_ult2"] = sa(ult)
R["gpupdate1"] = gpu()
R["pol_after_gpupdate"] = pol()
R["sa_bal_cached"] = sa(E.BALANCED)
E.reg_set(K, "ActivePowerScheme", E.BALANCED, "sz")
R["sa_bal_after_rawset"] = sa(E.BALANCED)
ok = ctypes.windll.userenv.RefreshPolicyEx(True, 1)
R["refresh_ex"] = ok
for i in range(20):
    time.sleep(0.5)
    r = sa(E.BALANCED)
    if r[0] == 0:
        break
R["sa_bal_after_refreshex"] = r + [i]
E.reg_del_value(K, "ActivePowerScheme")
R["sa_ult_after_del_no_refresh"] = sa(ult)
R["gpupdate2"] = gpu()
R["sa_ult_after_del_gpupdate"] = sa(ult)
R["active_after_del_gpupdate"] = E.active_scheme()
sa(R["start"])
E.run(["powercfg", "-delete", ult], 15)
R["end"] = [E.active_scheme(), pol()]
print("RESULT " + json.dumps(R, default=str))
"""


def test_probe_gp_cached_lock():
    if not IS_WIN or not os.environ.get("GITHUB_ACTIONS"):
        skip("changes the real power plan — only on a Windows CI runner")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="oxgp_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("OPTIMAX_DEMO", None)
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=600)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    print(tail(out))
    assert line, tail(out)
    print(json.dumps(json.loads(line[7:]), ensure_ascii=False, indent=1))
    assert False, "probe: " + line
