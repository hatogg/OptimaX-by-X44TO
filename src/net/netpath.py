"""
OptimaX 7.8 — карта маршруту ПК → роутер → провайдер → … → сервер: де саме виникає затримка.

Як це працює:
• Маршрут — трасування ICMP-ом (той самий ctypes-код, що й у gameserver: IcmpSendEcho2 з TTL, без tracert.exe і без
  підпроцесів) до цілі: сервер поточної чи останньої гри (gameserver), інакше 1.1.1.1. Не більше 30 вузлів.
  Трасування — при відкритті сторінки, раз на 60 с і кнопкою «Оновити маршрут».
• Ролі вузлів — лише з самих адрес, без зворотного DNS і геолокації (жодних запитів до чужих сервісів): роутер — шлюз
  за замовчуванням (GetBestRoute до цілі; тип інтерфейсу — GetIfEntry: 71 — Wi-Fi, 6 — кабель; для Wi-Fi сигнал і
  канал — WlanQueryInterface), провайдер — вузли після роутера до першого зовнішнього включно (приватні й CGNAT
  100.64/10 одразу за роутером — внутрішня мережа провайдера), далі — магістраль, останній — ціль.
• Пінг вузлів — раз на 1–2 с, лише рядків, які видно на екрані, і лише поки сторінку видно (netpath_ui). Проміжний
  вузол — echo до цілі з його TTL (як у трасуванні: саме на такий запит він відповів), ціль — звичайний echo.
  Вузол, що мовчить, питаємо раз на 5 циклів — кожен запит без відповіді чекає таймаут.
• На процесорі з ≤4 потоками посеред гри — пауза (правило слабких ПК).
• Внесок відрізка — різниця медіан сусідніх вузлів, що відповідають (не менше 0). Вузол без відповіді — «не
  відповідає», а не нуль: внесок через нього — лише спільний, між найближчими вузлами, що відповідають.
• Адреси з settings.json (пам'ять серверів ігор) — лише дані: перевіряються через ipaddress (gameserver.clean_memory і
  choose_end), командою не стають.
"""
from __future__ import annotations

import collections
import ipaddress
import re
import socket
import statistics
import struct
import threading
import time
import uuid

import engine as E
import gameserver as GS
from i18n import tr

INET_HOST = GS.INET_HOST  # 1.1.1.1 — ціль, коли сервер гри невідомий або вибрано «Інтернет»
PING_EVERY_S = 1.0
PING_TIMEOUT_MS = 800
TRACE_EVERY_S = 60.0
TRACE_HOPS = 30
TRACE_TIMEOUT_MS = 600
WINDOW = 60             # заміри на вузол: графік і втрати — за останню хвилину (раз на 1 с)
RECENT = 20             # медіана й джитер — за останні 20 замірів
SILENT_AFTER = 4        # стільки запитів без жодної відповіді — «не відповідає»
SILENT_EVERY = 5        # вузол, що мовчить, питаємо раз на 5 циклів
STALE_S = 15.0          # сторінку ховали довше — заміри з нуля і нове трасування
GROUP_SILENT = 3        # стільки вузлів без відповіді підряд — один рядок «вузли без відповіді: N»
IF_ETHERNET, IF_WIFI = 6, 71
IF_MOBILE = frozenset((243, 244))  # WWAN (модем у ноутбуці)
CGNAT = GS.CGNAT
ZONES = ("lan", "isp", "far")

# Пороги кольорів (мс внеску: (до — «гаразд», до — «увага»), далі — «погано»), за зоною вузла, ДО якого відрізок:
# • lan — ПК → роутер: кабель дає <1 мс, справний Wi-Fi 1–4 мс; 10+ мс у власній квартирі — це вже проблема.
# • isp — роутер → мережа провайдера: оптика (GPON/FTTB) 1–5 мс, DSL/кабельне ТБ 8–20 мс, мобільний 20–40 мс.
# • far — магістраль і ціль: це відстань і маршрут; сервер у своїй країні — до 35 мс, сусідній регіон — до 70.
# Внесок через вузли без відповіді, що покриває кілька зон, — сума їхніх порогів.
# Джитер (наскільки пінг скаче) і втрати — однакові для всіх: гра відчуває джитер від 5 мс, а 10+ мс — це вже
# «телепорти»; втрати від 1 % помітні, від 5 % грати неможливо.
THRESH = {"lan": (4.0, 10.0), "isp": (12.0, 30.0), "far": (35.0, 70.0)}
JITTER_T = (5.0, 10.0)
LOSS_T = (1.0, 5.0)
LEVELS = ("ok", "warn", "bad")
RANK = {"ok": 0, "warn": 1, "bad": 2}


