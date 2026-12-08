"""Тексти OptimaX 7.6: «Еко» / «Продуктивність» для роботи від зарядної станції чи ДБЖ (ecomode.py, pages_eco.py).
(uk, ru, en)."""

STRINGS = {
    "nav.eco": ("Еко", "Эко", "Eco"),
    "eco.title": ("Еко-режим", "Эко-режим", "Eco mode"),
    "eco.sub": ("Коли вимкнули світло і ПК працює від зарядної станції чи ДБЖ: менше споживання — довше працює "
                "заряд. «Продуктивність» одним натиском повертає все як було, разом з усіма вашими налаштуваннями "
                "OptimaX.",
                "Когда отключили свет и ПК работает от зарядной станции или ИБП: меньше потребление — дольше "
                "держит заряд. «Производительность» одним нажатием возвращает всё как было, вместе со всеми вашими "
                "настройками OptimaX.",
                "For power outages when the PC runs from a power station or UPS: lower power draw, longer runtime. "
                "Performance brings everything back in one click, including all your OptimaX settings."),
    "eco.journal": ("Еко-режим (живлення від станції / ДБЖ)", "Эко-режим (питание от станции / ИБП)",
                    "Eco mode (power station / UPS)"),
    # стан і головна кнопка
    "eco.state_on": ("Еко увімкнено", "Эко включён", "Eco is on"),
    "eco.state_off": ("Продуктивність", "Производительность", "Performance"),
    "eco.b_on": ("Еко", "Эко", "Eco"),
    "eco.b_auto": ("Еко · від батареї", "Эко · от батареи", "Eco · on battery"),
    "eco.b_off": ("звичайний режим", "обычный режим", "normal mode"),
    "eco.state_on_d": ("ПК споживає менше. Коли світло повернеться — натисніть «Повернути продуктивність».",
                       "ПК потребляет меньше. Когда свет вернётся — нажмите «Вернуть производительность».",
                       "The PC draws less power. When the power is back, press Restore performance."),
    "eco.state_off_d": ("Працює ваша звичайна схема живлення з усіма налаштуваннями OptimaX. Зникло світло — "
                        "увімкніть Еко:",
                        "Работает ваша обычная схема питания со всеми настройками OptimaX. Пропал свет — включите "
                        "Эко:",
                        "Your normal power plan with all your OptimaX settings is active. Power outage? Turn on Eco:"),
    "eco.btn_on": ("Увімкнути Еко", "Включить Эко", "Turn on Eco"),
    "eco.btn_off": ("Повернути продуктивність", "Вернуть производительность", "Restore performance"),
    "eco.do.cpu": ("процесор — не більше {cpu}% максимальної частоти", "процессор — не больше {cpu}% максимальной "
                   "частоты", "CPU capped at {cpu}% of its maximum clock"),
    "eco.do.turbo": ("турбо-буст вимкнено", "турбо-буст отключён", "turbo boost off"),
    "eco.do.gpu": ("ліміт потужності відеокарти — {pct}% від стандартного", "лимит мощности видеокарты — {pct}% "
                   "от стандартного", "graphics card power limit at {pct}% of stock"),
    "eco.do.bg": ("фонові служби (індексування, SysMain, телеметрія, завантаження оновлень) зупинено, оновлення "
                  "Windows — на паузі",
                  "фоновые службы (индексирование, SysMain, телеметрия, загрузка обновлений) остановлены, "
                  "обновления Windows — на паузе",
                  "background services (indexing, SysMain, telemetry, update downloads) stopped, Windows Update "
                  "paused"),
    "eco.do.hz": ("частота екрана — 60 Гц", "частота экрана — 60 Гц", "screen refresh rate at 60 Hz"),
    "eco.gpu_now": ("відеокарта зараз: {prev} → {new} {unit}", "видеокарта сейчас: {prev} → {new} {unit}",
                    "graphics card now: {prev} → {new} {unit}"),
    # налаштування
    "eco.set_t": ("Що робить Еко", "Что делает Эко", "What Eco does"),
    "eco.set_d": ("Ваші звичайні налаштування не змінюються: Еко вмикає окрему схему живлення «OptimaX Eco», а "
                  "«Продуктивність» повертає саме ту схему, що була.",
                  "Ваши обычные настройки не меняются: Эко включает отдельную схему питания «OptimaX Eco», а "
                  "«Производительность» возвращает именно ту схему, что была.",
                  "Your normal settings stay untouched: Eco switches to a separate OptimaX Eco power plan, and "
                  "Performance switches back to exactly the plan you had."),
    "eco.cpu_max": ("Максимальний стан процесора", "Максимальное состояние процессора", "Maximum processor state"),
    "eco.turbo": ("Вимкнути турбо-буст", "Отключить турбо-буст", "Turn off turbo boost"),
    "eco.turbo_d": ("Найбільша економія: процесор працює на базовій частоті й майже не гріється.",
                    "Наибольшая экономия: процессор работает на базовой частоте и почти не греется.",
                    "The biggest saving: the CPU stays at its base clock and barely heats up."),
    "eco.gpu": ("Обмежити потужність відеокарти", "Ограничить мощность видеокарты", "Limit graphics card power"),
    "eco.gpu_d": ("NVIDIA і AMD Radeon через драйвер. Не всі карти це дозволяють — тоді OptimaX так і скаже. У AMD "
                  "драйвер дає знизити лише трохи.",
                  "NVIDIA и AMD Radeon через драйвер. Не все карты это позволяют — тогда OptimaX так и скажет. У AMD "
                  "драйвер даёт снизить лишь немного.",
                  "NVIDIA and AMD Radeon through the driver. Not every card allows it — OptimaX will say so. AMD "
                  "drivers only allow a small reduction."),
    "eco.bg": ("Пригальмувати фон", "Притормозить фон", "Quiet the background"),
    "eco.bg_d": ("Зупинити індексування пошуку, SysMain, телеметрію й завантаження оновлень і поставити оновлення "
                 "Windows на паузу (сама закінчиться через 7 днів). Ваші програми не закриваються.",
                 "Остановить индексирование поиска, SysMain, телеметрию и загрузку обновлений и поставить обновления "
                 "Windows на паузу (сама закончится через 7 дней). Ваши программы не закрываются.",
                 "Stop search indexing, SysMain, telemetry and update downloads, and pause Windows Update (ends on "
                 "its own after 7 days). Your apps are not closed."),
    "eco.hz60": ("Частота екрана 60 Гц", "Частота экрана 60 Гц", "60 Hz refresh rate"),
    "eco.hz60_d": ("Для моніторів 144 Гц і вище: відеокарта менше працює навіть на робочому столі.",
                   "Для мониторов 144 Гц и выше: видеокарта меньше работает даже на рабочем столе.",
                   "For 144 Hz+ monitors: the graphics card works less even on the desktop."),
    "eco.next": ("Нові налаштування діятимуть наступного разу, коли ви ввімкнете Еко.",
                 "Новые настройки начнут действовать в следующий раз, когда вы включите Эко.",
                 "New settings apply the next time you turn Eco on."),
    # швидке перемикання
    "eco.quick_t": ("Швидке перемикання", "Быстрое переключение", "Quick switching"),
    "eco.quick_d": ("Не відкриваючи OptimaX: гаряча клавіша, ярлики на робочому столі або автоматично.",
                    "Не открывая OptimaX: горячая клавиша, ярлыки на рабочем столе или автоматически.",
                    "Without opening OptimaX: a hotkey, desktop shortcuts or automatically."),
    "eco.hk": ("Еко ↔ Продуктивність, поки OptimaX працює (і згорнута в трей).",
               "Эко ↔ Производительность, пока OptimaX работает (и свёрнута в трей).",
               "Eco ↔ Performance while OptimaX is running (also minimized to the tray)."),
    "eco.hk_off": ("Гарячі клавіші вимкнено в «Налаштуваннях».", "Горячие клавиши отключены в «Настройках».",
                   "Hotkeys are turned off in Settings."),
    "eco.lnk_make": ("Створити ярлики на робочому столі", "Создать ярлыки на рабочем столе",
                     "Create desktop shortcuts"),
    "eco.lnk_again": ("Створити ярлики знову", "Создать ярлыки заново", "Recreate shortcuts"),
    "eco.lnk_remove": ("Прибрати ярлики", "Убрать ярлыки", "Remove shortcuts"),
    "eco.lnk_d": ("Два ярлики: «OptimaX Еко» і «OptimaX Продуктивність». Працюють без вікна UAC (через задачу "
                  "планувальника) — і коли OptimaX закрита. Свою гарячу клавішу можна призначити у властивостях "
                  "ярлика.",
                  "Два ярлыка: «OptimaX Эко» и «OptimaX Производительность». Работают без окна UAC (через задачу "
                  "планировщика) — и когда OptimaX закрыта. Свою горячую клавишу можно назначить в свойствах ярлыка.",
                  "Two shortcuts: OptimaX Eco and OptimaX Performance. They work without a UAC prompt (through a "
                  "scheduled task), even when OptimaX is closed. You can set your own hotkey in the shortcut's "
                  "properties."),
    "eco.lnk_eco": ("OptimaX Еко", "OptimaX Эко", "OptimaX Eco"),
    "eco.lnk_perf": ("OptimaX Продуктивність", "OptimaX Производительность", "OptimaX Performance"),
    "eco.lnk_ok": ("Ярлики й задачі створено.", "Ярлыки и задачи созданы.", "Shortcuts and tasks created."),
    "eco.lnk_done": ("Ярлики — на робочому столі", "Ярлыки — на рабочем столе", "Shortcuts are on the desktop"),
    "eco.lnk_removed": ("Ярлики прибрано", "Ярлыки убраны", "Shortcuts removed"),
    "eco.lnk_fail": ("Ярлики не вдалося створити: {err}", "Ярлыки не удалось создать: {err}",
                     "Could not create the shortcuts: {err}"),
    "eco.auto": ("Вмикати Еко, коли ПК працює від батареї", "Включать Эко, когда ПК работает от батареи",
                 "Turn on Eco when the PC runs on battery"),
    "eco.auto_d": ("Для ДБЖ, підключеного до ПК кабелем USB (Windows бачить його як батарею), і ноутбуків. Світло "
                   "повернулося — знову «Продуктивність». Зарядні станції (EcoFlow, Bluetti тощо) комп'ютеру про "
                   "відключення не повідомляють — для них ярлики й гаряча клавіша.",
                   "Для ИБП, подключённого к ПК кабелем USB (Windows видит его как батарею), и ноутбуков. Свет "
                   "вернулся — снова «Производительность». Зарядные станции (EcoFlow, Bluetti и т. п.) компьютеру "
                   "об отключении не сообщают — для них ярлыки и горячая клавиша.",
                   "For a UPS connected to the PC with a USB cable (Windows sees it as a battery) and for laptops. "
                   "Power back — Performance again. Power stations (EcoFlow, Bluetti etc.) don't tell the PC about "
                   "an outage — use the shortcuts or the hotkey for them."),
    "eco.auto_on": ("Еко вмикатиметься від батареї", "Эко будет включаться от батареи", "Eco will turn on on battery"),
    "eco.auto_off": ("Автоматичне Еко вимкнено", "Автоматическое Эко отключено", "Automatic Eco turned off"),
    "eco.src_ac": ("Зараз: живлення від мережі.", "Сейчас: питание от сети.", "Now: on AC power."),
    "eco.src_dc": ("Зараз: від батареї ({pct}%).", "Сейчас: от батареи ({pct}%).", "Now: on battery ({pct}%)."),
    "eco.src_bat": ("Батарею чи ДБЖ Windows бачить — автоматичне перемикання працюватиме.",
                    "Батарею или ИБП Windows видит — автоматическое переключение будет работать.",
                    "Windows sees a battery or UPS — automatic switching will work."),
    "eco.src_nobat": ("Батареї чи ДБЖ Windows не бачить — для станції користуйтеся ярликами чи гарячою клавішею.",
                      "Батареи или ИБП Windows не видит — для станции пользуйтесь ярлыками или горячей клавишей.",
                      "Windows sees no battery or UPS — for a power station use the shortcuts or the hotkey."),
    "eco.tip_t": ("Ще більше заряду", "Ещё больше заряда", "Even more runtime"),
    "eco.tip_d": ("У грі найбільше економить обмеження FPS (наприклад, 60): його можна задати для гри в профілі "
                  "драйвера NVIDIA на сторінці «Ігри». Зменште яскравість монітора й вимкніть підсвітку — це теж "
                  "помітні вати.",
                  "В игре больше всего экономит ограничение FPS (например, 60): его можно задать для игры в профиле "
                  "драйвера NVIDIA на странице «Игры». Уменьшите яркость монитора и отключите подсветку — это тоже "
                  "заметные ватты.",
                  "In games, an FPS cap (e.g. 60) saves the most: set it for the game in the NVIDIA driver profile on "
                  "the Games page. Lower the monitor brightness and turn off RGB lighting — those are noticeable "
                  "watts too."),
    # тости
    "eco.started": ("Еко увімкнено — ПК споживає менше", "Эко включён — ПК потребляет меньше",
                    "Eco is on — the PC draws less power"),
    "eco.auto_started": ("Живлення від батареї — Еко увімкнено", "Питание от батареи — Эко включён",
                         "On battery power — Eco turned on"),
    "eco.stopped": ("Продуктивність повернуто", "Производительность возвращена", "Performance restored"),
    "hk.eco": ("Еко ↔ Продуктивність", "Эко ↔ Производительность", "Eco ↔ Performance"),
    # журнал
    "eco.on_t": ("Вмикаю Еко…", "Включаю Эко…", "Turning on Eco…"),
    "eco.off_t": ("Повертаю продуктивність…", "Возвращаю производительность…", "Restoring performance…"),
    "eco.scheme_on": ("  ✓ Схема «OptimaX Eco»: процесор до {cpu}%", "  ✓ Схема «OptimaX Eco»: процессор до {cpu}%",
                      "  ✓ OptimaX Eco plan: CPU up to {cpu}%"),
    "eco.scheme_fail": ("  ✗ Схему живлення не ввімкнено: {msg}", "  ✗ Схема питания не включена: {msg}",
                        "  ✗ Power plan not switched: {msg}"),
    "eco.services": ("  ✓ Зупинено фонових служб: {n}", "  ✓ Остановлено фоновых служб: {n}",
                     "  ✓ Background services stopped: {n}"),
    "eco.gpu_on": ("  ✓ {gpu}: ліміт потужності {cur} → {new} {unit}", "  ✓ {gpu}: лимит мощности {cur} → {new} {unit}",
                   "  ✓ {gpu}: power limit {cur} → {new} {unit}"),
    "eco.gpu_na": ("  · Ліміт відеокарти не змінено: {why}", "  · Лимит видеокарты не изменён: {why}",
                   "  · Graphics card limit unchanged: {why}"),
    "eco.gpu_low": ("  · Ліміт відеокарти вже низький ({cur} {unit}) — не змінюю",
                    "  · Лимит видеокарты уже низкий ({cur} {unit}) — не меняю",
                    "  · Graphics card limit is already low ({cur} {unit}) — leaving it"),
    "eco.gpu_fail": ("  ✗ Ліміт відеокарти не змінився: {err}", "  ✗ Лимит видеокарты не изменился: {err}",
                     "  ✗ Graphics card limit did not change: {err}"),
    "eco.gpu_back": ("  ✓ Ліміт відеокарти повернуто", "  ✓ Лимит видеокарты возвращён",
                     "  ✓ Graphics card limit restored"),
    "eco.gpu_back_fail": ("  ✗ Ліміт відеокарти не повернуто: {err}. Після перезавантаження драйвер поверне його сам.",
                          "  ✗ Лимит видеокарты не возвращён: {err}. После перезагрузки драйвер вернёт его сам.",
                          "  ✗ Graphics card limit not restored: {err}. The driver resets it after a reboot."),
    "eco.hz": ("  ✓ Частота екрана: {hz} Гц", "  ✓ Частота экрана: {hz} Гц", "  ✓ Refresh rate: {hz} Hz"),
    "eco.hz_back": ("  ✓ Частота екрана: {hz} Гц", "  ✓ Частота экрана: {hz} Гц", "  ✓ Refresh rate: {hz} Hz"),
    "eco.done": ("Еко увімкнено.", "Эко включён.", "Eco is on."),
    "eco.fail": ("Еко не ввімкнулося — схему живлення не вдалося змінити (подробиці вище).",
                 "Эко не включился — схему питания не удалось изменить (подробности выше).",
                 "Eco did not turn on — the power plan could not be switched (details above)."),
    "eco.back": ("Продуктивність повернуто: ваша схема живлення й налаштування — як до Еко.",
                 "Производительность возвращена: ваша схема питания и настройки — как до Эко.",
                 "Performance restored: your power plan and settings are as before Eco."),
    "eco.back_part": ("Повернуто не все — подробиці вище. Залишок можна повернути на сторінці «Резервні копії».",
                      "Возвращено не всё — подробности выше. Остаток можно вернуть на странице «Резервные копии».",
                      "Not everything was restored — details above. The rest can be rolled back on the Backups page."),
    "eco.booster": ("  · Еко ввімкнено — режим гри не перемикає схему живлення",
                    "  · Эко включён — режим игры не переключает схему питания",
                    "  · Eco is on — game mode leaves the power plan alone"),
    # 7.6: відкат схем живлення (engine._undo_powercfg, follow_lock)
    "e.plan_gone": ("  · цієї схеми живлення вже немає — видаляти нічого", "  · этой схемы питания уже нет — удалять "
                    "нечего", "  · this power plan no longer exists — nothing to delete"),
    "e.plan_back_fallback": ("  · попередньої схеми живлення вже немає — вмикаю {guid}",
                             "  · прежней схемы питания уже нет — включаю {guid}",
                             "  · the previous power plan no longer exists — switching to {guid}"),
    "e.lock_follow": ("  · закріплення схеми живлення перенесено на {guid}",
                      "  · закрепление схемы питания перенесено на {guid}",
                      "  · power plan lock moved to {guid}"),
    # що нового
    "wn.760.eco": ("Еко-режим для роботи від зарядної станції чи ДБЖ: процесор без турбо, ліміт відеокарти, тихий "
                   "фон. «Продуктивність» одним натиском повертає все, що ви налаштували в OptimaX. Ідея — від "
                   "користувача, дякуємо!",
                   "Эко-режим для работы от зарядной станции или ИБП: процессор без турбо, лимит видеокарты, тихий "
                   "фон. «Производительность» одним нажатием возвращает всё, что вы настроили в OptimaX. Идея — от "
                   "пользователя, спасибо!",
                   "Eco mode for running on a power station or UPS: CPU without turbo, a graphics card power limit, "
                   "a quiet background. Performance brings back everything you set up in OptimaX in one click. The "
                   "idea came from a user — thank you!"),
    "wn.760.quick": ("Перемикайте не відкриваючи OptimaX: ярлики «Еко» / «Продуктивність» на робочому столі, "
                     "Ctrl+Alt+Shift+E або автоматично, коли ДБЖ переходить на батарею.",
                     "Переключайте не открывая OptimaX: ярлыки «Эко» / «Производительность» на рабочем столе, "
                     "Ctrl+Alt+Shift+E или автоматически, когда ИБП переходит на батарею.",
                     "Switch without opening OptimaX: Eco / Performance desktop shortcuts, Ctrl+Alt+Shift+E, or "
                     "automatically when the UPS goes on battery."),
    "wn.760.plan": ("Надійніший відкат «Максимального плану живлення» (і в розумній оптимізації): попередньої схеми "
                    "вже немає — вмикається «Збалансована», а закріплена схема переходить разом з активною й не "
                    "вказує на видалену.",
                    "Надёжнее откат «Максимального плана питания» (и в умной оптимизации): прежней схемы уже нет — "
                    "включается «Сбалансированная», а закреплённая схема переходит вместе с активной и не указывает "
                    "на удалённую.",
                    "More reliable rollback of the Ultimate Performance plan (also in Smart Optimization): if the "
                    "previous plan is gone, Balanced is used, and a locked plan follows the active one instead of "
                    "pointing to a deleted plan."),
}
