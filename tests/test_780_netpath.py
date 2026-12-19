"""7.8: карта маршруту ПК → роутер → провайдер → … → ціль (netpath, netpath_ui) — ролі вузлів, приватні/CGNAT/зовнішні
адреси, внесок відрізків (і через вузли без відповіді), діагноз, пороги кольорів, вибір цілі, розбір структур Windows,
заміри лише видимих рядків, малювання картки в трьох сценаріях і двох темах. Без Windows і мережі."""
import os
import socket
import struct
import subprocess
import sys
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, env_for, has_qt, skip, tail

sys.path.insert(0, ROOT)
import gameserver as GS  # noqa: E402
import netpath as NP  # noqa: E402


def node(role, addr="", ms=None, jitter=0.0, loss=0.0, ok=10, sent=10, ttl=1, kind=""):
    return dict(role=role, addr=addr, ms=ms, jitter=jitter, loss=loss, ok=ok, sent=sent, ttl=ttl, kind=kind)


def route(lan=1.0, isp=8.0, end=27.0, lan_j=0.3, end_kind="inet", isp_silent=False):
    """ПК → роутер → провайдер → магістраль → ціль (медіани накопичувальні)."""
    return [dict(role="pc"),
            node("router", "192.168.0.1", lan, lan_j, ttl=1),
            node("isp", "100.64.1.1", isp, lan_j, ttl=2, ok=0 if isp_silent else 10),
            node("far", "195.66.224.10", (isp + end) / 2, lan_j, ttl=3),
            node("end", "1.1.1.1", end, lan_j, kind=end_kind, ttl=None)]


# ── адреси й ролі ──
def test_classify_private_cgnat_public():
    assert NP.classify("192.168.0.1") == "private"
    assert NP.classify("10.20.0.1") == "private"
    assert NP.classify("100.64.0.1") == "cgnat" and NP.classify("100.127.255.254") == "cgnat"
    assert NP.classify("100.128.0.1") == "public"
    assert NP.classify("1.1.1.1") == "public" and NP.classify("185.40.64.65") == "public"
    assert NP.classify("127.0.0.1") == "special" and NP.classify("169.254.1.1") == "special"
    assert NP.classify("") == "invalid" and NP.classify("1.2.3") == "invalid" and NP.classify("cmd.exe") == "invalid"
    assert NP.ipv4("2001:db8::1") == "" and NP.ipv4("1.1.1.1") == "1.1.1.1" and NP.ipv4("1.1.1.1 & calc") == ""


def test_route_hops_trims_silent_tail_and_target():
    tr = [(1, "192.168.0.1", 1.0), (2, "", None), (3, "100.64.0.1", 6.0), (4, "1.1.1.1", 9.0)]
    hops, reached, end_ms = NP.route_hops(tr, "1.1.1.1")
    assert [h["ttl"] for h in hops] == [1, 2, 3] and reached and end_ms == 9.0
    hops, reached, _ = NP.route_hops([(1, "192.168.0.1", 1.0), (2, "", None), (3, "", None)], "185.40.64.65")
    assert [h["ttl"] for h in hops] == [1] and not reached           # хвіст без відповідей відкидається
    many = [(t, f"195.66.{t}.1", float(t)) for t in range(1, 41)]
    assert len(NP.route_hops(many, "1.1.1.1")[0]) == NP.TRACE_HOPS   # ≤ 30 вузлів


def test_roles_router_isp_until_first_public_then_backbone():
    hops = [dict(ttl=1, addr="192.168.0.1"), dict(ttl=2, addr="10.110.0.1"), dict(ttl=3, addr="100.64.12.1"),
            dict(ttl=4, addr=""), dict(ttl=5, addr="194.44.15.1"), dict(ttl=6, addr="195.66.224.10"),
            dict(ttl=7, addr="")]
    assert NP.assign_roles(hops, "192.168.0.1") == ["router", "isp", "isp", "isp", "isp", "far", "far"]
    # шлюз невідомий — перший приватний вузол і є роутер; приватний за ним — мережа провайдера
    assert NP.assign_roles(hops[:3], "") == ["router", "isp", "isp"]
    # VPN: перший вузол зовнішній, не шлюз — роутера в маршруті немає
    assert NP.assign_roles([dict(ttl=1, addr="185.1.1.1"), dict(ttl=2, addr="185.1.1.2")], "192.168.0.1") == \
        ["isp", "far"]


