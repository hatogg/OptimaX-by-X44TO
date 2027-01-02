"""
OptimaX — підключені миші: назва, виробник, поточні DPI й частота опитування. 7.4.

Як визначаємо (лише читання, у миші нічого не змінюється):
• Усі HID-пристрої Windows (SetupAPI) → колекції з UsagePage 0x01 / Usage 0x02 — це миші. Назва — рядок продукту
  з самого пристрою (HidD_GetProductString), виробник — за кодом VID, інакше рядок виробника.
• Миші Logitech говорять протоколом HID++ 2.0 (публічний протокол Logitech; ту саму розмітку описують Solaar
  і libratbag) через окрему службову колекцію (UsagePage 0xFF00 / 0xFF43). Ми надсилаємо лише запити «прочитати»:
  IRoot.getFeature, DeviceName (0x0005), AdjustableDPI.getSensorDpi (0x2201), ReportRate.getReportRate (0x8060).
  Відповідь з помилкою чи тиша — поле лишається порожнім, а не вигаданим.
• Миші ATK / VXE (VID 0x373B) — їхній протокол пам'яті (EEPROM), перенесений з OpenMouse: mouse_atk.py.
• Миші Razer (VID 0x1532) — 90-байтові звіти функції, теж з OpenMouse: mouse_razer.py.
• Миші ASUS ROG / TUF (VID 0x0B05), також через приймач ROG Omni, — з OpenMouse: mouse_asus.py.
• 7.9: миші Rapoo VT9 Pro і VT2 — mouse_rapoo.py; Hator Pulsar та інші на платформі SinoWealth 258A:002E / 002F —
  mouse_sino.py (протоколи з OpenMouse, лише читання).
• Марка — за кодом виробника; якщо це код чипа, спільний для десятків марок (SinoWealth, Compx…), — за назвою
  пристрою, а як і там її немає, так і кажемо. Помилку людина виправляє сама (hid_fix у налаштуваннях).
• Інші миші: DPI пристрій без фірмового протоколу не повідомляє — «—»; частоту можна виміряти тестом Raw Input
  (розділ «Частота опитування»), і тоді вона показується як «виміряно».
Зміна DPI й частоти (7.4) — лише через журнал відкату (change_tweak → E.apply_tweaks): спершу знімок того, що є
(режим профілю, DPI, частота), потім зміна. Миша з профілем у собі (onboard) переводиться в режим «від програми»
(host) — збережений у ній профіль не переписується, і «повернути» просто вмикає його назад.
"""
from __future__ import annotations

import ctypes
import re
import threading
import time

import engine as E
import mouse_asus as AS
import mouse_atk as ATK
import mouse_rapoo as RP
import mouse_razer as RZ
import mouse_sino as SW
import mousetools as MT

# коди виробників USB (VID), у яких ми певні; решта — рядок виробника з самого пристрою
VENDORS = {0x046D: "Logitech", 0x1532: "Razer", 0x1038: "SteelSeries", 0x1B1C: "Corsair", 0x0951: "HyperX",
           0x03F0: "HP", 0x045E: "Microsoft", 0x413C: "Dell", 0x17EF: "Lenovo", 0x0B05: "ASUS", 0x1E7D: "ROCCAT",
           0x2516: "Cooler Master", 0x0458: "Genius", 0x24AE: "Rapoo", 0x046A: "Cherry", 0x05AC: "Apple",
           0x09DA: "A4Tech", 0x12D1: "Huawei", 0x145F: "Trust", 0x1462: "MSI", 0x2717: "Xiaomi", 0x260D: "Dareu",
           0x264A: "Thermaltake", 0x2DC8: "8BitDo", 0x3057: "VAXEE", 0x31E3: "Wooting", 0x3367: "Endgame Gear",
           0x33E4: "G-Wolves", 0x3434: "Keychron", 0x361D: "Finalmouse", 0x3662: "Pwnage", 0x36A7: "WLMouse",
           0x3710: "Pulsar", 0x3794: "Glorious", 0x37B0: "Lamzu", 0x3837: "MCHOSE"}
# 7.9: коди виробників ЧИПІВ — під ними продають миші й клавіатури десятки марок (Hator, Redragon, AULA…)
CHIPS = {0x258A: "SinoWealth", 0x093A: "PixArt", 0x3554: "Compx", 0x25A7: "Compx", 0x248A: "Telink", 0x1915: "Nordic",
         0x04D9: "Holtek", 0x30FA: "Instant", 0x0C45: "Sonix", 0x320F: "Evision", 0x3151: "YiChip", 0x0BDA: "Realtek"}
BRANDS = ("Hator", "Rapoo", "Redragon", "A4Tech", "Bloody", "Logitech", "Razer", "SteelSeries", "HyperX", "Corsair",
          "Zowie", "Glorious", "Pulsar", "Lamzu", "Ajazz", "Attack Shark", "Dareu", "Keychron", "Akko", "AULA",
          "Royal Kludge", "Fantech", "Trust", "Defender", "SVEN", "Gembird", "Genius", "2E Gaming", "Modecom", "MSI",
          "Cougar", "Cherry", "Finalmouse", "VGN", "VXE", "MCHOSE", "Machenike", "Motospeed", "Canyon", "Marvo",
          "Havit", "Dark Project", "Varmilo", "Ducky", "NuPhy", "Epomaker", "Wooting", "Cosmic Byte", "Leobog",
          "Xiaomi", "Microsoft", "Lenovo", "ASUS")
_BRAND_RE = re.compile(r"\b(" + "|".join(map(re.escape, BRANDS)) + r")\b", re.I)
_BRAND = {b.lower(): b for b in BRANDS}
_WORDS = ("pulsar", "cherry", "trust", "defender", "genius", "canyon", "cougar")  # і назви моделей чи перемикачів
# рядок «виробник», що нічого не каже про марку
_NO_MAKER = re.compile(r"sino.?wealth|pixart|compx|telink|nordic|holtek|instant|sonix|evision|yichip|realtek|areson|"
                       r"\b(usb|hid|generic|wireless|gaming|receiver|device|mouse|keyboard|2\.4g?)\b", re.I)
LOGITECH = 0x046D
HIDPP_PAGES = (0xFF00, 0xFF43)
REPORT_SHORT, REPORT_LONG = 0x10, 0x11
LONG_LEN = 20
SW_ID = 0x0A  # «хто питає» в HID++: відповідь із тим самим номером — наша
WIRED = 0xFF  # індекс пристрою, підключеного кабелем; через приймач — 1…6
F_ROOT, F_NAME, F_DPI, F_RATE, F_ONBOARD = 0x0000, 0x0005, 0x2201, 0x8060, 0x8100
F_BATTERY, F_BATTERY_OLD = 0x1004, 0x1000  # 7.10: UnifiedBattery і давніший BatteryUnifiedLevelStatus
LOW_BATTERY = 15  # %
ONBOARD, HOST = 1, 2  # OnboardProfiles: профіль із пам'яті миші / налаштування від програми
DPI_MIN, DPI_MAX = 50, 64000
TIMEOUT = 0.25  # с на одну відповідь HID++
MAX_NAME = 64
POINTER_TYPES = (3, 4, 5)  # HID++ DeviceName.getDeviceType: миша, тачпад, трекбол
KEYBOARD_TYPES = (0, 2)  # клавіатура, цифровий блок
KEYBOARD_NAME = re.compile(r"keyboard|keypad|клавіат|клавиат|\bkb\b", re.I)
# 7.5.2: приймачі, що першим інтерфейсом показують клавіатуру, хоча за ними миша (VXE R1 SE+ — Compx 3554:f58f,
# «Wireless mouse-1k dongle»). ATK / VXE (VID 0x373B) роблять лише миші й їхні приймачі.
MOUSE_NAME = re.compile(r"mouse|миша|мышь", re.I)
RECEIVER_MICE = {(0x3554, 0xF58F): "VXE"}
# 7.9: назва, з якої не видно, що це: порожня або «2.4G Wireless Receiver» — такі приймачі однакові в мишей і клавіатур
VAGUE_NAME = re.compile(r"^$|receiver|dongle|2\.4\s?g|^usb (composite |hid |input )?device$|^wireless device$", re.I)


class HidppError(Exception):
    pass


# 7.4: миші, які OptimaX читає й налаштовує сама; 7.9: rapoo і sino — лише читає
PROTOCOLS = ("hidpp", "atk", "razer", "asus", "rapoo", "sino")


