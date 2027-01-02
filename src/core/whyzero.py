"""
OptimaX 7.7 — чому розумна оптимізація не дала приросту.

Голе «+0%» люди читають як «програма нічого не робить». Насправді нуль має причину, і її видно:
• щось у залізі чи Windows обмежує FPS сильніше за будь-які зміни Windows (пам'ять без XMP, одна планка, монітор
  у материнській платі, ноутбук від батареї чи з грою на вбудованій графіці…) — це знахідки «Перевірки збірки»
  (hardware.build_check), тут лише відбираємо ті, що впливають на FPS, і кажемо, скільки зазвичай дає виправлення;
• GPU-тест навантажує відеокарту, а більшість змін — для процесора й Windows: у такому тесті їх не видно, потрібен
  замір у грі, що впирається в процесор;
• обмежень не знайдено — ПК уже налаштований, і стеля змін Windows на ньому — кілька відсотків.

Лише логіка (без інтерфейсу): тексти — ключі wz.*; знахідки перевірки збірки — з їхніми власними заголовками.
Оцінки приросту — типові діапазони, а не обіцянка: у тексті так і сказано («зазвичай»).
"""
from __future__ import annotations

# що обмежує FPS -> типовий приріст після виправлення, % (None — не FPS, а плавність)
GAIN = {
    "laptop_gpu": "50–200",
    "display": "20–50",
    "mining": None,  # 7.8: виправити нічим — стелю пояснюємо окремим текстом (wz.limit_mining)
    "laptop_power": "10–30",
    "arrow_win": "6–30",
    "x3d_driver": "5–20",
    "zen_bp": "5–10",
    "channel": "10–30",
    "thermal": "5–30",
    "xmp": "5–20",
    "power": "5–15",
    "vbs": "2–10",
    "pcie": "2–10",
    "rebar": "2–10",
    "refresh": None,
}
# рівні знахідок, що означають «є що виправити» (VBS, Resizable BAR, Windows 10 на Ryzen і одна планка
# пам'яті в ноутбуці — як «info»)
LEVELS = {"warn": None, "info": ("vbs", "rebar", "zen_bp", "mining", "channel")}
MAX_ITEMS = 3
SMALL_GAIN = 3.0  # приріст, менший за це (%), теж пояснюємо: «+1,5%» сприймається як нуль
CPU_SIDE = ("perf", "svc", "lite", "visual")  # групи змін, що діють на процесор і Windows, а не на відеокарту


def needed(sm: dict) -> bool:
    """Чи пояснювати результат: «без змін» або доведений, але малий приріст."""
    if not isinstance(sm, dict):
        return False
    if sm.get("result") in ("same", "blind"):  # 7.8: blind — тест не бачить різниці, тим паче пояснити
        return True
    d = (sm.get("delta") or {}).get("avg")
    return sm.get("result") == "better" and isinstance(d, (int, float)) and 0 <= d < SMALL_GAIN


def limiters(checks, applied=()) -> list:
    """Знахідки перевірки збірки, що обмежують FPS, від найсильнішої. -> [{id, title, gain}]
    applied — зміни, що вже діють: перевірку збірки рахували до розумної оптимізації, і знахідка, яку виправляє саме
    така зміна (VBS, «Режим живлення»), уже не актуальна (аудит 7.7)."""
    order = {cid: i for i, cid in enumerate(GAIN)}
    out = []
    for c in checks or []:
        if not isinstance(c, dict) or c.get("id") not in GAIN:
            continue
        fix = c.get("fix")
        if isinstance(fix, (list, tuple)) and len(fix) == 2 and fix[0] == "tweak" and fix[1] in applied:
            continue
        lvl = c.get("level")
        if lvl not in LEVELS or (LEVELS[lvl] is not None and c["id"] not in LEVELS[lvl]):
            continue
        if any(x["id"] == c["id"] for x in out):
            continue
        out.append({"id": c["id"], "title": str(c.get("title") or c["id"])[:120], "gain": GAIN[c["id"]]})
    return sorted(out, key=lambda x: order[x["id"]])[:MAX_ITEMS]


def first(checks, applied=(), skip=()) -> list:
    """7.10: «Спершу головне» — те, що обмежує FPS сильніше за всі зміни Windows, показуємо ДО них. Лише знахідки з
    оцінкою приросту й без VBS: радити вимкнути захист як «головне» не можна.
    skip — ті, що людина вже вирішила не виправляти. -> [{id, title, gain, detail, fix}]"""
    by = {c["id"]: c for c in reversed(checks or []) if isinstance(c, dict) and c.get("id") in GAIN}
    return [dict(x, detail=str(by[x["id"]].get("detail") or ""), fix=by[x["id"]].get("fix"))
            for x in limiters(checks, applied) if x["gain"] and x["id"] != "vbs" and x["id"] not in skip]


def gpu_bound(sm: dict, groups: dict) -> bool:
    """GPU-тест, а більшість заміряних змін — для процесора й Windows. groups: id зміни -> група каталогу."""
    if sm.get("provider") != "gpu":
        return False
    measured = [i for i in sm.get("measured") or [] if i in groups]
    cpu = [i for i in measured if groups[i] in CPU_SIDE]
    return bool(measured) and len(cpu) * 2 >= len(measured)


def explain(sm: dict, checks, groups: dict, applied=()) -> list:
    """-> [{kind: limit|gpu_bound|tuned, ...}] — від найважливішого; [] — пояснювати нічого.
    checks порожні — перевірки збірки ще не було: тоді й не стверджуємо, що «ПК уже налаштований» (аудит 7.7)."""
    if not needed(sm):
        return []
    out = [dict(kind="limit", **x) for x in limiters(checks, applied)]
    if gpu_bound(sm, groups or {}):
        out.append({"kind": "gpu_bound"})
    if checks and not any(x["kind"] == "limit" for x in out):
        out.append({"kind": "tuned"})
    return out


def text(items: list, tr) -> str:
    """Готовий текст для вікна результату (tr — i18n.tr)."""
    if not items:
        return ""
    lines = [tr("wz.head")]
    for x in items:
        if x["kind"] == "limit":
            key = "wz.limit_mining" if x["id"] == "mining" else "wz.limit" if x["gain"] else "wz.limit_smooth"
            lines.append("• " + tr(key, what=x["title"], gain=x["gain"] or ""))
        else:
            lines.append("• " + tr(f"wz.{x['kind']}"))
    return "\n".join(lines)
