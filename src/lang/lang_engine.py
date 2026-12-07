"""OptimaX — переклади ядра: журнал виконання, режим гри, сумісність, профілі, дії, перевірка збірки."""

STRINGS = {
    # ── журнал виконання ──
    "e.svc_missing": ("  · служба {name}: не знайдена, пропуск", "  · служба {name}: не найдена, пропуск",
                      "  · service {name}: not found, skipped"),
    "e.tasks_disabled": ("  · вимкнено задач: {n}", "  · отключено задач: {n}", "  · tasks disabled: {n}"),
    "e.slow": ("  ⚠ повільна команда, йдемо далі: {cmd}", "  ⚠ медленная команда, идём дальше: {cmd}",
               "  ⚠ slow command, moving on: {cmd}"),
    "e.skipped": ("  · пропущено ({why}): {cmd}", "  · пропущено ({why}): {cmd}", "  · skipped ({why}): {cmd}"),
    "e.code": ("код {rc}", "код {rc}", "code {rc}"),
    "e.pw_na": ("  · параметр живлення {setting} недоступний на цій системі",
                "  · параметр питания {setting} недоступен на этой системе",
                "  · power setting {setting} is not available on this system"),
    "e.plan_fallback": ("  ⚠ Ultimate Performance недоступний — вмикаємо «Висока продуктивність»",
                        "  ⚠ Ultimate Performance недоступен — включаем «Высокая производительность»",
                        "  ⚠ Ultimate Performance is unavailable — using High performance"),
    "e.plan_fail": ("  ⚠ не вдалося увімкнути план: {msg}", "  ⚠ не удалось включить план: {msg}",
                    "  ⚠ could not activate the plan: {msg}"),
    "e.plan_active": ("  · активний план {guid}", "  · активен план {guid}", "  · active plan {guid}"),
    "e.timer_ok": ("  · таймер 0.5 мс увімкнено (діє, поки OptimaX працює)",
                   "  · таймер 0.5 мс включён (действует, пока OptimaX работает)",
                   "  · 0.5 ms timer is on (works while OptimaX is running)"),
    "e.timer_fail": ("  ⚠ таймер 0.5 мс недоступний на цьому залізі", "  ⚠ таймер 0.5 мс недоступен на этом железе",
                     "  ⚠ 0.5 ms timer is not supported on this hardware"),
    "e.pf_manual": ("  · розмір файла підкачки заданий вручну — OptimaX його не змінює",
                    "  · размер файла подкачки задан вручную — OptimaX его не меняет",
                    "  · the page file size is set manually — OptimaX leaves it as it is"),
    "e.journal_stale": ("  ⚠ Відкат виконано, але журнал не записався ({err}). Після перезапуску OptimaX може "
                        "показати цей пункт знову.",
                        "  ⚠ Откат выполнен, но журнал не записался ({err}). После перезапуска OptimaX может "
                        "показать этот пункт снова.",
                        "  ⚠ The rollback was done, but the journal could not be saved ({err}). OptimaX may show "
                        "this item again after a restart."),
    "e.tamper": ("  ⚠ «Захист від підробки» може блокувати вимкнення — вимкніть його в «Безпека Windows»",
                 "  ⚠ «Защита от подделки» может блокировать отключение — выключите её в «Безопасность Windows»",
                 "  ⚠ Tamper Protection may block this — turn it off in Windows Security"),
    "e.od_winget": ("  · видалено через winget", "  · удалено через winget", "  · removed with winget"),
    "e.od_classic": ("  · winget недоступний — класичний деінсталятор", "  · winget недоступен — классический деинсталлятор",
                     "  · winget unavailable — using the classic uninstaller"),
    "e.ifaces": ("  · мережевих інтерфейсів: {n}", "  · сетевых интерфейсов: {n}", "  · network interfaces: {n}"),
    "e.nic_done": ("  · змінено налаштувань адаптерів: {n}", "  · изменено настроек адаптеров: {n}",
                   "  · adapter settings changed: {n}"),
    "e.no_priv": ("  ⚠ немає привілею {p} — потрібен запуск від адміністратора",
                  "  ⚠ нет привилегии {p} — нужен запуск от администратора",
                  "  ⚠ missing privilege {p} — run as administrator"),
    "e.ram_freed": ("  · вільно пам'яті: {a} → {b} ГБ", "  · свободно памяти: {a} → {b} ГБ", "  · free memory: {a} → {b} GB"),
    "e.nt_fail": ("  ⚠ NtSetSystemInformation повернув {codes}", "  ⚠ NtSetSystemInformation вернул {codes}",
                  "  ⚠ NtSetSystemInformation returned {codes}"),
    "e.chkdsk": ("  · перевірку диска заплановано на наступне завантаження",
                 "  · проверка диска запланирована на следующую загрузку",
                 "  · disk check scheduled for the next restart"),
    "e.devices_ok": ("  · усі пристрої працюють коректно", "  · все устройства работают корректно",
                     "  · all devices are working properly"),
    "e.wu_cache": ("  · кеш Центру оновлення", "  · кэш Центра обновления", "  · Windows Update cache"),
    "e.edge_cache": ("  · кеш Edge", "  · кэш Edge", "  · Edge cache"),
    "e.winsxs": ("  · WinSxS: DISM /StartComponentCleanup — від кількох хвилин до години, можна зупинити будь-коли",
                 "  · WinSxS: DISM /StartComponentCleanup — от нескольких минут до часа, можно остановить в любой момент",
                 "  · WinSxS: DISM /StartComponentCleanup — a few minutes to an hour, you can stop it any time"),
    "e.hib_off_already": ("  · гібернацію вже вимкнено — нічого не змінюю", "  · гибернация уже отключена — ничего не меняю",
                          "  · hibernation is already off, nothing to change"),
    "e.freed_mb": ("  · звільнено ≈ {mb} МБ", "  · освобождено ≈ {mb} МБ", "  · freed ≈ {mb} MB"),
    "e.timeout_pkg": ("  ⚠ тайм-аут, {pkg} пропущено", "  ⚠ тайм-аут, {pkg} пропущен", "  ⚠ timeout, {pkg} skipped"),
    "e.appx_missing": ("не встановлено", "не установлено", "not installed"),
    "e.win11_only": ("  · пропущено: параметр лише для Windows 11", "  · пропущено: параметр только для Windows 11",
                     "  · skipped: Windows 11 only"),
    "e.blocked": ("  · пропущено: {reason}", "  · пропущено: {reason}", "  · skipped: {reason}"),
    "e.done": ("  ✓ готово", "  ✓ готово", "  ✓ done"),
    "e.done_reboot": ("  ✓ готово (потрібне перезавантаження)", "  ✓ готово (нужна перезагрузка)", "  ✓ done (restart required)"),
    "e.err": ("  ✗ {err}", "  ✗ {err}", "  ✗ {err}"),
    "e.stopped": ("\n⚠ Зупинено користувачем", "\n⚠ Остановлено пользователем", "\n⚠ Stopped by user"),
    "e.header_run": ("застосування змін", "применение изменений", "applying changes"),
    "e.preview": (" ПЕРЕГЛЯД: команди не виконуються, система не змінюється",
                  " ПРЕДПРОСМОТР: команды не выполняются, система не меняется",
                  " PREVIEW: commands are not executed, the system is not changed"),
    "e.rp_step": ("Точка відновлення", "Точка восстановления", "Restore point"),
    "e.finished": ("Готово", "Готово", "Done"),
    "e.summary": ("Готово: успішно {ok}", "Готово: успешно {ok}", "Done: {ok} succeeded"),
    "e.summary_fail": (", з помилками {fail}", ", с ошибками {fail}", ", {fail} with errors"),
    # 6.14: третій результат оптимізації — «частково»
    "e.summary_partial": (", частково {n}", ", частично {n}", ", {n} partly"),
    # 6.14: уже діє в системі (зроблено вручну чи іншою програмою) — нічого не змінюємо
    "e.already": ("  ✓ вже застосовано — нічого не змінюю", "  ✓ уже применено — ничего не меняю",
                  "  ✓ already applied, nothing to change"),
    "e.summary_already": (", вже застосовано раніше {n}", ", уже было применено {n}", ", {n} already applied"),
    "e.done_partial": ("  ⚠ частково: не вдалося кроків — {n} (подробиці вище)",
                       "  ⚠ частично: не удалось шагов — {n} (подробности выше)",
                       "  ⚠ partly: {n} step(s) failed (details above)"),
    "e.not_applied": ("  ✗ не застосовано: жоден крок не вдався", "  ✗ не применено: ни один шаг не удался",
                      "  ✗ not applied: no step succeeded"),
    "e.svc_fail": ("  ✗ службу {name} не змінено ({why})", "  ✗ служба {name} не изменена ({why})",
                   "  ✗ service {name} not changed ({why})"),
    "e.reg_verify": ("  ✗ після запису значення не те: {path} \\ {name}", "  ✗ после записи значение не то: {path} \\ {name}",
                     "  ✗ value is wrong after writing: {path} \\ {name}"),
    "e.copilot_app": ("  ⚠ Copilot лишився: на цій збірці Windows це окрема програма (Microsoft.Copilot), і політика її "
                      "не вимикає. Щоб прибрати його, видаліть програму: «Оптимізація» → «Вбудовані додатки» → «Видалити "
                      "додаток Copilot».",
                      "  ⚠ Copilot остался: на этой сборке Windows это отдельная программа (Microsoft.Copilot), и "
                      "политика её не отключает. Чтобы убрать его, удалите программу: «Оптимизация» → «Встроенные "
                      "приложения» → «Удалить приложение Copilot».",
                      "  ⚠ Copilot is still there: on this Windows build it is a separate app (Microsoft.Copilot) that the "
                      "policy does not turn off. To get rid of it, remove the app: Optimize → Built-in apps → Remove the "
                      "Copilot app."),
    "e.summary_skip": (", пропущено як невідповідні вашому ПК: {n}", ", пропущено как неподходящие вашему ПК: {n}",
                       ", {n} skipped as unsuitable for this PC"),
    "e.summary_reboot": (". Для частини змін потрібне перезавантаження.", ". Для части изменений нужна перезагрузка.",
                         ". Some changes need a restart."),
    "e.integrity": ("Перевірка цілісності системи", "Проверка целостности системы", "System integrity check"),
    "e.sfc_ok": ("  ✓ SFC завершено", "  ✓ SFC завершён", "  ✓ SFC finished"),
    "e.sfc_warn": ("  ⚠ SFC завершився з попередженнями", "  ⚠ SFC завершился с предупреждениями",
                   "  ⚠ SFC finished with warnings"),
    "e.dism_ok": ("  ✓ DISM завершено", "  ✓ DISM завершён", "  ✓ DISM finished"),
    "e.dism_warn": ("  ⚠ DISM завершився з попередженнями", "  ⚠ DISM завершился с предупреждениями",
                    "  ⚠ DISM finished with warnings"),
    "e.disk_warn": ("  ⚠ оптимізація диска завершилася з попередженнями", "  ⚠ оптимизация диска завершилась с предупреждениями",
                    "  ⚠ drive optimization finished with warnings"),
    "e.undone": ("  ✓ повернуто", "  ✓ возвращено", "  ✓ reverted"),
    "e.no_undo": ("  · у журналі немає даних для відкату", "  · в журнале нет данных для отката",
                  "  · nothing to revert in the journal"),
    "e.undone_total": ("\nПовернуто змін: {n}", "\nВозвращено изменений: {n}", "\nChanges reverted: {n}"),
    "e.defaults": ("  ✓ повернуто значення Windows за замовчуванням", "  ✓ возвращены значения Windows по умолчанию",
                   "  ✓ Windows defaults restored"),
    "e.nothing": ("  · нічого відкочувати", "  · нечего откатывать", "  · nothing to revert"),
    "e.rp": ("[►] Точка відновлення системи", "[►] Точка восстановления системы", "[►] System restore point"),
    "e.rp_ok": ("  ✓ точку відновлення створено", "  ✓ точка восстановления создана", "  ✓ restore point created"),
    "e.rp_fail": ("  ⚠ не вдалося підтвердити створення точки — перевірте, що захист системи увімкнено для диска C:",
                  "  ⚠ не удалось подтвердить создание точки — проверьте, что защита системы включена для диска C:",
                  "  ⚠ could not confirm the restore point — make sure System Protection is on for drive C:"),
    "e.net_reset_note": ("  · Winsock повністю застосується після перезавантаження",
                         "  · Winsock полностью применится после перезагрузки", "  · Winsock fully applies after a restart"),
    "e.killed": ("  · завершено процесів: {n}", "  · завершено процессов: {n}", "  · processes closed: {n}"),
    "e.cache_files": ("  · видалено файлів кешу: {n}", "  · удалено файлов кэша: {n}", "  · cache files removed: {n}"),
    "e.stream_stop": ("  ⚠ процес перервано", "  ⚠ процесс прерван", "  ⚠ process interrupted"),
    "e.stream_fail": ("  ✗ не вдалося запустити: {err}", "  ✗ не удалось запустить: {err}", "  ✗ could not start: {err}"),

    # ── режим гри ──
    "g.boost_on": ("[⚡] Увімкнення режиму гри", "[⚡] Включение игрового режима", "[⚡] Turning game mode on"),
    "g.boost_off": ("[⚡] Вимкнення режиму гри", "[⚡] Выключение игрового режима", "[⚡] Turning game mode off"),
    "g.plan": ("  · план живлення: максимальна продуктивність", "  · план питания: максимальная производительность",
               "  · power plan: maximum performance"),
    "g.services": ("  · тимчасово зупинено служб: {n}", "  · временно остановлено служб: {n}",
                   "  · services paused: {n}"),
    "g.killed": ("  · закрито фонових програм: {n}", "  · закрыто фоновых программ: {n}", "  · background apps closed: {n}"),
    "g.deferred": ("  · служби, фонові програми й кеш пам'яті — через {s} с, коли гра завантажиться",
                   "  · службы, фоновые программы и кэш памяти — через {s} с, когда игра загрузится",
                   "  · services, background apps and memory cache — in {s} s, once the game has loaded"),
    "g.weak_skip": ("  · служби, фонові програми й кеш пам'яті не чіпаємо: процесор на 4 потоки, посеред гри "
                    "це дає фриз",
                    "  · службы, фоновые программы и кэш памяти не трогаем: процессор на 4 потока, посреди игры это "
                    "даёт фриз",
                    "  · services, background apps and memory cache left alone: a 4-thread CPU stutters if they're "
                    "touched mid-game"),
    "g.purge_skip": ("  · кеш пам'яті не чіпаємо: вільно {mb} МБ — Windows і так віддасть його грі",
                     "  · кэш памяти не трогаем: свободно {mb} МБ — Windows и так отдаст его игре",
                     "  · memory cache left alone: {mb} MB free — Windows hands it to the game anyway"),
    "g.purged": ("  · кешовану пам'ять очищено", "  · кэшированная память очищена", "  · cached memory cleared"),
    "g.timer": ("  · таймер 0.5 мс", "  · таймер 0.5 мс", "  · 0.5 ms timer"),
    "g.restored": ("  ✓ усе повернуто як було", "  ✓ всё возвращено как было", "  ✓ everything is back as it was"),

    # ── пояснення до оптимізацій ──
    "b.reboot": ("перезавантаження", "перезагрузка", "restart"),
    "b.relogin": ("перезахід у систему", "перезаход в систему", "sign out and in"),
    "b.long": ("довго", "долго", "takes time"),
    "risk.danger": ("небезпечно", "опасно", "risky"),
    "risk.removes": ("видаляє програму", "удаляет программу", "removes the app"),
    "risk.irrev": ("незворотно", "необратимо", "irreversible"),
    "risk.xbox": ("зламає вхід в Xbox-ігри", "сломает вход в Xbox-игры", "breaks Xbox game sign-in"),
    "risk.fps": ("може знизити FPS", "может снизить FPS", "may lower FPS"),
    "risk.security": ("знижує захист", "снижает защиту", "lowers security"),
    # 6.9: зміни, які OptimaX більше не пропонує (застосовані раніше лишаються в журналі й відкочуються)
    "b.retired": ("прибрано в 6.9", "убрано в 6.9", "removed in 6.9"),
    "retired.na": ("Прибрано з OptimaX у 6.9 — застосовану раніше можна лише відкотити.",
                   "Убрано из OptimaX в 6.9 — применённое ранее можно только откатить.",
                   "Removed from OptimaX in 6.9 — if applied earlier, it can only be rolled back."),
    "retired.note": ("З версії 6.9 OptimaX цю зміну не пропонує: {why} Якщо вона застосована, її можна відкотити до "
                     "вашого початкового значення в «Резервних копіях».",
                     "С версии 6.9 OptimaX это изменение не предлагает: {why} Если оно применено, его можно откатить "
                     "к вашему исходному значению в «Резервных копиях».",
                     "Since 6.9 OptimaX no longer offers this change: {why} If it's applied, you can roll it back to "
                     "your original value in Backups."),
    "retired.dup": ("вона повторювала «Пріоритет активного вікна» й «Віддати ресурси іграм», а дві зміни одного "
                    "значення плутали відкат.",
                    "оно повторяло «Приоритет активного окна» и «Отдать ресурсы играм», а два изменения одного "
                    "значения путали откат.",
                    "it duplicated Foreground window priority and Give resources to games, and two changes to the same "
                    "value confused rollback."),
    "retired.legacy": ("IoPageLockLimit — параметр часів Windows XP, сучасна Windows його не читає.",
                       "IoPageLockLimit — параметр времён Windows XP, современная Windows его не читает.",
                       "IoPageLockLimit dates back to Windows XP; modern Windows ignores it."),
    "retired.defender": ("сучасна Windows ігнорує ці політики (захист від підробки), тож зміна виглядала застосованою, "
                         "а Defender працював далі. Щоб Defender менше гальмував ігри — «Обмежити Defender до 20% процесора».",
                         "современная Windows игнорирует эти политики (защита от подделки), поэтому изменение "
                         "выглядело применённым, а Defender работал дальше. Чтобы Defender меньше тормозил игры — "
                         "«Ограничить Defender до 20% процессора».",
                         "modern Windows ignores these policies (Tamper Protection), so it looked applied while "
                         "Defender kept running. To make Defender slow games down less, use Limit Defender to 20% CPU."),
    "retired.hpet": ("примусовий таймер HPET на більшості ПК знижує FPS і додає затримку.",
                     "принудительный таймер HPET на большинстве ПК снижает FPS и добавляет задержку.",
                     "forcing the HPET timer lowers FPS and adds latency on most PCs."),
    "retired.net": ("ці параметри або й так стоять у Windows за замовчуванням, або застаріли, а шутери працюють через "
                    "UDP, якого вони не стосуються.",
                    "эти параметры либо и так стоят в Windows по умолчанию, либо устарели, а шутеры работают через UDP, "
                    "которого они не касаются.",
                    "these settings are either Windows defaults already or obsolete, and shooters use UDP, which they "
                    "don't affect."),
    "retired.ctcp": ("CTCP замінює CUBIC, який у Windows 10/11 стоїть за замовчуванням і не гірший, а шутери працюють "
                     "через UDP.",
                     "CTCP заменяет CUBIC, который в Windows 10/11 стоит по умолчанию и не хуже, а шутеры работают "
                     "через UDP.",
                     "CTCP replaces CUBIC, the Windows 10/11 default, which is no worse, and shooters use UDP."),
    "e.retired_skip": ("  ↷ {title}: прибрано з OptimaX у 6.9 — не застосовується",
                       "  ↷ {title}: убрано из OptimaX в 6.9 — не применяется",
                       "  ↷ {title}: removed from OptimaX in 6.9 — not applied"),
    "d.kv_part": ("лише цей параметр рядка", "только этот параметр строки", "only this part of the string"),
    "need.hybrid": ("Лише для процесорів Intel 12–14 покоління та Core Ultra з P- і E-ядрами.",
                    "Только для процессоров Intel 12–14 поколения и Core Ultra с P- и E-ядрами.",
                    "Only for Intel 12th–14th gen and Core Ultra CPUs with P- and E-cores."),
    "need.nvidia": ("Відеокарту NVIDIA не знайдено.", "Видеокарта NVIDIA не найдена.", "No NVIDIA graphics card found."),
    "need.amd_gpu": ("Відеокарту AMD Radeon не знайдено.", "Видеокарта AMD Radeon не найдена.", "No AMD Radeon graphics card found."),
    "need.battery": ("Лише для ноутбуків — батарею не знайдено.", "Только для ноутбуков — батарея не найдена.",
                     "Laptops only — no battery found."),
    "need.modern_standby": ("На цьому пристрої немає сучасного режиму сну (Modern Standby).",
                            "На этом устройстве нет современного режима сна (Modern Standby).",
                            "This device has no Modern Standby."),
    "block.x3d_dual": ("Заблоковано для AMD X3D з двома кристалами: драйвер AMD використовує Game Bar і паркування ядер, "
                       "щоб ігри працювали на кристалі з 3D V-Cache. Без цього FPS падає.",
                       "Заблокировано для AMD X3D с двумя кристаллами: драйвер AMD использует Game Bar и парковку ядер, "
                       "чтобы игры работали на кристалле с 3D V-Cache. Без этого FPS падает.",
                       "Blocked on dual-CCD AMD X3D: the AMD driver relies on Game Bar and core parking to keep games "
                       "on the 3D V-Cache die. Without it FPS drops."),
    "block.mining_gpu": ("Не для майнінгових карт: картинка з них іде через іншу відеокарту, а з пропатченими драйверами "
                         "апаратне планування GPU часто закінчується синім екраном.",
                         "Не для майнинговых карт: картинка с них идёт через другую видеокарту, а с пропатченными "
                         "драйверами аппаратное планирование GPU часто заканчивается синим экраном.",
                         "Not for mining cards: their picture goes out through another GPU, and with patched drivers "
                         "hardware-accelerated GPU scheduling often ends in a blue screen."),
    # 7.5.1: AMD Ryzen
    "block.amd_cpu": ("Заблоковано для AMD Ryzen: замість сну ядра крутяться в циклі й забирають ресурси "
                      "сусіднього потоку, а Precision Boost втрачає запас частоти. FPS і стабільність кадрів падають.",
                      "Заблокировано для AMD Ryzen: вместо сна ядра крутятся в цикле и отнимают ресурсы "
                      "соседнего потока, а Precision Boost теряет запас частоты. FPS и стабильность кадров падают.",
                      "Blocked on AMD Ryzen: instead of sleeping, cores spin in a loop and take resources from the "
                      "sibling thread, and Precision Boost loses frequency headroom. FPS and frame pacing drop."),
    "auto_off.amd_cpu": ("AMD Ryzen: OptimaX не додає це в автоматичні плани. Precision Boost піднімає частоту "
                         "робочих ядер, коли решта сплять, — з цією зміною буст нижчий, а кадри можуть стати "
                         "рваними. AMD радить звичайний «Збалансований» план.",
                         "AMD Ryzen: OptimaX не добавляет это в автоматические планы. Precision Boost поднимает "
                         "частоту рабочих ядер, когда остальные спят, — с этим изменением буст ниже, а кадры могут "
                         "стать рваными. AMD советует обычный «Сбалансированный» план.",
                         "AMD Ryzen: OptimaX keeps this out of automatic plans. Precision Boost raises the clock of "
                         "busy cores while the rest sleep — with this change boost is lower and frame pacing may "
                         "suffer. AMD recommends the regular Balanced plan."),
    "warn.laptop": ("Ноутбук: сильніше гріється і швидше сідає батарея.", "Ноутбук: сильнее греется и быстрее садится батарея.",
                    "Laptop: runs hotter and drains the battery faster."),
    "warn.hybrid": ("Для процесорів з P/E-ядрами краще підходить «Ігри на P-ядрах».",
                    "Для процессоров с P/E-ядрами лучше подходит «Игры на P-ядрах».",
                    "For CPUs with P/E-cores, “Games on P-cores” is a better fit."),
    "d.reg": ("Реєстр", "Реестр", "Registry"),
    "d.delete": ("видалити", "удалить", "delete"),
    "d.service": ("Служба", "Служба", "Service"),
    "d.tasks": ("Задачі", "Задачи", "Tasks"),
    "d.disabled": ("вимкнено", "отключено", "disabled"),
    "d.command": ("Команда", "Команда", "Command"),
    "d.power": ("Живлення", "Питание", "Power"),
    "d.ac": ("від мережі", "от сети", "plugged in"),
    "d.dc": ("від батареї", "от батареи", "on battery"),
    "d.action": ("Дія", "Действие", "Action"),
    "d.current_plan": ("поточний план", "текущий план", "current plan"),

    # ── профілі ──
    "prof.F.name": ("Full", "Full", "Full"),
    "prof.F.sub": ("Максимум FPS", "Максимум FPS", "Max FPS"),
    "prof.F.desc": ("Усе для максимальної продуктивності ігрового ПК: процесор, відеокарта, мережа, таймери. "
                    "Defender і OneDrive не чіпає. Створіть точку відновлення перед запуском.",
                    "Всё для максимальной производительности игрового ПК: процессор, видеокарта, сеть, таймеры. "
                    "Defender и OneDrive не трогает. Создайте точку восстановления перед запуском.",
                    "Everything for maximum gaming PC performance: CPU, GPU, network, timers. Leaves Defender and "
                    "OneDrive alone. Create a restore point first."),
    "prof.M.name": ("Medium", "Medium", "Medium"),
    "prof.M.sub": ("Баланс", "Баланс", "Balanced"),
    "prof.M.desc": ("Баланс швидкості й стабільності: усе з Full, крім Defender, OneDrive і найагресивніших твіків. "
                    "Підходить більшості.",
                    "Баланс скорости и стабильности: всё из Full, кроме Defender, OneDrive и самых агрессивных твиков. "
                    "Подходит большинству.",
                    "Speed and stability balance: everything from Full except Defender, OneDrive and the most "
                    "aggressive tweaks. Right for most people."),
    "prof.L.name": ("Light", "Light", "Light"),
    "prof.L.sub": ("Безпечне очищення", "Безопасная очистка", "Safe cleanup"),
    "prof.L.desc": ("Лише безпечне: телеметрія, реклама, DNS, сміття. Служби й живлення не змінюються — ідеально для "
                    "першого знайомства.",
                    "Только безопасное: телеметрия, реклама, DNS, мусор. Службы и питание не меняются — идеально для "
                    "первого знакомства.",
                    "Safe changes only: telemetry, ads, DNS, junk. Services and power stay as they are — ideal for a "
                    "first run."),
    "prof.T.name": ("Laptop", "Laptop", "Laptop"),
    "prof.T.sub": ("Ноутбук", "Ноутбук", "Laptop"),
    "prof.T.desc": ("Для ноутбуків: максимум від розетки, економія від батареї, без агресивних CPU-твіків, що гріють "
                    "і садять батарею.",
                    "Для ноутбуков: максимум от розетки, экономия от батареи, без агрессивных CPU-твиков, которые "
                    "греют и сажают батарею.",
                    "For laptops: full speed when plugged in, savings on battery, no aggressive CPU tweaks that heat "
                    "up and drain the battery."),
    "prof.O.name": ("Старий ПК", "Старый ПК", "Old PC"),
    "prof.O.sub": ("2–4 ГБ, HDD", "2–4 ГБ, HDD", "2–4 GB, HDD"),
    "prof.O.desc": ("Для слабких і старих ПК та ноутбуків: без анімацій і прозорості, без фонових програм, звільнення "
                    "місця, обережний Defender. Помітно пришвидшує роботу на 2–4 ГБ пам'яті.",
                    "Для слабых и старых ПК и ноутбуков: без анимаций и прозрачности, без фоновых программ, "
                    "освобождение места, бережный Defender. Заметно ускоряет работу на 2–4 ГБ памяти.",
                    "For weak and old PCs and laptops: no animations or transparency, no background apps, freed disk "
                    "space, a lighter Defender. Noticeably faster on 2–4 GB of RAM."),
    "prof.X.name": ("Xeon / X99", "Xeon / X99", "Xeon / X99"),
    "prof.X.sub": ("Серверні збірки", "Серверные сборки", "Server-chip builds"),
    "prof.X.desc": ("Для збірок на Xeon і китайських платах X99/X79: агресивний Turbo, мінімальний стан процесора 100%, "
                    "без паркування ядер — серверні процесори перестають «засинати» в іграх.",
                    "Для сборок на Xeon и китайских платах X99/X79: агрессивный Turbo, минимальное состояние "
                    "процессора 100%, без парковки ядер — серверные процессоры перестают «засыпать» в играх.",
                    "For Xeon builds on Chinese X99/X79 boards: aggressive Turbo, 100% minimum processor state, no "
                    "core parking — server CPUs stop “dozing off” in games."),

    # ── разові дії ──
    "act.fu_memory.t": ("Очистити оперативну пам'ять", "Очистить оперативную память", "Clear RAM"),
    "act.fu_memory.d": ("Звільняє кешовану пам'ять (standby і modified), як RAMMap. Відкриті програми не страждають.",
                        "Освобождает кэшированную память (standby и modified), как RAMMap. Открытые программы не страдают.",
                        "Frees cached memory (standby and modified) like RAMMap. Open apps are not affected."),
    "act.fu_temp.t": ("Тимчасові файли", "Временные файлы", "Temporary files"),
    "act.fu_temp.d": ("TEMP, Windows\\Temp і Prefetch — швидке очищення.", "TEMP, Windows\\Temp и Prefetch — быстрая очистка.",
                      "TEMP, Windows\\Temp and Prefetch — quick cleanup."),
    "act.fu_icons.t": ("Скинути кеш іконок", "Сбросить кэш иконок", "Reset icon cache"),
    "act.fu_icons.d": ("Виправляє зламані й чорні значки. Провідник перезапуститься.",
                       "Исправляет сломанные и чёрные значки. Проводник перезапустится.",
                       "Fixes broken and black icons. Explorer will restart."),
    "act.fu_thumbs.t": ("Очистити мініатюри", "Очистить миниатюры", "Clear thumbnails"),
    "act.fu_thumbs.d": ("Видаляє кеш мініатюр фото й відео.", "Удаляет кэш миниатюр фото и видео.",
                        "Deletes the photo and video thumbnail cache."),
    "act.fu_clip.t": ("Очистити буфер обміну", "Очистить буфер обмена", "Clear clipboard"),
    "act.fu_clip.d": ("Миттєво.", "Мгновенно.", "Instantly."),
    "act.fu_bloat.t": ("Закрити фонові програми Microsoft", "Закрыть фоновые программы Microsoft", "Close Microsoft background apps"),
    "act.fu_bloat.d": ("OneDrive, Edge Update, віджети, «Зв'язок з телефоном» та інші — до наступного перезапуску.",
                       "OneDrive, Edge Update, виджеты, «Связь с телефоном» и другие — до следующего перезапуска.",
                       "OneDrive, Edge Update, Widgets, Phone Link and more — until the next restart."),
    "act.disk_optimize.t": ("Оптимізувати диск", "Оптимизировать диск", "Optimize drive"),
    "act.disk_optimize.d": ("Сам обирає правильну дію: TRIM для SSD або дефрагментацію для HDD.",
                            "Сам выбирает правильное действие: TRIM для SSD или дефрагментацию для HDD.",
                            "Picks the right action itself: TRIM for SSD or defragmentation for HDD."),
    "act.junk_full.t": ("Глибоке очищення сміття", "Глубокая очистка мусора", "Deep junk cleanup"),
    "act.junk_full.d": ("Кеш оновлень Windows, Edge і тимчасові файли. До хвилини.",
                        "Кэш обновлений Windows, Edge и временные файлы. До минуты.",
                        "Windows Update and Edge caches and temporary files. Up to a minute."),
    "act.clean_winsxs.t": ("Прибрати старі копії оновлень", "Убрать старые копии обновлений", "Remove old update copies"),
    "act.clean_winsxs.d": ("DISM видаляє замінені оновлення Windows (WinSxS). На ноутбуці з HDD — до години; можна "
                           "зупинити будь-коли.", "DISM удаляет заменённые обновления Windows (WinSxS). На ноутбуке с "
                           "HDD — до часа; можно остановить в любой момент.", "DISM removes superseded Windows updates "
                           "(WinSxS). Up to an hour on a laptop with an HDD; you can stop it any time."),
    "act.fu_dns.t": ("Скинути кеш DNS", "Сбросить кэш DNS", "Flush DNS cache"),
    "act.fu_dns.d": ("Коли сайти не відкриваються або відкриваються старі версії.",
                     "Когда сайты не открываются или открываются старые версии.",
                     "When sites won't open or show outdated versions."),
    "act.fu_net.t": ("Скинути мережу", "Сбросить сеть", "Reset network"),
    "act.fu_net.d": ("TCP/IP, ARP і Winsock — коли інтернет зник після VPN чи антивіруса.",
                     "TCP/IP, ARP и Winsock — когда интернет пропал после VPN или антивируса.",
                     "TCP/IP, ARP and Winsock — when the internet broke after a VPN or antivirus."),
    "act.fu_explorer.t": ("Перезапустити Провідник", "Перезапустить Проводник", "Restart Explorer"),
    "act.fu_explorer.d": ("Якщо зависла панель завдань або меню «Пуск».", "Если зависла панель задач или меню «Пуск».",
                          "If the taskbar or Start menu froze."),
    "act.fix_audio.t": ("Виправити звук", "Исправить звук", "Fix sound"),
    "act.fix_audio.d": ("Перезапускає аудіослужби Windows, коли зник звук.", "Перезапускает аудиослужбы Windows, когда пропал звук.",
                        "Restarts Windows audio services when sound is gone."),
    "act.fix_search.t": ("Виправити пошук", "Исправить поиск", "Fix search"),
    "act.fix_search.d": ("Перезапускає пошук Windows, коли він нічого не знаходить.",
                         "Перезапускает поиск Windows, когда он ничего не находит.",
                         "Restarts Windows Search when it finds nothing."),
    "act.fix_store.t": ("Скинути Microsoft Store", "Сбросить Microsoft Store", "Reset Microsoft Store"),
    "act.fix_store.d": ("Коли магазин не завантажує або не оновлює програми.", "Когда магазин не загружает или не обновляет программы.",
                        "When the Store won't download or update apps."),
    "act.fix_wu.t": ("Виправити Центр оновлення", "Исправить Центр обновления", "Fix Windows Update"),
    "act.fix_wu.d": ("Скидає компоненти оновлення, коли оновлення зависають або видають помилку.",
                     "Сбрасывает компоненты обновления, когда обновления зависают или выдают ошибку.",
                     "Resets update components when updates hang or fail."),
    "act.fix_sfc.t": ("Відновити системні файли", "Восстановить системные файлы", "Repair system files"),
    "act.fix_sfc.d": ("SFC і DISM перевіряють і лагодять Windows. 10–30 хвилин.", "SFC и DISM проверяют и чинят Windows. 10–30 минут.",
                      "SFC and DISM check and repair Windows. 10–30 minutes."),
    "act.trim_on.t": ("Увімкнути TRIM", "Включить TRIM", "Turn on TRIM"),
    "act.trim_on.d": ("SSD сам звільнятиме видалені блоки — швидкість не падатиме з часом.",
                      "SSD сам будет освобождать удалённые блоки — скорость не будет падать со временем.",
                      "The SSD will free deleted blocks itself so it doesn't slow down over time."),

    # ── перевірка збірки ──
    "bc.xmp.warn.t": ("Пам'ять працює на {cur} МГц замість {max}", "Память работает на {cur} МГц вместо {max}",
                      "Memory runs at {cur} MHz instead of {max}"),
    "bc.xmp.warn.d": ("Увімкніть XMP (Intel) або EXPO/DOCP (AMD) у BIOS — це безкоштовні +5–15% FPS.",
                      "Включите XMP (Intel) или EXPO/DOCP (AMD) в BIOS — это бесплатные +5–15% FPS.",
                      "Turn on XMP (Intel) or EXPO/DOCP (AMD) in BIOS — a free 5–15% FPS."),
    "bc.xmp.info.t": ("Пам'ять {type} працює на {cur} МГц — можливо, XMP/EXPO вимкнено",
                      "Память {type} работает на {cur} МГц — возможно, XMP/EXPO выключен",
                      "{type} memory runs at {cur} MHz — XMP/EXPO may be off"),
    "bc.xmp.info.d": ("Більшість ігрових комплектів розраховані на вищу частоту. Перевірте профіль XMP/EXPO у BIOS.",
                      "Большинство игровых комплектов рассчитаны на более высокую частоту. Проверьте профиль XMP/EXPO в BIOS.",
                      "Most gaming kits are rated higher. Check the XMP/EXPO profile in BIOS."),
    "bc.xmp.ok.t": ("Частота пам'яті: {cur} МГц", "Частота памяти: {cur} МГц", "Memory speed: {cur} MHz"),
    "bc.xmp.ok.d": ("", "", ""),
    "bc.channel.warn.t": ("Одна планка пам'яті — одноканальний режим", "Одна планка памяти — одноканальный режим",
                          "Single memory stick — single-channel mode"),
    "bc.channel.warn.d": ("Друга така сама планка подвоює пропускну здатність пам'яті й помітно піднімає FPS.",
                          "Вторая такая же планка удваивает пропускную способность памяти и заметно поднимает FPS.",
                          "A second matching stick doubles memory bandwidth and noticeably raises FPS."),
    "bc.channel.info.t": ("Видно один модуль пам'яті", "Виден один модуль памяти", "One memory module detected"),
    "bc.channel.info.d": ("На ноутбуці частина пам'яті може бути розпаяна на платі. Якщо є вільний слот — друга планка "
                          "увімкне двоканальний режим.",
                          "На ноутбуке часть памяти может быть распаяна на плате. Если есть свободный слот — вторая "
                          "планка включит двухканальный режим.",
                          "On a laptop some memory may be soldered. If there's a free slot, a second stick enables "
                          "dual-channel mode."),
    "bc.channel.ok.t": ("Модулів пам'яті: {n}", "Модулей памяти: {n}", "Memory modules: {n}"),
    "bc.channel.ok.d": ("", "", ""),
    "bc.refresh.warn.t": ("Монітор працює на {cur} Гц, а підтримує {max} Гц", "Монитор работает на {cur} Гц, а поддерживает {max} Гц",
                          "Monitor runs at {cur} Hz but supports {max} Hz"),
    "bc.refresh.warn.d": ("Увімкніть максимальну частоту в «Параметри → Дисплей → Розширені параметри дисплея».",
                          "Включите максимальную частоту в «Параметры → Дисплей → Расширенные параметры дисплея».",
                          "Set the maximum rate in Settings → Display → Advanced display."),
    "bc.refresh.ok.t": ("Частота монітора: {cur} Гц", "Частота монитора: {cur} Гц", "Refresh rate: {cur} Hz"),
    "bc.refresh.ok.d": ("", "", ""),
    "bc.disk.warn.t": ("Windows стоїть на жорсткому диску (HDD)", "Windows стоит на жёстком диске (HDD)",
                       "Windows is on a hard drive (HDD)"),
    "bc.disk.warn.d": ("Найкраще прискорення для такого ПК — недорогий SSD. Завантаження стане в 3–5 разів швидшим.",
                       "Лучшее ускорение для такого ПК — недорогой SSD. Загрузка станет в 3–5 раз быстрее.",
                       "The best upgrade for this PC is an inexpensive SSD. Boot becomes 3–5× faster."),
    "bc.disk.ok.t": ("Системний диск: {type}", "Системный диск: {type}", "System drive: {type}"),
    "bc.disk.ok.d": ("", "", ""),
    "bc.trim.warn.t": ("TRIM для SSD вимкнено", "TRIM для SSD выключен", "TRIM is off for the SSD"),
    "bc.trim.warn.d": ("Без TRIM SSD поступово сповільнюється. Увімкнення безпечне.",
                       "Без TRIM SSD постепенно замедляется. Включение безопасно.",
                       "Without TRIM an SSD slows down over time. Turning it on is safe."),
    "bc.trim.ok.t": ("TRIM для SSD увімкнено", "TRIM для SSD включён", "TRIM is on"),
    "bc.trim.ok.d": ("", "", ""),
    "bc.driver.warn.t": ("Драйвер відеокарти старший за {months} міс.", "Драйвер видеокарты старше {months} мес.",
                         "Graphics driver is over {months} months old"),
    "bc.driver.warn.d": ("{gpu}: нові драйвери часто додають FPS у свіжих іграх і виправляють вильоти.",
                         "{gpu}: новые драйверы часто добавляют FPS в свежих играх и исправляют вылеты.",
                         "{gpu}: new drivers often add FPS in recent games and fix crashes."),
    "bc.driver.ok.t": ("Драйвер відеокарти встановлено", "Драйвер видеокарты установлен",
                       "The graphics driver is installed"),
    "bc.driver.ok.d": ("", "", ""),
    "bc.space.warn.t": ("Мало місця на диску C: — {free} ГБ", "Мало места на диске C: — {free} ГБ", "Low space on C: — {free} GB"),
    "bc.space.warn.d": ("Windows і ігри сповільнюються, коли диск майже заповнений. Очистіть сміття.",
                        "Windows и игры замедляются, когда диск почти заполнен. Очистите мусор.",
                        "Windows and games slow down when the drive is nearly full. Clean up junk."),
    "bc.space.ok.t": ("Вільно на диску C: {free} ГБ", "Свободно на диске C: {free} ГБ", "Free on C: {free} GB"),
    "bc.space.ok.d": ("", "", ""),
    "bc.power.warn.t": ("Увімкнено план «Економія енергії»", "Включён план «Экономия энергии»", "Power saver plan is on"),
    "bc.power.warn.d": ("На настільному ПК він обмежує частоту процесора.", "На настольном ПК он ограничивает частоту процессора.",
                        "On a desktop it caps the CPU clock."),
    "bc.gamemode.info.t": ("Ігровий режим Windows вимкнено", "Игровой режим Windows выключен", "Windows Game Mode is off"),
    "bc.gamemode.info.d": ("Він віддає грі пріоритет і не дає Windows оновлюватися під час гри.",
                           "Он отдаёт игре приоритет и не даёт Windows обновляться во время игры.",
                           "It prioritizes the game and keeps Windows Update out of the way while you play."),
    "bc.hags.info.t": ("Апаратне планування GPU вимкнено", "Аппаратное планирование GPU выключено",
                       "Hardware-accelerated GPU scheduling is off"),
    "bc.hags.info.d": ("Знижує затримку рендерингу й потрібне для DLSS Frame Generation.",
                       "Снижает задержку рендеринга и нужно для DLSS Frame Generation.",
                       "Lowers rendering latency and is required for DLSS Frame Generation."),
    "bc.vbs.info.t": ("Працює ізоляція ядра (VBS)", "Работает изоляция ядра (VBS)", "Core isolation (VBS) is running"),
    "bc.vbs.info.d": ("Може забирати 5–15% FPS. Вимкнення знижує захист — вирішуйте самі.",
                      "Может отнимать 5–15% FPS. Отключение снижает защиту — решайте сами.",
                      "May cost 5–15% FPS. Turning it off lowers security — your call."),
    "bc.x3d.info.t": ("AMD X3D з двома кристалами: Game Bar залишаємо", "AMD X3D с двумя кристаллами: Game Bar оставляем",
                      "Dual-CCD AMD X3D: keeping Game Bar"),
    "bc.x3d.info.d": ("OptimaX не вимикатиме Game Bar і паркування ядер — вони потрібні драйверу AMD.",
                      "OptimaX не будет отключать Game Bar и парковку ядер — они нужны драйверу AMD.",
                      "OptimaX won't turn off Game Bar or core parking — the AMD driver needs them."),
    "bc.ryzen.ok.t": ("AMD Ryzen: живлення як радить AMD", "AMD Ryzen: питание как советует AMD",
                      "AMD Ryzen: power set up the way AMD recommends"),
    "bc.ryzen.ok.d": ("OptimaX не вмикає на Ryzen Ultimate Performance, заборону паркування й простою — "
                      "Precision Boost дає більше, коли вільні ядра сплять.",
                      "OptimaX не включает на Ryzen Ultimate Performance, запрет парковки и простоя — "
                      "Precision Boost даёт больше, когда свободные ядра спят.",
                      "On Ryzen, OptimaX doesn't turn on Ultimate Performance or block core parking and idle — "
                      "Precision Boost gives more when spare cores sleep."),
    "bc.ryzen.warn.t": ("AMD Ryzen: ці зміни забирають буст", "AMD Ryzen: эти изменения отнимают буст",
                        "AMD Ryzen: these changes cost boost clock"),
    "bc.ryzen.warn.d": ("Застосовано: {list}. На Ryzen вони тримають усі ядра активними — частота в грі нижча, "
                        "frametime росте. Відкотіть їх у «Резервних копіях».",
                        "Применено: {list}. На Ryzen они держат все ядра активными — частота в игре ниже, "
                        "frametime растёт. Откатите их в «Резервных копиях».",
                        "Applied: {list}. On Ryzen they keep every core active — in-game clocks drop and frametime "
                        "rises. Roll them back in Backups."),
    "hint.bios.t": ("Як увімкнути XMP / EXPO", "Как включить XMP / EXPO", "How to turn on XMP / EXPO"),
    "hint.bios.d": ("1. Перезавантажте ПК і натискайте Delete або F2, щоб увійти в BIOS.\n"
                    "2. Знайдіть параметр XMP (Intel), EXPO або DOCP (AMD) — зазвичай на головному екрані або в "
                    "розділі розгону (Ai Tweaker, OC, Extreme Tweaker).\n"
                    "3. Оберіть Profile 1 і збережіть клавішею F10.\n"
                    "Якщо після цього ПК не стартує — BIOS сам поверне налаштування після 2–3 спроб.",
                    "1. Перезагрузите ПК и нажимайте Delete или F2, чтобы войти в BIOS.\n"
                    "2. Найдите параметр XMP (Intel), EXPO или DOCP (AMD) — обычно на главном экране или в разделе "
                    "разгона (Ai Tweaker, OC, Extreme Tweaker).\n"
                    "3. Выберите Profile 1 и сохраните клавишей F10.\n"
                    "Если после этого ПК не стартует — BIOS сам вернёт настройки после 2–3 попыток.",
                    "1. Restart the PC and press Delete or F2 to enter BIOS.\n"
                    "2. Find XMP (Intel), EXPO or DOCP (AMD) — usually on the main screen or in the overclocking "
                    "section (Ai Tweaker, OC, Extreme Tweaker).\n"
                    "3. Pick Profile 1 and save with F10.\n"
                    "If the PC won't start afterwards, BIOS restores the settings after 2–3 attempts."),

    # ── інше ядро ──
    "hw.unknown": ("Не визначено", "Не определено", "Unknown"),
    "hw.battery": ("Батарея", "Батарея", "Battery"),
    "games.opt.prio": ("Високий пріоритет", "Высокий приоритет", "High priority"),
    "games.opt.dgpu": ("Дискретна відеокарта", "Дискретная видеокарта", "Discrete GPU"),
    "games.opt.fso": ("Без Fullscreen Optimizations", "Без Fullscreen Optimizations", "No fullscreen optimizations"),
    "games.opt.boost": ("Авторежим гри", "Автоигровой режим", "Auto game mode"),
    "set.import_bad": ("Це не файл профілю OptimaX.", "Это не файл профиля OptimaX.", "This is not an OptimaX profile file."),
}
