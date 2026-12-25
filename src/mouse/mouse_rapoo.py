"""
OptimaX — миші Rapoo (USB VID 0x24AE): DPI активного ступеня, частота опитування, батарея. 7.9. Лише читання.

Протокол перенесено з OpenMouse — https://github.com/OpenMouse-Project/mouse-protocol (src/rapoo/index.ts, vt2.ts,
src/drivers/rapoo/hid.ts, vt2-hid.ts), © OpenMouse contributors, GNU AGPL-3.0-or-later.

Як це влаштовано (запит в обох поколінь однаковий: зв'язок, A4 — читати, довжина, адреса u32 LE):
• VT9 Pro (приймач 1205, кабель 4405): колекція 0xFF00 / 0x000E, вихідний звіт BA із 31 байта, відповідь — GET_REPORT
  (Input) того самого звіту. Канал губить до 40 % кадрів, а в буфері лежить відповідь на ПОПЕРЕДНІЙ запит: свіжа
  лише та, перед якою миша встигла побути «зайнятою».
• VT2 (приймач 1422, кабель 4622): колекція 0xFF00 / 0x0002, вихідний звіт 06, відповідь — звіт функції 08; налаштування
  зсунуті на 0x400 за кожен профіль, активний профіль — за адресою 0x10C.
Інші моделі Rapoo мають інші адреси — їх не чіпаємо: назва й тип видно, DPI — «—». Звіт функції 2B не читаємо ніколи:
VT9 Pro після нього втрачає зв'язок, доки не перепід'єднати кабель.
"""
from __future__ import annotations

import time

VID = 0x24AE
PAGE = 0xFF00
VT9, VT2 = "VT9 Pro", "VT2"
MODELS = {0x1205: (VT9, True), 0x4405: (VT9, False), 0x1422: (VT2, True), 0x4622: (VT2, False)}  # (модель, приймач)
USAGE = {VT9: 0x000E, VT2: 0x0002}
READ, BATTERY = 0xA4, 0xAA
LINK_RX, LINK_WIRE = 0xA5, 0xFF
PERF, DPI, STAGE, PROFILE = 0x880, 0x888, 0x898, 0x10C
RATES = {0x08: 125, 0x04: 250, 0x02: 500, 0x01: 1000, 0x84: 2000, 0x82: 4000, 0x81: 8000}
STAGES, DPI_MIN, DPI_MAX = 7, 50, 26000
SENDS, ACCEPT_S = 6, 0.12  # скільки разів слати кадр і скільки чекати «зайнята → готово» (драйвер Rapoo: 120 мс)


class RapooError(Exception):
    pass


def candidate(vid: int, pid: int, page: int, usage: int) -> bool:
    return vid == VID and pid in MODELS and page == PAGE and usage == USAGE[MODELS[pid][0]]


def request(cmd: int, addr: int, n: int, link: int) -> bytes:
    return bytes([link, cmd, n]) + addr.to_bytes(4, "little")


def dpi_at(table: bytes, stage: int):
    """DPI ступеня: сім u16 LE, байт 14 — номер останнього ввімкненого. Поза межами — None, а не вигадане число."""
    if len(table) < 15 or not 0 <= stage <= table[14] < STAGES:
        return None
    v = int.from_bytes(table[2 * stage:2 * stage + 2], "little")
    return v if DPI_MIN <= v <= DPI_MAX else None


class Rapoo:
    """transport: write(звіт із номером), get_input(номер) / get_feature(номер) -> bytes із номером звіту попереду."""

    def __init__(self, transport, pid: int, sleep=time.sleep, clock=time.monotonic):
        self.t, self.sleep, self.clock = transport, sleep, clock
        self.model, self.receiver = MODELS[pid]
        self.link = LINK_RX if self.receiver else LINK_WIRE

    def read(self, addr: int, n: int) -> bytes:
        return (self._read_vt2 if self.model == VT2 else self._read_vt9)(addr, n)

    def _read_vt9(self, addr: int, n: int) -> bytes:
        frame = b"\xba" + request(READ, addr, n, self.link).ljust(31, b"\x00")
        for _ in range(SENDS):
            self.t.write(frame)
            end, busy = self.clock() + ACCEPT_S, False
            while self.clock() < end:
                r = self.t.get_input(0xBA)[1:]
                if len(r) >= 4 and r[0] != 1:
                    busy = True
                elif busy and len(r) >= 4 + n and r[1] == 0:  # r[1] != 0 — відповідь про батарею
                    return bytes(r[4:4 + n])
                self.sleep(0.002)
        raise RapooError("no answer")

    def _read_vt2(self, addr: int, n: int) -> bytes:
        self.t.write(b"\x06" + request(READ, addr, n, self.link))
        for i in range(5):
            self.sleep(0.1 if i else 0.01)
            r = self.t.get_feature(0x08)[1:]
            if r[:1] == b"\x01" and len(r) >= 4 + n:
                return bytes(r[4:4 + n])
        raise RapooError("no answer")

    def battery(self):
        """Лише VT9 Pro (VT2 надсилає заряд сама, коли захоче). None — не сказала."""
        if self.model != VT9:
            return None
        self.t.write(b"\xba" + request(BATTERY, 0, 0, self.link).ljust(31, b"\x00"))
        for _ in range(60):
            r = self.t.get_input(0xBA)[1:]
            if len(r) >= 3 and r[0] == 1 and r[1] in (1, 2) and r[2] <= 100:
                return r[2]
            self.sleep(0.004)
        return None

    def status(self) -> dict:
        base = 0
        if self.model == VT2:
            prof = self.read(PROFILE, 1)[0]
            if prof >= 8:
                raise RapooError(f"profile {prof}")
            base = prof * 0x400
        perf = self.read(base + PERF, 4)
        # VT9 Pro тримає частоту приймача й кабелю окремо; VT2 — одну
        hz = RATES.get(perf[2 if self.model == VT9 and not self.receiver else 0])
        dpi = dpi_at(self.read(base + DPI, 16), self.read(base + STAGE, 1 if self.model == VT2 else 4)[0])
        return dict(name=f"Rapoo {self.model}", dpi=dpi, hz=hz, battery=self.battery())
