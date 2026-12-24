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
    "gp.card": ("Налаштування графіки ігор", "Game graphics settings"),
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
    "g.eco_bg": ("  ✓ Фонові програми на E-ядрах (режим ефективності): {n}",
                 "  ✓ Background apps on E-cores (efficiency mode): {n}"),
    # ── нові процесори (hardware._cpu_checks) ──
    "bc.ucode_raptor.warn.t": ("Старий мікрокод процесора ({rev}) — потрібен BIOS з {need} чи новішим",
                               "Old CPU microcode ({rev}) — a BIOS with {need} or newer is needed"),
    "bc.ucode_raptor.warn.d": ("Intel 13/14 покоління зі старим мікрокодом просить зависоку напругу й з часом "
                               "деградує: вильоти ігор, синій екран, помилки розпакування. Оновіть BIOS плати й "
                               "увімкніть «Intel Default Settings».",
                               "13th/14th gen Intel on old microcode requests too much voltage and degrades over "
                               "time: game crashes, blue screens, unpacking errors. Update the board's BIOS and turn "
                               "on Intel Default Settings."),
    "bc.ucode_raptor.ok.t": ("Мікрокод процесора {rev} — з виправленням Intel", "CPU microcode {rev} — with Intel's fix"),
    "bc.ucode_raptor.ok.d": ("Захист від деградації 13/14 покоління на місці.",
                             "Protection against 13th/14th gen degradation is in place."),
    "bc.ucode_arrow.warn.t": ("Мікрокод Core Ultra {rev} — потрібен BIOS з {need} чи новішим",
                              "Core Ultra microcode {rev} — a BIOS with {need} or newer is needed"),
    "bc.ucode_arrow.warn.d": ("Перші BIOS для Core Ultra 200S забирали частину продуктивності в іграх. Оновіть BIOS "
                              "плати (разом із прошивкою CSME — вона йде в тому ж оновленні).",
                              "Early Core Ultra 200S BIOSes cost gaming performance. Update the board's BIOS (with "
                              "the CSME firmware — it comes in the same update)."),
    "bc.ucode_arrow.ok.t": ("Мікрокод Core Ultra {rev} — актуальний", "Core Ultra microcode {rev} — up to date"),
    "bc.ucode_arrow.ok.d": ("Виправлення продуктивності Intel на місці.", "Intel's performance fixes are in place."),
    "bc.arrow_win.warn.t": ("Core Ultra 200S на Windows старше 24H2", "Core Ultra 200S on Windows older than 24H2"),
    "bc.arrow_win.warn.d": ("Пакет керування живленням (PPM) для цих процесорів є лише в Windows 11 24H2 з "
                            "оновленнями — без нього Intel оцінює втрату в 6–30%.",
                            "The power management package (PPM) for these CPUs ships only in updated Windows 11 "
                            "24H2 — without it Intel estimates a 6–30% loss."),
    "bc.zen_bp.warn.t": ("Ryzen без оновлення прогнозу розгалужень Windows",
                         "Ryzen without the Windows branch prediction update"),
    "bc.zen_bp.warn.d": ("Для Zen 3/4/5 (Ryzen 5000–9000) Windows 11 отримала оптимізацію прогнозу розгалужень (у "
                         "23H2 — з оновленням KB5041587 і новішими, у 24H2 — вбудовано): до +10% в іграх. Встановіть "
                         "оновлення Windows.",
                         "For Zen 3/4/5 (Ryzen 5000–9000) Windows 11 got a branch prediction optimization (23H2: "
                         "with KB5041587 or later, 24H2: built in): up to +10% in games. Install Windows updates."),
    "bc.zen_bp.info.t": ("Ryzen на Windows 10", "Ryzen on Windows 10"),
    "bc.zen_bp.info.d": ("Оптимізація прогнозу розгалужень для Zen 3/4/5 є лише в оновленій Windows 11 — у "
                         "грі це до +10%.",
                         "The branch prediction optimization for Zen 3/4/5 exists only in updated Windows 11 — up "
                         "to +10% in games."),
    "bc.x3d_driver.warn.t": ("Немає драйвера AMD 3D V-Cache", "AMD 3D V-Cache driver missing"),
    "bc.x3d_driver.warn.d": ("Двокристальний X3D без нього не знає, що гру треба тримати на кристалі з V-Cache, — "
                             "кадри рвані. Встановіть драйвер чипсета AMD (у ньому 3D V-Cache Performance Optimizer) "
                             "і не вимикайте Xbox Game Bar — за ним драйвер упізнає гру.",
                             "Without it a dual-CCD X3D doesn't know to keep the game on the V-Cache die — frame "
                             "pacing suffers. Install the AMD chipset driver (it includes the 3D V-Cache Performance "
                             "Optimizer) and keep Xbox Game Bar — the driver uses it to recognise games."),
    "bc.x3d_driver.ok.t": ("Драйвер AMD 3D V-Cache встановлено", "AMD 3D V-Cache driver installed"),
    "bc.x3d_driver.ok.d": ("Гра працюватиме на кристалі з V-Cache.", "Games will run on the V-Cache die."),
    "hint.bios_update.t": ("Як оновити BIOS", "How to update the BIOS"),
    "hint.bios_update.d": ("1. Дізнайтеся модель плати (Перевірка збірки → Плата).\n2. Завантажте найновіший BIOS "
                           "лише з сайту виробника плати.\n3. Оновіть через утиліту в самому BIOS (EZ Flash, Q-Flash, "
                           "M-Flash) з флешки — не вимикайте ПК під час оновлення.\n4. Після оновлення знову "
                           "увімкніть XMP/EXPO.",
                           "1. Find the board model (Build check → Motherboard).\n2. Download the latest BIOS only "
                           "from the board maker's site.\n3. Update with the BIOS's own tool (EZ Flash, Q-Flash, "
                           "M-Flash) from a USB stick — don't power off during the update.\n4. Turn XMP/EXPO back "
                           "on afterwards."),
    # ── що нового 7.7.0 ──
    "wn.770.laptop": ("Ноутбук: OptimaX помічає ігри, які малює вбудована графіка, і переводить їх на дискретну "
                      "відеокарту, а «Режим живлення» Windows ставить на «Найкраща продуктивність» (з відкатом).",
                      "Laptops: OptimaX spots games rendered by the integrated graphics and moves them to the "
                      "discrete GPU, and sets the Windows power mode to Best performance (with undo)."),
    "wn.770.why": ("Розумна оптимізація пояснює, чому приросту немає: що саме обмежує FPS і скільки зазвичай дає "
                   "виправлення — або що ПК уже налаштований.",
                   "Smart optimization explains why there's no gain: what limits FPS and how much fixing it usually "
                   "gives — or that the PC is already tuned."),
    "wn.770.presets": ("Налаштування ігор для слабкого ПК: CS2, Fortnite і Minecraft — тіні, деталі й ефекти на "
                       "мінімум одним натиском, відкат лише цих параметрів.",
                       "Game settings for low-end PCs: CS2, Fortnite and Minecraft — shadows, detail and effects to "
                       "minimum in one click, undo restores just those settings."),
    "wn.770.cpu": ("Нові процесори: мікрокод Intel 13/14 покоління й Core Ultra, оновлення Windows для Ryzen 5000–9000, "
                   "драйвер 3D V-Cache для X3D; у режимі гри фонові програми — на E-ядрах гібридного Intel.",
                   "New CPUs: Intel 13th/14th gen and Core Ultra microcode, the Windows update for Ryzen 5000–9000, "
                   "the 3D V-Cache driver for X3D; in game mode background apps run on hybrid Intel E-cores."),
    "wn.770.mining": ("Майнінгова карта: ігри через DXVK — без ліміту кадрів, а після перезавантаження ПК чи "
                      "падіння гри OptimaX сама робить для неї крок назад.",
                      "Mining cards: DXVK games run without a frame cap, and after a PC restart or game crash OptimaX "
                      "steps back for that game on its own."),
    "wn.770.plan": ("Відкат «Максимального плану живлення» після перезавантаження з закріпленою схемою більше не "
                    "падає з «Group policy override».",
                    "Undoing Ultimate Performance after a restart with a locked plan no longer fails with "
                    "\"Group policy override\"."),
    "fps.downloading_nosize": ("  · завантажую {name}…", "  · downloading {name}…"),
    # ── монітор на телефоні — плитка «Інструментів» ──
    "tools.d.phone": ("Температури й FPS на телефоні", "Temps and FPS on your phone"),
    "ph.card": ("Підключення", "Connection"),
    "ph.card_d": ("Увімкніть і відскануйте QR-код телефоном у тій самій мережі Wi-Fi.",
                  "Turn it on and scan the QR code with a phone on the same Wi-Fi."),
    # ── «Датчики» і «Відеокарта»: шкали й графіки ──
    "sn.view.meters": ("Шкали", "Gauges"),
    "sn.view.table": ("Таблиця", "Table"),
    "sn.max_note": ("макс {v}", "max {v}"),
    "sn.avg_note": ("сер. {v}", "avg {v}"),
    "sn.span": ("останні 2 хв", "last 2 min"),
    "sn.minmax": ("мін {lo} · макс {hi} °C", "min {lo} · max {hi} °C"),
    "mg.unlock": ("Без ліміту 60 FPS у повноекранній грі", "No 60 FPS cap in fullscreen games"),
    "mg.unlock_d": ("Гра на весь монітор переходить у прямий режим виводу й чекає оновлення екрана — рівно 60 FPS. "
                    "OptimaX тримає над грою невидиме вікно 2×2 пікселі: Windows повертає звичайне компонування, і FPS "
                    "росте (на P106 + HD 4000: 60 → 100+). Ціна — близько кадру затримки компонування.",
                    "A game covering the whole monitor switches to direct presentation and waits for the display — "
                    "exactly 60 FPS. OptimaX keeps an invisible 2×2 pixel window over the game, so Windows composes "
                    "the frame normally and FPS goes up (P106 + HD 4000: 60 → 100+). The cost is about one frame of "
                    "compositor latency."),
    # ── майнінгова карта: DXVK без ліміту кадрів, захист від падінь ──
    "mg.nv_undone": ("  ↺ Прибрано VSync-off у профілі драйвера NVIDIA з тестової збірки (з ним гра падала): {n}",
                     "  ↺ Removed the test build's NVIDIA driver VSync-off profile (games crashed with it): {n}"),
    "mg.t_conf": ("{game}: dxvk.conf — без ліміту кадрів, шейдери не забирають усі потоки",
                  "{game}: dxvk.conf — no frame cap, shaders don't take every thread"),
    "mg.conf_kept": ("  · {path} — свій dxvk.conf гри чи користувача, не замінюємо",
                     "  · {path} — the game's or user's own dxvk.conf, not replaced"),
    "mg.guard_uncap": ("{game}: після {why} OptimaX прибрала «без ліміту кадрів». Повернути — вибрати режим гри ще "
                       "раз у розділі «Ігри».",
                       "{game}: after {why} OptimaX removed the no-frame-cap setting. To restore it, choose the "
                       "game's mode again on the Games page."),
    "mg.guard_original": ("{game}: після {why} OptimaX повернула гру до оригіналу. Повернути — вибрати режим гри ще "
                          "раз у розділі «Ігри».",
                          "{game}: after {why} OptimaX returned the game to original. To restore it, choose the "
                          "game's mode again on the Games page."),
    "mg.guard_next": ("{game}: {why} — OptimaX перейшла на «{mode}». Запустіть гру ще раз, результат перевірить сама.",
                      "{game}: {why} — OptimaX switched to “{mode}”. Start the game again; it will check the result."),
    "mg.guard_none": ("{game}: {why}, інших режимів не лишилося — повернуто «{mode}». Спробуйте вікно без рамки в "
                      "налаштуваннях гри.",
                      "{game}: {why}, and there are no other modes left — back to “{mode}”. Try a borderless window in "
                      "the game's settings."),
    "mg.guard_why_igpu": ("малювала не майнінгова карта", "the mining card wasn't rendering"),
    "mg.guard_fail": ("{game}: після {why} OptimaX не змогла повністю відкотити зміни для гри — подробиці в журналі "
                      "дій; спробуйте «Повернути все» у розділі «Ігри».",
                      "{game}: after {why} OptimaX couldn't fully undo the game's changes — see the action log; try "
                      "Revert all on the Games page."),
    "fps.not_intel": ("{name}: немає дійсного підпису Intel Corporation — файл не запускаємо",
                      "{name}: no valid Intel Corporation signature — the file won't be run"),
    "mg.guard_why_pc": ("перезавантаження ПК під час гри", "a PC restart during the game"),
    "mg.guard_why_crash": ("падіння гри", "a game crash"),
    # ── 7.7.1: розумна оптимізація — нестабільні заміри й автовідкат, план ноутбука ──
    "sm.m.base_more": ("Ще один замір до змін — результати надто різні ({n} з 5)",
                       "One more measurement before changes — results vary too much ({n} of 5)"),
    "sm.ev_unstable": ("  ⚠ підсумок: заміри до змін надто різні — нічого не змінено",
                       "  ⚠ result: measurements before changes vary too much — nothing was changed"),
    "sm.r.unstable.badge": ("нестабільно", "unstable"),
    "sm.r.unstable.t": ("Заміри надто різні — зміни не застосовано",
                        "Measurements vary too much — no changes applied"),
    "sm.r.unstable.d": ("Розкид між замірами до змін — {s}%, а для чесного порівняння він має бути до 10%. З такою "
                        "похибкою не видно ні приросту, ні шкоди. Найчастіше причина в нагріві чи живленні: "
                        "підключіть зарядку, закрийте фонові програми, дайте ПК 5 хвилин охолонути й запустіть ще "
                        "раз.",
                        "The spread between measurements before changes is {s}%, and a fair comparison needs it under "
                        "10%. With this margin neither a gain nor harm can be shown. Heat or power is the usual "
                        "cause: plug in the charger, close background apps, let the PC cool for 5 minutes and run it "
                        "again."),
    "sm.r.unexplained.auto_t": ("Стало гірше — зміни продуктивності відкочено ({n})",
                                "Worse — performance changes rolled back ({n})"),
    "sm.r.unexplained.auto_d": ("Окрему винну зміну не знайдено, тож OptimaX сам повернув ваші початкові значення. "
                                "Інші зміни (приватність, реклама, мережа) лишились.",
                                "No single culprit was found, so OptimaX restored your original values itself. "
                                "Other changes (privacy, ads, network) were kept."),
    "sm.auto_revert_reboot": ("Частина змін повністю повернеться після перезавантаження.",
                              "Some changes will be fully restored after a restart."),
    "sm.auto_revert_log": ("[►] Стало гірше, а окрему причину не знайдено — відкочую зміни продуктивності: {n}",
                           "[►] Worse with no single cause found — rolling back performance changes: {n}"),
    "sm.auto_revert_part": ("  ⚠ не вдалося відкотити змін: {n} — спробуйте кнопкою нижче або в «Резервних копіях»",
                            "  ⚠ couldn't roll back {n} changes — try the button below or Backups"),
    "wn.771.laptop": ("Ноутбук: план «Ігровий» більше не вмикає максимум процесора (EPP 0, агресивний Turbo) — на "
                      "ноутбуці він забирає вати у відеокарти. Продуктивність від зарядки дає «Режим живлення» "
                      "Windows.",
                      "Laptops: the Gaming plan no longer maxes out the CPU (EPP 0, aggressive Turbo) — on a laptop "
                      "that takes watts from the GPU. Performance on the charger comes from the Windows power mode."),
    "wn.771.revert": ("Розумна оптимізація: стало гірше, а окрему причину не знайдено — зміни продуктивності "
                      "відкочуються самі, без кнопки.",
                      "Smart optimization: worse with no single cause found — performance changes are rolled back "
                      "automatically."),
    "wn.771.unstable": ("Розумна оптимізація: якщо заміри до змін надто різні (нагрів, батарея), OptimaX робить ще два "
                        "і, якщо не допомогло, нічого не змінює та підказує, що зробити.",
                        "Smart optimization: if measurements before changes vary too much (heat, battery), OptimaX "
                        "takes two more and, if that doesn't help, changes nothing and tells you what to do."),
    "nvp.held_mining": ("  · VSync і обмежувач кадрів цієї гри тримає «Майнінгова карта» — їх не змінюємо (повернути: "
                        "«Майнінгова карта» → «Повернути все»)",
                        "  · VSync and the frame limiter for this game are held by Mining card — not changed (to "
                        "restore: Mining card → Revert all)"),
}
