"""7.9: правильне розпізнавання мишей і клавіатур — марка, тип, Bluetooth, однакові пристрої, виправлення людини; читання
Rapoo (VT9 Pro, VT2) і платформи SinoWealth (Hator Pulsar) на імітованих мишах; анонімний звіт про пристрій."""
import json
import shutil
import subprocess
from pathlib import Path

import mice as MC
import mouse_rapoo as RP
import mouse_sino as SW
import mousetools as MT
import pytest
import telemetry as TM

BT = r"\\?\hid#{00001812-0000-1000-8000-00805f9b34fb}_dev_vid&0224ae_pid&4510_rev&0001_aabbccddeeff&col0%d#9&1&0&0000#{4d1e}"
KB_FIRST = [(0, 1, 6), (1, 1, 2), (1, 0xC, 1)]


def dev(key="258a:0001", kind="mouse", **kw):
    vid, pid = (int(x, 16) for x in key.split("#")[0].split(":"))
    return MC._finish(dict(dict(key=key, vid=vid, pid=pid), **kw), kind)


def test_bluetooth_paths():
    assert MC._device_key(BT % 1) == MC._device_key(BT % 2) == "24ae:4510"
    assert MC.is_bluetooth(BT % 1) and not MC.is_bluetooth(r"\\?\hid#vid_24ae&pid_4510&mi_00#7&0")
    old = r"\\?\hid#{00001124-0000-1000-8000-00805f9b34fb}_vid&0002046d_pid&b342&col01#8&2&0&0000"
    assert MT.parse_vidpid(old) == (0x046D, 0xB342)
    assert MT.parse_vidpid(r"HID#VID_24AE&PID_4057&MI_00#7") == (0x24AE, 0x4057)


def test_brand_is_not_the_chip_maker():
    v = MC.vendor_name
    assert v(0x258A, "HATOR", 0x2E, "") == "Hator" and v(0x258A, "", 0x2E, "HATOR Pulsar Wireless") == "Hator"
    assert v(0x258A, "SINO WEALTH", 0x2E, "M690-PRO") not in ("SinoWealth", "Hator"), "a shared USB id names no brand"
    assert "SinoWealth" in v(0x258A, "SINO WEALTH", 0x2E, "Gaming Mouse")
    assert v(0x258A, "SINO WEALTH", 0x2F, "Pulsar Wireless") == v(0x258A, "", 0x2F, "KB Cherry MX") == v(0x258A)
    assert v(0x3554, "Pulsar", 0xF508, "X2") == "Pulsar", "the maker string is not a model name"
    assert v(0x24AE, "RAPOO", 1, "Rapoo Gaming Device") == "Rapoo" and v(0x046D) == "Logitech"
    assert v(0x1234, "ACME ") == "ACME" and v(0x1234) == "VID 1234"


def test_kinds():
    k = MC.kinds
    assert k(KB_FIRST, "2.4G Wireless Receiver") == k(KB_FIRST, "") == ("mouse", "keyboard")
    assert k(KB_FIRST, "Gaming KB") == ("keyboard",) and k(KB_FIRST, "2.4G Dual Mode Mouse") == ("mouse",)
    assert k(KB_FIRST, "Apex 3 TKL") == ("keyboard",)
    assert k([(0, 1, 2), (1, 1, 6)], "2.4G Receiver") == ("mouse",), "mouse first: a mouse with macro keys"
    one = [(-1, 1, 6), (-1, 1, 2)]
    assert k(one, "MX Something", bus="bt") == ("mouse", "keyboard"), "Bluetooth has no interface numbers"
    assert k(one, "G-Lab Viper") == ("mouse",), "a single-interface USB mouse with macro keys"
    assert k(KB_FIRST, "2.4G Wireless Keyboard Mouse") == ("mouse", "keyboard"), "a combo says so itself"
    assert k([(-1, 1, 6), (-1, 1, 2)], "x", 3) == ("mouse",) and k([(0, 0xC, 1)], "Headset") == ()
    assert k([(-1, 1, 2), (-1, 0x0D, 5)], "HIDI2C Device") == (), "a laptop touchpad is not a mouse"


