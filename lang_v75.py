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
    "ac.summary": ("Готово: {ok}, щось заважає: {bad}. Встановлено в системі: {inst}. Перевірено {when}.",
                   "Готово: {ok}, что-то мешает: {bad}. Установлено в системе: {inst}. Проверено {when}.",
                   "Ready: {ok}, something blocks: {bad}. Installed on this PC: {inst}. Checked {when}."),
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
    "stb.wrong_gpu": ("стрес малювала {gpu}, а не ігрова карта", "стресс рисовала {gpu}, а не игровая карта",
                     "the stress test ran on {gpu}, not the gaming card"),
}
