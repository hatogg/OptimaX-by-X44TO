"""7.4: «Високий пріоритет усім іграм» — IFEO PerfOptions через журнал: лише безпечні імена exe, без дублю з «Моїх
ігор», вимкнення — відкат усього; OptimaX-Rescue.cmd уміє повернути."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

SCRIPT = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import features as F, rescue as RS
R = {}
R["ok"] = [F.prio_exe_ok(n) for n in ("cs2.exe", "Valorant-Win64-Shipping.exe", "svchost.exe", "launcher.exe",
                                     "..\\evil.exe", "a\\b.exe", "x.exe\x00", "csrss.exe", "notes.txt")]
F.CFG["games"] = [{"path": "C:\\Games\\Mine\\mine.exe", "prio": True}]
names = {"cs2.exe", "mine.exe", "launcher.exe", "eldenring.exe"}
F.CFG["games_prio_all"] = False
R["off"] = F.prio_all_state(names)
F.CFG["games_prio_all"] = True
R["state"] = F.prio_all_state(names)
log = lambda *a: None
R["sync"] = F.sync_prio_all(names, log)
R["journal"] = sorted(t for t in E.JOURNAL.newest_first() if t.startswith(F.PRIO_ALL))
t = F.prio_all_tweak("cs2.exe")
R["ops"] = [[o[1].split("\\")[-2:], o[2], o[3]] for o in t.ops]
undo = E.JOURNAL.get("gameprio:cs2.exe")["undo"]
R["valid"] = all(E.valid_undo(u) for u in undo) and bool(undo)
R["rescue"] = [l for u in undo for l in RS.undo_lines(u)]
R["again"] = F.prio_all_state(names)
F.CFG["games_prio_all"] = False
R["sync_off"] = F.sync_prio_all(names, log)
R["left"] = [t for t in E.JOURNAL.newest_first() if t.startswith(F.PRIO_ALL)]
print("RESULT " + json.dumps(R))
"""


def test_prio_all_games():
    p = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["ok"] == [True, True, False, False, False, False, False, False, False]
    assert r["off"] == [[], []]
    assert r["state"] == [["cs2.exe", "eldenring.exe"], []], "mine.exe — уже з «Моїх ігор», launcher.exe — загальне"
    assert r["sync"]["added"] == 2 and r["journal"] == ["gameprio:cs2.exe", "gameprio:eldenring.exe"]
    assert r["ops"] == [[["cs2.exe", "PerfOptions"], "CpuPriorityClass", 3],
                        [["cs2.exe", "PerfOptions"], "IoPriority", 3]]
    assert r["valid"] and r["rescue"] and all("cs2.exe" in x for x in r["rescue"])
    assert r["again"] == [[], []]
    assert r["sync_off"]["removed"] == 2 and r["left"] == []
