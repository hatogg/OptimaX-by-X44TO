"""
OptimaX 7.8 — сервер гри й пінг до нього.

Як це працює:
• Пошук сервера — журнал подій мережі Windows (ETW, провайдер Microsoft-Windows-Kernel-Network) у реальному часі:
  кожна подія UDP/TCP «надіслано / отримано» — це PID процесу й дві адреси з портами. Рахуємо пакети процесів гри
  (сама гра, її дочірні процеси й процеси з її теки) за адресою; сервер — зовнішня адреса, з якою гра обмінюється
  найбільшою кількістю пакетів в обидва боки (перевага UDP). Поріг пакетів відсікає CDN, телеметрію й лаунчер.
• Журнал вмикається короткими вікнами: 12 с одразу після старту гри, далі 12 с раз на 3 хв (сервер міняється між
  матчами) — і щоразу зупиняється. Між вікнами подій мережі OptimaX не читає взагалі. Обробка події — лише лічильник.
• Пінг — ICMP через iphlpapi (IcmpSendEcho2 / Icmp6SendEcho2) у фоновому потоці раз на 2 с, без ping.exe.
  Сервер не відповідає на ping (VALORANT, PUBG — це нормально) — один раз трасування (TTL 1..30): пінг до останнього
  зовнішнього вузла, що відповів, з позначкою «≈» (вузол перед сервером, справжній пінг трохи більший).
  Сервер не знайдено — пінг до інтернету підписаний як «інтернет», а не видається за пінг до сервера.
• На процесорі з ≤4 потоками за замовчуванням вимкнено (правило слабких ПК): фонова робота посеред гри там помітна.
• Останній сервер кожної гри зберігається в налаштуваннях бібліотеки (адреса, порт, коли бачено, медіанний пінг).
  settings.json може записати будь-яка програма — адреси звідти лише ДАНІ: перевіряються й не стають командою.
"""
from __future__ import annotations

import collections
import ipaddress
import itertools
import ntpath
import os
import re
import socket
import statistics
import struct
import sys
import threading
import time
import uuid

import engine as E
from i18n import tr

PROVIDER = uuid.UUID("7dd42a49-5329-4832-8dfd-43d979153a88")  # Microsoft-Windows-Kernel-Network
PROVIDER_LE = PROVIDER.bytes_le
# ідентифікатор події -> (протокол, IPv6, напрям)
EVENTS = {10: ("tcp", False, "send"), 11: ("tcp", False, "recv"), 26: ("tcp", True, "send"), 27: ("tcp", True, "recv"),
          42: ("udp", False, "send"), 43: ("udp", False, "recv"), 58: ("udp", True, "send"), 59: ("udp", True, "recv")}
PAYLOAD4, PAYLOAD6 = 20, 44  # скільки байтів даних події потрібно (IPv4 / IPv6)
SESSION_PREFIX = "OptimaXNet"
WINDOW_S = 12.0         # вікно журналу мережі
EVERY_S = 180.0         # наступне вікно, коли сервер знайдено
RETRY_S = 60.0          # сервер не знайдено (гра ще в меню) — наступне вікно раніше, але так само коротке
PING_EVERY_S = 2.0
PING_TIMEOUT_MS = 1000
NO_REPLY_TRACE = 3      # стільки ping поспіль без жодної відповіді від сервера — трасування
LOST_AFTER = 5          # стільки ping поспіль без відповіді після вдалих — старе число вже не показуємо
TRACE_HOPS = 30
TRACE_TIMEOUT_MS = 700
TRACE_SILENT_STOP = 6   # стільки вузлів поспіль мовчать — далі трасувати марно
MIN_PACKETS = 100       # за 12 с: гра на сервері — це десятки пакетів на секунду; телеметрія й CDN — поодинокі
MIN_EACH = 10           # і в обидва боки: справжній обмін, а не лише відправка
SKIP_PORTS = {"tcp": frozenset((80, 443)), "udp": frozenset((53, 123, 443, 1900, 5353))}  # веб, CDN, DNS, QUIC
CGNAT = ipaddress.ip_network("100.64.0.0/10")
INET_HOST = "1.1.1.1"   # пінг до інтернету, коли сервер не знайдено (з підписом «інтернет»)
KEEP_GAMES = 40
SEEN_MAX = 4102444800   # 2100-01-01: «коли бачено» з settings.json — не далі (межа довіри)
IP_SUCCESS, IP_REQ_TIMED_OUT = 0, 11010
IP_TTL_EXPIRED = frozenset((11013, 11014))  # TTL_EXPIRED_TRANSIT, TTL_EXPIRED_REASSEM — відповів проміжний вузол


# ───────────────────────── чисті функції (тести без Windows) ─────────────────────────
def weak_cpu(threads: int = None) -> bool:
    """Правило 10: на процесорі з ≤4 потоками фонова робота посеред гри помітна — функція типово вимкнена."""
    return (threads if threads is not None else (os.cpu_count() or 1)) <= 4


def parse_payload(eid: int, data: bytes):
    """Дані події Kernel-Network -> (протокол, напрям, PID, daddr, saddr, dport, sport) або None.
    IPv4: PID u32 @0, розмір u32 @4, daddr @8, saddr @12, dport u16 @16, sport u16 @18; IPv6: daddr 16 байт @8,
    saddr @24, dport @40, sport @42. Адреси й порти — у мережевому порядку байтів."""
    kind = EVENTS.get(eid)
    if kind is None:
        return None
    proto, v6, dirn = kind
    if len(data) < (PAYLOAD6 if v6 else PAYLOAD4):
        return None
    pid, = struct.unpack_from("<I", data, 0)
    if v6:
        dport, sport = struct.unpack_from(">HH", data, 40)
        return proto, dirn, pid, bytes(data[8:24]), bytes(data[24:40]), dport, sport
    dport, sport = struct.unpack_from(">HH", data, 16)
    return proto, dirn, pid, bytes(data[8:12]), bytes(data[12:16]), dport, sport


