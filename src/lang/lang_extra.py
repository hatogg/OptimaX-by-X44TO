"""OptimaX — переклади нових розділів: діагностика, тест FPS, мережа, програми, місце на диску, драйвери,
сторож, пробний режим, розклад, гарячі клавіші, ноутбук, нові перевірки збірки."""

STRINGS = {
    # ── меню, одиниці, спільне ──
    "nav.diagnose": ("Діагностика", "Diagnostics"),
    "nav.network": ("Мережа", "Network"),
    "nav.apps": ("Програми", "Apps"),
    "u.ms": ("{v} мс", "{v} ms"),
    "u.hz": ("Гц", "Hz"),
    "u.sec_n": ("{n} с", "{n} s"),
    "busy.wait": ("Зачекайте — попередня перевірка ще триває",
                  "Please wait — the previous check is still running"),
    "e.on": ("увімкнено", "on"),
    "e.off": ("вимкнено", "off"),
    "e.win10_only": ("  · лише для Windows 10 — пропуск",
                     "  · Windows 10 only — skipped"),
    "need.win11": ("Лише для Windows 11.", "Windows 11 only."),
    "block.laptop": ("На ноутбуках не застосовується: заважає Windows перемикати живлення від батареї та режим "
                     "економії.",
                     "Not applied on laptops: it stops Windows from switching power on battery and battery "
                     "saver."),
    "svc.repair_t": ("Виправлення змін старіших версій",
                     "Fixing changes made by older versions"),
    "svc.repaired": ("Повернуто до ваших початкових значень: {n}. Старіші версії OptimaX змінювали служби виробника "
                     "ноутбука, очищення файлу підкачки та мобільний інтернет — це могло заважати. Перезавантажте ПК.",
                     "Restored to your original values: {n}. Older OptimaX versions changed laptop maker services, "
                     "page file clearing and mobile broadband setup, which could cause problems. Restart the PC."),
    "need.build": ("Потрібна Windows 10 версії {ver} або новіша — у вашій збірці цього параметра немає.",
                   "Needs Windows 10 version {ver} or later — your build doesn't have this setting."),
    "need.win10": ("Лише для Windows 10 — у Windows 11 цього елемента немає.",
                   "Windows 10 only — Windows 11 doesn't have this."),
    "need.wifi": ("Wi-Fi-адаптер не знайдено.", "No Wi-Fi adapter found."),
    "need.ethernet": ("Дротовий мережевий адаптер не знайдено.",
                      "No wired network adapter found."),
    "e.mc_keep": ("  · {gb} ГБ пам'яті — стиснення лишаємо як є (корисне, але не критичне)",
                  "  · {gb} GB of RAM — leaving memory compression as is (useful, not critical)"),
    "e.mc_already": ("  · стиснення пам'яті вже {state}",
                     "  · memory compression is already {state}"),
    "e.mc_set": ("  · {gb} ГБ пам'яті → стиснення {state}",
                 "  · {gb} GB of RAM → compression {state}"),
    "e.audio_fx": ("  · покращення звуку вимкнено для пристроїв: {n}",
                   "  · audio enhancements turned off for devices: {n}"),
    "e.audio_denied": ("  ⚠ {n} пристр. захищені Windows — вимкніть «Покращення звуку» вручну: Параметри → Звук → "
                       "пристрій → Покращення звуку",
                       "  ⚠ {n} device(s) are protected by Windows — turn off Audio enhancements manually: "
                       "Settings → Sound → device → Audio enhancements"),
    "e.shaders_note": ("  · ігри перезберуть шейдери під час першого запуску — це нормально",
                       "  · games will rebuild shaders on first launch — that's normal"),
    "fix.booster": ("Увімкнути", "Turn on"),
    "act.fu_shaders.t": ("Очистити кеш шейдерів", "Clear shader cache"),
    "act.fu_shaders.d": ("DirectX, NVIDIA, AMD та Intel. Лікує фризи й артефакти після оновлення драйвера; перший "
                         "запуск ігор буде трохи довшим.",
                         "DirectX, NVIDIA, AMD and Intel. Fixes stutters and artifacts after a driver update; the "
                         "first game launch takes a bit longer."),
    "g.opt.dnd": ("Не турбувати", "Do not disturb"),
    "g.opt.dnd.d": ("Сповіщення Windows не спливають поверх гри.",
                    "Windows notifications don't pop up over the game."),
    "g.opt.prio_all": ("Високий пріоритет усім іграм", "High priority for all games"),
    "g.opt.prio_all.d": ("Ігри з «Бібліотеки» й знайдені в Steam / Epic / GOG / Ubisoft отримують високий пріоритет "
                         "процесора й диска одразу під час запуску — це робить сама Windows (Image File Execution "
                         "Options), навіть коли OptimaX закритий. Допомагає, коли поруч працюють важкі фонові "
                         "програми; самого FPS не додає. Через журнал, вимкнення — відкат.",
                         "Games from the Library and those found in Steam / Epic / GOG / Ubisoft get high CPU and disk "
                         "priority right at launch — Windows itself does it (Image File Execution Options), even "
                         "with OptimaX closed. Helps when heavy background apps run alongside; adds no FPS by "
                         "itself. Through the journal; turning it off rolls back."),
    "g.prio_all.done": ("Високий пріоритет: ігор додано — {added}, прибрано — {removed}",
                        "High priority: games added — {added}, removed — {removed}"),
    "g.prio_all.none": ("Ігор для високого пріоритету не знайдено — додайте їх у «Бібліотеку»",
                        "No games for high priority — add them to the Library"),
    "g.opt.balance_always": ("Балансувальник фону завжди", "Background balancer always"),
    "g.opt.balance_always.d": ("І поза режимом гри: коли процесор зайнятий понад 60 %, фонова програма, що забирає "
                               "понад 15 % усього процесора, тимчасово отримує нижчий пріоритет (на Windows 11 — ще й режим "
                               "ефективності). Активна програма (з усіма її процесами) не чіпається; заспокоїлась — усе повертається.",
                               "Outside game mode too: when the CPU is over 60 % busy, a background app taking over "
                               "15 % of the whole CPU temporarily gets a lower priority (plus efficiency mode on Windows 11). The active "
                               "app (all its processes) is never touched; once it calms down, everything is restored."),
    "g.opt.balance": ("Балансувальник фону", "Background balancer"),
    "g.opt.balance.d": ("Програма, що раптово забирає процесор, тимчасово отримує нижчий пріоритет.",
                        "An app that suddenly hogs the CPU temporarily gets a lower priority."),
    "g.dnd": ("  · сповіщення приглушено до кінця гри",
              "  · notifications muted until the game ends"),
    "g.opt_enabled": ("Увімкнено: {opt}", "Turned on: {opt}"),
    "bal.lowered": ("⚖ {name}: пріоритет знижено ({pct}% процесора)",
                    "⚖ {name}: priority lowered ({pct}% CPU)"),
    "bal.restored": ("⚖ {name}: пріоритет повернуто", "⚖ {name}: priority restored"),
    "bal.restore_fail": ("⚖ {name}: пріоритет не вдалося повернути",
                         "⚖ {name}: couldn't restore the priority"),
    "games.opt.cores": ("Ядра", "Cores"),
    "games.opt.cores.tip": ("Прив'язати гру до найкращих ядер цього процесора.",
                            "Pin the game to this CPU's best cores."),
    "games.opt.cores.tip.vcache": ("Гра працюватиме на кристалі з 3D V-Cache — так, як задумала AMD, але без Game Bar.",
                                   "The game runs on the 3D V-Cache die — the way AMD intended, without Game Bar."),
    "games.opt.cores.tip.pcores": ("Гра працюватиме лише на продуктивних P-ядрах, без енергоефективних E-ядер.",
                                   "The game runs only on performance P-cores, not efficiency E-cores."),
    "games.opt.cores.tip.numa": ("Гра працюватиме на одному процесорі (NUMA-вузлі) — без затримок між сокетами.",
                                 "The game runs on one CPU (NUMA node) — no cross-socket latency."),
    "games.opt.cores.na": ("Для цього процесора не потрібно: усі ядра однакові.",
                           "Not needed for this CPU: all cores are equal."),
    "games.cores_on": ("Під час запуску гра отримає {mode}",
                       "On launch the game will get {mode}"),
    "games.cores_off": ("Гра працюватиме на всіх ядрах",
                        "The game will use all cores"),
    "cores.mode.vcache": ("ядра з 3D V-Cache", "3D V-Cache cores"),
    "cores.mode.pcores": ("P-ядра", "P-cores"),
    "cores.mode.numa": ("ядра першого процесора", "first-CPU cores"),
    "cores.applied": ("⚙ {game}: {mode} (логічні {cpus})",
                      "⚙ {game}: {mode} (logical {cpus})"),
    "cores.failed": ("⚠ {game}: не вдалося змінити ядра (можливо, блокує античит)",
                     "⚠ {game}: couldn't change cores (an anti-cheat may block it)"),
    "wz.ms.copilot": ("Copilot і функції AI", "Copilot and AI features"),
    "wz.ms.copilot.d": ("Користуюся Copilot, Recall або AI у Paint і Блокноті.",
                        "I use Copilot, Recall or AI in Paint and Notepad."),

    # ── нові розділи оптимізації ──
    "grp.ai": ("Windows 11: AI і реклама", "Windows 11: AI and ads"),
    "grp.ai.d": ("Copilot, Recall, Click to Do, AI у програмах, рекомендації в «Пуск», поради, Bing у пошуку.",
                 "Copilot, Recall, Click to Do, AI in apps, Start recommendations, tips, Bing in search."),
    "grp.explorer": ("Провідник і панель завдань", "File Explorer and taskbar"),
    "grp.explorer.d": ("Класичне контекстне меню, швидкі папки, «Завершити завдання», менше зайвого в меню.",
                       "Classic context menu, fast folders, End task, less clutter in menus."),
    "grp.wu": ("Оновлення Windows", "Windows Update"),
    "grp.wu.d": ("Без підміни драйверів, без перезавантаження посеред роботи, пауза й фіксація версії.",
                 "No driver swaps, no restarts mid-work, pause and version lock."),
    "grp.audio": ("Звук", "Audio"),
    "grp.audio.d": ("Менша затримка звуку і без приглушення гри під час дзвінків.",
                    "Lower audio latency and no game ducking during calls."),

    # ── перегляд змін: пробний режим ──
    "rv.trial": ("Пробний режим", "Trial mode"),
    "rv.trial_d": ("Після перезавантаження OptimaX запитає, чи залишити зміни. Без відповіді за 2 хвилини — "
                   "усе повернеться як було.",
                   "After a restart OptimaX asks whether to keep the changes. No answer within 2 minutes — "
                   "everything goes back."),
    "trial.title": ("Пробний режим", "Trial mode"),
    "trial.active": ("Змін на пробу: {n}. Перезавантажте ПК, перевірте, як усе працює, — і вирішіть.",
        "Changes on trial: {n}. Restart, check how everything works, then decide."),
    "trial.decide": ("ПК перезавантажено. Залишити пробні зміни ({n}) чи повернути все як було?",
        "The PC has restarted. Keep the trial changes ({n}) or put everything back?"),
    "trial.ask_t": ("Пробний режим: залишити зміни?", "Trial mode: keep the changes?"),
    "trial.ask_d": ("Ви перезавантажили ПК після пробних змін ({n}). Якщо все працює добре — залиште їх. Якщо щось зламалося або стало гірше — поверніть. Без відповіді за 2 хвилини зміни відкотяться.",
        "You restarted after the trial changes ({n}). If everything works well, keep them. If something broke or got worse, roll back. With no answer in 2 minutes they're rolled back."),
    "trial.keep": ("Залишити зміни", "Keep changes"),
    "trial.revert": ("Відкотити", "Roll back"),
    "trial.started": ("  · пробний режим: зміни ({n}) відкотяться після перезавантаження, якщо їх не підтвердити",
        "  · trial mode: the changes ({n}) roll back after a restart unless confirmed"),
    "trial.kept": ("Зміни залишено", "Changes kept"),
    "trial.left": ("  ⚠ не відкотилося змін: {n}. Пробний режим лишається — відкотіть їх ще раз",
                   "  ⚠ {n} change(s) were not rolled back. Trial mode stays on — roll them back again"),
    "trial.reverted": ("Пробні зміни відкочено", "Trial changes rolled back"),

    # ── сторож налаштувань ──
    "guard.title": ("Сторож налаштувань", "Settings guard"),
    "guard.sub": ("Оновлення Windows іноді повертають рекламу, Copilot чи телеметрію. Сторож помічає це й пропонує "
                  "застосувати знову — з тими самими резервними копіями.",
                  "Windows updates sometimes bring back ads, Copilot or telemetry. The guard notices and offers to "
                  "re-apply — keeping the same backups."),
    "guard.enable": ("Перевіряти після оновлень Windows і кожні 6 годин",
                     "Check after Windows updates and every 6 hours"),
    "guard.check": ("Перевірити зараз", "Check now"),
    "guard.never": ("Ще не перевіряли.", "Not checked yet."),
    "guard.state_ok": ("Остання перевірка: {when} · Windows {os} · усі зміни на місці.",
                       "Last check: {when} · Windows {os} · all changes in place."),
    "guard.state_bad": ("Остання перевірка: {when} · Windows {os} · повернуто налаштувань: {n}.",
                        "Last check: {when} · Windows {os} · settings reverted: {n}."),
    "guard.reapply": ("Застосувати знову", "Re-apply"),
    "guard.reapply_n": ("Застосувати знову ({n})", "Re-apply ({n})"),
    "guard.found": ("Windows повернула налаштування: {n}",
        "Settings reverted by Windows: {n}"),
    "guard.clean": ("Сторож: усі зміни на місці", "Guard: all changes in place"),
    "guard.on": ("Сторож увімкнено", "Guard on"),
    "guard.off": ("Сторож вимкнено", "Guard off"),
    "guard.banner_t": ("Оновлення Windows повернуло налаштування ({n})",
        "A Windows update reverted settings ({n})"),
    "guard.banner_d": ("Наприклад, рекламу чи Copilot. Можна застосувати їх знову одним кліком.",
                       "Such as ads or Copilot. You can re-apply them in one click."),
    "guard.details": ("Що саме", "Details"),
    "guard.restore_t": ("Більшість змін OptimaX уже не діють ({n})",
                        "Most OptimaX changes are no longer in effect ({n})"),
    "guard.restore_d": ("Так буває після відновлення системи. Якщо ви відновлювали систему через проблему, не "
                        "застосовуйте їх знову — краще забути ці записи.",
                        "This happens after a System Restore. If you restored the system because of a problem, don't "
                        "re-apply them; forget these records instead."),
    "guard.forget": ("Забути ці зміни", "Forget these changes"),
    "guard.forget_q": ("Забути змін: {n}?", "Forget {n} change(s)?"),
    "guard.forget_d": ("Записи зникнуть із журналу змін. Систему це не змінює: ці налаштування вже такі, як до OptimaX.",
                       "The records leave the change log. The system isn't touched: these settings are "
                       "already as they were before OptimaX."),
    "guard.forgotten": ("Забуто змін: {n}", "Forgot {n} change(s)"),

    # ── обслуговування за розкладом ──
    "sched.title": ("Обслуговування за розкладом", "Scheduled maintenance"),
    "sched.sub": ("Раз на тиждень OptimaX тихо прибирає тимчасові файли та звіти про збої і перевіряє сторожем, "
                  "чи не повернула Windows налаштування. Без перезавантажень і вікон.",
                  "Once a week OptimaX quietly clears temp files and crash reports and runs the guard to see if "
                  "Windows reverted settings. No restarts, no windows."),
    "sched.enable": ("Щотижневе обслуговування", "Weekly maintenance"),
    "sched.day": ("День", "Day"),
    "sched.hour": ("Час", "Time"),
    "sched.run_now": ("Запустити зараз", "Run now"),
    "sched.never": ("Ще не запускалося.", "Hasn't run yet."),
    "sched.last": ("Останній раз: {when} · звільнено {mb} МБ · повернутих налаштувань: {n}.",
                   "Last run: {when} · freed {mb} MB · reverted settings: {n}."),
    "sched.on": ("Обслуговування: щотижня, {day} о {hour}:00",
                 "Maintenance: weekly, {day} at {hour}:00"),
    "sched.off": ("Обслуговування за розкладом вимкнено",
                  "Scheduled maintenance off"),
    "maint.start": ("[►] Обслуговування: тимчасові файли, звіти про збої, перевірка налаштувань",
                    "[►] Maintenance: temp files, crash reports, settings check"),
    "maint.done": ("  ✓ обслуговування завершено", "  ✓ maintenance finished"),
    "day.0": ("Пн", "Mon"), "day.1": ("Вт", "Tue"), "day.2": ("Ср", "Wed"),
    "day.3": ("Чт", "Thu"), "day.4": ("Пт", "Fri"), "day.5": ("Сб", "Sat"),
    "day.6": ("Нд", "Sun"),

    # ── гарячі клавіші ──
    "hk.title": ("Гарячі клавіші", "Hotkeys"),
    "hk.sub": ("Працюють у будь-якій програмі, навіть коли OptimaX згорнутий у трей.",
               "Work in any app, even when OptimaX is minimized to the tray."),
    "hk.enable": ("Увімкнути гарячі клавіші", "Enable hotkeys"),
    "hk.boost": ("Увімкнути або вимкнути режим гри", "Toggle game mode"),
    "hk.clean": ("Очистити оперативну пам'ять", "Clean RAM"),
    "hk.on": ("Гарячі клавіші увімкнено", "Hotkeys on"),
    "hk.off": ("Гарячі клавіші вимкнено", "Hotkeys off"),
    "hk.busy": ("Ці клавіші вже зайняті іншою програмою: {keys}",
                "These keys are already taken by another app: {keys}"),

    # ── «Чому лагає?» ──
    "diag.sub": ("Що саме гальмує в грі, чи допомогли оптимізації і чому впав чи завис ПК.",
                 "What exactly slows your game down, whether tweaks helped, and why the PC crashed or froze."),
    "diag.title": ("Чому лагає?", "Why is it lagging?"),
    "diag.text": ("OptimaX стежить за процесором, відеокартою, пам'яттю, диском і температурами, поки ви граєте, "
                  "а потім пояснює простими словами, що саме заважає.",
                  "OptimaX watches the CPU, GPU, memory, disk and temperatures while you play, then explains in "
                  "plain words what is holding you back."),
    "diag.step1": ("Запустіть гру, яка лагає", "Launch the game that lags"),
    "diag.step2": ("Натисніть «Почати» тут", "Press Start here"),
    "diag.step3": ("Грайте як зазвичай — гру визначимо за активним вікном",
                   "Play as usual — the game is detected from the active window"),
    "diag.duration": ("Тривалість:", "Duration:"),
    "diag.start": ("Почати діагностику", "Start diagnostics"),
    "diag.collecting": ("Збираю показники… залишилось {s} с. Перейдіть у гру.",
                        "Collecting data… {s} s left. Switch to the game."),
    "diag.analyzing": ("Аналізую…", "Analyzing…"),
    "diag.done_log": ("  ✓ зібрано замірів: {n}, гра: {game}",
                      "  ✓ samples collected: {n}, game: {game}"),
    "diag.ready": ("Діагностику завершено — результат нижче",
                   "Diagnostics finished — see the results below"),
    "diag.result": ("Результат", "Result"),
    "diag.head": ("Гра: {game} · замірів: {n}", "Game: {game} · samples: {n}"),
    "diag.game_unknown": ("не визначено", "not detected"),
    "diag.s.cpu": ("Процесор (середнє)", "CPU (average)"),
    "diag.s.core": ("Найзавантаженіше ядро", "Busiest core"),
    "diag.s.gpu": ("Відеокарта", "GPU"),
    "diag.s.ram": ("Вільна пам'ять", "Free RAM"),
    "diag.s.vram": ("Відеопам'ять", "VRAM"),
    "diag.s.disk": ("Диск зайнятий", "Disk busy"),
    "diag.s.temp": ("Температура (макс.)", "Temperature (max)"),
    "diag.s.gpu_t": ("Відеокарта (макс.)", "GPU temp (max)"),
    "diag.s.bg": ("Фонові процеси", "Background apps"),
    "diag.f.thermal.t": ("Перегрів: до {t}°C, система знижує частоту",
                         "Overheating: up to {t}°C, the system is throttling"),
    "diag.f.thermal.d": ("Процесор працює лише на {pct}% можливої частоти, щоб не перегрітися. Почистіть систему "
                         "охолодження від пилу, замініть термопасту, для ноутбука — підставка з вентилятором.",
                         "The CPU runs at only {pct}% of its possible clock to avoid overheating. Clean the cooler, "
                         "replace the thermal paste; for a laptop, use a cooling pad."),
    "diag.f.gpu_hot.t": ("Відеокарта гріється до {t}°C", "GPU reaches {t}°C"),
    "diag.f.gpu_hot.d": ("На такій температурі карта скидає частоти. Перевірте вентилятори й обдув корпусу, "
                         "налаштуйте криву кулерів в MSI Afterburner.",
                         "At this temperature the card lowers clocks. Check fans and case airflow; set a fan curve "
                         "in MSI Afterburner."),
    "diag.f.power_limit.t": ("Процесор обмежено живленням ({pct}%)",
                             "CPU is power-limited ({pct}%)"),
    "diag.f.power_limit.d": ("Не через нагрів, а через план живлення або роботу від батареї. Увімкніть максимальну "
                             "продуктивність і грайте від розетки.",
                             "Not heat — the power plan or running on battery. Turn on maximum performance and play "
                             "plugged in."),
    "diag.f.ram.t": ("Бракує оперативної пам'яті: вільно {free} з {total} ГБ",
                     "Not enough RAM: {free} of {total} GB free"),
    "diag.f.ram.d": ("Гра підвантажує дані з диска — звідси фризи. Закрийте браузер і зайві програми, увімкніть "
                     "чистильник пам'яті в «Іграх», а надовго допоможе більше пам'яті.",
                     "The game is paging to disk — that causes stutters. Close the browser and extra apps, turn on "
                     "the memory cleaner in Games; long-term, add more RAM."),
    "diag.f.vram.t": ("Закінчується відеопам'ять: {used} з {total} ГБ",
                      "Running out of VRAM: {used} of {total} GB"),
    "diag.f.vram.d": ("Знизьте якість текстур на один рівень — це прибирає фризи майже без втрати картинки.",
                      "Lower texture quality by one step — it removes stutters with almost no visual loss."),
    "diag.f.bg_hog.t": ("{name} забирає {pct}% процесора",
                        "{name} uses {pct}% of the CPU"),
    "diag.f.bg_hog.d": ("Фонова програма конкурує з грою. Закрийте її або увімкніть балансувальник фону в режимі "
                        "гри — він тимчасово знизить їй пріоритет.",
                        "A background app competes with the game. Close it or turn on the background balancer in "
                        "game mode — it lowers that app's priority for a while."),
    "diag.f.disk.t": ("Диск завантажений на {pct}%", "Disk is {pct}% busy"),
    "diag.f.disk.d": ("Гра чекає на диск. На HDD це головна причина фризів — перенесіть гру на SSD. Також "
                      "перевірте, чи не качаються оновлення.",
                      "The game waits for the disk. On an HDD this is the main cause of stutters — move the game "
                      "to an SSD. Also check for downloads in progress."),
    "diag.f.cpu_bound.t": ("Упор у процесор: відеокарта завантажена лише на {gpu}%",
                           "CPU-bound: the GPU is only {gpu}% busy"),
    "diag.f.cpu_bound.d": ("Процесор у середньому {cpu}%, найзавантаженіше ядро {core}%. Знизьте налаштування, що "
                           "вантажать процесор (дальність промальовки, натовпи, тіні), увімкніть режим гри й "
                           "«Ядра» для гри.",
                           "CPU averages {cpu}%, busiest core {core}%. Lower CPU-heavy settings (view distance, "
                           "crowds, shadows), turn on game mode and Cores for the game."),
    "diag.f.gpu_bound.t": ("Відеокарта працює на {gpu}% — так і має бути",
                           "The GPU runs at {gpu}% — as it should"),
    "diag.f.gpu_bound.d": ("Система не гальмує відеокарту. Більше FPS дадуть нижча роздільність, DLSS/FSR/XeSS або "
                           "простіші налаштування графіки.",
                           "Nothing holds the GPU back. For more FPS use a lower resolution, DLSS/FSR/XeSS or lighter "
                           "graphics settings."),
    "diag.f.none.t": ("Явних проблем не знайдено", "No obvious problems found"),
    "diag.f.none.d": ("Ні перегріву, ні нестачі пам'яті, ні фонових програм. Якщо гра все одно смикається — "
                      "зробіть тест FPS нижче й перевірте мережу на сторінці «Мережа».",
                      "No overheating, memory shortage or background apps. If the game still stutters, run the FPS "
                      "test below and check the Network page."),

    # ── тест FPS ──
    "fps.title": ("Тест FPS «до і після»", "Before/after FPS test"),
    "fps.sub": ("Замір середнього FPS, 1% і 0.1% low та фризів через PresentMon (відкритий інструмент Intel). "
                "Покаже, чи справді допомогли оптимізації.",
                "Measures average FPS, 1% and 0.1% lows and stutters with PresentMon (Intel's open-source tool). "
                "Shows whether the tweaks actually helped."),
    "fps.pm_ok": ("PresentMon знайдено.", "PresentMon found."),
    "fps.pm_missing": ("Потрібен PresentMon (≈5 МБ, офіційний реліз на GitHub).",
                       "PresentMon is needed (≈5 MB, official GitHub release)."),
    "fps.get_pm": ("Завантажити PresentMon", "Download PresentMon"),
    "fps.get_pm_q": ("OptimaX завантажить консольну версію PresentMon з офіційної сторінки GameTechDev/PresentMon на "
                     "GitHub у папку даних програми.",
                     "OptimaX will download the console version of PresentMon from the official GameTechDev/PresentMon "
                     "GitHub page into its data folder."),
    "fps.download": ("Завантажити", "Download"),
    "fps.downloading": ("  · завантажую {name} ({mb} МБ)…",
                        "  · downloading {name} ({mb} MB)…"),
    "fps.downloaded": ("PresentMon готовий", "PresentMon is ready"),
    "fps.no_asset": ("У релізі немає консольної версії PresentMon",
                     "The release has no console PresentMon build"),
    "fps.bad_download": ("Файл завантажився не повністю", "The download is incomplete"),
    "fps.dl_fail_t": ("Не вдалося завантажити PresentMon", "Couldn't download PresentMon"),
    "fps.dl_fail_d": ("Відкрийте сторінку релізів, завантажте файл PresentMon-…-x64.exe і покладіть його в папку "
                      "tools поруч з OptimaX.",
                      "Open the releases page, download PresentMon-…-x64.exe and put it in a tools folder next to "
                      "OptimaX."),
    "fps.open_page": ("Відкрити сторінку", "Open page"),
    "fps.pick_game": ("Вибрати гру", "Choose a game"),
    "fps.game": ("Гра: {name}", "Game: {name}"),
    "fps.no_games": ("Додайте гру на сторінці «Ігри» або запустіть її — тоді вона з'явиться в списку.",
                     "Add a game on the Games page or launch it — then it appears in the list."),
    "fps.run_before": ("Замір «до»", "Measure before"),
    "fps.run_after": ("Замір «після»", "Measure after"),
    "fps.run_q": ("Запустіть {game} і зайдіть у звичну сцену (матч, локацію). Після «Почати» перейдіть у гру — "
                  "запис триватиме {s} с. Для чесного порівняння робіть заміри в одній і тій самій сцені.",
                  "Launch {game} and go to a typical scene (match, area). After Start, switch to the game — recording "
                  "lasts {s} s. For a fair comparison, measure in the same scene both times."),
    "fps.start": ("Почати", "Start"),
    "fps.recording": ("Записую кадри… залишилось {s} с", "Recording frames… {s} s left"),
    "fps.result_log": ("  ✓ середній FPS {avg}, 1% low {low}",
                       "  ✓ average FPS {avg}, 1% low {low}"),
    "fps.saved": ("Замір збережено: {avg} FPS", "Measurement saved: {avg} FPS"),
    "fps.no_pm": ("PresentMon не знайдено", "PresentMon not found"),
    "fps.no_frames": ("Немає кадрів від {exe} — гра запущена й не згорнута?",
                      "No frames from {exe} — is the game running and not minimized?"),
    "fps.before": ("До", "Before"),
    "fps.after": ("Після", "After"),
    "fps.avg": ("Середній FPS", "Average FPS"),
    "fps.stutters": ("Фризи", "Stutters"),
    "fps.legend": ("Час кадру, мс: сіре — «до», синє — «після». Нижче й рівніше — краще.",
                   "Frame time, ms: grey — before, blue — after. Lower and flatter is better."),
    "fps.hint": ("Зробіть замір «до», застосуйте оптимізації, перезавантажтеся й зробіть замір «після».",
                 "Measure before, apply tweaks, restart, then measure after."),
    "fps.v.better": ("Стало краще: FPS {avg}%, 1% low {low}%",
                     "Better: FPS {avg}%, 1% low {low}%"),
    "fps.v.same": ("Різниця в межах похибки: FPS {avg}%, 1% low {low}%",
                   "Within the margin of error: FPS {avg}%, 1% low {low}%"),
    "fps.v.worse": ("Стало гірше: FPS {avg}%, 1% low {low}% — можна відкотити зміни між замірами",
                    "Worse: FPS {avg}%, 1% low {low}% — you can roll back changes made between tests"),
    "fps.revert": ("Відкотити зміни між замірами", "Roll back changes between tests"),
    "fps.revert_q": ("Між замірами «до» і «після» застосовано змін: {n}. Повернути їх як було?",
        "Changes applied between the before and after tests: {n}. Roll them back?"),

    # ── звіт ──
    "rep.card": ("Звіт для форуму чи майстра", "Report for a forum or technician"),
    "rep.card_d": ("Залізо, перевірка збірки, застосовані зміни, остання діагностика, тести FPS і мережі — в одному "
                   "файлі. Без імені користувача й ключів.",
                   "Hardware, build check, applied changes, last diagnostics, FPS and network tests — in one file. "
                   "No user name or keys."),
    "rep.save": ("Зберегти звіт (HTML)", "Save report (HTML)"),
    "rep.copy": ("Скопіювати як текст", "Copy as text"),
    "rep.saved": ("Звіт збережено", "Report saved"),
    "rep.copied": ("Звіт скопійовано — вставте його в чат чи на форум",
                   "Report copied — paste it into a chat or forum"),
    "rep.title": ("звіт про систему", "system report"),
    "rep.spec": ("Залізо", "Hardware"),
    "rep.vendor": ("Виробник і модель", "Vendor and model"),
    "rep.wear": ("знос", "wear"),
    "rep.analysis": ("Аналіз", "Analysis"),
    "rep.applied": ("Застосовані зміни ({n})", "Applied changes ({n})"),
    "rep.none": ("немає", "none"),
    "rep.diag": ("Остання діагностика", "Last diagnostics"),
    "rep.game": ("Гра", "Game"),
    "rep.fps": ("Тести FPS", "FPS tests"),
    "rep.dns_best": ("Найшвидший DNS: {name}, {ms} мс", "Fastest DNS: {name}, {ms} ms"),
    "rep.bb": ("Bufferbloat: {grade} (пінг {idle} → {loaded} мс під навантаженням)",
               "Bufferbloat: {grade} (ping {idle} → {loaded} ms under load)"),

    # ── мережа ──
    "net.sub": ("Найшвидший DNS, пінг до регіонів ігрових серверів і стабільність каналу під навантаженням.",
                "Fastest DNS, ping to game-server regions and how stable your line is under load."),
    "net.dns.title": ("Найшвидший DNS", "Fastest DNS"),
    "net.dns.sub": ("DNS перетворює адреси сайтів і серверів на IP. Повільний DNS — довше відкриваються сайти, "
                    "лаунчери й підключення до матчів.",
                    "DNS turns site and server names into IPs. A slow DNS means slower sites, launchers and match "
                    "connections."),
    "net.dns.test": ("Перевірити DNS", "Test DNS"),
    "net.dns.doh": ("Шифрувати запити (DNS-over-HTTPS, Windows 11)",
                    "Encrypt lookups (DNS-over-HTTPS, Windows 11)"),
    "net.dns.restore": ("Повернути мій DNS", "Restore my DNS"),
    "net.dns.restored": ("DNS повернуто як було", "DNS restored"),
    "net.dns.testing": ("Перевіряю {name}…", "Testing {name}…"),
    "net.dns.result": ("  · {name}: {ms} мс, відповідей {ok}%",
                       "  · {name}: {ms} ms, {ok}% answered"),
    "net.dns.current": ("Ваш поточний DNS", "Your current DNS"),
    "net.dns.best": ("найшвидший", "fastest"),
    "net.dns.yours": ("зараз", "current"),
    "net.dns.ok": ("{pct}% відповідей", "{pct}% answered"),
    "net.dns.use": ("Увімкнути", "Use"),
    "net.dns.gain": ("{name} відповідає на {ms} мс швидше за ваш поточний DNS.",
                     "{name} answers {ms} ms faster than your current DNS."),
    "net.dns.tweak": ("DNS: {name}", "DNS: {name}"),
    "net.dns.set_iface": ("  · {alias}: DNS {ips}", "  · {alias}: DNS {ips}"),
    "net.dns.doh_on": ("  · DNS-over-HTTPS увімкнено (з резервом на звичайний DNS)",
                       "  · DNS-over-HTTPS on (falls back to plain DNS)"),
    "net.dns.applied": ("DNS {name} увімкнено", "{name} DNS is on"),
    "net.ping.title": ("Пінг до регіонів ігрових серверів", "Ping to game-server regions"),
    "net.ping.sub": ("Час з'єднання з дата-центрами, де стоять сервери більшості онлайн-ігор, плюс джитер (стрибки "
                     "пінгу) і втрати. Ігрові компанії зазвичай не відповідають на звичайний ping, тому міряємо через "
                     "TCP-з'єднання.",
                     "Connection time to data centers that host most online games, plus jitter and loss. Game "
                     "companies usually ignore plain ping, so we measure TCP connection time."),
    "net.ping.run": ("Виміряти", "Measure"),
    "net.ping.custom_ph": ("IP або адреса сервера (можна :порт)",
                           "Server IP or address (optional :port)"),
    "net.ping.custom": ("Пінг", "Ping"),
    "net.ping.testing": ("Вимірюю {name}…", "Measuring {name}…"),
    "net.ping.result": ("  · {name}: {avg} мс, джитер {jitter} мс, втрати {loss}%",
                        "  · {name}: {avg} ms, jitter {jitter} ms, loss {loss}%"),
    "net.ping.jl": ("джитер {j} мс · втрати {l}%", "jitter {j} ms · loss {l}%"),
    "net.ping.base": ("найближчий вузол", "nearest node"),
    "net.r.cloudflare": ("Cloudflare", "Cloudflare"),
    "net.r.google": ("Google", "Google"),
    "net.r.custom": ("Свій сервер", "Custom server"),
    "net.r.eu-central-1": ("Франкфурт", "Frankfurt"),
    "net.r.eu-north-1": ("Стокгольм", "Stockholm"),
    "net.r.eu-west-1": ("Ірландія", "Ireland"),
    "net.r.eu-west-2": ("Лондон", "London"),
    "net.r.eu-west-3": ("Париж", "Paris"),
    "net.r.eu-south-1": ("Мілан", "Milan"),
    "net.r.me-central-1": ("ОАЕ", "UAE"),
    "net.r.us-east-1": ("США, схід", "US East"),
    "net.r.us-west-2": ("США, захід", "US West"),
    "net.r.ap-southeast-1": ("Сінгапур", "Singapore"),
    "net.r.ap-northeast-1": ("Токіо", "Tokyo"),
    "net.r.sa-east-1": ("Сан-Паулу", "São Paulo"),
    "net.bb.title": ("Bufferbloat: пінг під навантаженням", "Bufferbloat: ping under load"),
    "net.bb.sub": ("Коли хтось вдома дивиться відео чи качає гру, пінг у вас може стрибати в рази. Тест "
                   "завантажує канал на ~10 секунд і дивиться, наскільки зростає затримка.",
                   "When someone at home streams or downloads, your ping can spike. The test loads your line for "
                   "~10 seconds and checks how much latency grows."),
    "net.bb.run": ("Почати тест (~15 с)", "Start test (~15 s)"),
    "net.bb.idle": ("Міряю пінг без навантаження…", "Measuring idle ping…"),
    "net.bb.loaded": ("Міряю пінг під час завантаження…",
                      "Measuring ping during a download…"),
    "net.bb.running": ("Тест триває…", "Testing…"),
    "net.bb.fail": ("Не вдалося виміряти — перевірте підключення до інтернету",
                    "Measurement failed — check your internet connection"),
    "net.bb.result": ("  ✓ оцінка {grade}: пінг {idle} → {loaded} мс (+{increase}), швидкість {mbps} Мбіт/с",
                      "  ✓ grade {grade}: ping {idle} → {loaded} ms (+{increase}), speed {mbps} Mbit/s"),
    "net.bb.line": ("Пінг {idle} мс у спокої → {loaded} мс під навантаженням (+{inc} мс). Швидкість ~{mbps} Мбіт/с.",
                    "Ping {idle} ms idle → {loaded} ms under load (+{inc} ms). Speed ~{mbps} Mbit/s."),
    "net.bb.tip_good": ("Канал тримає навантаження — можна грати, навіть коли вдома дивляться відео.",
                        "Your line handles load well — you can play while others stream."),
    "net.bb.tip_bad": ("Пінг сильно росте під навантаженням. Увімкніть у роутері SQM / Smart QoS / «пріоритет ігор» "
                       "або обмежте швидкість завантажень на ~90% від тарифу.",
                       "Ping rises a lot under load. Turn on SQM / Smart QoS / gaming priority in your router or cap "
                       "downloads at ~90% of your plan."),
    "net.tweaks_t": ("Мережеві оптимізації", "Network tweaks"),
    "net.tweaks_d": ("Nagle, буфери, енергозбереження адаптерів, Wi-Fi і Ethernet для ігор — у експертному меню.",
                     "Nagle, buffers, adapter power saving, Wi-Fi and Ethernet for gaming — in the expert menu."),
    "net.tweaks_btn": ("Відкрити розділ «Мережа»", "Open the Network section"),

    # ── програми ──
    "apps.sub": ("Оновлення всіх програм одним кліком і встановлення потрібного на нову систему — через winget, "
                 "без пошуку інсталяторів по сайтах.",
                 "Update all apps in one click and install essentials on a fresh system — via winget, no hunting "
                 "for installers."),
    "apps.no_winget": ("winget не знайдено", "winget not found"),
    "apps.no_winget_d": ("Встановіть «Інсталятор програм» (App Installer) з Microsoft Store — winget входить до нього.",
                         "Install App Installer from the Microsoft Store — winget comes with it."),
    "apps.get_winget": ("Відкрити Microsoft Store", "Open Microsoft Store"),
    "apps.upd": ("Оновлення програм", "App updates"),
    "apps.upd_d": ("Знайдемо застарілі версії встановлених програм і оновимо вибрані або всі.",
                   "Find outdated installed apps and update the selected ones or all of them."),
    "apps.check": ("Перевірити оновлення", "Check for updates"),
    "apps.checking": ("Перевіряю оновлення…", "Checking for updates…"),
    "apps.found_upd": ("  · знайдено оновлень: {n}", "  · updates found: {n}"),
    "apps.all_fresh": ("Усі програми оновлені.", "All apps are up to date."),
    "apps.upd_sel": ("Оновити вибрані", "Update selected"),
    "apps.upd_sel_n": ("Оновити вибрані ({n})", "Update selected ({n})"),
    "apps.upd_all": ("Оновити все", "Update all"),
    "apps.upd_title": ("Оновлення програм", "Updating apps"),
    "apps.inst": ("Встановити програми", "Install apps"),
    "apps.inst_d": ("Популярні програми для ігор і роботи з офіційних джерел. Встановлені вже позначено.",
                    "Popular apps for gaming and work from official sources. Installed ones are marked."),
    "apps.inst_state": ("Перевіряю, що вже встановлено…", "Checking what's installed…"),
    "apps.inst_found": ("Уже встановлено: {n} з {total}.",
                        "Already installed: {n} of {total}."),
    "apps.installed": ("Уже встановлено", "Already installed"),
    "apps.scan": ("Оновити список", "Refresh list"),
    "apps.install": ("Встановити вибрані", "Install selected"),
    "apps.install_n": ("Встановити вибрані ({n})", "Install selected ({n})"),
    "apps.inst_title": ("Встановлення програм", "Installing apps"),
    "apps.fail_code": ("  ✗ winget повернув код {rc}", "  ✗ winget returned code {rc}"),
    "apps.summary": (" Готово: успішно {ok}, з помилкою {fail}.",
                     " Done: {ok} succeeded, {fail} failed."),
    "apps.cat.games": ("Ігрові лаунчери", "Game launchers"),
    "apps.cat.chat": ("Спілкування", "Chat"),
    "apps.cat.browsers": ("Браузери", "Browsers"),
    "apps.cat.tools": ("Утиліти", "Utilities"),
    "apps.cat.hw": ("Залізо й моніторинг", "Hardware and monitoring"),
    "apps.cat.runtime": ("Бібліотеки для ігор", "Game runtimes"),

    # ── очищення: вкладки, місце на диску, драйвери ──
    "cl.tab.clean": ("Очищення", "Cleanup"),
    "cl.tab.disk": ("Що займає місце", "What uses space"),
    "cl.tab.drivers": ("Старі драйвери", "Old drivers"),
    "disk.title": ("Що займає місце", "What uses space"),
    "disk.sub": ("Найбільші папки й файли на диску — як у WizTree. Нічого не видаляє, лише показує.",
                 "The largest folders and files on a drive — like WizTree. Shows only, deletes nothing."),
    "disk.pick": ("Вибрати папку", "Choose folder"),
    "disk.scan": ("Сканувати", "Scan"),
    "disk.scanning": ("Сканую… файлів: {n} · {path}", "Scanning… files: {n} · {path}"),
    "disk.done": ("Готово: файлів {n}, разом {size}",
        "Done: {n} files, {size} total"),
    "disk.up": ("↑ Вгору", "↑ Up"),
    "disk.open": ("Відкрити в Провіднику", "Open in Explorer"),
    "disk.enter": ("Відкрити", "Open"),
    "disk.here": ("Файли в цій папці", "Files in this folder"),
    "disk.empty": ("Папка порожня або недоступна.", "The folder is empty or inaccessible."),
    "disk.files": ("Найбільші файли", "Largest files"),
    "disk.files_d": ("Часто це забуті архіви, образи дисків і записи відео.",
                     "Often forgotten archives, disk images and video recordings."),
    "drv.title": ("Старі версії драйверів", "Old driver versions"),
    "drv.sub": ("Після кожного оновлення драйвера Windows залишає попередню версію у сховищі драйверів. Особливо "
                "багато місця займають старі драйвери відеокарти.",
                "After every driver update Windows keeps the previous version in the driver store. Old GPU drivers "
                "take the most space."),
    "drv.find": ("Знайти старі драйвери", "Find old drivers"),
    "drv.searching": ("Шукаю в сховищі драйверів… (до хвилини)",
                      "Searching the driver store… (up to a minute)"),
    "drv.found": ("  · старих версій: {n}, разом {mb} МБ",
                  "  · old versions: {n}, {mb} MB total"),
    "drv.row": ("версія {ver} від {date} · {inf} ({orig})",
                "version {ver} from {date} · {inf} ({orig})"),
    "drv.none": ("Старих версій не знайдено — сховище в порядку.",
                 "No old versions found — the store is clean."),
    "drv.total": ("Вибрано: {n} · {size}",
        "Selected: {n} · {size}"),
    "drv.delete": ("Видалити вибрані", "Delete selected"),
    "drv.delete_q": ("Видалити старі версії драйверів ({n})? Найновіші й ті, що використовуються пристроями, OptimaX не чіпає. Відкотити видалення не можна.",
        "Delete old driver versions ({n})? The newest ones and those in use are never touched. This can't be undone."),
    "drv.deleted": ("  ✓ {inf}: {prov} {ver} видалено", "  ✓ {inf}: {prov} {ver} deleted"),
    "drv.kept": ("  · {inf}: Windows не дала видалити (використовується) — залишено",
                 "  · {inf}: Windows refused (in use) — kept"),
    "drv.summary": (" Видалено версій: {n}", " Versions deleted: {n}"),
    "drv.note": ("Видаляються лише старі версії, які не використовує жоден пристрій. Найновіша версія кожного "
                 "драйвера завжди залишається.",
                 "Only old versions not used by any device are removed. The newest version of every driver always "
                 "stays."),

    # ── ноутбук: частота екрана й ліміт заряду ──
    "rfp.title": ("Частота екрана від живлення", "Refresh rate by power source"),
    "rfp.sub": ("На батареї екран працює на 60 Гц, від зарядки — на максимальній частоті. 120–240 Гц помітно "
                "з'їдають заряд. Працює, поки OptimaX запущений (можна в треї).",
                "On battery the screen runs at 60 Hz, plugged in — at its maximum. 120–240 Hz drain the battery "
                "noticeably. Works while OptimaX is running (tray is fine)."),
    "rfp.enable": ("Перемикати частоту автоматично", "Switch refresh rate automatically"),
    "rfp.battery_hz": ("На батареї:", "On battery:"),
    "rfp.state": ("Зараз {hz} Гц, {src}. Доступно: {rates} Гц.",
                  "Now {hz} Hz, {src}. Available: {rates} Hz."),
    "rfp.ac": ("від мережі", "plugged in"),
    "rfp.dc": ("від батареї", "on battery"),
    "rfp.on": ("Частота перемикатиметься автоматично",
               "Refresh rate will switch automatically"),
    "rfp.off": ("Автоматичне перемикання частоти вимкнено",
                "Automatic refresh switching off"),
    "rfp.switched": ("🖥 Екран: {hz} Гц ({src})", "🖥 Display: {hz} Hz ({src})"),
    "chg.title": ("Ліміт заряду батареї", "Battery charge limit"),
    "chg.sub": ("Якщо ноутбук майже завжди на зарядці, заряд до 80% уповільнює знос батареї в рази.",
                "If the laptop is almost always plugged in, charging to 80% slows battery wear several times."),
    "chg.limit": ("Заряджати до:", "Charge up to:"),
    "chg.limit_set": ("Ліміт заряду: {pct}%", "Charge limit: {pct}%"),
    "chg.limit_fail": ("  ⚠ не вдалося змінити ліміт: {msg}",
                       "  ⚠ couldn't change the limit: {msg}"),
    "chg.note.asus": ("Через ASUS ATK WMI, як у MyASUS. Частина моделей скидає ліміт після перезавантаження — "
                      "OptimaX повторює налаштування під час кожного запуску.",
                      "Via ASUS ATK WMI, like MyASUS. Some models reset the limit after a restart — OptimaX re-applies "
                      "it on every launch."),
    "chg.note.dell": ("Через Dell Command | Configure. 80% — це режим Custom 50–80%.",
                      "Via Dell Command | Configure. 80% means Custom 50–80% mode."),
    "chg.hint.lenovo": ("Lenovo: відкрийте Lenovo Vantage → Пристрій → Живлення → «Режим збереження» "
                        "(Conservation mode) — заряд до 55–80%.",
                        "Lenovo: open Lenovo Vantage → Device → Power → Conservation mode — charges to 55–80%."),
    "chg.hint.hp": ("HP: увімкніть «Adaptive Battery Optimizer» або «Battery Care» у BIOS (F10) чи в HP Support "
                    "Assistant.",
                    "HP: turn on Adaptive Battery Optimizer or Battery Care in BIOS (F10) "
                    "or HP Support Assistant."),
    "chg.hint.msi": ("MSI: MSI Center → Battery Master → «Best for Battery» (заряд до 60–80%).",
                     "MSI: MSI Center → Battery Master → Best for Battery (charges to 60–80%)."),
    "chg.hint.huawei": ("Huawei/Honor: PC Manager → Налаштування → Батарея → «Розумна зарядка».",
                        "Huawei/Honor: PC Manager → Settings → Battery → Smart charging."),
    "chg.hint.samsung": ("Samsung: Samsung Settings → Батарея → «Захист батареї» (до 85%).",
                         "Samsung: Samsung Settings → Battery → Protect battery (up to 85%)."),
    "chg.hint.acer": ("Acer: Acer Care Center → Battery → «Battery Charge Limit» (до 80%).",
                      "Acer: Acer Care Center → Battery → Battery Charge Limit (80%)."),
    "chg.hint.gigabyte": ("Gigabyte/Aorus: Control Center → Battery → «Custom Mode» з лімітом заряду.",
                          "Gigabyte/Aorus: Control Center → Battery → Custom Mode with a charge limit."),
    "chg.hint.surface": ("Surface: увімкніть «Battery Limit» (до 50%) в UEFI або «Smart Charging» у Surface app.",
                         "Surface: turn on Battery Limit (50%) in UEFI or Smart Charging in the Surface app."),
    "chg.hint.razer": ("Razer: Razer Synapse → Продуктивність → «Battery Health Optimizer».",
                       "Razer: Razer Synapse → Performance → Battery Health Optimizer."),
    "chg.hint.xiaomi": ("Xiaomi/RedmiBook: Xiaomi PC Manager → Батарея → «Режим захисту батареї».",
                        "Xiaomi/RedmiBook: Xiaomi PC Manager → Battery → Battery protection mode."),
    "chg.hint.dell": ("Dell: встановіть Dell Command | Configure або використайте Dell Power Manager → «Переважно "
                      "від мережі» — тоді OptimaX зможе змінювати ліміт сам.",
                      "Dell: install Dell Command | Configure or use Dell Power Manager → Primarily AC — then OptimaX "
                      "can change the limit itself."),
    "chg.hint.asus": ("ASUS: не знайдено драйвер ATK. Встановіть «ASUS System Control Interface» або використайте "
                      "MyASUS → Battery Health Charging.",
                      "ASUS: the ATK driver wasn't found. Install ASUS System Control Interface or use MyASUS → "
                      "Battery Health Charging."),
    "chg.hint.other": ("Цей виробник не дає змінювати ліміт із Windows. Пошукайте «Battery Care», «Battery Health» "
                       "чи «Charge Limit» у фірмовій утиліті ноутбука або в BIOS.",
                       "This vendor doesn't let Windows change the limit. Look for Battery Care, Battery Health or "
                       "Charge Limit in the laptop's own utility or BIOS."),

    # ── нові перевірки збірки ──
    "bc.disk.info.t": ("Windows стоїть на HDD, хоча є SSD",
                       "Windows is on an HDD although you have an SSD"),
    "bc.disk.info.d": ("{ssd} простоює. Перенесення Windows на SSD — найбільше прискорення для цього ПК.",
                       "{ssd} sits idle. Moving Windows to the SSD is the biggest speed-up for this PC."),
    "bc.health.ok.t": ("Диски в нормі ({n})", "Drives are healthy ({n})"),
    "bc.health.ok.d": ("SMART не повідомляє про проблеми, знос і температура в межах норми.",
                       "SMART reports no problems; wear and temperature are normal."),
    "bc.health.health_bad.t": ("Диск {name}: стан «{state}»",
                               "Drive {name}: status \"{state}\""),
    "bc.health.health_bad.d": ("Диск повідомляє про несправність. Негайно скопіюйте важливі файли.",
                               "The drive reports a fault. Back up important files now."),
    "bc.health.wear_high.t": ("SSD {name} зношений на {wear}%",
                              "SSD {name} is {wear}% worn"),
    "bc.health.wear_high.d": ("Ресурс запису майже вичерпано. Плануйте заміну й тримайте резервні копії.",
                              "Write endurance is nearly used up. Plan a replacement and keep backups."),
    "bc.health.wear_mid.t": ("SSD {name}: використано {wear}% ресурсу",
                             "SSD {name}: {wear}% of endurance used"),
    "bc.health.wear_mid.d": ("Ще попрацює, але варто стежити й не тримати диск заповненим під зав'язку.",
                             "It will last a while, but keep an eye on it and don't fill it to the brim."),
    "bc.health.hot.t": ("Диск {name} гріється до {temp}°C",
                        "Drive {name} reaches {temp}°C"),
    "bc.health.hot.d": ("На такій температурі NVMe скидає швидкість. Допоможе радіатор на SSD або обдув.",
                        "At this temperature NVMe drives slow down. A heatsink or airflow helps."),
    "bc.games_hdd.info.t": ("Ігри на HDD: {games}", "Games on an HDD: {games}"),
    "bc.games_hdd.info.d": ("На SSD ({ssd}) вони завантажуватимуться в рази швидше й менше фризитимуть. Steam і інші "
                            "лаунчери вміють переносити ігри без перевстановлення.",
                            "On the SSD ({ssd}) they'd load several times faster and stutter less. Steam and other "
                            "launchers can move games without reinstalling."),
    "bc.display.warn.t": ("Монітор під'єднано до материнської плати",
                          "The monitor is plugged into the motherboard"),
    "bc.display.warn.d": ("Зображення йде через вбудовану графіку ({igpu}), а {dgpu} майже не працює. Перекиньте "
                          "кабель монітора у роз'єм відеокарти — FPS виросте в рази.",
                          "The picture goes through integrated graphics ({igpu}) while {dgpu} barely works. Move the "
                          "monitor cable to the graphics card — FPS will multiply."),
    "bc.display.ok.t": ("Монітор під'єднано до відеокарти",
                        "The monitor is plugged into the graphics card"),
    "bc.display.ok.d": ("{gpu}", "{gpu}"),
    "bc.mining.info.t": ("Майнінгова відеокарта {model}", "Mining graphics card {model}"),
    "bc.mining.info.d": ("{gpu} — це {model} без власних відеовиходів, тож монітор у материнській платі ({shown}) — "
                         "правильно. Ігри мають іти на {model}: як це налаштувати й чого уникати — у підказці.",
                         "{gpu} is a {model} with no video outputs of its own, so the monitor belongs in the "
                         "motherboard ({shown}). Games should run on the {model}: see the hint for how to set it up "
                         "and what to avoid."),
    "bc.pcie.warn.t": ("Відеокарта працює на PCIe x{cur} замість x{max}",
                       "The graphics card runs at PCIe x{cur} instead of x{max}"),
    "bc.pcie.warn.d": ("{gpu} отримує менше ліній, ніж може. Зазвичай карта стоїть не в тому слоті, заважає "
                       "райзер або поганий контакт.",
                       "{gpu} gets fewer lanes than it can use. Usually it's in the wrong slot, on a riser or has a "
                       "poor contact."),
    "bc.pcie.ok.t": ("PCIe відеокарти: x{cur}", "Graphics card PCIe: x{cur}"),
    "bc.pcie.ok.d": ("Лінія працює на повну ширину. Швидкість у простої знижується — це нормально.",
                     "The link runs at full width. Speed drops at idle — that's normal."),
    "bc.rebar.ok.t": ("Resizable BAR увімкнено", "Resizable BAR is on"),
    "bc.rebar.ok.d": ("{gpu} бачить усю відеопам'ять одразу.",
                      "{gpu} can see all of its VRAM at once."),
    "bc.rebar.warn.t": ("Resizable BAR вимкнено — Intel Arc втрачає багато FPS",
                        "Resizable BAR is off — Intel Arc loses a lot of FPS"),
    "bc.rebar.warn.d": ("Для {gpu} це обов'язково: увімкніть у BIOS «Above 4G Decoding» і «Re-Size BAR Support».",
                        "For {gpu} it's essential: enable Above 4G Decoding and Re-Size BAR Support in BIOS."),
    "bc.rebar.info.t": ("Resizable BAR вимкнено", "Resizable BAR is off"),
    "bc.rebar.info.d": ("{gpu} підтримує його: у частині ігор це +2–10% FPS. Увімкніть у BIOS «Above 4G Decoding» і "
                        "«Re-Size BAR» (у AMD — Smart Access Memory).",
                        "{gpu} supports it: +2–10% FPS in some games. Enable Above 4G Decoding and Re-Size BAR (Smart "
                        "Access Memory on AMD) in BIOS."),
    "bc.thermal.warn.t": ("Система вже знижує частоту через нагрів ({pct}%)",
                          "The system is already throttling from heat ({pct}%)"),
    "bc.thermal.warn.d": ("Навіть без навантаження. Запустіть «Чому лагає?» під час гри, щоб побачити, наскільки "
                          "все погано.",
                          "Even at idle. Run Why is it lagging? during a game to see how bad "
                          "it gets."),
    "bc.thermal.hot.t": ("{t}°C без навантаження", "{t}°C at idle"),
    "bc.thermal.hot.d": ("Це забагато для простою: найімовірніше, пил у радіаторі або висохла термопаста.",
                         "Too hot for idle: most likely dust in the heatsink or dried thermal paste."),
    "bc.thermal.info.t": ("Тепло в простої: {t}°C", "Warm at idle: {t}°C"),
    "bc.thermal.info.d": ("Ще не критично, але під навантаженням може почати скидати частоти.",
                          "Not critical yet, but it may throttle under load."),
    "bc.thermal.gpu.t": ("Відеокарта в простої: {t}°C", "GPU at idle: {t}°C"),
    "bc.thermal.gpu.d": ("Для простою тепло. Перевірте, чи крутяться вентилятори й чи є обдув корпусу.",
                         "Warm for idle. Check that the fans spin and the case has airflow."),
    "bc.thermal.ok.t": ("Температура в простої: {t}°C", "Idle temperature: {t}°C"),
    "bc.thermal.ok.d": ("У нормі.", "Normal."),
    "hint.move_ssd.t": ("Як перенести на SSD", "How to move to an SSD"),
    "hint.move_ssd.d": ("Ігри: у Steam — Властивості гри → Встановлені файли → «Перемістити теку»; в Epic, EA і "
                        "Battle.net — схожі кнопки в налаштуваннях гри.\nWindows: найпростіше — чисте встановлення "
                        "на SSD або клонування диска програмою виробника SSD (Samsung Data Migration, "
                        "Crucial/Kingston Acronis тощо).",
                        "Games: in Steam — game Properties → Installed files → Move install folder; Epic, EA and "
                        "Battle.net have similar buttons.\nWindows: easiest is a clean install on the SSD or cloning "
                        "with the SSD maker's tool (Samsung Data Migration, Crucial/Kingston Acronis, etc.)."),
    "hint.backup.t": ("Що робити з диском", "What to do about the drive"),
    "hint.backup.d": ("1. Скопіюйте важливі файли на інший диск або в хмару.\n2. Подивіться подробиці в "
                      "CrystalDiskInfo (його можна встановити на сторінці «Програми»).\n3. Плануйте заміну диска.",
                      "1. Copy important files to another drive or the cloud.\n2. See details in CrystalDiskInfo "
                      "(installable on the Apps page).\n3. Plan a replacement."),
    "hint.display_cable.t": ("Куди під'єднати монітор", "Where to plug the monitor"),
    "hint.display_cable.d": ("Ззаду корпусу є два набори роз'ємів. Верхні, поруч із USB, — материнська плата. "
                             "Потрібні нижні, горизонтальні — на самій відеокарті. Перекиньте туди кабель "
                             "HDMI/DisplayPort і перезапустіть гру.",
                             "The back of the case has two sets of ports. The upper ones near the USB belong to the "
                             "motherboard. Use the lower horizontal ones on the graphics card itself. Move the "
                             "HDMI/DisplayPort cable there and restart the game."),
    "hint.mining.t": ("Як грати на майнінговій карті", "How to game on a mining card"),
    "hint.mining.d": ("1. Монітор лишайте в материнській платі — у карти немає виходів, картинку виводить вбудована "
                      "графіка.\n2. Ігри треба призначити на майнінгову карту. OptimaX робить це сама: «Ігри» → «Ігри на "
                      "{model}» → «Знайти ігри й підібрати режим» (вручну — Параметри → Система → Дисплей → Графіка → "
                      "«Висока продуктивність»).\n3. Драйвер — лише пропатчений (dartraiden/NVIDIA-patcher): "
                      "звичайний з nvidia.com вимкне 3D. Забороніть Windows Update оновлювати драйвери.\n4. Ігри на "
                      "DirectX 9 (CS:Source, Half-Life 2, старі ігри) і OpenGL бачать лише карту з монітором — "
                      "«Графіка» Windows на них не діє. Для них у тому ж розділі «Ігри» є DXVK і Mesa.\n5. GPU-тест "
                      "OptimaX теж на OpenGL: з Mesa його малює майнінгова карта.",
                      "1. Keep the monitor in the motherboard — the card has no outputs, the integrated graphics "
                      "display the picture.\n2. Games must be assigned to the mining card. OptimaX does it for you: Games → "
                      "Games on the {model} → Find games and pick modes (by hand: Settings → System → Display → Graphics → "
                      "High performance).\n3. Use only the patched driver (dartraiden/NVIDIA-patcher): the regular one "
                      "from nvidia.com disables 3D. Stop Windows Update from updating drivers.\n4. DirectX 9 games "
                      "(CS:Source, Half-Life 2, older titles) and OpenGL games only see the card with the monitor — "
                      "Windows Graphics settings don't apply to them. DXVK and Mesa in the same Games section handle "
                      "those.\n5. The OptimaX GPU test is OpenGL too: with Mesa the mining card renders it."),
    "hint.pcie.t": ("Як повернути повну швидкість PCIe", "How to restore full PCIe speed"),
    "hint.pcie.d": ("1. Поставте відеокарту у верхній довгий слот, найближчий до процесора.\n2. Якщо є райзер — "
                    "спробуйте без нього.\n3. Вийміть карту, протріть контакти й вставте до клацання.\n4. У BIOS "
                    "для слота поставте Auto або Gen4/Gen3 замість Gen1.",
                    "1. Put the card in the top long slot closest to the CPU.\n2. If there's a riser, try without "
                    "it.\n3. Reseat the card until it clicks.\n4. In BIOS set the slot to Auto or Gen4/Gen3 instead "
                    "of Gen1."),
    "hint.rebar.t": ("Як увімкнути Resizable BAR", "How to enable Resizable BAR"),
    "hint.rebar.d": ("1. Оновіть BIOS материнської плати.\n2. У BIOS: вимкніть CSM (потрібен режим UEFI), увімкніть "
                     "«Above 4G Decoding» і «Re-Size BAR Support» (AMD: Smart Access Memory).\n3. Оновіть драйвер "
                     "відеокарти. Після перезавантаження OptimaX покаже, чи вийшло.",
                     "1. Update the motherboard BIOS.\n2. In BIOS: disable CSM (UEFI mode needed), enable Above 4G "
                     "Decoding and Re-Size BAR Support (AMD: Smart Access Memory).\n3. Update the GPU driver. After a "
                     "restart OptimaX will show whether it worked."),
    "hint.thermal.t": ("Як знизити температуру", "How to bring temperatures down"),
    "hint.thermal.d": ("1. Почистіть радіатори й вентилятори від пилу (стиснене повітря).\n2. Замініть термопасту, "
                       "якщо ПК старший за 3–4 роки.\n3. Ноутбук — на тверду поверхню або підставку, не на ковдру.\n"
                       "4. Для ПК — перевірте, що корпусні вентилятори дують у правильному напрямку.\n5. Увімкніть "
                       "«Холодний режим» на сторінці «Ноутбук» — мінус 10–20 °C.",
                       "1. Clean heatsinks and fans (compressed air).\n2. Replace the thermal paste if the PC is over "
                       "3–4 years old.\n3. Put a laptop on a hard surface or stand, not a blanket.\n4. On a desktop, "
                       "check that case fans blow the right way.\n5. Turn on Cool mode on the Laptop page — "
                       "10–20 °C cooler."),
}
