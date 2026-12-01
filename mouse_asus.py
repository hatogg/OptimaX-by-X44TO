"""
OptimaX — миші ASUS ROG / TUF (USB VID 0x0B05): DPI активного ступеня й частота опитування. 7.4.

Протокол перенесено з OpenMouse — https://github.com/OpenMouse-Project/openmouse, пакет @openmouse/protocol 0.62.0
(asus/index.js, asus/devices.js — таблиця моделей нижче, MICE; asus/omni.js; drivers/asus/hid.js), © OpenMouse
contributors, GNU AGPL-3.0-or-later. Розкладку блоку налаштувань OpenMouse, своєю чергою, взяв із драйвера ASUS
у libratbag (© 2021 Kyoken, ліцензія MIT); дані моделей — з G-Helper і OpenRGB. OptimaX із 7.4 — AGPL-3.0-or-later.

Як це влаштовано:
• Колекція виробника 0xFF01 / 0x0001, звіт 0 із 64 байтів (вихідний — запит, вхідний — відповідь, що повторює
  перші байти запиту). 0xFF 0xAA у відповіді — миша спить чи відмовила.
• 12 04 00 — блок налаштувань: ступені DPI (u16 LE, значення = (код + 1) · крок), за ними пари «частота, відбій,
  прилипання кута»; 12 04 02 — DPI X/Y (моделі з dpi_xy); 12 04 03 — кольори ступенів; 12 00 — профіль і активний
  ступінь; 12 07 — батарея. 51 31 n 00 lo hi [r g b] — записати ступінь n; 51 31 (ступенів + 0) 00 i — частота
  (індекс у 125…8000); 50 03 — зберегти в пам'ять миші.
• Приймач ROG Omni (0x1ACE): звіт 1 — сам приймач (A0 00 — перелік пар), кожен спарений пристрій — свій звіт
  (миша — 3), 63 байти; 7D 20 02 — чи ввімкнено «прискорювач» (частоти понад 1000 Гц).
Кожен запис зберігається й перевіряється читанням; відкат — усі ступені DPI й частота, що були до OptimaX.
Armoury Crate може тримати той самий канал — краще закрити його на час зміни.
"""
from __future__ import annotations

import time

VID = 0x0B05
PAGE, USAGE = 0xFF01, 0x0001
SIZE = 64
OMNI_PID = 0x1ACE
OMNI_SIZE = 63
OMNI_RECEIVER_REPORT = 1
OMNI_MOUSE_REPORT = 3
TIMEOUT = 1.0  # с на відповідь (OpenMouse: 1000 мс)
RATES = (125, 250, 500, 1000, 2000, 4000, 8000)  # індекс — значення на дроті

# Моделі (asus/devices.js): назва, ступенів DPI, мін., макс., крок, X/Y окремим блоком, кольори ступенів, батарея,
# перевірено на справжній миші в OpenMouse.
_HARPE = ("ROG Harpe Ace Aim Lab Edition", 4, 50, 36000, 50, True, True, True, False)
_TUF_M5 = ("TUF Gaming M5", 2, 100, 6200, 100, False, False, False, False)
_ROWS = {
    0x1845: ("ROG Gladius II", 2, 100, 12000, 100, False, False, False, True),
    0x18DD: ("ROG Gladius II Core",) + _TUF_M5[1:],
    0x1898: _TUF_M5,
    0x1910: ("TUF Gaming M3", 4, 100, 7000, 100, False, False, False, False),
    0x1A88: ("ROG Strix Impact III", 4, 100, 12000, 50, False, False, False, False),
    0x1A92: _HARPE,
    0x1A94: _HARPE,
}
MICE = {pid: dict(name=r[0], stages=r[1], lo=r[2], hi=r[3], step=r[4], xy=r[5], colors=r[6], battery=r[7],
                  verified=r[8]) for pid, r in _ROWS.items()}


class AsusError(Exception):
    pass


def request(*data, size: int = SIZE) -> bytes:
    return bytes(b & 0xFF for b in data).ljust(size, b"\x00")[:size]


def _u16(d, i: int) -> int:
    return d[i] | (d[i + 1] << 8)


def _prefix(d, want, n: int, what: str) -> None:
    if len(d) < n or any(d[i] != b for i, b in enumerate(want)):
        raise AsusError(f"bad {what} reply")


def decode_settings(model: dict, d) -> dict:
    """Ступені DPI й частота з блоку 12 04 00."""
    k = model["stages"]
    rate_at = 4 + k * 2
    _prefix(d, (0x12, 0x04, 0x00), rate_at + 5, "settings")
    idx = d[rate_at] & 0x07
    if idx >= len(RATES):
        raise AsusError(f"unknown polling value {idx}")
    return {"dpis": [(_u16(d, 4 + i * 2) + 1) * model["step"] for i in range(k)], "hz": RATES[idx]}


