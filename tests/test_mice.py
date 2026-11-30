"""7.4: підключені миші — HID++ 2.0 на імітованій миші Logitech (лише запити «прочитати»), помилки й тиша пристрою,
приймач із мишею на індексі 1, демо-сканування й картки в розділі «Миша»."""
import os
import sys
import tempfile

from _util import ROOT, env_for, tail

sys.path.insert(0, ROOT)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import mice as MC  # noqa: E402

FEATURES = {MC.F_ROOT: 0, MC.F_NAME: 3, MC.F_DPI: 7, MC.F_RATE: 9}


class FakeMouse:
    """Миша Logitech на HID++ 2.0: відповідає лише на свій індекс, пише кожен запит (щоб перевірити, що функції —
    тільки читання), уміє мовчати й відповідати помилкою."""

    def __init__(self, index=MC.WIRED, name=b"G102 LIGHTSYNC Gaming Mouse", dpi=800, rate_ms=1, features=None,
                 broken=(), kind=3):
        self.index, self.name, self.dpi, self.rate_ms, self.kind = index, name, dpi, rate_ms, kind
        self.features = dict(FEATURES if features is None else features)
        self.broken = set(broken)  # індекси функцій, що відповідають помилкою
        self.sent, self.queue = [], []

    def write(self, data: bytes) -> None:
        assert len(data) == MC.LONG_LEN and data[0] == MC.REPORT_LONG
        self.sent.append(data)
        idx, feat, fnsw = data[1], data[2], data[3]
        fn, sw = fnsw >> 4, fnsw & 0xF
        assert sw == MC.SW_ID
        self.queue.append(bytes([0x11, idx, 0x77, 0x00]) + b"\x00" * 16)  # чуже сповіщення — має бути пропущене
        if idx != self.index:
            return  # тиша: тут нікого немає
        if feat in self.broken:
            self.queue.append(bytes([0x11, idx, 0xFF, feat, fnsw, 0x05]) + b"\x00" * 14)
            return
        p = data[4:]
        if feat == 0:
            fid = (p[0] << 8) | p[1]
            out = bytes([self.features.get(fid, 0), 0, 0])
        elif feat == self.features.get(MC.F_NAME) and fn == 0:
            out = bytes([len(self.name)])
        elif feat == self.features.get(MC.F_NAME) and fn == 1:
            out = self.name[p[0]:p[0] + 16]
        elif feat == self.features.get(MC.F_NAME) and fn == 2:
            out = bytes([self.kind])
        elif feat == self.features.get(MC.F_DPI) and fn == 2:
            out = bytes([0, self.dpi >> 8, self.dpi & 0xFF, 0x03, 0x20])
        elif feat == self.features.get(MC.F_RATE) and fn == 1:
            out = bytes([self.rate_ms])
        else:
            out = b""
        self.queue.append(bytes([0x11, idx, feat, fnsw]) + out.ljust(16, b"\x00"))

    def read(self, timeout):
        return self.queue.pop(0) if self.queue else None

    def functions(self):
        """(функція, номер) усіх запитів, крім IRoot."""
        inv = {v: k for k, v in self.features.items()}
        return {(inv.get(d[2]), d[3] >> 4) for d in self.sent if d[2] != 0 and d[1] == self.index}


def test_reads_name_dpi_rate():
    m = FakeMouse()
    r = MC.read_hidpp(m)
    assert r == {"name": "G102 LIGHTSYNC Gaming Mouse", "dpi": 800, "hz": 1000, "index": MC.WIRED, "type": 3}
    # лише читання: DeviceName 0/1/2, getSensorDpi (2), getReportRate (1) — жодних set*
    assert m.functions() <= {(MC.F_NAME, 0), (MC.F_NAME, 1), (MC.F_NAME, 2), (MC.F_DPI, 2), (MC.F_RATE, 1)}


def test_rates_and_bad_values():
    assert MC.read_hidpp(FakeMouse(rate_ms=8))["hz"] == 125
    assert MC.read_hidpp(FakeMouse(rate_ms=2))["hz"] == 500
    assert MC.read_hidpp(FakeMouse(rate_ms=0))["hz"] is None, "nonsense from the device is not shown"
    assert MC.read_hidpp(FakeMouse(dpi=0))["dpi"] is None


def test_missing_and_failing_features_stay_empty():
    r = MC.read_hidpp(FakeMouse(features={MC.F_ROOT: 0, MC.F_NAME: 3}))
    assert r["name"] and r["dpi"] is None and r["hz"] is None
    r = MC.read_hidpp(FakeMouse(broken={7}))
    assert r["dpi"] is None and r["hz"] == 1000


def test_receiver_index_and_silence():
    m = FakeMouse(index=1, name=b"G305")
    r = MC.read_hidpp(m)
    assert r["name"] == "G305" and r["index"] == 1
    assert MC.read_hidpp(FakeMouse(index=9)) == {}, "nobody answers — nothing invented"


def test_device_key_groups_collections():
    a = r"\\?\hid#vid_046d&pid_c092&mi_00#7&1a2b3c4d&0&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}"
    b = r"\\?\hid#vid_046d&pid_c092&mi_01&col02#7&2b3c4d5e&0&0001#{4d1e55b2-f16f-11cf-88cb-001111000030}"
    assert MC._device_key(a) == MC._device_key(b) == "046d:c092"
    assert MC.vendor_name(0x046D) == "Logitech" and MC.vendor_name(0x1234, "ACME ") == "ACME"
    assert MC.vendor_name(0x1234) == "VID 1234"


