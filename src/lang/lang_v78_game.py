"""OptimaX 7.8 — рядки інтерфейсу (game). Кожен ключ: (українська, English)."""

STRINGS = {
    # ── Windows Update на час гри (wuhold.py) ──
    "v78g.opt_wu": ("Windows Update не заважає", "Windows Update stays away"),
    "v78g.opt_wu_d": ("Служби оновлень, які зупинив режим гри, а Windows запустила знову, зупиняються ще раз (до 3 "
                      "разів), а «Період активності» на час гри покриває найближчі 10 годин — Windows не планує "
                      "перезавантаження для оновлень (крім обов'язкових за крайнім терміном). Після гри — як було.",
                      "Update services that Game mode stopped and Windows restarted are stopped again (up to 3 times), "
                      "and Active hours cover the next 10 hours while you play — Windows doesn't schedule a restart "
                      "for updates (except deadline-enforced ones). Everything goes back after the game."),
    "v78g.wu_hours_t": ("Windows Update: період активності на час гри", "Windows Update: active hours while playing"),
    "v78g.wu_hours_on": ("  · Windows Update: період активності {start}:00–{end}:00 — без перезавантаження для "
                         "оновлень", "  · Windows Update: active hours {start}:00–{end}:00 — no restart for updates"),
    "v78g.wu_hours_fail": ("  ✗ Windows Update: період активності змінити не вдалося",
                           "  ✗ Windows Update: could not change active hours"),
    "v78g.wu_covered": ("  · Windows Update: період активності вже покриває найближчі години — не змінюємо",
                        "  · Windows Update: active hours already cover the next hours — left as is"),
    "v78g.wu_policy": ("  · Windows Update: період активності задає групова політика — не змінюємо",
                       "  · Windows Update: active hours are set by Group Policy — left as is"),
    "v78g.wu_noreboot": ("  · Windows Update: групова політика й так не перезавантажує ПК, поки ви в системі — "
                         "період активності не змінюємо",
                         "  · Windows Update: Group Policy already blocks restarts while you are signed in — active "
                         "hours left as is"),
    "v78g.wu_hours_back": ("  · Windows Update: період активності — як до гри",
                           "  · Windows Update: active hours are back as before the game"),
    "v78g.wu_hours_changed": ("  · Windows Update: період активності за час гри змінили — лишаємо нове значення",
                              "  · Windows Update: active hours were changed during the game — keeping the new value"),
    "v78g.wu_hours_undo_fail": ("  ✗ Windows Update: період активності повернути не вдалося — він лишився в "
                                "«Резервних копіях» і OptimaX-Rescue.cmd",
                                "  ✗ Windows Update: could not restore active hours — the entry stays in Backups and "
                                "OptimaX-Rescue.cmd"),
    "v78g.wu_restop": ("  · Windows знову запустила {svc} посеред гри — зупинено ({n} з {max})",
                       "  · Windows started {svc} again mid-game — stopped ({n} of {max})"),
    "v78g.wu_restop_fail": ("  ✗ {svc} знову працює, зупинити не вдалося",
                            "  ✗ {svc} is running again and could not be stopped"),
    "v78g.wu_give_up": ("  · {svc} уже {max} рази запускався знову — більше не зупиняємо до кінця гри",
                        "  · {svc} was restarted {max} times — no longer stopping it until the game ends"),

    # ── частота екранів (display.py) ──
    "v78g.hz_screen": ("Екран {n} · {w}×{h}", "Display {n} · {w}×{h}"),
    "v78g.hz_primary": ("основний", "main"),
    "v78g.hz_low": ("{name}: {cur} Гц, хоча може {max} Гц. Підняти — «Інструменти» → «Монітор».",
                    "{name}: {cur} Hz, though it can do {max} Hz. Raise it in Tools → Display."),
    "v78g.hz_card": ("Частота екранів", "Display refresh rate"),
    "v78g.hz_card_d": ("Екран на нижчій частоті, ніж може при поточній роздільності, — найчастіша причина «FPS "
                       "високий, а картинка не плавна».",
                       "A display running below the refresh rate it supports at the current resolution is the most "
                       "common reason for «high FPS, but not smooth»."),
    "v78g.hz_none": ("Екранів не знайдено.", "No displays found."),
    "v78g.hz_row_ok": ("{cur} Гц — максимум при цій роздільності.", "{cur} Hz — the maximum at this resolution."),
    "v78g.hz_row_low": ("Зараз {cur} Гц, а може {max} Гц.", "Now {cur} Hz, but it can do {max} Hz."),
    "v78g.hz_raise": ("Підняти частоту", "Raise refresh rate"),
    "v78g.hz_try": ("  · частота екрана: {old} → {new} Гц (пробно, без запису в Windows)",
                    "  · refresh rate: {old} → {new} Hz (trial, not saved in Windows)"),
    "v78g.hz_try_fail": ("Підняти частоту не вдалося — подробиці в журналі.",
                         "Could not raise the refresh rate — see the log."),
    "v78g.hz_fail": ("  ✗ {hz} Гц: драйвер відмовив (код {rc})", "  ✗ {hz} Hz: the driver refused (code {rc})"),
    "v78g.hz_mark_fail": ("  ✗ не вдалося записати позначку для повернення ({err}) — частоту не змінено",
                          "  ✗ could not write the restore marker ({err}) — refresh rate not changed"),
    "v78g.hz_keep_t": ("Залишити {hz} Гц?", "Keep {hz} Hz?"),
    "v78g.hz_keep_d": ("Якщо картинка нормальна — «Залишити». Якщо екран погас чи мерехтить, нічого не натискайте: "
                       "через 15 с повернеться {old} Гц.",
                       "If the picture looks fine, choose Keep. If the screen went black or flickers, press nothing: "
                       "{old} Hz comes back in 15 s."),
    "v78g.hz_keep_yes": ("Залишити", "Keep"),
    "v78g.hz_keep_no": ("Повернути ({s})", "Revert ({s})"),
    "v78g.hz_kept": ("  ✓ частота {hz} Гц збережена в Windows", "  ✓ {hz} Hz saved in Windows"),
    "v78g.hz_t": ("Екран {n}: {hz} Гц", "Display {n}: {hz} Hz"),
    "v78g.hz_kept_toast": ("Екран тепер {hz} Гц. Відкат — у «Резервних копіях».",
                           "The display now runs at {hz} Hz. Roll back in Backups."),
    "v78g.hz_back_toast": ("Повернуто {hz} Гц.", "Back to {hz} Hz."),
    "v78g.hz_back_fail_toast": ("Повернути {hz} Гц не вдалося — після перезавантаження Windows поверне її сама.",
                                "Could not go back to {hz} Hz — Windows will restore it after a restart."),
    "v78g.hz_back": ("  · частота екрана — знову {hz} Гц", "  · refresh rate is back to {hz} Hz"),
    "v78g.hz_back_fail": ("  ✗ повернути {hz} Гц не вдалося (код {rc}); після перезавантаження Windows поверне її сама",
                          "  ✗ could not go back to {hz} Hz (code {rc}); Windows restores it after a restart"),
    "v78g.hz_game_on": ("  · частота екрана на час гри: {old} → {new} Гц", "  · refresh rate while playing: {old} → "
                        "{new} Hz"),
    "v78g.hz_game_same": ("  · частота екрана вже максимальна", "  · refresh rate is already at maximum"),
    "v78g.hz_game_battery": ("  · від батареї чи в «Еко» частоту екрана не піднімаємо",
                             "  · on battery or in Eco the refresh rate is not raised"),
    "v78g.hz_game_changed": ("  · частоту екрана за час гри змінили ({hz} Гц) — лишаємо",
                             "  · the refresh rate was changed during the game ({hz} Hz) — left as is"),

    # ── сценарії гри в профілі (gamescene.py) ──
    "v78g.sc_solo": ("Лише основний екран", "Main display only"),
    "v78g.sc_solo_d": ("Інші екрани вимикаються, поки працює гра, і вмикаються після неї (і після перезавантаження "
                       "Windows поверне розташування сама). Вимикаються лише НЕ-основні екрани — на ноутбуці з грою "
                       "на зовнішньому моніторі вимкнеться вбудований.",
                       "Other displays turn off while the game runs and come back after it (Windows also restores "
                       "the layout after a restart). Only non-main displays are turned off — on a laptop playing on "
                       "an external monitor the built-in one turns off."),
    "v78g.sc_awake": ("Не гасити екран", "Keep the display on"),
    "v78g.sc_awake_d": ("Екран не згасне й ПК не засне, поки працює гра (зручно для ігор із геймпадом і катсцен).",
                        "The display won't turn off and the PC won't sleep while the game runs (handy for gamepad "
                        "games and cutscenes)."),
    "v78g.sc_hz": ("Підняти частоту на час гри", "Raise refresh rate while playing"),
    "v78g.sc_hz_d": ("Основний екран — на максимальну частоту при поточній роздільності, після гри — як було. Від "
                     "батареї й у режимі «Еко» не діє.",
                     "The main display runs at its maximum refresh rate for the current resolution, then goes back. "
                     "Not on battery or in Eco."),
    "v78g.sum_solo": ("лише основний екран", "main display only"),
    "v78g.sc_frameless": ("Вікно без рамки на весь екран", "Borderless fullscreen window"),
    "v78g.sc_frameless_d": (
        "Поставте в самій грі віконний режим — OptimaX прибере рамку й розтягне вікно на весь екран. На майнінговій "
        "карті так зникає ліміт 60 FPS, Alt+Tab миттєвий. Гра малює в повній роздільності екрана. З суворим античитом "
        "не діє.",
        "Set the game itself to windowed mode: OptimaX removes the frame and stretches the window over the screen. On a "
        "mining card this lifts the 60 FPS cap, and Alt+Tab is instant. The game renders at full screen resolution. "
        "Doesn't apply with a strict anti-cheat."),
    "v78g.sum_frameless": ("вікно без рамки", "borderless window"),
    "v78g.frameless_on": ("  · {game}: вікно без рамки на весь екран",
                          "  · {game}: borderless window over the whole screen"),
    "v78g.sum_awake": ("екран не гасне", "display stays on"),
    "v78g.sum_hz": ("максимальна частота", "max refresh rate"),
    "v78g.solo_on": ("  · лише основний екран на час гри", "  · main display only while playing"),
    "v78g.solo_none": ("  · екран один — вимикати нічого", "  · only one display — nothing to turn off"),
    "v78g.solo_fail": ("  ✗ інші екрани вимкнути не вдалося ({rc})", "  ✗ could not turn other displays off ({rc})"),
    "v78g.solo_back": ("  · екрани — як до гри", "  · displays are back as before the game"),
    "v78g.solo_back_fail": ("  ✗ повернути екрани не вдалося ({rc}) — Win+P → «Розширити» або перезавантаження",
                            "  ✗ could not restore displays ({rc}) — Win+P → Extend, or restart"),
    "v78g.awake_on": ("  · екран не гасне, поки йде гра", "  · display stays on while playing"),
    "v78g.awake_fail": ("  ✗ Windows не дала тримати екран увімкненим", "  ✗ Windows refused to keep the display on"),
    "v78g.awake_off": ("  · екран знову гасне за налаштуваннями Windows",
                       "  · the display turns off per Windows settings again"),
    "v78g.scene_state_fail": ("  ✗ не вдалося записати, що повертати після гри ({err})",
                              "  ✗ could not record what to restore after the game ({err})"),

    # ── FSO і оверлей ──
    "v78g.ov_fso": ("Оверлей може бути не видно: вимкнено оптимізацію повноекранного режиму (FSO). Повернути її — "
                    "«Резервні копії» → «Вимкнути Fullscreen Optimizations для всіх ігор» → «Відкотити».",
                    "The overlay may be hidden: fullscreen optimizations (FSO) are turned off. To bring them back: "
                    "Backups → «Disable fullscreen optimizations for all games» → Roll back."),
    "v78g.ov_fso_game": ("{game}: оверлей не видно — вимкнено оптимізацію повноекранного режиму. Відкотити — у "
                         "«Резервних копіях».",
                         "{game}: the overlay is hidden — fullscreen optimizations are off. Roll back in Backups."),
    "wn.780.fg": ("FPS з генерацією кадрів (DLSS FG, FSR FG, AFMF): OptimaX показує FPS на екрані й FPS самої гри "
                  "окремо, а заміри з генерацією й без неї не порівнює між собою.",
                  "FPS with frame generation (DLSS FG, FSR FG, AFMF): OptimaX shows on-screen FPS and the game's own "
                  "FPS separately and never compares runs with and without generation."),
    "wn.780.stutter": ("Чесні фризи: при високому FPS короткі кадри більше не рахуються фризами, а перехід на інший "
                       "FPS (меню, важка сцена) — це не фриз.",
                       "Honest stutters: at high FPS short frames no longer count as stutters, and a switch to "
                       "another FPS level (menu, heavy scene) isn't a stutter."),
    "wn.780.ac": ("Античит гри видно в бібліотеці ще до запуску (за файлами гри; служби — під час запуску). Із "
                  "суворим античитом (Vanguard, ACE, Ricochet…) OptimaX не чіпає процес гри — лише систему.",
                  "Each game's anti-cheat is shown in the library before launch (by the game's files; services at "
                  "launch). With a strict anti-cheat (Vanguard, ACE, Ricochet…) OptimaX doesn't touch the game "
                  "process — only the system."),
    "wn.780.ping": ("Сервер гри й пінг до нього: в оверлеї та на сторінці «Мережа», навіть до запуску гри.",
                    "Game server and ping to it: in the overlay and on the Network page, even before launch."),
    "wn.780.wu": ("Режим гри: служби Windows Update, які знову прокинулись посеред гри, зупиняються ще раз, а "
                  "перезавантаження для оновлень не плануються на час гри (вмикається в «Режимі гри», з поверненням).",
                  "Game mode: Windows Update services that wake up mid-game are stopped again, and update restarts "
                  "aren't scheduled while you play (turn on in Game mode, restored after)."),
    "wn.780.screen": ("Екран: попередження, коли монітор працює на нижчій частоті, підняття частоти з автоповерненням "
                      "за 15 с і сценарії гри — лише основний екран, не гасити екран.",
                      "Screen: a warning when the monitor runs below its max refresh rate, raising it with an "
                      "automatic revert in 15 s, and game scenarios — main screen only, keep the screen on."),
    "wn.780.presets": ("Налаштування графіки для будь-якої гри на Unreal Engine і для Deadlock: «Більше FPS», "
                       "«Баланс» або «Якість» для кожної гри.",
                       "Graphics settings for any Unreal Engine game and for Deadlock: More FPS, Balance or Quality "
                       "per game."),
    "wn.780.fso": ("Вимкнення оптимізації повноекранного режиму більше не входить в автоматичні плани: приросту не "
                   "доведено, а оверлей поверх такої гри не видно.",
                   "Disabling fullscreen optimizations is no longer part of automatic plans: no proven gain, and the "
                   "overlay isn't visible over such a game."),
    # повний аудит 7.9
    "v78.stm_auto_off": ("Автозапуск Steam вимкнено не OptimaX — увімкніть його в налаштуваннях Steam або на сторінці "
                         "«Автозапуск».",
                         "Steam autostart was turned off outside OptimaX — turn it on in Steam's settings or on the "
                         "Startup page."),
}
