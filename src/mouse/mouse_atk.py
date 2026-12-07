"""
OptimaX — миші ATK / VXE (USB VID 0x373B): частота опитування й DPI через пам'ять миші (EEPROM). 7.4.

Протокол перенесено з OpenMouse — https://github.com/OpenMouse-Project/openmouse, пакет @openmouse/protocol 0.62.0
(drivers/atk/hid.js, atk/index.js, endgame-gear/wireless.js, drivers/atk/products.js і
drivers/atk/device-catalog.generated.js — його таблиця моделей нижче, CATALOG), © OpenMouse contributors,
GNU AGPL-3.0-or-later. OptimaX із 7.4 — теж AGPL-3.0-or-later.

Як це влаштовано:
• Службова колекція HID UsagePage 0xFF02 / Usage 0x0002; кадр — звіт 0x08 із 16 байтів:
  [команда, 0, адреса hi, адреса lo, довжина, дані…, контрольна сума], сума = 0x55 − (0x08 + перші 15 байтів).
  0x08 — прочитати EEPROM, 0x07 — записати, 0x10 — CID/MID (номер моделі).
• 0x0000: пари «значення, 0x55 − значення»: частота опитування, кількість ступенів DPI, активний ступінь.
  0x000C + 4·n (PAW3955 — 0x1B00 + 6·n): ступінь DPI n; кодування X/Y залежить від сенсора (SENSORS).
• Кожен запис підтверджується читанням. Відкат — сирі байти, що були в миші до OptimaX (пара частоти й рядки
  ступенів DPI), записані назад і перевірені читанням: не залежить від того, чи правильно ми знаємо сенсор.
Не підтримується (лишається для OpenMouse): VXE R1 через приймач 0x1085 і приймачі Compx (VID 0x3554) — частота
там живе в іншому рядку; DPI — лише коли сенсор відомий (без нього кодування було б здогадкою).
"""
from __future__ import annotations

import math
import re
import time

VID = 0x373B
PAGE, USAGE = 0xFF02, 0x0002
REPORT_ID = 0x08
FRAME = 16
REPORT_LEN = 1 + FRAME  # ідентифікатор звіту + кадр
DATA_OFFSET = 5
MAX_DATA = 10
CMD_WRITE, CMD_READ, CMD_CIDMID = 0x07, 0x08, 0x10
TOTAL = 0x55
REPLY_TIMEOUT = 0.5  # с, як в OpenMouse
WRITE_SETTLE = 0.01
CIDMID_TRIES = 3
REG_SYSTEM, SYSTEM_LEN = 0x0000, 6
DPI_BASE, PAW3955_BASE = 0x000C, 0x1B00
MAX_STAGES = 6
EXCLUDED_PIDS = (0x1085,)  # VXE R1 SE/SE+ через приймач: частота в «живому» рядку 0x0070 — не перенесено
RX_1K_PIDS = (0x101A,)  # приймач ATK 1K: більше 1000 Гц він не передає, навіть якщо миша зберегла 8K
POLLING = {0x08: 125, 0x04: 250, 0x02: 500, 0x01: 1000, 0x10: 2000, 0x20: 4000, 0x40: 8000}

SENSORS = {
    "PAW3950Ultra": dict(family="ultra", lo=10, hi=42000),
    "PAW3950": dict(family="step50", lo=50, hi=36000),
    "PAW3950DM": dict(family="step50", lo=50, hi=36000),
    "PAW3395Ultra": dict(family="step50", lo=100, hi=30000),
    "PAW3395": dict(family="step50", lo=100, hi=30000),
    "PAW3395SE": dict(family="paw3395se", lo=200, hi=18000),
    "PAW3315": dict(family="stepped", lo=200, hi=16000, xs=100, ys=100),
    "PAW3311": dict(family="stepped", lo=200, hi=15000, xs=100, ys=100),
    "PAW3320": dict(family="stepped", lo=200, hi=4000, xs=39, ys=38),
    "CORE26K": dict(family="step50", lo=50, hi=26000),
    "PAW3955Master": dict(family="paw3955master", lo=50, hi=40000),
}
_SE_INVALID = {7, 13, 20, 26, 33, 40, 46, 53, 60, 66, 73, 80, 86, 93, 100, 106, 113, 120, 126, 133, 140, 146, 153,
               160, 166, 173, 180, 186, 193, 200, 206, 213, 220, 226, 233}
_SE_CODES = [c for c in range(1, 236) if c not in _SE_INVALID]

# Моделі з перевіреною ідентичністю за відповіддю CID/MID (products.js, ATK_PRODUCTS; родина R1 — лише через
# приймачі, яких ми не підтримуємо, тож тут її немає). max_hz — стеля частоти моделі.
PRODUCTS = {
    "1,8": ("ATK F1 Ultimate 2.0", "PAW3950Ultra", None),
    "1,31": ("ATK A9 Mini +", "PAW3955Master", None),
    "1,52": ("ATK A9 Mini +", "PAW3955Master", None),
    "2,39": ("ATK X1 Pro Max", "PAW3950", None),
    "2,83": ("ATK A9 Plus Nearlink", "PAW3395", 1000),
}