# ───────────────────────── HID++ 2.0 (поверх будь-якого транспорту) ─────────────────────────
class Hidpp:
    """Запити HID++ 2.0 «прочитати». transport: write(bytes) і read(timeout) -> bytes | None."""

    def __init__(self, transport, index: int = WIRED):
        self.t = transport
        self.index = index
        self.features: dict = {}

    def call(self, feat_idx: int, fn: int, params: bytes = b"") -> bytes:
        req = bytes([REPORT_LONG, self.index, feat_idx, (fn << 4) | SW_ID]) + params
        self.t.write(req.ljust(LONG_LEN, b"\x00")[:LONG_LEN])
        end = time.monotonic() + TIMEOUT
        while True:
            left = end - time.monotonic()
            if left <= 0:
                raise HidppError("timeout")
            r = self.t.read(left)
            if not r or len(r) < 4 or r[0] not in (REPORT_SHORT, REPORT_LONG) or r[1] != self.index:
                continue  # чужі звіти й сповіщення
            if r[2] == 0xFF and len(r) >= 6 and r[3] == feat_idx and r[4] == req[3]:
                raise HidppError(f"error {r[5]}")  # HID++ 2.0: помилка функції
            if r[2] == 0x8F and len(r) >= 6 and r[3] == feat_idx:
                raise HidppError(f"hid++1 error {r[5]}")  # пристрій говорить лише HID++ 1.0 (або індекс порожній)
            if r[2] == feat_idx and r[3] == req[3]:
                return bytes(r[4:])

    def feature(self, fid: int) -> int:
        """Індекс функції в цьому пристрої (0 — немає)."""
        if fid not in self.features:
            r = self.call(0, 0, bytes([fid >> 8, fid & 0xFF]))
            self.features[fid] = r[0] if r else 0
        return self.features[fid]

    def name(self) -> str:
        idx = self.feature(F_NAME)
        if not idx:
            return ""
        n = min(self.call(idx, 0)[0], MAX_NAME)
        out = b""
        while len(out) < n:
            chunk = self.call(idx, 1, bytes([len(out)]))
            if not chunk:
                break
            out += chunk[:n - len(out)]
        return out.split(b"\x00", 1)[0].decode("utf-8", "replace").strip()

    def device_type(self):
        """DeviceName.getDeviceType: 0 клавіатура, 3 миша, 4 тачпад, 5 трекбол, … (None — не повідомляє)."""
        idx = self.feature(F_NAME)
        return self.call(idx, 2)[0] if idx else None

    def dpi(self):
        idx = self.feature(F_DPI)
        if not idx:
            return None
        r = self.call(idx, 2, b"\x00")  # getSensorDpi(сенсор 0) -> [сенсор, dpi hi, dpi lo, типове hi, lo]
        v = (r[1] << 8) | r[2] if len(r) >= 3 else 0
        return v if 50 <= v <= 64000 else None

    def rate_hz(self):
        ms = self.rate_ms()
        return 1000 // ms if ms else None

    def rate_ms(self):
        idx = self.feature(F_RATE)
        if not idx:
            return None
        ms = self.call(idx, 1)[0]  # getReportRate -> мс між звітами
        return ms if 1 <= ms <= 8 else None

    def battery(self):
        """Заряд, %. None — миша дротова, не повідомляє або каже 0 (відповідь тих, що знають лише «мало / досить»)."""
        for fid, fn in ((F_BATTERY, 1), (F_BATTERY_OLD, 0)):  # getStatus / getBatteryLevelStatus -> [%, …]
            idx = self.feature(fid)
            if idx:
                v = self.call(idx, fn)[0]
                return v if 1 <= v <= 100 else None
        return None

    # ── 7.4: що можна поставити й запис ──
    def dpi_list(self) -> list:
        """getSensorDpiList: значення або діапазони «від, 0xE000|крок, до». -> [(від, до, крок)]."""
        idx = self.feature(F_DPI)
        if not idx:
            return []
        r = self.call(idx, 1, b"\x00")[1:]
        vals = [(r[i] << 8) | r[i + 1] for i in range(0, len(r) - 1, 2)]
        out, prev, i = [], None, 0
        while i < len(vals) and vals[i]:
            v = vals[i]
            if v >> 13 == 0b111 and prev is not None and i + 1 < len(vals) and vals[i + 1]:
                step, hi = v & 0x1FFF, vals[i + 1]
                out[-1] = (prev, hi, max(step, 1))
                prev, i = hi, i + 2
                continue
            out.append((v, v, 1))
            prev, i = v, i + 1
        return [x for x in out if DPI_MIN <= x[0] <= x[1] <= DPI_MAX]

    def rates_ms(self) -> list:
        """getReportRateList: біт n — підтримується (n+1) мс."""
        idx = self.feature(F_RATE)
        if not idx:
            return []
        mask = self.call(idx, 0)[0]
        return [n + 1 for n in range(8) if mask >> n & 1]

    def mode(self):
        idx = self.feature(F_ONBOARD)
        if not idx:
            return None
        m = self.call(idx, 2)[0]  # getOnboardMode
        return m if m in (ONBOARD, HOST) else None

    def set_mode(self, m: int) -> None:
        idx = self.feature(F_ONBOARD)
        if idx:
            self.call(idx, 1, bytes([m]))  # setOnboardMode

    def set_dpi(self, v: int) -> None:
        idx = self.feature(F_DPI)
        if not idx:
            raise HidppError("no AdjustableDPI")
        self.call(idx, 3, bytes([0, v >> 8, v & 0xFF]))  # setSensorDpi(сенсор 0)

    def set_rate_ms(self, ms: int) -> None:
        idx = self.feature(F_RATE)
        if not idx:
            raise HidppError("no ReportRate")
        self.call(idx, 2, bytes([ms]))  # setReportRate


def read_hidpp(transport, indexes=(WIRED, 1, 2, 3, 4, 5, 6)) -> dict:
    """Пристрій, що відповів назвою: {"name", "dpi", "hz"}; поля, яких пристрій не дав, — None. Нічого — {}.
    7.5.1: на одному приймачі Unifying/Bolt бувають і клавіатура, і миша (комплекти MK) — беремо мишу, де б вона не
    стояла; інакше — перший пристрій, що відповів (раніше клавіатура в слоті 1 ховала мишу в слоті 2)."""
    first = {}
    for index in indexes:
        h = Hidpp(transport, index)
        try:
            name = h.name()
        except HidppError:
            continue
        if not name:
            continue
        out = {"name": name, "dpi": None, "hz": None, "index": index, "type": None, "mode": None, "dpis": [],
               "rates": [], "battery": None}
        for key, fn in (("type", h.device_type), ("dpi", h.dpi), ("hz", h.rate_hz), ("mode", h.mode),
                        ("battery", h.battery),
                        ("dpis", h.dpi_list), ("rates", lambda: sorted(1000 // m for m in h.rates_ms()))):
            try:
                out[key] = fn()
            except (HidppError, IndexError):
                pass
        if out["type"] in POINTER_TYPES or index == WIRED:
            return out
        first = first or out
    return first


# ───────────────────────── Windows HID ─────────────────────────
GUID_HID = "{4D1E55B2-F16F-11CF-88CB-001111000030}"


def _win():
    from ctypes import wintypes as W

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", W.DWORD), ("Data2", W.WORD), ("Data3", W.WORD), ("Data4", ctypes.c_ubyte * 8)]

    class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("InterfaceClassGuid", GUID), ("Flags", W.DWORD),
                    ("Reserved", ctypes.c_size_t)]

    class HIDD_ATTRIBUTES(ctypes.Structure):
        _fields_ = [("Size", W.ULONG), ("VendorID", W.USHORT), ("ProductID", W.USHORT), ("VersionNumber", W.USHORT)]

    class HIDP_CAPS(ctypes.Structure):
        _fields_ = [("Usage", W.USHORT), ("UsagePage", W.USHORT), ("InputReportByteLength", W.USHORT),
                    ("OutputReportByteLength", W.USHORT), ("FeatureReportByteLength", W.USHORT),
                    ("Reserved", W.USHORT * 17), ("Counts", W.USHORT * 10)]

    class OVERLAPPED(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t), ("Offset", W.DWORD),
                    ("OffsetHigh", W.DWORD), ("hEvent", W.HANDLE)]

    sa = ctypes.WinDLL("setupapi", use_last_error=True)
    hid = ctypes.WinDLL("hid", use_last_error=True)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    sa.SetupDiGetClassDevsW.restype = W.HANDLE
    sa.SetupDiGetClassDevsW.argtypes = [ctypes.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD]
    sa.SetupDiEnumDeviceInterfaces.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.POINTER(GUID), W.DWORD,
                                               ctypes.POINTER(SP_DEVICE_INTERFACE_DATA)]
    sa.SetupDiGetDeviceInterfaceDetailW.argtypes = [W.HANDLE, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA), ctypes.c_void_p,
                                                    W.DWORD, ctypes.POINTER(W.DWORD), ctypes.c_void_p]
    sa.SetupDiDestroyDeviceInfoList.argtypes = [W.HANDLE]
    k.CreateFileW.restype = W.HANDLE
    k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    k.CloseHandle.argtypes = [W.HANDLE]
    k.CreateEventW.restype = W.HANDLE
    k.CreateEventW.argtypes = [ctypes.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
    k.WriteFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.POINTER(OVERLAPPED)]
    k.ReadFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.POINTER(OVERLAPPED)]
    k.GetOverlappedResult.argtypes = [W.HANDLE, ctypes.POINTER(OVERLAPPED), ctypes.POINTER(W.DWORD), W.BOOL]
    k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    k.CancelIo.argtypes = [W.HANDLE]
    k.ResetEvent.argtypes = [W.HANDLE]
    hid.HidD_GetAttributes.argtypes = [W.HANDLE, ctypes.POINTER(HIDD_ATTRIBUTES)]
    hid.HidD_GetProductString.argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]
    hid.HidD_GetManufacturerString.argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]
    hid.HidD_GetPreparsedData.argtypes = [W.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
    hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
    hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDP_CAPS)]
    hid.HidD_SetFeature.argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]
    hid.HidD_GetFeature.argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]
    hid.HidD_GetInputReport.argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]
    g = GUID()
    ctypes.oledll.ole32.CLSIDFromString(GUID_HID, ctypes.byref(g))
    return dict(W=W, GUID=GUID, IFD=SP_DEVICE_INTERFACE_DATA, ATTR=HIDD_ATTRIBUTES, CAPS=HIDP_CAPS, OV=OVERLAPPED,
                sa=sa, hid=hid, k=k, guid=g)


class _PropKey(ctypes.Structure):
    _fields_ = [("guid", ctypes.c_ubyte * 16), ("pid", ctypes.c_ulong)]


def _propkey(guid: str, pid: int):
    import uuid
    return _PropKey((ctypes.c_ubyte * 16)(*uuid.UUID(guid).bytes_le), pid)