def test_node_stats_median_jitter_loss():
    st = NP.node_stats([10, 12, None, 11, 13])
    assert st["sent"] == 5 and st["ok"] == 4 and st["ms"] == 11.5 and st["loss"] == 20.0
    assert abs(st["jitter"] - (2 + 1 + 2) / 3) < 1e-9
    assert NP.node_stats([])["ms"] is None and NP.node_stats([None])["jitter"] is None


# ── внесок відрізків ──
def test_contribution_per_segment_and_zone():
    res = NP.analyze(route(1, 8, 27))
    sp = res["spans"]
    assert sp[(0, 1)]["ms"] == 1 and sp[(1, 2)]["ms"] == 7 and sp[(2, 3)]["ms"] == 9.5 and sp[(3, 4)]["ms"] == 9.5
    z = res["zones"]
    assert (z["lan"]["ms"], z["isp"]["ms"], z["far"]["ms"]) == (1, 7, 19)
    assert all(s["direct"] for s in res["segs"]) and res["total"] == 27
    assert res["diag"]["key"] == "v78np.d.ok" and res["diag"]["level"] == "ok"
    assert res["biggest"] == "far"


def test_silent_node_has_no_invented_contribution():
    nodes = route(1, 8, 27, isp_silent=True)
    res = NP.analyze(nodes)
    assert res["states"][2] == "silent"
    assert not res["segs"][1]["direct"] and not res["segs"][2]["direct"]      # обидва відрізки біля вузла — невідомо
    assert res["segs"][1]["span"] == res["segs"][2]["span"] == (1, 3)         # лише спільний внесок роутер → далі
    assert (1, 2) not in res["spans"] and (2, 3) not in res["spans"]
    assert res["spans"][(1, 3)]["ms"] == 16.5
    assert "isp" not in res["zones"]                                          # провайдер мовчить — зони без вигадок
    assert res["zones"]["beyond"]["ms"] == 16.5


def test_waiting_node_is_not_silent_yet():
    n = route()
    n[2].update(ok=0, sent=NP.SILENT_AFTER - 1)
    assert NP.analyze(n)["states"][2] == "wait"
    assert NP.node_state(dict(role="far", addr="")) == "silent"    # трасування не отримало відповіді з цього TTL


def test_intermediate_slow_icmp_and_fake_loss_are_clamped():
    """Вузол відповідає на ICMP повільніше, ніж ціль, і «губить» відповіді, яких ціль не губить — це не затримка
    й не втрати маршруту (як у mtr)."""
    n = route(1, 8, 27)
    n[2].update(ms=40.0, loss=30.0, jitter=15.0)
    res = NP.analyze(n)
    assert res["spans"][(1, 2)]["ms"] == 16.5 and res["spans"][(1, 2)]["loss"] == 0 and \
        res["spans"][(1, 2)]["jitter"] == 0
    assert res["spans"][(2, 3)]["ms"] == 0


def test_group_rows_three_or_more_silent():
    nodes = [dict(role="pc")] + [node("far", f"9.9.9.{k}", 10.0, ttl=k) for k in range(1, 9)] + \
        [node("end", "1.1.1.1", 20.0)]
    for k in (2, 4, 5, 6):
        nodes[k].update(ok=0, sent=10)
    rows = NP.group_rows(nodes, [NP.node_state(x) for x in nodes])
    assert ("node", 2) in rows and ("group", [4, 5, 6]) in rows
    assert rows[0] == ("node", 0) and rows[-1] == ("node", len(nodes) - 1)