def addr_text(raw: bytes) -> str:
    """4 чи 16 байтів адреси -> текст; IPv4 у IPv6 (::ffff:a.b.c.d) — як IPv4."""
    try:
        a = ipaddress.ip_address(bytes(raw))
    except ValueError:
        return ""
    if a.version == 6 and a.ipv4_mapped:
        return str(a.ipv4_mapped)
    return str(a)


def endpoint(addr: str, port: int) -> str:
    """Адреса з портом: 1.2.3.4:7000, [2001:db8::1]:7000."""
    return f"[{addr}]:{port}" if ":" in str(addr) else f"{addr}:{port}"


def is_public(addr: str) -> bool:
    """Зовнішня адреса: не приватна, не CGNAT (100.64/10), не loopback, не multicast, не link-local, не резерв."""
    try:
        a = ipaddress.ip_address(str(addr or "").split("%", 1)[0])
    except ValueError:
        return False
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    if a.version == 4 and a in CGNAT:
        return False
    return not (a.is_private or a.is_loopback or a.is_multicast or a.is_link_local or a.is_reserved
                or a.is_unspecified)


def remote_of(d: str, s: str, dport: int, sport: int, local: set, busiest: str = ""):
    """Яка з двох адрес події віддалена -> (адреса, порт). У різних версіях Windows поля названі за з'єднанням, а не
    за напрямком, тож «свою» адресу визначаємо: 1) адреса цього ПК; 2) приватна проти зовнішньої (ПК за роутером);
    3) busiest — адреса, що трапляється в найбільшій кількості подій (своя є в кожній); 4) інакше daddr."""
    if d in local and s not in local:
        return s, sport
    if s in local and d not in local:
        return d, dport
    pd, ps = is_public(d), is_public(s)
    if pd and not ps:
        return d, dport
    if ps and not pd:
        return s, sport
    if busiest and busiest in (d, s) and d != s:
        return (s, sport) if busiest == d else (d, dport)
    return d, dport


def flows(raw: dict, local: set) -> dict:
    """raw — {(протокол, напрям, daddr, saddr, dport, sport): пакетів} (адреси текстом) ->
    {(протокол, віддалена адреса, порт): [надіслано, отримано]}."""
    seen = collections.Counter()
    for (_p, _dir, d, s, _dp, _sp), n in raw.items():
        seen[d] += n
        if s != d:
            seen[s] += n
    busiest = seen.most_common(1)[0][0] if seen else ""
    out = {}
    for (proto, dirn, d, s, dp, sp), n in raw.items():
        addr, port = remote_of(d, s, dp, sp, local, busiest)
        f = out.setdefault((proto, addr, port), [0, 0])
        f[0 if dirn == "send" else 1] += n
    return out


def choose_server(fl: dict, min_packets: int = MIN_PACKETS, min_each: int = MIN_EACH):
    """Сервер гри з лічильників -> {proto, addr, port, packets} або None. Лише зовнішні адреси, обмін в обидва боки
    від порогу; веб/CDN/DNS-порти не беремо; UDP має перевагу (ігри шлють стан світу по UDP)."""
    best = {}
    for (proto, addr, port), (sent, recv) in fl.items():
        if port in SKIP_PORTS.get(proto, ()) or not is_public(addr):
            continue
        if sent + recv < min_packets or min(sent, recv) < min_each:
            continue
        if proto not in best or sent + recv > best[proto]["packets"]:
            best[proto] = dict(proto=proto, addr=addr, port=int(port), packets=sent + recv)
    return best.get("udp") or best.get("tcp")


def related_pids(procs, game_pid: int, game_exe: str, game_dir: str, path_of=None) -> set:
    """Процеси гри: сама гра, процеси з тим самим exe, її дочірні (і їхні дочірні) і процеси з теки гри (як
    overlay.Stream._related). procs — [(pid, ім'я exe, PID батька)]; path_of(pid) -> шлях exe."""
    exe = (game_exe or "").lower()
    out = {int(game_pid)} if game_pid else set()
    out |= {pid for pid, name, _pp in procs if exe and (name or "").lower() == exe}
    gd = (game_dir or "").lower().rstrip("\\/")
    if gd and path_of is not None:
        for pid, _name, _pp in procs:
            if pid in out or pid in (0, 4):
                continue
            path = (path_of(pid) or "").lower()
            if path and (ntpath.dirname(path) + "\\").startswith(gd + "\\"):
                out.add(pid)
    for _ in range(3):  # дочірні процеси на кілька рівнів (лаунчер -> гра -> процес рендеру)
        add = {pid for pid, _n, pp in procs if pp in out and pid not in out and pid not in (0, 4)}
        if not add:
            break
        out |= add
    return out


def pick_hop(hops: list, target: str = ""):
    """Трасування [(TTL, адреса або "", мс або None)] -> (адреса, мс) останнього зовнішнього вузла, що відповів
    (не сам сервер), або None. Приватні й CGNAT-вузли — це мережа провайдера/дому, не шлях до сервера."""
    for _ttl, addr, ms in sorted(hops, key=lambda h: h[0], reverse=True):
        if addr and addr != target and is_public(addr):
            return addr, ms
    return None