DEVPKEY_INSTANCE = ("78c34fc8-104a-4aca-9ea4-524d52996e57", 256)
DEVPKEY_CONTAINER = ("8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c", 2)
DEVPKEY_NAME = ("b725f130-47ef-101a-a5f1-02608c9eebac", 10)
# «контейнер» самого комп'ютера (вбудовані пристрої, роз'єми без права виймання) — пристроїв не розрізняє
PC_CONTAINER = "00000000-0000-0000-ffff-ffffffffffff"


def _node(path: str) -> tuple:
    """7.9: (контейнер, назва Bluetooth-пристрою) за шляхом HID-колекції. Контейнер — ідентифікатор фізичного пристрою у
    Windows: у всіх інтерфейсів миші він один, а в двох однакових приймачів — різний. Не дізналися — порожні рядки."""
    import uuid
    cm = ctypes.WinDLL("cfgmgr32")

    def prop(fn, target, key) -> bytes:
        kind, n = ctypes.c_ulong(0), ctypes.c_ulong(1024)
        buf = ctypes.create_string_buffer(n.value)
        rc = fn(target, ctypes.byref(_propkey(*key)), ctypes.byref(kind), buf, ctypes.byref(n), 0)
        return buf.raw[:n.value] if rc == 0 else b""

    def text(raw: bytes) -> str:
        return raw.decode("utf-16-le", "replace").split("\x00", 1)[0].strip()
    inst = text(prop(cm.CM_Get_Device_Interface_PropertyW, ctypes.c_wchar_p(path), DEVPKEY_INSTANCE))
    node = ctypes.c_ulong(0)
    if not inst or cm.CM_Locate_DevNodeW(ctypes.byref(node), ctypes.c_wchar_p(inst), 0) != 0:
        return "", ""
    raw = prop(cm.CM_Get_DevNode_PropertyW, node, DEVPKEY_CONTAINER)
    cont = str(uuid.UUID(bytes_le=raw)) if len(raw) == 16 else ""
    name = ""
    if is_bluetooth(path):  # сам HID-рівень Bluetooth назви часто не має — вона у пристрою кількома рівнями вище
        for _ in range(4):
            up = ctypes.c_ulong(0)
            if cm.CM_Get_Parent(ctypes.byref(up), node, 0) != 0:
                break
            node = up
            if re.match(r"BTH(LE|ENUM)\\DEV_", text(prop(cm.CM_Get_DevNode_PropertyW, node, DEVPKEY_INSTANCE)), re.I):
                name = text(prop(cm.CM_Get_DevNode_PropertyW, node, DEVPKEY_NAME))
                break
    return "" if cont in (PC_CONTAINER, str(uuid.UUID(int=0))) else cont, name


def is_bluetooth(path: str) -> bool:
    """Служба HID у шляху: 1812 — Bluetooth LE, 1124 — звичайний Bluetooth."""
    return re.search(r"\{0000(1812|1124)-0000-1000-8000-00805f9b34fb\}", path, re.I) is not None


INVALID = ctypes.c_void_p(-1).value
GENERIC_RW = 0x80000000 | 0x40000000
SHARE_RW = 0x1 | 0x2
OPEN_EXISTING = 3
FILE_FLAG_OVERLAPPED = 0x40000000
ERROR_IO_PENDING = 997
WAIT_OBJECT_0 = 0


def _paths(api) -> list:
    sa, W = api["sa"], api["W"]
    info = sa.SetupDiGetClassDevsW(ctypes.byref(api["guid"]), None, None, 0x2 | 0x10)  # PRESENT | DEVICEINTERFACE
    if not info or info == INVALID:
        return []
    out = []
    try:
        i = 0
        while True:
            d = api["IFD"]()
            d.cbSize = ctypes.sizeof(d)
            if not sa.SetupDiEnumDeviceInterfaces(info, None, ctypes.byref(api["guid"]), i, ctypes.byref(d)):
                break
            i += 1
            need = W.DWORD(0)
            sa.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(d), None, 0, ctypes.byref(need), None)
            if not need.value:
                continue
            buf = ctypes.create_string_buffer(need.value)
            ctypes.c_uint32.from_buffer(buf).value = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6  # cbSize
            if sa.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(d), buf, need.value, None, None):
                out.append(ctypes.wstring_at(ctypes.addressof(buf) + 4))
            if i > 512:
                break
    finally:
        sa.SetupDiDestroyDeviceInfoList(info)
    return out


def _open(api, path: str, access: int = 0, overlapped: bool = False):
    h = api["k"].CreateFileW(path, access, SHARE_RW, None, OPEN_EXISTING, FILE_FLAG_OVERLAPPED if overlapped else 0,
                             None)
    return None if not h or h == INVALID else h


def _in_len(api, h) -> int:
    """InputReportByteLength колекції (0 — не вдалося прочитати)."""
    caps = api["CAPS"]()
    pp = ctypes.c_void_p()
    if not api["hid"].HidD_GetPreparsedData(h, ctypes.byref(pp)):
        return 0
    try:
        api["hid"].HidP_GetCaps(pp, ctypes.byref(caps))
    finally:
        api["hid"].HidD_FreePreparsedData(pp)
    return int(caps.InputReportByteLength or 0)


def _info(api, h) -> dict:
    hid = api["hid"]
    a = api["ATTR"]()
    a.Size = ctypes.sizeof(a)
    if not hid.HidD_GetAttributes(h, ctypes.byref(a)):
        return {}
    caps = api["CAPS"]()
    pp = ctypes.c_void_p()
    if hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
        try:
            hid.HidP_GetCaps(pp, ctypes.byref(caps))
        finally:
            hid.HidD_FreePreparsedData(pp)

    def s(fn) -> str:
        buf = ctypes.create_unicode_buffer(128)
        return buf.value.strip() if fn(h, buf, ctypes.sizeof(buf)) else ""
    return dict(vid=a.VendorID, pid=a.ProductID, page=caps.UsagePage, usage=caps.Usage,
                in_len=caps.InputReportByteLength, out_len=caps.OutputReportByteLength, feat_len=caps.FeatureReportByteLength,
                product=s(hid.HidD_GetProductString),
                maker=s(hid.HidD_GetManufacturerString))


class WinTransport:
    """Службова колекція HID++ на Windows: запис і читання з тайм-аутом (overlapped I/O)."""

    def __init__(self, api, h):
        self.api, self.h = api, h
        self.ev = api["k"].CreateEventW(None, True, False, None)
        # 7.4: буфер читання — не менший за InputReportByteLength колекції: Windows відхиляє ReadFile з меншим
        # буфером (ASUS 0xFF01: звіт 64 байти + ідентифікатор 0 = 65), і миша «не відповідала» б ніколи
        self.in_len = max(_in_len(api, h), 64)

    def _io(self, fn, buf, n: int, timeout: float) -> int:
        k, W = self.api["k"], self.api["W"]
        ov = self.api["OV"]()
        k.ResetEvent(self.ev)
        ov.hEvent = self.ev
        got = W.DWORD(0)
        if not fn(self.h, buf, n, None, ctypes.byref(ov)):
            if ctypes.get_last_error() != ERROR_IO_PENDING:
                return -2  # 7.4: одразу відмова (миша від'єднана) — не тайм-аут
            if k.WaitForSingleObject(self.ev, max(1, int(timeout * 1000))) != WAIT_OBJECT_0:
                k.CancelIo(self.h)
                k.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(got), True)
                return -1
        if not k.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(got), False):
            return -1
        return got.value

    def write(self, data: bytes) -> None:
        buf = ctypes.create_string_buffer(data, len(data))
        if self._io(self.api["k"].WriteFile, buf, len(data), 0.5) != len(data):
            raise HidppError("write failed")

    def read(self, timeout: float):
        buf = ctypes.create_string_buffer(self.in_len)
        n = self._io(self.api["k"].ReadFile, buf, self.in_len, timeout)
        if n == -2:
            # 7.4: без цього цикли очікування відповіді крутилися б на 100 % процесора до свого тайм-ауту
            raise HidppError("read failed")
        return buf.raw[:n] if n > 0 else None

    def close(self) -> None:
        self.api["k"].CloseHandle(self.ev)
        self.api["k"].CloseHandle(self.h)


class FeatureTransport:
    """7.4: звіти функції (feature reports) з ідентифікатором 0 — канал керування мишей Razer. Колекцію миші Windows
    віддає лише без прав читання/запису, а HidD_SetFeature / HidD_GetFeature такого дескриптора й потребують."""

    def __init__(self, api, h, feat_len: int = 0):
        self.api, self.h = api, h
        self.n = max(int(feat_len or 0), RZ.PACKET + 1)  # + байт ідентифікатора звіту

    def set_feature(self, pkt: bytes) -> None:
        buf = ctypes.create_string_buffer((b"\x00" + pkt).ljust(self.n, b"\x00"), self.n)
        if not self.api["hid"].HidD_SetFeature(self.h, buf, self.n):
            raise RZ.RazerError(f"HidD_SetFeature failed ({ctypes.get_last_error()})")

    def get_feature(self):
        buf = ctypes.create_string_buffer(self.n)
        if not self.api["hid"].HidD_GetFeature(self.h, buf, self.n):
            raise RZ.RazerError(f"HidD_GetFeature failed ({ctypes.get_last_error()})")
        return buf.raw[1:1 + RZ.PACKET]

    def close(self) -> None:
        self.api["k"].CloseHandle(self.h)


