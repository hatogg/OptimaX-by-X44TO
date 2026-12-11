"""Переклади профілів ігор (Game Booster 2.0, gameprof.py / pages_gameprof.py): українська, англійська."""

STRINGS = {
    # ── значення профілю ──
    "gprof.power.keep": ("Не змінювати", "Keep current"),
    "gprof.power.high": ("Висока продуктивність", "High performance"),
    "gprof.power.ultimate": ("Максимальна продуктивність", "Ultimate Performance"),
    "gprof.gpu.keep": ("Не змінювати", "Keep current"),
    "gprof.gpu.high": ("Висока продуктивність", "High performance"),
    "gprof.gpu.saving": ("Енергозбереження", "Power saving"),
    "gprof.prio.keep": ("Не змінювати", "Keep current"),
    "gprof.prio.normal": ("Звичайний", "Normal"),
    "gprof.prio.above": ("Вище звичайного", "Above normal"),
    "gprof.prio.high": ("Високий", "High"),
    "gprof.none": ("Нічого не змінює", "Changes nothing"),
    "gprof.sum_gpu": ("відеокарта: {v}", "GPU: {v}"),
    "gprof.sum_prio": ("пріоритет: {v}", "priority: {v}"),
    "gprof.sum_boost": ("режим гри", "game mode"),
    "gprof.sum_off": ("вимкнено ({v})", "off ({v})"),
    # ── журнал ──
    "gprof.t_power": ("Профіль гри: схема живлення «{plan}»",
                      "Game profile: power plan “{plan}”"),
    "gprof.t_gpu": ("Профіль гри {game}: відеокарта для {exe} — {mode}",
                    "Game profile {game}: GPU for {exe} — {mode}"),
    "gprof.power_on": ("  ✓ схема живлення: {plan}", "  ✓ power plan: {plan}"),
    "gprof.power_same": ("  потрібна схема живлення вже активна — нічого не змінено",
                         "  the required power plan is already active — nothing changed"),
    "gprof.power_booster": ("  схему живлення вже змінив режим гри — профіль її не чіпає, поверне режим гри",
                            "  game mode already changed the power plan — the profile leaves it, game mode restores "
                            "it"),
    "gprof.power_undo_fail": ("  ⚠ схему живлення повернути не вдалося — запис лишився в журналі відкату (повтор "
                              "пізніше або OptimaX-Rescue.cmd)",
                              "  ⚠ could not restore the power plan — the record stays in the undo journal (retry "
                              "later or OptimaX-Rescue.cmd)"),
    "gprof.gpu_mine": ("  {exe}: висока продуктивність уже задана в «Моїх іграх»",
                       "  {exe}: high performance is already set in My games"),
    "gprof.gpu_clash": ("  ⚠ {exe}: відеокарту для цього exe задано в «Моїх іграх» — зніміть там позначку, щоб "
                        "профіль міг її змінити",
                        "  ⚠ {exe}: the GPU for this exe is set in My games — clear it there so the profile can "
                        "change it"),
    "gprof.gpu_mining": ("  {exe}: уже призначено на майнінгову карту (висока продуктивність)",
                         "  {exe}: already assigned to the mining card (high performance)"),
    "gprof.gpu_undo_fail": ("  ⚠ попереднє налаштування відеокарти повернути не вдалося — нове не застосовано",
                            "  ⚠ could not restore the previous GPU setting — the new one was not applied"),
    "gprof.saved": ("  Профіль гри {game} збережено.",
                    "  Game profile {game} saved."),
    "gprof.removed": ("  Профіль гри {game} видалено.",
                      "  Game profile {game} removed."),
    "gprof.log_on": ("[►] Профіль гри: {game} запущено",
                     "[►] Game profile: {game} started"),
    "gprof.log_off": ("[↩] Профіль гри: {game} закрито — повертаю як було",
                      "[↩] Game profile: {game} closed — restoring"),
    "gprof.prio_set": ("  ✓ пріоритет {exe}: {prio}", "  ✓ {exe} priority: {prio}"),
    "gprof.prio_back": ("  ↩ пріоритет {exe} — як був", "  ↩ {exe} priority restored"),
    "gprof.prio_fail": ("  ⚠ пріоритет {exe} змінити не вдалося (захищений процес чи античит)",
                        "  ⚠ could not change {exe} priority (protected process or anti-cheat)"),
    "gprof.state_fail": ("  ⚠ стан профілю гри не записано ({err}) — після аварії пріоритет повернеться із "
                         "закриттям гри",
                         "  ⚠ game profile state not saved ({err}) — after a crash the priority resets when the game "
                         "closes"),
    "gprof.prio_skip": ("  {exe}: нестандартний пріоритет задано не OptimaX — не чіпаю",
                        "  {exe}: an unusual priority was set by something else — leaving it"),
    # ── інтерфейс ──
    "gprof.btn": ("Профіль", "Profile"),
    "gprof.title_short": ("Профіль гри", "Game profile"),
    "gprof.title": ("Профіль гри: {game}", "Game profile: {game}"),
    "gprof.sub": ("Вмикається сам, коли гра запускається, і повертає все як було, коли вона закривається (а після "
                  "аварійного закриття — під час наступного запуску OptimaX або через OptimaX-Rescue.cmd).",
                  "Turns on by itself when the game starts and restores everything when it closes (after a crash — "
                  "on the next OptimaX start or via OptimaX-Rescue.cmd)."),
    "gprof.enabled": ("Профіль увімкнено", "Profile on"),
    "gprof.enabled_d": ("Вимкнений профіль нічого не змінює, але налаштування зберігаються.",
                        "A disabled profile changes nothing but keeps its settings."),
    "gprof.power_t": ("Схема живлення під час гри", "Power plan while playing"),
    "gprof.power_d": ("Перемикається, коли гра запускається, і повертається, коли закривається. Кілька ігор "
                      "одночасно — найсильніша з потрібних.",
                      "Switches when the game starts and is restored when it closes. Several games at once — the "
                      "strongest one requested."),
    "gprof.gpu_t": ("Відеокарта для гри", "GPU for the game"),
    "gprof.gpu_d": ("Налаштування «Графіка» Windows для exe гри. Windows читає його під час запуску гри, тож воно "
                    "діє з наступного запуску й лишається, поки є профіль (відкат — у «Змінах»).",
                    "Windows Graphics setting for the game exe. Windows reads it when the game starts, so it applies "
                    "from the next launch and stays while the profile exists (undo — in Changes)."),
    "gprof.gpu_d_mining": ("На цьому ПК «висока продуктивність» — це майнінгова карта {gpu}.",
                           "On this PC “high performance” means the mining card {gpu}."),
    "gprof.prio_t": ("Пріоритет процесу гри", "Game process priority"),
    "gprof.prio_d": ("Лише для процесів з папки цієї гри. «Реального часу» немає навмисно: він може заморозити "
                     "систему. Ігри з античитом можуть не дозволити зміну — про це буде в журналі.",
                     "Only for processes from this game's folder. Realtime is left out on purpose: it can freeze "
                     "the system. Anti-cheat games may refuse the change — the log will say so."),
    "gprof.boost_t": ("Режим гри", "Game mode"),
    "gprof.boost_d": ("Увімкнути режим гри (його налаштування — у розділі «Ігри»), якщо він ще не ввімкнений, і "
                      "вимкнути, коли закриється остання гра, якій він потрібен.",
                      "Turn on game mode (its settings are on the Games page) if it is not on yet, and turn it off "
                      "when the last game that needs it closes."),
    "gprof.fps_t": ("FPS цієї гри", "This game's FPS"),
    "gprof.fps_none": ("Замірів ще немає. Тест «до» і «після» — у розділі «Діагностика»; фонові заміри робить "
                       "бібліотека, якщо є PresentMon.",
                       "No measurements yet. The before/after test is on the Diagnostics page; the library records "
                       "in the background if PresentMon is installed."),
    "gprof.fps_side": ("{what}: {avg} FPS · 1% low {low} · {when}",
                       "{what}: {avg} FPS · 1% low {low} · {when}"),
    "gprof.fps_before": ("До", "Before"),
    "gprof.fps_after": ("Після", "After"),
    "gprof.fps_v.better": ("Після змін: {d}% FPS — більше за похибку вимірювання.",
                           "After the changes: {d}% FPS — more than the measurement error."),
    "gprof.fps_v.same": ("Після змін: {d}% FPS — у межах похибки вимірювання.",
                         "After the changes: {d}% FPS — within the measurement error."),
    "gprof.fps_v.worse": ("Після змін: {d}% FPS — гірше, ніж до.",
                          "After the changes: {d}% FPS — worse than before."),
    "gprof.fps_bg": ("Фонові заміри бібліотеки", "Library background measurements"),
    "gprof.fps_row": ("{when} · {avg} FPS · 1% low {low}",
                      "{when} · {avg} FPS · 1% low {low}"),
    "gprof.fps_prof": ("з профілем", "with profile"),
    # 7.3: «що реально дало» — звичайні ігрові сесії з профілем проти сесій без нього
    "gprof.real_t": ("Що реально дало — звичайні ігри",
                     "What it really did — regular play"),
    "gprof.real_side": ("{what}: {avg} FPS · 1% low {low} · сесій: {n}",
                        "{what}: {avg} FPS · 1% low {low} · sessions: {n}"),
    "gprof.real_on": ("З профілем", "With profile"),
    "gprof.real_off": ("Без профілю", "Without profile"),
    "gprof.real_v.better": ("{d}% FPS у звичайних іграх — більше за розкид між сесіями ({m}%).",
                            "{d}% FPS in regular play — more than the session-to-session spread ({m}%)."),
    "gprof.real_v.same": ("{d}% FPS — у межах розкиду між сесіями ({m}%): різниці не видно.",
                          "{d}% FPS — within the session-to-session spread ({m}%): no visible difference."),
    "gprof.real_v.worse": ("{d}% FPS у звичайних іграх — гірше, ніж без профілю (розкид {m}%).",
                           "{d}% FPS in regular play — worse than without the profile (spread {m}%)."),
    "gprof.real_note": ("Сцени й карти в сесіях різні — це не лабораторний тест, а реальна гра.",
                        "Scenes and maps differ between sessions — this is real play, not a lab test."),
    "gprof.fps_open": ("Тест FPS", "FPS test"),
    "gprof.save": ("Зберегти", "Save"),
    "gprof.remove": ("Видалити профіль", "Remove profile"),
    "gprof.remove_q": ("Профіль гри {game} буде видалено, а налаштування відеокарти для неї — повернуто як до "
                       "OptimaX. Якщо гра зараз запущена, решта повернеться одразу.",
                       "The {game} profile will be removed and its GPU setting restored to how it was before "
                       "OptimaX. If the game is running now, the rest is restored right away."),
    "gprof.badge_on": ("● Профіль активний", "● Profile active"),
    "gprof.badge_set": ("Профіль", "Profile"),
    "gprof.active_since": ("Активний з {when}.", "Active since {when}."),
    "gprof.toast_on": ("Профіль гри {game} увімкнено", "Game profile {game} on"),
    "gprof.toast_off": ("Профіль гри {game}: усе повернуто",
                        "Game profile {game}: everything restored"),
    "gprof.toast_fail": ("Профіль гри {game}: частину змін не вдалося виконати — подробиці в журналі",
                         "Game profile {game}: some changes failed — see the log"),
    "gprof.recovered": ("Профіль гри: після аварійного закриття все повернуто",
                        "Game profile: everything restored after the crash"),
}