def median(vals) -> float | None:
    v = [x for x in vals if x is not None]
    return float(statistics.median(v)) if v else None


def orphan_sessions(names, alive: set, me: int) -> list:
    """Сесії «OptimaXNet{pid}_{n}», чий процес OptimaX уже не працює (аварія посеред вікна) — прибрати."""
    out = []
    for n in names:
        m = re.fullmatch(re.escape(SESSION_PREFIX) + r"(\d+)_(\d+)", n or "")
        if m and int(m.group(1)) != me and int(m.group(1)) not in alive:
            out.append(n)
    return out


def overlay_line(st: dict):
    """Рядок оверлея -> (текст, колір main | dim | warn)."""
    st = st or {}
    state = st.get("state")
    if state == "off":
        return tr("v78n.ov.off"), "dim"
    if state == "admin":
        return tr("v78n.ov.admin"), "warn"
    if state == "error":
        return tr("v78n.ov.error"), "warn"
    if state == "found":
        ms = st.get("ping")
        if ms is None:
            return tr("v78n.ov.noreply" if st.get("traced") else "v78n.ov.wait"), "dim"
        kind = "warn" if ms >= 100 else "dim"
        return tr("v78n.ov.approx" if st.get("approx") else "v78n.ov.ping", ms=f"{ms:.0f}"), kind
    if state == "none":
        if st.get("inet") is not None:
            return tr("v78n.ov.inet", ms=f"{st['inet']:.0f}"), "dim"
        return tr("v78n.ov.none"), "dim"
    return tr("v78n.ov.search"), "dim"


def clean_memory(data) -> dict:
    """Пам'ять серверів з settings.json — лише перевірені поля (межа довіри: адреса — дані, не команда)."""
    out = {}
    if not isinstance(data, dict):
        return out
    for exe, e in data.items():
        if not (isinstance(exe, str) and exe.lower().endswith(".exe") and 4 < len(exe) <= 260 and isinstance(e, dict)):
            continue
        addr, port = e.get("addr"), e.get("port")
        # 7.8 (аудит): адреса без «%зони» (is_public її відкидає, а ip_address нижче — ні: виняток валив сторінку
        # «Мережа»), порт — не bool (True — теж int)
        if not (isinstance(addr, str) and "%" not in addr and is_public(addr) and isinstance(port, int)
                and not isinstance(port, bool) and 0 < port < 65536):
            continue
        # 7.8: час — лише скінченне число в розумних межах: json читає й Infinity / NaN / 1e300, а int(inf) і
        # datetime.fromtimestamp(1e20) кидали виняток — сторінка «Мережа» не будувалася
        seen = e.get("seen")
        seen = int(seen) if isinstance(seen, (int, float)) and not isinstance(seen, bool) and 0 <= seen < SEEN_MAX \
            else 0
        c = dict(addr=str(ipaddress.ip_address(addr)), port=port, proto="tcp" if e.get("proto") == "tcp" else "udp",
                 seen=seen)
        if isinstance(e.get("ping"), (int, float)) and 0 <= e["ping"] < 10000:
            c["ping"] = round(float(e["ping"]), 1)
        hop = e.get("hop")
        if isinstance(hop, str) and "%" not in hop and is_public(hop):
            c["hop"] = str(ipaddress.ip_address(hop))
        c["approx"] = bool(e.get("approx")) and "hop" in c
        out[exe.lower()] = c
    return out


def remember(mem: dict, exe: str, server: dict, now: float = None, keep: int = KEEP_GAMES) -> dict:
    """Записати сервер гри в пам'ять (новий словник); найстаріші понад keep ігор прибираються."""
    mem = dict(clean_memory(mem))
    old = mem.get(exe) or {}
    same = old.get("addr") == server["addr"] and old.get("port") == server["port"]
    e = dict(addr=server["addr"], port=int(server["port"]), proto=server.get("proto", "udp"),
             seen=int(now or time.time()))
    for k in ("ping", "hop", "approx"):
        if server.get(k) is not None:
            e[k] = server[k]
        elif same and old.get(k) is not None:
            e[k] = old[k]
    mem[exe] = e
    if len(mem) > keep:
        for k in sorted(mem, key=lambda x: mem[x].get("seen", 0))[:len(mem) - keep]:
            del mem[k]
    return clean_memory(mem)


def parse_reply4(buf: bytes):
    """ICMP_ECHO_REPLY: Address u32 @0 (мережевий порядок), Status u32 @4, RoundTripTime u32 @8 ->
    (статус, адреса, мс)."""
    addr, status, rtt = struct.unpack_from("<III", buf, 0)
    return status, (socket.inet_ntoa(addr.to_bytes(4, "little")) if addr else ""), rtt


def parse_reply6(buf: bytes):
    """ICMPV6_ECHO_REPLY: IPV6_ADDRESS_EX (упаковано: порт u16, flowinfo u32, адреса 16 байт @6, scope u32) — 26 байтів,
    далі Status u32 @28 і RoundTripTime u32 @32 -> (статус, адреса, мс)."""
    raw = bytes(buf[6:22])
    status, rtt = struct.unpack_from("<II", buf, 28)
    return status, (addr_text(raw) if any(raw) else ""), rtt