# ───────────────────────── чисті функції (тести без Windows) ─────────────────────────
def classify(addr: str) -> str:
    """Адреса -> public | private | cgnat | special (loopback, link-local, multicast…) | invalid."""
    try:
        a = ipaddress.ip_address(str(addr or "").split("%", 1)[0])
    except ValueError:
        return "invalid"
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    if a.version == 4 and a in CGNAT:
        return "cgnat"
    if a.is_loopback or a.is_multicast or a.is_link_local or a.is_unspecified or a.is_reserved:
        return "special"
    if a.is_private:
        return "private"
    return "public"


def ipv4(addr) -> str:
    """Перевірена IPv4-адреса текстом або "" (межа довіри: адреса з налаштувань — лише дані)."""
    try:
        a = ipaddress.ip_address(str(addr or ""))
    except ValueError:
        return ""
    return str(a) if a.version == 4 else ""


def route_hops(trace: list, target: str, limit: int = TRACE_HOPS) -> tuple:
    """Трасування [(TTL, адреса або "", мс)] -> ([{ttl, addr, ms}] проміжних вузлів, чи дійшли до цілі, мс цілі).
    Хвіст без відповідей після останнього вузла, що відповів, відкидається (до цілі там нічого не видно)."""
    hops, reached, end_ms = [], False, None
    for ttl, addr, ms in sorted(trace, key=lambda h: h[0])[:limit]:
        if addr and addr == target:
            reached, end_ms = True, ms
            break
        hops.append(dict(ttl=int(ttl), addr=addr or "", ms=ms))
    while hops and not hops[-1]["addr"]:
        hops.pop()
    return hops, reached, end_ms


def assign_roles(hops: list, gateway: str) -> list:
    """Роль кожного проміжного вузла: router | isp | far. Роутер — шлюз (або перший вузол, якщо він приватний чи
    мовчить); далі провайдер — до першого зовнішнього вузла включно (приватні й CGNAT одразу за роутером — мережа
    провайдера зсередини); після нього — магістраль. Ролі лише з адрес: без DNS і геолокації."""
    out, stage = [], "router"
    for i, h in enumerate(hops):
        addr = h.get("addr") or ""
        kind = classify(addr) if addr else ""
        if stage == "router":
            if (gateway and addr == gateway) or (i == 0 and kind in ("private", "")):
                out.append("router")
                stage = "isp"
                continue
            stage = "isp"  # шлюз не на першому вузлі (VPN, ПК без роутера) — роутера в маршруті немає
        if stage == "isp":
            out.append("isp")
            if kind == "public":
                stage = "far"
            continue
        out.append("far")
    return out


def node_stats(samples) -> dict:
    """[мс або None] (найновіші — в кінці) -> {sent, ok, ms (медіана останніх RECENT), jitter, loss %}.
    Джитер — середня різниця сусідніх відповідей (як у RTP/RFC 3550, без згладжування)."""
    s = list(samples)
    sent = len(s)
    ok = sum(1 for x in s if x is not None)
    recent = [x for x in s[-RECENT:] if x is not None]
    ms = float(statistics.median(recent)) if recent else None
    if len(recent) >= 2:
        jitter = sum(abs(b - a) for a, b in zip(recent, recent[1:])) / (len(recent) - 1)
    else:
        jitter = 0.0 if recent else None
    loss = 100.0 * (sent - ok) / sent if sent else None
    return dict(sent=sent, ok=ok, ms=ms, jitter=jitter, loss=loss)


def node_state(n: dict) -> str:
    """live — відповідає; silent — не відповідає на ICMP; wait — ще міряємо."""
    if n.get("role") == "pc":
        return "live"
    if not n.get("addr"):
        return "silent"  # трасування не отримало відповіді з цього TTL
    if n.get("ok"):
        return "live"
    return "silent" if (n.get("sent") or 0) >= SILENT_AFTER else "wait"


def zone_of(role: str) -> str:
    return "lan" if role == "router" else "isp" if role == "isp" else "far"


def level_of(v, t) -> str:
    if v is None:
        return "ok"
    return "ok" if v < t[0] else "warn" if v < t[1] else "bad"


def thresh_for(zones) -> tuple:
    zs = sorted(set(zones), key=ZONES.index)
    return sum(THRESH[z][0] for z in zs), sum(THRESH[z][1] for z in zs)


def grade(d: dict, t_ms: tuple) -> tuple:
    """Внесок {ms, jitter, loss} -> (рівень, причина ms | jitter | loss, вага). Вага — значення, поділене на поріг
    «увага»: з двох проблем одного рівня головна та, що далі за поріг. За рівних — втрати > джитер > затримка."""
    best = None
    for cause, t in (("loss", LOSS_T), ("jitter", JITTER_T), ("ms", t_ms)):
        v = d.get(cause)
        cand = (RANK[level_of(v, t)], (v or 0.0) / t[0], cause)
        if best is None or cand[:2] > best[:2]:
            best = cand
    return LEVELS[best[0]], best[2], best[1]


