"""OptimaX 7.8 — рядки інтерфейсу (smart): чесна похибка розумної оптимізації. Кожен ключ: (українська, English)."""

STRINGS = {
    # заміри (abtest.Session: base_prec, blind)
    "sm.m.settle": ("Прогрів: замір не рахується, чекаємо стабільного FPS ({n}, не більше {of})",
                    "Warm-up: this run doesn't count, waiting for a stable FPS ({n}, up to {of})"),
    "sm.ev_settle": ("  · прогрів {n}: {avg} FPS (не рахується)", "  · warm-up {n}: {avg} FPS (not counted)"),
    "sm.m.base_prec": ("Ще замір до змін для точності: похибка ±{m}%, потрібно до ±4% ({n} з {of})",
                       "One more measurement before changes for accuracy: margin ±{m}%, target ±4% ({n} of {of})"),
    "sm.ev_blind": ("  ⚠ підсумок: тест не бачить різниці менше ±{m}%",
                    "  ⚠ result: the test can't see a difference smaller than ±{m}%"),
    # 7.10: контрольний замір після відкату, дуже слабка графіка, «Спершу головне»
    "sm.m.verify": ("Контрольний замір після відкату: {n} з {of}", "Check after the rollback: {n} of {of}"),
    "sm.ver_back": ("Контрольний замір: FPS повернувся — {a} (на початку {b}).",
                    "Check: FPS is back at {a} (it was {b} at the start)."),
    "sm.ver_low": ("Контрольний замір: навіть після відкату {a} FPS і 1% low {la} (на початку {b} і {lb}). Отже, винні "
                   "не відкочені зміни, а нагрів, програма у фоні чи зміни, що лишилися. Закрийте зайве й повторіть.",
                   "Check: even after the rollback it's {a} FPS and 1% low {la} (at the start {b} and {lb}). So the "
                   "cause isn't the reverted changes but heat, a background program or the changes that stayed. Close what "
                   "you don't need and run it again."),
    "sm.ver_unclear": ("Контрольний замір: {a} FPS (на початку {b}), але заміри надто різні, щоб сказати точно. ПК, "
                       "схоже, був чимось зайнятий.",
                       "Check: {a} FPS (it was {b} at the start), but the runs differ too much to be sure. The PC was "
                       "probably busy with something."),
    "sm.scene_lite": ("[i] Лише {fps} FPS — беру легшу сцену, інакше кадрів замало для точного порівняння",
                      "[i] Only {fps} FPS — switching to a lighter scene, otherwise there are too few frames "
                      "to compare"),
    "sm.ev_weak": ("  ⚠ підсумок: графіка надто слабка для цього тесту", "  ⚠ result: graphics too weak for this test"),
    "sm.r.weak.badge": ("тест не підходить", "test doesn't fit"),
    "sm.r.weak.t": ("Графіка надто слабка для GPU-тесту — зміни не застосовано",
                    "Graphics are too weak for the GPU test — no changes applied"),
    "sm.r.weak.d": ("Навіть легка сцена дає менше ніж 3 FPS, тож приросту тут не виміряти. Застосуйте режим «Слабкий "
                    "ПК» без замірів або міряйте у своїй грі.",
                    "Even the light scene runs below 3 FPS, so a gain can't be measured here. Apply the “Low-end PC” "
                    "mode without measuring, or measure in your own game."),
    "sm.first_t": ("Спершу головне: зазвичай це дає більше, ніж зміни Windows",
                   "First things first: this usually gives more than Windows changes"),
    "sm.first_d": ("OptimaX знайшов, що стримує ваш ПК. Виправте це, а потім запустіть розумну оптимізацію.",
                   "OptimaX found what holds your PC back. Fix it, then run smart optimization."),
    "sm.first_gain": ("Зазвичай +{gain}% FPS в іграх. Це типова оцінка, а не обіцянка.",
                      "Usually +{gain}% FPS in games. A typical estimate, not a promise."),
    "sm.first_fix": ("Як виправити", "How to fix"),
    "sm.first_go": ("Продовжити без цього", "Continue without it"),
    # 7.10: процесорний тест і замір «до / після» нової пам'яті
    "sm.by_cpu": (
        "Процесорний тест (сам)",
        "CPU test (automatic)"),
    "sm.how_cpu": (
        "Кожен замір — 10 секунд процесорного тесту: як у грі, яку обмежує процесор. Не користуйтеся "
        "ПК під час замірів.",
        "Each measurement is 10 seconds of the CPU test, like a CPU-bound game. Don't use the PC "
        "during measurements."),
    "sm.cpu_hint": (
        "Процесорний тест навантажує процесор і пам'ять — саме туди діє більшість змін Windows. Його "
        "кадри — не FPS у вашій грі.",
        "The CPU test loads the processor and memory, which is where most Windows changes act. Its "
        "frames aren't the FPS in your game."),
    "sm.cpu_note": (
        "Це кадри процесорного тесту, а не FPS у грі: у грі різницю видно там, де її обмежує "
        "процесор.",
        "These are CPU test frames, not game FPS: in a game you'll see the difference where the CPU "
        "is the limit."),
    "sm.cpu_none": (
        "У цій збірці немає процесорного тесту. Перевстановіть OptimaX.",
        "This build has no CPU test. Reinstall OptimaX."),
    "sm.mem_offer": (
        "OptimaX заміряє зараз (~1 хвилина), а коли пам'ять стане іншою, запропонує замір ще раз і "
        "покаже різницю.",
        "OptimaX measures now (about 1 minute), and once the memory changes it offers to measure "
        "again and shows the difference."),
    "sm.mem_first": (
        "Заміряти й виправити",
        "Measure and fix"),
    "sm.mem_t": (
        "Процесорний тест",
        "CPU test"),
    "sm.mem_d": (
        "Міряємо процесор і пам'ять. Не користуйтеся ПК близько хвилини.",
        "Measuring the processor and memory. Don't use the PC for about a minute."),
    "sm.mem_warm": (
        "Прогрів…",
        "Warming up…"),
    "sm.mem_run": (
        "Замір {n} з {of}",
        "Measurement {n} of {of}"),
    "sm.mem_ram": (
        "{mhz} МГц, планок: {n}",
        "{mhz} MHz, modules: {n}"),
    "sm.mem_res": (
        "Процесорний тест: {a} → {b} кадрів/с ({d}%), 1% low {low}%. Похибка ±{m}%.",
        "CPU test: {a} → {b} frames/s ({d}%), 1% low {low}%. Margin ±{m}%."),
    "sm.mem_raw": (
        "Затримка пам'яті {l0} → {l1} нс, швидкість {b0} → {b1} ГБ/с.",
        "Memory latency {l0} → {l1} ns, bandwidth {b0} → {b1} GB/s."),
    "sm.mem_note": (
        "У грі приріст буде там, де FPS обмежує процесор, а не відеокарта.",
        "In games you gain where the CPU limits FPS, not the graphics card."),
    "sm.mem_better": (
        "Стало швидше — і це доведено заміром",
        "Faster, and the measurement proves it"),
    "sm.mem_same": (
        "Різниці понад похибку немає",
        "No difference beyond the margin"),
    "sm.mem_worse": (
        "Стало повільніше: перевірте налаштування пам'яті в BIOS",
        "Slower: check the memory settings in BIOS"),
    "sm.mem_saved_t": (
        "Замір «до» збережено",
        "“Before” measurement saved"),
    "sm.mem_saved_d": (
        "Змініть пам'ять і відкрийте OptimaX: він помітить це й запропонує замір «після». Замір "
        "зберігається 30 днів.",
        "Change the memory and open OptimaX: it will notice and offer the “after” measurement. It's "
        "kept for 30 days."),
    "sm.mem_ask_t": (
        "Пам'ять змінилася — заміряти, що це дало?",
        "The memory has changed. Measure the effect?"),
    "sm.mem_ask_d": (
        "Було: {a}. Тепер: {b}. Замір триває близько хвилини.",
        "Before: {a}. Now: {b}. It takes about a minute."),
    "sm.mem_go": (
        "Заміряти",
        "Measure"),
    "sm.r.blind.badge": ("тест не бачить різниці", "test can't tell"),
    "sm.r.blind.t": ("Тест не бачить різниці менше ±{m}% — приросту не доведено",
                     "The test can't see a difference smaller than ±{m}% — no gain proven"),
    "sm.r.blind.d": ("Заміри надто різні, щоб побачити ефект змін Windows (зазвичай 0–5%). Міряйте у своїй грі на "
                     "одній сцені й закрийте фонові програми.",
                     "Measurements vary too much to see the effect of Windows changes (usually 0–5%). Measure in your "
                     "own game on one scene and close background apps."),
    "sm.r.blind.auto_t": ("Приросту не доведено, а FPS скоріше впав — зміни продуктивності відкочено ({n})",
                          "No gain proven and FPS leaned lower — performance changes rolled back ({n})"),
    "sm.r.blind.auto_d": ("OptimaX повернув ваші початкові значення. Зміни приватності, реклами й мережі лишились.",
                          "OptimaX restored your original values. Privacy, ads and network changes stay applied."),
    "sm.auto_revert_log_blind": ("[►] Приросту не доведено, а FPS скоріше впав — відкочую зміни продуктивності: {n}",
                                 "[►] No gain proven and FPS leaned lower — rolling back performance changes: {n}"),
    # повний аудит 7.9: чесний підсумок після зупинки чи збою
    "v78.sm_stopped": ("Зупинено.", "Stopped."),
    "v78.sm_failed": ("Не вдалося: {err}.", "Failed: {err}."),
    "v78.sm_unverified": ("Застосовано змін: {n}, їхній ефект не перевірено — відкотити можна кнопкою нижче.",
                          "Changes applied: {n}, their effect isn't verified — the button below rolls them back."),
    "v78.sm_not_back": ("Повернути не вдалося змін: {n} — вони лишилися відкоченими (подробиці в журналі).",
                        "Couldn't re-apply {n} change(s) — they stay rolled back (details in the log)."),
    "v78.sm_more_log": ("[►] Винну прибрано, а FPS досі нижчий — відкочую зміни продуктивності: {n}",
                        "[►] One culprit removed but FPS is still lower — rolling back performance changes: {n}"),
    "sm.done_log_m": ("[✓] Розумна оптимізація: {res}, FPS {d}% (похибка ±{m}%)",
                      "[✓] Smart optimization: {res}, FPS {d}% (margin ±{m}%)"),
    # картка «Розумна оптимізація»: чим міряти
    "sm.gpu_hint": ("GPU-тест навантажує лише відеокарту. Зміни Windows діють на процесор і фон, тож тут їх майже не "
                    "видно — для реального результату виберіть процесорний тест або свою гру.",
                    "The GPU test loads only the graphics card. Windows changes act on the CPU and background, so it "
                    "barely sees them — for a real result, pick the CPU test or your own game."),
    # whyzero: майнінгова карта без виходів
    "wz.limit_mining": ("{what}: кожен кадр копіюється у вбудовану графіку — це стеля FPS, яку зміни Windows не "
                        "знімуть. Приріст тут дають DXVK для ігор на DirectX 9–11 і налаштування самої гри",
                        "{what}: every frame is copied to the integrated graphics — an FPS ceiling Windows changes "
                        "can't lift. Gains here come from DXVK for DirectX 9–11 games and the game's own settings"),
    # «Що нового»
    "wn.780.smart": ("Розумна оптимізація чесна щодо похибки: заміри додаються, поки похибка не стане до ±4%, а коли "
                     "тест різниці не бачить — так і пише й відкочує зміни продуктивності, якщо FPS скоріше впав.",
                     "Smart optimization is honest about its margin: it adds runs until the error is within ±4%, and "
                     "when the test can't see a difference it says so and rolls performance changes back if FPS "
                     "leaned lower."),
    # 7.8: автовиявлення ігор і «без ліміту 60 FPS» на майнінговій карті
    "v78s.auto_game": ("  [i] Нова гра поза бібліотекою: {game} — запам'ятовано, додам у бібліотеку",
                       "  [i] New game outside the library: {game} — remembered, adding it to the library"),
    "v78s.flip_note": ("  [i] На весь екран: {game}, малює {gpu}", "  [i] Fullscreen: {game}, rendered by {gpu}"),
    "mg.store.other": ("Знайдено на ПК", "Found on this PC"),
    "mg.store.auto": ("Побачено в грі", "Seen running"),
    "wn.780.autogames": ("Ігри знаходяться самі — і поза Steam / Epic / GOG / Ubisoft; на майнінговій карті будь-яка гра "
                         "на весь екран більше не впирається в 60 FPS.",
                         "Games are found automatically, beyond Steam / Epic / GOG / Ubisoft too; on a mining card any "
                         "fullscreen game is no longer capped at 60 FPS."),
    # 7.8: пресет налаштувань Call of Duty (gamepresets)
    "v78c.g.cod": ("Call of Duty: Warzone / MW4 / BO7 / BO6", "Call of Duty: Warzone / MW4 / BO7 / BO6"),
    "wn.780.cod": ("Call of Duty: Warzone, MW4, BO7 і BO6 — пресет налаштувань гри з відкатом: тіні, частинки, "
                   "об'ємне освітлення, відображення, VSync, а за нестачі відеопам'яті — текстури й ціль VRAM.",
                   "Call of Duty: Warzone, MW4, BO7 and BO6 — a game settings preset with rollback: shadows, "
                   "particles, volumetrics, reflections, VSync, and textures plus VRAM target when video memory "
                   "is low."),
    # 7.8 (аудит)
    "v78a.explorer_manual": ("  [!] Провідник не запустився від імені користувача. Натисніть Ctrl+Shift+Esc → "
                             "«Запустити нове завдання» → explorer.exe",
                             "  [!] Explorer didn't start as the user. Press Ctrl+Shift+Esc → \"Run new task\" → "
                             "explorer.exe"),
    "e.cmd_already": ("  [=] уже так, змінювати нічого: {cmd}", "  [=] already set, nothing to change: {cmd}"),
    "e.od_folders": ("  [!] Робочий стіл / Документи зараз лежать в OneDrive — видаляти її не будемо: файли «лише в "
                     "хмарі» стали б недоступні. Спершу поверніть папки на ПК (OneDrive → Налаштування → Резервна "
                     "копія → Керувати резервною копією).",
                     "  [!] Desktop / Documents are in OneDrive now — not removing it: cloud-only files would become "
                     "unavailable. Move the folders back to the PC first (OneDrive → Settings → Backup → Manage "
                     "backup)."),
    "eco.hz_back_fail": ("  [!] Частоту екрана {hz} Гц повернути не вдалося — змініть її в «Параметри → Дисплей».",
                         "  [!] Couldn't restore the {hz} Hz refresh rate — change it in Settings → Display."),
    "eco.lnk_other": ("  [!] OptimaX запущено від імені {admin}, а в Windows увійшов {user} — ярлики лягли б не на той "
                      "робочий стіл. Запустіть OptimaX у своєму обліковому записі.",
                      "  [!] OptimaX runs as {admin} but {user} is signed in — the shortcuts would land on the wrong "
                      "desktop. Run OptimaX from your own account."),
    "e.cmd_absent": ("  [=] у цій Windows цього компонента немає: {cmd}",
                     "  [=] this Windows has no such component: {cmd}"),
    "e.rp_off": ("  [i] Захист системи (точки відновлення) вимкнено — точку не створено, "
                 "вмикати його без вас не будемо. "
                 "Зміни все одно можна відкотити з «Резервних копій».",
                 "  [i] System Protection (restore points) is off — no point created; we won't turn it on for you. "
                 "Changes can still be rolled back from Backups."),
}
