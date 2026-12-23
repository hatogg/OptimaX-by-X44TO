"""Повний аудит 7.9: мережа, миша, програми. Команди Windows не виконуються — усе підмінено."""
import json
import os
import socket
import sys
import tempfile
import time
import types

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import adblock as AB
import apps as A
import benchtools as BT
import engine as E
import netlab as N

G = "{11111111-2222-3333-4444-555555555555}"


def quiet(*_a, **_k):
    return None


@pytest.fixture
def abdir(monkeypatch, tmp_path):
    monkeypatch.setattr(AB, "data_dir", lambda: str(tmp_path))
    return tmp_path


def windows(monkeypatch, ps=lambda *_a, **_k: (0, "")):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "run", lambda *_a, **_k: (0, ""))
    monkeypatch.setattr(E, "ps", ps)


def one_adapter(ns4=""):
    return dict(adapters=[dict(idx=5, alias="Ethernet", guid=G, ns4=ns4, dhcp4="192.168.1.1", ns6="", dom="",
                               ips=["192.168.1.50"])], suffixes=[], domain="")


def backup(ns4=()):
    AB._write_json(AB._path("dns-backup.json"), {G: dict(alias="Ethernet", idx=5, ns4=list(ns4), ns6=[], dhcp4=[])})


def backend(mode="off"):
    b = AB.Backend({"adblock": {"mode": mode}})
    b.demo = False
    return b


# ───────── DNS ─────────
def test_backup_is_on_disk_before_the_first_adapter_is_changed(abdir, monkeypatch):
    seen = []

    def ps(*_a, **_k):
        seen.append(AB._read_json(AB._path("dns-backup.json"), {}))
        return 0, ""
    windows(monkeypatch, ps)
    monkeypatch.setattr(AB, "adapters", lambda: one_adapter("9.9.9.9"))
    assert AB.point_system_dns(quiet, False, True)["dns_ok"]
    assert seen[0][G]["ns4"] == ["9.9.9.9"]


def test_refused_dns_change_is_reported(abdir, monkeypatch):
    log = []
    windows(monkeypatch, lambda *_a, **_k: (1, "Access denied"))
    monkeypatch.setattr(AB, "adapters", one_adapter)
    assert AB.point_system_dns(log.append, False, False)["dns_ok"] is False
    assert "FAILED" in log[0] and "->" not in log[0]
    monkeypatch.setattr(AB, "adapters", lambda: dict(adapters=[], suffixes=[], domain=""))
    assert AB.point_system_dns(quiet, False, False)["dns_ok"] is False


def test_ipv6_refused_on_an_adapter_still_gets_the_ipv4_filter(abdir, monkeypatch):
    windows(monkeypatch, lambda cmd, *_a, **_k: (1, "") if "::1" in cmd else (0, ""))
    monkeypatch.setattr(AB, "adapters", one_adapter)
    assert AB.point_system_dns(quiet, True, True)["dns_ok"] is True
    assert AB.point_system_dns(quiet, False, True)["dns_ok"] is True


def test_absent_adapter_is_restored_through_the_registry():
    script = AB._restore_one_ps(G, ["9.9.9.9", "1.1.1.1", "fe80::1"])
    gone = script.split("if (-not $a)", 1)[1]
    assert "Tcpip\\Parameters\\Interfaces\\" + G in gone and "'9.9.9.9,1.1.1.1'" in gone
    assert "Tcpip6\\Parameters\\Interfaces\\" + G in gone and "'fe80::1'" in gone
    assert "exit 3" not in script and "$all.Count -eq 0) { exit 1 }" in script


def test_pending_dns_is_retried_only_while_the_filter_is_off(abdir, monkeypatch):
    windows(monkeypatch)
    backup(["9.9.9.9"])
    assert backend("filter").restore_pending(quiet) == 0 and AB.dns_pending()
    assert backend("off").restore_pending(quiet) == 1 and not AB.dns_pending()