def effective(nodes: list, states: list) -> list:
    """Значення вузлів для внеску: не більше, ніж у будь-якого ДАЛЬШОГО вузла, що відповідає. Проміжні вузли
    відповідають на ICMP «у вільний час» процесора роутера — їхній пінг, джитер і втрати бувають більші, ніж до цілі.
    Втрати, що не доходять до цілі, — це обмеження ICMP на вузлі, а не справжні втрати (як у mtr)."""
    out = [None] * len(nodes)
    floor = {"ms": float("inf"), "jitter": float("inf"), "loss": float("inf")}
    for k in range(len(nodes) - 1, -1, -1):
        if states[k] != "live":
            continue
        n = nodes[k]
        e = {m: min(float(n.get(m) or 0.0), floor[m]) for m in floor}
        out[k] = e
        floor = dict(e)
    return out


def span_zone(nodes: list, i: int, j: int) -> str:
    """Зона внеску між вузлами i і j (через вузли без відповіді — може покривати кілька зон):
    lan | isp | far | beyond (за роутером: провайдер і далі, без відповідей між ними)."""
    zs = {zone_of(nodes[x].get("role")) for x in range(i + 1, j + 1)}
    if len(zs) == 1:
        return zs.pop()
    return "lan" if "lan" in zs else "beyond"


def analyze(nodes: list, link: dict = None) -> dict:
    """Вузли маршруту [pc, …, end] (role: pc | router | isp | far | end) ->
    {states, spans, segs, zones, worst, worst_zone, total, diag}.
    spans — {(i, j): внесок між сусідніми вузлами, що відповідають (через вузли без відповіді — спільний)};
    segs[k] — відрізок між вузлами k і k+1: {span, level, direct (внесок саме цього відрізка відомий)};
    zones — сумарний внесок зон lan / isp / far (і beyond, якщо провайдер мовчить)."""
    link = link or {}
    states = [node_state(n) for n in nodes]
    eff = effective(nodes, states)
    live = [k for k, s in enumerate(states) if s == "live"]
    spans = {}
    for i, j in zip(live, live[1:]):
        d = {m: max(0.0, eff[j][m] - eff[i][m]) for m in ("ms", "jitter", "loss")}
        z = span_zone(nodes, i, j)
        zs = [zone_of(nodes[x].get("role")) for x in range(i + 1, j + 1)]
        lv, cause, w = grade(d, thresh_for(zs))
        spans[(i, j)] = dict(d, zone=z, level=lv, cause=cause, w=w)
    segs = []
    for k in range(len(nodes) - 1):
        sp = next(((i, j) for (i, j) in spans if i <= k < j), None)
        segs.append(dict(span=sp, level=spans[sp]["level"] if sp else None, direct=sp == (k, k + 1)))
    zones = {}
    for (i, j), s in spans.items():
        z = zones.setdefault(s["zone"], dict(ms=0.0, jitter=0.0, loss=0.0))
        for m in ("ms", "jitter", "loss"):
            z[m] += s[m]
    for zn, z in zones.items():
        t = thresh_for([zn] if zn != "beyond" else ["isp", "far"])
        z["level"], z["cause"], z["w"] = grade(z, t)
    worst = max(spans, key=lambda sp: (RANK[spans[sp]["level"]], spans[sp]["w"]), default=None)
    worst_zone = max(zones, key=lambda zn: (RANK[zones[zn]["level"]], zones[zn]["w"]), default=None)
    # «найбільший внесок» над картою: проблемна зона, а коли все гаразд — просто зона з найбільшими мс
    biggest = worst_zone if worst_zone and zones[worst_zone]["level"] != "ok" else \
        max(zones, key=lambda zn: zones[zn]["ms"], default=None)
    total = nodes[-1].get("ms") if states[-1] == "live" else None
    res = dict(states=states, eff=eff, spans=spans, segs=segs, zones=zones, worst=worst, worst_zone=worst_zone,
               biggest=biggest, total=total)
    res["diag"] = diagnose(nodes, res, link)
    return res


def fmt_ms(v) -> str:
    if v is None:
        return "—"
    if v < 1:
        return "<1"
    return f"{v:.0f}"


def fmt_j(v) -> str:
    if v is None:
        return "—"
    return f"{v:.1f}" if v < 10 else f"{v:.0f}"


def fmt_loss(v) -> str:
    if v is None:
        return "—"
    return "0" if v <= 0 else "<1" if v < 1 else f"{v:.0f}"


def _d(level, key, kw=None, tip="", tip_kw=None) -> dict:
    return dict(level=level, key=key, kw=kw or {}, tip=tip, tip_kw=tip_kw or {})


