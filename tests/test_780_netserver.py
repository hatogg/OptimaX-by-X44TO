"""7.8: сервер гри й пінг до нього (gameserver) — розбір подій Kernel-Network, «своя»/віддалена адреса, фільтр
приватних і CGNAT, вибір сервера за лічильниками, вузол «≈» з трасування, рядок оверлея. Без Windows і мережі."""
import os
import socket
import struct
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT

sys.path.insert(0, ROOT)
import gameserver as GS  # noqa: E402
import i18n  # noqa: E402


def v4(pid, size, daddr, saddr, dport, sport):
    return struct.pack("<II", pid, size) + socket.inet_aton(daddr) + socket.inet_aton(saddr) + \
        struct.pack(">HH", dport, sport)


def v6(pid, size, daddr, saddr, dport, sport):
    return struct.pack("<II", pid, size) + socket.inet_pton(socket.AF_INET6, daddr) + \
        socket.inet_pton(socket.AF_INET6, saddr) + struct.pack(">HH", dport, sport)


def test_parse_ipv4_udp_send():
    p = GS.parse_payload(42, v4(1234, 60, "185.40.64.65", "192.168.1.10", 7120, 51000))
    proto, dirn, pid, d, s, dp, sp = p
    assert (proto, dirn, pid, dp, sp) == ("udp", "send", 1234, 7120, 51000)
    assert GS.addr_text(d) == "185.40.64.65" and GS.addr_text(s) == "192.168.1.10"


def test_parse_ipv6_tcp_recv_and_short_data():
    data = v6(77, 1400, "2a00:1450:4001::5", "fe80::1", 443, 50123)
    proto, dirn, pid, d, s, dp, sp = GS.parse_payload(27, data)
    assert (proto, dirn, pid, dp, sp) == ("tcp", "recv", 77, 443, 50123)
    assert GS.addr_text(d) == "2a00:1450:4001::5" and GS.addr_text(s) == "fe80::1"
    assert GS.parse_payload(27, data[:30]) is None       # обрізані дані
    assert GS.parse_payload(12, data) is None            # не send/recv (connect)


def test_decode_raw_uses_same_layout():
    data4 = v4(5, 10, "1.2.3.4", "10.0.0.2", 3000, 4000)
    data6 = v6(5, 10, "2001:4860::8888", "2001:4860::1", 3001, 4001)
    raw = {(43, data4[8:]): 7, (59, data6[8:]): 3}
    out = GS.decode_raw(raw)
    assert out[("udp", "recv", "1.2.3.4", "10.0.0.2", 3000, 4000)] == 7
    assert out[("udp", "recv", "2001:4860::8888", "2001:4860::1", 3001, 4001)] == 3


def record(provider: bytes, eid: int, ulen: int, uptr: int) -> bytes:
    rec = bytearray(104)
    rec[24:40] = provider
    struct.pack_into("<H", rec, 40, eid)
    struct.pack_into("<H", rec, 86, ulen)
    struct.pack_into("<Q", rec, 96, uptr)
    return bytes(rec)


def test_count_record_header_filters():
    import collections
    mem = {0x1000: v4(200, 60, "185.40.64.65", "192.168.1.10", 7120, 51000),
           0x2000: v4(999, 60, "8.8.8.8", "192.168.1.10", 53, 50000)}
    calls = []

    def read(ptr, n):  # адреса може бути всередині даних події (дані після PID — з 8-го байта)
        base = max(b for b in mem if b <= ptr)
        calls.append((base, ptr - base, n))
        return mem[base][ptr - base:ptr - base + n]
    raw = collections.Counter()
    assert GS.count_record(record(GS.PROVIDER_LE, 42, 20, 0x1000), read, raw, {200})
    assert not GS.count_record(record(GS.PROVIDER_LE, 42, 20, 0x2000), read, raw, {200})   # чужий процес
    assert not GS.count_record(record(bytes(16), 42, 20, 0x1000), read, raw, {200})        # інший провайдер
    assert not GS.count_record(record(GS.PROVIDER_LE, 12, 20, 0x1000), read, raw, {200})   # connect, не send/recv
    assert not GS.count_record(record(GS.PROVIDER_LE, 42, 12, 0x1000), read, raw, {200})   # замало даних
    assert sum(raw.values()) == 1
    out = GS.decode_raw(raw)
    assert out == {("udp", "send", "185.40.64.65", "192.168.1.10", 7120, 51000): 1}
    # 7.8: чужий процес — лише PID (pid_at), без копіювання даних події
    calls.clear()
    pid_at = lambda ptr: struct.unpack_from("<I", mem[ptr], 0)[0]  # noqa: E731
    assert not GS.count_record(record(GS.PROVIDER_LE, 42, 20, 0x2000), read, raw, {200}, pid_at)
    assert calls == []
    assert GS.count_record(record(GS.PROVIDER_LE, 42, 20, 0x1000), read, raw, {200}, pid_at)
    assert calls == [(0x1000, 8, 12)]
    assert sum(raw.values()) == 2


