"""
OptimaX — миші Razer (USB VID 0x1532): поточний DPI і частота опитування. 7.4.

Протокол перенесено з OpenMouse — https://github.com/OpenMouse-Project/openmouse, пакет @openmouse/protocol 0.62.0
(razer/codec.js, razer/devices.js — таблиця моделей нижче, PRODUCTS; drivers/razer/hid.js), © OpenMouse
contributors, GNU AGPL-3.0-or-later; самі команди там звірено з OpenRazer. OptimaX із 7.4 — теж AGPL-3.0-or-later.

Як це влаштовано:
• Звіт функції (feature report) 0, 90 байтів: [статус, transaction id, 0, 0, 0, розмір, клас, команда,
  аргументи (80), XOR байтів 2…87, 0]. Миша відповідає тим самим пакетом зі статусом: 0x02 — гаразд, 0x01 — зайнята
  (читати ще раз), 0x03 / 0x04 — збій, 0x05 — не підтримує. Transaction id — свій для кожної моделі (PRODUCTS):
  чужий миша просто ігнорує, тож помилка тут — тиша, а не зіпсоване налаштування.
• 0x04/0x85 — прочитати DPI (X, Y), 0x04/0x05 — записати; 0x00/0x85 — частота як дільник 1000 (дріт, старі
  приймачі), 0x00/0xC0 — як дільник 8000 (HyperPolling; 0x00/0x40 — записати й, для частини моделей,
  підтвердити тим самим записом з першим байтом 0x01).
• Канал керування — колекція «миша» (0x01 / 0x02), у старих моделей ще й колекція виробника; Windows віддає її
  лише без прав читання/запису, і саме так звіти функції й ідуть (HidD_SetFeature / HidD_GetFeature).
Кожен запис підтверджується читанням; відкат — DPI й частота, що були до OptimaX, теж із перевіркою. Razer
Synapse тримає той самий канал — краще закрити його на час зміни.
"""
from __future__ import annotations

import time

VID = 0x1532
PACKET = 90
ARGS = 8
STATUS_BUSY, STATUS_OK, STATUS_UNSUPPORTED = 0x01, 0x02, 0x05
DELAY = 0.1  # с між запитом і відповіддю (OpenMouse: 100 мс)
ATTEMPTS = 6
LINK_SETTLE = 0.15  # бездротовий зв'язок перебудовується після зміни частоти
STORE = 0x01  # VARSTORE; покоління V2 (прапорець n) — NOSTORE 0x00
DPI_MIN, DPI_STEP, DPI_CAP = 100, 50, 0xFFFF
RATES_1K, RATES_8K = (125, 500, 1000), (125, 500, 1000, 2000, 4000, 8000)
ENCODABLE = (125, 250, 500, 1000, 2000, 4000, 8000)

READ_FW = (0x00, 0x81, 0x02)
READ_BATTERY = (0x07, 0x80, 0x02)
READ_DPI = (0x04, 0x85, 0x07)
READ_POLL = (0x00, 0x85, 0x01)
READ_POLL_X = (0x00, 0xC0, 0x02)
WRITE_DPI = (0x04, 0x05, 0x07)
WRITE_POLL = (0x00, 0x05, 0x01)
WRITE_POLL_X = (0x00, 0x40, 0x02)


class RazerError(Exception):
    pass


# ───────────────────────── пакет ─────────────────────────
def checksum(pkt) -> int:
    c = 0
    for b in pkt[2:88]:
        c ^= b
    return c


def encode(cmd: tuple, args=(), tid: int = 0x1F) -> bytes:
    cls, cid, size = cmd
    p = bytearray(PACKET)
    p[1], p[5], p[6], p[7] = tid & 0xFF, size, cls, cid
    args = bytes(b & 0xFF for b in args)[:PACKET - ARGS - 2]
    p[ARGS:ARGS + len(args)] = args
    p[88] = checksum(p)
    return bytes(p)


def decode(pkt, cmd: tuple):
    """Аргументи відповіді; "busy" — миша ще думає; None — пакет зіпсований чи від іншого запиту (запитати
    знову). Відмова миші — RazerError."""
    if pkt is None or len(pkt) != PACKET or pkt[88] != checksum(pkt):
        return None
    st = pkt[0]
    if st == STATUS_BUSY:
        return "busy"
    if st == STATUS_UNSUPPORTED:
        raise RazerError(f"command {cmd[0]:02x}/{cmd[1]:02x} is not supported")
    if st != STATUS_OK:
        raise RazerError(f"command {cmd[0]:02x}/{cmd[1]:02x}: status {st:02x}")
    if pkt[6] != cmd[0] or pkt[7] != cmd[1]:
        if cmd[1] & 0x80:  # читання повторювати безпечно
            return None
        raise RazerError(f"command {cmd[0]:02x}/{cmd[1]:02x} was answered by another command")
    n = min(pkt[5], PACKET - ARGS)
    return bytes(pkt[ARGS:ARGS + n])


