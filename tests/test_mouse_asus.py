"""7.4: миші ASUS ROG / TUF — протокол, перенесений з OpenMouse (mouse_asus.py): запити й розбір відповідей
(еталон — сам код OpenMouse 0.62.0), приймач ROG Omni, читання й запис зі збереженням і перевіркою на імітованій
миші, запис журналу як дані, повний шлях «змінити → повернути» через журнал."""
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
import mouse_asus as AS  # noqa: E402
from asus_fake import FakeAsus  # noqa: E402

HARPE, GLADIUS = AS.MICE[0x1A92], AS.MICE[0x1845]


def buf(*b):
    return bytes(b).ljust(64, b"\0")


def test_requests_and_replies_match_openmouse():
    # asusSetDpiRequest / asusSetPollingRateRequest / asusDecode* з OpenMouse на тих самих даних
    assert AS.set_dpi_request(HARPE, 1, 1600, (1, 2, 3)).hex().startswith("513101001f00010203")
    assert AS.set_rate_request(HARPE, 500).hex().startswith("5131040002")
    assert AS.set_rate_request(GLADIUS, 1000).hex().startswith("5131020003")
    assert AS.set_dpi_request(GLADIUS, 0, 12000).hex().startswith("513100007700")
    s = AS.decode_settings(HARPE, buf(0x12, 4, 0, 0, 15, 0, 31, 0, 63, 0, 127, 0, 3, 0, 2, 0, 1, 0))
    assert s == {"dpis": [800, 1600, 3200, 6400], "hz": 1000}
    assert AS.decode_settings(GLADIUS, buf(0x12, 4, 0, 0, 7, 0, 15, 0, 2, 0)) == {"dpis": [800, 1600], "hz": 500}
    assert AS.decode_stage(HARPE, buf(0x12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 3)) == 2
    assert AS.request(0xA0, 0, size=63).hex() == "a0" + "00" * 62
    for bad in ((HARPE, 4, 800), (HARPE, 0, 825), (HARPE, 0, 40000)):
        try:
            AS.set_dpi_request(*bad)
            raise AssertionError(bad)
        except AS.AsusError:
            pass


def test_models_and_collections():
    assert HARPE["name"] == "ROG Harpe Ace Aim Lab Edition" and HARPE["stages"] == 4 and HARPE["step"] == 50
    assert AS.candidate(0x0B05, 0x1A94, 0xFF01, 1) and not AS.candidate(0x0B05, 0x1A94, 0x01, 2)
    assert AS.candidate(0x0B05, AS.OMNI_PID, 0xFF02, 1) and not AS.candidate(0x0B05, 0x9999, 0xFF01, 1)
    assert AS.dpi_ranges(0x1A92) == [(50, 36000, 50)]


def test_direct_mouse_read_write():
    f = FakeAsus(dpis=(400, 800, 1600, 3200), stage=1, hz=1000)
    d = AS.Asus(f, 0x1A92)
    st = d.status()
    assert st["name"] == "ASUS ROG Harpe Ace Aim Lab Edition" and st["dpi"] == 800 and st["hz"] == 1000
    assert st["battery"] == 77 and st["rates"] == [125, 250, 500, 1000], "no booster on its own receiver"
    assert d.set_dpi(1200) == 1200 and f.dpis == [400, 1200, 1600, 3200], "only the active stage"
    assert d.set_hz(500) == 500 and f.saves == 2
    f.refuse_hz = {250}
    assert d.set_hz(250) == 500, "a refused value is reported as what the mouse kept"
    try:
        AS.Asus(FakeAsus(asleep=True), 0x1A92).status()
        raise AssertionError("asleep mouse gave values")
    except AS.AsusError:
        pass


def test_omni_receiver():
    f = FakeAsus(pid=0x1A94, omni=True, booster=True, hz=4000)
    assert AS.omni_mouse(f) == (0x1A94, AS.OMNI_MOUSE_REPORT)
    assert AS.omni_booster(f, AS.OMNI_MOUSE_REPORT) is True
    d = AS.Asus(f, 0x1A94, AS.OMNI_MOUSE_REPORT, AS.OMNI_SIZE, booster=True, via_omni=True)
    st = d.status()
    assert st["hz"] == 4000 and st["rates"][-1] == 8000
    assert all(len(req) == AS.OMNI_SIZE for _rid, req in f.sent)


