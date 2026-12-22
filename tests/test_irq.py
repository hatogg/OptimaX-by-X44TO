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
    assert [c["cpu"] for c in cpus] == [0, 1] and all(c["kind"] == "" for c in cpus)
    assert rec is None, "7.4.1: менше 4 фізичних ядер — прив'язку не радимо"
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
cb.activated.emit(1)
R["calls"] = calls
R["items"] = [cb.itemData(i) for i in range(cb.count())]
d = dict(devs[0], irq=[1, 3])
R["custom"] = PT.MsiRow(d, pg).irq.currentData()
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_irq_row_ui():
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(UI)
    assert r["gpu"] and r["net"], "лише відеокарта: мережі з RSS одне ядро шкодить"
    # 7.4.1: лише P-ядра без ядра 0 (демо i7-13700K: 8 P-ядер → 7 у списку) — ні ядра 0, ні E-ядер
    assert r["n"] == 8 and r["first"] is None and "рекомендовано" in r["rec"]
    assert r["items"] == [None, 2, 4, 6, 8, 10, 12, 14]
    assert r["calls"] == [2], "пункт 1: Авто, CPU 2"
    assert r["custom"] == "keep"


RANK = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import hardware as H, latencytest as LT
cpus = H.irq_cpus()
st = LT.demo_state("latency_etw", 30, 30, True)
res = H.irq_rank(cpus, st["cores"], 30)
# справжня агрегація ExecStats (частота 10 МГц: 1 тік = 0.1 мкс)
s = LT.ExecStats(10_000_000)
NAMES = {1: "nvlddmkm.sys", 2: "ndis.sys", 3: "storport.sys", 4: "ACPI.sys"}
class DM:
    def lookup(self, a):
        return NAMES[a]
s.gpu_of = lambda r: NAMES[r] == "nvlddmkm.sys"
T0 = 10_000_000
for i in range(10):
    base = T0 + i * 10_000                                 # кожну 1 мс
    s.add(False, base + 500, base, 1, 0)                   # відеокарта на ядрі 0: 50 мкс — не рахується в зайнятості
    s.add(False, base + 2100, base + 2000, 2, 0)           # мережа на ядрі 0: 10 мкс
    s.add(True, base + 3030, base + 3000, 3, 2)            # диск на ядрі 2: 3 мкс
    # ACPI DPC 20 мкс на ядрі 4, посеред нього переривання диска 5 мкс: подія ISR приходить першою (закінчилась раніше)
    s.add(True, base + 4150, base + 4100, 3, 4)
    s.add(False, base + 4200, base + 4000, 4, 4)
# друга секунда: ще один DPC мережі на ядрі 0
s.add(False, T0 + 12_000_100, T0 + 12_000_000, 2, 0)
s.finish()
cores = {c["cpu"]: c for c in s.cores(DM())}
running = LT.demo_state("latency_etw", 5, 30, False)["cores"]
# нічия: два ядра з однаковою часткою, у другого — коротші найдовші виклики
two = [dict(cpu=2, core=1, kind="", mask=4), dict(cpu=4, core=2, kind="", mask=16)]
fb = LT.fine_bucket
tie = H.irq_rank(two, [dict(cpu=2, busy=100.0, series=[10.0] * 10, hist=[[fb(5), 99], [fb(400), 1]], max=400, n=100),
                       dict(cpu=4, busy=100.0, series=[11.0, 9.0] * 5, hist=[[fb(5), 99], [fb(30), 1]], max=30,
                            n=100)], 10)
sure = H.irq_rank(two, [dict(cpu=2, busy=1000.0, series=[100.0] * 10, hist=[], max=9, n=1),
                        dict(cpu=4, busy=10.0, series=[1.0] * 10, hist=[], max=9, n=1)], 10, lost=5, events=995)
print("RESULT " + json.dumps({"res": res, "cores": cores, "running": running, "tie": tie, "sure": sure,
                              "e": [r for r in res["rank"] if r["kind"] == "E"],
                              "empty": H.irq_rank(cpus, [], 30)}))
