"""
OptimaX 7.6 — анонімні результати тестів (лише за згодою).

Після «Розумної оптимізації», пари замірів FPS «до/після» чи GPU-тесту OptimaX один раз питає, чи можна анонімно
надсилати такі результати, і показує дослівно, що піде. Без «так» нічого не надсилається; передумати можна в
«Налаштуваннях».

Що надсилається: версія OptimaX і збірка Windows, модель процесора й відеокарти, обсяг пам'яті (ГБ), вид тесту,
цифри до/після, похибка, висновок тесту й скільки змін він сам відкотив (7.9), ім'я exe гри та id змін
OptimaX, які прибрала розумна оптимізація. Чого немає: імені користувача й ПК, шляхів, серійних
номерів, IP (його бачить лише ретранслятор для обмеження частоти й не пересилає), жодного ідентифікатора
встановлення — два результати з одного ПК не пов'язати між собою.

Куди: RELAY_URL — ретранслятор (Cloudflare Worker, tools/stats-relay), який перевіряє формат і пересилає
повідомлення в Telegram автора. Токена бота в програмі немає й бути не може: з exe його витягнув би будь-хто.
RELAY_URL — константа в коді (не з settings.json: його може переписати будь-яка програма). Порожня — функцію
вимкнено повністю, навіть питання не з'являється.
"""
from __future__ import annotations

import json
import re
import threading
import urllib.request

import engine as E

# Адреса ретранслятора (https). Порожньо — функцію вимкнено. Задається при збірці релізу, див. tools/stats-relay.
RELAY_URL = "https://aged-dream-2b1e.rpgamer44413.workers.dev/v1/result"
SCHEMA = 1
KINDS = ("smart", "fps", "bench")
MAX_BYTES = 2048
TIMEOUT = 10
_NAME_RE = re.compile(r"[^\w .,()+\-@®™]", re.UNICODE)
_GAME_RE = re.compile(r"^[\w.\- ()]{1,36}\.exe$", re.I | re.ASCII)  # 7.8 (аудит): як у worker.js (40 символів, ASCII)
_ID_RE = re.compile(r"^[a-z0-9_:.\-]{1,48}$")


def enabled() -> bool:
    return RELAY_URL.startswith("https://")


def consent():
    """None — ще не питали, True / False — відповідь користувача."""
    import features as F
    v = F.CFG["share_results"]
    return v if isinstance(v, bool) else None


def set_consent(on: bool) -> None:
    import features as F
    F.CFG["share_results"] = bool(on)


def _name(s, n: int = 64) -> str:
    """Модель заліза: лише друковані символи моделі, без зайвих пробілів (це не персональні дані, але й не місце
    для будь-чого іншого)."""
    s = _NAME_RE.sub("", str(s or "")).strip()
    return re.sub(r"\s+", " ", s)[:n]


def _num(x, nd: int = 1):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or abs(x) > 1e7:
        return None
    return round(float(x), nd)


def _metric(m) -> dict:
    if not isinstance(m, dict):
        return {}
    out = {k: _num(m.get(k)) for k in ("avg", "low1", "low01", "score") if _num(m.get(k)) is not None}
    return out


def _game(g) -> str:
    g = str(g or "").replace("\\", "/").rsplit("/", 1)[-1].strip().lower()
    return g if _GAME_RE.match(g) else ""


def _pct(before: dict, after: dict, key: str = "avg"):
    b, a = before.get(key), after.get(key)
    return round((a - b) / b * 100, 1) if b and a is not None else None


def _base(hw: dict) -> dict:
    import hardware as H
    hw = hw or {}
    build = hw.get("build")
    return {"v": SCHEMA, "app": str(E.VERSION)[:16], "os": int(build) if isinstance(build, int) and 0 < build < 10**6
            else 0,
            "cpu": _name(hw.get("cpu")), "gpu": _name(H.main_gpu(hw)),
            "ram": int(round(float(hw.get("ram_gb") or 0))) if _num(hw.get("ram_gb")) else 0}


def payload(kind: str, hw: dict, data: dict):
    """Анонімний запис для ретранслятора або None, якщо нема чого надсилати."""
    if kind not in KINDS or not isinstance(data, dict):
        return None
    p = _base(hw)
    p["kind"] = kind
    if kind == "smart":
        before, after = _metric(data.get("base")), _metric(data.get("final"))
        p.update(game=_game(data.get("game")), mode=_name(data.get("mode"), 16), before=before, after=after,
                 pct=_pct(before, after), margin=_num(data.get("margin")),
                 sig=bool(data.get("significant")) if data.get("significant") is not None else None,
                 measures=int(data.get("measures") or 0) if isinstance(data.get("measures"), int) else 0,
                 removed=[i for i in (data.get("removed") or []) if isinstance(i, str) and _ID_RE.match(i)][:20],
                 res=_name(data.get("result"), 16),
                 reverted=data["reverted"] if isinstance(data.get("reverted"), int) else 0,
                 kept=len([i for i in (data.get("kept") or []) if isinstance(i, str)]))
    elif kind == "fps":
        before, after = _metric(data.get("before")), _metric(data.get("after"))
        p.update(game=_game(data.get("game")), before=before, after=after, pct=_pct(before, after))
    else:
        after = _metric(data)
        p.update(mode=_name(data.get("preset") or data.get("mode"), 16), after=after, pct=_num(data.get("delta")))
    if not p.get("after") or (kind != "bench" and not p.get("before")):
        return None
    raw = json.dumps(p, ensure_ascii=False, separators=(",", ":"))
    return p if len(raw.encode("utf-8")) <= MAX_BYTES else None


def preview(p: dict) -> str:
    """Дослівно те, що піде (показуємо в запитанні про згоду)."""
    return json.dumps(p, ensure_ascii=False, indent=1)


def send(p: dict, log=None) -> threading.Thread:
    """Надіслати у фоні; помилка мережі — лише рядок у журналі, без вікон."""
    def job():
        try:
            if not enabled() or consent() is not True:
                return
            body = json.dumps(p, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if E.DRY_RUN or not E.IS_WIN:
                if log:
                    log(f"[stats] (демо) {body.decode('utf-8')}")
                return
            req = urllib.request.Request(RELAY_URL, data=body, method="POST",
                                         headers={"Content-Type": "application/json",
                                                  "User-Agent": f"OptimaX/{E.VERSION}"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 — https-константа
                r.read(256)
        except (OSError, ValueError) as e:
            if log:
                log(f"[stats] {type(e).__name__}: {e}")
    t = threading.Thread(target=job, daemon=True, name="optimax-stats")
    t.start()
    return t


def offer(main, kind: str, data: dict) -> None:
    """Викликати в головному потоці, щойно з'явився результат. Перший раз — питання зі змістом; далі за згодою."""
    if not enabled():
        return
    p = payload(kind, getattr(main, "hw", None) or {}, data)
    if p is None:
        return
    c = consent()
    if c is None:
        from i18n import tr
        from ui_kit import Ask
        c = Ask.ask(main, tr("stats.q_t"), tr("stats.q") + "\n\n" + preview(p), tr("stats.yes"))
        set_consent(bool(c))
    if c:
        send(p)
