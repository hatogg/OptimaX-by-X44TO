"""7.3: прив'язка переривань відеокарти до ядра (Interrupt Affinity Policy) — список ядер, рекомендоване ядро,
запис через журнал, відкат і рядок у списку MSI Mode."""
import json
import subprocess
import sys

from _util import ROOT, env_for, has_qt, skip, tail

SCRIPT = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import hardware as H, rescue as RS
R = {}
cpus = H.irq_cpus()
R["cpus"] = cpus
R["rec"] = H.irq_recommended(cpus)
dev = [d for d in H.msi_devices() if d["cls"] == "Display"][0]
R["before"] = dev["irq"]
log = lambda *a: None
t = H.irq_tweak(dev, 2)
R["ops"] = [[o[0], o[2], o[3].hex() if isinstance(o[3], bytes) else o[3], o[4]] for o in t.ops]
R["key"] = t.ops[0][1]
r1 = H.set_irq(dev, 2, log)
R["r1"] = bool(r1.get("ok")) and not r1.get("fail")
R["after"] = H.irq_state(dev["id"])
tid = "irq:" + dev["id"]
undo = E.JOURNAL.get(tid)["undo"]
R["valid"] = bool(undo) and all(E.valid_undo(u) for u in undo)
R["rescue"] = [l for u in undo for l in RS.undo_lines(u)]
r2 = H.set_irq(dev, 4, log)  # друга зміна: спершу відкат першої, потім нова
R["after2"] = H.irq_state(dev["id"])
R["n_entries"] = sum(1 for i in E.JOURNAL.newest_first() if i.startswith("irq:"))
r3 = H.set_irq(dev, None, log)
R["auto"] = [H.irq_state(dev["id"]), E.JOURNAL.has(tid), bool(r3.get("ok"))]
try:
    H.irq_tweak(dev, 64)
    R["guard"] = False
except ValueError:
    R["guard"] = True
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def _run(code, demo="gaming"):
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env_for(demo), capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    return json.loads(line[7:])


def test_irq_through_journal():
    r = _run(SCRIPT)
    cpus = r["cpus"]
    # i7-13700K (демо): 8 P-ядер із SMT і 8 E-ядер; другий потік SMT у список не потрапляє
    assert [c["cpu"] for c in cpus[:3]] == [0, 2, 4] and cpus[0]["kind"] == "P" and cpus[-1]["kind"] == "E"
    assert len(cpus) == 16 and cpus[8]["cpu"] == 16
    assert r["rec"] == 2, "друге P-ядро, не ядро 0"
    assert r["before"] is None
    assert r["key"].endswith(r"\Device Parameters\Interrupt Management\Affinity Policy")
    assert r["ops"] == [["reg", "DevicePolicy", 4, "dword"],
                        ["reg", "AssignmentSetOverride", "0400000000000000", "bin"]]
    assert r["r1"] and r["after"] == [2] and r["valid"]
    assert r["rescue"] and all("Affinity Policy" in x for x in r["rescue"] if x.startswith("reg "))
    assert r["after2"] == [4] and r["n_entries"] == 1
    assert r["auto"] == [None, False, True], "«Авто» — відкат через журнал, запису не лишається"
    assert r["guard"]


def test_irq_old_cpu_has_no_recommendation():
    r = _run("import json,sys\nsys.argv=['x','--dry-run']\nimport engine as E\nE.IS_WIN=False\nimport hardware as H\n"
             "c=H.irq_cpus()\none=H.irq_recommended([{'cpu': 0, 'core': 0, 'kind': ''}])\n"
             "print('RESULT '+json.dumps([c, H.irq_recommended(c), one]))", demo="old")
    cpus, rec, one = r
    assert [c["cpu"] for c in cpus] == [0, 1] and all(c["kind"] == "" for c in cpus) and rec == 1
    assert one is None, "одне ядро — нема куди переносити"


UI = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication, QComboBox
app = QApplication(sys.argv)
import engine as E
E.IS_WIN = False
import hardware as H, pages_tools as PT
from PyQt6.QtWidgets import QWidget
class Page:
    pass
pg = Page()
pg.cpus = H.irq_cpus()
calls = []
pg.set_msi = lambda *a: None
pg.set_irq = lambda row, cpu: calls.append(cpu)
devs = H.msi_devices()
rows = {d["cls"]: PT.MsiRow(d, pg) for d in devs}
cb = rows["Display"].irq
R = {"gpu": cb is not None, "net": rows["Net"].irq is None, "n": cb.count(), "first": cb.itemData(0),
     "rec": [cb.itemText(i) for i in range(cb.count()) if cb.itemData(i) == 2][0]}
cb.activated.emit(2)
R["calls"] = calls
d = dict(devs[0], irq=[1, 3])
R["custom"] = PT.MsiRow(d, pg).irq.currentData()
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_irq_row_ui():
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(UI)
    assert r["gpu"] and r["net"], "лише відеокарта: мережі з RSS одне ядро шкодить"
    assert r["n"] == 17 and r["first"] is None and "рекомендовано" in r["rec"]
    assert r["calls"] == [2], "пункт 2: Авто, CPU 0, CPU 2"
    assert r["custom"] == "keep"
