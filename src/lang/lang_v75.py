"""Тексти OptimaX 7.5: готовність до античитів, профілі стабільності, профілі драйвера NVIDIA. (uk, ru, en)."""

STRINGS = {
    # ── готовність до античитів (acready.py) ──
    "ac.title": ("Готовність до античитів", "Готовность к античитам", "Anti-cheat readiness"),
    "ac.sub": ("Чи пустять FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat і BattlEye гру на цьому ПК. Лише "
               "перевірка: Secure Boot, TPM, IOMMU і віртуалізація вмикаються в BIOS — OptimaX підкаже що й де.",
               "Пустят ли FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat и BattlEye игру на этом ПК. Только "
               "проверка: Secure Boot, TPM, IOMMU и виртуализация включаются в BIOS — OptimaX подскажет что и где.",
               "Will FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat and BattlEye let a game run on this PC. "
               "Check only: Secure Boot, TPM, IOMMU and virtualization are turned on in the BIOS — OptimaX tells you "
               "what and where."),
    "ac.check": ("Перевірити", "Проверить", "Check"),
    "ac.log": ("Читаю Secure Boot, TPM, ізоляцію ядра й параметри завантаження…",
               "Читаю Secure Boot, TPM, изоляцию ядра и параметры загрузки…",
               "Reading Secure Boot, TPM, core isolation and boot options…"),
    "ac.never": ("Ще не перевіряли.", "Ещё не проверяли.", "Not checked yet."),
    "ac.summary": ("Готово: {ok}, щось заважає: {bad}, не перевірено чи можливий конфлікт: {unk}. Встановлено в "
                   "системі: {inst}. Перевірено {when}.",
                   "Готово: {ok}, что-то мешает: {bad}, не проверено или возможен конфликт: {unk}. Установлено в "
                   "системе: {inst}. Проверено {when}.",
                   "Ready: {ok}, something blocks: {bad}, not checked or possible conflict: {unk}. Installed on this "
                   "PC: {inst}. Checked {when}."),
    "ac.failed": ("Перевірку не вдалося виконати: {err}", "Проверку не удалось выполнить: {err}",
                  "The check could not run: {err}"),
    "ac.not_admin": ("Без прав адміністратора TPM і Secure Boot можуть лишитися «не вдалося перевірити».",
                     "Без прав администратора TPM и Secure Boot могут остаться «не удалось проверить».",
                     "Without admin rights TPM and Secure Boot may stay “could not check”."),
    "ac.checked": ("Вимоги взято з офіційних сторінок розробників (кнопки «Джерело»), звірено {d}. Розробники "
                   "змінюють їх — якщо гра каже інше, вірте грі.",
                   "Требования взяты с официальных страниц разработчиков (кнопки «Источник»), сверены {d}. "
                   "Разработчики меняют их — если игра говорит иное, верьте игре.",
                   "Requirements come from the developers' official pages (the Source buttons), checked on {d}. "
                   "Developers change them — if the game says otherwise, trust the game."),
    "ac.installed": ("встановлено", "установлен", "installed"),
    "ac.ours": ("VBS / Memory Integrity вимкнула сама OptimaX (зміна «Вимкнути VBS»). Поверніть її на сторінці "
                "«Резервні копії».",
                "VBS / Memory Integrity отключила сама OptimaX (изменение «Отключить VBS»). Верните его на "
                "странице «Резервные копии».",
                "OptimaX itself turned VBS / Memory Integrity off (the Disable VBS change). Roll it back on the "
                "Backups page."),
    "ac.open_sec": ("Відкрити «Безпеку Windows»", "Открыть «Безопасность Windows»", "Open Windows Security"),
    "ac.open_backup": ("Резервні копії", "Резервные копии", "Backups"),
    "ac.src": ("Джерело {n}", "Источник {n}", "Source {n}"),
    "ac.st.ok": ("готово", "готово", "ready"),
    "ac.st.info": ("готово, але може попросити більше", "готово, но может попросить больше",
                   "ready, but may ask for more"),
    "ac.st.warn": ("можливий конфлікт", "возможен конфликт", "possible conflict"),
    "ac.st.bad": ("не пустить", "не пустит", "will block"),
    "ac.st.unknown": ("не вдалося перевірити", "не удалось проверить", "could not check"),
    "ac.f.win11": ("Windows 11", "Windows 11", "Windows 11"),
    "ac.f.tpm": ("TPM 2.0", "TPM 2.0", "TPM 2.0"),
    "ac.f.secureboot": ("Secure Boot", "Secure Boot", "Secure Boot"),
    "ac.f.vbs": ("VBS", "VBS", "VBS"),
    "ac.f.hvci": ("Memory Integrity (HVCI)", "Целостность памяти (HVCI)", "Memory Integrity (HVCI)"),
    "ac.f.iommu": ("IOMMU (захист DMA)", "IOMMU (защита DMA)", "IOMMU (DMA protection)"),
    "ac.f.virt": ("віртуалізація (VT-x / SVM)", "виртуализация (VT-x / SVM)", "virtualization (VT-x / SVM)"),
    "ac.f.testsign": ("тестовий режим підпису драйверів", "тестовый режим подписи драйверов",
                      "driver test-signing mode"),
    "ac.f.debug": ("налагодження ядра", "отладка ядра", "kernel debugging"),
    "ac.f.kss": ("апаратний захист стека в режимі ядра", "аппаратная защита стека в режиме ядра",
                 "kernel-mode hardware-enforced stack protection"),
    "ac.v.on": ("так", "да", "on"),
    "ac.v.off": ("ні", "нет", "off"),
    "ac.v.unknown": ("?", "?", "?"),
    "ac.need.ok": ("{f}: гаразд.", "{f}: в порядке.", "{f}: fine."),
    "ac.need.on.bad": ("{f} — потрібно, а зараз вимкнено.", "{f} — нужно, а сейчас выключено.",
                       "{f} is required but is off now."),
    "ac.need.on.unknown": ("{f} — потрібно, але стан прочитати не вдалося.",
                           "{f} — нужно, но состояние прочитать не удалось.",
                           "{f} is required, but its state could not be read."),
    "ac.need.off.bad": ("{f} — має бути вимкнено, а зараз увімкнено.", "{f} — должно быть выключено, а сейчас "
                        "включено.", "{f} must be off but is on now."),
    "ac.need.off.unknown": ("{f} — має бути вимкнено, але стан прочитати не вдалося.",
                            "{f} — должно быть выключено, но состояние прочитать не удалось.",
                            "{f} must be off, but its state could not be read."),
    "ac.need.maybe.info": ("{f} — вимкнено; розробник може попросити ввімкнути (не всіх гравців).",
                           "{f} — выключено; разработчик может попросить включить (не всех игроков).",
                           "{f} is off; the developer may ask you to turn it on (not every player)."),
    "ac.need.maybe.unknown": ("{f} — може знадобитися, але стан прочитати не вдалося.",
                              "{f} — может понадобиться, но состояние прочитать не удалось.",
                              "{f} may be needed, but its state could not be read."),
    "ac.need.blocks.warn": ("{f} — увімкнено; з ним драйвер античиту може не завантажитися (помилка 1275).",
                            "{f} — включено; с ним драйвер античита может не загрузиться (ошибка 1275).",
                            "{f} is on; the anti-cheat driver may fail to load with it (error 1275)."),
    "ac.need.blocks.unknown": ("{f} — стан прочитати не вдалося.", "{f} — состояние прочитать не удалось.",
                               "{f}: its state could not be read."),
    "ac.fix.win11": ("Що зробити: оновитися до Windows 11 (потрібні TPM 2.0 і Secure Boot).",
                     "Что сделать: обновиться до Windows 11 (нужны TPM 2.0 и Secure Boot).",
                     "What to do: upgrade to Windows 11 (needs TPM 2.0 and Secure Boot)."),
    "ac.fix.tpm": ("Що зробити: у BIOS увімкнути fTPM (AMD) або PTT (Intel) — розділ Security / Trusted Computing.",
                   "Что сделать: в BIOS включить fTPM (AMD) или PTT (Intel) — раздел Security / Trusted Computing.",
                   "What to do: in the BIOS turn on fTPM (AMD) or PTT (Intel) — Security / Trusted Computing."),
    "ac.fix.secureboot": ("Що зробити: у BIOS вимкнути CSM (режим UEFI), увімкнути Secure Boot і за потреби "
                          "встановити стандартні ключі. Диск має бути GPT (MBR → GPT: mbr2gpt).",
                          "Что сделать: в BIOS выключить CSM (режим UEFI), включить Secure Boot и при необходимости "
                          "установить стандартные ключи. Диск должен быть GPT (MBR → GPT: mbr2gpt).",
                          "What to do: in the BIOS turn CSM off (UEFI mode), turn Secure Boot on and, if asked, "
                          "install the default keys. The disk must be GPT (MBR → GPT: mbr2gpt)."),
    "ac.fix.vbs": ("Що зробити: «Безпека Windows» → «Безпека пристрою» → «Ізоляція ядра» (потрібна віртуалізація "
                   "в BIOS).",
                   "Что сделать: «Безопасность Windows» → «Безопасность устройства» → «Изоляция ядра» (нужна "
                   "виртуализация в BIOS).",
                   "What to do: Windows Security → Device security → Core isolation (needs virtualization in the "
                   "BIOS)."),
    "ac.fix.hvci": ("Що зробити: «Безпека Windows» → «Ізоляція ядра» → «Цілісність пам'яті», потім перезавантажити.",
                    "Что сделать: «Безопасность Windows» → «Изоляция ядра» → «Целостность памяти», затем "
                    "перезагрузить.",
                    "What to do: Windows Security → Core isolation → Memory integrity, then restart."),
    "ac.fix.iommu": ("Що зробити: у BIOS увімкнути IOMMU (AMD) або VT-d (Intel).",
                     "Что сделать: в BIOS включить IOMMU (AMD) или VT-d (Intel).",
                     "What to do: in the BIOS turn on IOMMU (AMD) or VT-d (Intel)."),
    "ac.fix.virt": ("Що зробити: у BIOS увімкнути SVM Mode (AMD) або Intel Virtualization Technology.",
                    "Что сделать: в BIOS включить SVM Mode (AMD) или Intel Virtualization Technology.",
                    "What to do: in the BIOS turn on SVM Mode (AMD) or Intel Virtualization Technology."),
    "ac.fix.testsign": ("Що зробити: у командному рядку адміністратора «bcdedit /set testsigning off» і "
                        "перезавантажити. Драйвери без підпису після цього не завантажаться.",
                        "Что сделать: в командной строке администратора «bcdedit /set testsigning off» и "
                        "перезагрузить. Драйверы без подписи после этого не загрузятся.",
                        "What to do: run “bcdedit /set testsigning off” in an admin command prompt and restart. "
                        "Unsigned drivers will no longer load after that."),
    "ac.fix.debug": ("Що зробити: у командному рядку адміністратора «bcdedit /debug off» і перезавантажити.",
                     "Что сделать: в командной строке администратора «bcdedit /debug off» и перезагрузить.",
                     "What to do: run “bcdedit /debug off” in an admin command prompt and restart."),
    "ac.fix.kss": ("Що зробити: якщо гра не запускається — «Безпека Windows» → «Ізоляція ядра» → вимкнути "
                   "апаратний захист стека й перезавантажити.",
                   "Что сделать: если игра не запускается — «Безопасность Windows» → «Изоляция ядра» → выключить "
                   "аппаратную защиту стека и перезагрузить.",
                   "What to do: if the game will not start — Windows Security → Core isolation → turn off "
                   "hardware-enforced stack protection and restart."),

    # ── профілі стабільності (stability.py) ──
    "hwc.t.stability": ("Профіль стабільності", "Профиль стабильности", "Stability profile"),
    "stb.title": ("Профілі стабільності", "Профили стабильности", "Stability profiles"),
    "stb.sub": ("Готовий набір тестів одним запуском: процесор і пам'ять разом, потім відеокарта, потім відеопам'ять. "
               "Перша ж помилка зупиняє профіль і показує, на якій хвилині. Після — нові апаратні помилки WHEA.",
               "Готовый набор тестов одним запуском: процессор и память вместе, затем видеокарта, затем видеопамять. "
               "Первая же ошибка останавливает профиль и показывает, на какой минуте. После — новые аппаратные "
               "ошибки WHEA.",
               "A ready set of tests in one run: CPU and RAM together, then the GPU, then video memory. The first "
               "error stops the profile and shows the minute it happened. Afterwards — new WHEA hardware errors."),
    "stb.profile": ("Профіль", "Профиль", "Profile"),
    "stb.p.quick": ("Швидкий · 15 хв", "Быстрый · 15 мин", "Quick · 15 min"),
    "stb.p.standard": ("Стандарт · 1 год", "Стандарт · 1 ч", "Standard · 1 h"),
    "stb.p.night": ("Нічний · 8 год", "Ночной · 8 ч", "Overnight · 8 h"),
    "stb.note": ("Аварійна зупинка: процесор {c} °C, відеокарта {g} °C. «Стабільно» після «Швидкого» — ще не доказ "
                "для розгону чи андервольту: для них — «Стандарт» або «Нічний».",
                "Аварийная остановка: процессор {c} °C, видеокарта {g} °C. «Стабильно» после «Быстрого» — ещё не "
                "доказ для разгона или андервольта: для них — «Стандарт» или «Ночной».",
                "Emergency stop: CPU {c} °C, GPU {g} °C. “Stable” after Quick is not yet proof for an overclock or "
                "undervolt: use Standard or Overnight for those."),
    "stb.warn_q": ("Профіль «{p}» навантажить процесор, пам'ять і відеокарту на {m} хв. Закрийте ігри й важкі "
                  "програми; ноутбук — від мережі. Почати?",
                  "Профиль «{p}» нагрузит процессор, память и видеокарту на {m} мин. Закройте игры и тяжёлые "
                  "программы; ноутбук — от сети. Начать?",
                  "The {p} profile will load the CPU, RAM and GPU for {m} min. Close games and heavy apps; plug "
                  "a laptop in. Start?"),
    "stb.part.cpu": ("процесор", "процессор", "CPU"),
    "stb.part.ram": ("оперативна пам'ять", "оперативная память", "RAM"),
    "stb.part.gpu": ("відеокарта", "видеокарта", "GPU"),
    "stb.part.vram": ("відеопам'ять", "видеопамять", "video memory"),
    "stb.f.errors": ("Помилка обчислень: {what}, {m}-та хвилина. Система нестабільна — зменште розгін / андервольт "
                    "або перевірте охолодження.",
                    "Ошибка вычислений: {what}, {m}-я минута. Система нестабильна — уменьшите разгон / андервольт "
                    "или проверьте охлаждение.",
                    "Computation error: {what}, minute {m}. The system is unstable — reduce the overclock / "
                    "undervolt or check cooling."),
    "stb.f.crash": ("Процес тесту впав: {what}, {m}-та хвилина.", "Процесс теста упал: {what}, {m}-я минута.",
                   "The test process crashed: {what}, minute {m}."),
    "stb.f.skip": ("{what}: частину пропущено — {err}", "{what}: часть пропущена — {err}",
                  "{what}: part skipped — {err}"),
    "stb.f.whea_fatal": ("Нових фатальних апаратних помилок WHEA: {n}.", "Новых фатальных аппаратных ошибок WHEA: {n}.",
                        "New fatal WHEA hardware errors: {n}."),
    "stb.f.whea": ("Нових виправлених апаратних помилок WHEA: {n} — залізо на межі (розгін, напруга, температура).",
                  "Новых исправленных аппаратных ошибок WHEA: {n} — железо на грани (разгон, напряжение, "
                  "температура).",
                  "New corrected WHEA hardware errors: {n} — the hardware is on the edge (overclock, voltage, "
                  "temperature)."),
    "stb.f.limits": ("Тест процесора — без AVX, пам'ять — лише виділена процесу частина. Це не заміна Prime95 / "
                    "y-cruncher / TestMem5.",
                    "Тест процессора — без AVX, память — только выделенная процессу часть. Это не замена Prime95 / "
                    "y-cruncher / TestMem5.",
                    "The CPU test has no AVX load and only the RAM given to the process is checked. It does not "
                    "replace Prime95 / y-cruncher / TestMem5."),
    "stb.sum.fail_at": ("Помилка на {m}-й хвилині", "Ошибка на {m}-й минуте", "Error at minute {m}"),
    "stb.sum.pass": ("Стабільно · {p}", "Стабильно · {p}", "Stable · {p}"),
    "stb.sum.warn": ("Пройдено із зауваженнями · {p}", "Пройдено с замечаниями · {p}", "Passed with notes · {p}"),
    "stb.sum.fail": ("Нестабільно · {p}", "Нестабильно · {p}", "Unstable · {p}"),
    "stb.sum.skipped": ("Зупинено до кінця · {p}", "Остановлено до конца · {p}", "Stopped early · {p}"),
    "stb.sum.na": ("Не вдалося перевірити · {p}", "Не удалось проверить · {p}", "Could not check · {p}"),
    "stb.r.profile": ("Профіль", "Профиль", "Profile"),
    "stb.r.first_error": ("Перша помилка", "Первая ошибка", "First error"),
    "stb.r.minute": ("{m}-та хвилина", "{m}-я минута", "minute {m}"),
    "stb.r.whea": ("Нових подій WHEA", "Новых событий WHEA", "New WHEA events"),
    "stb.phase": ("Фаза {i} з {n}: {what}", "Фаза {i} из {n}: {what}", "Phase {i} of {n}: {what}"),
    "stb.ph.cpu_ram": ("процесор і пам'ять", "процессор и память", "CPU and RAM"),
    "stb.ph.gpu": ("відеокарта", "видеокарта", "GPU"),
    "stb.ph.vram": ("відеопам'ять", "видеопамять", "video memory"),
    "stb.ph.whea": ("журнал апаратних помилок", "журнал аппаратных ошибок", "hardware error log"),
    "hwc.f.part_error": ("{what}: тест не вдався — {err}", "{what}: тест не удался — {err}",
                         "{what}: the test failed to run — {err}"),
    "hwc.f.wrong_gpu": ("Відеокарту навантажувала {gpu}, а не ігрова карта — її стабільність не перевірено",
                        "Видеокарту нагружала {gpu}, а не игровая карта — её стабильность не проверена",
                        "The load ran on {gpu}, not the gaming card — its stability wasn't tested"),
    "sm.step_fail": ("не вдалося відкотити чи повернути змін для заміру: {n} — пошук зупинено, зміни повернуто",
                     "не удалось откатить или вернуть изменений для замера: {n} — поиск остановлен, изменения возвращены",
                     "couldn't roll back or re-apply {n} change(s) for a measurement — search stopped, changes restored"),
    "gb.overheat_stop": ("Тест зупинено: відеокарта кілька секунд трималася на {t} °C і вище. Перевірте охолодження "
                         "(пил, вентилятори, термопасту) перед повторним тестом.",
                         "Тест остановлен: видеокарта несколько секунд держалась на {t} °C и выше. Проверьте охлаждение "
                         "(пыль, вентиляторы, термопасту) перед повторным тестом.",
                         "Test stopped: the GPU stayed at {t} °C or above for several seconds. Check the cooling "
                         "(dust, fans, thermal paste) before testing again."),
    "sm.power_changed": ("ноутбук перейшов з мережі на батарею чи навпаки — заміри до й після вже не порівняти. "
                         "Підключіть (чи відключіть) зарядку, як було на початку, і запустіть ще раз",
                         "ноутбук перешёл с сети на батарею или наоборот — замеры до и после уже не сравнить. "
                         "Подключите (или отключите) зарядку, как было в начале, и запустите снова",
                         "the laptop switched between charger and battery — before/after measurements no longer "
                         "compare. Plug in (or unplug) the charger as at the start and run again"),
    "gt.verify_apply_first": ("Зараз на карті не ці налаштування (після збою чи перезавантаження вона на заводських). "
                              "Спершу натисніть «Застосувати», потім — перевірку.",
                              "Сейчас на карте не эти настройки (после сбоя или перезагрузки она на заводских). "
                              "Сначала нажмите «Применить», затем — проверку.",
                              "The card isn't running these settings now (after a crash or restart it's back to "
                              "factory). Press Apply first, then run the check."),
    "gt.busy": ("Саме йде інша зміна чи відкат — спробуйте за хвилину", "Сейчас идёт другое изменение или откат — "
                "попробуйте через минуту", "Another change or rollback is running — try again in a minute"),
    "rec.locked_t": ("Журнал відкату недоступний", "Журнал отката недоступен", "The rollback journal is unavailable"),
    "rec.locked_d": ("Файл журналу зайнятий іншою програмою (антивірус, резервне копіювання) чи захищену папку не "
                     "вдалося створити. Поки так, OptimaX нічого не змінює й не показує застосованих змін. "
                     "Перезапустіть OptimaX за хвилину.",
                     "Файл журнала занят другой программой (антивирус, резервное копирование) или защищённую папку не "
                     "удалось создать. Пока так, OptimaX ничего не меняет и не показывает применённых изменений. "
                     "Перезапустите OptimaX через минуту.",
                     "The journal file is held by another program (antivirus, backup) or the protected folder couldn't "
                     "be created. Until then OptimaX changes nothing and shows no applied changes. "
                     "Restart OptimaX in a minute."),
    "e.pw_gone": ("  · схеми живлення вже немає — параметр зник разом із нею",
                  "  · схемы питания уже нет — параметр исчез вместе с ней",
                  "  · the power plan no longer exists — the setting went with it"),
    "e.appx_no_result": ("PowerShell не повідомив результату — додаток, можливо, не видалено",
                         "PowerShell не сообщил результат — приложение, возможно, не удалено",
                         "PowerShell reported no result — the app may not have been removed"),
    "e.chkdsk_not": ("  ⚠ Перевірку диска не заплановано. Запустіть «chkdsk C: /f» у командному рядку від імені "
                     "адміністратора й підтвердіть запит.",
                     "  ⚠ Проверка диска не запланирована. Запустите «chkdsk C: /f» в командной строке от имени "
                     "администратора и подтвердите запрос.",
                     "  ⚠ The disk check wasn't scheduled. Run «chkdsk C: /f» in an administrator Command Prompt and "
                     "confirm the prompt."),
    "bc.driver.fail.t": ("Відеокарта без драйвера", "Видеокарта без драйвера", "The graphics card has no driver"),
    "bc.driver.fail.d": ("Карта {vendor} працює на «Базовому відеоадаптері Microsoft»: ігри, 3D й апаратне декодування "
                         "відео без драйвера не працюють. Встановіть драйвер із сайту виробника.",
                         "Карта {vendor} работает на «Базовом видеоадаптере Microsoft»: игры, 3D и аппаратное "
                         "декодирование видео без драйвера не работают. Установите драйвер с сайта производителя.",
                         "The {vendor} card is running on the Microsoft Basic Display Adapter: games, 3D and hardware "
                         "video decoding don't work without a driver. Install the driver from the vendor's site."),
    "stb.wrong_gpu": ("стрес малювала {gpu}, а не ігрова карта", "стресс рисовала {gpu}, а не игровая карта",
                     "the stress test ran on {gpu}, not the gaming card"),

    # ── профілі драйвера NVIDIA (nvdrs.py) ──
    "nvp.btn": ("Драйвер NVIDIA", "Драйвер NVIDIA", "NVIDIA driver"),
    "nvp.title": ("Драйвер NVIDIA · {game}", "Драйвер NVIDIA · {game}", "NVIDIA driver · {game}"),
    "nvp.sub": ("Налаштування драйвера саме для цієї гри (як NVIDIA Profile Inspector). Що було в профілі до зміни, "
                "записується в журнал — «Повернути як було» відновлює точно це. Ефект залежить від гри: після "
                "зміни зробіть тест FPS до/після.",
                "Настройки драйвера именно для этой игры (как NVIDIA Profile Inspector). Что было в профиле до "
                "изменения, записывается в журнал — «Вернуть как было» восстанавливает именно это. Эффект зависит от "
                "игры: после изменения сделайте тест FPS до/после.",
                "Driver settings for this game only (like NVIDIA Profile Inspector). What the profile had before is "
                "written to the journal — Restore brings exactly that back. The effect depends on the game: run an "
                "FPS test before/after."),
    "nvp.exe": ("Профіль для: {exe}", "Профиль для: {exe}", "Profile for: {exe}"),
    "nvp.profile": ("Профіль драйвера: {prof}", "Профиль драйвера: {prof}", "Driver profile: {prof}"),
    "nvp.no_profile": ("Профілю драйвера для цієї гри ще немає — OptimaX створить свій.",
                       "Профиля драйвера для этой игры ещё нет — OptimaX создаст свой.",
                       "This game has no driver profile yet — OptimaX will create its own."),
    "nvp.read_err": ("Не вдалося прочитати профіль драйвера: {err}", "Не удалось прочитать профиль драйвера: {err}",
                     "Could not read the driver profile: {err}"),
    "nvp.keep": ("Не чіпати", "Не трогать", "Leave as is"),
    "nvp.cur": ("Зараз: {v}", "Сейчас: {v}", "Now: {v}"),
    "nvp.cur_none": ("Зараз: заводське значення драйвера", "Сейчас: заводское значение драйвера",
                     "Now: driver default"),
    "nvp.smart": ("Розумний ліміт", "Умный лимит", "Smart limit"),
    "nvp.smart_none": ("Ще немає заміру FPS цієї гри. Пограйте 3–4 хвилини — бібліотека заміряє FPS сама (потрібен "
                       "PresentMon і ввімкнений запис FPS для гри), — і натисніть «Розумний ліміт» ще раз.",
                       "Ещё нет замера FPS этой игры. Поиграйте 3–4 минуты — библиотека замерит FPS сама (нужен "
                       "PresentMon и включённая запись FPS для игры), — и нажмите «Умный лимит» ещё раз.",
                       "No FPS measurement for this game yet. Play for 3–4 minutes — the library measures FPS by "
                       "itself (needs PresentMon and FPS recording on for the game) — then press Smart limit again."),
    "nvp.smart_set": ("Вибрано ліміт {cap} FPS і максимальну продуктивність. У замірах (останніх: {n}) середній "
                      "FPS {avg}, 1% low {low}: кадри скачуть, бо гра впирається в процесор. Ліміт трохи вище 1% low "
                      "лишає процесору запас — фреймтайм рівніший, середній FPS трохи нижчий. Натисніть «Застосувати», "
                      "потім тест FPS до/після; не стало краще — «Повернути як було».",
                      "Выбран лимит {cap} FPS и максимальная производительность. В замерах (последних: {n}) средний "
                      "FPS {avg}, 1% low {low}: кадры скачут, потому что игра упирается в процессор. Лимит чуть выше "
                      "1% low оставляет процессору запас — фреймтайм ровнее, средний FPS чуть ниже. Нажмите "
                      "«Применить», затем тест FPS до/после; не стало лучше — «Вернуть как было».",
                      "Selected a {cap} FPS limit and maximum performance. Your measurements (last {n}): average "
                      "{avg} FPS, 1% low {low} — frames jump because the game is CPU-bound. A limit just above the "
                      "1% low leaves the CPU headroom: smoother frametime, slightly lower average FPS. Press Apply, "
                      "then run an FPS test before/after; if it's not better — Restore."),
    # ── прогрів гри для HDD (warmup.py, 7.5.3) ──
    "wu.btn": ("Прогрів (HDD)", "Прогрев (HDD)", "Warm-up (HDD)"),
    "wu.title": ("Прогрів гри · {game}", "Прогрев игры · {game}", "Game warm-up · {game}"),
    "wu.sub": ("Перед матчем OptimaX читає файли вибраних карт — Windows тримає їх у кеші пам'яті, і гра бере їх "
               "з ОЗП, а не дочитує з жорсткого диска посеред раунду. Нічого в системі не змінюється; кеш Windows сама "
               "віддає іншим програмам, коли пам'ять потрібна. Прогрівайте перед грою — після перезавантаження кеш "
               "порожній.",
               "Перед матчем OptimaX читает файлы выбранных карт — Windows держит их в кэше памяти, и игра берёт их "
               "из ОЗУ, а не дочитывает с жёсткого диска посреди раунда. Ничего в системе не меняется; кэш Windows "
               "сама отдаёт другим программам, когда память нужна. Прогревайте перед игрой — после перезагрузки кэш "
               "пуст.",
               "Before a match OptimaX reads the selected maps' files — Windows keeps them in its memory cache, so the "
               "game loads them from RAM instead of the hard drive mid-round. Nothing in the system changes; Windows "
               "gives the cache to other apps when memory is needed. Warm up before playing — the cache is empty "
               "after a restart."),
    "wu.hdd": ("Гра на жорсткому диску (HDD) — прогрів має сенс.", "Игра на жёстком диске (HDD) — прогрев имеет смысл.",
               "The game is on a hard drive (HDD) — warm-up makes sense."),
    "wu.ssd": ("Гра не на HDD (або тип диска не визначено) — з SSD гра й так читає швидко, ефект буде малий.",
               "Игра не на HDD (или тип диска не определён) — с SSD игра и так читает быстро, эффект будет мал.",
               "The game isn't on an HDD (or the drive type is unknown) — an SSD is fast already, so the effect is "
               "small."),
    "wu.budget": ("Можна прогріти до {mb} МБ (вільна пам'ять і кеш мінус 2 ГБ запасу, не більше половини ОЗП). Що не "
                  "влізе — пропускається.",
                  "Можно прогреть до {mb} МБ (свободная память и кэш минус 2 ГБ запаса, не больше половины ОЗУ). Что "
                  "не влезет — пропускается.",
                  "Up to {mb} MB can be warmed up (free memory and cache minus 2 GB headroom, at most half the RAM). "
                  "Whatever doesn't fit is skipped."),
    "wu.map": ("{name} · {mb} МБ", "{name} · {mb} МБ", "{name} · {mb} MB"),
    "wu.no_maps": ("Карт у папці гри не знайдено.", "Карт в папке игры не найдено.",
                   "No maps found in the game folder."),
    "wu.no_sleep": ("Також заборонити HDD засинати (розкрутка — фриз на 1–3 с). Через журнал, відкат одним кліком.",
                    "Также запретить HDD засыпать (раскрутка — фриз на 1–3 с). Через журнал, откат одним кликом.",
                    "Also keep the HDD from spinning down (spin-up means a 1–3 s freeze). Journaled, one-click undo."),
    "wu.no_sleep_on": ("HDD вже не засинає (зміна OptimaX у журналі).",
                       "HDD уже не засыпает (изменение OptimaX в журнале).",
                       "The HDD already stays awake (an OptimaX change in the journal)."),
    "wu.go": ("Прогріти", "Прогреть", "Warm up"),
    "wu.nothing": ("Нічого не вибрано.", "Ничего не выбрано.", "Nothing selected."),
    "wu.skip_mem": ("  · не влізли в пам'ять ({mb} МБ): {maps}", "  · не влезли в память ({mb} МБ): {maps}",
                    "  · didn't fit in memory ({mb} MB): {maps}"),
    "wu.read_err": ("  · {f}: не прочитано ({err})", "  · {f}: не прочитано ({err})", "  · {f}: not read ({err})"),
    "wu.done": ("  · прогріто {mb} МБ, карт: {n}, за {s} с", "  · прогрето {mb} МБ, карт: {n}, за {s} с",
                "  · warmed up {mb} MB, maps: {n}, in {s} s"),
    "wu.toast": ("Прогріто {mb} МБ — можна грати", "Прогрето {mb} МБ — можно играть",
                 "Warmed up {mb} MB — ready to play"),
    "nvp.apply": ("Застосувати", "Применить", "Apply"),
    "nvp.restore": ("Повернути як було", "Вернуть как было", "Restore"),
    "nvp.nothing": ("Нічого не вибрано — змінювати нічого.", "Ничего не выбрано — менять нечего.",
                    "Nothing selected — nothing to change."),
    "nvp.k.power": ("Режим керування живленням", "Режим управления электропитанием", "Power management mode"),
    "nvp.k.latency": ("Режим низької затримки", "Режим низкой задержки", "Low latency mode"),
    "nvp.k.fps": ("Обмежувач кадрів драйвера", "Ограничитель кадров драйвера", "Driver frame rate limit"),
    "nvp.k.vsync": ("Вертикальна синхронізація", "Вертикальная синхронизация", "Vertical sync"),
    "nvp.k.texfilter": ("Фільтрація текстур — якість", "Фильтрация текстур — качество", "Texture filtering — quality"),
    "nvp.d.power": ("«Максимальна продуктивність» не дає карті скидати частоти посеред гри; вона більше гріється й "
                    "споживає в простої меню.",
                    "«Максимальная производительность» не даёт карте сбрасывать частоты посреди игры; она больше "
                    "греется и потребляет в простое меню.",
                    "Prefer maximum performance keeps the card from dropping clocks mid-game; it runs warmer and "
                    "uses more power in menus."),
    "nvp.d.latency": ("«Увімк.» — драйвер готує щонайбільше один кадр наперед (як у панелі NVIDIA). Якщо гра має "
                      "NVIDIA Reflex, Reflex важливіший.",
                      "«Вкл.» — драйвер готовит не больше одного кадра наперёд (как в панели NVIDIA). Если в игре "
                      "есть NVIDIA Reflex, Reflex важнее.",
                      "On — the driver queues at most one frame ahead (as in the NVIDIA panel). If the game has "
                      "NVIDIA Reflex, Reflex matters more."),
    "nvp.d.fps": ("Рівний час кадру замість стрибків; для G-Sync / FreeSync — на 3–4 FPS нижче частоти монітора.",
                  "Ровное время кадра вместо скачков; для G-Sync / FreeSync — на 3–4 FPS ниже частоты монитора.",
                  "Even frame times instead of spikes; for G-Sync / FreeSync — 3–4 FPS below the monitor refresh."),
    "nvp.d.vsync": ("«Швидка» (Fast Sync) — без розривів, але без обмеження FPS; «Вимк.» — найменша затримка.",
                    "«Быстрая» (Fast Sync) — без разрывов, но без ограничения FPS; «Выкл.» — наименьшая задержка.",
                    "Fast (Fast Sync) — no tearing but no FPS cap; Off — the lowest latency."),
    "nvp.d.texfilter": ("«Висока продуктивність» трохи пришвидшує слабкі карти ціною чіткості текстур.",
                        "«Высокая производительность» немного ускоряет слабые карты ценой чёткости текстур.",
                        "High performance slightly speeds up weak cards at the cost of texture sharpness."),
    "nvp.v.power.max": ("Максимальна продуктивність", "Максимальная производительность", "Prefer maximum performance"),
    "nvp.v.power.adaptive": ("Адаптивний", "Адаптивный", "Adaptive"),
    "nvp.v.power.optimal": ("Оптимальне живлення", "Оптимальное питание", "Optimal power"),
    "nvp.v.latency.on": ("Увімк.", "Вкл.", "On"),
    "nvp.v.latency.app": ("Як вирішить гра", "Как решит игра", "Let the game decide"),
    "nvp.v.vsync.app": ("Як вирішить гра", "Как решит игра", "Let the game decide"),
    "nvp.v.vsync.off": ("Вимк.", "Выкл.", "Off"),
    "nvp.v.vsync.on": ("Увімк.", "Вкл.", "On"),
    "nvp.v.vsync.fast": ("Швидка", "Быстрая", "Fast"),
    "nvp.v.texfilter.hperf": ("Висока продуктивність", "Высокая производительность", "High performance"),
    "nvp.v.texfilter.perf": ("Продуктивність", "Производительность", "Performance"),
    "nvp.v.texfilter.quality": ("Якість", "Качество", "Quality"),
    "nvp.v.texfilter.hq": ("Висока якість", "Высокое качество", "High quality"),
    "nvp.fps_off": ("Вимк.", "Выкл.", "Off"),
    "nvp.fps_n": ("{n} FPS", "{n} FPS", "{n} FPS"),
    "nvp.tw_title": ("Профіль драйвера NVIDIA: {exe}", "Профиль драйвера NVIDIA: {exe}", "NVIDIA driver profile: {exe}"),
    "nvp.no_api": ("NVAPI недоступний ({err}). Профілі драйвера працюють, коли драйвер NVIDIA встановлено, а "
                   "карта NVIDIA виводить зображення.",
                   "NVAPI недоступен ({err}). Профили драйвера работают, когда драйвер NVIDIA установлен, а карта "
                   "NVIDIA выводит изображение.",
                   "NVAPI is unavailable ({err}). Driver profiles work when the NVIDIA driver is installed and an "
                   "NVIDIA card drives a display."),
    "nvp.err": ("  ✗ NVAPI: {err}", "  ✗ NVAPI: {err}", "  ✗ NVAPI: {err}"),
    "nvp.verify": ("  ✗ {what}: драйвер не зберіг значення", "  ✗ {what}: драйвер не сохранил значение",
                   "  ✗ {what}: the driver did not keep the value"),
    "nvp.ok": ("  ✓ {what}: {v}", "  ✓ {what}: {v}", "  ✓ {what}: {v}"),
    "nvp.removed": ("  ✓ Профіль «{prof}» прибрано", "  ✓ Профиль «{prof}» удалён", "  ✓ Profile “{prof}” removed"),
    "rs.nvdrs": ("Профілі драйвера NVIDIA повертаються в самій OptimaX: «Бібліотека» → гра → «Драйвер NVIDIA» → "
                 "«Повернути як було».",
                 "Профили драйвера NVIDIA возвращаются в самой OptimaX: «Библиотека» → игра → «Драйвер NVIDIA» → "
                 "«Вернуть как было».",
                 "NVIDIA driver profiles are restored in OptimaX itself: Library → game → NVIDIA driver → Restore."),

    # ── «Що нового» 7.5.3 ──
    "wn.753.smart": ("«Розумна оптимізація» більше не зупиняється, якщо одну зміну не вдалося тимчасово відкотити "
                     "чи повернути: її прибрано з пошуку, а решту перевірено. Яку саме — видно в підсумку.",
                     "«Умная оптимизация» больше не останавливается, если одно изменение не удалось временно "
                     "откатить или вернуть: оно убрано из поиска, остальные проверены. Какое именно — видно в итоге.",
                     "Smart optimization no longer stops when one change can't be rolled back or re-applied for a "
                     "measurement: it's left out of the search and the rest are tested. The summary names it."),
    "wn.753.verdict": ("Один невдалий замір більше не дає «гірше»: якщо після змін вийшло гірше, OptimaX робить ще 2 "
                       "заміри, а в підсумку пише, яка метрика вирішила і з якою похибкою.",
                       "Один неудачный замер больше не даёт «хуже»: если после изменений вышло хуже, OptimaX делает "
                       "ещё 2 замера, а в итоге пишет, какая метрика решила и с какой погрешностью.",
                       "One unlucky run no longer means \u201cworse\u201d: if things look worse after the changes, "
                       "OptimaX takes 2 more runs, and the summary says which metric decided and its error."),
    "wn.753.laptop": ("Ноутбук із двома відеокартами: OptimaX сама виставляє собі «Високу продуктивність» у "
                      "налаштуваннях «Графіка» Windows, тож GPU-тест працює на дискретній карті. Відкат — у «Резервних "
                      "копіях».",
                      "Ноутбук с двумя видеокартами: OptimaX сама выставляет себе «Высокую производительность» в "
                      "настройках «Графика» Windows, так что GPU-тест работает на дискретной карте. Откат — в "
                      "«Резервных копиях».",
                      "Laptop with two GPUs: OptimaX sets High performance for itself in the Windows Graphics "
                      "setting, so the GPU test runs on the discrete card. Revert it under Backups."),
    "wn.753.setup": ("Портативної версії більше немає: OptimaX ставиться й оновлюється лише інсталятором — так GPU-тест "
                     "не ламається, якщо файл перемістили, а підмінити його іншій програмі неможливо.",
                     "Портативной версии больше нет: OptimaX ставится и обновляется только инсталлятором — так GPU-тест "
                     "не ломается, если файл переместили, а подменить его другой программе невозможно.",
                     "The portable version is gone: OptimaX is installed and updated only with the installer, so the "
                     "GPU test doesn't break when the file is moved and no other program can swap it."),
    "wn.753.log": ("Журнал «Розумної оптимізації» докладніший і зберігається у файл, а кнопка «Копіювати журнал» "
                   "допоможе надіслати його розробнику.",
                   "Журнал «Умной оптимизации» подробнее и сохраняется в файл, а кнопка «Копировать журнал» поможет "
                   "отправить его разработчику.",
                   "The Smart optimization log is more detailed and is also saved to a file; the Copy log button "
                   "makes it easy to send to the developer."),
    # ── «Що нового» 7.5.2 ──
    "wn.752.snow": ("Узимку у вікні OptimaX падає легкий сніг. Під час гри він на паузі й процесор не навантажує, а "
                    "вимкнути його можна в «Налаштування → Вигляд».",
                    "Зимой в окне OptimaX идёт лёгкий снег. Во время игры он на паузе и процессор не нагружает, а "
                    "выключить его можно в «Настройки → Вид».",
                    "Light snow falls in the OptimaX window in winter. It pauses during games and doesn't load the "
                    "CPU; turn it off in Settings → Appearance."),
    "wn.752.smart": ("«Розумна оптимізація» на відеокартах AMD доходить до кінця: зміна, яка вже діяла в системі, "
                     "більше не зупиняє пошук шкоди помилкою (звіт із Radeon RX 6400).",
                     "«Умная оптимизация» на видеокартах AMD доходит до конца: изменение, которое уже действовало в "
                     "системе, больше не останавливает поиск вреда ошибкой (отчёт с Radeon RX 6400).",
                     "Smart optimization now finishes on AMD graphics: a change that was already in effect no longer "
                     "stops the harm search with an error (reported on a Radeon RX 6400)."),
    "wn.752.keys": ("Тест клавіатури показує натиснуту клавішу на її місці: Home, End, PgUp, PgDn, Ins, Del, "
                    "стрілки, правий Ctrl і Alt більше не підсвічують цифровий блок і ліві клавіші.",
                    "Тест клавиатуры показывает нажатую клавишу на её месте: Home, End, PgUp, PgDn, Ins, Del, "
                    "стрелки, правый Ctrl и Alt больше не подсвечивают цифровой блок и левые клавиши.",
                    "The keyboard test lights the key you pressed: Home, End, PgUp, PgDn, Ins, Del, the arrows and "
                    "right Ctrl and Alt no longer light the numpad or the left-hand keys."),
    "wn.752.mouse": ("Миші з бездротовим приймачем, який першим називає себе клавіатурою (VXE R1 SE+ та інші ATK / "
                     "VXE), тепер у розділі «Миша», а не серед клавіатур.",
                     "Мыши с беспроводным приёмником, который первым называет себя клавиатурой (VXE R1 SE+ и другие "
                     "ATK / VXE), теперь в разделе «Мышь», а не среди клавиатур.",
                     "Mice whose wireless receiver reports a keyboard first (VXE R1 SE+ and other ATK / VXE mice) now "
                     "show up under Mouse instead of among keyboards."),
    "wn.752.driver": ("«Перевірка збірки» більше не радить оновити драйвер відеокарти лише через його дату — лише "
                      "коли драйвера немає зовсім.",
                      "«Проверка сборки» больше не советует обновить драйвер видеокарты только из-за его даты — лишь "
                      "когда драйвера нет совсем.",
                      "The build check no longer suggests updating the graphics driver just because of its date — only "
                      "when there is no driver at all."),

    # ── «Що нового» 7.5.1 ──
    "wn.751.ryzen": ("AMD Ryzen: OptimaX сама розпізнає процесор і підбирає зміни під нього — лишає «Збалансований» "
                     "план і паркування ядер, не забороняє простій. На Ryzen (зокрема 9800X3D) Ultimate Performance "
                     "і ці зміни забирали буст і робили кадри рваними. Якщо вони вже діють, «Перевірка збірки» "
                     "підкаже відкотити.",
                     "AMD Ryzen: OptimaX сама распознаёт процессор и подбирает изменения под него — оставляет "
                     "«Сбалансированный» план и парковку ядер, не запрещает простой. На Ryzen (в том числе 9800X3D) "
                     "Ultimate Performance и эти изменения отнимали буст и делали кадры рваными. Если они уже "
                     "действуют, «Проверка сборки» подскажет откатить.",
                     "AMD Ryzen: OptimaX now recognises the CPU and tunes for it — it keeps the Balanced plan and core "
                     "parking and doesn't block idle. On Ryzen (including the 9800X3D) Ultimate Performance and these "
                     "changes cost boost clock and hurt frame pacing. If they're already applied, Build check will "
                     "suggest rolling them back."),
    "wn.751.safe": ("Стрес-тести тепер завершуються разом з OptimaX: якщо програму закрили чи вона впала посеред "
                    "тесту, навантаження не триває без контролю температури. Тест відеокарти в «Бенчмарках» сам "
                    "зупиняється при перегріві.",
                    "Стресс-тесты теперь завершаются вместе с OptimaX: если программу закрыли или она упала посреди "
                    "теста, нагрузка не продолжается без контроля температуры. Тест видеокарты в «Бенчмарках» сам "
                    "останавливается при перегреве.",
                    "Stress tests now end together with OptimaX: if the app is closed or crashes mid-test, the load "
                    "doesn't keep running without temperature control. The GPU test in Benchmarks stops by itself "
                    "on overheating."),
    "wn.751.honest": ("Чесніші результати: тест не показує «пройдено», якщо не стартував, його зупинили чи навантаження "
                      "йшло не на ігрову карту; «Розумна оптимізація» зупиняється, якщо відкат для заміру не вдався, "
                      "і не плутає роботу від батареї з роботою від мережі.",
                      "Честнее результаты: тест не показывает «пройдено», если не стартовал, его остановили или "
                      "нагрузка шла не на игровую карту; «Умная оптимизация» останавливается, если откат для замера "
                      "не удался, и не путает работу от батареи с работой от сети.",
                      "More honest results: a test no longer shows PASS if it didn't start, was stopped, or loaded "
                      "the wrong GPU; Smart optimization stops if a rollback for a measurement failed and no longer "
                      "mixes battery and AC measurements."),
    "wn.751.hw": ("Залізо: відеокарта без драйвера більше не зникає (OptimaX підкаже встановити драйвер), ПК з ДБЖ не "
                  "вважається ноутбуком, Intel Arc Pro — дискретна карта, Ryzen 1700X/2700X і Threadripper показують "
                  "справжню температуру. Андервольт NVIDIA більше не діє як розгін.",
                  "Железо: видеокарта без драйвера больше не пропадает (OptimaX подскажет установить драйвер), ПК с "
                  "ИБП не считается ноутбуком, Intel Arc Pro — дискретная карта, Ryzen 1700X/2700X и Threadripper "
                  "показывают настоящую температуру. Андервольт NVIDIA больше не работает как разгон.",
                  "Hardware: a GPU without a driver no longer disappears (OptimaX suggests installing one), a PC with "
                  "a UPS isn't treated as a laptop, Intel Arc Pro is a discrete card, Ryzen 1700X/2700X and "
                  "Threadripper show the real temperature. NVIDIA undervolting no longer acts as an overclock."),
    "wn.751.smooth": ("Плавніше в іграх: заміри процесів, очищення пам'яті й збереження довгих сесій оверлея — у фоні. "
                      "Вікно вміщається на екранах 1366×768 і консолях, а DNS блокувальника реклами повертається "
                      "повністю, разом з IPv6.",
                      "Плавнее в играх: замеры процессов, очистка памяти и сохранение длинных сессий оверлея — в фоне. "
                      "Окно помещается на экранах 1366×768 и консолях, а DNS блокировщика рекламы возвращается "
                      "полностью, вместе с IPv6.",
                      "Smoother in games: process sampling, memory cleanup and saving long overlay sessions run in the "
                      "background. The window fits 1366×768 screens and handhelds, and the ad blocker's DNS is "
                      "restored fully, including IPv6."),

    # ── «Що нового» 7.5.0 ──
    "wn.750.gpu": ("«Розумна оптимізація» більше не міряє вбудовану графіку замість ігрової карти: на ноутбуках з "
                   "двома відеокартами й ПК з майнінговою картою OptimaX сама знаходить ігрову, а якщо треба — "
                   "пропонує Mesa чи «Високу продуктивність» Windows.",
                   "«Умная оптимизация» больше не меряет встроенную графику вместо игровой карты: на ноутбуках с "
                   "двумя видеокартами и ПК с майнинговой картой OptimaX сама находит игровую, а если нужно — "
                   "предлагает Mesa или «Высокую производительность» Windows.",
                   "Smart Optimization no longer measures the integrated GPU instead of the gaming card: on laptops "
                   "with two GPUs and PCs with a mining card OptimaX finds the gaming one itself and, if needed, "
                   "offers Mesa or Windows High performance."),
    "wn.750.ac": ("«Діагностика» → «Готовність до античитів»: чи пустять FACEIT, Vanguard, RICOCHET, EA Javelin, "
                  "EasyAntiCheat і BattlEye гру — Secure Boot, TPM 2.0, VBS, IOMMU, тестовий режим — і що зробити.",
                  "«Диагностика» → «Готовность к античитам»: пустят ли FACEIT, Vanguard, RICOCHET, EA Javelin, "
                  "EasyAntiCheat и BattlEye игру — Secure Boot, TPM 2.0, VBS, IOMMU, тестовый режим — и что сделать.",
                  "Diagnostics → Anti-cheat readiness: will FACEIT, Vanguard, RICOCHET, EA Javelin, EasyAntiCheat and "
                  "BattlEye let a game run — Secure Boot, TPM 2.0, VBS, IOMMU, test mode — and what to do."),
    "wn.750.stab": ("Hardware Center → «Стрес-тести» → «Профілі стабільності»: «Швидкий» 15 хв, «Стандарт» 1 год, "
                    "«Нічний» 8 год — процесор, пам'ять, відеокарта й відеопам'ять одним запуском, з хвилиною першої "
                    "помилки й перевіркою WHEA.",
                    "Hardware Center → «Стресс-тесты» → «Профили стабильности»: «Быстрый» 15 мин, «Стандарт» 1 ч, "
                    "«Ночной» 8 ч — процессор, память, видеокарта и видеопамять одним запуском, с минутой первой "
                    "ошибки и проверкой WHEA.",
                    "Hardware Center → Stress tests → Stability profiles: Quick 15 min, Standard 1 h, Overnight 8 h — "
                    "CPU, RAM, GPU and video memory in one run, with the minute of the first error and a WHEA check."),
    "wn.750.nv": ("«Бібліотека» → гра → «Драйвер NVIDIA»: режим живлення, низька затримка, обмежувач кадрів, VSync і "
                  "фільтрація текстур для кожної гри — як NVIDIA Profile Inspector, але з повним відкатом.",
                  "«Библиотека» → игра → «Драйвер NVIDIA»: режим питания, низкая задержка, ограничитель кадров, VSync и "
                  "фильтрация текстур для каждой игры — как NVIDIA Profile Inspector, но с полным откатом.",
                  "Library → game → NVIDIA driver: power mode, low latency, frame limiter, VSync and texture filtering "
                  "per game — like NVIDIA Profile Inspector, but fully reversible."),
    "stb.early": ("тест закінчився сам задовго до кінця фази", "тест закончился сам задолго до конца фазы",
                  "the test ended on its own long before the phase did"),
    "stb.f.whea_err": ("Журнал апаратних помилок WHEA прочитати не вдалося ({err}) — про WHEA нічого не кажемо.",
                       "Журнал аппаратных ошибок WHEA прочитать не удалось ({err}) — о WHEA ничего не говорим.",
                       "The WHEA hardware error log could not be read ({err}) — nothing is said about WHEA."),
    "stb.busy": ("Інший стрес-тест або профіль стабільності вже йде — дочекайтеся його або зупиніть.",
                 "Другой стресс-тест или профиль стабильности уже идёт — дождитесь его или остановите.",
                 "Another stress test or stability profile is running — wait for it or stop it."),
    "nvp.ambiguous": ("цей exe є в кількох профілях драйвера", "этот exe есть в нескольких профилях драйвера",
                      "this exe is in several driver profiles"),
    "nvp.moved_apply": ("  ✗ Гру перенесли в інший профіль драйвера, а попередні зміни OptimaX — у «{prof}». "
                        "Спершу «Повернути як було», потім змініть знову.",
                        "  ✗ Игру перенесли в другой профиль драйвера, а прежние изменения OptimaX — в «{prof}». "
                        "Сначала «Вернуть как было», затем измените снова.",
                        "  ✗ The game moved to another driver profile while OptimaX's earlier changes are in "
                        "“{prof}”. Restore first, then change again."),
    "nvp.moved": ("профіль «{prof}» тепер називається «{now}» (чи гру перенесли) — значення OptimaX могли там "
                  "лишитися; поверніть їх у NVIDIA Profile Inspector або перейменуйте профіль назад",
                  "профиль «{prof}» теперь называется «{now}» (или игру перенесли) — значения OptimaX могли там "
                  "остаться; верните их в NVIDIA Profile Inspector или переименуйте профиль обратно",
                  "profile “{prof}” is now “{now}” (or the game was moved) — OptimaX values may remain there; "
                  "restore them in NVIDIA Profile Inspector or rename the profile back"),
    "nvp.reading": ("Читаю профіль драйвера…", "Читаю профиль драйвера…", "Reading the driver profile…"),

    # ── сніг узимку (7.5.2) ──
    "set.snow": ("Сніг узимку", "Снег зимой", "Snow in winter"),
    "set.snow.d": ("Легкий сніг у вікні з грудня по лютий. Стоїть на паузі, коли OptimaX згорнута чи неактивна (і під "
                   "час гри), і вимикається разом із «Плавними анімаціями».",
                   "Лёгкий снег в окне с декабря по февраль. Стоит на паузе, когда OptimaX свёрнута или неактивна "
                   "(и во время игры), и выключается вместе с «Плавными анимациями».",
                   "Light snow in the window from December to February. Pauses while OptimaX is minimized or inactive "
                   "(and during games) and turns off together with Smooth animations."),
    # ── 7.5.3: розумна оптимізація не зупиняється через одну зміну; детальніший журнал ──
    "e.kv_now": ("  · {param}: потрібно {want}, а в рядку зараз: {now}",
                 "  · {param}: нужно {want}, а в строке сейчас: {now}",
                 "  · {param}: expected {want}, the string now reads: {now}"),
    "e.kv_undo": ("{param}: після відкату мало бути {want}, а в рядку зараз: {now}",
                  "{param}: после отката должно быть {want}, а в строке сейчас: {now}",
                  "{param}: expected {want} after the rollback, the string now reads: {now}"),
    "sm.skip_undo": ("[!] {title}: не вдалося тимчасово відкотити — лишається застосованою, у пошуку далі не бере "
                     "участі",
                     "[!] {title}: не удалось временно откатить — остаётся применённым, в поиске дальше не "
                     "участвует",
                     "[!] {title}: couldn't be rolled back temporarily — stays applied and is left out of the search"),
    "sm.skip_apply": ("[!] {title}: не вдалося повернути — лишається відкоченою. Застосуйте її знову на сторінці "
                      "«Оптимізація».",
                      "[!] {title}: не удалось вернуть — остаётся откаченным. Примените его снова на странице "
                      "«Оптимизация».",
                      "[!] {title}: couldn't be re-applied — stays rolled back. Apply it again on the Optimize "
                      "page."),
    "sm.skipped": ("Не перевірено (не вдалося відкотити чи повернути): {items}",
                   "Не проверено (не удалось откатить или вернуть): {items}",
                   "Not tested (couldn't be rolled back or re-applied): {items}"),
    "sm.skipped_log": ("[i] Не перевірено змін: {n} — причина в рядках «⚠» і «[!]» вище",
                       "[i] Не проверено изменений: {n} — причина в строках «⚠» и «[!]» выше",
                       "[i] Changes not tested: {n} — see the «⚠» and «[!]» lines above for the reason"),
    "sm.other_user": ("[!] OptimaX працює від імені «{proc}», а в Windows увійшов «{sess}». Зміни для поточного "
                      "користувача (ігри у вікні, Game Bar, миша) потрапляють у профіль «{proc}».",
                      "[!] OptimaX работает от имени «{proc}», а в Windows вошёл «{sess}». Изменения для текущего "
                      "пользователя (игры в окне, Game Bar, мышь) попадают в профиль «{proc}».",
                      "[!] OptimaX runs as «{proc}», but «{sess}» is signed in to Windows. Per-user changes "
                      "(windowed games, Game Bar, mouse) go to the «{proc}» profile."),
    "sm.diag": ("[i] OptimaX {v} · Windows {build} · {gpu}", "[i] OptimaX {v} · Windows {build} · {gpu}",
                "[i] OptimaX {v} · Windows {build} · {gpu}"),
    "sm.copy_log": ("Копіювати журнал", "Копировать журнал", "Copy log"),
    "sm.copied": ("Журнал скопійовано — вставте його в повідомлення розробнику",
                  "Журнал скопирован — вставьте его в сообщение разработчику",
                  "Log copied — paste it into a message to the developer"),
    # 7.5.3: контрольні заміри, коли «після» гірше; метрика вердикту; перелік відеокарт
    "sm.m.recheck": ("Контрольний замір ({n} з 2)", "Контрольный замер ({n} из 2)", "Control run ({n} of 2)"),
    "sm.ev_recheck": ("  · після змін гірше (FPS {avg}%, 1% low {low1}%) — ще 2 заміри, щоб відрізнити це від "
                      "випадковості",
                      "  · после изменений хуже (FPS {avg}%, 1% low {low1}%) — ещё 2 замера, чтобы отличить это от "
                      "случайности",
                      "  · worse after the changes (FPS {avg}%, 1% low {low1}%) — 2 more runs to tell it from "
                      "chance"),
    "sm.ev_recheck_ok": ("  · контрольні заміри погіршення не підтвердили — це був розкид між замірами",
                         "  · контрольные замеры ухудшение не подтвердили — это был разброс между замерами",
                         "  · the control runs didn't confirm the drop — it was run-to-run spread"),
    "sm.margin_low1": ("Вирішив 1% low: {d}% при його похибці ±{m}% (похибка середнього FPS ±{ma}%; заміри: {nb} до, "
                       "{na} після).",
                       "Решил 1% low: {d}% при его погрешности ±{m}% (погрешность среднего FPS ±{ma}%; замеры: {nb} "
                       "до, {na} после).",
                       "Decided by 1% low: {d}% with its error ±{m}% (average FPS error ±{ma}%; {nb} runs before, "
                       "{na} after)."),
    "gb.exe_missing": ("файл OptimaX не знайдено там, звідки її запущено ({path}): його перемістили, перейменували чи "
                       "забрав антивірус. Перезапустіть OptimaX",
                       "файл OptimaX не найден там, откуда её запустили ({path}): его переместили, переименовали или "
                       "забрал антивирус. Перезапустите OptimaX",
                       "the OptimaX file is no longer where it was started from ({path}): it was moved, renamed or "
                       "taken by antivirus. Restart OptimaX"),
    "gs.auto_on": ("Ноутбук із двома відеокартами: OptimaX тепер працює на {gpu} («Висока продуктивність» у "
                   "налаштуваннях «Графіка» Windows). Відкотити можна в «Резервних копіях».",
                   "Ноутбук с двумя видеокартами: OptimaX теперь работает на {gpu} («Высокая производительность» в "
                   "настройках «Графика» Windows). Откатить можно в «Резервных копиях».",
                   "Laptop with two GPUs: OptimaX now runs on the {gpu} (High performance in the Windows Graphics "
                   "setting). You can revert it under Backups."),
    "gs.auto_fail": ("Не вдалося виставити OptimaX «Високу продуктивність» — подробиці в журналі.",
                     "Не удалось выставить OptimaX «Высокую производительность» — подробности в журнале.",
                     "Couldn't set High performance for OptimaX — see the log for details."),
    "sm.gpu_probe_err": ("[!] Перелік відеокарт не отримано: {err}", "[!] Список видеокарт не получен: {err}",
                         "[!] Couldn't get the list of graphics cards: {err}"),
    "sm.log_file": ("[i] Журнал зберігається й у файл: {path}", "[i] Журнал сохраняется и в файл: {path}",
                    "[i] The log is also saved to: {path}"),
}
