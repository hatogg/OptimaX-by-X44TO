"""
OptimaX — «Що нового» після оновлення: коротко й простими словами, один раз для кожної нової версії.
Під час першого встановлення вікно не показується — людина ще не знає, що було «до».
"""
from __future__ import annotations

import engine as E
import features as F

# версія -> ключі рядків (lang_life.py); у вікні — у такому порядку
# 7.4.2: канал новин OptimaX — запрошення у вікні «Що нового» після оновлення (адреса лише звідси, не з даних)
TELEGRAM_URL = "https://t.me/OptimaX_by_X44TO"

NOTES = {
    # 7.9.0 — відгуки користувачів і UnhobbleX
    "7.9.0": ["wn.790.laptop", "wn.790.look", "wn.790.left", "wn.790.plan", "wn.790.ryzen",
              "wn.790.timer", "wn.790.stream", "wn.790.vivid",
              "wn.790.physx", "wn.790.cpu", "wn.790.irq", "wn.790.pick",
              "wn.790.sound", "wn.790.acgame", "wn.790.mice", "wn.790.report", "wn.790.merge", "wn.790.langs",
              "wn.790.defender", "wn.790.audit"],
    # 7.8.0 — ігри: FPS з генерацією кадрів, чесні фризи, античит, сервер гри, монітор, Windows Update, графіка ігор
    "7.8.0": ["wn.780.fg", "wn.780.stutter", "wn.780.ac", "wn.780.ping", "wn.780.wu", "wn.780.screen",
              "wn.780.presets", "wn.780.fso", "wn.780.tools",
              "wn.780.route", "wn.780.smart", "wn.780.autogames",
              "wn.780.cod", "wn.780.modes"],
    # 7.7.1 — звіт 7.7.0 (ноутбук, −43% після розумної оптимізації): план ноутбука без HOT, автовідкат, нестабільні
    # заміри
    "7.7.1": ["wn.771.laptop", "wn.771.revert", "wn.771.unstable"],
    # 7.7.0 — чесний результат і реальний приріст: ноутбуки, пояснення нуля, пресети ігор, нові Intel / Ryzen
    "7.7.0": ["wn.770.laptop", "wn.770.why", "wn.770.presets", "wn.770.cpu", "wn.770.mining",
              "wn.770.plan"],
    # 7.6.0 — «Еко» / «Продуктивність» для роботи від зарядної станції чи ДБЖ (ідея користувача)
    "7.6.0": ["wn.760.tools", "wn.760.ready", "wn.760.fps", "wn.760.game", "wn.760.eco", "wn.760.quick",
              "wn.760.honest", "wn.760.plan", "wn.760.ui"],
    # 7.5.3 — розумна оптимізація не зупиняється через одну зміну; детальний журнал і кнопка «Копіювати журнал»
    "7.5.3": ["wn.753.smart", "wn.753.verdict", "wn.753.laptop", "wn.753.log", "wn.753.setup"],
    # 7.5.2 — сніг узимку, розумна оптимізація на AMD, тест клавіатури, миші на приймачах VXE / ATK, драйвер
    "7.5.2": ["wn.752.snow", "wn.752.smart", "wn.752.keys", "wn.752.mouse", "wn.752.driver"],
    # 7.5.1 — AMD Ryzen (живлення під платформу) + повний аудит коду: безпека тестів, чесні результати, розгін GPU,
    # журнал відкату, залізо
    "7.5.1": ["wn.751.ryzen", "wn.751.safe", "wn.751.honest", "wn.751.hw", "wn.751.smooth"],
    # 7.5.0 — готовність до античитів, профілі стабільності, профілі драйвера NVIDIA + GPU-тест розумної оптимізації
    "7.5.0": ["wn.750.gpu", "wn.750.ac", "wn.750.stab", "wn.750.nv"],
    # 7.4.2 — Telegram-канал OptimaX (запрошення — у самому вікні, ключ wn.tg)
    "7.4.2": ["wn.742.tg"],
    # 7.4.1 — переривання: різні ядра відеокарті й миші, без ядра 0 і E-ядер, запобіжник для малих процесорів
    "7.4.1": ["wn.741.irq"],
    # 7.3.0 — миші й клавіатури, Rust, оверлей, «що реально дало», winget + виправлення 7.2.2
    # 7.4.0 (бета 7.4.0-beta.1 — того ж дня): балансувальник, ядро для миші, час завантаження, DPC/ISR на Rust
    # 7.3.0 окремо не випускалася: її новини теж тут, інакше з 7.2.1 їх не побачив би ніхто
    "7.4.0": ["wn.740b.mice3", "wn.740b.prio", "wn.740b.balance", "wn.730.irq", "wn.740b.usb", "wn.740b.boot",
              "wn.740b.amd", "wn.740b.overlay", "wn.740.keys", "wn.730.real", "wn.740b.license"],
    "7.3.0": ["wn.740.mice", "wn.740.mouse_set", "wn.740.keys", "wn.730.irq", "wn.740.rust", "wn.730.real",
              "wn.730.profile", "wn.722.legion", "wn.722.cfg"],
    # 7.2.1 — портативні консолі (ROG Ally та інші) і повернення з простого вигляду
    "7.2.1": ["wn.721.handheld", "wn.721.simple"],
    # 7.2.0 — GPU-Z, датчики, профілі ігор, миша, winget, канал оновлень
    "7.2.0": ["wn.720.gpuz", "wn.720.sensors", "wn.720.gameprof", "wn.720.mouse", "wn.720.winget",
              "wn.720.channel"],
    # 7.1.1 — виправлення за аудитом коду: безпека, чесні заміри, відеокарта, швидкодія
    "7.1.1": ["wn.711.safety", "wn.711.fps", "wn.711.gpu", "wn.711.fast"],
    # 7.1.0 — аналоги CPU-Z і CrystalDiskInfo + виправлення 7.0.1 (окремо не випускалася)
    "7.1.0": ["wn.710.cpuz", "wn.710.disks", "wn.701.rebar", "wn.701.smart", "wn.701.nic"],
    # 7.0.0 — перший реліз після 6.15: новий вигляд + головне з 6.16 і 6.17 (окремо не випускалися)
    "7.0.0": ["wn.700.design", "wn.616.health", "wn.617.safety", "wn.617.honest"],
    "6.17": ["wn.617.safety", "wn.617.honest", "wn.617.tweaks"],
    "6.16": ["wn.616.health", "wn.616.fix"],
    "6.15": ["wn.615.latency", "wn.615.gpu"],
    "6.14": ["wn.614.honest", "wn.614.stop", "wn.614.state", "wn.614.fast"],
    "6.13.1": ["wn.613.design", "wn.613.theme", "wn.613.memory"],  # 6.13 + виправлена заставка: новини ті самі
    "6.13": ["wn.613.design", "wn.613.theme", "wn.613.memory"],
    "6.12": ["wn.612.freeze", "wn.612.deep"],
    "6.11": ["wn.611.menu", "wn.611.catalog", "wn.611.oc", "wn.611.support"],
    "6.10.1": ["wn.6101.menu", "wn.6101.setup"],
    "6.10": ["wn.610.temp", "wn.610.gpu", "wn.610.info"],
    "6.9": ["wn.69.honest", "wn.69.removed", "wn.69.rollback", "wn.69.fast"],
    "6.8.1": ["wn.681.nvpair", "wn.681.check"],
    "6.8": ["wn.68.hwc", "wn.68.overlay", "wn.68.gpu", "wn.68.buy", "wn.68.diag"],
    "6.7": ["wn.67.safe", "wn.67.portable", "wn.67.fast"],
    "6.6": ["wn.66.crash", "wn.66.library", "wn.66.simple", "wn.66.phone", "wn.66.transfer", "wn.66.bug"],
    "6.5": ["wn.65.renderer", "wn.65.check", "wn.65.diag", "wn.65.booster"],
}


def notes(version: str = None) -> list:
    return list(NOTES.get(version or E.VERSION, []))


def pending() -> str:
    """Версія, про яку ще не розповіли, або "". Під час першого запуску — просто запам'ятовує поточну."""
    seen = F.CFG["seen_version"]
    if seen == E.VERSION:
        return ""
    if F.CFG["first_run"] or not notes():
        F.CFG["seen_version"] = E.VERSION
        return ""
    return E.VERSION


def mark_seen() -> None:
    F.CFG["seen_version"] = E.VERSION