def ping_stats(times: list) -> dict:
    """[мс або None] -> {ms: медіана, ok, sent, loss %}."""
    ok = [t for t in times if t is not None]
    n = len(times)
    return dict(ms=median(ok), ok=len(ok), sent=n, loss=round(100 * (n - len(ok)) / max(1, n)))


# ───────────────────────── Windows: процеси й локальні адреси ─────────────────────────
def processes_tree() -> list:
    """[(pid, ім'я exe, PID батька)] — знімок процесів (як E.processes, плюс батько для дочірніх процесів гри)."""
    if not E.IS_WIN:
        return [(pid, name, 0) for pid, name in E.processes()]
    import ctypes
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(E.PROCESSENTRY32W)]
    k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(E.PROCESSENTRY32W)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return []
    e = E.PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    res = []
    try:
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok and len(res) < E.MAX_PROCS:
            res.append((int(e.th32ProcessID), e.szExeFile, int(e.th32ParentProcessID)))
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return res


def local_addresses() -> set:
    """Адреси цього ПК: усі адреси імені комп'ютера плюс адреса, з якої Windows вийшла б в інтернет (UDP connect не
    надсилає жодного пакета — лише вибирає маршрут)."""
    out = set()
    try:
        for fam, _t, _p, _c, sa in socket.getaddrinfo(socket.gethostname(), None):
            if fam in (socket.AF_INET, socket.AF_INET6):
                out.add(addr_text(ipaddress.ip_address(sa[0].split("%", 1)[0]).packed))
    except (OSError, ValueError):
        pass  # ім'я ПК не розв'язується — лишаються адреса маршруту нижче й евристика remote_of
    for fam, dst in ((socket.AF_INET, "192.0.2.1"), (socket.AF_INET6, "2001:db8::1")):  # документаційні адреси
        try:
            with socket.socket(fam, socket.SOCK_DGRAM) as s:
                s.connect((dst, 9))
                out.add(addr_text(ipaddress.ip_address(s.getsockname()[0].split("%", 1)[0]).packed))
        except (OSError, ValueError):
            pass  # немає маршруту (часто IPv6) — немає й своєї адреси цього типу
    out.discard("")
    return out


# ───────────────────────── Windows: ETW ─────────────────────────
ERROR_MORE_DATA = 234


def _api():
    """ETW-структури з latencytest (той самий ctypes-опис) + EnableTraceEx2 і QueryAllTracesW."""
    import ctypes
    import latencytest as LT
    ct, adv, props, LOGFILE, CALLBACK = LT._etw_api()
    adv.EnableTraceEx2.argtypes = [ctypes.c_uint64, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ubyte,
                                   ctypes.c_uint64, ctypes.c_uint64, ctypes.c_ulong, ctypes.c_void_p]
    adv.EnableTraceEx2.restype = ctypes.c_ulong
    adv.QueryAllTracesW.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)]
    adv.QueryAllTracesW.restype = ctypes.c_ulong
    return ct, adv, props, LOGFILE, CALLBACK, LT


def _user_props(props):
    """Звичайна сесія реального часу (не системна, як у latencytest): провайдер Kernel-Network вмикається в неї
    через EnableTraceEx2. Малі буфери — подій мережі гри небагато, а пам'ять на час вікна береться в ядрі."""
    pr = props()
    pr.p.Wnode.Guid.Data1 = pr.p.Wnode.Guid.Data2 = pr.p.Wnode.Guid.Data3 = 0
    for i in range(8):
        pr.p.Wnode.Guid.Data4[i] = 0
    pr.p.LogFileMode = 0x00000100  # EVENT_TRACE_REAL_TIME_MODE
    pr.p.BufferSize = 64
    pr.p.MinimumBuffers = 4
    pr.p.MaximumBuffers = 16
    return pr


def session_names() -> list:
    """Імена всіх сесій ETW (QueryAllTracesW)."""
    if not E.IS_WIN:
        return []
    import ctypes
    _ct, adv, props, _L, _C, _LT = _api()
    ETP = type(props().p)

    class BIG(ctypes.Structure):
        _fields_ = [("p", ETP), ("name", ctypes.c_wchar * 1024), ("file", ctypes.c_wchar * 1024)]
    n = 128
    arr = (BIG * n)()
    ptrs = (ctypes.c_void_p * n)()
    for i in range(n):
        arr[i].p.Wnode.BufferSize = ctypes.sizeof(BIG)
        arr[i].p.LoggerNameOffset = BIG.name.offset
        arr[i].p.LogFileNameOffset = BIG.file.offset
        ptrs[i] = ctypes.addressof(arr[i])
    cnt = ctypes.c_ulong(0)
    rc = adv.QueryAllTracesW(ptrs, n, ctypes.byref(cnt))
    if rc not in (0, ERROR_MORE_DATA):
        return []
    return [arr[i].name for i in range(min(cnt.value, n))]


def cleanup_orphans(log=None) -> int:
    """Зупинити сесії «OptimaXNet*», які лишив процес OptimaX, що аварійно завершився. -> скільки зупинено."""
    if not E.IS_WIN or not E.is_admin():
        return 0
    try:
        me_exe = os.path.basename(sys.executable).lower()
        alive = {pid for pid, name in E.processes() if (name or "").lower() == me_exe}
        names = orphan_sessions(session_names(), alive, os.getpid())
        if not names:
            return 0
        import ctypes
        _ct, adv, props, _L, _C, _LT = _api()
        done = sum(1 for nm in names if adv.ControlTraceW(0, nm, ctypes.byref(_user_props(props)), 1) == 0)
        if log and done:
            log(tr("v78n.orphans", n=done))
        return done
    except Exception as e:  # noqa: BLE001 — прибирання не має зупиняти OptimaX, але й не мовчить
        if log:
            log(tr("e.err", err=f"gameserver: {type(e).__name__}: {e}"))
        return 0


