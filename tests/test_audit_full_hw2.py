"""Повний аудит 7.9.0, залізо (частина 2): диспетчер фону, «Чому лагає?», SMART, датчики. Windows підмінено."""
import os
import sys
import tempfile
import threading
import time

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import cpusensors as CS
import engine as E
import hardware as H
import hwtests as HT
import monitor as M
import procmon as PM
import sensors as S
import storagehealth as SH

ENG = "pid_{}_luid_0x00000000_0x{:08X}_phys_0_eng_0_engtype_3D"


# ───────── «Чому лагає?» ─────────
def _lag(monkeypatch, seconds=2, work=0.0, pids=None, shared=None, **data):
    import fpstest as FT
    import gpuinfo as GI
    seen = dict(pcie=[], samples=[], at=[], pid=iter(pids or [10] * seconds))

    class Q:
        ok = True

        def __init__(self, *a):
            pass

        def collect(self):
            seen["at"].append(time.monotonic())
            time.sleep(work)
            d = dict(cpu=40, cores={"0,0": 60}, avail_mb=12000, temp={}, passive={}, **data)
            if shared:
                d["pshared"] = shared
            return d

        def close(self):
            pass

    class Nv:
        def read(self, pcie=False):
            seen["pcie"].append(pcie)
            return {}

        def close(self):
            pass

    class Temp:
        def read(self):
            return 60, "coretemp"

    class Procs:
        def sample(self):
            return {}
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(M, "Pdh", Q)
    monkeypatch.setattr(M, "ProcSampler", Procs)
    monkeypatch.setattr(M, "_nvml", Nv)
    monkeypatch.setattr(M, "foreground_pid", lambda: next(seen["pid"]))
    monkeypatch.setattr(M, "foreground_process", lambda: "game.exe")
    monkeypatch.setattr(CS, "CpuTemp", Temp)
    monkeypatch.setattr(GI, "process_modules", lambda pid: [])
    monkeypatch.setattr(FT, "find_presentmon", lambda *a: None)
    monkeypatch.setattr(M, "summarize", lambda samples, *a, **k: seen["samples"].extend(samples) or {})
    E.CANCEL.clear()
    M.lag_diagnosis(dict(ram_gb=32), seconds, lambda *a: None, None)
    return seen


@pytest.mark.skipif(sys.platform == "win32", reason="підмінені лічильники")
def test_lag_counts_each_gpu_and_disk_apart(monkeypatch):
    r = _lag(monkeypatch, gpu3d={ENG.format(10, 0xAAAA): 72.0, ENG.format(9, 0xBBBB): 24.0},
             disk_idle={"0 C:": 100.0, "1 D:": 0.0, "_Total": 50.0},
             disk_rd={"0 C:": 0.0002, "1 D:": 0.080}, disk_qs={"0 C:": 0, "1 D:": 9})
    s = r["samples"][0]
    assert s["gpu"] == 72.0, "дві карти не додаються"
    assert s["disk"] == 100.0 and s["disk_inst"] == "1 D:", "зайнятий диск не ховається за _Total"
    assert r["pcie"] == [True, True]
    assert M.DIAG_ARRAY["disk_idle"].startswith("\\PhysicalDisk(*)") and "disk_idle" not in M.DIAG_SINGLE


@pytest.mark.skipif(sys.platform == "win32", reason="підмінені лічильники")
def test_lag_sample_is_a_second_and_alt_tab_is_not_vram_spill(monkeypatch):
    shared = {"pid_1_luid_0x00000000_0x0000AAAA_phys_0": 300 << 20,
              "pid_2_luid_0x00000000_0x0000AAAA_phys_0": 1500 << 20}
    r = _lag(monkeypatch, seconds=3, work=0.3, pids=[1, 2, 2], shared=shared)
    assert [s["shared_d"] for s in r["samples"]] == [0.0, 0.0, 0.0]
    assert r["at"][2] - r["at"][0] < 2.3, "робота не подовжує крок: замір i — секунда i"