class AtkError(Exception):
    pass


# ───────────────────────── кадр ─────────────────────────
def checksum(first15) -> int:
    return (TOTAL - ((REPORT_ID + sum(b & 0xFF for b in first15)) & 0xFF)) & 0xFF


def frame(cmd: int, data=()) -> bytes:
    """16 байтів: команда, до 14 байтів даних, контрольна сума."""
    f = [cmd & 0xFF] + [b & 0xFF for b in list(data)[:14]]
    f += [0] * (15 - len(f))
    return bytes(f + [checksum(f)])


def frame_ok(f) -> bool:
    return len(f) == FRAME and f[15] == checksum(f[:15])


def pair(v: int) -> list:
    return [v & 0xFF, (TOTAL - (v & 0xFF)) & 0xFF]


def _round(x: float) -> int:
    return int(math.floor(x + 0.5))  # як Math.round у JavaScript (половина — вгору)


# ───────────────────────── кодування ступеня DPI ─────────────────────────
def _enc_ultra(dpi: int):
    v, doubled = dpi, 0
    if v > 30000:
        doubled, v = 1, _round(v / 2)
    if v <= 10000:
        code = v // 10 - 1
        return code & 0xFF, ((code >> 8) << 2) | doubled
    code = (v - 10050) // 50
    return code & 0xFF, ((code >> 8) << 2) | 2 | doubled


def _dec_ultra(byte: int, nib: int):
    code = (((nib >> 2) & 3) << 8) | (byte & 0xFF)
    base = 10050 + code * 50 if nib & 2 else (code + 1) * 10
    return base * 2 if nib & 1 else base


def _enc_step50(dpi: int):
    doubled = dpi > 30000
    count = _round(dpi / (100 if doubled else 50)) - 1
    return count & 0xFF, (((count >> 8) & 3) << 2) | (1 if doubled else 0)


def _dec_step50(byte: int, nib: int):
    dpi = ((byte & 0xFF) | (((nib >> 2) & 3) << 8)) * 50 + 50
    return dpi * 2 if nib & 1 else dpi


