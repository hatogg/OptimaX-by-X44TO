"""OptimaX — переклади: аварійний відкат, розумна оптимізація, картка результату."""

STRINGS = {
    # ── аварійний відкат ──
    "rs.title": ("Аварійний відкат", "Emergency rollback"),
    "rs.card_d": ("Якщо після змін ПК почне падати чи зависати, OptimaX помітить це за журналом подій Windows і "
                  "запропонує відкотити останні зміни. А файл OptimaX-Rescue.cmd поверне все навіть із безпечного "
                  "режиму — без запуску програми.",
                  "If the PC starts crashing or freezing after changes, OptimaX notices it in the Windows event log and "
                  "offers to roll back the latest changes. And OptimaX-Rescue.cmd reverts everything even from Safe "
                  "Mode, without starting the program."),
    "rs.state": ("У файлі змін: {n} (останній пакет — {last}) · оновлено {when}\n{path}",
                 "Changes in the file: {n} (latest batch: {last}) · updated {when}\n{path}"),
    "rs.check": ("Перевірити збої", "Check for crashes"),
    "rs.open": ("Показати файл", "Show the file"),
    "rs.howto": ("Як користуватися", "How to use it"),
    "rs.howto_t": ("Аварійний відкат без програми", "Rollback without the program"),
    "rs.howto_d": ("Якщо Windows не завантажується нормально:\n\n"
                   "1. Тричі перервіть завантаження або натисніть «Перезавантажити» з затиснутим Shift.\n"
                   "2. «Пошук і усунення несправностей» → «Додаткові параметри» → «Параметри завантаження» → "
                   "«Перезавантажити» → 4 (безпечний режим).\n"
                   "3. Відкрийте C:\\ProgramData\\OptimaX\\rescue\\OptimaX-Rescue.cmd (або «OptimaX — аварійний "
                   "відкат» у меню «Пуск») і виберіть 1 — останні зміни, або 2 — усі.\n"
                   "4. Перезавантажте ПК.\n\n"
                   "Якщо не запускається навіть безпечний режим — «Додаткові параметри» → «Відновлення системи» і точка "
                   "відновлення, яку OptimaX створює перед змінами.",
                   "If Windows doesn't start normally:\n\n"
                   "1. Interrupt the boot three times, or hold Shift and click Restart.\n"
                   "2. Troubleshoot → Advanced options → Startup Settings → Restart → 4 (Safe Mode).\n"
                   "3. Open C:\\ProgramData\\OptimaX\\rescue\\OptimaX-Rescue.cmd (or \"OptimaX — Emergency rollback\" in "
                   "the Start menu) and choose 1 for the latest changes or 2 for all of them.\n"
                   "4. Restart the PC.\n\n"
                   "If even Safe Mode doesn't start, use Advanced options → System Restore with the restore point "
                   "OptimaX creates before applying changes."),
    "rs.banner_t": ("Після змін {when} комп'ютер аварійно перезавантажився",
                    "The PC crashed after the changes made on {when}"),
    "rs.banner_d": ("У журналі Windows: {what}. Якщо раніше все працювало стабільно, причиною можуть бути нові "
                    "налаштування — їх можна відкотити одним кліком.",
                    "The Windows log shows: {what}. If everything was stable before, the new settings may be the cause — "
                    "you can roll them back in one click."),
    "rs.revert": ("Відкотити ці зміни ({n})", "Roll back these changes ({n})"),
    "rs.not_us": ("Це не через OptimaX", "It wasn't OptimaX"),
    "rs.ask_t": ("Схоже, ПК став нестабільним", "The PC seems unstable"),
    "rs.ask_d": ("Після змін OptimaX ({when}) Windows зафіксувала: {what}.\n\nВідкотити ці {n} змін до ваших початкових "
                 "значень? Якщо збій стався через інше (вимкнули світло, нова гра чи драйвер), натисніть «Скасувати».",
                 "After the OptimaX changes ({when}) Windows recorded: {what}.\n\nRoll back these {n} changes to your "
                 "original values? If the crash had another cause (power cut, a new game or driver), press Cancel."),
    "rs.kind.bsod": ("синій екран", "a blue screen"),
    "rs.kind.power": ("аварійне перезавантаження чи зникнення живлення",
                      "an unexpected restart or power loss"),
    "rs.kind.shutdown": ("вимкнення без завершення роботи",
                         "a shutdown without closing Windows"),
    "rs.kind.gpu": ("перезапуск відеодрайвера", "a graphics driver reset"),
    "rs.synced": ("Аварійний файл уже повернув змін: {n} — журнал оновлено",
                  "The rescue file already rolled back {n} changes — the journal is updated"),
    "rs.found": ("Після останніх змін були збої — див. банер на головній",
                 "There were crashes after the latest changes — see the banner on the home page"),
    "rs.clean": ("Збоїв після останніх змін не знайдено",
                 "No crashes after the latest changes"),
    "rs.dismissed": ("Добре, зміни залишаються", "OK, the changes stay"),
    "rs.cmd_admin": ("Потрібні права адміністратора — зараз Windows їх попросить.",
                     "Administrator rights are needed — Windows will ask for them now."),
    "rs.cmd_title": ("аварійний відкат змін", "emergency rollback"),
    "rs.cmd_state": ("Змін у журналі: {n}. Останній пакет: {last} змін від {when}.",
                     "Changes in the journal: {n}. Latest batch: {last} changes from {when}."),
    "rs.cmd_nothing": ("Повертати нічого — змін OptimaX немає.",
                       "Nothing to roll back — there are no OptimaX changes."),
    "rs.cmd_last": ("повернути останній пакет змін: {n}",
                    "roll back the latest batch: {n}"),
    "rs.cmd_all": ("повернути ВСІ зміни OptimaX: {n}",
                   "roll back ALL OptimaX changes: {n}"),
    "rs.cmd_exit": ("вийти без змін", "exit without changes"),
    "rs.cmd_done": ("Готово.", "Done."),
    "rs.cmd_fail": ("Частину команд не вдалося виконати — це нормально в безпечному режимі.",
                    "Some commands failed — that's normal in Safe Mode."),
    "rs.cmd_reboot": ("Перезавантажте комп'ютер, щоб зміни повністю повернулися.",
                      "Restart the PC so the changes are fully restored."),
    "rs.shortcut": ("OptimaX — аварійний відкат", "OptimaX — Emergency rollback"),

    # ── розумна оптимізація ──
    "rv.smart": ("Розумна оптимізація — заміряти до і після",
                 "Smart optimization — measure before and after"),
    "rv.smart_d": ("OptimaX заміряє FPS до змін, застосує їх і заміряє знову. Якщо щось погіршує роботу саме вашого ПК, "
                   "він знайде це й прибере, а решту залишить. Займає 3–8 хвилин.",
                   "OptimaX measures FPS before the changes, applies them and measures again. If something makes your "
                   "PC slower, it finds and removes it and keeps the rest. Takes 3–8 minutes."),
    "sm.title": ("Розумна оптимізація", "Smart optimization"),
    "sm.card_d": ("Оптимізація з доказом: заміри до і після, і в системі лишаються тільки зміни, що не шкодять саме "
                  "вашому залізу.",
                  "Optimization with proof: measurements before and after, and only changes that don't hurt your "
                  "hardware stay in the system."),
    "sm.card_s1": ("Від трьох замірів до змін — і більше, поки похибка вимірювання не стане до ±4%.",
                   "Three or more measurements before — more until the measurement error is within ±4%."),
    "sm.card_s2": ("Застосування й замір після — з перезавантаженням, якщо потрібно.",
                   "Apply and measure after — with a restart if needed."),
    "sm.card_s3": ("Стало гірше? Половину змін тимчасово відкочуємо й міряємо знову, поки не знайдемо винну.",
                   "Got worse? Half of the changes are rolled back temporarily and measured again until the culprit is "
                   "found."),
    "sm.measure_by": ("Чим міряти", "Measure with"),
    "sm.by_gpu": ("GPU-тест OptimaX (сам)", "OptimaX GPU test (automatic)"),
    "sm.by_game": ("Моя гра (PresentMon)", "My game (PresentMon)"),
    "sm.audit_btn": ("Перевірити мої зміни", "Check my changes"),
    "sm.new_btn": ("Оптимізувати з замірами", "Optimize with measurements"),
    "sm.audit_t": ("перевірка застосованих змін", "checking applied changes"),
    "sm.audit_q": ("OptimaX тимчасово відкотить {n} уже застосованих змін продуктивності, двічі заміряє ПК без них, "
                   "поверне їх і заміряє знову. Так буде видно, чи вони справді допомагають, і що з них шкодить.",
                   "OptimaX will temporarily roll back {n} applied performance changes, measure the PC twice without "
                   "them, re-apply them and measure again — to show whether they really help and which ones hurt."),
    "sm.audit_none": ("Немає застосованих змін продуктивності, які можна перевірити без перезавантаження",
                      "There are no applied performance changes that can be checked without a restart"),
    "sm.no_perf": ("У плані немає змін продуктивності — застосовую без замірів",
                   "The plan has no performance changes — applying without measurements"),
    "sm.never": ("Ще не запускалась. Найкраще — одразу після встановлення, до будь-яких змін.",
                 "Not run yet. Best right after installation, before any changes."),
    "sm.last": ("Остання: {when} · {res} · FPS {d}% · прибрано змін: {n}",
                "Last run: {when} · {res} · FPS {d}% · changes removed: {n}"),
    "sm.how_gpu": ("Кожен замір — 30 секунд GPU-тесту OptimaX в окремому вікні. Не користуйтеся ПК під час замірів, "
                   "щоб результати були точними.",
                   "Each measurement is 30 seconds of the OptimaX GPU test in its own window. Don't use the PC during "
                   "measurements so the results are accurate."),
    "sm.how_game": ("Кожен замір — {s} секунд вашої гри через PresentMon. Грайте в той самий спосіб і в тому самому "
                    "місці щоразу — тоді порівняння чесне.",
                    "Each measurement is {s} seconds of your game via PresentMon. Play the same way in the same spot "
                    "every time so the comparison is fair."),
    "sm.step.base": ("Замір до", "Before"),
    "sm.step.apply": ("Застосування", "Apply"),
    "sm.step.after": ("Замір після", "After"),
    "sm.step.search": ("Пошук шкоди", "Find harm"),
    "sm.step.done": ("Підсумок", "Result"),
    "sm.m.base": ("Замір до змін ({n} з 3)", "Measuring before changes ({n} of 3)"),
    "sm.m.after": ("Замір після змін ({n} з {of})",
                   "Measuring after changes ({n} of {of})"),
    "sm.m.probe": ("Перевірка: частину змін тимчасово відкочено (замір {n})",
                   "Check: some changes are temporarily rolled back (measurement {n})"),
    "sm.m.check": ("Підтвердження: без підозрюваної зміни (замір {n})",
                   "Confirming: without the suspected change (measurement {n})"),
    "sm.j.apply_apply": ("Застосовую зміни: {n}", "Applying changes: {n}"),
    "sm.j.undo_audit": ("Тимчасово відкочую застосовані зміни: {n}",
                        "Temporarily rolling back applied changes: {n}"),
    "sm.j.undo_probe": ("Тимчасово відкочую половину змін: {n}",
                        "Temporarily rolling back half of the changes: {n}"),
    "sm.j.apply_reapply": ("Повертаю тимчасово відкочені зміни: {n}",
                           "Re-applying temporarily rolled-back changes: {n}"),
    "sm.j.undo_culprit": ("Відкочую підозрювану зміну",
                          "Rolling back the suspected change"),
    "sm.j.apply_restore": ("Повертаю зміну — підозра не підтвердилась",
                           "Re-applying the change — the suspicion wasn't confirmed"),
    "sm.l.measured": ("  ✓ {avg} FPS · 1% low {low}", "  ✓ {avg} FPS · 1% low {low}"),
    "sm.ev_base": ("  · замір до №{n}: {avg} FPS", "  · before #{n}: {avg} FPS"),
    "sm.ev_after": ("  · після змін: {avg} FPS ({d}%)", "  · after: {avg} FPS ({d}%)"),
    "sm.ev_applied": ("  · застосовано змін: {n}", "  · changes applied: {n}"),
    "sm.ev_worse": ("  ⚠ стало гірше: FPS {avg}%, 1% low {low1}% — шукаю причину",
                    "  ⚠ worse: FPS {avg}%, 1% low {low1}% — looking for the cause"),
    "sm.ev_probe_hit": ("  · без цих {n} змін стало краще — шукаю серед них",
                        "  · better without these {n} changes — searching among them"),
    "sm.ev_probe_miss": ("  · ці {n} змін не винні", "  · these {n} changes are fine"),
    "sm.ev_culprit": ("  ✗ шкодить вашому ПК: {title} — залишаю відкоченою",
                      "  ✗ hurts your PC: {title} — keeping it rolled back"),
    "sm.ev_false": ("  · {title} — не винна, повертаю", "  · {title} isn't the cause, "
                    "re-applying"),
    "sm.ev_better": ("  ✓ підсумок: стало краще", "  ✓ result: better"),
    "sm.ev_same": ("  ✓ підсумок: у межах похибки", "  ✓ result: within the margin"),
    "sm.ev_fixed": ("  ✓ підсумок: прибрано змін, що шкодили: {n}",
                    "  ✓ result: harmful changes removed: {n}"),
    "sm.ev_unexplained": ("  ⚠ підсумок: стало гірше, але окрему винну зміну не знайдено",
                          "  ⚠ result: worse, but no single culprit was found"),
    "sm.r.better.badge": ("краще", "better"),
    "sm.r.same.badge": ("без змін", "no change"),
    "sm.r.fixed.badge": ("шкідливі прибрано", "harmful removed"),
    "sm.r.unexplained.badge": ("гірше", "worse"),
    "sm.r.better.t": ("Стало швидше — усі зміни залишено",
                      "Faster — all changes kept"),
    "sm.r.same.t": ("FPS у межах похибки — зміни залишено",
                    "FPS within the margin of error — changes kept"),
    "sm.r.fixed.t": ("Прибрано змін, що шкодили вашому ПК: {n}",
                     "Changes that hurt your PC removed: {n}"),
    "sm.r.unexplained.t": ("Стало гірше, але окрему причину не знайдено",
                           "Worse, but no single cause was found"),
    "sm.r.better.d": ("", ""),
    "sm.r.same.d": ("Для потужних ПК це нормально: зміни зменшують фонове навантаження й затримки, навіть коли FPS "
                    "майже не змінюється.",
                    "That's normal for fast PCs: the changes reduce background load and latency even when FPS barely moves."),
    "sm.r.fixed.d": ("Решта змін залишилась. Їх і прибрані можна будь-коли повернути в «Резервних копіях».",
                     "The rest stay applied. Everything can be changed back any time in Backups."),
    "sm.r.unexplained.d": ("Можливо, винні кілька змін разом або зміни, що діють після перезавантаження. Можна відкотити "
                           "всі зміни продуктивності однією кнопкою.",
                           "Several changes together or changes that apply after a restart may be the cause. You can roll "
                           "back all performance changes with one button."),
    "sm.r.detail": ("FPS {avg0} → {avg1}, 1% low {low}% · замірів: {n}.",
                    "FPS {avg0} → {avg1}, 1% low {low}% · measurements: {n}."),
    "sm.removed": ("Прибрано: {items}", "Removed: {items}"),
    "sm.done_status": ("Готово. Залишено змін: {kept}", "Done. Changes kept: {kept}"),
    "sm.done_log": ("[✓] Розумна оптимізація: {res}, FPS {d}%",
                    "[✓] Smart optimization: {res}, FPS {d}%"),
    "sm.revert_all": ("Відкотити всі зміни продуктивності",
                      "Roll back all performance changes"),
    "sm.revert_all_q": ("Відкотити {n} змін продуктивності до ваших початкових значень?",
                        "Roll back {n} performance changes to your original values?"),
    "sm.reverted": ("Відкочено змін: {n}", "Changes rolled back: {n}"),
    "sm.reboot_t": ("Потрібне перезавантаження", "A restart is needed"),
    "sm.reboot_q": ("Частина змін почне діяти лише після перезавантаження. Після нього OptimaX сам відкриється й продовжить "
                    "заміри. Перезавантажити зараз?",
                    "Some changes take effect only after a restart. After it, OptimaX opens by itself and continues the "
                    "measurements. Restart now?"),
    "sm.reboot_log": ("[►] Перезавантаження — після нього OptimaX продовжить сам",
                      "[►] Restart — OptimaX continues afterwards"),
    "sm.wait_reboot": ("чекає перезавантаження", "waiting for restart"),
    "sm.resume_t": ("Продовжити розумну оптимізацію?", "Continue smart optimization?"),
    "sm.resume_q": ("Перезавантаження пройшло — лишилося заміряти, як ПК працює після змін.",
                    "The restart is done — now OptimaX measures how the PC runs after the changes."),
    "sm.resume_btn": ("Продовжити", "Continue"),
    "sm.game_t": ("Замір у грі", "In-game measurement"),
    "sm.game_q": ("Запустіть {game} і станьте в те саме місце, що й минулого разу. Після «Почати» грайте як зазвичай — "
                  "замір триває {s} секунд.",
                  "Start {game} and stand in the same spot as last time. After Start, play as usual — the measurement "
                  "takes {s} seconds."),
    "sm.stopped": ("Зупинено. Тимчасово відкочені зміни повернуто — система в тому ж стані, що й до пошуку.",
                   "Stopped. Temporarily rolled-back changes were re-applied — the system is as it was before the search."),
    "sm.failed": ("Не вдалося: {err}. Тимчасово відкочені зміни повернуто.",
                  "Failed: {err}. Temporarily rolled-back changes were re-applied."),
    "sm.idle_gpu": ("GPU-тест малювала {gpu}, а {dgpu} простоювала — такий замір нічого не каже про ігри. Перевести "
                    "тест на {dgpu} не вдалося; оберіть «Моя гра (PresentMon)»",
                    "the GPU test ran on {gpu} while {dgpu} sat idle, so it says nothing about games. Moving the test "
                    "to {dgpu} did not work; choose “My game (PresentMon)”"),
    # 7.4.3: тест має малювати ігрова карта — підготовка до першого заміру й повтор, якщо малювала вбудована
    "sm.gpu_probe": ("Шукаю відеокарти, щоб тест малювала ігрова…",
                     "Looking for graphics cards so the test runs on the gaming one…"),
    "sm.gpu_on": ("[i] GPU-тест малюватиме: {gpu}",
                  "[i] The GPU test will run on: {gpu}"),
    "sm.idle_why": ("Тест малювала {gpu}, а {dgpu} простоювала.",
                    "The test ran on {gpu} while {dgpu} sat idle."),
    "sm.try_pref": ("Прошу Windows віддати OptimaX ігровій карті й міряю ще раз.",
                    "Asking Windows to give OptimaX the gaming card and measuring again."),
    "sm.try_mesa": ("Пробую Mesa — OpenGL через DirectX 12 саме на ігровій карті.",
                    "Trying Mesa — OpenGL through DirectX 12 on the gaming card itself."),
    "sm.pref_fail": ("[!] «Висока продуктивність» для OptimaX застосувалася не повністю — дивіться журнал.",
                     "[!] High performance for OptimaX was not fully applied — see the log."),
    "sm.mesa_t": ("Тест на ігровій карті", "Test on the gaming card"),
    "sm.mesa_q": ("GPU-тест OptimaX працює на OpenGL і сам не потрапляє на {gpu}: малювала б {igpu}, а такий замір "
                  "нічого не каже про ігри.\n\nЗавантажити Mesa з релізу OptimaX (сума перевіряється) і міряти на "
                  "{gpu} через DirectX 12? Mesa зберігається окремо в папці OptimaX і не змінює налаштувань Windows. "
                  "Усі заміри цієї сесії йдуть через Mesa — бали порівнюються лише між собою.",
                  "The OptimaX GPU test uses OpenGL and cannot reach {gpu} on its own: {igpu} would run it, and such "
                  "a measurement says nothing about games.\n\nDownload Mesa from an OptimaX release (checksum "
                  "verified) and measure on {gpu} through DirectX 12? Mesa is stored separately in the OptimaX folder "
                  "and does not change Windows settings. Every measurement of this session goes through Mesa — "
                  "scores are compared only with each other."),
    "sm.mesa_gone": ("перші заміри цієї сесії йшли через Mesa, а Mesa тепер немає. Міряти рідним драйвером і "
                     "порівнювати з Mesa не можна — завантажте Mesa знову («Ігри» → майнінгова карта) і почніть заново",
                     "this session's first measurements used Mesa, but Mesa is gone now. Measuring with the native "
                     "driver against Mesa is not comparable — download Mesa again (Games → mining card) and start "
                     "over"),
    "sm.mesa_ok": ("Завантажити Mesa", "Download Mesa"),
    "sm.mesa_dl": ("Завантажую Mesa для тесту на ігровій карті…",
                   "Downloading Mesa for the test on the gaming card…"),
    "sm.mesa_no": ("без Mesa GPU-тест OptimaX не дістане {gpu}. Завантажте Mesa або оберіть «Моя гра (PresentMon)»",
                   "without Mesa the OptimaX GPU test cannot reach {gpu}. Download Mesa or choose “My game "
                   "(PresentMon)”"),
    "sm.mesa_fail": ("Mesa не завантажилася ({err}). Оберіть «Моя гра (PresentMon)»",
                     "Mesa did not download ({err}). Choose “My game (PresentMon)”"),
    "sm.via_mesa": ("[i] Тест іде через Mesa на {gpu} — так само для всіх замірів цієї сесії.",
                    "[i] The test runs through Mesa on {gpu} — the same for every measurement of this session."),
    "sm.no_dx12": ("{gpu} не підтримує DirectX 12, тож GPU-тест OptimaX її не дістане. Оберіть «Моя гра (PresentMon)»",
                   "{gpu} does not support DirectX 12, so the OptimaX GPU test cannot reach it. Choose “My game "
                   "(PresentMon)”"),

    # ── картка результату ──
    "sc.share": ("Поділитися результатом", "Share the result"),
    "sc.title_dlg": ("Картка результату", "Result card"),
    "sc.sub": ("Лише виміряне на цьому ПК. Ім'я користувача й комп'ютера на картку не потрапляють.",
               "Only what was measured on this PC. Your user and computer names are never shown."),
    "sc.show_hw": ("Показати процесор, відеокарту й пам'ять",
                   "Show CPU, GPU and memory"),
    "sc.copy": ("Копіювати", "Copy"),
    "sc.save": ("Зберегти PNG", "Save PNG"),
    "sc.saved": ("Картку збережено", "Card saved"),
    "sc.save_fail": ("Не вдалося зберегти картку", "Couldn't save the card"),
    "sc.copied": ("Картку скопійовано — вставте її в чат",
                  "Card copied — paste it into a chat"),
    "sc.title": ("Мій ПК після OptimaX", "My PC after OptimaX"),
    "sc.hero_smart": ("Розумна оптимізація · GPU-тест OptimaX",
                      "Smart optimization · OptimaX GPU test"),
    "sc.hero_smart_d": ("замірів: {n} · прибрано шкідливих змін: {r}",
                        "measurements: {n} · harmful changes removed: {r}"),
    "sc.within_noise": ("в межах похибки ±{n}%", "within the ±{n}% noise"),
    "sc.hero_bench": ("GPU-тест OptimaX · {preset}", "OptimaX GPU test · {preset}"),
    "sc.hero_real": ("{game} · звичайні ігри", "{game} · regular play"),
    "sc.real_d": ("сесій без профілю OptimaX: {off} · з ним: {on}",
                  "sessions without the OptimaX profile: {off} · with it: {on}"),
    "sc.low1": ("1% low {b} → {a}", "1% low {b} → {a}"),
    "sc.no_hero_t": ("Змін OptimaX: {n}", "OptimaX changes: {n}"),
    "sc.no_hero_d": ("Зробіть тест FPS чи GPU-тест до і після — тут з'явиться приріст.",
                     "Run an FPS test or the GPU test before and after — the gain will appear here."),
    "sc.t.boot": ("Завантаження Windows", "Windows boot"),
    "sc.t.processes": ("Фонові процеси", "Background processes"),
    "sc.t.ram": ("Зайнято пам'яті", "Memory in use"),
    "sc.t.services": ("Запущені служби", "Running services"),
    "sc.t.ads": ("Реклами заблоковано сьогодні", "Ads blocked today"),
    "sc.t.ads_d": ("{pct}% усіх запитів", "{pct}% of all queries"),
    "sc.t.ping": ("Пінг · {name}", "Ping · {name}"),
    "sc.t.ping_d": ("джитер {j} мс", "jitter {j} ms"),
    "sc.t.tweaks": ("Змін OptimaX", "OptimaX changes"),
    "sc.t.tweaks_d": ("усі можна повернути", "all reversible"),
    "sc.footer": ("Перевірено замірами · кожну зміну можна повернути одним кліком",
                  "Verified by measurements · every change can be undone in one click"),
    # ── 7.1.1: аварійний відкат повертає й DNS фільтра реклами ──
    "rs.cmd_audio": ("Звук: Windows не дала змінити налаштування пристроїв звідси. Відкрийте OptimaX, «Резервні копії», і "
                     "поверніть ці зміни там.",
                     "Sound: Windows did not allow changing device settings from here. Open OptimaX, Backups, and undo "
                     "these changes there."),
    "rs.cmd_dns": ("DNS адаптерів, як до фільтра реклами",
                   "Adapter DNS as before the ad filter"),
    # ── 7.1.1: файл у папці гри ──
    "e.file_link": ("Файл не покладено: на шляху {path} є посилання (junction чи symlink) — воно може вести в чужу "
                    "папку",
                    "File not placed: the path {path} contains a link (junction or symlink) that may lead to another "
                    "folder"),
    # ── аудит 7.9: екран і OneDrive ──
    "v79a.hz_back": ("🖥 Екран: повернуто ваші {hz} Гц", "🖥 Display: your {hz} Hz restored"),
    "v79a.onedrive_fail": ("  ⚠ OneDrive не запустився знову — запустіть його з меню «Пуск»",
                           "  ⚠ OneDrive did not start again — launch it from the Start menu"),
}
