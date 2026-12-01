"""Імітована миша ATK / VXE (7.4): пам'ять EEPROM, відповіді на 0x08 «прочитати», 0x07 «записати» й 0x10 CID/MID
— кадри звіту 0x08 по 16 байтів, як у справжньої (протокол — mouse_atk.py). Пише кожен запит, уміє мовчати,
підкидає чужі звіти й не приймає частоту, якої «не вміє»."""
import mouse_atk as ATK


class FakeAtk:
    def __init__(self, cidmid=(1, 8), hz_code=0x01, stages=((800, 800), (1600, 1600)), active=0,
                 sensor="PAW3950Ultra", silent=False, refuse_hz=(), keep_dpi=False):
        self.mem = bytearray(0x2000)
        self.mem[0:6] = bytes(ATK.pair(hz_code) + ATK.pair(len(stages)) + ATK.pair(active))
        for i, (x, y) in enumerate(stages):
            row = ATK.pack_stage(sensor, x, y)
            addr = (ATK.PAW3955_BASE if len(row) == 6 else ATK.DPI_BASE) + i * len(row)
            self.mem[addr:addr + len(row)] = bytes(row)
        self.cidmid, self.silent, self.refuse_hz, self.keep_dpi = cidmid, silent, set(refuse_hz), keep_dpi
        self.sent, self.queue, self.writes = [], [], []

    def write(self, data: bytes) -> None:
        assert data[0] == ATK.REPORT_ID and len(data) >= ATK.REPORT_LEN
        f = bytes(data[1:ATK.REPORT_LEN])
        assert ATK.frame_ok(f), "кадр із неправильною сумою"
        self.sent.append(f)
        self.queue.append(bytes([0x01]) + b"\x00" * 16)  # звичайний звіт іншого ідентифікатора — пропустити
        if self.silent:
            return
        cmd, addr, n = f[0], (f[2] << 8) | f[3], f[4]
        if cmd == ATK.CMD_CIDMID and self.cidmid:
            self._reply(ATK.CMD_CIDMID, [0, 0, 0, 2, *self.cidmid])
        elif cmd == ATK.CMD_READ:
            self.queue.append(bytes([ATK.REPORT_ID]) + ATK.frame(ATK.CMD_READ, [0, 0xEE, 0xEE, n]))  # чужа адреса
            self._reply(ATK.CMD_READ, [0, f[2], f[3], n, *self.mem[addr:addr + n]])
        elif cmd == ATK.CMD_WRITE:
            data = bytes(f[5:5 + n])
            self.writes.append((addr, list(data)))
            if addr == 0 and n == 2 and ATK.POLLING.get(data[0]) in self.refuse_hz:
                return
            if addr != 0 and self.keep_dpi:
                return
            self.mem[addr:addr + n] = data

    def _reply(self, cmd, body):
        self.queue.append(bytes([ATK.REPORT_ID]) + ATK.frame(cmd, body))

    def read(self, timeout):
        return self.queue.pop(0) if self.queue else None

    def close(self):
        pass


class Opened:
    """Замість mice.open_device: with … as dev — ATK.Atk поверх FakeAtk."""

    def __init__(self, fake, vid=ATK.VID, pid=0x1014):
        self.fake, self.vid, self.pid = fake, vid, pid

    def __call__(self, vid, pid, index=None, proto="hidpp"):
        assert proto == "atk" and (vid, pid) == (self.vid, self.pid)
        return self

    def __enter__(self):
        return ATK.Atk(self.fake, self.vid, self.pid)

    def __exit__(self, *_a):
        return False