def test_unnamed_and_identical_devices():
    names = lambda r: [m["key"] for m in r]  # noqa: E731
    two = MC.dedupe({"mice": [dev("258a:0001"), dev("258a:0002")]}, False)["mice"]
    assert names(two) == ["258a:0001", "258a:0002"], "different ids without a name are different mice"
    same = MC.dedupe({"mice": [dev("24ae:1205#a", name="Rapoo VT9 Pro", source="rapoo", dpi=800),
                               dev("24ae:1205#b", name="Rapoo VT9 Pro", source="rapoo", dpi=1600)]}, False)["mice"]
    assert len(same) == 2 and all(m["twin"] for m in same)
    other = MC.dedupe({"mice": [dev("046d:c539#a", name="G703"), dev("046d:c539#b", name="G305"), dev("046d:c08b", name="G502")],
                       "keyboards": []}, False)["mice"]
    assert [m["twin"] for m in other] == [True, True, False], "different mice on same-id receivers: the first would be opened"
    import pages_mouse as PM
    full = dict(source="hidpp", dpi=800, hz=1000, dpis=[(100, 8000, 50)], rates=[1000])
    assert PM.can_write(dict(full, twin=True)) == {"dpi": False, "hz": False} and PM.can_write(full)["dpi"]

    class Page:
        ms = {"devices": other, "hz_by_dev": {(0x046D, 0xC539): 1000}}
    assert PM._measured(Page, other[0]) is None, "whose rate it was is unknown"
    links = MC.dedupe({"mice": [dev("258a:002f", name="M690-PRO", source="sino"),
                                dev("258a:002e", name="M690-PRO", vendor=dev("258a:002f")["vendor"], source="sino", hz=500)]}, False)
    assert [m["hz"] for m in links["mice"]] == [500], "the link in use wins over the receiver's old copy"
    both_links = MC.dedupe({"mice": [dev("24ae:1205#a", name="Rapoo VT9 Pro"), dev("24ae:4405#b", name="Rapoo VT9 Pro")]},
                           False)["mice"]
    assert len(both_links) == 1, "the same mouse over its cable and receiver"


def test_user_fix(monkeypatch):
    import features as F
    monkeypatch.setitem(F.CFG.data, "hid_fix", {})
    monkeypatch.setattr(F.CFG, "save", lambda *a, **k: True, raising=False)
    kb = dev("258a:002f", "keyboard", name="2.4G Receiver")
    MC.set_fix(kb, "mouse", "Hator<b>", "Pulsar\n2 " + "x" * 99)
    f = MC.fixes()["258a:002f"]
    assert f["vendor"] == "Hator b" and "<" not in f["name"] and len(f["name"]) <= MC.MAX_LABEL
    r = MC.apply_fixes({"mice": [], "keyboards": [kb]}, MC.fixes())
    assert not r["keyboards"] and r["mice"][0]["vendor"] == "Hator b" and r["mice"][0]["kind"] == "mouse"
    r = MC.apply_fixes({"mice": [dict(kb, kind="mouse", dpi=800)], "keyboards": [kb]},
                       {"258a:002f": dict(kind="both", vendor="", name="")})
    assert r["mice"][0]["dpi"] == 800 and r["keyboards"][0]["dpi"] is None and len(r["mice"]) == len(r["keyboards"]) == 1
    two = {"mice": [dict(dev("25a7:fa23#a"), twin=True)], "keyboards": [dict(dev("25a7:fa23#b", "keyboard"), twin=True)]}
    r = MC.apply_fixes(two, {"25a7:fa23": dict(kind="mouse", vendor="Hator", name="")})
    assert [m["vendor"] for m in r["mice"]] == ["Hator"] and [k["key"] for k in r["keyboards"]] == ["25a7:fa23#b"], \
        "a keyboard on its own same-id receiver stays a keyboard"
    MC.set_fix(kb)
    assert MC.fixes() == {}
    F.CFG.data["hid_fix"] = {"x": {}, "258a:002f": {"kind": "rm"}, "258a:0001": 5, 7: {}}
    assert MC.fixes() == {}, "settings.json is data"


# ───────────────────────── Rapoo ─────────────────────────
class Clock:
    t = 0.0

    def sleep(self, s):
        self.t += s

    def now(self):
        self.t += 0.0005
        return self.t


