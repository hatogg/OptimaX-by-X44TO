"""Нічний аудит 7.9: мережа й миша. Команди Windows не виконуються — усе підмінено."""
import os
import queue
import socket
import sys
import tempfile
import threading
import time
import types

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import adblock as AB
import engine as E
import gameserver as GS
import mice as MC
import netlab as N
import phonemon as PH


def quiet(*_a, **_k):
    return None


@pytest.fixture
def abdir(monkeypatch, tmp_path):
    monkeypatch.setattr(AB, "data_dir", lambda: str(tmp_path))
    return tmp_path


# ───────── блокувальник реклами ─────────
def _backend(mode="filter"):
    b = AB.Backend({"adblock": {"mode": mode}})
    b.demo = False
    return b


def test_disabled_filter_is_not_reinstalled_by_background_check(abdir, monkeypatch):
    """Поки вимкнення повертає DNS (секунди PowerShell), сторінка опитує фільтр і кличе ensure_running."""
    installed = []
    b, other = _backend(), _backend()
    other.store = b.store
    monkeypatch.setattr(AB, "Client", lambda: types.SimpleNamespace(call=quiet))
    monkeypatch.setattr(AB, "install_task", lambda log: installed.append(1) or True)
    for n in ("remove_task", "set_firewall", "_refresh_rescue"):
        monkeypatch.setattr(AB, n, quiet)

    def restore(_log):
        t = threading.Thread(target=other.ensure_running)  # інший Backend, інший потік — як у програмі
        t.start()
        t.join(5)
        assert not t.is_alive()
    monkeypatch.setattr(AB, "restore_system_dns", restore)
    assert b.disable(quiet)["ok"] and b.mode == "off"
    assert not installed
    assert AB.SVC_LOCK.acquire(blocking=False)  # замок звільнено
    AB.SVC_LOCK.release()


def test_dead_filter_is_still_started(abdir, monkeypatch):
    installed = []
    monkeypatch.setattr(AB, "Client", lambda: types.SimpleNamespace(call=quiet))
    monkeypatch.setattr(AB, "install_task", lambda log: installed.append(1) or True)
    assert _backend().ensure_running() and installed == [1]


def _net(ip, router):
    return dict(adapters=[dict(idx=1, alias="Wi-Fi", guid="{x}", ns4="127.0.0.1", dhcp4=router, ns6="", dom="",
                               ips=[ip])], suffixes=[], domain="")


def test_service_learns_the_network_that_appears_after_start(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], doh=False, lan=True))
    svc = AB.Service(port=5399, system_dns=False)
    clock = [1000.0]
    infos = [dict(adapters=[], suffixes=[], domain=""), _net("192.168.1.50", "192.168.1.1"),
             dict(adapters=[], suffixes=[], domain=""), _net("10.0.0.7", "10.0.0.1")]
    seen = []

    def point(*_a):
        return infos.pop(0)

    def tick(_s):  # перевірка мережі після кожного «сну» служби
        clock[0] += 10
        seen.append((round(clock[0] - 1000), list(svc.server.resolver.local), list(svc.lan_ips)))
        if not infos:
            svc.stop_requested = "keep" if svc.server.resolver.local[:1] == ["10.0.0.1"] or clock[0] > 5000 else None
    svc.system_dns = True
    monkeypatch.setattr(AB, "point_system_dns", point)
    monkeypatch.setattr(AB, "_net_state", lambda: None)  # адаптери підмінено, а реєстр справжнього Windows — ні
    monkeypatch.setattr(svc.server, "bind", lambda ip, port, quiet=False: True)
    monkeypatch.setattr(svc, "_api", quiet)
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=lambda: clock[0], sleep=tick, strftime=time.strftime,
                                                          perf_counter=time.perf_counter))
    assert svc.run() == 0
    first = next(s for s in seen if s[1])
    assert first[0] <= 60 and first[1] == ["192.168.1.1"] and first[2] == ["192.168.1.50"], seen
    assert seen[-1][1][0] == "10.0.0.1" and seen[-1][2][0] == "10.0.0.7", seen[-1]


