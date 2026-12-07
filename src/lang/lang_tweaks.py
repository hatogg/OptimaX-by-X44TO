"""OptimaX — назви й описи оптимізацій: (uk назва, uk опис, ru назва, ru опис, en назва, en опис)."""

TEXTS = {
    # ── Процесор і пам'ять ──
    "ultimate_power": (
        "Максимальний план живлення (Ultimate Performance)",
        "Прихований план Windows: вимикає енергозбереження процесора й тримає максимальну частоту.",
        "Максимальный план питания (Ultimate Performance)",
        "Скрытый план Windows: отключает энергосбережение процессора и держит максимальную частоту.",
        "Ultimate Performance power plan",
        "Hidden Windows plan: turns off CPU power saving and keeps clocks at maximum."),
    "processor_idle": (
        "Заборонити простій процесора (C-states)",
        "Процесор не засинає між завданнями — швидший вихід із простою, але більше тепла. На процесорах із Turbo "
        "Boost / PBO та SMT це може знизити частоту під навантаженням, тож лише вручну й з перевіркою «до/після».",
        "Запретить простой процессора (C-states)",
        "Процессор не засыпает между задачами — быстрее выход из простоя, но больше тепла. На процессорах с Turbo "
        "Boost / PBO и SMT это может снизить частоту под нагрузкой, поэтому только вручную и с проверкой «до/после».",
        "Disable processor idle (C-states)",
        "The CPU never naps between tasks — faster wake-up from idle, but more heat. On CPUs with Turbo Boost / PBO "
        "and SMT it can lower clocks under load, so manual only, with a before/after check."),
    "core_parking": (
        "Вимкнути паркування ядер",
        "Усі ядра завжди активні й не витрачають час на «пробудження».",
        "Отключить парковку ядер",
        "Все ядра всегда активны и не тратят время на «пробуждение».",
        "Disable core parking",
        "All cores stay awake and never waste time waking up."),
    "power_throttling": (
        "Вимкнути Power Throttling",
        "Windows не обмежує частоту процесора для фонових програм.",
        "Отключить Power Throttling",
        "Windows не ограничивает частоту процессора для фоновых программ.",
        "Disable Power Throttling",
        "Windows stops capping CPU speed for background apps."),
    "turbo_aggressive": (
        "Агресивний Turbo Boost",
        "Процесор швидше й частіше піднімає частоту до максимальної.",
        "Агрессивный Turbo Boost",
        "Процессор быстрее и чаще поднимает частоту до максимальной.",
        "Aggressive Turbo Boost",
        "The CPU ramps up to its top clocks faster and more often."),
    "min_cpu_state": (
        "Мінімальний стан процесора 100%",
        "Частота не опускається нижче базової — серверні Xeon перестають «засинати» в іграх.",
        "Минимальное состояние процессора 100%",
        "Частота не опускается ниже базовой — серверные Xeon перестают «засыпать» в играх.",
        "100% minimum processor state",
        "Clocks never drop below base — server Xeons stop dozing off in games."),
    "lock_power": (
        "Закріпити план живлення",
        "Драйвери й оновлення Windows не зможуть непомітно змінити ваш план живлення.",
        "Закрепить план питания",
        "Драйверы и обновления Windows не смогут незаметно сменить ваш план питания.",
        "Lock the power plan",
        "Drivers and Windows updates can't quietly switch your power plan."),
    "cpu_scheduling": (
        "Пріоритет активного вікна",
        "Повертає стандартну для Windows перевагу програмі на передньому плані (те саме, що «Програми» в "
        "параметрах швидкодії), якщо її змінили інші оптимізатори. На чистій Windows різниці майже немає.",
        "Приоритет активного окна",
        "Возвращает стандартное для Windows преимущество программе на переднем плане (то же, что «Программы» в "
        "параметрах быстродействия), если его изменили другие оптимизаторы. На чистой Windows разницы почти нет.",
        "Foreground window priority",
        "Restores the standard Windows boost for the app in front (same as “Programs” in Performance Options) if "
        "another optimizer changed it. On a clean Windows there's almost no difference."),
    "rt_boost": (
        "Real-Time Thread Boost",
        "Активна програма отримує максимальний пріоритет без витіснення фоновими задачами.",
        "Real-Time Thread Boost",
        "Активная программа получает максимальный приоритет без вытеснения фоновыми задачами.",
        "Real-Time Thread Boost",
        "The active app gets top priority and isn't pushed aside by background tasks."),
    "system_responsiveness": (
        "Віддати ресурси іграм (System Responsiveness)",
        "Мультимедійний планувальник (MMCSS) резервує фоновим задачам 10% процесора замість 20% і дає потокам ігор, "
        "що реєструються в ньому, вищий пріоритет. Діє лише на такі потоки (звук, частина ігор), а не на всю гру.",
        "Отдать ресурсы играм (System Responsiveness)",
        "Мультимедийный планировщик (MMCSS) резервирует фоновым задачам 10% процессора вместо 20% и даёт потокам "
        "игр, которые в нём регистрируются, более высокий приоритет. Действует только на такие потоки (звук, часть "
        "игр), а не на всю игру.",
        "Give resources to games (System Responsiveness)",
        "The multimedia scheduler (MMCSS) reserves 10% of the CPU for background tasks instead of 20% and gives game "
        "threads registered with it a higher priority. It affects only such threads (audio, some games), not the "
        "whole game."),
    "registry_boost": (
        "Ядро Windows завжди в пам'яті",
        "Код ядра й драйверів не вивантажується на диск — менші затримки.",
        "Ядро Windows всегда в памяти",
        "Код ядра и драйверов не выгружается на диск — меньше задержки.",
        "Keep the Windows kernel in memory",
        "Kernel and driver code is never paged to disk — lower latency."),
    "optimize_pagefile": (
        "Фіксований файл підкачки (4–8 ГБ)",
        "Без фрагментації й затримок на розширення. Лише для ПК з 32 ГБ і більше: з меншим обсягом важкій грі може "
        "забракнути пам'яті.",
        "Фиксированный файл подкачки (4–8 ГБ)",
        "Без фрагментации и задержек на расширение. Только для ПК с 32 ГБ и больше: с меньшим объёмом тяжёлой игре может "
        "не хватить памяти.",
        "Fixed page file (4–8 GB)",
        "No fragmentation or resize stalls. Only for PCs with 32 GB or more: with less, a heavy game can run out of "
        "memory."),

    # ── Ігри ──
    "gpu_hw_scheduling": (
        "Апаратне планування GPU (HAGS)",
        "Відеокарта сама керує чергою команд — менша затримка. Потрібне для DLSS Frame Generation.",
        "Аппаратное планирование GPU (HAGS)",
        "Видеокарта сама управляет очередью команд — меньше задержка. Нужно для DLSS Frame Generation.",
        "Hardware-accelerated GPU scheduling (HAGS)",
        "The GPU manages its own command queue — lower latency. Required for DLSS Frame Generation."),
    "game_mode_on": (
        "Увімкнути ігровий режим Windows",
        "Гра отримує пріоритет, а оновлення Windows не встановлюються під час гри.",
        "Включить игровой режим Windows",
        "Игра получает приоритет, а обновления Windows не устанавливаются во время игры.",
        "Turn on Windows Game Mode",
        "The game gets priority and Windows Update stays out of the way while you play."),
    "disable_xbox_gamebar": (
        "Вимкнути Xbox Game Bar і запис",
        "Прибирає фоновий оверлей і запис DVR — менша затримка введення. Win+G більше не працюватиме.",
        "Отключить Xbox Game Bar и запись",
        "Убирает фоновый оверлей и запись DVR — меньше задержка ввода. Win+G больше не будет работать.",
        "Turn off Xbox Game Bar and recording",
        "Removes the background overlay and DVR capture — less input lag. Win+G will stop working."),
    "fso_global": (
        "Вимкнути Fullscreen Optimizations для всіх ігор",
        "Справжній повноекранний режим замість «гібридного» — у частині ігор менше затримки.",
        "Отключить Fullscreen Optimizations для всех игр",
        "Настоящий полноэкранный режим вместо «гибридного» — в части игр меньше задержка.",
        "Disable fullscreen optimizations for all games",
        "True exclusive fullscreen instead of the hybrid mode — lower latency in some games."),
    "windowed_opt": (
        "Оптимізація ігор у вікні",
        "Сучасна flip-модель для ігор у вікні та без рамки: менша затримка й підтримка VRR.",
        "Оптимизация игр в окне",
        "Современная flip-модель для игр в окне и без рамки: меньше задержка и поддержка VRR.",
        "Optimizations for windowed games",
        "Modern flip model for windowed and borderless games: lower latency and VRR support."),
    "timer_resolution": (
        "Точний таймер 0.5 мс",
        "Windows 11: таймер 0.5 мс для всієї системи, поки працює OptimaX — точніші Sleep і обмежувачі кадрів, "
        "рівніший frametime у грі з лімітом FPS. DPC-затримку не зменшує. На Windows 10 (2004+) запит таймера діє "
        "лише на програму, що його зробила, тож там цієї зміни немає.",
        "Точный таймер 0.5 мс",
        "Windows 11: таймер 0.5 мс для всей системы, пока работает OptimaX — точнее Sleep и ограничители кадров, "
        "ровнее frametime в игре с лимитом FPS. DPC-задержку не уменьшает. На Windows 10 (2004+) запрос таймера "
        "действует только на программу, которая его сделала, поэтому там этого изменения нет.",
        "Precise 0.5 ms timer",
        "Windows 11: a 0.5 ms timer for the whole system while OptimaX runs — more precise Sleep and frame limiters, "
        "smoother frame times with an FPS cap. It does not lower DPC latency. On Windows 10 (2004+) a timer request "
        "only affects the app that made it, so this change isn't offered there."),
    "dynamic_tick": (
        "Вимкнути Dynamic Tick",
        "Таймер тікає рівно, без пропусків тіків у простої. Microsoft описує цей параметр як налагоджувальний, "
        "відтворюваних замірів користі немає, а ноутбук у простої витрачає більше енергії. Лише вручну й з "
        "перевіркою «до/після».",
        "Отключить Dynamic Tick",
        "Таймер тикает ровно, без пропуска тиков в простое. Microsoft описывает этот параметр как отладочный, "
        "воспроизводимых замеров пользы нет, а ноутбук в простое тратит больше энергии. Только вручную и с "
        "проверкой «до/после».",
        "Disable Dynamic Tick",
        "The timer ticks steadily instead of skipping ticks when idle. Microsoft documents this setting for "
        "debugging, there are no reproducible measurements of a benefit, and an idle laptop uses more power. Manual "
        "only, with a before/after check."),
    "hpet_tsc": (
        "Примусовий HPET + синхронізація TSC",
        "Апаратний лічильник часу. На одних ПК стабілізує frametime, на інших знижує FPS — перевірте у своїх іграх.",
        "Принудительный HPET + синхронизация TSC",
        "Аппаратный счётчик времени. На одних ПК стабилизирует frametime, на других снижает FPS — проверьте в "
        "своих играх.",
        "Forced HPET + TSC sync",
        "A hardware time counter. Steadier frame times on some PCs, lower FPS on others — test in your games."),
    "disable_mouse_accel": (
        "Вимкнути прискорення миші",
        "Курсор рухається лінійно: кожен міліметр руху — однакова відстань на екрані.",
        "Отключить ускорение мыши",
        "Курсор двигается линейно: каждый миллиметр движения — одинаковое расстояние на экране.",
        "Turn off mouse acceleration",
        "Linear cursor movement: every millimeter of motion covers the same distance on screen."),

    # ── Залізо і драйвери ──
    "hybrid_cores": (
        "Ігри на P-ядрах (Intel 12–14, Core Ultra)",
        "Windows віддає ігри продуктивним ядрам, а не енергоефективним; P-ядра не паркуються.",
        "Игры на P-ядрах (Intel 12–14, Core Ultra)",
        "Windows отдаёт игры производительным ядрам, а не энергоэффективным; P-ядра не паркуются.",
        "Games on P-cores (Intel 12th–14th gen, Core Ultra)",
        "Windows sends games to performance cores instead of efficiency cores; P-cores never park."),
    "msi_gpu": (
        "MSI Mode для відеокарти",
        "Переривання відеокарти через повідомлення — менша затримка. Окремі пристрої — у розділі «Залізо».",
        "MSI Mode для видеокарты",
        "Прерывания видеокарты через сообщения — меньше задержка. Отдельные устройства — в разделе «Железо».",
        "MSI Mode for the graphics card",
        "Message-signaled interrupts for the GPU — lower latency. Other devices are under Hardware."),
    "nvidia_telemetry": (
        "Вимкнути телеметрію NVIDIA",
        "Служба й задачі збору даних драйвера NVIDIA. На роботу відеокарти не впливає.",
        "Отключить телеметрию NVIDIA",
        "Служба и задачи сбора данных драйвера NVIDIA. На работу видеокарты не влияет.",
        "Turn off NVIDIA telemetry",
        "The NVIDIA driver's data collection service and tasks. Doesn't affect the GPU."),
    "amd_ulps": (
        "Вимкнути AMD ULPS",
        "Наднизьке енергоспоживання Radeon іноді спричиняє статтери й чорний екран — вимикаємо.",
        "Отключить AMD ULPS",
        "Сверхнизкое энергопотребление Radeon иногда вызывает статтеры и чёрный экран — отключаем.",
        "Turn off AMD ULPS",
        "Radeon ultra-low power state sometimes causes stutter and black screens — turning it off."),
    "disable_vbs": (
        "Вимкнути ізоляцію ядра (VBS / HVCI)",
        "+5–15% FPS на частині систем. Захист від вразливих драйверів буде вимкнено.",
        "Отключить изоляцию ядра (VBS / HVCI)",
        "+5–15% FPS на части систем. Защита от уязвимых драйверов будет отключена.",
        "Turn off core isolation (VBS / HVCI)",
        "+5–15% FPS on some systems. Protection against vulnerable drivers will be off."),
    "pcie_aspm": (
        "Вимкнути енергозбереження PCIe",
        "Відеокарта й NVMe не переходять у режим економії — менше мікрофризів.",
        "Отключить энергосбережение PCIe",
        "Видеокарта и NVMe не переходят в режим экономии — меньше микрофризов.",
        "Turn off PCIe power saving",
        "The GPU and NVMe drives never enter power saving — fewer micro-stutters."),
    "usb_suspend": (
        "Вимкнути призупинення USB",
        "USB-гарнітури, ЦАП, хаби й інші пристрої не «засинають» і не відвалюються. Мишу й клавіатуру Windows і так "
        "не призупиняє.",
        "Отключить приостановку USB",
        "USB-гарнитуры, ЦАП, хабы и другие устройства не «засыпают» и не отваливаются. Мышь и клавиатуру Windows и "
        "так не приостанавливает.",
        "Turn off USB selective suspend",
        "USB headsets, DACs, hubs and other devices stop sleeping and dropping out. Windows never suspends mice and "
        "keyboards anyway."),

    # ── Мережа ──
    "optimize_network": (
        "Оптимізація TCP/IP і DNS",
        "TCPNoDelay, більший кеш DNS, автоналаштування вікна, RSS, DCA і скидання кешу DNS.",
        "Оптимизация TCP/IP и DNS",
        "TCPNoDelay, больший кэш DNS, автонастройка окна, RSS, DCA и сброс кэша DNS.",
        "TCP/IP and DNS optimization",
        "TCPNoDelay, a bigger DNS cache, window auto-tuning, RSS, DCA and a DNS flush."),
    "disable_nagle": (
        "Вимкнути алгоритм Nagle",
        "Nagle склеює дрібні TCP-пакети. Допомагає іграм, що працюють через TCP (WoW та інші MMO); шутерам на UDP "
        "(CS2, Valorant) нічого не дає. Вимикається для кожного адаптера.",
        "Отключить алгоритм Nagle",
        "Nagle склеивает мелкие TCP-пакеты. Помогает играм, работающим через TCP (WoW и другие MMO); шутерам на UDP "
        "(CS2, Valorant) ничего не даёт. Отключается для каждого адаптера.",
        "Turn off Nagle's algorithm",
        "Nagle bundles small TCP packets. It helps games that use TCP (WoW and other MMOs); shooters on UDP "
        "(CS2, Valorant) gain nothing. Turned off per adapter."),
    "network_stack_boost": (
        "Прискорення мережевого стеку",
        "Обробка пакетів на всіх ядрах, дані одразу в кеш процесора, розвантаження TCP на мережеву карту.",
        "Ускорение сетевого стека",
        "Обработка пакетов на всех ядрах, данные сразу в кэш процессора, разгрузка TCP на сетевую карту.",
        "Network stack boost",
        "Packet processing on all cores, data straight to CPU cache, TCP offload to the network card."),
    "network_throttling": (
        "Прибрати обмеження мережі",
        "Windows більше не притримує мережу заради мультимедіа.",
        "Убрать ограничение сети",
        "Windows больше не придерживает сеть ради мультимедиа.",
        "Remove network throttling",
        "Windows stops holding back the network for multimedia."),
    "network_packet_opt": (
        "Compound TCP",
        "Ефективніше використання каналу; ECN вимкнено для сумісності з більшістю роутерів.",
        "Compound TCP",
        "Эффективнее использует канал; ECN отключён для совместимости с большинством роутеров.",
        "Compound TCP",
        "Uses bandwidth more efficiently; ECN is off for compatibility with most routers."),
    "hdd_no_sleep": (
        "Не зупиняти жорсткий диск (HDD)",
        "Windows зупиняє HDD після простою, а гра, що посеред раунду дочитує файли, чекає 1–3 с, поки він розкрутиться.",
        "Не останавливать жёсткий диск (HDD)",
        "Windows останавливает HDD после простоя, а игра, дочитывающая файлы посреди раунда, ждёт 1–3 с, пока он раскрутится.",
        "Keep hard drives (HDD) spinning",
        "Windows spins an idle HDD down, and a game loading files mid-round waits 1–3 s for it to spin back up."),
    "nic_power": (
        "Вимкнути енергозбереження мережевих адаптерів",
        "Energy Efficient Ethernet, Green Ethernet, економія Wi-Fi і вимкнення адаптера системою — менше пінгу й обривів.",
        "Отключить энергосбережение сетевых адаптеров",
        "Energy Efficient Ethernet, Green Ethernet, экономия Wi-Fi и отключение адаптера системой — меньше пинга и обрывов.",
        "Turn off network adapter power saving",
        "Energy Efficient Ethernet, Green Ethernet, Wi-Fi power saving and system power-off — lower ping, fewer drops."),
    "delivery_p2p": (
        "Не роздавати оновлення іншим ПК",
        "Windows не вивантажує оновлення іншим комп'ютерам в інтернеті — канал і диск вільні.",
        "Не раздавать обновления другим ПК",
        "Windows не отдаёт обновления другим компьютерам в интернете — канал и диск свободны.",
        "Don't share updates with other PCs",
        "Windows stops uploading updates to other computers online — your bandwidth and disk stay free."),
    "dns_winsock": (
        "Скинути DNS і Winsock",
        "Пересоздає мережевий стек — виправляє збої після VPN і антивірусів. Разова дія.",
        "Сбросить DNS и Winsock",
        "Пересоздаёт сетевой стек — исправляет сбои после VPN и антивирусов. Разовое действие.",
        "Reset DNS and Winsock",
        "Rebuilds the network stack — fixes problems after VPNs and antiviruses. One-time action."),

    # ── Ноутбук ──
    "laptop_ac_max": (
        "Максимум від розетки",
        "Коли ноутбук на зарядці — максимальна продуктивність і агресивний Turbo.",
        "Максимум от розетки",
        "Когда ноутбук на зарядке — максимальная производительность и агрессивный Turbo.",
        "Full speed when plugged in",
        "On the charger — maximum performance and aggressive Turbo."),
    "laptop_dc_save": (
        "Економія від батареї",
        "На батареї — без Turbo й з енергоефективним режимом, економія енергії з 30%. Плюс 1–2 години роботи.",
        "Экономия от батареи",
        "На батарее — без Turbo и в энергоэффективном режиме, экономия энергии с 30%. Плюс 1–2 часа работы.",
        "Save power on battery",
        "On battery — no Turbo, efficiency mode, battery saver from 30%. An extra 1–2 hours."),
    "cool_mode": (
        "Холодний режим",
        "Вимикає Turbo Boost і раніше вмикає вентилятори — мінус 10–20 °C майже без втрати FPS.",
        "Холодный режим",
        "Отключает Turbo Boost и раньше включает вентиляторы — минус 10–20 °C почти без потери FPS.",
        "Cool mode",
        "Turns off Turbo Boost and spins fans up earlier — 10–20 °C cooler with almost no FPS loss."),
    "standby_net_off": (
        "Без мережі уві сні",
        "Ноутбук перестає розряджатися в сумці: у сучасному режимі сну мережа вимикається.",
        "Без сети во сне",
        "Ноутбук перестаёт разряжаться в сумке: в современном режиме сна сеть отключается.",
        "No network during sleep",
        "Stops the laptop draining in your bag: network turns off in Modern Standby."),
    "wake_timers_off": (
        "Без пробудження таймерами",
        "Оновлення й задачі не будять ноутбук на батареї.",
        "Без пробуждения таймерами",
        "Обновления и задачи не будят ноутбук на батарее.",
        "No wake timers",
        "Updates and tasks won't wake the laptop on battery."),

    # ── Легкість ──
    "visual_fx_perf": (
        "Ефекти на швидкодію",
        "Без анімацій, тіней і прозорості вікон — як «Найкраща швидкодія», але з гладкими шрифтами.",
        "Эффекты на быстродействие",
        "Без анимаций, теней и прозрачности окон — как «Наилучшее быстродействие», но с гладкими шрифтами.",
        "Visual effects for speed",
        "No animations, shadows or window transparency — like “Best performance” but with smooth fonts."),
    "transparency_off": (
        "Вимкнути прозорість",
        "Панель завдань і меню без ефекту скла — менше навантаження на слабку графіку.",
        "Отключить прозрачность",
        "Панель задач и меню без эффекта стекла — меньше нагрузка на слабую графику.",
        "Turn off transparency",
        "Taskbar and menus without the glass effect — less load on weak graphics."),
    "bg_apps_off": (
        "Заборонити фонові додатки",
        "Додатки з Microsoft Store не працюють у фоні. Сповіщення від них можуть приходити пізніше.",
        "Запретить фоновые приложения",
        "Приложения из Microsoft Store не работают в фоне. Уведомления от них могут приходить позже.",
        "Block background apps",
        "Microsoft Store apps don't run in the background. Their notifications may arrive later."),
    "widgets_off": (
        "Вимкнути віджети та новини",
        "Прибирає панель віджетів (Windows 11) і «Новини та інтереси» (Windows 10).",
        "Отключить виджеты и новости",
        "Убирает панель виджетов (Windows 11) и «Новости и интересы» (Windows 10).",
        "Turn off Widgets and news",
        "Removes the Widgets board (Windows 11) and News and interests (Windows 10)."),
    "edge_bg_off": (
        "Edge не працює у фоні",
        "Вимикає прискорений запуск і фоновий режим Edge — мінус кілька процесів і сотні МБ пам'яті.",
        "Edge не работает в фоне",
        "Отключает ускоренный запуск и фоновый режим Edge — минус несколько процессов и сотни МБ памяти.",
        "Stop Edge running in the background",
        "Turns off Edge startup boost and background mode — a few processes and hundreds of MB freed."),
    "sysmain_smart": (
        "Розумний SysMain",
        "На SSD вимикає SysMain (Superfetch), на HDD — залишає й налаштовує префетч, бо там він пришвидшує запуск.",
        "Умный SysMain",
        "На SSD отключает SysMain (Superfetch), на HDD — оставляет и настраивает префетч, потому что там он ускоряет "
        "запуск.",
        "Smart SysMain",
        "Turns SysMain (Superfetch) off on SSDs and tunes prefetch on HDDs, where it speeds up launches."),
    "defender_limit": (
        "Обмежити Defender до 20% процесора",
        "Захист працює, але сканування не гальмує ПК і запускається лише під час простою.",
        "Ограничить Defender до 20% процессора",
        "Защита работает, но сканирование не тормозит ПК и запускается только во время простоя.",
        "Limit Defender to 20% CPU",
        "Protection stays on, but scans don't slow the PC and only run when it's idle."),
    "startup_delay": (
        "Прибрати затримку автозапуску",
        "Програми з автозавантаження стартують одразу, без штучної паузи Windows.",
        "Убрать задержку автозапуска",
        "Программы из автозагрузки стартуют сразу, без искусственной паузы Windows.",
        "Remove startup delay",
        "Startup apps launch right away, without Windows' artificial pause."),

    # ── Конфіденційність ──
    "disable_telemetry": (
        "Вимкнути телеметрію й кейлогер",
        "Служби DiagTrack і dmwappushservice, збір введеного тексту й рукописного введення.",
        "Отключить телеметрию и кейлоггер",
        "Службы DiagTrack и dmwappushservice, сбор вводимого текста и рукописного ввода.",
        "Turn off telemetry and keylogger",
        "DiagTrack and dmwappushservice services, typing and inking data collection."),
    "disable_privacy": (
        "Вимкнути рекламу й профілювання",
        "Рекламний ідентифікатор і персоналізація за діагностичними даними.",
        "Отключить рекламу и профилирование",
        "Рекламный идентификатор и персонализация по диагностическим данным.",
        "Turn off ads and profiling",
        "Advertising ID and personalization based on diagnostic data."),
    "disable_telemetry_tasks": (
        "Вимкнути задачі телеметрії, Copilot і Recall",
        "14 задач планувальника збору даних, Copilot, аналіз Windows AI і Recall.",
        "Отключить задачи телеметрии, Copilot и Recall",
        "14 задач планировщика сбора данных, Copilot, анализ Windows AI и Recall.",
        "Turn off telemetry tasks, Copilot and Recall",
        "14 data-collection scheduled tasks, Copilot, Windows AI analysis and Recall."),
    "disable_spy_tasks": (
        "Вимкнути задачі стеження",
        "Карти, Family Safety, геолокація та фоновий брокер додатків.",
        "Отключить задачи слежки",
        "Карты, Family Safety, геолокация и фоновый брокер приложений.",
        "Turn off tracking tasks",
        "Maps, Family Safety, location and the background app broker."),

    # ── Система ──
    "disable_defender": (
        "Вимкнути Windows Defender",
        "Лише якщо встановлено інший антивірус. Інакше комп'ютер залишиться без захисту.",
        "Отключить Windows Defender",
        "Только если установлен другой антивирус. Иначе компьютер останется без защиты.",
        "Turn off Windows Defender",
        "Only if another antivirus is installed. Otherwise the PC is left unprotected."),
    "remove_onedrive": (
        "Видалити OneDrive",
        "Видаляє OneDrive, прибирає його з Провідника й блокує повторне встановлення.",
        "Удалить OneDrive",
        "Удаляет OneDrive, убирает его из Проводника и блокирует повторную установку.",
        "Remove OneDrive",
        "Uninstalls OneDrive, removes it from Explorer and blocks reinstallation."),
    "set_photo_viewer": (
        "Класичний переглядач фото",
        "Повертає швидкий «Перегляд фотографій Windows» для JPG, PNG, BMP, GIF і TIFF.",
        "Классический просмотрщик фото",
        "Возвращает быстрый «Просмотр фотографий Windows» для JPG, PNG, BMP, GIF и TIFF.",
        "Classic photo viewer",
        "Brings back the fast Windows Photo Viewer for JPG, PNG, BMP, GIF and TIFF."),

    # ── Служби ──
    "disable_services": (
        "Вимкнути зайві служби",
        "Вимикає служби Windows, які більшості не потрібні: телеметрія, звіти про помилки, факс, демо-режим, "
        "офлайн-карти, віддалений реєстр, геолокація, гаманець. Служби виробника ПК чи ноутбука, драйвери, античити "
        "й VPN не чіпаються.",
        "Отключить лишние службы",
        "Отключает службы Windows, которые большинству не нужны: телеметрия, отчёты об ошибках, факс, демо-режим, "
        "офлайн-карты, удалённый реестр, геолокация, кошелёк. Службы производителя ПК или ноутбука, драйверы, "
        "античиты и VPN не затрагиваются.",
        "Turn off unneeded services",
        "Turns off Windows services most people don't need: telemetry, error reporting, fax, retail demo, offline "
        "maps, remote registry, location, wallet. PC and laptop maker services, drivers, anti-cheats and VPNs are "
        "left alone."),
    "disable_search_index": (
        "Вимкнути індексування пошуку",
        "Диск не сканується у фоні. Пошук файлів через «Пуск» стане повільнішим.",
        "Отключить индексирование поиска",
        "Диск не сканируется в фоне. Поиск файлов через «Пуск» станет медленнее.",
        "Turn off search indexing",
        "The drive isn't scanned in the background. Searching files from Start gets slower."),

    # ── Місце на диску ──
    "compact_os": (
        "Стиснути Windows (Compact OS)",
        "Звільняє 2–4 ГБ на маленьких SSD й eMMC. Займає 10–30 хвилин, швидкість роботи майже не змінюється.",
        "Сжать Windows (Compact OS)",
        "Освобождает 2–4 ГБ на маленьких SSD и eMMC. Занимает 10–30 минут, скорость работы почти не меняется.",
        "Compress Windows (Compact OS)",
        "Frees 2–4 GB on small SSDs and eMMC. Takes 10–30 minutes; speed barely changes."),
    "hibernation_off": (
        "Вимкнути гібернацію",
        "Видаляє hiberfil.sys (розміром майже як ОЗУ). Зникне гібернація й швидкий запуск.",
        "Отключить гибернацию",
        "Удаляет hiberfil.sys (размером почти как ОЗУ). Пропадут гибернация и быстрый запуск.",
        "Turn off hibernation",
        "Deletes hiberfil.sys (nearly the size of your RAM). Hibernate and Fast Startup go away."),
    "reserved_storage_off": (
        "Вимкнути зарезервоване сховище",
        "Повертає ~7 ГБ, які Windows тримає для оновлень.",
        "Отключить зарезервированное хранилище",
        "Возвращает ~7 ГБ, которые Windows держит для обновлений.",
        "Turn off reserved storage",
        "Gives back the ~7 GB Windows keeps aside for updates."),

    # ── Обслуговування ──
    "memory_clean": (
        "Очистити оперативну пам'ять",
        "Звільняє кешовану пам'ять (standby і modified), як RAMMap. Ефект на кілька хвилин: Windows сама віддає цей "
        "кеш, щойно пам'яті бракує, а після очищення програми якийсь час відкриваються повільніше.",
        "Очистить оперативную память",
        "Освобождает кэшированную память (standby и modified), как RAMMap. Эффект на несколько минут: Windows сама "
        "отдаёт этот кэш, как только памяти не хватает, а после очистки программы какое-то время открываются медленнее.",
        "Clear RAM",
        "Frees cached memory (standby and modified) like RAMMap. The effect lasts minutes: Windows gives this cache "
        "back on its own as soon as memory runs short, and right after clearing apps open slower for a while."),
    "fix_errors": (
        "Перевірити диск (CHKDSK)",
        "Перевірка й виправлення файлової системи під час наступного завантаження.",
        "Проверить диск (CHKDSK)",
        "Проверка и исправление файловой системы при следующей загрузке.",
        "Check disk (CHKDSK)",
        "Checks and repairs the file system at the next restart."),
    "clean_invalid": (
        "Очистити дані пристроїв",
        "Повторно сканує пристрої: Windows прибирає записи тих, яких уже немає.",
        "Очистить данные устройств",
        "Заново сканирует устройства: Windows убирает записи тех, которых уже нет.",
        "Clean device data",
        "Rescans devices so Windows drops entries for ones that are gone."),
    "fix_drivers": (
        "Перевірити драйвери",
        "Показує в журналі пристрої, що працюють з помилкою.",
        "Проверить драйверы",
        "Показывает в журнале устройства, которые работают с ошибкой.",
        "Check drivers",
        "Lists devices with errors in the log."),
    "clean_registry": (
        "Очистити історію Провідника",
        "Недавні документи, «Виконати», історія адрес і UserAssist. Також скидає вигляд кожної папки (ShellBags). "
        "Для приватності — швидкості це не додає.",
        "Очистить историю Проводника",
        "Недавние документы, «Выполнить», история адресов и UserAssist. Также сбрасывает вид каждой папки (ShellBags). "
        "Для приватности — скорости это не добавляет.",
        "Clear Explorer history",
        "Recent documents, Run, typed paths and UserAssist. Also resets every folder's view (ShellBags). "
        "For privacy — it doesn't make the PC faster."),
    "clean_junk": (
        "Глибоке очищення сміття",
        "Кеш оновлень Windows, Edge і тимчасові файли — до хвилини. Старі копії оновлень (WinSxS) — окрема дія в "
        "«Очищенні», бо на ноутбуках триває довго.",
        "Глубокая очистка мусора",
        "Кэш обновлений Windows, Edge и временные файлы — до минуты. Старые копии обновлений (WinSxS) — отдельное "
        "действие в «Очистке», потому что на ноутбуках идёт долго.",
        "Deep junk cleanup",
        "Windows Update and Edge caches and temporary files, up to a minute. Old update copies (WinSxS) are a separate "
        "action under Cleanup because they take long on laptops."),

    # ── Вбудовані додатки ──
    "remove_3dbuilder": ("Видалити 3D Builder", "", "Удалить 3D Builder", "", "Remove 3D Builder", ""),
    "remove_camera": ("Видалити «Камеру»", "", "Удалить «Камеру»", "", "Remove Camera", ""),
    "remove_mail": ("Видалити «Пошту», «Календар» і «Карти»", "", "Удалить «Почту», «Календарь» и «Карты»", "",
                    "Remove Mail, Calendar and Maps", ""),
    "remove_money": ("Видалити «Фінанси» і «Спорт»", "", "Удалить «Финансы» и «Спорт»", "",
                     "Remove Money and Sports", ""),
    "remove_groove": ("Видалити Groove і «Кіно й ТБ»", "", "Удалить Groove и «Кино и ТВ»", "",
                      "Remove Groove and Movies & TV", ""),
    "remove_people": ("Видалити «Люди» й OneNote", "", "Удалить «Люди» и OneNote", "", "Remove People and OneNote", ""),
    "remove_phone": ("Видалити «Телефон» і «Фотографії»", "", "Удалить «Телефон» и «Фотографии»", "",
                     "Remove Phone Companion and Photos", ""),
    "remove_solitaire": ("Видалити Solitaire Collection", "", "Удалить Solitaire Collection", "",
                         "Remove Solitaire Collection", ""),
    "remove_voice": ("Видалити «Диктофон»", "", "Удалить «Диктофон»", "", "Remove Voice Recorder", ""),
    "remove_xbox": ("Видалити Xbox (усі компоненти)", "", "Удалить Xbox (все компоненты)", "",
                    "Remove Xbox (all components)", ""),

    # ── Вигляд ──
    "tweak_no_arrows": ("Прибрати стрілки з ярликів", "Чисті значки без стрілки.",
                        "Убрать стрелки с ярлыков", "Чистые значки без стрелки.",
                        "Remove shortcut arrows", "Clean icons without the arrow."),
    "tweak_show_ext": ("Показувати розширення файлів", ".exe, .mp4 та інші розширення завжди видно.",
                       "Показывать расширения файлов", ".exe, .mp4 и другие расширения всегда видны.",
                       "Show file extensions", ".exe, .mp4 and other extensions are always visible."),
    "tweak_show_hidden": ("Показувати приховані файли", "Папки й файли з атрибутом «Прихований».",
                          "Показывать скрытые файлы", "Папки и файлы с атрибутом «Скрытый».",
                          "Show hidden files", "Folders and files with the Hidden attribute."),
    "tweak_dark_mode": ("Темна тема Windows", "Темна тема для системи й додатків.",
                        "Тёмная тема Windows", "Тёмная тема для системы и приложений.",
                        "Windows dark mode", "Dark theme for the system and apps."),
    "tweak_no_aero_shake": ("Вимкнути Aero Shake", "Вікна не згортаються, якщо «струснути» одне з них.",
                            "Отключить Aero Shake", "Окна не сворачиваются, если «встряхнуть» одно из них.",
                            "Turn off Aero Shake", "Shaking a window no longer minimizes the others."),
    "tweak_fast_alttab": ("Швидкий Alt+Tab і меню", "Меню й мініатюри відкриваються без затримки.",
                          "Быстрый Alt+Tab и меню", "Меню и миниатюры открываются без задержки.",
                          "Fast Alt+Tab and menus", "Menus and previews open without delay."),
    "tweak_no_sticky": ("Вимкнути залипання клавіш", "Без вікна залипання після п'яти натискань Shift.",
                        "Отключить залипание клавиш", "Без окна залипания после пяти нажатий Shift.",
                        "Turn off Sticky Keys", "No Sticky Keys prompt after pressing Shift five times."),
    "sel_color": ("Колір виділення мишею", "Рамка й заливка виділення файлів.",
                  "Цвет выделения мышью", "Рамка и заливка выделения файлов.",
                  "Mouse selection color", "The file selection box and fill."),
    "sel_text_color": ("Колір виділеного тексту", "Колір тексту всередині виділення.",
                       "Цвет выделенного текста", "Цвет текста внутри выделения.",
                       "Selected text color", "Text color inside a selection."),
    # ── нові: процесор і пам'ять ──
    "memory_compression": (
        "Стиснення пам'яті за обсягом ОЗП",
        "32+ ГБ — стиснення вимикається (пам'яті вистачає, процесору менше роботи); до 12 ГБ — вмикається, щоб менше лізти у файл підкачки.",
        "Сжатие памяти по объёму ОЗУ",
        "32+ ГБ — сжатие выключается (памяти хватает, процессору меньше работы); до 12 ГБ — включается, чтобы реже лезть в файл подкачки.",
        "Memory compression by RAM size",
        "32+ GB — compression off (plenty of RAM, less CPU work); up to 12 GB — on, so Windows pages to disk less."),
    "spectre_off": (
        "Вимкнути захист від Spectre і Meltdown",
        "Відчутний приріст на старих Intel (до 8–9 покоління), але ПК стає вразливішим до шкідливих сайтів і програм. Лише якщо розумієте ризик.",
        "Отключить защиту от Spectre и Meltdown",
        "Заметный прирост на старых Intel (до 8–9 поколения), но ПК становится уязвимее к вредоносным сайтам и программам. Только если понимаете риск.",
        "Turn off Spectre and Meltdown mitigations",
        "A noticeable boost on old Intel CPUs (up to 8th–9th gen), but the PC becomes more exposed to malicious sites and apps. Only if you accept the risk."),
    # ── нові: ігри ──
    "vrr_windowed": (
        "Змінна частота (VRR) у віконних іграх",
        "G-Sync і FreeSync працюють і в іграх без власної підтримки VRR — менше розривів і ривків.",
        "Переменная частота (VRR) в оконных играх",
        "G-Sync и FreeSync работают и в играх без собственной поддержки VRR — меньше разрывов и рывков.",
        "Variable refresh rate (VRR) in windowed games",
        "G-Sync and FreeSync also work in games without their own VRR support — less tearing and judder."),
    "auto_hdr": (
        "Auto HDR",
        "Windows сама додає HDR у старі ігри DirectX 11/12. Лише для HDR-моніторів.",
        "Auto HDR",
        "Windows сама добавляет HDR в старые игры DirectX 11/12. Только для HDR-мониторов.",
        "Auto HDR",
        "Windows adds HDR to older DirectX 11/12 games. HDR monitors only."),
    "keyboard_fast": (
        "Швидкий автоповтор клавіатури",
        "Мінімальна затримка перед повтором і максимальна швидкість — клавіша, затиснута в грі чи тексті, реагує одразу.",
        "Быстрый автоповтор клавиатуры",
        "Минимальная задержка перед повтором и максимальная скорость — зажатая в игре или тексте клавиша реагирует сразу.",
        "Fast keyboard repeat",
        "Minimum repeat delay and maximum rate — a held key reacts instantly in games and text."),
    # ── нові: мережа ──
    "wifi_gaming": (
        "Wi-Fi для ігор: без зайвого роумінгу",
        "Адаптер рідше шукає інші точки доступу посеред гри — менше стрибків пінгу. Для дому з одним роутером.",
        "Wi-Fi для игр: без лишнего роуминга",
        "Адаптер реже ищет другие точки доступа посреди игры — меньше скачков пинга. Для дома с одним роутером.",
        "Wi-Fi for gaming: less roaming",
        "The adapter scans for other access points less often mid-game — fewer ping spikes. Best for a home with one router."),
    "ethernet_latency": (
        "Ethernet: мінімальна затримка",
        "Вимикає Interrupt Moderation і Flow Control — пакети обробляються одразу. Трохи вище навантаження на процесор.",
        "Ethernet: минимальная задержка",
        "Отключает Interrupt Moderation и Flow Control — пакеты обрабатываются сразу. Чуть выше нагрузка на процессор.",
        "Ethernet: minimum latency",
        "Turns off Interrupt Moderation and Flow Control — packets are handled at once. Slightly more CPU load."),
    # ── нові: ноутбук ──
    "s3_sleep": (
        "Класичний сон (S3) замість Modern Standby",
        "Ноутбук перестає розряджатися й грітися в сумці. Працює, лише якщо прошивка підтримує S3 — інакше просто відкотіть.",
        "Классический сон (S3) вместо Modern Standby",
        "Ноутбук перестаёт разряжаться и греться в сумке. Работает, только если прошивка поддерживает S3 — иначе просто откатите.",
        "Classic sleep (S3) instead of Modern Standby",
        "The laptop stops draining and heating up in a bag. Works only if the firmware supports S3 — otherwise just roll back."),
    # ── нові: легкість ──
    "ntfs_lastaccess": (
        "Не записувати час останнього доступу (NTFS)",
        "Кожне відкриття файлу більше не викликає запис на диск — помітно на HDD.",
        "Не записывать время последнего доступа (NTFS)",
        "Каждое открытие файла больше не вызывает запись на диск — заметно на HDD.",
        "Don't record last access time (NTFS)",
        "Opening a file no longer triggers a disk write — noticeable on HDDs."),
    "ntfs_8dot3": (
        "Без коротких імен 8.3 (NTFS)",
        "Windows не створює для кожного нового файлу додаткове ім'я в стилі DOS — швидше в папках із тисячами файлів.",
        "Без коротких имён 8.3 (NTFS)",
        "Windows не создаёт для каждого нового файла дополнительное имя в стиле DOS — быстрее в папках с тысячами файлов.",
        "No 8.3 short names (NTFS)",
        "Windows stops creating an extra DOS-style name for every new file — faster in folders with thousands of files."),
    "w10_news_off": (
        "Прибрати «Новини та інтереси»",
        "Погода й новини зникають з панелі завдань і перестають вантажитися у фоні.",
        "Убрать «Новости и интересы»",
        "Погода и новости исчезают с панели задач и перестают грузиться в фоне.",
        "Remove News and interests",
        "Weather and news leave the taskbar and stop loading in the background."),
    "w10_cortana_off": (
        "Вимкнути Cortana",
        "Кнопка Cortana зникає, асистент не працює у фоні.",
        "Отключить Cortana",
        "Кнопка Cortana исчезает, ассистент не работает в фоне.",
        "Turn off Cortana",
        "The Cortana button disappears and the assistant stops running in the background."),
    "w10_ink_off": (
        "Вимкнути Windows Ink Workspace",
        "Робоча область для пера не запускається. Не вмикайте, якщо малюєте пером.",
        "Отключить Windows Ink Workspace",
        "Рабочая область для пера не запускается. Не включайте, если рисуете пером.",
        "Turn off Windows Ink Workspace",
        "The pen workspace no longer starts. Skip this if you draw with a pen."),
    "w10_meetnow_off": (
        "Прибрати «Провести зустріч»",
        "Кнопка Skype Meet Now зникає з панелі завдань.",
        "Убрать «Провести собрание»",
        "Кнопка Skype Meet Now исчезает с панели задач.",
        "Remove Meet Now",
        "The Skype Meet Now button leaves the taskbar."),
    # ── Windows 11: AI і реклама ──
    "ai_copilot": (
        "Вимкнути Copilot",
        "Кнопка й бокова панель Copilot зникають, клавіша Copilot його не відкриває. На нових збірках Windows 11 Copilot — окрема програма, яку ця політика не вимикає: OptimaX перевірить це й підкаже, а саму програму можна видалити в «Вбудованих додатках».",
        "Отключить Copilot",
        "Кнопка и боковая панель Copilot исчезают, клавиша Copilot его не открывает. На новых сборках Windows 11 Copilot — отдельная программа, которую эта политика не отключает: OptimaX проверит это и подскажет, а саму программу можно удалить во «Встроенных приложениях».",
        "Turn off Copilot",
        "The Copilot button and pane go away and the Copilot key no longer opens it. On recent Windows 11 builds Copilot is a separate app this policy does not turn off: OptimaX checks for it and tells you; the app itself can be removed under Built-in apps."),
    "ai_recall": (
        "Вимкнути Recall",
        "Windows не робить знімків екрана для «пам'яті» й прибирає компонент Recall. Стосується ПК Copilot+.",
        "Отключить Recall",
        "Windows не делает снимков экрана для «памяти» и удаляет компонент Recall. Касается ПК Copilot+.",
        "Turn off Recall",
        "Windows stops taking screen snapshots for its \"memory\" and removes the Recall component. Applies to Copilot+ PCs."),
    "ai_click_to_do": (
        "Вимкнути Click to Do",
        "AI-дії над вмістом екрана (Win + клік) більше не запускаються.",
        "Отключить Click to Do",
        "AI-действия над содержимым экрана (Win + клик) больше не запускаются.",
        "Turn off Click to Do",
        "AI actions on screen content (Win + click) no longer start."),
    "ai_apps": (
        "Без AI у Paint, Блокноті й Параметрах",
        "Прибирає Cocreator, генеративну заливку й Image Creator у Paint, AI-функції Блокнота та AI-агента в Параметрах.",
        "Без AI в Paint, Блокноте и Параметрах",
        "Убирает Cocreator, генеративную заливку и Image Creator в Paint, AI-функции Блокнота и AI-агента в Параметрах.",
        "No AI in Paint, Notepad and Settings",
        "Removes Cocreator, Generative fill and Image Creator in Paint, Notepad's AI features and the Settings AI agent."),
    "ai_edge": (
        "Без Copilot в Edge",
        "Бокова панель і кнопка Copilot зникають, Edge не читає вміст сторінок для AI і не пропонує «переписати» текст.",
        "Без Copilot в Edge",
        "Боковая панель и кнопка Copilot исчезают, Edge не читает содержимое страниц для AI и не предлагает «переписать» текст.",
        "No Copilot in Edge",
        "The sidebar and Copilot button go away; Edge stops reading pages for AI and offering to rewrite text."),
    "ads_start": (
        "Без рекомендацій у «Пуск»",
        "Розділ «Рекомендовано» не показує рекламу програм, а значок облікового запису — нагадувань від Microsoft.",
        "Без рекомендаций в «Пуск»",
        "Раздел «Рекомендуем» не показывает рекламу программ, а значок учётной записи — напоминаний от Microsoft.",
        "No Start recommendations",
        "Recommended no longer advertises apps and the account icon stops showing Microsoft prompts."),
    "ads_tips": (
        "Без порад, пропозицій і тихого встановлення",
        "Windows не підсовує «поради», не пропонує додатки в «Пуск» і Параметрах і сама не встановлює ігри та програми-рекламу.",
        "Без советов, предложений и тихой установки",
        "Windows не подсовывает «советы», не предлагает приложения в «Пуск» и Параметрах и сама не ставит игры и программы-рекламу.",
        "No tips, suggestions or silent installs",
        "Windows stops pushing tips, suggesting apps in Start and Settings, and silently installing promoted games and apps."),
    "ads_explorer": (
        "Без реклами OneDrive у Провіднику",
        "Провідник більше не показує банери «спробуйте OneDrive» і Microsoft 365.",
        "Без рекламы OneDrive в Проводнике",
        "Проводник больше не показывает баннеры «попробуйте OneDrive» и Microsoft 365.",
        "No OneDrive ads in File Explorer",
        "File Explorer stops showing \"try OneDrive\" and Microsoft 365 banners."),
    "ads_setup_nag": (
        "Без екрана «Завершіть налаштування пристрою»",
        "Після оновлень Windows не відкриває на весь екран пропозиції Microsoft 365, OneDrive і Game Pass.",
        "Без экрана «Завершите настройку устройства»",
        "После обновлений Windows не открывает на весь экран предложения Microsoft 365, OneDrive и Game Pass.",
        "No \"Finish setting up your device\" screen",
        "After updates Windows no longer opens full-screen Microsoft 365, OneDrive and Game Pass offers."),
    "ads_lockscreen": (
        "Без «цікавих фактів» на екрані блокування",
        "На екрані блокування лишається тільки картинка — без підказок і реклами.",
        "Без «интересных фактов» на экране блокировки",
        "На экране блокировки остаётся только картинка — без подсказок и рекламы.",
        "No fun facts on the lock screen",
        "The lock screen shows only the picture — no tips or ads."),
    "search_no_bing": (
        "Пошук без Bing",
        "Пошук у «Пуск» шукає лише файли й програми на ПК — швидше й без відправлення запитів в інтернет.",
        "Поиск без Bing",
        "Поиск в «Пуск» ищет только файлы и программы на ПК — быстрее и без отправки запросов в интернет.",
        "Search without Bing",
        "Start search looks only for files and apps on the PC — faster, and nothing is sent to the web."),
    # ── Провідник і панель завдань ──
    "classic_context": (
        "Класичне контекстне меню",
        "Повне меню правої кнопки, як у Windows 10, — без проміжного «Показати більше параметрів».",
        "Классическое контекстное меню",
        "Полное меню правой кнопки, как в Windows 10, — без промежуточного «Показать дополнительные параметры».",
        "Classic context menu",
        "The full right-click menu like Windows 10 — no \"Show more options\" step."),
    "taskbar_end_task": (
        "«Завершити завдання» на панелі завдань",
        "Правий клік по зависаючій програмі на панелі завдань — і її можна закрити без Диспетчера задач.",
        "«Завершить задачу» на панели задач",
        "Правый клик по зависшей программе на панели задач — и её можно закрыть без Диспетчера задач.",
        "End task on the taskbar",
        "Right-click a frozen app on the taskbar to close it without Task Manager."),
    "explorer_this_pc": (
        "Провідник відкривається на «Цей ПК»",
        "Одразу видно диски замість останніх файлів і «Головної».",
        "Проводник открывается на «Этот компьютер»",
        "Сразу видно диски вместо последних файлов и «Главной».",
        "File Explorer opens to This PC",
        "You see your drives right away instead of recent files and Home."),
    "explorer_fast_folders": (
        "Швидкі папки в Провіднику",
        "Провідник не вгадує тип кожної папки («Музика», «Фото») — великі папки з тисячами файлів відкриваються без «зелених смужок».",
        "Быстрые папки в Проводнике",
        "Проводник не угадывает тип каждой папки («Музыка», «Фото») — большие папки с тысячами файлов открываются без «зелёных полосок».",
        "Fast folders in File Explorer",
        "Explorer stops guessing each folder's type (Music, Pictures) — huge folders open without the green loading bar."),
    "explorer_no_gallery": (
        "Прибрати «Галерею» з Провідника",
        "Розділ «Галерея» зникає з лівої панелі — менше сканування фото у фоні.",
        "Убрать «Галерею» из Проводника",
        "Раздел «Галерея» исчезает с левой панели — меньше сканирования фото в фоне.",
        "Remove Gallery from File Explorer",
        "Gallery leaves the navigation pane — less background photo scanning."),
    "explorer_no_recent": (
        "Без недавніх файлів і частих папок",
        "Швидкий доступ не показує, що ви відкривали нещодавно, — приватніше й трохи швидше.",
        "Без недавних файлов и частых папок",
        "Быстрый доступ не показывает, что вы недавно открывали, — приватнее и чуть быстрее.",
        "No recent files or frequent folders",
        "Quick access stops listing what you opened recently — more private and a little faster."),
    "ctx_menu_clean": (
        "Менше зайвого в контекстному меню",
        "Прибирає «Поділитися», «Надати доступ», «Відновити попередню версію», «Передати на пристрій» і «Запитати Copilot».",
        "Меньше лишнего в контекстном меню",
        "Убирает «Отправить», «Предоставить доступ», «Восстановить прежнюю версию», «Передать на устройство» и «Спросить Copilot».",
        "Less context-menu clutter",
        "Removes Share, Give access to, Restore previous versions, Cast to Device and Ask Copilot."),
    # ── Оновлення Windows ──
    "wu_no_drivers": (
        "Не ставити драйвери через Windows Update",
        "Windows Update перестане підміняти ваш драйвер відеокарти чи звуку старішою версією. Драйвери оновлюйте з сайту виробника.",
        "Не ставить драйверы через Windows Update",
        "Windows Update перестанет подменять ваш драйвер видеокарты или звука более старой версией. Драйверы обновляйте с сайта производителя.",
        "No drivers from Windows Update",
        "Windows Update stops replacing your GPU or audio driver with an older one. Update drivers from the vendor's site."),
    "wu_no_auto_reboot": (
        "Без перезавантаження, поки ви за ПК",
        "Windows не перезавантажиться сама посеред гри чи роботи, а дочекається, поки ви вийдете з системи.",
        "Без перезагрузки, пока вы за ПК",
        "Windows не перезагрузится сама посреди игры или работы, а дождётся, пока вы выйдете из системы.",
        "No restarts while you're signed in",
        "Windows won't restart on its own mid-game or mid-work; it waits until you sign out."),
    "wu_pause": (
        "Пауза оновлень на 5 тижнів",
        "Жодних оновлень 35 днів — зручно перед турніром чи дедлайном. Патчі безпеки теж чекатимуть, тому не тримайте паузу постійно.",
        "Пауза обновлений на 5 недель",
        "Никаких обновлений 35 дней — удобно перед турниром или дедлайном. Патчи безопасности тоже будут ждать, поэтому не держите паузу постоянно.",
        "Pause updates for 5 weeks",
        "No updates for 35 days — handy before a tournament or deadline. Security patches wait too, so don't keep it paused forever."),
    "wu_lock_version": (
        "Зафіксувати поточну версію Windows",
        "Windows лишиться на поточній версії (наприклад, 24H2) і отримуватиме лише патчі безпеки — без великих оновлень, що ламають налаштування.",
        "Зафиксировать текущую версию Windows",
        "Windows останется на текущей версии (например, 24H2) и будет получать только патчи безопасности — без крупных обновлений, ломающих настройки.",
        "Lock the current Windows version",
        "Windows stays on its current version (e.g., 24H2) and gets only security patches — no big feature updates that reset settings."),
    # ── Звук ──
    "audio_fx_off": (
        "Вимкнути покращення звуку",
        "Без «покращень» драйвера (віртуальний об'ємний звук, еквалайзери) — менша затримка й менше тріску. Якщо звук став гіршим — відкотіть.",
        "Отключить улучшения звука",
        "Без «улучшений» драйвера (виртуальный объёмный звук, эквалайзеры) — меньше задержка и меньше треска. Если звук стал хуже — откатите.",
        "Turn off audio enhancements",
        "No driver \"enhancements\" (virtual surround, EQ) — lower latency and less crackling. If the sound gets worse, roll back."),
    "audio_no_ducking": (
        "Не приглушувати звук під час дзвінків",
        "Коли в Discord чи Teams хтось говорить, гра й музика не стають тихішими.",
        "Не приглушать звук во время звонков",
        "Когда в Discord или Teams кто-то говорит, игра и музыка не становятся тише.",
        "Don't lower volume during calls",
        "When someone talks in Discord or Teams, the game and music stay at full volume."),
    # ── Система ──
    "fast_startup_off": (
        "Вимкнути швидкий запуск",
        "«Завершення роботи» вимикає ПК повністю: менше глюків драйверів, коректна робота з другою ОС, оновлення ставляться як слід. На SSD різниця в часі запуску майже непомітна.",
        "Отключить быстрый запуск",
        "«Завершение работы» выключает ПК полностью: меньше глюков драйверов, корректная работа со второй ОС, обновления ставятся как надо. На SSD разница во времени запуска почти незаметна.",
        "Turn off Fast Startup",
        "Shut down really powers off: fewer driver glitches, proper dual boot, updates install correctly. On an SSD the boot-time difference is barely noticeable."),
    # ── Вбудовані додатки Windows 11 ──
    "remove_clipchamp": ("Видалити Clipchamp", "Відеоредактор Microsoft разом з пунктом у контекстному меню.",
                         "Удалить Clipchamp", "Видеоредактор Microsoft вместе с пунктом в контекстном меню.",
                         "Remove Clipchamp", "Microsoft's video editor, including its context-menu entry."),
    "remove_news": ("Видалити Новини, Погоду й Bing", "Додатки Microsoft News, Weather і Bing Search.",
                    "Удалить Новости, Погоду и Bing", "Приложения Microsoft News, Weather и Bing Search.",
                    "Remove News, Weather and Bing", "The Microsoft News, Weather and Bing Search apps."),
    "remove_teams": ("Видалити Teams (особистий)", "Безкоштовний Teams, що стартує разом з Windows. Робочий Teams від компанії не чіпаємо.",
                     "Удалить Teams (личный)", "Бесплатный Teams, который стартует вместе с Windows. Рабочий Teams от компании не трогаем.",
                     "Remove Teams (personal)", "The free Teams that starts with Windows. A work Teams from your company is left alone."),
    "remove_outlook": ("Видалити новий Outlook", "Додаток Outlook (new), який замінив «Пошту».",
                       "Удалить новый Outlook", "Приложение Outlook (new), которое заменило «Почту».",
                       "Remove the new Outlook", "The Outlook (new) app that replaced Mail."),
    "remove_devhome": ("Видалити Dev Home", "Панель для розробників, яка більшості не потрібна.",
                       "Удалить Dev Home", "Панель для разработчиков, которая большинству не нужна.",
                       "Remove Dev Home", "A developer dashboard most people don't need."),
    "remove_todo": ("Видалити Microsoft To Do", "Список справ Microsoft.", "Удалить Microsoft To Do", "Список дел Microsoft.",
                    "Remove Microsoft To Do", "Microsoft's to-do list app."),
    "remove_family": ("Видалити Microsoft Family", "Батьківський контроль. Не видаляйте, якщо ним користуєтеся.",
                      "Удалить Microsoft Family", "Родительский контроль. Не удаляйте, если пользуетесь им.",
                      "Remove Microsoft Family", "Parental controls. Keep it if you use them."),
    "remove_copilot": ("Видалити додаток Copilot", "Сам додаток Copilot. Його можна повернути з Microsoft Store.",
                       "Удалить приложение Copilot", "Само приложение Copilot. Его можно вернуть из Microsoft Store.",
                       "Remove the Copilot app", "The Copilot app itself. You can get it back from the Microsoft Store."),
    "remove_quickassist": ("Видалити «Швидку допомогу»", "Віддалена допомога Microsoft. Шахраї часто просять її запустити.",
                           "Удалить «Быструю помощь»", "Удалённая помощь Microsoft. Мошенники часто просят её запустить.",
                           "Remove Quick Assist", "Microsoft's remote help. Scammers often ask people to open it."),
    "remove_feedback": ("Видалити Центр відгуків", "Додаток для відгуків Microsoft.", "Удалить Центр отзывов",
                        "Приложение для отзывов Microsoft.", "Remove Feedback Hub", "Microsoft's feedback app."),
    "remove_tips": ("Видалити «Поради» й «Довідку»", "Додатки Tips (Get Started) і Get Help.",
                    "Удалить «Советы» и «Справку»", "Приложения Tips (Get Started) и Get Help.",
                    "Remove Tips and Get Help", "The Tips (Get Started) and Get Help apps."),
    "remove_powerautomate": ("Видалити Power Automate", "Автоматизація дій для офісу.", "Удалить Power Automate",
                             "Автоматизация действий для офиса.", "Remove Power Automate", "Office task automation."),
    "remove_cortana": ("Видалити додаток Cortana", "Сам асистент Cortana (Windows 10 і ранні Windows 11).",
                       "Удалить приложение Cortana", "Сам ассистент Cortana (Windows 10 и ранние Windows 11).",
                       "Remove the Cortana app", "The Cortana assistant (Windows 10 and early Windows 11)."),
}