# ───────── фонові процеси ─────────
def test_recorder_stops_at_the_limit_and_drops_quiet_processes(monkeypatch):
    calls = []
    monkeypatch.setattr(PM, "MAX_SAMPLES", 2)
    monkeypatch.setattr(PM, "_demo_sample", lambda g, i: calls.append(i) or dict(procs={}))
    monkeypatch.setattr(E, "IS_WIN", False)
    r = PM.Recorder("game.exe")
    for _ in range(5):
        r.sample()
    assert len(r.samples) == 2 and len(calls) == 2
    assert PM._quiet(0.05, 100, 0.2, 0) and not PM._quiet(0.0, 1600, 0, 0) and not PM._quiet(0.0, 1, 40, 0)


def test_overlay_frames_reach_the_background_analysis():
    t0 = 1000.0
    frames = []
    for sec in range(62):  # заміри фону — раз на 3 с; на 30–32 і 45–47 с FPS падає
        n = 30 if sec in (31, 46) else 120
        frames += [(t0 + sec + k / n, 8.0) for k in range(n)]
    fps = PM.per_second(frames, t0)
    assert fps[0] is None and fps[-1] is None and fps[31] == 30 and fps[10] == 120
    samples = [dict(t=t, procs={"updater.exe": (50.0 if t in (33, 48) else 1.0, 100, 0, 0)}) for t in range(3, 61, 3)]
    for s in samples:
        s["procs"]["heavy.exe"] = (10.0, 100, 0, 0)
    res = PM.analyze(samples, "game.exe", fps)
    by = {p["name"]: p for p in res["processes"]}
    assert res["fps"] and by["updater.exe"]["suspect"]
    assert PM.per_second([], t0) == []


def test_without_frames_the_background_is_not_cleared(monkeypatch):
    res = PM.analyze([dict(procs={"a.exe": (30.0, 100, 0, 0)})] * 20, "game.exe", None)
    out = PM.session_result(res)
    assert out["status"] == HT.NA
    quiet = PM.session_result(PM.analyze([dict(procs={})] * 20, "game.exe", None))
    assert quiet["status"] == HT.PASS


# ───────── SMART ─────────
def _attrs(**kv):
    """a233=(100, 5000) -> {233: {...}}"""
    return {int(k[1:]): dict(id=int(k[1:]), name=k, current=c, worst=c, threshold=0, raw=r) for k, (c, r) in kv.items()}


def _page(*rows):
    b = bytearray(512)
    for i, (aid, cur, raw) in enumerate(rows):
        o = 2 + 12 * i
        b[o], b[o + 3], b[o + 4] = aid, cur, cur
        b[o + 5:o + 11] = raw.to_bytes(6, "little")
    return bytes(b)


def test_samsung_temperature_from_be_and_high_bytes_of_sector_counters():
    s = SH.ata_summary(_attrs(a190=(66, 34), a5=(100, 0x7D0_0000_0000), a197=(100, 0x1_0000_0000),
                              a198=(100, 0x2_0000_0000)), ssd=True, vendor="samsung")
    assert s["temperature"] == 34
    assert s["reallocated"] == 0 and s["pending"] == 0 and s["offline_uncorrectable"] == 0
    assert SH.assess(dict(ata=s))["status"] == HT.PASS


def test_life_is_not_guessed_for_foreign_attributes():
    wd = _attrs(a169=(100, 630), a233=(100, 240000), a177=(100, 0))
    for v in ("wd", "sandisk", ""):
        assert "life_left" not in SH.ata_summary(wd, ssd=True, vendor=v), v
    assert SH.ata_summary(_attrs(a233=(88, 0)), ssd=True, vendor="intel")["life_left"] == 88
    assert SH.ata_summary(_attrs(a177=(95, 60)), ssd=True, vendor="samsung")["life_left"] == 95
    smi = _attrs(a160=(100, 0), a161=(100, 0), a163=(100, 0), a169=(100, 42), a177=(100, 0))
    assert SH.ata_summary(smi, ssd=True)["life_left"] == 42
    info = dict(ata=SH.ata_summary(wd, ssd=True, vendor="wd"), wear=0, health="Healthy", media="SSD")
    info["assess"] = SH.assess(info)
    assert SH.health_label(info)[1] is None and dict(SH.rows(info))["sh.r.life"] is None
    page = _page((0xA9, 100, 630), (0xE9, 100, 9), (0xB1, 100, 0))
    assert H.smart_summary(page, model="WDC WDS500G2B0A")["life"] is None
    page = _page((0xA0, 100, 0), (0xA1, 100, 100), (0xA3, 100, 20), (0xA9, 100, 42), (0xB1, 100, 0))
    assert H.smart_summary(page, model="ADATA SU650")["life"] == 42


