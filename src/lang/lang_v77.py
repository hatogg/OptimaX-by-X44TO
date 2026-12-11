"""OptimaX — переклади 7.7: ноутбук (гра на вбудованій графіці, «Режим живлення» Windows, гра від батареї)."""

STRINGS = {
    # ── перевірка збірки: ноутбук ──
    "bc.laptop_power.warn.t": ("«Режим живлення» Windows — не «Найкраща продуктивність»",
                               "Windows power mode isn't Best performance"),
    "bc.laptop_power.warn.d": ("Навіть від розетки ноутбук тримає нижчі ліміти процесора — у грі це мінус 10–30% "
                               "FPS. OptimaX перемкне повзунок (з відкатом).",
                               "Even on the charger the laptop keeps lower CPU limits — that's 10–30% less FPS in "
                               "games. OptimaX will switch the slider (with undo)."),
    "bc.laptop_power.info.t": ("Ноутбук працює від батареї", "The laptop is running on battery"),
    "bc.laptop_power.info.d": ("Від батареї процесор і відеокарта обмежені — FPS буває вдвічі нижчим. Грайте від "
                               "зарядки й перевірте ще раз.",
                               "On battery the CPU and GPU are limited — FPS can be half as high. Play on the "
                               "charger and check again."),
    "bc.laptop_power.ok.t": ("Режим живлення: «Найкраща продуктивність»", "Power mode: Best performance"),
    "bc.laptop_power.ok.d": ("Від розетки ноутбук працює без зайвих лімітів.",
                             "On the charger the laptop runs without extra limits."),
    "bc.laptop_gpu.warn.t": ("Ігри без дискретної відеокарти: {games}",
                             "Games without the discrete GPU: {games}"),
    "bc.laptop_gpu.warn.d": ("Windows не закріпила за ними {gpu} — гру може малювати вбудована графіка, у рази "
                             "повільніше. OptimaX виставить «Висока продуктивність» у профілях цих ігор (з відкатом).",
                             "Windows hasn't assigned {gpu} to them — the integrated graphics may render the game, "
                             "several times slower. OptimaX will set High performance in these games' profiles "
                             "(with undo)."),
    "hint.laptop_ac.t": ("Гра від зарядки", "Play on the charger"),
    "hint.laptop_ac.d": ("1. Підключіть рідну зарядку: слабка USB-C зарядка теж обмежує ноутбук.\n2. Перевірте "
                         "ще раз — OptimaX покаже, чи стоїть «Найкраща продуктивність».\n3. Утиліта виробника "
                         "(режими «Тихий / Збалансований / Турбо») теж задає ліміти — для гри виберіть найвищий.",
                         "1. Plug in the original charger: a weak USB-C charger also limits the laptop.\n2. Check "
                         "again — OptimaX will show whether Best performance is on.\n3. The vendor utility "
                         "(Silent / Balanced / Turbo modes) also sets limits — pick the highest for games."),
    "act.igpu_games.t": ("Ігри — на дискретну відеокарту", "Games on the discrete GPU"),
    "act.igpu_games.d": ("«Висока продуктивність» у налаштуваннях «Графіка» Windows для ігор бібліотеки.",
                         "High performance in Windows Graphics settings for library games."),
    "e.igpu_none": ("  · усі ігри бібліотеки вже на дискретній відеокарті",
                    "  · all library games already use the discrete GPU"),
    # ── «Режим живлення» ──
    "e.pmode_ok": ("  ✓ Режим живлення: «Найкраща продуктивність»", "  ✓ Power mode: Best performance"),
    "e.pmode_battery": ("  ⚠ Ноутбук від батареї — режим живлення змінюємо лише від зарядки",
                        "  ⚠ The laptop is on battery — the power mode is changed only on the charger"),
    "e.pmode_scheme": ("  · активна схема не «Збалансована» — повзунок «Режим живлення» на неї не діє",
                       "  · the active plan isn't Balanced — the power mode slider doesn't apply to it"),
    "e.pmode_na": ("  ⚠ Не вдалося прочитати режим живлення Windows", "  ⚠ Couldn't read the Windows power mode"),
    "e.pmode_fail": ("  ⚠ Windows не змінила режим живлення (код {rc})",
                     "  ⚠ Windows didn't change the power mode (code {rc})"),
    # ── чому приросту немає (whyzero) ──
    "wz.head": ("Чому приросту майже немає:", "Why there's almost no gain:"),
    "wz.limit": ("{what} — виправлення зазвичай дає +{gain}% FPS",
                  "{what} — fixing it usually gives +{gain}% FPS"),
    "wz.limit_smooth": ("{what} — FPS не додасть, але гра стане плавнішою",
                         "{what} — won't add FPS, but the game will look smoother"),
    "wz.gpu_bound": ("GPU-тест навантажує відеокарту, а більшість змін — для процесора й Windows: тут їх не видно. "
                      "Заміряйте у грі, що впирається в процесор (CS2, Valorant, Fortnite у низькій якості).",
                      "The GPU test loads the graphics card, while most changes target the CPU and Windows, so it "
                      "can't show them. Measure in a CPU-bound game (CS2, Valorant, Fortnite on low settings)."),
    "wz.tuned": ("Обмежень у залізі й Windows не знайдено — ПК уже налаштований. Стеля змін Windows на такому ПК — "
                  "кілька відсотків, і OptimaX чесно це показує.",
                  "No hardware or Windows limits found — the PC is already tuned. On such a PC Windows changes "
                  "give a few percent at most, and OptimaX shows that honestly."),
    "wz.open": ("Що обмежує FPS", "What limits FPS"),
    # ── пресети ігор (gamepresets) ──
    "gp.g.cs2": ("Counter-Strike 2", "Counter-Strike 2"),
    "gp.g.fortnite": ("Fortnite", "Fortnite"),
    "gp.g.minecraft": ("Minecraft (Java)", "Minecraft (Java)"),
    "gp.title": ("{game}: налаштування для слабкого ПК", "{game}: low-end PC settings"),
    "gp.card": ("Налаштування ігор для слабкого ПК", "Game settings for a low-end PC"),
    "gp.card_d": ("Тіні, деталі, згладжування й ефекти — на мінімум у файлі налаштувань гри. На слабкому залізі це "
                  "дає більше FPS, ніж будь-які зміни Windows. Роздільність і тіні гравців не змінюються. Гра має "
                  "бути закрита; відкат — у «Резервних копіях» (лише ці параметри).",
                  "Shadows, detail, anti-aliasing and effects set to minimum in the game's settings file. On a "
                  "low-end PC this gives more FPS than any Windows change. Resolution and player shadows stay. "
                  "Close the game first; undo is in Backups (these settings only)."),
    "gp.none": ("Ігор із пресетом (CS2, Fortnite, Minecraft Java) не знайдено — або їх ще не запускали.",
                "No games with a preset (CS2, Fortnite, Minecraft Java) found — or they haven't been run yet."),
    "gp.state_n": ("змінить параметрів: {n}", "will change {n} settings"),
    "gp.state_done": ("уже на мінімумі", "already at minimum"),
    "gp.state_applied": ("застосовано OptimaX", "applied by OptimaX"),
    "gp.apply": ("Застосувати", "Apply"),
    "gp.undo": ("Повернути", "Restore"),
    "gp.done": ("  ✓ змінено параметрів: {n} — {path}", "  ✓ {n} settings changed — {path}"),
    "gp.already": ("  · уже на мінімумі — {path}", "  · already at minimum — {path}"),
    "gp.running": ("  ⚠ {game} запущено — закрийте гру й повторіть (на виході вона записала б свої налаштування)",
                   "  ⚠ {game} is running — close the game and retry (on exit it would write its own settings)"),
    "gp.no_file": ("  ⚠ Файл налаштувань {game} не знайдено — запустіть гру один раз",
                   "  ⚠ {game} settings file not found — run the game once"),
    "gp.bad_path": ("  ⚠ Файл не там, де його кладе гра, або шлях іде через посилання — не змінюємо: {path}",
                    "  ⚠ The file isn't where the game keeps it, or the path goes through a link — not changed: "
                    "{path}"),
    "gp.gone": ("  · файлу налаштувань гри вже немає — повертати нічого: {path}",
                "  · the game settings file is gone — nothing to restore: {path}"),
    "gp.too_big": ("  ⚠ Завеликий файл налаштувань — не схоже на файл гри: {path}",
                   "  ⚠ The settings file is too big — doesn't look like the game's file: {path}"),
    "rs.gcfg": ("Налаштування ігор повертаються в самій OptimaX: «Резервні копії».",
                "Game settings are restored in OptimaX itself: Backups."),
}
