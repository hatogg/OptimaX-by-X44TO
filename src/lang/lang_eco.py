"""Тексти OptimaX 7.6: «Еко» / «Продуктивність» для роботи від зарядної станції чи ДБЖ (ecomode.py, pages_eco.py).
(uk, en)."""

STRINGS = {
    "nav.eco": ("Еко", "Eco"),
    "eco.title": ("Еко-режим", "Eco mode"),
    "eco.sub": ("Коли вимкнули світло і ПК працює від зарядної станції чи ДБЖ: менше споживання — довше працює "
                "заряд. «Продуктивність» одним натиском повертає все як було, разом з усіма вашими налаштуваннями "
                "OptimaX.",
                "For power outages when the PC runs from a power station or UPS: lower power draw, longer runtime. "
                "Performance brings everything back in one click, including all your OptimaX settings."),
    "eco.journal": ("Еко-режим (живлення від станції / ДБЖ)",
                    "Eco mode (power station / UPS)"),
    # стан і головна кнопка
    "eco.state_on": ("Еко увімкнено", "Eco is on"),
    "eco.state_off": ("Продуктивність", "Performance"),
    "eco.b_on": ("Еко", "Eco"),
    "eco.b_auto": ("Еко · від батареї", "Eco · on battery"),
    "eco.b_off": ("звичайний режим", "normal mode"),
    "eco.state_on_d": ("ПК споживає менше. Коли світло повернеться — натисніть «Повернути продуктивність».",
                       "The PC draws less power. When the power is back, press Restore performance."),
    "eco.state_off_d": ("Працює ваша звичайна схема живлення з усіма налаштуваннями OptimaX. Зникло світло — "
                        "увімкніть Еко:",
                        "Your normal power plan with all your OptimaX settings is active. Power outage? Turn on Eco:"),
    "eco.btn_on": ("Увімкнути Еко", "Turn on Eco"),
    "eco.btn_off": ("Повернути продуктивність", "Restore performance"),
    "eco.do.cpu": ("процесор — не більше {cpu}% максимальної частоти",
                   "CPU capped at {cpu}% of its maximum clock"),
    "eco.do.turbo": ("турбо-буст вимкнено", "turbo boost off"),
    "eco.do.gpu": ("ліміт потужності відеокарти — {pct}% від стандартного",
                   "graphics card power limit at {pct}% of stock"),
    "eco.do.bg": ("фонові служби (індексування, SysMain, телеметрія, завантаження оновлень) зупинено, оновлення "
                  "Windows — на паузі",
                  "background services (indexing, SysMain, telemetry, update downloads) stopped, Windows Update "
                  "paused"),
    "eco.do.hz": ("частота екрана — 60 Гц", "screen refresh rate at 60 Hz"),
    "eco.gpu_now": ("відеокарта зараз: {prev} → {new} {unit}",
                    "graphics card now: {prev} → {new} {unit}"),
    # налаштування
    "eco.set_t": ("Що робить Еко", "What Eco does"),
    "eco.set_d": ("Ваші звичайні налаштування не змінюються: Еко вмикає окрему схему живлення «OptimaX Eco», а "
                  "«Продуктивність» повертає саме ту схему, що була.",
                  "Your normal settings stay untouched: Eco switches to a separate OptimaX Eco power plan, and "
                  "Performance switches back to exactly the plan you had."),
    "eco.cpu_max": ("Максимальний стан процесора", "Maximum processor state"),
    "eco.turbo": ("Вимкнути турбо-буст", "Turn off turbo boost"),
    "eco.turbo_d": ("Найбільша економія: процесор працює на базовій частоті й майже не гріється.",
                    "The biggest saving: the CPU stays at its base clock and barely heats up."),
    "eco.gpu": ("Обмежити потужність відеокарти", "Limit graphics card power"),
    "eco.gpu_d": ("NVIDIA і AMD Radeon через драйвер. Не всі карти це дозволяють — тоді OptimaX так і скаже. У AMD "
                  "драйвер дає знизити лише трохи.",
                  "NVIDIA and AMD Radeon through the driver. Not every card allows it — OptimaX will say so. AMD "
                  "drivers only allow a small reduction."),
    "eco.bg": ("Пригальмувати фон", "Quiet the background"),
    "eco.bg_d": ("Зупинити індексування пошуку, SysMain, телеметрію й завантаження оновлень і поставити оновлення "
                 "Windows на паузу (сама закінчиться через 7 днів). Ваші програми не закриваються.",
                 "Stop search indexing, SysMain, telemetry and update downloads, and pause Windows Update (ends on "
                 "its own after 7 days). Your apps are not closed."),
    "eco.hz60": ("Частота екрана 60 Гц", "60 Hz refresh rate"),
    "eco.hz60_d": ("Для моніторів 144 Гц і вище: відеокарта менше працює навіть на робочому столі.",
                   "For 144 Hz+ monitors: the graphics card works less even on the desktop."),
    "eco.next": ("Нові налаштування діятимуть наступного разу, коли ви ввімкнете Еко.",
                 "New settings apply the next time you turn Eco on."),
    # швидке перемикання
    "eco.quick_t": ("Швидке перемикання", "Quick switching"),
    "eco.quick_d": ("Не відкриваючи OptimaX: гаряча клавіша, ярлики на робочому столі або автоматично.",
                    "Without opening OptimaX: a hotkey, desktop shortcuts or automatically."),
    "eco.hk": ("Еко ↔ Продуктивність, поки OptimaX працює (і згорнута в трей).",
               "Eco ↔ Performance while OptimaX is running (also minimized to the tray)."),
    "eco.hk_off": ("Гарячі клавіші вимкнено в «Налаштуваннях».",
                   "Hotkeys are turned off in Settings."),
    "eco.lnk_make": ("Створити ярлики на робочому столі",
                     "Create desktop shortcuts"),
    "eco.lnk_again": ("Створити ярлики знову", "Recreate shortcuts"),
    "eco.lnk_remove": ("Прибрати ярлики", "Remove shortcuts"),
    "eco.lnk_d": ("Два ярлики: «OptimaX Еко» і «OptimaX Продуктивність». Працюють без вікна UAC (через задачу "
                  "планувальника) — і коли OptimaX закрита. Свою гарячу клавішу можна призначити у властивостях "
                  "ярлика.",
                  "Two shortcuts: OptimaX Eco and OptimaX Performance. They work without a UAC prompt (through a "
                  "scheduled task), even when OptimaX is closed. You can set your own hotkey in the shortcut's "
                  "properties."),
    "eco.lnk_eco": ("OptimaX Еко", "OptimaX Eco"),
    "eco.lnk_perf": ("OptimaX Продуктивність", "OptimaX Performance"),
    "eco.lnk_ok": ("Ярлики й задачі створено.", "Shortcuts and tasks created."),
    "eco.lnk_done": ("Ярлики — на робочому столі", "Shortcuts are on the desktop"),
    "eco.lnk_removed": ("Ярлики прибрано", "Shortcuts removed"),
    "eco.lnk_fail": ("Ярлики не вдалося створити: {err}",
                     "Could not create the shortcuts: {err}"),
    "eco.auto": ("Вмикати Еко, коли ПК працює від батареї",
                 "Turn on Eco when the PC runs on battery"),
    "eco.auto_d": ("Для ДБЖ, підключеного до ПК кабелем USB (Windows бачить його як батарею), і ноутбуків. Світло "
                   "повернулося — знову «Продуктивність». Зарядні станції (EcoFlow, Bluetti тощо) комп'ютеру про "
                   "відключення не повідомляють — для них ярлики й гаряча клавіша.",
                   "For a UPS connected to the PC with a USB cable (Windows sees it as a battery) and for laptops. "
                   "Power back — Performance again. Power stations (EcoFlow, Bluetti etc.) don't tell the PC about "
                   "an outage — use the shortcuts or the hotkey for them."),
    "eco.auto_on": ("Еко вмикатиметься від батареї", "Eco will turn on on battery"),
    "eco.auto_off": ("Автоматичне Еко вимкнено", "Automatic Eco turned off"),
    "eco.src_ac": ("Зараз: живлення від мережі.", "Now: on AC power."),
    "eco.src_dc": ("Зараз: від батареї ({pct}%).", "Now: on battery ({pct}%)."),
    "eco.src_bat": ("Батарею чи ДБЖ Windows бачить — автоматичне перемикання працюватиме.",
                    "Windows sees a battery or UPS — automatic switching will work."),
    "eco.src_nobat": ("Батареї чи ДБЖ Windows не бачить — для станції користуйтеся ярликами чи гарячою клавішею.",
                      "Windows sees no battery or UPS — for a power station use the shortcuts or the hotkey."),
    "eco.tip_t": ("Ще більше заряду", "Even more runtime"),
    "eco.tip_d": ("У грі найбільше економить обмеження FPS (наприклад, 60): його можна задати для гри в профілі "
                  "драйвера NVIDIA на картці гри в «Бібліотеці». Зменште яскравість монітора й вимкніть підсвітку — це "
                  "теж помітні вати.",
                  "In games, an FPS cap (e.g. 60) saves the most: set it for the game in the NVIDIA driver profile on "
                  "its Library card. Lower the monitor brightness and turn off RGB lighting — those are noticeable "
                  "watts too."),
    # тости
    "eco.started": ("Еко увімкнено — ПК споживає менше",
                    "Eco is on — the PC draws less power"),
    "eco.auto_started": ("Живлення від батареї — Еко увімкнено",
                         "On battery power — Eco turned on"),
    "eco.stopped": ("Продуктивність повернуто", "Performance restored"),
    "hk.eco": ("Еко ↔ Продуктивність", "Eco ↔ Performance"),
    # журнал
    "eco.on_t": ("Вмикаю Еко…", "Turning on Eco…"),
    "eco.off_t": ("Повертаю продуктивність…", "Restoring performance…"),
    "eco.scheme_on": ("  ✓ Схема «OptimaX Eco»: процесор до {cpu}%",
                      "  ✓ OptimaX Eco plan: CPU up to {cpu}%"),
    "eco.scheme_fail": ("  ✗ Схему живлення не ввімкнено: {msg}",
                        "  ✗ Power plan not switched: {msg}"),
    "eco.services": ("  ✓ Зупинено фонових служб: {n}",
                     "  ✓ Background services stopped: {n}"),
    "eco.gpu_on": ("  ✓ {gpu}: ліміт потужності {cur} → {new} {unit}",
                   "  ✓ {gpu}: power limit {cur} → {new} {unit}"),
    "eco.gpu_na": ("  · Ліміт відеокарти не змінено: {why}",
                   "  · Graphics card limit unchanged: {why}"),
    "eco.gpu_low": ("  · Ліміт відеокарти вже низький ({cur} {unit}) — не змінюю",
                    "  · Graphics card limit is already low ({cur} {unit}) — leaving it"),
    "eco.gpu_fail": ("  ✗ Ліміт відеокарти не змінився: {err}",
                     "  ✗ Graphics card limit did not change: {err}"),
    "eco.gpu_back": ("  ✓ Ліміт відеокарти повернуто",
                     "  ✓ Graphics card limit restored"),
    "eco.gpu_back_fail": ("  ✗ Ліміт відеокарти не повернуто: {err}. Після перезавантаження драйвер поверне його сам.",
                          "  ✗ Graphics card limit not restored: {err}. The driver resets it after a reboot."),
    "eco.hz": ("  ✓ Частота екрана: {hz} Гц", "  ✓ Refresh rate: {hz} Hz"),
    "eco.hz_back": ("  ✓ Частота екрана: {hz} Гц", "  ✓ Refresh rate: {hz} Hz"),
    "eco.done": ("Еко увімкнено.", "Eco is on."),
    "eco.fail": ("Еко не ввімкнулося — схему живлення не вдалося змінити (подробиці вище).",
                 "Eco did not turn on — the power plan could not be switched (details above)."),
    "eco.back": ("Продуктивність повернуто: ваша схема живлення й налаштування — як до Еко.",
                 "Performance restored: your power plan and settings are as before Eco."),
    "eco.back_part": ("Повернуто не все — подробиці вище. Залишок можна повернути на сторінці «Резервні копії».",
                      "Not everything was restored — details above. The rest can be rolled back on the Backups page."),
    "eco.booster": ("  · Еко ввімкнено — режим гри не перемикає схему живлення",
                    "  · Eco is on — game mode leaves the power plan alone"),
    # 7.6: відкат схем живлення (engine._undo_powercfg, follow_lock)
    "e.plan_gone": ("  · цієї схеми живлення вже немає — видаляти нічого",
                    "  · this power plan no longer exists — nothing to delete"),
    "e.plan_back_fallback": ("  · попередньої схеми живлення вже немає — вмикаю {guid}",
                             "  · the previous power plan no longer exists — switching to {guid}"),
    "e.lock_follow": ("  · закріплення схеми живлення перенесено на {guid}",
                      "  · power plan lock moved to {guid}"),
    "e.plan_gp_refresh": ("  · схему живлення тримає групова політика — оновлюю політики комп'ютера",
                          "  · the power plan is held by Group Policy — refreshing computer policy"),
    "e.plan_gp_reboot": ("схему закріплено політикою, Windows прочитає нове закріплення ({guid}) після "
                         "перезавантаження — після нього повторіть відкат",
                         "the plan is locked by policy; Windows reads the new lock ({guid}) after a restart — "
                         "undo again after restarting"),
    "e.plan_gp_other": ("схему закріплено політикою на {guid} (HKLM\\SOFTWARE\\Policies\\Microsoft\\Power\\"
                        "PowerSettings, ActivePowerScheme) — зніміть закріплення й повторіть відкат",
                        "the plan is locked by policy to {guid} (HKLM\\SOFTWARE\\Policies\\Microsoft\\Power\\"
                        "PowerSettings, ActivePowerScheme) — remove the lock and undo again"),
    "e.plan_gp_foreign": ("схему живлення {guid} не дає ввімкнути групова політика Windows, а не OptimaX "
                          "(gpedit: «Керування живленням» чи інша програма) — OptimaX її не змінює",
                          "Windows Group Policy, not OptimaX, blocks switching to power plan {guid} "
                          "(gpedit: Power Management, or another program) — OptimaX doesn't change it"),
    # що нового
    "wn.760.eco": ("Еко-режим для роботи від зарядної станції чи ДБЖ: процесор без турбо, ліміт відеокарти, тихий "
                   "фон. «Продуктивність» одним натиском повертає все, що ви налаштували в OptimaX. Ідея — від "
                   "користувача, дякуємо!",
                   "Eco mode for running on a power station or UPS: CPU without turbo, a graphics card power limit, "
                   "a quiet background. Performance brings back everything you set up in OptimaX in one click. The "
                   "idea came from a user — thank you!"),
    "wn.760.quick": ("Перемикайте не відкриваючи OptimaX: ярлики «Еко» / «Продуктивність» на робочому столі, "
                     "Ctrl+Alt+Shift+E або автоматично, коли ДБЖ переходить на батарею.",
                     "Switch without opening OptimaX: Eco / Performance desktop shortcuts, Ctrl+Alt+Shift+E, or "
                     "automatically when the UPS goes on battery."),
    "wn.760.plan": ("Надійніший відкат «Максимального плану живлення» (і в розумній оптимізації): попередньої схеми "
                    "вже немає — вмикається «Збалансована», а закріплена схема переходить разом з активною й не "
                    "вказує на видалену.",
                    "More reliable rollback of the Ultimate Performance plan (also in Smart Optimization): if the "
                    "previous plan is gone, Balanced is used, and a locked plan follows the active one instead of "
                    "pointing to a deleted plan."),
}
