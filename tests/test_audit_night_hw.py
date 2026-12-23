"""Нічний аудит 7.9.0, залізо: стан дисків, одиниці SMART, ядра без V-Cache, час завантаження, зупинка тестів.
Windows підмінено: PowerShell, реєстр і процеси — фальшиві."""
import os
import struct
import sys
import tempfile
import time

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import cpusensors as CS
import engine as E
import hardware as H
import healthcheck as HC
import hwtests as HT
import perfdiag as PD
import storagehealth as SH


# ───────── перевірка збірки ─────────
def _health(*disks):
    hw = dict(H._from_demo("gaming"), disks=[dict(dict(name="?", media="SSD", health="Healthy", wear=0, temp=35,
                                                       letters=[]), **d) for d in disks])
    return next(c for c in H.build_check(hw) if c["id"] == "health")


def test_failing_disk_is_not_hidden_by_a_worn_one():
    c = _health(dict(name="A", wear=55), dict(name="B", health="Unhealthy"))
    assert c["level"] == "warn" and "B" in c["title"], c
    c = _health(dict(name="A", temp=72), dict(name="B", wear=91))
    assert "B" in c["title"], c
    assert "A" in _health(dict(name="A", wear=55), dict(name="B"))["title"]


def test_disk_that_predicts_its_failure_is_not_healthy():
    c = _health(dict(name="A"), dict(name="B", smart_predict=True))
    assert c["level"] == "warn" and "B" in c["title"], c


# ───────── топологія ─────────
def _l3(size: int, mask: int) -> bytes:
    b = bytearray(56)
    struct.pack_into("<II", b, 0, 2, 56)
    b[8] = 3
    struct.pack_into("<I", b, 12, size)
    struct.pack_into("<Q", b, 40, mask)
    return bytes(b)


class _K32:
    def __init__(self, raw):
        self.raw = raw

    def GetLogicalProcessorInformationEx(self, _rel, buf, size):
        size._obj.value = len(self.raw)
        if buf is None:
            return 0
        buf[:len(self.raw)] = self.raw
        return 1


def _topo(monkeypatch, *l3):
    class W:
        kernel32 = _K32(b"".join(_l3(mb << 20, m) for mb, m in l3))
    monkeypatch.setattr(H.ctypes, "windll", W, raising=False)
    return H.cpu_topology()


def test_only_real_vcache_counts_as_vcache(monkeypatch):
    assert "vcache_mask" not in _topo(monkeypatch, (16, 0xFF), (8, 0xFFFF00)), "Ryzen AI 9 HX 370: Zen 5 + Zen 5c"
    assert _topo(monkeypatch, (96, 0xFFFF), (32, 0xFFFF0000))["vcache_mask"] == 0xFFFF
    assert _topo(monkeypatch, (32, 0xFFFF), (96, 0xFFFF0000))["vcache_mask"] == 0xFFFF0000


@pytest.mark.parametrize("cpu,dual", [("AMD Ryzen 9 7945HX3D with Radeon Graphics", True),
                                      ("AMD Ryzen 9 9955HX3D 16-Core Processor", True),
                                      ("AMD Ryzen 9 7950X3D 16-Core Processor", True),
                                      ("AMD Ryzen 9 9900X3D 12-Core Processor", True),
                                      ("AMD Ryzen 7 9800X3D 8-Core Processor", False),
                                      ("AMD Ryzen 9 7945HX with Radeon Graphics", False)])
def test_dual_die_x3d_includes_laptops(cpu, dual):
    assert H._finish(dict(H._from_demo("ryzen"), cpu=cpu))["x3d_dual"] is dual


# ───────── кеш заліза й диски ─────────
def test_hw_cache_expires_and_needs_disks(monkeypatch, tmp_path):
    monkeypatch.setattr(H, "_hw_cache_path", lambda: str(tmp_path / "hw.json"))
    core, st = {"cpu": []}, {"disks": [{"id": "0"}]}
    H._hw_cache_save("k", {"core": core, "storage": None, "pci": None})
    assert H._hw_cache_load("k") is None, "служба сховища не відповіла — наступного запуску питаємо знову"
    H._hw_cache_save("k", {"core": core, "storage": {"disks": []}, "pci": None})
    assert H._hw_cache_load("k") is None, "порожній перелік дисків — теж не відповідь"
    H._hw_cache_save("k", {"core": core, "storage": st, "pci": None})
    assert H._hw_cache_load("k")["storage"] == st
    now = time.time()
    monkeypatch.setattr(H.time, "time", lambda: now + 25 * 3600)
    assert H._hw_cache_load("k") is None, "стан дисків добової давнини — не стан"


def test_health_check_reads_disks_again(monkeypatch):
    ans = {"disks": [dict(id="0", name="B", media="SSD", bus="SATA", health="Unhealthy", size=1e12, wear=3, temp=40)]}
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "ps_json", lambda *_a, **_k: ans)
    monkeypatch.setattr(H.HN, "disks", lambda: [])
    old = dict(disks=[dict(id="0", name="B", health="Healthy", wear=3, temp=40, letters=[])])
    f = HC.collect(old, only=["disk"])
    assert HC.check_disk(f)["st"] == HC.BAD
    monkeypatch.setattr(E, "ps_json", lambda *_a, **_k: None)
    assert HC.collect(old, only=["disk"])["disks"][0]["health"] == "Healthy", "не прочиталося — що було"


