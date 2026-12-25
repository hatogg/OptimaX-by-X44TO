"""
OptimaX — миші на платформі SinoWealth 258A:002E (кабель) / 258A:002F (приймач): Hator Pulsar, Redragon M690 PRO, M910-KS,
Cosmic Byte Kilonova та інші. Частота, батарея і DPI (для відомих прошивок). 7.9. Лише читання.

Протокол перенесено з OpenMouse — https://github.com/OpenMouse-Project/mouse-protocol (src/sinowealth/index.ts,
src/redragon/m690-pro.ts, docs/kilonova-3335ic.md), © OpenMouse contributors, GNU AGPL-3.0-or-later; там його звірено з
driver-sinowealth.c із libratbag (MIT).

Як це влаштовано:
• Колекції 0xFF00 / 0x0001: команда — звіт функції 5 (8 байтів), коротка відповідь — звідти ж; блок налаштувань —
  звіт функції 8 (520 байтів). 01 — номер прошивки (ASCII), 80 — чи миша на зв'язку, 90 — батарея, 11 / 21 — блок
  налаштувань кабелю / приймача (154 байти, наприкінці A5).
• Той самий USB-код мають миші РІЗНИХ марок, тож марку за ним не вгадуємо — лише за назвою пристрою.
• Байти частоти в усіх перевірених мишей однакові, а таблиця DPI — своя в кожної прошивки: невідомій прошивці DPI не
  показуємо (raw — ці байти для звіту автору, щоб додати модель).
Hator Pulsar у OpenMouse не перевіряли: сумісність видно з його USB-опису, тому verified=False.
"""
from __future__ import annotations

import time

VID, PIDS = 0x258A, (0x002E, 0x002F)
RX_PID = 0x002F
PAGE, USAGE = 0xFF00, 0x0001
CMD_LEN, BLOCK_LEN, CONFIG_LEN = 8, 520, 154
RATES = {1: 125, 2: 250, 3: 500, 4: 1000}
_REDRAGON = (250, 500, 800, 1000, 1200, 1500, 1750, 2000, 2250, 2400, 2750, 3000, 3200, 3500, 3750, 4000, 4500, 5000,
             5500, 6000, 6500, 7000, 7500, 8000)
_M910 = (250, 500, 750) + _REDRAGON[3:12] + (3250,) + _REDRAGON[13:]
# прошивка -> (байт моделі в блоці, код ступеня -> DPI або None)
FIRMWARE = {"2945": (0x13, lambda c: dict(enumerate(_REDRAGON, 1)).get(c)),
            "2876": (0x13, lambda c: dict(enumerate(_M910, 1)).get(c)),
            "2315": (0x11, lambda c: (c + 1) * 100 if 3 <= c <= 159 else None)}


class SinoError(Exception):
    pass


def candidate(vid: int, pid: int, page: int, usage: int, feat_len: int) -> bool:
    return vid == VID and pid in PIDS and page == PAGE and usage == USAGE and feat_len in (CMD_LEN, BLOCK_LEN)


class Sino:
    """cmd, block — канали звітів 5 і 8: set_feature(bytes), get_feature(номер) -> bytes із номером звіту попереду."""

    def __init__(self, cmd, block, pid: int, sleep=time.sleep):
        self.cmd, self.block, self.receiver, self.sleep = cmd, block, pid == RX_PID, sleep

    def _ask(self, code: int) -> None:
        self.cmd.set_feature(bytes([5, code]).ljust(CMD_LEN, b"\x00"))
        self.sleep(0.06)  # програма виробника чекає 50–60 мс

    def short(self, code: int) -> bytes:
        """Коротка відповідь або порожньо: без неї блок налаштувань усе одно читається."""
        self._ask(code)
        r = self.cmd.get_feature(5)
        return r if len(r) >= 6 and r[0] == 5 and r[1] == code else b""

    def config(self) -> bytes:
        code = 0x21 if self.receiver else 0x11
        for i in range(3):
            self.sleep(0.15 if i else 0)
            self._ask(code)
            r = self.block.get_feature(8)
            if len(r) >= CONFIG_LEN and r[0] == 8 and r[1] == code and r[CONFIG_LEN - 2] == 0xA5:
                return r[:CONFIG_LEN]
        raise SinoError(f"block {code:02x}: {r[:4].hex()}")

    def status(self) -> dict:
        fw = self.short(0x01)[2:6]
        fw = fw.decode("ascii") if fw.isalnum() else ""  # приймач до першого зв'язку з мишею відповідає нулями
        link = self.short(0x80) if self.receiver else b""
        asleep = link[2:3] == b"\x00"
        c = self.config()
        raw = f"{fw or '-'}:{c[9:0x19].hex()}"
        if asleep:  # приймач відповідає з власної копії, а миша тим часом може працювати через кабель
            return dict(dpi=None, hz=None, battery=None, fw=fw, verified=False, raw=raw)
        st = self.short(0x90) if link else b""
        battery = st[3] if st and st[2] & 1 and st[3] <= 100 else None
        count, stage = c[0x0B] & 0x0F, (c[0x0B] >> 4) - 1
        model, to_dpi = FIRMWARE.get(fw, (None, None))
        dpi = None
        if to_dpi and c[9] == model and 0 <= stage < min(count, 6):
            dpi = to_dpi(int.from_bytes(c[0x0D + 2 * stage:0x0F + 2 * stage], "little"))
        return dict(dpi=dpi, hz=RATES.get(c[0x0A] & 0x0F), battery=battery, fw=fw, verified=dpi is not None, raw=raw)
