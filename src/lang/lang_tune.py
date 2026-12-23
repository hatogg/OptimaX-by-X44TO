"""Рядки 6.15: тест затримки системи (Hardware Center) і керування відеокартою (кулери, андервольт)."""

STRINGS = {
    # ── тест затримки системи ──
    "hwc.sec.latency": ("Затримки", "Latency"),
    "hwc.t.latency": ("Затримка системи", "System latency"),
    "lat.title": ("Тест затримки системи", "System latency test"),
    "lat.sub": ("Чи встигає Windows вчасно віддати процесор грі, звуку й уводу: найдовші зупинки програми, найдовші DPC "
                "і переривання (ISR) та драйвери, які їх дають.",
                "Whether Windows hands the CPU to games, audio and input in time: the longest program stalls, the "
                "longest DPCs and interrupts (ISRs) and the drivers behind them."),
    "lat.note": ("Користуйтеся ПК як зазвичай: запустіть гру, музику чи відео, Wi-Fi — так видно справжні проблеми. "
                 "Драйвер OptimaX не встановлює і нічого в системі не змінює; під час тесту одне ядро завантажене "
                 "повністю — так міряються зупинки.",
                 "Use the PC as usual: run a game, music or video, Wi-Fi — that's how real problems show up. OptimaX "
                 "installs no driver and changes nothing in the system; one core is fully loaded during the test — "
                 "that's how stalls are measured."),
    "lat.no_admin": ("Без прав адміністратора будуть лише зупинки програми. DPC, переривання й драйвери видно, якщо "
                     "запустити OptimaX від імені адміністратора.",
                     "Without administrator rights only program stalls are measured. DPCs, interrupts and drivers need "
                     "OptimaX running as administrator."),
    "lat.dur": ("Тривалість", "Duration"),
    "lat.us": ("{v} мкс", "{v} µs"),
    "lat.ms": ("{v} мс", "{v} ms"),
    "lat.sec": ("{n} с", "{n} s"),
    "hwc.p.latency": ("{t} / {d} с · зупинки програми: макс. {stall} · DPC/ISR: макс. {exec}",
                      "{t} / {d} s · program stalls: max {stall} · DPC/ISR: max {exec}"),
    "hwc.chart.lat": ("Найдовша зупинка програми за секунду, мкс",
                      "Longest program stall per second, µs"),
    "hwc.chart.dpc": ("Найдовший DPC / ISR за секунду, мкс",
                      "Longest DPC / ISR per second, µs"),
    "lat.sum.pass": ("Затримки в нормі — система підходить для ігор і звуку в реальному часі.",
                     "Latency is fine — the system is suitable for games and real-time audio."),
    "lat.sum.warn": ("Є помітні затримки — можливі мікрофризи, тріск звуку чи запізнення вводу.",
                     "There are noticeable delays — micro-stutter, audio crackles or input lag are possible."),
    "lat.sum.fail": ("Великі затримки — система не встигає: тріск звуку, фризи й запізнення вводу дуже ймовірні.",
                     "High latency — the system can't keep up: audio crackles, stutter and input lag are very likely."),
    "lat.sum.na": ("Затримку виміряти не вдалося.", "Latency could not be measured."),
    "lat.r.stall_max": ("Найдовша зупинка програми", "Longest program stall"),
    "lat.r.stall_n": ("Зупинок від 1 мс / усього", "Stalls of 1 ms+ / total"),
    "lat.r.stall_pct": ("Час, забраний у програми", "Time taken from the program"),
    "lat.r.dpc_max": ("Найдовший DPC", "Longest DPC"),
    "lat.r.isr_max": ("Найдовше переривання (ISR)", "Longest interrupt (ISR)"),
    "lat.r.burst": ("Найдовша безперервна робота DPC/ISR на ядрі",
                    "Longest continuous DPC/ISR run on a core"),
    "lat.r.cpu_pct": ("Час ядра в DPC/ISR (пік за секунду)",
                      "Core time in DPC/ISR (peak per second)"),
    "lat.r.duration": ("Тривалість", "Duration"),
    "lat.r.engine": ("Вимір", "Measured by"),
    "lat.engine.rust": ("Rust (optimax-native) — точніший",
                        "Rust (optimax-native) — more precise"),
    "lat.engine.python": ("Python", "Python"),
    "lat.engine.mixed": ("Rust і Python (частина виміру — на запасному шляху)",
                         "Rust and Python (part of the measurement on the fallback path)"),
    "lat.f.stall": ("Програма стояла до {us}: процесор забирали переривання, драйвери чи інші процеси. Зупинок від "
                    "{lim}: {n}.",
                    "The program stalled for up to {us}: interrupts, drivers or other processes took the CPU. Stalls "
                    "of {lim} or more: {n}."),
    "lat.f.driver": ("{drv} ({kind}): {what} до {us}.",
                     "{drv} ({kind}): {what} up to {us}."),
    "lat.f.no_admin": ("DPC і переривання не виміряно: потрібні права адміністратора.",
                       "DPCs and interrupts weren't measured: administrator rights are needed."),
    "lat.f.etw_busy": ("DPC і переривання не виміряно: журнал подій ядра зайнятий іншою програмою (LatencyMon, WPR, "
                       "xperf). Закрийте її й повторіть.",
                       "DPCs and interrupts weren't measured: the kernel event log is busy with another program "
                       "(LatencyMon, WPR, xperf). Close it and try again."),
    "lat.f.etw_err": ("DPC і переривання не виміряно: помилка журналу подій ядра ({code}).",
                      "DPCs and interrupts weren't measured: kernel event log error ({code})."),
    "lat.f.lost": ("Частину подій ядра втрачено ({n}) — система була дуже завантажена, дані DPC/ISR неповні.",
                   "Some kernel events were lost ({n}) — the system was very busy, DPC/ISR data is incomplete."),
    "lat.f.stall_err": ("Зупинки програми не виміряно: збій процесу тесту ({code}).",
                        "Program stalls weren't measured: the test process failed ({code})."),
    "lat.adv.stall_other": ("Програма стояла вдвічі довше, ніж драйвери безперервно тримали ядро (DPC і переривання "
                            "поспіль), — процесор забирали не драйвери Windows, а BIOS (SMI), гіпервізор чи програми з "
                            "пріоритетом реального часу (звукові студії, захоплення відео). Оновіть BIOS і драйвер "
                            "чипсета, закрийте такі програми.",
                            "The program stalled twice as long as drivers kept a core busy in a row (back-to-back DPCs "
                            "and interrupts) — the CPU was taken not by Windows drivers but by the BIOS (SMI), a "
                            "hypervisor or real-time priority programs (audio workstations, video capture). Update the "
                            "BIOS and chipset driver, close such programs."),
    "lat.kind.net":("мережа", "network"),
    "lat.kind.gpu": ("відеокарта", "graphics"),
    "lat.kind.audio": ("звук", "audio"),
    "lat.kind.storage": ("накопичувач", "storage"),
    "lat.kind.usb": ("USB і пристрої вводу", "USB and input devices"),
    "lat.kind.power": ("живлення / ACPI", "power / ACPI"),
    "lat.kind.security": ("антивірус", "antivirus"),
    "lat.kind.wdf": ("каркас драйверів WDF", "WDF driver framework"),
    "lat.kind.system": ("ядро Windows", "Windows kernel"),
    "lat.kind.other": ("інший драйвер", "other driver"),
    "lat.adv.net": ("Мережа: оновіть драйвер адаптера з сайту виробника, вимкніть енергозбереження адаптера; для Wi-Fi "
                    "— фоновий пошук мереж (розділ «Мережа» в OptimaX).",
                    "Network: update the adapter driver from the vendor's site, turn off the adapter's power saving; "
                    "for Wi-Fi — background network scanning (the Network section in OptimaX)."),
    "lat.adv.gpu": ("Відеокарта: чисте встановлення свіжого драйвера; від'єднайте зайві монітори й вимкніть те, що "
                    "постійно перемикає режим екрана.",
                    "Graphics: clean-install a fresh driver; disconnect extra monitors and anything that keeps switching "
                    "the display mode."),
    "lat.adv.audio": ("Звук: оновіть звуковий драйвер; вимкніть невикористані аудіопристрої (звук HDMI / DisplayPort "
                      "відеокарти) у налаштуваннях звуку.",
                      "Audio: update the audio driver; disable unused audio devices (the graphics card's HDMI / "
                      "DisplayPort audio) in sound settings."),
    "lat.adv.storage": ("Накопичувач: оновіть драйвер контролера й прошивку SSD; стан диска — у розділі «Диски».",
                        "Storage: update the controller driver and the SSD firmware; disk health is in the Storage "
                        "section."),
    "lat.adv.usb": ("USB: від'єднайте зайві пристрої, оновіть драйвер чипсета, вимкніть енергозбереження USB у схемі "
                    "живлення.",
                    "USB: unplug unneeded devices, update the chipset driver, turn off USB power saving in the power "
                    "plan."),
    "lat.adv.power": ("Живлення: схема «Висока продуктивність», свіжі BIOS і драйвер чипсета; ноутбук — від мережі.",
                      "Power: the High performance plan, up-to-date BIOS and chipset driver; laptops — on AC power."),
    "lat.adv.security": ("Антивірус: оновіть його й перенесіть повну перевірку на час, коли ви не граєте.",
                         "Antivirus: update it and move the full scan to a time when you are not playing."),
    "lat.adv.wdf": ("Wdf01000.sys — каркас, на якому працюють інші драйвери (тачпад, USB, мережа, датчики). Вимикайте "
                    "пристрої в Диспетчері пристроїв по одному й повторюйте тест.",
                    "Wdf01000.sys is the framework other drivers run on (touchpad, USB, network, sensors). Disable "
                    "devices in Device Manager one at a time and repeat the test."),
    "lat.adv.system": ("ntoskrnl.exe / hal.dll — ядро Windows (таймери, планувальник); зазвичай це наслідок, а не "
                       "причина — дивіться інші драйвери в списку.",
                       "ntoskrnl.exe / hal.dll is the Windows kernel (timers, scheduler); it is usually a symptom, not "
                       "the cause — look at the other drivers in the list."),
    "lat.adv.other": ("Оновіть цей драйвер або тимчасово вимкніть його пристрій у Диспетчері пристроїв і повторіть тест.",
                      "Update this driver or temporarily disable its device in Device Manager and repeat the test."),
    # ── кулери й андервольт відеокарти ──
    "hwc.sec.gputune": ("Кулери й андервольт · тест", "Fans & undervolt · test"),
    "gt.test_badge": ("Тестовий режим", "Test mode"),
    "gt.test_note": ("Цей розділ працює в тестовому режимі: на справжніх картах NVIDIA й AMD його ще перевіряють. "
                     "Можливі помилки драйвера, а на AMD — і аварійне закриття OptimaX під час звернення до драйвера. "
                     "Заводські значення завжди можна повернути: «Скинути до заводських», відкат у журналі, "
                     "OptimaX-Rescue.cmd; налаштування NVIDIA скидаються й після перезавантаження. Поки розділ вимкнено, "
                     "OptimaX драйвера відеокарти не чіпає.",
                     "This section works in test mode: it is still being checked on real NVIDIA and AMD cards. Driver "
                     "errors are possible, and on AMD OptimaX may even close unexpectedly while talking to the driver. "
                     "The factory values can always be restored: Reset to factory, journal rollback, OptimaX-Rescue.cmd; "
                     "NVIDIA settings also reset after a restart. While the section is off, OptimaX doesn't touch the "
                     "graphics driver."),
    "gt.test_enable": ("Увімкнути розділ (тестовий режим)",
                       "Turn the section on (test mode)"),
    "gt.test_off": ("Розділ вимкнено — увімкніть його вище, щоб побачити, що дозволяє ваша відеокарта.",
                    "The section is off — turn it on above to see what your graphics card allows."),
    "gt.test_ask": ("Кулери й андервольт працюють у тестовому режимі: на справжніх картах їх ще перевіряють, тож "
                    "можливі помилки драйвера, а на AMD — і аварійне закриття OptimaX. Нічого не зміниться, доки ви не "
                    "натиснете «Застосувати», а заводські значення завжди можна повернути. Увімкнути?",
                    "Fans & undervolt work in test mode: they are still being checked on real cards, so driver errors "
                    "are possible, and on AMD OptimaX may even close unexpectedly. Nothing changes until you press "
                    "Apply, and the factory values can always be restored. Turn it on?"),
    "gt.test_on_btn": ("Увімкнути", "Turn on"),
    "gt.log.test_on": ("[GPU] Кулери й андервольт увімкнено (тестовий режим)",
                       "[GPU] Fans & undervolt turned on (test mode)"),
    "gt.log.other_card": ("[GPU] Відеокарта вже інша — профіль під час запуску не застосовано.",
                          "[GPU] The graphics card changed — the profile was not applied at startup."),
    "gt.log.test_off": ("[GPU] Кулери й андервольт вимкнено, заводські значення повернуто",
                        "[GPU] Fans & undervolt turned off, factory values restored"),
    "wn.615.latency": ("Тест затримки системи (Hardware Center → «Затримки»): найдовші зупинки програми на кожному ядрі "
                       "й драйвери, які затримують гру та звук, — з порадою, що з ними робити. Без драйвера.",
                       "A system latency test (Hardware Center → Latency): the longest program stalls on every core and "
                       "the drivers that delay games and audio, with advice on what to do. No driver needed."),
    "wn.615.gpu": ("Кулери й андервольт відеокарти NVIDIA й AMD — у тестовому режимі (вмикається в Hardware Center): "
                   "крива вентиляторів, ліміт потужності, автопідбір андервольту з перевіркою стабільності й "
                   "поверненням заводських значень.",
                   "NVIDIA and AMD graphics fans & undervolt — in test mode (turned on in Hardware Center): a fan "
                   "curve, power limit, undervolt auto-tune with a stability check and restorable factory values."),
    "gt.title": ("Кулери й андервольт відеокарти", "GPU fans & undervolt"),
    "gt.sub": ("Через офіційні бібліотеки драйвера (NVIDIA NVML, AMD ADLX), без драйвера ядра. Нічого не змінюється "
               "без «Застосувати»; заводські значення завжди можна повернути.",
               "Through the driver's official libraries (NVIDIA NVML, AMD ADLX), without a kernel driver. Nothing "
               "changes until you press Apply; the factory values can always be restored."),
    "gt.loading": ("Шукаю відеокарту…", "Looking for the graphics card…"),
    "gt.none": ("Відеокарти, якою можна керувати, не знайдено.",
                "No controllable graphics card found."),
    "gt.admin": ("Щоб змінювати налаштування відеокарти, запустіть OptimaX від імені адміністратора.",
                 "Run OptimaX as administrator to change graphics card settings."),
    "gt.safety": ("Захист: від 85 °C вентилятори на 100 %; після зміни частоти чи напруги OptimaX стежить за збоями — "
                  "якщо програма чи система впаде, під час наступного запуску повернуться заводські значення.",
                  "Safety: fans go to 100 % from 85 °C; after a clock or voltage change OptimaX watches for crashes — if "
                  "the program or the system crashes, the factory values come back on the next start."),
    "gt.part.fan": ("Вентилятори", "Fans"),
    "gt.part.power": ("Ліміт потужності", "Power limit"),
    "gt.part.clock": ("Обмеження частоти", "Clock limit"),
    "gt.part.offset": ("Зсув частоти (андервольт)", "Clock offset (undervolt)"),
    "gt.part.voltage": ("Напруга (андервольт)", "Voltage (undervolt)"),
    "gt.why.unsupported": ("драйвер цієї карти не дозволяє",
                           "this card's driver doesn't allow it"),
    "gt.why.admin": ("потрібні права адміністратора", "administrator rights are needed"),
    "gt.why.old_driver": ("потрібен новіший драйвер", "a newer driver is needed"),
    "gt.why.error": ("помилка драйвера", "driver error"),
    "gt.why.no_fans": ("у карти немає керованих вентиляторів (часто — ноутбук)",
                       "the card has no controllable fans (often a laptop)"),
    "gt.why.locked": ("виробник заблокував зміну",
                      "the manufacturer has locked it"),
    "gt.why.nv_voltage": ("NVIDIA не дає змінювати напругу напряму — андервольт робиться зсувом частоти",
                          "NVIDIA doesn't allow direct voltage changes — undervolting is done with the clock offset"),
    "gt.why.amd_old": ("для старших карт AMD — лише в Adrenalin",
                       "older AMD cards — only in Adrenalin"),
    "gt.why.amd_offset": ("у AMD андервольт — через напругу",
                          "AMD undervolting is done through the voltage"),
    "gt.why.amd_auto": ("увімкнено автоматичне налаштування Adrenalin — спершу скиньте його",
                        "Adrenalin automatic tuning is on — reset it first"),
    "gt.why.no_gpu": ("немає відеокарти NVIDIA чи AMD з драйвером виробника",
                      "no NVIDIA or AMD graphics card with the vendor's driver"),
    "gt.live.temp": ("{v} °C", "{v} °C"),
    "gt.live.fan": ("вентилятор {v} %", "fan {v} %"),
    "gt.live.power": ("{v} W", "{v} W"),
    "gt.live.clock": ("{v} MHz", "{v} MHz"),
    "gt.live.none": ("Показники недоступні.", "Readings unavailable."),
    "gt.fan.title": ("Вентилятори", "Fans"),
    "gt.fan.sub": ("Авто — як вирішить драйвер; крива — швидкість за температурою; фіксовано — стала швидкість.",
                   "Auto — the driver decides; curve — speed by temperature; fixed — a constant speed."),
    "gt.fan.mode": ("Режим", "Mode"),
    "gt.fan.auto": ("Авто", "Auto"),
    "gt.fan.curve": ("Крива", "Curve"),
    "gt.fan.fixed": ("Фіксовано", "Fixed"),
    "gt.fan.preset": ("Крива", "Curve"),
    "gt.preset.quiet": ("Тиха", "Quiet"),
    "gt.preset.balanced": ("Збалансована", "Balanced"),
    "gt.preset.cool": ("Холодна", "Cool"),
    "gt.preset.custom": ("Своя", "Custom"),
    "gt.fan.temp": ("Температура", "Temperature"),
    "gt.fan.speed": ("Швидкість", "Speed"),
    "gt.fan.fixed_l": ("Швидкість", "Speed"),
    "gt.fan.bad_curve": ("Температури мають іти за зростанням і не повторюватися, швидкість — не спадати.",
                         "Temperatures must go up without repeats, and the speed must not go down."),
    "gt.fan.note_nv": ("Крива працює, поки працює OptimaX; закриєте програму чи вона впаде — вентилятори повернуться "
                       "драйверу. Від {t} °C — 100 %, нижче {m} % крива не опускається.",
                       "The curve runs while OptimaX runs; if you close the program or it crashes, the fans go back to "
                       "the driver. From {t} °C — 100 %, the curve never goes below {m} %."),
    "gt.fan.note_native": ("Точки кривої записуються в драйвер AMD і працюють і без OptimaX. Від {t} °C — 100 %, нижче "
                           "{m} % крива не опускається.",
                           "The curve points go into the AMD driver and work without OptimaX too. From {t} °C — 100 %, "
                           "the curve never goes below {m} %."),
    "gt.fan.applied": ("Режим вентиляторів застосовано.", "Fan mode applied."),
    "gt.fan.running": ("Крива OptimaX працює.", "The OptimaX curve is running."),
    "gt.fan.stopped": ("Крива зупинилася ({e}) — вентилятори повернуто драйверу.",
                       "The curve stopped ({e}) — the fans are back with the driver."),
    "gt.fan.driver": ("Вентиляторами керує драйвер.", "The driver controls the fans."),
    "gt.uv.title": ("Потужність і андервольт", "Power & undervolt"),
    "gt.uv.sub": ("Менша напруга на тій самій частоті — менше тепла й шуму, та сама продуктивність. Найпростіше — "
                  "«Підібрати автоматично».",
                  "Lower voltage at the same clock — less heat and noise, the same performance. The easiest way is "
                  "Auto-tune."),
    "gt.power": ("Ліміт потужності", "Power limit"),
    "gt.cap": ("Найвища частота", "Max clock"),
    "gt.offset": ("Зсув частоти", "Clock offset"),
    "gt.maxfreq": ("Найвища частота", "Max clock"),
    "gt.voltage": ("Напруга", "Voltage"),
    "gt.apply": ("Застосувати", "Apply"),
    "gt.verify": ("Перевірити стабільність", "Check stability"),
    "gt.autotune": ("Підібрати автоматично", "Auto-tune"),
    "gt.reset": ("Скинути до заводських", "Reset to factory"),
    "gt.on_start": ("Застосовувати під час запуску OptimaX",
                    "Apply when OptimaX starts"),
    "gt.on_start_need": ("Застосовувати під час запуску можна лише профіль, що пройшов перевірку стабільності.",
                         "Only a profile that passed the stability check can be applied at start."),
    "gt.uv.note": ("NVIDIA скидає ці налаштування після перезавантаження. Відкат у журналі OptimaX і OptimaX-Rescue.cmd "
                   "повертають заводські значення.",
                   "NVIDIA resets these settings after a restart. Rollback in the OptimaX journal and "
                   "OptimaX-Rescue.cmd restore the factory values."),
    "gt.uv.ask": ("Нижча напруга може зробити роботу нестабільною: гра чи драйвер можуть вилетіти. Після застосування "
                  "запустіть «Перевірити стабільність». Застосувати?",
                  "Lower voltage can make things unstable: a game or the driver may crash. After applying, run Check "
                  "stability. Apply?"),
    "gt.ok": ("готово", "done"),
    "gt.fail": ("не вдалося", "failed"),
    "gt.fail_d": ("Не вдалося: {e}", "Failed: {e}"),
    "gt.applied": ("Налаштування відеокарти застосовано.",
                   "Graphics card settings applied."),
    "gt.partial": ("Застосовано частково, не вдалося: {what}.",
                   "Partly applied, failed: {what}."),
    "gt.reset_done": ("Відеокарту повернуто до заводських значень.",
                      "The graphics card is back to factory values."),
    "gt.log.fans": ("[GPU] Вентилятори: {mode} — {st}", "[GPU] Fans: {mode} — {st}"),
    "gt.log.reset": ("[GPU] Заводські значення — {st}", "[GPU] Factory values — {st}"),
    "gt.log.crashed": ("[GPU] Минулого разу після зміни частоти чи напруги був збій — повернуто заводські значення.",
                       "[GPU] Last time there was a crash after a clock or voltage change — factory values restored."),
    "gt.crashed_toast": ("Після зміни налаштувань відеокарти був збій — повернуто заводські значення.",
                         "There was a crash after the graphics card settings changed — factory values restored."),
    "gt.applied_toast": ("Профіль відеокарти застосовано.",
                         "Graphics card profile applied."),
    "gt.journal": ("Відеокарта {gpu}: кулери й андервольт",
                   "Graphics card {gpu}: fans & undervolt"),
    "gt.err.journal": ("журнал відкату недоступний ({e}) — нічого не змінено",
                       "the rollback journal is unavailable ({e}) — nothing was changed"),
    "gt.verify_q": ("Стрес-тест відеокарти {m} хв із поточними налаштуваннями. Не вдасться — повернуться заводські "
                    "значення. Почати?",
                    "A {m}-minute GPU stress test with the current settings. If it fails, the factory values come back. "
                    "Start?"),
    "gt.verify_run": ("Перевірка стабільності: {t} / {d} с",
                      "Stability check: {t} / {d} s"),
    "gt.verify_ok": ("Стабільно. Середня потужність {w} W, найвища температура {t} °C.",
                     "Stable. Average power {w} W, highest temperature {t} °C."),
    "gt.verify_ok_t": ("Налаштування відеокарти стабільні.",
                       "The graphics card settings are stable."),
    "gt.verify_bad": ("Нестабільно — повернуто заводські значення.",
                      "Unstable — factory values restored."),
    "gt.verify_cancel": ("Перевірку зупинено.", "The check was stopped."),
    "gt.tune_q": ("Автопідбір займе приблизно {m} хв: кроки зі стрес-тестом відеокарти, на кожному — перевірка кадру до "
                  "біта. Не користуйтеся ПК для ігор у цей час. За першої помилки OptimaX відступить на безпечне "
                  "значення; якщо щось піде не так — заводські. Почати?",
                  "Auto-tune takes about {m} min: steps with a GPU stress test, each checking the frame bit for bit. "
                  "Don't game on the PC meanwhile. At the first error OptimaX backs off to a safe value; if anything "
                  "goes wrong — factory values. Start?"),
    "gt.tune_run": ("Автопідбір: {phase} {v} · {t} с", "Auto-tune: {phase} {v} · {t} s"),
    "gt.phase.idle": ("очікування", "waiting"),
    "gt.phase.baseline": ("заводський замір", "factory baseline"),
    "gt.phase.step": ("крок", "step"),
    "gt.phase.verify": ("фінальна перевірка", "final check"),
    "gt.phase.done": ("готово", "done"),
    "gt.phase.failed": ("не вдалося", "failed"),
    "gt.phase.cancelled": ("зупинено", "stopped"),
    "gt.tune.unsupported": ("Автопідбір для цієї карти недоступний.",
                            "Auto-tune isn't available for this card."),
    "gt.tune.step": ("[GPU] Автопідбір {v}: {st}", "[GPU] Auto-tune {v}: {st}"),
    "gt.tune.ok": ("стабільно", "stable"),
    "gt.tune.bad": ("помилка", "error"),
    "gt.tune.base_bad": ("Карта нестабільна вже на заводських налаштуваннях — андервольт не підбираємо; перевірте "
                         "охолодження й драйвер.",
                         "The card is unstable even at factory settings — no undervolt; check the cooling and the "
                         "driver."),
    "gt.tune.done": ("[GPU] Автопідбір завершено: {v}", "[GPU] Auto-tune finished: {v}"),
    "gt.tune.verify_bad": ("Фінальна перевірка не пройшла — повернуто заводські значення.",
                           "The final check failed — factory values restored."),
    "gt.tune.apply_bad": ("Драйвер не прийняв значення — повернуто заводські.",
                          "The driver didn't accept the value — factory values restored."),
    "gt.tune.no_margin": ("Запасу для андервольту немає: помилка вже на першому кроці.",
                          "There's no undervolt headroom: an error on the very first step."),
    "gt.tune.end.done": ("Андервольт підібрано й перевірено.",
                         "Undervolt found and verified."),
    "gt.tune.end.failed": ("Андервольт не підібрано — заводські значення.",
                           "No undervolt found — factory values."),
    "gt.tune.end.cancelled": ("Автопідбір зупинено — заводські значення.",
                              "Auto-tune stopped — factory values."),
    "gt.r.value": ("Знайдено", "Found"),
    "gt.r.power": ("Потужність під навантаженням", "Power under load"),
    "gt.r.temp": ("Найвища температура", "Highest temperature"),
    "gt.r.score": ("Бали тесту", "Test score"),
    "lat.drivers": ("Драйвери з найдовшими DPC / ISR",
                    "Drivers with the longest DPCs / ISRs"),
    "lat.drv_row": ("DPC: {dpc} ({dn}) · ISR: {isr} ({inn})",
                    "DPC: {dpc} ({dn}) · ISR: {isr} ({inn})"),
}