def diagnose(nodes: list, res: dict, link: dict) -> dict:
    """Діагноз простими словами -> {level: ok | warn | bad | muted, key, kw, tip, tip_kw}."""
    states, zones, end = res["states"], res["zones"], nodes[-1]
    if all(s == "wait" for s in states[1:]):
        return _d("muted", "v78np.d.wait")
    if len(nodes) <= 2 and states[-1] != "live" and not link.get("kind"):
        return _d("bad", "v78np.d.nogw", tip="v78np.t.nogw")
    zn = res["worst_zone"]
    z = zones.get(zn) if zn else None
    issue = z is not None and z["level"] != "ok"
    if states[-1] == "silent" and not issue:
        if end.get("kind") == "server":
            return _d("muted", "v78np.d.srv_silent", dict(name=end.get("label") or "?"), "v78np.t.srv_silent")
        if sum(1 for s in states if s == "live") > 1:
            return _d("bad", "v78np.d.inet_down", tip="v78np.t.inet_down")
        return _d("bad", "v78np.d.nogw", tip="v78np.t.nogw")
    if z is None:
        return _d("muted", "v78np.d.wait")
    if not issue:
        if states[-1] != "live":
            return _d("ok", "v78np.d.ok_part")
        return _d("ok", "v78np.d.ok", dict(ms=fmt_ms(end.get("ms")), j=fmt_j(end.get("jitter"))))
    kw = dict(ms=fmt_ms(z["ms"]), j=fmt_j(z["jitter"]), loss=fmt_loss(z["loss"]),
              to=tr("v78np.s.to_server" if end.get("kind") == "server" else "v78np.s.to_inet"))
    tip, tip_kw = {"isp": "v78np.t.isp", "beyond": "v78np.t.isp", "far": "v78np.t.far"}.get(zn, "v78np.t.lan"), {}
    where = zn
    if zn == "lan" and link.get("kind") == "wifi":
        where = "wifi"
        sig = link.get("signal")
        if sig is not None and sig < 50:
            tip, tip_kw = "v78np.t.wifi_weak", dict(q=sig)
        else:
            tip = "v78np.t.wifi_5" if link.get("band") == "5" else "v78np.t.wifi"
    return _d(z["level"], f"v78np.d.{where}.{z['cause']}", kw, tip, tip_kw)


def diag_text(d: dict) -> str:
    return tr(d["key"], **d.get("kw", {}))


def tip_text(d: dict) -> str:
    return tr(d["tip"], **d.get("tip_kw", {})) if d.get("tip") else ""


def zone_name(zn: str, link: dict = None) -> str:
    """Назва зони для підсумку: Wi-Fi / роутер / провайдер / магістраль і ціль."""
    if zn == "lan":
        return tr("v78np.z.wifi" if (link or {}).get("kind") == "wifi" else "v78np.z.lan")
    return tr(f"v78np.z.{zn}")


def summary_text(res: dict, link: dict = None) -> str:
    """«Wi-Fi 4 мс · провайдер 7 мс · магістраль і ціль 19 мс» — порахований внесок зон."""
    out = []
    for zn in ZONES + ("beyond",):
        z = res["zones"].get(zn)
        if z is not None:
            out.append(tr("v78np.sum", z=zone_name(zn, link), ms=fmt_ms(z["ms"])))
    return " · ".join(out)


def group_rows(nodes: list, states: list, n: int = GROUP_SILENT) -> list:
    """Рядки карти: [(«node», k)] або [(«group», [k…])] — n і більше проміжних вузлів без відповіді підряд стають одним
    рядком «вузли без відповіді: N» (ціль і ПК ніколи не групуються)."""
    rows, run = [], []

    def flush():
        if len(run) >= n:
            rows.append(("group", list(run)))
        else:
            rows.extend(("node", k) for k in run)
        run.clear()
    for k, nd in enumerate(nodes):
        if states[k] == "silent" and nd.get("role") not in ("pc", "end"):
            run.append(k)
            continue
        flush()
        rows.append(("node", k))
    flush()
    return rows


def game_name(exe: str, names: dict) -> str:
    """Назва гри для підпису цілі — з бібліотеки; exe не показуємо (назва з settings.json — лише текст)."""
    name = names.get(exe) if isinstance(names, dict) else None
    return re.sub(r"\s+", " ", str(name)).strip()[:40] if isinstance(name, str) else ""


def game_target(status: dict, mem: dict, names: dict = None):
    """Сервер поточної гри (gameserver.WATCH), інакше останньої (пам'ять серверів) -> ціль або None.
    Сервер, що мовчить на ping, але з відомим вузлом перед ним (approx) — ціль — вузол, з позначкою «≈».
    Лише IPv4: шлюз і трасування — IPv4."""
    names = names or {}
    mem = GS.clean_memory(mem) if mem else {}
    st = status or {}
    exe, e = "", None
    if st.get("state") == "found" and ipv4(st.get("addr")) and GS.is_public(st.get("addr")):
        exe = str(st.get("exe") or "").lower()
        e = dict(mem.get(exe) or {})
        if e.get("addr") != st["addr"]:
            e = dict(addr=st["addr"])
    elif mem:
        exe, e = max(mem.items(), key=lambda kv: kv[1].get("seen", 0))
    if not e:
        return None
    approx = bool(e.get("approx")) and bool(ipv4(e.get("hop")))
    addr = ipv4(e.get("hop") if approx else e.get("addr"))
    if not (addr and GS.is_public(addr)):
        return None
    name = game_name(exe, names)
    return dict(kind="server", addr=addr, label=tr("v78np.n.server", name=name) if name else tr("v78np.n.server0"),
                game=name, approx=approx, exe=exe)


