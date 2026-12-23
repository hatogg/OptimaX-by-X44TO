"""OptimaX — назви й описи оптимізацій: (uk назва, uk опис, en назва, en опис)."""

TEXTS = {
    # ── Процесор і пам'ять ──
    "ultimate_power": (
        "Максимальний план живлення (Ultimate Performance)",
        "Прихований план Windows: вимикає енергозбереження процесора й тримає максимальну частоту.",
        "Ultimate Performance power plan",
        "Hidden Windows plan: turns off CPU power saving and keeps clocks at maximum."),
    "processor_idle": (
        "Заборонити простій процесора (C-states)",
        "Процесор не засинає між завданнями — швидший вихід із простою, але більше тепла. На процесорах із Turbo "
        "Boost / PBO та SMT це може знизити частоту під навантаженням, тож лише вручну й з перевіркою «до/після».",
        "Disable processor idle (C-states)",
        "The CPU never naps between tasks — faster wake-up from idle, but more heat. On CPUs with Turbo Boost / PBO "
        "and SMT it can lower clocks under load, so manual only, with a before/after check."),
    "core_parking": (
        "Вимкнути паркування ядер",
        "Усі ядра завжди активні й не витрачають час на «пробудження».",
        "Disable core parking",
        "All cores stay awake and never waste time waking up."),
    "power_throttling": (
        "Вимкнути Power Throttling",
        "Windows не обмежує частоту процесора для фонових програм.",
        "Disable Power Throttling",
        "Windows stops capping CPU speed for background apps."),
    "turbo_aggressive": (
        "Агресивний Turbo Boost",
        "Процесор швидше й частіше піднімає частоту до максимальної.",
        "Aggressive Turbo Boost",
        "The CPU ramps up to its top clocks faster and more often."),
    "min_cpu_state": (
        "Мінімальний стан процесора 100%",
        "Частота не опускається нижче базової — серверні Xeon перестають «засинати» в іграх.",
        "100% minimum processor state",
        "Clocks never drop below base — server Xeons stop dozing off in games."),
    "lock_power": (
        "Закріпити план живлення",
        "Драйвери й оновлення Windows не зможуть непомітно змінити ваш план живлення.",
        "Lock the power plan",
        "Drivers and Windows updates can't quietly switch your power plan."),
    "cpu_scheduling": (
        "Пріоритет активного вікна",
        "Повертає стандартну для Windows перевагу програмі на передньому плані (те саме, що «Програми» в "
        "параметрах швидкодії), якщо її змінили інші оптимізатори. На чистій Windows різниці майже немає.",
        "Foreground window priority",
        "Restores the standard Windows boost for the app in front (same as “Programs” in Performance Options) if "
        "another optimizer changed it. On a clean Windows there's almost no difference."),
    "rt_boost": (
        "Real-Time Thread Boost",
        "Активна програма отримує максимальний пріоритет без витіснення фоновими задачами.",
        "Real-Time Thread Boost",
        "The active app gets top priority and isn't pushed aside by background tasks."),
    "system_responsiveness": (
        "Віддати ресурси іграм (System Responsiveness)",
        "Мультимедійний планувальник (MMCSS) резервує фоновим задачам 10% процесора замість 20% і дає потокам ігор, "
        "що реєструються в ньому, вищий пріоритет. Діє лише на такі потоки (звук, частина ігор), а не на всю гру.",
        "Give resources to games (System Responsiveness)",
        "The multimedia scheduler (MMCSS) reserves 10% of the CPU for background tasks instead of 20% and gives game "
        "threads registered with it a higher priority. It affects only such threads (audio, some games), not the "
        "whole game."),
    "registry_boost": (
        "Ядро Windows завжди в пам'яті",
        "Код ядра й драйверів не вивантажується на диск — менші затримки.",
        "Keep the Windows kernel in memory",
        "Kernel and driver code is never paged to disk — lower latency."),
    "optimize_pagefile": (
        "Фіксований файл підкачки (4–8 ГБ)",
        "Без фрагментації й затримок на розширення. Лише для ПК з 32 ГБ і більше: з меншим обсягом важкій грі може "
        "забракнути пам'яті.",
        "Fixed page file (4–8 GB)",
        "No fragmentation or resize stalls. Only for PCs with 32 GB or more: with less, a heavy game can run out of "
        "memory."),

    # ── Ігри ──
    "gpu_hw_scheduling": (
        "Апаратне планування GPU (HAGS)",
        "Відеокарта сама керує чергою команд — менша затримка. Потрібне для DLSS Frame Generation.",
        "Hardware-accelerated GPU scheduling (HAGS)",
        "The GPU manages its own command queue — lower latency. Required for DLSS Frame Generation."),
    "game_mode_on": (
        "Увімкнути ігровий режим Windows",
        "Гра отримує пріоритет, а оновлення Windows не встановлюються під час гри.",
        "Turn on Windows Game Mode",
        "The game gets priority and Windows Update stays out of the way while you play."),
    "disable_xbox_gamebar": (
        "Вимкнути Xbox Game Bar і запис",
        "Прибирає фоновий оверлей і запис DVR — менша затримка введення. Win+G більше не працюватиме.",
        "Turn off Xbox Game Bar and recording",
        "Removes the background overlay and DVR capture — less input lag. Win+G will stop working."),
    "fso_global": (
        "Вимкнути Fullscreen Optimizations для всіх ігор",
        "Справжній повноекранний режим замість «гібридного». Лише вручну: на Windows 10 1903+ і 11 оптимізація "
        "повноекранного режиму зазвичай дає ту саму затримку (independent flip), тож гарантованого приросту немає; "
        "а FPS-оверлей OptimaX (і інші оверлеї) поверх такої гри не видно.",
        "Disable fullscreen optimizations for all games",
        "True exclusive fullscreen instead of the hybrid mode. Manual only: on Windows 10 1903+ and 11 fullscreen "
        "optimizations usually give the same latency (independent flip), so there is no guaranteed gain; and the "
        "OptimaX FPS overlay (and other overlays) is not visible over such a game."),
    "windowed_opt": (
        "Оптимізація ігор у вікні",
        "Сучасна flip-модель для ігор у вікні та без рамки: менша затримка й підтримка VRR.",
        "Optimizations for windowed games",
        "Modern flip model for windowed and borderless games: lower latency and VRR support."),
    "timer_resolution": (
        "Точний таймер 0.5 мс",
        "Windows 11: таймер 0.5 мс для всієї системи, поки працює OptimaX — точніші Sleep і обмежувачі кадрів, "
        "рівніший frametime у грі з лімітом FPS. DPC-затримку не зменшує. На Windows 10 (2004+) запит таймера діє "
        "лише на програму, що його зробила, тож там цієї зміни немає.",
        "Precise 0.5 ms timer",
        "Windows 11: a 0.5 ms timer for the whole system while OptimaX runs — more precise Sleep and frame limiters, "
        "smoother frame times with an FPS cap. It does not lower DPC latency. On Windows 10 (2004+) a timer request "
        "only affects the app that made it, so this change isn't offered there."),
    "dynamic_tick": (
        "Вимкнути Dynamic Tick",
        "Таймер тікає рівно, без пропусків тіків у простої. Microsoft описує цей параметр як налагоджувальний, "
        "відтворюваних замірів користі немає, а ноутбук у простої витрачає більше енергії. Лише вручну й з "
        "перевіркою «до/після».",
        "Disable Dynamic Tick",
        "The timer ticks steadily instead of skipping ticks when idle. Microsoft documents this setting for "
        "debugging, there are no reproducible measurements of a benefit, and an idle laptop uses more power. Manual "
        "only, with a before/after check."),
    "hpet_tsc": (
        "Примусовий HPET + синхронізація TSC",
        "Апаратний лічильник часу. На одних ПК стабілізує frametime, на інших знижує FPS — перевірте у своїх іграх.",
        "Forced HPET + TSC sync",
        "A hardware time counter. Steadier frame times on some PCs, lower FPS on others — test in your games."),
    "disable_mouse_accel": (
        "Вимкнути прискорення миші",
        "Курсор рухається лінійно: кожен міліметр руху — однакова відстань на екрані.",
        "Turn off mouse acceleration",
        "Linear cursor movement: every millimeter of motion covers the same distance on screen."),

    # ── Залізо і драйвери ──
    "hybrid_cores": (
        "Ігри на P-ядрах (Intel 12–14, Core Ultra)",
        "Windows віддає ігри продуктивним ядрам, а не енергоефективним; P-ядра не паркуються.",
        "Games on P-cores (Intel 12th–14th gen, Core Ultra)",
        "Windows sends games to performance cores instead of efficiency cores; P-cores never park."),
    "msi_gpu": (
        "MSI Mode для відеокарти",
        "Переривання відеокарти через повідомлення — менша затримка. Окремі пристрої — у розділі «Залізо».",
        "MSI Mode for the graphics card",
        "Message-signaled interrupts for the GPU — lower latency. Other devices are under Hardware."),
    "nvidia_telemetry": (
        "Вимкнути телеметрію NVIDIA",
        "Служба й задачі збору даних драйвера NVIDIA. На роботу відеокарти не впливає.",
        "Turn off NVIDIA telemetry",
        "The NVIDIA driver's data collection service and tasks. Doesn't affect the GPU."),
    "amd_ulps": (
        "Вимкнути AMD ULPS",
        "Наднизьке енергоспоживання Radeon іноді спричиняє статтери й чорний екран — вимикаємо.",
        "Turn off AMD ULPS",
        "Radeon ultra-low power state sometimes causes stutter and black screens — turning it off."),
    "disable_vbs": (
        "Вимкнути ізоляцію ядра (VBS / HVCI)",
        "+5–15% FPS на частині систем. Захист від вразливих драйверів буде вимкнено.",
        "Turn off core isolation (VBS / HVCI)",
        "+5–15% FPS on some systems. Protection against vulnerable drivers will be off."),
    "pcie_aspm": (
        "Вимкнути енергозбереження PCIe",
        "Відеокарта й NVMe не переходять у режим економії — менше мікрофризів.",
        "Turn off PCIe power saving",
        "The GPU and NVMe drives never enter power saving — fewer micro-stutters."),
    "usb_suspend": (
        "Вимкнути призупинення USB",
        "USB-гарнітури, ЦАП, хаби й інші пристрої не «засинають» і не відвалюються. Мишу й клавіатуру Windows і так "
        "не призупиняє.",
        "Turn off USB selective suspend",
        "USB headsets, DACs, hubs and other devices stop sleeping and dropping out. Windows never suspends mice and "
        "keyboards anyway."),

    # ── Мережа ──
    "optimize_network": (
        "Оптимізація TCP/IP і DNS",
        "TCPNoDelay, більший кеш DNS, автоналаштування вікна, RSS, DCA і скидання кешу DNS.",
        "TCP/IP and DNS optimization",
        "TCPNoDelay, a bigger DNS cache, window auto-tuning, RSS, DCA and a DNS flush."),
    "disable_nagle": (
        "Вимкнути алгоритм Nagle",
        "Nagle склеює дрібні TCP-пакети. Допомагає іграм, що працюють через TCP (WoW та інші MMO); шутерам на UDP "
        "(CS2, Valorant) нічого не дає. Вимикається для кожного адаптера.",
        "Turn off Nagle's algorithm",
        "Nagle bundles small TCP packets. It helps games that use TCP (WoW and other MMOs); shooters on UDP "
        "(CS2, Valorant) gain nothing. Turned off per adapter."),
    "network_stack_boost": (
        "Прискорення мережевого стеку",
        "Обробка пакетів на всіх ядрах, дані одразу в кеш процесора, розвантаження TCP на мережеву карту.",
        "Network stack boost",
        "Packet processing on all cores, data straight to CPU cache, TCP offload to the network card."),
    "network_throttling": (
        "Прибрати обмеження мережі",
        "Windows більше не притримує мережу заради мультимедіа.",
        "Remove network throttling",
        "Windows stops holding back the network for multimedia."),
    "network_packet_opt": (
        "Compound TCP",
        "Ефективніше використання каналу; ECN вимкнено для сумісності з більшістю роутерів.",
        "Compound TCP",
        "Uses bandwidth more efficiently; ECN is off for compatibility with most routers."),
    "nic_power": (
        "Вимкнути енергозбереження мережевих адаптерів",
        "Energy Efficient Ethernet, Green Ethernet, економія Wi-Fi і вимкнення адаптера системою — менше пінгу й обривів.",
        "Turn off network adapter power saving",
        "Energy Efficient Ethernet, Green Ethernet, Wi-Fi power saving and system power-off — lower ping, fewer drops."),
    "delivery_p2p": (
        "Не роздавати оновлення іншим ПК",
        "Windows не вивантажує оновлення іншим комп'ютерам в інтернеті — канал і диск вільні.",
        "Don't share updates with other PCs",
        "Windows stops uploading updates to other computers online — your bandwidth and disk stay free."),
    "dns_winsock": (
        "Скинути DNS і Winsock",
        "Пересоздає мережевий стек — виправляє збої після VPN і антивірусів. Разова дія.",
        "Reset DNS and Winsock",
        "Rebuilds the network stack — fixes problems after VPNs and antiviruses. One-time action."),

    # ── Ноутбук ──
    "laptop_power_mode": (
        "Режим живлення: «Найкраща продуктивність»",
        "Повзунок «Режим живлення» Windows від зарядки — на максимум. Виробники ставлять «Рекомендовано», і ноутбук "
        "тримає нижчі ліміти процесора навіть від розетки.",
        "Power mode: Best performance",
        "The Windows power mode slider on the charger set to maximum. Vendors ship Recommended, and the laptop keeps "
        "lower CPU limits even when plugged in."),
    "laptop_ac_max": (
        "Максимум від розетки",
        "Коли ноутбук на зарядці — максимальна продуктивність і агресивний Turbo.",
        "Full speed when plugged in",
        "On the charger — maximum performance and aggressive Turbo."),
    "laptop_dc_save": (
        "Економія від батареї",
        "На батареї — без Turbo й з енергоефективним режимом, економія енергії з 30%. Плюс 1–2 години роботи.",
        "Save power on battery",
        "On battery — no Turbo, efficiency mode, battery saver from 30%. An extra 1–2 hours."),
    "cool_mode": (
        "Холодний режим",
        "Вимикає Turbo Boost і раніше вмикає вентилятори — мінус 10–20 °C майже без втрати FPS.",
        "Cool mode",
        "Turns off Turbo Boost and spins fans up earlier — 10–20 °C cooler with almost no FPS loss."),
    "standby_net_off": (
        "Без мережі уві сні",
        "Ноутбук перестає розряджатися в сумці: у сучасному режимі сну мережа вимикається.",
        "No network during sleep",
        "Stops the laptop draining in your bag: network turns off in Modern Standby."),
    "wake_timers_off": (
        "Без пробудження таймерами",
        "Оновлення й задачі не будять ноутбук на батареї.",
        "No wake timers",
        "Updates and tasks won't wake the laptop on battery."),

    # ── Легкість ──
    "visual_fx_perf": (
        "Ефекти на швидкодію",
        "Без анімацій, тіней і прозорості вікон — як «Найкраща швидкодія», але з гладкими шрифтами.",
        "Visual effects for speed",
        "No animations, shadows or window transparency — like “Best performance” but with smooth fonts."),
    "transparency_off": (
        "Вимкнути прозорість",
        "Панель завдань і меню без ефекту скла — менше навантаження на слабку графіку.",
        "Turn off transparency",
        "Taskbar and menus without the glass effect — less load on weak graphics."),
    "bg_apps_off": (
        "Заборонити фонові додатки",
        "Додатки з Microsoft Store не працюють у фоні. Сповіщення від них можуть приходити пізніше.",
        "Block background apps",
        "Microsoft Store apps don't run in the background. Their notifications may arrive later."),
    "widgets_off": (
        "Вимкнути віджети та новини",
        "Прибирає панель віджетів (Windows 11) і «Новини та інтереси» (Windows 10).",
        "Turn off Widgets and news",
        "Removes the Widgets board (Windows 11) and News and interests (Windows 10)."),
    "edge_bg_off": (
        "Edge не працює у фоні",
        "Вимикає прискорений запуск і фоновий режим Edge — мінус кілька процесів і сотні МБ пам'яті.",
        "Stop Edge running in the background",
        "Turns off Edge startup boost and background mode — a few processes and hundreds of MB freed."),
    "sysmain_smart": (
        "Розумний SysMain",
        "На SSD вимикає SysMain (Superfetch), якщо пам'яті понад 12 ГБ: без неї Windows не стискає пам'ять. На HDD "
        "залишає й налаштовує префетч — там він пришвидшує запуск.",
        "Smart SysMain",
        "Turns SysMain (Superfetch) off on SSDs when there is more than 12 GB of RAM: Windows cannot compress memory "
        "without it. On HDDs it stays on with tuned prefetch, where it speeds up launches."),
    "defender_limit": (
        "Обмежити Defender до 20% процесора",
        "Захист працює, але сканування не гальмує ПК і запускається лише під час простою.",
        "Limit Defender to 20% CPU",
        "Protection stays on, but scans don't slow the PC and only run when it's idle."),
    "startup_delay": (
        "Прибрати затримку автозапуску",
        "Програми з автозавантаження стартують одразу, без штучної паузи Windows.",
        "Remove startup delay",
        "Startup apps launch right away, without Windows' artificial pause."),

    # ── Конфіденційність ──
    "disable_telemetry": (
        "Вимкнути телеметрію й кейлогер",
        "Служби DiagTrack і dmwappushservice, збір введеного тексту й рукописного введення.",
        "Turn off telemetry and keylogger",
        "DiagTrack and dmwappushservice services, typing and inking data collection."),
    "disable_privacy": (
        "Вимкнути рекламу й профілювання",
        "Рекламний ідентифікатор і персоналізація за діагностичними даними.",
        "Turn off ads and profiling",
        "Advertising ID and personalization based on diagnostic data."),
    "disable_telemetry_tasks": (
        "Вимкнути задачі телеметрії, Copilot і Recall",
        "14 задач планувальника збору даних, Copilot, аналіз Windows AI і Recall.",
        "Turn off telemetry tasks, Copilot and Recall",
        "14 data-collection scheduled tasks, Copilot, Windows AI analysis and Recall."),
    "disable_spy_tasks": (
        "Вимкнути задачі стеження",
        "Карти, Family Safety, геолокація та фоновий брокер додатків.",
        "Turn off tracking tasks",
        "Maps, Family Safety, location and the background app broker."),

    # ── Система ──
    "disable_defender": (
        "Вимкнути Windows Defender",
        "Лише якщо встановлено інший антивірус. Інакше комп'ютер залишиться без захисту.",
        "Turn off Windows Defender",
        "Only if another antivirus is installed. Otherwise the PC is left unprotected."),
    "remove_onedrive": (
        "Видалити OneDrive",
        "Видаляє OneDrive, прибирає його з Провідника й блокує повторне встановлення.",
        "Remove OneDrive",
        "Uninstalls OneDrive, removes it from Explorer and blocks reinstallation."),
    "set_photo_viewer": (
        "Класичний переглядач фото",
        "Повертає швидкий «Перегляд фотографій Windows» для JPG, PNG, BMP, GIF і TIFF.",
        "Classic photo viewer",
        "Brings back the fast Windows Photo Viewer for JPG, PNG, BMP, GIF and TIFF."),

    # ── Служби ──
    "disable_services": (
        "Вимкнути зайві служби",
        "Вимикає служби Windows, які більшості не потрібні: телеметрія, звіти про помилки, факс, демо-режим, "
        "офлайн-карти, віддалений реєстр, геолокація, гаманець. Служби виробника ПК чи ноутбука, драйвери, античити "
        "й VPN не чіпаються.",
        "Turn off unneeded services",
        "Turns off Windows services most people don't need: telemetry, error reporting, fax, retail demo, offline "
        "maps, remote registry, location, wallet. PC and laptop maker services, drivers, anti-cheats and VPNs are "
        "left alone."),
    "disable_search_index": (
        "Вимкнути індексування пошуку",
        "Диск не сканується у фоні. Пошук файлів через «Пуск» стане повільнішим.",
        "Turn off search indexing",
        "The drive isn't scanned in the background. Searching files from Start gets slower."),

    # ── Місце на диску ──
    "compact_os": (
        "Стиснути Windows (Compact OS)",
        "Звільняє 2–4 ГБ на маленьких SSD й eMMC. Займає 10–30 хвилин, швидкість роботи майже не змінюється.",
        "Compress Windows (Compact OS)",
        "Frees 2–4 GB on small SSDs and eMMC. Takes 10–30 minutes; speed barely changes."),
    "hibernation_off": (
        "Вимкнути гібернацію",
        "Видаляє hiberfil.sys (розміром майже як ОЗУ). Зникне гібернація й швидкий запуск.",
        "Turn off hibernation",
        "Deletes hiberfil.sys (nearly the size of your RAM). Hibernate and Fast Startup go away."),
    "reserved_storage_off": (
        "Вимкнути зарезервоване сховище",
        "Повертає ~7 ГБ, які Windows тримає для оновлень.",
        "Turn off reserved storage",
        "Gives back the ~7 GB Windows keeps aside for updates."),

    # ── Обслуговування ──
    "memory_clean": (
        "Очистити оперативну пам'ять",
        "Звільняє кешовану пам'ять (standby і modified), як RAMMap. Ефект на кілька хвилин: Windows сама віддає цей "
        "кеш, щойно пам'яті бракує, а після очищення програми якийсь час відкриваються повільніше.",
        "Clear RAM",
        "Frees cached memory (standby and modified) like RAMMap. The effect lasts minutes: Windows gives this cache "
        "back on its own as soon as memory runs short, and right after clearing apps open slower for a while."),
    "fix_errors": (
        "Перевірити диск (CHKDSK)",
        "Перевірка й виправлення файлової системи під час наступного завантаження.",
        "Check disk (CHKDSK)",
        "Checks and repairs the file system at the next restart."),
    "clean_invalid": (
        "Очистити дані пристроїв",
        "Повторно сканує пристрої: Windows прибирає записи тих, яких уже немає.",
        "Clean device data",
        "Rescans devices so Windows drops entries for ones that are gone."),
    "fix_drivers": (
        "Перевірити драйвери",
        "Показує в журналі пристрої, що працюють з помилкою.",
        "Check drivers",
        "Lists devices with errors in the log."),
    "clean_registry": (
        "Очистити історію Провідника",
        "Недавні документи, «Виконати», історія адрес і UserAssist. Також скидає вигляд кожної папки (ShellBags). "
        "Для приватності — швидкості це не додає.",
        "Clear Explorer history",
        "Recent documents, Run, typed paths and UserAssist. Also resets every folder's view (ShellBags). "
        "For privacy — it doesn't make the PC faster."),
    "clean_junk": (
        "Глибоке очищення сміття",
        "Кеш оновлень Windows, Edge і тимчасові файли — до хвилини. Старі копії оновлень (WinSxS) — окрема дія в "
        "«Очищенні», бо на ноутбуках триває довго.",
        "Deep junk cleanup",
        "Windows Update and Edge caches and temporary files, up to a minute. Old update copies (WinSxS) are a separate "
        "action under Cleanup because they take long on laptops."),

    # ── Вбудовані додатки ──
    "remove_3dbuilder": ("Видалити 3D Builder", "", "Remove 3D Builder", ""),
    "remove_camera": ("Видалити «Камеру»", "", "Remove Camera", ""),
    "remove_mail": ("Видалити «Пошту», «Календар» і «Карти»", "",
                    "Remove Mail, Calendar and Maps", ""),
    "remove_money": ("Видалити «Фінанси» і «Спорт»", "",
                     "Remove Money and Sports", ""),
    "remove_groove": ("Видалити Groove і «Кіно й ТБ»", "",
                      "Remove Groove and Movies & TV", ""),
    "remove_people": ("Видалити «Люди» й OneNote", "", "Remove People and OneNote", ""),
    "remove_phone": ("Видалити «Телефон» і «Фотографії»", "",
                     "Remove Phone Companion and Photos", ""),
    "remove_solitaire": ("Видалити Solitaire Collection", "",
                         "Remove Solitaire Collection", ""),
    "remove_voice": ("Видалити «Диктофон»", "", "Remove Voice Recorder", ""),
    "remove_xbox": ("Видалити Xbox (усі компоненти)", "",
                    "Remove Xbox (all components)", ""),

    # ── Вигляд ──
    "tweak_no_arrows": ("Прибрати стрілки з ярликів", "Чисті значки без стрілки.",
                        "Remove shortcut arrows", "Clean icons without the arrow."),
    "tweak_show_ext": ("Показувати розширення файлів", ".exe, .mp4 та інші розширення завжди видно.",
                       "Show file extensions", ".exe, .mp4 and other extensions are always visible."),
    "tweak_show_hidden": ("Показувати приховані файли", "Папки й файли з атрибутом «Прихований».",
                          "Show hidden files", "Folders and files with the Hidden attribute."),
    "tweak_dark_mode": ("Темна тема Windows", "Темна тема для системи й додатків.",
                        "Windows dark mode", "Dark theme for the system and apps."),
    "tweak_no_aero_shake": ("Вимкнути Aero Shake", "Вікна не згортаються, якщо «струснути» одне з них.",
                            "Turn off Aero Shake", "Shaking a window no longer minimizes the others."),
    "tweak_fast_alttab": ("Швидкий Alt+Tab і меню", "Меню й мініатюри відкриваються без затримки.",
                          "Fast Alt+Tab and menus", "Menus and previews open without delay."),
    "tweak_no_sticky": ("Вимкнути залипання клавіш", "Без вікна залипання після п'яти натискань Shift.",
                        "Turn off Sticky Keys", "No Sticky Keys prompt after pressing Shift five times."),
    "sel_color": ("Колір виділення мишею", "Рамка й заливка виділення файлів.",
                  "Mouse selection color", "The file selection box and fill."),
    "sel_text_color": ("Колір виділеного тексту", "Колір тексту всередині виділення.",
                       "Selected text color", "Text color inside a selection."),
    # ── нові: процесор і пам'ять ──
    "memory_compression": (
        "Стиснення пам'яті за обсягом ОЗП",
        "32+ ГБ — стиснення вимикається (пам'яті вистачає, процесору менше роботи); до 12 ГБ — вмикається, щоб менше лізти у файл підкачки.",
        "Memory compression by RAM size",
        "32+ GB — compression off (plenty of RAM, less CPU work); up to 12 GB — on, so Windows pages to disk less."),
    "spectre_off": (
        "Вимкнути захист від Spectre і Meltdown",
        "Відчутний приріст на старих Intel (до 8–9 покоління), але ПК стає вразливішим до шкідливих сайтів і програм. Лише якщо розумієте ризик.",
        "Turn off Spectre and Meltdown mitigations",
        "A noticeable boost on old Intel CPUs (up to 8th–9th gen), but the PC becomes more exposed to malicious sites and apps. Only if you accept the risk."),
    # ── нові: ігри ──
    "vrr_windowed": (
        "Змінна частота (VRR) у віконних іграх",
        "G-Sync і FreeSync працюють і в іграх без власної підтримки VRR — менше розривів і ривків.",
        "Variable refresh rate (VRR) in windowed games",
        "G-Sync and FreeSync also work in games without their own VRR support — less tearing and judder."),
    "auto_hdr": (
        "Auto HDR",
        "Windows сама додає HDR у старі ігри DirectX 11/12. Лише для HDR-моніторів.",
        "Auto HDR",
        "Windows adds HDR to older DirectX 11/12 games. HDR monitors only."),
    "keyboard_fast": (
        "Швидкий автоповтор клавіатури",
        "Мінімальна затримка перед повтором і максимальна швидкість — клавіша, затиснута в грі чи тексті, реагує одразу.",
        "Fast keyboard repeat",
        "Minimum repeat delay and maximum rate — a held key reacts instantly in games and text."),
    # ── нові: мережа ──
    "wifi_gaming": (
        "Wi-Fi для ігор: без зайвого роумінгу",
        "Адаптер рідше шукає інші точки доступу посеред гри — менше стрибків пінгу. Для дому з одним роутером.",
        "Wi-Fi for gaming: less roaming",
        "The adapter scans for other access points less often mid-game — fewer ping spikes. Best for a home with one router."),
    "ethernet_latency": (
        "Ethernet: мінімальна затримка",
        "Вимикає Interrupt Moderation і Flow Control — пакети обробляються одразу. Трохи вище навантаження на процесор.",
        "Ethernet: minimum latency",
        "Turns off Interrupt Moderation and Flow Control — packets are handled at once. Slightly more CPU load."),
    # ── нові: ноутбук ──
    "s3_sleep": (
        "Класичний сон (S3) замість Modern Standby",
        "Ноутбук перестає розряджатися й грітися в сумці. Працює, лише якщо прошивка підтримує S3 — інакше просто відкотіть.",
        "Classic sleep (S3) instead of Modern Standby",
        "The laptop stops draining and heating up in a bag. Works only if the firmware supports S3 — otherwise just roll back."),
    # ── нові: легкість ──
    "ntfs_lastaccess": (
        "Не записувати час останнього доступу (NTFS)",
        "Кожне відкриття файлу більше не викликає запис на диск — помітно на HDD.",
        "Don't record last access time (NTFS)",
        "Opening a file no longer triggers a disk write — noticeable on HDDs."),
    "ntfs_8dot3": (
        "Без коротких імен 8.3 (NTFS)",
        "Windows не створює для кожного нового файлу додаткове ім'я в стилі DOS — швидше в папках із тисячами файлів.",
        "No 8.3 short names (NTFS)",
        "Windows stops creating an extra DOS-style name for every new file — faster in folders with thousands of files."),
    "w10_news_off": (
        "Прибрати «Новини та інтереси»",
        "Погода й новини зникають з панелі завдань і перестають вантажитися у фоні.",
        "Remove News and interests",
        "Weather and news leave the taskbar and stop loading in the background."),
    "w10_cortana_off": (
        "Вимкнути Cortana",
        "Кнопка Cortana зникає, асистент не працює у фоні.",
        "Turn off Cortana",
        "The Cortana button disappears and the assistant stops running in the background."),
    "w10_ink_off": (
        "Вимкнути Windows Ink Workspace",
        "Робоча область для пера не запускається. Не вмикайте, якщо малюєте пером.",
        "Turn off Windows Ink Workspace",
        "The pen workspace no longer starts. Skip this if you draw with a pen."),
    "w10_meetnow_off": (
        "Прибрати «Провести зустріч»",
        "Кнопка Skype Meet Now зникає з панелі завдань.",
        "Remove Meet Now",
        "The Skype Meet Now button leaves the taskbar."),
    # ── Windows 11: AI і реклама ──
    "ai_copilot": (
        "Вимкнути Copilot",
        "Кнопка й бокова панель Copilot зникають, клавіша Copilot його не відкриває. На нових збірках Windows 11 Copilot — окрема програма, яку ця політика не вимикає: OptimaX перевірить це й підкаже, а саму програму можна видалити в «Вбудованих додатках».",
        "Turn off Copilot",
        "The Copilot button and pane go away and the Copilot key no longer opens it. On recent Windows 11 builds Copilot is a separate app this policy does not turn off: OptimaX checks for it and tells you; the app itself can be removed under Built-in apps."),
    "ai_recall": (
        "Вимкнути Recall",
        "Windows не робить знімків екрана для «пам'яті» й прибирає компонент Recall. Стосується ПК Copilot+.",
        "Turn off Recall",
        "Windows stops taking screen snapshots for its \"memory\" and removes the Recall component. Applies to Copilot+ PCs."),
    "ai_click_to_do": (
        "Вимкнути Click to Do",
        "AI-дії над вмістом екрана (Win + клік) більше не запускаються.",
        "Turn off Click to Do",
        "AI actions on screen content (Win + click) no longer start."),
    "ai_apps": (
        "Без AI у Paint, Блокноті й Параметрах",
        "Прибирає Cocreator, генеративну заливку й Image Creator у Paint, AI-функції Блокнота та AI-агента в Параметрах.",
        "No AI in Paint, Notepad and Settings",
        "Removes Cocreator, Generative fill and Image Creator in Paint, Notepad's AI features and the Settings AI agent."),
    "ai_edge": (
        "Без Copilot в Edge",
        "Бокова панель і кнопка Copilot зникають, Edge не читає вміст сторінок для AI і не пропонує «переписати» текст.",
        "No Copilot in Edge",
        "The sidebar and Copilot button go away; Edge stops reading pages for AI and offering to rewrite text."),
    "ads_start": (
        "Без рекомендацій у «Пуск»",
        "Розділ «Рекомендовано» не показує рекламу програм, а значок облікового запису — нагадувань від Microsoft.",
        "No Start recommendations",
        "Recommended no longer advertises apps and the account icon stops showing Microsoft prompts."),
    "ads_tips": (
        "Без порад, пропозицій і тихого встановлення",
        "Windows не підсовує «поради», не пропонує додатки в «Пуск» і Параметрах і сама не встановлює ігри та програми-рекламу.",
        "No tips, suggestions or silent installs",
        "Windows stops pushing tips, suggesting apps in Start and Settings, and silently installing promoted games and apps."),
    "ads_explorer": (
        "Без реклами OneDrive у Провіднику",
        "Провідник більше не показує банери «спробуйте OneDrive» і Microsoft 365.",
        "No OneDrive ads in File Explorer",
        "File Explorer stops showing \"try OneDrive\" and Microsoft 365 banners."),
    "ads_setup_nag": (
        "Без екрана «Завершіть налаштування пристрою»",
        "Після оновлень Windows не відкриває на весь екран пропозиції Microsoft 365, OneDrive і Game Pass.",
        "No \"Finish setting up your device\" screen",
        "After updates Windows no longer opens full-screen Microsoft 365, OneDrive and Game Pass offers."),
    "ads_lockscreen": (
        "Без «цікавих фактів» на екрані блокування",
        "На екрані блокування лишається тільки картинка — без підказок і реклами.",
        "No fun facts on the lock screen",
        "The lock screen shows only the picture — no tips or ads."),
    "search_no_bing": (
        "Пошук без Bing",
        "Пошук у «Пуск» шукає лише файли й програми на ПК — швидше й без відправлення запитів в інтернет.",
        "Search without Bing",
        "Start search looks only for files and apps on the PC — faster, and nothing is sent to the web."),
    # ── Провідник і панель завдань ──
    "classic_context": (
        "Класичне контекстне меню",
        "Повне меню правої кнопки, як у Windows 10, — без проміжного «Показати більше параметрів».",
        "Classic context menu",
        "The full right-click menu like Windows 10 — no \"Show more options\" step."),
    "taskbar_end_task": (
        "«Завершити завдання» на панелі завдань",
        "Правий клік по зависаючій програмі на панелі завдань — і її можна закрити без Диспетчера задач.",
        "End task on the taskbar",
        "Right-click a frozen app on the taskbar to close it without Task Manager."),
    "explorer_this_pc": (
        "Провідник відкривається на «Цей ПК»",
        "Одразу видно диски замість останніх файлів і «Головної».",
        "File Explorer opens to This PC",
        "You see your drives right away instead of recent files and Home."),
    "explorer_fast_folders": (
        "Швидкі папки в Провіднику",
        "Провідник не вгадує тип кожної папки («Музика», «Фото») — великі папки з тисячами файлів відкриваються без «зелених смужок».",
        "Fast folders in File Explorer",
        "Explorer stops guessing each folder's type (Music, Pictures) — huge folders open without the green loading bar."),
    "explorer_no_gallery": (
        "Прибрати «Галерею» з Провідника",
        "Розділ «Галерея» зникає з лівої панелі — менше сканування фото у фоні.",
        "Remove Gallery from File Explorer",
        "Gallery leaves the navigation pane — less background photo scanning."),
    "explorer_no_recent": (
        "Без недавніх файлів і частих папок",
        "Швидкий доступ не показує, що ви відкривали нещодавно, — приватніше й трохи швидше.",
        "No recent files or frequent folders",
        "Quick access stops listing what you opened recently — more private and a little faster."),
    "ctx_menu_clean": (
        "Менше зайвого в контекстному меню",
        "Прибирає «Поділитися», «Надати доступ», «Відновити попередню версію», «Передати на пристрій» і «Запитати Copilot».",
        "Less context-menu clutter",
        "Removes Share, Give access to, Restore previous versions, Cast to Device and Ask Copilot."),
    # ── Оновлення Windows ──
    "wu_no_drivers": (
        "Не ставити драйвери через Windows Update",
        "Windows Update перестане підміняти ваш драйвер відеокарти чи звуку старішою версією. Драйвери оновлюйте з сайту виробника.",
        "No drivers from Windows Update",
        "Windows Update stops replacing your GPU or audio driver with an older one. Update drivers from the vendor's site."),
    "wu_no_auto_reboot": (
        "Без перезавантаження, поки ви за ПК",
        "Windows не перезавантажиться сама посеред гри чи роботи, а дочекається, поки ви вийдете з системи.",
        "No restarts while you're signed in",
        "Windows won't restart on its own mid-game or mid-work; it waits until you sign out."),
    "wu_pause": (
        "Пауза оновлень на 5 тижнів",
        "Жодних оновлень 35 днів — зручно перед турніром чи дедлайном. Патчі безпеки теж чекатимуть, тому не тримайте паузу постійно.",
        "Pause updates for 5 weeks",
        "No updates for 35 days — handy before a tournament or deadline. Security patches wait too, so don't keep it paused forever."),
    "wu_lock_version": (
        "Зафіксувати поточну версію Windows",
        "Windows лишиться на поточній версії (наприклад, 24H2) і отримуватиме лише патчі безпеки — без великих оновлень, що ламають налаштування.",
        "Lock the current Windows version",
        "Windows stays on its current version (e.g., 24H2) and gets only security patches — no big feature updates that reset settings."),
    # ── Звук ──
    "audio_fx_off": (
        "Вимкнути покращення звуку",
        "Без «покращень» драйвера (віртуальний об'ємний звук, еквалайзери) — менша затримка й менше тріску. Якщо звук став гіршим — відкотіть.",
        "Turn off audio enhancements",
        "No driver \"enhancements\" (virtual surround, EQ) — lower latency and less crackling. If the sound gets worse, roll back."),
    "audio_no_ducking": (
        "Не приглушувати звук під час дзвінків",
        "Коли в Discord чи Teams хтось говорить, гра й музика не стають тихішими.",
        "Don't lower volume during calls",
        "When someone talks in Discord or Teams, the game and music stay at full volume."),
    # ── Система ──
    "fast_startup_off": (
        "Вимкнути швидкий запуск",
        "«Завершення роботи» вимикає ПК повністю: менше глюків драйверів, коректна робота з другою ОС, оновлення ставляться як слід. На SSD різниця в часі запуску майже непомітна.",
        "Turn off Fast Startup",
        "Shut down really powers off: fewer driver glitches, proper dual boot, updates install correctly. On an SSD the boot-time difference is barely noticeable."),
    # ── Вбудовані додатки Windows 11 ──
    "remove_clipchamp": ("Видалити Clipchamp", "Відеоредактор Microsoft разом з пунктом у контекстному меню.",
                         "Remove Clipchamp", "Microsoft's video editor, including its context-menu entry."),
    "remove_news": ("Видалити Новини, Погоду й Bing", "Додатки Microsoft News, Weather і Bing Search.",
                    "Remove News, Weather and Bing", "The Microsoft News, Weather and Bing Search apps."),
    "remove_teams": ("Видалити Teams (особистий)", "Безкоштовний Teams, що стартує разом з Windows. Робочий Teams від компанії не чіпаємо.",
                     "Remove Teams (personal)", "The free Teams that starts with Windows. A work Teams from your company is left alone."),
    "remove_outlook": ("Видалити новий Outlook", "Додаток Outlook (new), який замінив «Пошту».",
                       "Remove the new Outlook", "The Outlook (new) app that replaced Mail."),
    "remove_devhome": ("Видалити Dev Home", "Панель для розробників, яка більшості не потрібна.",
                       "Remove Dev Home", "A developer dashboard most people don't need."),
    "remove_todo": ("Видалити Microsoft To Do", "Список справ Microsoft.",
                    "Remove Microsoft To Do", "Microsoft's to-do list app."),
    "remove_family": ("Видалити Microsoft Family", "Батьківський контроль. Не видаляйте, якщо ним користуєтеся.",
                      "Remove Microsoft Family", "Parental controls. Keep it if you use them."),
    "remove_copilot": ("Видалити додаток Copilot", "Сам додаток Copilot. Його можна повернути з Microsoft Store.",
                       "Remove the Copilot app", "The Copilot app itself. You can get it back from the Microsoft Store."),
    "remove_quickassist": ("Видалити «Швидку допомогу»", "Віддалена допомога Microsoft. Шахраї часто просять її запустити.",
                           "Remove Quick Assist", "Microsoft's remote help. Scammers often ask people to open it."),
    "remove_feedback": ("Видалити Центр відгуків", "Додаток для відгуків Microsoft.",
                        "Remove Feedback Hub", "Microsoft's feedback app."),
    "remove_tips": ("Видалити «Поради» й «Довідку»", "Додатки Tips (Get Started) і Get Help.",
                    "Remove Tips and Get Help", "The Tips (Get Started) and Get Help apps."),
    "remove_powerautomate": ("Видалити Power Automate", "Автоматизація дій для офісу.",
                             "Remove Power Automate", "Office task automation."),
    "remove_edge": ("Видалити Microsoft Edge",
                    "Сам браузер. WebView2, на якому працюють інші програми, лишається; закладки й паролі Edge — теж. "
                    "Потрібен інший браузер. Оновлення Windows може повернути Edge.",
                    "Remove Microsoft Edge",
                    "The browser itself. WebView2, which other apps rely on, stays, and so do Edge bookmarks and "
                    "passwords. Another browser is required. A Windows update may bring Edge back."),
    "remove_365": ("Видалити Microsoft 365 Copilot", "Додаток-вітрина Office (Microsoft 365). Самі Word, Excel і "
                   "PowerPoint лишаються.",
                   "Remove Microsoft 365 Copilot", "The Office (Microsoft 365) hub app. Word, Excel and PowerPoint "
                   "themselves stay."),
    "remove_widgets": ("Видалити віджети", "Панель віджетів із новинами й погодою разом із її фоновими процесами.",
                       "Remove Widgets", "The news and weather widgets board and its background processes."),
    "remove_phonelink": ("Видалити «Зв'язок із телефоном»", "Не видаляйте, якщо читаєте сповіщення чи SMS телефона на "
                         "ПК.",
                         "Remove Phone Link", "Keep it if you read phone notifications or texts on the PC."),
    "remove_promo": ("Видалити рекламні додатки", "Candy Crush та інші ігри King і LinkedIn, які Windows ставить сама.",
                     "Remove promoted apps", "Candy Crush and other King games, and LinkedIn, which Windows installs "
                     "by itself."),
    "remove_cortana": ("Видалити додаток Cortana", "Сам асистент Cortana (Windows 10 і ранні Windows 11).",
                       "Remove the Cortana app", "The Cortana assistant (Windows 10 and early Windows 11)."),
}
