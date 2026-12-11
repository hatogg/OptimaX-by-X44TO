"""Переклади OptimaX 6.16: «Здоров'я ПК» — перевірка Windows з оцінкою, поясненнями й виправленнями
(українська, англійська)."""

STRINGS = {
    # ── «Що нового» 7.2.0 ──
    "wn.720.gpuz": ("«Відеокарта» в Hardware Center — як GPU-Z: драйвер, BIOS, пам'ять, частоти й лінія PCIe — зараз і "
                    "максимум (видно, якщо карта сидить на райзері x1).",
                    "GPU in Hardware Center, like GPU-Z: driver, BIOS, memory, clocks and the PCIe link — current and "
                    "max (you can see if a card runs on an x1 riser)."),
    "wn.720.sensors": ("«Датчики» — як в AIDA64: температури, частоти, напруги й навантаження з мінімумом, максимумом і "
                       "середнім, запис у CSV і попередження про перегрів.",
                       "Sensors, like AIDA64: temperatures, clocks, voltages and load with min, max and average, CSV "
                       "logging and overheating alerts."),
    "wn.720.gameprof": ("Профіль для кожної гри в «Бібліотеці»: схема живлення, відеокарта й пріоритет вмикаються з "
                        "грою й повертаються, щойно вона закрилася.",
                        "A profile for each game in the Library: power plan, GPU and priority switch on with the game "
                        "and go back as soon as it closes."),
    "wn.720.mouse": ("«Миша»: справжня частота опитування, налаштування вказівника Windows і перерахунок чутливості "
                     "між іграми (см/360°).",
                     "Mouse: the real polling rate, Windows pointer settings and sensitivity conversion between games "
                     "(cm/360°)."),
    "wn.720.winget": ("Немає winget — кнопка «Відновити winget»: спершу без завантаження, а якщо його немає зовсім — "
                      "з релізу OptimaX із перевіркою контрольних сум.",
                      "No winget? The Restore winget button: first without any download, and if it's missing "
                      "entirely, from the OptimaX release with checksums verified."),
    "wn.720.channel": ("Канал оновлень у «Налаштуваннях»: «Стабільний» — лише перевірені версії, «Бета» — нові "
                       "функції раніше.",
                       "Update channel in Settings: Stable gets tested versions only, Beta gets new features "
                       "earlier."),
    # ── «Що нового» 7.3.0 (миші, клавіатури, Rust) ──
    "wn.740.mice": ("«Миша» в Hardware Center показує підключені миші: назву з самого пристрою й виробника. Для мишей "
                    "Logitech — ще поточні DPI і частоту опитування, прочитані з миші (у ній нічого не змінюється).",
                    "Mouse in Hardware Center lists connected mice with the name the device reports and its maker. "
                    "For Logitech mice it also shows the current DPI and polling rate read from the mouse (nothing in "
                    "it is changed)."),
    "wn.740.mouse_set": ("Миші Logitech: DPI і частоту опитування можна змінити повзунком і кнопками. Кожна зміна "
                         "йде в журнал, а «Повернути як було» вмикає назад профіль із пам'яті миші.",
                         "Logitech mice: change DPI and polling rate with the slider and buttons. Every change goes "
                         "into the journal, and Restore turns the mouse's onboard profile back on."),
    "wn.740.keys": ("Тест клавіатури — з намальованою розкладкою: натиснута клавіша світиться, видно, скільки "
                    "клавіш працює одночасно, і подвійні спрацювання (дребезг).",
                    "The keyboard test now shows a drawn layout: the pressed key lights up, you see how many keys "
                    "work at once, and double presses (chatter)."),
    "wn.740b.balance": ("Балансувальник фону може працювати й поза режимом гри: коли процесора не вистачає, фонова "
                        "програма-ненажера тимчасово отримує нижчий пріоритет. Активне вікно — ніколи.",
                        "The background balancer can run outside game mode too: when the CPU is short, a hungry "
                        "background app temporarily gets a lower priority. Never the active window."),
    "wn.740b.usb": ("Переривання USB-контролера миші можна прив'язати до окремого тихого ядра — за тим самим виміром "
                    "DPC/ISR, не на ядро відеокарти.",
                    "The mouse's USB controller interrupts can go to their own quiet core — by the same DPC/ISR "
                    "measurement, not the GPU's core."),
    "wn.740b.boot": ("Hardware Center → «Завантаження»: скільки вантажиться Windows до й після змін OptimaX і що її "
                     "гальмує.",
                     "Hardware Center → Boot: how long Windows takes to boot before and after OptimaX changes, and "
                     "what slows it."),
    "wn.740b.etw": ("Вимір DPC/ISR тепер на Rust — у ~12 разів швидше обробляє події, тож менше впливає на систему.",
                    "DPC/ISR measurement now runs in Rust — ~12× faster per event, so it disturbs the system less."),
    # ── 7.4.2: Telegram-канал у вікні «Що нового» ──
    "wn.tg": ("📢 Новини, бети й анонси OptimaX — у Telegram-каналі t.me/OptimaX_by_X44TO. Підписуйтеся, щоб "
              "дізнаватися першими.",
              "📢 OptimaX news, betas and announcements are on the Telegram channel t.me/OptimaX_by_X44TO. "
              "Subscribe to hear first."),
    "wn.tg_join": ("Підписатися в Telegram", "Join on Telegram"),
    "wn.742.tg": ("У OptimaX тепер є свій Telegram-канал: новини, бети й анонси оновлень. Кнопка — внизу цього "
                  "вікна, а ще — у «Налаштуваннях» → «Telegram-канал».",
                  "OptimaX now has its own Telegram channel: news, betas and update announcements. The button is at "
                  "the bottom of this window, and also in Settings → Telegram channel."),
    # ── «Що нового» 7.4.1 ──
    "wn.741.irq": ("Переривання (Hardware Center → «Перевірка збірки» → MSI Mode): відеокарті й USB-контролеру миші "
                   "тепер радяться різні ядра одразу; ядро 0 і енергоощадні E-ядра більше не пропонуються й не "
                   "ставляться; на процесорах із менш ніж 4 продуктивними ядрами лишається «Авто». Якщо прив'язане "
                   "ядро зникло (вимкнули ядра чи SMT у BIOS), OptimaX попередить.",
                   "Interrupts (Hardware Center → Build check → MSI Mode): the GPU and the mouse's USB controller now "
                   "get different recommended cores right away; core 0 and efficiency E-cores are no longer offered "
                   "or set; CPUs with fewer than 4 performance cores keep Auto. If a bound core disappears (cores or "
                   "SMT disabled in BIOS), OptimaX warns you."),
    # ── «Що нового» 7.4.0 (разом із 7.3.0, яка окремо не випускалася) ──
    "wn.740b.mice3": ("«Миша» — окремий пункт меню: миші Logitech, Razer, ASUS ROG / TUF і ATK / VXE — DPI і частота "
                      "опитування прямо в OptimaX, через журнал із «Повернути як було». Інші бренди — кнопка "
                      "«Налаштувати в OpenMouse».",
                      "Mouse is its own menu item: Logitech, Razer, ASUS ROG / TUF and ATK / VXE mice — DPI and "
                      "polling rate right in OptimaX, through the journal with Restore. Other brands get a "
                      "Configure in OpenMouse button."),
    "wn.740b.prio": ("«Ігри» → «Високий пріоритет усім іграм»: Windows сама дає іграм бібліотеки високий пріоритет "
                     "процесора й диска з моменту запуску. Через журнал, з відкатом; типово вимкнено.",
                     "Games → High priority for all games: Windows itself gives library games high CPU and disk "
                     "priority from launch. Through the journal, with rollback; off by default."),
    "wn.740b.amd": ("Температура відеокарт AMD Radeon — на головній, у «Датчиках», в оверлеї й у стрес-тестах "
                    "(з аварійною зупинкою на 92 °C).",
                    "AMD Radeon GPU temperature — on Home, in Sensors, in the overlay and in stress tests (with the "
                    "emergency stop at 92 °C)."),
    "wn.740b.overlay": ("FPS-оверлей: показує кадри процесу, що справді малює гру; не «застигає», якщо гра чи "
                        "PresentMon зупинились; запис сесії зберігається, щойно гру закрили.",
                        "FPS overlay: shows the frames of the process that really draws the game; doesn't freeze when "
                        "the game or PresentMon stops; a session recording is saved as soon as the game closes."),
    "wn.740b.license": ("OptimaX тепер під ліцензією GNU AGPL-3.0 (до 7.2.1 — MIT): так у програму вдалося "
                        "перенести протоколи мишей з OpenMouse. Сирці — як і раніше, на GitHub.",
                        "OptimaX is now licensed under the GNU AGPL-3.0 (MIT up to 7.2.1) — that's what let the "
                        "OpenMouse mouse protocols move into the app. The source is on GitHub as before."),
    "wn.730.irq": ("Переривання відеокарти можна прив'язати до ядра: «Перевірка збірки» → MSI Mode → «Переривання "
                   "на ядрі». «Підібрати за DPC/ISR» за 30 с знаходить ядро з найменшими DPC і перериваннями інших "
                   "драйверів, як LatencyMon; «Авто» повертає як було.",
                   "GPU interrupts can now be bound to a core: Build check → MSI Mode → Interrupts on core. The "
                   "Pick by DPC/ISR finds the core with the least DPC and interrupt time from other drivers in 30 s, "
                   "like LatencyMon; Auto restores the original."),
    "wn.740.rust": ("«Затримка системи» в Hardware Center тепер міряє зупинки програмою на Rust: вимірювач "
                    "у кілька разів «тихіший», тож у результаті менше його власних пауз. Якщо Rust-файлу немає "
                    "(портативна версія) чи він не пройшов перевірку — тест іде на Python, як раніше.",
                    "System latency in Hardware Center now measures stalls with a Rust program: the "
                    "probe itself is several times quieter, so fewer of its own pauses end up in the result. Without "
                    "the Rust file (portable version) or if it fails its check, the test runs on Python as before."),
    # ── «Що нового» 7.3.0 ──
    "wn.730.real": ("Що реально дало: у профілі гри — FPS звичайних ігрових сесій із профілем проти сесій без нього. "
                    "Різниця показується як ефект, лише якщо вона більша за розкид між сесіями; така — і на картці "
                    "результату.",
                    "What it really did: the game profile compares FPS in regular play sessions with the profile vs "
                    "without it. A difference counts as an effect only if it's larger than the session-to-session "
                    "spread — and then it can go on the result card."),
    "wn.730.profile": ("Профіль гри, змінений під час гри, діє одразу: пріоритет, режим гри, а схема живлення "
                       "вмикається, щойно режим гри її віддасть.",
                       "A game profile edited while the game is running applies right away: priority, game mode, and "
                       "the power plan as soon as game mode releases it."),
    # ── «Що нового» 7.2.2 (окремо не випускалася — у 7.3.0) ──
    "wn.722.legion": ("Legion Go S і Legion Go 2 тепер розпізнаються як портативні консолі (раніше — лише перший "
                      "Legion Go).",
                      "Legion Go S and Legion Go 2 are now detected as handheld consoles (previously only the first "
                      "Legion Go)."),
    "wn.722.cfg": ("Пошкоджений файл налаштувань більше не заважає OptimaX запуститися: значення не того типу "
                   "замінюються типовими.",
                   "A damaged settings file no longer stops OptimaX from starting: values of the wrong type fall back "
                   "to defaults."),
    # ── «Що нового» 7.2.1 ──
    "wn.721.handheld": ("Портативні консолі: ROG Ally, Legion Go, MSI Claw і Steam Deck з Windows розпізнаються "
                        "самі (або виберіть «Портативна консоль» у майстрі). План — для ігор, без розгону процесора, що "
                        "забирав би вати у відеокарти, і без змін, які ламають оверлей Armoury Crate чи Steam.",
                        "Handheld consoles: ROG Ally, Legion Go, MSI Claw and Steam Deck on Windows are detected "
                        "automatically (or pick Handheld console in the wizard). The plan is built for games, doesn't "
                        "push the CPU and steal watts from the GPU, and skips changes that break the Armoury Crate or "
                        "Steam overlay."),
    "wn.721.simple": ("Простий вигляд: кнопка в шапці дашборда тепер перемикає в обидва боки — «Усі можливості» "
                      "повертає повне меню.",
                      "Simple view: the dashboard header button now works both ways — All features brings the full "
                      "menu back."),
    # ── «Що нового» 7.1.1 ──
    "wn.711.safety": ("Безпека: OptimaX більше не довіряє папкам, куди може писати будь-яка програма (TEMP, "
                      "%LOCALAPPDATA%, кеш шейдерів), і не запускає програми за самим ім'ям.",
                      "Security: OptimaX no longer trusts folders any program can write to (TEMP, %LOCALAPPDATA%, "
                      "the shader cache) and no longer starts programs by bare name."),
    "wn.711.fps": ("Чесніший тест FPS: фрізи довші за секунду більше не випадають зі статистики, перерваний замір "
                   "не стає «до / після», а A/B-тест підтверджує винуватця другим заміром.",
                   "A more honest FPS test: freezes over a second are no longer dropped from the stats, a stopped "
                   "run no longer becomes a before / after result, and the A/B test confirms a culprit twice."),
    "wn.711.gpu": ("Відеокарта: автопідбір андервольту зупиняється, якщо тест ішов на іншій відеокарті; вентилятори "
                   "надійно повертаються в авто; дві однакові карти більше не плутаються.",
                   "GPU: undervolt auto-tune stops if the stress test ran on another GPU; fans reliably go back to "
                   "auto; two identical cards are no longer mixed up."),
    "wn.711.fast": ("Легша в треї: головна не анімується, коли вікно сховане, сторінки будуються лише при першому "
                    "відкритті, а пошук winget і обкладинок ігор більше не підвішує вікно.",
                    "Lighter in the tray: Home doesn't animate while hidden, pages are built when the window first "
                    "opens, and looking up winget and game covers no longer freezes the window."),
    # ── «Що нового» 7.1.0 ──
    "wn.710.cpuz": ("«Процесор» у Hardware Center — як CPU-Z: кодове ім'я, техпроцес, інструкції, кеш, плата, "
                    "пам'ять і слоти. З безкоштовним драйвером PawnIO — ще множник, напруга й таймінги з SPD.",
                    "CPU in Hardware Center, like CPU-Z: code name, process node, instructions, caches, mainboard, "
                    "memory and slots. With the free PawnIO driver — multiplier, voltage and SPD timings too."),
    "wn.710.disks": ("«Диски» в Hardware Center — як CrystalDiskInfo: стан і залишок ресурсу, температура, прошивка, "
                     "режим, функції, записано й прочитано, повна таблиця SMART і журнал NVMe, звіт одним кліком.",
                     "Drives in Hardware Center, like CrystalDiskInfo: health and remaining endurance, temperature, "
                     "firmware, transfer mode, features, host reads and writes, the full SMART table and NVMe log, "
                     "a report in one click."),
    # ── «Що нового» 7.0.1 ──
    "wn.701.rebar": ("Resizable BAR (AMD SmartAccess Memory) більше не показується вимкненим, коли він увімкнений.",
                     "Resizable BAR (AMD SmartAccess Memory) is no longer shown as off when it is on."),
    "wn.701.smart": ("«Здоров'я ПК» читає SMART SATA-дисків: зношений SSD чи диск на порозі відмови тепер видно, "
                     "навіть коли Windows пише «Healthy».",
                     "PC health reads SMART on SATA drives: a worn-out SSD or a drive at its failure threshold now "
                     "shows up even when Windows says “Healthy”."),
    "wn.701.nic": ("Interrupt Moderation і Flow Control, вимкнені вручну, тепер видно й на адаптерах Realtek 2.5G "
                   "і USB.",
                   "Interrupt Moderation and Flow Control turned off by hand now show up on Realtek 2.5G and USB "
                   "adapters too."),
    # ── «Що нового» 7.0.0 ──
    "wn.700.design": ("Новий вигляд: графіт і один червоний акцент замість синьо-фіолетових градієнтів, без світіння й "
                      "кольорових плиток. Показники — як на приладі, з одиницями, а основна кнопка на кожному екрані одна. "
                      "Новий логотип OptimaX.",
                      "New look: graphite and a single red accent instead of blue-violet gradients, with no glow or "
                      "colored tiles. Readings look like an instrument's, with units, and every screen has one primary "
                      "button. A new OptimaX logo."),
    # ── «Що нового» 6.17 ──
    "wn.617.safety": ("Захист і відкат: незалежний аудит коду знайшов місця, де стороння програма могла б підсунути "
                      "OptimaX чуже «оновлення» чи команду для аварійного відкату. Усе закрито; OptimaX-Rescue.cmd більше "
                      "не позначає відкат виконаним, якщо якийсь крок не вдався.",
                      "Safety and rollback: an independent code audit found places where another program could slip "
                      "OptimaX a fake “update” or a command for the emergency rollback. All closed; OptimaX-Rescue.cmd "
                      "no longer marks a rollback done when a step failed."),
    "wn.617.honest": ("Надійніший відкат: зміни застосовуються строго по одній, запис для відкату з'являється до зміни, "
                      "а «Зупинити» не обриває команду посередині. Скидання Windows Update, файл підкачки й DNS кажуть "
                      "«частково», якщо щось не вдалося.",
                      "Sturdier rollback: changes apply strictly one at a time, the undo record exists before the "
                      "change, and Stop never cuts a command in half. Windows Update reset, page file and DNS say "
                      "“partial” when something failed."),
    "wn.617.tweaks": ("Чесніші оптимізації: «Точний таймер» — лише на Windows 11 (на Windows 10 він не діє), Dynamic "
                      "Tick і заборона простою процесора — лише вручну, System Responsiveness тепер справді діє (10 "
                      "замість 0, яке Windows ігнорувала).",
                      "More honest optimizations: Precise timer is Windows 11 only (it has no effect on Windows 10), "
                      "Dynamic Tick and disabling CPU idle are manual only, and System Responsiveness now actually works "
                      "(10 instead of 0, which Windows ignored)."),
    # ── «Що нового» 6.16 ──
    "wn.616.health": ("«Здоров'я ПК» (Діагностика): одна перевірка Windows з оцінкою 0–100 — диски, збої, драйвери, "
                      "оновлення, антивірус, брандмауер, UAC, SMBv1, час і звук. Кожна картка пояснює, чому це важливо "
                      "й що робити, і показує команду, якою можна перевірити самому.",
                      "PC health (Diagnostics): one Windows check-up with a 0–100 score — drives, crashes, drivers, "
                      "updates, antivirus, firewall, UAC, SMBv1, time and sound. Every card says why it matters and "
                      "what to do, and shows the command to check it yourself."),
    "wn.616.fix": ("«Виправити все безпечне» — один план, з якого можна прибрати будь-що, і повторна перевірка: "
                   "«Виправлено», «Досі проблема» чи «Не вдалося». Зміни налаштувань — з відкатом у «Резервних копіях».",
                   "Fix all safe issues — one plan you can untick anything from, then a re-check: Fixed, Still a "
                   "problem or Failed. Settings changes can be undone on the Backup page."),
    # ── картка ──
    "hc.title": ("Здоров'я ПК", "PC health"),
    "hc.sub": ("Одна перевірка Windows: диски, збої, драйвери, оновлення, антивірус, брандмауер, налаштування безпеки, "
               "час і звук. Пояснює простими словами й пропонує безпечні виправлення з відкатом.",
               "One Windows check-up: drives, crashes, drivers, updates, antivirus, firewall, security settings, time "
               "and sound. Explained in plain words, with safe fixes you can roll back."),
    "hc.check": ("Перевірити", "Check"),
    "hc.fix_all": ("Виправити все безпечне ({n})", "Fix all safe issues ({n})"),
    "hc.never": ("Ще не перевіряли. Перевірка триває до хвилини й нічого не змінює.",
                 "Not checked yet. The check takes up to a minute and changes nothing."),
    "hc.summary": ("Проблем: {bad} · уваги: {warn} · гаразд: {ok} · перевірено {when}",
                   "Problems: {bad} · warnings: {warn} · OK: {ok} · checked {when}"),
    "hc.verdict.ok": ("Windows у доброму стані", "Windows is in good shape"),
    "hc.verdict.warn": ("Є що покращити", "Some things need attention"),
    "hc.verdict.bad": ("Є проблеми, які варто виправити",
                       "There are problems worth fixing"),
    "hc.show_ok": ("Показати, що гаразд ({n})", "Show what's OK ({n})"),
    "hc.hide_ok": ("Сховати, що гаразд", "Hide what's OK"),
    "hc.not_admin": ("OptimaX запущено без прав адміністратора: частину налаштувань безпеки Windows не показує, а "
                     "виправлення не спрацюють.",
                     "OptimaX is running without administrator rights: Windows hides some security settings, and fixes "
                     "won't work."),
    "hc.why_l": ("Чому це важливо: {text}", "Why it matters: {text}"),
    "hc.todo_l": ("Що робити: {text}", "What to do: {text}"),
    "hc.cmd": ("Перевірити самому: {cmd}", "Check it yourself: {cmd}"),
    "hc.err": ("Не вдалося оцінити: {err}", "Could not evaluate: {err}"),
    "hc.recheck": ("Перевіряємо знову…", "Checking again…"),
    "hc.log.system": ("Читаємо налаштування Windows (оновлення, захист, служби)…",
                      "Reading Windows settings (updates, protection, services)…"),
    "hc.log.time": ("Звіряємо годинник із time.windows.com…",
                    "Comparing the clock with time.windows.com…"),
    "hc.log.devices": ("Шукаємо пристрої з помилкою…", "Looking for devices with errors…"),
    "hc.log.stability": ("Читаємо журнал збоїв за 30 днів…",
                         "Reading the crash log for the last 30 days…"),
    "hc.st.ok": ("Гаразд", "OK"),
    "hc.st.info": ("До відома", "Info"),
    "hc.st.warn": ("Увага", "Warning"),
    "hc.st.bad": ("Проблема", "Problem"),
    "hc.st.unknown": ("Не вдалося перевірити", "Could not check"),

    # ── план «Виправити все безпечне» і окреме виправлення ──
    "hc.plan.title": ("Виправити все безпечне", "Fix all safe issues"),
    "hc.plan.text": ("Ці дії нічого не вимикають і не ламають. Зніміть позначку з того, що не потрібно. Після них "
                     "OptimaX перевірить усе знову й покаже, що спрацювало.",
                     "These steps turn nothing off and break nothing. Untick anything you don't want. Afterwards "
                     "OptimaX checks again and shows what worked."),
    "hc.plan.run": ("Виправити", "Fix"),
    "hc.plan.none": ("Безпечних виправлень зараз немає.",
                     "There are no safe fixes right now."),
    "hc.ask.cmd": ("Команда: {cmd}", "Command: {cmd}"),
    "hc.ask.undo": ("Зміна потрапить у журнал: повернути її можна на сторінці «Резервні копії».",
                    "The change goes to the journal: you can undo it on the Backup page."),
    "hc.ask.act": ("Налаштування не змінюються — відкочувати нічого.",
                   "No settings change, so there's nothing to undo."),
    "hc.ask.reboot": ("Діє після перезавантаження.", "Takes effect after a restart."),
    "hc.res.title": ("Результат виправлень", "Fix results"),
    "hc.res.reboot": ("Частина змін запрацює після перезавантаження — тоді перевірте ще раз.",
                      "Some changes work after a restart — check again then."),
    "hc.out.fixed": ("Виправлено ✅", "Fixed ✅"),
    "hc.out.still": ("Досі проблема ⚠️", "Still a problem ⚠️"),
    "hc.out.failed": ("Не вдалося ❌", "Failed ❌"),
    "hc.out.reboot": ("Після перезавантаження 🔄", "After a restart 🔄"),
    "hc.out.done": ("Виконано", "Done"),

    # ── кнопки «відкрити» (нічого не змінюють) ──
    "hc.o.wu": ("Windows Update", "Windows Update"),
    "hc.o.sec": ("Безпека Windows", "Windows Security"),
    "hc.o.threat": ("Загрози", "Threats"),
    "hc.o.fw": ("Брандмауер", "Firewall"),
    "hc.o.devmgr": ("Диспетчер пристроїв", "Device Manager"),
    "hc.o.time": ("Дата й час", "Date & time"),
    "hc.o.sound": ("Параметри звуку", "Sound settings"),
    "hc.o.def_limit": ("Обмежити Defender до 20% процесора",
                       "Limit Defender to 20% CPU"),
    "hc.def.limit_hint": ("Defender гальмує ігри? Не вимикайте його, а обмежте: сканування займатиме до 20% "
                          "процесора й запускатиметься, лише коли ПК простоює.",
                          "Defender slowing your games? Don't turn it off — limit it: scans use up to 20% CPU and "
                          "only run while the PC is idle."),
    "hc.o.cleanup": ("Очищення", "Cleanup"),
    "hc.o.backup": ("Резервні копії", "Backup"),
    "hc.o.storage": ("Накопичувачі", "Storage"),
    "hc.o.crash": ("Чому впав комп?", "Why did the PC crash?"),

    # ── назви перевірок ──
    "hc.c.disk": ("Диски", "Drives"),
    "hc.c.stability": ("Стабільність", "Stability"),
    "hc.c.devices": ("Пристрої", "Devices"),
    "hc.c.wu": ("Windows Update", "Windows Update"),
    "hc.c.defender": ("Антивірус", "Antivirus"),
    "hc.c.firewall": ("Брандмауер", "Firewall"),
    "hc.c.uac": ("Контроль облікових записів (UAC)", "User Account Control (UAC)"),
    "hc.c.smb1": ("SMBv1", "SMBv1"),
    "hc.c.rdp": ("Віддалений робочий стіл", "Remote Desktop"),
    "hc.c.autologon": ("Автовхід", "Automatic sign-in"),
    "hc.c.time": ("Час", "Time"),
    "hc.c.audio": ("Звук", "Sound"),
    "hc.c.uptime": ("Без перезавантаження", "Uptime"),
    "hc.c.autorun": ("Автозапуск з USB і дисків", "AutoPlay for USB and discs"),

    # ── чому це важливо / що робити ──
    "hc.why.disk": ("Коли вільного місця менше 10 ГБ, Windows не встановлює оновлення, ігри не оновлюються, а система "
                    "гальмує. Зношений чи гарячий диск — ризик втратити файли.",
                    "With less than 10 GB free, Windows can't install updates, games can't update and the system "
                    "slows down. A worn or hot drive risks losing files."),
    "hc.todo.disk": ("Звільніть місце («Очищення») або перенесіть ігри на інший диск. Якщо стан диска не «Справний» — "
                     "збережіть важливі файли й відкрийте «Накопичувачі» в Hardware Center.",
                     "Free up space (Cleanup) or move games to another drive. If the drive isn't Healthy, back up "
                     "important files and open Storage in Hardware Center."),
    "hc.why.stability": ("Сині екрани й раптові вимкнення — ознака проблем із драйвером, пам'яттю, живленням чи "
                         "перегрівом. Кожне таке вимкнення може пошкодити файли.",
                         "Blue screens and sudden shutdowns point to driver, memory, power or overheating problems. "
                         "Each one can damage files."),
    "hc.todo.stability": ("Відкрийте «Чому впав комп?» нижче: там код збою, що було запущено, і що робити.",
                          "Open “Why did the PC crash?” below: it shows the crash code, what was running and what to "
                          "do."),
    "hc.why.devices": ("Пристрій із помилкою не працює взагалі або працює без драйвера: може не бути звуку, Wi-Fi, USB "
                       "чи повної швидкості відеокарти.",
                       "A device with an error doesn't work at all or runs without a driver: you may lose sound, "
                       "Wi-Fi, USB or full graphics speed."),
    "hc.todo.devices": ("Спробуйте «Пошук нового обладнання». Не допомогло — встановіть драйвер із сайту виробника "
                        "ноутбука чи материнської плати.",
                        "Try “Scan for hardware changes”. If that doesn't help, install the driver from the laptop or "
                        "motherboard maker's website."),
    "hc.why.wu": ("Оновлення Windows закривають діри, через які віруси заходять без вашої участі. Пропущені оновлення "
                  "також ламають античити й нові ігри.",
                  "Windows updates close holes that malware uses to get in without you doing anything. Missed "
                  "updates also break anti-cheats and new games."),
    "hc.todo.wu": ("Відкрийте Windows Update і встановіть оновлення. Якщо те саме оновлення раз у раз не "
                   "встановлюється — скиньте компоненти оновлення.",
                   "Open Windows Update and install updates. If the same update keeps failing, reset the update "
                   "components."),
    "hc.why.defender": ("Без захисту в реальному часі й свіжих сигнатур антивірус не помітить нових загроз.",
                        "Without real-time protection and fresh signatures, the antivirus misses new threats."),
    "hc.todo.defender": ("Увімкніть захист і оновіть сигнатури — це безпечно й займає хвилину.",
                         "Turn protection on and update signatures — it's safe and takes a minute."),
    "hc.why.firewall": ("Брандмауер не пускає в комп'ютер з'єднання, яких ви не просили. Без нього в публічній мережі "
                        "(кафе, гуртожиток) ваш ПК видно всім.",
                        "The firewall blocks connections you didn't ask for. Without it, on a public network (café, "
                        "dorm) everyone can see your PC."),
    "hc.todo.firewall": ("Увімкніть брандмауер. Гра чи програма сама попросить дозволу, якщо їй потрібні вхідні "
                         "з'єднання.",
                         "Turn the firewall on. A game or app will ask for permission itself if it needs incoming "
                         "connections."),
    "hc.why.uac": ("UAC питає, перш ніж програма отримає права адміністратора. Без нього будь-яка програма тихо змінює "
                   "систему.",
                   "UAC asks before an app gets administrator rights. Without it, any app can quietly change the "
                   "system."),
    "hc.todo.uac": ("Увімкніть UAC. Запит з'являтиметься лише для програм, яким справді потрібні права.",
                    "Turn UAC on. The prompt only appears for apps that really need the rights."),
    "hc.why.smb1": ("SMBv1 — мережевий протокол 1990-х без захисту від сучасних атак. Через нього поширилися WannaCry "
                    "і NotPetya.",
                    "SMBv1 is a 1990s network protocol with no protection against modern attacks. WannaCry and "
                    "NotPetya spread through it."),
    "hc.todo.smb1": ("Вимкніть, якщо у вас немає дуже старого NAS чи принтера, який уміє лише SMBv1.",
                     "Turn it off unless you have a very old NAS or printer that only speaks SMBv1."),
    "hc.why.rdp": ("Віддалений робочий стіл без NLA показує екран входу будь-кому в мережі — улюблена ціль для підбору "
                   "паролів.",
                   "Remote Desktop without NLA shows the sign-in screen to anyone on the network — a favourite target "
                   "for password guessing."),
    "hc.todo.rdp": ("Увімкніть NLA або вимкніть віддалений робочий стіл у Параметрах, якщо він не потрібен.",
                    "Turn NLA on, or switch Remote Desktop off in Settings if you don't use it."),
    "hc.why.autologon": ("Пароль для автовходу лежить у реєстрі відкритим текстом — його прочитає будь-яка програма з "
                         "правами адміністратора.",
                         "The automatic sign-in password sits in the registry in plain text — any app with "
                         "administrator rights can read it."),
    "hc.todo.autologon": ("Вимкніть автовхід, якщо ПК не кіоск і не медіацентр. Швидкий вхід дає Windows Hello (PIN).",
                          "Turn automatic sign-in off unless the PC is a kiosk or media centre. Windows Hello (PIN) "
                          "gives you a quick sign-in."),
    "hc.why.time": ("Якщо годинник відстає чи поспішає, сайти пишуть про небезпечне з'єднання, а лаунчери ігор і "
                    "двофакторні коди не працюють.",
                    "If the clock is off, websites show security warnings, and game launchers and two-factor codes "
                    "stop working."),
    "hc.todo.time": ("Синхронізуйте час. Якщо годинник збивається після кожного вимкнення — сідає батарейка CMOS на "
                     "материнській платі.",
                     "Sync the time. If the clock is wrong after every shutdown, the motherboard's CMOS battery is "
                     "running out."),
    "hc.why.audio": ("Коли служби звуку зупинені, звуку немає ніде, навіть якщо драйвер у порядку.",
                     "When the audio services are stopped there's no sound anywhere, even with a working driver."),
    "hc.todo.audio": ("Перезапустіть звук. Немає пристроїв відтворення — перевірте кабель і драйвер звукової карти.",
                      "Restart sound. No playback devices — check the cable and the sound card driver."),
    "hc.why.uptime": ("За тижні без перезавантаження накопичуються витоки пам'яті драйверів, а частина оновлень чекає "
                      "перезапуску.",
                      "After weeks without a restart, driver memory leaks pile up and some updates wait for a "
                      "restart."),
    "hc.todo.uptime": ("Перезавантажте ПК. З «Швидким запуском» «Завершення роботи» не перезапускає систему повністю — "
                       "потрібне саме «Перезавантаження».",
                       "Restart the PC. With Fast Startup, Shut down doesn't fully restart the system — use "
                       "Restart."),
    "hc.why.autorun": ("Флешки й диски самі пропонують, що відкрити. Сучасна Windows уже не запускає autorun.inf із "
                       "флешок, тож це радше зручність, ніж діра.",
                       "USB sticks and discs offer what to open by themselves. Modern Windows no longer runs "
                       "autorun.inf from USB sticks, so this is more convenience than a hole."),
    "hc.todo.autorun": ("Вимкніть, якщо до ПК підключають чужі флешки.",
                        "Turn it off if other people plug their USB sticks into this PC."),

    # ── диски ──
    "hc.disk.na": ("Диски не знайдено", "No drives found"),
    "hc.disk.ok": ("Дисків: {n} — стан і вільне місце в нормі",
                   "{n} drive(s) — health and free space are fine"),
    "hc.disk.warn": ("Диски потребують уваги", "Drives need attention"),
    "hc.disk.bad": ("Проблема з диском", "Drive problem"),
    "hc.disk.health": ("{name}: стан «{health}»", "{name}: health “{health}”"),
    "hc.disk.wear": ("{name}: використано {n}% ресурсу записів",
                     "{name}: {n}% of its write endurance used"),
    "hc.disk.worn": ("{name}: лишилося {n}% ресурсу записів — скопіюйте важливе й плануйте заміну диска",
                     "{name}: {n}% of its write endurance left — back up what matters and plan to replace the drive"),
    "hc.disk.smart": ("{name}: атрибут SMART {ids} на порозі відмови — скопіюйте важливе",
                      "{name}: SMART attribute {ids} is at its failure threshold — back up what matters"),
    "hc.disk.predict": ("{name}: диск сам повідомляє про близьку відмову (SMART) — скопіюйте важливе",
                        "{name}: the drive itself predicts failure (SMART) — back up what matters"),
    "hc.disk.temp": ("{name}: {t} °C — гарячий", "{name}: {t} °C — hot"),
    "hc.disk.free_ok": ("{l}: вільно {free} з {total} ГБ",
                        "{l}: {free} of {total} GB free"),
    "hc.disk.free_low": ("{l}: вільно лише {free} з {total} ГБ",
                         "{l}: only {free} of {total} GB free"),

    # ── стабільність ──
    "hc.stab.na": ("Журнал збоїв не прочитався", "Could not read the crash log"),
    "hc.stab.ok": ("За {days} днів без синіх екранів і апаратних помилок",
                   "No blue screens or hardware errors in {days} days"),
    "hc.stab.warn": ("Були збої за {days} днів", "Some crashes in {days} days"),
    "hc.stab.bad": ("Комп нестабільний", "The PC is unstable"),
    "hc.stab.bsod": ("Синіх екранів за {days} днів: {n}, останній {last}",
                     "Blue screens in {days} days: {n}, last on {last}"),
    "hc.stab.power": ("Раптових вимкнень без синього екрана за {days} днів: {n}",
                      "Sudden shutdowns without a blue screen in {days} days: {n}"),
    "hc.stab.whea": ("Апаратних помилок WHEA: {n}", "WHEA hardware errors: {n}"),
    "hc.stab.tdr": ("Відеодрайвер перезапускався: {n} разів",
                    "The graphics driver restarted {n} times"),
    "hc.stab.mem": ("Перевірка пам'яті Windows знайшла помилки",
                    "Windows Memory Diagnostic found errors"),

    # ── пристрої ──
    "hc.dev.na": ("Не вдалося прочитати список пристроїв",
                  "Could not read the device list"),
    "hc.dev.ok": ("Усі пристрої працюють", "All devices work"),
    "hc.dev.bad": ("Пристроїв із помилкою: {n}", "Devices with an error: {n}"),
    "hc.dev.item": ("{name} — код {code}: {why}", "{name} — code {code}: {why}"),
    "hc.dev.disabled": ("Вимкнено вручну: {n} (це не помилка)",
                        "Turned off by hand: {n} (not an error)"),
    "hc.dev.cx": ("помилка драйвера", "driver error"),
    "hc.dev.c1": ("пристрій не налаштовано", "the device isn't configured"),
    "hc.dev.c3": ("драйвер пошкоджено або бракує пам'яті",
                  "the driver is damaged or memory is short"),
    "hc.dev.c10": ("пристрій не запускається", "the device can't start"),
    "hc.dev.c12": ("бракує ресурсів (конфлікт)", "not enough resources (conflict)"),
    "hc.dev.c14": ("потрібне перезавантаження", "a restart is needed"),
    "hc.dev.c18": ("драйвер треба перевстановити", "the driver must be reinstalled"),
    "hc.dev.c19": ("пошкоджено запис у реєстрі", "a registry entry is damaged"),
    "hc.dev.c21": ("Windows видаляє пристрій", "Windows is removing the device"),
    "hc.dev.c24": ("пристрій не знайдено або він не працює",
                   "the device is missing or not working"),
    "hc.dev.c28": ("драйвер не встановлено", "no driver installed"),
    "hc.dev.c31": ("драйвер не завантажився", "the driver didn't load"),
    "hc.dev.c32": ("служба драйвера вимкнена", "the driver's service is disabled"),
    "hc.dev.c37": ("драйвер повернув помилку", "the driver returned an error"),
    "hc.dev.c39": ("драйвер пошкоджений або відсутній",
                   "the driver is damaged or missing"),
    "hc.dev.c40": ("пошкоджено запис служби драйвера",
                   "the driver's service entry is damaged"),
    "hc.dev.c41": ("обладнання не знайдено", "the hardware isn't found"),
    "hc.dev.c43": ("Windows зупинила пристрій через помилку",
                   "Windows stopped the device after it reported a problem"),
    "hc.dev.c48": ("драйвер заблоковано як несумісний",
                   "the driver is blocked as incompatible"),
    "hc.dev.c52": ("драйвер без цифрового підпису", "the driver isn't signed"),

    # ── Windows Update ──
    "hc.wu.na": ("Історія оновлень не прочиталася",
                 "Could not read the update history"),
    "hc.wu.ok": ("Оновлення встановлюються вчасно", "Updates are up to date"),
    "hc.wu.info": ("Оновлення призупинено", "Updates are paused"),
    "hc.wu.warn": ("Оновлення потребують уваги", "Updates need attention"),
    "hc.wu.bad": ("Windows давно не оновлювалася", "Windows hasn't updated in a "
                  "long time"),
    "hc.wu.last": ("Останнє оновлення встановлено {date} ({n} дн. тому)",
                   "Last update installed on {date} ({n} days ago)"),
    "hc.wu.failed": ("Не встановилося за 30 днів: {n}, код {code} — {title}",
                     "Failed in the last 30 days: {n}, code {code} — {title}"),
    "hc.wu.reboot": ("Оновлення чекають перезавантаження",
                     "Updates are waiting for a restart"),
    "hc.wu.svc_off": ("Служба Windows Update вимкнена",
                      "The Windows Update service is disabled"),
    "hc.wu.paused": ("Призупинено до {date}", "Paused until {date}"),
    "hc.wu.paused_by_us": ("Призупинила OptimaX (зміна «Призупинити оновлення») — повернути можна в «Резервних копіях».",
                           "OptimaX paused them (the “Pause updates” change) — you can undo it on the Backup page."),

    # ── антивірус ──
    "hc.def.na": ("Стан антивіруса не прочитався",
                  "Could not read the antivirus state"),
    "hc.def.ok": ("Defender увімкнений, сигнатури свіжі",
                  "Defender is on, signatures are fresh"),
    "hc.def.ok_sc": ("Антивірус увімкнений (за Центром безпеки)",
                     "Antivirus is on (per Security Center)"),
    "hc.def.other": ("Захищає {name}", "Protected by {name}"),
    "hc.def.warn": ("Defender потребує уваги", "Defender needs attention"),
    "hc.def.bad": ("Захист від вірусів не працює як слід",
                   "Virus protection isn't working properly"),
    "hc.def.off": ("Defender вимкнено політикою", "Defender is turned off by policy"),
    "hc.def.policy": ("Захист вимкнено груповою політикою — звичайним перемикачем його не ввімкнути.",
                      "Protection is turned off by group policy — the normal switch can't turn it on."),
    "hc.def.policy_ours": ("Це зробила давня зміна OptimaX «Вимкнути Defender» — відкотіть її в «Резервних копіях».",
                           "An old OptimaX change, “Turn off Defender”, did this — undo it on the Backup page."),
    "hc.def.rtp_off": ("Захист у реальному часі вимкнено",
                       "Real-time protection is off"),
    "hc.def.sig_old": ("Сигнатури не оновлювалися {n} дн.",
                       "Signatures not updated for {n} days"),
    "hc.def.sig_ok": ("Сигнатури оновлено {n} дн. тому",
                      "Signatures updated {n} days ago"),
    "hc.def.scan_never": ("Швидкого сканування не було жодного разу",
                          "No quick scan has ever run"),
    "hc.def.scan_old": ("Останнє швидке сканування — {n} дн. тому",
                        "Last quick scan {n} days ago"),
    "hc.def.threats": ("Активних загроз: {n}", "Active threats: {n}"),

    # ── брандмауер ──
    "hc.fw.na": ("Стан брандмауера не прочитався",
                 "Could not read the firewall state"),
    "hc.fw.ok": ("Брандмауер Windows увімкнений у всіх мережах",
                 "Windows Firewall is on for all networks"),
    "hc.fw.other": ("Захищає {name}", "Protected by {name}"),
    "hc.fw.off": ("Брандмауер вимкнений: {names}", "Firewall is off: {names}"),
    "hc.fw.p.domain": ("мережа домену", "domain network"),
    "hc.fw.p.private": ("приватна мережа", "private network"),
    "hc.fw.p.public": ("публічна мережа", "public network"),
    "hc.fw.policy": ("Керується груповою політикою — змінити можна лише в ній.",
                     "Set by group policy — it can only be changed there."),

    # ── UAC, SMBv1, RDP, автовхід, автозапуск ──
    "hc.uac.na": ("Стан UAC не прочитався", "Could not read the UAC state"),
    "hc.uac.ok": ("UAC увімкнений", "UAC is on"),
    "hc.uac.off": ("UAC вимкнений", "UAC is off"),
    "hc.uac.silent": ("UAC не питає адміністраторів — програми отримують права мовчки",
                      "UAC never asks administrators — apps get rights silently"),
    "hc.smb1.na": ("Стан SMBv1 не прочитався", "Could not read the SMBv1 state"),
    "hc.smb1.ok": ("SMBv1 вимкнено", "SMBv1 is off"),
    "hc.smb1.on": ("Застарілий протокол SMBv1 увімкнено",
                   "The outdated SMBv1 protocol is on"),
    "hc.rdp.na": ("Стан віддаленого робочого столу не прочитався",
                  "Could not read the Remote Desktop state"),
    "hc.rdp.off": ("Віддалений робочий стіл вимкнено", "Remote Desktop is off"),
    "hc.rdp.on": ("Віддалений робочий стіл увімкнено (з NLA)",
                  "Remote Desktop is on (with NLA)"),
    "hc.rdp.no_nla": ("Віддалений робочий стіл увімкнено без NLA",
                      "Remote Desktop is on without NLA"),
    "hc.rdp.policy": ("NLA задає групова політика — змінити можна лише в ній.",
                      "NLA is set by group policy — it can only be changed there."),
    "hc.al.na": ("Налаштування входу не прочиталися",
                 "Could not read the sign-in settings"),
    "hc.al.ok": ("Автовхід вимкнено", "Automatic sign-in is off"),
    "hc.al.on": ("Увімкнено автовхід (пароля в реєстрі немає)",
                 "Automatic sign-in is on (no password in the registry)"),
    "hc.al.pwd": ("Автовхід із паролем, збереженим у реєстрі",
                  "Automatic sign-in with a password stored in the registry"),
    "hc.ar.na": ("Налаштування автозапуску не прочиталися",
                 "Could not read the AutoPlay settings"),
    "hc.ar.ok": ("Автозапуск з USB і дисків вимкнено",
                 "AutoPlay for USB and discs is off"),
    "hc.ar.on": ("Флешки й диски пропонують, що відкрити",
                 "USB sticks and discs offer what to open"),

    # ── час ──
    "hc.time.ok": ("Годинник точний", "The clock is accurate"),
    "hc.time.na": ("Не вдалося звірити годинник", "Could not check the clock"),
    "hc.time.warn": ("Годинник потребує уваги", "The clock needs attention"),
    "hc.time.bad": ("Годинник дуже неточний", "The clock is badly off"),
    "hc.time.offset": ("Розбіжність із time.windows.com: {s} с",
                       "Difference from time.windows.com: {s} s"),
    "hc.time.no_server": ("time.windows.com не відповів (немає інтернету чи порт 123 закритий)",
                          "time.windows.com didn't answer (no internet, or port 123 is blocked)"),
    "hc.time.svc_off": ("Служба часу Windows вимкнена — годинник не синхронізується",
                        "The Windows Time service is disabled — the clock never syncs"),

    # ── звук ──
    "hc.au.na": ("Стан звуку не прочитався", "Could not read the sound state"),
    "hc.au.ok": ("Служби звуку працюють", "Audio services are running"),
    "hc.au.warn": ("Звук потребує уваги", "Sound needs attention"),
    "hc.au.bad": ("Служби звуку зупинені", "Audio services are stopped"),
    "hc.au.stopped": ("Зупинено: {names}", "Stopped: {names}"),
    "hc.au.no_out": ("Немає жодного активного пристрою відтворення",
                     "No active playback device"),
    "hc.au.devs": ("Пристроїв відтворення: {out}, запису: {inp}",
                   "Playback devices: {out}, recording: {inp}"),

    # ── час роботи ──
    "hc.up.na": ("Час роботи не прочитався", "Could not read the uptime"),
    "hc.up.ok": ("Без перезавантаження: {n} дн.", "Running for {n} days"),
    "hc.up.long": ("Без перезавантаження вже {n} дн.", "No restart for {n} days"),
    "hc.up.fast": ("«Швидкий запуск» увімкнено.", "Fast Startup is on."),

    # ── виправлення: назва й що зміниться (з ризиком) ──
    "hc.fix.def_sig": ("Оновити сигнатури Defender", "Update Defender signatures"),
    "hc.fixd.def_sig": ("Завантажує свіжі сигнатури вірусів від Microsoft. Нічого не вимикає, потрібен інтернет.",
                        "Downloads fresh virus signatures from Microsoft. Turns nothing off; needs internet."),
    "hc.fix.def_scan": ("Швидке сканування Defender", "Defender quick scan"),
    "hc.fixd.def_scan": ("Перевіряє місця, де найчастіше ховаються загрози. 5–15 хвилин навантажує диск і процесор, "
                         "тож запускайте, коли не граєте.",
                         "Checks the places threats hide most often. It loads the drive and CPU for 5–15 minutes, so "
                         "run it when you're not gaming."),
    "hc.fix.def_rtp": ("Увімкнути захист у реальному часі",
                       "Turn on real-time protection"),
    "hc.fixd.def_rtp": ("Defender знову перевірятиме файли під час відкриття. Якщо його вимикає «Захист від "
                        "підробки» чи інший антивірус, Windows може не дати змінити — повторна перевірка це покаже.",
                        "Defender checks files as they open again. If Tamper Protection or another antivirus turned "
                        "it off, Windows may refuse — the re-check will show it."),
    "hc.fix.time_sync": ("Синхронізувати час", "Sync time now"),
    "hc.fixd.time_sync": ("Запускає службу часу Windows і звіряє годинник із сервером Microsoft. Налаштування не "
                          "змінюються.",
                          "Starts the Windows Time service and syncs the clock with Microsoft's server. No settings "
                          "change."),
    "hc.fix.dev_scan": ("Пошук нового обладнання", "Scan for hardware changes"),
    "hc.fixd.dev_scan": ("Те саме, що «Оновити конфігурацію обладнання» в Диспетчері пристроїв: Windows ще раз шукає "
                         "драйвери. Нічого не видаляє.",
                         "Same as “Scan for hardware changes” in Device Manager: Windows looks for drivers again. "
                         "Deletes nothing."),
    "hc.fix.audio_restart": ("Перезапустити звук", "Restart sound"),
    "hc.fixd.audio_restart": ("Перезапускає служби звуку Windows. Звук зникне на кілька секунд; програми, що грають "
                              "звук, можливо, доведеться перезапустити.",
                              "Restarts the Windows audio services. Sound drops for a few seconds; apps playing sound "
                              "may need a restart."),
    "hc.fix.wu_reset": ("Скинути компоненти Windows Update",
                        "Reset Windows Update components"),
    "hc.fixd.wu_reset": ("Зупиняє служби оновлення, перейменовує папки SoftwareDistribution і catroot2 (старі копії "
                         "лишаються поруч) і запускає служби знову. Історія оновлень у Параметрах стане порожньою, а "
                         "наступний пошук оновлень триватиме довше. Допомагає, коли оновлення раз у раз не "
                         "встановлюється.",
                         "Stops the update services, renames the SoftwareDistribution and catroot2 folders (the old "
                         "copies stay next to them) and starts the services again. The update history in Settings "
                         "becomes empty and the next update search takes longer. Helps when an update keeps "
                         "failing."),
    "hc.fix.time_svc": ("Увімкнути службу часу Windows",
                        "Turn on the Windows Time service"),
    "hc.fixd.time_svc": ("Служба часу вимкнена — вмикаємо її запуск за потреби й синхронізуємо годинник. Відкат "
                         "поверне службу у вимкнений стан.",
                         "The time service is disabled — we set it to start on demand and sync the clock. Undo puts "
                         "the service back to disabled."),
    "hc.fix.fw_on": ("Увімкнути брандмауер Windows", "Turn on Windows Firewall"),
    "hc.fixd.fw_on": ("Вмикає брандмауер для мереж, де він вимкнений. Може перестати працювати те, що чекає вхідних "
                      "з'єднань: віддалений доступ до цього ПК, спільні папки, мережеві принтери, свої сервери ігор.",
                      "Turns the firewall on where it's off. Things waiting for incoming connections may stop "
                      "working: remote access to this PC, shared folders, network printers, your own game servers."),
    "hc.fix.uac_on": ("Увімкнути контроль облікових записів (UAC)",
                      "Turn on User Account Control (UAC)"),
    "hc.fixd.uac_on": ("Windows знову питатиме дозволу, перш ніж програма отримає права адміністратора. Старі "
                       "програми, які чекають прав без запиту, можуть питати або не запуститися.",
                       "Windows asks again before an app gets administrator rights. Old apps that expect rights "
                       "without asking may prompt or fail to start."),
    "hc.fix.smb1_off": ("Вимкнути SMBv1", "Turn off SMBv1"),
    "hc.fixd.smb1_off": ("Прибирає застарілий протокол SMBv1 (1–3 хвилини). Перестануть відкриватися дуже старі "
                         "мережеві диски (NAS), принтери зі скануванням у папку та спільні папки Windows XP.",
                         "Removes the outdated SMBv1 protocol (1–3 minutes). Very old network drives (NAS), "
                         "scan-to-folder printers and Windows XP shares will stop opening."),
    "hc.fix.rdp_nla": ("Вимагати NLA для віддаленого робочого столу",
                       "Require NLA for Remote Desktop"),
    "hc.fixd.rdp_nla": ("Пароль треба буде ввести ще до появи екрана входу — так закриваються атаки на сам екран "
                        "входу. Дуже старі клієнти RDP не підключаться.",
                        "The password is asked before the sign-in screen appears, which closes attacks on the "
                        "sign-in screen itself. Very old RDP clients won't connect."),
    "hc.fix.autologon_off": ("Вимкнути автовхід і видалити збережений пароль",
                             "Turn off automatic sign-in and delete the stored password"),
    "hc.fixd.autologon_off": ("Windows перестане входити без пароля, а пароль із реєстру буде видалено. OptimaX його "
                              "не читає й не зберігає, тож відкат поверне лише налаштування — пароль для автовходу "
                              "доведеться ввести знову (netplwiz).",
                              "Windows stops signing in without a password, and the password is deleted from the "
                              "registry. OptimaX never reads or stores it, so undo only restores the setting — you'll "
                              "have to enter the auto sign-in password again (netplwiz)."),
    "hc.fix.autorun_off": ("Вимкнути автозапуск з USB і дисків",
                           "Turn off AutoPlay for USB and discs"),
    "hc.fixd.autorun_off": ("Флешки, диски й телефони більше не відкриватимуть нічого самі й не показуватимуть меню "
                            "«Що зробити?». Відкривайте їх через Провідник.",
                            "USB sticks, discs and phones no longer open anything themselves or show the “What to "
                            "do?” menu. Open them from File Explorer."),
    # 7.1.1 (група measure)
    "fps.pm_timeout": ("PresentMon не завершився за {s} с — замір перервано",
                       "PresentMon didn't finish within {s} s — measurement aborted"),
}