class ReportTransport(WinTransport):
    """7.9: звіти з власним номером — GET_REPORT(Input) і звіти функції (Rapoo, SinoWealth)."""

    def __init__(self, api, h, in_len: int, out_len: int, feat_len: int):
        super().__init__(api, h)
        # точна довжина колекції: вона йде в мишу, і чужу довжину прошивка може відхилити
        self.in_len, self.out_len, self.feat_len = in_len, out_len, feat_len

    def write(self, data: bytes) -> None:
        super().write(data.ljust(self.out_len, b"\x00"))  # Windows приймає звіт лише повної довжини

    def _hid(self, fn: str, data: bytes, n: int) -> bytes:
        """Порожньо — Windows відмовила: для цих мишей це «ще не готово», а не кінець розмови (вирішує протокол)."""
        if n < len(data):  # у цій колекції такого звіту немає
            return b""
        buf = ctypes.create_string_buffer(data.ljust(n, b"\x00"), n)
        return buf.raw if getattr(self.api["hid"], fn)(self.h, buf, n) else b""

    def get_input(self, rid: int) -> bytes:
        return self._hid("HidD_GetInputReport", bytes([rid]), self.in_len)

    def get_feature(self, rid: int) -> bytes:
        return self._hid("HidD_GetFeature", bytes([rid]), self.feat_len)

    def set_feature(self, data: bytes) -> None:
        self._hid("HidD_SetFeature", data, self.feat_len)  # не прийняла — не буде й відповіді


def _razer_open(api, paths: list, pid: int):
    """Перша колекція, що відповіла протоколом Razer: (transport, Razer) або (None, None)."""
    for path, feat_len in paths:
        h = _open(api, path)  # доступ 0: колекцію миші тримає Windows
        if not h:
            continue
        t = FeatureTransport(api, h, feat_len)
        dev = RZ.Razer(t, pid)
        if dev.probe():
            return t, dev
        t.close()
    return None, None


def _device_key(path: str) -> str:
    """«vid:pid» зі шляху колекції (USB, Bluetooth і Bluetooth LE пишуть їх по-різному — розбирає mousetools)."""
    vid, pid = MT.parse_vidpid(path)
    return path.lower() if vid is None else f"{vid:04x}:{pid:04x}"


def vendor_name(vid: int, maker: str = "", pid: int = 0, name: str = "") -> str:
    if (vid, pid) in RECEIVER_MICE:  # 7.5.2: марка миші, а не виробника чипа приймача (Compx)
        return RECEIVER_MICE[(vid, pid)]
    if vid == ATK.VID:
        return "VXE" if "vxe" in (name or "").lower() else "ATK"
    if vid in VENDORS:
        return VENDORS[vid]
    m = _BRAND_RE.search(maker or "")
    # у назві моделі марка — перша, що не є водночас звичайним словом: «HATOR Pulsar» — Hator, «Pulsar Wireless» — ?
    brand = m.group(1) if m else next((b for b in _BRAND_RE.findall(name or "") if b.lower() not in _WORDS), "")
    if brand:
        return _BRAND[brand.lower()]
    maker = (maker or "").strip()
    if maker and not _NO_MAKER.search(maker):
        return maker
    if vid in CHIPS:
        from i18n import tr
        return tr("v79m.chip", chip=CHIPS[vid])
    return maker or f"VID {vid:04X}"


def _scan_windows() -> dict:
    api = _win()
    devs: dict = {}
    for path in _paths(api):
        h = _open(api, path)
        if not h:
            continue
        try:
            inf = _info(api, h)
        finally:
            api["k"].CloseHandle(h)
        if not inf:
            continue
        try:
            cont, bt_name = _node(path)
        except (OSError, AttributeError, ValueError):
            cont, bt_name = "", ""
        # 7.9: пристрій — це код і контейнер: Bluetooth-миша раніше розсипалась на колекції, а миша й клавіатура на
        # двох приймачах з однаковим кодом зливалися в одне. Код — із самого пристрою, а не зі шляху
        key = f"{inf['vid']:04x}:{inf['pid']:04x}" if inf["vid"] or inf["pid"] else path.lower()
        key += f"#{cont}" if cont else ""
        d = devs.setdefault(key, dict(key=key, vid=inf["vid"], pid=inf["pid"], cols=[], name="", maker="", caps=[],
                                      hidpp=[], atk=[], razer=[], asus=[], rapoo=[], sino=[], dpi=None, hz=None,
                                      source="", bus="bt" if is_bluetooth(path) else "usb"))
        d["cols"].append((_interface(path), inf["page"], inf["usage"]))
        d["caps"].append("{}:{:04x}:{:04x}:{}/{}/{}".format(_interface(path), inf["page"], inf["usage"], inf["in_len"],
                                                            inf["out_len"], inf["feat_len"]))
        d["name"] = d["name"] or bt_name or inf["product"]
        d["maker"] = d["maker"] or inf["maker"]
        if inf["vid"] == LOGITECH and inf["page"] in HIDPP_PAGES and inf["out_len"] == LONG_LEN:
            d["hidpp"].append(path)
        if ATK.supported(inf["vid"], inf["pid"], inf["page"], inf["usage"], inf["out_len"]):
            d["atk"].append((path, inf["out_len"]))
        if RZ.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"]):
            d["razer"].append((path, inf["feat_len"]))
        if AS.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"]):
            d["asus"].append((path, inf["out_len"]))
        if RP.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"]):
            d["rapoo"].append((path, inf["in_len"], inf["out_len"], inf["feat_len"]))
        if SW.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"], inf["feat_len"]):
            d["sino"].append((path, inf["in_len"], inf["out_len"], inf["feat_len"]))
    out = {"mice": [], "keyboards": []}
    for d in devs.values():
        if not any(page == 0x01 and usage in (0x02, 0x06) for _mi, page, usage in d["cols"]):
            continue
        kind = None
        for path in d.pop("hidpp"):
            h = _open(api, path, GENERIC_RW, overlapped=True)
            if not h:
                continue
            t = WinTransport(api, h)
            try:
                r = read_hidpp(t)
            finally:
                t.close()
            if r:
                d.update(name=r["name"] or d["name"], dpi=r["dpi"], hz=r["hz"], source="hidpp", index=r["index"],
                         mode=r["mode"], dpis=r["dpis"], rates=r["rates"], battery=r["battery"])
                kind = r.get("type")
                break
        d.pop("hidpp", None)
        atk = d.pop("atk", [])
        if d["source"] != "hidpp" and atk:
            _read_atk(api, d, *atk[0])
        razer = d.pop("razer", [])
        if not d["source"] and razer:
            _read_razer(api, d, razer)
        asus = d.pop("asus", [])
        if not d["source"] and asus and _read_asus(api, d, asus):
            kind = POINTER_TYPES[0]  # приймач Omni несе й клавіатуру — але відповіла миша
        if d["vid"] == RP.VID and d["pid"] in RP.MODELS:  # і коли спить: інакше кабель і приймач — ніби дві різні миші
            d["name"] = f"Rapoo {RP.MODELS[d['pid']][0]}"
        rapoo, sino = d.pop("rapoo", []), d.pop("sino", [])
        if rapoo and _read_reports(api, d, rapoo, "rapoo") or sino and _read_reports(api, d, sino, "sino"):
            kind = POINTER_TYPES[0]
        what = kinds(d["cols"], d["name"], kind, d["vid"], d["pid"], d["bus"])
        if "mouse" in what:
            out["mice"].append(_finish(dict(d, unsure=len(what) > 1)))
        if "keyboard" in what:
            out["keyboards"].append(_finish(dict(d, dpi=None, unsure=len(what) > 1), "keyboard"))
    try:
        out["keyboards"] += _ps2_keyboards()
    except OSError:
        pass
    return out


def _read_atk(api, d: dict, path: str, out_len: int) -> None:
    """7.4: миша ATK / VXE — назва моделі, частота й DPI з її пам'яті. Не відповіла — лишається звичайною HID."""
    h = _open(api, path, GENERIC_RW, overlapped=True)
    if not h:
        return
    t = WinTransport(api, h)
    try:
        st = ATK.Atk(t, d["vid"], d["pid"], out_len, d["name"]).status()
    except (HidppError, ATK.AtkError):
        return
    finally:
        t.close()
    d.update(name=st["name"] or d["name"], dpi=st["dpi"], hz=st["hz"], source="atk", dpis=st["dpis"],
             rates=st["rates"] if st["hz"] else [])


def _read_razer(api, d: dict, paths: list) -> None:
    """7.4: миша Razer — модель, поточний DPI і частота. Не відповіла (Synapse тримає канал, миша спить) —
    лишається звичайною HID."""
    t, dev = _razer_open(api, paths, d["pid"])
    if dev is None:
        return
    try:
        st = dev.status()
    except RZ.RazerError:
        return
    finally:
        t.close()
    d.update(name=st["name"], dpi=st["dpi"], hz=st["hz"], source="razer", dpis=st["dpis"], rates=st["rates"],
             vendor="Razer", verified=st["verified"], battery=st["battery"])


def _asus_open(api, paths: list, pid: int):
    """7.4: (transport, Asus) для миші ASUS чи миші за приймачем Omni, або (None, None). У Omni кожна колекція
    виробника несе свої звіти: перелік пар — звіт 1, миша — свій звіт; Windows відмовляє в записі звіту, якого в
    колекції немає, тож потрібну знаходимо спробою."""
    opened = []
    for path, out_len in paths:
        h = _open(api, path, GENERIC_RW, overlapped=True)
        if h:
            opened.append((WinTransport(api, h), out_len))
    found = None
    try:
        if pid != AS.OMNI_PID:
            for t, out_len in opened:
                dev = AS.Asus(t, pid, 0, AS.SIZE, out_len)
                try:
                    dev.settings()
                except (HidppError, AS.AsusError):
                    continue
                found = (t, dev)
                return found
            return None, None
        pair = None
        for t, out_len in opened:
            try:
                pair = AS.omni_mouse(t, out_len)
                break
            except (HidppError, AS.AsusError):
                continue
        if not pair:
            return None, None
        mpid, rid = pair
        for t, out_len in opened:
            dev = AS.Asus(t, mpid, rid, AS.OMNI_SIZE, out_len, via_omni=True)
            try:
                dev.settings()
            except (HidppError, AS.AsusError):
                continue
            dev.booster = AS.omni_booster(t, rid, out_len)
            found = (t, dev)
            return found
        return None, None
    finally:
        for t, _n in opened:
            if found is None or t is not found[0]:
                t.close()