def divisor(base: int, hz: int) -> int:
    if hz not in ENCODABLE or base % hz or not 1 <= base // hz <= 0xFF:
        raise RazerError(f"{hz} Hz cannot be encoded")
    return base // hz


# ───────────────────────── моделі ─────────────────────────
def _products() -> dict:
    out = {}
    for line in PRODUCTS.strip().splitlines():
        pid, tid, commit, mx, flags, model = line.split(" ", 5)
        out[int(pid, 16)] = dict(model=model, tid=int(tid, 16), commit=None if commit == "-" else int(commit, 16),
                                 max_dpi=int(mx), wireless="w" in flags, high="h" in flags,
                                 rates=RATES_8K if "8" in flags else RATES_1K, store=0x00 if "n" in flags else STORE,
                                 vendor_iface="v" in flags, verified="t" in flags, probe="p" in flags,
                                 battery="b" in flags)
    return out


_P = None


def product(pid: int):
    global _P
    if _P is None:
        _P = _products()
    return _P.get(pid)


def candidate(vid: int, pid: int, page: int, usage: int) -> bool:
    """Колекція, через яку може йти керування цією мишею."""
    p = product(pid) if vid == VID else None
    return bool(p) and ((page, usage) == (0x01, 0x02) or (p["vendor_iface"] and page >= 0xFF00))


def dpi_ranges(pid: int) -> list:
    return [(DPI_MIN, product(pid)["max_dpi"] // DPI_STEP * DPI_STEP, DPI_STEP)]


# ───────────────────────── миша ─────────────────────────
class Razer:
    """transport: set_feature(bytes90) і get_feature() -> bytes90 | None (обидва — звіт 0)."""

    def __init__(self, transport, pid: int, sleep=time.sleep):
        self.t, self.pid, self.sleep = transport, pid, sleep
        self.p = product(pid)
        if not self.p:
            raise RazerError("unknown model")
        self.high = None  # яку команду частоти миша приймає (для док-станції з'ясовується читанням)

    def request(self, cmd: tuple, args=(), tid=None, attempts: int = ATTEMPTS):
        pkt = encode(cmd, args, self.p["tid"] if tid is None else tid)
        for _try in range(attempts):
            self.t.set_feature(pkt)
            for _read in range(ATTEMPTS):
                self.sleep(DELAY)
                r = decode(self.t.get_feature(), cmd)
                if r == "busy":
                    continue
                if r is None:
                    break  # зіпсований пакет: обмін загубився — надіслати знову
                return r
        raise RazerError("no answer — the mouse may be asleep, out of range or held by Synapse")

    def probe(self) -> bool:
        """Чи відповідає ця колекція (читання прошивки, одна спроба)."""
        try:
            self.request(READ_FW, attempts=1)
            return True
        except RazerError:
            return False

    def name(self) -> str:
        return "Razer " + self.p["model"]

    def dpi(self) -> tuple:
        a = self.request(READ_DPI, [self.p["store"]])
        if len(a) < 5:
            raise RazerError("short DPI reply")
        return (a[1] << 8) | a[2], (a[3] << 8) | a[4]

    def _prefer_high(self) -> bool:
        return self.p["high"] if self.high is None else self.high

    def hz(self):
        """Частота (Гц) або None — миша не відповіла жодною з двох команд."""
        for high in (self._prefer_high(), not self._prefer_high()):
            try:
                a = self.request(READ_POLL_X if high else READ_POLL, [0x00] if high else ())
            except RazerError:
                continue
            d = a[1] if high and len(a) > 1 else (a[0] if a else 0)
            if not d:
                continue
            if self.p["probe"]:
                self.high = high
            return round((8000 if high else 1000) / d)
        return None

    def rates(self) -> list:
        if self.p["probe"] and self.high is not None:
            return list(RATES_8K if self.high else RATES_1K)
        return list(self.p["rates"])

    def battery(self):
        if not self.p["battery"]:
            return None
        try:
            a = self.request(READ_BATTERY)
        except RazerError:
            return None
        return round(a[1] * 100 / 255) if len(a) > 1 else None

    def status(self) -> dict:
        x, _y = self.dpi()
        hz = self.hz()
        return {"name": self.name(), "dpi": x, "hz": hz, "rates": self.rates() if hz else [],
                "dpis": dpi_ranges(self.pid), "battery": self.battery(), "verified": self.p["verified"]}

    def set_dpi(self, x: int, y: int = None) -> tuple:
        y = x if y is None else y
        top = min(self.p["max_dpi"], DPI_CAP)
        for v in (x, y):
            if not isinstance(v, int) or isinstance(v, bool) or not DPI_MIN <= v <= top:
                raise RazerError(f"DPI {v} is out of range")
        self.request(WRITE_DPI, [self.p["store"], x >> 8, x & 0xFF, y >> 8, y & 0xFF, 0, 0])
        return self.dpi()

    def set_hz(self, hz: int, check: bool = True):
        if check and hz not in self.rates():
            raise RazerError(f"{hz} Hz is not supported")
        high = self._prefer_high()
        if high:
            d = divisor(8000, hz)
            self.request(WRITE_POLL_X, [0x00, d])
            if self.p["commit"] is not None:  # частина моделей підтверджує той самий запис з першим байтом 0x01
                self.request(WRITE_POLL_X, [0x01, d], tid=self.p["commit"])
        else:
            self.request(WRITE_POLL, [divisor(1000, hz)])
        if self.p["wireless"]:
            self.sleep(LINK_SETTLE)
        return self.hz()

    def snapshot(self, key: str) -> dict:
        x, y = self.dpi()
        return {"t": "razer", "p": key, "n": "mouse", "dpi": [x, y], "hz": self.hz()}

    def restore(self, rec: dict) -> None:
        if not valid_rec(rec):
            raise RazerError("bad record")
        if rec["hz"] is not None and self.hz() != rec["hz"]:
            if self.set_hz(rec["hz"], check=False) != rec["hz"]:
                raise RazerError("polling rate did not restore")
        x, y = rec["dpi"]
        if self.set_dpi(x, y) != (x, y):
            raise RazerError("DPI did not restore")


def valid_rec(rec: dict) -> bool:
    """Запис відкату з журналу — лише дані: відома модель Razer, DPI і частота в межах."""
    p = rec.get("p") if isinstance(rec, dict) else None
    if not (isinstance(p, str) and len(p) == 9 and p[4] == ":" and p == p.lower() and rec.get("t") == "razer"
            and rec.get("n") == "mouse"):
        return False
    try:
        vid, pid = int(p[:4], 16), int(p[5:], 16)
    except ValueError:
        return False
    dpi, hz = rec.get("dpi"), rec.get("hz")
    return (vid == VID and product(pid) is not None and isinstance(dpi, list) and len(dpi) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) and DPI_MIN <= v <= DPI_CAP for v in dpi)
            and (hz is None or (isinstance(hz, int) and not isinstance(hz, bool) and hz in ENCODABLE)))