# ── діагноз і пороги ──
def test_thresholds():
    assert NP.level_of(3.9, NP.THRESH["lan"]) == "ok" and NP.level_of(4, NP.THRESH["lan"]) == "warn"
    assert NP.level_of(10, NP.THRESH["lan"]) == "bad"
    assert NP.level_of(11.9, NP.THRESH["isp"]) == "ok" and NP.level_of(30, NP.THRESH["isp"]) == "bad"
    assert NP.level_of(34, NP.THRESH["far"]) == "ok" and NP.level_of(69, NP.THRESH["far"]) == "warn"
    assert NP.level_of(4.9, NP.JITTER_T) == "ok" and NP.level_of(10, NP.JITTER_T) == "bad"
    assert NP.level_of(0.9, NP.LOSS_T) == "ok" and NP.level_of(5, NP.LOSS_T) == "bad"
    assert NP.thresh_for(["isp", "far"]) == (47.0, 100.0)
    assert NP.grade(dict(ms=3, jitter=12, loss=0), (4, 10))[:2] == ("bad", "jitter")
    assert NP.grade(dict(ms=3, jitter=6, loss=2), (4, 10))[:2] == ("warn", "loss")


def test_diag_wifi_jitter():
    n = route(4, 11, 30, lan_j=12)
    n[0] = dict(role="pc")
    res = NP.analyze(n, dict(kind="wifi", band="2.4", signal=70))
    d = res["diag"]
    assert d["key"] == "v78np.d.wifi.jitter" and d["level"] == "bad" and d["tip"] == "v78np.t.wifi"
    assert res["worst"] == (0, 1) and res["biggest"] == "lan"
    assert NP.analyze(n, dict(kind="wifi", band="5"))["diag"]["tip"] == "v78np.t.wifi_5"
    weak = NP.analyze(n, dict(kind="wifi", signal=35))["diag"]
    assert weak["tip"] == "v78np.t.wifi_weak" and weak["tip_kw"] == {"q": 35}
    assert NP.analyze(n, dict(kind="cable"))["diag"]["key"] == "v78np.d.lan.jitter"


def test_diag_provider_and_far():
    d = NP.analyze(route(1, 41, 60))["diag"]
    assert d["key"] == "v78np.d.isp.ms" and d["level"] == "bad" and d["kw"]["ms"] == "40"
    d = NP.analyze(route(1, 6, 90))["diag"]
    assert d["key"] == "v78np.d.far.ms" and d["tip"] == "v78np.t.far"
    n = route(1, 8, 62, isp_silent=True)
    n[3]["ms"] = 60.0                                  # провайдер мовчить, +59 мс десь між роутером і магістраллю
    d = NP.analyze(n)["diag"]
    assert d["key"] == "v78np.d.beyond.ms" and d["level"] == "warn"


def test_diag_target_silent_and_waiting():
    n = route()
    n[-1].update(ok=0, sent=10, kind="server", label="Сервер VALORANT")
    assert NP.analyze(n)["diag"]["key"] == "v78np.d.srv_silent"
    n[-1]["kind"] = "inet"
    assert NP.analyze(n)["diag"]["key"] == "v78np.d.inet_down"
    w = route()
    for x in w[1:]:
        x.update(ok=0, sent=0)
    assert NP.analyze(w)["diag"]["key"] == "v78np.d.wait"


