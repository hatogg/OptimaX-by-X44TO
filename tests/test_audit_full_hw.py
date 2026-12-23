"""Повний аудит 7.9.0, залізо: відкат брандмауера й SMB1, «не прочитали» замість «усе гаразд», вбудована графіка,
звіт, перевірка збірки, диски, стрес-тести. Windows підмінено: PowerShell і kernel32 — фальшиві."""
import ctypes
import os
import subprocess
import sys
import tempfile
import time

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import crashlog as CL
import dumpanalyzer as DA
import engine as E
import hardware as H
import healthcheck as HC
import hwinfo as HI
import hwnative as HN
import hwreport as R
import hwtests as HT
import inspection as IN
import perfdiag as PD


def _win(monkeypatch, out, rc=0):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "ps", lambda *a, **k: (rc, out))


# H1
def test_firewall_and_smb1_fix_check_state_first(monkeypatch):
    ops = HC.fix_tweak("fw_on", {}).ops + HC.fix_tweak("smb1_off", {}).ops
    assert len(ops) == 4 and all(op[4] and op[4][0] == "ps" for op in ops), ops
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    for op, state in ((ops[0], "True"), (ops[3], "Disabled")):
        monkeypatch.setattr(E, "ps", lambda *a, _s=state, **k: (0, _s))
        assert E._cmd_pre(op[4]) == "already"
    monkeypatch.setattr(E, "ps", lambda *a, **k: (0, "False"))
    assert E._cmd_pre(ops[0][4]) == ""


# M1, M2
def test_event_query_returns_empty_list_not_nothing():
    assert "ConvertTo-Json -InputObject $r" in CL.EVENTS_PS.format(days=1)
    assert "ConvertTo-Json -InputObject $r" in DA.DRIVER_PS


def test_blocked_powershell_is_unknown_not_healthy(monkeypatch):
    _win(monkeypatch, "[TIMEOUT]", -9)
    with pytest.raises(RuntimeError):
        CL.read_events()
    assert DA.problem_devices() is None
    assert HC.check_devices(dict(devices=DA.problem_devices()))["st"] == HC.UNKNOWN

    def broken(*a, **k):
        raise RuntimeError("event log")
    monkeypatch.setattr(CL, "analyze", broken)
    assert DA.windows_health(lambda *_: None)["status"] == HT.NA


# L3, L4
def test_disabled_device_is_fine_and_nameless_one_is_shown(monkeypatch):
    monkeypatch.setattr(CL, "analyze", lambda *a, **k: dict(days=30, incidents=[]))
    _win(monkeypatch, '[{"name":"UHD","cls":"Display","code":22}]')
    assert DA.windows_health(lambda *_: None)["status"] == HT.PASS
    _win(monkeypatch, '[{"name":null,"id":"PCI\\\\VEN_8086","cls":null,"code":28}]')
    assert DA.problem_devices()[0]["name"].startswith("PCI")


# M3
def test_integrated_graphics_is_not_discrete():
    for n in ("Intel(R) Arc(TM) B390 GPU", "Intel(R) Arc(TM) B370 GPU", "AMD Radeon(TM) 8060S Graphics",
              "AMD Radeon(TM) 8050S Graphics", "AMD Radeon(TM) R7 Graphics", "AMD Radeon(TM) 780M"):
        assert H.is_integrated(n, 4.0), n
    for n in ("Intel(R) Arc(TM) B580 Graphics", "Intel(R) Arc(TM) Pro B60", "AMD Radeon RX 6800M",
              "AMD Radeon R7 200 Series", "AMD Radeon RX 7800 XT"):
        assert not H.is_integrated(n, 8.0), n


# M4
def test_report_scrub_keeps_format_and_keys():
    words = [("Max", "<user>")]
    got = R._scrub(dict(f=R.FORMAT, k="hwc.r.temp_max", p="C:\\Users\\Max\\a", w="Maximum"), words)
    assert got == dict(f=R.FORMAT, k="hwc.r.temp_max", p="C:\\Users\\<user>\\a", w="Maximum")