def test_public_filter():
    for a in ("10.1.2.3", "172.16.0.1", "192.168.0.5", "100.64.0.1", "100.127.255.254", "127.0.0.1", "224.0.0.251",
              "239.255.255.250", "169.254.10.1", "0.0.0.0", "fe80::1", "fd00::1", "::1", "ff02::fb", "", "junk",
              "::ffff:192.168.1.1"):
        assert not GS.is_public(a), a
    for a in ("185.40.64.65", "8.8.8.8", "100.128.0.1", "2a00:1450:4001::5", "::ffff:8.8.8.8"):
        assert GS.is_public(a), a


def test_remote_of_by_local_set_and_heuristics():
    local = {"192.168.1.10"}
    # поле daddr — це наш ПК (подія «отримано» на старій Windows): віддалена — saddr
    assert GS.remote_of("192.168.1.10", "185.40.64.65", 51000, 7120, local) == ("185.40.64.65", 7120)
    assert GS.remote_of("185.40.64.65", "192.168.1.10", 7120, 51000, local) == ("185.40.64.65", 7120)
    # локальна адреса невідома, але одна приватна — ПК за роутером
    assert GS.remote_of("10.0.0.7", "8.8.8.8", 5000, 53, set()) == ("8.8.8.8", 53)
    # ПК з публічною адресою без NAT: «своя» — та, що в усіх подіях (busiest)
    assert GS.remote_of("203.0.113.9", "185.40.64.65", 6000, 7000, set(), busiest="203.0.113.9") == \
        ("185.40.64.65", 7000)
    # нічого не відомо — daddr
    assert GS.remote_of("1.1.1.1", "8.8.8.8", 1, 2, set()) == ("1.1.1.1", 1)


def test_flows_counts_both_directions_with_swapped_fields():
    local = {"192.168.1.10"}
    raw = {
        ("udp", "send", "185.40.64.65", "192.168.1.10", 7120, 51000): 300,
        ("udp", "recv", "192.168.1.10", "185.40.64.65", 51000, 7120): 280,  # поля «за напрямком»
    }
    fl = GS.flows(raw, local)
    assert fl == {("udp", "185.40.64.65", 7120): [300, 280]}


def test_flows_learns_own_public_address():
    raw = {("udp", "send", "185.40.64.65", "203.0.113.9", 7120, 51000): 200,
           ("udp", "recv", "203.0.113.9", "185.40.64.65", 51000, 7120): 190,
           ("tcp", "send", "151.101.1.1", "203.0.113.9", 443, 52000): 5}
    fl = GS.flows(raw, set())
    assert fl[("udp", "185.40.64.65", 7120)] == [200, 190]


def test_choose_server_prefers_udp_and_needs_threshold():
    fl = {("tcp", "151.101.1.1", 443): [900, 1500],       # CDN на 443 — не сервер
          ("tcp", "52.1.1.1", 2099): [400, 420],          # TCP-сервер гри
          ("udp", "185.40.64.65", 7120): [150, 140],      # UDP-сервер гри — перевага
          ("udp", "192.168.1.1", 1900): [500, 500],       # приватна — ні
          ("udp", "100.70.0.1", 7000): [900, 900],        # CGNAT — ні
          ("udp", "8.8.8.8", 53): [400, 400]}             # DNS — ні
    s = GS.choose_server(fl)
    assert (s["proto"], s["addr"], s["port"], s["packets"]) == ("udp", "185.40.64.65", 7120, 290)
    del fl[("udp", "185.40.64.65", 7120)]
    assert GS.choose_server(fl)["addr"] == "52.1.1.1"
    # телеметрія: мало пакетів чи лише в один бік — не сервер
    assert GS.choose_server({("udp", "20.1.1.1", 9000): [40, 30]}) is None
    assert GS.choose_server({("udp", "20.1.1.1", 9000): [500, 3]}) is None