# ── ціль ──
def test_choose_target():
    mem = {"valorant-win64-shipping.exe": dict(addr="185.40.64.65", port=7120, seen=100),
           "cs2.exe": dict(addr="155.133.1.1", port=27015, seen=200),
           "bad.exe": dict(addr="1.1.1.1; calc", port=1, seen=900)}
    names = {"cs2.exe": "Counter-Strike 2", "valorant-win64-shipping.exe": "VALORANT"}
    t, srv = NP.choose_target("server", {}, mem, names)
    assert t["kind"] == "server" and t["addr"] == "155.133.1.1" and t["game"] == "Counter-Strike 2"
    t, _ = NP.choose_target("server", dict(state="found", exe="valorant-win64-shipping.exe", addr="185.40.64.65"),
                            mem, names)
    assert t["addr"] == "185.40.64.65" and t["game"] == "VALORANT"
    t, srv = NP.choose_target("inet", {}, mem, names)
    assert t["addr"] == NP.INET_HOST and srv["addr"] == "155.133.1.1"
    # сервер мовчить, відомий вузол перед ним — ціль — вузол «≈»
    t, _ = NP.choose_target("server", {}, {"x.exe": dict(addr="185.40.64.65", port=1, seen=1, hop="185.40.64.1",
                                                          approx=True)}, {})
    assert t["addr"] == "185.40.64.1" and t["approx"] and t["game"] == ""     # без назви гри exe не показуємо
    assert NP.choose_target("server", {}, {"v6.exe": dict(addr="2a00:1450::5", port=1, seen=1)}, {})[0]["kind"] == \
        "inet"
    assert NP.choose_target("server", {}, {"p.exe": dict(addr="192.168.0.5", port=1, seen=1)}, {})[1] is None


def test_paused_for_game_on_weak_cpu_only():
    assert NP.paused_for_game(True, 4) and not NP.paused_for_game(True, 8) and not NP.paused_for_game(False, 2)


# ── структури Windows ──
def test_parse_forward_row_and_if_row():
    row = struct.pack("<14I", 0, 0, 0, int.from_bytes(socket.inet_aton("192.168.0.1"), "little"), 7, 4, 3,
                      0, 0, 25, 0, 0, 0, 0)
    assert NP.parse_forward_row(row) == dict(gateway="192.168.0.1", ifindex=7)
    assert NP.parse_forward_row(struct.pack("<14I", *([0] * 3 + [0, 3] + [0] * 9)))["gateway"] == ""
    name = "\\DEVICE\\TCPIP_{1A2B3C4D-0000-1111-2222-333344445555}".encode("utf-16-le")
    buf = bytearray(860)
    buf[:len(name)] = name
    struct.pack_into("<II", buf, 512, 7, 71)
    assert NP.parse_if_row(bytes(buf)) == (71, "1A2B3C4D-0000-1111-2222-333344445555")
    assert NP.link_kind(71) == "wifi" and NP.link_kind(6) == "cable" and NP.link_kind(243) == "mobile"
    assert NP.link_kind(0) == ""


def test_parse_wlan_and_band():
    buf = bytearray(600)
    struct.pack_into("<I", buf, 0, 1)
    struct.pack_into("<I", buf, 568, 7)
    struct.pack_into("<I", buf, 576, 78)
    assert NP.parse_wlan_conn(bytes(buf)) == dict(signal=78, phy=7)
    struct.pack_into("<I", buf, 0, 0)
    assert NP.parse_wlan_conn(bytes(buf)) == {}                       # не підключено
    assert NP.parse_wlan_conn(b"\x00" * 100) == {}
    assert NP.band_of(36) == "5" and NP.band_of(6) == "2.4" and NP.band_of(6, 10) is None and NP.band_of(0) is None
    # аудит 7.8: 6 ГГц (канали 1, 5 … 233) не видаємо за 5 ГГц
    assert NP.band_of(36, 10) == "5" and NP.band_of(37, 11) is None and NP.band_of(149, 10) is None
    assert NP.band_of(149) == "5" and NP.band_of(197, 11) is None


