"""
OptimaX 7.5 — «Готовність до античитів»: чи пустить FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat і BattlEye
гру на цьому ПК. Лише читання: Secure Boot, TPM 2.0, VBS / HVCI, IOMMU, віртуалізація, тестовий режим підпису
драйверів, налагодження ядра, апаратний захист стека в режимі ядра, версія Windows.

Вимоги кожного античита — лише з офіційних сторінок (ANTICHEATS: посилання й дата перевірки). Вигаданих вимог
немає: де розробник пише «може попросити залежно від системи», це «може знадобитися», а не «обов'язково».
Увімкнути Secure Boot, TPM, IOMMU чи віртуалізацію можна лише в BIOS — OptimaX каже, що й де, але сама в BIOS нічого
не пише. Конфлікт із власними змінами OptimaX (вимкнений VBS) показуємо окремо: його повертає «Резервні копії».
"""
from __future__ import annotations

import re
import time

import engine as E
from i18n import tr

CHECKED = "2026-12-04"  # коли вимоги звірено з джерелами — оновлювати разом із ANTICHEATS
WIN11_BUILD = 22000
OK, INFO, WARN, BAD, UNKNOWN = "ok", "info", "warn", "bad", "unknown"
ORDER = {BAD: 0, WARN: 1, UNKNOWN: 2, INFO: 3, OK: 4}
# ознаки системи в порядку показу
FEATURES = ("win11", "tpm", "secureboot", "vbs", "hvci", "iommu", "virt", "testsign", "debug", "kss")
# need: on — має бути ввімкнено; maybe — може знадобитися (розробник просить не всіх); off — має бути вимкнено;
# blocks — якщо ввімкнено, драйвер античиту може не завантажитися (сумісність, а не вимога)
ANTICHEATS = (
    dict(id="faceit", name="FACEIT Anti-Cheat", games="Counter-Strike 2 (FACEIT)", services=("FACEIT",),
         need={"win11": "on", "tpm": "on", "secureboot": "on", "vbs": "maybe", "iommu": "maybe", "virt": "maybe"},
         src=("https://support.faceit.com/hc/en-us/articles/23117375791772",
              "https://support.faceit.com/hc/en-us/articles/23117181142556",
              "https://support.faceit.com/hc/en-us/articles/22851956652956")),
    # Riot: на Windows 11 VALORANT вимагає TPM 2.0 і Secure Boot (VAN 9001 / 9003), League of Legends — TPM 2.0
    # (Secure Boot для League Riot не вимагає). HVCI та IOMMU Vanguard «може попросити залежно від системи»
    dict(id="vanguard", name="Riot Vanguard · VALORANT", games="VALORANT", services=("vgk", "vgc"),
         need={"tpm": "on", "secureboot": "on", "hvci": "maybe", "iommu": "maybe"}, win11_only=("tpm", "secureboot"),
         src=("https://support-valorant.riotgames.com/hc/articles/10088435639571",
              "https://support.riotgames.com/riot/performance/vanguard-security-requirements")),
    dict(id="vanguard_lol", name="Riot Vanguard · League of Legends", games="League of Legends",
         services=("vgk", "vgc"),
         need={"tpm": "on", "secureboot": "maybe", "hvci": "maybe", "iommu": "maybe"},
         win11_only=("tpm", "secureboot"),
         src=("https://support.riotgames.com/riot/client/enable-tpm-20",
              "https://support.riotgames.com/riot/performance/vanguard-security-requirements")),
    dict(id="ricochet", name="RICOCHET", games="Call of Duty: Black Ops 7", services=(),
         need={"tpm": "on", "secureboot": "on"},
         src=("https://www.callofduty.com/blog/2025/09/call-of-duty-black-ops-7-beta-ricochet-anti-cheat-update",)),
    # служба EAAntiCheatService стоїть і з іншими іграми EA (FC тощо), яким Secure Boot не потрібен — за нею
    # «встановлено» не ставимо: вимога — саме Battlefield 6
    dict(id="javelin", name="EA Javelin · Battlefield 6", games="Battlefield 6", services=(),
         need={"secureboot": "on"},
         src=("https://www.ea.com/games/battlefield/battlefield-6/news/secure-boot-information",)),
    dict(id="eac", name="Easy Anti-Cheat", games="Fortnite, Apex Legends, Rust…",
         services=("EasyAntiCheat", "EasyAntiCheat_EOS"), need={"testsign": "off", "kss": "blocks"},
         src=("https://support.facepunchstudios.com/hc/en-us/articles/214240705",
              "https://www.epicgames.com/help/epic-games-store-c-32735058/error-messages-c-37477814/"
              "eac-driver-error-1275-driver-load-error-in-windows-11-a26732376")),
    dict(id="battleye", name="BattlEye", games="PUBG, Rainbow Six Siege, DayZ…", services=("BEService",),
         need={"testsign": "off", "debug": "off", "kss": "blocks"},
         src=("https://battleye.com/support/faq",
              "https://www.epicgames.com/help/technical-support-c-36624475/c-Trending_0/"
              "failed-to-initialize-battleye-service-windows-test-signing-mode-not-supported-battleye-windows-a17144167")),
)
BY_ID = {a["id"]: a for a in ANTICHEATS}
# що можна змінити лише в BIOS / UEFI (OptimaX тільки підказує)
BIOS = {"tpm", "secureboot", "iommu", "virt"}
# що вмикається в Windows: «Безпека Windows» → «Безпека пристрою» → «Ізоляція ядра»
CORE_ISOLATION = {"vbs", "hvci", "kss"}
SETTINGS_URI = "ms-settings:windowsdefender"
VBS_TWEAK = "disable_vbs"  # власна зміна OptimaX, що вимикає VBS / HVCI