# ───────── час завантаження ─────────
def test_boot_time_of_the_previous_boot_is_not_kept(monkeypatch, tmp_path):
    now = [1_800_000_000.0]
    boot = int(now[0] // 60) - 2  # увійшли дві хвилини тому
    ans, calls = [dict(boot=48000, at=boot * 60 - 86400)], []
    monkeypatch.setattr(E, "admin_dir", lambda *_a, **_k: str(tmp_path))
    monkeypatch.setattr(H, "_boot_minute", lambda: boot)
    monkeypatch.setattr(H.time, "time", lambda: now[0])
    monkeypatch.setattr(E, "ps_json", lambda *_a, **_k: calls.append(1) or ans[0])
    H._boot_ms()
    H._boot_ms()
    assert len(calls) == 1, "не частіше ніж раз на _BOOT_TRY"
    ans[0] = dict(boot=21000, at=boot * 60 + 200)
    now[0] += 700
    assert H._boot_ms() == 21000, "Windows записала це завантаження — показуємо його, а не попереднє"
    now[0] += 20 * 3600
    assert H._boot_ms() == 21000 and len(calls) == 2, "далі — з кешу"


# ───────── SMART ─────────
def _attrs(**kw):
    return {int(k[1:]): dict(id=int(k[1:]), name=k, current=100, worst=100, threshold=0, raw=v) for k, v in kw.items()}


def test_written_data_uses_the_vendor_unit():
    f1 = _attrs(a241=24_118)
    assert SH.ata_summary(f1, ssd=True, vendor="kingston")["tb_written"] == 25.9
    assert SH.ata_summary(f1, ssd=True, vendor="wd")["tb_written"] == 25.9
    assert SH.host_io("WDC WDS500G2B0A-00SM50", f1)["host_writes_gb"] == 25_897
    assert SH.ata_summary(_attrs(a246=2_000_000_000), ssd=True, vendor="crucial")["tb_written"] == 1.02
    assert "tb_written" not in SH.ata_summary(f1, ssd=True), "невідомий SSD — не вгадуємо"
    assert SH.ata_summary(_attrs(a241=2_000_000_000), ssd=False)["tb_written"] == 1.02


def test_hdd_has_no_made_up_life(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(SH, "read_ata", lambda _n: {})
    d = SH.disk_health(dict(id="1", name="ST2000DM008", media="HDD", bus="SATA", health="Healthy", wear=0))
    assert SH.health_label(d)[1] is None and dict((r[0], r[1]) for r in d["rows"])["sh.r.life"] is None
    import base64
    blob = bytearray(362)
    blob[2], blob[5], blob[7] = 0xCA, 100, 40  # 40 збоїв адресних міток — не «знос 40 %»
    hdd = [dict(id="1", media="HDD", wear=None)]
    H.apply_smart(hdd, [dict(id="1", v=base64.b64encode(bytes(blob)).decode())])
    assert hdd[0]["wear"] is None


# ───────── датчики ─────────
def test_lhm_in_fahrenheit():
    def tree(v, sid=""):
        return {"Text": "CPU", "ImageURL": "images_icon/cpu.png",
                "Children": [{"Text": "CPU Package", "Value": v, "SensorId": sid}]}
    assert CS.parse_lhm(tree("122.0 °F", "/intelcpu/0/temperature/0")) == (50.0, "cpu package")
    assert CS.parse_lhm(tree("158.0 °F")) == (70.0, "cpu package")
    assert CS.parse_lhm(tree("64.0 °C")) == (64.0, "cpu package")


def test_undervolt_advice_knows_new_cpus():
    st = {n: PD.cpu_family(n)["state"] for n in (
        "Intel(R) Core(TM) Ultra 9 285K", "Intel(R) Core(TM) Ultra 9 285H", "Intel(R) Core(TM) Ultra 7 155H",
        "AMD Ryzen AI 9 HX 370 w/ Radeon 890M", "AMD Ryzen 7 9800X3D 8-Core Processor")}
    assert list(st.values()) == ["bios", "locked_likely", "locked_likely", "limited", "curve_optimizer"], st


# ───────── тести заліза ─────────
def _testproc(tmp_path, poll):
    tp = HT.TestProc.__new__(HT.TestProc)
    tp.out, tp.kind, tp.args, tp.native, tp.stopped = str(tmp_path / "s.json"), "cpu", {}, False, False
    tp.proc = type("P", (), {"poll": poll, "pid": 0})()
    return tp


def test_finished_test_is_not_a_crash(monkeypatch, tmp_path):
    """Процес дописує «done» і виходить саме між читанням стану і перевіркою, чи він живий."""
    done = []
    tp = _testproc(tmp_path, lambda _s: 0 if done else None)
    HT._write(tp.out, dict(state="running"))
    real = HT.json.load

    def load(f):
        d = real(f)
        f.close()  # Windows не дає замінити відкритий файл
        if not done:
            HT._write(tp.out, dict(state="done"))
            done.append(1)
        return d
    monkeypatch.setattr(HT.json, "load", load)
    assert tp.poll()["state"] == "running"
    assert tp.poll()["state"] == "done"


class _Slow:
    """Диск, де один блок триває 30 мс (HDD, випадкові 4 КБ / повільна флешка)."""
    def pwrite(self, buf, _o):
        time.sleep(0.03)
        return len(buf)
    pread = pwrite

    def sync(self):
        pass


@pytest.mark.parametrize("what", ["rand", "seq"])
def test_disk_test_stops_quickly_on_a_slow_drive(tmp_path, what):
    out = str(tmp_path / "s.json")
    open(out + ".stop", "w").close()
    t0 = time.time()
    with pytest.raises(KeyboardInterrupt):
        if what == "rand":
            HT._bench_rand(_Slow(), 1 << 20, False, bytearray(4096), 3, out)
        else:
            HT._bench_seq(_Slow(), 60 << 20, True, bytearray(1 << 20), {}, out)
    assert time.time() - t0 < 1.5
