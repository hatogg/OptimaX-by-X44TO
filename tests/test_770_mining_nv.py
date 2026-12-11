"""7.7: гра на майнінговій карті NVIDIA — профіль драйвера без VSync і обмежувача кадрів (ліміт 60 FPS), з відкатом
разом з іншими призначеннями «Майнінгової карти»; ручна сторінка драйвера NVIDIA ці два параметри не перехоплює."""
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
import engine as E, hardware as H, mining as MG, nvdrs as NV
R = {}
hw = H.detect_hw()
R["nv"] = MG.nv_mining(hw)
R["amd"] = MG.nv_mining({"mining": [{"name": "AMD Radeon RX 470 Mining", "model": "RX 470"}]})
games = MG.discover()
r = MG.assign(lambda *a: None, hw, games)
R["res"] = [r.get("assigned"), r.get("nv")]
R["ids"] = sorted(i for i in E.JOURNAL.newest_first() if i.startswith("mining:nv:"))
R["valid"] = all(E.valid_undo(u) for i in R["ids"] for u in E.JOURNAL.get(i)["undo"])
r2 = MG.assign(lambda *a: None, hw, games)
R["again"] = r2.get("nv", 0)
t = NV.change_tweak("cs2.exe", {"vsync": NV.SETTINGS["vsync"][1]["on"], "power": 1})
log = []
E.apply_tweaks([t], log.append, header=False)
R["held"] = any("Mining card" in x or "Майнінгова" in x for x in log)
E.undo_ids([NV.tweak_id("cs2.exe")], lambda *a: None)
R["skip_manual"] = MG.nv_tweak("CS2", "D:\\\\x\\\\cs2.exe") is not None
MG.revert(lambda *a: None)
R["left"] = [i for i in E.JOURNAL.newest_first() if i.startswith(("mining:", "gpu:"))]
print("RESULT " + json.dumps(R))
"""


def test_mining_nvidia_no_frame_cap_with_undo():
    if IS_WIN:
        skip("demo hardware runs only outside Windows")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="ox77m_"), OPTIMAX_DEMO="mining", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1", QT_QPA_PLATFORM="offscreen")
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["nv"] is True and r["amd"] is False
    assert r["res"][1] == len(r["ids"]) >= 1 and "mining:nv:cs2.exe" in r["ids"] and r["valid"], r
    assert r["again"] == 0, "second assign adds nothing"
    assert r["held"], "the NVIDIA profile page doesn't take over VSync held by the mining card"
    assert r["left"] == [], r["left"]
