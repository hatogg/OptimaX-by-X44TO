"""Переклади OptimaX 6.6: «Чому впав комп?», бібліотека ігор, простий вигляд, «Що нового», перенесення налаштувань,
монітор на телефоні, звіт про помилку (українська, англійська)."""

STRINGS = {
    # ── «Чому впав комп?» ──
    "crash.title": ("Чому впав комп?", "Why did the PC crash?"),
    "crash.sub": ("Сині екрани й раптові перезавантаження за 30 днів — з журналу Windows, простими словами, з порадами.",
                  "Blue screens and sudden restarts in the last 30 days — from the Windows log, in plain words, with "
                  "advice."),
    "crash.check": ("Перевірити", "Check"),
    "crash.memtest": ("Перевірити пам'ять", "Test memory"),
    "crash.memtest_q": ("Відкриється перевірка пам'яті Windows. Вона працює після перезавантаження (10–20 хвилин), "
                        "тож збережіть роботу. Результат OptimaX покаже тут.",
                        "Windows Memory Diagnostic will open. It runs after a restart (10–20 minutes), so save your "
                        "work. OptimaX shows the result here."),
    "crash.dumps": ("Папка дампів", "Dump folder"),
    "crash.head": ("Аварійних перезавантажень за {days} днів: {n} (перевірено {when}).",
                   "Crash restarts in {days} days: {n} (checked {when})."),
    "crash.none": ("За {days} днів комп не падав",
                   "No crashes in the last {days} days"),
    "crash.t.bsod": ("{when} — синій екран {name}", "{when} — blue screen {name}"),
    "crash.t.power": ("{when} — раптове вимкнення без синього екрана",
                      "{when} — sudden shutdown without a blue screen"),
    "crash.t.button": ("{when} — вимкнено кнопкою живлення",
                       "{when} — turned off with the power button"),
    "crash.cat.gpu": ("Відеодрайвер або відеокарта перестали відповідати.",
                      "The graphics driver or card stopped responding."),
    "crash.cat.memory": ("Помилка пам'яті: оперативна пам'ять, розгін (XMP) або драйвер.",
                         "A memory error: RAM, overclocking (XMP) or a driver."),
    "crash.cat.driver": ("Помилка драйвера (іноді через нестабільну пам'ять).",
                         "A driver error (sometimes caused by unstable memory)."),
    "crash.cat.hardware": ("Апаратна помилка: процесор, живлення, перегрів або розгін.",
                           "A hardware error: CPU, power, overheating or overclocking."),
    "crash.cat.cpu": ("Процесор перестав відповідати — найчастіше розгін або андервольт.",
                      "The CPU stopped responding — usually an overclock or undervolt."),
    "crash.cat.disk": ("Не вдалося прочитати дані з диска.",
                       "Data could not be read from the drive."),
    "crash.cat.power": ("Синього екрана не було: комп вимкнувся сам або завис намертво. Найчастіше — блок живлення, "
                        "перегрів або стрибок напруги.",
                        "No blue screen: the PC turned off by itself or froze solid. Most often the power supply, "
                        "overheating or a power surge."),
    "crash.cat.button": ("Комп завис, і його вимкнули кнопкою.",
                         "The PC froze and was turned off with the button."),
    "crash.cat.system": ("Зупинився важливий системний процес.",
                         "A critical system process stopped."),
    "crash.cat.unknown": ("Рідкісний код — допоможе пошук за його назвою.",
                          "A rare code — searching for its name helps."),
    "crash.game": ("У цей час працювала гра {game}.",
                   "{game} was running at that moment."),
    "crash.a.game_mining": ("Поверніть {game} у режим «Оригінал» (кнопка праворуч) — гра могла впасти на майнінговій "
                            "карті.",
                            "Return {game} to Original mode (button on the right) — the game may "
                            "have crashed on the mining card."),
    "crash.a.gpu_driver": ("Перевстановіть відеодрайвер (для майнінгової карти — пропатчений).",
                           "Reinstall the graphics driver (a patched one for a mining card)."),
    "crash.a.gpu_heat": ("Перевірте температуру відеокарти під навантаженням (Бенчмарки → стрес-тест).",
                         "Check GPU temperature under load (Benchmarks → stress test)."),
    "crash.a.gpu_oc": ("Якщо відеокарту розганяли — поверніть заводські частоти.",
                       "If the GPU is overclocked, return it to stock clocks."),
    "crash.a.memtest": ("Перевірте пам'ять (кнопка «Перевірити пам'ять»).",
                        "Test memory (the Test memory button)."),
    "crash.a.xmp": ("Якщо в BIOS увімкнено XMP / розгін пам'яті — спробуйте без нього.",
                    "If XMP / memory overclocking is on in BIOS, try without it."),
    "crash.a.drivers": ("Оновіть драйвери чипсета й відеокарти; згадайте, що встановлювали перед першим збоєм.",
                        "Update chipset and graphics drivers; think about what you installed before the first crash."),
    "crash.a.oc_off": ("Скиньте розгін і андервольт процесора (у BIOS — Load Defaults).",
                       "Reset CPU overclock and undervolt (Load Defaults in BIOS)."),
    "crash.a.heat": ("Перевірте охолодження: пил, термопасту, вентилятори.",
                     "Check cooling: dust, thermal paste, fans."),
    "crash.a.psu": ("Блок живлення: чи вистачає потужності й чи не старий він; без подовжувачів і трійників.",
                    "Power supply: is it powerful enough and not too old; avoid extension strips and splitters."),
    "crash.a.disk_check": ("Перевірте диск: «Інструменти» → «Диски» (SMART).",
                           "Check the drive: Tools → Storage (SMART)."),
    "crash.a.sata": ("Перепідключіть кабель SATA (або переставте M.2).",
                     "Reseat the SATA cable (or the M.2 drive)."),
    "crash.a.hang": ("Якщо екран завмирав перед вимкненням — це зависання: перевірте драйвери й пам'ять.",
                     "If the screen froze before it turned off, it was a hang: check drivers and memory."),
    "crash.a.button": ("Якщо комп часто зависає — запустіть «Чому лагає?» під час гри й перевірте пам'ять.",
                       "If the PC freezes often, run Why lag? while playing and test memory."),
    "crash.a.sfc": ("Перевірте системні файли: «Очищення» → «Відновити системні файли».",
                    "Check system files: Cleanup → Repair system files."),
    "crash.original": ("Повернути «Оригінал»", "Back to Original"),
    "crash.tdr": ("Відеодрайвер {driver} зависав і перезапускався, разів: {n}",
                  "Graphics driver {driver} hung and restarted: {n} times"),
    "crash.tdr_d": ("Востаннє — {when}. Так буває через перегрів, розгін або нестабільний драйвер.",
                    "Last time: {when}. Caused by overheating, overclocking or an unstable driver."),
    "crash.whea": ("Апаратні помилки в журналі (WHEA): {n}",
                   "Hardware errors in the log (WHEA): {n}"),
    "crash.whea_d": ("Востаннє — {when}. Виправлені помилки PCIe чи пам'яті — ознака нестабільного розгону, живлення "
                     "або поганого контакту (райзер, слот).",
                     "Last time: {when}. Corrected PCIe or memory errors point to an unstable overclock, power or a "
                     "bad contact (riser, slot)."),
    "crash.mem.ok": ("Перевірка пам'яті {when}: помилок немає",
                     "Memory test {when}: no errors"),
    "crash.mem.bad": ("Перевірка пам'яті {when}: знайдено помилки",
                      "Memory test {when}: errors found"),
    "crash.mem.unknown": ("Перевірка пам'яті {when}", "Memory test {when}"),
    "crash.dumps_n": ("Дампів синіх екранів: {n} (коди: {codes})",
                      "Blue screen dumps: {n} (codes: {codes})"),
    "crash.banner_t": ("Комп аварійно перезавантажувався",
                       "The PC restarted after a crash"),
    "crash.banner_btn": ("Чому?", "Why?"),

    # ── «Чому зависає?» (freezecatch.py) ──
    "fz.title": ("Чому зависає?", "Why does it freeze?"),
    "fz.sub": ("Ловить фризи на 1–5 секунд, коли зависає все одразу — картинка, відео й звук, — і показує, що в цей момент "
               "робила система: драйвер, диск, відеокарта чи щось поза Windows.",
               "Catches 1–5 second freezes when everything hangs at once — picture, video and sound — and shows what the "
               "system was doing at that moment: a driver, the drive, the graphics card or something outside Windows."),
    "fz.enable": ("Ловити фризи у фоні", "Catch freezes in the background"),
    "fz.enable_d": ("Окремий легкий процес стежить, поки OptimaX відкрита або згорнута в трей (менше 1% процесора). "
                    "Фризи рідкісні — залиште ловець на день-два.",
                    "A separate lightweight process watches while OptimaX is open or in the tray (under 1% CPU). "
                    "Freezes are rare, so leave it on for a day or two."),
    "fz.deep": ("Глибокий запис драйверів (WPR)", "Deep driver recording (WPR)"),
    "fz.deep_d": ("Вбудований у Windows записувач тримає в пам'яті останню хвилину DPC і переривань (до 64 МБ) і "
                  "зберігає її в момент фризу. Файл .etl відкривається у Windows Performance Analyzer — там видно, який "
                  "саме драйвер тримав процесор.",
                  "The recorder built into Windows keeps the last minute of DPCs and interrupts in memory (up to 64 MB) "
                  "and saves it when a freeze happens. The .etl file opens in Windows Performance Analyzer, which shows "
                  "exactly which driver held the CPU."),
    "fz.folder": ("Відкрити папку записів", "Open the recordings folder"),
    "fz.clear": ("Очистити список", "Clear the list"),
    "fz.fail": ("Ловець не запустився: {err}", "The catcher didn't start: {err}"),
    "fz.started": ("Ловець фризів працює. Коли зависне — OptimaX повідомить, що знайшла.",
                   "The freeze catcher is on. When the PC freezes, OptimaX will tell you what it found."),
    "fz.etl": ("Запис WPR", "WPR recording"),
    "fz.state_on": ("Стежу з {since}. Зловлено фризів: {n}.",
                    "Watching since {since}. Freezes caught: {n}."),
    "fz.state_off": ("Ловець вимкнено. Зловлено раніше: {n}.",
                     "The catcher is off. Caught earlier: {n}."),
    "fz.deep_on": ("Глибокий запис працює.", "Deep recording is on."),
    "fz.deep_err": ("Глибокий запис не запустився: {err}",
                    "Deep recording didn't start: {err}"),
    "fz.ftpm_t": ("Увімкнено AMD fTPM", "AMD fTPM is on"),
    "fz.ftpm_d": ("Модуль TPM вбудований у процесор AMD. На Ryzen це відома причина фризів на 1–2 секунди із заїканням "
                  "звуку: AMD виправляла це в прошивках BIOS 2022 року й новіших, але не всі виробники ноутбуків і плат "
                  "переносили виправлення. Дата вашого BIOS: {bios}.",
                  "The TPM is built into the AMD processor. On Ryzen it's a known cause of 1–2 second freezes with "
                  "stuttering sound: AMD fixed it in BIOS firmware from 2022 onwards, but not every laptop and "
                  "motherboard maker shipped the fix. Your BIOS date: {bios}."),
    "fz.sum": ("Найчастіша причина: {cause} — {share}% (фризів: {n})",
               "Most common cause: {cause} — {share}% of {n} freezes"),
    "fz.sum_mixed": ("Причини різні (фризів: {n}): {causes}. Почніть із першої — вона найсерйозніша.",
                     "Mixed causes ({n} freezes): {causes}. Start with the first — it's the most serious."),
    "fz.none_on": ("Фризів поки не було. Користуйтеся ПК як завжди — OptimaX запише кожен.",
                   "No freezes yet. Use the PC as usual — OptimaX will record each one."),
    "fz.none_off": ("Увімкніть ловець і користуйтеся ПК як завжди: коли все зависне на секунду-дві, тут з'явиться, що в "
                    "цей момент відбувалося.",
                    "Turn the catcher on and use the PC as usual: when everything hangs for a second or two, what was "
                    "going on at that moment will show up here."),
    "fz.item": ("{when} — фриз {dur} с", "{when} — {dur} s freeze"),
    "fz.toast": ("Фриз {dur} с — ймовірна причина: {cause}",
                 "{dur} s freeze — likely cause: {cause}"),
    "fz.banner_t": ("OptimaX зловила фриз", "OptimaX caught a freeze"),
    # коротка назва причини (підсумок, сповіщення)
    "fz.short.hardware": ("апаратна помилка (WHEA)", "hardware error (WHEA)"),
    "fz.short.disk": ("накопичувач", "the drive"),
    "fz.short.gpu": ("відеодрайвер", "the graphics driver"),
    "fz.short.dpc": ("драйвер (DPC і переривання)", "a driver (DPCs and interrupts)"),
    "fz.short.net": ("мережевий драйвер", "the network driver"),
    "fz.short.usb": ("USB-пристрій", "a USB device"),
    "fz.short.io": ("перевантажений диск", "an overloaded drive"),
    "fz.short.memory": ("брак пам'яті", "low memory"),
    "fz.short.cpu": ("завантажений процесор", "a fully loaded CPU"),
    "fz.short.ftpm": ("AMD fTPM", "AMD fTPM"),
    "fz.short.firmware": ("поза Windows (BIOS чи залізо)",
                          "outside Windows (BIOS or hardware)"),
    "fz.short.unknown": ("не з'ясовано", "not determined"),
    # пояснення причини
    "fz.cat.hardware": ("Поруч із фризом Windows записала апаратну помилку WHEA — процесор, пам'ять або шина PCIe. Це "
                        "залізо або нестабільний розгін.",
                        "Windows logged a WHEA hardware error next to the freeze — the CPU, memory or PCIe bus. That's "
                        "hardware or an unstable overclock."),
    "fz.cat.disk": ("Поруч із фризом накопичувач перестав відповідати, і контролер його скидав. Поки диск «думає», чекає "
                    "вся система.",
                    "Next to the freeze the drive stopped responding and the controller reset it. While the drive "
                    "\"thinks\", the whole system waits."),
    "fz.cat.gpu": ("Поруч із фризом відеодрайвер завис і перезапустився.",
                   "Next to the freeze the graphics driver hung and restarted."),
    "fz.cat.dpc": ("Під час фризу одне ядро було зайняте обробкою DPC і переривань — так виглядає драйвер, що надовго "
                   "забирає процесор (часто Wi-Fi, звук, тачпад чи ACPI на ноутбуках).",
                   "During the freeze one core was busy handling DPCs and interrupts — that's what a driver hogging the "
                   "CPU looks like (often Wi-Fi, audio, the touchpad or ACPI on laptops)."),
    "fz.cat.net": ("Під час фризу ядро було зайняте DPC і перериваннями, а мережевий драйвер записав помилку — "
                   "найімовірніше, винен він.",
                   "During the freeze a core was busy with DPCs and interrupts, and the network driver logged an error "
                   "— it's most likely to blame."),
    "fz.cat.usb": ("Під час фризу ядро було зайняте DPC і перериваннями, а поруч — помилка USB: пристрій, що "
                   "відвалюється, або його драйвер.",
                   "During the freeze a core was busy with DPCs and interrupts, with a USB error next to it: a device "
                   "that keeps dropping out, or its driver."),
    "fz.cat.io": ("Під час фризу диск був зайнятий на 100% з довгою чергою запитів — система чекала на нього.",
                  "During the freeze the drive was 100% busy with a long request queue — the system was waiting for "
                  "it."),
    "fz.cat.memory": ("Під час фризу бракувало оперативної пам'яті, і Windows активно читала з файлу підкачки.",
                      "During the freeze RAM ran short and Windows was busy reading from the page file."),
    "fz.cat.cpu": ("Під час фризу процесор був завантажений повністю.",
                   "During the freeze the CPU was fully loaded."),
    "fz.cat.ftpm": ("Під час фризу Windows нічого не робила: ні драйвери, ні диск, ні процесор не були зайняті, і журнал "
                    "порожній. Так виглядає зупинка на рівні прошивки, а на цьому ПК увімкнено AMD fTPM — найімовірніший "
                    "винуватець.",
                    "During the freeze Windows was doing nothing: no drivers, drive or CPU were busy, and the log is "
                    "empty. That's what a firmware-level stall looks like, and this PC has AMD fTPM on — the most "
                    "likely culprit."),
    "fz.cat.firmware": ("Під час фризу Windows нічого не робила: ні драйвери, ні диск, ні процесор не були зайняті. "
                        "Систему зупинило щось поза Windows — прошивка (BIOS, SMM) або залізо.",
                        "During the freeze Windows was doing nothing: no drivers, drive or CPU were busy. Something "
                        "outside Windows stopped the system — firmware (BIOS, SMM) or hardware."),
    "fz.cat.unknown": ("Даних про цей момент замало, щоб назвати причину. Кілька наступних фризів зроблять картину ясною.",
                       "There's too little data about this moment to name a cause. The next few freezes will make it "
                       "clear."),
    # рід причини (підсумок)
    "fz.kind.hw": ("Найімовірніше — залізо.", "Most likely hardware."),
    "fz.kind.driver": ("Найімовірніше — драйвер: програмна причина, що лікується оновленням чи заміною драйвера.",
                       "Most likely a driver: a software cause fixed by updating or replacing the driver."),
    "fz.kind.soft": ("Найімовірніше — програмна причина: навантаження, а не несправність.",
                     "Most likely a software cause: load, not a fault."),
    "fz.kind.firmware": ("Найімовірніше — прошивка (BIOS) або залізо, а не Windows.",
                         "Most likely firmware (BIOS) or hardware, not Windows."),
    "fz.kind.unknown": ("Причину поки не з'ясовано.", "The cause isn't clear yet."),
    # докази
    "fz.e.event": ("Подія {src} {id}: {msg}", "Event {src} {id}: {msg}"),
    "fz.e.dpc": ("DPC і переривання: {pct}% часу ядра {core}",
                 "DPCs and interrupts: {pct}% of core {core}'s time"),
    "fz.e.quiet": ("DPC і переривання — {pct}%, процесор — {cpu}%: Windows не була зайнята",
                   "DPCs and interrupts {pct}%, CPU {cpu}%: Windows wasn't busy"),
    "fz.e.disk": ("Диск зайнятий на {busy}%, у черзі {q} запитів",
                  "Drive {busy}% busy, {q} requests queued"),
    "fz.e.mem": ("Вільно {mb} МБ пам'яті, читань із підкачки {pages}/с",
                 "{mb} MB of memory free, {pages} page-file reads/s"),
    "fz.e.cpu": ("Процесор {pct}%, найбільше — {proc}",
                 "CPU {pct}%, mostly {proc}"),
    "fz.e.ftpm": ("Увімкнено AMD fTPM", "AMD fTPM is on"),
    "fz.e.nodata": ("Лічильники Windows не встигли зібратися",
                    "Windows counters weren't collected in time"),
    "fz.e.app": ("На екрані: {app}", "On screen: {app}"),
    "fz.e.etl": ("Збережено запис WPR — кнопка праворуч",
                 "A WPR recording was saved — button on the right"),
    # поради
    "fz.a.whea": ("Подивіться «Чому впав комп?» (апаратні помилки WHEA) і перевірте пам'ять та процесор в «Інструментах».",
                  "See Why did the PC crash? (WHEA hardware errors) and test the memory and CPU under Tools."),
    "fz.a.oc_off": ("Поверніть заводські частоти: вимкніть розгін процесора, пам'яті (XMP / EXPO) й відеокарти та "
                    "андервольт — і перевірте, чи зникнуть фризи.",
                    "Go back to stock clocks: turn off CPU, memory (XMP / EXPO) and GPU overclocks and undervolts, "
                    "then see whether the freezes stop."),
    "fz.a.heat": ("Перевірте температури під навантаженням («Інструменти» → «Датчики»).",
                  "Check temperatures under load (Tools → Sensors)."),
    "fz.a.disk_fw": ("Оновіть прошивку SSD (утиліта виробника диска) і драйвер чипсета чи накопичувача з сайту "
                     "виробника ноутбука або плати.",
                     "Update the SSD firmware (the drive maker's tool) and the chipset or storage driver from the laptop "
                     "or motherboard maker's site."),
    "fz.a.disk_smart": ("Перевірте здоров'я диска: «Інструменти» → «Диски» (SMART).",
                        "Check the drive's health: Tools → Storage (SMART)."),
    "fz.a.disk_aspm": ("Спробуйте оптимізацію «Вимкнути енергозбереження PCIe» — NVMe перестане засинати (її можна "
                       "відкотити).",
                       "Try the Turn off PCIe power saving optimization — the NVMe drive will stop dozing off (it can be "
                       "rolled back)."),
    "fz.a.gpu_driver": ("Перевстановіть відеодрайвер начисто (DDU у безпечному режимі) й поверніть заводські частоти "
                        "карти.",
                        "Reinstall the graphics driver cleanly (DDU in Safe Mode) and return the card to stock clocks."),
    "fz.a.gpu_hybrid": ("На ноутбуці з двома відеокартами фриз буває під час перемикання між ними: у панелі NVIDIA чи AMD "
                        "закріпіть ігри за дискретною картою або ввімкніть режим лише дискретної (MUX), якщо він є.",
                        "On a laptop with two GPUs a freeze can happen while switching between them: pin games to the "
                        "discrete card in the NVIDIA or AMD panel, or turn on discrete-only (MUX) mode if it has one."),
    "fz.a.deep": ("Увімкніть «Глибокий запис драйверів» вище — наступний фриз покаже, який саме драйвер винен.",
                  "Turn on Deep driver recording above — the next freeze will show exactly which driver is to blame."),
    "fz.a.drivers": ("Оновіть драйвери чипсета, Wi-Fi, звуку й тачпада з сайту виробника ноутбука чи плати (не через "
                     "Windows Update).",
                     "Update the chipset, Wi-Fi, audio and touchpad drivers from the laptop or motherboard maker's site "
                     "(not through Windows Update)."),
    "fz.a.latencymon": ("Для перевірки в реальному часі — LatencyMon (resplendence.com): він показує драйвер із "
                        "найдовшими DPC.",
                        "For a live check, use LatencyMon (resplendence.com): it shows the driver with the longest "
                        "DPCs."),
    "fz.a.net_driver": ("Оновіть драйвер мережевої карти чи Wi-Fi з сайту виробника. Для перевірки на день вимкніть "
                        "адаптер Wi-Fi у диспетчері пристроїв і підключіться кабелем.",
                        "Update the network or Wi-Fi driver from the maker's site. To test, disable the Wi-Fi adapter in "
                        "Device Manager for a day and use a cable."),
    "fz.a.usb_suspend": ("Спробуйте оптимізацію «Вимкнути призупинення USB».",
                         "Try the Turn off USB suspend optimization."),
    "fz.a.usb_port": ("Від'єднуйте USB-пристрої по одному (хаби, донгли, гарнітури) або підключіть їх в інші порти.",
                      "Unplug USB devices one at a time (hubs, dongles, headsets) or move them to other ports."),
    "fz.a.io_proc": ("Подивіться, хто навантажує диск у такі моменти: Диспетчер задач → «Диск» або «Чому лагає?» вище.",
                     "See what loads the drive at those moments: Task Manager → Disk, or Why is it lagging? above."),
    "fz.a.ram": ("Закрийте зайве або збільште файл підкачки; якщо таке часто — бракує оперативної пам'яті.",
                 "Close what you don't need or enlarge the page file; if it happens often, the PC needs more RAM."),
    "fz.a.cpu_proc": ("Подивіться на процес, що забирав процесор, і чи не працювали в цей час антивірус або оновлення.",
                      "Look at the process that took the CPU, and whether the antivirus or updates were running then."),
    "fz.a.bios": ("Оновіть BIOS / UEFI з сайту виробника ноутбука чи плати — фризи на рівні прошивки лікуються саме так.",
                  "Update the BIOS / UEFI from the laptop or motherboard maker's site — that's how firmware-level "
                  "freezes get fixed."),
    "fz.a.ftpm_test": ("Перевірка fTPM: якщо диск не зашифровано BitLocker чи «Шифруванням пристрою» (або ключ "
                       "відновлення записано), вимкніть fTPM у BIOS на день-два. Фризи зникли — винен він. Windows Hello "
                       "може попросити налаштувати PIN заново; потім увімкніть fTPM назад або поставте BIOS із "
                       "виправленням.",
                       "To test fTPM: if the drive isn't encrypted with BitLocker or Device Encryption (or you have the "
                       "recovery key written down), turn fTPM off in the BIOS for a day or two. If the freezes stop, it's "
                       "the culprit. Windows Hello may ask you to set up the PIN again; afterwards turn fTPM back on or "
                       "install a BIOS with the fix."),
    "fz.a.chipset": ("Встановіть драйвер чипсета з сайту AMD чи Intel або виробника ноутбука.",
                     "Install the chipset driver from AMD's or Intel's site, or the laptop maker's."),
    "fz.a.keep": ("Залиште ловець увімкненим ще на день-два — кілька фризів покажуть закономірність.",
                  "Leave the catcher on for another day or two — a few freezes will reveal the pattern."),

    # ── бібліотека ──
    "nav.library": ("Бібліотека", "Library"),
    "lib.sub": ("Ваші ігри з усіх магазинів: запуск, час гри й FPS.",
                "Your games from every store: launch, play time and FPS."),
    "lib.refresh": ("Оновити список", "Refresh"),
    "lib.empty": ("Ігор ще не знайдено. Натисніть «Оновити список» або додайте exe в «Іграх» → «Мої ігри».",
                  "No games found yet. Press Refresh or add an exe under Games → My games."),
    "lib.play": ("▶  Грати", "▶  Play"),
    "lib.folder": ("Папка гри", "Game folder"),
    "lib.mining": ("Режим на майнінговій карті", "Mining card mode"),
    "lib.fps_title": ("FPS за останні заміри", "FPS over recent measurements"),
    "lib.opt.boost": ("Режим гри під час запуску", "Game mode on launch"),
    "lib.opt.boost.d": ("Гра з «Бібліотеки» запускається з увімкненим режимом гри; він вимкнеться сам, коли гра "
                        "закриється.",
                        "Games launched from the Library start with game mode on; it turns "
                        "off when the game closes."),
    "lib.opt.fps": ("Записувати FPS під час гри", "Record FPS while playing"),
    "lib.opt.fps.d": ("Через PresentMon: 60 секунд через 2 хвилини гри й далі раз на 15 хвилин, поки гра на "
                      "передньому плані. Так видно, чи не впав FPS після оновлень.",
                      "Via PresentMon: 60 seconds after 2 minutes of play, then every 15 minutes while the game is in "
                      "front. Shows whether FPS dropped after updates."),
    "lib.never": ("Ще не грали з OptimaX", "Not played with OptimaX yet"),
    "lib.sessions": ("сесій: {n}", "sessions: {n}"),
    "lib.anticheat": ("античит {name}", "anti-cheat {name}"),
    "lib.fps_last": ("Останній замір ({when}): {avg} FPS, 1% low {low}, фризів {st} / хв. Замірів: {n}.",
                     "Last measurement ({when}): {avg} FPS, 1% low {low}, {st} stutters / min. Measurements: {n}."),
    "lib.fps_none": ("Замірів ще немає — FPS запишеться під час гри.",
                     "No measurements yet — FPS is recorded while you play."),
    "lib.fps_need_pm": ("Для запису FPS потрібен PresentMon — завантажте його кнопкою нижче.",
                        "Recording FPS needs PresentMon — download it with the button below."),
    "lib.mode": ("На майнінговій карті: режим «{mode}»",
                 "On the mining card: “{mode}” mode"),
    "lib.min": ("{n} хв", "{n} min"),
    "lib.hours": ("{n} год", "{n} h"),
    "lib.started": ("{game}: запуск…", "{game}: starting…"),
    "lib.start_fail": ("{game}: не вдалося запустити", "{game}: could not start"),

    # ── простий вигляд ──
    "home.s.title": ("Ваш ПК", "Your PC"),
    "home.s.state": ("Оптимізовано на {n}%. Ще можна покращити: {left}.",
                     "{n}% optimized. Still to improve: {left}."),
    "home.s.optimize": ("Оптимізувати", "Optimize"),
    "home.s.lag": ("Чому лагає?", "Why lag?"),
    "home.s.full": ("Усі можливості", "All features"),
    "home.s.simple": ("Простий вигляд", "Simple view"),
    "home.s.problems": ("Що варто виправити", "Worth fixing"),
    "home.s.no_problems": ("Проблем не знайдено ✓", "No problems found ✓"),
    "set.more": ("Вигляд і допомога", "View and help"),
    "legal.t": ("Відмова від відповідальності", "Disclaimer"),
    "legal.d": ("OptimaX змінює налаштування Windows і постачається «як є», без гарантій. Застосовувати зміни чи ні, "
                "вирішуєте ви, тож у межах, дозволених законом, автор не відповідає за наслідки: збої, втрату даних "
                "чи несправність обладнання. Перед змінами збережіть копію важливих файлів.",
                "OptimaX changes Windows settings and is provided “as is”, without warranty. Whether to apply changes "
                "is your decision, so to the extent permitted by law the author is not liable for the consequences: "
                "crashes, data loss or hardware failure. Back up important files before making changes."),
    "legal.ua": ("OptimaX не порушує законодавства України: це безкоштовна програма з відкритим кодом, вона не зламує "
                 "ліцензій і захисту інших програм та нічого не надсилає автору без вашої згоди.",
                 "OptimaX does not violate the laws of Ukraine: it is free, open-source software that doesn't crack "
                 "licenses or the protection of other programs and sends nothing to the author without your consent."),
    "legal.ok": ("Зрозуміло", "Got it"),
    "set.license": ("© X44TO. OptimaX — вільна програма за ліцензією GNU AGPL-3.0-or-later і поставляється без "
                    "жодних гарантій. Сирці, повний текст ліцензії й ліцензії сторонніх компонентів (OpenMouse, "
                    "libratbag, PawnIO, Qt) — у репозиторії.",
                    "© X44TO. OptimaX is free software under the GNU AGPL-3.0-or-later and comes with no warranty. "
                    "The source, the full license and third-party licenses (OpenMouse, libratbag, PawnIO, Qt) are "
                    "in the repository."),
    "set.source": ("Сирці й ліцензії", "Source and licenses"),
    "set.telegram": ("Telegram-канал", "Telegram channel"),
    "set.more_d": ("Простий вигляд, що нового у версії, звіт про проблему.",
                   "Simple view, what's new, report a problem."),
    "set.simple": ("Простий вигляд", "Simple view"),
    "set.simple_d": ("У меню лише головне, а на головній — оцінка ПК, одна кнопка «Оптимізувати» й проблеми з "
                     "кнопкою «Виправити».",
                     "Only the essentials in the menu; the home page shows a PC score, one Optimize button and "
                     "problems with Fix."),
    "set.whats_new": ("Що нового", "What's new"),
    "set.report": ("Повідомити про проблему", "Report a problem"),

    # ── «Що нового» ──
    "wn.title": ("Що нового в OptimaX {v}", "What's new in OptimaX {v}"),
    "wn.69.honest": ("Чесніші режими: в «Ігровому» більше немає змін, що не прискорюють (очищення історії й пам'яті, "
                     "мережеві твіки для TCP, фіксована підкачка, прискорення миші). А «доведено» тепер означає, що "
                     "зміну заміряли окремо, а не що вона просто була в пакеті з приростом.",
                     "More honest modes: Gaming no longer includes changes that don't speed anything up (history and "
                     "RAM cleanup, TCP network tweaks, a fixed page file, mouse acceleration). And “proven” now means "
                     "the change was measured on its own, not just that it was in a batch that gained FPS."),
    "wn.69.removed": ("Прибрано 7 змін, які не діють або шкодять: вимкнення Defender (Windows його ігнорує), примусовий "
                      "HPET, застарілі параметри пам'яті й мережі, дубль пріоритету процесора. Якщо щось із цього "
                      "застосовано, воно позначене в «Резервних копіях», і його можна відкотити.",
                      "Removed 7 changes that don't work or do harm: turning off Defender (Windows ignores it), forced "
                      "HPET, obsolete memory and network settings, a duplicate CPU priority tweak. If any of them is "
                      "applied, it's marked in Backups and can be rolled back."),
    "wn.69.rollback": ("Надійніший відкат: кожне налаштування тепер змінює лише одна оптимізація, тож відкат однієї "
                       "більше не скасовує іншу, а пошук винної зміни не плутається. Оптимізації DirectX (вікна, VRR, "
                       "Auto HDR) повертають лише свій параметр.",
                       "More reliable rollback: each setting is now changed by one optimization only, so rolling one "
                       "back no longer cancels another, and the culprit search no longer gets confused. The DirectX "
                       "optimizations (windowed, VRR, Auto HDR) restore only their own part."),
    "wn.612.freeze": ("Нове: «Чому зависає?» на сторінці «Діагностика». Ловець фризів у фоні помічає моменти, коли на "
                      "секунду-п'ять зависає все одразу — картинка й звук, — і показує, що в цей момент робила система: "
                      "драйвер, диск, відеокарта, AMD fTPM чи щось поза Windows.",
                      "New: Why does it freeze? on the Diagnostics page. The background freeze catcher notices when "
                      "everything hangs for one to five seconds — picture and sound — and shows what the system was "
                      "doing: a driver, the drive, the graphics card, AMD fTPM or something outside Windows."),
    "wn.612.deep": ("Щоб знайти конкретний драйвер — «Глибокий запис драйверів»: вбудований у Windows WPR зберігає DPC і "
                    "переривання саме в момент фризу. Дякуємо Dr34mChas3r за ідею!",
                    "To pin down the exact driver, use Deep driver recording: WPR, built into Windows, saves DPCs and "
                    "interrupts right at the moment of the freeze. Thanks to Dr34mChas3r for the idea!"),
    "wn.611.menu": ("Менше пунктів у меню: «Залізо» тепер розділ Hardware Center «Перевірка збірки», а перемикачі "
                    "сторінки «Вигляд» — в експертному меню, у групі «Вигляд».",
                    "Fewer menu items: Hardware is now Hardware Center's Build check section, and the Appearance "
                    "switches are in the Expert menu under Appearance."),
    "wn.611.catalog": ("Чесний каталог: оптимізації поділено на «Швидкість» — те, що видно в замірах FPS, — і "
                       "«Зручність і приватність», від якої FPS не росте.",
                       "An honest catalog: optimizations are split into Speed — what shows up in FPS measurements — "
                       "and Comfort and privacy, which doesn't raise FPS."),
    "wn.611.oc": ("Розгін відеокарти — чотири безпечні кроки з MSI Afterburner і стрес-тест OptimaX для перевірки "
                  "кожного кроку, без сторонніх AI-чатів.",
                  "GPU overclocking: four safe steps with MSI Afterburner and the OptimaX stress test to check each "
                  "step, with no third-party AI chats."),
    "wn.611.support": ("OptimaX безкоштовна й без реклами. Якщо вона вам допомогла, підтримати розробку можна через "
                       "банку — посилання «Підтримати» на сайті програми.",
                       "OptimaX is free and ad-free. If it helped you, you can support development through the jar — "
                       "the Support link on the program's website."),
    "wn.6101.menu": ("Меню простіше: «Мережа» й «Блок реклами» тепер в «Інструментах», «Ноутбук» видно лише на ноутбуці, "
                     "а в «Діагностиці» першим іде «Чому лагає?» — «Чому впав комп?» і монітор на телефоні нижче.",
                     "A simpler menu: Network and Ad blocker are now under Tools, Laptop shows on laptops only, and "
                     "Diagnostics opens with Why is it lagging? — Why did the PC crash? and the phone monitor are below."),
    "wn.6101.setup": ("Інсталятор: галочка «Запустити OptimaX» наприкінці встановлення більше не дає помилку 740 — "
                      "Windows просто спитає дозвіл, і програма відкриється.",
                      "Installer: the “Launch OptimaX” box at the end of setup no longer fails with error 740 — Windows "
                      "simply asks for permission and the program opens."),
    "wn.610.temp": ("Температура процесора в Hardware Center тепер справжня: OptimaX бере її з Core Temp, HWiNFO, AIDA64 "
                    "чи LibreHardwareMonitor, якщо котрась запущена. Теплова зона ACPI, яка на багатьох платах завжди "
                    "показує 27,8 °C, більше не видається за процесор.",
                    "The CPU temperature in Hardware Center is now real: OptimaX reads it from Core Temp, HWiNFO, AIDA64 "
                    "or LibreHardwareMonitor if one is running. The ACPI thermal zone that reads 27.8 °C on many boards "
                    "no longer poses as the CPU."),
    "wn.610.gpu": ("Датчики відеокарти — тієї, що тестується чи малює гру. З двома картами NVIDIA (GT 710 + P106) "
                   "температура й частоти раніше бралися з першої на шині.",
                   "GPU sensors now belong to the card being tested or rendering the game. With two NVIDIA cards "
                   "(GT 710 + P106) temperature and clocks used to come from the first one on the bus."),
    "wn.610.info": ("Точніші відомості про залізо: швидкість кожного модуля пам'яті на старих платах більше не вдвічі "
                    "менша (DDR3-1333 замість 667), виробник замість коду на кшталт «80CE», правильний тип модуля, "
                    "відеопам'ять вбудованої графіки в МБ.",
                    "More accurate hardware info: per-module memory speed on older boards is no longer halved "
                    "(DDR3-1333 instead of 667), the maker instead of a code like “80CE”, the right module type, and "
                    "integrated graphics memory in MB."),
    "wn.69.fast": ("Швидше: вікно з'являється, не чекаючи всіх сторінок, а вибрані вбудовані додатки видаляються одним "
                   "запуском PowerShell замість окремого для кожного.",
                   "Faster: the window appears without waiting for every page, and the selected built-in apps are "
                   "removed in one PowerShell run instead of one per app."),
    "wn.681.nvpair": ("Монітор на іншій відеокарті NVIDIA (наприклад, GT 710) поруч з P106: OptimaX тепер прямо каже, що "
                      "для ігор це не працює, і що зробити — замість поради перевстановити драйвер.",
                      "Monitor on another NVIDIA card (say, a GT 710) next to a P106: OptimaX now says plainly that this "
                      "doesn't work for games and what to do, instead of telling you to reinstall the driver."),
    "wn.681.check": ("Перевірка «на якій карті малює гра» з двома картами NVIDIA більше не каже «малює P106», коли малює "
                     "карта з монітором.",
                     "With two NVIDIA cards, the “which card renders the game” check no longer says “the P106” when the "
                     "card with the monitor renders."),
    "wn.68.hwc": ("Hardware Center у групі «Пристрій»: тести процесора, пам'яті, відеопам'яті, дисків (SMART і NVMe), "
                  "батареї, екрана й периферії, стрес-тести з аварійною зупинкою за температурою і звіти HTML, JSON "
                  "та PDF.",
                  "Hardware Center in the Device group: CPU, RAM, VRAM, disk (SMART and NVMe), battery, screen and "
                  "peripheral tests, stress tests with an emergency stop on temperature, and HTML, JSON and PDF "
                  "reports."),
    "wn.68.overlay": ("FPS-оверлей в іграх: FPS, 1% low, час кадру й датчики поверх гри, без втручання в її процес. "
                      "Увімкнути — у Hardware Center, показати чи сховати — Ctrl+Shift+F10.",
                      "An in-game FPS overlay: FPS, 1% lows, frametime and sensors on top of the game without touching "
                      "its process. Turn it on in Hardware Center; Ctrl+Shift+F10 shows or hides it."),
    "wn.68.gpu": ("Ноутбук із двома відеокартами: у GPU-тесті можна вибрати дискретну, а OptimaX перевіряє, яка карта "
                  "справді малювала.",
                  "Laptops with two GPUs: the GPU test lets you pick the discrete card, and OptimaX checks which card "
                  "really rendered."),
    "wn.68.buy": ("Перевірка ПК перед покупкою: 14 кроків і порівняння з тим, що обіцяє продавець.",
                  "Pre-purchase PC check: 14 steps and a comparison with what the seller promises."),
    "wn.68.diag": ("Хто заважав грі у фоні, що обмежує продуктивність, аналіз дампів синіх екранів і SFC / DISM — "
                   "за вашим підтвердженням.",
                   "What got in the game's way in the background, what limits performance, blue screen dump "
                   "analysis, and SFC / DISM after you confirm."),
    "wn.67.safe": ("Безпечніше: журнал відкату, PresentMon і оновлення тепер лежать у захищеній папці, куди інші "
                   "програми не можуть нічого підкинути.",
                   "Safer: the rollback journal, PresentMon and updates now live in a protected folder where other "
                   "programs can't plant anything."),
    "wn.67.portable": ("Автозапуск, розклад і DNS-фільтр — лише у встановленій версії: файл портативної могла б "
                       "підмінити будь-яка програма.",
                       "Autostart, the schedule and the DNS filter are for the installed version only: any program "
                       "could replace the portable one's file."),
    "wn.67.fast": ("Швидший повторний запуск: аналіз заліза не повторюється до перезавантаження ПК.",
                   "Faster restarts: hardware detection isn't repeated until the PC reboots."),
    "wn.66.crash": ("«Чому впав комп?» — у «Діагностиці»: сині екрани й раптові вимкнення простими словами, яка гра "
                    "тоді працювала, і перевірка пам'яті.",
                    "Why did the PC crash? — under Diagnostics: blue screens and sudden shutdowns in plain words, "
                    "which game was running, and a memory test."),
    "wn.66.library": ("Бібліотека ігор: усі ігри з обкладинками, запуск одним натисканням, час гри й історія FPS.",
                      "Game library: all your games with covers, one-click launch, play time and FPS history."),
    "wn.66.simple": ("Простий вигляд: оцінка ПК, одна кнопка «Оптимізувати» й список того, що виправити.",
                     "Simple view: a PC score, one Optimize button and a list of what to fix."),
    "wn.66.phone": ("Монітор на телефоні: скануйте QR-код і бачте температури, завантаження й FPS під час гри.",
                    "Phone monitor: scan the QR code to see temperatures, load and FPS while you play."),
    "wn.66.transfer": ("Перенесення налаштувань: збережіть свій набір у файл і застосуйте на іншому ПК.",
                       "Settings transfer: save your setup to a file and apply it on another PC."),
    "wn.66.bug": ("Збій OptimaX більше не закриває програму, а звіт про нього відправляється одним натисканням.",
                  "An OptimaX error no longer closes the app, and a report takes one click."),
    "wn.65.renderer": ("Ігри на майнінговій карті: режим для кожної гри (напряму, DXVK, Mesa, оригінал).",
                       "Games on a mining card: a mode for each game (native, DXVK, Mesa, original)."),
    "wn.65.check": ("Кнопка «Перевірити» показує, яка карта насправді малює гру.",
                    "The Check button shows which card really renders the game."),
    "wn.65.diag": ("«Чому лагає?» бачить фризи, PCIe і відеопам'ять.",
                   "Why lag? sees stutters, PCIe and VRAM."),
    "wn.65.booster": ("Профілі режиму гри: «Мінімальна затримка» і «Стабільний frametime».",
                      "Game mode profiles: Lowest latency and Stable frametime."),

    # ── перенесення налаштувань ──
    "tr.title": ("Перенесення налаштувань", "Settings transfer"),
    "tr.sub": ("Свій набір оптимізацій і налаштувань — у файл, а потім на інший ПК чи після перевстановлення Windows. "
               "Оптимізації відкриються в перегляді змін — застосуєте самі.",
               "Your optimizations and settings to a file, then onto another PC or after reinstalling Windows. "
               "Optimizations open in the change review — you apply them."),
    "tr.export": ("Зберегти у файл", "Save to file"),
    "tr.import": ("Завантажити з файлу", "Load from file"),
    "tr.exported": ("Збережено: оптимізацій {n}, ігор {g}",
                    "Saved: {n} optimizations, {g} games"),
    "tr.bad": ("Це не файл налаштувань OptimaX ({err})",
               "This is not an OptimaX settings file ({err})"),
    "tr.summary": ("Файл з OptimaX {ver}.\n\nОптимізацій до перегляду: {new} (уже застосовано: {done}, не для цього "
                   "ПК: {blocked}, невідомих цій версії: {unknown}).\nІгор: {games} (exe немає на цьому ПК: {missing})."
                   "\n\nНалаштування програми (режим гри, бібліотека, чистильник) застосуються одразу, а оптимізації "
                   "відкриються в перегляді змін.",
                   "File from OptimaX {ver}.\n\nOptimizations to review: {new} (already applied: {done}, not for this "
                   "PC: {blocked}, unknown to this version: {unknown}).\nGames: {games} (exe not on this PC: {missing})."
                   "\n\nApp settings (game mode, library, cleaner) apply right away; optimizations open in the change "
                   "review."),
    "tr.go": ("Продовжити", "Continue"),
    "tr.imported": ("Налаштувань застосовано: {keys}, ігор додано: {games}",
                    "Settings applied: {keys}, games added: {games}"),

    # ── монітор на телефоні ──
    "ph.title": ("Монітор на телефоні", "Phone monitor"),
    "ph.sub": ("Температури, завантаження й FPS — на телефоні в домашній мережі. Без додатків: лише відскануйте "
               "QR-код камерою.",
               "Temperatures, load and FPS on your phone over your home network. No "
               "app: just scan the QR code with the camera."),
    "ph.enable": ("Увімкнути", "Turn on"),
    "ph.new_code": ("Новий код", "New code"),
    "ph.copy": ("Скопіювати посилання", "Copy link"),
    "ph.copied": ("Посилання скопійовано", "Link copied"),
    "ph.new_done": ("Старе посилання більше не працює",
                    "The old link no longer works"),
    "ph.fail": ("Не вдалося запустити монітор: {err}",
                "Could not start the monitor: {err}"),
    "ph.hint": ("Телефон має бути в тій самій мережі Wi-Fi, що й ПК. Сторінка лише показує показники — керувати ПК з "
                "неї не можна. Посилання з секретним кодом не діліться; «Новий код» робить старе недійсним.",
                "The phone must be on the same Wi-Fi as the PC. The page only shows readings — it can't control the "
                "PC. Don't share the link with its secret code; New code invalidates the old one."),
    "ph.public": ("Мережу в Windows позначено як «Загальнодоступна» — телефон не підключиться. Змініть її на "
                  "«Приватна»: Параметри → Мережа та Інтернет → Властивості.",
                  "Windows marks this network as Public — the phone won't connect. Switch it to Private: Settings → "
                  "Network & internet → Properties."),
    "ph.no_lan": ("ПК не підключений до домашньої мережі — телефону нема до чого підключатися.",
                  "The PC isn't on a home network — there's nothing for the phone to connect to."),
    "ph.gpu_t": ("Відеокарта °C", "GPU °C"),
    "ph.gpu_l": ("Завантаження відеокарти", "GPU load"),
    "ph.cpu_l": ("Завантаження процесора", "CPU load"),
    "ph.cpu_t": ("Процесор °C", "CPU °C"),
    "ph.ram": ("Оперативна пам'ять", "RAM"),
    "ph.vram": ("Відеопам'ять", "VRAM"),
    "ph.clock": ("Частота відеокарти", "GPU clock"),
    "ph.power": ("Споживання відеокарти", "GPU power"),
    "ph.no_game": ("Гра не запущена", "No game running"),
    "ph.game": ("Гра:", "Game:"),
    "ph.offline": ("Немає зв'язку з ПК", "No connection to the PC"),
    "ph.boost": ("режим гри", "game mode"),

    # ── звіт про помилку ──
    "bug.crash_t": ("В OptimaX сталася помилка", "OptimaX ran into an error"),
    "bug.crash_d": ("Програма працює далі. Надіслати звіт розробнику? Відкриється сторінка GitHub з готовим текстом "
                    "(без імені користувача й особистих шляхів) — перегляньте його й натисніть «Submit».",
                    "The app keeps running. Send a report to the developer? A GitHub page opens with the text filled "
                    "in (no user name or personal paths) — review it and press Submit."),
    "bug.native_t": ("Минулого разу OptimaX аварійно закрилася",
                     "OptimaX closed unexpectedly last time"),
    "bug.native_d": ("Надіслати звіт розробнику? Відкриється сторінка GitHub з готовим текстом (без імені користувача "
                     "й особистих шляхів) — перегляньте його й натисніть «Submit».",
                     "Send a report to the developer? A GitHub page opens with the text filled in (no user name or "
                     "personal paths) — review it and press Submit."),
    "bug.send": ("Надіслати звіт", "Send report"),
    "bug.preview": ("[перегляд] звіт готовий ({n} символів)",
                    "[preview] report ready ({n} characters)"),
}
