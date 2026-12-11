"""OptimaX — переклади 7.6: «Інструменти» плитками, «Готовність до ігор», «Що обмежує FPS», «Оптимізація Steam»,
«Керування пристроями», потоки гри в профілях, нижчий пріоритет фону в режимі гри."""

STRINGS = {
    # ── «Інструменти» ──
    "nav.tools": ("Інструменти", "Инструменты", "Tools"),
    "tools.sub": ("Усе для заліза, ігор і Windows — плиткою. Натисніть, щоб відкрити.",
                  "Всё для железа, игр и Windows — плиткой. Нажмите, чтобы открыть.",
                  "Everything for hardware, games and Windows as tiles. Click one to open it."),
    "tools.back": ("Назад до інструментів", "Назад к инструментам", "Back to Tools"),
    "tools.g.games": ("ІГРИ", "ИГРЫ", "GAMES"),
    "tools.g.hw": ("ЗАЛІЗО", "ЖЕЛЕЗО", "HARDWARE"),
    "tools.g.sys": ("WINDOWS І МЕРЕЖА", "WINDOWS И СЕТЬ", "WINDOWS & NETWORK"),
    "tools.t.gameready": ("Готовність до ігор", "Готовность к играм", "Game readiness"),
    "tools.t.bottleneck": ("Що обмежує FPS", "Что ограничивает FPS", "What limits FPS"),
    "tools.t.steam": ("Оптимізація Steam", "Оптимизация Steam", "Steam optimization"),
    "tools.t.devices": ("Керування пристроями", "Управление устройствами", "Device control"),
    "tools.t.gputune": ("Кулери й андервольт", "Кулеры и андервольт", "Fans & undervolt"),
    "tools.s.issues": ("проблем: {n}", "проблем: {n}", "{n} to fix"),
    "tools.s.ready": ("усе готово", "всё готово", "all set"),
    "tools.d.gameready": ("DirectX, Visual C++, підкачка, XMP, ReBAR, Гц",
                          "DirectX, Visual C++, подкачка, XMP, ReBAR, Гц",
                          "DirectX, Visual C++, pagefile, XMP, ReBAR, Hz"),
    "tools.d.bottleneck": ("Відеокарта чи процесор — вимір у грі", "Видеокарта или процессор — замер в игре",
                           "GPU or CPU — measured in game"),
    "tools.d.steam": ("Автозапуск, оверлей, завантаження під час гри", "Автозапуск, оверлей, загрузки во время игры",
                      "Autostart, overlay, downloads while playing"),
    "tools.d.devices": ("MSI Mode, ядро й пріоритет переривань", "MSI Mode, ядро и приоритет прерываний",
                        "MSI mode, interrupt core and priority"),
    "tools.d.overlay": ("FPS, 1% low і датчики поверх гри", "FPS, 1% low и датчики поверх игры",
                        "FPS, 1% low and sensors over the game"),
    "tools.d.procs": ("Що працювало у фоні під час гри", "Что работало в фоне во время игры",
                      "What ran in the background while you played"),
    "tools.d.latency": ("DPC/ISR і затримка системи", "DPC/ISR и задержка системы", "DPC/ISR and system latency"),
    "tools.d.overview": ("Стан ПК одним екраном", "Состояние ПК одним экраном", "Your PC at a glance"),
    "tools.d.info": ("Повний перелік заліза", "Полный список железа", "Full hardware list"),
    "tools.d.sensors": ("Температури, частоти, споживання", "Температуры, частоты, потребление",
                        "Temperatures, clocks, power"),
    "tools.d.build": ("Чи все налаштовано в збірці", "Всё ли настроено в сборке", "Is the build set up right"),
    "tools.d.cpu": ("Як CPU-Z: ядра, кеш, частоти", "Как CPU-Z: ядра, кеш, частоты",
                    "Like CPU-Z: cores, cache, clocks"),
    "tools.d.gpu": ("Як GPU-Z: драйвер, BIOS, PCIe", "Как GPU-Z: драйвер, BIOS, PCIe",
                    "Like GPU-Z: driver, BIOS, PCIe"),
    "tools.d.vram": ("Перевірка відеопам'яті", "Проверка видеопамяти", "Video memory test"),
    "tools.d.ram": ("Модулі, таймінги, перевірка", "Модули, тайминги, проверка", "Modules, timings, test"),
    "tools.d.storage": ("Здоров'я й швидкість дисків", "Здоровье и скорость дисков", "Drive health and speed"),
    "tools.d.display": ("Частота, роздільність, кабель", "Частота, разрешение, кабель",
                        "Refresh rate, resolution, cable"),
    "tools.d.laptop": ("Батарея, живлення, ліміт заряду", "Батарея, питание, лимит заряда",
                       "Battery, power, charge limit"),
    "tools.d.stress": ("Стабільність під навантаженням", "Стабильность под нагрузкой", "Stability under load"),
    "tools.d.gputune": ("Крива кулерів, андервольт, тест", "Кривая кулеров, андервольт, тест",
                        "Fan curve, undervolt, test"),
    "tools.d.mouse": ("DPI, частота опитування, перевірка", "DPI, частота опроса, проверка", "DPI, polling rate, test"),
    "tools.d.peripherals": ("Клавіатура, звук, USB", "Клавиатура, звук, USB", "Keyboard, audio, USB"),
    "tools.d.cleanup": ("Тимчасові файли й кеші", "Временные файлы и кеши", "Temp files and caches"),
    "tools.d.startup": ("Що запускається з Windows", "Что запускается с Windows", "What starts with Windows"),
    "tools.d.apps": ("Встановлення й оновлення програм", "Установка и обновление программ", "Install and update apps"),
    "tools.d.network": ("Пінг, DNS, затримка до серверів", "Пинг, DNS, задержка до серверов",
                        "Ping, DNS, server latency"),
    "tools.d.adblock": ("Реклама й трекери на рівні DNS", "Реклама и трекеры на уровне DNS",
                        "Ads and trackers via DNS"),
    "tools.d.windiag": ("Системні файли, оновлення, журнал", "Системные файлы, обновления, журнал",
                        "System files, updates, event log"),
    "tools.d.boot": ("Що сповільнює завантаження", "Что замедляет загрузку", "What slows down boot"),
    "tools.d.inspect": ("Перевірка ПК перед покупкою", "Проверка ПК перед покупкой", "Check a PC before buying"),
    "tools.d.reports": ("Збережені звіти перевірок", "Сохранённые отчёты проверок", "Saved check reports"),

    # ── «Керування пристроями» ──
    "dev.sub": ("MSI Mode, прив'язка переривань до ядра й їхній пріоритет — для відеокарти, мережі, звуку й USB.",
                "MSI Mode, привязка прерываний к ядру и их приоритет — для видеокарты, сети, звука и USB.",
                "MSI mode, interrupt core binding and priority for the GPU, network, audio and USB."),
    "dev.note_t": ("Діє після перезавантаження. Кожну зміну можна повернути",
                   "Действует после перезагрузки. Каждое изменение можно вернуть",
                   "Takes effect after a restart. Every change can be rolled back"),
    "dev.note_d": ("Виграш від прив'язки й пріоритету переривань не гарантовано — після зміни перевірте «Тестом "
                   "затримки». Ядро 0 і E-ядра OptimaX не пропонує.",
                   "Выигрыш от привязки и приоритета прерываний не гарантирован — после изменения проверьте «Тестом "
                   "задержки». Ядро 0 и E-ядра OptimaX не предлагает.",
                   "Interrupt binding and priority don't guarantee a gain — check with the latency test afterwards. "
                   "OptimaX never offers core 0 or E-cores."),
    "dev.moved": ("MSI Mode і прив'язка переривань тепер — у плитці «Керування пристроями».",
                  "MSI Mode и привязка прерываний теперь — в плитке «Управление устройствами».",
                  "MSI mode and interrupt binding now live in the Device control tile."),
    "dev.open": ("Відкрити", "Открыть", "Open"),
    "dev.prio": ("Пріоритет:", "Приоритет:", "Priority:"),
    "dev.prio.0": ("Авто", "Авто", "Auto"),
    "dev.prio.1": ("Низький", "Низкий", "Low"),
    "dev.prio.2": ("Звичайний", "Обычный", "Normal"),
    "dev.prio.3": ("Високий", "Высокий", "High"),
    "dev.prio_tip": ("Пріоритет переривань пристрою (DevicePriority). «Авто» — як вирішить драйвер.",
                     "Приоритет прерываний устройства (DevicePriority). «Авто» — как решит драйвер.",
                     "Device interrupt priority (DevicePriority). Auto leaves it to the driver."),

    # ── «Готовність до ігор» ──
    "grd.sub": ("Чи є все, без чого ігри не запускаються або працюють гірше, ніж могли б.",
               "Есть ли всё, без чего игры не запускаются или работают хуже, чем могли бы.",
               "Is everything there that games need to start and run at their best."),
    "grd.check": ("Перевірити", "Проверить", "Check"),
    "grd.never": ("ще не перевіряли", "ещё не проверяли", "not checked yet"),
    "grd.never_d": ("Натисніть «Перевірити» — це кілька секунд і нічого не змінює.",
                   "Нажмите «Проверить» — это несколько секунд и ничего не меняет.",
                   "Click Check — it takes a few seconds and changes nothing."),
    "grd.failed": ("Перевірка не вдалася", "Проверка не удалась", "Check failed"),
    "grd.rt": ("Компоненти Windows для ігор", "Компоненты Windows для игр", "Windows components for games"),
    "grd.rt_d": ("Бібліотеки, без яких ігри падають на старті, і файл підкачки.",
                "Библиотеки, без которых игры падают на старте, и файл подкачки.",
                "Libraries without which games crash at launch, and the pagefile."),
    "grd.hw": ("Залізо й Windows", "Железо и Windows", "Hardware & Windows"),
    "grd.hw_d": ("Те, що найбільше впливає на FPS: пам'ять, частота монітора, Resizable BAR, VBS, драйвер.",
                "То, что сильнее всего влияет на FPS: память, частота монитора, Resizable BAR, VBS, драйвер.",
                "What affects FPS the most: memory, refresh rate, Resizable BAR, VBS, driver."),
    "grd.install": ("Встановити", "Установить", "Install"),
    "grd.open": ("Відкрити", "Открыть", "Open"),
    "grd.install_q": ("Встановити «{name}» з winget (офіційний пакет Microsoft)?",
                     "Установить «{name}» из winget (официальный пакет Microsoft)?",
                     "Install “{name}” from winget (official Microsoft package)?"),
    "grd.r.vc64": ("Visual C++ 2015–2022 (x64)", "Visual C++ 2015–2022 (x64)", "Visual C++ 2015–2022 (x64)"),
    "grd.r.vc64.ok": ("Встановлено — 64-бітні ігри мають усе потрібне.",
                      "Установлено — 64-битные игры имеют всё нужное.",
                     "Installed — 64-bit games have what they need."),
    "grd.r.vc64.warn": ("Немає: багато ігор не запуститься з помилкою про MSVCP140.dll чи VCRUNTIME140.dll.",
                       "Нет: многие игры не запустятся с ошибкой про MSVCP140.dll или VCRUNTIME140.dll.",
                       "Missing: many games won't start, failing with MSVCP140.dll or VCRUNTIME140.dll."),
    "grd.r.vc86": ("Visual C++ 2015–2022 (x86)", "Visual C++ 2015–2022 (x86)", "Visual C++ 2015–2022 (x86)"),
    "grd.r.vc86.ok": ("Встановлено — 32-бітні ігри й лаунчери мають усе потрібне.",
                     "Установлено — 32-битные игры и лаунчеры имеют всё нужное.",
                     "Installed — 32-bit games and launchers have what they need."),
    "grd.r.vc86.warn": ("Немає: 32-бітні ігри та частина лаунчерів не запуститься.",
                       "Нет: 32-битные игры и часть лаунчеров не запустится.",
                       "Missing: 32-bit games and some launchers won't start."),
    "grd.r.dx9": ("DirectX 9–11 (додаткові бібліотеки)", "DirectX 9–11 (дополнительные библиотеки)",
                 "DirectX 9–11 (extra libraries)"),
    "grd.r.dx9.ok": ("d3dx9_43, xinput1_3 і d3dx11_43 на місці — старі ігри запустяться.",
                    "d3dx9_43, xinput1_3 и d3dx11_43 на месте — старые игры запустятся.",
                    "d3dx9_43, xinput1_3 and d3dx11_43 are there — older games will start."),
    "grd.r.dx9.warn": ("Не вистачає файлів: {v}. Їх немає в самій Windows — без них падають старі ігри на DirectX "
                       "9–11.",
                      "Не хватает файлов: {v}. Их нет в самой Windows — без них падают старые игры на DirectX 9–11.",
                      "Missing files: {v}. Windows doesn't include them — older DirectX 9–11 games crash without "
                      "them."),
    "grd.r.dotnet": (".NET Framework 4.8", ".NET Framework 4.8", ".NET Framework 4.8"),
    "grd.r.dotnet.ok": ("Встановлено.", "Установлено.", "Installed."),
    "grd.r.dotnet.info": ("Стара версія — частина лаунчерів і модів може не запуститься.",
                         "Старая версия — часть лаунчеров и модов может не запуститься.",
                         "An old version — some launchers and mods may not start."),
    "grd.r.dotnet.warn": ("Не знайдено — частина лаунчерів і модів не запуститься.",
                         "Не найдено — часть лаунчеров и модов не запустится.",
                         "Not found — some launchers and mods won't start."),
    "grd.r.pagefile": ("Файл підкачки", "Файл подкачки", "Pagefile"),
    "grd.r.pagefile.ok": ("Увімкнено, розмір вибирає Windows або задано достатній.",
                         "Включён, размер выбирает Windows или задан достаточный.",
                         "On, sized by Windows or large enough."),
    "grd.r.pagefile.warn": ("Вимкнено або замалий ({v}): ігри падають на завантаженнях, навіть коли пам'яті багато. "
                           "Поставте «Автоматично» в «Додаткових параметрах системи» → «Швидкодія» → «Віртуальна "
                           "пам'ять».",
                           "Выключен или слишком мал ({v}): игры падают на загрузках, даже когда памяти много. "
                           "Поставьте «Автоматически» в «Дополнительных параметрах системы» → «Быстродействие» → "
                           "«Виртуальная память».",
                           "Off or too small ({v}): games crash while loading even with plenty of RAM. Set it to "
                           "Automatic in Advanced system settings → Performance → Virtual memory."),

    # ── «Що обмежує FPS» ──
    "bn.sub": ("Під час гри міряє відеокарту й найзавантаженіше ядро процесора і каже, що впирається. Нічого не "
               "змінює.",
               "Во время игры замеряет видеокарту и самое загруженное ядро процессора и говорит, во что упирается. "
               "Ничего не меняет.",
               "Measures the GPU and the busiest CPU core while you play and tells you what's limiting FPS. Changes "
               "nothing."),
    "bn.never_t": ("Ще не міряли", "Ещё не замеряли", "Not measured yet"),
    "bn.never": ("немає заміру", "нет замера", "no data"),
    "bn.never_d": ("Натисніть «Почати», перейдіть у гру за 10 секунд і грайте як завжди.",
                   "Нажмите «Начать», перейдите в игру за 10 секунд и играйте как обычно.",
                   "Click Start, switch to the game within 10 seconds and play as usual."),
    "bn.dur": ("Тривалість:", "Длительность:", "Duration:"),
    "bn.start": ("Почати", "Начать", "Start"),
    "bn.how": ("Чому ядро, а не загальне завантаження: гра впирається в головний потік. На 14 потоках загальне "
               "завантаження може бути 25 %, а ігрове ядро — 100 %.",
               "Почему ядро, а не общая загрузка: игра упирается в главный поток. На 14 потоках общая загрузка может "
               "быть 25 %, а игровое ядро — 100 %.",
               "Why a core, not total load: games hit their main thread first. On 14 threads total load can read 25 % "
               "while the game's core is at 100 %."),
    "bn.wait": ("Переходьте в гру… {s} с", "Переходите в игру… {s} с", "Switch to the game… {s} s"),
    "bn.measuring": ("Міряємо… {s} с", "Замеряем… {s} с", "Measuring… {s} s"),
    "bn.no_gpu": ("  · завантаження відеокарти не читається — без нього висновку немає",
                  "  · загрузка видеокарты не читается — без неё вывода нет",
                  "  · GPU load isn't readable — no verdict without it"),
    "bn.no_gpu_badge": ("відеокарта не віддає завантаження — оновіть драйвер",
                        "видеокарта не отдаёт загрузку — обновите драйвер",
                        "the GPU doesn't report its load — update the driver"),
    "bn.failed": ("вимір перервано", "замер прерван", "measurement stopped"),
    "bn.nums": ("GPU {gpu} % · ігрове ядро {core} % · CPU загалом {cpu} % · замірів {n}",
                "GPU {gpu} % · игровое ядро {core} % · CPU в целом {cpu} % · замеров {n}",
                "GPU {gpu} % · game core {core} % · CPU total {cpu} % · {n} samples"),
    "bn.v.gpu.t": ("Упирається у відеокарту", "Упирается в видеокарту", "GPU-bound"),
    "bn.v.gpu.short": ("відеокарта", "видеокарта", "GPU"),
    "bn.v.gpu.d": ("Відеокарта працює на повну — це нормально й добре. Оптимізація Windows тут FPS майже не додасть: "
                   "приріст дають налаштування графіки й сама карта.",
                   "Видеокарта работает на полную — это нормально и хорошо. Оптимизация Windows здесь FPS почти не "
                   "добавит: прирост дают настройки графики и сама карта.",
                   "The GPU is fully busy — that's normal and fine. Windows tweaks add almost nothing here: graphics "
                   "settings and the card itself do."),
    "bn.v.cpu.t": ("Упирається в процесор", "Упирается в процессор", "CPU-bound"),
    "bn.v.cpu.short": ("процесор", "процессор", "CPU"),
    "bn.v.cpu.d": ("Ігрове ядро завантажене повністю, а відеокарта чекає. Тут оптимізація справді допомагає.",
                   "Игровое ядро загружено полностью, а видеокарта ждёт. Здесь оптимизация действительно помогает.",
                   "The game's core is maxed out while the GPU waits. This is where optimization really helps."),
    "bn.v.cap.t": ("FPS тримає обмеження", "FPS держит ограничение", "FPS is capped"),
    "bn.v.cap.short": ("ліміт", "лимит", "cap"),
    "bn.v.cap.d": ("І відеокарта, і процесор відпочивають — кадри обмежує V-Sync, ліміт FPS у грі чи драйвері або "
                   "частота монітора.",
                   "И видеокарта, и процессор отдыхают — кадры ограничивает V-Sync, лимит FPS в игре или драйвере "
                   "либо частота монитора.",
                   "Both GPU and CPU have headroom — frames are limited by V-Sync, an FPS cap in the game or driver, "
                   "or "
                   "the monitor's refresh rate."),
    "bn.v.mixed.t": ("Збалансовано", "Сбалансировано", "Balanced"),
    "bn.v.mixed.short": ("баланс", "баланс", "balanced"),
    "bn.v.mixed.d": ("Ні відеокарта, ні ігрове ядро не впираються повністю — у різних сценах обмежує то одне, то інше.",
                     "Ни видеокарта, ни игровое ядро не упираются полностью — в разных сценах ограничивает то одно, "
                     "то другое.",
                     "Neither the GPU nor the game core is maxed out — different scenes are limited by one or the "
                     "other."),
    "bn.v.idle.t": ("Гри не було видно", "Игры не было видно", "No game detected"),
    "bn.v.idle.short": ("без гри", "без игры", "no game"),
    "bn.v.idle.d": ("Під час заміру ні відеокарта, ні процесор не працювали. Запустіть гру й поміряйте знову.",
                    "Во время замера ни видеокарта, ни процессор не работали. Запустите игру и замерьте снова.",
                    "Neither the GPU nor the CPU was busy. Start a game and measure again."),
    "bn.advice": ("Що з цим робити", "Что с этим делать", "What to do about it"),
    "bn.advice_d": ("Лише те, що реально змінює FPS у цьому випадку.",
                    "Только то, что реально меняет FPS в этом случае.",
                    "Only what actually changes FPS in this case."),
    "bn.adv.none": ("Спершу поміряйте — поради залежать від того, що обмежує FPS.",
                    "Сначала замерьте — советы зависят от того, что ограничивает FPS.",
                    "Measure first — the advice depends on what limits FPS."),
    "bn.adv.gpu.1": ("Знизьте найважчі налаштування: тіні, об'ємне освітлення, трасування променів.",
                     "Снизьте самые тяжёлые настройки: тени, объёмное освещение, трассировку лучей.",
                     "Lower the heaviest settings: shadows, volumetric lighting, ray tracing."),
    "bn.adv.gpu.2": ("Увімкніть апскейлер (FSR / DLSS / XeSS) у режимі «Якість» — це +20–40 % без помітної втрати "
                     "картинки.",
                     "Включите апскейлер (FSR / DLSS / XeSS) в режиме «Качество» — это +20–40 % без заметной потери "
                     "картинки.",
                     "Turn on an upscaler (FSR / DLSS / XeSS) on Quality — +20–40 % with little visible loss."),
    "bn.adv.gpu.3": ("Андервольт і більший ліміт живлення карти («Кулери й андервольт») дають кілька відсотків.",
                     "Андервольт и больший лимит питания карты («Кулеры и андервольт») дают несколько процентов.",
                     "Undervolting and a higher power limit (Fans & undervolt) give a few percent."),
    "bn.adv.gpu.4": ("Перевірте Resizable BAR / SAM у «Готовності до ігор» — у нових іграх це до +10 %.",
                     "Проверьте Resizable BAR / SAM в «Готовности к играм» — в новых играх это до +10 %.",
                     "Check Resizable BAR / SAM in Game readiness — up to +10 % in newer games."),
    "bn.adv.cpu.1": ("Перевірте XMP / EXPO: пам'ять на базовій частоті — найчастіша причина низьких 1% low.",
                     "Проверьте XMP / EXPO: память на базовой частоте — самая частая причина низких 1% low.",
                     "Check XMP / EXPO: memory at base speed is the most common cause of low 1% lows."),
    "bn.adv.cpu.2": ("Увімкніть режим гри з профілем «Мінімальна затримка» — фон менше заважає ігровому ядру.",
                     "Включите режим игры с профилем «Минимальная задержка» — фон меньше мешает игровому ядру.",
                     "Turn on game mode with the Low latency profile — background work disturbs the game core less."),
    "bn.adv.cpu.3": ("У профілі гри поставте «Потоки гри»: P-ядра на Intel 12–14 покоління чи V-Cache на X3D.",
                     "В профиле игры поставьте «Потоки игры»: P-ядра на Intel 12–14 поколения или V-Cache на X3D.",
                     "In the game's profile set Game threads: P-cores on Intel 12th–14th gen or V-Cache on X3D."),
    "bn.adv.cpu.4": ("VBS («Цілісність пам'яті») забирає кілька відсотків саме в таких іграх.",
                     "VBS («Целостность памяти») забирает несколько процентов именно в таких играх.",
                     "VBS (Memory integrity) costs a few percent in exactly these games."),
    "bn.adv.cpu.5": ("Підніміть графіку: відеокарта простоює, тож вищі налаштування майже не знизять FPS.",
                     "Поднимите графику: видеокарта простаивает, поэтому более высокие настройки почти не снизят FPS.",
                     "Raise graphics settings: the GPU is idle, so higher settings will barely lower FPS."),
    "bn.adv.cap.1": ("Перевірте V-Sync і ліміт FPS у грі та в панелі драйвера.",
                     "Проверьте V-Sync и лимит FPS в игре и в панели драйвера.",
                     "Check V-Sync and the FPS cap in the game and in the driver panel."),
    "bn.adv.cap.2": ("Переконайтеся, що монітор працює на максимальній частоті («Готовність до ігор»).",
                     "Убедитесь, что монитор работает на максимальной частоте («Готовность к играм»).",
                     "Make sure the monitor runs at its maximum refresh rate (Game readiness)."),
    "bn.adv.cap.3": ("Якщо ліміт поставили свідомо — усе гаразд: рівні кадри кращі за стрибки.",
                     "Если лимит поставили сознательно — всё в порядке: ровные кадры лучше скачков.",
                     "If you set the cap on purpose, that's fine: steady frames beat swings."),
    "bn.adv.mixed.1": ("Поміряйте в найважчій сцені гри — там видно, що обмежує насправді.",
                       "Замерьте в самой тяжёлой сцене игры — там видно, что ограничивает на самом деле.",
                       "Measure in the heaviest scene of the game — that shows what really limits it."),
    "bn.adv.mixed.2": ("Почніть із «Готовності до ігор»: XMP, частота монітора, ReBAR.",
                       "Начните с «Готовности к играм»: XMP, частота монитора, ReBAR.",
                       "Start with Game readiness: XMP, refresh rate, ReBAR."),
    "bn.adv.idle.1": ("Запустіть гру, натисніть «Почати» і перейдіть у гру за 10 секунд.",
                      "Запустите игру, нажмите «Начать» и перейдите в игру за 10 секунд.",
                      "Start a game, click Start and switch to the game within 10 seconds."),
    "bn.go_ready": ("Відкрити «Готовність до ігор»", "Открыть «Готовность к играм»", "Open Game readiness"),
    "bn.cores": ("Розклад ядер", "Расклад ядер", "Core layout"),
    "bn.cores_d": ("Куди Windows ставить гру на цьому процесорі.", "Куда Windows ставит игру на этом процессоре.",
                   "Where Windows places the game on this CPU."),
    "bn.topo_h": ("P-ядер: {p} · E-ядер: {e} · потоків: {t}", "P-ядер: {p} · E-ядер: {e} · потоков: {t}",
                  "P-cores: {p} · E-cores: {e} · threads: {t}"),
    "bn.topo": ("Ядер: {p} · потоків: {t}", "Ядер: {p} · потоков: {t}", "Cores: {p} · threads: {t}"),
    "bn.sched.hybrid": ("Гібридний процесор: Windows має ставити гру на P-ядра, а фон — на E-ядра. Іноді гра потрапляє "
                        "на E-ядра — тоді допомагають «Потоки гри: P-ядра» в профілі гри.",
                        "Гибридный процессор: Windows должна ставить игру на P-ядра, а фон — на E-ядра. Иногда игра "
                        "попадает на E-ядра — тогда помогают «Потоки игры: P-ядра» в профиле игры.",
                        "Hybrid CPU: Windows should put the game on P-cores and background work on E-cores. Sometimes "
                        "the game lands on E-cores — Game threads: P-cores in its profile fixes that."),
    "bn.sched.x3d": ("Двокристальний X3D: ігри найшвидші на кристалі з 3D V-Cache. Якщо драйвер чипсета AMD не "
                     "переводить гру туди сам — «Потоки гри: V-Cache» у профілі гри.",
                     "Двухкристальный X3D: игры быстрее всего на кристалле с 3D V-Cache. Если драйвер чипсета AMD не "
                     "переводит игру туда сам — «Потоки игры: V-Cache» в профиле игры.",
                     "Dual-CCD X3D: games run fastest on the 3D V-Cache die. If the AMD chipset driver doesn't move "
                     "the "
                     "game there itself, use Game threads: V-Cache in its profile."),
    "bn.sched.plain": ("Звичайний процесор: усі ядра однакові, Windows розподіляє гру сама. «Без потоку 0» у профілі "
                       "гри іноді вирівнює фреймтайм.",
                       "Обычный процессор: все ядра одинаковые, Windows распределяет игру сама. «Без потока 0» в "
                       "профиле игры иногда выравнивает фреймтайм.",
                       "Regular CPU: all cores are equal and Windows schedules the game itself. Without thread 0 in "
                       "the game's profile sometimes evens out frametimes."),

    # ── «Оптимізація Steam» ──
    "stm.sub": ("Що OptimaX змінює сам, і що вимкнути в самому Steam — з кнопкою до потрібної сторінки.",
               "Что OptimaX меняет сам, и что выключить в самом Steam — с кнопкой к нужной странице.",
               "What OptimaX changes itself, and what to turn off in Steam — with a button to the right page."),
    "stm.found": ("Steam знайдено", "Steam найден", "Steam found"),
    "stm.not_found": ("Steam не знайдено", "Steam не найден", "Steam not found"),
    "stm.ours": ("Змінює OptimaX", "Меняет OptimaX", "Changed by OptimaX"),
    "stm.ours_d": ("Через журнал — повертається одним кліком.", "Через журнал — возвращается одним кликом.",
                  "Through the journal — rolls back in one click."),
    "stm.autostart": ("Запускати Steam разом із Windows", "Запускать Steam вместе с Windows",
                      "Start Steam with Windows"),
    "stm.autostart_d": ("Вимкніть — Windows завантажується швидше, а Steam відкриється, коли запустите гру.",
                       "Выключите — Windows загружается быстрее, а Steam откроется, когда запустите игру.",
                       "Turn off — Windows boots faster and Steam opens when you launch a game."),
    "stm.saved": ("Готово", "Готово", "Done"),
    "stm.game_mode": ("Під час гри режим гри знижує пріоритет вбудованого браузера Steam (steamwebhelper) — "
                     "перемикач «Тихіший фон» у розділі «Ігри».",
                     "Во время игры режим игры снижает приоритет встроенного браузера Steam (steamwebhelper) — "
                     "переключатель «Тише фон» в разделе «Игры».",
                     "While you play, game mode lowers the priority of Steam's built-in browser (steamwebhelper) — "
                     "the Quieter background toggle in Games."),
    "stm.to_games": ("До режиму гри", "К режиму игры", "Game mode"),
    "stm.in_steam": ("У налаштуваннях Steam", "В настройках Steam", "In Steam settings"),
    "stm.in_steam_d": ("Ці налаштування Steam зберігає у своїх файлах і хмарі, тож OptimaX їх не переписує — кнопка "
                      "відкриває потрібну сторінку.",
                      "Эти настройки Steam хранит в своих файлах и облаке, поэтому OptimaX их не переписывает — кнопка "
                      "открывает нужную страницу.",
                      "Steam keeps these in its own files and cloud, so OptimaX doesn't rewrite them — the button "
                      "opens "
                      "the right page."),
    "stm.open": ("Відкрити в Steam", "Открыть в Steam", "Open in Steam"),
    "stm.i.overlay": ("Оверлей Steam — вимкнути", "Оверлей Steam — выключить", "Steam overlay — turn off"),
    "stm.i.overlay.d": ("«В грі» → «Оверлей Steam». Мінус кілька процесів поверх гри. Лишіть, якщо користуєтеся "
                       "чатом чи скриншотами Steam.",
                       "«В игре» → «Оверлей Steam». Минус несколько процессов поверх игры. Оставьте, если пользуетесь "
                       "чатом или скриншотами Steam.",
                       "In-game → Steam Overlay. A few fewer processes over the game. Keep it if you use Steam chat or "
                       "screenshots."),
    "stm.i.downloads": ("Завантаження під час гри — заборонити", "Загрузки во время игры — запретить",
                       "Downloads while playing — block"),
    "stm.i.downloads.d": ("«Завантаження» → «Дозволити завантаження під час гри» — вимкнути: оновлення не забирають "
                         "канал і диск посеред матчу.",
                         "«Загрузки» → «Разрешить загрузки во время игры» — выключить: обновления не забирают канал и "
                         "диск посреди матча.",
                         "Downloads → Allow downloads during gameplay — off: updates won't grab bandwidth and disk "
                         "mid-match."),
    "stm.i.shaders": ("Попереднє кешування шейдерів — лишити", "Предварительное кэширование шейдеров — оставить",
                     "Shader pre-caching — keep on"),
    "stm.i.shaders.d": ("«Завантаження» → «Попереднє кешування шейдерів»: з ним менше статерів у перші хвилини гри. "
                       "Вимикати не варто.",
                       "«Загрузки» → «Предварительное кэширование шейдеров»: с ним меньше статтеров в первые минуты "
                       "игры. Выключать не стоит.",
                       "Downloads → Shader Pre-Caching: fewer stutters in a game's first minutes. Don't turn it off."),
    "stm.i.webgpu": ("Апаратне прискорення інтерфейсу", "Аппаратное ускорение интерфейса", "UI hardware acceleration"),
    "stm.i.webgpu.d": ("«Інтерфейс» → прискорення відображення веб-сторінок на GPU. На слабкій чи вбудованій графіці "
                      "вимкнення звільняє відеопам'ять; на сильній карті лишіть.",
                      "«Интерфейс» → ускорение отображения веб-страниц на GPU. На слабой или встроенной графике "
                      "отключение освобождает видеопамять; на сильной карте оставьте.",
                      "Interface → GPU-accelerated rendering in web views. On weak or integrated graphics turning it "
                      "off frees VRAM; on a strong card keep it."),
    "stm.i.library": ("Бібліотека — легкий режим", "Библиотека — лёгкий режим", "Library — light mode"),
    "stm.i.library.d": ("«Бібліотека»: режим низької продуктивності, низької пропускної здатності й без вмісту "
                       "спільноти — Steam менше вантажить процесор і мережу у фоні.",
                       "«Библиотека»: режим низкой производительности, низкой пропускной способности и без "
                       "содержимого сообщества — Steam меньше грузит процессор и сеть в фоне.",
                       "Library: low performance mode, low bandwidth mode and no community content — Steam uses less "
                       "CPU and network in the background."),

    # ── профіль гри: потоки й затримка ──
    "gprof.threads_t": ("Потоки гри", "Потоки игры", "Game threads"),
    "gprof.threads_d": ("На яких ядрах працювати грі. Діє, поки гра працює, — повертати нічого. Античит може не дати "
                        "змінити свій процес — тоді OptimaX так і напише.",
                        "На каких ядрах работать игре. Действует, пока игра работает, — возвращать нечего. Античит "
                        "может не дать изменить свой процесс — тогда OptimaX так и напишет.",
                        "Which cores the game runs on. Lasts while the game runs — nothing to roll back. An anti-cheat "
                        "may refuse changes to its process; OptimaX will say so."),
    "gprof.threads.keep": ("Як вирішить Windows", "Как решит Windows", "Let Windows decide"),
    "gprof.threads.no_cpu0": ("Без потоку 0", "Без потока 0", "Without thread 0"),
    "gprof.threads.pcores": ("Лише P-ядра", "Только P-ядра", "P-cores only"),
    "gprof.threads.vcache": ("Лише V-Cache", "Только V-Cache", "V-Cache only"),
    "gprof.threads_na": ("  · «{mode}» не підходить цьому процесору — потоки не змінено",
                         "  · «{mode}» не подходит этому процессору — потоки не изменены",
                         "  · “{mode}” doesn't fit this CPU — threads left alone"),
    "gprof.threads_set": ("  · {exe}: потоки {cpus}", "  · {exe}: потоки {cpus}", "  · {exe}: threads {cpus}"),
    "gprof.threads_fail": ("  · {exe}: потоки змінити не вдалося (схоже, захищає античит)",
                           "  · {exe}: потоки изменить не удалось (похоже, защищает античит)",
                           "  · {exe}: couldn't change threads (likely protected by an anti-cheat)"),
    "gprof.delay_t": ("Затримка після запуску", "Задержка после запуска", "Delay after launch"),
    "gprof.delay_d": ("Пріоритет і потоки — через стільки секунд після запуску гри: не заважає завантаженню й "
                      "античиту.",
                      "Приоритет и потоки — через столько секунд после запуска игры: не мешает загрузке и античиту.",
                      "Priority and threads apply this many seconds after launch, so loading and the anti-cheat aren't "
                      "disturbed."),
    "gprof.delay_unit": ("с", "с", "s"),
    "gprof.sum_threads": ("потоки: {v}", "потоки: {v}", "threads: {v}"),
    "gprof.sum_delay": ("через {s} с", "через {s} с", "after {s} s"),

    # ── режим гри ──
    "g.tiles": ("ЩО РОБИТЬ РЕЖИМ ГРИ", "ЧТО ДЕЛАЕТ РЕЖИМ ИГРЫ", "WHAT GAME MODE DOES"),
    "g.hotkey": ("Ctrl+Alt+G — увімкнути з гри", "Ctrl+Alt+G — включить из игры", "Ctrl+Alt+G — toggle in game"),
    "g.opt.bg_low": ("Тихіший фон", "Тише фон", "Quieter background"),
    "g.opt.bg_low.d": ("Браузери й лаунчери на час гри — з нижчим пріоритетом. Discord і запис не чіпаємо.",
                       "Браузеры и лаунчеры на время игры — с пониженным приоритетом. Discord и запись не трогаем.",
                       "Browsers and launchers get lower priority while you play. Discord and recording are left "
                       "alone."),
    "g.bg_low": ("  · фонових програм із нижчим пріоритетом: {n}", "  · фоновых программ с пониженным приоритетом: {n}",
                 "  · background apps with lower priority: {n}"),
    "g.opt.winkey": ("Блокувати Win", "Блокировать Win", "Block the Win key"),
    "g.opt.winkey.d": ("У грі Win не відкриває «Пуск» і не викидає на робочий стіл. Поза грою працює як завжди.",
                       "В игре Win не открывает «Пуск» и не выбрасывает на рабочий стол. Вне игры работает как обычно.",
                       "In a game, Win no longer opens Start or drops you to the desktop. Outside games it works as "
                       "usual."),
    "g.winkey": ("  · клавіша Win у грі заблокована", "  · клавиша Win в игре заблокирована",
                 "  · Win key blocked in games"),
    "g.winkey_fail": ("  · клавішу Win заблокувати не вдалося", "  · клавишу Win заблокировать не удалось",
                      "  · couldn't block the Win key"),

    # ── «Що нового» 7.6 ──
    "wn.760.tools": ("«Інструменти» — усе плитками: Hardware Center, миша, очищення, мережа й нові інструменти на "
                     "одній сторінці. Плитка відкриває інструмент, «←» повертає назад.",
                     "«Инструменты» — всё плитками: Hardware Center, мышь, очистка, сеть и новые инструменты на одной "
                     "странице. Плитка открывает инструмент, «←» возвращает назад.",
                     "Tools as tiles: Hardware Center, mouse, cleanup, network and the new tools on one page. A tile "
                     "opens its tool, ← takes you back."),
    "wn.760.ready": ("«Готовність до ігор»: DirectX, Visual C++, .NET і підкачка з кнопкою «Встановити», плюс XMP, "
                     "Resizable BAR і частота монітора. «Оптимізація Steam» і «Керування пристроями» — поруч.",
                     "«Готовность к играм»: DirectX, Visual C++, .NET и подкачка с кнопкой «Установить», плюс XMP, "
                     "Resizable BAR и частота монитора. «Оптимизация Steam» и «Управление устройствами» — рядом.",
                     "Game readiness: DirectX, Visual C++, .NET and the pagefile with an Install button, plus XMP, "
                     "Resizable BAR and refresh rate. Steam optimization and Device control are next to it."),
    "wn.760.fps": ("«Що обмежує FPS»: поміряйте під час гри — OptimaX скаже, що впирається (відеокарта, процесор чи "
                   "ліміт кадрів) і що з цим робити.",
                   "«Что ограничивает FPS»: замерьте во время игры — OptimaX скажет, во что упирается (видеокарта, "
                   "процессор или лимит кадров) и что с этим делать.",
                   "What limits FPS: measure while you play — OptimaX tells you whether the GPU, the CPU or a frame "
                   "cap "
                   "is the limit and what to do about it."),
    "wn.760.game": ("Режим гри плитками, «Тихіший фон» і «Блокувати Win» у грі. У профілі гри — «Потоки гри» (P-ядра, "
                    "V-Cache, без потоку 0) і затримка після запуску. FPS-оверлей стабільніший: рівний FPS, без «—» "
                    "після Alt+Tab, ігри у вікні.",
                    "Режим игры плитками, «Тише фон» и «Блокировать Win» в игре. В профиле игры — «Потоки игры» "
                    "(P-ядра, V-Cache, без потока 0) и задержка после запуска. FPS-оверлей стабильнее: ровный FPS, без "
                    "«—» после Alt+Tab, игры в окне.",
                    "Game mode as tiles, Quieter background and Block Win key in games. Game profiles get Game threads "
                    "(P-cores, V-Cache, without thread 0) and a launch delay. A steadier FPS overlay: smooth FPS, no "
                    "\"—\" after Alt+Tab, windowed games."),
    "wn.760.honest": ("Чесніша картка «Мій ПК»: різниця в межах похибки — «≈ 0%», а не приріст; підпис — дискретна "
                      "відеокарта. Виправлено відкат віджетів (Access denied), PrtSc і Win у тесті клавіатури, частоту "
                      "мишей Rapoo.",
                      "Честнее карточка «Мой ПК»: разница в пределах погрешности — «≈ 0%», а не прирост; подпись — "
                      "дискретная видеокарта. Исправлены откат виджетов (Access denied), PrtSc и Win в тесте "
                      "клавиатуры, частота мышей Rapoo.",
                      "A more honest My PC card: a difference within noise shows as ≈ 0 %, not a gain, and the "
                      "discrete "
                      "GPU is named. Fixed the widgets rollback (Access denied), PrtSc and Win in the keyboard test "
                      "and "
                      "polling rate for Rapoo mice."),

    # ── анонімні результати тестів ──
    "stats.q_t": ("Поділитися результатом анонімно?", "Поделиться результатом анонимно?",
                  "Share the result anonymously?"),
    "stats.q": ("Так автор OptimaX бачить, які зміни реально дають приріст на якому залізі, і робить програму "
                "точнішою. "
                "Надсилаються лише цифри тесту й моделі заліза — без імені, шляхів, серійних номерів і будь-якого "
                "ідентифікатора. Без вашого «так» нічого не піде; вимкнути можна в «Налаштуваннях». Дослівно:",
                "Так автор OptimaX видит, какие изменения реально дают прирост на каком железе, и делает программу "
                "точнее. Отправляются только цифры теста и модели железа — без имени, путей, серийных номеров и "
                "какого-либо идентификатора. Без вашего «да» ничего не уйдёт; выключить можно в «Настройках». "
                "Дословно:",
                "This shows the OptimaX author which changes really help on which hardware, so the program gets more "
                "accurate. Only the test numbers and hardware models are sent — no name, paths, serial numbers or any "
                "identifier. Nothing is sent without your yes; you can turn it off in Settings. Exactly this:"),
    "stats.yes": ("Надсилати", "Отправлять", "Send"),
    "stats.set": ("Анонімно ділитися результатами тестів", "Анонимно делиться результатами тестов",
                  "Share test results anonymously"),
    "stats.set_d": ("Цифри до/після й моделі заліза — без імені, шляхів і ідентифікаторів.",
                    "Цифры до/после и модели железа — без имени, путей и идентификаторов.",
                    "Before/after numbers and hardware models — no name, paths or identifiers."),
}