# M5
def test_inspection_compares_model_suffix():
    hw = dict(cpu="12th Gen Intel(R) Core(TM) i5-12400F", gpus=[("NVIDIA GeForce RTX 3060", 12.0, "")],
              disks=[dict(size_gb=1000)])

    def st(field, value, gpu=None):
        h = dict(hw, gpus=[(gpu, 12.0, "")]) if gpu else hw
        return next(x[3] for x in IN.compare_claimed({field: value}, h) if x[0] == field)
    assert st("gpu", "RTX 3060 Ti") == HT.FAIL
    assert st("gpu", "RTX 4070 Ti Super", "NVIDIA GeForce RTX 4070") == HT.FAIL
    assert st("gpu", "RX 7900 XTX", "AMD Radeon RX 7900 XT") == HT.FAIL
    assert st("gpu", "RTX 3060 12GB") == st("gpu", "RTX3060") == HT.PASS
    assert st("gpu", "RTX3060Ti", "NVIDIA GeForce RTX 3060 Ti") == HT.PASS
    assert st("cpu", "i5-12400F 2.5GHz") == st("disk", "1 ТБ") == HT.PASS


# M6
def test_usb_stick_and_data_disk_do_not_fail_health(monkeypatch):
    monkeypatch.delenv("SystemDrive", raising=False)

    def st(letter, free, total, bus=""):
        d = dict(name="d", health="Healthy", bus=bus, free=[dict(l=letter, free=free, total=total)])
        return HC.check_disk(dict(disks=[d]))["st"]
    assert st("E", 7.6, 7.7, "USB") == HC.OK
    assert st("D", 20.0, 100.0) == HC.OK
    assert st("D", 5.0, 1000.0) == HC.WARN
    assert st("C", 7.0, 500.0) == HC.BAD


# M7
def test_bench_file_is_deleted_by_windows_when_process_dies(monkeypatch):
    seen = []

    class Fn:
        def __call__(self, *a):
            seen.append(a)
            return 5

    class K32:
        CreateFileW, ReadFile, WriteFile, SetFilePointerEx, CloseHandle = Fn(), Fn(), Fn(), Fn(), Fn()
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(ctypes, "WinDLL", lambda *a, **k: K32(), raising=False)
    HT._RawFile("x", create=True)
    HT._RawFile("x", create=False)
    assert seen[0][5] & 0x04000000 and not seen[1][5] & 0x04000000


# M10
@pytest.mark.skipif(os.name == "nt", reason="фальшивий власник папки")
def test_fat_volume_owner_everyone_is_accepted(monkeypatch):
    import secfs as SF
    folder = tempfile.mkdtemp()
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(SF, "owner_sid", lambda p: "S-1-1-0")
    monkeypatch.setattr(HT, "_volume_has_acls", lambda f: False, raising=False)
    assert HT._disk_dir_ok(folder)
    monkeypatch.setattr(HT, "_volume_has_acls", lambda f: True)
    assert not HT._disk_dir_ok(folder)


# M11
def test_store_app_is_not_a_windows_update():
    now = int(time.time())
    hist = [dict(t="9NZVDKPMR9RD-Mozilla.Firefox", rc=2, ts=now - 86400),
            dict(t="2026-07 Cumulative Update for Windows 11", rc=2, ts=now - 120 * 86400)]
    assert HC.check_wu(dict(ts=now, ps=dict(wuhist=hist, wusvc="Manual")))["st"] != HC.OK


# M12
def test_idle_igpu_without_driver_is_not_an_alarm():
    hw = dict(H._from_demo("gaming"), gpu_no_driver=["amd"], dgpu=True)
    assert next(c for c in H.build_check(hw) if c["id"] == "driver")["level"] == "info"
    hw.update(gpu_no_driver=["nvidia"])
    assert next(c for c in H.build_check(hw) if c["id"] == "driver")["level"] == "fail"


# L2
def test_spin_up_read_is_not_counted(tmp_path):
    state, calls = dict(reads=0, read_errors=0, slow=0), []

    def read_at(off):
        calls.append(off)
        if len(calls) == 1:
            time.sleep(0.6)
        return True
    HT._scan_loop(read_at, 1 << 30, 0.1, str(tmp_path / "o"), state, [])
    assert state["slow"] == 0 and state["reads"] == len(calls) - 1


# L5, L6
def test_every_crash_is_counted_and_minidump_codes_are_known():
    ev = [dict(id=41, prov="Microsoft-Windows-Kernel-Power", ts=t, props=[c] + ["0"] * 6)
          for t, c in ((1000, "278"), (1600, "292"), (2200, "26"))]
    assert sorted(i["code"] for i in CL.incidents(ev)) == [26, 278, 292]
    assert CL.describe_code(0x1000007E) == CL.describe_code(0x7E)


# L8
def test_edid_over_255_hz():
    b = bytearray(128)
    b[:8] = b"\x00\xff\xff\xff\xff\xff\xff\x00"
    b[18], b[19] = 1, 4
    b[54:72] = bytes([0, 0, 0, 0xFD, 0x02, 48, 360 - 255, 30, 255, 140, 1, 10, 32, 32, 32, 32, 32, 32])
    m = HI.parse_edid(bytes(b))
    assert (m["min_hz"], m["max_hz"]) == (48, 360)