# ── фонові заміри (з підставленими ICMP і трасуванням) ──
def test_probe_trace_seeds_and_pings_only_visible(monkeypatch):
    trace = [(1, "192.168.0.1", 1.0), (2, "100.64.1.1", 6.0), (3, "", None), (4, "195.66.224.10", 12.0),
             (5, "1.1.1.1", 20.0)]
    monkeypatch.setattr(NP, "default_route", lambda dest=None: dict(gateway="192.168.0.1", ifindex=3))
    monkeypatch.setattr(NP, "link_info", lambda i: dict(kind="cable"))
    monkeypatch.setattr(GS, "trace", lambda *a, **k: list(trace))
    p = NP.Probe()
    p.is_demo = lambda: False
    p._refresh(NP.inet_target(), p.gen, threading.Event())
    snap = p.snapshot()
    roles = [n["role"] for n in snap["nodes"]]
    assert roles == ["pc", "router", "isp", "isp", "isp", "end"]    # провайдер — до першого зовнішнього включно
    assert snap["nodes"][1]["ms"] == 1.0 and snap["nodes"][-1]["ms"] == 20.0   # трасування — перший замір
    assert snap["nodes"][3]["addr"] == "" and NP.node_state(snap["nodes"][3]) == "silent"
    calls, stop = [], threading.Event()

    def fake_hop(target, ttl, timeout_ms=0):
        calls.append(ttl)
        stop.set()
        return 5.0
    monkeypatch.setattr(NP, "hop_ping", fake_hop)
    monkeypatch.setattr(GS, "ping_once", lambda *a, **k: calls.append("end"))
    p.set_visible({2})
    p.traced = time.time()
    p._loop(stop)
    assert calls == [2]                                                        # лише видимий рядок


def test_probe_target_change_resets_samples():
    p = NP.Probe(demo="cable")
    p.samples[("end", NP.INET_HOST)] = [1.0]
    p.set_target(dict(NP.inet_target(), label="x"))
    assert p.samples                                                           # та сама адреса — заміри лишаються
    p.set_target(dict(kind="server", addr="185.40.64.65", label="S", game="", approx=False, exe=""))
    assert not p.samples and p.gen == 1 and p.traced == 0.0


def test_demo_scenarios():
    for sc in ("cable", "wifi", "silent"):
        p = NP.Probe(demo=sc)
        snap = p.snapshot()
        assert 8 <= len(snap["nodes"]) <= 10 and snap["demo"]
        res = NP.analyze(snap["nodes"], snap["link"])
        if sc == "cable":
            z = res["zones"]
            assert (round(z["lan"]["ms"]), round(z["isp"]["ms"]), round(z["far"]["ms"])) == (1, 7, 19)
            assert res["diag"]["key"] == "v78np.d.ok"
        if sc == "wifi":
            assert res["diag"]["key"] == "v78np.d.wifi.jitter"
        if sc == "silent":
            assert any(k == "group" for k, _ in NP.group_rows(snap["nodes"], res["states"]))
            assert "silent" in res["states"]


# ── картка: малюється в трьох сценаріях і двох темах ──
WIDGET = r"""
import sys
import optimax_path  # noqa
from PyQt6.QtWidgets import QApplication
app = QApplication(sys.argv)
import ui_kit as UK, netpath_ui as NPUI
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainter, QPixmap, QColor
errs = []
sys.excepthook = lambda *a: errs.append(repr(a[1]))
for kind in ("pc", "router", "isp", "far", "server", "inet"):
    assert not NPUI.icon_path(kind)[0].isEmpty(), kind
for theme in ("dark", "light"):
    UK.set_theme(theme, app)
    UK.apply_app_theme(app)
    for sc in ("cable", "wifi", "silent"):
        for w in (640, 1400):
            c = NPUI.demo_card(sc)
            c.resize(w, 900)
            c.show()
            app.processEvents()
            c.refresh()
            c.map.phase = 1.3
            img = c.grab().toImage()
            assert img.width() >= w - 2, (img.width(), w)
            assert c.map.height() > 400, c.map.height()
            vis = c.map.visible_targets()
            assert None in vis and 1 in vis, vis
            assert c.diag.text(), sc
            c.hide()
            app.processEvents()
            assert not c.timer.isActive() and not c.map.timer.isActive()
            c.deleteLater()
assert not errs, errs
print("RESULT ok")
"""


def test_widget_paints_in_three_scenarios_and_two_themes():
    if not has_qt() or os.environ.get("OPTIMAX_TEST_QTSTUB"):
        skip("PyQt6")
    p = subprocess.run([sys.executable, "-c", WIDGET], cwd=ROOT, env=env_for(), capture_output=True, timeout=300)
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    assert p.returncode == 0 and "RESULT ok" in out, tail(out)