def inet_target() -> dict:
    return dict(kind="inet", addr=INET_HOST, label=tr("v78np.n.inet"), game="", approx=False, exe="")


def choose_target(pref: str, status: dict, mem: dict, names: dict = None) -> tuple:
    """Перемикач цілі: pref «server» | «inet» -> (ціль, сервер гри або None)."""
    srv = game_target(status, mem, names)
    return (srv if pref != "inet" and srv else inet_target()), srv


def paused_for_game(in_game: bool, threads: int = None) -> bool:
    """Правило 10: на процесорі з ≤4 потоками посеред гри фонових замірів немає."""
    return bool(in_game) and GS.weak_cpu(threads)


def link_kind(if_type) -> str:
    if if_type == IF_WIFI:
        return "wifi"
    if if_type == IF_ETHERNET:
        return "cable"
    if if_type in IF_MOBILE:
        return "mobile"
    return "other" if if_type else ""


def band_of(channel, phy=None):
    """Канал Wi-Fi -> «5» | «2.4» | None. Канали 6 ГГц (Wi-Fi 6E/7) — 1, 5, 9 … 233, і з них частина збігається з
    номерами 2,4 і 5 ГГц; для HE/EHT (phy 10/11) це невідомо. 7.8 (аудит): канал > 14 у 6E/7 — 5 ГГц лише кратні 4
    (36…144: у 6 ГГц таких немає); 149…177 і решта — невідомо, а не «5»."""
    if not channel:
        return None
    if phy in (10, 11):
        return "5" if channel > 14 and channel % 4 == 0 and channel <= 144 else None
    return "5" if channel > 14 else "2.4"


def parse_forward_row(buf: bytes) -> dict:
    """MIB_IPFORWARDROW (14 × u32): dwForwardNextHop @12 (мережевий порядок), dwForwardIfIndex @16.
    Наступний вузол 0.0.0.0 — адресат у своїй мережі, шлюзу немає."""
    hop = bytes(buf[12:16])
    ifindex, = struct.unpack_from("<I", buf, 16)
    return dict(gateway="" if hop == bytes(4) else socket.inet_ntoa(hop), ifindex=int(ifindex))


def parse_if_row(buf: bytes) -> tuple:
    """MIB_IFROW: wszName WCHAR[256] @0 («\\DEVICE\\TCPIP_{GUID}»), dwIndex @512, dwType @516 -> (тип, GUID або "")."""
    name = bytes(buf[:512]).decode("utf-16-le", "ignore").split("\0", 1)[0]
    m = re.search(r"\{([0-9A-Fa-f-]{36})\}", name)
    if_type, = struct.unpack_from("<I", buf, 516)
    return int(if_type), (m.group(1) if m else "")


def parse_wlan_conn(buf: bytes) -> dict:
    """WLAN_CONNECTION_ATTRIBUTES: isState @0 (1 — підключено), strProfileName WCHAR[256] @8, далі
    WLAN_ASSOCIATION_ATTRIBUTES @520: dot11PhyType @568, wlanSignalQuality (0–100) @576."""
    if len(buf) < 580:
        return {}
    state, = struct.unpack_from("<I", buf, 0)
    phy, = struct.unpack_from("<I", buf, 568)
    q, = struct.unpack_from("<I", buf, 576)
    if state != 1 or q > 100:
        return {}
    return dict(signal=int(q), phy=int(phy))


# ───────────────────────── демо (поза Windows) ─────────────────────────
_P20 = (0, 1, -1, 2, -2, 0, 1, -1, 0, 3, -3, 0, 1, -1, 0, 2, -2, 0, 1, -1)
# три перестановки того самого набору (медіана 0: демо-медіани — рівно base), щоб графік за хвилину не повторювався
_P = _P20 + tuple(_P20[(i * 7) % 20] for i in range(20)) + tuple(_P20[(i * 13) % 20] for i in range(20))
# маршрут на ~9 вузлів (кабель): роутер 1 мс, провайдер +7 мс (3 вузли), магістраль і ціль +19 мс
DEMO_ROUTE = (("192.168.0.1", 1.0), ("10.110.0.1", 4.0), ("100.64.12.1", 6.0), ("194.44.15.1", 8.0),
              ("195.66.224.10", 11.0), ("80.81.192.36", 17.0), ("162.158.84.1", 25.0))