"""


def test_irq_rank_by_dpc_isr():
    r = _run(RANK)
    res = r["res"]
    rank = res["rank"]
    assert rank[0]["cpu"] == 6 and rank[0]["kind"] == "P", "найтихіше P-ядро (демо — як у LatencyMon-прикладі)"
    assert res["confident"] and res["tie"] == [6]
    assert all(x["cpu"] != 0 for x in rank), "7.4.1: ядро 0 не пропонується зовсім (раніше — останнім)"
    assert len(rank) == 7 and r["e"] == [] and r["empty"]["rank"] == []
    assert abs(rank[0]["share"] - 0.005) < 0.001, "обидва потоки SMT ядра 3 (CPU 6 і 7), середнє на потік"
    assert rank[0]["err"] > 0 and rank[0]["max_us"] >= rank[0]["p999"] >= rank[0]["p99"] > 0
    assert r["running"] == []


def test_exec_stats_core_time_is_exact():
    """Зайнятість ядра — об'єднання проміжків: вкладене переривання не рахується двічі, відеокарта — окремо."""
    c = {int(k): v for k, v in _run(RANK)["cores"].items()}
    c0, c2, c4 = c[0], c[2], c[4]
    assert c0["busy"] == 110.0, "10 × 10 мкс мережі + 10 мкс у другій секунді; 50 мкс відеокарти не входять"
    assert c0["own_n"] == 10 and c0["own_sum"] == 500 and c0["n"] == 11
    assert c0["series"] == [100.0, 10.0], "по секундах"
    assert c2["busy"] == 30.0 and c2["n"] == 10
    assert c4["busy"] == 200.0, "DPC 20 мкс з вкладеним ISR 5 мкс — 20 мкс, а не 25"
    assert c4["sum"] == 250, "сума тривалостей (як у LatencyMon) — окремо, з вкладеними"
    assert sum(n for _, n in c4["hist"]) == 20


def test_irq_rank_tie_and_loss():
    r = _run(RANK)
    tie, sure = r["tie"], r["sure"]
    assert not tie["confident"] and sorted(tie["tie"]) == [2, 4]
    assert tie["rank"][0]["cpu"] == 4, "рівні частки — перемагає ядро з коротшими найдовшими викликами"
    assert sure["confident"] and sure["rank"][0]["cpu"] == 4 and sure["lost_pct"] == 0.5


PICK = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
import engine as E
E.IS_WIN = False
import hardware as H, pages_tools as PT
asked, bound = [], []
PT.Ask.ask = staticmethod(lambda parent, title, text, ok=None, kind="primary": asked.append((text, ok)) or True)
PT.Ask.info = staticmethod(lambda parent, title, text: asked.append((text, None)))
bc = PT.BuildCheck.__new__(PT.BuildCheck)
bc.page, bc.cpus, bc.irq_run = QWidget(), H.irq_cpus(), None
bc.set_irq = lambda row, cpu: bound.append(cpu)
gpu = [d for d in H.msi_devices() if d["cls"] == "Display"][0]
row = PT.MsiRow(gpu, bc)
bc.msi_rows = [row]
bc.irq_seconds = 0
bc.pick_irq(row, 30)
busy = [row.pick.isEnabled(), row.pick.text()]
t0 = time.time()
while bc.irq_run and time.time() - t0 < 10:
    app.processEvents()
    time.sleep(0.05)
print("RESULT " + json.dumps({"busy": busy, "asked": asked, "bound": bound, "text": row.pick.text()},
                             ensure_ascii=False))
"""


def test_irq_pick_flow():
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(PICK)
    assert r["busy"][0] is False and "Замір" not in r["busy"][1]
    assert r["bound"] == [6] and len(r["asked"]) == 1
    text, ok = r["asked"][0]
    assert "CPU 6" in text and ok == "Прив'язати до CPU 6" and text.count("\n") >= 6
    assert "± " in text and "99.9 %" in text and "вибір надійний" in text
    assert r["text"] == "Підібрати за DPC/ISR"


USB = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import engine as E
E.IS_WIN = False
import hardware as H, latencytest as LT, pages_tools as PT
devs = H.msi_devices()
usb = [d for d in devs if d["cls"] == "USB"][0]
gpu = [d for d in devs if d["cls"] == "Display"][0]
class Page:
    pass
pg = Page()
pg.cpus = H.irq_cpus()
pg.set_msi = pg.set_irq = lambda *a: None
gpu["irq"] = [2]
usb["others"] = [2]
row = PT.MsiRow(usb, pg)
rec = [row.irq.itemData(i) for i in range(row.irq.count()) if "рекомендовано" in row.irq.itemText(i)]
cpus = H.irq_cpus()
st = LT.demo_state("latency_etw", 30, 30, True)
free = H.irq_rank(cpus, st["cores"], 30)
taken = H.irq_rank(cpus, st["cores"], 30, avoid=[6])
print("RESULT " + json.dumps({"usb": {k: usb[k] for k in ("msi_ok", "mouse", "irq")}, "sw": row.sw.isVisibleTo(row),
                              "has_irq": row.irq is not None, "rec": rec, "free": free["rank"][0]["cpu"],
                              "taken": [taken["rank"][0]["cpu"], taken["rank"][-1]["cpu"], taken["rank"][-1]["taken"]],
                              "order": [d["cls"] for d in devs]}, ensure_ascii=False))
"""


