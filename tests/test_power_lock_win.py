"""7.6: «Максимальний план живлення» разом із «Закріпити схему живлення» на справжній Windows (CI): розумна
оптимізація тимчасово відкочує й повертає Ultimate — закріплення має йти за активною схемою, а не вказувати на
видалену (до 7.6 так і лишалося)."""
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
import engine as E
R = {"admin": E.is_admin(), "start": E.active_scheme()}
log = lambda *a: R.setdefault("log", []).append(" ".join(map(str, a)))
def pol():
    v = E.reg_get(r"HKLM\SOFTWARE\Policies\Microsoft\Power\PowerSettings", "ActivePowerScheme")
    return v[1] if v else None
E.apply_tweaks([E.BY_ID["ultimate_power"], E.BY_ID["lock_power"]], log, header=False)
R["applied"] = [E.JOURNAL.has("ultimate_power"), E.JOURNAL.has("lock_power"), E.active_scheme(), pol()]
r = E.undo_ids(["ultimate_power"], log)
R["undo_ult"] = [E.JOURNAL.has("ultimate_power"), E.active_scheme(), pol(), r.get("partial"), r.get("fail")]
E.apply_tweaks([E.BY_ID["ultimate_power"]], log, header=False)
R["reapply"] = [E.JOURNAL.has("ultimate_power"), E.active_scheme(), pol()]
E.undo_ids(["lock_power", "ultimate_power"], log)
R["end"] = [E.JOURNAL.has("ultimate_power"), E.JOURNAL.has("lock_power"), E.active_scheme(), pol()]
print("RESULT " + json.dumps(R, default=str))
"""


def test_ultimate_undo_reapply_with_locked_scheme():
    if not IS_WIN or not os.environ.get("GITHUB_ACTIONS"):
        skip("changes the real power plan — only on a Windows CI runner")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="oxpl_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("OPTIMAX_DEMO", None)
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    assert r["admin"]
    assert r["applied"][:2] == [True, True]
    assert r["undo_ult"][0] is False, r
    assert r["undo_ult"][1] == r["start"] == r["undo_ult"][2], "the lock follows the restored plan"
    assert r["reapply"][0] is True and r["reapply"][1] == r["reapply"][2], "and the new Ultimate plan"
    assert r["end"][:3] == [False, False, r["start"]] and r["end"][3] is None, r