FACTS_PS = r"""
$r=@{}
function T([scriptblock]$b){ try { & $b } catch { $null } }
$r.build = T { [int][Environment]::OSVersion.Version.Build }
$r.sb = T { [bool](Confirm-SecureBootUEFI -ErrorAction Stop) }
$r.sbreg = T { [int](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' -Name UEFISecureBootEnabled -ErrorAction Stop).UEFISecureBootEnabled }
$r.fw = T { [string]$env:firmware_type }
$r.tpm = T { $t=Get-CimInstance -Namespace root/cimv2/security/microsofttpm -ClassName Win32_Tpm -ErrorAction Stop
  if($t){ @{spec=[string]$t.SpecVersion; en=[bool]$t.IsEnabled_InitialValue; act=[bool]$t.IsActivated_InitialValue} }
  else { @{spec=''} } }
$r.dg = T { $d=Get-CimInstance -Namespace root/Microsoft/Windows/DeviceGuard -ClassName Win32_DeviceGuard -ErrorAction Stop
  @{vbs=[int]$d.VirtualizationBasedSecurityStatus; run=@($d.SecurityServicesRunning | ForEach-Object {[int]$_});
    avail=@($d.AvailableSecurityProperties | ForEach-Object {[int]$_})} }
$r.hv = T { [bool](Get-CimInstance Win32_ComputerSystem -ErrorAction Stop).HypervisorPresent }
$r.vt = T { [bool]@(Get-CimInstance Win32_Processor -ErrorAction Stop | ForEach-Object { $_.VirtualizationFirmwareEnabled })[0] }
$r.opts = T { [string](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control' -Name SystemStartOptions -ErrorAction Stop).SystemStartOptions }
$r.kss = T { [int](Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\KernelShadowStacks' -Name Enabled -ErrorAction Stop).Enabled }
$r | ConvertTo-Json -Depth 4 -Compress
"""