class FakeVt9:
    """Буфер тримає попередню відповідь; кожен drop-й кадр губиться; після прийнятого кадру миша спершу зайнята."""

    def __init__(self, drop=(), asleep=False, empty=False, rid=True):
        self.mem = {0x880: bytes.fromhex("820001ff"), 0x898: bytes.fromhex("01000201"),
                    0x888: bytes.fromhex("90012003b0044006800c001990650200")}
        self.buf, self.next, self.n, self.drop, self.asleep = b"\x01\x00\x00\x00" + b"\x77" * 27, [], 0, set(drop), asleep
        self.empty, self.sent, self.rid = empty, [], b"\xba" if rid else b""

    def write(self, f):
        assert len(f) == 32 and f[0] == 0xBA and f[2] in (RP.READ, RP.BATTERY), "read commands only"
        self.sent.append(f)
        self.n += 1
        if self.asleep or self.n in self.drop:
            return
        if f[2] == RP.BATTERY:
            self.buf = bytes([1, 1, 98]).ljust(31, b"\0")
            return
        data = self.mem[int.from_bytes(f[4:8], "little")][:f[3]]
        self.next = [b"\x02\0\0\0".ljust(31, b"\0"), (b"\x01\0\0\0" + data).ljust(31, b"\0")]

    def get_input(self, rid):
        assert rid == 0xBA
        if self.empty:
            return b""
        if self.next:
            self.buf = self.next.pop(0)
        return self.rid + self.buf


def rapoo(t, pid):
    c = Clock()
    return RP.Rapoo(t, pid, c.sleep, c.now)


def test_rapoo_vt9():
    want = dict(name="Rapoo VT9 Pro", dpi=800, hz=4000, battery=98)
    assert rapoo(FakeVt9(), 0x1205).status() == want
    assert rapoo(FakeVt9(drop=(1, 2, 4)), 0x1205).status() == want, "dropped frames are sent again, stale answers ignored"
    assert rapoo(FakeVt9(rid=False), 0x1205).status() == want, "the captured VT9 Pro answers without the report id"
    assert rapoo(FakeVt9(drop=range(2, 14)), 0x1205).status() == want, "an awake mouse on a bad link gets more tries"
    assert rapoo(FakeVt9(), 0x4405).status()["hz"] == 1000, "the cable has its own rate"
    for t in (FakeVt9(asleep=True), FakeVt9(empty=True)):
        with pytest.raises(RP.RapooError):
            rapoo(t, 0x1205).status()
        assert len(t.sent) == RP.FIRST, "a sleeping mouse is given up on after one register"


class FakeVt2:
    def __init__(self, profile=2):
        self.m = bytearray(0x2200)
        o = 0x400 * profile
        self.m[0x10C] = profile
        self.m[0x880 + o:0x884 + o] = bytes([0x84, 0x55, 1, 0x66])
        self.m[0x888 + o:0x88E + o] = bytes([0x90, 1, 0x20, 3, 0x40, 6])
        self.m[0x896 + o], self.m[0x898 + o] = 2, 1
        self.links, self.busy = set(), 0

    def write(self, f):
        assert f[0] == 6 and f[2] == RP.READ
        self.links.add(f[1])
        a = int.from_bytes(f[4:8], "little")
        self.ans, self.busy = bytes(self.m[a:a + f[3]]), 1

    def get_feature(self, rid):
        assert rid == 8
        if self.busy:
            self.busy = 0
            return b""
        return (b"\x08\x01\0\0\0" + self.ans).ljust(32, b"\0")


def test_rapoo_vt2():
    t = FakeVt2()
    assert rapoo(t, 0x1422).status() == dict(name="Rapoo VT2", dpi=800, hz=2000, battery=None) and t.links == {0xA5}
    with pytest.raises(RP.RapooError):
        t.m[0x10C] = 9  # такого профілю немає
        rapoo(t, 0x4622).status()


def test_rapoo_never_guesses():
    table = bytes.fromhex("90012003b0044006800c001990650200")
    assert RP.dpi_at(table, 2) == 1200 and RP.dpi_at(table, 3) is None, "a stage that is switched off"
    assert RP.dpi_at(b"\xff" * 16, 0) is None and RP.dpi_at(b"", 0) is None
    assert RP.candidate(0x24AE, 0x1205, 0xFF00, 0x0E) and not RP.candidate(0x24AE, 0x186A, 0xFF00, 0x0E)


# ───────────────────────── SinoWealth: Hator Pulsar, Redragon, Kilonova ─────────────────────────
KILONOVA = ("08210000000000006411043600030007000f001f003f009f0000000000000000").ljust(304, "0") + "a500"


