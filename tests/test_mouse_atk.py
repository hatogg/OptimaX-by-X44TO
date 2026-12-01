"""7.4: миші ATK / VXE — протокол, перенесений з OpenMouse (mouse_atk.py): кадри й контрольні суми, кодування DPI
кожного сенсора (еталон — сам код OpenMouse 0.62.0), читання з імітованої миші, запис із перевіркою, знімок і
відкат сирими байтами, запис журналу як дані, повний шлях «змінити → повернути» через журнал."""
import json
import os
import subprocess
import sys
import tempfile

from _util import ROOT, env_for, tail

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "scripts"))
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import mice as MC  # noqa: E402
import mouse_atk as ATK  # noqa: E402
from atk_fake import FakeAtk  # noqa: E402

# (сенсор, DPI, рядок ступеня) — з atkPackDpiStageForSensor самого OpenMouse; None — сенсор такого не приймає
VECTORS = [
    ("PAW3950Ultra", 850, [0x54, 0x54, 0x00, 0xad]),
    ("PAW3950Ultra", 2670, [0x0a, 0x0a, 0x44, 0xfd]),
    ("PAW3950Ultra", 5750, [0x3e, 0x3e, 0x88, 0x51]),
    ("PAW3950Ultra", 7080, [0xc3, 0xc3, 0x88, 0x47]),
    ("PAW3950Ultra", 18150, [0xa2, 0xa2, 0x22, 0xef]),
    ("PAW3950Ultra", 49, None),
    ("PAW3950Ultra", 42000, [0xdb, 0xdb, 0x33, 0x6c]),
    ("PAW3950", 3200, [0x3f, 0x3f, 0x00, 0xd7]),
    ("PAW3950", 4250, [0x54, 0x54, 0x00, 0xad]),
    ("PAW3950", 16150, [0x42, 0x42, 0x44, 0x8d]),
    ("PAW3950", 23850, [0xdc, 0xdc, 0x44, 0x59]),
    ("PAW3950", 25950, [0x06, 0x06, 0x88, 0xc1]),
    ("PAW3950", 49, None),
    ("PAW3950", 36000, [0x67, 0x67, 0x55, 0x32]),
    ("PAW3950DM", 1450, [0x1c, 0x1c, 0x00, 0x1d]),
    ("PAW3950DM", 2500, [0x31, 0x31, 0x00, 0xf3]),
    ("PAW3950DM", 3900, [0x4d, 0x4d, 0x00, 0xbb]),
    ("PAW3950DM", 9500, [0xbd, 0xbd, 0x00, 0xdb]),
    ("PAW3950DM", 22450, [0xc0, 0xc0, 0x44, 0x91]),
    ("PAW3950DM", 49, None),
    ("PAW3950DM", 36000, [0x67, 0x67, 0x55, 0x32]),
    ("PAW3395Ultra", 2900, [0x39, 0x39, 0x00, 0xe3]),
    ("PAW3395Ultra", 3950, [0x4e, 0x4e, 0x00, 0xb9]),
    ("PAW3395Ultra", 10600, [0xd3, 0xd3, 0x00, 0xaf]),
    ("PAW3395Ultra", 18650, [0x74, 0x74, 0x44, 0x29]),
    ("PAW3395Ultra", 19350, [0x82, 0x82, 0x44, 0x0d]),
    ("PAW3395Ultra", 49, None),
    ("PAW3395Ultra", 30000, [0x57, 0x57, 0x88, 0x1f]),
    ("PAW3395", 2550, [0x32, 0x32, 0x00, 0xf1]),
    ("PAW3395", 5350, [0x6a, 0x6a, 0x00, 0x81]),
    ("PAW3395", 19000, [0x7b, 0x7b, 0x44, 0x1b]),
    ("PAW3395", 24600, [0xeb, 0xeb, 0x44, 0x3b]),
    ("PAW3395", 25300, [0xf9, 0xf9, 0x44, 0x1f]),
    ("PAW3395", 49, None),
    ("PAW3395", 30000, [0x57, 0x57, 0x88, 0x1f]),
    ("PAW3395SE", 1250, [0x1d, 0x1d, 0x00, 0x1b]),
    ("PAW3395SE", 5100, [0x77, 0x77, 0x00, 0x67]),
    ("PAW3395SE", 15600, [0xb7, 0xb7, 0x22, 0xc5]),
    ("PAW3395SE", 16300, [0xbf, 0xbf, 0x22, 0xb5]),
    ("PAW3395SE", 17600, [0xcf, 0xcf, 0x22, 0x95]),
    ("PAW3395SE", 49, None),
    ("PAW3395SE", 18000, [0xd3, 0xd3, 0x22, 0x8d]),
    ("PAW3315", 900, [0x07, 0x07, 0x00, 0x47]),
    ("PAW3315", 5100, [0x31, 0x31, 0x00, 0xf3]),
    ("PAW3315", 8600, [0x54, 0x54, 0x00, 0xad]),
    ("PAW3315", 12100, [0x77, 0x77, 0x00, 0x67]),
    ("PAW3315", 12800, [0x7e, 0x7e, 0x00, 0x59]),
    ("PAW3315", 49, None),
    ("PAW3315", 16000, [0x9e, 0x9e, 0x00, 0x19]),
    ("PAW3311", 2300, [0x15, 0x15, 0x00, 0x2b]),
    ("PAW3311", 3000, [0x1c, 0x1c, 0x00, 0x1d]),
    ("PAW3311", 6500, [0x3f, 0x3f, 0x00, 0xd7]),
    ("PAW3311", 9300, [0x5b, 0x5b, 0x00, 0x9f]),
    ("PAW3311", 12100, [0x77, 0x77, 0x00, 0x67]),
    ("PAW3311", 49, None),
    ("PAW3311", 15000, [0x94, 0x94, 0x00, 0x2d]),
    ("CORE26K", 4600, [0x5b, 0x5b, 0x00, 0x9f]),
    ("CORE26K", 8100, [0xa1, 0xa1, 0x00, 0x13]),
    ("CORE26K", 13700, [0x11, 0x11, 0x44, 0xef]),
    ("CORE26K", 24900, [0xf1, 0xf1, 0x44, 0x2f]),
    ("CORE26K", 25600, [0xff, 0xff, 0x44, 0x13]),
    ("CORE26K", 49, None),
    ("CORE26K", 26000, [0x07, 0x07, 0x88, 0xbf]),
    ("PAW3955Master", 4530, [0xb1, 0x11, 0xb1, 0x11, 0x00, 0xd1]),
    ("PAW3955Master", 6980, [0x43, 0x1b, 0x43, 0x1b, 0x00, 0x99]),
    ("PAW3955Master", 13490, [0xb1, 0x34, 0xb1, 0x34, 0x00, 0x8b]),
    ("PAW3955Master", 26720, [0x5f, 0x68, 0x5f, 0x68, 0x00, 0xc7]),
    ("PAW3955Master", 39250, [0x51, 0x99, 0x51, 0x99, 0x00, 0x81]),
    ("PAW3955Master", 49, None),
    ("PAW3955Master", 40000, [0x3f, 0x9c, 0x3f, 0x9c, 0x00, 0x9f]),
]
# кадри з weBuildCmdPayload OpenMouse
FRAMES = [
    (0x08, [0, 0, 0x0C, 4], "0800000c040000000000000000000035"),
    (0x10, [], "1000000000000000000000000000003d"),
    (0x07, [0, 0, 0, 2, 1, 0x54], "070000000201540000000000000000ef"),
]