DEMO_END_MS = 27.0
DEMO_NAMES = {"valorant-win64-shipping.exe": "VALORANT"}  # назва гри для демо-пам'яті серверів (gameserver)


def _series(base: float, spread: float, n: int = WINDOW, floor: float = 0.0, shift: int = 0) -> list:
    return [max(floor, round(base + spread * _P[(i + shift) % len(_P)], 1)) for i in range(n)]


def demo_data(scenario: str) -> dict:
    """Правдоподібні заміри для демо й знімків: cable (1/7/19 мс), wifi (джитер у Wi-Fi), silent (вузли без
    відповіді: один у провайдера і три підряд на магістралі)."""
    wifi = scenario == "wifi"
    base = _series(0, 11 if wifi else 0.2)  # джитер Wi-Fi тягнеться через увесь маршрут
    hops, ends = [], []
    for k, (addr, ms) in enumerate(DEMO_ROUTE):
        silent = scenario == "silent" and k in (2, 4, 5, 6)
        own = _series(0, 0.15 + 0.05 * k, shift=3 * k + 1)
        s = [None] * WINDOW if silent else [max(0.5, round(ms + 3 * wifi + b + o, 1)) for b, o in zip(base, own)]
        hops.append(dict(ttl=k + 1, addr="" if silent and k >= 4 else addr, samples=s))
    own = _series(0, 0.6, shift=7)
    ends = [max(1.0, round(DEMO_END_MS + 3 * wifi + b + o, 1)) for b, o in zip(base, own)]
    link = dict(kind="wifi", signal=71, band="2.4") if wifi else dict(kind="cable")
    return dict(link=link, gateway=DEMO_ROUTE[0][0], hops=hops, end=ends)


def demo_scenario() -> str:
    """Демо-ноутбук (OPTIMAX_DEMO=laptop) — на Wi-Fi, решта демо-ПК — на кабелі."""
    return "wifi" if E.DEMO == "laptop" else "cable"


def build_nodes(hops: list, gateway: str, target: dict, end_samples, link: dict = None) -> list:
    """Вузли карти: ПК, проміжні (з ролями) і ціль. hops — [{ttl, addr, samples}]."""
    roles = assign_roles(hops, gateway)
    nodes = [dict(role="pc", ttl=0, addr="", link=dict(link or {}), samples=[])]
    for h, role in zip(hops, roles):
        s = list(h.get("samples") or [])
        nodes.append(dict(node_stats(s), role=role, ttl=h["ttl"], addr=h.get("addr") or "",
                          kind=classify(h["addr"]) if h.get("addr") else "", samples=s))
    s = list(end_samples or [])
    nodes.append(dict(node_stats(s), role="end", ttl=None, addr=target["addr"], kind=target["kind"],
                      label=target["label"], approx=target.get("approx"), samples=s))
    return nodes


# ───────────────────────── Windows: маршрут, інтерфейс, Wi-Fi ─────────────────────────
_IP = {}


def _iphlp():
    if "dll" not in _IP:
        import ctypes
        ip = ctypes.WinDLL("iphlpapi", use_last_error=True)
        ip.GetBestRoute.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        ip.GetBestRoute.restype = ctypes.c_ulong
        ip.GetIfEntry.argtypes = [ctypes.c_void_p]
        ip.GetIfEntry.restype = ctypes.c_ulong
        _IP["dll"] = ip
    return _IP["dll"]


def default_route(dest: str = INET_HOST) -> dict:
    """Маршрут Windows до dest -> {gateway, ifindex} або {} (немає маршруту / не Windows)."""
    if not E.IS_WIN:
        return {}
    import ctypes
    row = ctypes.create_string_buffer(64)
    rc = _iphlp().GetBestRoute(int.from_bytes(ipaddress.ip_address(dest).packed, "little"), 0, row)
    return {} if rc else parse_forward_row(row.raw)


def if_info(ifindex: int) -> tuple:
    """Індекс інтерфейсу -> (тип IfType, GUID) або (0, "")."""
    if not E.IS_WIN or not ifindex:
        return 0, ""
    import ctypes
    row = ctypes.create_string_buffer(1024)  # MIB_IFROW — 860 байтів
    struct.pack_into("<I", row, 512, int(ifindex))
    if _iphlp().GetIfEntry(row):
        return 0, ""
    return parse_if_row(row.raw)