# демо-ПК поза Windows: ігровий — усе гаразд, крім IOMMU; старий — Windows 10 без Secure Boot; ноутбук — тестовий режим
DEMO_FACTS = {
    "gaming": dict(build=26200, sb=True, tpm=dict(spec="2.0, 0, 1.59", en=True, act=True),
                   dg=dict(vbs=2, run=[2], avail=[1, 2, 5, 7]), hv=True, vt=True, opts=" NOEXECUTE=OPTIN", kss=0),
    "old": dict(build=19045, sb=None, fw="Legacy", tpm=dict(spec="1.2, 2, 3", en=True, act=True),
                dg=dict(vbs=0, run=[], avail=[1, 5]), hv=False, vt=False, opts=" NOEXECUTE=OPTIN", kss=None),
    "laptop": dict(build=26100, sb=True, tpm=dict(spec="2.0, 0, 1.38", en=True, act=True),
                   dg=dict(vbs=2, run=[2], avail=[1, 2, 3, 5, 7]), hv=True, vt=True,
                   opts=" TESTSIGNING NOEXECUTE=OPTIN", kss=1),
}


# ───────────────────────── факти (лише читання) ─────────────────────────
def collect() -> dict:
    if not E.IS_WIN:
        raw = dict(DEMO_FACTS.get(E.DEMO) or DEMO_FACTS["gaming"])
    else:
        raw = E.ps_json(FACTS_PS, 60)
    return features(raw if isinstance(raw, dict) else {})


def _tpm2(t) -> bool | None:
    """TPM 2.0, увімкнений і активований. Немає класу Win32_Tpm (немає модуля чи прав) — False; не прочитали — None."""
    if t is None:
        return None
    if not isinstance(t, dict):
        return None
    spec = str(t.get("spec") or "").strip()
    if not spec:
        return False
    return spec.split(",")[0].strip().startswith("2.") and t.get("en") is not False and t.get("act") is not False


def features(raw: dict) -> dict:
    """Сирі факти PowerShell -> {ознака: True / False / None (невідомо)}."""
    raw = raw if isinstance(raw, dict) else {}
    f = {}
    build = raw.get("build")
    f["win11"] = (int(build) >= WIN11_BUILD) if isinstance(build, (int, float)) and build else None
    sb, sbreg = raw.get("sb"), raw.get("sbreg")
    if isinstance(sb, bool):
        f["secureboot"] = sb
    elif isinstance(sbreg, int) and not isinstance(sbreg, bool):
        f["secureboot"] = sbreg == 1
    elif str(raw.get("fw") or "").lower() == "legacy":
        f["secureboot"] = False  # Legacy BIOS (CSM): Secure Boot неможливий без переходу на UEFI
    else:
        f["secureboot"] = None
    f["tpm"] = _tpm2(raw.get("tpm"))
    dg = raw.get("dg") if isinstance(raw.get("dg"), dict) else None
    if dg is not None:
        run = [x for x in dg.get("run") or [] if isinstance(x, int)]
        avail = [x for x in dg.get("avail") or [] if isinstance(x, int)]
        f["vbs"] = dg.get("vbs") == 2  # 2 — VBS працює
        f["hvci"] = 2 in run  # 2 — Hypervisor-protected Code Integrity (Memory Integrity)
        f["iommu"] = 3 in avail  # 3 — захист DMA: є лише з увімкненим IOMMU
    else:
        f["vbs"] = f["hvci"] = f["iommu"] = None
    hv, vt = raw.get("hv"), raw.get("vt")
    # коли працює гіпервізор Windows, VirtualizationFirmwareEnabled показує False — тоді віртуалізація точно ввімкнена
    f["virt"] = True if hv is True else vt if isinstance(vt, bool) else None
    opts = raw.get("opts")
    if isinstance(opts, str):
        words = opts.upper().split()
        f["testsign"] = "TESTSIGNING" in words
        f["debug"] = any(w == "DEBUG" or w.startswith("DEBUG=") for w in words)
    else:
        f["testsign"] = f["debug"] = None
    kss = raw.get("kss")
    if dg is not None:
        # 5 — апаратний захист стека в режимі ядра справді працює (SecurityServicesRunning); параметр у реєстрі
        # може лишатися 1, коли VBS вимкнено — тоді він нічому не заважає
        f["kss"] = 5 in [x for x in dg.get("run") or [] if isinstance(x, int)]
    else:
        f["kss"] = (kss == 1) if isinstance(kss, int) and not isinstance(kss, bool) else False if "kss" in raw else None
    return f