def test_irq_usb_mouse_controller():
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(USB)
    assert r["usb"] == {"msi_ok": False, "mouse": True, "irq": None}
    assert r["order"][-1] == "USB" and "USB" in r["order"]
    assert r["sw"] is False and r["has_irq"], "USB: лише прив'язка до ядра, без перемикача MSI"
    assert r["rec"] == [4], "CPU 2 зайняте відеокартою — радимо наступне P-ядро"
    assert r["free"] == 6 and r["taken"] == [10, 6, True], "ядро відеокарти — в кінці, позначене"


def test_mouse_controllers_on_windows():
    """Справжній ланцюжок «миша → … → PCI-контролер» (на сервері CI миші може не бути — тоді порожньо)."""
    if sys.platform != "win32":
        skip("PnP — лише Windows")
    code = ("import json,sys\nsys.argv=['x']\nimport hardware as H\nm=H.mouse_controllers()\n"
            "d=H.msi_devices()\nprint('RESULT '+json.dumps([sorted(m), [x['cls'] for x in d]]))")
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    mice, classes = json.loads(line[7:])
    assert all(m.upper().startswith("PCI\\") for m in mice), mice
    assert set(classes) <= {"Display", "Net", "MEDIA", "USB"}, classes


def test_irq_rank_single_free_core_not_confident():
    r = _run("import json,sys\nsys.argv=['x','--dry-run']\nimport engine as E\nE.IS_WIN=False\nimport hardware as H\n"
             "two=[dict(cpu=2,core=1,kind='',mask=4),dict(cpu=4,core=2,kind='',mask=16)]\n"
             "c=[dict(cpu=2,busy=4000.0,series=[400.0]*10,hist=[],max=9,n=1),"
             "dict(cpu=4,busy=10.0,series=[1.0]*10,hist=[],max=9,n=1)]\n"
             "print('RESULT '+json.dumps(H.irq_rank(two,c,10,avoid=[4])))")
    assert r["rank"][0]["cpu"] == 2 and not r["confident"], "одне незайняте ядро — не «надійно»"


PLAN = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import hardware as H
R = {}
cpus = H.irq_cpus()
devs = H.msi_devices()
gpu = [d for d in devs if d["cls"] == "Display"][0]
usb = [d for d in devs if d["cls"] == "USB"][0]
irq = [d for d in devs if d["cls"] in ("Display", "USB")]
R["fresh"] = [H.irq_plan(irq, cpus)[gpu["id"]], H.irq_plan(irq, cpus)[usb["id"]]]
gpu["irq"] = [6]
R["gpu_bound"] = [H.irq_plan(irq, cpus)[gpu["id"]], H.irq_plan(irq, cpus)[usb["id"]]]
gpu["irq"] = [0, 1]  # чужа прив'язка (ядро 0) — ядро не вважаємо «нашим», але й не радимо його іншим
R["foreign"] = [H.irq_plan(irq, cpus)[gpu["id"]], H.irq_plan(irq, cpus)[usb["id"]]]
gpu["irq"] = None
log = lambda *a: None
R["core0"] = H.set_irq(gpu, 0, log)
R["ecore"] = H.set_irq(gpu, 16, log)
R["journal"] = E.JOURNAL.has("irq:" + gpu["id"])
R["ok"] = H.set_irq(gpu, 14, log).get("ok")
R["stale0"] = H.irq_stale()
H._cores = lambda: [(1, 3 << (2 * i)) for i in range(4)]  # у BIOS лишили 4 ядра: CPU 14 більше немає
R["stale"] = H.irq_stale() == [gpu["id"]]
print("RESULT " + json.dumps(R))
"""


def test_irq_plan_distinct_and_only_allowed_cores():
    """7.4.1: відеокарті й миші — різні ядра одразу (раніше обом «рекомендовано CPU 2»); ядро 0 і E-ядра
    не ставляться навіть вручну; прив'язка до процесора, якого вже немає, — помітна."""
    r = _run(PLAN)
    assert r["fresh"] == [2, 4], "відеокарта — перше дозволене ядро, миша — наступне"
    assert r["gpu_bound"] == [6, 2], "прив'язана відеокарта лишається на своєму, миші — перше вільне"
    assert r["foreign"] == [2, 4], "чужа прив'язка до ядра 0 — відеокарті радимо перенести на CPU 2"
    assert r["core0"] == {"ok": 0, "fail": 1} and r["ecore"] == {"ok": 0, "fail": 1} and not r["journal"]
    assert r["ok"] and r["stale0"] == [] and r["stale"]


FEW = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import engine as E
E.IS_WIN = False
import hardware as H, pages_tools as PT
class Page:
    pass
