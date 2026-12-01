"""7.4: час завантаження Windows з журналу Diagnostics-Performance — розбір подій, «до / після змін», що гальмує."""
import json
import subprocess
import sys

from _util import ROOT, env_for, has_qt, skip, tail

SCRIPT = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import boottime as BT
NOW = 1_800_000_000
D = 86400
ev = [dict(id=100, t=NOW - 10 * D, boot="30000", main="20000", post="10000"),
      dict(id=100, t=NOW - 9 * D, boot="28000", main="18000", post="10000"),
      dict(id=100, t=NOW - 8 * D, boot="26000", main="16000", post="10000"),
      dict(id=100, t=NOW - 2 * D, boot="20000", main="12000", post="8000"),
      dict(id=100, t=NOW - 1 * D, boot="18000", main="10000", post="8000"),
      dict(id=100, t=NOW - 3 * D, boot="", main="1", post="1"),           # без BootTime — пропускаємо
      dict(id=100, t=NOW - 4 * D, boot="-5", main=None),                  # сміття
      dict(id=101, t=NOW - 3 * D, name="OneDrive.exe", fname="Microsoft OneDrive", total="3000", degr="2000"),
      dict(id=101, t=NOW - 2 * D, name="OneDrive.exe", fname="Microsoft OneDrive", total="5000", degr="4000"),
      dict(id=103, t=NOW - 5 * D, name="SysMain", fname="SysMain", total="2500", degr="1000"),
      dict(id=102, t=NOW - 40 * D, name="old.sys", fname="Old", total="9000", degr="9000"),   # старше 30 днів
      dict(id=999, t=NOW, name="x")]
a = BT.analyze(ev, changed_at=NOW - 5 * D, now=NOW)
one = BT.analyze(ev[:4], changed_at=NOW - 5 * D, now=NOW)
err = BT.analyze([dict(error="Access denied")], now=NOW)
empty = BT.analyze([], now=NOW)
demo = BT.collect()
print("RESULT " + json.dumps(dict(a=a, one=one, err=err, empty=empty,
                                  demo=dict(n=len(demo["boots"]), b=demo["before"], a=demo["after"],
                                            slow=len(demo["slow"])))))
"""


def _run(code):
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    return json.loads(line[7:])


def test_boot_analyze():
    r = _run(SCRIPT)
    a = r["a"]
    assert [b["total"] for b in a["boots"]] == [18000, 20000, 26000, 28000, 30000], "новіші першими, сміття — геть"
    assert a["last"]["main"] == 10000 and a["median"] == 26000 and a["main_median"] == 16000
    assert (a["before"], a["after"], a["n_before"], a["n_after"]) == (18000, 11000, 3, 2)
    assert [(s["name"], s["n"], s["degr_avg"]) for s in a["slow"]] == [("Microsoft OneDrive", 2, 3000),
                                                                        ("SysMain", 1, 1000)]
    assert r["one"]["before"] is None, "після змін лише одне завантаження — без висновків"
    assert r["err"]["error"] == "Access denied" and r["err"]["last"] is None
    assert r["empty"]["boots"] == [] and r["empty"]["error"] is None
    d = r["demo"]
    assert d["n"] == 12 and d["b"] > d["a"] and d["slow"] >= 4


UI = r"""
import json, sys
sys.path.insert(0, "tests/scripts")
import _boot
sys.argv = _boot.argv("--lang=uk")
import optimizer as O
app = O.QApplication(sys.argv)
O.apply_theme(app)
import pages_hwc2 as P2, boottime as BT
w = O.Main()
hc = w.pages["hwcenter"]
hc.show_section("boot")
import time
now = int(time.time())
P2.fill_boot(hc, BT.analyze(BT._demo_events(now), now - 7 * 86400, now))  # демо-події і на Windows (CI)
w.resize(1200, 800)
hc.boot_bars.grab()
print("RESULT " + json.dumps(dict(sum=hc.boot_sum.text(), rows=hc.boot_slow.count(),
                                  bars=len(hc.boot_bars.boots), group=hc.chips["boot"].isChecked())))
"""


def test_boot_section_ui():
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(UI)
    assert r["bars"] == 12 and r["rows"] >= 4 and r["group"]
    assert "Останнє" in r["sum"] and "до змін OptimaX" in r["sum"] and "−" in r["sum"]


def test_boot_events_on_windows():
    if sys.platform != "win32":
        skip("журнал подій — лише Windows")
    code = "import json,sys\nsys.argv=['x']\nimport boottime as BT\nr=BT.collect()\nprint('RESULT '+json.dumps(r))"
    r = _run(code)
    # на сервері CI журнал може бути порожнім — головне, що читання не падає й формат правильний
    assert isinstance(r["boots"], list) and isinstance(r["slow"], list)
    assert all(b["total"] > 0 for b in r["boots"])
