"""OptimaX — переклади для встановлення, видалення та оновлень."""

STRINGS = {
    "lc.busy": ("OptimaX уже запущено, але він не відповідає. Зачекайте хвилину або завершіть OptimaX у Диспетчері "
                "завдань і відкрийте знову.",
                "OptimaX is already running but not responding. Wait a minute or end OptimaX in Task Manager and "
                "open it again."),
    "lc.cleanup": ("підготовка до видалення", "preparing to uninstall"),
    "lc.cleanup_done": ("Готово: відкочено змін — {n}, задачі планувальника прибрано.",
                        "Done: changes rolled back — {n}, scheduled tasks removed."),
    "lc.installed": ("встановлена версія", "installed"),
    "lc.portable": ("портативна версія", "portable"),
    "upd.title": ("Оновлення", "Updates"),
    "upd.sub": ("OptimaX сам перевіряє нові версії під час запуску й кожні кілька годин і оновлюється за кілька "
                "секунд — налаштування, ігри й журнал змін зберігаються.",
                "OptimaX checks for new versions at startup and every few hours and updates in seconds — settings, "
                "games and the change journal are kept."),
    "upd.auto": ("Перевіряти оновлення автоматично", "Check for updates automatically"),
    "upd.checking": ("  · перевіряю оновлення…", "  · checking for updates…"),
    "upd.latest": ("  · остання версія: {v}", "  · latest version: {v}"),
    "upd.downloading": ("Завантажую оновлення… {mb} МБ", "Downloading the update… {mb} MB"),
    "upd.downloaded": ("  ✓ оновлення завантажено", "  ✓ update downloaded"),
    "upd.banner_t": ("Доступна нова версія OptimaX {v}", "OptimaX {v} is available"),
    "upd.banner_d": ("Оновлення займе кілька секунд. Налаштування, ігри й журнал змін залишаться.",
                     "Updating takes a few seconds. Your settings, games and change journal are kept."),
    "upd.install": ("Оновити", "Update"),
    "upd.later": ("Пізніше", "Later"),
    "upd.side": ("Оновити до {v}", "Update to {v}"),
    "upd.tray_d": ("Натисніть, щоб відкрити OptimaX і оновити.",
                   "Click to open OptimaX and update."),
    "upd.fail": ("Не вдалося перевірити оновлення — немає зв'язку з GitHub",
                 "Couldn't check for updates — GitHub is unreachable"),
    "upd.found": ("Доступна версія {v}", "Version {v} is available"),
    "upd.none": ("У вас найновіша версія", "You have the latest version"),
    "upd.ask_t": ("Оновити до версії {v}?", "Update to version {v}?"),
    # 6.14: зупинка й мережа — окремо від «файл не пройшов перевірку»
    "upd.cancelled": ("Оновлення скасовано", "Update cancelled"),
    "upd.net_fail_t": ("Не вдалося завантажити оновлення", "Could not download the update"),
    "upd.net_fail_d": ("{why}\n\nСхоже на проблему з мережею чи сервером — файл не завантажився повністю, тож нічого "
                       "не запускалось. Спробуйте пізніше або завантажте оновлення зі сторінки релізу.",
                       "{why}\n\nThis looks like a network or server problem: the file did not download completely, so "
                       "nothing was run. Try again later or download the update from the release page."),
    "upd.ask_d": ("Зараз встановлено {cur}. OptimaX завантажить нову версію, закриється й сам запуститься знову.",
                  "You have {cur}. OptimaX will download the new version, close and start again by itself."),
    "upd.state_new": ("Доступна версія {v} (зараз {cur}).",
                      "Version {v} is available (you have {cur})."),
    "upd.state_ok": ("Версія {v} — найновіша. Перевірено: {when}.",
                     "Version {v} is the latest. Checked: {when}."),
    "upd.state_never": ("Версія {v}. Оновлення ще не перевірялися.",
                        "Version {v}. Updates haven't been checked yet."),
    "upd.state_fail": ("Версія {v}. Не вдалося зв'язатися з GitHub — перевірте інтернет або спробуйте пізніше.",
                       "Version {v}. Couldn't reach GitHub — check your connection or try again later."),
}
