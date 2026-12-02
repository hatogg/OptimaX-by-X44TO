"""7.4: температура відеокарт AMD (ADLX, лише читання): головна й «Датчики» більше не пишуть «Датчик недоступний»
для Radeon; NVIDIA — як і раніше першою; спільний сеанс ADLX завершується лише останнім, хто його відпустив;
найгарячіша точка не порівнюється з порогом самої карти."""
import json
import os
import subprocess
import sys

from _util import ROOT, env_for, tail

SCRIPT = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=en"]
import engine as E
import gpubench as GB, gputune as GT, hardware as H, sensors as SN
E.IS_WIN = True  # шлях Windows, але без справжніх драйверів: NVML і ADLX підмінено
R = {}

class NoNvml:
    ok = False
    def __init__(self, *a, **k): pass
    def close(self): pass

made = []
class FakeMon:
    temps = [61.0, 62.0, None]
    def __init__(self, name=""):
        made.append(name)
        self.ok, self.name = True, "AMD Radeon RX 9070 XT"
    def read(self):
        t = FakeMon.temps.pop(0) if FakeMon.temps else 63.0
        return {} if t is None else {"temp": t, "hotspot": t + 18, "power": 210.0}
    def close(self): self.ok = False

GB.Nvml = NoNvml
GT.AdlxMonitor = FakeMon
R["t"] = [H.gpu_temp(), H.gpu_temp()]
R["lost"] = H.gpu_temp()  # драйвер не дав температуру — «—», сеанс закрито
R["backoff"] = H.gpu_temp()  # і не відкриваємо знову на кожному такті
H._AMD_NEXT.clear()
R["again"] = H.gpu_temp()
R["made"] = len(made)

class FailMon(FakeMon):
    def __init__(self, name=""):
        made.append(name); self.ok = False
H._AMD_CACHE.clear(); H._AMD_NEXT.clear(); made.clear()
GT.AdlxMonitor = FailMon
R["none"] = [H.gpu_temp(), H.gpu_temp(), len(made)]

rows = []
SN.amd_rows(rows, "gpux0", "AMD Radeon RX 9070 XT", {"temp": 61.0, "hotspot": 95.0, "power": 210.0})
R["rows"] = [r["key"] for r in rows]
R["limits"] = [SN.limit_kind(r) for r in rows]

# спільний сеанс: два користувачі — ADLXTerminate лише після другого release
class FakeDll:
    def __init__(self): self.init = self.term = 0
    def ADLXQueryFullVersion(self, p): return 0
    class _Init:
        def __init__(self, dll): self.dll = dll
        def __call__(self, ver, pp):
            import ctypes
            self.dll.init += 1
            ctypes.cast(pp, ctypes.POINTER(ctypes.c_void_p))[0] = 1234
            return 0
    @property
    def ADLXInitialize(self):
        f = FakeDll._Init(self)
        return f
    def ADLXTerminate(self): self.term += 1; return 0

dll = FakeDll()
import ctypes
real = ctypes.CDLL
LOADED = []
ctypes.CDLL = lambda name: LOADED.append(name) or dll
import secfs as SF
SF.system_dir = lambda: "C:\\Windows\\System32"  # 7.4: ADLX — лише за повним шляхом у System32
GT.os.path.isfile = lambda p: p.lower().endswith("amdadlx64.dll")
a = GT.adlx_acquire(); b = GT.adlx_acquire()
GT.adlx_release(); after_one = dll.term
GT.adlx_release(); after_two = dll.term
GT.adlx_release()  # зайвий release нічого не ламає
ctypes.CDLL = real
R["shared"] = [a[1].value if hasattr(a[1], "value") else a[1], a == b, dll.init, after_one, after_two, dll.term]
R["loaded"] = LOADED
print("RESULT " + json.dumps(R))
"""


def test_amd_temperature_fallback():
    p = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["t"] == [61.0, 62.0], "Radeon temperature through ADLX when there is no NVIDIA card"
    assert r["lost"] is None and r["backoff"] is None and r["again"] == 63.0 and r["made"] == 2, r
    assert r["none"] == [None, None, 1], "no AMD driver: one quiet miss, then a pause — not a retry every tick"
    assert r["rows"] == ["sn.r.temp", "sn.r.hotspot", "sn.r.power"]
    assert r["limits"] == ["gpu", None, None], "hotspot is not compared with the card's own limit"
    assert r["shared"][1:] == [True, 1, 0, 1, 1], ("one ADLX session; terminated after the last release", r["shared"])
    assert r["loaded"] and all(os.path.dirname(x.replace("\\", "/")).lower().endswith("system32")
                               for x in r["loaded"]), ("ADLX by full System32 path only", r["loaded"])