def test_related_pids_children_and_folder():
    procs = [(100, "Launcher.exe", 1), (200, "Game.exe", 100), (201, "CrashHandler.exe", 200),
             (202, "Helper.exe", 201), (300, "chrome.exe", 1), (400, "Game.exe", 1), (500, "Anticheat.exe", 1)]
    paths = {500: "C:\\Games\\Game\\bin\\Anticheat.exe", 300: "C:\\Program Files\\Chrome\\chrome.exe",
             100: "C:\\Launcher\\Launcher.exe"}
    out = GS.related_pids(procs, 200, "game.exe", "c:\\games\\game", paths.get)
    assert out == {200, 201, 202, 400, 500}


def test_pick_hop_last_public_responder():
    hops = [(1, "192.168.1.1", 1.0), (2, "100.64.0.1", 4.0), (3, "", None), (4, "62.115.1.1", 30.0),
            (5, "185.40.64.1", 41.0), (6, "", None), (7, "", None)]
    assert GS.pick_hop(hops, "185.40.64.65") == ("185.40.64.1", 41.0)
    assert GS.pick_hop([(1, "192.168.1.1", 1.0), (2, "", None)], "185.40.64.65") is None
    assert GS.pick_hop([(5, "185.40.64.65", 40.0), (4, "62.115.1.1", 30.0)], "185.40.64.65") == ("62.115.1.1", 30.0)


def test_orphan_sessions():
    names = ["OptimaXNet111_1", "OptimaXNet222_3", "OptimaXNet333_2", "OptimaX Latency", "OptimaXNetabc_1",
             "OptimaXOverlay111_1", "Eventlog-Security"]
    assert GS.orphan_sessions(names, alive={222}, me=333) == ["OptimaXNet111_1"]


def test_icmp_reply_parsing():
    buf4 = socket.inet_aton("62.115.1.1") + struct.pack("<II", 11013, 31) + bytes(28)
    assert GS.parse_reply4(buf4) == (11013, "62.115.1.1", 31)
    buf6 = struct.pack("<HI", 0, 0) + socket.inet_pton(socket.AF_INET6, "2a00::1") + struct.pack("<I", 0) + \
        bytes(2) + struct.pack("<II", 0, 18)
    assert GS.parse_reply6(buf6) == (0, "2a00::1", 18)


def test_memory_is_validated_and_trimmed():
    dirty = {"game.exe": {"addr": "185.40.64.65", "port": 7120, "proto": "udp", "seen": 10, "ping": 34.2},
             "bad.exe": {"addr": "192.168.1.1", "port": 7000},
             "cmd.exe": {"addr": "& calc", "port": 1},
             "noexe": {"addr": "8.8.8.8", "port": 53},
             "port.exe": {"addr": "8.8.8.8", "port": "53"},
             "hop.exe": {"addr": "8.8.8.8", "port": 7000, "hop": "10.0.0.1", "approx": True}}
    m = GS.clean_memory(dirty)
    assert set(m) == {"game.exe", "hop.exe"}
    assert m["hop.exe"]["approx"] is False and "hop" not in m["hop.exe"]
    mem = {}
    for i in range(5):
        mem = GS.remember(mem, f"g{i}.exe", dict(addr=f"8.8.8.{i + 1}", port=7000, proto="udp"), now=100 + i, keep=3)
    assert set(mem) == {"g2.exe", "g3.exe", "g4.exe"}
    mem = GS.remember(mem, "g4.exe", dict(addr="8.8.8.5", port=7000, ping=20.0), now=200)
    mem = GS.remember(mem, "g4.exe", dict(addr="8.8.8.5", port=7000), now=300)
    assert mem["g4.exe"]["ping"] == 20.0 and mem["g4.exe"]["seen"] == 300  # той самий сервер — медіана лишається


def test_memory_seen_is_finite():
    """7.8: «коли бачено» з settings.json — Infinity / NaN / 1e300 не валять сторінку «Мережа»."""
    import json
    from datetime import datetime
    raw = json.loads('{"a.exe": {"addr": "8.8.8.8", "port": 7000, "seen": Infinity},'
                     ' "b.exe": {"addr": "8.8.4.4", "port": 7000, "seen": NaN},'
                     ' "c.exe": {"addr": "1.1.1.1", "port": 7000, "seen": 1e300},'
                     ' "d.exe": {"addr": "9.9.9.9", "port": 7000, "seen": true},'
                     ' "e.exe": {"addr": "4.4.4.4", "port": 7000, "seen": 1700000000.5}}')
    m = GS.clean_memory(raw)
    assert [m[k]["seen"] for k in ("a.exe", "b.exe", "c.exe", "d.exe", "e.exe")] == [0, 0, 0, 0, 1700000000]
    for e in m.values():
        if e["seen"]:
            datetime.fromtimestamp(e["seen"])
    assert set(GS.remember(raw, "f.exe", dict(addr="8.8.8.9", port=1), now=1)) >= {"a.exe", "f.exe"}


