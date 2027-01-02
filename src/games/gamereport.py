"""
OptimaX 7.9 — звіт після гри: одна картка на сторінці «Ігри».

Нічого не міряє сам — збирає те, що OptimaX уже записала за гру: FPS (запис оверлея, а немає — фонові заміри
бібліотеки), хто вантажив процесор (procmon), фризи ПК від ловця (freezecatch) і що зробив режим гри. Чого не
виміряно — так і каже: порожнє поле, а не здогад.
"""
from __future__ import annotations

import time

import bgrules as BR
import features as F

KEEP = 20
MIN_S = 60  # коротше — гру лише відкрили й закрили
TOAST_S = 180
USUAL_N = 3  # «зазвичай» — щонайменше зі стількох попередніх замірів
CULPRITS = 4


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _median(xs: list):
    xs = sorted(x for x in xs if _num(x) is not None)
    n = len(xs)
    return None if not n else xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def _fps(exes: set, start: int, end: int) -> dict:
    """FPS за цю гру. src: "session" — увесь запис оверлея, "sample" — медіана коротких замірів посеред гри."""
    out = {}
    for s in F.CFG["overlay_sessions"] or []:
        st = s.get("stats")
        if (str(s.get("game")).lower() in exes and _num(s.get("ts")) and start - 30 <= s["ts"] <= end
                and isinstance(st, dict) and _num(st.get("avg"))):
            out = dict({k: _num(st.get(k)) for k in ("avg", "low1", "stutters_pm")}, src="session",
                       fg=bool(st.get("fg")))
    data = F.CFG["game_fps"] or {}
    rows = [r for e in exes for r in data.get(e) or [] if _num(r.get("ts")) and _num(r.get("avg"))]
    now = [r for r in rows if start <= r["ts"] <= end + 60]
    if not out and now:
        fg = bool(max(now, key=lambda r: r["ts"]).get("fg"))
        now = [r for r in now if bool(r.get("fg")) == fg]  # із генерацією кадрів і без неї — різні числа
        out = dict({k: _median([r.get(k) for r in now]) for k in ("avg", "low1", "stutters_pm")}, src="sample",
                   n=len(now), fg=fg)
    if out:
        old = [r["avg"] for r in rows if r["ts"] < start and bool(r.get("fg")) == out["fg"]]
        # порівнюємо лише однакове: заміри бібліотеки з такими самими замірами
        if out["src"] == "sample" and len(old) >= USUAL_N:
            out["usual"] = round(_median(old))
    return out


def _background(exes: set, start: int, end: int):
    """Запис фону цієї гри (найдовший; із кадрами — кращий) або None."""
    c = [s for s in F.CFG["pm_sessions"] or [] if s.get("game") in exes and not s.get("manual")
         and _num(s.get("start")) and start - 30 <= s["start"] <= end and isinstance(s.get("processes"), list)]
    return max(c, key=lambda s: (bool(s.get("fps")), _num(s.get("seconds")) or 0)) if c else None


def _culprits(bg: dict, exes: set) -> list:
    out = []
    for p in bg["processes"]:
        # 7.9 (аудит): другий exe самої гри — не «фон, що заважав грі»
        if isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"].lower() not in exes and BR._loads(p):
            out.append(dict(name=p["name"], cpu=_num(p.get("avg_cpu")) or 0, suspect=p.get("suspect") is True))
    return out[:CULPRITS]


def _freezes(start: int, end: int):
    """{причина: скільки} від ловця фризів; None — ловець не працював, тож про фризи ПК нічого не відомо."""
    import freezecatch as FZ
    if not (F.CFG["freeze"] or {}).get("enabled"):
        return None
    out = {}
    for f in FZ.load():
        if start <= int(_num(f.get("end")) or 0) <= end:
            c = f.get("cat") if f.get("cat") in FZ.ORDER else "unknown"
            out[c] = out.get(c, 0) + 1
    return out


def _boost(start: int, end: int):
    """Що робив режим гри під час цієї гри, або None — не вмикався."""
    s = F.boost_summary(F.CFG["booster_state"]) or F.BOOSTER.last
    return s if s and s["ts"] <= end and (s.get("end") or end) >= start else None


def build(name: str, exes, start: int, end: int) -> dict:
    exes = {str(e).lower() for e in exes}
    bg = _background(exes, start, end)
    import stutters as ST
    return dict(stutters=ST.of_game(exes, start, end),
                name=name, exes=sorted(exes), start=int(start), end=int(end), fps=_fps(exes, start, end),
                bg=None if bg is None else _culprits(bg, exes), light=bool(bg and bg.get("light")),
                freezes=_freezes(start, end), boost=_boost(start, end))


def finished(ended, active, sessions: list) -> list:
    """Ігри, які щойно закрили: [(назва, {exe}, початок, кінець)]. Гра з кількома exe (лаунчер античиту й сама гра) —
    одна; поки працює хоч один її exe, звіту немає."""
    last = {}
    sessions = [s for s in sessions if isinstance(s.get("name") or "", str)]
    for s in sessions:
        last[s["exe"]] = s
    live = {last[e].get("name") for e in active if e in last}
    out = {}
    for e in ended:
        s = last.get(e)
        if not s or not s.get("end") or s.get("name") in live:
            continue
        g = out.setdefault(s.get("name") or e, [{e}, s["start"], s["end"]])
        g[0].add(e)
        g[1], g[2] = min(g[1], s["start"]), max(g[2], s["end"])
    for name, g in out.items():  # exe тієї самої гри, що закрився раніше, але працював разом
        for s in reversed(sessions):
            if s.get("name") == name and s.get("end") and s["end"] >= g[1] - 60 and s["start"] <= g[2]:
                g[0].add(s["exe"])
                g[1] = min(g[1], s["start"])
    return [(n, g[0], g[1], g[2]) for n, g in out.items() if g[2] - g[1] >= MIN_S]


def save(rep: dict) -> None:
    F.CFG["game_reports"] = (list(F.CFG["game_reports"] or []) + [rep])[-KEEP:]


def valid(r) -> bool:
    """Звіт із settings.json — лише дані очікуваної форми (інакше сторінка «Ігри» не відкрилася б)."""
    if not (isinstance(r, dict) and isinstance(r.get("name"), str) and _num(r.get("start")) is not None
            and _num(r.get("end")) is not None and isinstance(r.get("exes"), list)
            and all(isinstance(e, str) for e in r["exes"]) and isinstance(r.get("fps"), dict)):
        return False
    if not 0 <= r["start"] <= r["end"] <= time.time() + 86400:
        return False
    import stutters as ST
    if r.get("stutters") is not None and not ST.valid(dict(r["stutters"] if isinstance(r["stutters"], dict) else {},
                                                           game="", start=0, end=0)):
        return False
    bg, fz, b = r.get("bg"), r.get("freezes"), r.get("boost")
    return ((bg is None or isinstance(bg, list) and all(
        isinstance(p, dict) and isinstance(p.get("name"), str) and _num(p.get("cpu")) is not None for p in bg))
        and (fz is None or isinstance(fz, dict) and all(_num(v) is not None for v in fz.values()))
        and (b is None or isinstance(b, dict) and isinstance(b.get("services"), int) and isinstance(b.get("bg"), int))
        and all(v is None or _num(v) is not None for k, v in r["fps"].items() if k not in ("src", "fg")))


def last() -> dict:
    return next((r for r in reversed(F.CFG["game_reports"] or []) if valid(r)), {})