# L9, L10
def test_mobile_ryzen_advice_and_zen2():
    assert PD.undervolt_advice(dict(cpu="AMD Ryzen Z1 Extreme", laptop=True))["state"] == "limited"
    assert H.cpu_platform("AMD Ryzen 7 5700U with Radeon Graphics", True) == ""
    assert H.cpu_platform("AMD Ryzen 5 7520U with Radeon Graphics", True) == ""
    assert H.cpu_platform("AMD Ryzen 5 5600U with Radeon Graphics", True) == "zen"


# L1, L7, L11, M8, M9 — сторінка
def _page():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    import pages_hwcenter as PH
    return PH


def test_stress_duration_by_clock():
    PH = _page()
    r = PH.HwCenterPage.stress_result("cpu", {"cpu": dict(state="done", t=20.0)}, [{}] * 15, "", {})
    assert r["rows"][1][1].startswith("20 ")


def test_sensor_step_does_not_drift(monkeypatch):
    PH = _page()
    now = [100.0]
    monkeypatch.setattr(PH.time, "time", lambda: now[0])

    class Run:
        def poll(self):
            return dict(state="running")

    class Sensors:
        samples = []

        def sample(self, dt):
            self.samples.append({})

    class Box:
        runs, sensors, samples, describe, danger, next_sensor = {"a": Run()}, Sensors(), [], None, "", 0.0
    for i in range(21):  # тіки по 0.499 с: стара «next = now + 1» давала замір раз на 1.5 с
        now[0] = 100.0 + i * 0.499
        PH.TestBox.tick(Box)
    assert len(Box.sensors.samples) >= 10


def test_chkdsk_codes(monkeypatch):
    PH = _page()
    got = []
    monkeypatch.setattr(PH.Ask, "ask", lambda *a, **k: True)
    monkeypatch.setattr(PH.HT, "save", lambda cfg, r: got.append(r["status"]))

    class Page:
        db_disk, fs_btn = {}, None

        class main:
            @staticmethod
            def run_quick(title, job, busy=None, on_done=None):
                for rc in (2, 3):
                    on_done(dict(rc=rc))
    PH.HwCenterPage.chkdsk(Page())
    assert got == [HT.PASS, HT.WARN]


def test_battery_worst_of_two_and_occupied_slots(monkeypatch):
    PH = _page()
    got = []
    monkeypatch.setattr(PH.HT, "save", lambda cfg, r: got.append(r))

    class Page:
        lap_view = type("V", (), {"set": lambda self, r: None})()
        battery_rows = staticmethod(lambda b: [])

        def refresh_overview(self):
            pass

        def run_bg(self, job, done):
            done([dict(wear=2), dict(wear=45)])
    PH.HwCenterPage.load_battery(Page())
    assert got[0]["status"] == HT.FAIL
    s17 = lambda mb: (17, 0, bytes([17, 0x22] + [0] * 10) + mb.to_bytes(2, "little") + bytes(20), [])  # noqa: E731
    monkeypatch.setattr(HN, "parse_smbios", lambda raw: ([s17(8192), s17(0)], (3, 2)))
    mods = HI.smbios_details(b"x")["modules"]
    assert sum(1 for m in mods if m.get("mb")) == 1
    src = open(PH.__file__, encoding="utf-8").read()
    assert "len(ram.get('modules') or [])} /" not in src


def test_one_pass_stress_has_no_minutes(monkeypatch):
    PH = _page()
    import vramtest as VT
    asked, started, box = [], [], []
    monkeypatch.setattr(PH.Ask, "ask", lambda p, t, text, *a, **k: asked.append(text) or True)
    monkeypatch.setattr(VT, "start", lambda pct, ad, mb, igpu: started.append(mb))

    class Page:
        STRESS_MODES, ONE_PASS = PH.HwCenterPage.STRESS_MODES, ("vram", "storage")
        st_mode_i, st_min_i = 4, 4
        st_box = type("B", (), {"busy": False, "start": lambda self, runs, f, d, **k: box.append(d)})()

        class main:
            hw = dict(gpus=[("Intel Arc A770", 16.0, "")])

        def gpu_plan(self):
            return {}
    monkeypatch.setattr(PH.LOG, "write", lambda *a: None)
    PH.HwCenterPage.start_stress(Page())
    assert started == [16384] and "60" not in asked[0]
    assert box[0]({}, {})[2] == 0