def test_mx500_single_pending_sector_and_low_life_wording():
    ata = dict(pending=1)
    bad = SH.assess(dict(name="CT500MX500SSD1", ata=ata))
    assert bad["status"] != HT.FAIL and bad["findings"][0][1] == "sh.f.pending_mx500"
    assert SH.assess(dict(name="CT500MX500SSD1", ata=dict(pending=8)))["status"] == HT.FAIL
    assert SH.assess(dict(name="ST2000DM008", ata=ata))["status"] == HT.FAIL
    assert [k for _l, k, _a in SH.assess(dict(ata=dict(life_left=8)))["findings"]] == ["sh.f.wear_high"]
    assert [k for _l, k, _a in SH.assess(dict(ata=dict(life_left=0)))["findings"]] == ["sh.f.worn"]


@pytest.mark.skipif(sys.platform == "win32", reason="підмінені запити до диска")
def test_nvme_behind_raid_is_still_read(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(SH, "read_ata", lambda n: {})
    monkeypatch.setattr(SH, "read_nvme", lambda n: dict(temperature=44, percentage_used=3))
    monkeypatch.setattr(SH, "read_nvme_identify", lambda n: {})
    d = SH.disk_health(dict(id="0", name="x", media="SSD", bus="RAID"))
    assert d["assess"]["temperature"] == 44
    out, w = [], S.WinReader.__new__(S.WinReader)
    w.hw, w.disk_cache = dict(disks=[dict(id="0", name="x", media="SSD", bus="RAID")]), {}
    w.disks(out)
    assert out[0]["value"] == 44


@pytest.mark.skipif(sys.platform == "win32", reason="підмінений список дисків")
def test_diskinfo_reads_the_disks_that_are_there_now(monkeypatch):
    pytest.importorskip("PyQt6")
    import pages_diskinfo as PDI
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(PDI.H, "read_disks", lambda: [dict(id="2", name="new")])
    assert PDI.live_hw(dict(cpu="c", disks=[dict(id="1")]))["disks"] == [dict(id="2", name="new")]
    monkeypatch.setattr(PDI.H, "read_disks", lambda: [])
    assert PDI.live_hw(dict(disks=[dict(id="1")]))["disks"] == [dict(id="1")]


# ───────── датчики ─────────
def test_amd_tj_sel_shift():
    assert S.amd_tctl((int(104 * 8) << 21) | (3 << 16)) == 55.0
    assert S.amd_tctl((int(55 * 8) << 21) | (1 << 16)) == 55.0


@pytest.mark.skipif(sys.platform == "win32", reason="підмінена спільна пам'ять")
def test_lhm_request_does_not_block_the_ui_thread(monkeypatch):
    gate = threading.Event()
    tree = {"ImageURL": "cpu.png", "Children": [{"Text": "CPU Package", "Value": "61 °C"}]}
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(CS, "read_mapping", lambda *a: b"")
    monkeypatch.setattr(CS, "_lhm_fetch", lambda timeout=0.35: gate.wait(3) and tree)
    c = CS.CpuTemp()
    t = time.monotonic()
    assert c.read() == (None, None) and time.monotonic() - t < 1.0
    gate.set()
    c._lhm_thread.join(3)
    assert c.read() == (61.0, "lhm"), "відповідь, що ще йшла, не відкладає джерело на 15 с"
    got = []
    th = threading.Thread(target=lambda: got.append(CS.CpuTemp().read()))
    th.start()
    th.join(3)
    assert got == [(61.0, "lhm")], "фоновий потік, як і раніше, чекає відповіді"


# ───────── імпорт налаштувань ─────────
def test_import_applies_hotkeys():
    import inspect

    import pages_life as PL
    assert 'self.main.set_hotkeys(F.CFG["hotkeys"], quiet=True)' in inspect.getsource(PL)