def wifi_info(guid: str) -> dict:
    """Сигнал і діапазон Wi-Fi (WlanQueryInterface) -> {signal, band} або {}. Деталі необов'язкові: вимкнена служба
    WLAN AutoConfig чи драйвер без цих даних — звичайна річ, тоді показуємо лише «Wi-Fi»."""
    if not E.IS_WIN or not guid:
        return {}
    import ctypes
    try:
        wl = ctypes.WinDLL("wlanapi")
    except OSError:
        return {}  # немає wlanapi (Windows Server без Wi-Fi) — лише тип з'єднання
    vp, ul = ctypes.c_void_p, ctypes.c_ulong
    wl.WlanOpenHandle.argtypes = [ul, vp, ctypes.POINTER(ul), ctypes.POINTER(vp)]
    wl.WlanQueryInterface.argtypes = [vp, vp, ctypes.c_int, vp, ctypes.POINTER(ul), ctypes.POINTER(vp), vp]
    wl.WlanFreeMemory.argtypes = [vp]
    wl.WlanCloseHandle.argtypes = [vp, vp]
    h, ver = vp(), ul()
    if wl.WlanOpenHandle(2, None, ctypes.byref(ver), ctypes.byref(h)) or not h.value:
        return {}
    out = {}
    try:
        g = ctypes.create_string_buffer(uuid.UUID(guid).bytes_le, 16)
        for opcode in (7, 8):  # wlan_intf_opcode_current_connection, wlan_intf_opcode_channel_number
            size, ptr = ul(), vp()
            if wl.WlanQueryInterface(h, g, opcode, None, ctypes.byref(size), ctypes.byref(ptr), None) or not ptr.value:
                continue
            try:
                data = ctypes.string_at(ptr.value, size.value)
            finally:
                wl.WlanFreeMemory(ptr)
            if opcode == 7:
                out.update(parse_wlan_conn(data))
            elif len(data) >= 4:
                out["band"] = band_of(struct.unpack_from("<I", data, 0)[0], out.get("phy"))
    finally:
        wl.WlanCloseHandle(h, None)
    return out


def link_info(ifindex: int) -> dict:
    t, guid = if_info(ifindex)
    kind = link_kind(t)
    out = dict(kind=kind)
    if kind == "wifi":
        w = wifi_info(guid)
        out.update(signal=w.get("signal"), band=w.get("band"))
    return out


def hop_ping(target: str, ttl: int, timeout_ms: int = PING_TIMEOUT_MS):
    """Пінг проміжного вузла так, як він відповів у трасуванні: echo до цілі з його TTL -> мс або None.
    Відповідь рахуємо від будь-кого на цьому TTL: за балансування провайдер може відповідати з сусідньої адреси."""
    r = GS.echo(target, ttl, timeout_ms)
    if r and r[1] and (r[0] == GS.IP_SUCCESS or r[0] in GS.IP_TTL_EXPIRED):
        return float(r[2])
    return None


