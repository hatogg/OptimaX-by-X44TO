"""
OptimaX — залізо: визначення компонентів, аналіз системи, перевірка збірки, MSI Mode,
батарея, пам'ять, заміри «до/після». Усе тут лише читає стан системи.
"""
from __future__ import annotations

import ctypes
import os
import re
import shutil
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from typing import Optional

import engine as E
import hwnative as HN
from i18n import tr

# 7.10: мобільний процесор у моноблоці чи міні-ПК (звіт i3-7100U + 940MX без ознак ноутбука): батареї немає, а нагрів і
# ліміт потужності — як у ноутбука, тож і план, і прогрів перед замірами — ноутбучні
MOBILE_CPU = re.compile(r"\bi[3579]-\d{3,5}(?:U|Y|H|HQ|HK|HX|P|G[147]|M|MQ|MX|QM)\b|"
                        r"\bCore(?:\(TM\))? (?:Ultra )?[3579] \d{3}(?:U|H|HX|HK|V|P)\b|"
                        r"\bRyzen(?: AI)? [3579](?: PRO)? \d{4}(?:U|H|HS|HX|HX3D|C)\b", re.I)
LAPTOP_CHASSIS = {8, 9, 10, 14, 30, 31, 32}
# 7.2.1: портативні консолі на Windows — за виробником і моделлю (Win32_ComputerSystem). Лише точні назви, без
# здогадок: якщо модель не впізнано, користувач сам вибере «Портативна консоль» у майстрі.
HANDHELD_MODEL = re.compile(r"ROG (?:Xbox )?Ally|\bRC7[123][A-Z]*\b|Legion Go|\bClaw\b|ONEXPLAYER|ONEXFLY|AOKZOE|"
                            r"AYANEO|AYADEVICE|ZOTAC GAMING ZONE|GPD WIN", re.I)
HANDHELD_EXACT = {("valve", "jupiter"), ("valve", "galileo")}  # Steam Deck LCD / OLED з Windows
# Lenovo пише в модель лише тип машини (інколи з повним номером моделі: 83L3001VUS). 7.2.2: крім Legion Go (83E1) —
# Legion Go S (83L3 — 8ARP1, 83N6 — 8APU1) і Legion Go 2 (83N0 — 8ASP2, 83N1 — 8AHP2), за документами Lenovo PSREF
LENOVO_HANDHELD = re.compile(r"(?:83E1|83L3|83N6|83N0|83N1)(?:[A-Z0-9]{6})?", re.I)


def is_handheld(vendor, model) -> bool:
    vendor, model = str(vendor or "").strip(), str(model or "").strip()
    first = (vendor.split() or [""])[0].lower()
    if first == "lenovo" and LENOVO_HANDHELD.fullmatch(model):
        return True
    return bool(HANDHELD_MODEL.search(f"{vendor} {model}")) or (first, model.lower()) in HANDHELD_EXACT
VIRTUAL_GPU = r"Parsec|Virtual|Remote|Indirect|Microsoft Basic|RDP|SpaceDesk|Moonlight|Sunshine|AnyDesk|TeamViewer|VNC|Citrix|Meta"


# ───────────────────────── ctypes-запити ─────────────────────────
def _efficiency_classes():
    """-> (кількість P-ядер, кількість E-ядер) через GetLogicalProcessorInformationEx."""
    k32 = ctypes.windll.kernel32
    size = ctypes.c_ulong(0)
    k32.GetLogicalProcessorInformationEx(0, None, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not k32.GetLogicalProcessorInformationEx(0, buf, ctypes.byref(size)):
        return 0, 0
    raw, off, classes = buf.raw, 0, []
    while off < size.value:
        rel = int.from_bytes(raw[off:off + 4], "little")
        sz = int.from_bytes(raw[off + 4:off + 8], "little")
        if rel == 0 and sz:  # RelationProcessorCore: EfficiencyClass лежить у байті 9
            classes.append(raw[off + 9])
        if not sz:
            break
        off += sz
    if not classes or len(set(classes)) < 2:
        return len(classes), 0
    top = max(classes)
    return sum(c == top for c in classes), sum(c != top for c in classes)


def _power_caps():
    """-> (кришка ноутбука є, Modern Standby) через CallNtPowerInformation(SystemPowerCapabilities)."""
    buf = ctypes.create_string_buffer(256)
    if ctypes.windll.powrprof.CallNtPowerInformation(4, None, 0, buf, 256) != 0:
        return False, False
    raw = buf.raw
    return bool(raw[2]), bool(raw[20])


def _battery() -> bool:
    class SPS(ctypes.Structure):
        _fields_ = [("AC", ctypes.c_ubyte), ("Flag", ctypes.c_ubyte), ("Pct", ctypes.c_ubyte),
                    ("Saver", ctypes.c_ubyte), ("Life", ctypes.c_ulong), ("Full", ctypes.c_ulong)]
    s = SPS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)) or s.Flag in (128, 255):
        return False
    # 7.5.1: ДБЖ (UPS) з USB Windows теж показує як батарею — тоді ПК вважався ноутбуком. У SystemPowerCapabilities
    # такі батареї позначено BatteriesAreShortTerm (байт 31)
    buf = ctypes.create_string_buffer(256)
    if ctypes.windll.powrprof.CallNtPowerInformation(4, None, 0, buf, 256) == 0 and buf.raw[31]:
        return False
    return True


VCACHE_MIN = 64 << 20  # байтів L3 на кристал


def cpu_topology() -> dict:
    """Маски логічних процесорів (група 0): P-ядра, кристал із 3D V-Cache, перший NUMA-вузол."""
    k32 = ctypes.windll.kernel32
    size = ctypes.c_ulong(0)
    k32.GetLogicalProcessorInformationEx(0xFFFF, None, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not k32.GetLogicalProcessorInformationEx(0xFFFF, buf, ctypes.byref(size)):
        return {}
    raw, off = buf.raw, 0
    u = lambda a, b: int.from_bytes(raw[off + a:off + b], "little")  # noqa: E731
    cores, l3, numa = [], [], []
    while off < size.value:
        rel, sz = u(0, 4), u(4, 8)
        if not sz:
            break
        if rel == 0 and u(40, 42) == 0:  # RelationProcessorCore
            cores.append((raw[off + 9], u(32, 40)))
        elif rel == 2 and raw[off + 8] == 3 and u(48, 50) == 0:  # RelationCache, L3
            l3.append((u(12, 16), u(40, 48)))
        elif rel == 1 and u(40, 42) == 0:  # RelationNumaNode
            numa.append(u(32, 40))
        off += sz
    res = {}
    if cores and len({e for e, _ in cores}) > 1:
        top = max(e for e, _ in cores)
        res["p_mask"] = sum(m for e, m in cores if e == top)
    # 7.9 (аудит): різний L3 — ще не V-Cache: у мобільних Ryzen AI (Zen 5 + Zen 5c) кеші 16 і 8 МБ, і «переривання для
    # шутерів» відправляли б миш і відеокарту на повільні ядра. Кристал із 3D V-Cache має 96 МБ, звичайний — до 32
    if len(l3) >= 2 and len({c for c, _ in l3}) > 1 and max(l3)[0] >= VCACHE_MIN:
        res["vcache_mask"] = max(l3)[1]
    if len(numa) >= 2:
        res["numa_mask"], res["numa_nodes"] = numa[0], len(numa)
    return res


class DISPLAY_DEVICEW(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("DeviceName", ctypes.c_wchar * 32), ("DeviceString", ctypes.c_wchar * 128),
                ("StateFlags", ctypes.c_ulong), ("DeviceID", ctypes.c_wchar * 128), ("DeviceKey", ctypes.c_wchar * 128)]


def display_adapter() -> str:
    """Назва відеоадаптера, до якого під'єднано основний монітор."""
    u = ctypes.windll.user32
    i = 0
    while i < 16:
        dd = DISPLAY_DEVICEW()
        dd.cb = ctypes.sizeof(dd)
        if not u.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
            break
        if dd.StateFlags & 0x4:  # DISPLAY_DEVICE_PRIMARY_DEVICE
            return dd.DeviceString
        i += 1
    return ""


class DEVMODEW(ctypes.Structure):
    _fields_ = [("dmDeviceName", ctypes.c_wchar * 32), ("dmSpecVersion", ctypes.c_ushort),
                ("dmDriverVersion", ctypes.c_ushort), ("dmSize", ctypes.c_ushort), ("dmDriverExtra", ctypes.c_ushort),
                ("dmFields", ctypes.c_ulong), ("dmUnion", ctypes.c_byte * 16), ("dmColor", ctypes.c_short),
                ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short),
                ("dmCollate", ctypes.c_short), ("dmFormName", ctypes.c_wchar * 32), ("dmLogPixels", ctypes.c_ushort),
                ("dmBitsPerPel", ctypes.c_ulong), ("dmPelsWidth", ctypes.c_ulong), ("dmPelsHeight", ctypes.c_ulong),
                ("dmDisplayFlags", ctypes.c_ulong), ("dmDisplayFrequency", ctypes.c_ulong),
                ("dmICMMethod", ctypes.c_ulong), ("dmICMIntent", ctypes.c_ulong), ("dmMediaType", ctypes.c_ulong),
                ("dmDitherType", ctypes.c_ulong), ("dmReserved1", ctypes.c_ulong), ("dmReserved2", ctypes.c_ulong),
                ("dmPanningWidth", ctypes.c_ulong), ("dmPanningHeight", ctypes.c_ulong)]


def refresh_rates():
    """-> (поточна частота, максимальна для поточної роздільності) основного монітора."""
    u = ctypes.windll.user32
    dm = DEVMODEW()
    dm.dmSize = ctypes.sizeof(dm)
    if not u.EnumDisplaySettingsW(None, -1, ctypes.byref(dm)):
        return 0, 0
    cur, w, h = dm.dmDisplayFrequency, dm.dmPelsWidth, dm.dmPelsHeight
    best, i = cur, 0
    m = DEVMODEW()
    m.dmSize = ctypes.sizeof(m)
    while u.EnumDisplaySettingsW(None, i, ctypes.byref(m)) and i < 2000:
        if m.dmPelsWidth == w and m.dmPelsHeight == h:
            best = max(best, m.dmDisplayFrequency)
        i += 1
    return cur, best


# ───────────────────────── визначення заліза ─────────────────────────
# Запити розбито на незалежні частини, що виконуються одночасно: служба сховища (Get-PhysicalDisk) на частині ПК
# відповідає хвилинами — раніше через неї спливав тайм-аут усього скрипту, і програма показувала «Не визначено» замість
# процесора й пам'яті. Помилки окремих команд не мають ламати JSON, тому вони приглушені.
PS_QUIET = "$ErrorActionPreference='SilentlyContinue';$WarningPreference='SilentlyContinue';"

CORE_SCRIPT = PS_QUIET + r"""
$c=@(Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed)
$m=@(Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed,SMBIOSMemoryType)
$o=Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber
$g=@(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,PNPDeviceID,@{n='DriverDate';e={if($_.DriverDate){$_.DriverDate.ToString('yyyy-MM-dd')}}},DriverVersion)
$e=@(Get-CimInstance Win32_SystemEnclosure | ForEach-Object { $_.ChassisTypes })
$vbs=$null
try { $dg=Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard -ErrorAction Stop; $vbs=[int]$dg.VirtualizationBasedSecurityStatus } catch {}
$cs=Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model
$na=@(Get-NetAdapter -Physical | Select-Object InterfaceDescription,NdisPhysicalMedium,MediaType)
@{cpu=$c;ram=$m;os=$o;gpu=$g;chassis=$e;vbs=$vbs;cs=$cs;net=$na} | ConvertTo-Json -Depth 4 -Compress
"""

STORAGE_SCRIPT = PS_QUIET + r"""
$pd=@(); foreach ($d in @(Get-PhysicalDisk)) {
  $rc=$null; try { $rc = $d | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
  $pd += @{id=[string]$d.DeviceId; name=$d.FriendlyName; media=[string]$d.MediaType; bus=[string]$d.BusType;
           health=[string]$d.HealthStatus; size=[double]$d.Size; wear=$(if($rc){$rc.Wear}); temp=$(if($rc){$rc.Temperature})}
}
$pt=@(Get-Partition | Where-Object { $_.DriveLetter } | ForEach-Object { @{l=[string]$_.DriveLetter; d=[string]$_.DiskNumber} })
$sm=@(); try {
  $dd=@{}; foreach ($x in @(Get-CimInstance Win32_DiskDrive -ErrorAction Stop)) {
    $dd[[string]$x.PNPDeviceID]=[string]$x.Index }
  $w='root\wmi'; $c='MSStorageDriver_FailurePredict'; $th=@{}; $pf=@{}
  foreach ($x in @(Get-CimInstance -Namespace $w -ClassName ($c+'Thresholds') -EA SilentlyContinue)) {
    $th[[string]$x.InstanceName]=$x.VendorSpecific }
  foreach ($x in @(Get-CimInstance -Namespace $w -ClassName ($c+'Status') -EA SilentlyContinue)) {
    $pf[[string]$x.InstanceName]=[bool]$x.PredictFailure }
  foreach ($x in @(Get-CimInstance -Namespace $w -ClassName ($c+'Data') -ErrorAction Stop)) {
    $n=[string]$x.InstanceName; $id=$dd[($n -replace '_\d+$','')]
    if ($id -ne $null) { $sm += @{id=$id; v=[Convert]::ToBase64String([byte[]]$x.VendorSpecific); pf=$pf[$n];
      t=$(if ($th[$n]) { [Convert]::ToBase64String([byte[]]$th[$n]) })} } }
} catch {}
@{disks=$pd;parts=$pt;smart=$sm} | ConvertTo-Json -Depth 4 -Compress
"""

GPU_PCI_SCRIPT = PS_QUIET + r"""
$r=@(); foreach ($d in Get-PnpDevice -PresentOnly -Class Display -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'PCI\*' }) {
  $h=@{}; foreach ($x in (Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName DEVPKEY_PciDevice_CurrentLinkWidth,DEVPKEY_PciDevice_MaxLinkWidth,DEVPKEY_PciDevice_CurrentLinkSpeed,DEVPKEY_PciDevice_MaxLinkSpeed,DEVPKEY_Device_PDOName -ErrorAction SilentlyContinue)) { $h[$x.KeyName]=$x.Data }
  $bar=0
  try { $e=Get-CimInstance Win32_PnPEntity -Filter ("DeviceID='" + ($d.InstanceId -replace '\\','\\') + "'") -ErrorAction Stop
        foreach ($m in ($e | Get-CimAssociatedInstance -ResultClassName Win32_DeviceMemoryAddress -ErrorAction Stop)) {
          $z=[double]$m.EndingAddress - [double]$m.StartingAddress + 1; if ($z -gt $bar) { $bar=$z } } } catch {}
  $r += @{name=$d.FriendlyName; cw=$h['DEVPKEY_PciDevice_CurrentLinkWidth']; mw=$h['DEVPKEY_PciDevice_MaxLinkWidth'];
          cs=$h['DEVPKEY_PciDevice_CurrentLinkSpeed']; ms=$h['DEVPKEY_PciDevice_MaxLinkSpeed']; bar=$bar;
          pdo=[string]$h['DEVPKEY_Device_PDOName']}
}; $r | ConvertTo-Json -Compress
"""

