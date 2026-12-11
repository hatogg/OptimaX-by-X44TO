"""OptimaX — переклади 6.4: надійний відкат, перевірка оновлень, точні заміри FPS, діагностика, режими."""

STRINGS = {
    # ── ядро: помилки, права, конфлікти, журнал ──
    "e.need_admin": ("  · пропущено: потрібні права адміністратора",
                     "  · skipped: administrator rights required"),
    "e.need_admin_all": ("⚠ OptimaX запущено без прав адміністратора: зміни системних параметрів буде пропущено. "
                         "Перезапустіть програму від імені адміністратора.",
                         "⚠ OptimaX is running without administrator rights: system-wide changes will be skipped. "
                         "Restart the app as administrator."),
    "e.rolled_back": ("  ↩ те, що встигло змінитися, повернуто — система як до цього пункту",
                      "  ↩ what had already changed is reverted — the system is as before this item"),
    "e.rolled_back_part": ("  ⚠ повернуто не все: кроків лишилося {n} — вони в журналі, повторіть відкат пізніше",
                           "  ⚠ not everything was reverted: {n} step(s) left in the journal — retry the rollback later"),
    "e.conflict": ("  ⊘ «{title}» пропущено: суперечить «{other}» (друге просто перезаписало б перше)",
                   "  ⊘ “{title}” skipped: it conflicts with “{other}” (one would simply overwrite the other)"),
    "e.journal_fail": ("  ✗ Журнал відкату не записується ({err}). Щоб кожну зміну можна було повернути, OptimaX "
                       "зупинився й більше нічого не змінює. Перевірте вільне місце на диску й антивірус.",
                       "  ✗ The rollback journal can't be written ({err}). So that every change stays reversible, "
                       "OptimaX stopped and changes nothing else. Check free disk space and your antivirus."),
    "e.undo_partial": ("  ⚠ не вдалося повернути кроків: {n} — вони лишаються в журналі; повторіть відкат пізніше "
                       "або скористайтеся OptimaX-Rescue.cmd",
                       "  ⚠ {n} step(s) could not be reverted — they stay in the journal; retry later "
                       "or use OptimaX-Rescue.cmd"),
    "e.recover_tweak": ("[↩] «{title}»: застосування обірвалося під час аварійного закриття — повертаю те, що "
                        "встигло змінитися",
                        "[↩] “{title}”: applying was cut off by a crash — reverting what had already changed"),

    "opt.conflict_off": ("«{other}» вимкнено: суперечить «{title}»",
                         "“{other}” turned off: it conflicts with “{title}”"),
    "rv.conflict": ("суперечить «{other}» — буде пропущено",
                    "conflicts with “{other}” — will be skipped"),

    # ── відновлення після аварійного завершення OptimaX ──
    "rec.title": ("Відновлення після аварії", "Crash recovery"),
    "rec.tweak_done": ("«{title}» застосовувалася, коли OptimaX аварійно закрилася, — її повернуто",
                       "“{title}” was being applied when OptimaX crashed — it has been reverted"),
    "rec.apply_t": ("Застосування змін {when} обірвалося",
                    "Applying changes on {when} was cut off"),
    "rec.apply_d": ("OptimaX закрилася аварійно (збій, синій екран чи вимкнення світла), не завершивши пакет. "
                    "Змін цього пакета вже застосовано: {n}. Якщо ПК поводиться дивно — відкотіть їх.",
                    "OptimaX closed unexpectedly (a crash, a blue screen or a power cut) before the batch finished. "
                    "{n} change(s) of that batch are already applied. If the PC acts up, roll them back."),
    "rec.undo_t": ("Відкат змін {when} не завершився",
                   "Rolling back changes on {when} did not finish"),
    "rec.undo_d": ("OptimaX закрилася посеред відкату. Ще не повернуто змін: {n}.",
                   "OptimaX closed in the middle of a rollback. {n} change(s) are not reverted yet."),
    "rec.revert": ("Відкотити ({n})", "Roll back ({n})"),
    "rec.finish": ("Завершити відкат ({n})", "Finish the rollback ({n})"),
    "rec.keep": ("Залишити", "Keep"),
    "rec.kept": ("Зміни залишено. Відкотити їх можна будь-коли в «Резервних копіях»",
                 "Changes kept. You can roll them back any time under Backups"),
    "rec.restored": ("Журнал відкату було пошкоджено — його відновлено з резервної копії",
                     "The rollback journal was damaged — it has been restored from the backup copy"),
    "rec.lost_t": ("Журнал відкату пошкоджено", "The rollback journal is damaged"),
    "rec.lost_d": ("Файл журналу зіпсований, а резервної копії немає. OptimaX може знайти свої зміни за знімком "
                   "початкових налаштувань Windows і повернути їх.",
                   "The journal file is corrupt and there is no backup copy. OptimaX can find its changes using the "
                   "snapshot of your original Windows settings and revert them."),
    "rec.lost_check": ("Перевірити", "Check"),

    # ── знімок початкових налаштувань ──
    "bl.title": ("Початкові налаштування Windows", "Original Windows settings"),
    "bl.card_d": ("Перед першою зміною OptimaX запам'ятовує, якими були всі параметри, що їх може змінити. "
                  "Якщо журнал відкату загубиться, за цим знімком OptimaX знайде свої зміни й поверне їх.",
                  "Before its first change OptimaX records every setting it may change. If the rollback journal is "
                  "ever lost, OptimaX uses this snapshot to find its changes and revert them."),
    "bl.state": ("Знімок від {when}: параметрів — {n}",
                 "Snapshot from {when}: {n} settings"),
    "bl.none": ("Знімка ще немає — OptimaX зробить його перед першою зміною",
                "No snapshot yet — OptimaX takes one before its first change"),
    "bl.saved": ("  · знімок початкових налаштувань Windows збережено (параметрів: {n})",
                 "  · snapshot of the original Windows settings saved ({n} settings)"),
    "bl.check": ("Знайти зміни без запису", "Find unrecorded changes"),
    "bl.restore": ("Повернути початкові", "Restore the originals"),
    "bl.restore_n": ("Повернути початкові ({n})", "Restore the originals ({n})"),
    "bl.restore_q": ("Параметрів, які мають значення оптимізацій OptimaX, але відсутні в журналі відкату: {n}. "
                     "Повернути їм значення, які були до OptimaX?",
                     "{n} setting(s) have OptimaX optimization values but no record in the rollback journal. "
                     "Restore the values they had before OptimaX?"),
    "bl.found": ("Знайдено змін без запису в журналі: {n}",
                 "Changes without a journal record found: {n}"),
    "bl.clean": ("Усе, що змінювала OptimaX, є в журналі відкату",
                 "Everything OptimaX changed is in the rollback journal"),
    "bl.more": ("…і ще {n}", "…and {n} more"),
    "bl.restored": ("\nПовернуто параметрів: {n}", "\nSettings restored: {n}"),
    # ── перевірка завантажених файлів (оновлення, PresentMon) ──
    "vf.checking": ("  · перевірка файлу: контрольна сума SHA-256 і цифровий підпис…",
                    "  · verifying the file: SHA-256 checksum and digital signature…"),
    "vf.ok": ("  ✓ файл перевірено: SHA-256 збігається, підпис — {sig}",
              "  ✓ file verified: SHA-256 matches, signature: {sig}"),
    "vf.sig.valid": ("дійсний", "valid"),
    "vf.sig.unsigned": ("відсутній (збірка без сертифіката)",
                        "none (build without a certificate)"),
    "vf.sig.unknown": ("не перевірявся", "not checked"),
    "vf.sig.invalid": ("недійсний", "invalid"),
    "vf.no_hash": ("Для {name} не опубліковано контрольної суми — запускати неперевірений файл з правами "
                   "адміністратора OptimaX не буде.",
                   "No checksum is published for {name} — OptimaX won't run an unverified file with administrator "
                   "rights."),
    "vf.sources_differ": ("Контрольні суми {name} з GitHub і з SHA256SUMS.txt не збігаються — реліз пошкоджено "
                          "або підмінено.",
                          "The {name} checksums from GitHub and from SHA256SUMS.txt differ — the release is damaged "
                          "or tampered with."),
    "vf.hash_mismatch": ("Файл {name} пошкоджено або підмінено: SHA-256 {got}… замість {exp}…",
                         "{name} is damaged or tampered with: SHA-256 {got}… instead of {exp}…"),
    "vf.sig_invalid": ("Цифровий підпис {name} недійсний ({code}) — файл змінено після підписання.",
                       "The digital signature of {name} is invalid ({code}) — the file was changed after signing."),
    "vf.sig_missing": ("{name} не має дійсного цифрового підпису, хоча ця збірка OptimaX підписана — "
                       "оновлення від когось іншого не встановлюється.",
                       "{name} has no valid digital signature although this OptimaX build is signed — an update "
                       "from someone else is not installed."),
    "vf.sig_other": ("{name} підписано іншим видавцем ({who}), а не {want}.",
                     "{name} is signed by a different publisher ({who}), not {want}."),
    "vf.fail_t": ("Оновлення не встановлено", "The update was not installed"),
    "vf.fail_d": ("{why}\n\nOptimaX не запускає файли, які не пройшли перевірку. Можна завантажити оновлення "
                  "вручну зі сторінки релізу й звірити контрольну суму з SHA256SUMS.txt.",
                  "{why}\n\nOptimaX doesn't run files that fail verification. You can download the update "
                  "manually from the release page and compare its checksum with SHA256SUMS.txt."),

    # ── тест FPS: кілька прогонів, медіана, похибка ──
    "fps.runs_3": ("3 прогони", "3 runs"),
    "fps.runs_5": ("5 прогонів", "5 runs"),
    "fps.runs_tip": ("Скільки разів поспіль міряти. Результат — медіана: один невдалий прогін її не зсуне, а розкид "
                     "між прогонами показує похибку вимірювання.",
                     "How many times in a row to measure. The result is the median: one bad run won't shift it, and "
                     "the spread between runs shows the measurement error."),
    "fps.runs_q": ("Прогонів поспіль: {n}, з короткими паузами (разом ≈{total} хв). Увесь цей час лишайтеся в тій "
                   "самій сцені.",
                   "{n} runs in a row with short pauses (≈{total} min in total). Stay in the same scene the whole "
                   "time."),
    "fps.run_of": ("Прогін {i} з {n}", "Run {i} of {n}"),
    "fps.run_failed": ("  ⚠ прогін {i} не вдався: {err}", "  ⚠ run {i} failed: {err}"),
    "fps.runs_log": ("  ✓ медіана {n} прогонів: FPS {avg}, 1% low {low}, розкид FPS {sp}",
                     "  ✓ median of {n} runs: FPS {avg}, 1% low {low}, FPS spread {sp}"),
    "fps.dropped": (" · відкинуто невдалих прогонів: {n}",
                    " · bad runs dropped: {n}"),
    "fps.before_n": ("До (медіана {n})", "Before (median of {n})"),
    "fps.after_n": ("Після (медіана {n})", "After (median of {n})"),
    "fps.change": ("Зміна ± похибка", "Change ± error"),
    "fps.delta": ("{d}% ± {m}%", "{d}% ± {m}%"),
    "fps.sig": ("Зміна більша за похибку вимірювання — її не пояснити випадковістю",
                "The change exceeds the measurement error — chance can't explain it"),
    "fps.not_sig": ("Зміна в межах похибки — може бути випадковою",
                    "The change is within the measurement error — it may be random"),
    "fps.stutters_pm": ("Фризи за хвилину", "Stutters per minute"),
    "fps.smooth": ("Плавність (100 — ідеально рівні кадри)",
                   "Smoothness (100 = perfectly even frames)"),
    "fps.v2.better": ("Приріст підтверджено: FPS {avg}%, 1% low {low}% — більше за похибку вимірювання ±{m}%",
                      "Gain confirmed: FPS {avg}%, 1% low {low}% — more than the ±{m}% measurement error"),
    "fps.v2.same": ("Різниці немає: FPS {avg}%, 1% low {low}% — у межах похибки вимірювання ±{m}%",
                    "No real difference: FPS {avg}%, 1% low {low}% — within the ±{m}% measurement error"),
    "fps.v2.worse": ("Стало гірше: FPS {avg}%, 1% low {low}% — більше за похибку ±{m}%; можна відкотити зміни між "
                     "замірами",
                     "Got worse: FPS {avg}%, 1% low {low}% — more than the ±{m}% error; you can roll back the changes "
                     "made between the measurements"),
    "fps.smooth_up": ("Кадри рівніші (+{d} плавності).",
                      "Frames are more even (+{d} smoothness)."),
    "fps.smooth_down": ("Кадри менш рівні (−{d} плавності).",
                        "Frames are less even (−{d} smoothness)."),
    "fps.low_conf": ("Один із замірів зроблено одним прогоном (до 6.4) — похибку оцінено приблизно. Повторіть "
                     "заміри, щоб висновок був точним.",
                     "One of the measurements is a single run (before 6.4), so the error is only estimated. Measure "
                     "again for a precise verdict."),

    # ── розумна оптимізація: похибка й зміни без ефекту ──
    "sm.margin_sig": ("Похибка вимірювання ±{m}% (заміри: {nb} до, {na} після) — зміна більша за неї, це не "
                      "випадковість.",
                      "Measurement error ±{m}% ({nb} runs before, {na} after) — the change exceeds it, so it's not "
                      "random."),
    "sm.margin_ns": ("Похибка вимірювання ±{m}% (заміри: {nb} до, {na} після) — зміна в її межах, доведеного "
                     "приросту немає.",
                     "Measurement error ±{m}% ({nb} runs before, {na} after) — the change is within it, so there's "
                     "no proven gain."),
    "sm.no_effect_btn": ("Прибрати зміни без ефекту", "Remove changes with no effect"),
    "sm.no_effect_btn_n": ("Прибрати зміни без ефекту ({n})",
                           "Remove changes with no effect ({n})"),
    "sm.no_effect_q": ("Заміри не показали приросту FPS понад похибку. Відкотити зміни продуктивності, які "
                       "перевірялися ({n})? Приватність, реклама й очищення залишаться. Зважте: частина змін "
                       "(таймер, миша) впливає на відгук, а не на FPS.",
                       "The measurements showed no FPS gain beyond the error. Roll back the performance changes that "
                       "were tested ({n})? Privacy, ads and cleanup stay. Note: some changes (timer, mouse) affect "
                       "responsiveness, not FPS."),

    # ── головне обмеження продуктивності ──
    "lim.head": ("Головне обмеження: {what} — {pct}% часу",
                 "Main limit: {what} — {pct}% of the time"),
    "lim.head_fps": ("Під час заміру FPS обмежував: {what} ({pct}% часу)",
                     "During the measurement FPS was limited by: {what} ({pct}% of the time)"),
    "lim.second": ("Інколи також: {what}.", "Sometimes also: {what}."),
    "lim.cpu": ("процесор", "the CPU"),
    "lim.gpu": ("відеокарта", "the graphics card"),
    "lim.ram": ("оперативна пам'ять", "RAM"),
    "lim.disk": ("диск", "the drive"),
    "lim.thermal": ("перегрів", "overheating"),
    "lim.power": ("обмеження живлення", "the power limit"),
    "lim.none": ("ніщо із заліза", "nothing in the hardware"),
    "lim.mixed": ("різне, без явного лідера", "a mix, no clear leader"),
    "lim.cpu.d": ("Відеокарта чекає на процесор. Допоможуть менше фонових програм, пріоритет гри, план живлення; "
                  "у грі — нижчі налаштування, що навантажують процесор (дальність, натовпи, фізика).",
                  "The graphics card waits for the CPU. Fewer background apps, game priority and the power plan "
                  "help; in game, lower CPU-heavy settings (draw distance, crowds, physics)."),
    "lim.gpu.d": ("Відеокарта працює на повну — це нормально для гри. Більше FPS дадуть нижча роздільність чи "
                  "якість, DLSS/FSR; твіки процесора тут FPS не додадуть.",
                  "The graphics card is fully used — normal for a game. Lower resolution or quality, DLSS/FSR add "
                  "FPS; CPU tweaks won't."),
    "lim.ram.d": ("Пам'яті бракує, Windows підкачує з диска — звідси фризи. Закрийте браузер і фонові програми; "
                  "найкраще — додати пам'ять.",
                  "RAM runs out and Windows pages to disk — hence the stutters. Close the browser and background "
                  "apps; adding RAM helps most."),
    "lim.disk.d": ("Диск зайнятий майже весь час — гра довантажує дані повільно. Допоможуть менше фонового "
                   "індексування й оновлень, а найбільше — SSD.",
                   "The drive is busy nearly all the time and the game loads data slowly. Less background indexing "
                   "and updates help; an SSD helps most."),
    "lim.thermal.d": ("Залізо перегрівається й скидає частоти. Спершу охолодження: пил, термопаста, підставка для "
                      "ноутбука. Твіки, що підвищують частоти й нагрів, OptimaX не пропонуватиме.",
                      "The hardware overheats and drops clocks. Cooling first: dust, thermal paste, a laptop stand. "
                      "OptimaX won't offer tweaks that raise clocks and heat."),
    "lim.power.d": ("Процесор обмежує план живлення чи режим енергозбереження. Допоможе план «Максимальна "
                    "продуктивність» (на ноутбуці — від розетки).",
                    "The power plan or power saving limits the CPU. The Ultimate Performance plan helps (on a laptop, "
                    "when plugged in)."),
    "lim.none.d": ("Ні процесор, ні відеокарта не завантажені повністю — FPS, імовірно, обмежує ліміт кадрів, V-Sync "
                   "чи сама гра. Оптимізації Windows тут мало що змінять.",
                   "Neither the CPU nor the GPU is fully loaded — FPS is probably capped by a frame limiter, V-Sync "
                   "or the game itself. Windows tweaks will change little here."),
    "lim.mixed.d": ("Обмеження змінюється від сцени до сцени — план лишається загальним.",
                    "The limit changes from scene to scene, so the plan stays general."),

    # ── режими оптимізації ──
    "opt.mode_modes": ("Режими", "Modes"),
    "mode.safe.t": ("Безпечний", "Safe"),
    "mode.safe.sub": ("Мінімум ризику", "Minimal risk"),
    "mode.safe.d": ("Телеметрія, реклама, зайві фонові процеси. Лише зміни з низьким ризиком, кожну можна відкотити; "
                    "служби, живлення й драйвери не змінюються.",
                    "Telemetry, ads, needless background work. Only low-risk changes, each one reversible; services, "
                    "power and drivers stay untouched."),
    "mode.gaming.t": ("Ігровий", "Gaming"),
    "mode.gaming.sub": ("Максимум FPS із доказом", "Max FPS, with proof"),
    "mode.gaming.d": ("Лише те, що допомагає саме вашому залізу і саме тому, що обмежує FPS. Після застосування "
                      "OptimaX заміряє результат і прибере зміни, які шкодять.",
                      "Only what helps your hardware and what actually limits your FPS. After applying, OptimaX "
                      "measures the result and removes changes that hurt."),
    "mode.lowend.t": ("Слабкий ПК", "Low-end PC"),
    "mode.lowend.sub": ("Мало пам'яті, HDD, старе залізо",
                        "Little RAM, an HDD, old hardware"),
    "mode.lowend.d": ("Звільняє пам'ять і диск: без анімацій і прозорості, менше фонових програм та індексування. "
                      "Якщо діагностика бачить нестачу пам'яті чи диска — додає й зміни саме для них.",
                      "Frees RAM and disk: no animations or transparency, fewer background apps and less indexing. If "
                      "the diagnosis sees RAM or disk running short, it adds changes for exactly that."),
    "mode.manual.t": ("Ручний", "Manual"),
    "mode.manual.sub": ("Повний контроль", "Full control"),
    "mode.manual.d": ("Усі оптимізації за розділами: пояснення, поточний стан і що саме зміниться. Вибираєте самі.",
                      "All optimizations by section: explanations, current state and what exactly changes. You pick."),
    "mode.manual.count": ("Нічого не вибрано заздалегідь", "Nothing is preselected"),
    "mode.rec": ("рекомендовано", "recommended"),
    "mode.count": ("Для вашого ПК: змін — {n}", "For your PC: {n} changes"),
    "mode.proven": ("допомогли на цьому ПК (заміряно окремо) — {n}",
                    "{n} helped on this PC (measured on their own)"),
    "mode.pack": ("були в пакетах із приростом — {n}",
                  "{n} were in batches that gained FPS"),
    "mode.smart_note": ("Результат буде заміряно: залишиться лише те, що не шкодить.",
                        "The result will be measured: only changes that don't hurt stay."),
    "mode.view": ("Переглянути план", "Review the plan"),
    "mode.open_expert": ("Відкрити експертне меню", "Open the expert menu"),
    "mode.why": ("Що не ввійшло ({n})", "Left out ({n})"),
    "mode.why_t": ("Що не ввійшло в план і чому", "What was left out and why"),
    "mode.why_sub": ("План складено для вашого ПК: залізо, що обмежує FPS, і результати попередніх замірів.",
                     "The plan is built for your PC: hardware, what limits FPS and earlier measurements."),
    "mode.limit": ("За останнім заміром FPS обмежує {what} — «Ігровий» план враховує це.",
                   "In the latest measurement FPS was limited by {what} — the Gaming plan takes this into account."),
    "mode.limit_weak": ("За останнім заміром явного обмеження немає (найчастіше — {what}), тож план загальний.",
                        "The latest measurement shows no clear limit (most often {what}), so the plan is general."),
    "mode.limit_none": ("Ще невідомо, що обмежує FPS на цьому ПК. Запустіть «Чому лагає?» або тест FPS у грі — "
                        "і «Ігровий» план стане точнішим.",
                        "It's not known yet what limits FPS on this PC. Run “Why does it lag?” or an in-game FPS test "
                        "and the Gaming plan gets more precise."),
    "mode.diag_btn": ("Діагностика", "Diagnose"),
    "why.na": ("не підходить цьому залізу чи версії Windows",
               "doesn't fit this hardware or Windows version"),
    "why.block": ("шкодить на такому залізі", "harmful on this hardware"),
    "why.harmful": ("шкодило саме на цьому ПК — так показали заміри розумної оптимізації",
                    "hurt this very PC — smart optimization measurements showed it"),
    "why.no_effect": ("двічі не дало ефекту понад похибку в замірах на цьому ПК",
                      "twice showed no effect beyond the measurement error on this PC"),
    "why.limit": ("не допоможе: FPS обмежує {limit}",
                  "won't help: FPS is limited by {limit}"),
    "why.hot": ("підвищує нагрів, а залізо вже перегрівається",
                "adds heat, and the hardware already overheats"),
    "why.conflict": ("суперечить «{other}»", "conflicts with “{other}”"),
    "why.not_reversible": ("не відкочується", "can't be rolled back"),

    "bk.partial": ("відкат не завершено", "rollback incomplete"),
    "bk.partial_d": ("Частину кроків не вдалося повернути — повторіть відкат або скористайтеся OptimaX-Rescue.cmd",
                     "Some steps could not be reverted — retry the rollback or use OptimaX-Rescue.cmd"),
    # 6.7 — захищені папки й задачі планувальника
    "e.reg_denied": ("Windows не дає змінити {where} (доступ заборонено навіть адміністратору). Крок лишився в журналі "
                     "— повторіть відкат після перезапуску ПК",
                     "Windows won't let {where} be changed (access denied even for administrators). The step stays in "
                     "the journal — retry the rollback after restarting the PC"),
    "e.undo_bad": ("Запис відкату пошкоджений або підкинутий — його не виконано: {what}",
                   "The rollback record is damaged or planted — it was not run: {what}"),
    "e.file_system": ("Файл не покладено: {path} веде в системну папку Windows",
                      "File not placed: {path} leads into a Windows system folder"),
    "e.task_untrusted": ("Ця копія OptimaX лежить поза Program Files — її exe може підмінити будь-яка програма, тож "
                         "задачі з правами адміністратора (автозапуск, розклад, DNS-фільтр) для неї не створюються. "
                         "Встановіть OptimaX інсталятором, щоб ними користуватися.",
                         "This copy of OptimaX is outside Program Files — any program could replace its exe, so tasks "
                         "with administrator rights (autostart, schedule, DNS filter) aren't created for it. Install "
                         "OptimaX with the installer to use them."),
    "e.task_removed": ("Прибрано задачу «{name}»: вона запускала з правами адміністратора {path} — файл, який може "
                       "підмінити будь-яка програма",
                       "Removed the “{name}” task: it ran {path} with administrator rights — a file any program could "
                       "replace"),
}