def cleanup_orphans_async(log=None) -> None:
    if E.IS_WIN:
        threading.Thread(target=cleanup_orphans, args=(log,), name="OptimaX net orphans", daemon=True).start()


_NEED = {eid: PAYLOAD6 if v6 else PAYLOAD4 for eid, (_p, v6, _d) in EVENTS.items()}
_U64 = struct.Struct("<Q").unpack_from
_U32 = struct.Struct("<I").unpack_from


def count_record(rec: bytes, read, raw: dict, pids=None, pid_at=None) -> bool:
    """Обробка однієї події ETW — дешево: заголовок EVENT_RECORD (x64: провайдер @24, Id @40, UserDataLength @86,
    UserData @96), фільтр за провайдером/подією/PID і лічильник; адреси розбираються вже після вікна (decode_raw).
    read(адреса, n) -> bytes; pid_at(адреса) -> PID з даних події без копіювання (None — через read).
    -> True, якщо подію пораховано.
    7.8: колбек отримує ВСІ події мережі системи (завантаження в Steam — тисячі на секунду), а гра — лише частина:
    чужий процес відсіюється до будь-якої копії даних (без зрізів заголовка й без read)."""
    if not rec.startswith(PROVIDER_LE, 24):
        return False
    eid = rec[40] | (rec[41] << 8)
    need = _NEED.get(eid)
    if need is None or (rec[86] | (rec[87] << 8)) < need:
        return False
    uptr = _U64(rec, 96)[0]
    if not uptr:
        return False
    if pids is not None:
        pid = pid_at(uptr) if pid_at is not None else _U32(read(uptr, 4), 0)[0]
        if pid not in pids:
            return False
    raw[(eid, read(uptr + 8, need - 8))] += 1
    return True


class Capture:
    """Одне вікно журналу мережі: start() -> через WINDOW_S finish() -> сирі лічильники. Своє ім'я сесії на кожен
    запуск (OptimaXNet{pid}_{n}) — закриття старої сесії не зачепить нової."""

    _n = itertools.count(1)

    def __init__(self, pids: set = None):
        self.pids = set(pids) if pids is not None else None  # порожня множина — нічого, а не «усі процеси»
        self.raw = collections.Counter()  # (event id, адреси й порти байтами) -> пакетів
        self.events = self.bad = 0
        self.error = ""
        self.name = f"{SESSION_PREFIX}{os.getpid()}_{next(Capture._n)}"
        self.started = 0.0
        self._api = None
        self._handle = None
        self._trace = None
        self._worker = None
        self._cb = None

    def start(self) -> bool:
        if not E.is_admin():
            self.error = "admin"
            return False
        import ctypes
        ct, adv, props, LOGFILE, CALLBACK, LT = _api()
        self._api = (ct, adv, props)
        raw, pids, string_at = self.raw, self.pids, ct.string_at
        u32_at = ctypes.c_uint32.from_address

        def pid_at(addr):
            return u32_at(addr).value

        def on_event(ptr):
            try:
                if count_record(string_at(ptr, 104), string_at, raw, pids, pid_at):
                    self.events += 1
            except Exception:  # noqa: BLE001 — одна дивна подія не зупиняє вікно, але й не зникає безслідно
                self.bad += 1

        self._cb = CALLBACK(on_event)
        handle = ctypes.c_uint64()
        rc = adv.StartTraceW(ctypes.byref(handle), self.name, ctypes.byref(_user_props(props)))
        if rc == LT.ERROR_ALREADY_EXISTS:
            adv.ControlTraceW(0, self.name, ctypes.byref(_user_props(props)), 1)
            rc = adv.StartTraceW(ctypes.byref(handle), self.name, ctypes.byref(_user_props(props)))
        if rc:
            self.error = {LT.ERROR_ACCESS_DENIED: "admin", LT.ERROR_NO_SYSTEM_RESOURCES: "busy",
                          LT.ERROR_ALREADY_EXISTS: "busy"}.get(rc, f"etw:{rc}")
            return False
        self._handle = handle.value
        try:
            return self._open(ctypes, adv, LOGFILE)
        except BaseException:
            # 7.8: сесію вже створено — виняток тут не має лишити її (з провайдером мережі) працювати до перезапуску
            self.finish()
            raise

    def _open(self, ctypes, adv, LOGFILE) -> bool:
        prov = ctypes.create_string_buffer(PROVIDER_LE, 16)
        # рівень 4 (Information): події send/recv; ключові слова — усі (MatchAny 0), зайве відсіює on_event
        rc = adv.EnableTraceEx2(self._handle, prov, 1, 4, 0, 0, 0, None)  # EVENT_CONTROL_CODE_ENABLE_PROVIDER
        if rc:
            self.error = f"enable:{rc}"
            self._stop_session()
            return False
        lf = LOGFILE()
        lf.LoggerName = self.name
        lf.ProcessTraceMode = 0x00000100 | 0x10000000  # REAL_TIME | EVENT_RECORD
        lf.EventRecordCallback = self._cb
        th = adv.OpenTraceW(ctypes.byref(lf))
        if th == 0xFFFFFFFFFFFFFFFF:
            self.error = f"open:{ctypes.get_last_error()}"
            self._stop_session()
            return False
        self._trace = th
        arr = ctypes.c_uint64(th)
        self._arr = arr
        # 7.8: потік тримає посилання на колбек, поки ProcessTrace не повернеться: finish() чекає його лише 5 с, і
        # Capture (а з ним колбек) збирач сміття міг звільнити, поки ETW ще викликає колбек, — збій процесу
        self._worker = threading.Thread(target=_process_trace, args=(adv, arr, self._cb), name="OptimaX net ETW",
                                        daemon=True)
        self._worker.start()
        self.started = time.time()
        return True

    def _stop_session(self) -> None:
        if self._handle is None:
            return
        import ctypes
        _ct, adv, props = self._api
        adv.ControlTraceW(self._handle, None, ctypes.byref(_user_props(props)), 1)  # EVENT_TRACE_CONTROL_STOP
        self._handle = None

    def finish(self) -> dict:
        """Зупинити сесію й повернути {(протокол, напрям, daddr, saddr, dport, sport): пакетів} (адреси текстом)."""
        try:
            self._stop_session()
            if self._worker is not None:
                self._worker.join(5)
            if self._trace is not None:
                self._api[1].CloseTrace(self._trace)
                self._trace = None
        except Exception as e:  # noqa: BLE001
            self.error = self.error or f"{type(e).__name__}: {e}"
        return decode_raw(self.raw)


