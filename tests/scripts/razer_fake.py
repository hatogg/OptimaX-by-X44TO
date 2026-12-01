"""Імітована миша Razer (7.4): 90-байтові звіти функції, як у справжньої (протокол — mouse_razer.py). Пише кожен
запит, відповідає «зайнята» перед першою відповіддю, вміє мовчати, не знати команди й не прийняти значення."""
import mouse_razer as RZ


class FakeRazer:
    def __init__(self, pid=0x00C1, dpi=(800, 800), hz=1000, tid=None, silent=False, busy=1, keep_dpi=False,
                 refuse_hz=(), corrupt=0):
        self.pid, self.dpi, self.hz = pid, list(dpi), hz
        self.tid = RZ.product(pid)["tid"] if tid is None else tid
        self.silent, self.busy, self.keep_dpi, self.corrupt = silent, busy, keep_dpi, corrupt
        self.refuse_hz = set(refuse_hz)
        self.sent, self.reply, self.pending = [], None, 0

    def set_feature(self, pkt):
        assert len(pkt) == RZ.PACKET and pkt[88] == RZ.checksum(pkt)
        self.sent.append(bytes(pkt))
        self.pending = self.busy
        if self.silent or pkt[1] != self.tid:
            self.reply = None  # чужий transaction id — тиша
            return
        cls, cid, a = pkt[6], pkt[7], pkt[8:]
        out, status = bytes(), RZ.STATUS_OK
        high = RZ.product(self.pid)["high"]
        if (cls, cid) == (0x00, 0x81):
            out = bytes([1, 12])
        elif (cls, cid) == (0x07, 0x80):
            out = bytes([0, 168])
        elif (cls, cid) == (0x04, 0x85):
            out = bytes([a[0], *divmod(self.dpi[0], 256), *divmod(self.dpi[1], 256), 0, 0])
        elif (cls, cid) == (0x04, 0x05):
            if not self.keep_dpi:
                self.dpi = [(a[1] << 8) | a[2], (a[3] << 8) | a[4]]
        elif (cls, cid) == (0x00, 0xC0):
            out, status = (bytes([0, 8000 // self.hz]), RZ.STATUS_OK) if high else (b"", RZ.STATUS_UNSUPPORTED)
        elif (cls, cid) == (0x00, 0x85):
            out, status = (bytes([1000 // self.hz]), RZ.STATUS_OK) if not high else (b"", RZ.STATUS_UNSUPPORTED)
        elif (cls, cid) == (0x00, 0x40) and high:
            if a[0] == 0x00 and 8000 // a[1] not in self.refuse_hz:
                self.hz = 8000 // a[1]
        elif (cls, cid) == (0x00, 0x05) and not high:
            if 1000 // a[0] not in self.refuse_hz:
                self.hz = 1000 // a[0]
        else:
            status = RZ.STATUS_UNSUPPORTED
        r = bytearray(pkt)
        r[0] = status
        r[8:8 + len(out)] = out
        r[88] = RZ.checksum(r)
        self.reply = bytes(r)

    def get_feature(self):
        if self.corrupt:
            self.corrupt -= 1
            return bytes(RZ.PACKET)[:40]  # обрізаний пакет — обмін загубився
        if self.reply is None:
            r = bytearray(self.sent[-1])  # Windows повертає останній звіт — без статусу «гаразд»
            r[0] = 0
            r[88] = RZ.checksum(r)
            return bytes(r)
        if self.pending:
            self.pending -= 1
            r = bytearray(self.reply)
            r[0] = RZ.STATUS_BUSY
            r[88] = RZ.checksum(r)
            return bytes(r)
        return self.reply

    def close(self):
        pass


class Opened:
    """Замість mice.open_device: with … as dev — RZ.Razer поверх FakeRazer, без пауз."""

    def __init__(self, fake):
        self.fake = fake

    def __call__(self, vid, pid, index=None, proto="hidpp"):
        assert proto == "razer" and (vid, pid) == (RZ.VID, self.fake.pid)
        return self

    def __enter__(self):
        return RZ.Razer(self.fake, self.fake.pid, sleep=lambda s: None)

    def __exit__(self, *_a):
        return False