def test_light_mode_is_not_applied_over_an_unrestored_filter_dns(abdir, monkeypatch):
    windows(monkeypatch, lambda *_a, **_k: (1, ""))
    monkeypatch.setattr(E, "JOURNAL", types.SimpleNamespace(has=lambda _i: False))
    monkeypatch.setattr(E, "apply_tweaks", lambda *_a, **_k: pytest.fail("DNS 127.0.0.1 записався б як ваш"))
    b = backend("filter")
    b.disable = lambda _log: {"ok": False, "partial": True}
    assert b.set_light("adguard", False, quiet)["ok"] is False
    backup()
    assert backend("off").set_light("adguard", False, quiet)["ok"] is False


def _service(monkeypatch, restored):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], doh=False, strict=True))
    monkeypatch.setattr(AB, "restore_system_dns", lambda *_a: restored.append(1))


def test_dns_is_given_back_when_port_53_is_taken(abdir, monkeypatch):
    restored = []
    _service(monkeypatch, restored)
    svc = AB.Service(port=5399, system_dns=False, slog=quiet)
    svc.system_dns = True
    monkeypatch.setattr(svc, "_api", quiet)
    monkeypatch.setattr(svc.server, "bind", lambda *_a, **_k: False)
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=time.time, sleep=quiet, strftime=time.strftime))
    assert svc.run() == 2 and restored == [1]


def test_dns_is_given_back_when_the_service_dies(abdir, monkeypatch):
    restored = []
    _service(monkeypatch, restored)
    windows(monkeypatch)

    def boom(**_k):
        raise MemoryError
    monkeypatch.setattr(AB, "Service", boom)
    assert AB.service_main([]) == 1 and restored == [1]


def test_network_is_rechecked_after_sleep_and_only_on_changes(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], doh=False, auto_update=False))
    svc = AB.Service(port=5399, system_dns=False, slog=quiet)
    svc.system_dns = True
    clock, state, calls = [1000.0], ["home"], []

    def tick(_s):
        clock[0] += 3600 if 1100 <= clock[0] < 1101 else 1  # сон на годину
        if clock[0] >= 4712:
            state[0] = "hotel"  # Wi-Fi піднявся за 11 с після пробудження
        if clock[0] > 5000:
            svc.stop_requested = "keep"

    def point(*_a):
        calls.append(clock[0] - 1000)
        return dict(one_adapter("127.0.0.1"), dns_ok=True)
    monkeypatch.setattr(AB, "point_system_dns", point)
    monkeypatch.setattr(AB, "_net_state", lambda: state[0], raising=False)
    monkeypatch.setattr(svc.server, "bind", lambda *_a, **_k: True)
    monkeypatch.setattr(svc, "_api", quiet)
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=lambda: clock[0], sleep=tick, strftime=time.strftime,
                                                          perf_counter=time.perf_counter))
    assert svc.run() == 0
    # старт, перша перевірка і зміна мережі — більше PowerShell не запускався
    assert len(calls) == 3 and 3700 <= calls[2] <= 3750, calls
    assert svc.status()["dns_ok"] is True


def test_offline_pc_does_not_start_powershell_forever(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[], doh=False, auto_update=False))
    svc = AB.Service(port=5399, system_dns=False, slog=quiet)
    svc.system_dns = True
    clock, calls = [1000.0], []

    def tick(_s):
        clock[0] += 1
        if clock[0] > 1000 + 2 * 3600:
            svc.stop_requested = "keep"

    def point(*_a):
        calls.append(clock[0])
        return dict(adapters=[], dns_ok=False)
    monkeypatch.setattr(AB, "point_system_dns", point)
    monkeypatch.setattr(AB, "_net_state", lambda: "cable out")
    monkeypatch.setattr(svc.server, "bind", lambda *_a, **_k: True)
    monkeypatch.setattr(svc, "_api", quiet)
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=lambda: clock[0], sleep=tick, strftime=time.strftime,
                                                          perf_counter=time.perf_counter))
    assert svc.run() == 0
    assert len(calls) <= 8, len(calls)