def _process_trace(adv, arr, cb) -> None:
    """Потік ProcessTrace; cb — лише щоб колбек жив, доки ETW може його викликати."""
    import ctypes
    adv.ProcessTrace(ctypes.byref(arr), 1, None, None)
    del cb


def decode_raw(raw: dict) -> dict:
    """Сирі лічильники вікна {(event id, дані події з 8-го байта: адреси й порти): n} -> {(протокол, напрям, daddr,
    saddr, dport, sport): n} з текстовими адресами (для flows). Розбір — той самий parse_payload."""
    out = collections.Counter()
    for (eid, tail), n in raw.items():
        p = parse_payload(eid, bytes(8) + bytes(tail))
        if p is not None:
            out[(p[0], p[1], addr_text(p[3]), addr_text(p[4]), p[5], p[6])] += n
    return out


# ───────────────────────── Windows: ICMP ─────────────────────────
_ICMP = {}


def _icmp():
    if "dll" not in _ICMP:
        import ctypes
        ip = ctypes.WinDLL("iphlpapi", use_last_error=True)
        vp, ul = ctypes.c_void_p, ctypes.c_ulong
        ip.IcmpCreateFile.restype = vp
        ip.Icmp6CreateFile.restype = vp
        ip.IcmpCloseHandle.argtypes = [vp]
        ip.IcmpSendEcho2.argtypes = [vp, vp, vp, vp, ctypes.c_uint32, vp, ctypes.c_ushort, vp, vp, ul, ul]
        ip.IcmpSendEcho2.restype = ul
        ip.Icmp6SendEcho2.argtypes = [vp, vp, vp, vp, vp, vp, vp, ctypes.c_ushort, vp, vp, ul, ul]
        ip.Icmp6SendEcho2.restype = ul

        class OPT(ctypes.Structure):  # IP_OPTION_INFORMATION
            _fields_ = [("Ttl", ctypes.c_ubyte), ("Tos", ctypes.c_ubyte), ("Flags", ctypes.c_ubyte),
                        ("OptionsSize", ctypes.c_ubyte), ("OptionsData", ctypes.c_void_p)]
        _ICMP.update(dll=ip, OPT=OPT)
    return _ICMP


def echo(addr: str, ttl: int = 128, timeout_ms: int = PING_TIMEOUT_MS):
    """Один ICMP echo -> (статус IP_*, хто відповів, мс). Статус 0 — відповів сам адресат; 11013 — проміжний вузол
    (TTL вичерпано). Без Windows — None."""
    if not E.IS_WIN:
        return None
    import ctypes
    a = ipaddress.ip_address(addr)
    api = _icmp()
    ip, OPT = api["dll"], api["OPT"]
    v6 = a.version == 6
    h = ip.Icmp6CreateFile() if v6 else ip.IcmpCreateFile()
    if not h or h == ctypes.c_void_p(-1).value:
        return None
    try:
        data = ctypes.create_string_buffer(b"OptimaX-ping" + bytes(20), 32)
        opt = OPT(Ttl=max(1, min(255, int(ttl))))
        buf = ctypes.create_string_buffer(512)
        if v6:
            src = ctypes.create_string_buffer(struct.pack("<HHI16sI", 23, 0, 0, bytes(16), 0), 28)  # AF_INET6 = 23
            dst = ctypes.create_string_buffer(struct.pack("<HHI16sI", 23, 0, 0, a.packed, 0), 28)
            n = ip.Icmp6SendEcho2(h, None, None, None, src, dst, data, 32, ctypes.byref(opt), buf, 512, timeout_ms)
            st, who, rtt = parse_reply6(buf.raw)
        else:
            n = ip.IcmpSendEcho2(h, None, None, None, int.from_bytes(a.packed, "little"), data, 32, ctypes.byref(opt),
                                 buf, 512, timeout_ms)
            st, who, rtt = parse_reply4(buf.raw)
        if n == 0 and not who:  # ні відповіді, ні вузла: причина — у коді помилки
            return ctypes.get_last_error() or IP_REQ_TIMED_OUT, "", None
        return st, who, rtt
    finally:
        ip.IcmpCloseHandle(h)