# ───────────────────────── оцінка ─────────────────────────
def vbs_by_optimax() -> bool:
    """VBS / HVCI вимкнула сама OptimaX (зміна в журналі відкату)."""
    try:
        return E.JOURNAL.has(VBS_TWEAK)
    except Exception:
        return False


def installed(services: set = None) -> set:
    """id античитів, чия служба є в системі (FACEIT, Vanguard, Javelin, EAC, BattlEye). RICOCHET окремої служби не має."""
    if services is None:
        import mining as MG
        services = MG.system_services()
    low = {s.lower() for s in services or ()}
    return {a["id"] for a in ANTICHEATS if any(s.lower() in low for s in a["services"])}


def judge(need: str, val) -> str:
    """Одна вимога -> стан. val: True / False / None."""
    if val is None:
        return UNKNOWN
    if need == "on":
        return OK if val else BAD
    if need == "off":
        return BAD if val else OK
    if need == "maybe":
        return OK if val else INFO
    if need == "blocks":
        return WARN if val else OK
    return OK


def evaluate(f: dict, inst: set = (), vbs_off_by_us: bool = False) -> list:
    """-> [{id, name, games, st, installed, items: [(ознака, need, стан)], ours: bool, src}] від найгіршого."""
    out = []
    win11 = f.get("win11")
    for a in ANTICHEATS:
        items = []
        for feat in FEATURES:
            need = a["need"].get(feat)
            if not need:
                continue
            if feat in a.get("win11_only", ()) and win11 is False:
                continue  # Riot: на Windows 10 TPM / Secure Boot не вимагає
            items.append((feat, need, judge(need, f.get(feat))))
        sts = [s for _f, _n, s in items]
        st = min(sts, key=lambda s: ORDER[s]) if sts else OK
        ours = vbs_off_by_us and any(feat in ("vbs", "hvci") and s != OK for feat, _n, s in items)
        out.append(dict(id=a["id"], name=a["name"], games=a["games"], st=st, installed=a["id"] in set(inst or ()),
                        items=items, ours=ours, src=list(a["src"])))
    out.sort(key=lambda r: (not r["installed"], ORDER[r["st"]]))
    return out


def run_check(log=lambda *_: None) -> dict:
    log(tr("ac.log"))
    f = collect()
    inst = installed()
    rows = evaluate(f, inst, vbs_by_optimax())
    return dict(ts=int(time.time()), features=f, rows=rows, checked=CHECKED,
                admin=bool(E.is_admin()) if E.IS_WIN else True)


def readable(res) -> bool:
    """Перевірка відбулася: прочитано хоч одну ознаку (час PowerShell міг вийти)."""
    return isinstance(res, dict) and isinstance(res.get("rows"), list) and \
        any(v is not None for v in (res.get("features") or {}).values())


def from_cache(d) -> dict:
    """Остання перевірка з settings.json. Його пише будь-яка програма користувача, тож рядки не беремо як є: лише
    ознаки True / False / None і id встановлених античитів, а стан перераховуємо самі."""
    if not isinstance(d, dict) or not isinstance(d.get("features"), dict):
        return {}
    raw = d["features"]
    f = {k: raw.get(k) if raw.get(k) in (True, False) else None for k in FEATURES}
    rows = d.get("rows") if isinstance(d.get("rows"), list) else []
    inst = {r.get("id") for r in rows if isinstance(r, dict) and r.get("installed") is True
            and isinstance(r.get("id"), str) and r.get("id") in BY_ID}
    ours = any(isinstance(r, dict) and r.get("ours") is True for r in rows)
    ts = d.get("ts") if isinstance(d.get("ts"), int) and not isinstance(d.get("ts"), bool) else 0
    if not 0 < ts <= time.time() + 86400:
        ts = 0  # час з майбутнього чи від'ємний — показуємо «—», а не падаємо на localtime
    return dict(ts=ts, features=f, rows=evaluate(f, inst, ours), checked=CHECKED)


