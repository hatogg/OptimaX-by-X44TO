"""Тексти OptimaX 7.5: готовність до античитів, профілі стабільності, профілі драйвера NVIDIA. (uk, en)."""

STRINGS = {
    # ── готовність до античитів (acready.py) ──
    "ac.title": ("Готовність до античитів", "Anti-cheat readiness"),
    "ac.sub": ("Чи пустять FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat і BattlEye гру на цьому ПК. Лише "
               "перевірка: Secure Boot, TPM, IOMMU і віртуалізація вмикаються в BIOS — OptimaX підкаже що й де.",
               "Will FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat and BattlEye let a game run on this PC. "
               "Check only: Secure Boot, TPM, IOMMU and virtualization are turned on in the BIOS — OptimaX tells you "
               "what and where."),
    "ac.check": ("Перевірити", "Check"),
    "ac.log": ("Читаю Secure Boot, TPM, ізоляцію ядра й параметри завантаження…",
               "Reading Secure Boot, TPM, core isolation and boot options…"),
    "ac.never": ("Ще не перевіряли.", "Not checked yet."),
    "ac.summary": ("Готово: {ok}, щось заважає: {bad}, не перевірено чи можливий конфлікт: {unk}. Встановлено в "
                   "системі: {inst}. Перевірено {when}.",
                   "Ready: {ok}, something blocks: {bad}, not checked or possible conflict: {unk}. Installed on this "
                   "PC: {inst}. Checked {when}."),
    "ac.failed": ("Перевірку не вдалося виконати: {err}",
                  "The check could not run: {err}"),
    "ac.not_admin": ("Без прав адміністратора TPM і Secure Boot можуть лишитися «не вдалося перевірити».",
                     "Without admin rights TPM and Secure Boot may stay “could not check”."),
    "ac.checked": ("Вимоги взято з офіційних сторінок розробників (кнопки «Джерело»), звірено {d}. Розробники "
                   "змінюють їх — якщо гра каже інше, вірте грі.",
                   "Requirements come from the developers' official pages (the Source buttons), checked on {d}. "
                   "Developers change them — if the game says otherwise, trust the game."),
    "ac.installed": ("встановлено", "installed"),
    "ac.ours": ("VBS / Memory Integrity вимкнула сама OptimaX (зміна «Вимкнути VBS»). Поверніть її на сторінці "
                "«Резервні копії».",
                "OptimaX itself turned VBS / Memory Integrity off (the Disable VBS change). Roll it back on the "
                "Backups page."),
    "ac.open_sec": ("Відкрити «Безпеку Windows»", "Open Windows Security"),
    "ac.open_backup": ("Резервні копії", "Backups"),
    "ac.src": ("Джерело {n}", "Source {n}"),
    "ac.st.ok": ("готово", "ready"),
    "ac.st.info": ("готово, але може попросити більше",
                   "ready, but may ask for more"),
    "ac.st.warn": ("можливий конфлікт", "possible conflict"),
    "ac.st.bad": ("не пустить", "will block"),
    "ac.st.unknown": ("не вдалося перевірити", "could not check"),
    "ac.f.win11": ("Windows 11", "Windows 11"),
    "ac.f.tpm": ("TPM 2.0", "TPM 2.0"),
    "ac.f.secureboot": ("Secure Boot", "Secure Boot"),
    "ac.f.vbs": ("VBS", "VBS"),
    "ac.f.hvci": ("Memory Integrity (HVCI)", "Memory Integrity (HVCI)"),
    "ac.f.iommu": ("IOMMU (захист DMA)", "IOMMU (DMA protection)"),
    "ac.f.virt": ("віртуалізація (VT-x / SVM)", "virtualization (VT-x / SVM)"),
    "ac.f.testsign": ("тестовий режим підпису драйверів",
                      "driver test-signing mode"),
    "ac.f.debug": ("налагодження ядра", "kernel debugging"),
    "ac.f.kss": ("апаратний захист стека в режимі ядра",
                 "kernel-mode hardware-enforced stack protection"),
    "ac.v.on": ("так", "on"),
    "ac.v.off": ("ні", "off"),
    "ac.v.unknown": ("?", "?"),
    "ac.need.ok": ("{f}: гаразд.", "{f}: fine."),
    "ac.need.on.bad": ("{f} — потрібно, а зараз вимкнено.",
                       "{f} is required but is off now."),
    "ac.need.on.unknown": ("{f} — потрібно, але стан прочитати не вдалося.",
                           "{f} is required, but its state could not be read."),
    "ac.need.off.bad": ("{f} — має бути вимкнено, а зараз увімкнено.",
                        "{f} must be off but is on now."),
    "ac.need.off.unknown": ("{f} — має бути вимкнено, але стан прочитати не вдалося.",
                            "{f} must be off, but its state could not be read."),
    "ac.need.maybe.info": ("{f} — вимкнено; розробник може попросити ввімкнути (не всіх гравців).",
                           "{f} is off; the developer may ask you to turn it on (not every player)."),
    "ac.need.maybe.unknown": ("{f} — може знадобитися, але стан прочитати не вдалося.",
                              "{f} may be needed, but its state could not be read."),
    "ac.need.blocks.warn": ("{f} — увімкнено; з ним драйвер античиту може не завантажитися (помилка 1275).",
                            "{f} is on; the anti-cheat driver may fail to load with it (error 1275)."),
    "ac.need.blocks.unknown": ("{f} — стан прочитати не вдалося.",
                               "{f}: its state could not be read."),
    "ac.fix.win11": ("Що зробити: оновитися до Windows 11 (потрібні TPM 2.0 і Secure Boot).",
                     "What to do: upgrade to Windows 11 (needs TPM 2.0 and Secure Boot)."),
    "ac.fix.tpm": ("Що зробити: у BIOS увімкнути fTPM (AMD) або PTT (Intel) — розділ Security / Trusted Computing.",
                   "What to do: in the BIOS turn on fTPM (AMD) or PTT (Intel) — Security / Trusted Computing."),
    "ac.fix.secureboot": ("Що зробити: у BIOS вимкнути CSM (режим UEFI), увімкнути Secure Boot і за потреби "
                          "встановити стандартні ключі. Диск має бути GPT (MBR → GPT: mbr2gpt).",
                          "What to do: in the BIOS turn CSM off (UEFI mode), turn Secure Boot on and, if asked, "
                          "install the default keys. The disk must be GPT (MBR → GPT: mbr2gpt)."),
    "ac.fix.vbs": ("Що зробити: «Безпека Windows» → «Безпека пристрою» → «Ізоляція ядра» (потрібна віртуалізація "
                   "в BIOS).",
                   "What to do: Windows Security → Device security → Core isolation (needs virtualization in the "
                   "BIOS)."),
    "ac.fix.hvci": ("Що зробити: «Безпека Windows» → «Ізоляція ядра» → «Цілісність пам'яті», потім перезавантажити.",
                    "What to do: Windows Security → Core isolation → Memory integrity, then restart."),
    "ac.fix.iommu": ("Що зробити: у BIOS увімкнути IOMMU (AMD) або VT-d (Intel).",
                     "What to do: in the BIOS turn on IOMMU (AMD) or VT-d (Intel)."),
    "ac.fix.virt": ("Що зробити: у BIOS увімкнути SVM Mode (AMD) або Intel Virtualization Technology.",
                    "What to do: in the BIOS turn on SVM Mode (AMD) or Intel Virtualization Technology."),
    "ac.fix.testsign": ("Що зробити: у командному рядку адміністратора «bcdedit /set testsigning off» і "
                        "перезавантажити. Драйвери без підпису після цього не завантажаться.",
                        "What to do: run “bcdedit /set testsigning off” in an admin command prompt and restart. "
                        "Unsigned drivers will no longer load after that."),
    "ac.fix.debug": ("Що зробити: у командному рядку адміністратора «bcdedit /debug off» і перезавантажити.",
                     "What to do: run “bcdedit /debug off” in an admin command prompt and restart."),
    "ac.fix.kss": ("Що зробити: якщо гра не запускається — «Безпека Windows» → «Ізоляція ядра» → вимкнути "
                   "апаратний захист стека й перезавантажити.",
                   "What to do: if the game will not start — Windows Security → Core isolation → turn off "
                   "hardware-enforced stack protection and restart."),

    # ── профілі стабільності (stability.py) ──
    "hwc.t.stability": ("Профіль стабільності", "Stability profile"),
    "stb.title": ("Профілі стабільності", "Stability profiles"),
    "stb.sub": ("Готовий набір тестів одним запуском: процесор і пам'ять разом, потім відеокарта, потім відеопам'ять. "
               "Перша ж помилка зупиняє профіль і показує, на якій хвилині. Після — нові апаратні помилки WHEA.",
               "A ready set of tests in one run: CPU and RAM together, then the GPU, then video memory. The first "
               "error stops the profile and shows the minute it happened. Afterwards — new WHEA hardware errors."),
    "stb.profile": ("Профіль", "Profile"),
    "stb.p.quick": ("Швидкий · 15 хв", "Quick · 15 min"),
    "stb.p.standard": ("Стандарт · 1 год", "Standard · 1 h"),
    "stb.p.night": ("Нічний · 8 год", "Overnight · 8 h"),
    "stb.note": ("Аварійна зупинка: процесор {c} °C, відеокарта {g} °C. «Стабільно» після «Швидкого» — ще не доказ "
                "для розгону чи андервольту: для них — «Стандарт» або «Нічний».",
                "Emergency stop: CPU {c} °C, GPU {g} °C. “Stable” after Quick is not yet proof for an overclock or "
                "undervolt: use Standard or Overnight for those."),
    "stb.warn_q": ("Профіль «{p}» навантажить процесор, пам'ять і відеокарту на {m} хв. Закрийте ігри й важкі "
                  "програми; ноутбук — від мережі. Почати?",
                  "The {p} profile will load the CPU, RAM and GPU for {m} min. Close games and heavy apps; plug "
                  "a laptop in. Start?"),
    "stb.part.cpu": ("процесор", "CPU"),
    "stb.part.ram": ("оперативна пам'ять", "RAM"),
    "stb.part.gpu": ("відеокарта", "GPU"),
    "stb.part.vram": ("відеопам'ять", "video memory"),
    "stb.f.errors": ("Помилка обчислень: {what}, {m}-та хвилина. Система нестабільна — зменште розгін / андервольт "
                    "або перевірте охолодження.",
                    "Computation error: {what}, minute {m}. The system is unstable — reduce the overclock / "
                    "undervolt or check cooling."),
    "stb.f.crash": ("Процес тесту впав: {what}, {m}-та хвилина.",
                   "The test process crashed: {what}, minute {m}."),
    "stb.f.skip": ("{what}: частину пропущено — {err}",
                  "{what}: part skipped — {err}"),
    "stb.f.whea_fatal": ("Нових фатальних апаратних помилок WHEA: {n}.",
                        "New fatal WHEA hardware errors: {n}."),
    "stb.f.whea": ("Нових виправлених апаратних помилок WHEA: {n} — залізо на межі (розгін, напруга, температура).",
                  "New corrected WHEA hardware errors: {n} — the hardware is on the edge (overclock, voltage, "
                  "temperature)."),
    "stb.f.limits": ("Тест процесора — без AVX, пам'ять — лише виділена процесу частина. Це не заміна Prime95 / "
                    "y-cruncher / TestMem5.",
                    "The CPU test has no AVX load and only the RAM given to the process is checked. It does not "
                    "replace Prime95 / y-cruncher / TestMem5."),
    "stb.sum.fail_at": ("Помилка на {m}-й хвилині", "Error at minute {m}"),
    "stb.sum.pass": ("Стабільно · {p}", "Stable · {p}"),
    "stb.sum.warn": ("Пройдено із зауваженнями · {p}", "Passed with notes · {p}"),
    "stb.sum.fail": ("Нестабільно · {p}", "Unstable · {p}"),
    "stb.sum.skipped": ("Зупинено до кінця · {p}", "Stopped early · {p}"),
    "stb.sum.na": ("Не вдалося перевірити · {p}", "Could not check · {p}"),
    "stb.r.profile": ("Профіль", "Profile"),
    "stb.r.first_error": ("Перша помилка", "First error"),
    "stb.r.minute": ("{m}-та хвилина", "minute {m}"),
    "stb.r.whea": ("Нових подій WHEA", "New WHEA events"),
    "stb.phase": ("Фаза {i} з {n}: {what}", "Phase {i} of {n}: {what}"),
    "stb.ph.cpu_ram": ("процесор і пам'ять", "CPU and RAM"),
    "stb.ph.gpu": ("відеокарта", "GPU"),
    "stb.ph.vram": ("відеопам'ять", "video memory"),
    "stb.ph.whea": ("журнал апаратних помилок", "hardware error log"),
    "hwc.f.part_error": ("{what}: тест не вдався — {err}",
                         "{what}: the test failed to run — {err}"),
    "hwc.f.wrong_gpu": ("Відеокарту навантажувала {gpu}, а не ігрова карта — її стабільність не перевірено",
                        "The load ran on {gpu}, not the gaming card — its stability wasn't tested"),
    "sm.step_fail": ("не вдалося відкотити чи повернути змін для заміру: {n} — пошук зупинено, зміни повернуто",
                     "couldn't roll back or re-apply {n} change(s) for a measurement — search stopped, changes restored"),
    "gb.overheat_stop": ("Тест зупинено: відеокарта кілька секунд трималася на {t} °C і вище. Перевірте охолодження "
                         "(пил, вентилятори, термопасту) перед повторним тестом.",
                         "Test stopped: the GPU stayed at {t} °C or above for several seconds. Check the cooling "
                         "(dust, fans, thermal paste) before testing again."),
    "sm.power_changed": ("ноутбук перейшов з мережі на батарею чи навпаки — заміри до й після вже не порівняти. "
                         "Підключіть (чи відключіть) зарядку, як було на початку, і запустіть ще раз",
                         "the laptop switched between charger and battery — before/after measurements no longer "
                         "compare. Plug in (or unplug) the charger as at the start and run again"),
    "gt.verify_apply_first": ("Зараз на карті не ці налаштування (після збою чи перезавантаження вона на заводських). "
                              "Спершу натисніть «Застосувати», потім — перевірку.",
                              "The card isn't running these settings now (after a crash or restart it's back to "
                              "factory). Press Apply first, then run the check."),
    "gt.busy": ("Саме йде інша зміна чи відкат — спробуйте за хвилину",
                "Another change or rollback is running — try again in a minute"),
    "rec.locked_t": ("Журнал відкату недоступний", "The rollback journal is unavailable"),
    "rec.locked_d": ("Файл журналу зайнятий іншою програмою (антивірус, резервне копіювання) чи захищену папку не "
                     "вдалося створити. Поки так, OptimaX нічого не змінює й не показує застосованих змін. "
                     "Перезапустіть OptimaX за хвилину.",
                     "The journal file is held by another program (antivirus, backup) or the protected folder couldn't "
                     "be created. Until then OptimaX changes nothing and shows no applied changes. "
                     "Restart OptimaX in a minute."),
    "e.pw_gone": ("  · схеми живлення вже немає — параметр зник разом із нею",
                  "  · the power plan no longer exists — the setting went with it"),
    "e.appx_no_result": ("PowerShell не повідомив результату — додаток, можливо, не видалено",
                         "PowerShell reported no result — the app may not have been removed"),
    "e.chkdsk_not": ("  ⚠ Перевірку диска не заплановано. Запустіть «chkdsk C: /f» у командному рядку від імені "
                     "адміністратора й підтвердіть запит.",
                     "  ⚠ The disk check wasn't scheduled. Run «chkdsk C: /f» in an administrator Command Prompt and "
                     "confirm the prompt."),
    "bc.driver.fail.t": ("Відеокарта без драйвера", "The graphics card has no driver"),
    "bc.driver.fail.d": ("Карта {vendor} працює на «Базовому відеоадаптері Microsoft»: ігри, 3D й апаратне декодування "
                         "відео без драйвера не працюють. Встановіть драйвер із сайту виробника.",
                         "The {vendor} card is running on the Microsoft Basic Display Adapter: games, 3D and hardware "
                         "video decoding don't work without a driver. Install the driver from the vendor's site."),
    "stb.wrong_gpu": ("стрес малювала {gpu}, а не ігрова карта",
                     "the stress test ran on {gpu}, not the gaming card"),

    # ── профілі драйвера NVIDIA (nvdrs.py) ──
    "nvp.btn": ("Драйвер NVIDIA", "NVIDIA driver"),
    "nvp.title": ("Драйвер NVIDIA · {game}", "NVIDIA driver · {game}"),
    "nvp.sub": ("Налаштування драйвера саме для цієї гри (як NVIDIA Profile Inspector). Що було в профілі до зміни, "
                "записується в журнал — «Повернути як було» відновлює точно це. Ефект залежить від гри: після "
                "зміни зробіть тест FPS до/після.",
                "Driver settings for this game only (like NVIDIA Profile Inspector). What the profile had before is "
                "written to the journal — Restore brings exactly that back. The effect depends on the game: run an "
                "FPS test before/after."),
    "nvp.exe": ("Профіль для: {exe}", "Profile for: {exe}"),
    "nvp.profile": ("Профіль драйвера: {prof}", "Driver profile: {prof}"),
    "nvp.no_profile": ("Профілю драйвера для цієї гри ще немає — OptimaX створить свій.",
                       "This game has no driver profile yet — OptimaX will create its own."),
    "nvp.read_err": ("Не вдалося прочитати профіль драйвера: {err}",
                     "Could not read the driver profile: {err}"),
    "nvp.keep": ("Не чіпати", "Leave as is"),
    "nvp.cur": ("Зараз: {v}", "Now: {v}"),
    "nvp.cur_none": ("Зараз: заводське значення драйвера",
                     "Now: driver default"),
    "nvp.apply": ("Застосувати", "Apply"),
    "nvp.restore": ("Повернути як було", "Restore"),
    "nvp.nothing": ("Нічого не вибрано — змінювати нічого.",
                    "Nothing selected — nothing to change."),
    "nvp.k.power": ("Режим керування живленням", "Power management mode"),
    "nvp.k.latency": ("Режим низької затримки", "Low latency mode"),
    "nvp.k.fps": ("Обмежувач кадрів драйвера", "Driver frame rate limit"),
    "nvp.k.vsync": ("Вертикальна синхронізація", "Vertical sync"),
    "nvp.k.texfilter": ("Фільтрація текстур — якість", "Texture filtering — quality"),
    "nvp.d.power": ("«Максимальна продуктивність» не дає карті скидати частоти посеред гри; вона більше гріється й "
                    "споживає в простої меню.",
                    "Prefer maximum performance keeps the card from dropping clocks mid-game; it runs warmer and "
                    "uses more power in menus."),
    "nvp.d.latency": ("«Увімк.» — драйвер готує щонайбільше один кадр наперед (як у панелі NVIDIA). Якщо гра має "
                      "NVIDIA Reflex, Reflex важливіший.",
                      "On — the driver queues at most one frame ahead (as in the NVIDIA panel). If the game has "
                      "NVIDIA Reflex, Reflex matters more."),
    "nvp.d.fps": ("Рівний час кадру замість стрибків; для G-Sync / FreeSync — на 3–4 FPS нижче частоти монітора.",
                  "Even frame times instead of spikes; for G-Sync / FreeSync — 3–4 FPS below the monitor refresh."),
    "nvp.d.vsync": ("«Швидка» (Fast Sync) — без розривів, але без обмеження FPS; «Вимк.» — найменша затримка.",
                    "Fast (Fast Sync) — no tearing but no FPS cap; Off — the lowest latency."),
    "nvp.d.texfilter": ("«Висока продуктивність» трохи пришвидшує слабкі карти ціною чіткості текстур.",
                        "High performance slightly speeds up weak cards at the cost of texture sharpness."),
    "nvp.v.power.max": ("Максимальна продуктивність", "Prefer maximum performance"),
    "nvp.v.power.adaptive": ("Адаптивний", "Adaptive"),
    "nvp.v.power.optimal": ("Оптимальне живлення", "Optimal power"),
    "nvp.v.latency.on": ("Увімк.", "On"),
    "nvp.v.latency.app": ("Як вирішить гра", "Let the game decide"),
    "nvp.v.vsync.app": ("Як вирішить гра", "Let the game decide"),
    "nvp.v.vsync.off": ("Вимк.", "Off"),
    "nvp.v.vsync.on": ("Увімк.", "On"),
    "nvp.v.vsync.fast": ("Швидка", "Fast"),
    "nvp.v.texfilter.hperf": ("Висока продуктивність", "High performance"),
    "nvp.v.texfilter.perf": ("Продуктивність", "Performance"),
    "nvp.v.texfilter.quality": ("Якість", "Quality"),
    "nvp.v.texfilter.hq": ("Висока якість", "High quality"),
    "nvp.fps_off": ("Вимк.", "Off"),
    "nvp.fps_n": ("{n} FPS", "{n} FPS"),
    "nvp.tw_title": ("Профіль драйвера NVIDIA: {exe}", "NVIDIA driver profile: {exe}"),
    "nvp.no_api": ("NVAPI недоступний ({err}). Профілі драйвера працюють, коли драйвер NVIDIA встановлено, а "
                   "карта NVIDIA виводить зображення.",
                   "NVAPI is unavailable ({err}). Driver profiles work when the NVIDIA driver is installed and an "
                   "NVIDIA card drives a display."),
    "nvp.err": ("  ✗ NVAPI: {err}", "  ✗ NVAPI: {err}"),
    "nvp.verify": ("  ✗ {what}: драйвер не зберіг значення",
                   "  ✗ {what}: the driver did not keep the value"),
    "nvp.ok": ("  ✓ {what}: {v}", "  ✓ {what}: {v}"),
    "nvp.removed": ("  ✓ Профіль «{prof}» прибрано", "  ✓ Profile “{prof}” removed"),
    "rs.nvdrs": ("Профілі драйвера NVIDIA повертаються в самій OptimaX: «Бібліотека» → гра → «Драйвер NVIDIA» → "
                 "«Повернути як було».",
                 "NVIDIA driver profiles are restored in OptimaX itself: Library → game → NVIDIA driver → Restore."),

    # ── «Що нового» 7.5.3 ──
    "wn.753.smart": ("«Розумна оптимізація» більше не зупиняється, якщо одну зміну не вдалося тимчасово відкотити "
                     "чи повернути: її прибрано з пошуку, а решту перевірено. Яку саме — видно в підсумку.",
                     "Smart optimization no longer stops when one change can't be rolled back or re-applied for a "
                     "measurement: it's left out of the search and the rest are tested. The summary names it."),
    "wn.753.verdict": ("Один невдалий замір більше не дає «гірше»: якщо після змін вийшло гірше, OptimaX робить ще 2 "
                       "заміри, а в підсумку пише, яка метрика вирішила і з якою похибкою.",
                       "One unlucky run no longer means \u201cworse\u201d: if things look worse after the changes, "
                       "OptimaX takes 2 more runs, and the summary says which metric decided and its error."),
    "wn.753.laptop": ("Ноутбук із двома відеокартами: OptimaX сама виставляє собі «Високу продуктивність» у "
                      "налаштуваннях «Графіка» Windows, тож GPU-тест працює на дискретній карті. Відкат — у «Резервних "
                      "копіях».",
                      "Laptop with two GPUs: OptimaX sets High performance for itself in the Windows Graphics "
                      "setting, so the GPU test runs on the discrete card. Revert it under Backups."),
    "wn.753.setup": ("Портативної версії більше немає: OptimaX ставиться й оновлюється лише інсталятором — так GPU-тест "
                     "не ламається, якщо файл перемістили, а підмінити його іншій програмі неможливо.",
                     "The portable version is gone: OptimaX is installed and updated only with the installer, so the "
                     "GPU test doesn't break when the file is moved and no other program can swap it."),
    "wn.753.log": ("Журнал «Розумної оптимізації» докладніший і зберігається у файл, а кнопка «Копіювати журнал» "
                   "допоможе надіслати його розробнику.",
                   "The Smart optimization log is more detailed and is also saved to a file; the Copy log button "
                   "makes it easy to send to the developer."),
    # ── «Що нового» 7.5.2 ──
    "wn.752.snow": ("Узимку у вікні OptimaX падає легкий сніг. Під час гри він на паузі й процесор не навантажує, а "
                    "вимкнути його можна в «Налаштування → Вигляд».",
                    "Light snow falls in the OptimaX window in winter. It pauses during games and doesn't load the "
                    "CPU; turn it off in Settings → Appearance."),
    "wn.752.smart": ("«Розумна оптимізація» на відеокартах AMD доходить до кінця: зміна, яка вже діяла в системі, "
                     "більше не зупиняє пошук шкоди помилкою (звіт із Radeon RX 6400).",
                     "Smart optimization now finishes on AMD graphics: a change that was already in effect no longer "
                     "stops the harm search with an error (reported on a Radeon RX 6400)."),
    "wn.752.keys": ("Тест клавіатури показує натиснуту клавішу на її місці: Home, End, PgUp, PgDn, Ins, Del, "
                    "стрілки, правий Ctrl і Alt більше не підсвічують цифровий блок і ліві клавіші.",
                    "The keyboard test lights the key you pressed: Home, End, PgUp, PgDn, Ins, Del, the arrows and "
                    "right Ctrl and Alt no longer light the numpad or the left-hand keys."),
    "wn.752.mouse": ("Миші з бездротовим приймачем, який першим називає себе клавіатурою (VXE R1 SE+ та інші ATK / "
                     "VXE), тепер у розділі «Миша», а не серед клавіатур.",
                     "Mice whose wireless receiver reports a keyboard first (VXE R1 SE+ and other ATK / VXE mice) now "
                     "show up under Mouse instead of among keyboards."),
    "wn.752.driver": ("«Перевірка збірки» більше не радить оновити драйвер відеокарти лише через його дату — лише "
                      "коли драйвера немає зовсім.",
                      "The build check no longer suggests updating the graphics driver just because of its date — only "
                      "when there is no driver at all."),

    # ── «Що нового» 7.5.1 ──
    "wn.751.ryzen": ("AMD Ryzen: OptimaX сама розпізнає процесор і підбирає зміни під нього — лишає «Збалансований» "
                     "план і паркування ядер, не забороняє простій. На Ryzen (зокрема 9800X3D) Ultimate Performance "
                     "і ці зміни забирали буст і робили кадри рваними. Якщо вони вже діють, «Перевірка збірки» "
                     "підкаже відкотити.",
                     "AMD Ryzen: OptimaX now recognises the CPU and tunes for it — it keeps the Balanced plan and core "
                     "parking and doesn't block idle. On Ryzen (including the 9800X3D) Ultimate Performance and these "
                     "changes cost boost clock and hurt frame pacing. If they're already applied, Build check will "
                     "suggest rolling them back."),
    "wn.751.safe": ("Стрес-тести тепер завершуються разом з OptimaX: якщо програму закрили чи вона впала посеред "
                    "тесту, навантаження не триває без контролю температури. Тест відеокарти в «Бенчмарках» сам "
                    "зупиняється при перегріві.",
                    "Stress tests now end together with OptimaX: if the app is closed or crashes mid-test, the load "
                    "doesn't keep running without temperature control. The GPU test in Benchmarks stops by itself "
                    "on overheating."),
    "wn.751.honest": ("Чесніші результати: тест не показує «пройдено», якщо не стартував, його зупинили чи навантаження "
                      "йшло не на ігрову карту; «Розумна оптимізація» зупиняється, якщо відкат для заміру не вдався, "
                      "і не плутає роботу від батареї з роботою від мережі.",
                      "More honest results: a test no longer shows PASS if it didn't start, was stopped, or loaded "
                      "the wrong GPU; Smart optimization stops if a rollback for a measurement failed and no longer "
                      "mixes battery and AC measurements."),
    "wn.751.hw": ("Залізо: відеокарта без драйвера більше не зникає (OptimaX підкаже встановити драйвер), ПК з ДБЖ не "
                  "вважається ноутбуком, Intel Arc Pro — дискретна карта, Ryzen 1700X/2700X і Threadripper показують "
                  "справжню температуру. Андервольт NVIDIA більше не діє як розгін.",
                  "Hardware: a GPU without a driver no longer disappears (OptimaX suggests installing one), a PC with "
                  "a UPS isn't treated as a laptop, Intel Arc Pro is a discrete card, Ryzen 1700X/2700X and "
                  "Threadripper show the real temperature. NVIDIA undervolting no longer acts as an overclock."),
    "wn.751.smooth": ("Плавніше в іграх: заміри процесів, очищення пам'яті й збереження довгих сесій оверлея — у фоні. "
                      "Вікно вміщається на екранах 1366×768 і консолях, а DNS блокувальника реклами повертається "
                      "повністю, разом з IPv6.",
                      "Smoother in games: process sampling, memory cleanup and saving long overlay sessions run in the "
                      "background. The window fits 1366×768 screens and handhelds, and the ad blocker's DNS is "
                      "restored fully, including IPv6."),

    # ── «Що нового» 7.5.0 ──
    "wn.750.gpu": ("«Розумна оптимізація» більше не міряє вбудовану графіку замість ігрової карти: на ноутбуках з "
                   "двома відеокартами й ПК з майнінговою картою OptimaX сама знаходить ігрову, а якщо треба — "
                   "пропонує Mesa чи «Високу продуктивність» Windows.",
                   "Smart Optimization no longer measures the integrated GPU instead of the gaming card: on laptops "
                   "with two GPUs and PCs with a mining card OptimaX finds the gaming one itself and, if needed, "
                   "offers Mesa or Windows High performance."),
    "wn.750.ac": ("«Діагностика» → «Готовність до античитів»: чи пустять FACEIT, Vanguard, RICOCHET, EA Javelin, "
                  "EasyAntiCheat і BattlEye гру — Secure Boot, TPM 2.0, VBS, IOMMU, тестовий режим — і що зробити.",
                  "Diagnostics → Anti-cheat readiness: will FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat and "
                  "BattlEye let a game run — Secure Boot, TPM 2.0, VBS, IOMMU, test mode — and what to do."),
    "wn.750.stab": ("Hardware Center → «Стрес-тести» → «Профілі стабільності»: «Швидкий» 15 хв, «Стандарт» 1 год, "
                    "«Нічний» 8 год — процесор, пам'ять, відеокарта й відеопам'ять одним запуском, з хвилиною першої "
                    "помилки й перевіркою WHEA.",
                    "Hardware Center → Stress tests → Stability profiles: Quick 15 min, Standard 1 h, Overnight 8 h — "
                    "CPU, RAM, GPU and video memory in one run, with the minute of the first error and a WHEA check."),
    "wn.750.nv": ("«Бібліотека» → гра → «Драйвер NVIDIA»: режим живлення, низька затримка, обмежувач кадрів, VSync і "
                  "фільтрація текстур для кожної гри — як NVIDIA Profile Inspector, але з повним відкатом.",
                  "Library → game → NVIDIA driver: power mode, low latency, frame limiter, VSync and texture filtering "
                  "per game — like NVIDIA Profile Inspector, but fully reversible."),
    "stb.early": ("тест закінчився сам задовго до кінця фази",
                  "the test ended on its own long before the phase did"),
    "stb.f.whea_err": ("Журнал апаратних помилок WHEA прочитати не вдалося ({err}) — про WHEA нічого не кажемо.",
                       "The WHEA hardware error log could not be read ({err}) — nothing is said about WHEA."),
    "stb.busy": ("Інший стрес-тест або профіль стабільності вже йде — дочекайтеся його або зупиніть.",
                 "Another stress test or stability profile is running — wait for it or stop it."),
    "nvp.ambiguous": ("цей exe є в кількох профілях драйвера",
                      "this exe is in several driver profiles"),
    "nvp.moved_apply": ("  ✗ Гру перенесли в інший профіль драйвера, а попередні зміни OptimaX — у «{prof}». "
                        "Спершу «Повернути як було», потім змініть знову.",
                        "  ✗ The game moved to another driver profile while OptimaX's earlier changes are in "
                        "“{prof}”. Restore first, then change again."),
    "nvp.moved": ("профіль «{prof}» тепер називається «{now}» (чи гру перенесли) — значення OptimaX могли там "
                  "лишитися; поверніть їх у NVIDIA Profile Inspector або перейменуйте профіль назад",
                  "profile “{prof}” is now “{now}” (or the game was moved) — OptimaX values may remain there; "
                  "restore them in NVIDIA Profile Inspector or rename the profile back"),
    "nvp.reading": ("Читаю профіль драйвера…", "Reading the driver profile…"),

    # ── сніг узимку (7.5.2) ──
    "set.snow": ("Сніг узимку", "Snow in winter"),
    "set.snow.d": ("Легкий сніг у вікні з грудня по лютий. Стоїть на паузі, коли OptimaX згорнута чи неактивна (і під "
                   "час гри), і вимикається разом із «Плавними анімаціями».",
                   "Light snow in the window from December to February. Pauses while OptimaX is minimized or inactive "
                   "(and during games) and turns off together with Smooth animations."),
    # ── 7.5.3: розумна оптимізація не зупиняється через одну зміну; детальніший журнал ──
    "e.kv_now": ("  · {param}: потрібно {want}, а в рядку зараз: {now}",
                 "  · {param}: expected {want}, the string now reads: {now}"),
    "e.kv_undo": ("{param}: після відкату мало бути {want}, а в рядку зараз: {now}",
                  "{param}: expected {want} after the rollback, the string now reads: {now}"),
    "sm.skip_undo": ("[!] {title}: не вдалося тимчасово відкотити — лишається застосованою, у пошуку далі не бере "
                     "участі",
                     "[!] {title}: couldn't be rolled back temporarily — stays applied and is left out of the search"),
    "sm.skip_apply": ("[!] {title}: не вдалося повернути — лишається відкоченою. Застосуйте її знову на сторінці "
                      "«Оптимізація».",
                      "[!] {title}: couldn't be re-applied — stays rolled back. Apply it again on the Optimize "
                      "page."),
    "sm.skipped": ("Не перевірено (не вдалося відкотити чи повернути): {items}",
                   "Not tested (couldn't be rolled back or re-applied): {items}"),
    "sm.skipped_log": ("[i] Не перевірено змін: {n} — причина в рядках «⚠» і «[!]» вище",
                       "[i] Changes not tested: {n} — see the «⚠» and «[!]» lines above for the reason"),
    "sm.other_user": ("[!] OptimaX працює від імені «{proc}», а в Windows увійшов «{sess}». Зміни для поточного "
                      "користувача (ігри у вікні, Game Bar, миша) потрапляють у профіль «{proc}».",
                      "[!] OptimaX runs as «{proc}», but «{sess}» is signed in to Windows. Per-user changes "
                      "(windowed games, Game Bar, mouse) go to the «{proc}» profile."),
    "sm.diag": ("[i] OptimaX {v} · Windows {build} · {gpu}",
                "[i] OptimaX {v} · Windows {build} · {gpu}"),
    "sm.copy_log": ("Копіювати журнал", "Copy log"),
    "sm.copied": ("Журнал скопійовано — вставте його в повідомлення розробнику",
                  "Log copied — paste it into a message to the developer"),
    # 7.5.3: контрольні заміри, коли «після» гірше; метрика вердикту; перелік відеокарт
    "sm.m.recheck": ("Контрольний замір ({n} з 2)", "Control run ({n} of 2)"),
    "sm.ev_recheck": ("  · після змін гірше (FPS {avg}%, 1% low {low1}%) — ще 2 заміри, щоб відрізнити це від "
                      "випадковості",
                      "  · worse after the changes (FPS {avg}%, 1% low {low1}%) — 2 more runs to tell it from "
                      "chance"),
    "sm.ev_recheck_ok": ("  · контрольні заміри погіршення не підтвердили — це був розкид між замірами",
                         "  · the control runs didn't confirm the drop — it was run-to-run spread"),
    "sm.margin_low1": ("Вирішив 1% low: {d}% при його похибці ±{m}% (похибка середнього FPS ±{ma}%; заміри: {nb} до, "
                       "{na} після).",
                       "Decided by 1% low: {d}% with its error ±{m}% (average FPS error ±{ma}%; {nb} runs before, "
                       "{na} after)."),
    "gb.exe_missing": ("файл OptimaX не знайдено там, звідки її запущено ({path}): його перемістили, перейменували чи "
                       "забрав антивірус. Перезапустіть OptimaX",
                       "the OptimaX file is no longer where it was started from ({path}): it was moved, renamed or "
                       "taken by antivirus. Restart OptimaX"),
    "gs.auto_on": ("Ноутбук із двома відеокартами: OptimaX тепер працює на {gpu} («Висока продуктивність» у "
                   "налаштуваннях «Графіка» Windows). Відкотити можна в «Резервних копіях».",
                   "Laptop with two GPUs: OptimaX now runs on the {gpu} (High performance in the Windows Graphics "
                   "setting). You can revert it under Backups."),
    "gs.auto_fail": ("Не вдалося виставити OptimaX «Високу продуктивність» — подробиці в журналі.",
                     "Couldn't set High performance for OptimaX — see the log for details."),
    "sm.gpu_probe_err": ("[!] Перелік відеокарт не отримано: {err}",
                         "[!] Couldn't get the list of graphics cards: {err}"),
    "sm.log_file": ("[i] Журнал зберігається й у файл: {path}",
                    "[i] The log is also saved to: {path}"),
}