def test_network_domain_cannot_claim_a_public_zone(abdir):
    """DHCP-домен «com» не забирає всі сайти .com на DNS цієї мережі; свій домен роутера — лишається."""
    info = dict(adapters=[], suffixes=["com", "ua", "speedport"], domain="corp.example.com")
    assert AB.local_servers(info)[1] == ["speedport", "corp.example.com"]


def test_silent_powershell_does_not_forget_the_router(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], doh=False))
    svc = AB.Service(port=5399, system_dns=False)
    clock = [1000.0]
    infos = [_net("192.168.1.50", "192.168.1.1"), dict(adapters=[], suffixes=[], domain="")]

    def tick(_s):
        clock[0] += 10
        if not infos:
            svc.stop_requested = "keep"
    svc.system_dns = True
    monkeypatch.setattr(AB, "point_system_dns", lambda *_a: infos.pop(0))
    monkeypatch.setattr(AB, "_net_state", lambda: None)  # адаптери підмінено, а реєстр справжнього Windows — ні
    monkeypatch.setattr(svc.server, "bind", lambda ip, port, quiet=False: True)
    monkeypatch.setattr(svc, "_api", quiet)
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=lambda: clock[0], sleep=tick, strftime=time.strftime,
                                                          perf_counter=time.perf_counter))
    svc.run()
    svc.reload()
    assert svc.server.resolver.local == ["192.168.1.1"]


def test_doh_stale_pool_does_not_fall_back_to_plain_dns(monkeypatch):
    """Після простою всі з'єднання пулу мертві — запит має піти новим, а не звичайним DNS."""
    made = []

    class Conn:
        def __init__(self, *_a, **_k):
            made.append(self)

        def request(self, *_a, **_k):
            pass

        def getresponse(self):
            return types.SimpleNamespace(status=200, read=lambda: bytes(12))

        def close(self):
            self.closed = True

    class Dead(Conn):
        def request(self, *_a, **_k):
            raise ConnectionResetError("idle")
    d = AB.Doh("dns.test", ["127.0.0.1"], context=object())
    dead = [Dead() for _ in range(5)]
    for c in dead:
        d.pool.put(c)
    monkeypatch.setattr(AB, "_PinnedHTTPS", Conn)
    assert d.query(b"\x12\x34" + bytes(15))[:2] == b"\x12\x34"
    assert all(getattr(c, "closed", False) for c in dead) and d.pool.qsize() == 1
    with pytest.raises(queue.Empty):
        d.pool.get_nowait()
        d.pool.get_nowait()


def test_partly_downloaded_list_does_not_replace_the_full_one(abdir, monkeypatch):
    AB.save_compiled("hagezi_tv", set(), {"a.test", "b.test"})

    class R:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def read(self, _n):
            return b"a.test\n"

    def urlopen(req, timeout=0):
        if "samsung" in req.full_url:
            raise OSError("down")
        return R()
    monkeypatch.setattr(AB.urllib.request, "urlopen", urlopen)
    meta = AB.download_lists(["hagezi_tv"], quiet)
    assert AB.load_compiled("hagezi_tv")[1] == {"a.test", "b.test"} and meta["hagezi_tv"]["error"]


def test_pause_and_lists_report_failure(abdir, monkeypatch):
    b = _backend()
    monkeypatch.setattr(AB, "Client", lambda: types.SimpleNamespace(call=quiet))
    assert b.pause(300) == {"ok": False}
    monkeypatch.setattr(AB, "download_lists", quiet)
    assert b.apply_lists(["urlhaus"], quiet)["ok"] is False