class FakeSino:
    def __init__(self, fw=b"2315", linked=True, block=KILONOVA, code=0x21):
        self.fw, self.linked, self.code, self.ask, self.sent = fw, linked, code, 0, []
        self.data = bytes.fromhex(block).ljust(520, b"\0")

    def set_feature(self, b):
        assert len(b) == 8 and b[0] == 5 and b[1] in (0x01, 0x80, 0x90, 0x11, 0x21) and not any(b[2:]), "read commands only"
        self.ask = b[1]
        self.sent.append(b[1])

    def get_feature(self, rid):
        if rid == 8:
            return self.data if self.ask == self.code else b""
        body = {1: self.fw, 0x80: bytes([self.linked, 1]), 0x90: b"\x11\x46"}[self.ask]
        return (bytes([5, self.ask]) + body).ljust(8, b"\0")


def sino(t, pid=0x2F):
    return SW.Sino(t, t, pid, sleep=lambda s: None)


def test_sinowealth_known_and_unknown_firmware():
    st = sino(FakeSino()).status()  # справжній знімок Kilonova 3335IC з OpenMouse
    assert (st["dpi"], st["hz"], st["battery"], st["verified"]) == (1600, 1000, 70, True)
    st = sino(FakeSino(fw=b"9999")).status()  # як Hator: протокол той самий, таблиці DPI не знаємо
    assert (st["dpi"], st["hz"], st["battery"], st["verified"]) == (None, 1000, 70, False)
    assert st["raw"].startswith("9999:1104360003") and TM._RAW_RE.match(st["raw"])
    st = sino(FakeSino(linked=False)).status()
    assert (st["dpi"], st["hz"], st["battery"]) == (None, None, None), "a sleeping mouse: the receiver only has an old copy"
    mute = FakeSino()
    mute.get_feature = lambda rid, get=mute.get_feature: get(rid) if rid == 8 or mute.ask == 1 else b""
    assert sino(mute).status()["dpi"] == 1600, "no answer about the link or battery does not lose the settings"
    assert sino(FakeSino(fw=b"\0\0\0\0")).status()["dpi"] is None
    wired = FakeSino(fw=b"2945", code=0x11, block=("0811000000000000641303350001000200040008000c00").ljust(304, "0") + "a500")
    st = sino(wired, 0x2E).status()
    assert (st["dpi"], st["hz"], st["battery"]) == (1000, 500, None) and 0x90 not in wired.sent
    for bad in (FakeSino(block="0821" + "00" * 152), FakeSino(code=0x11)):
        with pytest.raises(SW.SinoError):
            sino(bad).status()