def decode_xy(model: dict, d) -> list:
    k = model["stages"]
    _prefix(d, (0x12, 0x04, 0x02), 4 + k * 4, "X/Y DPI")
    return [(_u16(d, 4 + i * 4) + 1) * model["step"] for i in range(k)]


def decode_stage(model: dict, d) -> int:
    _prefix(d, (0x12, 0x00, 0x00), 12, "profile")
    s = d[11]
    if not 1 <= s <= model["stages"]:
        raise AsusError(f"invalid DPI stage {s}")
    return s - 1


def dpi_ok(model: dict, v) -> bool:
    return (isinstance(v, int) and not isinstance(v, bool) and model["lo"] <= v <= model["hi"]
            and v % model["step"] == 0)


def set_dpi_request(model: dict, stage: int, dpi: int, color=(), size: int = SIZE) -> bytes:
    if not 0 <= stage < model["stages"] or not dpi_ok(model, dpi):
        raise AsusError(f"DPI {dpi} / stage {stage} is out of range")
    code = dpi // model["step"] - 1
    return request(0x51, 0x31, stage, 0x00, code & 0xFF, code >> 8, *color, size=size)


def set_rate_request(model: dict, hz: int, size: int = SIZE) -> bytes:
    if hz not in RATES:
        raise AsusError(f"{hz} Hz is not supported")
    return request(0x51, 0x31, model["stages"], 0x00, RATES.index(hz), size=size)


def dpi_ranges(pid: int) -> list:
    m = MICE[pid]
    return [(m["lo"], m["hi"], m["step"])]


def candidate(vid: int, pid: int, page: int, usage: int) -> bool:
    """Колекція, через яку може йти керування: своя (0xFF01 / 1) у миші чи її приймача, усі колекції виробника
    в приймача Omni (який із них несе звіт миші, з'ясовуємо запитом)."""
    if vid != VID:
        return False
    if pid == OMNI_PID:
        return page >= 0xFF00
    return pid in MICE and (page, usage) == (PAGE, USAGE)


# ───────────────────────── обмін ─────────────────────────
def exchange(t, report: int, req: bytes, match: int = 3, size: int = SIZE, out_len: int = 0) -> bytes:
    """Надіслати запит звітом report і дочекатися відповіді, що повторює перші match байтів."""
    t.write((bytes([report]) + req).ljust(max(out_len, size + 1), b"\x00"))
    end = time.monotonic() + TIMEOUT
    while True:
        left = end - time.monotonic()
        if left <= 0:
            raise AsusError("no answer")
        r = t.read(left)
        if not r or r[0] != report or len(r) < size + 1:
            continue
        d = bytes(r[1:size + 1])
        if d[0] == 0xFF and d[1] == 0xAA:
            raise AsusError("the mouse is asleep or refused the request")
        if d[:match] == req[:match]:
            return d


def omni_booster(t, report: int, out_len: int = 0) -> bool:
    """Миша за приймачем Omni: чи доступні частоти понад 1000 Гц."""
    try:
        d = exchange(t, report, request(0x7D, 0x20, 0x02, size=OMNI_SIZE), 3, OMNI_SIZE, out_len)
    except AsusError:
        return False
    return d[4] == 0x01


def omni_mouse(t, out_len: int = 0):
    """Приймач Omni: PID спареної миші з таблиці MICE і її звіт, або None."""
    d = exchange(t, OMNI_RECEIVER_REPORT, request(0xA0, 0x00, size=OMNI_SIZE), 2, OMNI_SIZE, out_len)
    if d[0] != 0xA0:
        raise AsusError("bad pair list")
    count = d[2] | (d[3] << 8)
    for i in range(count):
        off = 4 + i * 4
        if off + 4 > len(d):
            break
        pid, rid = d[off] | (d[off + 1] << 8), d[off + 2]
        if rid == OMNI_MOUSE_REPORT and pid in MICE:
            return pid, rid
    return None


