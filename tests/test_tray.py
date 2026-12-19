"""7.4: значок у треї не губиться: автозапуск (--tray) додає його ще кілька разів, а нова панель задач (Провідник
з'явився пізніше чи перезапустився) — привід додати його знову. Без значка прихований OptimaX не відкрити."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

SCRIPT = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk", "--tray"]
import _boot  # noqa: F401
import optimizer as O
O.F.CFG["onboarded"] = True  # 7.8: наявна інсталяція — без знайомства першого запуску
from PyQt6.QtCore import QTimer
app = O.QApplication(sys.argv)
shots = []
real = QTimer.singleShot
QTimer.singleShot = lambda ms, *a: shots.append(ms) if a and getattr(a[0], "__name__", "") == "_tray_readd" \
    else real(ms, *a)
w = O.Main(start_hidden=True)
R = {"scheduled": [m for m in shots]}
shots.clear()
hw = iter([0, 0, 777, 777, 888])
O.Main._taskbar_hwnd = staticmethod(lambda: next(hw))
w._taskbar = 0
for _ in range(5):
    w._tray_watch()
R["watch"] = shots
print("RESULT " + json.dumps(R))
w.quitting = True
"""


def test_tray_icon_is_readded():
    p = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT + "/tests/scripts", env=env_for("gaming"),
                       capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    assert r["scheduled"] == [5000, 20000, 60000], r
    assert r["watch"] == [1500, 1500], "taskbar appeared, then Explorer restarted — re-add both times"