def _read_asus(api, d: dict, paths: list) -> bool:
    """7.4: миша ASUS — модель, DPI активного ступеня, частота, батарея. Не відповіла (спить, Armoury Crate тримає
    канал) — лишається звичайною HID."""
    t, dev = _asus_open(api, paths, d["pid"])
    if dev is None:
        return False
    try:
        st = dev.status()
    except (HidppError, AS.AsusError):
        return False
    finally:
        t.close()
    d.update(name=st["name"], dpi=st["dpi"], hz=st["hz"], source="asus", dpis=st["dpis"], rates=st["rates"],
             vendor="ASUS", verified=st["verified"], battery=st["battery"])
    return True


def _read_reports(api, d: dict, paths: list, proto: str) -> bool:
    """7.9: миша Rapoo чи на платформі SinoWealth. Не відповіла (спить, програма виробника тримає канал) — лишається
    звичайною HID."""
    ts = []
    try:
        for path, *lens in paths:
            h = _open(api, path, GENERIC_RW, overlapped=True)
            if h:
                ts.append(ReportTransport(api, h, *lens))
        if proto == "rapoo":
            out = next((t for t in ts if t.out_len >= 8), None)
            feat = next((t for t in ts if t.feat_len >= 5), None)  # VT2: відповідь може бути в сусідній колекції
            st = RP.Rapoo(out, d["pid"], reader=feat if d["pid"] in RP.VT2_PIDS else None).status() if out else None
        else:
            cmd = next((t for t in ts if t.feat_len == SW.CMD_LEN), None)
            block = next((t for t in ts if t.feat_len == SW.BLOCK_LEN), None)
            st = SW.Sino(cmd, block, d["pid"]).status() if cmd and block else None
    except (HidppError, RP.RapooError, SW.SinoError):
        return False
    finally:
        for t in ts:
            t.close()
    if not st:
        return False
    d.update(name=st.get("name") or d["name"], dpi=st["dpi"], hz=st["hz"], battery=st["battery"], source=proto,
             verified=st.get("verified", True), raw=st.get("raw", ""))
    return True


def _interface(path: str):
    m = re.search(r"&mi_([0-9a-f]{2})", path.lower())
    return int(m.group(1), 16) if m else -1


def is_mouse(cols, name: str = "", hidpp_type=None, vid: int = 0, pid: int = 0) -> bool:
    """Чи це миша, а не клавіатура з «мишачою» колекцією для макросів (і навпаки: ігрові миші мають колекцію
    клавіатури для макрокнопок). Logitech сама каже тип через HID++; відомі приймачі мишей і назва з «mouse» —
    миша; інакше вирішує перший інтерфейс пристрою — у мишей це колекція миші, у клавіатур — клавіатури."""
    if hidpp_type is not None:
        return hidpp_type in POINTER_TYPES
    if not any(page == 0x01 and usage == 0x02 for _mi, page, usage in cols):
        return False
    if any(page == 0x0D and usage == 0x05 for _mi, page, usage in cols):  # 7.9: тачпад ноутбука — не миша
        return False
    if vid == ATK.VID or (vid, pid) in RECEIVER_MICE:  # 7.5.2: приймач миші першим інтерфейсом має клавіатуру
        return True
    if KEYBOARD_NAME.search(name or ""):
        return False
    if MOUSE_NAME.search(name or ""):
        return True
    first = min(mi for mi, _p, _u in cols)
    head = {(page, usage) for mi, page, usage in cols if mi == first}
    return not ((0x01, 0x06) in head and (0x01, 0x02) not in head)


def classify(cols, name: str = "", hidpp_type=None, vid: int = 0, pid: int = 0):
    """"mouse", "keyboard" чи None (ні те, ні інше: геймпад, гарнітура, приймач без пристрою…)."""
    if hidpp_type is not None:
        return "mouse" if hidpp_type in POINTER_TYPES else "keyboard" if hidpp_type in KEYBOARD_TYPES else None
    if is_mouse(cols, name, None, vid, pid):
        return "mouse"
    return "keyboard" if any(page == 0x01 and usage == 0x06 for _mi, page, usage in cols) else None


def kinds(cols, name: str = "", hidpp_type=None, vid: int = 0, pid: int = 0, bus: str = "usb") -> tuple:
    """7.9: ("mouse",), ("keyboard",), () або обидва — коли визначити чесно не можна: безіменний приймач, що першою
    показує клавіатуру (миша з макросами? клавіатура? набір?), чи Bluetooth-пристрій без номерів інтерфейсів."""
    what = classify(cols, name, hidpp_type, vid, pid)
    if what is None:
        return ()
    sure = hidpp_type is not None or vid == ATK.VID or (vid, pid) in RECEIVER_MICE
    if {0x02, 0x06} <= {usage for _mi, page, usage in cols if page == 0x01} and not sure:
        said = bool(KEYBOARD_NAME.search(name or "")), bool(MOUSE_NAME.search(name or ""))
        vague = what == "keyboard" and VAGUE_NAME.search((name or "").strip()) or bus == "bt"
        if said == (True, True) or said == (False, False) and vague:  # «Wireless Keyboard Mouse» — набір
            return "mouse", "keyboard"
    return (what,)


def _finish(d: dict, kind: str = "mouse") -> dict:
    default = f"{'Bluetooth' if d.get('bus') == 'bt' else 'USB'} {kind}"
    name = re.sub(r"\s+", " ", d.get("name") or "").strip() or default
    vendor = d.get("vendor") or vendor_name(d.get("vid") or 0, d.get("maker", ""), d.get("pid") or 0, name)
    return dict(key=d["key"], kind=kind, name=name, vendor=vendor, vid=d.get("vid") or 0, pid=d.get("pid") or 0,
                dpi=d.get("dpi"), hz=d.get("hz"), source=d.get("source") or "hid", bus=d.get("bus") or "usb",
                index=d.get("index"), mode=d.get("mode"), dpis=list(d.get("dpis") or []),
                rates=sorted(d.get("rates") or []), verified=d.get("verified"), battery=d.get("battery"),
                unsure=bool(d.get("unsure")), caps=list(d.get("caps") or []), raw=d.get("raw") or "",
                usb_name=name)


# ───────────────────────── клавіатури не з USB (вбудовані PS/2 ноутбуків) ─────────────────────────
GUID_KEYBOARD_CLASS = "{4D36E96B-E325-11CE-BFC1-08002BE10318}"
SPDRP_DEVICEDESC, SPDRP_HARDWAREID, SPDRP_MFG = 0, 1, 11


def _ps2_keyboards() -> list:
    """Клавіатури класу Keyboard, що не є HID (їх уже видно вище): вбудовані PS/2 ноутбуків. Віддалений стіл
    (RDP) і програмні (ROOT\\…) — не фізичні клавіатури, пропускаємо."""
    from ctypes import wintypes as W

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", W.DWORD), ("Data2", W.WORD), ("Data3", W.WORD), ("Data4", ctypes.c_ubyte * 8)]

    class SP_DEVINFO_DATA(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("ClassGuid", GUID), ("DevInst", W.DWORD), ("Reserved", ctypes.c_size_t)]

    sa = ctypes.WinDLL("setupapi", use_last_error=True)
    sa.SetupDiGetClassDevsW.restype = W.HANDLE
    sa.SetupDiGetClassDevsW.argtypes = [ctypes.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD]
    sa.SetupDiEnumDeviceInfo.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(SP_DEVINFO_DATA)]
    sa.SetupDiGetDeviceRegistryPropertyW.argtypes = [W.HANDLE, ctypes.POINTER(SP_DEVINFO_DATA), W.DWORD,
                                                     ctypes.c_void_p, ctypes.c_void_p, W.DWORD, ctypes.c_void_p]
    sa.SetupDiDestroyDeviceInfoList.argtypes = [W.HANDLE]
    g = GUID()
    ctypes.oledll.ole32.CLSIDFromString(GUID_KEYBOARD_CLASS, ctypes.byref(g))
    info = sa.SetupDiGetClassDevsW(ctypes.byref(g), None, None, 0x2)  # DIGCF_PRESENT
    if not info or info == INVALID:
        return []
    out = []
    try:
        for i in range(64):
            d = SP_DEVINFO_DATA()
            d.cbSize = ctypes.sizeof(d)
            if not sa.SetupDiEnumDeviceInfo(info, i, ctypes.byref(d)):
                break

            def prop(code: int) -> list:
                buf = ctypes.create_unicode_buffer(1024)
                if not sa.SetupDiGetDeviceRegistryPropertyW(info, ctypes.byref(d), code, None, buf,
                                                            ctypes.sizeof(buf), None):
                    return []
                return [x for x in ctypes.wstring_at(ctypes.addressof(buf), 1024).split("\x00") if x]
            ids = [x.upper() for x in prop(SPDRP_HARDWAREID)]
            if not ids or any(x.startswith(("HID\\", "ROOT\\")) or "RDP" in x or "TS_KBD" in x for x in ids):
                continue
            desc = (prop(SPDRP_DEVICEDESC) or [""])[0]
            mfg = (prop(SPDRP_MFG) or [""])[0]
            out.append(_finish(dict(key=f"ps2:{ids[0].lower()}", name=desc, vendor=mfg.strip("()") or "PS/2",
                                    source="ps2", bus="ps2"), "keyboard"))
    finally:
        sa.SetupDiDestroyDeviceInfoList(info)
    return out