def test_failed_start_leaves_no_firewall_rule(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], lan=True))
    import secfs as SF
    rules = []
    monkeypatch.setattr(SF, "self_trusted", lambda: True)
    monkeypatch.setattr(AB, "secure_dir", quiet)
    monkeypatch.setattr(AB, "port_owner", lambda p: "")
    monkeypatch.setattr(AB, "install_task", lambda log: False)
    monkeypatch.setattr(AB, "set_firewall", lambda on, log: rules.append(on))
    with pytest.raises(RuntimeError):
        _backend("off").enable(quiet)
    assert rules[-1] is False


@pytest.mark.parametrize("make", [lambda: AB.LocalHttp(("127.0.0.1", 0), AB.ApiHandler),
                                  lambda: PH._Http(("127.0.0.1", 0), PH._Handler)])
def test_http_servers_do_not_share_a_busy_port_on_windows(monkeypatch, make):
    monkeypatch.setattr(E, "IS_WIN", True)
    s = make()
    try:
        assert s.socket.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR) == 0
    finally:
        s.server_close()


# ───────── монітор на телефоні ─────────
def test_phone_link_follows_the_address_and_idle_connection_ends(monkeypatch):
    m = PH.Monitor()
    m.httpd, m.port, m.token, m.ip = object(), 8765, "t", "127.0.0.1"  # автозапуск до Wi-Fi
    monkeypatch.setattr(PH, "lan_ip", lambda: "192.168.1.7")
    assert m.url() == "http://192.168.1.7:8765/t/" and m.ip == "192.168.1.7"
    monkeypatch.setattr(PH, "lan_ip", lambda: "127.0.0.1")  # мережа на мить зникла
    assert m.url() == "http://192.168.1.7:8765/t/"
    monkeypatch.setattr(PH, "lan_ip", lambda: "10.8.0.2")  # ввімкнули VPN: домашня адреса ще наша
    monkeypatch.setattr(PH, "own_ip", lambda ip: True)
    assert m.url() == "http://192.168.1.7:8765/t/"
    monkeypatch.setattr(PH, "own_ip", lambda ip: False)  # DHCP дав іншу
    monkeypatch.setattr(PH, "lan_ip", lambda: "192.168.1.9")
    assert m.url() == "http://192.168.1.9:8765/t/"
    assert PH._Handler.timeout and PH._Handler.timeout <= 60


# ───────── мережа ─────────
def _bloat(monkeypatch, chunks, fail=False):
    """chunks — скільки читань триває завантаження. Пінг: 10 мс без навантаження, 100 мс — під час завантаження."""
    busy = [False]

    class R:
        def __enter__(self):
            busy[0] = True
            self.n = chunks
            return self

        def __exit__(self, *_a):
            busy[0] = False
            return False

        def read(self, _n):
            time.sleep(0.02)
            self.n -= 1
            return b"x" * 1000 if self.n >= 0 else b""

    def urlopen(*_a, **_k):
        if fail:
            raise OSError("403")
        return R()

    def ping(host, port, count=8, timeout=2.0, gap=0.15):
        time.sleep(0.01)
        return dict(avg=100.0 if busy[0] else 10.0)
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(N, "tcp_ping", ping)
    monkeypatch.setattr(N.urllib.request, "urlopen", urlopen)
    return N.bufferbloat(quiet, None, seconds=2)


def test_bufferbloat_counts_only_pings_under_load(monkeypatch):
    r = _bloat(monkeypatch, 15)  # файл закінчився задовго до кінця тесту (швидкий канал)
    assert r["loaded"] == 100.0 and r["grade"] == "C", r


def test_bufferbloat_without_download_is_not_a_plus(monkeypatch):
    with pytest.raises(RuntimeError):
        _bloat(monkeypatch, 0, fail=True)


