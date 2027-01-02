"""
OptimaX 7.6 — анонімні результати тестів (лише за згодою).

Після «Розумної оптимізації», пари замірів FPS «до/після» чи GPU-тесту OptimaX один раз питає, чи можна анонімно
надсилати такі результати, і показує дослівно, що піде. Без «так» нічого не надсилається; передумати можна в
«Налаштуваннях».

Що надсилається: версія OptimaX і збірка Windows, модель процесора й відеокарти, обсяг пам'яті (ГБ), вид тесту,
цифри до/після, похибка, ім'я exe гри та id змін OptimaX, які прибрала розумна оптимізація; з 7.9 — ще вердикт
тесту, скільки змін OptimaX відкотив сам, чи це ноутбук і чи живився він від мережі; з 7.10 —
похибка 1% low і контрольний замір після відкату. Чого немає: імені
користувача й ПК, шляхів, серійних номерів, IP (його бачить лише ретранслятор для обмеження частоти й не
пересилає), жодного ідентифікатора встановлення — два результати з одного ПК не пов'язати між собою.

Куди: RELAY_URL — ретранслятор (Cloudflare Worker, tools/stats-relay), який перевіряє формат і пересилає
повідомлення в Telegram автора. Токена бота в програмі немає й бути не може: з exe його витягнув би будь-хто.
RELAY_URL — константа в коді (не з settings.json: його може переписати будь-яка програма). Порожня — функцію
вимкнено повністю, навіть питання не з'являється.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request

import engine as E

# Адреса ретранслятора (https). Порожньо — функцію вимкнено. Задається при збірці релізу, див. tools/stats-relay.
RELAY_URL = "https://aged-dream-2b1e.rpgamer44413.workers.dev/v1/result"
SCHEMA = 1
# 7.9 (аудит): версія згоди. Хто погодився в 7.6–7.8 (у settings.json — просто True), не бачив нових полів (ноутбук,
# живлення, вердикт, скільки змін відкочено) — питаємо ще раз. Нове поле в payload() → +1.
# 7.10: + похибка 1% low і контрольний замір після відкату
CONSENT = 3
KINDS = ("smart", "fps", "bench")
MAX_BYTES = 2048
TIMEOUT = 10
RETRY_S = (15, 120)  # 7.9: паузи перед повторними спробами, якщо мережі чи ретранслятора тимчасово немає
RESULTS = ("better", "same", "worse", "fixed", "unexplained", "blind", "mismatch")
_NAME_RE = re.compile(r"[^\w .,()+\-@®™]", re.UNICODE)
_GAME_RE = re.compile(r"^[\w.\- ()]{1,36}\.exe$", re.I | re.ASCII)  # 7.8 (аудит): як у worker.js (40 символів, ASCII)
_CAP_RE = re.compile(r"^-?\d{1,3}:[0-9a-f]{4}:[0-9a-f]{4}:\d{1,5}/\d{1,5}/\d{1,5}$")
_RAW_RE = re.compile(r"^[0-9A-Za-z\-]{1,8}:[0-9a-f]{2,64}$")
_ID_RE = re.compile(r"^[a-z0-9_:.\-]{1,48}$")


def enabled() -> bool:
    return RELAY_URL.startswith("https://")


def consent():
    """None — ще не питали (чи погоджувались на старіший склад даних), True / False — відповідь користувача."""
    import features as F
    v = F.CFG["share_results"]
    if v is False:
        return False
    return True if type(v) is int and v == CONSENT else None


def set_consent(on: bool) -> None:
    import features as F
    F.CFG["share_results"] = CONSENT if on else False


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
    out = {k: _num(m.get(k), 2) for k in ("avg", "low1", "low01", "score") if _num(m.get(k)) is not None}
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
            "ram": int(round(float(hw.get("ram_gb") or 0))) if _num(hw.get("ram_gb")) else 0, **_power(hw)}


def _power(hw: dict) -> dict:
    """7.9: ноутбук чи ні й живлення: без цього не видно, чи FPS впав від змін, чи від батареї."""
    if not hw.get("laptop"):
        return {"laptop": False}
    import power as PW
    return {"laptop": True, "ac": bool(PW.on_ac())}


def payload(kind: str, hw: dict, data: dict):
    """Анонімний запис для ретранслятора або None, якщо нема чого надсилати."""
    if kind not in KINDS or not isinstance(data, dict):
        return None
    p = _base(hw)
    p["kind"] = kind
    if kind == "smart":
        before, after = _metric(data.get("base")), _metric(data.get("final"))
        mode = _name(data.get("mode"), 12) + ("_cpu" if data.get("provider") == "cpu" else "")
        p.update(game=_game(data.get("game")), mode=mode, before=before, after=after,
                 pct=_pct(before, after), margin=_num(data.get("margin")),
                 mlow=_num(data.get("margin_low1")), chk=_metric(data.get("check")),
                 chkres=data.get("check_res") if data.get("check_res") in ("back", "low", "unclear") else "",
                 sig=bool(data.get("significant")) if data.get("significant") is not None else None,
                 measures=int(data.get("measures") or 0) if isinstance(data.get("measures"), int) else 0,
                 removed=[i for i in (data.get("removed") or []) if isinstance(i, str) and _ID_RE.match(i)][:20],
                 kept=len([i for i in (data.get("kept") or []) if isinstance(i, str)]),
                 res=data.get("result") if data.get("result") in RESULTS else "",
                 reverted=data["reverted"] if isinstance(data.get("reverted"), int) else 0)
    elif kind == "fps":
        before, after = _metric(data.get("before")), _metric(data.get("after"))
        p.update(game=_game(data.get("game")), before=before, after=after, pct=_pct(before, after))
        if before.get("avg") and after.get("avg"):
            import fpstest as FT
            c = FT.compare_runs(data["before"], data["after"])
            p["res"] = c.get("verdict", "")
            if c.get("incompatible"):  # 7.9: один замір із генерацією кадрів, інший без — відсоток нічого не означає
                p["pct"] = None
            else:
                avg = c["metrics"]["avg"]
                p.update(margin=_num(avg["margin"]), sig=bool(avg["sig"]))
    else:
        after = _metric(data)
        p.update(mode=_name(data.get("preset") or data.get("mode"), 16), after=after, pct=_num(data.get("delta")))
    if not p.get("after") or (kind != "bench" and not p.get("before")):
        return None
    raw = json.dumps(p, ensure_ascii=False, separators=(",", ":"))
    return p if len(raw.encode("utf-8")) <= MAX_BYTES else None


def device_payload(m: dict, kind: str, vendor: str, name: str) -> dict:
    """7.9: «Неправильно визначило?» — що це за миша чи клавіатура насправді і як її бачить Windows: код VID/PID,
    інтерфейси з довжинами звітів, байти налаштувань мишей SinoWealth. Без серійного номера. Назву Bluetooth-пристрою
    не надсилаємо: її дає людина («Миша Олени»)."""
    import mice as MC
    was, was_brand = m.get("was") or ("both" if m.get("unsure") else m.get("kind"), m.get("vendor"))
    return {"v": SCHEMA, "kind": "device", "app": str(E.VERSION)[:16],
            "id": MC.fix_key(m), "bus": m.get("bus") or "", "is": kind, "brand": MC.clean_label(vendor),
            "name": MC.clean_label(name), "was": was or "", "was_brand": MC.clean_label(was_brand),
            "usb": "" if m.get("bus") == "bt" else MC.clean_label(m.get("usb_name")),
            "caps": [c for c in m.get("caps") or [] if _CAP_RE.match(c)][:16],
            "raw": m["raw"] if _RAW_RE.match(m.get("raw") or "") else ""}


def preview(p: dict) -> str:
    """Дослівно те, що піде (показуємо в запитанні про згоду)."""
    return json.dumps(p, ensure_ascii=False, indent=1)


def send(p: dict, log=None, asked: bool = False) -> threading.Thread:
    """Надіслати у фоні; помилка мережі — лише рядок у журналі, без вікон. 7.9: тимчасову помилку повторюємо.
    asked — людина щойно сама поставила галочку для цього запису (звіт про мишу): згода на результати тестів — окремо."""
    def attempt() -> bool:
        """True — ще раз має сенс. Згоду перевіряємо щоразу: її могли забрати між спробами."""
        try:
            if not enabled() or not (asked or consent() is True):
                return False
            body = json.dumps(p, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if E.DRY_RUN or not E.IS_WIN:
                if log:
                    log(f"[stats] (демо) {body.decode('utf-8')}")
                return False
            req = urllib.request.Request(RELAY_URL, data=body, method="POST",
                                         headers={"Content-Type": "application/json",
                                                  "User-Agent": f"OptimaX/{E.VERSION}"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 — https-константа
                r.read(256)
            return False
        except (OSError, ValueError) as e:
            if log:
                log(f"[stats] {type(e).__name__}: {e}")
            if isinstance(e, urllib.error.HTTPError):
                return e.code == 429 or e.code >= 500
            # відповідь не дочекались — запис міг дійти, повтор дав би дубль; інша помилка — з'єднання не було
            return isinstance(e, urllib.error.URLError) and not isinstance(e.reason, TimeoutError)

    def job():
        for pause in (*RETRY_S, None):
            if not attempt() or pause is None:
                return
            time.sleep(pause)
    t = threading.Thread(target=job, daemon=True, name="optimax-stats")
    t.start()
    return t


def offer(main, kind: str, data: dict, log=None) -> None:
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
        send(p, log)