def _enable(monkeypatch, status):
    b = backend("off")
    import secfs as SF
    monkeypatch.setattr(SF, "self_trusted", lambda: True)
    monkeypatch.setattr(E, "JOURNAL", types.SimpleNamespace(has=lambda _i: False))
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=[]))
    for n, r in (("secure_dir", None), ("port_owner", ""), ("install_task", True), ("_refresh_rescue", None)):
        monkeypatch.setattr(AB, n, lambda *_a, _r=r, **_k: _r)
    monkeypatch.setattr(AB, "Client", lambda: types.SimpleNamespace(call=lambda *_a, **_k: status.pop(0)))
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=time.time, sleep=quiet, strftime=time.strftime))
    return b


def test_enable_waits_for_dns_and_says_when_it_failed(abdir, monkeypatch):
    up = dict(binds=["127.0.0.1:53"], domains=1)
    status = [dict(up, dns_ok=None), dict(up, dns_ok=False)]
    b = _enable(monkeypatch, status)
    assert b.enable(quiet) == {"ok": False, "partial": True} and not status and b.mode == "filter"


# ───────── пересилання ─────────
def test_doh_retries_the_second_address(monkeypatch):
    used = []

    class Conn:
        def __init__(self, _host, ip, *_a):
            used.append(ip)

        def request(self, *_a, **_k):
            raise OSError("down")

        def close(self):
            pass
    monkeypatch.setattr(AB, "_PinnedHTTPS", Conn)
    with pytest.raises(OSError):
        AB.Doh("h", ("1.1.1.1", "1.0.0.1"), context=object()).query(b"\0" * 20)
    assert used[:2] == ["1.1.1.1", "1.0.0.1"]


def test_blocked_doh_is_probed_by_one_query_with_a_short_timeout(monkeypatch):
    calls, clock = [], [100.0]
    monkeypatch.setattr(AB, "time", types.SimpleNamespace(time=lambda: 0.0, monotonic=lambda: clock[0]))
    monkeypatch.setattr(AB, "udp_query", lambda *_a: b"plain")
    r = AB.Resolver(dict(doh=True))
    q = types.SimpleNamespace(name="example.com")

    def doh(_wire, timeout=4.0, attempts=3):
        calls.append((timeout, attempts))
        if len(calls) == 2:  # інші запити під час перевірки DoH не чіпають
            assert r.resolve(b"w", q) == (b"plain", "up") and len(calls) == 2
        raise OSError("blocked")
    r.doh.query = doh
    r.resolve(b"w", q)
    r.resolve(b"w", q)
    assert len(calls) == 1
    clock[0] += 61
    r.resolve(b"w", q)
    assert calls[1] == (2.0, 1)


def test_windows_connectivity_check_is_never_blocked():
    f = AB.Filter([("x", {"dns.msftncsi.com", "www.msftncsi.com"}, set())])
    assert not f.check("dns.msftncsi.com")[0] and not f.check("www.msftncsi.com")[0]


# ───────── списки (issue #18) ─────────
def test_urlhaus_comes_from_the_mirror():
    item = AB.LIST_BY_ID["urlhaus"]
    assert item["url"].startswith("https://malware-filter.gitlab.io/") and item["fmt"] == "hosts"
    assert "malware-filter.gitlab.io" in AB.ALWAYS_ALLOW


def test_one_dead_list_makes_the_update_partial_not_failed(abdir, monkeypatch):
    AB.save_cfg(dict(AB.DEFAULT_CFG, lists=["stevenblack", "urlhaus"]))
    monkeypatch.setattr(AB, "download_lists", lambda *_a: {"stevenblack": {"error": None}, "urlhaus": {"error": "x"}})
    assert backend().update_lists(quiet) == {"ok": False, "partial": True}
    monkeypatch.setattr(AB, "download_lists", lambda *_a: {i: {"error": "x"} for i in ("stevenblack", "urlhaus")})
    assert backend().update_lists(quiet) == {"ok": False}


