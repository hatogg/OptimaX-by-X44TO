"""OptimaX — переклади розділу «Миша» (7.4: окремий пункт меню): частота опитування, налаштування вказівника Windows,
перерахунок чутливості між іграми."""

STRINGS = {
    "hwc.sec.mouse": ("Миша й клавіатура", "Mouse & keyboard"),

    # ── 7.4: окремий розділ «Миша» ──
    "nav.mouse": ("Миша", "Mouse"),
    "mouse.page.title": ("Миша", "Mouse"),
    "mouse.page.sub": ("DPI і частота опитування просто з OptimaX — для Logitech, Razer, ASUS, ATK і VXE, через журнал із "
                       "відкатом. Тут же — перевірка миші, вказівник Windows і перерахунок чутливості між іграми.",
                       "DPI and polling rate straight from OptimaX — for Logitech, Razer, ASUS, ATK and VXE, through the "
                       "journal with undo. Plus a mouse check, the Windows pointer and sensitivity conversion "
                       "between games."),
    "mouse.ui.yours": ("ВАШІ МИШІ", "YOUR MICE"),
    "mouse.ui.kbds": ("КЛАВІАТУРИ", "KEYBOARDS"),
    "mouse.ui.none_t": ("Миші не знайдено", "No mouse found"),
    "mouse.ui.crumb": ("Пристрої  ›  {name}", "Devices  ›  {name}"),
    "mouse.ui.connected": ("Підключено", "Connected"),
    "mouse.ui.via_hid": ("звичайний USB HID", "plain USB HID"),
    "mouse.ui.via": ("протокол {p}", "{p} protocol"),
    "mouse.ui.battery": ("батарея", "battery"),
    "mouse.ui.t_perf": ("Продуктивність", "Performance"),
    "mouse.ui.t_test": ("Перевірка", "Check"),
    "mouse.ui.t_win": ("Вказівник Windows", "Windows pointer"),
    "mouse.ui.t_conv": ("Чутливість в іграх", "Game sensitivity"),
    "mouse.ui.sens": ("Чутливість", "Sensitivity"),
    "mouse.ui.sens_ro": ("Значення прочитано з самої миші; змінювати його ця миша OptimaX не дає.",
                         "Read from the mouse itself; this mouse doesn't let OptimaX change it."),
    "mouse.dev.dpi_na_d": ("DPI ця миша без програми виробника не повідомляє.",
                           "This mouse doesn't report DPI without its vendor app."),
    "mouse.ui.range": ("{lo}–{hi}", "{lo}–{hi}"),
    "mouse.ui.rate": ("Частота опитування", "Polling rate"),
    "mouse.ui.rate_d": ("Вища частота — курсор оновлюється частіше й плавніше, але більше навантаження на процесор "
                        "і швидше сідає батарея. Клік по стовпчику — змінити.",
                        "Higher rates update the cursor more often and more smoothly, at the cost of CPU load and "
                        "battery. Click a bar to change it."),
    "mouse.ui.rate_ro": ("Показано, що повідомила миша чи що виміряно; змінити частоту можна в програмі виробника.",
                         "Shows what the mouse reported or what was measured; change it in the vendor app."),
    "mouse.ui.ctl": ("Зміни", "Changes"),
    "mouse.ui.trail": ("Слід руху", "Motion trail"),
    "mouse.ui.trail_d": ("Рухайте мишею в полі: кожна точка — один звіт миші. Густий слід — висока частота.",
                         "Move the mouse in the box: each dot is one report. A dense trail means a high rate."),

    # ── частота опитування ──
    "mouse.poll.title": ("Частота опитування", "Polling rate"),
    "mouse.poll.sub": ("Скільки разів на секунду миша надсилає рух. Заміряємо через Raw Input — ті самі події, що "
                       "бачать ігри; паузи, коли миша стоїть, не рахуємо.",
                       "How many times per second the mouse reports movement. Measured with Raw Input — the same "
                       "events games see; pauses while the mouse stands still are not counted."),
    "mouse.poll.run": ("Почати тест", "Start test"),
    "mouse.poll.again": ("Ще раз", "Run again"),
    "mouse.poll.none": ("Тест ще не запускали.", "Not tested yet."),
    "mouse.poll.dlg": ("Тест частоти опитування", "Polling rate test"),
    "mouse.poll.hint": ("Швидко водіть мишею колами весь час тесту ({s} с) — відлік почнеться з першого руху. "
                        "Повільний рух сенсор передає рідше, і частота вийде нижчою.",
                        "Move the mouse quickly in circles for the whole test ({s} s) — it starts with the first "
                        "movement. Slow movement is reported less often and gives a lower rate."),
    "mouse.poll.wait": ("Чекаю на рух миші…", "Waiting for mouse movement…"),
    "mouse.poll.live": ("Подій: {n} · лишилось {s} с", "Events: {n} · {s} s left"),
    "mouse.poll.stop": ("Завершити", "Finish"),
    "mouse.poll.hz": ("{hz} Гц", "{hz} Hz"),
    "mouse.poll.nearest": ("Стандарт: {hz} Гц", "Standard: {hz} Hz"),
    "mouse.poll.avg": ("Середня", "Average"),
    "mouse.poll.median": ("Медіана", "Median"),
    "mouse.poll.stability": ("Стабільність", "Stability"),
    "mouse.poll.stability_v": ("{p}% вікон у межах ±10 %",
                               "{p}% of windows within ±10%"),
    "mouse.poll.events": ("Подій руху", "Movement events"),
    "mouse.poll.active": ("Час руху", "Time moving"),
    "mouse.poll.active_v": ("{s} с", "{s} s"),
    "mouse.poll.devices": ("Пристроїв", "Devices"),
    "mouse.poll.few": ("Замало подій руху ({n} за {s} с), щоб чесно назвати частоту. Водіть мишею колами "
                       "безперервно весь тест.",
                       "Too few movement events ({n} in {s} s) to name a rate honestly. Keep moving the mouse in "
                       "circles for the whole test."),
    "mouse.poll.noraw": ("Raw Input недоступний: {err}", "Raw Input unavailable: {err}"),
    "mouse.poll.absolute": ("Миша надсилає абсолютні координати (віддалений стіл, віртуальна машина чи планшет) — "
                            "частоту тут не заміряти.",
                            "The mouse sends absolute coordinates (remote desktop, virtual machine or tablet) — the "
                            "rate can't be measured here."),
    "mouse.poll.low": ("Заміряна частота нижча за стандарт {hz} Гц: рухайте швидше або перевірте частоту в програмі "
                       "миші.",
                       "The measured rate is below the {hz} Hz standard: move faster or check the rate in the mouse "
                       "software."),
    "mouse.poll.high": ("Від 4000 Гц обробка повідомлень Windows може недораховувати події — звірте з програмою "
                        "виробника миші.",
                        "From 4000 Hz, Windows message handling may miss events — compare with the mouse maker's "
                        "software."),
    "mouse.poll.unstable": ("Частота скаче: бездротовий приймач далеко, USB-хаб або завантажений процесор.",
                            "The rate jumps around: wireless receiver too far, a USB hub or a busy CPU."),
    "mouse.poll.demo": ("Режим перегляду: імітований потік подій, не ваша миша.",
                        "Preview mode: a simulated event stream, not your mouse."),

    # ── налаштування Windows ──
    "mouse.win.title": ("Налаштування вказівника Windows", "Windows pointer settings"),
    "mouse.win.sub": ("Читаємо з реєстру поточного користувача. Ігри з Raw Input (більшість сучасних шутерів) їх не "
                      "використовують — вони важливі для робочого столу й ігор без Raw Input.",
                      "Read from the current user's registry. Games with Raw Input (most modern shooters) ignore them "
                      "— they matter for the desktop and games without Raw Input."),
    "mouse.win.speed": ("Швидкість вказівника", "Pointer speed"),
    "mouse.win.speed_v": ("{v} з 20 · поділка {n} з 11 · ×{m}",
                          "{v} of 20 · notch {n} of 11 · ×{m}"),
    "mouse.win.speed_d": ("MouseSensitivity 1–20. Значення 10 (6-та поділка) — множник 1.0: один відлік сенсора — "
                          "один піксель, без пропусків і повторів.",
                          "MouseSensitivity 1–20. Value 10 (the 6th notch) is a 1.0 multiplier: one sensor count is "
                          "one pixel, nothing skipped or repeated."),
    "mouse.win.accel": ("Підвищена точність (прискорення)",
                        "Enhance pointer precision (acceleration)"),
    "mouse.win.accel_on": ("увімкнено · MouseSpeed {s}, пороги {a}/{b}",
                           "on · MouseSpeed {s}, thresholds {a}/{b}"),
    "mouse.win.accel_off": ("вимкнено · MouseSpeed 0", "off · MouseSpeed 0"),
    "mouse.win.accel_d": ("Коли ввімкнено, швидкий рух переносить курсор далі, ніж повільний на ту саму відстань: "
                          "м'язова пам'ять не працює однаково.",
                          "When on, a fast movement carries the cursor further than a slow one over the same "
                          "distance, so muscle memory doesn't stay consistent."),
    "mouse.win.rec": ("Для ігор: швидкість 10 і прискорення вимкнено — рух 1:1, однаковий за будь-якої швидкості "
                      "руки. FPS це не додає.",
                      "For games: speed 10 and acceleration off — 1:1 movement, the same at any hand speed. It "
                      "doesn't add FPS."),
    "mouse.win.ok": ("Як рекомендовано", "As recommended"),
    "mouse.win.differs": ("Відрізняється", "Differs"),
    "mouse.win.applied": ("Змінено через OptimaX — можна відкотити до ваших попередніх значень.",
                          "Changed by OptimaX — can be rolled back to your previous values."),
    "mouse.win.apply": ("Швидкість 10 + без прискорення", "Speed 10 + no acceleration"),
    "mouse.win.apply_q": ("Буде записано MouseSensitivity = 10, MouseSpeed = 0, MouseThreshold1/2 = 0 і застосовано "
                          "одразу. Попередні значення збережуться в журналі відкату.",
                          "Sets MouseSensitivity = 10, MouseSpeed = 0, MouseThreshold1/2 = 0 and applies it right "
                          "away. Your previous values are kept in the rollback journal."),
    "mouse.win.undo": ("Відкотити", "Roll back"),

    # ── перерахунок чутливості ──
    "mouse.conv.title": ("Чутливість між іграми", "Sensitivity between games"),
    "mouse.conv.sub": ("Та сама відстань руки на оберт 360° в іншій грі (огляд без прицілу). Лише ігри з точно "
                       "відомим кутом повороту на одиницю руху.",
                       "The same hand distance per 360° turn in another game (hip-fire view). Only games whose turn "
                       "angle per count is known exactly."),
    "mouse.conv.dpi": ("DPI миші", "Mouse DPI"),
    "mouse.conv.sens": ("Чутливість у грі", "In-game sensitivity"),
    "mouse.conv.from": ("З гри", "From game"),
    "mouse.conv.to": ("У гру", "To game"),
    "mouse.conv.result": ("Чутливість: {s}", "Sensitivity: {s}"),
    "mouse.conv.cm": ("См на 360°", "cm per 360°"),
    "mouse.conv.in": ("Дюймів на 360°", "Inches per 360°"),
    "mouse.conv.edpi": ("eDPI ({game})", "eDPI ({game})"),
    "mouse.conv.bad": ("Введіть DPI і чутливість більші за нуль.",
                       "Enter a DPI and sensitivity above zero."),
    # 7.4: підключені миші
    "mouse.dev.title": ("Миші", "Mice"),
    "mouse.dev.sub": ("Ваші підключені миші. Виберіть, щоб відкрити.",
                      "Your connected mice. Pick one to open it."),
    "mouse.dev.note": ("DPI і частоту миші Logitech читаємо з неї самої (HID++), нічого в ній не змінюючи. Інші миші "
                       "без програми виробника DPI не повідомляють — частоту можна виміряти тестом нижче.",
                       "For Logitech mice the DPI and rate are read from the mouse itself (HID++), changing nothing. "
                       "Other mice don't report DPI without the maker's app — the test below measures the rate."),
    "mouse.dev.refresh": ("Оновити", "Refresh"),
    "mouse.dev.scanning": ("Шукаємо миші…", "Looking for mice…"),
    "mouse.dev.none": ("Мишей не знайдено. Підключіть мишу й натисніть «Оновити».",
                       "No mice found. Plug in a mouse and press Refresh."),
    "mouse.dev.connected": ("Під'єднано · {vendor}", "Connected · {vendor}"),
    "mouse.dev.dpi": ("{v} DPI", "{v} DPI"),
    "mouse.dev.dpi_na": ("DPI —", "DPI —"),
    "mouse.dev.khz": ("{v}K Гц", "{v}K Hz"),
    "mouse.dev.hz_na": ("Гц —", "Hz —"),
    "mouse.dev.measured": ("≈{hz} · виміряно", "≈{hz} · measured"),
    "mouse.dev.from_device": ("DPI й частоту повідомила сама миша.",
                              "The mouse itself reported the DPI and rate."),
    "mouse.dev.no_protocol": ("Ця миша не повідомляє DPI без програми виробника. Частоту можна виміряти тестом нижче.",
                              "This mouse doesn't report DPI without its maker's app. Measure the rate with the test "
                              "below."),
    "mouse.dev.back": ("‹ Усі миші", "‹ All mice"),
    "mouse.dev.check": ("Перевірка миші", "Mouse check"),
    "mouse.dev.dpi_t": ("DPI", "DPI"),
    "mouse.dev.poll_t": ("ЧАСТОТА ОПИТУВАННЯ", "POLLING"),
    "mouse.dev.hz_unit": ("Гц", "Hz"),
    "mouse.dev.meas": ("виміряно", "measured"),
    "mouse.dev.higher": ("Вища — плавніше.", "Higher is smoother."),
    "mouse.dev.readonly": ("Значення прочитано з самої миші. Змінювати DPI й частоту OptimaX ще не вміє — це буде "
                           "окремим кроком із журналом і відкатом.",
                           "Values are read from the mouse itself. OptimaX can't change DPI or rate yet — that comes "
                           "as a separate step with the journal and rollback."),
    "mouse.pad.hint": ("Рухайте мишею тут: кожна точка — один звіт миші.",
                       "Move your mouse here: every dot is one report from the mouse."),
    # 7.4: клавіатури
    "kbd.title": ("Клавіатури", "Keyboards"),
    "kbd.sub": ("Підключені клавіатури: назва з самого пристрою й виробник. Клік — перевірка клавіш.",
                "Connected keyboards: the name reported by the device and the maker. Click to test the keys."),
    "kbd.none": ("Клавіатур не знайдено.", "No keyboards found."),
    "kbd.bus.usb": ("USB", "USB"),
    "kbd.bus.ps2": ("Вбудована · PS/2", "Built-in · PS/2"),
    "kbd.click": ("Натисніть, щоб перевірити клавіші.",
                  "Click to test the keys."),
    "kbd.note": ("Ігрові миші часто мають «клавіатуру» для макрокнопок, а клавіатури — «мишу» для макросів: OptimaX "
                 "показує пристрій там, чим він є насправді. Частоту опитування показуємо, лише коли її повідомляє "
                 "сама клавіатура (Logitech, HID++).",
                 "Gaming mice often include a \"keyboard\" for macro buttons and keyboards a \"mouse\" for macros: "
                 "OptimaX lists each device as what it really is. The polling rate is shown only when the keyboard "
                 "reports it itself (Logitech, HID++)."),
    # 7.4: зміна DPI й частоти
    "mouse.set.title": ("Миша {name}: DPI і частота", "Mouse {name}: DPI and rate"),
    "mouse.set.host": ("  Миша працювала з профілем у своїй пам'яті — перемикаю на налаштування від програми "
                       "(профіль у миші не змінюється).",
                       "  The mouse used its onboard profile — switching to host settings (the onboard profile isn't "
                       "changed)."),
    "mouse.set.ok": ("  ✓ {what}: {v}", "  ✓ {what}: {v}"),
    "mouse.set.mismatch": ("  ✗ {what}: просили {want}, миша каже {got}",
                           "  ✗ {what}: asked {want}, the mouse reports {got}"),
    "mouse.set.err": ("  ✗ Миша не відповіла: {err}", "  ✗ The mouse didn't answer: "
                      "{err}"),
    "mouse.set.restored_onboard": ("  Миша знову працює з профілем у своїй пам'яті — як до OptimaX.",
                                   "  The mouse is back on its onboard profile — as before OptimaX."),
    "mouse.set.restored": ("  DPI й частоту миші повернуто.",
                           "  Mouse DPI and rate restored."),
    "mouse.set.absent": ("Миша не під'єднана ({err}) — запис лишився в журналі: під'єднайте її й натисніть "
                         "«Повернути як було» ще раз.",
                         "The mouse isn't connected ({err}) — the record stays in the journal: plug it in and press "
                         "Restore again."),
    "mouse.set.undo_fail": ("Миша не повернулася до знімка ({err}) — запис лишився в журналі.",
                            "The mouse didn't return to the snapshot ({err}) — the record stays in the journal."),
    "mouse.set.no_snap": ("  ✗ Не змінюю {what}: його не вдалося зняти для відкату.",
                          "  ✗ Not changing {what}: it couldn't be captured for rollback."),
    "mouse.set.bad_snap": ("  ✗ Миша повідомила значення, яке відкат не зможе повернути, — нічого не змінюю.",
                           "  ✗ The mouse reported a value rollback couldn't restore — changing nothing."),
    "mouse.set.other_mouse": ("  ✗ Зараз під'єднано іншу мишу, ніж у знімку журналу, — спершу «Повернути як "
                              "було» з тією мишею.",
                              "  ✗ A different mouse is connected than in the journal snapshot — restore with that "
                              "mouse first."),
    "mouse.set.revert": ("Повернути як було", "Restore"),
    "mouse.set.applying": ("Застосовую…", "Applying…"),
    "mouse.set.done": ("Застосовано. «Повернути як було» — профіль миші як до OptimaX.",
                       "Applied. Restore brings back the mouse's own profile."),
    "mouse.set.failed": ("Не вдалося — деталі в журналі дій.",
                         "Failed — see the activity log."),
    "mouse.set.drag": ("Повзунок прилипає до 400 / 800 / 1600 / 3200; із Shift — по одному кроку. Точне число — в "
                       "полі (Enter) або кнопками −/+.",
                       "The slider snaps to 400 / 800 / 1600 / 3200; hold Shift for single steps. Type an exact "
                       "value (Enter) or use −/+."),
    "mouse.set.mode_host": ("Налаштування: від OptimaX (у пам'яті миші — свій профіль, він не змінюється). Зазвичай "
                            "після перепідключення миша повертається до свого профілю.",
                            "Settings: from OptimaX (the mouse's onboard profile is unchanged). Replugging "
                            "usually returns the mouse to its own profile."),
    "mouse.set.mode_onboard": ("Налаштування: профіль у пам'яті миші.",
                               "Settings: the mouse's onboard profile."),
    "mouse.om.open": ("Налаштувати в OpenMouse", "Configure in OpenMouse"),
    "mouse.om.d": ("OpenMouse — відкритий центр керування мишами в браузері: DPI, частота, кнопки, профілі для ATK, "
                   "VXE, Razer, Pulsar, Lamzu, MCHOSE, Endgame Gear, Finalmouse та інших. Відкриється в браузері на "
                   "Chromium (Chrome, Edge, Brave) — там миша підключається через WebHID. Закрийте фірмову програму "
                   "миші, щоб вона не займала пристрій. Зміни там робить OpenMouse, не OptimaX, тож у журналі "
                   "відкату їх не буде.",
                   "OpenMouse is an open, browser-based mouse control panel: DPI, polling rate, buttons and profiles "
                   "for ATK, VXE, Razer, Pulsar, Lamzu, MCHOSE, Endgame Gear, Finalmouse and more. It opens in a "
                   "Chromium browser (Chrome, Edge, Brave), where the mouse connects over WebHID. Close the vendor "
                   "app so it does not hold the device. Changes there are made by OpenMouse, not OptimaX, so they "
                   "are not in the undo journal."),
    # 7.4: миші ATK / VXE — протокол перенесено з OpenMouse
    "mouse.atk.note": ("Протокол ATK / VXE (з OpenMouse): значення пишуться в пам'ять миші й перевіряються "
                       "читанням. «Повернути як було» записує назад те, що було в миші до OptimaX.",
                       "ATK / VXE protocol (from OpenMouse): values are written to the mouse's memory and "
                       "checked by reading back. Restore writes back what the mouse held before OptimaX."),
    "mouse.atk.no_sensor": ("Протокол ATK / VXE: частоту можна змінити. Сенсор цієї моделі невідомий, тому DPI "
                            "не змінюємо — без нього кодування було б здогадкою.",
                            "ATK / VXE protocol: the polling rate can be changed. This model's sensor is unknown, "
                            "so DPI is left alone — its encoding would be a guess."),
    "mouse.razer.note": ("Протокол Razer (з OpenMouse): поточний DPI і частота, кожна зміна перевіряється читанням. "
                         "Ступені DPI кнопки миші не змінюються. Razer Synapse краще закрити — він тримає той самий "
                         "канал.",
                         "Razer protocol (from OpenMouse): current DPI and polling rate, each change checked by "
                         "reading back. The DPI button stages are left as they are. Close Razer Synapse — it holds the "
                         "same channel."),
    "mouse.razer.untested": ("Протокол Razer (з OpenMouse). Цю модель там ще не перевіряли на справжній миші: команди "
                             "ті самі, що й у перевірених, і кожна зміна перевіряється читанням, але якщо миша не "
                             "відповідає — значить, вона говорить інакше. Razer Synapse краще закрити.",
                             "Razer protocol (from OpenMouse). This model has not been tested on real hardware there: "
                             "the commands are the same as on tested ones and every change is read back, but a mouse "
                             "that does not answer speaks differently. Close Razer Synapse."),
    "mouse.asus.note": ("Протокол ASUS ROG / TUF (з OpenMouse): DPI активного ступеня й частота, кожна зміна "
                        "зберігається в пам'яті миші й перевіряється читанням. Armoury Crate краще закрити — він "
                        "тримає той самий канал.",
                        "ASUS ROG / TUF protocol (from OpenMouse): the active stage's DPI and the polling rate; each "
                        "change is saved to the mouse and read back. Close Armoury Crate — it holds the same "
                        "channel."),
    "mouse.asus.untested": ("Цю модель в OpenMouse ще не перевіряли на справжній миші.",
                            "OpenMouse has not tested this model on real hardware yet."),
    "rs.mouse": ("Налаштування миші (DPI, частота) повертаються в самій OptimaX: «Миша» → «Повернути як було».",
                 "Mouse settings (DPI, rate) are restored in OptimaX itself: Mouse → Restore."),
    # 7.4: тест клавіатури з розкладкою
    "kbt.hint": ("Натискайте клавіші: натиснута зараз світиться, перевірена — зелена рамка. Затисніть кілька разом, "
                 "щоб побачити, скільки клавіатура передає одночасно.",
                 "Press keys: the one held now lights up, tested ones get a green outline. Hold several together to "
                 "see how many the keyboard reports at once."),
    "kbt.count": ("Перевірено {n} з {total} · затиснуто зараз {now} · одночасно максимум {max}",
                  "Tested {n} of {total} · held now {now} · most at once {max}"),
    "kbt.last": ("Остання: {k} (скан-код {sc})", "Last: {k} (scan code {sc})"),
    "kbt.chatter": ("Дребезг (подвійне спрацювання швидше за {ms} мс): {keys}",
                    "Chatter (double press faster than {ms} ms): {keys}"),
    "kbt.reset": ("Почати заново", "Start over"),
    "kbt.note": ("Fn сама до Windows не доходить — клавіатура обробляє її всередині. Затисніть Fn і клавішу гучності "
                 "чи "
                 "медіа (часто Fn+F1…F12): прийшла медіа-клавіша — Fn засвітиться. Яскравість і підсвітку з Fn "
                 "клавіатура робить сама, Windows їх не бачить. PrtSc і Win читаються напряму (Raw Input).",
                 "Fn never reaches Windows — the keyboard handles it internally. Hold Fn and a volume or media key "
                 "(often Fn+F1…F12): once a media key arrives, Fn lights up. Fn brightness and backlight are handled "
                 "by "
                 "the keyboard itself, Windows can't see them. PrtSc and Win are read directly (Raw Input)."),
}
