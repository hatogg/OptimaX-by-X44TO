"""7.4: підключені миші — HID++ 2.0 на імітованій миші Logitech (лише запити «прочитати»), помилки й тиша пристрою,
приймач із мишею на індексі 1, демо-сканування й картки в розділі «Миша»."""
import os
import sys
import tempfile

from _util import env_for, ROOT, src_path, tail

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
        self.mode_v = MC.ONBOARD
        self.dpi_list = bytes([0, 200 >> 8, 200 & 0xFF, 0xE0, 50, 8000 >> 8, 8000 & 0xFF, 0, 0])
        self.rate_mask = 0b10001011
        self.battery = 42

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
        elif feat == self.features.get(MC.F_BATTERY) and fn == 1 or \
                feat == self.features.get(MC.F_BATTERY_OLD) and fn == 0:
            out = bytes([self.battery, 1, 0])
        elif feat == self.features.get(MC.F_DPI) and fn == 1:
            out = self.dpi_list
        elif feat == self.features.get(MC.F_DPI) and fn == 2:
            out = bytes([0, self.dpi >> 8, self.dpi & 0xFF, 0x03, 0x20])
        elif feat == self.features.get(MC.F_DPI) and fn == 3:
            self.dpi = (p[1] << 8) | p[2]
            out = p[:3]
        elif feat == self.features.get(MC.F_RATE) and fn == 0:
            out = bytes([self.rate_mask])
        elif feat == self.features.get(MC.F_RATE) and fn == 1:
            out = bytes([self.rate_ms])
        elif feat == self.features.get(MC.F_RATE) and fn == 2:
            self.rate_ms = p[0]
            out = b""
        elif feat == self.features.get(MC.F_ONBOARD) and fn == 2:
            out = bytes([self.mode_v])
        elif feat == self.features.get(MC.F_ONBOARD) and fn == 1:
            self.mode_v = p[0]
            out = b""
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
    assert {k: r[k] for k in ("name", "dpi", "hz", "index", "type")} == {
        "name": "G102 LIGHTSYNC Gaming Mouse", "dpi": 800, "hz": 1000, "index": MC.WIRED, "type": 3}
    assert r["dpis"] == [(200, 8000, 50)] and r["rates"] == [125, 250, 500, 1000] and r["mode"] is None
    # сканування — лише читання: DeviceName 0/1/2, getSensorDpiList (1), getSensorDpi (2), getReportRateList (0),
    # getReportRate (1), getOnboardMode (2) — жодних set*
    assert m.functions() <= {(MC.F_NAME, 0), (MC.F_NAME, 1), (MC.F_NAME, 2), (MC.F_DPI, 1), (MC.F_DPI, 2),
                             (MC.F_RATE, 0), (MC.F_RATE, 1), (MC.F_ONBOARD, 2)}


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
R["kbd"] = len(MC.scan_all()["keyboards"])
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
    assert r["measured"] == "≈1K Гц · виміряно"
    assert r["kbd"] == 1, "desktop: one USB keyboard, no phantom PS/2"


def test_real_windows_scan_does_not_fail():
    """На справжній Windows (CI): перелік HID-пристроїв і читання не падають, навіть якщо мишей немає."""
    import engine as E
    import pytest
    if not E.IS_WIN:
        pytest.skip("Windows HID")
    mice = MC.scan()
    assert isinstance(mice, list)
    for m in mice:
        assert m["name"] and m["vendor"] and m["source"] in ("hid",) + MC.PROTOCOLS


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


def test_dpi_list_rates_and_mode():
    """getSensorDpiList з діапазоном «від, 0xE000|крок, до», getReportRateList (біт n — n+1 мс), режим профілю."""
    m = FakeMouse(features={**FEATURES, MC.F_ONBOARD: 11})
    m.dpi_list = bytes([0, 200 >> 8, 200 & 0xFF, 0xE0, 50, 8000 >> 8, 8000 & 0xFF, 0, 0])
    m.rate_mask = 0b10001011  # 1, 2, 4, 8 мс
    h = MC.Hidpp(m)
    assert h.dpi_list() == [(200, 8000, 50)]
    assert h.rates_ms() == [1, 2, 4, 8]
    assert h.mode() == MC.ONBOARD
    h.set_mode(MC.HOST)
    h.set_dpi(1600)
    h.set_rate_ms(2)
    assert (h.mode(), h.dpi(), h.rate_ms()) == (MC.HOST, 1600, 2)
    r = MC.read_hidpp(m)
    assert r["dpis"] == [(200, 8000, 50)] and r["rates"] == [125, 250, 500, 1000] and r["mode"] == MC.HOST


def test_snap_and_valid_record():
    m = {"dpis": [(200, 8000, 50)]}
    assert MC.snap_dpi(m, 830) == 850 and MC.snap_dpi(m, 50) == 200 and MC.snap_dpi(m, 99999) == 8000
    assert MC.snap_dpi({"dpis": [(400, 400, 1), (800, 800, 1), (1600, 1600, 1)]}, 1100) == 800
    good = {"t": "hidpp", "p": "046d:c092", "n": "mouse", "i": 255, "mode": 1, "dpi": 800, "rate": 1}
    assert MC.valid_rec(good)
    for bad in (dict(good, p="046d:c092 & calc"), dict(good, n="x"), dict(good, i=0), dict(good, mode=3),
                dict(good, dpi="800"), dict(good, rate=9), dict(good, dpi=True), dict(good, i=None)):
        assert not MC.valid_rec(bad), bad


