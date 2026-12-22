"""OptimaX 7.9 — рядки інтерфейсу: відповіді на відгуки користувачів (головна, план змін, режим гри, стрім,
насиченість кольорів NVIDIA) і UnhobbleX у «Бібліотеці». Кожен ключ: (українська, English)."""

STRINGS = {
    # ── головна: «Ще змін: N» ──
    "v79.left_tip": ("Показати, які саме зміни ще не застосовано", "Show which changes are not applied yet"),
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
    "v79.tile_power_battery": ("Від батареї не вмикається", "Not used on battery"),
    "v79.tile_timer_held": ("Уже діє через оптимізацію", "Already on via optimization"),
    "v79.tile_timer_useless": ("Не діє на ігри: чому — вище", "No effect on games: see above"),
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
    "wn.790.plan": ("План майстра й профілі «Експерта» позначають уже застосоване й не вибирають його вдруге.",
                    "The wizard plan and Expert profiles mark what is already applied and don't select it again."),
    "wn.790.ryzen": ("Режим гри на AMD Ryzen і на ноутбуці від батареї більше не вмикає «Максимальну продуктивність».",
                     "Game mode no longer turns on Ultimate Performance on AMD Ryzen or on a laptop on battery."),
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
    "wn.790.cpu": ("«Оновити аналіз» більше не запускає PowerShell щоразу — без стрибка навантаження процесора.",
                   "Refresh analysis no longer starts PowerShell every time, so there is no CPU spike."),
}
