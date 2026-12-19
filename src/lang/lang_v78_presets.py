"""OptimaX 7.8 — рядки інтерфейсу (presets). Кожен ключ: (українська, English)."""

STRINGS = {
    # ── пресети ігор: упор на гру, ліміт FPS, Unreal Engine, Deadlock (gamepresets) ──
    "v78p.g.deadlock": ("Deadlock", "Deadlock"),
    "v78p.ue": ("Unreal Engine", "Unreal Engine"),
    "v78p.card_d": ("Налаштування у файлі самої гри — для будь-якого ПК: Warzone / CoD, CS2, Fortnite, Apex, PUBG, "
                    "VALORANT, GTA V, Battlefield 2042 / 6, Rainbow Six Siege, Rust, Deadlock, Minecraft Java і ігри "
                    "з бібліотеки на Unreal Engine 4/5. Режим вибирається для кожної гри (і на її картці в "
                    "Бібліотеці). Гра має бути закрита; відкат — «Повернути» (лише змінені параметри).",
                    "Settings in the game's own file — for any PC: Warzone / CoD, CS2, Fortnite, Apex, PUBG, VALORANT, "
                    "GTA V, Battlefield 2042 / 6, Rainbow Six Siege, Rust, Deadlock, Minecraft Java and Unreal Engine "
                    "4/5 games from the library. Pick the mode per game (also on its card in the Library). Close the "
                    "game first; undo with Restore (changed settings only)."),
    "v78p.none": ("Ігор із пресетом не знайдено — або їх ще не запускали: файл налаштувань з'являється після першого "
                  "запуску гри.",
                  "No games with a preset found — or they haven't been run yet: the settings file appears after the "
                  "first launch."),
    "v78p.m.fps": ("Більше FPS", "More FPS"),
    "v78p.m.balance": ("Баланс", "Balance"),
    "v78p.m.comp": ("Змагальний", "Competitive"),
    "v78p.m.quality": ("Якість", "Quality"),
    "v78p.explain": ("«Більше FPS» — усе важке на мінімум. «Баланс» — лише найдорожче з найменшою втратою вигляду: "
                     "тіні, ефекти й постобробка, освітлення й відображення — до середніх або вимкнено, залежно від "
                     "гри; нижчі значення лишаються. «Змагальний» — для будь-якого ПК: без вертикальної синхронізації "
                     "й постефектів (розмиття, глибина різкості, зерно, лінзові ефекти, bloom, віньєтка, хитання "
                     "камери) там, де вони є у файлі гри, а NVIDIA Reflex вмикається в CS2, Call of Duty і "
                     "Battlefield; тіні, текстури й дальність — як були. "
                     "«Якість» — OptimaX нічого не змінює. Скільки FPS дасть упор саме у вашій грі, "
                     "OptimaX наперед не знає — замірів немає: порівняйте FPS до й після (Бібліотека їх записує).",
                     "More FPS — everything heavy at minimum. Balance — only the costliest settings that are least "
                     "visible: shadows, effects and post-processing, lighting and reflections — down to medium or "
                     "off, depending on the game; lower values stay. Competitive — for any PC: no VSync and no "
                     "post-effects (motion blur, depth of field, film grain, lens effects, bloom, vignette, view "
                     "bobbing) where the game's file has them, and NVIDIA Reflex on in CS2, Call of Duty and "
                     "Battlefield; shadows, textures and view distance stay. Quality — OptimaX changes nothing. "
                     "OptimaX doesn't know in advance how "
                     "much FPS a focus gives in your game — there are no measurements: compare FPS before and after "
                     "(the Library records it)."),
    "v78p.tex_low": ("Відеопам'яті {mb} МБ — менше 4 ГБ, тож «Баланс» знизить і текстури до середніх (поріг — "
                     "орієнтир, а не замір).",
                     "Video memory is {mb} MB — under 4 GB, so Balance also lowers textures to medium (the threshold "
                     "is a rule of thumb, not a measurement)."),
    "v78p.tex_ok": ("Відеопам'яті вистачає ({mb} МБ) — «Баланс» не чіпає текстур і дальності.",
                    "There's enough video memory ({mb} MB) — Balance leaves textures and view distance alone."),
    "v78p.tex_unk": ("Обсяг відеопам'яті невідомий — «Баланс» не чіпає текстур і дальності.",
                     "Video memory size is unknown — Balance leaves textures and view distance alone."),
    "v78p.state_done": ("уже так", "already set"),
    "v78p.state_quality": ("OptimaX нічого не змінює", "OptimaX changes nothing"),
    "v78p.locked": ("Щоб змінити упор чи ліміт FPS, спершу натисніть «Повернути».",
                    "To change the focus or the FPS limit, press Restore first."),
    "v78p.cap": ("Ліміт FPS: {fps}", "FPS limit: {fps}"),
    "v78p.cap_off": ("Ліміт FPS", "FPS limit"),
    "v78p.cap_d": ("На 3 нижче за {hz} Гц монітора ({fps}). З G-SYNC / FreeSync гра лишається в межах змінної "
                   "частоти — менша затримка без розривів. Без них FPS не зросте: лише рівніший час кадру.",
                   "3 below the monitor's {hz} Hz ({fps}). With G-SYNC / FreeSync the game stays inside the variable "
                   "refresh range — lower latency without tearing. Without them FPS won't rise: only steadier frame "
                   "times."),
    "v78p.cap_nohz": ("Частота монітора невідома — ліміт FPS недоступний.",
                      "The monitor's refresh rate is unknown — the FPS limit isn't available."),
    "v78p.title": ("{game}: налаштування гри — {mode}", "{game}: game settings — {mode}"),
    "v78p.ask.fps": ("Тіні, деталі, згладжування й ефекти — на мінімум у файлі налаштувань гри.",
                     "Shadows, detail, anti-aliasing and effects set to minimum in the game's settings file."),
    "v78p.ask.balance": ("Лише тіні, ефекти, постобробка, освітлення й відображення — до середніх або вимкнено, "
                         "залежно від гри (нижчі значення лишаються); текстури — лише коли відеопам'яті мало.",
                         "Only shadows, effects, post-processing, lighting and reflections — down to medium or off, "
                         "depending on the game (lower values stay); textures only when video memory is low."),
    "v78p.ask.comp": ("Менша затримка й чистіша картинка: вертикальна синхронізація й постефекти (розмиття в русі, "
                      "глибина різкості, зерно, лінзові ефекти, bloom, віньєтка, хитання камери) — вимкнено там, де "
                      "вони є у файлі гри; NVIDIA Reflex — увімкнено в CS2, Call of Duty і Battlefield. Тіні, текстури "
                      "й дальність не змінюються.",
                      "Lower latency and a cleaner picture: VSync and post-effects (motion blur, depth of field, film "
                      "grain, lens effects, bloom, vignette, view bobbing) off where the game's file has them; NVIDIA "
                      "Reflex on in CS2, Call of Duty and Battlefield. Shadows, textures and view distance stay."),
    "v78p.ask.quality": ("Якість графіки не змінюється.", "Graphics quality stays as it is."),
    "wn.780.modes": ("Ігрові режими для будь-якого ПК: новий «Змагальний» (без vsync, розмиття, зерна й глибини "
                     "різкості, Reflex у CS2, CoD і Battlefield — тіні й текстури лишаються) і ще 7 ігор — Apex, PUBG, "
                     "VALORANT, GTA V, "
                     "Battlefield 2042 / 6, Rainbow Six Siege, Rust. Режим вибирається просто на картці гри в "
                     "Бібліотеці, з відкатом.",
                     "Game modes for any PC: a new Competitive mode (no VSync, blur, grain or depth of field, Reflex "
                     "on in CS2, CoD and Battlefield — shadows and textures stay) and 7 more games — Apex, PUBG, "
                     "VALORANT, GTA V, "
                     "Battlefield 2042 / 6, Rainbow Six Siege, Rust. Pick the mode right on the game's card in the "
                     "Library, with rollback."),
    # ── 7.8: нові ігри й вибір режиму на картці гри (Бібліотека) ──
    "v78m.g.apex": ("Apex Legends", "Apex Legends"),
    "v78m.g.pubg": ("PUBG: Battlegrounds", "PUBG: Battlegrounds"),
    "v78m.g.valorant": ("VALORANT", "VALORANT"),
    "v78m.g.gta5": ("GTA V / GTA V Enhanced", "GTA V / GTA V Enhanced"),
    "v78m.g.battlefield": ("Battlefield 2042 / 6", "Battlefield 2042 / 6"),
    "v78m.g.r6": ("Rainbow Six Siege", "Rainbow Six Siege"),
    "v78m.g.rust": ("Rust", "Rust"),
    "v78m.card": ("Режим гри", "Game mode"),
    "v78m.n": ("Зміниться параметрів у файлі гри: {n}.", "Settings to change in the game's file: {n}."),
    "v78m.done": ("У файлі гри вже так — змінювати нічого.", "The game's file already matches — nothing to change."),
    "v78m.applied": ("Діє режим OptimaX. Щоб вибрати інший — спершу «Повернути».",
                     "An OptimaX mode is active. To pick another one, press Restore first."),
    "v78m.nofile": ("Файлу налаштувань ще немає — запустіть гру хоч раз і закрийте її.",
                    "No settings file yet — start the game once and close it."),
    "v78m.none": ("Для цієї гри режимів немає: OptimaX не знає її файлу налаштувань.",
                  "No modes for this game: OptimaX doesn't know its settings file."),
    "v78m.running": ("Гра запущена — закрийте її: на виході вона записала б свої налаштування поверх.",
                     "The game is running — close it: on exit it would write its own settings over the change."),
    "v78p.ask_cap": ("Ліміт FPS: {fps}.", "FPS limit: {fps}."),
    "v78p.ask_tail": ("Гра має бути закрита; відкат — «Повернути» (лише змінені параметри).",
                      "Close the game first; undo with Restore (changed settings only)."),
    "v78p.nothing": ("  · змінювати нічого — {path}", "  · nothing to change — {path}"),
    "v78p.readonly": ("  ⚠ Файл лише для читання (його так заблокували, щоб гра не міняла налаштувань) — не змінюємо: "
                      "{path}",
                      "  ⚠ The file is read-only (locked so the game won't change its settings) — left as is: {path}"),
    "v78p.noexe": ("Не вдалося визначити exe гри, тож не перевірити, чи вона запущена (запущена гра перезапише файл, "
                   "коли закриється) — налаштування не змінено.",
                   "Couldn't identify the game's exe, so there's no way to check whether it's running (a running game "
                   "overwrites the file when it closes) — settings left unchanged."),
}