# Моделі з OpenMouse (razer/devices.js, AGPL-3.0-or-later): «PID transaction-id commit-id макс.DPI прапорці модель».
# Прапорці: w — бездротова, h — частота командою HyperPolling (дільник 8000), 8 — до 8000 Гц, n — DPI без сховища
# (NOSTORE), v — канал також на колекції виробника, t — перевірено на справжній миші в OpenMouse, p — док-станція
# (команду частоти з'ясовуємо читанням), b — має батарею.
PRODUCTS = """
0015 ff - 8200 v Naga
001f ff - 8200 v Naga Epic
0020 ff - 1800 v Abyssus 1800
0024 ff - 8200 v Mamba 2012 (Wired)
0025 ff - 8200 wvb Mamba 2012
002e ff - 8200 v Naga 2012
002f ff - 8200 v Imperator 2012
0032 ff - 8200 v Ouroboros 2012
0034 ff - 8200 v Taipan
0036 ff - 8200 v Naga Hex (Red)
0037 ff - 6400 v DeathAdder 2013
0038 ff - 1800 v DeathAdder 1800
0039 ff - 8200 wvb Orochi 2013
003e ff - 16000 v Naga Epic Chroma (Wired)
003f ff - 16000 wvb Naga Epic Chroma
0040 ff - 8200 v Naga 2014
0041 ff - 16000 v Naga Hex
0042 ff - 1800 v Abyssus 2014
0043 ff - 16000 v DeathAdder Chroma
0044 ff - 16000 v Mamba (Wired)
0045 ff - 16000 wvb Mamba
0046 ff - 16000 v Mamba Tournament Edition
0048 ff - 8200 v Orochi (Wired)
004c ff - 16000 vt Diamondback Chroma
004f ff - 2000 v DeathAdder 2000
0050 3f - 16000 v Naga Hex V2
0053 ff - 16000 v Naga Chroma
0054 ff - 3500 v DeathAdder 3500
0059 3f - 16000 v Lancehead (Wired)
005a 3f - 16000 wvb Lancehead
005b ff - 5000 v Abyssus V2
005c 3f - 16000 v DeathAdder Elite
005e ff - 2000 v Abyssus 2000
0060 3f - 16000 v Lancehead Tournament Edition
0062 1f - 7200 wvb Atheris
0064 3f - 16000 v Basilisk
0065 3f - 6400 v Basilisk Essential
0067 ff - 16000 v Naga Trinity
006a ff - 7200 v Abyssus Elite (D.Va Edition)
006b ff - 7200 v Abyssus Essential
006c 1f - 16000 v Mamba Elite
006e 3f - 6400 v DeathAdder Essential
006f 3f - 16000 wb Lancehead Wireless
0070 3f - 16000 b Lancehead Wireless (Wired)
0071 3f - 6400 v DeathAdder Essential White Edition
0072 3f - 16000 wb Mamba Wireless
0073 3f - 16000 b Mamba Wireless (Wired)
0077 1f - 16000 wb Pro Click
007a 3f - 20000 b Viper Ultimate (Wired)
007b 3f - 20000 whb Viper Ultimate
007c 3f - 20000 b DeathAdder V2 Pro (Wired)
007d 3f - 20000 whb DeathAdder V2 Pro
0080 1f - 16000 b Pro Click (Wired)
0083 ff - 16000 wb Basilisk X HyperSpeed
0084 3f - 20000 nv DeathAdder V2
0085 1f - 20000 v Basilisk V2
0086 1f - 20000 b Basilisk Ultimate (Wired)
0088 1f - 20000 wb Basilisk Ultimate
008c 3f - 8500 v DeathAdder V2 Mini
008d 1f - 20000 v Naga Left-Handed Edition 2020
008f 1f - 20000 b Naga Pro (Wired)
0090 1f - 20000 wb Naga Pro
0091 ff - 20000 h8v Viper 8KHz
0094 1f - 18000 wvb Orochi V2
0096 1f - 18000 v Naga X
0098 3f - 6400 v DeathAdder Essential (2021)
0099 1f - 26000 v Basilisk V3
009a 1f - 12000 wb Pro Click Mini
009c 1f - 14000 wb DeathAdder V2 X HyperSpeed
009e 1f - 30000 b Viper Mini Signature Edition (Wired)
009f 1f - 30000 wh8b Viper Mini Signature Edition
00a1 1f - 8500 v DeathAdder V2 Lite
00a4 1f - 30000 whtpb Mouse Dock Pro
00a5 1f - 30000 tb Viper V2 Pro
00a6 1f - 30000 whtb Viper V2 Pro
00a7 1f - 30000 tb Naga V2 Pro (Wired)
00a8 1f - 30000 whtb Naga V2 Pro
00aa 1f - 30000 b Basilisk V3 Pro (Wired)
00ab 1f - 30000 whb Basilisk V3 Pro
00af 1f - 30000 b Cobra Pro (Wired)
00b0 1f - 30000 whb Cobra Pro
00b2 1f 1f 30000 h8v DeathAdder V3
00b3 1f ff 30000 wh8vb HyperPolling Wireless Dongle
00b4 1f - 30000 wb Naga V2 HyperSpeed
00b6 1f - 30000 tb DeathAdder V3 Pro (Wired)
00b7 1f - 30000 wtb DeathAdder V3 Pro
00b8 1f - 30000 wtb Viper V3 HyperSpeed
00b9 1f - 18000 wb Basilisk V3 X HyperSpeed
00be 1f - 45000 h8b DeathAdder V4 Pro (Wired)
00bf 1f - 45000 wh8b DeathAdder V4 Pro
00c0 1f - 35000 tb Viper V3 Pro
00c1 1f 1f 35000 wh8tb Viper V3 Pro
00c2 1f - 30000 b DeathAdder V3 Pro (Wired)
00c3 1f - 30000 whb DeathAdder V3 Pro
00c4 1f - 30000 b DeathAdder V3 HyperSpeed (Wired)
00c5 1f - 30000 wb DeathAdder V3 HyperSpeed
00c7 1f - 20000 b Pro Click V2 Vertical Edition (Wired)
00c8 1f - 20000 wb Pro Click V2 Vertical Edition
00cb 1f - 35000 v Basilisk V3 35K
00cc 1f - 35000 b Basilisk V3 Pro 35K (Wired)
00cd 1f - 35000 wh8b Basilisk V3 Pro 35K
00d0 1f - 20000 b Pro Click V2 (Wired)
00d1 1f - 20000 wb Pro Click V2
00d3 1f - 18000 b Basilisk Mobile (Wired)
00d4 1f - 18000 wb Basilisk Mobile
00d6 1f - 35000 b Basilisk V3 Pro 35K Phantom Green (Wired)
00d7 1f - 35000 wh8b Basilisk V3 Pro 35K Phantom Green
00de 1f - 35000 vb Viper V3 Pro SE (Wired)
00df 1f - 35000 wvb Viper V3 Pro SE
00ef 1f - 45000 h8b DeathAdder V4 Pro Carbon Fiber Edition (Wired)
00f0 1f - 45000 wh8b DeathAdder V4 Pro Carbon Fiber Edition
"""
