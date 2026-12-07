"""Час завантаження Windows (7.4) — з журналу, який веде сама Windows (Diagnostics-Performance/Operational):
  подія 100 — кожне завантаження: усього, до робочого столу (MainPathBootTime) і після нього до спокою
  (BootPostBootTime), мс;
  101 / 102 / 103 / 106 / 109 — що сповільнило завантаження: програма, драйвер, служба, фонова оптимізація, пристрій
  (на скільки мс довше за звичне — DegradationTime).
Лише читання. Порівняння «до / після змін OptimaX» — медіана завантажень до першої зміни в журналі й після неї."""
from __future__ import annotations

import statistics
import time

import engine as E

LOG = "Microsoft-Windows-Diagnostics-Performance/Operational"
SLOW_KINDS = {101: "app", 102: "driver", 103: "service", 106: "background", 109: "device"}
DAYS = 30
MAX_BOOTS = 15
MIN_SIDE = 3  # завантажень з кожного боку для порівняння «до / після»

SCRIPT = r"""
$r=@()
try {
  $ev=Get-WinEvent -FilterHashtable @{LogName='%LOG%';Id=100,101,102,103,106,109} -MaxEvents 400 -ErrorAction Stop
  foreach($e in $ev){
    $x=[xml]$e.ToXml(); $d=@{}
    foreach($n in $x.Event.EventData.Data){ $d[$n.Name]=$n.'#text' }
    $bs=$null
    if ($d['BootStartTime']) { try { $bs=[int64](([datetime]::Parse($d['BootStartTime'])).ToUniversalTime()-
      [datetime]'1970-01-01').TotalSeconds } catch {} }
    $r+=@{id=$e.Id; t=[int64](($e.TimeCreated.ToUniversalTime()-[datetime]'1970-01-01').TotalSeconds); start=$bs;
          upd=$d['BootIsRebootAfterInstall'];
          boot=$d['BootTime']; main=$d['MainPathBootTime']; post=$d['BootPostBootTime']; name=$d['Name'];
          fname=$d['FriendlyName']; total=$d['TotalTime']; degr=$d['DegradationTime']}
  }
} catch {
  if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { $r=@(@{error=$_.Exception.Message}) }
}
ConvertTo-Json -InputObject @($r) -Compress -Depth 3
""".replace("%LOG%", LOG)


def _int(v, top: int = 10 ** 8):
    """Мілісекунди (до ~28 год) чи, з top, секунди епохи; сміття — None."""
    try:
        n = int(str(v).strip())
        return n if 0 <= n < top else None
    except (TypeError, ValueError):
        return None


def _ts(v) -> int:
    return _int(v, 10 ** 11) or 0


def _demo_events(now: int) -> list:
    """Демо: 12 завантажень за 3 тижні; після змін OptimaX (тиждень тому) — швидше; кілька «гальм»."""
    ev = []
    for i in range(12):
        t = now - (21 - i * 1.7) * 86400
        before = t < now - 7 * 86400  # «зміни OptimaX» у демо — тиждень тому (collect)
        main = (14800 if before else 10900) + (i * 377) % 1500
        post = (9200 if before else 6100) + (i * 211) % 1200
        ev.append(dict(id=100, t=int(t), boot=main + post, main=main, post=post))
    for i, (eid, name, fname, degr) in enumerate((
            (101, "OneDrive.exe", "Microsoft OneDrive", 2400), (101, "OneDrive.exe", "Microsoft OneDrive", 3100),
            (103, "SysMain", "SysMain", 1900), (102, "rt640x64.sys", "Realtek PCIe GbE", 1200),
            (106, "Defrag", "Оптимізація дисків", 800), (101, "Discord.exe", "Discord", 1500))):
        ev.append(dict(id=eid, t=now - (15 - i) * 86400, name=name, fname=fname, total=degr + 900, degr=degr))
    return ev


