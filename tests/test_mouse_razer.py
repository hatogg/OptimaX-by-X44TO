"""7.4: миші Razer — протокол, перенесений з OpenMouse (mouse_razer.py): пакети (еталон — сам код OpenMouse 0.62.0),
таблиця моделей, читання й запис з перевіркою на імітованій миші («зайнята», зіпсований пакет, чужий transaction id,
тиша), запис журналу як дані, повний шлях «змінити → повернути» через журнал."""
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
import mouse_razer as RZ  # noqa: E402
from razer_fake import FakeRazer  # noqa: E402

# encodeRazerRequest з OpenMouse: читання DPI, запис 1600 DPI, HyperPolling 4000 Гц, 500 Гц (0x3f), читання частоти
PACKETS = [
    (RZ.READ_DPI, [1], 0x1F, "001f000000070485010000000000", 0x87),
    (RZ.WRITE_DPI, [1, 6, 0x40, 6, 0x40, 0, 0], 0x1F, "001f000000070405010640064000", 0x07),
    (RZ.WRITE_POLL_X, [0, 2], 0x1F, "001f000000020040000200000000", 0x40),
    (RZ.WRITE_POLL, [2], 0x3F, "003f000000010005020000000000", 0x06),
    (RZ.READ_POLL_X, [0], 0xFF, "00ff00000002 00c0000000000000".replace(" ", ""), 0xC2),
]


def dev(fake):
    return RZ.Razer(fake, fake.pid, sleep=lambda s: None)


def test_packets_match_openmouse():
    for cmd, args, tid, head, chk in PACKETS:
        p = RZ.encode(cmd, args, tid)
        assert p.hex().startswith(head) and p[88] == chk and len(p) == 90, cmd


def test_products():
    v3 = RZ.product(0x00C1)
    assert v3["model"] == "Viper V3 Pro" and v3["tid"] == 0x1F and v3["rates"] == RZ.RATES_8K and v3["high"]
    assert v3["commit"] == 0x1F and v3["verified"] and v3["max_dpi"] == 35000
    assert RZ.product(0x0084)["store"] == 0x00, "DeathAdder V2 — NOSTORE"
    assert RZ.product(0x007A)["tid"] == 0x3F and RZ.product(0x0078) is None
    assert RZ.product(0x00A3) is None and RZ.product(0x008A) is None, "own drivers in OpenMouse — not claimed"
    assert RZ.candidate(0x1532, 0x00C1, 1, 2) and not RZ.candidate(0x1532, 0x00C1, 0xFF00, 1)
    assert RZ.candidate(0x1532, 0x0043, 0xFF00, 1) and not RZ.candidate(0x046D, 0x00C1, 1, 2)
    assert RZ.dpi_ranges(0x00C1) == [(100, 35000, 50)]


def test_read_and_write_with_busy_and_corrupt_replies():
    f = FakeRazer(dpi=(1600, 1600), hz=1000, busy=2, corrupt=1)
    d = dev(f)
    st = d.status()
    assert st["name"] == "Razer Viper V3 Pro" and st["dpi"] == 1600 and st["hz"] == 1000 and st["battery"] == 66
    assert st["rates"] == [125, 500, 1000, 2000, 4000, 8000]
    assert d.set_dpi(3200) == (3200, 3200)
    assert d.set_hz(4000) == 4000
    commits = [p for p in f.sent if p[6:8] == b"\x00\x40"]
    assert [p[8] for p in commits] == [0x00, 0x01], "HyperPolling write, then its commit"
    try:
        d.set_hz(250)
        raise AssertionError("rate outside the model's list accepted")
    except RZ.RazerError:
        pass
    wired = dev(FakeRazer(pid=0x00C0, hz=500))
    assert wired.hz() == 500 and wired.set_hz(1000) == 1000


def test_silence_and_wrong_transaction_id():
    for f in (FakeRazer(silent=True), FakeRazer(tid=0x3F)):
        assert dev(f).probe() is False
        try:
            dev(f).status()
            raise AssertionError("silence turned into a value")
        except RZ.RazerError:
            pass


def test_snapshot_restore_and_record():
    f = FakeRazer(dpi=(800, 800), hz=1000)
    d = dev(f)
    rec = d.snapshot("1532:00c1")
    assert rec == {"t": "razer", "p": "1532:00c1", "n": "mouse", "dpi": [800, 800], "hz": 1000}
    assert MC.valid_rec(rec)
    d.set_dpi(6400)
    d.set_hz(8000)
    d.restore(rec)
    assert f.dpi == [800, 800] and f.hz == 1000
    for bad in (dict(rec, p="1532:00c1 & x"), dict(rec, p="1532:0078"), dict(rec, p="046d:c092"),
                dict(rec, dpi=[50, 50]), dict(rec, dpi=[800]), dict(rec, dpi=[True, 800]), dict(rec, hz=333),
                dict(rec, hz="1000"), dict(rec, t="atk"), dict(rec, n="x")):
        assert not MC.valid_rec(bad), bad
    f.keep_dpi = True
    f.dpi = [1600, 1600]
    try:
        d.restore(rec)
        raise AssertionError("unverified restore reported as done")
    except RZ.RazerError:
        pass


JOURNAL = r"""
import json, os, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
sys.path.insert(0, os.path.join("tests", "scripts"))
import engine as E
E.IS_WIN = False
import mice as MC, rescue as RS, mouse_razer as RZ
from razer_fake import FakeRazer, Opened
fake = FakeRazer(dpi=(800, 800), hz=1000)
MC.open_device = Opened(fake)
m = dict(key="1532:00c1", kind="mouse", name="Razer Viper V3 Pro", vendor="Razer", vid=0x1532, pid=0x00C1,
         dpi=800, hz=1000, source="razer", dpis=RZ.dpi_ranges(0x00C1), rates=list(RZ.RATES_8K), verified=True)
log = lambda *a: None
R = {}
r1 = MC.apply_change(m, log, dpi=1600)
r2 = MC.apply_change(m, log, hz=4000)
R["res"] = [bool(r1["ok"]) and not r1["fail"], bool(r2["ok"]) and not r2["fail"]]
R["after"] = [fake.dpi, fake.hz]
undo = E.JOURNAL.get(MC.tweak_id(m))["undo"]
R["undo"] = undo
R["valid"] = all(E.valid_undo(u) for u in undo)
R["rescue"] = [RS.undo_lines(u) for u in undo]
fake.refuse_hz = {2000}
r3 = MC.apply_change(m, log, hz=2000)
R["refused"] = bool(r3["fail"] or r3.get("partial"))
R["revert"] = E.undo_ids([MC.tweak_id(m)], log)
R["restored"] = [fake.dpi, fake.hz]
R["left"] = E.JOURNAL.has(MC.tweak_id(m))
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_change_goes_through_journal_and_reverts():
    """Зміна в миші Razer — запис журналу зі знімком ДО першої зміни, повторна зміна його не перезаписує; частоту,
    яку миша не прийняла, не названо «готово»; «повернути» повертає DPI й частоту; аварійний .cmd мишу не чіпає."""
    p = subprocess.run([sys.executable, "-c", JOURNAL], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["res"] == [True, True] and r["after"] == [[1600, 1600], 4000]
    assert r["undo"] == [{"t": "razer", "p": "1532:00c1", "n": "mouse", "dpi": [800, 800], "hz": 1000}]
    assert r["valid"] and all(x[0].startswith("rem ") for x in r["rescue"])
    assert r["refused"] is True
    assert r["revert"]["undone"] == 1 and r["restored"] == [[800, 800], 1000] and r["left"] is False