def test_snapshot_restore_and_record():
    f = FakeAsus(dpis=(400, 800, 1600, 3200), stage=1, hz=1000)
    d = AS.Asus(f, 0x1A92)
    rec = d.snapshot("0b05:1a92")
    assert rec == {"t": "asus", "p": "0b05:1a92", "n": "mouse", "m": "1a92", "dpis": [400, 800, 1600, 3200],
                   "hz": 1000}
    assert MC.valid_rec(rec)
    d.set_dpi(6400)
    f.stage = 2  # користувач перемкнув ступінь кнопкою — відкат усе одно повертає всі ступені
    d.set_dpi(5000)
    d.set_hz(250)
    d.restore(rec)
    assert f.dpis == [400, 800, 1600, 3200] and f.hz == 1000
    omni = dict(rec, p="0b05:1ace", m="1a94")
    assert MC.valid_rec(omni)
    for bad in (dict(rec, p="0b05:1a92 & x"), dict(rec, m="1a94"), dict(rec, p="0b05:9999", m="9999"),
                dict(rec, dpis=[400, 800, 1600]), dict(rec, dpis=[400, 800, 1600, 825]), dict(rec, hz=333),
                dict(rec, hz=True), dict(rec, t="razer"), dict(rec, p="1532:00c1")):
        assert not MC.valid_rec(bad), bad
    f.refuse_hz = {1000}
    f.hz = 500
    try:
        d.restore(rec)
        raise AssertionError("unverified restore reported as done")
    except AS.AsusError:
        pass


JOURNAL = r"""
import json, os, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
sys.path.insert(0, os.path.join("tests", "scripts"))
import engine as E
E.IS_WIN = False
import mice as MC, rescue as RS, mouse_asus as AS
from asus_fake import FakeAsus, Opened
fake = FakeAsus(pid=0x1A94, omni=True, booster=True, dpis=(400, 800, 1600, 3200), stage=1, hz=1000)
MC.open_device = Opened(fake)
m = dict(key="0b05:1ace", kind="mouse", name="ASUS ROG Harpe Ace Aim Lab Edition", vendor="ASUS", vid=0x0B05,
         pid=0x1ACE, dpi=800, hz=1000, source="asus", dpis=AS.dpi_ranges(0x1A94), rates=list(AS.RATES),
         verified=False)
log = lambda *a: None
R = {}
r1 = MC.apply_change(m, log, dpi=1600)
r2 = MC.apply_change(m, log, hz=8000)
R["res"] = [bool(r1["ok"]) and not r1["fail"], bool(r2["ok"]) and not r2["fail"]]
R["after"] = [list(fake.dpis), fake.hz]
undo = E.JOURNAL.get(MC.tweak_id(m))["undo"]
R["undo"] = undo
R["valid"] = all(E.valid_undo(u) for u in undo)
R["rescue"] = [RS.undo_lines(u) for u in undo]
fake.refuse_hz = {2000}
r3 = MC.apply_change(m, log, hz=2000)
R["refused"] = bool(r3["fail"] or r3.get("partial"))
R["revert"] = E.undo_ids([MC.tweak_id(m)], log)
R["restored"] = [fake.dpis, fake.hz]
R["left"] = E.JOURNAL.has(MC.tweak_id(m))
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_change_goes_through_journal_and_reverts():
    """Миша ASUS за приймачем Omni: знімок усіх ступенів і частоти — у журналі до першої зміни; частоту, яку миша
    не прийняла, не названо «готово»; «повернути» повертає все; аварійний .cmd мишу не чіпає."""
    p = subprocess.run([sys.executable, "-c", JOURNAL], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["res"] == [True, True] and r["after"] == [[400, 1600, 1600, 3200], 8000]
    assert r["undo"] == [{"t": "asus", "p": "0b05:1ace", "n": "mouse", "m": "1a94",
                          "dpis": [400, 800, 1600, 3200], "hz": 1000}]
    assert r["valid"] and all(x[0].startswith("rem ") for x in r["rescue"])
    assert r["refused"] is True
    assert r["revert"]["undone"] == 1 and r["restored"] == [[400, 800, 1600, 3200], 1000] and r["left"] is False