# ───────────────────────── звіт автору ─────────────────────────
def test_device_report_is_anonymous_and_accepted_by_the_relay():
    m = dev("258a:002f", name="2.4G Receiver", maker="SINO WEALTH", raw="9999:11043600",
            caps=["1:ff00:0001:0/0/520", "evil; rm", "0:0001:0002:8/0/0"])
    fixed = MC.apply_fixes({"mice": [], "keyboards": [dict(m, kind="keyboard")]},
                           {"258a:002f": dict(kind="mouse", vendor="Hator", name="")})["mice"][0]
    again = TM.device_payload(fixed, "mouse", "Hator", "x")
    assert again["was"] == "keyboard" and "Hator" not in again["was_brand"], "what OptimaX itself got wrong"
    p = TM.device_payload(m, "mouse", "Hator", "Pulsar <Wireless>")
    assert p["caps"] == ["1:ff00:0001:0/0/520", "0:0001:0002:8/0/0"] and p["name"] == "Pulsar Wireless" and p["raw"]
    bt = TM.device_payload(dev("24ae:4510", name="Миша Олени", bus="bt"), "mouse", "Rapoo", "MT760")
    assert "Олени" not in json.dumps(bt, ensure_ascii=False)
    big = TM.device_payload(dict(m, caps=["1:ff00:0001:0/0/520"] * 99), "both", "Ж" * 99, "Ж" * 99)
    assert len(json.dumps(big, ensure_ascii=False, separators=(",", ":")).encode()) <= TM.MAX_BYTES
    node = shutil.which("node")
    if not node:
        return
    src = (Path(__file__).resolve().parents[1] / "tools/stats-relay/worker.js").read_text(encoding="utf-8")
    bad = [dict(p, **{"is": "toString"}), dict(p, id="x"), dict(p, brand="<a href>"), dict(p, name=5), None, dict(p, app="1.evil.com")]
    js = src.replace("export default", "const worker =") + (
        f"\nfor (const p of {json.dumps([p, bt, big])}) console.log(deviceMessage(validateDevice(p)) + '\\n====');"
        f"\nconsole.log({json.dumps(bad)}.map((p) => validateDevice(p) === null).join());"
        f"\nglobalThis.fetch = async (u, o) => (console.log('TG ' + JSON.parse(o.body).text.includes('258a:002f')), {{ok: true}});"
        f"\nconst raw = {json.dumps(json.dumps(p))};"
        "\nworker.fetch(new Request('https://x/v1/result', {method: 'POST', body: raw, headers: {'content-length': "
        "String(raw.length)}}), {}).then((r) => console.log(r.status));")
    out = subprocess.run([node, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr
    assert "258a:002f" in out.stdout and "Hator Pulsar Wireless" in out.stdout and "undefined" not in out.stdout
    assert out.stdout.split()[-4:] == [",".join(["true"] * 6), "TG", "true", "204"], out.stdout


def test_windows_device_nodes():
    """Справжній Windows (CI): контейнер кожної HID-колекції читається без винятків."""
    import engine as E
    if not E.IS_WIN:
        pytest.skip("Windows HID")
    for path in MC._paths(MC._win()):
        cont, name = MC._node(path)
        assert isinstance(name, str) and (not cont or len(cont) == 36), path


UI = r"""
import json, os, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
from PyQt6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)
import features as F, mice as MC, pages_mouse as PM, telemetry as TM, ui_kit as UK
F.CFG["hid_fix"] = {}
def d(key, kind="mouse", **kw):
    vid, pid = (int(x, 16) for x in key.split(":"))
    return MC._finish(dict(dict(key=key, vid=vid, pid=pid), **kw), kind)
RES = {"mice": [d("24ae:1205", name="Rapoo VT9 Pro", source="rapoo", dpi=800, hz=4000, battery=98, verified=True),
                d("258a:002f", name="HATOR Pulsar Wireless", source="sino", hz=1000, battery=70, raw="9999:1104"),
                d("25a7:fa23", name="2.4G Receiver", unsure=True)],
       "keyboards": [d("25a7:fa23", "keyboard", name="2.4G Receiver", unsure=True),
                     d("258a:010c", "keyboard", name="Gaming KB"), d("24ae:4510", "keyboard", name="Клавіатура Олени", bus="bt")]}
MC.scan_all = lambda: {k: MC._sorted(v) for k, v in MC.apply_fixes(RES, MC.fixes()).items()}
class Main(QWidget):
    _workers = set()
    def toast(self, *a): pass
app.setStyleSheet(UK.build_qss())
page = PM.MousePage(Main())
page.resize(1180, 900); page.show()
def settle():
    import time
    end = time.time() + 20
    while (page.ms.get("dev_busy") or Main._workers) and time.time() < end:
        app.processEvents(); time.sleep(0.01)
    for _ in range(20): app.processEvents()
settle()
R = {"vendors": [m["vendor"] for m in page.ms["devices"]], "can": [PM.can_write(m) for m in page.ms["devices"]]}
shot = os.environ.get("SHOT")
if shot:
    for i, m in enumerate(page.ms["devices"]):
        PM.open_device(page, m); PM.open_device(page, m); settle(); page.grab().save(f"{shot}{i}.png")
dlg = PM.FixDialog(page, page.ms["devices"] + page.ms["keyboards"][1:])
sent = []
TM.send = lambda p, log=None, asked=False: sent.append([p, asked])
i = next(i for i, x in enumerate(dlg.devices) if x["bus"] == "bt")
dlg.dev.setCurrentIndex(i); R["bt_name"] = dlg.name.text()
i = next(i for i, x in enumerate(dlg.devices) if x["key"] == "25a7:fa23")
dlg.dev.setCurrentIndex(i); dlg.kind.select(0, True); dlg.brand.setEditText("Hator"); dlg.name.setText("Stellar")
dlg.share.setChecked(True); dlg.name.setText("Stellar 2"); dlg.name.setText("Stellar"); R["preview"] = json.loads(dlg.what.toPlainText())
if shot: dlg.show(); settle(); dlg.grab().save(shot + "dlg.png")
dlg._save(); PM.refresh_devices(page); settle()
R["sent"], R["fix"] = sent, MC.fixes()
R["after"] = [[m["vendor"], m["name"]] for m in page.ms["devices"]]; R["kbds"] = [k["name"] for k in page.ms["keyboards"]]
PM._moved(page, 0x258A, 0x010C); settle(); R["moved"] = MC.fixes().get("258a:010c")
MC.set_fix(d("258a:010c", "keyboard"), "keyboard"); PM.refresh_devices(page); settle()
PM._moved(page, 0x258A, 0x010C); R["kept"] = MC.fixes()["258a:010c"]["kind"]
F.CFG["hid_fix"] = {}; PM.refresh_devices(page); settle(); n = len(sent)
dlg = PM.FixDialog(page, page.ms["devices"]); dlg.dev.setCurrentIndex([x["key"] for x in dlg.devices].index("25a7:fa23"))
dlg.brand.setEditText("Hator"); dlg._save(); R["quiet"], R["only_brand"] = len(sent) - n, MC.fixes()["25a7:fa23"]
dlg = PM.FixDialog(page, page.ms["devices"]); dlg.dev.setCurrentIndex([x["key"] for x in dlg.devices].index("25a7:fa23"))
dlg._auto(); R["auto"] = MC.fixes()
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_page_and_fix_dialog():
    import sys

    from _util import ROOT, env_for, tail
    p = subprocess.run([sys.executable, "-c", UI], cwd=ROOT, env=env_for("gaming"), capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert {"Rapoo", "Hator"} <= set(r["vendors"]) and not any(c["dpi"] or c["hz"] for c in r["can"])
    assert r["bt_name"] == "", "a Bluetooth name is given by a person: not put into the report by itself"
    assert r["sent"] == [[r["preview"], True]] and r["preview"]["is"] == "mouse" and r["preview"]["brand"] == "Hator"
    assert ["Hator", "Stellar"] in r["after"] and "2.4G Receiver" not in r["kbds"]
    assert r["moved"]["kind"] == "both", "a “keyboard” that moves the pointer is a mouse too"
    assert r["kept"] == "keyboard", "a person's answer is not overridden by movement"
    assert r["quiet"] == 0, "nothing is sent without the tick"
    assert r["only_brand"] == {"kind": "both", "vendor": "Hator", "name": ""}, "untouched fields are not corrections"
    assert r["auto"] == {}


def test_scan_groups_by_device(monkeypatch):
    """Сам обхід колекцій: Bluetooth — один пристрій, два приймачі з одним кодом — два, відповідь Rapoo не обов'язкова."""
    import types
    A, B = "11111111-0000-0000-0000-000000000001", "11111111-0000-0000-0000-000000000002"
    # шлях: (контейнер, назва Bluetooth, vid, pid, page, usage, продукт)
    cols = {BT % 1: (A, "Миша Олени", 0x24AE, 0x4510, 1, 2, ""), BT % 2: (A, "Миша Олени", 0x24AE, 0x4510, 1, 6, ""),
            "x&mi_00#1": (A, "", 0x25A7, 0xFA23, 1, 2, "2.4G Receiver"), "x&mi_00#2": (B, "", 0x25A7, 0xFA23, 1, 6, "2.4G Receiver"),
            "r&mi_00": (A, "", 0x24AE, 0x1205, 1, 2, "Rapoo Gaming Device"), "r&mi_01": (A, "", 0x24AE, 0x1205, 0xFF00, 0x0E, "")}
    monkeypatch.setattr(MC, "_win", lambda: {"k": types.SimpleNamespace(CloseHandle=lambda h: 1)})
    monkeypatch.setattr(MC, "_paths", lambda api: list(cols))
    monkeypatch.setattr(MC, "_open", lambda api, p, *a, **k: None if k else p)  # для розмови не відкривається — спить
    monkeypatch.setattr(MC, "_info", lambda api, p: dict(zip(("vid", "pid", "page", "usage", "product"), cols[p][2:]), maker="",
                                                          in_len=8, out_len=0, feat_len=0))
    monkeypatch.setattr(MC, "_node", lambda p: cols[p][:2])
    monkeypatch.setattr(MC, "_ps2_keyboards", lambda: [])
    r = MC.dedupe(MC._scan_windows(), False)
    mice = {m["name"]: m for m in r["mice"]}
    assert set(mice) == {"Миша Олени", "2.4G Receiver", "Rapoo VT9 Pro"} and mice["Миша Олени"]["bus"] == "bt"
    assert [k["name"] for k in r["keyboards"]].count("2.4G Receiver") == 1, "a keyboard on its own same-id receiver"
    assert mice["2.4G Receiver"]["twin"] and not mice["Rapoo VT9 Pro"]["twin"]
