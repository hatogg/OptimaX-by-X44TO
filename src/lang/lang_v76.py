"""OptimaX — переклади 7.6: «Інструменти» плитками, «Готовність до ігор», «Що обмежує FPS», «Оптимізація Steam»,
«Керування пристроями», потоки гри в профілях, нижчий пріоритет фону в режимі гри."""

STRINGS = {
    # ── «Інструменти» ──
    "nav.tools": ("Інструменти", "Tools"),
    "tools.sub": ("Усе для заліза, ігор і Windows — плиткою. Натисніть, щоб відкрити.",
                  "Everything for hardware, games and Windows as tiles. Click one to open it."),
    "tools.back": ("Назад до інструментів", "Back to Tools"),
    "tools.g.games": ("ІГРИ", "GAMES"),
    "tools.g.hw": ("ЗАЛІЗО", "HARDWARE"),
    "tools.g.sys": ("WINDOWS І МЕРЕЖА", "WINDOWS & NETWORK"),
    "tools.t.gameready": ("Готовність до ігор", "Game readiness"),
    "tools.t.bottleneck": ("Що обмежує FPS", "What limits FPS"),
    "tools.t.steam": ("Оптимізація Steam", "Steam optimization"),
    "tools.t.devices": ("Керування пристроями", "Device control"),
    "tools.t.gputune": ("Кулери й андервольт", "Fans & undervolt"),
    "tools.s.issues": ("проблем: {n}", "{n} to fix"),
    "tools.s.ready": ("усе готово", "all set"),
    "tools.d.gameready": ("DirectX, Visual C++, підкачка, XMP, ReBAR, Гц",
                          "DirectX, Visual C++, pagefile, XMP, ReBAR, Hz"),
    "tools.d.bottleneck": ("Відеокарта чи процесор — вимір у грі",
                           "GPU or CPU — measured in game"),
    "tools.d.steam": ("Автозапуск, оверлей, завантаження під час гри",
                      "Autostart, overlay, downloads while playing"),
    "tools.d.devices": ("MSI Mode, ядро й пріоритет переривань",
                        "MSI mode, interrupt core and priority"),
    "tools.d.overlay": ("FPS, 1% low і датчики поверх гри",
                        "FPS, 1% low and sensors over the game"),
    "tools.d.procs": ("Що працювало у фоні під час гри",
                      "What ran in the background while you played"),
    "tools.d.latency": ("DPC/ISR і затримка системи", "DPC/ISR and system latency"),
    "tools.d.overview": ("Стан ПК одним екраном", "Your PC at a glance"),
    "tools.d.info": ("Повний перелік заліза", "Full hardware list"),
    "tools.d.sensors": ("Температури, частоти, споживання",
                        "Temperatures, clocks, power"),
    "tools.d.build": ("Чи все налаштовано в збірці", "Is the build set up right"),
    "tools.d.cpu": ("Як CPU-Z: ядра, кеш, частоти",
                    "Like CPU-Z: cores, cache, clocks"),
    "tools.d.gpu": ("Як GPU-Z: драйвер, BIOS, PCIe",
                    "Like GPU-Z: driver, BIOS, PCIe"),
    "tools.d.vram": ("Перевірка відеопам'яті", "Video memory test"),
    "tools.d.ram": ("Модулі, таймінги, перевірка", "Modules, timings, test"),
    "tools.d.storage": ("Здоров'я й швидкість дисків", "Drive health and speed"),
    "tools.d.display": ("Частота, роздільність, кабель",
                        "Refresh rate, resolution, cable"),
    "tools.d.laptop": ("Батарея, живлення, ліміт заряду",
                       "Battery, power, charge limit"),
    "tools.d.stress": ("Стабільність під навантаженням", "Stability under load"),
    "tools.d.gputune": ("Крива кулерів, андервольт, тест",
                        "Fan curve, undervolt, test"),
    "tools.d.mouse": ("DPI, частота опитування, перевірка", "DPI, polling rate, test"),
    "tools.d.peripherals": ("Клавіатура, звук, USB", "Keyboard, audio, USB"),
    "tools.d.cleanup": ("Тимчасові файли й кеші", "Temp files and caches"),
    "tools.d.startup": ("Що запускається з Windows", "What starts with Windows"),
    "tools.d.apps": ("Встановлення й оновлення програм", "Install and update apps"),
    "tools.d.network": ("Пінг, DNS, затримка до серверів",
                        "Ping, DNS, server latency"),
    "tools.d.adblock": ("Реклама й трекери на рівні DNS",
                        "Ads and trackers via DNS"),
    "tools.d.windiag": ("Системні файли, оновлення, журнал",
                        "System files, updates, event log"),
    "tools.d.boot": ("Що сповільнює завантаження", "What slows down boot"),
    "tools.d.inspect": ("Перевірка ПК перед покупкою", "Check a PC before buying"),
    "tools.d.reports": ("Збережені звіти перевірок", "Saved check reports"),

    # ── «Керування пристроями» ──
    "dev.sub": ("MSI Mode, прив'язка переривань до ядра й їхній пріоритет — для відеокарти, мережі, звуку й USB.",
                "MSI mode, interrupt core binding and priority for the GPU, network, audio and USB."),
    "dev.note_t": ("Діє після перезавантаження. Кожну зміну можна повернути",
                   "Takes effect after a restart. Every change can be rolled back"),
    "dev.note_d": ("Виграш від прив'язки й пріоритету переривань не гарантовано — після зміни перевірте «Тестом "
                   "затримки». Ядро 0 і E-ядра OptimaX не пропонує.",
                   "Interrupt binding and priority don't guarantee a gain — check with the latency test afterwards. "
                   "OptimaX never offers core 0 or E-cores."),
    "dev.moved": ("MSI Mode і прив'язка переривань тепер — у плитці «Керування пристроями».",
                  "MSI mode and interrupt binding now live in the Device control tile."),
    "dev.open": ("Відкрити", "Open"),
    "dev.prio": ("Пріоритет:", "Priority:"),
    "dev.prio.0": ("Авто", "Auto"),
    "dev.prio.1": ("Низький", "Low"),
    "dev.prio.2": ("Звичайний", "Normal"),
    "dev.prio.3": ("Високий", "High"),
    "dev.prio_tip": ("Пріоритет переривань пристрою (DevicePriority). «Авто» — як вирішить драйвер.",
                     "Device interrupt priority (DevicePriority). Auto leaves it to the driver."),

    # ── «Готовність до ігор» ──
    "grd.sub": ("Чи є все, без чого ігри не запускаються або працюють гірше, ніж могли б.",
               "Is everything there that games need to start and run at their best."),
    "grd.check": ("Перевірити", "Check"),
    "grd.never": ("ще не перевіряли", "not checked yet"),
    "grd.never_d": ("Натисніть «Перевірити» — це кілька секунд і нічого не змінює.",
                   "Click Check — it takes a few seconds and changes nothing."),
    "grd.failed": ("Перевірка не вдалася", "Check failed"),
    "grd.rt": ("Компоненти Windows для ігор", "Windows components for games"),
    "grd.rt_d": ("Бібліотеки, без яких ігри падають на старті, і файл підкачки.",
                "Libraries without which games crash at launch, and the pagefile."),
    "grd.hw": ("Залізо й Windows", "Hardware & Windows"),
    "grd.hw_d": ("Те, що найбільше впливає на FPS: пам'ять, частота монітора, Resizable BAR, VBS, драйвер.",
                "What affects FPS the most: memory, refresh rate, Resizable BAR, VBS, driver."),
    "grd.install": ("Встановити", "Install"),
    "grd.open": ("Відкрити", "Open"),
    "grd.install_q": ("Встановити «{name}» з winget (офіційний пакет Microsoft)?",
                     "Install “{name}” from winget (official Microsoft package)?"),
    "grd.r.vc64": ("Visual C++ 2015–2022 (x64)", "Visual C++ 2015–2022 (x64)"),
    "grd.r.vc64.ok": ("Встановлено — 64-бітні ігри мають усе потрібне.",
                     "Installed — 64-bit games have what they need."),
    "grd.r.vc64.warn": ("Немає: багато ігор не запуститься з помилкою про MSVCP140.dll чи VCRUNTIME140.dll.",
                       "Missing: many games won't start, failing with MSVCP140.dll or VCRUNTIME140.dll."),
    "grd.r.vc86": ("Visual C++ 2015–2022 (x86)", "Visual C++ 2015–2022 (x86)"),
    "grd.r.vc86.ok": ("Встановлено — 32-бітні ігри й лаунчери мають усе потрібне.",
                     "Installed — 32-bit games and launchers have what they need."),
    "grd.r.vc86.warn": ("Немає: 32-бітні ігри та частина лаунчерів не запуститься.",
                       "Missing: 32-bit games and some launchers won't start."),
    "grd.r.dx9": ("DirectX 9–11 (додаткові бібліотеки)",
                 "DirectX 9–11 (extra libraries)"),
    "grd.r.dx9.ok": ("d3dx9_43, xinput1_3 і d3dx11_43 на місці — старі ігри запустяться.",
                    "d3dx9_43, xinput1_3 and d3dx11_43 are there — older games will start."),
    "grd.r.dx9.warn": ("Не вистачає файлів: {v}. Їх немає в самій Windows — без них падають старі ігри на DirectX "
                       "9–11.",
                      "Missing files: {v}. Windows doesn't include them — older DirectX 9–11 games crash without "
                      "them."),
    "grd.r.dotnet": (".NET Framework 4.8", ".NET Framework 4.8"),
    "grd.r.dotnet.ok": ("Встановлено.", "Installed."),
    "grd.r.dotnet.info": ("Стара версія — частина лаунчерів і модів може не запуститься.",
                         "An old version — some launchers and mods may not start."),
    "grd.r.dotnet.warn": ("Не знайдено — частина лаунчерів і модів не запуститься.",
                         "Not found — some launchers and mods won't start."),
    "grd.r.pagefile": ("Файл підкачки", "Pagefile"),
    "grd.r.pagefile.ok": ("Увімкнено, розмір вибирає Windows або задано достатній.",
                         "On, sized by Windows or large enough."),
    "grd.r.pagefile.warn": ("Вимкнено або замалий ({v}): ігри падають на завантаженнях, навіть коли пам'яті багато. "
                           "Поставте «Автоматично» в «Додаткових параметрах системи» → «Швидкодія» → «Віртуальна "
                           "пам'ять».",
                           "Off or too small ({v}): games crash while loading even with plenty of RAM. Set it to "
                           "Automatic in Advanced system settings → Performance → Virtual memory."),

    # ── «Що обмежує FPS» ──
    "bn.sub": ("Під час гри міряє відеокарту й найзавантаженіше ядро процесора і каже, що впирається. Нічого не "
               "змінює.",
               "Measures the GPU and the busiest CPU core while you play and tells you what's limiting FPS. Changes "
               "nothing."),
    "bn.never_t": ("Ще не міряли", "Not measured yet"),
    "bn.never": ("немає заміру", "no data"),
    "bn.never_d": ("Натисніть «Почати», перейдіть у гру за 10 секунд і грайте як завжди.",
                   "Click Start, switch to the game within 10 seconds and play as usual."),
    "bn.dur": ("Тривалість:", "Duration:"),
    "bn.start": ("Почати", "Start"),
    "bn.how": ("Чому ядро, а не загальне завантаження: гра впирається в головний потік. На 14 потоках загальне "
               "завантаження може бути 25 %, а ігрове ядро — 100 %.",
               "Why a core, not total load: games hit their main thread first. On 14 threads total load can read 25 % "
               "while the game's core is at 100 %."),
    "bn.wait": ("Переходьте в гру… {s} с", "Switch to the game… {s} s"),
    "bn.measuring": ("Міряємо… {s} с", "Measuring… {s} s"),
    "bn.no_gpu": ("  · завантаження відеокарти не читається — без нього висновку немає",
                  "  · GPU load isn't readable — no verdict without it"),
    "bn.no_gpu_badge": ("відеокарта не віддає завантаження — оновіть драйвер",
                        "the GPU doesn't report its load — update the driver"),
    "bn.failed": ("вимір перервано", "measurement stopped"),
    "bn.nums": ("GPU {gpu} % · ігрове ядро {core} % · CPU загалом {cpu} % · замірів {n}",
                "GPU {gpu} % · game core {core} % · CPU total {cpu} % · {n} samples"),
    "bn.v.gpu.t": ("Упирається у відеокарту", "GPU-bound"),
    "bn.v.gpu.short": ("відеокарта", "GPU"),
    "bn.v.gpu.d": ("Відеокарта працює на повну — це нормально й добре. Оптимізація Windows тут FPS майже не додасть: "
                   "приріст дають налаштування графіки й сама карта.",
                   "The GPU is fully busy — that's normal and fine. Windows tweaks add almost nothing here: graphics "
                   "settings and the card itself do."),
    "bn.v.cpu.t": ("Упирається в процесор", "CPU-bound"),
    "bn.v.cpu.short": ("процесор", "CPU"),
    "bn.v.cpu.d": ("Ігрове ядро завантажене повністю, а відеокарта чекає. Тут оптимізація справді допомагає.",
                   "The game's core is maxed out while the GPU waits. This is where optimization really helps."),
    "bn.v.cap.t": ("FPS тримає обмеження", "FPS is capped"),
    "bn.v.cap.short": ("ліміт", "cap"),
    "bn.v.cap.d": ("І відеокарта, і процесор відпочивають — кадри обмежує V-Sync, ліміт FPS у грі чи драйвері або "
                   "частота монітора.",
                   "Both GPU and CPU have headroom — frames are limited by V-Sync, an FPS cap in the game or driver, "
                   "or "
                   "the monitor's refresh rate."),
    "bn.v.mixed.t": ("Збалансовано", "Balanced"),
    "bn.v.mixed.short": ("баланс", "balanced"),
    "bn.v.mixed.d": ("Ні відеокарта, ні ігрове ядро не впираються повністю — у різних сценах обмежує то одне, то інше.",
                     "Neither the GPU nor the game core is maxed out — different scenes are limited by one or the "
                     "other."),
    "bn.v.idle.t": ("Гри не було видно", "No game detected"),
    "bn.v.idle.short": ("без гри", "no game"),
    "bn.v.idle.d": ("Під час заміру ні відеокарта, ні процесор не працювали. Запустіть гру й поміряйте знову.",
                    "Neither the GPU nor the CPU was busy. Start a game and measure again."),
    "bn.advice": ("Що з цим робити", "What to do about it"),
    "bn.advice_d": ("Лише те, що реально змінює FPS у цьому випадку.",
                    "Only what actually changes FPS in this case."),
    "bn.adv.none": ("Спершу поміряйте — поради залежать від того, що обмежує FPS.",
                    "Measure first — the advice depends on what limits FPS."),
    "bn.adv.gpu.1": ("Знизьте найважчі налаштування: тіні, об'ємне освітлення, трасування променів.",
                     "Lower the heaviest settings: shadows, volumetric lighting, ray tracing."),
    "bn.adv.gpu.2": ("Увімкніть апскейлер (FSR / DLSS / XeSS) у режимі «Якість» — це +20–40 % без помітної втрати "
                     "картинки.",
                     "Turn on an upscaler (FSR / DLSS / XeSS) on Quality — +20–40 % with little visible loss."),
    "bn.adv.gpu.3": ("Андервольт і більший ліміт живлення карти («Кулери й андервольт») дають кілька відсотків.",
                     "Undervolting and a higher power limit (Fans & undervolt) give a few percent."),
    "bn.adv.gpu.4": ("Перевірте Resizable BAR / SAM у «Готовності до ігор» — у нових іграх це до +10 %.",
                     "Check Resizable BAR / SAM in Game readiness — up to +10 % in newer games."),
    "bn.adv.cpu.1": ("Перевірте XMP / EXPO: пам'ять на базовій частоті — найчастіша причина низьких 1% low.",
                     "Check XMP / EXPO: memory at base speed is the most common cause of low 1% lows."),
    "bn.adv.cpu.2": ("Увімкніть режим гри з профілем «Мінімальна затримка» — фон менше заважає ігровому ядру.",
                     "Turn on game mode with the Low latency profile — background work disturbs the game core less."),
    "bn.adv.cpu.3": ("У профілі гри поставте «Потоки гри»: P-ядра на Intel 12–14 покоління чи V-Cache на X3D.",
                     "In the game's profile set Game threads: P-cores on Intel 12th–14th gen or V-Cache on X3D."),
    "bn.adv.cpu.4": ("VBS («Цілісність пам'яті») забирає кілька відсотків саме в таких іграх.",
                     "VBS (Memory integrity) costs a few percent in exactly these games."),
    "bn.adv.cpu.5": ("Підніміть графіку: відеокарта простоює, тож вищі налаштування майже не знизять FPS.",
                     "Raise graphics settings: the GPU is idle, so higher settings will barely lower FPS."),
    "bn.adv.cap.1": ("Перевірте V-Sync і ліміт FPS у грі та в панелі драйвера.",
                     "Check V-Sync and the FPS cap in the game and in the driver panel."),
    "bn.adv.cap.2": ("Переконайтеся, що монітор працює на максимальній частоті («Готовність до ігор»).",
                     "Make sure the monitor runs at its maximum refresh rate (Game readiness)."),
    "bn.adv.cap.3": ("Якщо ліміт поставили свідомо — усе гаразд: рівні кадри кращі за стрибки.",
                     "If you set the cap on purpose, that's fine: steady frames beat swings."),
    "bn.adv.mixed.1": ("Поміряйте в найважчій сцені гри — там видно, що обмежує насправді.",
                       "Measure in the heaviest scene of the game — that shows what really limits it."),
    "bn.adv.mixed.2": ("Почніть із «Готовності до ігор»: XMP, частота монітора, ReBAR.",
                       "Start with Game readiness: XMP, refresh rate, ReBAR."),
    "bn.adv.idle.1": ("Запустіть гру, натисніть «Почати» і перейдіть у гру за 10 секунд.",
                      "Start a game, click Start and switch to the game within 10 seconds."),
    "bn.go_ready": ("Відкрити «Готовність до ігор»", "Open Game readiness"),
    "bn.cores": ("Розклад ядер", "Core layout"),
    "bn.cores_d": ("Куди Windows ставить гру на цьому процесорі.",
                   "Where Windows places the game on this CPU."),
    "bn.topo_h": ("P-ядер: {p} · E-ядер: {e} · потоків: {t}",
                  "P-cores: {p} · E-cores: {e} · threads: {t}"),
    "bn.topo": ("Ядер: {p} · потоків: {t}", "Cores: {p} · threads: {t}"),
    "bn.sched.hybrid": ("Гібридний процесор: Windows має ставити гру на P-ядра, а фон — на E-ядра. Іноді гра потрапляє "
                        "на E-ядра — тоді допомагають «Потоки гри: P-ядра» в профілі гри.",
                        "Hybrid CPU: Windows should put the game on P-cores and background work on E-cores. Sometimes "
                        "the game lands on E-cores — Game threads: P-cores in its profile fixes that."),
    "bn.sched.x3d": ("Двокристальний X3D: ігри найшвидші на кристалі з 3D V-Cache. Якщо драйвер чипсета AMD не "
                     "переводить гру туди сам — «Потоки гри: V-Cache» у профілі гри.",
                     "Dual-CCD X3D: games run fastest on the 3D V-Cache die. If the AMD chipset driver doesn't move "
                     "the "
                     "game there itself, use Game threads: V-Cache in its profile."),
    "bn.sched.plain": ("Звичайний процесор: усі ядра однакові, Windows розподіляє гру сама. «Без потоку 0» у профілі "
                       "гри іноді вирівнює фреймтайм.",
                       "Regular CPU: all cores are equal and Windows schedules the game itself. Without thread 0 in "
                       "the game's profile sometimes evens out frametimes."),

    # ── «Оптимізація Steam» ──
    "stm.sub": ("Що OptimaX змінює сам, і що вимкнути в самому Steam — з кнопкою до потрібної сторінки.",
               "What OptimaX changes itself, and what to turn off in Steam — with a button to the right page."),
    "stm.found": ("Steam знайдено", "Steam found"),
    "stm.not_found": ("Steam не знайдено", "Steam not found"),
    "stm.ours": ("Змінює OptimaX", "Changed by OptimaX"),
    "stm.ours_d": ("Через журнал — повертається одним кліком.",
                  "Through the journal — rolls back in one click."),
    "stm.autostart": ("Запускати Steam разом із Windows",
                      "Start Steam with Windows"),
    "stm.autostart_d": ("Вимкніть — Windows завантажується швидше, а Steam відкриється, коли запустите гру.",
                       "Turn off — Windows boots faster and Steam opens when you launch a game."),
    "stm.saved": ("Готово", "Done"),
    "stm.game_mode": ("Під час гри режим гри знижує пріоритет вбудованого браузера Steam (steamwebhelper) — "
                     "перемикач «Тихіший фон» у розділі «Ігри».",
                     "While you play, game mode lowers the priority of Steam's built-in browser (steamwebhelper) — "
                     "the Quieter background toggle in Games."),
    "stm.to_games": ("До режиму гри", "Game mode"),
    "stm.in_steam": ("У налаштуваннях Steam", "In Steam settings"),
    "stm.in_steam_d": ("Ці налаштування Steam зберігає у своїх файлах і хмарі, тож OptimaX їх не переписує — кнопка "
                      "відкриває потрібну сторінку.",
                      "Steam keeps these in its own files and cloud, so OptimaX doesn't rewrite them — the button "
                      "opens "
                      "the right page."),
    "stm.open": ("Відкрити в Steam", "Open in Steam"),
    "stm.i.overlay": ("Оверлей Steam — вимкнути", "Steam overlay — turn off"),
    "stm.i.overlay.d": ("«В грі» → «Оверлей Steam». Мінус кілька процесів поверх гри. Лишіть, якщо користуєтеся "
                       "чатом чи скриншотами Steam.",
                       "In-game → Steam Overlay. A few fewer processes over the game. Keep it if you use Steam chat or "
                       "screenshots."),
    "stm.i.downloads": ("Завантаження під час гри — заборонити",
                       "Downloads while playing — block"),
    "stm.i.downloads.d": ("«Завантаження» → «Дозволити завантаження під час гри» — вимкнути: оновлення не забирають "
                         "канал і диск посеред матчу.",
                         "Downloads → Allow downloads during gameplay — off: updates won't grab bandwidth and disk "
                         "mid-match."),
    "stm.i.shaders": ("Попереднє кешування шейдерів — лишити",
                     "Shader pre-caching — keep on"),
    "stm.i.shaders.d": ("«Завантаження» → «Попереднє кешування шейдерів»: з ним менше статерів у перші хвилини гри. "
                       "Вимикати не варто.",
                       "Downloads → Shader Pre-Caching: fewer stutters in a game's first minutes. Don't turn it off."),
    "stm.i.webgpu": ("Апаратне прискорення інтерфейсу", "UI hardware acceleration"),
    "stm.i.webgpu.d": ("«Інтерфейс» → прискорення відображення веб-сторінок на GPU. На слабкій чи вбудованій графіці "
                      "вимкнення звільняє відеопам'ять; на сильній карті лишіть.",
                      "Interface → GPU-accelerated rendering in web views. On weak or integrated graphics turning it "
                      "off frees VRAM; on a strong card keep it."),
    "stm.i.library": ("Бібліотека — легкий режим", "Library — light mode"),
    "stm.i.library.d": ("«Бібліотека»: режим низької продуктивності, низької пропускної здатності й без вмісту "
                       "спільноти — Steam менше вантажить процесор і мережу у фоні.",
                       "Library: low performance mode, low bandwidth mode and no community content — Steam uses less "
                       "CPU and network in the background."),

    # ── профіль гри: потоки й затримка ──
    "gprof.threads_t": ("Потоки гри", "Game threads"),
    "gprof.threads_d": ("На яких ядрах працювати грі. Діє, поки гра працює, — повертати нічого. Античит може не дати "
                        "змінити свій процес — тоді OptimaX так і напише.",
                        "Which cores the game runs on. Lasts while the game runs — nothing to roll back. An anti-cheat "
                        "may refuse changes to its process; OptimaX will say so."),
    "gprof.threads.keep": ("Як вирішить Windows", "Let Windows decide"),
    "gprof.threads.no_cpu0": ("Без потоку 0", "Without thread 0"),
    "gprof.threads.pcores": ("Лише P-ядра", "P-cores only"),
    "gprof.threads.vcache": ("Лише V-Cache", "V-Cache only"),
    "gprof.threads_na": ("  · «{mode}» не підходить цьому процесору — потоки не змінено",
                         "  · “{mode}” doesn't fit this CPU — threads left alone"),
    "gprof.threads_set": ("  · {exe}: потоки {cpus}", "  · {exe}: threads {cpus}"),
    "gprof.threads_fail": ("  · {exe}: потоки змінити не вдалося (схоже, захищає античит)",
                           "  · {exe}: couldn't change threads (likely protected by an anti-cheat)"),
    "gprof.delay_t": ("Затримка після запуску", "Delay after launch"),
    "gprof.delay_d": ("Пріоритет і потоки — через стільки секунд після запуску гри: не заважає завантаженню й "
                      "античиту.",
                      "Priority and threads apply this many seconds after launch, so loading and the anti-cheat aren't "
                      "disturbed."),
    "gprof.delay_unit": ("с", "s"),
    "gprof.sum_threads": ("потоки: {v}", "threads: {v}"),
    "gprof.sum_delay": ("через {s} с", "after {s} s"),

    # ── режим гри ──
    "g.tiles": ("ЩО РОБИТЬ РЕЖИМ ГРИ", "WHAT GAME MODE DOES"),
    "g.hotkey": ("Ctrl+Alt+G — увімкнути з гри", "Ctrl+Alt+G — toggle in game"),
    "g.opt.bg_low": ("Тихіший фон", "Quieter background"),
    "g.opt.bg_low.d": ("Браузери й лаунчери на час гри — з нижчим пріоритетом. Discord і запис не чіпаємо.",
                       "Browsers and launchers get lower priority while you play. Discord and recording are left "
                       "alone."),
    "g.bg_low": ("  · фонових програм із нижчим пріоритетом: {n}",
                 "  · background apps with lower priority: {n}"),
    "g.opt.winkey": ("Блокувати Win", "Block the Win key"),
    "g.opt.winkey.d": ("У грі Win не відкриває «Пуск» і не викидає на робочий стіл. Поза грою працює як завжди.",
                       "In a game, Win no longer opens Start or drops you to the desktop. Outside games it works as "
                       "usual."),
    "g.winkey": ("  · клавіша Win у грі заблокована",
                 "  · Win key blocked in games"),
    "g.winkey_fail": ("  · клавішу Win заблокувати не вдалося",
                      "  · couldn't block the Win key"),

    # ── масштаб інтерфейсу ──
    "set.scale": ("Масштаб інтерфейсу", "Interface scale"),
    "set.scale.d": ("Більший — для 4K без масштабування Windows і телевізора, менший — щоб більше вміщалося на "
                    "ноутбуці. Поверх масштабу Windows.",
                    "Larger for 4K without Windows scaling or a TV, smaller to fit more on a laptop. On top of the "
                    "Windows scale."),
    "set.scale.auto": ("Як у Windows", "As Windows"),
    "set.scale_restart": ("Масштаб зміниться після перезапуску.", "The scale changes after a restart."),

    # ── «Що нового» 7.6 ──
    "wn.760.ui": ("«Масштаб інтерфейсу» в «Налаштуваннях» — для 4K, ноутбуків і телевізорів. OptimaX тепер "
                  "українською й англійською: замість російської відкривається українська.",
                  "Interface scale in Settings for 4K screens, laptops and TVs. OptimaX now speaks Ukrainian and "
                  "English: Russian is gone, and it opens in Ukrainian instead."),
    "wn.760.tools": ("«Інструменти» — усе плитками: Hardware Center, миша, очищення, мережа й нові інструменти на "
                     "одній сторінці. Плитка відкриває інструмент, «←» повертає назад.",
                     "Tools as tiles: Hardware Center, mouse, cleanup, network and the new tools on one page. A tile "
                     "opens its tool, ← takes you back."),
    "wn.760.ready": ("«Готовність до ігор»: DirectX, Visual C++, .NET і підкачка з кнопкою «Встановити», плюс XMP, "
                     "Resizable BAR і частота монітора. «Оптимізація Steam» і «Керування пристроями» — поруч.",
                     "Game readiness: DirectX, Visual C++, .NET and the pagefile with an Install button, plus XMP, "
                     "Resizable BAR and refresh rate. Steam optimization and Device control are next to it."),
    "wn.760.fps": ("«Що обмежує FPS»: поміряйте під час гри — OptimaX скаже, що впирається (відеокарта, процесор чи "
                   "ліміт кадрів) і що з цим робити.",
                   "What limits FPS: measure while you play — OptimaX tells you whether the GPU, the CPU or a frame "
                   "cap "
                   "is the limit and what to do about it."),
    "wn.760.game": ("Режим гри плитками, «Тихіший фон» і «Блокувати Win» у грі. У профілі гри — «Потоки гри» (P-ядра, "
                    "V-Cache, без потоку 0) і затримка після запуску. FPS-оверлей стабільніший: рівний FPS, без «—» "
                    "після Alt+Tab, ігри у вікні.",
                    "Game mode as tiles, Quieter background and Block Win key in games. Game profiles get Game threads "
                    "(P-cores, V-Cache, without thread 0) and a launch delay. A steadier FPS overlay: smooth FPS, no "
                    "\"—\" after Alt+Tab, windowed games."),
    "wn.760.honest": ("Чесніша картка «Мій ПК»: різниця в межах похибки — «≈ 0%», а не приріст; підпис — дискретна "
                      "відеокарта. Виправлено відкат віджетів (Access denied), PrtSc і Win у тесті клавіатури, частоту "
                      "мишей Rapoo.",
                      "A more honest My PC card: a difference within noise shows as ≈ 0 %, not a gain, and the "
                      "discrete "
                      "GPU is named. Fixed the widgets rollback (Access denied), PrtSc and Win in the keyboard test "
                      "and "
                      "polling rate for Rapoo mice."),

    # ── анонімні результати тестів ──
    "stats.q_t": ("Поділитися результатом анонімно?",
                  "Share the result anonymously?"),
    "stats.q": ("Так автор OptimaX бачить, які зміни реально дають приріст на якому залізі, і робить програму "
                "точнішою. "
                "Надсилаються лише результат тесту, моделі заліза й живлення ноутбука — без імені, шляхів, серійних номерів і "
                "будь-якого "
                "ідентифікатора. Без вашого «так» нічого не піде; вимкнути можна в «Налаштуваннях». Дослівно:",
                "This shows the OptimaX author which changes really help on which hardware, so the program gets more "
                "accurate. Only the test result, hardware models and laptop power state are sent — no name, paths, serial numbers or "
                "any "
                "identifier. Nothing is sent without your yes; you can turn it off in Settings. Exactly this:"),
    "stats.yes": ("Надсилати", "Send"),
    "stats.set": ("Анонімно ділитися результатами тестів",
                  "Share test results anonymously"),
    "stats.set_d": ("Автоматично після кожного тесту: цифри до/після, моделі заліза, живлення ноутбука — без "
                    "імені, шляхів і ідентифікаторів.",
                    "Automatically after each test: before/after numbers, hardware models, laptop power state — "
                    "no name, paths or identifiers."),
}