pg = Page()
pg.cpus = H.irq_cpus()
pg.set_msi = pg.set_irq = lambda *a: None
devs = H.msi_devices()
gpu = [d for d in devs if d["cls"] == "Display"][0]
row = PT.MsiRow(gpu, pg)
R = {"plan": H.irq_plan([gpu], pg.cpus), "items": [row.irq.itemData(i) for i in range(row.irq.count())],
     "pick": row.pick.isVisibleTo(row), "set": H.set_irq(gpu, 1, lambda *a: None)}
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_irq_few_cores_keeps_auto():
    """7.4.1: 2 ядра (демо «старий ПК») — лише «Авто», без «Підібрати», set_irq відмовляє."""
    if not has_qt():
        skip("PyQt6 не встановлено")
    r = _run(FEW, demo="old")
    assert list(r["plan"].values()) == [None] and r["items"] == [None] and r["pick"] is False
    assert r["set"] == {"ok": 0, "fail": 1}


SHOOTER = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import hardware as H
log = lambda *a: None
devs, cpus = H.msi_devices(), H.irq_cpus()
s = H.irq_shooter(devs, cpus)
R = {"kind": s["kind"], "why": s["why"], "plan": [[d["cls"], c] for d, c in s["plan"]]}
igpu = dict(id="PCI\\\\IGPU", name="Intel(R) Iris(R) Xe Graphics", cls="Display", irq=[2])
R["igpu"] = [[d["name"], c] for d, c in H.irq_shooter([igpu] + devs, cpus)["plan"]]
fast = H.irq_cpus({c["cpu"]: 110 - i for i, c in enumerate(cpus)})  # перші ядра — найшвидші
R["fast"] = [c for _d, c in H.irq_shooter(devs, fast)["plan"]]
R["rank"] = [r["cpu"] for r in H.irq_rank(cpus, [dict(cpu=c["cpu"], sum=float(c["cpu"])) for c in cpus], 10)["rank"]]
if s["plan"]:
    R["set"] = H.set_irq_many(s["plan"], log)
    now = H.msi_devices()
    R["again"] = all(d["irq"] == [c] for d, c in H.irq_shooter(now, cpus)["plan"])
    R["undo"] = H.set_irq_many([(d, None) for d in now if E.JOURNAL.has("irq:" + d["id"])], log)
    R["left"] = [d["irq"] for d in H.msi_devices() if d["irq"]] + [i for i in E.JOURNAL.newest_first() if "irq:" in i]
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_irq_for_shooters_fits_each_cpu():
    """7.9: «Переривання для шутерів» — ядра під процесор: гібридний Intel — P-ядра, двокристальний X3D — кристал без
    3D V-Cache, один кристал — будь-яке, крім ядра 0; 4 ядра — нічого. Застосування й відкат — через журнал."""
    r = _run(SHOOTER, demo="gaming")
    assert r["kind"] == "hybrid" and r["plan"] == [["Display", 2], ["USB", 4]], r
    assert r["fast"] == [14, 12], "найшвидші ядра — грі, перериванням — найповільніші з P-ядер"
    assert r["set"]["ok"] == 2 and not r["set"]["fail"] and r["again"], r
    assert r["undo"]["ok"] == 2 and r["left"] == [], r
    r = _run(SHOOTER, demo="laptop")  # 4 P-ядра + 8 E: вбудовану графіку не чіпаємо і її ядро не займаємо
    assert r["plan"] == [["Display", 2], ["USB", 4]] and [c for _n, c in r["igpu"]] == [4, 6], r
    assert not any("Iris" in n for n, _c in r["igpu"]), r
    r = _run(SHOOTER, demo="x3d")
    assert r["kind"] == "x3d2" and r["plan"] == [["Display", 16], ["USB", 18]], r
    assert r["fast"] == [30, 28] and min(r["rank"]) == 16, "і за виміром DPC/ISR — не на кристалі з V-Cache"
    r = _run(SHOOTER, demo="ryzen")  # 9800X3D — один кристал
    assert r["kind"] == "plain" and r["plan"] == [["Display", 2], ["USB", 4]], r
    for demo in ("mining", "old"):
        r = _run(SHOOTER, demo=demo)
        assert r["why"] == "few" and r["plan"] == [], r


def test_core_perf_reads_the_real_event_log():
    """Подія 55 є в журналі — отже, і продуктивність ядер прочитано (назви полів події ті самі)."""
    if sys.platform != "win32":
        skip("лише Windows")
    n = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName="
                        "'Microsoft-Windows-Kernel-Processor-Power';Id=55} -EA SilentlyContinue).Count"],
                       capture_output=True, text=True, timeout=120).stdout.strip()
    if not n.isdigit() or int(n) == 0:
        skip("у журналі немає події 55")
    r = _run("import sys, json; sys.argv = ['x', '--dry-run']\nimport hardware as H\n"
             "print('RESULT ' + json.dumps(H.core_perf()))")
    assert r and all(1 <= v <= 9999 for v in r.values()), (n, r)