class Asus:
    """Миша ASUS. t: write(bytes) і read(timeout) -> bytes | None (звіт з ідентифікатором). Для миші за приймачем
    Omni — pid моделі, звіт і розмір 63."""

    def __init__(self, t, pid: int, report: int = 0, size: int = SIZE, out_len: int = 0, booster: bool = False,
                 via_omni: bool = False):
        if pid not in MICE:
            raise AsusError("unknown model")
        self.t, self.pid, self.report, self.size, self.out_len = t, pid, report, size, out_len
        self.m, self.booster, self.via_omni = MICE[pid], booster, via_omni

    def _x(self, *data, match: int = 3) -> bytes:
        return exchange(self.t, self.report, request(*data, size=self.size), match, self.size, self.out_len)

    def _send(self, req: bytes) -> bytes:
        return exchange(self.t, self.report, req, 3, self.size, self.out_len)

    def name(self) -> str:
        return "ASUS " + self.m["name"]

    def rates(self) -> list:
        return [r for r in RATES if self.booster or r <= 1000]

    def settings(self) -> dict:
        d = self._x(0x12, 0x04, 0x00)
        s = decode_settings(self.m, d)
        if self.booster:  # як у G-Helper: з прискорювачем частота — у старшому півбайті
            raw = d[4 + self.m["stages"] * 2] >> 4
            if raw and raw < len(RATES):
                s["hz"] = RATES[raw]
        if self.m["xy"]:
            s["dpis"] = decode_xy(self.m, self._x(0x12, 0x04, 0x02))
        return s

    def stage(self) -> int:
        return decode_stage(self.m, self._x(0x12, 0x00, match=2))

    def battery(self):
        if not self.m["battery"]:
            return None
        try:
            d = self._x(0x12, 0x07, match=2)
        except AsusError:
            return None
        return d[4] if len(d) > 9 and 0 < d[4] <= 100 else None  # 0 % — миша спить, а не розряджена

    def status(self) -> dict:
        s = self.settings()
        return {"name": self.name(), "dpi": s["dpis"][self.stage()], "hz": s["hz"], "rates": self.rates(),
                "dpis": dpi_ranges(self.pid), "battery": self.battery(), "verified": self.m["verified"]}

    def save(self) -> None:
        self._x(0x50, 0x03, match=2)

    def _color(self, stage: int) -> tuple:
        if not self.m["colors"]:
            return ()
        d = self._x(0x12, 0x04, 0x03)
        _prefix(d, (0x12, 0x04, 0x03), 4 + self.m["stages"] * 3, "DPI colours")
        return tuple(d[4 + stage * 3:7 + stage * 3])  # колір ступеня лишаємо як був

    def _write_stage(self, stage: int, dpi: int) -> None:
        self._send(set_dpi_request(self.m, stage, dpi, self._color(stage), self.size))

    def set_dpi(self, dpi: int) -> int:
        st = self.stage()
        self._write_stage(st, dpi)
        self.save()
        return self.settings()["dpis"][st]

    def set_hz(self, hz: int, check: bool = True) -> int:
        if check and hz not in self.rates():
            raise AsusError(f"{hz} Hz is not supported on this connection")
        self._send(set_rate_request(self.m, hz, self.size))
        self.save()
        return self.settings()["hz"]

    def snapshot(self, key: str) -> dict:
        s = self.settings()
        return {"t": "asus", "p": key, "n": "mouse", "m": f"{self.pid:04x}", "dpis": s["dpis"], "hz": s["hz"]}

    def restore(self, rec: dict) -> None:
        if not valid_rec(rec) or int(rec["m"], 16) != self.pid:
            raise AsusError("bad record")
        s = self.settings()
        for i, (cur, old) in enumerate(zip(s["dpis"], rec["dpis"])):
            if cur != old:
                self._write_stage(i, old)
                self.save()  # як в OpenMouse: кожен запис — і збереження одразу
        if s["hz"] != rec["hz"]:
            self._send(set_rate_request(self.m, rec["hz"], self.size))
            self.save()
        s = self.settings()
        if s["dpis"] != rec["dpis"] or s["hz"] != rec["hz"]:
            raise AsusError("the mouse did not restore")


def valid_rec(rec: dict) -> bool:
    """Запис відкату з журналу — лише дані: відома модель ASUS, ступені DPI й частота в межах моделі."""
    if not isinstance(rec, dict) or rec.get("t") != "asus" or rec.get("n") != "mouse":
        return False
    p, m = rec.get("p"), rec.get("m")
    if not (isinstance(p, str) and len(p) == 9 and p[4] == ":" and p == p.lower()
            and isinstance(m, str) and len(m) == 4 and m == m.lower()):
        return False
    try:
        vid, pid, mid = int(p[:4], 16), int(p[5:], 16), int(m, 16)
    except ValueError:
        return False
    if vid != VID or mid not in MICE or (pid != mid and pid != OMNI_PID):
        return False
    model, dpis, hz = MICE[mid], rec.get("dpis"), rec.get("hz")
    return (isinstance(dpis, list) and len(dpis) == model["stages"] and all(dpi_ok(model, v) for v in dpis)
            and isinstance(hz, int) and not isinstance(hz, bool) and hz in RATES)