def test_codec_matches_openmouse():
    for sensor, dpi, row in VECTORS:
        assert ATK.pack_stage(sensor, dpi) == row, (sensor, dpi)
        if row:
            assert ATK.unpack_stage(sensor, row) == (dpi, dpi), (sensor, dpi)
            assert ATK.dpi_ok(sensor, dpi)
    for cmd, data, hexs in FRAMES:
        assert ATK.frame(cmd, data).hex() == hexs
    assert ATK.unpack_stage("PAW3395", [0x0F, 0x0F, 0, 0]) is None, "bad checksum is not a value"


def test_ranges_and_rates():
    assert ATK.dpi_ranges("PAW3395") == [(100, 30000, 50)]
    assert ATK.dpi_ranges("PAW3950") == [(50, 30000, 50), (30100, 36000, 100)]
    assert not ATK.dpi_ok("PAW3320", 200), "asymmetric X/Y steps are not offered"
    assert ATK.rates(0x1014) == [125, 250, 500, 1000, 2000, 4000, 8000]
    assert ATK.rates(0x101A) == [125, 250, 500, 1000], "1K receiver"
    assert ATK.rates(0x1014, 1000)[-1] == 1000
    assert ATK.supported(0x373B, 0x1014, 0xFF02, 2, 17) and not ATK.supported(0x373B, 0x1085, 0xFF02, 2, 17)
    assert not ATK.supported(0x373B, 0x1014, 0xFF04, 2, 17) and not ATK.supported(0x3554, 0xF58A, 0xFF02, 2, 17)


def test_identify():
    assert ATK.resolve(0x373B, 0x9999, "1,8")["sensor"] == "PAW3950Ultra"
    assert ATK.resolve(0x373B, 0x1014)["name"] == "ATK F1 PRO", "catalog by USB id"
    assert ATK.resolve(0x373B, 0x9999)["sensor"] is None, "unknown — no DPI codec guessed"
    dev = ATK.Atk(FakeAtk(cidmid=None), 0x373B, 0x9999, product="A9 Ultimate")
    assert dev.sensor() is None and dev.name() == "ATK A9 Ultimate"


