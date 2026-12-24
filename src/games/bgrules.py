"""
OptimaX 7.9 — «Тихіший фон» за фактом: кого режим гри приглушує в кожній грі.

Сталий список (features.BG_LOW) — браузери й лаунчери. Додаємо тих, хто справді вантажив процесор у цій грі: запис фону
(procmon) бачив програму щонайменше у двох різних сесіях, або людина сама натиснула «Приглушувати» у звіті після гри.
«Не чіпати» прибирає програму для цієї гри назовсім. Різкі сплески посеред гри, як і раніше, ловить балансувальник
(monitor.Balancer, від 15 % процесора); тут — ті, хто забирає менше, зате весь час.

Правила лежать у settings.json, куди може писати будь-яка програма, тож ім'я звідти — лише дані: Windows, антивірус,
античит, голос, запис, стрім і самі ігри не приглушуються ніколи, хоч би що там було написано.
"""
from __future__ import annotations

import features as F

REPEAT = 2  # у скількох різних сесіях гри програма має вантажити ПК, щоб приглушувати її самим
LAST = 5  # скільки останніх сесій гри дивимось
MAX_RULES = 60  # правил на гру
MODES = ("low", "keep")
# голос і запис мають іти рівно — разом із monitor.PROTECTED (Discord, OBS, Voicemeeter…)
VOICE = {"ts3client_win64.exe", "ts3client_win32.exe", "teamspeak.exe", "mumble.exe", "zoom.exe", "ms-teams.exe",
         "teams.exe", "skype.exe", "medal.exe", "medalencoder.exe", "wave link.exe", "wavelink.exe",
         "steelseriessonar.exe", "nvidia broadcast.exe", "nvidia overlay.exe", "nvidia app.exe", "gamebar.exe",
         "gamebarftserver.exe", "bdcam.exe", "action.exe", "voicemod.exe", "krisp.exe", "guilded.exe", "webex.exe", "fraps.exe",
         "dxtory.exe", "outplayed.exe"}


def game_names() -> set:
    """exe усіх відомих ігор — гру фоном не вважаємо, навіть коли запущено дві."""
    import library as LB
    found = (F.CFG["game_exes"] or {}).get("names") or []
    return {str(n).lower() for n in LB.known_exes()} | {str(n).lower() for n in found}


def bg_ok(name, games: set = None) -> bool:
    """Чи можна цій програмі знижувати пріоритет."""
    import anticheat as AC
    import monitor as M
    import procmon as PM
    n = name.lower() if isinstance(name, str) else ""
    if not n.endswith(".exe") or len(n) > 120 or n in M.PROTECTED or n in VOICE or n in F.STREAM_APPS:
        return False
    if n in PM.SKIP or PM.kind_of(n) in ("system", "antivirus") or AC.for_exe(n):
        return False
    return n not in (game_names() if games is None else games)


def rules(exe: str) -> dict:
    r = (F.CFG["bg_rules"] or {}).get(str(exe).lower())
    return {k: v for k, v in r.items() if isinstance(k, str) and v in MODES} if isinstance(r, dict) else {}


def set_rule(exes, name: str, mode: str) -> None:
    data = dict(F.CFG["bg_rules"] or {})
    for exe in exes:
        r = rules(exe)
        r.pop(name.lower(), None)
        r[name.lower()] = mode
        data[str(exe).lower()] = dict(list(r.items())[-MAX_RULES:])
    F.CFG["bg_rules"] = data


def _loads(p: dict) -> bool:
    """Чи забирала програма процесор: постійно, частими піками, або піки збіглися з падіннями FPS."""
    import procmon as PM

    def num(k):
        v = p.get(k)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
    return num("avg_cpu") >= PM.HEAVY_AVG or num("spikes") >= 3 or p.get("suspect") is True


def seen(exes) -> dict:
    """{програма: у скількох останніх сесіях цієї гри вона вантажила процесор}."""
    names = {str(e).lower() for e in exes}
    plays = []  # [початок, кінець, {програми}] — запис оверлея й фоновий запис тієї самої гри рахуємо раз
    for s in sorted((s for s in F.CFG["pm_sessions"] or [] if not s.get("manual") and s.get("game") in names
                     and isinstance(s.get("start"), (int, float)) and isinstance(s.get("seconds"), (int, float))),
                    key=lambda s: s["start"]):
        procs = s.get("processes")
        load = {str(p.get("name")).lower() for p in (procs if isinstance(procs, list) else [])
                if isinstance(p, dict) and _loads(p)}
        end = s["start"] + s["seconds"]
        if plays and s["start"] < plays[-1][1]:
            plays[-1][1] = max(plays[-1][1], end)
            plays[-1][2] |= load
        else:
            plays.append([s["start"], end, load])
    out = {}
    for _a, _b, load in plays[-LAST:]:
        for n in load:
            out[n] = out.get(n, 0) + 1
    return out


def _by_hand(exes) -> tuple:
    low, keep = set(), set()
    for e in exes:
        for n, m in rules(e).items():
            (low if m == "low" else keep).add(n)
    return low, keep


def learned(exes) -> set:
    """Кого приглушувати в цій грі понад сталий список."""
    low, keep = _by_hand(exes)
    cand = (low | {n for n, k in seen(exes).items() if k >= REPEAT}) - keep
    if not cand:
        return set()
    games = game_names()
    return {n for n in cand if bg_ok(n, games)}


def wanted(exes) -> set:
    return ({n.lower() for n in F.BG_LOW} | learned(exes)) - _by_hand(exes)[1]


def mode_of(exes, name: str) -> str:
    """Для звіту: "never" — не чіпаємо ніколи; "keep" — «Не чіпати» натиснули; "low" — приглушується; "ask" — ні."""
    n = name.lower()
    if n in _by_hand(exes)[1]:
        return "keep"
    if n in wanted(exes):
        return "low"
    return "ask" if bg_ok(n) else "never"