DEMO_HW = {
    "gaming": dict(cpu="Intel(R) Core(TM) i7-13700K", cores=16, threads=24, mhz=3400, p_cores=8, e_cores=8,
                   gpus=[("NVIDIA GeForce RTX 4070", 12.0, "2024-02-10")], ram=[(16, 3200, 2133, 26)] * 2,
                   chassis=[3], disk=("SSD", "NVMe", "Samsung SSD 980"), battery=False, lid=False, aoac=False,
                   refresh=(60, 165), vbs=2, os=("Windows 11 Pro", "22631"), vendor="Micro-Star International Co., Ltd.",
                   wifi=True, ethernet=True, display_gpu="NVIDIA GeForce RTX 4070",
                   disks=[("0", "Samsung SSD 980 1TB", "NVMe", "NVMe", "Healthy", 1000, 12, 41, ["C"]),
                          ("1", "ST2000DM008-2FR102", "HDD", "SATA", "Healthy", 2000, None, 36, ["D"])],
                   pci=[("NVIDIA GeForce RTX 4070", 16, 16, 1, 4, 256)], topo={"p_mask": 0xFFFF},
                   thermal=dict(zone=41, passive=100, perf=100, gpu=38)),
    "laptop": dict(cpu="13th Gen Intel(R) Core(TM) i5-13500H", cores=12, threads=16, mhz=2600, p_cores=4, e_cores=8,
                   gpus=[("Intel(R) Iris(R) Xe Graphics", 0.1, "2025-03-01"),
                         ("NVIDIA GeForce RTX 4050 Laptop GPU", 6.0, "2025-03-01")],
                   ram=[(16, 5200, 5200, 34)], chassis=[10], disk=("SSD", "NVMe", "WD PC SN740"),
                   battery=True, lid=True, aoac=True, refresh=(144, 144), vbs=2, os=("Windows 11 Home", "22631"),
                   vendor="ASUSTeK COMPUTER INC.", wifi=True, ethernet=False, display_gpu="Intel(R) Iris(R) Xe Graphics",
                   disks=[("0", "WD PC SN740 512GB", "NVMe", "NVMe", "Healthy", 512, 3, 45, ["C"])],
                   pci=[("NVIDIA GeForce RTX 4050 Laptop GPU", 8, 8, 1, 4, 6144)], topo={"p_mask": 0xFF},
                   thermal=dict(zone=64, passive=100, perf=100, gpu=None)),
    "old": dict(cpu="Intel(R) Celeron(R) CPU N3060 @ 1.60GHz", cores=2, threads=2, mhz=1600, p_cores=2, e_cores=0,
                gpus=[("Intel(R) HD Graphics 400", 0.0, "2019-05-12")], ram=[(4, 1600, 1600, 24)], chassis=[10],
                disk=("HDD", "SATA", "WDC WD5000LPCX"), battery=True, lid=True, aoac=False, refresh=(60, 60),
                vbs=0, os=("Windows 10 Home", "19045"), vendor="HP", wifi=True, ethernet=True,
                display_gpu="Intel(R) HD Graphics 400",
                disks=[("0", "WDC WD5000LPCX-24C6HT0", "HDD", "SATA", "Healthy", 500, None, 47, ["C"])], pci=[], topo={},
                thermal=dict(zone=78, passive=100, perf=100, gpu=None)),
    "x3d": dict(cpu="AMD Ryzen 9 7950X3D 16-Core Processor", cores=16, threads=32, mhz=4200, p_cores=16, e_cores=0,
                gpus=[("AMD Radeon RX 7900 XTX", 24.0, "2025-01-20"), ("AMD Radeon(TM) Graphics", 0.5, "2025-01-20")],
                ram=[(16, 6000, 6000, 34)] * 2, chassis=[3], disk=("SSD", "NVMe", "Samsung SSD 990 PRO"),
                battery=False, lid=False, aoac=False, refresh=(240, 240), vbs=0, os=("Windows 11 Pro", "26100"),
                vendor="ASUSTeK COMPUTER INC.", wifi=False, ethernet=True, display_gpu="AMD Radeon(TM) Graphics",
                disks=[("0", "Samsung SSD 990 PRO 2TB", "NVMe", "NVMe", "Healthy", 2000, 2, 38, ["C"])],
                pci=[("AMD Radeon RX 7900 XTX", 16, 16, 4, 4, 24576)], topo={"vcache_mask": 0xFFFF},
                thermal=dict(zone=45, passive=100, perf=100, gpu=None)),
    # 7.5.1: один кристал з 3D V-Cache (9800X3D) — Game Bar і паркування драйверу AMD не потрібні; правила Ryzen діють
    "ryzen": dict(cpu="AMD Ryzen 7 9800X3D 8-Core Processor", cores=8, threads=16, mhz=4700, p_cores=8, e_cores=0,
                  gpus=[("NVIDIA GeForce RTX 5070", 12.0, "2025-10-01"),
                        ("AMD Radeon(TM) Graphics", 0.5, "2025-06-01")],
                  ram=[(16, 6000, 6000, 30)] * 2, chassis=[3], disk=("SSD", "NVMe", "Samsung SSD 990 PRO"),
                  battery=False, lid=False, aoac=False, refresh=(240, 240), vbs=2, os=("Windows 11 Pro", "26100"),
                  vendor="Micro-Star International Co., Ltd.", wifi=False, ethernet=True,
                  display_gpu="NVIDIA GeForce RTX 5070",
                  disks=[("0", "Samsung SSD 990 PRO 2TB", "NVMe", "NVMe", "Healthy", 2000, 1, 36, ["C"])],
                  pci=[("NVIDIA GeForce RTX 5070", 16, 16, 5, 5, 16384)], topo={},
                  thermal=dict(zone=44, passive=100, perf=100, gpu=35)),
    "xeon": dict(cpu="Intel(R) Xeon(R) CPU E5-2680 v4 @ 2.40GHz", cores=14, threads=28, mhz=2400, p_cores=14,
                 e_cores=0, gpus=[("NVIDIA GeForce GTX 1660 SUPER", 6.0, "2023-06-01")],
                 ram=[(16, 2400, 2133, 26)] * 1, chassis=[3], disk=("SSD", "SATA", "Kingston A400"), battery=False,
                 lid=False, aoac=False, refresh=(75, 75), vbs=0, os=("Windows 10 Pro", "19045"), vendor="HUANANZHI",
                 wifi=False, ethernet=True, display_gpu="NVIDIA GeForce GTX 1660 SUPER",
                 disks=[("0", "KINGSTON SA400S37240G", "SSD", "SATA", "Healthy", 240, 61, 39, ["C"])],
                 pci=[("NVIDIA GeForce GTX 1660 SUPER", 4, 16, 3, 3, 256)], topo={},
                 thermal=dict(zone=52, passive=100, perf=100, gpu=None)),
    # майнінгова P106-100 без відеовиходів: монітор у материнській платі, картинку виводить HD 4000
    "mining": dict(cpu="Intel(R) Core(TM) i5-3570 CPU @ 3.40GHz", cores=4, threads=4, mhz=3400, p_cores=4, e_cores=0,
                   gpus=[("Intel(R) HD Graphics 4000", 2.0, "2015-11-10"), ("NVIDIA P106-100", 6.0, "2023-04-12")],
                   ram=[(8, 1600, 1600, 24)] * 2, chassis=[3], disk=("SSD", "SATA", "Kingston A400"), battery=False,
                   lid=False, aoac=False, refresh=(60, 60), vbs=0, os=("Windows 10 Pro", "19045"), vendor="ASRock",
                   wifi=False, ethernet=True, display_gpu="Intel(R) HD Graphics 4000",
                   disks=[("0", "KINGSTON SA400S37480G", "SSD", "SATA", "Healthy", 480, 18, 35, ["C"])],
                   pci=[("NVIDIA P106-100", 1, 16, 1, 3, 256)], topo={},
                   thermal=dict(zone=48, passive=100, perf=100, gpu=None)),
}


def _gpu_vendor(name: str) -> str:
    n = name.lower()
    if any(w in n for w in ("nvidia", "geforce", "rtx", "gtx", "quadro")):
        return "nvidia"
    if any(w in n for w in ("amd", "radeon")):
        return "amd"
    if "intel" in n:
        return "intel"
    return "other"


def _finish(hw: dict) -> dict:
    """Похідні ознаки та рекомендований профіль."""
    cpu = hw["cpu"]
    hw["cpu_vendor"] = "intel" if "intel" in cpu.lower() else "amd" if ("amd" in cpu.lower() or "ryzen" in cpu.lower()) \
        else "other"
    hw["hybrid"] = hw.get("e_cores", 0) > 0
    # 7.5.1: AMD Ryzen — свої правила живлення: Precision Boost / CPPC піднімають частоту робочих ядер, коли решта
    # «спить», тож план «Максимальна продуктивність», заборона паркування й мінімум 100% лише забирають запас
    hw["amd_cpu"] = hw["cpu_vendor"] == "amd"
    hw["x3d"] = "X3D" in cpu
    # 7.9 (аудит): і ноутбучні 7945HX3D / 9955HX3D — ті самі два кристали, драйверу AMD так само потрібен Game Bar
    hw["x3d_dual"] = bool(re.search(r"\b(79[05]0X|99[05]0X|7945HX|9955HX)3D", cpu))
    hw["xeon"] = "xeon" in cpu.lower()
    vendors = [_gpu_vendor(n) for n, _, _ in hw["gpus"]]
    hw["nvidia"] = "nvidia" in vendors
    # 7.5.3 (аудит): вбудована Radeon у Ryzen-APU (UMA 1–2 ГБ) — не відеокарта AMD: інакше їй вимикався ULPS
    hw["amd_gpu"] = any(v == "amd" and vr >= 1 and not is_integrated(n, vr)
                        for v, (n, vr, _) in zip(vendors, hw["gpus"]))
    hw["dgpu"] = any(v in ("nvidia", "amd", "intel") and not is_integrated(n, vr) and (vr >= 1 or ARC_DGPU.search(n))
                     for v, (n, vr, _) in zip(vendors, hw["gpus"]))
    hw["multi_gpu"] = len(hw["gpus"]) >= 2
    hw["laptop"] = bool(hw.get("battery") or hw.get("lid") or set(hw.get("chassis", [])) & LAPTOP_CHASSIS)
    hw["mobile_cpu"] = bool(MOBILE_CPU.search(cpu))
    hw["ssd"] = hw.get("disk_type") in ("SSD", "NVMe") or hw.get("disk_bus") == "NVMe"
    hw["hdd"] = hw.get("disk_type") == "HDD"
    hw["low_ram_ssd"] = hw["ssd"] and 0 < hw["ram_gb"] <= 12.5  # 7.9: SysMain потрібна для стиснення пам'яті
    weak_cpu = bool(re.search(r"Celeron|Pentium|Atom|Athlon|A[46]-\d|E[12]-\d", cpu, re.I)) or hw["cores"] <= 2
    hw["old"] = hw["ram_gb"] <= 4.5 or weak_cpu or (hw["hdd"] and hw["ram_gb"] <= 8 and hw["cores"] <= 4)
    if hw["old"]:
        hw["profile"] = "O"
    elif hw["xeon"] and not hw["laptop"]:  # 7.9: мобільний Xeon (W-11955M) — ноутбук, а не сервер
        hw["profile"] = "X"
    elif hw["laptop"]:
        hw["profile"] = "T"
    else:
        hw["profile"] = "M"
    hw["device"] = {"O": "old", "X": "xeon", "T": "laptop", "M": "gaming"}[hw["profile"]]
    # 7.2.1: портативна консоль — та сама основа, що й ноутбук (батарея, нагрів), але план свій (features.build_plan)
    hw["handheld"] = bool(hw.get("battery")) and is_handheld(hw.get("vendor"), hw.get("model"))
    if hw["handheld"] and hw["profile"] == "T":
        hw["device"] = "handheld"
    hw["big_ram"] = hw["ram_gb"] >= 30
    hw["cores_mode"] = ("vcache" if hw.get("vcache_mask") else "numa" if hw.get("numa_mask") else
                        "pcores" if hw.get("p_mask") else None)
    hw.setdefault("disks", [])
    hw.setdefault("gpu_pci", [])
    hw.setdefault("thermal", {})
    # майнінгові карти: за PCI-ідентифікатором (detect_hw) або за назвою, якщо стоїть звичайний драйвер
    mining = [m for m in hw.get("mining") or [] if isinstance(m, dict) and m.get("model")]
    for n, _, _ in hw["gpus"]:
        model = mining_model("", n)
        if model and not any(m["name"] == n for m in mining):
            mining.append(dict(name=n, model=model))
    hw["mining"] = mining
    hw["mining_gpu"] = mining[0]["model"] if mining else ""  # картинку виводить інша відеокарта — виходів у карти немає
    hw["mining_display"] = hw["mining_gpu"]  # монітор — на іншій карті: справжній повноекранний режим веде гру туди
    return hw


def _from_demo(name: str) -> dict:
    d = DEMO_HW.get(name, DEMO_HW["gaming"])
    total = sum(m[0] for m in d["ram"])
    hw = dict(cpu=d["cpu"], cores=d["cores"], threads=d["threads"], mhz=d["mhz"], p_cores=d["p_cores"],
              e_cores=d["e_cores"], gpus=d["gpus"], ram_gb=float(total), ram_modules=len(d["ram"]),
              ram_max_speed=max(m[1] for m in d["ram"]), ram_speed=max(m[2] for m in d["ram"]),
              ram_type=HN.MEM_TYPES.get(d["ram"][0][3], ""), chassis=d["chassis"], disk_type=d["disk"][0],
              disk_bus=d["disk"][1], disk_name=d["disk"][2], battery=d["battery"], lid=d["lid"],
              modern_standby=d["aoac"], refresh=d["refresh"], vbs_running=d["vbs"] == 2, os=d["os"][0],
              build=int(d["os"][1]), vendor=d["vendor"], wifi=d["wifi"], ethernet=d["ethernet"],
              display_gpu=d["display_gpu"], thermal=dict(d["thermal"]), **d["topo"])
    hw["disks"] = [dict(id=x[0], name=x[1], media=x[2], bus=x[3], health=x[4], size_gb=x[5], wear=x[6], temp=x[7],
                        letters=x[8]) for x in d["disks"]]
    hw["gpu_pci"] = [dict(name=x[0], cw=x[1], mw=x[2], cs=x[3], ms=x[4], bar_mb=x[5]) for x in d["pci"]]
    return _finish(hw)


MEDIA_NAMES = {"3": "HDD", "4": "SSD", "5": "SCM", "HDD": "HDD", "SSD": "SSD", "SCM": "SCM"}
HEALTH_NAMES = {"0": "Healthy", "1": "Warning", "2": "Unhealthy", "5": "", "Unknown": ""}