# ───────────────────────── фонові заміри ─────────────────────────
class Probe:
    """Один фоновий потік замірів. start()/stop() — показ і приховування сторінки; set_paused — гра на слабкому ПК;
    set_target — ціль (сервер гри чи 1.1.1.1); set_visible — які рядки видно (TTL; None — ціль); retrace — кнопка
    «Оновити маршрут». snapshot() — стан для малювання (з будь-якого потоку)."""

    def __init__(self, demo: str = None):
        self.lock = threading.Lock()
        self.stop_evt = threading.Event()
        self.thread = None
        self.demo = demo  # назва демо-сценарію; поза Windows — завжди демо
        self.target = inet_target()
        self.gen = 0      # змінилась ціль — заміри старої не дописуються до нової
        self.hops = []    # [{ttl, addr}] з останнього трасування
        self.samples = {}  # (ttl, addr) | ("end", addr) -> deque мс або None
        self.route, self.link = {}, {}
        self.traced = 0.0
        self.tracing = False
        self.trace_done = False
        self.visible = None  # None — ще невідомо (усі); інакше множина TTL і None для цілі
        self.paused = False
        self.error = ""
        self.stopped_at = 0.0

    def is_demo(self) -> bool:
        return bool(self.demo) or not E.IS_WIN

    def running(self) -> bool:
        th = self.thread
        return th is not None and th.is_alive()

    def start(self) -> None:
        if self.is_demo():
            return
        with self.lock:
            if self.running() and not self.stop_evt.is_set():
                return
            if self.stopped_at and time.time() - self.stopped_at > STALE_S:
                self.samples.clear()
                self.traced = 0.0  # відкрили сторінку знову — трасування одразу
            self.stop_evt = threading.Event()
            self.thread = threading.Thread(target=self._run, args=(self.stop_evt,), name="OptimaX net path",
                                           daemon=True)
            self.thread.start()

    def stop(self) -> None:
        with self.lock:
            self.stop_evt.set()
            self.stopped_at = time.time()

    def retrace(self) -> None:
        with self.lock:
            self.traced = 0.0

    def set_paused(self, on: bool) -> None:
        with self.lock:
            self.paused = bool(on)

    def set_visible(self, ttls) -> None:
        with self.lock:
            self.visible = None if ttls is None else set(ttls)

    def set_target(self, target: dict) -> None:
        with self.lock:
            if (target.get("addr"), target.get("kind")) == (self.target.get("addr"), self.target.get("kind")):
                self.target = dict(target)  # назва гри могла змінитися — адреса та сама, заміри лишаються
                return
            self.target = dict(target)
            self.gen += 1
            self.samples.clear()
            self.hops, self.traced, self.trace_done = [], 0.0, False

    def snapshot(self) -> dict:
        if self.is_demo():
            return self._demo()
        with self.lock:
            hops = [dict(h, samples=list(self.samples.get((h["ttl"], h["addr"]), ()))) for h in self.hops]
            end = list(self.samples.get(("end", self.target["addr"]), ()))
            nodes = build_nodes(hops, self.route.get("gateway", ""), self.target, end, self.link)
            return dict(demo=False, live=self.running() and not self.stop_evt.is_set(), paused=self.paused,
                        tracing=self.tracing, traced=self.trace_done, link=dict(self.link), nodes=nodes,
                        error=self.error)

    def _demo(self) -> dict:
        d = demo_data(self.demo or demo_scenario())
        with self.lock:
            target = dict(self.target)
        nodes = build_nodes(d["hops"], d["gateway"], target, d["end"], d["link"])
        return dict(demo=True, live=True, paused=self.paused, tracing=False, traced=True, link=d["link"],
                    nodes=nodes, error="")

    # ── потік ──
    def _run(self, stop: threading.Event) -> None:
        try:
            self._loop(stop)
        except Exception as e:  # noqa: BLE001 — чесно: збій видно на картці й у журналі, а не застиглі цифри
            with self.lock:
                self.error = f"{type(e).__name__}: {e}"[:160]
            from ui_kit import LOG
            LOG.write(tr("e.err", err=f"netpath: {type(e).__name__}: {e}"))

    def _loop(self, stop: threading.Event) -> None:
        cycle = 0
        while not stop.is_set():
            t0 = time.monotonic()
            with self.lock:
                paused, target, gen = self.paused, dict(self.target), self.gen
                due = time.time() - self.traced >= TRACE_EVERY_S
            if paused:
                stop.wait(PING_EVERY_S)
                continue
            if due:
                self._refresh(target, gen, stop)
            with self.lock:
                hops, vis = list(self.hops), self.visible
            for h in hops:
                if stop.is_set():
                    return
                if h["addr"] and (vis is None or h["ttl"] in vis):
                    self._sample((h["ttl"], h["addr"]), gen, cycle, lambda t=h["ttl"]: hop_ping(target["addr"], t))
            if vis is None or None in vis:
                self._sample(("end", target["addr"]), gen, cycle,
                             lambda: GS.ping_once(target["addr"], PING_TIMEOUT_MS))
            cycle += 1
            stop.wait(max(0.05, PING_EVERY_S - (time.monotonic() - t0)))

    def _sample(self, key, gen: int, cycle: int, fn) -> None:
        with self.lock:
            st = node_stats(self.samples.get(key, ()))
        if st["sent"] >= SILENT_AFTER and not st["ok"] and cycle % SILENT_EVERY:
            return
        ms = fn()
        with self.lock:
            if gen == self.gen:
                self.samples.setdefault(key, collections.deque(maxlen=WINDOW)).append(ms)

    def _refresh(self, target: dict, gen: int, stop: threading.Event) -> None:
        """Маршрут, тип з'єднання й трасування (раз на 60 с і кнопкою). Трасування саме дає перший замір вузлів —
        рядки, яких не видно на екрані, теж мають число."""
        with self.lock:
            self.tracing = True
        try:
            route = default_route(target["addr"])
            link = link_info(route.get("ifindex", 0))
            # 7.8 (аудит): гра на слабкому ПК почалася посеред трасування (до 18 с) — зупиняємо й його
            halt = type("Halt", (), {"is_set": lambda _s: stop.is_set() or self.paused})()
            trace = GS.trace(target["addr"], TRACE_HOPS, TRACE_TIMEOUT_MS, stop=halt)
        finally:
            with self.lock:
                self.tracing = False
        hops, reached, end_ms = route_hops(trace, target["addr"])
        with self.lock:
            if gen != self.gen or stop.is_set() or self.paused:
                return  # ціль змінилась або сторінку сховали посеред трасування — наступного разу заново
            keep = {(h["ttl"], h["addr"]) for h in hops} | {("end", target["addr"])}
            for k in [k for k in self.samples if k not in keep]:
                del self.samples[k]
            for h in hops:
                if h["addr"] and h["ms"] is not None:
                    self.samples.setdefault((h["ttl"], h["addr"]), collections.deque(maxlen=WINDOW)).append(h["ms"])
            if reached and end_ms is not None:
                self.samples.setdefault(("end", target["addr"]), collections.deque(maxlen=WINDOW)).append(end_ms)
            self.hops = [dict(ttl=h["ttl"], addr=h["addr"]) for h in hops]
            self.route, self.link = route, link
            self.traced, self.trace_done = time.time(), True


PROBE = Probe()