def test_status_and_writes():
    fake = FakeAtk(stages=((800, 800), (1600, 1600)), active=1)
    dev = ATK.Atk(fake, 0x373B, 0x1014)
    st = dev.status()
    assert st["name"] == "ATK F1 Ultimate 2.0" and st["hz"] == 1000 and st["dpi"] == 1600
    assert st["dpis"][0] == (10, 10000, 10) and st["rates"][-1] == 8000
    assert dev.set_hz(4000) == 4000 and fake.mem[0:2] == bytes([0x20, 0x35])
    assert dev.set_dpi(3200) == (3200, 3200) and dev.dpi() == 3200
    assert ATK.unpack_stage("PAW3950Ultra", fake.mem[0x0C:0x10]) == (800, 800), "other stage untouched"
    sent = {f[0] for f in fake.sent}
    assert sent <= {ATK.CMD_READ, ATK.CMD_WRITE, ATK.CMD_CIDMID}
    assert {a for a, _d in fake.writes} == {0x0000, 0x0010}, "writes only the polling pair and the active stage"
    try:
        dev.set_hz(333)
        raise AssertionError("unsupported rate accepted")
    except ATK.AtkError:
        pass


def test_silent_mouse_times_out():
    dev = ATK.Atk(FakeAtk(silent=True), 0x373B, 0x1014)
    try:
        dev.status()
        raise AssertionError("silence turned into a value")
    except ATK.AtkError:
        pass


def test_snapshot_restore_and_record():
    fake = FakeAtk(hz_code=0x02, stages=((400, 400), (800, 800), (1600, 1600)))
    dev = ATK.Atk(fake, 0x373B, 0x1014)
    rec = dev.snapshot("373b:1014")
    assert rec["t"] == "atk" and rec["poll"] == [0x02, 0x53] and len(rec["rows"]) == 3
    assert ATK.valid_rec(rec) and MC.valid_rec(rec)
    dev.set_hz(8000)
    dev.set_dpi(26000)
    dev.restore(rec)
    assert dev.hz() == 500 and dev.dpi() == 400
    for bad in (dict(rec, p="373b:1014 & calc"), dict(rec, p="046d:c092"), dict(rec, p="373b:1085"),
                dict(rec, poll=[0x03, 0x52]), dict(rec, poll=[True, 0x53]), dict(rec, rows=[[0x0000, [1, 2, 3, 4]]]),
                dict(rec, rows=[[0x000C, [1, 2, 3]]]), dict(rec, rows=[[0x000C, [1, 2, 3, 300]]]),
                dict(rec, rows=rec["rows"] + [rec["rows"][0]]), dict(rec, n="x"), dict(rec, t="hidpp")):
        assert not MC.valid_rec(bad), bad
    fake.keep_dpi = True  # миша не прийняла запис — відкат не каже «готово»
    dev.set_dpi(3200)
    fake.mem[0x0C] ^= 0xFF
    try:
        dev.restore(rec)
        raise AssertionError("unverified restore reported as done")
    except ATK.AtkError:
        pass


JOURNAL = r"""
import json, os, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
sys.path.insert(0, os.path.join("tests", "scripts"))
import engine as E
E.IS_WIN = False
import mice as MC, rescue as RS, mouse_atk as ATK
from atk_fake import FakeAtk, Opened
fake = FakeAtk(hz_code=0x01, stages=((800, 800), (1600, 1600)))
MC.open_device = Opened(fake)
before = bytes(fake.mem[:0x20])
m = dict(key="373b:1014", kind="mouse", name="ATK F1 Ultimate 2.0", vendor="ATK", vid=0x373B, pid=0x1014,
         dpi=800, hz=1000, source="atk", dpis=ATK.dpi_ranges("PAW3950Ultra"), rates=ATK.rates(0x1014))
log = lambda *a: None
R = {}
r1 = MC.apply_change(m, log, dpi=1200)
r2 = MC.apply_change(m, log, hz=4000)
R["res"] = [bool(r1["ok"]) and not r1["fail"], bool(r2["ok"]) and not r2["fail"]]
dev = ATK.Atk(fake, 0x373B, 0x1014)
R["after"] = [dev.dpi(), dev.hz()]
undo = E.JOURNAL.get(MC.tweak_id(m))["undo"]
R["undo"] = undo
R["valid"] = all(E.valid_undo(u) for u in undo)
R["rescue"] = [RS.undo_lines(u) for u in undo]
fake.refuse_hz = {2000}
r3 = MC.apply_change(m, log, hz=2000)
R["refused"] = bool(r3["fail"] or r3.get("partial"))
R["revert"] = E.undo_ids([MC.tweak_id(m)], log)
R["same"] = bytes(fake.mem[:0x20]) == before
R["left"] = E.JOURNAL.has(MC.tweak_id(m))
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_change_goes_through_journal_and_reverts():
    """Зміна в миші ATK — запис журналу зі знімком ДО першої зміни (сирі байти), повторна зміна його не
    перезаписує; частоту, яку миша не прийняла, не названо «готово»; «повернути» відновлює пам'ять миші байт у
    байт; аварійний .cmd миші не чіпає."""
    p = subprocess.run([sys.executable, "-c", JOURNAL], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["res"] == [True, True] and r["after"] == [1200, 4000]
    assert len(r["undo"]) == 1 and r["undo"][0]["t"] == "atk" and r["undo"][0]["poll"] == [0x01, 0x54]
    assert r["valid"] and all(x[0].startswith("rem ") for x in r["rescue"])
    assert r["refused"] is True
    assert r["revert"]["undone"] == 1 and r["same"] is True and r["left"] is False