def ping_once(addr: str, timeout_ms: int = PING_TIMEOUT_MS):
    """Пінг у мс (відповів сам адресат) або None."""
    r = echo(addr, 128, timeout_ms)
    return float(r[2]) if r and r[0] == IP_SUCCESS else None


def trace(addr: str, hops: int = TRACE_HOPS, timeout_ms: int = TRACE_TIMEOUT_MS, stop=None) -> list:
    """Трасування ICMP-ом: [(TTL, хто відповів або "", мс або None)] до сервера (чи поки вузли мовчать)."""
    out, silent = [], 0
    for ttl in range(1, hops + 1):
        if stop is not None and stop.is_set():
            break
        r = echo(addr, ttl, timeout_ms)
        if r is None:
            break
        st, who, rtt = r
        if st == IP_SUCCESS or st in IP_TTL_EXPIRED:
            out.append((ttl, who, float(rtt)))
            silent = 0
            if st == IP_SUCCESS:
                break
        else:
            out.append((ttl, "", None))
            silent += 1
            if silent >= TRACE_SILENT_STOP and any(h[1] for h in out):
                break
    return out


def check(entry: dict, count: int = 5, log=None) -> dict:
    """Кнопка «Перевірити» на сторінці «Мережа»: count ping до збереженого сервера (працює й до запуску гри).
    Сервер мовчить, а з трасування відомий вузол перед ним — пінг до вузла з позначкою «≈»."""
    e = clean_memory({"x.exe": entry}).get("x.exe")
    if not e:
        return dict(error="addr")
    if not E.IS_WIN:
        ms = DEMO_PING.get(e["addr"], 37.0)
        return dict(ping_stats([ms, ms + 2, ms - 1, ms + 1, ms]), addr=e["addr"], approx=False)
    times = []
    for i in range(count):
        times.append(ping_once(e["addr"]))
        if i < count - 1:
            time.sleep(0.2)
    res = dict(ping_stats(times), addr=e["addr"], approx=False)
    if res["ok"] == 0 and e.get("hop"):
        hop_times = []
        for i in range(count):
            hop_times.append(ping_once(e["hop"]))
            if i < count - 1:
                time.sleep(0.2)
        hr = ping_stats(hop_times)
        if hr["ok"]:
            res = dict(hr, addr=e["hop"], approx=True)
    if log:
        log(tr("v78n.check_log", addr=e["addr"], ms="—" if res["ms"] is None else f"{res['ms']:.0f}",
               ok=res["ok"], n=res["sent"]))
    return res


# ───────────────────────── пам'ять по грі ─────────────────────────
def memory() -> dict:
    import library as LB
    mem = clean_memory(LB.setting("servers") or {})
    if not mem and not E.IS_WIN:
        return dict(DEMO_MEMORY)
    return mem


def save_server(exe: str, server: dict) -> None:
    import features as F
    import library as LB
    with F.CFG.lock:  # 7.8 (аудит): прочитати — змінити — записати під замком (інтерфейс пише ту саму бібліотеку)
        LB.set_setting("servers", remember(LB.setting("servers") or {}, exe, server))


def enabled() -> bool:
    """Увімкнено явно — як вибрали; інакше типово: так, крім слабких процесорів (≤4 потоки)."""
    import library as LB
    v = LB.setting("srv_watch")
    return v if isinstance(v, bool) else not weak_cpu()


def set_enabled(on: bool) -> None:
    import library as LB
    LB.set_setting("srv_watch", bool(on))
    if not on:
        WATCH.stop()


DEMO_PING = {"185.40.64.65": 34.0}
DEMO_MEMORY = {"valorant-win64-shipping.exe": dict(addr="185.40.64.65", port=7120, proto="udp",
                                                   seen=int(time.time()) - 3600, ping=34.0, approx=False)}


