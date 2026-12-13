"""OptimaX 7.8 — рядки інтерфейсу (ac). Кожен ключ: (українська, English)."""

STRINGS = {
    # опис античиту гри (anticheat.py)
    "v78ac.label": ("Античит: {name}", "Anti-cheat: {name}"),
    "v78ac.kernel": ("рівня ядра", "kernel-level"),
    "v78ac.kernel_maybe": ("можливо рівня ядра", "possibly kernel-level"),
    "v78ac.cautious": ("обережний режим", "cautious mode"),
    "v78ac.how.files": ("Знайдено за файлами античиту в папці гри.",
                        "Found by the anti-cheat files in the game folder."),
    "v78ac.how.services": ("Служба античиту запустилася разом із грою.",
                           "The anti-cheat service started together with the game."),
    "v78ac.how.known": ("Зі списку відомих ігор OptimaX (звірено {date}).",
                        "From OptimaX's list of known games (checked {date})."),
    "v78ac.how.path": ("Гра Riot Games: її захищає Riot Vanguard (драйвер стоїть у системі, а не в папці гри).",
                       "A Riot Games title: it is protected by Riot Vanguard (the driver is installed in the system, "
                       "not in the game folder)."),
    "v78ac.tip_strict": (
        "Обережний режим: OptimaX не змінює пріоритет, потоки (ядра процесора) і режим ефективності (EcoQoS) процесу "
        "гри та не закриває процесів античиту — суворий античит може вважати це втручанням. Схема живлення, пауза "
        "служб Windows, таймер і очищення пам'яті працюють як завжди. Оверлей FPS — звичайне вікно поверх гри, у гру "
        "нічого не вбудовується.",
        "Cautious mode: OptimaX does not change the priority, threads (CPU cores) or efficiency mode (EcoQoS) of the "
        "game process and never closes anti-cheat processes — a strict anti-cheat may treat that as tampering. The "
        "power plan, the Windows services pause, the timer and memory cleanup work as usual. The FPS overlay is an "
        "ordinary window on top of the game; nothing is injected into the game."),
    "v78ac.tip_normal": (
        "Цей античит дозволяє звичайний режим: OptimaX працює з грою як завжди. Процесів античиту OptimaX не "
        "закриває, у гру нічого не вбудовує.",
        "This anti-cheat allows the normal mode: OptimaX works with the game as usual. It never closes anti-cheat "
        "processes and injects nothing into the game."),
    # журнал режиму гри й профілів
    "v78ac.log_skip": ("  🛡 {game} — {ac}: пріоритет і потоки процесу гри не змінюю",
                       "  🛡 {game} — {ac}: the game process priority and threads are left as is"),
    "v78ac.log_boost": ("  🛡 {game} — {ac}: пріоритет процесу гри не змінюю (схема живлення, служби й таймер — "
                        "як завжди)",
                        "  🛡 {game} — {ac}: the game process priority is left as is (power plan, services and timer "
                        "as usual)"),
    "v78ac.log_cores": ("  🛡 {game} — {ac}: ядра процесу гри не змінюю",
                        "  🛡 {game} — {ac}: the game process cores are left as is"),
    "v78ac.log_kill": ("  🛡 {exe}: процес античиту — не закриваю", "  🛡 {exe}: an anti-cheat process — not closed"),
    "v78ac.log_found": ("  🛡 {game} — {ac} (служба запустилася разом із грою)",
                        "  🛡 {game} — {ac} (the service started together with the game)"),
    "v78ac.toast_found": ("{game} — {ac}", "{game} — {ac}"),
    # «Мої ігри»: високий пріоритет (IFEO) для гри із суворим античитом (аудит 7.8)
    "v78ac.prio_off": ("Високий пріоритет недоступний: {ac}. OptimaX не змінює пріоритет процесу такої гри.",
                       "High priority is not available: {ac}. OptimaX does not change the priority of such a game's "
                       "process."),
    # вікно «Профіль гри»
    "v78ac.prof_off": ("Недоступно для цієї гри: {ac} — суворий античит. Щоб не ризикувати вильотом чи баном, OptimaX "
                       "не змінює пріоритет і потоки процесу гри (обережний режим). Решта профілю діє.",
                       "Not available for this game: {ac} is a strict anti-cheat. To avoid crashes or bans, OptimaX "
                       "does not change the game process priority or threads (cautious mode). The rest of the "
                       "profile still applies."),
}