JOURNAL = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import mice as MC, rescue as RS
m = MC.scan_all()["mice"][0]
R = {"before": (MC.DEMO_STATE["mode"], MC.DEMO_STATE["dpi"], MC.DEMO_STATE["ms"])}
log = lambda *a: None
r1 = MC.apply_change(m, log, dpi=1600)
r2 = MC.apply_change(m, log, hz=500)
R["res"] = [bool(r1["ok"]) and not r1["fail"], bool(r2["ok"]) and not r2["fail"]]
R["after"] = (MC.DEMO_STATE["mode"], MC.DEMO_STATE["dpi"], MC.DEMO_STATE["ms"])
undo = E.JOURNAL.get(MC.tweak_id(m))["undo"]
R["undo"] = undo
R["valid"] = all(E.valid_undo(u) for u in undo)
R["rescue"] = [RS.undo_lines(u) for u in undo]
R["revert"] = E.undo_ids([MC.tweak_id(m)], log)
R["restored"] = (MC.DEMO_STATE["mode"], MC.DEMO_STATE["dpi"], MC.DEMO_STATE["ms"])
R["left"] = E.JOURNAL.has(MC.tweak_id(m))
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_change_goes_through_journal_and_reverts():
    """Зміна DPI й частоти — запис журналу зі знімком ДО першої зміни; повторна зміна знімок не перезаписує;
    «повернути» вмикає профіль із пам'яті миші; аварійний .cmd миші не чіпає, а лишає запис для OptimaX."""
    import json
    import subprocess
    p = subprocess.run([sys.executable, "-c", JOURNAL], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["before"] == [MC.ONBOARD, 800, 1]
    assert r["res"] == [True, True] and r["after"] == [MC.HOST, 1600, 2]
    assert r["undo"] == [{"t": "hidpp", "p": "046d:c092", "n": "mouse", "i": 255, "mode": 1, "dpi": 800, "rate": 1}]
    assert r["valid"] and all(x[0].startswith("rem ") for x in r["rescue"])
    assert r["revert"]["undone"] == 1 and r["restored"] == [MC.ONBOARD, 800, 1] and r["left"] is False


def test_precise_dpi_steps():
    m = {"dpis": [(200, 8000, 50)]}
    assert MC.dpi_range(m) == (200, 8000)
    assert MC.dpi_step(m, 800, True) == 850 and MC.dpi_step(m, 800, False) == 750
    assert MC.dpi_step(m, 8000, True) == 8000 and MC.dpi_step(m, 200, False) == 200, "stays in range"
    fixed = {"dpis": [(400, 400, 1), (800, 800, 1), (1600, 1600, 1)]}
    assert MC.dpi_step(fixed, 800, True) == 1600 and MC.dpi_step(fixed, 800, False) == 400


RULER = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import mice as MC, pages_mouse as PM
m = {"dpis": [(200, 8000, 50)]}
r = PM.DpiRuler(800, snap=lambda v: MC.snap_dpi(m, v), fine=lambda v, up: MC.dpi_step(m, v, up))
r.resize(400, 56)
R = {"magnet": r._value(r._x(800) + 5), "free": r._value(r._x(1000)), "far": r._value(r._x(800) + 30)}
print("RESULT " + json.dumps(R))
"""


def test_ruler_magnet():
    import json
    import subprocess
    p = subprocess.run([sys.executable, "-c", RULER], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["magnet"] == 800, "within a few pixels — snaps to 800"
    assert r["free"] % 50 == 0 and 950 <= r["free"] <= 1050
    assert r["far"] != 800 and r["far"] % 50 == 0


def test_openmouse_target_needs_chromium():
    """7.4: OpenMouse працює через WebHID — типовий браузер на Chromium, інакше Edge (є в кожній Windows)."""
    import engine as E
    import mice as MC
    old = (E.IS_WIN, E.reg_get)
    try:
        E.IS_WIN = True
        for prog, want in (("ChromeHTML", MC.OPENMOUSE_URL), ("MSEdgeHTM", MC.OPENMOUSE_URL),
                           ("BraveHTML", MC.OPENMOUSE_URL), ("FirefoxURL-308046B0AF4A39CB", "microsoft-edge:"),
                           (None, "microsoft-edge:")):
            E.reg_get = lambda k, v, p=prog: (1, p) if p else None
            assert MC.openmouse_target().startswith(want), prog
    finally:
        E.IS_WIN, E.reg_get = old
    assert MC.OPENMOUSE_URL == "https://control.openmouse.app/"
    src = open(src_path("pages_mouse.py"), encoding="utf-8").read()
    assert 'tr("mouse.om.open")' in src and "SF.open_external(target)" in src


def test_logitech_battery():
    """7.10: заряд бездротової Logitech — обидві функції HID++; 0 і дротова миша — «не знаємо»."""
    for fid in (MC.F_BATTERY, MC.F_BATTERY_OLD):
        m = FakeMouse(features={**FEATURES, fid: 6})
        assert MC.read_hidpp(m)["battery"] == 42
        m.battery = 0
        assert MC.read_hidpp(m)["battery"] is None
    assert MC.read_hidpp(FakeMouse())["battery"] is None


def test_every_logitech_field_reaches_the_card():
    """Прочитане з миші не губиться дорогою до списку: так ледь не загубився заряд."""
    import inspect
    body = inspect.getsource(MC._scan_windows)
    for k in MC.read_hidpp(FakeMouse()):
        assert f'r["{k}"]' in body or f'r.get("{k}")' in body, k