def _scan_demo() -> dict:
    """Звичайний набір: одна миша й одна клавіатура; PS/2 — лише на демо-ноутбуці (dedupe)."""
    st = DEMO_STATE
    return {"mice": [_finish(dict(key="046d:c092", vid=0x046D, pid=0xC092, name="G102 LIGHTSYNC Gaming Mouse",
                                  dpi=st["dpi"], hz=1000 // st["ms"], source="hidpp", index=WIRED, mode=st["mode"],
                                  dpis=[(200, 8000, 50)], rates=[125, 250, 500, 1000]))],
            "keyboards": [_finish(dict(key="1038:1622", vid=0x1038, pid=0x1622, name="Apex 3 TKL"), "keyboard"),
                          _finish(dict(key="ps2:acpi\\ven_msft&dev_0001", name="Standard PS/2 Keyboard",
                                       vendor="Standard keyboards", source="ps2", bus="ps2"), "keyboard")]}


def low_batteries() -> list:
    """[(назва, %)] мишей, яким час на зарядку, найменший заряд — перший. Повільно (HID) — не в потоці інтерфейсу."""
    return sorted(((m["name"], m["battery"]) for m in scan_all()["mice"]
                   if m.get("battery") is not None and m["battery"] <= LOW_BATTERY), key=lambda x: x[1])


