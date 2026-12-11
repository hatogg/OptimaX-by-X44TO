"""7.7: повноекранна гра на майнінговій карті впирається в 60 FPS (прямий режим виводу) — вікно-піксель поверх неї
лише над відомою грою на весь монітор, лише з майнінговою картою і лише з увімкненим перемикачем."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

CODE = r"""
import json
import optimax_path
import features as F, mining as MG
HW = {"mining_gpu": "P106-100"}
FG = dict(exe="standknife.exe", full=True, monitor=(0, 0, 1920, 1080))
K = {"standknife.exe"}
R = [MG.flip_target(FG, K, HW), MG.flip_target(dict(FG, full=False), K, HW), MG.flip_target(FG, {"cs2.exe"}, HW),
     MG.flip_target(FG, K, {}), MG.flip_target(FG, K, HW, "Intel(R) HD Graphics 4000"),
     MG.flip_target(FG, K, HW, "NVIDIA P106-100")]
F.CFG["mining"] = dict(F.CFG["mining"] or {}, unlock60=False)
R.append(MG.flip_target(FG, K, HW))
print("RESULT " + json.dumps(R))
"""


def test_only_known_fullscreen_games_on_a_mining_pc():
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env_for("mining"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    # на весь монітор і відома гра — так; у вікні, невідома програма, без майнінгової карти, перемикач вимкнено — ні
    # 7.7 (аудит): гру малює вбудована — вікно не потрібне; малює NVIDIA — так
    assert json.loads(line[7:]) == [[0, 0, 1920, 1080], None, None, None, None, [0, 0, 1920, 1080], None]