def test_dead_list_badge_shows_the_error_and_the_last_good_date(monkeypatch):
    import pages_lab as PL
    badges = []
    monkeypatch.setattr(PL, "style_badge", lambda _t, text, kind: badges.append((text, kind)))
    row = types.SimpleNamespace(check=types.SimpleNamespace(isChecked=lambda: True),
                                tag=types.SimpleNamespace(show=quiet, hide=quiet))
    then = time.mktime((2026, 3, 5, 12, 0, 0, 0, 0, -1))
    page = types.SimpleNamespace(list_rows={"urlhaus": row}, lists_state=types.SimpleNamespace(setText=quiet),
                                 ab=types.SimpleNamespace(lists_meta=lambda: {
                                     "urlhaus": dict(count=3016, updated=then, error="404")}))
    PL.AdblockPage._lists_state(page)
    assert badges[0][1] == "warn" and "05.03.2026" in badges[0][0]


# ───────── програми ─────────
def test_installed_needs_the_whole_winget_id(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(A, "winget_path", lambda: "winget")
    monkeypatch.setattr(E, "run", lambda *_a, **_k: (0, "Discord PTB  Discord.Discord.PTB 1.0 winget\n"
                                                        "Steam        Valve.Steam         2.10 winget\n"))
    assert A.installed_ids(["Discord.Discord", "Valve.Steam"]) == {"Valve.Steam"}


def test_restart_to_finish_is_success(monkeypatch):
    log = []
    monkeypatch.setattr(A, "winget_path", lambda: "winget")
    monkeypatch.setattr(E, "run", lambda *_a, **_k: (0x8A150109, ""))
    assert A.upgrade([("a.b", "B")], log.append) == {"ok": 1, "fail": 0, "reboot": True}
    assert any("Restart" in x or "Перезавантажте" in x for x in log)
    monkeypatch.setattr(BT, "find_exe", lambda _i: None)
    res = BT.install(dict(id="x", name="X", pkg="a.b"), quiet)
    assert res["ok"] and res["reboot"]


# ───────── пінг ─────────
def test_ping_takes_the_host_from_a_pasted_address(monkeypatch):
    seen = []
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(N, "tcp_ping", lambda host, port, *_a: seen.append((host, port)) or N._ping_stats(host, [1.0]))
    for url in ("https://google.com/path?q=1", "http://user@example.com:8080/", "google.com"):
        N.ping_custom(url, quiet)
    assert seen == [("google.com", 443), ("example.com", 8080), ("google.com", 443)]


def test_ping_bad_name_and_refused_port(monkeypatch):
    assert N.tcp_ping("a..b", count=1)["loss"] == 100

    class Sock:
        def __init__(self, *_a):
            pass
        settimeout = close = lambda *_a: None

        def connect(self, _addr):
            raise ConnectionRefusedError
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_a: [(0, 0, 0, "", ("127.0.0.1", 9))])
    monkeypatch.setattr(socket, "socket", Sock)
    r = N.tcp_ping("h", 9, count=2, gap=0)
    assert r["refused"] and r["loss"] == 0 and r["avg"] is None


# ───────── миша ─────────
def test_sensitivity_accepts_a_dot_in_a_comma_locale(monkeypatch):
    from PyQt6.QtCore import QLocale
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    import pages_mouse as PM
    old = QLocale()
    QLocale.setDefault(QLocale("uk_UA"))
    try:
        host = QWidget()
        monkeypatch.setattr(PM, "update_conv", quiet)
        page = types.SimpleNamespace(ms={}, section=lambda *_a: (host, QVBoxLayout(host)))
        PM._build_conv(page, None)
        line = page.ms["sens"]
        for text in ("0.35", "0,35"):
            line.clear()
            QTest.keyClicks(line, text)
            assert line.text() == text and PM._float(line.text()) == 0.35
    finally:
        QLocale.setDefault(old)
    assert app