def has_battery() -> bool:
    """Ноутбук (чи інший пристрій з батареєю): лише тоді вбудована PS/2-клавіатура справжня."""
    if not E.IS_WIN:
        return False

    class SPS(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    st = SPS()
    try:
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return False
    except (AttributeError, OSError):
        return False
    return st.BatteryFlag not in (128, 255)  # 128 — батареї немає, 255 — невідомо


def _norm(name: str) -> str:
    return re.sub(r"[^0-9a-zа-яіїєґ]+", "", (name or "").lower())


def dedupe(res: dict, laptop: bool) -> dict:
    """Один пристрій — одна картка.
    • «Стандартна клавіатура PS/2» на настільних ПК — зазвичай примара: BIOS повідомляє Windows про роз'єм PS/2,
      навіть коли там нічого немає. Показуємо її лише на ноутбуці або коли інших клавіатур немає зовсім.
    • Два записи з однаковою назвою й виробником (той самий пристрій через кабель і приймач, кілька інтерфейсів із
      різними кодами) — один: лишаємо той, де більше даних (HID++)."""
    out = {}
    # 7.9: кілька пристроїв з одним кодом USB (однакові миші, різні миші на однакових приймачах). Відкрити для зміни
    # саме потрібний не вміємо — знайшовся б перший, — тож лише показуємо
    owners = {}
    for d in (d for items in res.values() for d in items if d.get("vid")):
        owners.setdefault((d["vid"], d.get("pid")), set()).add(d["key"])
    for kind, items in res.items():
        for d in items:
            d["twin"] = len(owners.get((d.get("vid"), d.get("pid")), ())) > 1
        seen, keep = {}, []
        # перша — та, що відповіла: приймач Hator чи Redragon, поки миша на кабелі, знає лише стару копію
        for d in sorted(items, key=lambda m: (m["source"] not in PROTOCOLS, not m.get("hz"))):
            code = (d.get("vid"), d.get("pid"))
            k = (_norm(d["name"]), _norm(d["vendor"]))
            if re.match(r"(USB|Bluetooth) (mouse|keyboard)$", d["name"]) or VAGUE_NAME.search(d["name"]):
                k += code  # 7.9: безіменні пристрої з різними кодами — різні, а не «той самий через кабель і приймач»
            old = seen.get(k)
            if old and d.get("twin") and code == (old.get("vid"), old.get("pid")) and d["key"] != old["key"]:
                keep.append(d)  # 7.9: дві однакові миші
                continue
            if old:
                continue
            seen[k] = d
            keep.append(d)
        if kind == "keyboards":
            usb = [d for d in keep if d.get("bus") != "ps2"]
            if usb and not laptop:
                keep = usb
            elif sum(1 for d in keep if d.get("bus") == "ps2") > 1:  # кілька PS/2 — лише перша
                first = next(d for d in keep if d.get("bus") == "ps2")
                keep = [d for d in keep if d.get("bus") != "ps2" or d is first]
        out[kind] = keep
    return out


# ───────────────────────── 7.4: зміна DPI й частоти (лише через журнал) ─────────────────────────
DEMO_STATE = {"mode": ONBOARD, "dpi": 800, "ms": 1}  # демо-миша поза Windows (в пам'яті, нічого не змінюється)
_KEY_RE = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")


class _DemoDev:
    """Hidpp-подібна демо-миша для режиму без Windows: ті самі виклики, стан у DEMO_STATE."""

    def mode(self):
        return DEMO_STATE["mode"]

    def set_mode(self, m):
        DEMO_STATE["mode"] = m
        if m == ONBOARD:  # профіль із пам'яті миші
            DEMO_STATE.update(dpi=800, ms=1)

    def dpi(self):
        return DEMO_STATE["dpi"]

    def set_dpi(self, v):
        DEMO_STATE["dpi"] = v

    def rate_ms(self):
        return DEMO_STATE["ms"]

    def set_rate_ms(self, ms):
        DEMO_STATE["ms"] = ms


class _Opened:
    """with open_device(vid, pid, index) as h: … — службова колекція HID++ цієї миші (Windows) або демо-миша."""

    def __init__(self, vid: int, pid: int, index: int, proto: str = "hidpp"):
        self.vid, self.pid, self.index, self.proto = vid, pid, index, proto
        self.t = None

    def __enter__(self):
        if self.proto == "atk":
            return self._atk()
        if self.proto == "razer":
            return self._razer()
        if self.proto == "asus":
            return self._asus()
        if not E.IS_WIN:
            return _DemoDev()
        api = _win()
        want = f"{self.vid:04x}:{self.pid:04x}"
        for path in _paths(api):
            if _device_key(path) != want:
                continue
            h = _open(api, path)
            if not h:
                continue
            try:
                inf = _info(api, h)
            finally:
                api["k"].CloseHandle(h)
            if not (inf and inf["page"] in HIDPP_PAGES and inf["out_len"] == LONG_LEN):
                continue
            h = _open(api, path, GENERIC_RW, overlapped=True)
            if not h:
                continue
            self.t = WinTransport(api, h)
            dev = Hidpp(self.t, self.index)
            try:
                if dev.name():
                    return dev
            except HidppError:
                pass
            except Exception:  # 7.4: будь-яка інша помилка — дескриптор не губимо
                self.t.close()
                self.t = None
                raise
            self.t.close()
            self.t = None
        raise HidppError("not connected")

    def _atk(self):
        """7.4: службова колекція ATK (0xFF02 / 0x0002) цієї миші."""
        if not E.IS_WIN:
            raise ATK.AtkError("not connected")
        api = _win()
        want = f"{self.vid:04x}:{self.pid:04x}"
        for path in _paths(api):
            if _device_key(path) != want:
                continue
            h = _open(api, path)
            if not h:
                continue
            try:
                inf = _info(api, h)
            finally:
                api["k"].CloseHandle(h)
            if not (inf and ATK.supported(inf["vid"], inf["pid"], inf["page"], inf["usage"], inf["out_len"])):
                continue
            h = _open(api, path, GENERIC_RW, overlapped=True)
            if h:
                self.t = WinTransport(api, h)
                return ATK.Atk(self.t, self.vid, self.pid, inf["out_len"], inf["product"])
        raise ATK.AtkError("not connected")

    def _razer(self):
        """7.4: канал керування цієї миші Razer (колекція, що відповіла на читання прошивки)."""
        if not E.IS_WIN:
            raise RZ.RazerError("not connected")
        api = _win()
        want = f"{self.vid:04x}:{self.pid:04x}"
        paths = []
        for path in _paths(api):
            if _device_key(path) != want:
                continue
            h = _open(api, path)
            if not h:
                continue
            try:
                inf = _info(api, h)
            finally:
                api["k"].CloseHandle(h)
            if inf and RZ.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"]):
                paths.append((path, inf["feat_len"]))
        self.t, dev = _razer_open(api, paths, self.pid)
        if dev is None:
            raise RZ.RazerError("not connected")
        return dev

    def _asus(self):
        """7.4: канал керування цієї миші ASUS (чи миші за приймачем Omni)."""
        if not E.IS_WIN:
            raise AS.AsusError("not connected")
        api = _win()
        want = f"{self.vid:04x}:{self.pid:04x}"
        paths = []
        for path in _paths(api):
            if _device_key(path) != want:
                continue
            h = _open(api, path)
            if not h:
                continue
            try:
                inf = _info(api, h)
            finally:
                api["k"].CloseHandle(h)
            if inf and AS.candidate(inf["vid"], inf["pid"], inf["page"], inf["usage"]):
                paths.append((path, inf["out_len"]))
        self.t, dev = _asus_open(api, paths, self.pid)
        if dev is None:
            raise AS.AsusError("not connected")
        return dev

    def __exit__(self, *_a):
        if self.t is not None:
            self.t.close()
        return False


def open_device(vid: int, pid: int, index: int = WIRED, proto: str = "hidpp"):
    return _Opened(vid, pid, index, proto)


# ───────────────────────── 7.4: OpenMouse ─────────────────────────
# Для мишей, яких OptimaX сама не налаштовує (Pulsar, Lamzu, MCHOSE, Endgame Gear, Finalmouse, VXE R1…), —
# відкритий браузерний центр керування OpenMouse (github.com/OpenMouse-Project/openmouse) у браузері на Chromium
# (потрібен WebHID). Протоколи ATK і Razer звідти вже в OptimaX (mouse_atk.py, mouse_razer.py; AGPL-3.0).
OPENMOUSE_URL = "https://control.openmouse.app/"
CHROMIUM_PROGIDS = ("chromehtml", "msedgehtm", "bravehtml", "operastable", "operagxstable", "vivaldihtm",
                    "yandexhtml", "chromiumhtm", "thorium")
USERCHOICE = r"HKCU\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice"


def openmouse_target() -> str:
    """Адреса для відкриття: типовий браузер, якщо він на Chromium (WebHID), інакше — Edge (є в кожній Windows)."""
    v = E.reg_get(USERCHOICE, "ProgId") if E.IS_WIN else None
    prog = str(v[1]).lower() if v else ""
    if not E.IS_WIN or any(prog.startswith(p) for p in CHROMIUM_PROGIDS):
        return OPENMOUSE_URL
    return "microsoft-edge:" + OPENMOUSE_URL


def tweak_id(m: dict) -> str:
    return f"mouse_{m['vid']:04x}{m['pid']:04x}"


def snap_dpi(m: dict, v: int) -> int:
    """Найближче значення, яке миша приймає (getSensorDpiList); без списку — кратне 50 у межах."""
    v = int(v)
    best = None
    for lo, hi, step in m.get("dpis") or [(DPI_MIN, 26000, 50)]:
        c = min(max(v, lo), hi)
        c = lo + round((c - lo) / step) * step if step > 1 else c
        c = min(c, hi)
        if best is None or abs(c - v) < abs(best - v):
            best = c
    return best


def dpi_range(m: dict) -> tuple:
    """(найменше, найбільше) з того, що миша приймає."""
    r = m.get("dpis") or [(DPI_MIN, 26000, 50)]
    return min(x[0] for x in r), max(x[1] for x in r)


def dpi_step(m: dict, v: int, up: bool = True) -> int:
    """Сусіднє значення, яке миша приймає (на крок угору чи вниз від v) — для кнопок −/+ і стрілок."""
    vals = sorted({x for lo, hi, st in (m.get("dpis") or [(DPI_MIN, 26000, 50)])
                   for x in range(lo, hi + 1, max(1, st))})
    if up:
        return next((x for x in vals if x > v), vals[-1])
    return next((x for x in reversed(vals) if x < v), vals[0])


def valid_rec(rec: dict) -> bool:
    """Запис відкату миші з журналу: лише числа в межах (журнал — дані, а не команди)."""
    if isinstance(rec, dict) and rec.get("t") == "atk":  # 7.4: ATK — свої правила (адреси лише ступенів DPI)
        return ATK.valid_rec(rec)
    if isinstance(rec, dict) and rec.get("t") == "razer":  # 7.4: Razer — відома модель, DPI й частота в межах
        return RZ.valid_rec(rec)
    if isinstance(rec, dict) and rec.get("t") == "asus":  # 7.4: ASUS — модель, ступені DPI й частота в межах
        return AS.valid_rec(rec)

    def num(k, lo, hi):
        v = rec.get(k)
        return v is None or (isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi)
    return (isinstance(rec.get("p"), str) and bool(_KEY_RE.match(rec["p"])) and rec.get("n") == "mouse"
            and num("i", 1, 255) and rec.get("i") is not None and rec.get("mode") in (None, ONBOARD, HOST)
            and num("dpi", DPI_MIN, DPI_MAX) and num("rate", 1, 8))


def _snapshot(m: dict, dev) -> dict:
    rec = {"t": "hidpp", "p": f"{m['vid']:04x}:{m['pid']:04x}", "n": "mouse", "i": m.get("index") or WIRED,
           "mode": None, "dpi": None, "rate": None}
    for k, fn in (("mode", dev.mode), ("dpi", dev.dpi), ("rate", dev.rate_ms)):
        for _attempt in range(2):  # 7.3: одна відповідь HID++ могла загубитися (бездротова миша) — ще раз
            try:
                rec[k] = fn()
                break
            except (HidppError, IndexError):
                pass
    return rec


def _unrestorable(m: dict, rec: dict, dpi, hz) -> list:
    """7.3: що з того, що змінюємо, відкат не зможе повернути: значення не прочиталося ні зараз, ні в першому
    знімку журналу (журнал лишає найперший). У режимі профілів миші (onboard) повертає сам режим — тоді все гаразд."""
    prev = next((u for u in (E.JOURNAL.get(tweak_id(m)) or {}).get("undo") or []
                 if isinstance(u, dict) and u.get("t") == "hidpp"), None)
    base = prev or rec
    if base.get("mode") == ONBOARD:
        return []
    return [k for k, want in (("dpi", dpi), ("rate", hz)) if want is not None and base.get(k) is None]


# 7.4: один обмін з мишами за раз. Скан (кнопка «Оновити», пересканування після зміни) і зміна / відкат через ті самі
# канали інакше переплітаються: у Razer один слот відповіді — проба скану між записом і читанням зміни давала
# «відповідь на іншу команду», хоча миша вже змінилася.
HID_LOCK = threading.RLock()


def _atk_op(m: dict, ctx, dpi, hz) -> None:
    """7.4: зміна в миші ATK. Знімок (сирі байти частоти й ступенів DPI) — у журналі до запису; кожен запис
    підтверджується читанням."""
    from i18n import tr
    try:
        with open_device(m["vid"], m["pid"], proto="atk") as dev:
            rec = dev.snapshot(f"{m['vid']:04x}:{m['pid']:04x}")
            if not valid_rec(rec):  # 7.4: знімок, який відкат відкине (невідомий код частоти…), — нічого не міняємо
                ctx.log(tr("mouse.set.bad_snap"))
                ctx.fail("ATK")
                return
            prev = next((u for u in (E.JOURNAL.get(tweak_id(m)) or {}).get("undo") or []
                         if isinstance(u, dict) and u.get("t") == "atk"), None)
            if prev and not dev.same_mouse(prev):  # 7.4: на приймачі вже інша миша — її знімка в журналі немає
                ctx.log(tr("mouse.set.other_mouse"))
                ctx.fail("ATK")
                return
            if dpi is not None and dev.active_addr() not in {a for a, _d in (prev or rec)["rows"]}:
                # ступінь DPI, якого немає в першому знімку журналу, — відкат його не поверне
                ctx.log(tr("mouse.set.no_snap", what="DPI"))
                ctx.fail("ATK")
                return
            ctx.undo.append(rec)  # знімок — у журналі до зміни
            if dpi is not None:
                got = dev.set_dpi(int(dpi))
                if got != (int(dpi), int(dpi)):
                    ctx.log(tr("mouse.set.mismatch", what="DPI", want=dpi, got=got[0] if got else "?"))
                    ctx.fail("DPI")
                else:
                    ctx.log(tr("mouse.set.ok", what="DPI", v=got[0]))
            if hz is not None:
                got = dev.set_hz(int(hz))
                if got != int(hz):
                    ctx.log(tr("mouse.set.mismatch", what=tr("mouse.dev.hz_unit"), want=hz, got=got or "?"))
                    ctx.fail("rate")
                else:
                    ctx.log(tr("mouse.set.ok", what=tr("mouse.dev.hz_unit"), v=got))
    except (HidppError, ATK.AtkError) as e:
        ctx.log(tr("mouse.set.err", err=str(e)))
        ctx.fail("ATK")


def _razer_op(m: dict, ctx, dpi, hz, proto: str = "razer") -> None:
    """7.4: зміна в миші Razer чи ASUS. Знімок (Razer — DPI X/Y і частота; ASUS — усі ступені DPI і частота) —
    у журналі до запису; кожен запис перевіряється читанням."""
    from i18n import tr
    name = {"razer": "Razer", "asus": "ASUS"}[proto]
    try:
        with open_device(m["vid"], m["pid"], proto=proto) as dev:
            rec = dev.snapshot(f"{m['vid']:04x}:{m['pid']:04x}")
            prev = next((u for u in (E.JOURNAL.get(tweak_id(m)) or {}).get("undo") or []
                         if isinstance(u, dict) and u.get("t") == proto), None)
            if not valid_rec(rec):  # 7.4: нестандартна частота, ступінь поза межами — відкат її відкинув би
                ctx.log(tr("mouse.set.bad_snap"))
                ctx.fail(name)
                return
            if hz is not None and (prev or rec).get("hz") is None:
                ctx.log(tr("mouse.set.no_snap", what=tr("mouse.dev.hz_unit")))  # не прочиталася — не повернемо
                ctx.fail(name)
                return
            if prev and prev.get("m", rec.get("m")) != rec.get("m"):  # до приймача Omni під'єднали іншу мишу
                ctx.log(tr("mouse.set.other_mouse"))
                ctx.fail(name)
                return
            ctx.undo.append(rec)  # знімок — у журналі до зміни
            if dpi is not None:
                got = dev.set_dpi(int(dpi))
                got = got if isinstance(got, tuple) else (got, got)  # Razer — (X, Y), ASUS — значення ступеня
                if got != (int(dpi), int(dpi)):
                    ctx.log(tr("mouse.set.mismatch", what="DPI", want=dpi, got=got[0]))
                    ctx.fail("DPI")
                else:
                    ctx.log(tr("mouse.set.ok", what="DPI", v=got[0]))
            if hz is not None:
                got = dev.set_hz(int(hz))
                if got != int(hz):
                    ctx.log(tr("mouse.set.mismatch", what=tr("mouse.dev.hz_unit"), want=hz, got=got or "?"))
                    ctx.fail("rate")
                else:
                    ctx.log(tr("mouse.set.ok", what=tr("mouse.dev.hz_unit"), v=got))
    except (HidppError, RZ.RazerError, AS.AsusError) as e:
        ctx.log(tr("mouse.set.err", err=str(e)))
        ctx.fail(name)


def change_tweak(m: dict, dpi: int = None, hz: int = None):
    """Зміна DPI і/або частоти як запис журналу (E.Tweak custom). Перша зміна знімає, що було; повторні — журнал
    лишає найперший знімок (той самий ключ запису), тож «повернути» завжди веде до стану до OptimaX."""
    from i18n import tr
    src = m.get("source")
    atk = src == "atk"
    proto = {"atk": "ATK", "razer": "Razer", "asus": "ASUS"}.get(src, "HID++")

    def op(ctx):
        if E.DRY_RUN and E.IS_WIN:  # --dry-run на справжній Windows: у мишу не пишемо
            ctx.log(f"  [dry-run] {proto} {m['name']}: dpi={dpi} hz={hz}")
            return
        with HID_LOCK:
            _op(ctx)

    def _op(ctx):
        if atk:
            _atk_op(m, ctx, dpi, hz)
            return
        if src in ("razer", "asus"):
            _razer_op(m, ctx, dpi, hz, src)
            return
        try:
            with open_device(m["vid"], m["pid"], m.get("index") or WIRED) as dev:
                rec = _snapshot(m, dev)
                prev = next((u for u in (E.JOURNAL.get(tweak_id(m)) or {}).get("undo") or []
                             if isinstance(u, dict) and u.get("t") == "hidpp"), None)
                if prev and prev.get("i") != rec["i"]:
                    # 7.9 (аудит): друга миша на тому самому приймачі Logitech — журнал лишив би знімок лише першої
                    ctx.log(tr("mouse.set.other_mouse"))
                    ctx.fail("HID++")
                    return
                lost = _unrestorable(m, rec, dpi, hz)
                if lost:  # не змінюємо те, що потім не повернемо, — і не кажемо «готово»
                    ctx.log(tr("mouse.set.no_snap", what=", ".join(lost)))
                    ctx.fail("HID++")
                    return
                if not valid_rec(rec):  # 7.4: значення поза межами — відкат такий запис відкинув би
                    ctx.log(tr("mouse.set.bad_snap"))
                    ctx.fail("HID++")
                    return
                ctx.undo.append(rec)  # знімок — у журналі до зміни
                if rec["mode"] == ONBOARD:
                    ctx.log(tr("mouse.set.host"))
                    dev.set_mode(HOST)
                if dpi is not None:
                    dev.set_dpi(int(dpi))
                    got = dev.dpi()
                    if got != int(dpi):
                        ctx.log(tr("mouse.set.mismatch", what="DPI", want=dpi, got=got))
                        ctx.fail("DPI")
                    else:
                        ctx.log(tr("mouse.set.ok", what="DPI", v=got))
                if hz is not None:
                    ms = max(1, min(8, round(1000 / int(hz))))
                    dev.set_rate_ms(ms)
                    got = dev.rate_ms()
                    if got != ms:
                        ctx.log(tr("mouse.set.mismatch", what=tr("mouse.dev.hz_unit"), want=hz,
                                   got=1000 // got if got else "?"))
                        ctx.fail("rate")
                    else:
                        ctx.log(tr("mouse.set.ok", what=tr("mouse.dev.hz_unit"), v=1000 // got))
        except HidppError as e:
            ctx.log(tr("mouse.set.err", err=str(e)))
            ctx.fail("HID++")
    op.cmd = f"{proto} {m['vid']:04x}:{m['pid']:04x}"
    t = E.Tweak(tweak_id(m), "system", [E.F(op)], custom=True)
    t._title = tr("mouse.set.title", name=m["name"])
    return t


def apply_change(m: dict, log, dpi: int = None, hz: int = None) -> dict:
    return E.apply_tweaks([change_tweak(m, dpi, hz)], log, header=False)


def restore(rec: dict, log) -> None:
    """Відкат запису миші: була «профіль у миші» — вмикаємо його назад (нічого в ньому не переписували); були
    налаштування від програми — повертаємо DPI й частоту. Миші немає — помилка: запис лишиться в журналі,
    і його можна повернути ще раз, коли мишу під'єднають."""
    from i18n import tr
    if not valid_rec(rec):
        raise ValueError(tr("e.undo_bad", what=str(rec)[:80]))
    vid, pid = (int(x, 16) for x in rec["p"].split(":"))
    if E.DRY_RUN and E.IS_WIN:
        log(f"  [dry-run] undo {rec['t']} {rec['p']}")
        return
    with HID_LOCK:
        _restore(rec, log, vid, pid)


def _restore(rec: dict, log, vid: int, pid: int) -> None:
    from i18n import tr
    if rec["t"] in ("atk", "razer", "asus"):  # 7.4: ATK — сирі байти; Razer, ASUS — DPI й частота; з перевіркою
        try:
            with open_device(vid, pid, proto=rec["t"]) as dev:
                dev.restore(rec)
            log(tr("mouse.set.restored"))
        except (HidppError, ATK.AtkError, RZ.RazerError, AS.AsusError) as e:
            raise RuntimeError(_undo_err(e)) from None
        return
    try:
        with open_device(vid, pid, rec["i"]) as dev:
            if rec.get("mode") == ONBOARD:
                dev.set_mode(ONBOARD)
                if dev.mode() != ONBOARD:  # 7.4: відкат перевіряється читанням, як в ATK / Razer / ASUS
                    raise HidppError("onboard mode did not restore")
                log(tr("mouse.set.restored_onboard"))
                return
            if rec.get("dpi"):
                dev.set_dpi(rec["dpi"])
                if dev.dpi() != rec["dpi"]:
                    raise HidppError("DPI did not restore")
            if rec.get("rate"):
                dev.set_rate_ms(rec["rate"])
                if dev.rate_ms() != rec["rate"]:
                    raise HidppError("polling rate did not restore")
            log(tr("mouse.set.restored"))
    except HidppError as e:
        raise RuntimeError(_undo_err(e)) from None


def _undo_err(e) -> str:
    """7.4: «не під'єднана» лише тоді, коли мишу справді не знайдено; інші відмови — чесно «не повернулася»."""
    from i18n import tr
    return tr("mouse.set.absent" if str(e) == "not connected" else "mouse.set.undo_fail", err=str(e))


def _sorted(items: list) -> list:
    return sorted(items, key=lambda m: (m["source"] not in PROTOCOLS, m["source"] == "ps2", m["name"].lower()))


def scan_all() -> dict:
    """Підключені миші й клавіатури: {"mice": […], "keyboards": […]}. Повільно (до секунди з HID++) — не в потоці
    інтерфейсу."""
    if not E.IS_WIN:
        res = dedupe(_scan_demo(), laptop=E.DEMO == "laptop")
    else:
        try:
            with HID_LOCK:
                found = _scan_windows()
            res = dedupe(found, laptop=has_battery())
        except OSError:
            res = {"mice": [], "keyboards": []}
    return {k: _sorted(v) for k, v in apply_fixes(res, fixes()).items()}


# ───────────────────────── 7.9: «Неправильно визначило?» ─────────────────────────
FIX_KINDS = ("mouse", "keyboard", "both")
MAX_LABEL = 40


def clean_label(s) -> str:
    """Марка чи назва від людини (і з settings.json, який може переписати будь-яка програма): без розмітки й керівних
    символів, щонайбільше MAX_LABEL."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w .,+\-()/®™]", " ", str(s or ""))).strip()[:MAX_LABEL]


def fix_key(m: dict) -> str:
    return f"{m['vid']:04x}:{m['pid']:04x}"


def fixes() -> dict:
    """Виправлення з налаштувань: {«vid:pid»: {kind, vendor, name}} — лише правильної форми."""
    import features as F
    raw = F.CFG["hid_fix"]
    return {k: dict(kind=v.get("kind"), vendor=clean_label(v.get("vendor")), name=clean_label(v.get("name")))
            for k, v in (raw.items() if isinstance(raw, dict) else ())
            if isinstance(k, str) and _KEY_RE.match(k) and isinstance(v, dict) and v.get("kind") in FIX_KINDS}


def set_fix(m: dict, kind: str = "", vendor: str = "", name: str = "") -> None:
    """kind "" — забути виправлення."""
    import features as F
    d = dict(fixes())
    d.pop(fix_key(m), None)
    if kind:
        d[fix_key(m)] = dict(kind=kind, vendor=clean_label(vendor), name=clean_label(name))
    F.CFG["hid_fix"] = d


def apply_fixes(res: dict, fx: dict) -> dict:
    out = {"mice": [], "keyboards": []}
    done = set()
    for d in res["mice"] + res["keyboards"]:  # миша — першою: у її запису є DPI й частота
        f = fx.get(fix_key(d)) if d["vid"] or d["pid"] else None
        # кілька пристроїв з одним кодом: виправлення «миша Hator» не робить мишею й клавіатуру на такому ж приймачі
        if not f or d.get("twin") and f["kind"] not in (d["kind"], "both" if d.get("unsure") else ""):
            out["mice" if d["kind"] == "mouse" else "keyboards"].append(d)
            continue
        if d["key"] in done:
            continue
        done.add(d["key"])
        d = dict(d, vendor=f["vendor"] or d["vendor"], name=f["name"] or d["name"], unsure=False,
                 was=("both" if d.get("unsure") else d["kind"], d["vendor"]))  # що визначила OptimaX — для звіту
        if f["kind"] != "keyboard":
            out["mice"].append(dict(d, kind="mouse"))
        if f["kind"] != "mouse":
            out["keyboards"].append(dict(d, kind="keyboard", dpi=None, hz=None))
    return out


def scan() -> list:
    """Лише миші (як раніше)."""
    return scan_all()["mice"]