def _bus_name(v) -> str:
    v = str(v if v is not None else "").strip()
    if v.isdigit():
        return HN.BUS_TYPES.get(int(v), "")
    return "" if v.lower() in ("unknown", "0") else v


def _int(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def _clean_name(v) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


def ram_speed_fix(speed: int, conf: int) -> int:
    """Старі BIOS (SMBIOS до 3.1) пишуть у «налаштовану швидкість» реальну частоту, тобто половину МТ/с:
    DDR4-3200 показувалася як 1600 МГц, а перевірка збірки радила вмикати XMP, який уже ввімкнено."""
    if speed and conf and abs(conf * 2 - speed) <= speed * 0.03:
        return speed
    return conf or speed


# 7.0.1 (скарга: CrystalDiskInfo — «Bad 0%», а OptimaX — «диски в порядку»): SATA-диски часто не віддають знос
# у Get-StorageReliabilityCounter, а Windows пише «Healthy», доки диск не відмовив. Читаємо самі атрибути SMART.
# Залишок ресурсу записів — перший наявний атрибут: (id, звідки брати відсоток залишку).
# 7.1: лише нормалізоване значення (100 = новий). «Сире» в Samsung B1 — цикли стирання, в Intel E9 — 0, у WD A9 —
# відсоток залишку, тож min(cur, raw) робив новий Samsung «зношеним на 97 %». Сире — лише Crucial CA (% використаного).
SMART_LIFE = ((0xE7, "cur"),       # SSD Life Left: Kingston, Seagate, Phison/SandForce, ADATA
              (0xA9, "cur"),       # Percent Lifetime Remaining: WD/SanDisk
              (0xCA, "raw_used"),  # Percent Lifetime Used: Crucial/Micron
              (0xB1, "cur"),       # Wear Leveling Count: Samsung
              (0xE9, "cur"))       # Media Wearout Indicator: Intel
SMART_NOT_FAILURE = {0xBE, 0xC2}  # температура, нормалізована як 100 − °C: гарячий диск — не «поріг відмови»


def smart_attrs(blob: bytes) -> dict:
    """VendorSpecific з MSStorageDriver_FailurePredictData -> {id: (поточне, raw)}."""
    out = {}
    for off in range(2, min(len(blob), 2 + 30 * 12) - 11, 12):
        i = blob[off]
        if i:
            out[i] = (blob[off + 3], int.from_bytes(blob[off + 5:off + 11], "little"))
    return out


def smart_summary(data: bytes, thresholds: bytes = b"", predict_fail=False, model: str = "") -> dict:
    """{life: % залишку ресурсу або None, fail: [атрибути на порозі чи нижче]}. Не розібрати — порожній словник."""
    attrs = smart_attrs(data or b"")
    if not attrs:
        return {}
    life = None
    # 7.9 (аудит): ті самі правила, що в storagehealth.ata_summary: B1 — лише Samsung, E9 — лише Intel, A9 у WD /
    # SanDisk — лічильник поганих блоків, у Silicon Motion залишок — у raw A9. Невідомо — краще, ніж «100 %»
    import storagehealth as SH
    vendor, smi = SH.vendor_of(model), SH.smi_drive(attrs)
    for aid, how in SMART_LIFE:
        if aid not in attrs or (aid == 0xB1 and vendor != "samsung") or (aid == 0xE9 and vendor != "intel") or \
                (aid == 0xA9 and vendor in ("wd", "sandisk")):
            continue
        cur, raw = attrs[aid]
        if aid == 0xA9 and smi:
            cur, how = raw, "cur"
        if how == "raw_used":
            life = 100 - raw if raw <= 100 else None
        elif cur <= 100:
            life = cur
        if life is not None:
            break
    thr = {}
    for off in range(2, min(len(thresholds or b""), 2 + 30 * 12) - 11, 12):
        if thresholds[off]:
            thr[thresholds[off]] = thresholds[off + 1]
    fail = sorted(aid for aid, (cur, _raw) in attrs.items()
                  if aid not in SMART_NOT_FAILURE and 0 < thr.get(aid, 0) < 0xFE and cur <= thr[aid])
    return dict(life=life, fail=fail, predict=bool(predict_fail))


def apply_smart(disks: list, smart: list) -> None:
    """Дописати до дисків знос і збої з SMART (лише посилює оцінку: знос — більший із двох джерел)."""
    import base64
    by_id = {str(d.get("id")): d for d in disks}
    for s in smart or []:
        d = by_id.get(str((s or {}).get("id")))
        if d is None:
            continue
        try:
            sm = smart_summary(base64.b64decode(s.get("v") or ""), base64.b64decode(s.get("t") or ""), s.get("pf"),
                               d.get("name") or "")
        except (ValueError, TypeError):
            continue
        if sm.get("life") is not None and d.get("media") != "HDD":  # 7.9 (аудит): у HDD 0xCA — збої, а не знос
            d["wear"] = max(d.get("wear") or 0, 100 - sm["life"])
        if sm.get("fail"):
            d["smart_fail"] = [f"{a:02X}" for a in sm["fail"]]
        if sm.get("predict"):  # 7.1: сам диск передбачає відмову — окремим рядком, без «атрибута predict»
            d["smart_predict"] = True


def merge_disks(ps_disks: list, parts: list, native: list) -> list:
    """Диски з PowerShell (назва, стан, знос, температура) + запити до драйвера (шина, SSD чи HDD, букви).
    Кожне джерело може бути порожнім."""
    out = {}
    for d in native or []:
        if isinstance(d, dict) and d.get("id") not in (None, ""):
            out[str(d["id"])] = dict(d, letters=list(d.get("letters") or []))
    for d in ps_disks or []:
        if not isinstance(d, dict) or d.get("id") in (None, ""):
            continue
        i = str(d["id"])
        cur = out.setdefault(i, dict(id=i, name="", media="?", bus="", health="", size_gb=0, wear=None, temp=None,
                                     letters=[]))
        name = _clean_name(d.get("name"))
        if name:
            cur["name"] = name
        bus = _bus_name(d.get("bus"))
        if bus and not (bus in ("RAID", "Spaces", "SCSI") and cur.get("bus")):  # RAID/Spaces приховують справжню шину
            cur["bus"] = bus
        media = MEDIA_NAMES.get(str(d.get("media") or "").strip(), "")
        if media:
            cur["media"] = media
        health = str(d.get("health") if d.get("health") is not None else "").strip()
        cur["health"] = HEALTH_NAMES.get(health, health)
        if d.get("size"):
            cur["size_gb"] = round(float(d["size"]) / 1e9)
        for k in ("wear", "temp"):
            if isinstance(d.get(k), (int, float)):
                cur[k] = d[k]
    for p in parts or []:
        if isinstance(p, dict) and str(p.get("d")) in out and p.get("l"):
            letters = out[str(p["d"])]["letters"]
            if str(p["l"]).upper() not in letters:
                letters.append(str(p["l"]).upper())
    res = []
    for i in sorted(out, key=lambda x: _int(x)):
        d = out[i]
        if d.get("bus") == "NVMe":
            d["media"] = "NVMe"
        elif d.get("media") in ("", None):
            d["media"] = "?"
        d["letters"] = sorted(d["letters"])
        res.append(d)
    return res


def read_disks() -> list:
    """Диски просто зараз (служба сховища, SMART, драйвер), без кешу запуску. [] — служба сховища не відповіла."""
    st = E.ps_json(STORAGE_SCRIPT, 45)
    if not isinstance(st, dict) or not E.as_list(st.get("disks")):  # самі дані драйвера — без стану й зносу
        return []
    try:
        native = HN.disks()
    except Exception:  # noqa: BLE001 — драйвер не відповів: вистачить служби сховища
        native = []
    disks = merge_disks(E.as_list(st.get("disks")), E.as_list(st.get("parts")), native)
    apply_smart(disks, [s for s in E.as_list(st.get("smart")) if isinstance(s, dict)])
    return disks


def _parallel(jobs: dict, timeout: int) -> dict:
    """{назва: функція} -> {назва: результат}; функції виконуються одночасно, збій однієї не зачіпає інших."""
    from concurrent.futures import ThreadPoolExecutor
    res = {}
    # 7.5.1: без «with»: його вихід чекає всі потоки, тож завислий запит (мертвий USB- чи iSCSI-диск) тримав би
    # визначення заліза попри тайм-аут. Спільний строк для всіх — а не timeout на кожен по черзі
    ex = ThreadPoolExecutor(max_workers=max(1, len(jobs)))
    try:
        futs = {k: ex.submit(E.inherit_cancel(f)) for k, f in jobs.items()}
        end = time.monotonic() + timeout + 15
        for k, fut in futs.items():
            try:
                res[k] = fut.result(timeout=max(0.1, end - time.monotonic()))
            except Exception as e:  # noqa: BLE001
                res[k] = None
                res.setdefault("_errors", []).append(f"{k}: {type(e).__name__}: {e}")
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    return res


# ── кеш запитів PowerShell (6.7) ──
# Три процеси PowerShell із CIM-запитами — найдовша частина запуску OptimaX. Процесор, пам'ять, плати й диски між
# перезавантаженнями не змінюються, тож відповіді зберігаються до наступного перезавантаження. Кеш стає недійсним і
# раніше — якщо змінився драйвер відеокарти, набір дисків чи мережевих адаптерів (це видно без PowerShell, з
# hwnative.collect), або версія OptimaX.
HW_CACHE_VER = 1


def _boot_minute() -> int:
    try:
        import ctypes as _c
        k32 = _c.windll.kernel32
        k32.GetTickCount64.restype = _c.c_ulonglong
        return int((time.time() - k32.GetTickCount64() / 1000) // 60)
    except Exception:  # noqa: BLE001
        return 0


def _hw_key(nat: dict) -> str:
    import hashlib
    import json
    fp = {"v": E.VERSION, "c": HW_CACHE_VER, "boot": _boot_minute(), "build": nat.get("build"),
          "gpus": [(g.get("name"), g.get("date"), g.get("instance")) for g in nat.get("gpus") or []
                   if isinstance(g, dict)],
          "disks": [(d.get("id"), d.get("name"), d.get("size_gb"), d.get("letters")) for d in nat.get("disks") or []
                    if isinstance(d, dict)],
          "net": (nat.get("wifi"), nat.get("ethernet"))}
    return hashlib.sha256(json.dumps(fp, sort_keys=True, default=str).encode()).hexdigest()


def _hw_cache_path() -> str:
    return os.path.join(E.admin_dir("state"), "hwcache.json")


HW_CACHE_S = 24 * 3600  # 7.9 (аудит): у відповідях — і стан дисків (SMART, знос, °C). Зі «Швидким запуском» Windows не
# перезавантажується тижнями: диск, що почав відмовляти, увесь цей час лишався б «у нормі»


def _hw_cache_load(key: str):
    import json
    try:
        with open(_hw_cache_path(), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("key") == key and isinstance(d.get("got"), dict) and \
                isinstance(d["got"].get("core"), dict) and isinstance(d.get("ts"), int) and \
                0 <= time.time() - d["ts"] < HW_CACHE_S:
            return d["got"]
    except (OSError, ValueError):
        pass
    return None


def _hw_cache_save(key: str, got: dict) -> None:
    # неповну відповідь не запам'ятовуємо. 7.9 (аудит): і без дисків — служба сховища після входу в систему не встигала
    # відповісти, а стан SMART лишався невідомим аж до перезавантаження
    if not isinstance(got.get("core"), dict) or not (got.get("storage") or {}).get("disks") or got.get("_errors"):
        return
    try:
        E._write_atomic(_hw_cache_path(), {"key": key, "ts": int(time.time()),
                                           "got": {k: got.get(k) for k in ("core", "storage", "pci")}}, durable=False)
    except Exception:  # noqa: BLE001 — кеш лише прискорює запуск
        pass


def detect_hw(cache: bool = False) -> dict:
    """cache=True — можна взяти відповіді PowerShell, збережені після останнього перезавантаження (запуск програми);
    інакше все визначається заново."""
    if not E.IS_WIN:
        return _from_demo(E.DEMO)
    got = None
    if cache:
        nat = HN.collect()
        key = _hw_key(nat)
        got = _hw_cache_load(key)
        if got is None:
            got = _parallel({"core": lambda: E.ps_json(CORE_SCRIPT, 45),
                             "storage": lambda: E.ps_json(STORAGE_SCRIPT, 45),
                             "pci": lambda: E.ps_json(GPU_PCI_SCRIPT, 45)}, 45)
            _hw_cache_save(key, got)
        got = dict(got, native=nat)
    else:
        got = _parallel({"core": lambda: E.ps_json(CORE_SCRIPT, 45), "storage": lambda: E.ps_json(STORAGE_SCRIPT, 45),
                         "pci": lambda: E.ps_json(GPU_PCI_SCRIPT, 45), "native": HN.collect}, 45)
    data = got.get("core") if isinstance(got.get("core"), dict) else {}
    st = got.get("storage") if isinstance(got.get("storage"), dict) else {}
    nat = got.get("native") if isinstance(got.get("native"), dict) else {}
    hw = {"sources": dict(ps_core=bool(data), ps_storage=bool(st), native=sorted(k for k in nat if k != "errors"),
                          errors=(nat.get("errors") or []) + (got.get("_errors") or []))}

    # процесор: Win32_Processor — по одному запису на кожен фізичний процесор (двопроцесорні Xeon)
    cpus = [c for c in E.as_list(data.get("cpu")) if isinstance(c, dict)]
    hw["cpu"] = next((_clean_name(c.get("Name")) for c in cpus if _clean_name(c.get("Name"))), "") or \
        _clean_name(nat.get("cpu")) or tr("hw.unknown")
    hw["cores"] = sum(_int(c.get("NumberOfCores")) for c in cpus) or _int(nat.get("cores"))
    hw["threads"] = sum(_int(c.get("NumberOfLogicalProcessors")) for c in cpus) or _int(nat.get("threads"))
    if not hw["threads"]:
        hw["threads"] = os.cpu_count() or 0
    hw["cores"] = hw["cores"] or hw["threads"]
    hw["sockets"] = len(cpus) or _int(nat.get("sockets")) or 1
    hw["mhz"] = next((_int(c.get("MaxClockSpeed")) for c in cpus if _int(c.get("MaxClockSpeed"))), 0) or \
        _int(nat.get("mhz"))
    try:
        p, e = _efficiency_classes()
        hw["p_cores"], hw["e_cores"] = (p, e) if e else (hw["cores"], 0)
    except Exception:
        hw["p_cores"], hw["e_cores"] = hw["cores"], 0

    # пам'ять: Win32_PhysicalMemory, а якщо WMI не відповів — ті самі таблиці SMBIOS напряму
    mods = [m for m in E.as_list(data.get("ram")) if isinstance(m, dict) and _int(m.get("Capacity"))]
    hw["ram_gb"] = sum(_int(m.get("Capacity")) for m in mods) / 2**30 or float(nat.get("ram_gb") or 0) or \
        float(nat.get("installed_gb") or 0)
    if not hw["ram_gb"]:
        try:
            hw["ram_gb"] = E.mem_status().ullTotalPhys / 2**30
        except Exception:
            hw["ram_gb"] = 0.0
    hw["ram_modules"] = len(mods) or _int(nat.get("ram_modules"))
    speed = max((_int(m.get("Speed")) for m in mods), default=0) or _int(nat.get("ram_max_speed"))
    conf = max((_int(m.get("ConfiguredClockSpeed")) for m in mods), default=0) or _int(nat.get("ram_speed"))
    hw["ram_max_speed"] = speed
    hw["ram_speed"] = ram_speed_fix(speed, conf)
    hw["ram_type"] = next((HN.MEM_TYPES[_int(m.get("SMBIOSMemoryType"))] for m in mods
                           if _int(m.get("SMBIOSMemoryType")) in HN.MEM_TYPES), "") or nat.get("ram_type", "")

    # відеокарти: обсяг пам'яті — з розділу драйвера саме цього пристрою (AdapterRAM обрізається до 4 ГБ)
    gpus = []
    for g in E.as_list(data.get("gpu")):
        if not isinstance(g, dict):
            continue
        name = _clean_name(g.get("Name"))
        pnp = str(g.get("PNPDeviceID") or "").upper()
        if name and "microsoft basic" in name.lower() and pnp.startswith("PCI\\VEN_"):
            # 7.5.1: справжня карта на PCI без драйвера (щойно встановлена Windows) — не «віртуальна»: інакше перевірка
            # казала б «драйвер свіжий», а відеокарта зникала зі звіту
            vendor = {"10DE": "nvidia", "1002": "amd", "1022": "amd", "8086": "intel"}.get(pnp[8:12], "")
            hw.setdefault("gpu_no_driver", []).append(vendor)
            continue
        if not name or re.search(VIRTUAL_GPU, name, re.I):
            continue
        di = {}
        try:
            di = HN.driver_info(HN.driver_key_for(str(g.get("PNPDeviceID") or "")))
        except Exception:
            pass
        vram = di.get("vram") or 0.0
        if not vram:
            try:
                vram = _vram_from_registry(name)
            except Exception:
                vram = 0.0
        if not vram:
            vram = (_int(g.get("AdapterRAM")) & 0xFFFFFFFF) / 2**30
        gpus.append((name, vram, str(g.get("DriverDate") or di.get("date") or "")))
        model = mining_model(str(g.get("PNPDeviceID") or ""), name)
        if model:
            hw.setdefault("mining", []).append(dict(name=name, model=model))
    if not gpus:
        gpus = [(g["name"], g.get("vram") or 0.0, g.get("date") or "") for g in nat.get("gpus") or []
                if g.get("name") and not re.search(VIRTUAL_GPU, g["name"], re.I)]
    hw["gpus"] = gpus or [(tr("hw.unknown"), 0.0, "")]

    hw["chassis"] = [int(x) for x in E.as_list(data.get("chassis")) if str(x).isdigit()] or list(nat.get("chassis") or [])

    # диски
    hw["disks"] = merge_disks(E.as_list(st.get("disks")), E.as_list(st.get("parts")), nat.get("disks") or [])
    apply_smart(hw["disks"], [s for s in E.as_list(st.get("smart")) if isinstance(s, dict)])
    sys_letter = (os.environ.get("SystemDrive") or "C:")[0].upper()
    sysd = next((d for d in hw["disks"] if sys_letter in d.get("letters", [])), None)
    if sysd is None and len(hw["disks"]) == 1:
        sysd = hw["disks"][0]
    sysd = sysd or {}
    hw["disk_type"] = sysd.get("media") or "?"
    hw["disk_bus"] = sysd.get("bus") or ""
    hw["disk_name"] = sysd.get("name") or ""

    try:
        hw["battery"] = _battery()
        hw["lid"], hw["modern_standby"] = _power_caps()
    except Exception:
        hw["battery"] = hw["lid"] = hw["modern_standby"] = False
    try:
        hw["refresh"] = refresh_rates()
    except Exception:
        hw["refresh"] = (0, 0)
    hw["vbs_running"] = data.get("vbs") == 2
    hw["ac_vbs"] = needs_core_isolation()
    osd = data.get("os") if isinstance(data.get("os"), dict) else {}
    hw["os"] = HN.clean_os(osd.get("Caption")) if osd.get("Caption") else (nat.get("os") or "Windows")
    hw["build"] = _int(osd.get("BuildNumber")) or _int(nat.get("build")) or E.win_build()
    cs = data.get("cs") if isinstance(data.get("cs"), dict) else {}
    hw["vendor"] = HN.clean_oem(cs.get("Manufacturer")) or nat.get("vendor", "")
    hw["model"] = HN.clean_oem(cs.get("Model")) or nat.get("model", "")
    if data:
        nets = [n for n in E.as_list(data.get("net")) if isinstance(n, dict)]
        wifi_re = re.compile(r"Wi-?Fi|Wireless|WLAN|802\.11", re.I)
        hw["wifi"] = any(n.get("NdisPhysicalMedium") == 9 or wifi_re.search(str(n.get("InterfaceDescription") or ""))
                         for n in nets)
        hw["ethernet"] = any((n.get("NdisPhysicalMedium") == 14 or  # 7.0.1: або «не вказано», але MediaType 802.3
                              (n.get("NdisPhysicalMedium") == 0 and n.get("MediaType") == "802.3")) and
                             not wifi_re.search(str(n.get("InterfaceDescription") or "")) for n in nets)
    else:
        hw["wifi"], hw["ethernet"] = bool(nat.get("wifi")), bool(nat.get("ethernet"))
    try:
        hw.update(cpu_topology())
    except Exception:
        pass
    try:
        hw["display_gpu"] = display_adapter()
    except Exception:
        hw["display_gpu"] = ""
    hw["gpu_pci"] = []
    for g in E.as_list(got.get("pci")):
        if isinstance(g, dict) and g.get("name"):
            # 7.0.1: розмір BAR — з карти ресурсів PnP (там і 64-бітні «великі» вікна); WMI їх не показує
            big = resource_map_max_mem(g.get("pdo"))
            bar = max(big or 0, g.get("bar") or 0)
            hw["gpu_pci"].append(dict(name=g["name"], cw=g.get("cw"), mw=g.get("mw"), cs=g.get("cs"), ms=g.get("ms"),
                                      bar_mb=round(bar / 2**20), bar_known=big is not None))
    try:
        import monitor as M
        hw["thermal"] = M.quick_thermal()
    except Exception:
        hw["thermal"] = {}
    hw["thermal"]["gpu"] = gpu_temp()
    return _finish(hw)


# ───────────────────────── підписи для інтерфейсу й звітів ─────────────────────────
def fmt_gb(v) -> str:
    """15.98 -> «16», 1.5 -> «1.5»."""
    v = float(v or 0)
    return f"{v:.0f}" if abs(v - round(v)) < 0.06 or v >= 10 else f"{v:.1f}"


def vram_text(v) -> str:
    v = float(v or 0)
    if v <= 0:
        return ""
    if v < 0.95:
        return tr("hw.vram_mb", mb=int(round(v * 1024 / 64) * 64) or int(v * 1024))
    return tr("hw.vram", gb=fmt_gb(v))


def cpu_sub(hw: dict) -> str:
    parts = []
    if hw.get("cores"):
        s = tr("hw.cores", c=hw["cores"], t=hw.get("threads") or hw["cores"])
        if hw.get("hybrid"):
            s += " " + tr("hw.pe", p=hw.get("p_cores"), e=hw.get("e_cores"))
        parts.append(s)
    if (hw.get("sockets") or 1) > 1:
        parts.append(tr("hw.sockets", n=hw["sockets"]))
    if hw.get("mhz"):
        parts.append(tr("hw.ghz", f=f"{hw['mhz'] / 1000:.2f}"))
    return ", ".join(parts)


def ram_line(hw: dict) -> str:
    """«16 ГБ DDR4, 3200 МГц» без порожніх частин."""
    if not hw.get("ram_gb"):
        return tr("hw.unknown")
    head = tr("u.gb", v=fmt_gb(hw["ram_gb"])) + (f" {hw['ram_type']}" if hw.get("ram_type") else "")
    return head + (", " + tr("hw.mhz", v=hw["ram_speed"]) if hw.get("ram_speed") else "")


def disk_kind(hw: dict) -> str:
    t, bus = hw.get("disk_type") or "?", hw.get("disk_bus") or ""
    parts = [x for x in (t if t != "?" else "", bus if bus != t else "") if x]
    return " ".join(parts) or tr("hw.unknown")


def disk_line(hw: dict) -> str:
    kind = disk_kind(hw)
    name = hw.get("disk_name") or ""
    return f"{kind} {name}".strip() if kind != tr("hw.unknown") or not name else name


def _vram_from_registry(name: str) -> float:
    for sub in E.reg_subkeys(E.GPU_CLASS):
        if not sub.isdigit():
            continue
        key = E.GPU_CLASS + "\\" + sub
        desc = E.reg_get(key, "DriverDesc")
        if not desc or str(desc[1]).strip().lower() != name.lower():
            continue
        for vn in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
            v = E.reg_get(key, vn)
            if v:
                val = v[1]
                if isinstance(val, (bytes, bytearray)):
                    val = int.from_bytes(bytes(val)[:8], "little")
                try:
                    return abs(int(val)) / 2**30
                except (TypeError, ValueError):
                    pass
    return 0.0


# ───────────────────────── аналіз (як у BoosterX) ─────────────────────────
def needs_core_isolation() -> bool:
    """7.9: у системі є античит, який може вимагати VBS / HVCI (acready.py: FACEIT, Riot Vanguard). Тоді «вимкнути
    ізоляцію ядра» не радимо: гра могла б не запуститися."""
    import acready as AR
    names = {s for a in AR.ANTICHEATS if {"vbs", "hvci"} & set(a["need"]) for s in a["services"]}
    try:
        return any(E.reg_get(rf"HKLM\SYSTEM\CurrentControlSet\Services\{s}", "Start") for s in names)
    except Exception:
        return False


def analyze(hw: dict) -> dict:
    """Рівень оптимізації, приватності, потенціал прискорення, найслабше місце."""
    prof = hw.get("profile", "M")
    rec = [t for t in E.TWEAKS if prof in t.p and t.reversible and E.compat(t, hw)[0] in ("ok", "warn")
           and E.auto_ok(t, hw)]
    applied = [t for t in rec if E.probe(t)]
    priv = [t for t in E.TWEAKS if t.group == "privacy"]
    priv_on = [t for t in priv if E.probe(t)]
    opt = round(100 * len(applied) / len(rec)) if rec else 100
    left = len(rec) - len(applied)
    potential = "high" if left > 15 else "mid" if left > 5 else "low"
    if hw.get("ram_gb", 16) < 7.5:
        neck = "ram"
    elif hw.get("hdd"):
        neck = "disk"
    elif hw.get("ram_modules") == 1 and not hw.get("laptop"):
        neck = "channel"
    elif hw.get("dgpu") is False and not hw.get("laptop") and hw.get("cores", 8) >= 4:
        neck = "gpu"
    elif hw.get("cores", 8) < 4:
        neck = "cpu"
    else:
        neck = "none"
    # 7.9: left_ids — які саме зміни ще не застосовано (плитка «Ще змін: N» на головній відкриває їх)
    done = {t.id for t in applied}
    return dict(opt=opt, privacy=round(100 * len(priv_on) / len(priv)) if priv else 100, potential=potential,
                left=left, left_ids=[t.id for t in rec if t.id not in done], neck=neck,
                recommended=[t.id for t in rec])


# ───────────────────────── перевірка збірки ─────────────────────────
DRIVER_URLS = {"nvidia": "https://www.nvidia.com/Download/index.aspx",
               "amd": "https://www.amd.com/en/support/download/drivers.html",
               "intel": "https://www.intel.com/content/www/us/en/support/detect.html"}


# 7.9 (аудит): B370 / B390 — вбудована графіка Panther Lake, а не дискретні Arc
ARC_DGPU = re.compile(r"arc(\(tm\))?\s*(pro\s*)?(?!b3[79]0)[ab]\d{2,3}", re.I)  # 7.5.1: і Arc Pro A40/A60, B50/B60

# Майнінгові карти NVIDIA без відеовиходів. Пропатчені драйвери (dartraiden/NVIDIA-patcher) показують їх як звичайні
# GeForce (P106-100 — «GTX 1060 6GB»), тому розпізнаємо за ідентифікатором пристрою PCI, а не лише за назвою.
MINING_GPUS = {"1C07": "P106-100", "1C09": "P106-090", "1B87": "P104-100", "1BC7": "P104-101", "1B07": "P102-100",
               "2189": "CMP 30HX", "1F0B": "CMP 40HX", "1E09": "CMP 50HX", "248A": "CMP 70HX", "220D": "CMP 90HX",
               "20C2": "CMP 170HX", "2082": "CMP 170HX"}
MINING_NAME = re.compile(r"\b(P10[246]-\d{3}|CMP\s*\d{2,3}\s*HX)\b", re.I)


def mining_model(pnp_id: str = "", name: str = "") -> str:
    """Модель майнінгової карти за PNPDeviceID (PCI\\VEN_10DE&DEV_1C07…) або за назвою зі стандартного драйвера."""
    m = re.search(r"VEN_10DE&DEV_([0-9A-F]{4})", pnp_id or "", re.I)
    if m and m.group(1).upper() in MINING_GPUS:
        return MINING_GPUS[m.group(1).upper()]
    n = MINING_NAME.search(name or "")
    return re.sub(r"^CMP", "CMP ", re.sub(r"\s+", "", n.group(1).upper())) if n else ""  # «CMP 30HX», «P106-100»


def main_gpu(hw: dict) -> str:
    """7.6: назва головної відеокарти для підписів: дискретна, а не перша в списку. На ПК з увімкненою вбудованою
    графікою (i5-14600K + RX 7800 XT) картка «Мій ПК» і дашборд показували UHD Graphics 770."""
    gpus = [(g[0], g[1] if len(g) > 1 else 0) for g in (hw or {}).get("gpus") or [] if g and g[0]]
    if not gpus:
        return ""
    dgpu = [(n, vr) for n, vr in gpus if not is_integrated(n, vr or 0)]
    return max(dgpu, key=lambda g: g[1] or 0)[0] if dgpu else gpus[0][0]


def is_integrated(name: str, vram: float = 0.0) -> bool:
    """Вбудована графіка: Intel UHD/Iris/Arc Graphics у Core Ultra, AMD Radeon Graphics/Vega в APU."""
    n = (name or "").lower()
    if ARC_DGPU.search(n):
        return False
    if "intel" in n:
        return True
    if re.search(r"radeon\(tm\) (graphics|vega)|vega \d+ graphics|^amd radeon graphics|\d{3}m graphics", n):
        return True
    # 7.9 (аудит): ті самі вбудовані без слова Graphics чи з іншим ім'ям: «780M», «8060S» (Strix Halo), «R7 Graphics»
    if re.search(r"radeon(\(tm\))? [678]\d0m\b|radeon.*\b80[4-6]0s\b|radeon(\(tm\))? r[2-7] graphics", n):
        return True
    return bool(vram and vram < 1)


# Карта ресурсів PnP: для кожного пристрою — REG_RESOURCE_LIST з пам'яттю, яку йому видав Windows.
# 7.0.1 (скарга: «Resizable BAR вимкнено», хоча SAM у драйвері AMD увімкнено): Win32_DeviceMemoryAddress не показує
# вікна пам'яті понад 4 ГБ (CmResourceTypeMemoryLarge) — а саме таким стає BAR відеокарти з Resizable BAR.
RESOURCE_MAP_KEY = r"HARDWARE\RESOURCEMAP\PnP Manager\PnpManager"
_CM_MEMORY, _CM_DEVICE_SPECIFIC, _CM_MEMORY_LARGE = 3, 5, 7
# 7.1: на x64 CM_PARTIAL_RESOURCE_DESCRIPTOR — 20 байтів (pack 4; union 16 через KAFFINITY у Interrupt), а не 16:
# з кроком 16 другий і далі дескриптори читалися зі зсувом, і BAR1 NVIDIA / BAR2 Intel Arc губився
_CM_PARTIAL_SIZE = 20
_CM_LARGE_SHIFT = ((0x0200, 8), (0x0400, 16), (0x0800, 32))  # CM_RESOURCE_MEMORY_LARGE_40 / _48 / _64


def parse_resource_list(blob: bytes) -> Optional[int]:
    """Найбільше вікно пам'яті (байти) в REG_RESOURCE_LIST (x64). None — дані не розібрати."""
    import struct
    try:
        (count,), off, best = struct.unpack_from("<I", blob, 0), 4, 0
        for _ in range(count):
            _iface, _bus, _ver, _rev, n = struct.unpack_from("<iIHHI", blob, off)
            off += 16
            for _ in range(n):
                typ, _share, flags, _start, length = struct.unpack_from("<BBHQI", blob, off)
                off += _CM_PARTIAL_SIZE
                if typ == _CM_DEVICE_SPECIFIC:  # після нього — DataSize байтів даних пристрою
                    off += struct.unpack_from("<I", blob, off - _CM_PARTIAL_SIZE + 4)[0]
                    continue
                if typ == _CM_MEMORY_LARGE:
                    length <<= next((s for bit, s in _CM_LARGE_SHIFT if flags & bit), 0)
                if typ in (_CM_MEMORY, _CM_MEMORY_LARGE):
                    best = max(best, length)
        return best
    except struct.error:
        return None


def resource_map_max_mem(pdo) -> Optional[int]:
    """Найбільше вікно пам'яті пристрою за його PDO-іменем (\\Device\\NTPNP_PCI0012). None — не прочитати."""
    if not E.IS_WIN or not pdo or not str(pdo).startswith("\\Device\\"):
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, RESOURCE_MAP_KEY) as k:
            blob, typ = winreg.QueryValueEx(k, f"{pdo}.Translated")
    except OSError:
        return None
    return parse_resource_list(bytes(blob)) if typ == winreg.REG_RESOURCE_LIST else None


def rebar_relevance(name: str):
    """Для яких відеокарт Resizable BAR важливий: critical (Intel Arc), useful (RTX 30+/RX 6000+) або None."""
    n = (name or "").lower()
    if ARC_DGPU.search(n):
        return "critical"
    if re.search(r"rtx\s*(30|40|50)\d\d", n) or re.search(r"rx\s*(6|7|9)\d{3}", n):
        return "useful"
    return None


def build_check(hw: dict, games=None) -> list:
    """-> [{id, level (ok|warn|info), title, detail, fix: (тип, значення) | None}]"""
    res = []

    def add(cid, level, fix=None, **kw):
        res.append(dict(id=cid, level=level, title=tr(f"bc.{cid}.{level}.t", **kw),
                        detail=tr(f"bc.{cid}.{level}.d", **kw), fix=fix))

    cur, mx = hw.get("ram_speed", 0), hw.get("ram_max_speed", 0)
    rtype = hw.get("ram_type", "")
    # 7.8 (аудит): у ноутбуках XMP у BIOS зазвичай немає, а частоту обмежує процесор — без «увімкніть XMP»
    if mx and cur and mx > cur + 100 and not hw.get("laptop"):
        add("xmp", "warn", ("hint", "bios"), cur=cur, max=mx)
    elif not hw.get("laptop") and ((rtype == "DDR4" and 0 < cur <= 2666) or (rtype == "DDR5" and 0 < cur <= 4800)):
        add("xmp", "info", ("hint", "bios"), cur=cur, type=rtype)
    elif cur:
        add("xmp", "ok", cur=cur)
    if hw.get("ram_modules") == 1:
        add("channel", "info" if hw.get("laptop") else "warn")
    elif hw.get("ram_modules"):  # кількість модулів невідома — краще промовчати, ніж показати «модулів: 0»
        add("channel", "ok", n=hw["ram_modules"])
    rc, rm = hw.get("refresh") or (0, 0)
    if rm and rc and rm > rc + 1:
        add("refresh", "warn", ("settings", "ms-settings:display-advanced"), cur=rc, max=rm)
    elif rc:
        add("refresh", "ok", cur=rc)
    disks = hw.get("disks") or []
    ssd = next((d for d in disks if d.get("media") in ("SSD", "NVMe")), None)
    if hw.get("hdd") and ssd:
        add("disk", "info", ("hint", "move_ssd"), ssd=ssd["name"])
    elif hw.get("hdd"):
        add("disk", "warn")
    elif hw.get("disk_type") not in (None, "", "?"):
        add("disk", "ok", type=disk_kind(hw))
    # здоров'я дисків (SMART). 7.9 (аудит): показуємо найгірше, а не перше — SSD із зносом 50 % ховав диск, що відмовляє
    found = []
    for d in disks:
        h = (d.get("health") or "").lower()
        wear, temp = d.get("wear"), d.get("temp")
        if h and h not in ("healthy", "0", "здоровий", "исправен"):
            found.append((0, "warn", "health_bad", dict(name=d["name"], state=d.get("health"))))
        elif d.get("smart_fail"):
            found.append((0, "warn", "health_bad", dict(name=d["name"], state="SMART " + ", ".join(d["smart_fail"]))))
        elif d.get("smart_predict"):  # 7.9 (аудит): диск сам передбачає відмову — «Диски в нормі» було б неправдою
            found.append((0, "warn", "health_bad", dict(name=d["name"], state="SMART PredictFailure")))
        elif isinstance(wear, (int, float)) and wear >= 80:
            found.append((1, "warn", "wear_high", dict(name=d["name"], wear=int(wear))))
        elif isinstance(temp, (int, float)) and temp >= 70:
            found.append((2, "warn", "hot", dict(name=d["name"], temp=int(temp))))
        elif isinstance(wear, (int, float)) and wear >= 50:
            found.append((3, "info", "wear_mid", dict(name=d["name"], wear=int(wear))))
    if found:
        _r, lvl, kind, kw = min(found, key=lambda x: x[0])
        res.append(dict(id="health", level=lvl, title=tr(f"bc.health.{kind}.t", **kw),
                        detail=tr(f"bc.health.{kind}.d", **kw), fix=("hint", "backup")))
    elif disks:
        add("health", "ok", n=len(disks))
    # ігри на HDD, коли є SSD
    if games and ssd:
        hdd_letters = {l.upper() for d in disks if d.get("media") == "HDD" for l in d.get("letters", [])}
        slow = [g for g in games if g.get("path", "")[:1].upper() in hdd_letters]
        if slow:
            import ntpath
            names = ", ".join(ntpath.splitext(ntpath.basename(g["path"]))[0] for g in slow[:4])
            add("games_hdd", "info", ("hint", "move_ssd"), games=names, ssd=ssd["name"])
    if hw.get("ssd"):
        if trim_disabled():
            add("trim", "warn", ("action", "trim_on"))
        else:
            add("trim", "ok")
    mining = {m["name"]: m["model"] for m in hw.get("mining") or []}
    nodrv = hw.get("gpu_no_driver") or []
    if nodrv:  # 7.5.1: карта працює на «Microsoft Basic Display Adapter» — 3D й ігри без драйвера не працюють
        v = next((x for x in nodrv if x in DRIVER_URLS), "")
        # 7.9 (аудит): дискретна карта працює, без драйвера лише вбудована AMD/Intel — ігри йдуть, це не тривога
        level = "info" if hw.get("dgpu") and v in ("amd", "intel") else "fail"
        add("driver", level, ("url", DRIVER_URLS[v]) if v else None, vendor=v.upper() if v else "?")
    elif hw.get("gpus"):
        # 7.5.2: вік драйвера більше не попередження — дата в Windows часто стара й у свіжого драйвера (AMD, OEM
        # ноутбуків), а «оновіть» без доказу користі суперечить чесності каталогу. Лишилося лише «драйвера немає»
        add("driver", "ok")
    try:
        u = shutil.disk_usage((os.environ.get("SystemDrive", "C:") + "\\") if E.IS_WIN else "/")
        free_gb, pct = u.free / 2**30, u.free / u.total
        if pct < 0.10 or free_gb < 15:
            add("space", "warn", ("page", "cleanup"), free=f"{free_gb:.0f}")
        else:
            add("space", "ok", free=f"{free_gb:.0f}")
    except Exception:
        pass
    if E.IS_WIN and E.active_scheme() == E.POWER_SAVER and not hw.get("battery"):
        # 7.5.1: на Ryzen — назад до «Збалансованого» (у налаштуваннях Windows), а не Ultimate
        fix = ("settings", "ms-settings:powersleep") if hw.get("amd_cpu") else ("tweak", "ultimate_power")
        add("power", "warn", fix)
    if hw.get("laptop"):
        # 7.9: «максимум процесора», застосований раніше (до 7.7.1 — розумною оптимізацією), лишається й після
        # оновлення OptimaX: заміри «до» вже з ним, і FPS не повертається
        bad = [E.BY_ID[i].title for i in E.LAPTOP_HARM if E.JOURNAL.has(i)]
        if bad:
            add("laptop_cpu", "warn", ("page", "backup"), list=", ".join(bad))
    if hw.get("laptop") and hw.get("battery"):
        _laptop_checks(hw, add)
    _cpu_checks(hw, add)
    gm = E.reg_get(r"HKCU\Software\Microsoft\GameBar", "AutoGameModeEnabled")
    if gm and gm[1] == 0:
        add("gamemode", "info", ("tweak", "game_mode_on"))
    hags = E.reg_get(r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode")
    if hw.get("dgpu") and not mining and hw.get("build", 0) >= 19041 and (not hags or hags[1] != 2) and E.IS_WIN:
        add("hags", "info", ("tweak", "gpu_hw_scheduling"))
    if hw.get("vbs_running") and not hw.get("ac_vbs"):  # 7.9: з FACEIT чи Vanguard не радимо
        add("vbs", "info", ("tweak", "disable_vbs"))
    if hw.get("x3d_dual"):
        add("x3d", "info")
    # 7.9 (аудит 2): amd_cpu — будь-який процесор AMD; поради про буст — лише для Ryzen (не FX, Phenom, A-серія, Athlon)
    if hw.get("amd_cpu") and re.search("ryzen", hw.get("cpu") or "", re.I):
        # 7.5.1: зміни живлення, що на Ryzen забирають буст, — якщо їх уже застосовано, відкотити
        bad = [E.BY_ID[i].title for i in E.RYZEN_HARM if E.JOURNAL.has(i)]
        if bad:
            add("ryzen", "warn", ("page", "backup"), list=", ".join(bad))
        else:
            add("ryzen", "ok")
    # монітор під'єднано до материнської плати. Майнінгова карта виходів не має: монітор у материнській платі — це
    # правильно, тож замість «перекиньте кабель» пояснюємо, як на ній грати.
    shown = hw.get("display_gpu") or ""
    gpus = hw.get("gpus", [])
    if mining:
        m_name, m_model = next(iter(mining.items()))
        add("mining", "info", ("hint", "mining"), model=m_model, gpu=m_name, shown=shown or "?")
    dgpus = [n for n, vr, _ in gpus if not is_integrated(n, vr) and n not in mining]
    shown_vram = next((vr for n, vr, _ in gpus if n == shown), 0)
    if shown and dgpus and not hw.get("laptop") and is_integrated(shown, shown_vram):
        add("display", "warn", ("hint", "display_cable"), igpu=shown, dgpu=dgpus[0])
    elif shown and dgpus and not hw.get("laptop"):
        add("display", "ok", gpu=shown)
    # лінія PCIe та Resizable BAR
    for g in hw.get("gpu_pci") or []:
        if is_integrated(g.get("name", "")):
            continue
        cw, mw = g.get("cw") or 0, g.get("mw") or 0
        if mw >= 8 and cw and cw < mw:
            add("pcie", "warn", ("hint", "pcie"), gpu=g["name"], cur=cw, max=mw)
        elif cw:
            add("pcie", "ok", gpu=g["name"], cur=cw)
        rel = rebar_relevance(g.get("name", ""))
        bar = g.get("bar_mb") or 0
        if rel and bar > 300:
            add("rebar", "ok", gpu=g["name"])
        elif rel and bar and g.get("bar_known", True):
            # 7.0.1: «вимкнено» — лише коли прочитано всю пам'ять карти (карта ресурсів), а не лише те, що бачить WMI
            add("rebar", "warn" if rel == "critical" else "info", ("hint", "rebar"), gpu=g["name"])
        break
    # температура в простої
    th = hw.get("thermal") or {}
    zone, passive, gpu_t = th.get("zone"), th.get("passive"), th.get("gpu")
    if isinstance(passive, (int, float)) and passive < 100:
        add("thermal", "warn", ("page", "diagnose"), pct=int(passive))
    elif isinstance(zone, (int, float)) and zone >= 75:
        add("thermal", "hot", ("hint", "thermal"), t=int(zone))
    elif isinstance(zone, (int, float)) and zone >= 60:
        add("thermal", "info", ("hint", "thermal"), t=int(zone))
    elif isinstance(gpu_t, (int, float)) and gpu_t >= 60:
        add("thermal", "gpu", ("hint", "thermal"), t=int(gpu_t))
    elif isinstance(zone, (int, float)) and (th.get("src") != "acpi" or hw.get("laptop")):
        # на настільній платі теплова зона ACPI — датчик плати або стала: «у нормі» за нею не стверджуємо
        add("thermal", "ok", t=int(zone))
    for c in res:  # «hot» і «gpu» — це попередження та порада з власними текстами
        if c["id"] == "thermal" and c["level"] in ("hot", "gpu"):
            c["level"] = "warn" if c["level"] == "hot" else "info"
    return res


# ───────────────────────── 7.7: нові процесори Intel і AMD ─────────────────────────
RAPTOR_DESKTOP = re.compile(r"\bi[579]-1[34]\d{3}(?:K|KF|KS|F|T)?\b", re.I)  # 13/14 покоління, без H/HX/U/P
ARROW_DESKTOP = re.compile(r"\bUltra [579] 2\d{2}(?:K|KF|F|T)?\b", re.I)  # Core Ultra 200S (без H/HX/V)
ZEN3_PLUS = re.compile(r"\bRyzen(?: AI)? [3579] (?:[5789]\d{3}|PRO [5789]\d{3})|\bRyzen AI\b", re.I)
UCODE_RAPTOR = 0x12B  # Vmin Shift Instability: 0x12B (вересень 2024) поєднує 0x125 і 0x129; 0x12F — доповнення
UCODE_ARROW = 0x114  # Core Ultra 200S: продуктивність (січень 2025)
# 7.9 (аудит): 5300U / 5500U / 5700U і 7x20U — це Zen 2, хоч номер і «п'ятитисячний»
ZEN2_MOBILE = re.compile(r"\bRyzen [3579](?: PRO)? (?:5[357]00U|7[235]20[UC])\b", re.I)
BP_UBR = 4112  # Windows 11 22H2/23H2: KB5041587 (22621/22631.4112) — прогноз розгалужень для Zen 3/4/5, як у 24H2


def cpu_platform(cpu: str, laptop: bool = False) -> str:
    """raptor | arrow | zen | "" — для яких процесорів є свої перевірки."""
    if RAPTOR_DESKTOP.search(cpu or "") and not laptop:
        return "raptor"
    if ARROW_DESKTOP.search(cpu or "") and not laptop:
        return "arrow"
    if ZEN3_PLUS.search(cpu or "") and not ZEN2_MOBILE.search(cpu or ""):
        return "zen"
    return ""


def cpu_microcode():
    """Ревізія мікрокоду, з якою працює процесор (після BIOS і Windows), або None."""
    v = E.reg_get(r"HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0", "Update Revision")
    raw = v[1] if v else None
    if isinstance(raw, (bytes, bytearray)) and len(raw) >= 8:
        return int.from_bytes(raw[4:8], "little") or None
    return None


def win_ubr() -> int:
    v = E.reg_get(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "UBR")
    return v[1] if v and isinstance(v[1], int) else 0


def _cpu_checks(hw: dict, add) -> None:
    """7.7: те, що на нових процесорах забирає FPS чи стабільність і виправляється оновленням, а не реєстром."""
    plat = cpu_platform(hw.get("cpu", ""), bool(hw.get("laptop")))
    build = hw.get("build") or 0
    if plat in ("raptor", "arrow") and E.IS_WIN:
        need = UCODE_RAPTOR if plat == "raptor" else UCODE_ARROW
        rev = cpu_microcode()
        if plat == "raptor" and rev is not None and rev < 0x100:
            # аудит 7.7: частина i5 13/14 покоління — кристал Alder Lake зі своєю гілкою мікрокоду (0x2x–0x3x), Vmin
            # Shift його не стосується: «старий мікрокод» тут був би хибною тривогою
            rev = None
        if rev is not None and rev < need:
            add(f"ucode_{plat}", "warn", ("hint", "bios_update"), rev=f"0x{rev:X}", need=f"0x{need:X}")
        elif rev is not None:
            add(f"ucode_{plat}", "ok", rev=f"0x{rev:X}")
    if plat == "arrow" and build and build < 26100:
        add("arrow_win", "warn", ("settings", "ms-settings:windowsupdate"))
    if plat == "zen" and build:
        if build < 22000:
            add("zen_bp", "info", ("settings", "ms-settings:windowsupdate"), win="10")
        elif build < 26100 and E.IS_WIN and 0 < win_ubr() < BP_UBR:
            add("zen_bp", "warn", ("settings", "ms-settings:windowsupdate"), win="11")
    if hw.get("x3d_dual") and E.IS_WIN:
        svc = r"HKLM\SYSTEM\CurrentControlSet\Services\{}"
        # драйвер (amd3dvcache.inf) і його служба amd3dvcacheSvc — є хоч одне, отже пакет чипсета стоїть (аудит 7.7)
        if all(E.reg_get(svc.format(n), "Start") is None for n in ("amd3dvcache", "amd3dvcacheSvc")):
            add("x3d_driver", "warn", ("url", "https://www.amd.com/en/support/download/drivers.html"))
        else:
            add("x3d_driver", "ok")


def _laptop_checks(hw: dict, add) -> None:
    """7.7: ноутбук — що найчастіше з'їдає FPS у разів, а не на відсотки: гра від батареї, «Режим живлення»
    Windows не «Найкраща продуктивність», ігри без дискретної карти в налаштуваннях «Графіка»."""
    import power
    if not power.on_ac():
        add("laptop_power", "info", ("hint", "laptop_ac"))
    else:
        mode = E.power_mode_state()  # None — схема не «Збалансована» (повзунок не діє) чи режим не прочитався
        if mode is False:
            add("laptop_power", "warn", ("tweak", "laptop_power_mode"))
        elif mode:
            add("laptop_power", "ok")
    try:
        import gameprof as GP
        games = GP.igpu_games(hw)
    except (OSError, ValueError, KeyError, TypeError):
        return  # бібліотека ігор (settings.json) не має ламати решту перевірки збірки — рядок просто не показуємо
    if games:
        names = ", ".join(g["name"][:40] for g in games[:4]) + (f" +{len(games) - 4}" if len(games) > 4 else "")
        import gpuselect as GS
        add("laptop_gpu", "warn", ("action", "igpu_games"), games=names, gpu=GS.laptop_dgpu(hw))


def trim_disabled() -> bool:
    if not E.IS_WIN:
        return False
    _, out = E.run("fsutil behavior query DisableDeleteNotify", 10, ro=True)
    m = re.search(r"NTFS DisableDeleteNotify\s*=\s*(\d)", out)
    return bool(m and m.group(1) == "1")


# ───────────────────────── MSI Mode ─────────────────────────
# Лише відеокарти, мережа і звук. Контролери дисків (HDC, SCSIAdapter: SATA, NVMe) і USB прибрано: змінений
# режим переривань на них може зробити Windows такою, що не завантажується, або вимкнути USB-клавіатуру й мишу.
MSI_CLASSES = ("Display", "Net", "MEDIA")
# 7.4: USB-контролери — лише прив'язка переривань до ядра (режим MSI їм не перемикаємо, див. вище): та, що змінює
# лише ядро, на якому драйвер обробляє переривання, не може вимкнути USB чи завадити завантаженню
IRQ_ONLY_CLASSES = ("USB",)


def mouse_controllers() -> set:
    """PCI-ідентифікатори USB-контролерів, до яких підключено миші (ланцюжок батьківських пристроїв від миші)."""
    if not E.IS_WIN:
        return {d["id"] for d in E.pnp_devices(("USB",))}
    data = E.ps_json(
        "$r=@{}; Get-PnpDevice -PresentOnly -Class Mouse -ErrorAction SilentlyContinue | ForEach-Object { "
        "$id=$_.InstanceId; for($i=0; $i -lt 12 -and $id; $i++){ "
        "$p=(Get-PnpDeviceProperty -InstanceId $id -KeyName DEVPKEY_Device_Parent "
        "-ErrorAction SilentlyContinue).Data; if($p -like 'PCI\\*'){ $r[$p]=1; break }; $id=$p } }; "
        "@($r.Keys) | ConvertTo-Json -Compress", 40)
    return {str(x) for x in E.as_list(data) if isinstance(x, str) and x.upper().startswith("PCI\\")}


def msi_devices() -> list:
    """-> [{id, name, cls, msi: True | False | None (значення за замовчуванням драйвера)}]"""
    res = []
    mice = None
    for d in E.pnp_devices(MSI_CLASSES + IRQ_ONLY_CLASSES):
        if d.get("cls") in IRQ_ONLY_CLASSES:
            if mice is None:
                try:
                    mice = mouse_controllers()
                except Exception:  # ланцюжок не прочитався — контролер без позначки «миша», прив'язка однаково є
                    mice = set()
            res.append(dict(d, msi=None, msi_ok=False, mouse=d["id"] in mice, irq=irq_state(d["id"])))
            continue
        v = E.reg_get(E.msi_key(d["id"]), "MSISupported")
        msi = None if v is None else bool(v[1])
        if E.JOURNAL.has("msi:" + d["id"]) and not E.IS_WIN:
            msi = True
        res.append(dict(d, msi=msi, irq=irq_state(d["id"])))
    for d in res:
        d["prio"] = irq_prio(d["id"])  # 7.6
    order = {c: i for i, c in enumerate(MSI_CLASSES + IRQ_ONLY_CLASSES)}
    return sorted(res, key=lambda d: (order.get(d["cls"], 9), d["name"]))


@E._serial  # 7.3: відкат і нове значення — одна зміна (між ними не вклиниться інша)
def set_msi(dev: dict, on: bool, log) -> dict:
    tid = "msi:" + dev["id"]
    if E.JOURNAL.has(tid):  # спершу повертаємо початкове значення драйвера
        E.undo_ids([tid], log)
        if E.JOURNAL.has(tid):  # відкат не вдався — нове значення поверх не пишемо
            return {"ok": 0, "partial": 1}
        v = E.reg_get(E.msi_key(dev["id"]), "MSISupported")
        if bool(v and v[1]) == on:
            return {"ok": 1, "reboot": True}
    return E.apply_tweaks([msi_tweak(dev, on)], log, header=False)


def msi_tweak(dev: dict, on: bool) -> E.Tweak:
    t = E.Tweak("msi:" + dev["id"], "msi", [E.R(E.msi_key(dev["id"]), "MSISupported", 1 if on else 0)], reboot=True)
    t._title = f"MSI Mode: {dev['name']}"
    return t


# ───────────────────────── прив'язка переривань до ядра ─────────────────────────
# 7.3: Interrupt Affinity Policy — той самий механізм, що в Microsoft Interrupt Affinity Policy Tool. Драйвер
# пристрою (відеокарти, мережі, звуку) обслуговує свої переривання й DPC на вибраному ядрі, а не там, де вирішить
# Windows. Користь не гарантована — тому лише вручну, не в профілях, і з порадою виміряти тестом затримки.
AFF_SUB = r"Device Parameters\Interrupt Management\Affinity Policy"
IRQ_SPECIFIED = 4  # IrqPolicySpecifiedProcessors
DEMO_IRQ: dict = {}  # демо-режим: {id пристрою: [cpu]} — реєстру немає, стан тримаємо тут


def affinity_key(instance_id: str) -> str:
    return f"{E.ENUM_ROOT}\\{instance_id}\\{AFF_SUB}"


def _demo_cores() -> list:
    """-> [(клас ефективності, маска)] для демо-заліза."""
    hw = DEMO_HW.get(E.DEMO) or DEMO_HW["gaming"]
    p, e = hw["p_cores"], hw["e_cores"]
    w = 2 if hw["threads"] - e >= 2 * p else 1  # потоків на P-ядро (SMT)
    cores = [(1 if e else 0, ((1 << w) - 1) << (w * i)) for i in range(p)]
    return cores + [(0, 1 << (w * p + i)) for i in range(e)]


def _cores() -> list:
    if not E.IS_WIN:
        return _demo_cores()
    k32 = ctypes.windll.kernel32
    size = ctypes.c_ulong(0)
    k32.GetLogicalProcessorInformationEx(0, None, ctypes.byref(size))
    buf = ctypes.create_string_buffer(size.value)
    if not size.value or not k32.GetLogicalProcessorInformationEx(0, buf, ctypes.byref(size)):
        return []
    raw, off, cores = buf.raw, 0, []
    while off < size.value:
        sz = int.from_bytes(raw[off + 4:off + 8], "little")
        if not sz:
            break
        if int.from_bytes(raw[off:off + 4], "little") == 0:  # RelationProcessorCore
            group = int.from_bytes(raw[off + 40:off + 42], "little")
            if group != 0:  # > 64 логічних процесорів: маска переривань відносна до групи — не беремося
                return []
            cores.append((raw[off + 9], int.from_bytes(raw[off + 32:off + 40], "little")))
        off += sz
    return cores


IRQ_MIN_CORES = 4  # 7.4.1: менше фізичних P-ядер — прив'язку не радимо й не ставимо (ядро під 100 % — вузьке місце)


_PERF: dict = {}


def core_perf() -> dict:
    """7.9: {логічний процесор: найвища продуктивність, %} — її Windows пише в журнал під час завантаження (подія 55
    Kernel-Processor-Power). Найшвидші ядра Windows дає головному потоку гри, тож переривання на них не ставимо.
    Немає подій (віртуальна машина, вичищений журнал) — {}: тоді ядра за порядком."""
    if E.IS_WIN and "p" not in _PERF:
        data = E.ps_json(
            "Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-Kernel-Processor-Power';"
            "Id=55} -MaxEvents 256 -ErrorAction SilentlyContinue | ForEach-Object { $h=@{}; "
            "([xml]$_.ToXml()).Event.EventData.Data | ForEach-Object { $h[$_.Name]=$_.'#text' }; "
            "'{0} {1} {2}' -f $h.Group,$h.Number,$h.MaximumPerformancePercent } | ConvertTo-Json -Compress", 40)
        out = {}
        for line in E.as_list(data):
            m = re.fullmatch(r"0 (\d{1,2}) (\d{2,4})", str(line))
            if m and int(m[1]) < 64:
                out.setdefault(int(m[1]), int(m[2]))  # події — від найновішої
        _PERF["p"] = out
    return dict(_PERF.get("p") or {})


def _vcache_mask() -> int:
    """Логічні процесори кристала з 3D V-Cache (0 — кристал один або без V-Cache)."""
    topo = cpu_topology() if E.IS_WIN else (DEMO_HW.get(E.DEMO) or {}).get("topo", {})
    return topo.get("vcache_mask") or 0


def irq_cpus(perf: dict = None) -> list:
    """Фізичні ядра, до яких можна прив'язати переривання: [{cpu, core, kind, mask, ok, cache, perf}].
    cpu — перший логічний процесор ядра (без другого потоку SMT); kind — 'P', 'E' або '' (не гібрид);
    ok — 7.4.1: ядро годиться для переривань: не ядро 0 (воно й так обслуговує більшість переривань і служб
    Windows; обидва його потоки SMT) і не енергоощадне E-ядро; cache — 7.9: ядро на кристалі з 3D V-Cache
    двокристального X3D (там грає гра); perf — core_perf()."""
    try:
        cores = sorted((c for c in _cores() if c[1]), key=lambda c: c[1] & -c[1])
        vmask = _vcache_mask()
    except (OSError, ValueError, AttributeError):
        return []
    hybrid = len({e for e, _ in cores}) > 1
    top = max((e for e, _ in cores), default=0)
    out = []
    for i, (e, m) in enumerate(cores):
        kind = ("P" if e == top else "E") if hybrid else ""
        cpu = (m & -m).bit_length() - 1
        out.append(dict(cpu=cpu, core=i, kind=kind, mask=m, ok=kind != "E" and not m & 1, cache=bool(m & vmask),
                        perf=(perf or {}).get(cpu, 0)))
    return out


def irq_guard(cpus: list):
    """7.4.1: чому прив'язку не радимо зовсім (None — можна): мало фізичних продуктивних ядер."""
    perf = [c for c in cpus if c.get("kind") != "E"]
    return None if len(perf) >= IRQ_MIN_CORES else "few"


def _irq_ok(c: dict) -> bool:
    return c.get("ok", c.get("kind") != "E" and not int(c.get("mask", 1 << int(c.get("cpu", 0)))) & 1)


def _irq_free_die(cpus: list) -> list:
    """7.9: двокристальний X3D — переривання на кристал без 3D V-Cache, щоб кристал, де грає гра, лишився вільним.
    Інші процесори — без змін."""
    away = [c for c in cpus if _irq_ok(c) and not c.get("cache")]
    return away if away else cpus


def _irq_order(cpus: list) -> list:
    """Дозволені ядра від найкращого для переривань: спершу повільніші (найшвидші Windows дає головному потоку гри)."""
    return [c["cpu"] for c in sorted((c for c in _irq_free_die(cpus) if _irq_ok(c)),
                                     key=lambda c: (c.get("perf", 0), c["cpu"]))]


def irq_recommended(cpus: list, full: list = None):
    """Перше дозволене ядро (не ядро 0, не E-ядро) зі списку cpus; full — усі ядра процесора для запобіжника
    (cpus може бути вже без зайнятих іншими пристроями)."""
    if irq_guard(full if full is not None else cpus):
        return None
    good = _irq_order(cpus)
    return good[0] if good else None


def irq_plan(devs: list, cpus: list, busy=()) -> dict:
    """7.4.1: рекомендовані ядра для всіх пристроїв разом — різні: відеокарта, потім USB-контролер миші, потім
    решта. Пристрій, уже прив'язаний до одного дозволеного ядра, лишається на ньому. busy — ядра, зайняті іншими
    пристроями. -> {id пристрою: cpu | None}"""
    if irq_guard(cpus):
        return {d["id"]: None for d in devs}
    okc = _irq_order(cpus)
    order = sorted(devs, key=lambda d: (d.get("cls") != "Display", not d.get("mouse"), d.get("cls") != "USB"))
    plan, taken = {}, set(busy)
    for d in order:
        cur = d.get("irq") or []
        if len(cur) == 1 and cur[0] in okc and cur[0] not in taken:
            plan[d["id"]] = cur[0]
            taken.add(cur[0])
    taken |= {c for d in devs for c in (d.get("irq") or [])}
    for d in order:
        if d["id"] in plan:
            continue
        free = next((c for c in okc if c not in taken), None)
        plan[d["id"]] = free
        if free is not None:
            taken.add(free)
    return plan


IRQ_SHOOTER_CORES = 6  # 4 ядра шутер займає повністю: окреме ядро під переривання забрало б чверть процесора


def irq_shooter(devs: list, cpus: list) -> dict:
    """7.9: «Переривання для шутерів» — дискретна відеокарта й контролер миші на окремих ядрах, решту не чіпаємо:
    мережу карта розкладає сама (RSS), вбудовану графіку ноутбука веде Windows.
    -> {why: None | few | none, kind: x3d2 | hybrid | plain, plan: [(пристрій, cpu)]}"""
    kind = "x3d2" if any(c.get("cache") for c in cpus) else "hybrid" if any(c["kind"] == "E" for c in cpus) else "plain"
    if irq_guard(cpus) or len(cpus) < IRQ_SHOOTER_CORES:
        return dict(why="few", kind=kind, plan=[])
    pick = [d for d in devs if d.get("cls") == "Display" and not is_integrated(d["name"])]
    pick += [d for d in devs if d.get("mouse")]
    pick = pick[:max(2, len(_irq_order(cpus)) // 2)]  # більше половини продуктивних ядер перериванням не віддаємо
    busy = {c for d in devs if d not in pick for c in (d.get("irq") or [])}
    plan = irq_plan(pick, cpus, busy)
    out = [(d, plan[d["id"]]) for d in pick if plan.get(d["id"]) is not None]
    return dict(why=None if out else "none", kind=kind, plan=out)


def set_irq_many(pairs: list, log) -> dict:
    """[(пристрій, cpu | None)] -> спільний підсумок; кожен — окремий запис журналу (відкочується й поодинці)."""
    res = {"ok": 0, "fail": 0, "partial": 0, "reboot": False}
    for dev, cpu in pairs:
        r = set_irq(dev, cpu, log)
        for k in ("ok", "fail", "partial"):
            res[k] += int(r.get(k) or 0)
        res["reboot"] = res["reboot"] or bool(r.get("reboot"))
    return res


def irq_stale() -> list:
    """7.4.1: прив'язки з журналу, що вказують на логічні процесори, яких зараз немає (у BIOS вимкнули ядра чи SMT).
    -> [id пристрою]"""
    try:
        have = 0
        for _e, m in _cores():
            have |= m
    except (OSError, ValueError, AttributeError):
        return []
    if not have:
        return []
    out = []
    for tid in E.JOURNAL.newest_first():
        if not tid.startswith("irq:"):
            continue
        cpus = irq_state(tid[4:]) or []
        if any(not have >> c & 1 for c in cpus):
            out.append(tid[4:])
    return out


def _hist_pct(hist: list, q: float) -> float:
    """Перцентиль тривалості з гістограми [(кошик, кількість)] — верхня межа кошика (похибка до 10 %)."""
    import latencytest as LT
    total = sum(n for _, n in hist)
    if not total:
        return 0.0
    need, acc = q * total, 0
    for b, n in sorted(hist):
        acc += n
        if acc >= need:
            return LT.FINE_STEP ** (b + 1)
    return LT.FINE_STEP ** (max(b for b, _ in hist) + 1)


def irq_rank(cpus: list, cores: list, seconds: float, lost: int = 0, events: int = 0, avoid=()) -> dict:
    """7.3: вибір ядра для переривань відеокарти за виміром DPC/ISR (ETW, як LatencyMon).
    Для кожного фізичного ядра (обидва потоки SMT разом; E-ядра не пропонуються; DPC/ISR самої відеокарти не
    рахуються — вони переїдуть разом із нею):
      share — середня частка часу ядра в DPC/ISR без подвійного рахунку вкладених, %, і її похибка (2 σ середнього
              за посекундними замірами);
      p99 / p999 — 99 % і 99.9 % викликів не довші за стільки мкс; max — найдовший.
    Найкраще — з найменшою часткою, якщо різниця з наступним більша за похибку; якщо кілька ядер рівні в межах
    похибки — з них те, де найдовші виклики (99.9 %) коротші.
    avoid — логічні процесори, зайняті іншим пристроєм (7.4: відеокарта й миша — на різних ядрах): їхні ядра
    в кінці списку з позначкою taken.
    -> {rank: [...] (вибране першим), confident, tie: [cpu], lost_pct}"""
    cpus = _irq_free_die(cpus)
    avoid = {int(x) for x in avoid or ()}
    by_cpu = {int(c["cpu"]): c for c in cores if isinstance(c, dict) and isinstance(c.get("cpu"), int)}
    out = {"rank": [], "confident": False, "tie": [], "lost_pct": 0.0}
    if not by_cpu or seconds <= 0:
        return out
    out["lost_pct"] = round(100.0 * lost / max(1, lost + events), 3) if lost else 0.0
    rank = []
    for c in cpus:
        if not _irq_ok(c):  # 7.4.1: ні E-ядра, ні ядро 0 — навіть якщо в цьому замірі воно було тихим
            continue
        rows = [by_cpu[i] for i in range(64) if c["mask"] >> i & 1 and i in by_cpu]
        if any(isinstance(r.get("series"), list) for r in rows):
            n = max(len(r.get("series") or []) for r in rows) or 1
            series = [sum(float((r.get("series") or [])[i]) if i < len(r.get("series") or []) else 0.0
                          for r in rows) for i in range(n)]
            busy = sum(float(r.get("busy") or 0) for r in rows)
            mean = busy / n
            sd = (sum((x - mean) ** 2 for x in series) / (n - 1)) ** 0.5 if n > 1 else mean
            err = 2 * sd / n ** 0.5
        else:  # старий формат (без посекундних даних) — лише сума
            mean, err = sum(float(r.get("sum") or 0) for r in rows) / seconds, 0.0
        hist = {}
        for r in rows:
            for b, k in r.get("hist") or []:
                hist[int(b)] = hist.get(int(b), 0) + int(k)
        hp = sorted(hist.items())
        mx = max((float(r.get("max") or 0) for r in rows), default=0.0)
        cap = (lambda v: min(v, mx)) if mx > 0 else (lambda v: v)  # межа кошика не може бути більша за найдовший
        rank.append(dict(cpu=c["cpu"], core=c["core"], kind=c["kind"], taken=any(c["mask"] >> i & 1 for i in avoid),
                         # 7.4: середнє на логічний процесор ядра (два потоки SMT по 80 % — 80 %, а не 160 %)
                         share=round(mean / 1e4 / max(1, bin(c["mask"]).count("1")), 4),
                         err=round(err / 1e4 / max(1, bin(c["mask"]).count("1")), 4), p99=round(cap(_hist_pct(hp, 0.99)), 1),
                         p999=round(cap(_hist_pct(hp, 0.999)), 1), max_us=mx,
                         n=sum(int(r.get("n") or 0) for r in rows), mean_us=mean, err_us=err))
    if not rank:
        return out
    all_taken = all(r["taken"] for r in rank)  # (під час sort список порожній для key — рахуємо заздалегідь)
    rank.sort(key=lambda r: (r["taken"] and not all_taken, r["mean_us"], r["p999"], r["cpu"]))
    best = rank[0]
    tie = [r for r in rank if r["taken"] == best["taken"]
           and r["mean_us"] - best["mean_us"] <= (best["err_us"] ** 2 + r["err_us"] ** 2) ** 0.5]
    if len(tie) > 1:
        pick = min(tie, key=lambda r: (r["p999"], r["max_us"], r["mean_us"], r["cpu"]))
        rank.remove(pick)
        rank.insert(0, pick)
    for r in rank:
        r.pop("mean_us")
        r.pop("err_us")
    # 7.4: єдине незайняте ядро «надійним» не називаємо — порівнювати не було з чим
    free = sum(1 for r in rank if not r["taken"]) if not all_taken else len(rank)
    out.update(rank=rank, confident=len(tie) == 1 and free > 1, tie=[r["cpu"] for r in tie])
    return out


def irq_state(dev_id: str):
    """-> [логічні процесори], до яких прив'язано переривання, або None (вирішує Windows)."""
    if not E.IS_WIN:
        return DEMO_IRQ.get(dev_id)
    key = affinity_key(dev_id)
    pol, ov = E.reg_get(key, "DevicePolicy"), E.reg_get(key, "AssignmentSetOverride")
    if not pol or pol[1] != IRQ_SPECIFIED or not ov:
        return None
    raw = ov[1]
    mask = int.from_bytes(bytes(raw), "little") if isinstance(raw, (bytes, bytearray)) else int(raw or 0)
    return [i for i in range(mask.bit_length()) if mask >> i & 1] or None


def _irq_foreign(dev_id: str) -> bool:
    """Чи стоїть у пристрою будь-яка власна політика переривань (не лише «конкретні процесори»)."""
    if not E.IS_WIN:
        return False
    key = affinity_key(dev_id)
    return bool(E.reg_get(key, "DevicePolicy") or E.reg_get(key, "AssignmentSetOverride"))


def irq_tweak(dev: dict, cpu: int) -> E.Tweak:
    if not 0 <= int(cpu) < 64:
        raise ValueError(cpu)
    key = affinity_key(dev["id"])
    mask = (1 << cpu).to_bytes(8, "little")  # KAFFINITY x64
    t = E.Tweak("irq:" + dev["id"], "msi", [E.R(key, "DevicePolicy", IRQ_SPECIFIED),
                                             E.R(key, "AssignmentSetOverride", mask, "bin")], reboot=True, custom=True)
    t._title = f"IRQ → CPU {cpu}: {dev['name']}"
    return t


def irq_auto_tweak(dev: dict) -> E.Tweak:
    key = affinity_key(dev["id"])
    t = E.Tweak("irq:" + dev["id"], "msi", [E.RD(key, "DevicePolicy"), E.RD(key, "AssignmentSetOverride")],
                reboot=True, custom=True)
    t._title = f"IRQ → Windows: {dev['name']}"
    return t


@E._serial  # відкат старої прив'язки й запис нової — одна зміна
def set_irq(dev: dict, cpu, log) -> dict:
    """Прив'язати переривання пристрою до логічного процесора cpu; None — повернути як було (через журнал)."""
    if cpu is not None:
        cpus = irq_cpus()
        allowed = {c["cpu"] for c in cpus if _irq_ok(c)}
        if irq_guard(cpus) or int(cpu) not in allowed:
            # 7.4.1: ядро 0, E-ядро чи процесор із менш ніж 4 продуктивними ядрами — не прив'язуємо
            from i18n import tr
            log(tr("irq.refused", cpu=cpu))
            return {"ok": 0, "fail": 1}
    tid = "irq:" + dev["id"]
    undone = E.JOURNAL.has(tid)
    if undone:
        E.undo_ids([tid], log)
        if E.JOURNAL.has(tid):  # відкат не вдався — нову прив'язку поверх не пишемо
            return {"ok": 0, "partial": 1}
    DEMO_IRQ.pop(dev["id"], None)
    if cpu is None:
        # 7.4: чужа політика (DevicePolicy 2, 5…) — irq_state показує її як «Авто», але прибрати її теж треба;
        # перезавантаження — лише якщо щось справді змінилося
        if irq_state(dev["id"]) is None and not _irq_foreign(dev["id"]):
            return {"ok": 1, "reboot": undone}
        # прив'язку поставила інша програма — прибираємо теж через журнал, щоб її можна було повернути
        return E.apply_tweaks([irq_auto_tweak(dev)], log, header=False)
    res = E.apply_tweaks([irq_tweak(dev, cpu)], log, header=False)
    if not E.IS_WIN and E.JOURNAL.has(tid):
        DEMO_IRQ[dev["id"]] = [cpu]
    return res


# 7.6: пріоритет переривань пристрою (DevicePriority у тому самому розділі Affinity Policy): 1 — низький, 2 — звичайний,
# 3 — високий; немає значення — вирішує драйвер. Windows враховує його, розподіляючи переривання; виграш не
# гарантовано, тож лише вручну, через журнал, з порадою виміряти «Тестом затримки»
IRQ_PRIOS = (1, 2, 3)
DEMO_PRIO: dict = {}


def irq_prio(dev_id: str):
    if not E.IS_WIN:
        return DEMO_PRIO.get(dev_id)
    v = E.reg_get(affinity_key(dev_id), "DevicePriority")
    try:
        return int(v[1]) if v and int(v[1]) in IRQ_PRIOS else None
    except (TypeError, ValueError):
        return None


def irq_prio_tweak(dev: dict, prio: int) -> E.Tweak:
    if prio not in IRQ_PRIOS:
        raise ValueError(prio)
    t = E.Tweak("irqprio:" + dev["id"], "msi", [E.R(affinity_key(dev["id"]), "DevicePriority", prio)], reboot=True,
                custom=True)
    t._title = f"IRQ priority {prio}: {dev['name']}"
    return t


@E._serial
def set_irq_prio(dev: dict, prio, log) -> dict:
    """prio 1–3 — записати через журнал; None — повернути як було."""
    tid = "irqprio:" + dev["id"]
    undone = E.JOURNAL.has(tid)
    if undone:
        E.undo_ids([tid], log)
        if E.JOURNAL.has(tid):
            return {"ok": 0, "partial": 1}
    DEMO_PRIO.pop(dev["id"], None)
    if prio is None:
        return {"ok": 1, "reboot": undone}
    res = E.apply_tweaks([irq_prio_tweak(dev, int(prio))], log, header=False)
    if not E.IS_WIN and E.JOURNAL.has(tid):
        DEMO_PRIO[dev["id"]] = int(prio)
    return res


# ───────────────────────── батарея ─────────────────────────
BAT_NS = "{http://schemas.microsoft.com/battery/2012}"


def battery_report() -> list:
    """-> [{name, design, full, cycles, wear}] у мВт·год."""
    if not E.IS_WIN:
        return [dict(name="DEMO 5B10W13930", design=57000, full=48450, cycles=312, wear=15.0)] \
            if E.DEMO in ("laptop", "old") else []
    path = os.path.join(tempfile.gettempdir(), "optimax_battery.xml")
    if not _clear_report(path):
        return []
    rc, _ = E.run(["powercfg", "/batteryreport", "/xml", "/output", path], 40, ro=True)
    if rc != 0 or not os.path.exists(path):
        return []
    res = []
    try:
        root = ET.parse(path).getroot()
        for b in root.iter(BAT_NS + "Battery"):
            def val(tag):
                el = b.find(BAT_NS + tag)
                return el.text.strip() if el is not None and el.text else ""
            design, full = int(val("DesignCapacity") or 0), int(val("FullChargeCapacity") or 0)
            wear = max(0.0, 100 * (1 - full / design)) if design else 0.0
            res.append(dict(name=" ".join(x for x in (val("Manufacturer"), val("Id")) if x) or tr("hw.battery"),
                            design=design, full=full, cycles=int(val("CycleCount") or 0), wear=wear))
    except Exception:
        pass
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    return res


def _clear_report(path: str) -> bool:
    """7.1.1: файл звіту з постійним іменем: те, що вже лежить на його місці (чужий файл чи посилання, за яким
    powercfg з правами адміністратора записав би звіт будь-куди), спершу прибираємо — powercfg створить файл сам."""
    try:
        if os.path.lexists(path):
            os.remove(path)
        return True
    except OSError:
        return False


def battery_html_report() -> str:
    path = os.path.join(tempfile.gettempdir(), "optimax_battery.html")
    if not _clear_report(path):
        return ""
    E.run(["powercfg", "/batteryreport", "/output", path], 40, ro=True)
    return path


# ───────────────────────── пам'ять ─────────────────────────
class MEMLIST(ctypes.Structure):
    _fields_ = [("ZeroPageCount", ctypes.c_size_t), ("FreePageCount", ctypes.c_size_t),
                ("ModifiedPageCount", ctypes.c_size_t), ("ModifiedNoWritePageCount", ctypes.c_size_t),
                ("BadPageCount", ctypes.c_size_t), ("PageCountByPriority", ctypes.c_size_t * 8),
                ("RepurposedPagesByPriority", ctypes.c_size_t * 8), ("ModifiedPageCountPageFile", ctypes.c_size_t)]


_demo_tick = [0]


def memory_lists() -> dict:
    """-> {standby_mb, free_mb, total_mb, load}"""
    if not E.IS_WIN:
        _demo_tick[0] += 1
        return dict(standby_mb=2600 + 40 * (_demo_tick[0] % 10), free_mb=900, total_mb=32768, load=42)
    st = E.mem_status()
    res = dict(standby_mb=0, free_mb=st.ullAvailPhys // 2**20, total_mb=st.ullTotalPhys // 2**20, load=st.dwMemoryLoad)
    try:
        E.enable_privilege("SeProfileSingleProcessPrivilege")
        ml = MEMLIST()
        nt = ctypes.windll.ntdll
        if nt.NtQuerySystemInformation(80, ctypes.byref(ml), ctypes.sizeof(ml), None) == 0:
            page = 4096
            res["standby_mb"] = sum(ml.PageCountByPriority) * page // 2**20
            res["free_mb"] = (ml.ZeroPageCount + ml.FreePageCount) * page // 2**20
    except Exception:
        pass
    return res


# ───────────────────────── живі показники ─────────────────────────
class FILETIME(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_ulong), ("hi", ctypes.c_ulong)]


_last_cpu: list = [None]


def sys_stats() -> dict:
    d = {"cpu": 0.0, "ram": 0.0, "ram_total": 0.0, "disk_free": 0.0, "disk_total": 0.0}
    if not E.IS_WIN:  # демо: показники трохи «живуть», щоб графіки на головній рухалися
        import math
        import random
        t = time.time()
        d.update(cpu=max(0.02, 0.18 + 0.08 * math.sin(t / 3.1) + random.uniform(-0.04, 0.04)),
                 ram=0.42 + 0.012 * math.sin(t / 7), ram_total=32.0)
    else:
        try:
            s = E.mem_status()
            d["ram"], d["ram_total"] = s.dwMemoryLoad / 100, s.ullTotalPhys / 2**30
            idle, kern, user = FILETIME(), FILETIME(), FILETIME()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
            ft = lambda f: (f.hi << 32) | f.lo  # noqa: E731
            i, t = ft(idle), ft(kern) + ft(user)
            if _last_cpu[0]:
                di, dt = i - _last_cpu[0][0], t - _last_cpu[0][1]
                if dt > 0:
                    d["cpu"] = max(0.0, min(1.0, 1 - di / dt))
            _last_cpu[0] = (i, t)
        except Exception:
            pass
    try:
        u = shutil.disk_usage((os.environ.get("SystemDrive", "C:") + "\\") if E.IS_WIN else "/")
        d["disk_free"], d["disk_total"] = u.free / 2**30, u.total / 2**30
    except Exception:
        pass
    return d


_NV_CACHE = {}
_NV_LOCK = threading.Lock()


_AMD_CACHE = {}  # назва -> AdlxMonitor (7.4)
_AMD_NEXT = {}  # назва -> коли пробувати ADLX знову (драйвера AMD немає чи карта не відповіла)
AMD_RETRY = 300.0


def amd_gpu(name: str = "") -> dict:
    """7.4: показники відеокарти AMD через ADLX (лише читання): temp, hotspot, util, clock, power, rpm — що драйвер
    дав. Сеанс тримається відкритим; не прочиталось — закриваємо й пробуємо знову через AMD_RETRY с, а не на
    кожному такті (на ПК без AMD — один спокійний промах раз на 5 хв)."""
    if not E.IS_WIN:
        return {}
    import gputune as GT
    with _NV_LOCK:
        mon = _AMD_CACHE.get(name)
        if mon is None:
            if time.monotonic() < _AMD_NEXT.get(name, 0.0):
                return {}
            mon = GT.AdlxMonitor(name)
            if not mon.ok:
                mon.close()
                _AMD_NEXT[name] = time.monotonic() + AMD_RETRY
                return {}
            _AMD_CACHE[name] = mon
        d = mon.read()
        if d.get("temp") is None:
            _AMD_CACHE.pop(name, None)
            mon.close()
            _AMD_NEXT[name] = time.monotonic() + AMD_RETRY
        return d


def gpu_temp(name: str = ""):
    """Температура відеокарти, °C, або None: NVIDIA — через NVML, AMD — через ADLX (7.4; раніше Radeon лишалися
    з «Датчик недоступний»). Без назви — карта з найбільшою пам'яттю (ігрова,
    а не GT 710 для картинки, яка стоїть першою на шині).
    7.1.1: сеанс NVML відкривається один раз і лишається відкритим (раніше — завантаження nvml.dll, ініціалізація,
    перелік карт і завершення кожні 3 с з monitor.lag_diagnosis). Не прочиталось — сеанс закриваємо, наступного
    разу відкриваємо заново (драйвер могли перевстановити)."""
    if not E.IS_WIN:
        return 54 if E.DEMO in ("gaming", "laptop", "xeon") else None
    temp = None
    try:
        import gpubench as GB
        with _NV_LOCK:
            nv = _NV_CACHE.get(name)
            if nv is None:
                nv = GB.Nvml(name)
                if nv.ok:
                    _NV_CACHE[name] = nv
                else:
                    nv = None
            if nv is not None:
                temp = nv.read().get("temp")
                if temp is None:
                    _NV_CACHE.pop(name, None)
                    nv.close()
    except Exception:
        temp = None
    if temp is not None:
        return temp
    if name and not any(x in name.lower() for x in ("amd", "radeon", "ati ")):
        # 7.4: просили NVIDIA / Intel, а NVML не відповів — не підставляємо температуру вбудованої AMD (ADLX без
        # збігу назви бере карту з найбільшою пам'яттю)
        return None
    try:
        t = amd_gpu(name).get("temp")
    except Exception:  # noqa: BLE001 — датчик необов'язковий: краще «—», ніж збій такту
        return None
    return t if isinstance(t, (int, float)) and 0 < t < 130 else None


# ───────────────────────── заміри «до/після» ─────────────────────────
METRICS_SCRIPT = r"""
$b=$null; $bt=$null
try {
  $e=Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Diagnostics-Performance/Operational';Id=100} -MaxEvents 1 -ErrorAction Stop
  $x=[xml]$e.ToXml(); $b=[int](($x.Event.EventData.Data | Where-Object {$_.Name -eq 'BootTime'}).'#text'); $bt=$e.TimeCreated.ToString('o')
} catch {}
$s=(Get-Service | Where-Object {$_.Status -eq 'Running'}).Count
@{boot=$b; boot_at=$bt; services=$s} | ConvertTo-Json -Compress
"""


BOOT_SCRIPT = r"""
$b=$null; $t=$null
try {
  $e=Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Diagnostics-Performance/Operational';Id=100} -MaxEvents 1 -ErrorAction Stop
  $x=[xml]$e.ToXml(); $b=[int](($x.Event.EventData.Data | Where-Object {$_.Name -eq 'BootTime'}).'#text')
  $t=([DateTimeOffset]$e.TimeCreated).ToUnixTimeSeconds()
} catch {}
@{boot=$b; at=$t} | ConvertTo-Json -Compress
"""
_BOOT_TRY = 600  # с: Windows записує час завантаження через кілька хвилин після входу — доти пробуємо не частіше
_BOOT_KEEP = 24 * 3600  # «Швидкий запуск» — нове завантаження без перезавантаження ядра: раз на добу питаємо знову


def _boot_ms():
    """7.9: час завантаження Windows не змінюється до наступного перезавантаження — PowerShell (журнал подій) лише
    раз на завантаження, далі з кешу в захищеній папці. Раніше кожне «Оновити аналіз» запускало PowerShell, і
    процесор на мить підскакував до 20–25 %."""
    import json
    boot = _boot_minute()
    path = os.path.join(E.admin_dir("state"), "bootms.json")
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = None
    if isinstance(d, dict) and d.get("boot") == boot:
        ms, tried = d.get("ms"), d.get("tried")
        if isinstance(tried, (int, float)) and 0 <= time.time() - tried < (_BOOT_KEEP if d.get("own") else _BOOT_TRY):
            return ms if isinstance(ms, int) and not isinstance(ms, bool) and ms > 0 else None
    data = E.ps_json(BOOT_SCRIPT, 60) or {}
    ms, at = data.get("boot"), data.get("at")
    ms = ms if isinstance(ms, int) and not isinstance(ms, bool) and ms > 0 else None
    # 7.9 (аудит): перші хвилини після входу найновіша подія — ще від попереднього завантаження. Її час запам'ятовувався
    # до наступного перезавантаження, і «після» показувало завантаження до змін. Доки свіжої події немає (але не
    # довше години — Windows пише її не завжди), питаємо знову
    own = bool(ms) and (isinstance(at, int) and at >= boot * 60 or time.time() - boot * 60 > 3600)
    try:
        E._write_atomic(path, {"boot": boot, "ms": ms, "own": own, "tried": int(time.time())}, durable=False)
    except Exception:  # noqa: BLE001 — кеш лише економить запуск PowerShell
        pass
    return ms


def running_services():
    """7.9: кількість запущених служб Windows (як Get-Service, без драйверів) — напряму через диспетчер служб,
    без процесу PowerShell. None — не вдалося прочитати."""
    if not E.IS_WIN:
        return None
    import ctypes
    from ctypes import wintypes as W
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    adv.OpenSCManagerW.restype = W.HANDLE
    adv.OpenSCManagerW.argtypes = [W.LPCWSTR, W.LPCWSTR, W.DWORD]
    adv.EnumServicesStatusExW.restype = W.BOOL
    adv.EnumServicesStatusExW.argtypes = [W.HANDLE, ctypes.c_int, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD,
                                          ctypes.POINTER(W.DWORD), ctypes.POINTER(W.DWORD),
                                          ctypes.POINTER(W.DWORD), W.LPCWSTR]
    adv.CloseServiceHandle.argtypes = [W.HANDLE]
    h = adv.OpenSCManagerW(None, None, 0x0004)  # SC_MANAGER_ENUMERATE_SERVICE
    if not h:
        return None
    try:
        total, resume = 0, W.DWORD(0)
        size = 64 * 1024
        for _ in range(64):
            buf = ctypes.create_string_buffer(size)
            need, got = W.DWORD(0), W.DWORD(0)
            ok = adv.EnumServicesStatusExW(h, 0, 0x30, 0x1, buf, size, ctypes.byref(need), ctypes.byref(got),
                                           ctypes.byref(resume), None)  # SC_ENUM_PROCESS_INFO, SERVICE_WIN32, ACTIVE
            total += got.value
            if ok:
                return total
            if ctypes.get_last_error() != 234:  # ERROR_MORE_DATA — читаємо далі з resume
                return None
            size = max(size, need.value + 1024)
        return None
    finally:
        adv.CloseServiceHandle(h)


def collect_metrics(startup_enabled: int = None) -> dict:
    if not E.IS_WIN:
        n = E.JOURNAL.count()
        return dict(boot_ms=max(9000, 21000 - 300 * n), processes=max(110, 190 - 2 * n), services=max(70, 112 - n),
                    ram_used_gb=max(2.4, 4.6 - 0.04 * n), startup=startup_enabled if startup_enabled is not None else 9,
                    disk_free_gb=30.0, ts=int(time.time()))
    boot = _boot_ms()
    services = running_services()
    data = {"boot": boot, "services": services}
    if services is None:  # диспетчер служб не відповів — як раніше, через PowerShell
        data = dict(E.ps_json(METRICS_SCRIPT, 60) or {}, **({"boot": boot} if boot else {}))
    st = E.mem_status()
    try:
        u = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        free = u.free / 2**30
    except Exception:
        free = 0.0
    return dict(boot_ms=data.get("boot"), processes=len(E.processes()), services=data.get("services"),
                ram_used_gb=(st.ullTotalPhys - st.ullAvailPhys) / 2**30, startup=startup_enabled,
                disk_free_gb=free, ts=int(time.time()))