def _enc_se(dpi: int):
    doubled = dpi > 10000
    if doubled and dpi % 2:
        return None
    base = dpi // 2 if doubled else dpi
    if base < 50 or base > 10000 or base % 50:
        return None
    return _SE_CODES[base // 50 - 1], 2 if doubled else 0


def _dec_se(byte: int, nib: int):
    if nib & ~2:
        return None
    try:
        base = (_SE_CODES.index(byte & 0xFF) + 1) * 50
    except ValueError:
        return None
    if nib & 2:
        return base * 2 if base > 5000 else None
    return base


def _row4(ex, ey) -> list:
    mode = ((ey[1] & 0x0F) << 4) | (ex[1] & 0x0F)
    s = (ex[0] + ey[0] + mode) & 0xFF
    return [ex[0], ey[0], mode, (TOTAL - s) & 0xFF]


def stage_len(sensor) -> int:
    return 6 if sensor and SENSORS[sensor]["family"] == "paw3955master" else 4


def dpi_ranges(sensor) -> list:
    """Допустимі DPI як [(від, до, крок)] — у формі, якою OptimaX описує й миші Logitech."""
    p = SENSORS[sensor]
    fam, lo, hi = p["family"], p["lo"], p["hi"]
    if fam == "ultra":
        return [(lo, 10000, 10), (10050, 30000, 50), (30100, hi, 100)]
    if fam == "paw3395se":
        return [(lo, 10000, 50), (10100, hi, 100)]
    if fam == "paw3955master":
        return [(lo, hi, 10)]
    if fam == "stepped":
        st = p["xs"]
        return [(lo, lo + (hi - lo) // st * st, st)]
    out = [(lo, min(hi, 30000), 50)]
    return out + [(30100, hi, 100)] if hi > 30000 else out


def dpi_ok(sensor, v) -> bool:
    if not isinstance(v, int) or isinstance(v, bool) or sensor not in SENSORS:
        return False
    p = SENSORS[sensor]
    if p["family"] == "stepped" and p["xs"] != p["ys"]:
        return False  # однакове X і Y на сітках 39 / 38 (PAW3320) — лише найменше значення; не пропонуємо
    return any(lo <= v <= hi and (v - lo) % st == 0 for lo, hi, st in dpi_ranges(sensor))


def pack_stage(sensor, x: int, y: int = None):
    """Рядок ступеня DPI для цього сенсора; None — значення сенсор не приймає."""
    y = x if y is None else y
    if not (dpi_ok(sensor, x) and dpi_ok(sensor, y)):
        return None
    p = SENSORS[sensor]
    fam = p["family"]
    if fam == "paw3955master":
        row = [(x - 1) & 0xFF, ((x - 1) >> 8) & 0xFF, (y - 1) & 0xFF, ((y - 1) >> 8) & 0xFF, 0]
        return row + [(TOTAL - (sum(row) & 0xFF)) & 0xFF]
    if fam == "stepped":
        def enc(v, st):
            c = _round((v - p["lo"]) / st)
            return c & 0xFF, ((c >> 8) & 3) << 2
        return _row4(enc(x, p["xs"]), enc(y, p["ys"]))
    enc = {"paw3395se": _enc_se, "step50": _enc_step50}.get(fam, _enc_ultra)
    ex, ey = enc(x), enc(y)
    return None if ex is None or ey is None else _row4(ex, ey)


def unpack_stage(sensor, data):
    """(x, y) або None: не зійшлася сума чи значення, якого цей сенсор не видає."""
    data = list(data)
    fam = SENSORS[sensor]["family"]
    if fam == "paw3955master":
        if len(data) < 6 or sum(data[:6]) & 0xFF != TOTAL:
            return None
        x = (data[0] | (data[1] << 8)) + 1
        y = (data[2] | (data[3] << 8)) + 1
        return (x * 2 if data[4] & 0x01 else x), (y * 2 if data[4] & 0x10 else y)
    if len(data) < 4 or sum(data[:4]) & 0xFF != TOTAL:
        return None
    nx, ny = data[2] & 0x0F, (data[2] >> 4) & 0x0F
    if fam == "stepped":
        p = SENSORS[sensor]

        def dec(b, n, st):
            return p["lo"] + ((b & 0xFF) | (((n >> 2) & 3) << 8)) * st
        return dec(data[0], nx, p["xs"]), dec(data[1], ny, p["ys"])
    dec = {"paw3395se": _dec_se, "step50": _dec_step50}.get(fam, _dec_ultra)
    x, y = dec(data[0], nx), dec(data[1], ny)
    return None if x is None or y is None else (x, y)


# ───────────────────────── модель і сенсор ─────────────────────────
def _catalog() -> list:
    out = []
    for line in CATALOG.strip().splitlines():
        key, cm, sensor, model = line.split(" ", 3)
        vid, pid = (int(x, 16) for x in key.split(":"))
        out.append((vid, pid, cm, sensor, model))
    return out


_CAT = None


def catalog() -> list:
    global _CAT
    if _CAT is None:
        _CAT = _catalog()
    return _CAT


def catalog_entry(vid: int, pid: int, cidmid=None):
    """products.js atkCatalogDevice: за USB-кодом (кілька моделей на коді — уточнює CID/MID); інакше за CID/MID,
    лише якщо така пара в каталозі одна й того самого виробника (нумерація CID/MID у кожного своя)."""
    hits = [e for e in catalog() if e[0] == vid and e[1] == pid]
    if len(hits) == 1:
        return hits[0]
    if hits:
        return next((e for e in hits if cidmid and e[2] == cidmid), None)
    if not cidmid:
        return None
    by = [e for e in catalog() if e[2] == cidmid]
    return by[0] if len(by) == 1 and by[0][0] == vid else None


def resolve(vid: int, pid: int, cidmid=None) -> dict:
    """{"name", "sensor", "max_hz"} — що відомо про модель; сенсор None — DPI не чіпаємо."""
    prod = PRODUCTS.get(cidmid) if vid == VID and cidmid else None
    e = catalog_entry(vid, pid, cidmid)
    # 7.5.1: CID/MID у різних моделей буває однаковий (1,8 — і F1 Ultimate 2.0, і ZERO +). Якщо каталог знає саме цю
    # пару «USB-код + CID/MID» з іншим сенсором — вірити каталогу: інакше DPI писався б у чужу розкладку пам'яті.
    # Чужий приймач (USB-код іншої моделі, CID/MID не збігся) — як і раніше, вирішує CID/MID миші
    if prod and not (e and e[0] == vid and e[1] == pid and e[2] == cidmid and e[3] in SENSORS
                     and e[3] != prod[1]):
        return {"name": prod[0], "sensor": prod[1], "max_hz": prod[2]}
    sensor = e[3] if e and e[3] in SENSORS else None
    if sensor is None and cidmid:  # приймач має свій USB-код: сенсор — якщо в усіх моделей із цим CID/MID він один
        same = [x for x in catalog() if x[2] == cidmid]
        kinds = {x[3] if x[3] in SENSORS else None for x in same}
        if any(x[0] == vid for x in same) and len(kinds) == 1:
            sensor = kinds.pop()
    return {"name": e[4] if e else None, "sensor": sensor, "max_hz": None}


def supported(vid: int, pid: int, page: int, usage: int, out_len: int) -> bool:
    return vid == VID and pid not in EXCLUDED_PIDS and page == PAGE and usage == USAGE and out_len >= REPORT_LEN


def rates(pid: int, max_hz=None) -> list:
    top = min(x for x in (max_hz, 1000 if pid in RX_1K_PIDS else None, 8000) if x)
    return sorted(hz for hz in POLLING.values() if hz <= top)


# ───────────────────────── миша ─────────────────────────
class Atk:
    """Розмова з мишею ATK. transport: write(bytes) і read(timeout) -> bytes | None (звіт із ідентифікатором)."""

    def __init__(self, transport, vid: int, pid: int, out_len: int = REPORT_LEN, product: str = ""):
        self.t, self.vid, self.pid = transport, vid, pid
        self.out_len = max(out_len, REPORT_LEN)
        self.product = product or ""
        self._id = None

    def _exchange(self, f: bytes, match) -> bytes:
        self.t.write((bytes([REPORT_ID]) + f).ljust(self.out_len, b"\x00"))
        end = time.monotonic() + REPLY_TIMEOUT
        while True:
            left = end - time.monotonic()
            if left <= 0:
                raise AtkError("timeout")
            r = self.t.read(left)
            if not r or r[0] != REPORT_ID or len(r) < REPORT_LEN:
                continue  # інші звіти
            reply = bytes(r[1:REPORT_LEN])
            if match(reply):
                return reply

    def read(self, addr: int, n: int) -> bytes:
        if not 1 <= n <= MAX_DATA:
            raise AtkError("bad length")
        hi, lo = (addr >> 8) & 0xFF, addr & 0xFF
        # частина прошивок відповідає на читання кодом запису
        f = self._exchange(frame(CMD_READ, [0, hi, lo, n]),
                           lambda r: r[0] in (CMD_READ, CMD_WRITE) and r[1] == 0 and frame_ok(r)
                           and r[2] == hi and r[3] == lo and r[4] >= n)
        return f[DATA_OFFSET:DATA_OFFSET + n]

    def write(self, addr: int, data) -> None:
        data = [b & 0xFF for b in data]
        if not 1 <= len(data) <= MAX_DATA:
            raise AtkError("bad length")
        self.t.write((bytes([REPORT_ID]) + frame(CMD_WRITE, [0, (addr >> 8) & 0xFF, addr & 0xFF, len(data)] + data))
                     .ljust(self.out_len, b"\x00"))
        time.sleep(WRITE_SETTLE)

    def identify(self) -> dict:
        if self._id is None:
            cm = None
            for _try in range(CIDMID_TRIES):
                try:
                    r = self._exchange(frame(CMD_CIDMID), lambda f: f[0] == CMD_CIDMID and f[4] >= 2)
                    cm = f"{r[DATA_OFFSET]},{r[DATA_OFFSET + 1]}"
                    break
                except AtkError:
                    continue  # бездротова миша могла не встигнути відповісти
            self._id = dict(resolve(self.vid, self.pid, cm), cidmid=cm)
        return self._id

    def name(self) -> str:
        n = self.identify()["name"]
        if n:
            return n
        p = self.product.strip()
        return p if not p or p.lower().startswith(("atk", "vxe")) else "ATK " + p

    def sensor(self):
        return self.identify()["sensor"]

    def rates(self) -> list:
        return rates(self.pid, self.identify()["max_hz"])

    def stage_addr(self, i: int) -> int:
        s = self.sensor()
        return (PAW3955_BASE if stage_len(s) == 6 else DPI_BASE) + i * stage_len(s)

    def system(self) -> bytes:
        return self.read(REG_SYSTEM, SYSTEM_LEN)

    @staticmethod
    def stages(system) -> tuple:
        """(кількість ступенів, активний)."""
        count = min(max(system[2], 1), MAX_STAGES)
        return count, min(system[4], count - 1)

    def hz(self, system=None):
        hz = POLLING.get((system or self.system())[0])
        return min(hz, 1000) if hz and self.pid in RX_1K_PIDS else hz

    def dpi(self, system=None):
        s = self.sensor()
        if not s:
            return None
        _n, i = self.stages(system or self.system())
        st = unpack_stage(s, self.read(self.stage_addr(i), stage_len(s)))
        return st[0] if st else None

    def status(self) -> dict:
        system = self.system()
        s = self.sensor()
        return {"name": self.name(), "hz": self.hz(system), "dpi": self.dpi(system), "sensor": s,
                "rates": self.rates(), "dpis": dpi_ranges(s) if s else []}

    def set_hz(self, hz: int):
        if hz not in self.rates():
            raise AtkError(f"{hz} Hz is not supported")
        code = next(c for c, v in POLLING.items() if v == hz)
        self.write(REG_SYSTEM, pair(code))
        return self.hz()

    def set_dpi(self, dpi: int):
        s = self.sensor()
        if not s:
            raise AtkError("unknown sensor")
        row = pack_stage(s, dpi)
        if row is None:
            raise AtkError(f"{dpi} DPI is not supported by {s}")
        _n, i = self.stages(self.system())
        self.write(self.stage_addr(i), row)
        return unpack_stage(s, self.read(self.stage_addr(i), stage_len(s)))  # (x, y), що в миші тепер

    def active_addr(self) -> int:
        return self.stage_addr(self.stages(self.system())[1])

    def snapshot(self, key: str) -> dict:
        """Запис відкату: сирі байти пари частоти й усіх ступенів DPI — те, що зараз у пам'яті миші."""
        system = self.system()
        n, _i = self.stages(system)
        size = stage_len(self.sensor())
        rows = [[self.stage_addr(i), list(self.read(self.stage_addr(i), size))] for i in range(n)]
        # 7.4: хто саме ця миша (CID/MID і сенсор): на тому самому приймачі може опинитися інша модель з іншою
        # розкладкою пам'яті — їй байти цього знімка писати не можна
        ident = self.identify()
        return {"t": "atk", "p": key, "n": "mouse", "poll": list(system[:2]), "rows": rows,
                "cm": ident.get("cidmid"), "s": ident.get("sensor")}

    def same_mouse(self, rec: dict) -> bool:
        """Чи під'єднана та сама миша, що в знімку (CID/MID, сенсор, довжина рядка ступеня)."""
        ident = self.identify()
        # 7.5.1: CID/MID буває не прочитано (бездротова миша не відповіла) — тоді порівнюємо лише те, що відомо в обох
        if "cm" in rec:
            if rec.get("cm") and ident.get("cidmid") and rec["cm"] != ident["cidmid"]:
                return False
            if rec.get("s") and ident.get("sensor") and rec["s"] != ident["sensor"]:
                return False
        size = stage_len(self.sensor())
        return all(len(data) == size and addr in {self.stage_addr(i) for i in range(MAX_STAGES)}
                   for addr, data in rec.get("rows") or [])

    def restore(self, rec: dict) -> None:
        """Записати знімок назад і перевірити читанням (не зійшлося — помилка, запис лишається в журналі)."""
        if not valid_rec(rec):
            raise AtkError("bad record")
        if not self.same_mouse(rec):
            raise AtkError("another mouse is connected now")
        self.write(REG_SYSTEM, rec["poll"])
        for addr, data in rec["rows"]:
            self.write(addr, data)
        if list(self.system()[:2]) != rec["poll"]:
            raise AtkError("polling rate did not restore")
        for addr, data in rec["rows"]:
            if list(self.read(addr, len(data))) != data:
                raise AtkError(f"DPI row 0x{addr:04x} did not restore")


def _byte_list(v, n: int) -> bool:
    return (isinstance(v, list) and len(v) == n
            and all(isinstance(b, int) and not isinstance(b, bool) and 0 <= b <= 255 for b in v))


_CM_RE = re.compile(r"\d{1,3},\d{1,3}")
_SENSOR_RE = re.compile(r"[A-Za-z0-9 ._+\-]{1,40}")
ROW_ADDRS = {DPI_BASE + 4 * i: 4 for i in range(MAX_STAGES)}
ROW_ADDRS.update({PAW3955_BASE + 6 * i: 6 for i in range(MAX_STAGES)})


def valid_rec(rec: dict) -> bool:
    """Запис відкату з журналу — лише дані: миша ATK, пара частоти з відомим кодом і рядки DPI лише за адресами
    ступенів (жодної іншої адреси EEPROM журнал записати не може)."""
    p = rec.get("p") if isinstance(rec, dict) else None
    if not (isinstance(p, str) and len(p) == 9 and p[4] == ":" and rec.get("t") == "atk" and rec.get("n") == "mouse"):
        return False
    try:
        vid, pid = int(p[:4], 16), int(p[5:], 16)
    except ValueError:
        return False
    if vid != VID or pid in EXCLUDED_PIDS or p != p.lower():
        return False
    poll, rows = rec.get("poll"), rec.get("rows")
    if not (_byte_list(poll, 2) and poll[0] in POLLING and isinstance(rows, list) and len(rows) <= MAX_STAGES):
        return False
    cm, sensor = rec.get("cm"), rec.get("s")  # 7.4: хто ця миша (необов'язково в старих записах)
    if cm is not None and not (isinstance(cm, str) and _CM_RE.fullmatch(cm)):
        return False
    if sensor is not None and not (isinstance(sensor, str) and _SENSOR_RE.fullmatch(sensor)):
        return False
    seen = set()
    for r in rows:
        if not (isinstance(r, list) and len(r) == 2 and isinstance(r[0], int) and not isinstance(r[0], bool)):
            return False
        addr, data = r
        if addr not in ROW_ADDRS or addr in seen or not _byte_list(data, ROW_ADDRS[addr]):
            return False
        seen.add(addr)
    return True


# Таблиця моделей ATK HUB з OpenMouse (drivers/atk/device-catalog.generated.js, AGPL-3.0-or-later):
# «VID:PID CID,MID сенсор модель».
CATALOG = """
3554:f502 2,1 PAW3395 ATK Dragonfly F1 PRO
3554:f506 2,3 PAW3395 ATK Dragonfly F1 PRO MAX
3554:f506 2,48 PAW3395 ATK Dragonfly F1 PRO MAX Elden
3554:f506 2,5 PAW3395 ATK Dragonfly F1 MOBA
3554:f506 2,52 PAW3395 ATK Dragonfly F1 PRO MAX JOJO
3554:f50a 2,19 PAW3395 ATK Dragonfly F1S
3554:f50a 2,20 PAW3395 ATK Dragonfly Dragonfly F1S
3554:f58c 2,27 PAW3395 VXE R1 PRO MAX
3554:f58c 2,7 PAW3395 VXE R1 PRO
3554:f58f 2,11 PAW3395 VXE R1
3554:f58f 2,29 PAW3395SE VXE R1SE
3554:f58f 2,31 PAW3395SE VXE R1SE+
373b:1014 2,36 PAW3950 ATK F1 PRO
373b:1015 2,37 PAW3950 ATK F1 PRO MAX
373b:1016 2,38 PAW3950 ATK X1 PRO
373b:1017 2,39 PAW3950 ATK X1 PRO MAX
373b:1018 2,40 PAW3950 ATK Z1 PRO
373b:1019 2,41 PAW3950 ATK Z1 PRO MAX
373b:102e 2,42 PAW3950Ultra ATK F1 Ultimate
373b:102f 2,43 PAW3950Ultra ATK X1 Ultra
373b:1030 2,44 PAW3950Ultra ATK FIERCE X
373b:103c 2,45 PAW3950Ultra ATK F1 Ultra
373b:103d 2,46 PAW3950Ultra ATK X1 Ultimate
373b:103e 2,47 PAW3950 MAD R MAJOR
373b:103f 2,49 PAW3395 MAD R
373b:1045 2,50 PAW3950Ultra ATK F1 EXTREME
373b:104a 2,53 PAW3950Ultra ATK Z1 Ultra
373b:104b 2,54 PAW3395 MAD R +
373b:104c 2,55 PAW3950 MAD R MAJOR+
373b:105b 2,56 PAW3950Ultra ATK F1 LEVIATAN
373b:1065 2,57 PAW3395SE VXE R1 NK
373b:1066 2,57 PAW3395SE VXE R1 NK
373b:1084 2,63 PAW3311 VXE R1S+
373b:1086 2,64 PAW3950 ATK U2 MINI
373b:1087 2,65 PAW3950Ultra ATK U2 Ultimate
373b:10ac 2,66 PAW3950 ATK U2 Ultra
373b:10c7 2,67 PAW3395SE VXE R1 NK
373b:10c8 2,67 PAW3395SE VXE R1 NK
373b:10d8 1,1 PAW3395 ATK X1
373b:10e7 2,72 PAW3311 VXE V3 NK
373b:10e8 2,73 PAW3395SE VXE V3 PRO NK
373b:10e9 2,70 PAW3950Ultra ATK X1 EXTREME
373b:10ec 2,1 PAW3395Ultra ATK U2 Pro
373b:10fd 2,108 PAW3950 ATK Y9 PRO MAX
373b:1106 2,76 PAW3395 ATK X1 S NK
373b:1107 2,77 PAW3395SE ATK X1 SE NK
373b:110d 2,78 PAW3395 ATK U2 Plus NK
373b:110e 2,79 PAW3395SE ATK U2 NK
373b:1115 2,83 PAW3395 ATK A9 Plus NK
373b:1116 2,84 PAW3395SE ATK A9 NK
373b:1117 2,85 PAW3395Ultra ATK A9 Pro Max
373b:1119 2,87 PAW3950Ultra ATK A9 Ultra
373b:112d 2,2 PAW3395Ultra ATK A9 Pro
373b:112e 2,3 PAW3395Ultra ATK Y9 Pro
373b:1135 2,88 PAW3311 ATK A9 SE NK
373b:113e 2,89 PAW3395 ATK X1 Lite
373b:113f 2,90 PAW3395SE ATK X1E
373b:1147 0,0 PAW3395Ultra ATK A9 PRO MAX
373b:1149 2,92 PAW3311 ATK U2 SE NK
373b:114a 2,93 PAW3395 DRAGONFLY F1 V2 Plus NK
373b:114b 2,94 PAW3395SE DRAGONFLY F1 V2 NK
373b:114c 2,95 PAW3311 DRAGONFLY F1 V2 SE NK
373b:1154 1,1 PAW3950Ultra ATK ZERO
373b:1157 2,99 PAW3395SE ATK A9
373b:1158 2,100 PAW3395Ultra ATK U2 Pro Max
373b:115b 2,96 PAW3395 ATK Y9 Plus NK
373b:115c 2,97 PAW3395SE ATK Y9 NK
373b:115d 2,98 PAW3311 ATK Y9 SE NK
373b:1175 4,2 PAW3395Ultra DRAGONFLY F1 V2 Pro
373b:11a0 2,107 PAW3395SE ATK A9 X
373b:11a6 1,2 PAW3950Ultra ATK Duckbill Ultra
373b:11aa 2,109 PAW3395SE ATK U2
373b:11ab 2,110 PAW3395Ultra DRAGONFLY F1 V2 PRO MAX
373b:11b6 1,3 PAW3950Ultra ATK A9 Ultimate
373b:11cc 1,4 PAW3950Ultra ATK ZERO EX
373b:11cf 1,5 PAW3950Ultra ATK Y9 Ultimate
373b:11d2 2,114 PAW3395 VXE R1 UlTRA
373b:11db 2,1 PAW3395Ultra ATK A9 Pro Max 2.0 NK
373b:11dd 1,6 PAW3395Ultra ATK A9 Ultra Max 2.0
373b:11e3 1,7 PAW3950Ultra ATK F1 EXTREME 2.0
373b:11e4 1,8 PAW3950Ultra ATK F1 Ultimate 2.0
373b:11e5 1,9 PAW3950Ultra ATK X1 EXTREME 2.0
373b:11e7 1,10 PAW3950Ultra ATK X1 Ultimate 2.0
373b:11ec 1,11 PAW3395Ultra ATK X1 Ultra Max 2.0
373b:11ed 1,12 PAW3395Ultra ATK F1 Ultra Max 2.0
373b:11f0 1,13 PAW3950Ultra ATK F1 LEVIATAN 2.0
373b:11f2 1,15 PAW3395Ultra ATK A9 Ultra Max 2.0 Tri-Mode
373b:11f3 2,115 PAW3950Ultra ATK A9 NB ULTRA
373b:11f5 1,16 PAW3950Ultra ATK U2 Ultimate 2.0
373b:11f6 1,17 PAW3950Ultra ATK U2 Mini 2.0
373b:11f7 1,18 PAW3395Ultra ATK U2 Ultra Max 2.0
373b:11f9 1,20 PAW3395Ultra VXE R1 Ultra
373b:1201 1,19 PAW3950Ultra ATK Z1 Ultimate 2.0
373b:120a 1,21 PAW3950Ultra ATK A9 Air
373b:120b 1,22 PAW3950Ultra ATK X1 EXTREME GT
373b:120d 1,23 PAW3950Ultra ATK Ghost EXTREME
373b:120e 1,24 PAW3950Ultra ATK Ghost Ultimate
373b:1211 1,2 PAW3950Ultra ATK A9 Ultimate 3.0
373b:1213 2,5 PAW3311 VXE V3 NK
373b:1214 2,6 PAW3395SE VXE V3 PRO NK
373b:1215 2,7 PAW3395Ultra VXE V3 Plus
373b:121f 2,117 PAW3311 VXE R1 S NK
373b:1222 2,2 PAW3311 ATK A9 SE NK
373b:1223 2,3 PAW3395SE ATK A9 NK
373b:1224 2,4 PAW3395Ultra ATK A9 Plus NK
373b:1230 1,25 PAW3950Ultra ATK Duckbill EXTREME
373b:123a 1,3 PAW3950Ultra ATK Ghost Ultimate
373b:1245 2,120 PAW3395SE ATK A9 NB
373b:1248 2,121 PAW3315 VXE X3
373b:1249 2,122 PAW3395SE VXE X3 Pro
373b:124a 2,123 PAW3395SE VXE X3 Turbo
373b:124c 2,8 PAW3395SE VXE R1 NK
373b:124d 2,9 PAW3311 VXE R1 S NK
373b:124e 1,26 PAW3950Ultra ATK ZERO
373b:1251 1,4 PAW3955Master ATK A9 Mini +
373b:1256 1,27 PAW3950Ultra ATK A9 Mini
373b:125a 1,28 PAW3950Ultra ATK A9 Mini
373b:1263 2,13 PAW3950Ultra ATK A9 Plus NK
373b:1264 2,14 PAW3950Ultra ATK A9 Pro Max 2.0 NK
373b:1266 1,30 PAW3950Ultra ATK X EXTREME
373b:1268 1,16 PAW3950Ultra ATK A9 Mini
373b:1269 1,31 PAW3955Master ATK A9 Mini +
373b:126c 2,124 PAW3950Ultra ATK U2 Plus NK
373b:126d 2,128 PAW3950Ultra ATK U2 Pro Max
373b:126e 1,33 PAW3950Ultra ATK F1 Ultra Max 2.0
373b:126f 1,38 PAW3950Ultra ATK A9 Ultra Max 2.0
373b:1270 1,37 PAW3950Ultra ATK A9 Ultra Max 2.0 Tri-Mode
373b:1271 2,127 PAW3950Ultra VXE R1
373b:1272 2,125 PAW3950Ultra VXE R1 PRO
373b:1273 2,126 PAW3950Ultra VXE R1 PRO MAX
373b:1274 1,32 PAW3950Ultra ATK X1 Ultra Max 2.0
373b:127b 2,15 CORE26K VXE V3 PRO Max
373b:127c 1,42 PAW3955Master ATK X1 Air +
373b:127e 1,39 PAW3955Master ATK A9 Ultimate +
373b:127f 1,40 PAW3955Master ATK A9 Air +
373b:1282 `${Rt.WAIZOWL},1` PAW3950Ultra ATK Duckbill ELITE
373b:1285 1,45 PAW3955Master ATK X1 EXTREME 2.0 +
373b:1286 1,46 PAW3955Master ATK X1 Ultimate 2.0 +
373b:1287 1,9 PAW3955Master ATK A9 Ultimate +
373b:1288 1,6 PAW3955Master ATK A9 Air +
373b:1289 1,47 PAW3955Master ATK ZERO EX +
373b:128a 1,48 PAW3955Master ATK Ghost EXTREME +
373b:128b 1,49 PAW3955Master ATK Ghost Ultimate +
373b:128c 1,50 PAW3955Master ATK U2 Ultimate 2.0 +
373b:128d 1,51 PAW3955Master ATK U2 Mini 2.0 +
373b:128e 1,52 PAW3955Master ATK A9 Mini +
373b:128f 1,7 PAW3950Ultra ATK A9 Ultra Max 2.0 +
373b:1292 1,53 PAW3955Master ATK A9 Ultimate +
373b:1293 1,54 PAW3955Master ATK A9 Air +
373b:1296 1,55 PAW3955Master ATK PHANTOM ULTIMATE
373b:1299 2,16 PAW3395SE ATK X1 SE Nearlink
373b:129a 2,17 PAW3950Ultra VXE R1 PRO MAX 2.0 NK
373b:129b 1,58 PAW3955Master ATK F1 V3 EXTREME +
373b:129c 1,59 PAW3955Master ATK F1 Ultimate 2.0 +
373b:129d 1,60 PAW3955Master ATK F1 V3 LEVIATAN +
373b:129e 1,8 PAW3955Master ATK ZERO +
373b:12a2 1,61 PAW3955Master ATK X1 Air +
373b:12a7 1,62 PAW3955Master ATK F1 V3 ULTIMATE +
373b:12a8 1,63 PAW3955Master ATK F1 V3 ULTIMATE +
373b:12a9 1,64 PAW3955Master ATK F1 V3 ULTIMATE +
373b:12ab 2,129 PAW3955Master ATK A9 NB ULTRA +
373b:12af 1,66 PAW3955Master ATK Y9 Ultimate +
373b:12b0 1,67 PAW3955Master ATK Z1 Ultimate 2.0 +
373b:12b1 2,19 PAW3315 VXE R2 SE NK
373b:12b3 1,75 PAW3955Master ATK A9 Ultimate Silent
373b:12b4 1,76 PAW3955Master ATK X1 Ultimate 2.0 Silent
373b:12bf 2,130 PAW3395SE VXE R1SE+ Silent
373b:12c6 1,71 PAW3955Master ATK A9 Wireless Charging
373b:12ce 1,10 PAW3955Master ATK PHANTOM ULTIMATE
373b:12d0 2,20 PAW3950Ultra ATK A9 NB ULTRA
373b:12d2 2,21 PAW3315 VXE V3 NK
373b:12d7 2,131 PAW3950Ultra Flow 7
373b:12d9 1,12 PAW3955Master ATK X1 ULTIMATE 2.0+
373b:12dc 2,22 CORE26K VXE R1 SE+
373b:12de 1,13 PAW3955Master ATK X1 Ultra Max 2.0 + Tri-Mode
373b:12e1 2,23 PAW3950Ultra VXE T1
373b:12e3 2,25 PAW3950Ultra ATK U2 Plus NK
373b:12ec 1,14 PAW3955Master ATK X1 Air+
373b:12f1 1,15 PAW3955Master ATK A9 Ultimate +
373b:12fa 1,85 PAW3950Ultra ATK F1 V3 ULTIMATE
373b:12ff 1,87 PAW3950DM ATK X1 Ultra Max 2.0
373b:1300 2,26 PAW3950DM ATK A9 Plus NK
373b:1301 2,27 PAW3950DM ATK A9 Pro Max 2.0 NK
373b:1304 1,17 PAW3955Master ATK F1 V3 ULTIMATE+
373b:1305 2,29 CORE26K ATK A9 3.0 NK
373b:1306 2,30 CORE26K VXE V3 PRO NK
373b:1307 1,19 PAW3950Ultra ATK F1 V3 Ultra Max
373b:1308 1,18 PAW3955Master ATK F1 V3 ULTIMATE+
373b:130e 2,33 CORE26K ATK X1 SE NK
373b:130f 2,32 PAW3315 ATK A9 SE 3.0 NK
373b:1310 2,31 PAW3315 VXE R1 S NK
373b:1311 2,28 CORE26K VXE R1N NK
373b:1312 1,21 PAW3955Master ATK PHANTOM ULTIMATE
373b:1314 1,22 PAW3950Ultra ATK A9 Ultimate
373b:1319 2,22 CORE26K VXE R1 SE+
373b:131a 2,132 PAW3950Ultra ATK X1 S NK
373b:132b 2,133 PAW3950Ultra MAD R
373b:1337 2,34 PAW3950Ultra ATK A9 Plus 3.0 NK
373b:1338 2,35 PAW3950Ultra ATK A9 Pro Max 3.0 NK
"""