def test_ping_stats_and_weak_cpu():
    assert GS.ping_stats([30.0, None, 34.0, 32.0, None]) == dict(ms=32.0, ok=3, sent=5, loss=40)
    assert GS.ping_stats([None, None])["ms"] is None
    assert GS.weak_cpu(4) and not GS.weak_cpu(8)


def test_overlay_line_texts():
    old = i18n.LANG
    try:
        i18n.set_language("uk")
        assert GS.overlay_line(dict(state="found", ping=34.4)) == ("Пінг 34 мс", "dim")
        assert GS.overlay_line(dict(state="found", ping=41.0, approx=True)) == ("≈ 41 мс", "dim")
        assert GS.overlay_line(dict(state="found", ping=140.0))[1] == "warn"
        assert GS.overlay_line(dict(state="none"))[0] == "— мс · сервер не знайдено"
        # пінг до інтернету не видається за пінг до сервера
        assert GS.overlay_line(dict(state="none", inet=12.0))[0] == "12 мс · інтернет"
        assert GS.overlay_line(dict(state="found", ping=None, traced=True))[0].startswith("— мс")
        assert GS.overlay_line(dict(state="admin"))[1] == "warn"
        assert GS.overlay_line({})[0].startswith("— мс")
        i18n.set_language("en")
        assert GS.overlay_line(dict(state="found", ping=34.0))[0] == "Ping 34 ms"
    finally:
        i18n.set_language(old)


def test_overlay_lines_include_ping_in_minimal():
    import overlay as OV
    lines = OV.overlay_lines("minimal", {"fps": 120}, {}, {"ping": ("Пінг 34 мс", "dim")})
    assert ("Пінг 34 мс", "dim") in lines


def test_endpoint():
    assert GS.endpoint("1.2.3.4", 7000) == "1.2.3.4:7000"
    assert GS.endpoint("2001:db8::1", 7000) == "[2001:db8::1]:7000"


class _FakeCap:
    """Підставне вікно журналу: лічить start / finish."""
    made = []

    def __init__(self, pids=None):
        self.started, self.error, self.finished = 0.0, "", 0
        _FakeCap.made.append(self)

    def start(self):
        import time
        self.started = time.time()
        return True

    def finish(self):
        self.finished += 1
        return {}


def test_loop_stops_capture_after_exception(monkeypatch):
    """7.8: виняток посеред вікна не лишає сесію ETW працювати — finish у finally."""
    import threading
    import engine as E
    _FakeCap.made.clear()
    monkeypatch.setattr(E, "is_admin", lambda: True)
    monkeypatch.setattr(GS, "local_addresses", lambda: set())
    monkeypatch.setattr(GS, "processes_tree", lambda: [(42, "game.exe", 1)])
    monkeypatch.setattr(GS, "related_pids", lambda *a, **k: {42})
    monkeypatch.setattr(GS, "Capture", _FakeCap)
    monkeypatch.setattr(E, "process_path", lambda pid: "C:\\Games\\game.exe")
    w = GS.Watcher()
    w._orphans_done = True
    w.exe, w.pid = "game.exe", 42
    calls = []

    def game_pid(exe):  # другий такт (вікно журналу вже відкрите) — збій
        calls.append(exe)
        if len(calls) > 1:
            raise OSError("process")
        return 42
    monkeypatch.setattr(w, "_game_pid", game_pid)
    with pytest.raises(OSError):
        w._loop("game.exe", threading.Event())
    assert len(_FakeCap.made) == 1 and _FakeCap.made[0].finished == 1


def test_capture_worker_keeps_callback():
    """7.8: потік ProcessTrace тримає колбек ETW, доки не повернеться."""
    import inspect
    src = inspect.getsource(GS.Capture._open)
    assert "args=(adv, arr, self._cb)" in src
    assert list(inspect.signature(GS._process_trace).parameters) == ["adv", "arr", "cb"]


def test_watcher_shutdown_joins_thread():
    import threading
    w = GS.Watcher()
    ev = threading.Event()
    w.stop_evt = ev
    w.thread = threading.Thread(target=ev.wait, daemon=True)
    w.thread.start()
    w.shutdown(2.0)
    assert ev.is_set() and not w.thread.is_alive()


def test_exe_title_not_raw_exe():
    import library as LB
    assert LB.exe_title("valorant-win64-shipping.exe", {}) == "Valorant"
    assert LB.exe_title("cs2.exe", {"cs2.exe": "Counter-Strike 2"}) == "Counter-Strike 2"
    assert LB.exe_title("r5apex.exe", {}) == "R5apex"