# ───────────────────────── фоновий спостерігач гри ─────────────────────────
class Watcher:
    """Одна гра за раз. ensure(exe, pid) — дешевий виклик щотакту (оверлей) чи на старті гри (бібліотека); свій
    потік сам завершується, коли гра закрилася або функцію вимкнули."""

    RESTART_S = 10.0  # потік для тієї самої гри завершився (немає прав, гра закрилася) — не перезапускати щотакту

    def __init__(self):
        self.lock = threading.Lock()
        self.thread = None
        self.stop_evt = threading.Event()
        self.exe = ""
        self.pid = 0
        self.st = {}
        self.ended = 0.0
        self._orphans_done = False

    def ensure(self, exe: str, pid: int = 0, prefer: bool = False) -> None:
        """prefer — гра на передньому плані (оверлей): вона важливіша за гру з бібліотеки, що працює у фоні."""
        exe = (exe or "").lower()
        if not exe:
            return
        with self.lock:
            if not enabled():
                if self.thread is not None:
                    self.stop_evt.set()
                self.exe, self.st = exe, dict(state="off", exe=exe)
                return
            alive = self.thread is not None and self.thread.is_alive()
            if alive and self.exe == exe:
                if pid and not self.pid:
                    self.pid = int(pid)
                return
            if alive and not prefer:
                return
            if not alive and self.exe == exe and time.time() - self.ended < self.RESTART_S:
                return
            if not E.IS_WIN:
                self.exe, self.st = exe, dict(state="found", exe=exe, ping=34.0, approx=False, addr="185.40.64.65",
                                              port=7120)
                return
            self.stop_evt.set()  # попередня гра (якщо була): її потік збереже сервер і завершиться сам
            self.exe, self.pid = exe, int(pid or 0)
            self.st = dict(state="search", exe=exe)
            self.stop_evt = threading.Event()
            self.thread = threading.Thread(target=self._run, args=(exe, self.stop_evt), name="OptimaX game server",
                                           daemon=True)
            self.thread.start()

    def stop(self) -> None:
        with self.lock:
            self.stop_evt.set()

    def shutdown(self, wait: float = 3.0) -> None:
        """7.8: закриття OptimaX — зупинити й дочекатися потоку: сесія ETW переживає процес, що її створив, і без
        цього провайдер мережі писав би в неї до наступного запуску OptimaX (cleanup_orphans)."""
        self.stop()
        th = self.thread
        if th is not None and th.is_alive():
            th.join(wait)

    def status(self, exe: str = "") -> dict:
        with self.lock:
            if exe and exe.lower() != self.exe:
                return dict(state="off") if not enabled() else {}
            return dict(self.st)

    def _set(self, exe: str, **kw) -> None:
        with self.lock:
            if self.exe == exe:  # потік старої гри не перезаписує стан нової
                self.st.update(kw)

    def _game_pid(self, exe: str) -> int:
        with self.lock:
            pid = self.pid if self.exe == exe else 0
        if pid and os.path.basename(E.process_path(pid) or "").lower() == exe:
            return pid
        pid = next((p for p, n, _pp in processes_tree() if (n or "").lower() == exe), 0)
        with self.lock:
            if self.exe == exe:
                self.pid = pid
        return pid

    def _run(self, exe: str, stop: threading.Event) -> None:
        try:
            self._loop(exe, stop)
        except Exception as e:  # noqa: BLE001 — чесно: збій видно в оверлеї й журналі, а не мовчазне «—»
            self._set(exe, state="error", error=f"{type(e).__name__}: {e}"[:120])
            from ui_kit import LOG
            LOG.write(tr("e.err", err=f"gameserver: {type(e).__name__}: {e}"))
        finally:
            with self.lock:
                if self.exe == exe:
                    self.ended = time.time()

    def _loop(self, exe: str, stop: threading.Event) -> None:
        if not E.is_admin():
            self._set(exe, state="admin")
            return
        if not self._orphans_done:
            self._orphans_done = True
            cleanup_orphans()
        local = local_addresses()
        next_window, cap = time.time(), None
        server, target, approx, traced, none = None, None, False, False, False
        pings, misses = collections.deque(maxlen=15), 0
        next_ping, next_save = 0.0, time.time() + 60
        try:  # 7.8: сесію журналу зупиняємо за будь-якого виходу — і після винятку посеред вікна
            while not stop.is_set():
                now = time.time()
                gpid = self._game_pid(exe)
                if not gpid:
                    break  # гра закрилася
                if cap is None and now >= next_window:
                    path = E.process_path(gpid) or ""
                    pids = related_pids(processes_tree(), gpid, exe, ntpath.dirname(path).lower(), E.process_path)
                    cap = Capture(pids)
                    if not cap.start():
                        self._set(exe, state="admin" if cap.error == "admin" else "error", error=cap.error)
                        if cap.error == "admin":
                            return
                        cap, next_window = None, now + RETRY_S
                elif cap is not None and now - cap.started >= WINDOW_S:
                    found = choose_server(flows(cap.finish(), local))
                    cap = None
                    next_window = now + (EVERY_S if found else RETRY_S)
                    if found and (not server or (found["addr"], found["port"]) != (server["addr"], server["port"])):
                        # новий матч — новий сервер: пінг і трасування з нуля
                        server, target, approx, traced, none, misses = found, found["addr"], False, False, False, 0
                        pings.clear()
                        self._set(exe, state="found", addr=found["addr"], port=found["port"], proto=found["proto"],
                                  ping=None, approx=False, traced=False, inet=None)
                        save_server(exe, dict(found))
                    elif not found and not server:
                        none = True
                        self._set(exe, state="none")
                if now >= next_ping:
                    next_ping = now + PING_EVERY_S
                    if target:
                        ms = ping_once(target)
                        if ms is not None:
                            pings.append(ms)
                        misses = 0 if ms is not None else misses + 1
                        if not pings and misses >= NO_REPLY_TRACE and not traced and cap is None:
                            traced = True
                            hop = pick_hop(trace(server["addr"], stop=stop), server["addr"])
                            if hop:
                                target, approx = hop[0], True
                                server = dict(server, hop=hop[0], approx=True)
                                save_server(exe, server)
                        # 7.9 (аудит): сервер замовк (матч скінчився, зник інтернет) — не старий пінг, ніби все гаразд
                        self._set(exe, ping=None if misses >= LOST_AFTER else median(list(pings)[-5:]), approx=approx,
                                  traced=traced)
                    elif none:
                        self._set(exe, inet=ping_once(INET_HOST))
                if server and pings and now >= next_save:
                    # 7.8 (аудит): settings.json із fsync посеред гри — раз на 5 хв (раніше щохвилини); фінальний
                    # пінг однаково записується, коли гра закривається
                    next_save = now + 300
                    save_server(exe, dict(server, ping=round(median(pings), 1)))
                stop.wait(0.25 if cap is not None else 0.5)
        finally:
            if cap is not None:
                cap.finish()
        if server and pings:
            save_server(exe, dict(server, ping=round(median(pings), 1)))
        self._set(exe, state="off" if stop.is_set() else "search")


WATCH = Watcher()