def read_events() -> list:
    if not E.IS_WIN:
        return _demo_events(int(time.time()))
    data = E.ps_json(SCRIPT, 60)
    if data is None:  # 7.4: PowerShell не відповів чи впав — це помилка, а не «завантажень немає»
        return [{"error": "powershell"}]
    return [d for d in E.as_list(data) if isinstance(d, dict)]


def first_change_ts() -> int:
    """Час першої зміни OptimaX, що досі в журналі відкату (0 — змін немає)."""
    ts = [int((E.JOURNAL.get(i) or {}).get("ts") or 0) for i in E.JOURNAL.newest_first()]
    ts = [t for t in ts if t > 0]
    return min(ts) if ts else 0


def analyze(events: list, changed_at: int = 0, now: int = None) -> dict:
    """-> {boots: [{t, total, main, post}] (новіші першими), last, median, before, after, slow: [...], error}"""
    now = int(now or time.time())
    err = next((str(e["error"]) for e in events if e.get("error")), None)
    boots = []
    for e in events:
        if _int(e.get("id")) != 100:
            continue
        total, main, post = _int(e.get("boot")), _int(e.get("main")), _int(e.get("post"))
        if not total:
            continue
        # 7.4: перезавантаження після встановлення оновлень Windows — довше саме по собі, з іншими не порівнюємо
        upd = str(e.get("upd") or "").strip().lower() in ("true", "1")
        # 7.4: час — початок завантаження (BootStartTime): подія 100 пишеться через кілька хвилин після нього, і
        # завантаження перед змінами OptimaX опинялося б «після»
        boots.append(dict(t=_ts(e.get("start")) or _ts(e.get("t")), total=total, main=main, post=post, upd=upd))
    boots.sort(key=lambda b: -b["t"])
    boots = boots[:MAX_BOOTS]
    usual = [b for b in boots if not b["upd"]]
    mains = [b["main"] for b in usual if b["main"]]
    res = dict(boots=boots, last=boots[0] if boots else None, error=err if not boots else None,
               median=statistics.median([b["total"] for b in usual]) if usual else None,
               n_median=len(usual),  # 7.4: медіана — без перезавантажень після оновлень, і підпис — їхня кількість
               main_median=statistics.median(mains) if mains else None,
               before=None, after=None, changed_at=changed_at or 0)
    if changed_at:
        pre = [b["main"] for b in usual if b["t"] < changed_at and b["main"]]
        post = [b["main"] for b in usual if b["t"] >= changed_at and b["main"]]
        if len(pre) >= MIN_SIDE and len(post) >= MIN_SIDE:  # з одного-двох завантажень висновків не робимо
            res.update(before=statistics.median(pre), after=statistics.median(post), n_before=len(pre),
                       n_after=len(post))
    slow = {}
    for e in events:
        kind = SLOW_KINDS.get(_int(e.get("id")) or 0)
        t = _ts(e.get("t"))
        if not kind or t < now - DAYS * 86400:
            continue
        name = str(e.get("fname") or e.get("name") or "?").strip()[:80]
        key = (kind, name.lower())
        s = slow.setdefault(key, dict(kind=kind, name=name, n=0, degr=0, total_max=0, last=0))
        s["n"] += 1
        s["degr"] += _int(e.get("degr")) or 0
        s["total_max"] = max(s["total_max"], _int(e.get("total")) or 0)
        s["last"] = max(s["last"], t)
    items = sorted(slow.values(), key=lambda s: -(s["degr"]))
    for s in items:
        s["degr_avg"] = round(s["degr"] / s["n"]) if s["n"] else 0
    res["slow"] = items[:10]
    return res


def collect() -> dict:
    ts = first_change_ts()
    if not E.IS_WIN and not ts:
        ts = int(time.time()) - 7 * 86400  # демо: «зміни» тиждень тому, щоб показати порівняння
    return analyze(read_events(), ts)