UI = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False  # демо-миші й на справжній Windows (CI)
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import mice as MC, pages_mouse as PM
mice = MC.scan()
other = MC._finish(dict(key="1532:0084", vid=0x1532, pid=0x0084, name="Razer DeathAdder V2"))
R = {"scan": [(m["name"], m["vendor"], m["dpi"], m["hz"], m["source"]) for m in mice + [other]]}
R["lines"] = [PM.device_lines(m) for m in mice + [other]]
R["measured"] = PM.device_lines(other, 1000)[1]
c = PM.MouseCard(mice[0], None, lambda m: None)
R["card_h"] = c.sizeHint().height()
kbs = MC.scan_all()["keyboards"]
R["kbd_h"] = [PM.KeyboardCard(k, lambda: None).sizeHint().height() for k in kbs]
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_demo_scan_and_cards():
    import json
    import subprocess
    p = subprocess.run([sys.executable, "-c", UI], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["scan"][0] == ["G102 LIGHTSYNC Gaming Mouse", "Logitech", 800, 1000, "hidpp"]
    assert r["scan"][1][2:] == [None, None, "hid"]
    assert r["lines"][0][:2] == ["800 DPI", "1K Гц"]
    assert r["lines"][1][:2] == ["DPI —", "Гц —"]
    assert r["measured"] == "≈1K Гц · виміряно" and r["card_h"] > 150
    assert len(r["kbd_h"]) == 1 and min(r["kbd_h"]) > 100, "desktop: one USB keyboard, no phantom PS/2"


def test_real_windows_scan_does_not_fail():
    """На справжній Windows (CI): перелік HID-пристроїв і читання не падають, навіть якщо мишей немає."""
    import engine as E
    import pytest
    if not E.IS_WIN:
        pytest.skip("Windows HID")
    mice = MC.scan()
    assert isinstance(mice, list)
    for m in mice:
        assert m["name"] and m["vendor"] and m["source"] in ("hid", "hidpp")


def test_keyboard_with_mouse_collection_is_not_a_mouse():
    """Ігрові клавіатури мають колекцію миші для макросів, ігрові миші — колекцію клавіатури для макрокнопок."""
    kb = [(0, 0x01, 0x06), (1, 0x01, 0x02), (1, 0x0C, 0x01)]
    assert MC.is_mouse(kb, "Gaming RGB") is False, "keyboard first — a keyboard"
    assert MC.is_mouse([(0, 0x01, 0x02), (1, 0x01, 0x06)], "G102 LIGHTSYNC") is True, "mouse first — a mouse"
    assert MC.is_mouse([(0, 0x01, 0x02)], "Wireless Keyboard and Mouse Combo KB") is False
    assert MC.is_mouse([(-1, 0x01, 0x02)], "USB Optical Mouse") is True
    assert MC.is_mouse([(0, 0x01, 0x06)], "x") is False, "no mouse collection at all"
    # Logitech через HID++ каже тип сама — це головне
    assert MC.is_mouse(kb, "G915", hidpp_type=0) is False
    assert MC.is_mouse(kb, "USB Receiver", hidpp_type=3) is True
    assert MC.read_hidpp(FakeMouse(name=b"G213", kind=0))["type"] == 0


def test_keyboards_are_listed_separately():
    kb = [(0, 0x01, 0x06), (1, 0x01, 0x02), (1, 0x0C, 0x01)]
    assert MC.classify(kb, "Apex 3 TKL") == "keyboard"
    assert MC.classify([(0, 0x01, 0x02), (1, 0x01, 0x06)], "G102") == "mouse", "macro keyboard inside a mouse"
    assert MC.classify([(0, 0x0C, 0x01)], "Headset") is None
    assert MC.classify(kb, "G915", hidpp_type=0) == "keyboard" and MC.classify([], "x", hidpp_type=7) is None
    import engine as E
    was = E.IS_WIN
    E.IS_WIN = False
    try:
        r = MC.scan_all()
    finally:
        E.IS_WIN = was
    assert [m["kind"] for m in r["mice"]] == ["mouse"]
    assert [k["bus"] for k in r["keyboards"]] == ["usb"], "one keyboard — one card"


def test_one_card_per_device():
    k = lambda name, bus="usb", src="hid", vendor="SteelSeries": dict(key=name + bus, kind="keyboard", name=name,
                                                                        vendor=vendor, bus=bus, source=src)
    usb, ps2 = k("Apex 3 TKL"), k("Standard PS/2 Keyboard", "ps2", "ps2", "Standard keyboards")
    # настільний ПК: примарна PS/2 поруч із USB — прибрати
    assert MC.dedupe({"keyboards": [usb, ps2]}, laptop=False)["keyboards"] == [usb]
    # ноутбук: вбудована — справжня
    assert MC.dedupe({"keyboards": [usb, ps2]}, laptop=True)["keyboards"] == [usb, ps2]
    # інших клавіатур немає — PS/2 лишається
    assert MC.dedupe({"keyboards": [ps2]}, laptop=False)["keyboards"] == [ps2]
    # той самий пристрій двічі (кабель і приймач, два інтерфейси) — одна картка, з HID++
    a = dict(k("G915 TKL", vendor="Logitech"), source="hid")
    b = dict(k("G915  TKL", vendor="Logitech"), source="hidpp", hz=1000)
    assert MC.dedupe({"keyboards": [a, b]}, laptop=False)["keyboards"] == [b]
    m1 = dict(key="a", kind="mouse", name="G102 LIGHTSYNC Gaming Mouse", vendor="Logitech", source="hidpp")
    m2 = dict(m1, key="b", source="hid")
    assert MC.dedupe({"mice": [m2, m1]}, laptop=False)["mice"] == [m1]
