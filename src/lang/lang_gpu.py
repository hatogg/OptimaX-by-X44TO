"""Переклади OptimaX 6.5: Universal GPU Renderer, аналізатори карти, база сумісності, Game Booster 2.0
(українська, англійська)."""

STRINGS = {
    # ── режими рендерингу ──
    "mg.mode.auto": ("DXVK / Mesa за потреби", "DXVK / Mesa as needed"),
    "mg.mode.native": ("Напряму на карту", "Native GPU"),
    "mg.mode.dxvk": ("DXVK", "DXVK"),
    "mg.mode.opengl": ("OpenGL через Mesa", "OpenGL translation"),
    "mg.mode.original": ("Оригінал", "Original"),
    "mg.mode.auto.d": ("Найкращий сумісний спосіб: DirectX 10–12 і Vulkan — напряму на карту, DirectX 9 — через DXVK, "
                       "OpenGL — через Mesa. Шар — лише якщо він завантажений і перевірений, exe потрібної розрядності, "
                       "а гра без античиту.",
                       "The best compatible way: DirectX 10–12 and Vulkan go straight to the card, DirectX 9 via DXVK, "
                       "OpenGL via Mesa. A layer is used only if it is downloaded and verified, the exe has the right "
                       "bitness and the game has no anti-cheat."),
    "mg.mode.native.d": ("Лише «Висока продуктивність» у «Графіці» Windows для exe гри, без жодних бібліотек. Для "
                         "DirectX 10–12 і Vulkan цього досить; DirectX 9 і OpenGL так на карту без монітора не перейдуть.",
                         "Only “High performance” in Windows Graphics settings for the game's exe, no libraries. Enough "
                         "for DirectX 10–12 and Vulkan; DirectX 9 and OpenGL will not move to a card without a monitor "
                         "this way."),
    "mg.mode.dxvk.d": ("DXVK і для DirectX 10 / 11: допомагає, коли гра навіть із «Високою продуктивністю» малює на "
                       "вбудованій (наприклад, у справжньому повноекранному режимі). Не для онлайн-ігор з античитом.",
                       "DXVK for DirectX 10 / 11 too: helps when a game still renders on the integrated GPU despite "
                       "“High performance” (for example, in exclusive fullscreen). Not for online games with "
                       "anti-cheat."),
    "mg.mode.opengl.d": ("OpenGL через Mesa (DirectX 12 або Zink — див. вибір вище), DirectX — напряму. Лише для "
                         "OpenGL-exe цієї гри: інші ігри OpenGL не змінюються.",
                         "OpenGL via Mesa (DirectX 12 or Zink — see the choice above), DirectX goes direct. Only for "
                         "this game's OpenGL exe files; other OpenGL games are not changed."),
    "mg.mode.original.d": ("Жодних змін OptimaX у цій грі: усе, що OptimaX для неї зробила, повертається, а фонове "
                           "призначення ігор її оминає.",
                           "No OptimaX changes in this game: everything OptimaX did for it is reverted and background "
                           "assignment skips it."),
    "mg.mode_applied": ("{game}: режим «{mode}».", "{game}: “{mode}” mode."),
    "mg.mode_failed": ("{game}: не вдалося — повертаю попередній режим «{mode}».",
                       "{game}: failed — returning to the previous “{mode}” mode."),
    "mg.blocked": ("  · {what} не застосовано: {why}", "  · {what} not applied: {why}"),
    "mg.reset_done": ("{game}: профіль видалено, гра в оригінальному стані.",
                      "{game}: profile removed, the game is back to its original state."),
    "mg.why.risk": ("Adobe AIR — на майнінгових картах ті самі сині екрани, що й старі DirectX 9",
                    "Adobe AIR — the same blue screens on mining cards as old DirectX 9"),
    "mg.why.anticheat": ("в грі є античит — чужа d3d9 / d3d11 / opengl32.dll може не пустити гру або вважатися "
                         "втручанням",
                         "the game has anti-cheat — a foreign d3d9 / d3d11 / opengl32.dll may block it or count as "
                         "tampering"),
    "mg.why.arch": ("немає exe x64 / x86 з потрібним API або в папці гри є exe обох розрядностей",
                    "no x64 / x86 exe with that API, or the game folder has both"),
    "mg.why.no_layer": ("шар не завантажено або в ньому немає потрібних бібліотек (оновіть кнопкою нижче)",
                        "the layer is not downloaded or lacks the needed libraries (update it below)"),
    "mg.why.no_vulkan": ("Vulkan на майнінговій карті не знайдено — DXVK і Zink без нього не працюють",
                         "no Vulkan on the mining card — DXVK and Zink cannot work without it"),
    "mg.why.no_gpu": ("DirectX не бачить майнінгову карту (драйвер не встановлено, карту вимкнено або стандартний драйвер "
                      "вимкнув 3D) — див. Universal GPU Renderer",
                      "DirectX does not see the mining card (no driver, card disabled, or the stock driver disabled "
                      "3D) — see Universal GPU Renderer"),
    "mg.why.no_d3d12": ("карта не підтримала DirectX 12 — Mesa d3d12 не запуститься (спробуйте Zink)",
                        "the card did not accept DirectX 12 — Mesa d3d12 will not start (try Zink)"),
    "mg.rec.air": ("Adobe AIR — лишити як є", "Adobe AIR — leave as is"),
    "mg.rec.db": ("так радить база сумісності", "the compatibility database says so"),
    "mg.rec.igpu": ("напряму гра малювала не на майнінговій", "Native GPU did not render on the mining card"),
    "mg.rec.anticheat": ("античит — без шарів", "anti-cheat — no layers"),
    "mg.rec.dx9": ("DirectX 9 — лише через DXVK", "DirectX 9 — only via DXVK"),
    "mg.rec.gl": ("OpenGL — лише через Mesa", "OpenGL — only via Mesa"),
    "mg.rec.user": ("ви позначили «працює»", "you marked it “works”"),
    "mg.rec.engine": ("так малює рушій гри", "that's how the game's engine renders"),
    "mg.rec.works": ("перевірено: малює майнінгова карта", "checked: the mining card renders it"),
    "mg.rec.none": ("жоден режим не підійшов", "none of the modes worked"),
    "mg.rec.layer": ("бракує DXVK чи Mesa — завантажте їх нижче", "DXVK or Mesa is missing — download it below"),
    "mg.rec.blocked": ("інші режими для цієї гри недоступні", "the other modes aren't available for this game"),
    "mg.rec.online": ("мережева гра — без чужих бібліотек", "online game — no extra libraries"),
    "mg.pick_log": ("{game} · {engine}: {mode} — {why}", "{game} · {engine}: {mode} — {why}"),
    "mg.pick_need": ("Для частини ігор бракує {what} — завантажте нижче й повторіть",
                     "Some games need {what} — download it below and try again"),
    "mg.rec.direct": ("DirectX 10+ / Vulkan Windows перемикає сам",
                      "Windows switches DirectX 10+ / Vulkan itself"),
    "mg.t_env_zink": ("Mesa: OpenGL через Zink (Vulkan) на майнінговій карті (змінні MESA_D3D12_DEFAULT_ADAPTER_NAME, "
                      "GALLIUM_DRIVER)",
                      "Mesa: OpenGL via Zink (Vulkan) on the mining card (MESA_D3D12_DEFAULT_ADAPTER_NAME, "
                      "GALLIUM_DRIVER variables)"),
    "mg.new_games": ("Нові ігри ({n}): {names}. Режим для кожної — у розділі «Ігри».",
                     "New games ({n}): {names}. Pick a mode for each on the Games page."),

    # ── GPU Renderer Monitor ──
    "gr.title": ("Universal GPU Renderer", "Universal GPU Renderer"),
    "gr.probe_wait": ("Перевіряю, що бачать DirectX і Vulkan…",
                      "Checking what DirectX and Vulkan see…"),
    "gr.probe_btn": ("Перевірити ще раз", "Check again"),
    "gr.probe": ("{model} — драйвер бачить її як «{name}», версія {driver}. DirectX 12: {dx12} · Vulkan: {vk} · "
                 "монітор: {display} (перевірено {when}).",
                 "{model} — the driver sees it as “{name}”, version {driver}. DirectX 12: {dx12} · Vulkan: {vk} · "
                 "monitor: {display} (checked {when})."),
    "gr.probe_none": ("Ні DirectX, ні Vulkan майнінгової карти не бачать (перевірено {when}). Див. пояснення нижче.",
                      "Neither DirectX nor Vulkan sees the mining card (checked {when}). See below."),
    "gr.yes": ("так", "yes"),
    "gr.no": ("ні", "no"),
    "gr.driver": ("драйвер", "driver"),
    "gr.v.mining": ("Малює {gpu}: 3D {d3}%, копіювання кадрів {copy}%, відеопам'ять гри {vram} ГБ.",
                    "The {gpu} renders: 3D {d3}%, frame copy {copy}%, game VRAM {vram} GB."),
    "gr.v.igpu": ("Гра малює НЕ на {gpu}: на майнінговій карті 3D-роботи немає — малює карта з монітором.",
                  "The game does NOT render on the {gpu}: no 3D work on the mining card — the card with the monitor "
                  "renders."),
    "gr.v.warp": ("Гра малює програмно (Microsoft Basic Render / WARP або Mesa llvmpipe) — процесором, а не "
                  "відеокартою. Для Mesa: поверніть DirectX 12 замість Zink або вимкніть Mesa для гри.",
                  "The game renders in software (Microsoft Basic Render / WARP or Mesa llvmpipe) — on the CPU, not a "
                  "GPU. For Mesa: switch back from Zink to DirectX 12 or turn Mesa off for the game."),
    "gr.v.idle": ("Гра згорнута або нічого не малює — розгорніть її й перевірте ще раз.",
                  "The game is minimised or not drawing — bring it to the front and check again."),
    "gr.v.none": ("Процес гри не знайдено.", "The game process was not found."),
    "gr.auto_igpu": ("{game} малює не на {gpu} — відкрийте «Ігри», щоб змінити режим.",
                     "{game} is not rendering on the {gpu} — open Games to change its mode."),
    "gr.not_listed": ("{exe} немає в списку ігор. Натисніть «Знайти ігри й підібрати режим» або додайте exe в «Мої ігри».",
                      "{exe} is not in the games list. Press “Find games and pick modes” or add the exe to My games."),
    "gr.mode_btn": ("Режим", "Mode"),
    "gr.check_btn": ("Перевірити", "Check"),
    "gr.st.original": ("оригінал — OptimaX нічого не змінює",
                       "original — OptimaX changes nothing"),
    "gr.st.dxvk_dx11": ("DirectX 11 через DXVK", "DirectX 11 via DXVK"),
    "gr.last.mining": ("✓ перевірено {when} ({mode}): малює {gpu}",
                       "✓ checked {when} ({mode}): renders on the {gpu}"),
    "gr.last.igpu": ("✗ перевірено {when} ({mode}): малює карта з монітором, не {gpu}",
                     "✗ checked {when} ({mode}): the card with the monitor renders, not the {gpu}"),
    "gr.last.warp": ("✗ перевірено {when} ({mode}): програмний рендеринг (WARP)",
                     "✗ checked {when} ({mode}): software rendering (WARP)"),
    "gr.last.idle": ("перевірено {when} ({mode}): гра нічого не малювала",
                     "checked {when} ({mode}): the game was not drawing"),
    "gr.last.none": ("перевірено {when} ({mode}): гру не знайдено",
                     "checked {when} ({mode}): game not found"),
    "gr.rec": ("Ще не перевірено на цьому ПК. Рекомендовано: {mode} ({why}).",
               "Not checked on this PC yet. Recommended: {mode} ({why})."),
    "gr.auto_badge": ("Підібрано: {mode}", "Picked: {mode}"),
    "gr.picked": ("OptimaX підібрала «{mode}»: {why}. Після запуску гри перевірить, яка карта малює.",
                  "OptimaX picked “{mode}”: {why}. It will check which card renders once you start the game."),
    "gr.pick_auto": ("Підбирати автоматично", "Pick automatically"),
    "gr.pick_auto_d": ("OptimaX визначає рушій гри й починає з режиму, що пасує йому найкраще. Через 40 секунд після "
                       "запуску перевіряє, яка карта малює. Не та чи гра впала — після закриття гри пробує наступний "
                       "режим. Почне з цього:",
                       "OptimaX detects the game's engine and starts with the mode that suits it best. 40 seconds after "
                       "launch it checks which card renders. If it's the wrong one, or the game crashed, it tries the "
                       "next mode once you close the game. It will start with this:"),
    "gr.auto_next": ("{game} малює не на {gpu}. Закрийте гру — OptimaX спробує наступний режим.",
                     "{game} is not rendering on the {gpu}. Close the game and OptimaX will try the next mode."),
    "gr.gl_t": ("OpenGL через Mesa", "OpenGL via Mesa"),
    "gr.gl_d": ("Чим Mesa малює OpenGL-ігри, для яких її ввімкнено: DirectX 12 (перевірено в CI на WARP) або Zink "
                "(OpenGL → Vulkan, експериментально). Інші OpenGL-ігри не змінюються.",
                "What Mesa uses for the OpenGL games it is enabled for: DirectX 12 (verified in CI on WARP) or Zink "
                "(OpenGL → Vulkan, experimental). Other OpenGL games are not changed."),
    "gr.gl_d3d12": ("DirectX 12", "DirectX 12"),
    "gr.gl_zink": ("Zink (Vulkan)", "Zink (Vulkan)"),
    "gr.zink_q": ("Zink перекладає OpenGL на Vulkan. На Windows він експериментальний: частина ігор покаже артефакти "
                  "або не запуститься — тоді поверніть DirectX 12. Перемкнути всі ігри з Mesa на Zink? Перевірте "
                  "результат кнопкою «Перевірити» в рядку гри — вона покаже, чи малює {gpu}.",
                  "Zink translates OpenGL to Vulkan. On Windows it is experimental: some games will show artefacts or "
                  "not start — then switch back to DirectX 12. Switch every Mesa game to Zink? Verify with the Check "
                  "button in the game's row — it shows whether the {gpu} renders."),
    "gr.watch": ("Перевіряти, на якій карті малює запущена гра",
                 "Check which card a running game renders on"),
    "gr.watch_d": ("Через 40 секунд після запуску гри зі списку — 5-секундний замір лічильників і драйвера процесу. Якщо "
                   "гра малює на вбудованій, OptimaX попередить.",
                   "40 seconds after a listed game starts: a 5-second measurement of counters and the process's "
                   "driver. OptimaX warns if the game renders on the integrated GPU."),
    "gr.export": ("Експорт профілів", "Export profiles"),
    "gr.import": ("Імпорт профілів", "Import profiles"),
    "gr.exported": ("Профілів збережено: {n}", "Profiles saved: {n}"),
    "gr.imported": ("Профілів імпортовано: {n}. Режим застосовується, коли ви виберете його для гри.",
                    "Profiles imported: {n}. A mode is applied when you pick it for a game."),
    "gr.import_bad": ("Файл не схожий на профілі OptimaX ({err})",
                      "This file does not look like OptimaX profiles ({err})"),
    "gr.fso_t": ("Вимкнено оптимізації на весь екран",
                 "Fullscreen optimizations are disabled"),
    "gr.fso_d": ("Так ігри переходять у справжній повноекранний режим, а він можливий лише на карті з монітором — гра "
                 "може перейти з {gpu} на вбудовану. На ПК з майнінговою картою це краще повернути.",
                 "This makes games use exclusive fullscreen, which only works on the card with the monitor — a game "
                 "may move from the {gpu} to the integrated GPU. Better revert it on a mining-card PC."),
    "gr.fso_q": ("Повернути оптимізації на весь екран (як у Windows за замовчуванням)?",
                 "Restore fullscreen optimizations (the Windows default)?"),
    "gr.fso_btn": ("Повернути", "Revert"),
    "gr.fso_done": ("Оптимізації на весь екран повернуто",
                    "Fullscreen optimizations restored"),
    "gr.dxvk_old": ("У цій версії лише DirectX 9 — завантажте ще раз для DirectX 10 / 11.",
                    "This version has DirectX 9 only — download again for DirectX 10 / 11."),
    "gr.recommended": ("рекомендовано", "recommended"),
    "gr.marked_bad": ("ви позначили «не працює»", "you marked it “not working”"),
    "gr.limited": ("частково недоступний", "partly unavailable"),
    "gr.mode_q": ("{game}: режим «{mode}»", "{game}: “{mode}” mode"),
    "gr.plan.original": ("Усе, що OptimaX зробила для цієї гри, буде повернуто.",
                         "Everything OptimaX did for this game will be reverted."),
    "gr.plan.gpu": ("• exe на {gpu} («Висока продуктивність»): {n}",
                    "• exe set to the {gpu} (“High performance”): {n}"),
    "gr.plan.dxvk": ("• DXVK ({arch}) у {folder}: {files}",
                     "• DXVK ({arch}) in {folder}: {files}"),
    "gr.plan.mesa": ("• Mesa ({arch}, {drv}) у {folder}",
                     "• Mesa ({arch}, {drv}) in {folder}"),
    "gr.plan.blocked": ("• {what} — ні: {why}", "• {what} — no: {why}"),
    "gr.plan.online": ("Онлайн-гра: бібліотеки поруч з exe — на ваш ризик (античит може це не схвалити).",
                       "Online game: libraries next to the exe are at your own risk (anti-cheat may object)."),
    "gr.plan.backup": ("Файли гри з такими самими назвами збережуться поруч як *.optimax-bak і повернуться під час "
                       "відкату — кнопкою «Оригінал», «Повернути все» або з OptimaX-Rescue.cmd. Системні бібліотеки "
                       "Windows не змінюються.",
                       "Game files with the same names are kept next to them as *.optimax-bak and restored on revert — "
                       "with Original, Revert all or OptimaX-Rescue.cmd. Windows system libraries are not changed."),
    "gr.mode_done": ("{game}: режим «{mode}». Перезапустіть гру й натисніть «Перевірити».",
                     "{game}: “{mode}” mode. Restart the game and press Check."),
    "gr.mode_rolled": ("{game}: не вдалося — гру повернуто до попереднього стану",
                       "{game}: failed — the game was returned to its previous "
                       "state"),
    "gr.check_t": ("{game}: на якій карті малює", "{game}: which card renders"),
    "gr.check_run": ("Запустіть «{game}», дочекайтеся меню чи гри (не згортайте) і натисніть «Перевірити» ще раз. "
                     "OptimaX 6 секунд дивиться лічильники Windows і драйвер, який завантажила гра.",
                     "Start “{game}”, wait for the menu or gameplay (do not minimise) and press Check again. OptimaX "
                     "watches Windows counters and the driver the game loaded for 6 seconds."),
    "gr.checking": ("Перевіряю, на якій карті малює {game}…",
                    "Checking which card renders {game}…"),
    "gr.path": ("Як малює: {path}", "Render path: {path}"),
    "gr.fix_hint": ("Спробуйте режим «{mode}» (кнопка «Режим»), а для гри Unity / у повноекранному режимі — "
                    "вікно без рамки в налаштуваннях гри.",
                    "Try the “{mode}” mode (Mode button); for Unity games or exclusive fullscreen — borderless window "
                    "in the game's settings."),
    "gr.rate_ok": ("Працює в режимі «{mode}»", "Works in “{mode}” mode"),
    "gr.rate_bad": ("Не працює в режимі «{mode}»", "Doesn't work in “{mode}” mode"),
    "gr.rated": ("Збережено в базі сумісності", "Saved to the compatibility database"),
    "gr.back_q": ("Повернути «{game}» до режиму «{mode}»?",
                  "Return “{game}” to the “{mode}” mode?"),
    "gr.params": ("Параметри запуску: {p} (скопіювати)",
                  "Launch options: {p} (copy)"),
    "gr.params_copied": ("Скопійовано: {p} — вставте в параметри запуску гри (Steam → Властивості)",
                         "Copied: {p} — paste into the game's launch options (Steam → Properties)"),
    "gr.reset": ("Видалити профіль (оригінал)", "Remove profile (original)"),
    "gr.reset_q": ("Повернути все, що OptimaX зробила для «{game}» (DXVK, Mesa, призначення exe), і видалити її "
                   "профіль та результати перевірок?",
                   "Revert everything OptimaX did for “{game}” (DXVK, Mesa, exe assignment) and delete its profile and "
                   "check results?"),

    # ── база сумісності ──
    "db.note.source": ("Source (DirectX 9): на майнінговій карті — лише через DXVK.",
                       "Source (DirectX 9): only via DXVK on a mining card."),
    "db.note.vac": ("VAC: про блокування за DXVK не відомо, але це не гарантія — в онлайні на ваш ризик.",
                    "VAC: no known bans for DXVK, but there is no guarantee — online at your own risk."),
    "db.note.cs2_vulkan": ("Має власний Vulkan (параметр -vulkan) — без жодних бібліотек.",
                           "Has its own Vulkan renderer (-vulkan) — no libraries needed."),
    "db.note.goldsrc": ("GoldSrc (OpenGL, x86): на майнінговій карті — лише через Mesa.",
                        "GoldSrc (OpenGL, x86): only via Mesa on a mining card."),
    "db.note.dx8": ("DirectX 8 — DXVK перекладає його через d3d8.dll.",
                    "DirectX 8 — DXVK translates it via d3d8.dll."),
    "db.note.gta4": ("DirectX 9 — з DXVK зазвичай ще й рівніші кадри.",
                     "DirectX 9 — usually smoother frame pacing with DXVK."),
    "db.note.anticheat_online": ("Онлайн з античитом: лише «Напряму на карту», без бібліотек.",
                                 "Online with anti-cheat: Native GPU only, no libraries."),
    "db.note.unity": ("Unity: у справжньому повноекранному режимі може малювати карта з монітором — ставте вікно без "
                      "рамки (параметр -window-mode borderless).",
                      "Unity: in exclusive fullscreen the card with the monitor may render — use borderless window "
                      "(-window-mode borderless)."),
    "db.note.mafia_de": ("Mafia: Definitive Edition відома чорним екраном на старті. У лаунчері гри вимкніть повний "
                         "екран (Fullscreen), тут виберіть режим DXVK і запускайте mafiadefinitiveedition.exe напряму.",
                         "Mafia: Definitive Edition is known for a black screen at start. Turn Fullscreen off in the "
                         "game launcher, choose DXVK here and start mafiadefinitiveedition.exe directly."),
    "db.note.java": ("Java (Minecraft): Mesa поруч з javaw.exe змінила б усі програми цієї Java — OptimaX цього не "
                     "робить.",
                     "Java (Minecraft): Mesa next to javaw.exe would change every app on that Java — OptimaX doesn't "
                     "do it."),

    # ── «Чому лагає?»: нові висновки ──
    "fix.mining": ("Змінити режим", "Change mode"),
    "diag.f.render_igpu.t": ("{game} малює не на {gpu}", "{game} is not rendering on the {gpu}"),
    "diag.f.render_igpu.d": ("Вимір показав: 3D-роботу гри виконує вбудована графіка ({path}). Найчастіше — справжній "
                             "повноекранний режим: поставте вікно без рамки або режим DXVK для гри.",
                             "Measured: the integrated GPU does the game's 3D work ({path}). Usually exclusive "
                             "fullscreen: use a borderless window or the DXVK mode for the game."),
    "diag.f.render_igpu_dx9.t": ("{game} (DirectX 9) малює не на {gpu}",
                                 "{game} (DirectX 9) is not rendering on the {gpu}"),
    "diag.f.render_igpu_dx9.d": ("DirectX 9 бачить лише карту з монітором ({path}). Увімкніть для гри режим «DXVK / Mesa за потреби» або "
                                 "«DXVK» — тоді малюватиме {gpu}.",
                                 "DirectX 9 only sees the card with the monitor ({path}). Set the game to “DXVK / Mesa as needed” or DXVK "
                                 "mode — then the {gpu} renders."),
    "diag.f.render_igpu_gl.t": ("{game} (OpenGL) малює не на {gpu}",
                                "{game} (OpenGL) is not rendering on the {gpu}"),
    "diag.f.render_igpu_gl.d": ("OpenGL бачить лише карту з монітором ({path}). Увімкніть для гри режим «DXVK / Mesa за потреби» або "
                                "«OpenGL через Mesa».",
                                "OpenGL only sees the card with the monitor ({path}). Set the game to “DXVK / Mesa as needed” or OpenGL "
                                "translation mode."),
    "diag.f.render_warp.t": ("{game} малює процесором (WARP)",
                             "{game} renders on the CPU (WARP)"),
    "diag.f.render_warp.d": ("Гра використала програмний Microsoft Basic Render ({path}): драйвер {gpu} не дав їй "
                             "пристрою. Перевірте драйвер у розділі «Ігри» → Universal GPU Renderer.",
                             "The game used the software Microsoft Basic Render ({path}): the {gpu} driver gave it no "
                             "device. Check the driver under Games → Universal GPU Renderer."),
    "diag.f.render_ok.t": ("Малює {gpu}", "The {gpu} renders"),
    "diag.f.render_ok.d": ("Підтверджено виміром: 3D {d3}% на майнінговій карті · {path}.",
                           "Confirmed by measurement: 3D {d3}% on the mining card · {path}."),
    "diag.f.vram_full.t": ("Відеопам'ять заповнена: {used} з {total} ГБ",
                           "VRAM is full: {used} of {total} GB"),
    "diag.f.vram_full.d": ("Коли пам'яті карти забракне, частина текстур піде в оперативну, і кожне звернення до неї — "
                           "через PCIe. Знизьте якість текстур або роздільність.",
                           "When the card runs out of memory, textures spill to system RAM and every access goes over "
                           "PCIe. Lower texture quality or resolution."),
    "diag.f.vram_spill.t": ("Гра вийшла за межі відеопам'яті: {mb} МБ у спільній пам'яті",
                            "The game spilled out of VRAM: {mb} MB in shared memory"),
    "diag.f.vram_spill.d": ("Ресурси гри лежать в оперативній пам'яті й читаються через PCIe — звідси фризи. Знизьте "
                            "якість текстур на крок.",
                            "Game resources live in system RAM and are read over PCIe — hence the stutter. Lower "
                            "texture quality by one step."),
    "diag.f.ram_shared.t": ("Мало вільної RAM, а гра тримає {mb} МБ у спільній пам'яті",
                            "Low free RAM while the game keeps {mb} MB in shared memory"),
    "diag.f.ram_shared.d": ("Вільно лише {free} ГБ: спільна пам'ять відеокарти теж займає оперативну. Закрийте фонові "
                            "програми або знизьте текстури.",
                            "Only {free} GB free: the GPU's shared memory also takes system RAM. Close background apps or "
                            "lower textures."),
    "diag.f.pcie_narrow.t": ("PCIe під навантаженням x{cur} замість x{max}",
                             "PCIe under load is x{cur} instead of x{max}"),
    "diag.f.pcie_narrow.d": ("Карта стоїть у слоті з меншою кількістю ліній (або через райзер). Переставте її в "
                             "основний слот x16.",
                             "The card sits in a slot with fewer lanes (or on a riser). Move it to the main x16 slot."),
    "diag.f.pcie_slow.t": ("PCIe під навантаженням {cur}.0 замість {max}.0",
                           "PCIe under load is gen {cur} instead of gen {max}"),
    "diag.f.pcie_slow.d": ("Лінія працює на нижчому поколінні, ніж підтримує карта: перевірте налаштування PCIe у BIOS "
                           "і райзер.",
                           "The link runs below the card's generation: check PCIe settings in BIOS and any riser."),
    "diag.f.pcie_full.t": ("PCIe завантажено на {share}%", "PCIe is {share}% busy"),
    "diag.f.pcie_full.d": ("{mbps} з ~{link} МБ/с (PCIe {gen}.0 x{width}). Через цю лінію йдуть і текстури, і готові "
                           "кадри на вбудовану графіку з монітором. Обмеження FPS або нижча роздільність зменшать "
                           "трафік.",
                           "{mbps} of ~{link} MB/s (PCIe {gen}.0 x{width}). Both textures and finished frames for the "
                           "integrated GPU with the monitor go over this link. An FPS cap or lower resolution reduces "
                           "the traffic."),
    "diag.f.pcie_copy.t": ("Кадри на монітор займають ~{mbps} МБ/с лінії PCIe",
                           "Frames to the monitor take ~{mbps} MB/s of PCIe"),
    "diag.f.pcie_copy.d": ("Монітор підключено до вбудованої графіки, тож кожен із {fps} кадрів на секунду копіюється "
                           "через PCIe (~{link} МБ/с усього). Обмеження FPS до частоти монітора звільнить лінію.",
                           "The monitor is on the integrated GPU, so each of the {fps} frames per second is copied over "
                           "PCIe (~{link} MB/s total). Capping FPS at the refresh rate frees the link."),
    "diag.f.stutter_ram.t": ("Фризи: {pm} на хвилину — нестача оперативної пам'яті",
                             "Stutter: {pm} per minute — out of RAM"),
    "diag.f.stutter_ram.d": ("Більшість фризів ({n}) збігаються з підкачкою з диска. Закрийте фонові програми; 1% low — "
                             "{low} FPS при середніх {avg}.",
                             "Most stutters ({n}) coincide with paging from disk. Close background apps; 1% low is {low} "
                             "FPS at {avg} average."),
    "diag.f.stutter_disk.t": ("Фризи від диска: {pm} на хвилину",
                              "Stutter from the disk: {pm} per minute"),
    # 6.14: пам'яті вистачає, а фризи збігаються з повільним читанням диска — який диск і яка затримка
    "diag.f.stutter_disk.d": ("Фризи ({n}) збігаються в часі з повільним читанням диска {what}: до {lat} мс на запит, "
                              "оперативної пам'яті при цьому вистачало. Гра довантажує дані з диска. Перенесіть гру "
                              "на SSD — або запустіть тест ще раз: файли гри вже будуть у кеші, і якщо фризів "
                              "поменшає, справа саме в диску. 1% low — {low} FPS при середніх {avg}.",
                              "The stutters ({n}) line up with slow reads from disk {what}: up to {lat} ms per request, "
                              "while there was enough RAM. The game is streaming data from disk. Move the game to an "
                              "SSD, or run the test again: the game files will be cached by then, and if the stutter "
                              "drops, the disk is the cause. 1% low is {low} FPS at {avg} average."),
    "diag.f.stutter_vram.t": ("Фризи: {pm} на хвилину — відеопам'ять",
                              "Stutter: {pm} per minute — VRAM"),
    "diag.f.stutter_vram.d": ("Фризи ({n}) збігаються з переїздом ресурсів у спільну пам'ять. Знизьте якість текстур; "
                              "1% low — {low} FPS при середніх {avg}.",
                              "Stutters ({n}) coincide with resources moving to shared memory. Lower texture quality; 1% "
                              "low is {low} FPS at {avg} average."),
    "diag.f.stutter_cpu.t": ("Фризи: {pm} на хвилину — процесор",
                             "Stutter: {pm} per minute — CPU"),
    "diag.f.stutter_cpu.d": ("Фризи ({n}) збігаються з ядром на 97%+. Балансувальник фону й закриття фонових програм "
                             "допоможуть; 1% low — {low} FPS при середніх {avg}.",
                             "Stutters ({n}) coincide with a core at 97%+. The background balancer and closing apps help; "
                             "1% low is {low} FPS at {avg} average."),
    "diag.f.stutter_shader.t": ("Фризи: {pm} на хвилину — компіляція шейдерів",
                                "Stutter: {pm} per minute — shader compilation"),
    "diag.f.stutter_shader.d": ("Фризи ({n}) на початку гри без навантаження на систему — так гра (або DXVK) компілює "
                                "шейдери. Вони зникнуть після кількох хвилин гри; кеш шейдерів не очищайте без потреби.",
                                "Stutters ({n}) early in the game without system load — the game (or DXVK) is compiling "
                                "shaders. They go away after a few minutes; don't clear the shader cache needlessly."),
    "diag.f.stutter_other.t": ("Фризи: {pm} на хвилину", "Stutter: {pm} per minute"),
    "diag.f.stutter_other.d": ("Фризів {n}, але жоден показник системи в ті секунди не був на межі: ймовірно, сама гра "
                               "(довантаження рівня, мережа). 1% low — {low} FPS при середніх {avg}.",
                               "{n} stutters, but no system metric was maxed out at those moments: likely the game "
                               "itself (level streaming, network). 1% low is {low} FPS at {avg} average."),
    "diag.f.gd_no_dxgi.t": ("DirectX не бачить {model}", "DirectX does not see the {model}"),
    "diag.f.gd_no_dxgi.d": ("Ігри не зможуть на ній малювати. Найчастіше — стандартний драйвер NVIDIA вимкнув 3D: "
                            "потрібен пропатчений драйвер для майнінгових карт.",
                            "Games cannot render on it. Usually the stock NVIDIA driver disabled 3D: a patched driver "
                            "for mining cards is needed."),
    "diag.f.gd_nv_pair.t": ("{model} поруч з {display}: для ігор не працює",
                            "{model} next to the {display}: doesn't work for games"),
    "diag.f.gd_nv_pair.d": ("Монітор на іншій NVIDIA, а драйвер дає майнінговій карті малювати лише з вбудованою Intel / "
                            "AMD (поруч з NVIDIA — тільки обчислення чи код 43). Монітор — на материнську плату, у BIOS "
                            "Primary Display = iGPU.",
                            "The monitor is on another NVIDIA card, and the driver lets a mining card render only with "
                            "Intel / AMD integrated graphics (next to NVIDIA: compute only or code 43). Move the monitor "
                            "to the motherboard and set Primary Display = iGPU in the BIOS."),
    "diag.f.gd_no_vulkan.t": ("Vulkan на {model} не знайдено", "No Vulkan on the {model}"),
    "diag.f.gd_no_vulkan.d": ("DXVK (DirectX 9 → Vulkan) і Zink без Vulkan не працюють. Перевстановіть пропатчений "
                              "драйвер з Vulkan.",
                              "DXVK (DirectX 9 → Vulkan) and Zink need Vulkan. Reinstall a patched driver with Vulkan."),
    "diag.f.gd_no_dx12.t": ("{model} не підтримала DirectX 12",
                            "The {model} did not accept DirectX 12"),
    "diag.f.gd_no_dx12.d": ("Ігри DirectX 12 і Mesa d3d12 на ній не запустяться; для OpenGL лишається Zink.",
                            "DirectX 12 games and Mesa d3d12 will not run on it; Zink remains for OpenGL."),
    "diag.f.gd_igpu_basic.t": ("Карта з монітором без драйвера ({name})",
                               "The card with the monitor has no driver ({name})"),
    "diag.f.gd_igpu_basic.d": ("Монітор підключено до карти зі стандартним драйвером Microsoft: кадри з майнінгової "
                               "карти виводяться повільно. Встановіть для неї драйвер Intel / AMD.",
                               "The monitor is on a card running the basic Microsoft driver: frames from the mining card "
                               "are shown slowly. Install the Intel / AMD driver for it."),
    "diag.f.gd_vram_small.t": ("{model}: DirectX бачить лише {mb} МБ відеопам'яті",
                               "{model}: DirectX sees only {mb} MB of VRAM"),
    "diag.f.gd_vram_small.d": ("У P106-100 — 6 ГБ. Можливо, це інша модифікація карти або драйвер працює неправильно.",
                               "A P106-100 has 6 GB. It may be another variant of the card, or the driver misbehaves."),

    # ── P106 Driver Analyzer ──
    "gd.pci.t": ("{model}: визначено за ідентифікатором PCI",
                 "{model}: identified by PCI ID"),
    "gd.pci.d": ("", ""),
    "gd.pci_name.t": ("{model} (за PCI ID) — драйвер називає її «{name}»",
                      "{model} (by PCI ID) — the driver calls it “{name}”"),
    "gd.pci_name.d": ("Так працюють пропатчені драйвери для майнінгових карт — це нормально. OptimaX орієнтується на "
                      "PCI ID, а не на назву.",
                      "That is how patched drivers for mining cards work — it's fine. OptimaX goes by the PCI ID, not "
                      "the name."),
    "gd.no_dxgi.t": ("DirectX не бачить {model}", "DirectX does not see the {model}"),
    "gd.no_dxgi.d": ("Без пропатченого драйвера 3D на майнінговій карті вимкнено — ігри не зможуть на ній малювати. "
                     "Драйвер з nvidia.com не встановлюйте: він вимикає 3D.",
                     "Without a patched driver 3D is disabled on a mining card — games cannot render on it. Don't "
                     "install the nvidia.com driver: it disables 3D."),
    "gd.nv_pair.t": ("{model} поруч з {display}: для ігор не працює",
                     "{model} next to the {display}: doesn't work for games"),
    "gd.nv_pair.d": ("Офіційний драйвер NVIDIA дає майнінговій карті малювати лише разом з вбудованою графікою Intel / "
                     "AMD. Поруч з іншою NVIDIA вона працює тільки для обчислень (TCC), а в режимі WDDM драйвер зупиняє її "
                     "з кодом 43; EnableMsHybrid цього не змінює. Підключіть монітор до материнської плати, у BIOS — "
                     "Primary Display = iGPU; другу NVIDIA можна вийняти.",
                     "The official NVIDIA driver lets a mining card render only together with Intel / AMD integrated "
                     "graphics. Next to another NVIDIA card it works for compute only (TCC), and in WDDM mode the driver "
                     "stops it with code 43; EnableMsHybrid doesn't change that. Connect the monitor to the motherboard, "
                     "set Primary Display = iGPU in the BIOS; the second NVIDIA card can come out."),
    "gd.dx12.t": ("DirectX 12: так", "DirectX 12: yes"),
    "gd.dx12.d": ("", ""),
    "gd.no_dx12.t": ("DirectX 12 на карті не створюється",
                     "DirectX 12 cannot be created on the card"),
    "gd.no_dx12.d": ("Ігри DirectX 12 і Mesa d3d12 не працюватимуть; для OpenGL виберіть Zink.",
                     "DirectX 12 games and Mesa d3d12 won't work; choose Zink for OpenGL."),
    "gd.vulkan.t": ("Vulkan {api}, драйвер {driver}", "Vulkan {api}, driver {driver}"),
    "gd.vulkan.d": ("", ""),
    "gd.no_vulkan.t": ("Vulkan на майнінговій карті не знайдено",
                       "No Vulkan on the mining card"),
    "gd.no_vulkan.d": ("DXVK і Zink без нього не працюють — режими DXVK і Zink недоступні. Перевстановіть драйвер з "
                       "Vulkan.",
                       "DXVK and Zink need it — those modes are unavailable. Reinstall a driver with Vulkan."),
    "gd.vram_small.t": ("DirectX бачить лише {mb} МБ відеопам'яті",
                        "DirectX sees only {mb} MB of VRAM"),
    "gd.vram_small.d": ("У P106-100 — 6 ГБ.", "A P106-100 has 6 GB."),
    "gd.igpu_basic.t": ("Карта з монітором без драйвера ({name})",
                        "The card with the monitor has no driver ({name})"),
    "gd.igpu_basic.d": ("Монітор на карті зі стандартним драйвером Microsoft: кадри виводяться повільно. Встановіть "
                        "для неї драйвер Intel / AMD.",
                        "The monitor is on a card running the basic Microsoft driver: frames are shown slowly. Install "
                        "the Intel / AMD driver for it."),
    "gd.display.t": ("Монітор: {name}", "Monitor: {name}"),
    "gd.display.d": ("", ""),
    "gd.no_display.t": ("Карту з монітором DirectX не знайшов",
                        "DirectX found no adapter with a monitor"),
    "gd.no_display.d": ("Так буває з віддаленим робочим столом або без драйвера вбудованої графіки.",
                        "This happens with Remote Desktop or without an integrated GPU driver."),
    "gd.multi_nv.t": ("Карт NVIDIA: {n}", "NVIDIA cards: {n}"),
    "gd.multi_nv.d": ("Майнінговою вважається та, що без виходів.",
                      "The one without outputs is treated as the mining card."),
    "gd.probe_err.t": ("Перевірка DirectX / Vulkan завершилася з помилкою",
                       "The DirectX / Vulkan check failed"),
    "gd.probe_err.d": ("{err} — якщо повторюється, драйвер працює нестабільно.",
                       "{err} — if it repeats, the driver is unstable."),
    "gd.title": ("Аналізатор карти: PCIe і пам'ять", "Card analyzer: PCIe and memory"),
    "gd.sub": ("Запустіть гру й натисніть «Виміряти»: 10 секунд показників NVIDIA — лінія PCIe під навантаженням, "
               "відеопам'ять, температура, частота й споживання.",
               "Start a game and press Measure: 10 seconds of NVIDIA metrics — PCIe link under load, VRAM, temperature, "
               "clock and power."),
    "gd.measure": ("Виміряти", "Measure"),
    "gd.measuring": ("Вимірюю… {s} с", "Measuring… {s} s"),
    "gd.no_nvml": ("Показники NVIDIA (NVML) недоступні: драйвер без nvml.dll.",
                   "NVIDIA metrics (NVML) are unavailable: the driver has no nvml.dll."),
    "gd.pcie_t": ("Лінія PCIe", "PCIe link"),
    "gd.pcie_d": ("Під навантаженням: PCIe {gen}.0 x{width} (карта вміє {mgen}.0 x{mwidth}). Трафік ~{mbps} з ~{link} "
                  "МБ/с ({share}%).",
                  "Under load: PCIe gen {gen} x{width} (the card supports gen {mgen} x{mwidth}). Traffic ~{mbps} of "
                  "~{link} MB/s ({share}%)."),
    "gd.pcie_idle": ("Зараз PCIe {gen}.0 x{width} (карта вміє {mgen}.0 x{mwidth}). У простої карта знижує покоління — "
                     "для висновку запустіть гру й виміряйте ще раз.",
                     "Now PCIe gen {gen} x{width} (the card supports gen {mgen} x{mwidth}). Idle cards drop the "
                     "generation — start a game and measure again."),
    "gd.mem_t": ("Відеопам'ять і датчики", "VRAM and sensors"),
    "gd.mem_d": ("{used} з {total} ГБ · {temp} °C · {clock} МГц · {power} Вт",
                 "{used} of {total} GB · {temp} °C · {clock} MHz · {power} W"),

    # ── Shader Cache Manager ──
    "shc.title": ("Кеш шейдерів", "Shader cache"),
    "sc.wait": ("Рахую…", "Counting…"),
    "sc.summary": ("{mb} МБ у {n} папках (DirectX, NVIDIA, Intel, AMD, Mesa).",
                   "{mb} MB in {n} folders (DirectX, NVIDIA, Intel, AMD, Mesa)."),
    "sc.clear": ("Очистити з резервною копією", "Clear with backup"),
    "sc.restore": ("Відновити копію", "Restore backup"),
    "sc.backup": ("Резервна копія від {when}, {mb} МБ", "Backup from {when}, {mb} MB"),
    "sc.clear_q": ("Кеш перенесеться в резервну копію (одну, останню), і драйвер створить його заново: перші запуски "
                   "ігор будуть із фризами компіляції. Файли, зайняті запущеною грою, лишаться. Очищати варто, лише "
                   "якщо кеш пошкоджений або гра показує артефакти після оновлення драйвера.",
                   "The cache moves into a backup (one, the latest) and the driver rebuilds it: the first game launches "
                   "will stutter while compiling. Files held by a running game stay. Clear it only if the cache is "
                   "damaged or a game shows artefacts after a driver update."),
    "sc.restore_q": ("Повернути кеш із резервної копії? Файли, які драйвер уже створив заново, не перезаписуються.",
                     "Restore the cache from the backup? Files the driver has already rebuilt are not overwritten."),
    "sc.cleared": ("Кеш шейдерів у резервній копії: {n} файлів, {mb} МБ (зайнятих пропущено: {skipped}).",
                   "Shader cache backed up: {n} files, {mb} MB (skipped in use: {skipped})."),
    "sc.restored": ("Відновлено файлів: {n} (новіших не чіпали: {kept}).",
                    "Restored files: {n} (newer ones kept: {kept})."),
    "sc.a.damaged.t": ("Порожніх файлів у кеші: {n}", "Empty files in the cache: {n}"),
    "sc.a.damaged.d": ("Так буває після аварійного завершення гри чи драйвера. Якщо гра показує артефакти або вилітає "
                       "на завантаженні — очистіть кеш (з резервною копією).",
                       "This happens after a game or driver crash. If a game shows artefacts or crashes while loading, "
                       "clear the cache (with backup)."),
    "sc.a.driver.t": ("Драйвер оновлено: {old} → {new}",
                      "Driver updated: {old} → {new}"),
    "sc.a.driver.d": ("Перші запуски ігор після оновлення — з фризами: шейдери компілюються заново. Це мине саме; "
                      "очищення кешу тут не допомагає.",
                      "The first game launches after an update stutter while shaders recompile. It passes by itself; "
                      "clearing the cache does not help here."),
    "sc.a.huge.t": ("Кеш великий: {gb} ГБ", "The cache is large: {gb} GB"),
    "sc.a.huge.d": ("Це не шкодить продуктивності; очищайте, лише якщо бракує місця.",
                    "It doesn't hurt performance; clear it only if you need the space."),
    "sc.a.fine.t": ("Кеш у порядку ({mb} МБ)", "The cache looks fine ({mb} MB)"),
    "sc.a.fine.d": ("Очищати не потрібно: з кешем ігри завантажуються швидше й з меншими фризами.",
                    "No need to clear it: with the cache games load faster and stutter less."),
    "hint.shaders.t": ("Фризи компіляції шейдерів", "Shader compilation stutter"),
    "hint.shaders.d": ("Перші хвилини гри (або після оновлення драйвера чи гри) кадри можуть смикатися: шейдери "
                       "компілюються. Пограйте кілька хвилин — далі кадри з кешу. Не очищайте кеш шейдерів без потреби; "
                       "у Steam залиште ввімкненим «Попереднє кешування шейдерів».",
                       "In the first minutes of a game (or after a driver or game update) frames may hitch while shaders "
                       "compile. Play a few minutes — then they come from the cache. Don't clear the shader cache "
                       "needlessly; keep Steam's “Shader Pre-Caching” on."),

    # ── Game Booster 2.0 ──
    "g.profile": ("Профіль:", "Profile:"),
    "g.prof.custom": ("Свій", "Custom"),
    "g.prof.latency": ("Мінімальна затримка", "Lowest latency"),
    "g.prof.stable": ("Стабільний frametime", "Stable frametime"),
    "g.prof.tip": ("Мінімальна затримка — усі перемикачі й високий пріоритет гри на час режиму. Стабільний frametime — "
                   "без закриття фонових програм і без зміни пріоритету. Свій — перемикачі вище.",
                   "Lowest latency — every switch plus high game priority while the mode is on. Stable frametime — no "
                   "closing background apps and no priority change. Custom — the switches above."),
    "g.prof.locked": ("Задано профілем «{name}». Змініть перемикач — профіль стане «Свій».",
                      "Set by the “{name}” profile. Flip a switch to turn it into Custom."),
    "g.prof_set": ("Профіль режиму гри: {name}", "Game mode profile: {name}"),
    "g.prio_high": ("  · високий пріоритет процесу гри ({n})",
                    "  · high priority for the game process ({n})"),
    "g.opt.found": ("Вмикати й для ігор зі Steam, Epic, GOG, Ubisoft",
                    "Also for games from Steam, Epic, GOG, Ubisoft"),
    "g.opt.found.d": ("Автоматичний режим гри впізнає встановлені ігри без додавання в «Мої ігри» (список оновлюється "
                      "раз на добу).",
                      "Auto game mode recognises installed games without adding them to My games (the list refreshes "
                      "daily)."),
    "games.prof": ("Профіль: {name}", "Profile: {name}"),
    "games.prof.global": ("як загальний", "as global"),
    "games.prof.tip": ("Профіль режиму гри саме для цієї гри: коли режим гри вмикається автоматично через неї.",
                       "A game-mode profile just for this game: used when game mode turns on automatically for it."),

    # ── блокування твіків ──
    "block.mining_display": ("Не для ПК з майнінговою картою: справжній повноекранний режим можливий лише на карті з "
                             "монітором, тож гра перейшла б на вбудовану графіку.",
                             "Not for PCs with a mining card: exclusive fullscreen only works on the card with the "
                             "monitor, so games would move to the integrated GPU."),
    # ── «Чому лагає?»: нові показники й історія ──
    "diag.s.fps": ("FPS (середній)", "FPS (average)"),
    "diag.s.stutter": ("Фризів / хв", "Stutters / min"),
    "diag.s.pcie": ("PCIe під навантаженням", "PCIe under load"),
    "diag.s.power": ("Споживання GPU", "GPU power"),
    "diag.s.render": ("Малює", "Renders on"),
    "diag.render.mining": ("майнінгова карта", "mining card"),
    "diag.render.igpu": ("вбудована графіка", "integrated GPU"),
    "diag.render.warp": ("процесор (WARP)", "CPU (WARP)"),
    "hist.title": ("Історія замірів", "Measurement history"),
    "hist.note": ("Останні заміри «Чому лагає?»: що обмежувало FPS і на якій карті малювала гра.",
                  "Recent “Why lag?” runs: what limited FPS and which card rendered the game."),
    "hist.regress": ("{game}: {metric} просіли на {pct}% ({was} → {now}) порівняно з попередніми замірами. Що "
                     "змінилося з того часу — драйвер, оновлення гри, оптимізації?",
                     "{game}: {metric} dropped {pct}% ({was} → {now}) compared with earlier runs. What changed since — "
                     "driver, game update, optimizations?"),
    "hist.m.avg": ("середній FPS", "average FPS"),
    "hist.m.low1": ("1% low", "1% low"),
    "hist.when": ("Коли", "When"),
    "hist.game": ("Гра", "Game"),
    "hist.limit": ("Обмеження", "Limit"),
    "rep.gpu": ("Universal GPU Renderer", "Universal GPU Renderer"),
    "rep.gpu_probe": ("Карта: {gpu}, драйвер {driver}, DirectX 12: {dx12}, Vulkan: {vk}, монітор: {display}",
                      "Card: {gpu}, driver {driver}, DirectX 12: {dx12}, Vulkan: {vk}, monitor: {display}"),
    "rep.gpu_game": ("{game}: режим «{mode}», перевірка: {verdict}",
                     "{game}: “{mode}” mode, check: {verdict}"),

    # ── 7.1.1 ──
    "sc.link_skip": ("  ⚠ Пропущено (посилання чи шлях поза папками кешу): {path}",
                     "  ⚠ Skipped (a link or a path outside the cache folders): {path}"),
    "gb.fm_untrusted": ("FurMark лежить поза Program Files ({path}) — з правами адміністратора OptimaX його не "
                        "запускає: туди може писати будь-яка програма. Перевстановіть FurMark кнопкою «Встановити».",
                        "FurMark is outside Program Files ({path}) — OptimaX won't run it as administrator: any "
                        "program can write there. Reinstall FurMark with the Install button."),
    "gb.fm_exit": ("  ✗ FurMark завершився з кодом {rc}",
                   "  ✗ FurMark exited with code {rc}"),
    "gt.tune.wrong_gpu": ("Стрес-тест малювала інша відеокарта — про стабільність цієї він нічого не каже. Повернуто "
                          "заводські значення.",
                          "The stress test ran on another graphics card, so it says nothing about this one. Factory "
                          "values restored."),
    "hwc.f.nothing_tested": ("Пам'ять не вдалося виділити — перевірено 0 МБ. Закрийте програми й спробуйте ще раз.",
                             "Could not allocate memory — 0 MB tested. Close some programs and try again."),
    "hwc.f.disk_link": ("Папка {dir} у корені диска — посилання або створена іншим користувачем. Тест не запущено; "
                        "видаліть цю папку й повторіть.",
                        "The {dir} folder at the drive root is a link or was created by another user. The test did "
                        "not run; delete that folder and try again."),
}
