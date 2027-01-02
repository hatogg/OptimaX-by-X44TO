"""OptimaX 7.9 — рядки інтерфейсу: відповіді на відгуки користувачів (головна, план змін, режим гри, стрім,
насиченість кольорів NVIDIA) і UnhobbleX у «Бібліотеці». Кожен ключ: (українська, English)."""

STRINGS = {
    # ── головна: «Ще змін: N» ──
    "v79.left_tip": ("Показати, які саме зміни ще не застосовано", "Show which changes are not applied yet"),
    # ── FPS у бібліотеці: уривки записів і 1% low (аудит) ──
    "v79.fps_lost": ("Фоновий запис FPS відкинуто: {exe} уже не на передньому плані",
                     "Background FPS sample dropped: {exe} is no longer in front"),
    "v79.fps_short": ("Кадри {exe} є лише за {got} с із {s} — гру закрили чи запис обірвався, замір не зараховано",
                      "Only {got} s of {s} s have frames from {exe}: the game closed or recording was cut short, so "
                      "this doesn't count"),
    "v79.real_low": ("Середній FPS {d}%, 1% low {low}% (похибка ±{m}%): із профілем гра смикається сильніше, ніж без "
                     "нього.",
                     "Average FPS {d}%, 1% low {low}% (margin ±{m}%): the game stutters more with the profile than "
                     "without it."),
    # ── переривання для шутерів ──
    "v79.sh_t": ("Переривання для шутерів", "Interrupts for shooters"),
    "v79.sh_d": ("Відеокарта й миша — кожна на своєму ядрі, окремо від ядра 0 і найшвидших ядер, де працює гра. Мета — "
                 "рівніший frametime, а не вищий FPS; чи допомогло вам, покаже замір.",
                 "The graphics card and mouse each get their own core, away from core 0 and the fastest cores the game "
                 "uses. The goal is steadier frame times, not higher FPS; measure to see if it helped you."),
    "v79.sh_open": ("Налаштувати", "Set up"),
    "v79.sh_x3d2": ("Двокристальний X3D: переривання переїдуть на кристал без 3D V-Cache, а кристал із кешем, де грає "
                    "гра, лишиться вільним.",
                    "Dual-die X3D: interrupts move to the die without 3D V-Cache, leaving the cache die, where the "
                    "game runs, free."),
    "v79.sh_hybrid": ("Процесор із P- і E-ядрами: лише P-ядра. E-ядра обробляють переривання повільніше.",
                      "A CPU with P- and E-cores: P-cores only. E-cores handle interrupts more slowly."),
    "v79.sh_plain": ("Усі ядра однакові: беремо повільніші з них і не чіпаємо ядро 0, де й так більшість переривань "
                     "Windows.",
                     "All cores are alike: the slower ones are used, and core 0, which already has most Windows "
                     "interrupts, is left alone."),
    "v79.sh_few": ("На цьому процесорі менше {n} ядер: шутер займає їх усі, і окреме ядро під переривання забрало б "
                   "FPS. Лишаємо, як вирішує Windows.",
                   "This CPU has fewer than {n} cores: a shooter uses all of them, so a core set aside for interrupts "
                   "would cost FPS. Windows stays in charge."),
    "v79.sh_none": ("Дискретної відеокарти чи миші на окремому USB-контролері не знайдено — прив'язувати нічого.",
                    "No dedicated graphics card or mouse on a USB controller was found, so there is nothing to bind."),
    "v79.sh_apply": ("Налаштувати для шутерів", "Set up for shooters"),
    "v79.sh_undo": ("Повернути як було", "Restore"),
    "v79.sh_done": ("Налаштовано", "Set up"),
    "v79.sh_test": ("Тест затримки", "Latency test"),
    # ── шкала оцінки на головній ──
    "v79.zone.low": ("є що прискорити", "room to speed up"),
    "v79.zone.good": ("непогано", "not bad"),
    "v79.zone.great": ("чудово", "great"),
    "v79.score_after": ("Після оптимізації", "After optimization"),
    "v79.score_upto": ("до {n}", "up to {n}"),
    "v79.score_left": ("Ще змін", "Changes left"),
    "v79.score_parts": ("З чого складається оцінка", "What the score is made of"),
    "v79.score_after_tip": ("Якою стане оцінка, якщо застосувати всі рекомендовані зміни, яких ще немає ({n}). Це "
                            "оцінка налаштувань, а не приріст FPS: його показує лише замір до й після.",
                            "What the score becomes if you apply every recommended change still missing ({n}). It "
                            "rates your settings, not an FPS gain: only a before/after measurement shows that."),
    # ── перегляд плану ──
    "v79.rv_done": ("Уже діє — повторно не застосовується.", "Already in effect, so it is not applied again."),
    "v79.rv_done_n": ("уже діє: {n}", "already in effect: {n}"),
    "v79.prof_skipped": ("Не вибрано {n}: уже діють або не підходять для цього комп'ютера.",
                         "{n} not selected: already in effect or not suited to this computer."),
    # ── режим гри: живлення й таймер ──
    "v79.power_skip_ryzen": ("  · план живлення не змінюється: на AMD Ryzen «Максимальна продуктивність» забирає "
                             "запас частоти Precision Boost",
                             "  · power plan unchanged: on AMD Ryzen, Ultimate Performance takes away Precision "
                             "Boost headroom"),
    "v79.power_skip_battery": ("  · план живлення не змінюється: ноутбук працює від батареї",
                               "  · power plan unchanged: the laptop is on battery"),
    "v79.power_skip_laptop": ("  · план живлення не змінюється: на ноутбуці «Максимальна продуктивність» забирає вати "
                              "у відеокарти. Досить «Режиму живлення» Windows (Інструменти → Ноутбук)",
                              "  · power plan unchanged: on a laptop, Ultimate Performance takes watts from the GPU. "
                              "The Windows power mode is enough (Tools → Laptop)"),
    "v79.power_gp": ("  · план живлення не змінюється: його тримає групова політика Windows (її ставить і «Закріпити "
                     "план живлення» в OptimaX)",
                     "  · power plan unchanged: it is held by Windows Group Policy (OptimaX's own “Lock the power "
                     "plan” sets it too)"),
    "v79.why_power_ryzen": ("На AMD Ryzen «Максимальна продуктивність» не вмикається: вона забирає запас частоти "
                        "Precision Boost.",
                        "On AMD Ryzen, Ultimate Performance is not turned on: it takes away Precision Boost headroom."),
    "v79.timer_held": ("  · таймер 0.5 мс уже тримає оптимізація «Точний таймер» — без змін",
                       "  · the 0.5 ms timer is already held by the Precise timer optimization, no change"),
    "v79.timer_useless": ("  · таймер 0.5 мс пропущено: на цій Windows він діяв би лише на OptimaX, а не на гру",
                          "  · 0.5 ms timer skipped: on this Windows it would only affect OptimaX, not the game"),
    "v79.tile_power_ryzen": ("На Ryzen не вмикається", "Not used on Ryzen"),
    "v79.tile_power_laptop": ("На ноутбуці не вмикається", "Not used on laptops"),
    "v79.tile_power_battery": ("Від батареї не вмикається", "Not used on battery"),
    "v79.tile_timer_held": ("Уже діє через оптимізацію", "Already on via optimization"),
    "v79.tile_timer_useless": ("Не діє на ігри: чому — вище", "No effect on games: see above"),
    # ── вигляд розділів «Ігри», «Бібліотека», «Інструменти» ──
    "v79g.on": ("Режим гри працює", "Game mode is on"),
    "v79g.off": ("Режим гри вимкнено", "Game mode is off"),
    "v79g.sub_nopower": ("На час гри OptimaX тимчасово зупиняє фонові служби, закриває зайві програми й чистить "
                         "пам'ять. Після вимкнення все повертається як було.",
                         "While you play, OptimaX pauses background services, closes extra apps and clears memory. "
                         "Turning it off puts everything back."),
    "v79g.r_opts": ("Діє опцій", "Options active"),
    "v79g.r_game": ("Гра", "Game"),
    "v79g.r_time": ("Триває", "Running for"),
    "v79g.hotkey": ("— увімкнути чи вимкнути з гри", "— toggle in game"),
    "v79g.g_speed": ("ШВИДКІСТЬ", "SPEED"),
    "v79g.g_quiet": ("ТИХИЙ ФОН", "QUIET BACKGROUND"),
    "v79g.g_focus": ("НІЩО НЕ ВІДВОЛІКАЄ", "NO INTERRUPTIONS"),
    "v79g.g_auto": ("КОЛИ ВМИКАТИ", "WHEN TO TURN ON"),
    "v79g.g_my": ("ОКРЕМО ДЛЯ КОЖНОЇ ГРИ", "PER GAME"),
    "v79g.g_health": ("Стан ПК", "PC health"),
    "v79g.g_ingame": ("У грі", "In game"),
    "v79g.g_crash": ("Збої й зависання", "Crashes & freezes"),
    "v79g.g_net": ("Перевірка з'єднання", "Connection tests"),
    "v79g.g_safe": ("Захист", "Protection"),
    "v79g.g_look": ("Вигляд", "Appearance"),
    "v79g.g_work": ("Робота", "Behavior"),
    "v79g.g_app": ("Програма", "App"),
    "v79g.g_pc": ("Комп'ютер", "Computer"),
    "v79g.g_tune": ("ПЕРЕВІРКА Й НАЛАШТУВАННЯ", "TESTS & TUNING"),
    # короткий опис на плитці (два рядки); повний — у підказці
    "v79g.o.prio_all": ("Ставить сама Windows. FPS не додає — рятує від важкого фону.",
                        "Set by Windows itself. Adds no FPS, helps against a heavy background."),
    "v79g.o.bg_low": ("Браузери, лаунчери й ті, хто вантажив ПК, поступаються грі.",
                      "Browsers, launchers and whoever loaded the PC yield to the game."),
    "v79g.o.balance": ("Хто раптово забирає процесор, тимчасово отримує менше.",
                       "Whoever suddenly hogs the CPU gets less for a while."),
    "v79g.o.winkey": ("Win не викидає з гри на робочий стіл.", "Win doesn't drop you out of the game."),
    "v79g.o.wu_hold": ("Служби оновлень не повертаються посеред гри, ПК не перезавантажиться.",
                       "Update services don't come back mid-game, no surprise restart."),
    "v79g.o.auto": ("Щойно запустилася гра з позначкою «Авторежим гри».",
                    "When a game marked “Auto game mode” starts."),
    "v79g.t.found": ("Усі встановлені ігри", "All installed games"),
    "v79g.o.found": ("Steam, Epic, GOG, Ubisoft — без додавання вручну.",
                     "Steam, Epic, GOG, Ubisoft: no need to add them."),
    "v79g.o.balance_always": ("І без гри: коли процесор зайнятий понад 60 %.",
                              "Without a game too: when the CPU is over 60 % busy."),
    "v79g.lib_all": ("УСІ ІГРИ", "ALL GAMES"),
    "v79g.lib_opts": ("ПІД ЧАС ГРИ", "WHILE YOU PLAY"),
    "v79g.lib_find": ("Знайти гру", "Find a game"),
    "v79g.lib_none": ("Немає гри з такою назвою.", "No game with that name."),
    "v79g.s_time": ("Час у грі", "Play time"),
    "v79g.s_last": ("Востаннє", "Last played"),
    "v79g.s_fps": ("Середній FPS", "Average FPS"),
    "v79g.s_low": ("1% low", "1% low"),
    "v79.prof_laptop": ("На ноутбуці це зазвичай шкодить: процесор забирає вати у відеокарти, і FPS падає. Краще "
                        "«Не змінювати» й «Режим живлення» Windows від зарядки.",
                        "On a laptop this usually hurts: the CPU takes watts from the GPU and FPS drops. Better keep "
                        "it unchanged and use the Windows power mode on the charger."),
    # ── розумна оптимізація: мінус не лишаємо ──
    "sm.r.same.auto_t": ("Приросту немає — зміни продуктивності відкочено ({n})",
                         "No gain — performance changes rolled back ({n})"),
    "sm.r.same.auto_d": ("Різниця в межах похибки, але не на користь змін, тож OptimaX повернув ваші початкові "
                         "значення. Зміни приватності, реклами й мережі лишились.",
                         "The difference is within the margin but not in favor of the changes, so OptimaX restored "
                         "your original values. Privacy, ads and network changes stay applied."),
    "v79.sm_was": ("Зі змінами було: FPS {avg0} → {avg1} ({d}%), 1% low {low}%.",
                   "With the changes: FPS {avg0} → {avg1} ({d}%), 1% low {low}%."),
    "v79.sm_last_rev": ("Останній раз ({when}): приросту не було, відкочено змін: {n}",
                        "Last run ({when}): no gain, changes rolled back: {n}"),
    "v79.prof_ryzen": ("На AMD Ryzen «Максимальна продуктивність» зазвичай лише шкодить: ядра не засинають, і гра "
                       "отримує нижчу частоту. Краще «Не змінювати».",
                       "On AMD Ryzen, Ultimate Performance usually hurts: idle cores stay awake, so the game gets a "
                       "lower clock. “Leave as is” is better."),
    "v79.di_life": ("Ресурс {n} %", "Life left {n}%"),  # диски: залишок ресурсу під станом
    "v79.why_power_laptop": ("На ноутбуці «Максимальна продуктивність» не вмикається: процесор забирав би вати у "
                             "відеокарти.",
                             "On a laptop, Ultimate Performance is not turned on: the CPU would take watts from the "
                             "GPU."),
    "v79.why_power_battery": ("«Максимальна продуктивність» не вмикається, поки ноутбук працює від батареї.",
                              "Ultimate Performance is not turned on while the laptop is on battery."),
    "v79.why_timer_win10": ("Таймер 0.5 мс тут не діє на ігри: з версії 2004 Windows 10 враховує такий запит лише "
                            "для програми, яка його зробила, — для OptimaX, а не для гри. Змінити це у Windows 10 "
                            "не можна.",
                            "The 0.5 ms timer has no effect on games here: since version 2004, Windows 10 applies "
                            "such a request only to the app that made it — OptimaX, not the game. Windows 10 has no "
                            "way to change that."),
    "v79.why_timer_win11": ("Таймер 0.5 мс тут не діє на ігри: Windows 11 враховує такий запит лише для програми, "
                            "яка його зробила, — для OptimaX, а не для гри. На всю систему його поширює "
                            "оптимізація «Точний таймер 0.5 мс» (після перезавантаження).",
                            "The 0.5 ms timer has no effect on games here: Windows 11 applies such a request only to "
                            "the app that made it — OptimaX, not the game. The “Precise 0.5 ms timer” optimization "
                            "makes it system-wide (after a restart)."),
    # ── режим гри: стрім ──
    "v79.stream_keep": ("  · працює програма для стріму — браузери й месенджери не приглушуються (оверлеї й чат)",
                        "  · a streaming app is running, so browsers and messengers are not slowed (overlays and "
                        "chat)"),
    # ── насиченість кольорів NVIDIA (профіль гри) ──
    "v79.prof_auto": ("Зміни зберігаються одразу.", "Changes are saved right away."),
    "v79.vivid_t": ("Насиченість кольорів у грі (NVIDIA)", "Color vibrance in game (NVIDIA)"),
    "v79.vivid_d": ("Як «Цифрова яскравість» у NVIDIA App: під час гри — вибране значення, після виходу з гри — те, "
                    "що було до неї. Діє на екрани, підключені до відеокарти NVIDIA.",
                    "Like Digital Vibrance in the NVIDIA App: the chosen value while the game runs, and the previous "
                    "value after you exit. Works on displays connected to the NVIDIA card."),
    "v79.vivid.keep": ("Не змінювати", "Don't change"),
    "v79.sum_vivid": ("кольори {pct}%", "colors {pct}%"),
    "v79.vivid_on": ("  · насиченість кольорів {pct}% на час гри", "  · color vibrance {pct}% while the game runs"),
    "v79.vivid_same": ("  · насиченість кольорів уже {pct}%", "  · color vibrance is already {pct}%"),
    "v79.vivid_na": ("  · насиченість кольорів недоступна: немає екрана на відеокарті NVIDIA",
                     "  · color vibrance unavailable: no display on an NVIDIA card"),
    "v79.vivid_fail": ("  ⚠ драйвер NVIDIA не змінив насиченість кольорів", "  ⚠ the NVIDIA driver did not change "
                                                                            "color vibrance"),
    "v79.vivid_back": ("  · насиченість кольорів — як до гри", "  · color vibrance back to what it was before the "
                                                               "game"),
    "v79.vivid_back_fail": ("  ⚠ не вдалося повернути насиченість кольорів — спробую ще раз",
                            "  ⚠ could not restore color vibrance, will try again"),
    "v79.vivid_wait": ("  · під час гри від'єднали чи додали екран — насиченість кольорів там поверну, щойно екрани "
                       "будуть ті самі", "  · a display was unplugged or added during the game: color vibrance there "
                                         "will be restored once the displays are the same again"),
    "v79.gr_unknown": ("Гру захищає античит, тож її процес OptimaX не читає, а навантаження {gpu} від неї не видно. "
                       "Яка карта малює — невідомо.",
                       "The game is protected by anti-cheat, so OptimaX doesn't read its process, and no load from it "
                       "shows on {gpu}. Which card renders it is unknown."),
    # ── «Бібліотека»: FPS за останні заміри ──
    "v79.fps_avg": ("середній FPS", "average FPS"),
    "v79.fps_low": ("1% low", "1% low"),
    "v79.fps_prof": ("з профілем", "profile on"),
    "v79.fps_noprof": ("без профілю", "no profile"),
    "v79.fps_same": ("без змін", "unchanged"),
    "v79.fps_change": ("До попереднього заміру: {what}.", "Since the previous measurement: {what}."),
    "v79.fps_scenes": ("Сцени в грі щоразу різні, тож невелика різниця ще нічого не доводить.",
                       "Game scenes differ every time, so a small difference proves nothing yet."),
    "v79.fps_other_fg": ("Не показано замірів із генерацією кадрів: {n} — їх не порівнюють зі звичайними.",
                         "Measurements with frame generation not shown: {n}. They don't compare with regular ones."),
    "v79.fps_other_nofg": ("Показано лише заміри з генерацією кадрів; без неї — ще {n}, їх не порівнюють.",
                           "Only measurements with frame generation are shown; {n} more without it can't be compared."),
    # ── UnhobbleX ──
    "v79.ux_card": ("PhysX на всіх ядрах (UnhobbleX)", "PhysX on all cores (UnhobbleX)"),
    "v79.ux_off": ("Ця гра рахує фізику PhysX на одному ядрі, і у важких сценах воно тримає всю гру. UnhobbleX "
                   "(безкоштовна програма з відкритим кодом) розкладає ту саму фізику на всі ядра.",
                   "This game runs PhysX physics on one core, and in heavy scenes that core holds the whole game "
                   "back. UnhobbleX (free, open source) spreads the same physics across all cores."),
    "v79.ux_on": ("UnhobbleX у цій грі вже налаштовано. Режими й повернення оригіналу — у панелі UnhobbleX.",
                  "UnhobbleX is set up in this game. Modes and restoring the original are in the UnhobbleX panel."),
    "v79.ux_nvidia": ("На відеокарті NVIDIA у Панелі керування NVIDIA виберіть процесор PhysX: «ЦП».",
                      "On an NVIDIA card, set the PhysX processor to CPU in the NVIDIA Control Panel."),
    "v79.ux_open": ("Відкрити UnhobbleX", "Open UnhobbleX"),
    "v79.ux_get": ("Завантажити UnhobbleX", "Download UnhobbleX"),
    "v79.ux_get_q": ("OptimaX завантажить UnhobbleX {v} (ліцензія MIT) з релізу OptimaX і перевірить, що це незмінний "
                     "офіційний реліз. Налаштовує гру й повертає оригінальні файли сама панель UnhobbleX: вона робить "
                     "резервну копію PhysXLoader.dll, а «Remove UnhobbleX» повертає її. Завантажити?",
                     "OptimaX will download UnhobbleX {v} (MIT license) from the OptimaX release and check that it is "
                     "the unchanged official release. The UnhobbleX panel itself sets up the game and restores the "
                     "original files: it backs up PhysXLoader.dll, and Remove UnhobbleX puts it back. Download?"),
    "v79.ux_pick_q": ("У релізі OptimaX архіву UnhobbleX поки немає. Можна завантажити {name} зі сторінки автора "
                      "({url}) і вибрати його тут: OptimaX прийме лише точний офіційний архів (перевірка суми).",
                      "The OptimaX release has no UnhobbleX archive yet. You can download {name} from the author's "
                      "page ({url}) and pick it here: OptimaX accepts only the exact official archive (checksum)."),
    "v79.ux_pick": ("Вибрати архів", "Choose archive"),
    "v79.ux_ready": ("  ✓ UnhobbleX {v} перевірено й розпаковано", "  ✓ UnhobbleX {v} verified and unpacked"),
    "v79.ux_bad_zip": ("Це не офіційний архів UnhobbleX або він пошкоджений (сума не збігається)",
                       "This is not the official UnhobbleX archive or it is damaged (checksum mismatch)"),
    "v79.ux_changed": ("Файли UnhobbleX змінено чи пошкоджено — завантажте її ще раз",
                       "UnhobbleX files were changed or damaged, download it again"),
    "v79.ux_started": ("  · панель UnhobbleX відкрито", "  · UnhobbleX panel opened"),
    "v79.ux_start_fail": ("Не вдалося відкрити панель UnhobbleX", "Could not open the UnhobbleX panel"),
    # ── що нового ──
    "wn.790.left": ("«Ще змін: N» на головній тепер можна натиснути — видно, які саме зміни ще не застосовано.",
                    "«N more changes» on the home page is now clickable and shows which changes are not applied."),
    "wn.790.laptop": ("Ноутбуки: OptimaX більше ніде сама не вмикає «максимум процесора» — він забирав вати у "
                      "відеокарти й FPS. А якщо заміри показали мінус, зміни відкочуються самі.",
                      "Laptops: OptimaX no longer maxes out the CPU on its own anywhere — that took watts from the GPU "
                      "and cost FPS. If measurements show a loss, the changes roll back automatically."),
    "wn.790.look": ("Новий вигляд: «Ігри», «Бібліотека», «Інструменти» й усі інші вкладки — в одному стилі.",
                    "New look: Games, Library, Tools and every other page share one style."),
    "wn.790.plan": ("План майстра й профілі «Експерта» позначають уже застосоване й не вибирають його вдруге.",
                    "The wizard plan and Expert profiles mark what is already applied and don't select it again."),
    "wn.790.ryzen": ("Режим гри на AMD Ryzen і на ноутбуці більше не вмикає «Максимальну продуктивність».",
                     "Game mode no longer turns on Ultimate Performance on AMD Ryzen or on laptops."),
    "wn.790.timer": ("Таймер 0.5 мс: режим гри не вимикає таймер оптимізації й не вмикає його там, де він не діє "
                     "на гру.",
                     "0.5 ms timer: game mode no longer turns off the optimization's timer or turns it on where it "
                     "does not reach the game."),
    "wn.790.stream": ("Стрімерам: поки працює OBS чи інша програма для стріму, режим гри не приглушує браузери, "
                      "месенджери, чат і ботів.",
                      "For streamers: while OBS or another streaming app runs, game mode does not slow browsers, "
                      "messengers, chat or bots."),
    "wn.790.vivid": ("Профіль гри: насиченість кольорів NVIDIA на час гри, після виходу — як було.",
                     "Game profile: NVIDIA color vibrance while the game runs, back to what it was after you exit."),
    "wn.790.physx": ("«Бібліотека»: старі ігри з PhysX (Borderlands 2, Metro, Batman, Mafia II) — UnhobbleX розкладає "
                     "фізику на всі ядра.",
                     "Library: older PhysX games (Borderlands 2, Metro, Batman, Mafia II) can use UnhobbleX to spread "
                     "physics across all cores."),
    "wn.790.irq": ("«Ігри»: переривання для шутерів і MSI Mode — тут, однією кнопкою, окремо для P-ядер Intel, X3D і "
                   "ноутбуків.",
                   "Games: one-click interrupts for shooters and MSI mode, tailored to Intel P-cores, X3D and "
                   "laptops."),
    "wn.790.cpu": ("«Оновити аналіз» більше не запускає PowerShell щоразу — без стрибка навантаження процесора.",
                   "Refresh analysis no longer starts PowerShell every time, so there is no CPU spike."),
    # ── DirectX 9–11: повний пакет Microsoft замість веб-інсталятора ──
    "v79.dx_q": ("Завантажити з сайту Microsoft повний пакет DirectX (96 МБ) і встановити? Він потрібен старим іграм; "
                 "окремо видалити його потім не можна.",
                 "Download the full DirectX package (96 MB) from Microsoft and install it? Older games need it; it "
                 "can't be uninstalled separately later."),
    "v79.dx_have": ("Усі файли вже на місці", "All files are already there"),
    "v79.dx_dl": ("Завантажую повний пакет DirectX із сайту Microsoft…", "Downloading the full DirectX package from "
                  "Microsoft…"),
    "v79.dx_run": ("Встановлюю DirectX — це до кількох хвилин…", "Installing DirectX — this can take a few minutes…"),
    "v79.dx_ok": ("DirectX 9–11 встановлено: усі файли на місці", "DirectX 9–11 installed: all files are there"),
    "v79.dx_no_net": ("DirectX не завантажився: сайт Microsoft недоступний. Перевірте інтернет і спробуйте ще раз.",
                      "DirectX did not download: Microsoft's site is unreachable. Check the internet and try again."),
    "v79.dx_sig": ("Пакет DirectX не має дійсного підпису Microsoft, тож OptimaX його не запустила.",
                   "The DirectX package has no valid Microsoft signature, so OptimaX did not run it."),
    "v79.dx_unpack": ("Пакет DirectX не розпакувався: перевірте вільне місце на диску C і антивірус.",
                      "The DirectX package did not unpack: check free space on drive C and the antivirus."),
    "v79.junk": ("Вибрати зайве", "Select junk"),
    "v79.junk_d": ("Edge (якщо є інший браузер), Copilot, віджети, Teams, новини, Clipchamp та інше, що Windows ставить "
                   "сама. Перед видаленням покажемо список.",
                   "Edge (if you have another browser), Copilot, Widgets, Teams, News, Clipchamp and other things "
                   "Windows installs by itself. You'll see the list before anything is removed."),
    "v79.edge_only": ("  ⚠ Edge не видалено: іншого браузера на ПК немає. Спершу встановіть його.",
                      "  ⚠ Edge was not removed: there is no other browser on this PC. Install one first."),
    "v79.edge_no_setup": ("  ⚠ Edge не видалено: не знайдено його інсталятор.",
                          "  ⚠ Edge was not removed: its installer was not found."),
    "v79.edge_done": ("  · Microsoft Edge видалено, WebView2 лишився", "  · Microsoft Edge removed, WebView2 kept"),
    "v79.edge_left": ("  ⚠ Windows не дала видалити Edge (код {rc})", "  ⚠ Windows did not let Edge go (code {rc})"),
    "v79.winkey_n": ("  · натискань Win заблоковано за гру: {n}", "  · Win key presses blocked while playing: {n}"),
    "v79.sm_more_d": ("Одну винну зміну знайдено, але й без неї FPS нижчий, ніж був, тож OptimaX сам повернув ваші "
                      "початкові значення.",
                      "One harmful change was found, but FPS is still lower without it, so OptimaX restored your "
                      "original values."),
    "v79.dx_left": ("DirectX не встановився (код {rc}), бракує: {files}. Причина від Windows — у журналі внизу.",
                    "DirectX did not install (code {rc}), missing: {files}. Windows' reason is in the log below."),
    # повний аудит 7.9 (23.12)
    "e.scheme_unread": ("  ⚠ Windows не відповіла, який план живлення активний, — його не змінюємо",
                        "  ⚠ Windows did not say which power plan is active — it is left alone"),
    "block.low_ram_ssd": ("Пам'яті до 12 ГБ — SysMain лишаємо: без неї Windows не стискає пам'ять.",
                          "Up to 12 GB of RAM — SysMain stays: without it Windows cannot compress memory."),
    "wn.790.pick": ("P106 і подібні карти: OptimaX визначає рушій гри й сама підбирає, на чому її запускати, — напряму, "
                    "через DXVK чи Mesa. Не спрацювало — пробує наступний режим.",
                    "P106 and similar cards: OptimaX detects the game's engine and picks what to run it on — direct, "
                    "DXVK or Mesa. If it doesn't work, it tries the next mode."),
    # ── звіт після гри й «Тихіший фон» за фактом ──
    "v79.bg_lift": ("  · гру запустив приглушений лаунчер — повернуто їй звичайний пріоритет",
                    "  · the game was started by a quieted launcher — its normal priority is back"),
    "v79r.toast_fps": ("{game}: {fps} FPS. Звіт — у розділі «Ігри»", "{game}: {fps} FPS. The report is in Games"),
    "v79r.toast": ("{game}: звіт після гри — у розділі «Ігри»", "{game}: the after-game report is in Games"),
    "v79r.group": ("Остання гра", "Last game"),
    "v79r.when": ("{when} · {dur}", "{when} · {dur}"),
    "v79r.fps": ("FPS", "FPS"),
    "v79r.low": ("1% LOW", "1% LOW"),
    "v79r.stut": ("ФРИЗІВ ЗА ХВ", "STUTTERS / MIN"),
    "v79r.usual": ("ЗАЗВИЧАЙ", "USUALLY"),
    "v79r.src_session": ("FPS — за всю записану оверлеєм гру.", "FPS covers the whole session the overlay recorded."),
    "v79r.src_sample": ("FPS — із хвилинних замірів посеред гри ({n}).",
                        "FPS comes from one-minute samples during the game ({n})."),
    "v79r.src_none": ("FPS не виміряно: гра була коротка, згорнута або вимкнено запис у «Бібліотеці».",
                      "FPS wasn't measured: the game was short or minimized, or recording is off in the Library."),
    "v79r.boost_off": ("Режим гри не вмикався.", "Game mode was not on."),
    "v79r.boost": ("Режим гри: {what}.", "Game mode: {what}."),
    "v79r.b_power": ("схема живлення", "power plan"),
    "v79r.b_services": ("зупинено служб — {n}", "services paused — {n}"),
    "v79r.b_bg": ("приглушено програм — {n}", "apps quieted — {n}"),
    "v79r.b_prio": ("високий пріоритет гри", "high priority for the game"),
    "v79r.b_dnd": ("без сповіщень", "no notifications"),
    "v79r.b_none": ("увімкнений, але міняти не було чого", "on, but there was nothing to change"),
    "v79r.fz": ("Комп'ютер зависав: {what}.", "The PC froze: {what}."),
    "v79r.bg_none": ("Помітного фону не було.", "No noticeable background load."),
    "v79r.bg_na": ("Фон не записувався.", "The background was not recorded."),
    "v79r.cpu": ("{cpu}% процесора", "{cpu}% CPU"),
    "v79r.suspect": ("піки збігалися з падіннями FPS", "its peaks matched FPS drops"),
    "v79r.m_low": ("Приглушується", "Quieted"),
    "v79r.m_keep": ("Не чіпаємо", "Left alone"),
    "v79r.m_never": ("Windows, захист, голос чи запис — не чіпаємо",
                     "Windows, protection, voice or recording — left alone"),
    "v79r.do_low": ("Приглушувати", "Quiet it"),
    "v79r.do_keep": ("Не чіпати", "Leave it"),
    "v79r.set_low": ("{app}: у цій грі матиме нижчий пріоритет", "{app} will get lower priority in this game"),
    "v79r.set_keep": ("{app}: у цій грі не чіпатимемо", "{app} will be left alone in this game"),
    "v79r.need_opt": ("Запам'ятали. Щоб це діяло, увімкніть «Тихіший фон» нижче",
                      "Saved. Turn on “Quieter background” below for it to work"),
    "wn.790.report": ("Після гри — звіт у розділі «Ігри»: FPS, фризи, хто вантажив процесор і що зробив режим гри. Там "
                      "же можна сказати, кого приглушувати наступного разу, а кого не чіпати.",
                      "After a game there's a report in Games: FPS, stutters, who loaded the CPU and what game mode "
                      "did. You can also pick which apps to quiet next time and which to leave alone."),
    "wn.790.merge": ("Менше повторів: однакові функції з різних вкладок зведено в одне місце, «Перевірку ПК перед "
                     "покупкою» прибрано. Що обмежує FPS і чому впав ПК — усе в «Діагностиці».",
                     "Fewer repeats: the same features from different tabs now live in one place, and the pre-purchase "
                     "PC check is gone. What limits FPS and why the PC crashed are all in Diagnostics."),
    # ── чи пустить античит гру (картка гри в «Бібліотеці») ──
    "v79a.ready": ("{name}: цей ПК готовий", "{name}: this PC is ready"),
    "v79a.blocked": ("{name} не пустить у гру: {what}", "{name} will block the game: {what}"),
    "v79a.maybe": ("{name} може не запуститися: {what}", "{name} may fail to start: {what}"),
    "v79a.is_off": ("немає або вимкнено {f}", "{f} is missing or off"),
    "v79a.is_on": ("увімкнено {f}", "{f} is on"),
    "v79a.fix": ("Що зробити", "How to fix"),
    "wn.790.acgame": ("«Бібліотека»: на картці гри видно, чи пустить вас античит — Vanguard, FACEIT, RICOCHET, Javelin, "
                      "EAC чи BattlEye — і що ввімкнути, якщо ні.",
                      "Library: a game's card shows whether its anti-cheat — Vanguard, FACEIT, RICOCHET, Javelin, EAC "
                      "or BattlEye — will let you in, and what to turn on if not."),
    # ── миші й клавіатури: марка, тип, Rapoo і Hator ──
    "v79m.chip": ("Марка невідома · чип {chip}", "Unknown brand · {chip} chip"),
    "v79m.bt": ("Bluetooth", "Bluetooth"),
    "v79m.via_bt": ("Bluetooth HID", "Bluetooth HID"),
    "v79m.unsure": ("Миша чи клавіатура?", "Mouse or keyboard?"),
    "v79m.twin": ("Під'єднано кілька пристроїв з однаковим кодом USB. Щоб змінити DPI чи частоту, лишіть один:"
                  " інакше зміна могла б піти не в ту мишу.",
                  "Several devices with the same USB id are connected. Leave one plugged in to change DPI or rate, so "
                  "the change can't go to the wrong mouse."),
    "v79m.asleep": ("Миша спить або працює через інше під'єднання. Порухайте нею й натисніть «Оновити».",
                    "The mouse is asleep or using another connection. Move it and press Refresh."),
    "v79m.read_ok": ("Значення прочитано з самої миші. Змінювати їх OptimaX поки не вміє — лише в програмі виробника.",
                     "Read from the mouse itself. OptimaX can't change them yet — use the maker's app."),
    "v79m.read_part": ("Протокол миші відомий, а таблиця DPI її прошивки — ще ні, тож DPI не вигадуємо. Допоможіть "
                       "додати: "
                       "«Неправильно визначило?» → «Надіслати автору».",
                       "The mouse's protocol is known, but its firmware's DPI table isn't, so no DPI is made up. "
                       "Help add it: “Detected wrong?” → “Send to the author”."),
    # 7.10: «Чому був фриз» (stutters.py) і затримка «клік → екран» (fpstest.py)
    "stut.t": ("Чому були фризи", "Why it stuttered"),
    "stut.na": ("Невідомо: для цього під час гри має працювати FPS-оверлей.",
                "Unknown: the FPS overlay has to be on during the game for this."),
    "stut.none": ("Фризів не було.", "No stutters."),
    "stut.sum": ("Фризів: {n}. Тієї самої секунди: {what}.", "Stutters: {n}. In the same second: {what}."),
    "stut.one": ("{at} · {ms} мс · {what}", "{at} · {ms} ms · {what}"),
    "stut.c.ram": ("бракувало оперативної пам'яті", "out of RAM"),
    "stut.c.disk": ("диск не встигав", "the disk was too slow"),
    "stut.c.vram": ("відеопам'ять заповнена", "video memory was full"),
    "stut.c.heat": ("перегрів", "overheating"),
    "stut.c.cpu": ("процесор зайнятий повністю", "the CPU was fully busy"),
    "stut.c.shader": ("початок гри, схоже на компіляцію шейдерів", "game start, likely shader compilation"),
    "stut.c.unknown": ("нічого незвичайного не видно", "nothing unusual seen"),
    "stut.do.ram": ("Що зробити: закрийте браузер перед грою або зменште якість текстур.",
                    "What to do: close the browser before playing or lower texture quality."),
    "stut.do.disk": ("Що зробити: перенесіть гру на SSD, а завантаження й оновлення поставте на паузу.",
                     "What to do: move the game to an SSD and pause downloads and updates."),
    "stut.do.vram": ("Що зробити: зменште якість текстур на один рівень.",
                     "What to do: lower texture quality by one step."),
    "stut.do.heat": ("Що зробити: почистіть ПК від пилу й перевірте вентилятори; «Датчики» покажуть температуру.",
                     "What to do: clean out the dust and check the fans; Sensors shows the temperature."),
    "stut.do.cpu": ("Що зробити: увімкніть «Тихіший фон» або обмежте FPS трохи нижче середнього.",
                    "What to do: turn on quieter background apps or cap FPS slightly below your average."),
    "stut.do.shader": ("Що зробити: нічого. Зазвичай минає після першої гри, доки не оновиться драйвер чи сама гра.",
                       "What to do: nothing. It usually goes away after the first run, until a driver or game update."),
    "stut.do.unknown": ("Причина не в пам'яті, диску чи перегріві. Часто так поводиться сама гра або її сервер.",
                        "It isn't memory, disk or heat. Often it's the game itself or its server."),
    "fps.click": ("Клік → екран, мс", "Click → screen, ms"),
    "fps.click_d": ("{d} мс", "{d} ms"),
    "mouse.low": ("{name}: лишилося {n} % заряду", "{name}: {n}% battery left"),
    "mouse.low_after": ("{name}: лишилося {n} % заряду. Саме час поставити на зарядку.",
                        "{name}: {n}% battery left. A good moment to charge it."),
    "v79m.wrong": ("Неправильно визначило?", "Detected wrong?"),
    "v79m.fix_d": ("Виберіть пристрій і вкажіть, що це насправді. OptimaX запам'ятає для цього коду USB.",
                   "Pick the device and say what it really is. OptimaX remembers it for this USB id."),
    "v79m.k_mouse": ("Миша", "Mouse"),
    "v79m.k_keyboard": ("Клавіатура", "Keyboard"),
    "v79m.k_both": ("Миша + клавіатура", "Mouse + keyboard"),
    "v79m.brand": ("Марка, наприклад Hator", "Brand, e.g. Hator"),
    "v79m.model": ("Модель", "Model"),
    "v79m.share": ("Надіслати автору анонімно, щоб розпізнавалося в усіх",
                   "Send to the author anonymously so it works for everyone"),
    "v79m.auto": ("Визначати автоматично", "Detect automatically"),
    "v79m.save": ("Зберегти", "Save"),
    "wn.790.mice": ("«Миша»: правильна марка й тип (Hator більше не «SinoWealth»), Bluetooth — одним пристроєм. DPI й "
                    "частота Rapoo VT9 Pro і VT2; частота й батарея Hator Pulsar — пробно. Помилилось — виправте самі.",
                    "Mouse: correct brand and type (Hator is no longer “SinoWealth”), Bluetooth as one device. DPI "
                    "and rate for Rapoo VT9 Pro and VT2; rate and battery for Hator Pulsar are experimental. Wrong? "
                    "Fix it."),
    "wn.790.audit": ("Повний аудит: «Розумна оптимізація» не лишає мінуса, відкат повертає початкове в будь-якому "
                     "порядку, на ноутбуці OptimaX працює й від батареї, у «Бібліотеці» є Xbox і Game Pass.",
                     "Full audit: smart optimization never keeps a loss, rollback returns the original in any order, "
                     "OptimaX also runs on battery, and the Library shows Xbox and Game Pass games."),
}
