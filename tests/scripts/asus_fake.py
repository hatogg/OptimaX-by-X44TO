"""Імітована миша ASUS (7.4): 64-байтові звіти 0 (чи 63-байтові звіти миші за приймачем ROG Omni), відповіді
повторюють перші байти запиту, як у справжньої (протокол — mouse_asus.py). Уміє спати (FF AA), не зберегти
частоту, а приймач — назвати спарену мишу."""
import mouse_asus as AS


class FakeAsus:
    def __init__(self, pid=0x1A92, dpis=(400, 800, 1600, 3200), stage=1, hz=1000, asleep=False, refuse_hz=(),
                 omni=False, booster=False):
        self.pid, self.m = pid, AS.MICE[pid]
        self.dpis, self.stage, self.hz = list(dpis), stage, hz
        self.colors = [[10 * i, 20 * i, 30 * i] for i in range(self.m["stages"])]
        self.asleep, self.refuse_hz, self.omni, self.booster = asleep, set(refuse_hz), omni, booster
        self.pending = {k: None for k in ("dpis", "hz")}
        self.sent, self.queue, self.saves = [], [], 0

    def _size(self, rid):
        return AS.OMNI_SIZE if self.omni else AS.SIZE

    def write(self, data):
        rid, req = data[0], bytes(data[1:])
        if self.omni and rid not in (AS.OMNI_RECEIVER_REPORT, AS.OMNI_MOUSE_REPORT):
            raise OSError("no such report in this collection")
        if not self.omni and rid != 0:
            raise OSError("no such report")
        size = self._size(rid)
        req = req[:size]
        self.sent.append((rid, req))
        self.queue.append(bytes([0x05]) + b"\x00" * size)  # чужий звіт — пропустити
        if self.asleep:
            return self._reply(rid, bytes([0xFF, 0xAA]))
        out = bytearray(req[:4])
        if self.omni and rid == AS.OMNI_RECEIVER_REPORT and req[:2] == b"\xa0\x00":
            out = bytearray([0xA0, 0x00, 2, 0, 0x85, 0x1A, 2, 4, self.pid & 0xFF, self.pid >> 8, 3, 5])
        elif req[:2] == b"\x7d\x20":
            out = bytearray([0x7D, 0x20, 0x02, 0, 1 if self.booster else 0])
        elif req[:3] == b"\x12\x04\x00":
            k = self.m["stages"]
            out += b"".join((v // self.m["step"] - 1).to_bytes(2, "little") for v in self.dpis)
            code = AS.RATES.index(self.hz)
            out += bytes([code if code < 4 else (code << 4) | 3, 0, 2, 0, 1, 0])
            assert len(out) == 4 + k * 2 + 6
        elif req[:3] == b"\x12\x04\x02":
            out += b"".join((v // self.m["step"] - 1).to_bytes(2, "little") * 2 for v in self.dpis)
        elif req[:3] == b"\x12\x04\x03":
            out += bytes(b for c in self.colors for b in c)
        elif req[:2] == b"\x12\x00":
            out = bytearray([0x12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, self.stage + 1])
        elif req[:2] == b"\x12\x07":
            out = bytearray([0x12, 0x07, 0, 0, 77, 0, 0, 0, 0, 0])
        elif req[:2] == b"\x51\x31":
            field, val = req[2], req[4] | (req[5] << 8)
            if field < self.m["stages"]:
                assert list(req[6:9]) == (self.colors[field] if self.m["colors"] else [0, 0, 0]), "colour kept"
                self.pending["dpis"] = (field, (val + 1) * self.m["step"])
            elif field == self.m["stages"] and AS.RATES[req[4]] not in self.refuse_hz:
                self.pending["hz"] = AS.RATES[req[4]]
        elif req[:2] == b"\x50\x03":
            self.saves += 1
            if self.pending["dpis"]:
                i, v = self.pending["dpis"]
                self.dpis[i] = v
            if self.pending["hz"]:
                self.hz = self.pending["hz"]
            self.pending = {"dpis": None, "hz": None}
        self._reply(rid, bytes(out))

    def _reply(self, rid, body):
        self.queue.append(bytes([rid]) + body.ljust(self._size(rid), b"\x00"))

    def read(self, timeout):
        return self.queue.pop(0) if self.queue else None

    def close(self):
        pass


class Opened:
    """Замість mice.open_device: with … as dev — AS.Asus поверх FakeAsus."""

    def __init__(self, fake):
        self.fake = fake

    def __call__(self, vid, pid, index=None, proto="hidpp"):
        assert proto == "asus" and vid == AS.VID
        return self

    def __enter__(self):
        f = self.fake
        if f.omni:
            return AS.Asus(f, f.pid, AS.OMNI_MOUSE_REPORT, AS.OMNI_SIZE, booster=f.booster, via_omni=True)
        return AS.Asus(f, f.pid)

    def __exit__(self, *_a):
        return False