@pytest.mark.parametrize("guid", ["", "{11111111-2222-3333-4444-555555555555}"])
def test_dns_undo_keeps_static_ipv6(monkeypatch, guid):
    iface = dict(idx=12, alias="Ethernet", guid=guid, servers=["192.168.1.1"], static=False,
                 ns6=["2606:4700:4700::1111"])
    monkeypatch.setattr(E, "ps", lambda *a, **k: (0, ""))
    monkeypatch.setattr(E, "run", lambda *a, **k: (0, ""))
    monkeypatch.setattr(N, "current_dns", lambda: [iface])
    ctx = E.Ctx(quiet)
    N.dns_tweak(N.DNS_PROVIDERS[0], False).ops[0][1](ctx)
    c = ctx.undo[0]["c"]
    idx = "$a.ifIndex" if guid else "12"
    assert (f"-ResetServerAddresses -ErrorAction Stop; Set-DnsClientServerAddress -InterfaceIndex {idx} "
            "-ServerAddresses ('2606:4700:4700::1111') -ErrorAction Stop }") in c, c


def test_current_dns_reads_ipv6_servers(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "ps_json", lambda *a, **k: {"idx": 3, "alias": "E", "guid": "", "servers": ["1.1.1.1"],
                                                       "static": False, "ns6": "2001:db8::1,2001:db8::2"})
    assert N.current_dns()[0]["ns6"] == ["2001:db8::1", "2001:db8::2"]


def test_lost_server_does_not_keep_the_old_ping(monkeypatch):
    clock, shown = [1000.0], []
    monkeypatch.setattr(E, "is_admin", lambda: True)
    monkeypatch.setattr(E, "process_path", lambda pid: "C:\\g\\game.exe")
    monkeypatch.setattr(GS, "local_addresses", set)
    monkeypatch.setattr(GS, "processes_tree", list)
    monkeypatch.setattr(GS, "save_server", quiet)
    monkeypatch.setattr(GS, "choose_server", lambda fl: dict(proto="udp", addr="185.40.64.65", port=7000, packets=999))
    monkeypatch.setattr(GS, "ping_once", lambda a, *_k: 34.0 if clock[0] < 1030 else None)
    monkeypatch.setattr(GS, "time", types.SimpleNamespace(time=lambda: clock[0]))

    class Cap:
        error = ""

        def __init__(self, pids):
            self.started = clock[0]

        def start(self):
            return True

        def finish(self):
            return {}
    monkeypatch.setattr(GS, "Capture", Cap)
    w = GS.Watcher()
    w._orphans_done, w.exe, w.pid = True, "game.exe", 42
    monkeypatch.setattr(w, "_game_pid", lambda exe: 42)

    class Stop:
        def is_set(self):
            return clock[0] > 1060

        def wait(self, s):
            shown.append((clock[0], w.st.get("ping")))
            clock[0] += s
    w._loop("game.exe", Stop())
    assert any(p == 34.0 for _t, p in shown)
    assert shown[-1][1] is None, shown[-1]


# ───────── миші ─────────
def test_second_mouse_on_the_same_receiver_is_not_changed_without_its_snapshot(monkeypatch, tmp_path):
    monkeypatch.setattr(E, "IS_WIN", False)  # миша — у пам'яті (DEMO_STATE), і на Windows
    monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / "back.json")))
    monkeypatch.setattr(MC, "DEMO_STATE", dict(mode=MC.HOST, dpi=800, ms=1))
    a = dict(vid=0x046D, pid=0xC52B, index=1, name="A", source="hidpp")
    E.JOURNAL.put(MC.tweak_id(a), [{"t": "hidpp", "p": "046d:c52b", "n": "mouse", "i": 1, "mode": MC.HOST,
                                    "dpi": 1000, "rate": 1}])
    MC.apply_change(dict(a, index=2, name="B"), quiet, dpi=1600)
    assert MC.DEMO_STATE["dpi"] == 800  # журнал лишив би лише знімок миші A
    MC.apply_change(a, quiet, dpi=1600)
    assert MC.DEMO_STATE["dpi"] == 1600