# ───────────────────────── одна гра (7.9) ─────────────────────────
# Вимога TPM / Secure Boot у RICOCHET і Javelin — не для всіх ігор серії: лише для названих у джерелах
_BO7 = re.compile(r"black ops 7|^call of duty\W*(hq)?$", re.I)
_BF6 = re.compile(r"battlefield\W*6", re.I)
_LOL = re.compile(r"league of legends", re.I)
_CS2 = re.compile(r"counter-strike 2|^cs ?2$", re.I)


def ids_for_game(name: str, ac_ids=(), inst=()) -> list:
    """Гра з «Бібліотеки» -> id рядків ANTICHEATS. ac_ids — що визначив anticheat.py, inst — installed()."""
    name, out = str(name or "").strip(), []
    for a in ac_ids or ():
        if a == "vanguard":
            out.append("vanguard_lol" if _LOL.search(name) else "vanguard")
        elif a == "ricochet" and _BO7.search(name) or a == "javelin" and _BF6.search(name) or a in ("eac", "battleye"):
            out.append(a)
    if "faceit" in (inst or ()) and _CS2.search(name):
        out.append("faceit")
    return out


def for_game(res: dict, name: str, ac_ids=()) -> list:
    """Рядки перевірки для цієї гри (з готового результату run_check / from_cache)."""
    rows = [r for r in (res or {}).get("rows") or [] if r.get("id") in BY_ID]
    want = ids_for_game(name, ac_ids, {r["id"] for r in rows if r.get("installed")})
    return [r for r in rows if r["id"] in want]


def game_line(rows: list) -> tuple:
    """(стан, текст) одним рядком для картки гри; нічого певного сказати — ("", "")."""
    if not rows:
        return "", ""
    r = min(rows, key=lambda x: ORDER[x["st"]])
    if r["st"] in (OK, INFO):
        return OK, tr("v79a.ready", name=", ".join(BY_ID[x["id"]]["name"] for x in rows))
    if r["st"] == UNKNOWN:
        return "", ""
    what = ", ".join(tr("v79a.is_on" if n in ("off", "blocks") else "v79a.is_off", f=tr(f"ac.f.{f}"))
                     for f, n, s in r["items"] if s in (BAD, WARN))
    return r["st"], tr("v79a.blocked" if r["st"] == BAD else "v79a.maybe", name=BY_ID[r["id"]]["name"], what=what)


# ───────────────────────── тексти ─────────────────────────
def how_to(feat: str) -> str:
    """Що зробити: BIOS — лише підказка; ізоляція ядра — «Безпека Windows»; тестовий режим — команда для адміна."""
    return tr(f"ac.fix.{feat}")


def summary(res: dict) -> tuple:
    """(готових, із проблемою, не перевірено / можливий конфлікт, встановлених) — для рядка під заголовком.
    «Не вдалося перевірити» не рахується як «готово»."""
    rows = (res or {}).get("rows") or []
    ok = sum(1 for r in rows if r["st"] in (OK, INFO))
    bad = sum(1 for r in rows if r["st"] == BAD)
    return ok, bad, len(rows) - ok - bad, sum(1 for r in rows if r.get("installed"))


def report_lines(res: dict) -> list:
    """Розділ для звіту OptimaX: стан кожного античита й ознаки системи."""
    if not isinstance(res, dict) or not res.get("rows"):
        return []
    f = res.get("features") or {}
    lines = [", ".join(f"{tr('ac.f.' + k)}: {tr('ac.v.' + _v(f.get(k)))}" for k in FEATURES)]
    for r in res["rows"]:
        miss = [tr("ac.f." + feat) for feat, _n, s in r["items"] if s in (BAD, WARN)]
        lines.append(f"{r['name']}: {tr('ac.st.' + r['st'])}" + (f" — {', '.join(miss)}" if miss else ""))
    return lines


def _v(x) -> str:
    return "on" if x is True else "off" if x is False else "unknown"
