"""OptimaX — тексти «Відновити winget» (wingetfix.py): (uk, en)."""

STRINGS = {
    "wg.title": ("Відновити winget", "Restore winget"),
    "wg.btn": ("Відновити winget", "Restore winget"),
    "wg.banner_d": (
        "winget входить до «Інсталятора програм» (App Installer). OptimaX може відновити його сама: повторно "
        "зареєструвати пакет, який уже є в Windows, а якщо його немає — встановити офіційні файли Microsoft "
        "з релізу OptimaX із перевіркою суми.",
        "winget comes with App Installer. OptimaX can restore it for you: re-register the package that is already "
        "in Windows or, if it is missing, install the official Microsoft files from the OptimaX release with a "
        "checksum check."),
    "wg.diag": ("winget: {what}", "winget: {what}"),
    "wg.d.ok": ("працює", "works"),
    "wg.d.register": ("«Інсталятор програм» є в Windows, але не зареєстрований для цього користувача",
                      "App Installer is in Windows but not registered for this user"),
    "wg.d.install": ("«Інсталятора програм» у Windows немає",
                     "App Installer is missing from Windows"),
    "wg.d.unsupported": ("winget працює лише з Windows 10 1809 (збірка 17763) і новіших — на цій версії Windows "
                         "його не встановити.",
                         "winget needs Windows 10 1809 (build 17763) or newer — it cannot be installed on this "
                         "version of Windows."),
    "wg.d.unknown": ("Не вдалося перевірити стан «Інсталятора програм» (PowerShell не відповів). Нічого не змінено.",
                     "Could not check App Installer (PowerShell gave no answer). Nothing was changed."),
    "wg.d.other_user": ("OptimaX запущена від іншого облікового запису",
                        "OptimaX runs under another account"),
    "wg.other_user": (
        "OptimaX працює від імені {me}, а за комп'ютером — {desk}. winget реєструється для кожного користувача "
        "окремо, тож він з'явився б у {me}, а не у вас. Нічого не змінено. Увійдіть у Windows як адміністратор "
        "або запустіть OptimaX зі свого облікового запису й повторіть.",
        "OptimaX runs as {me}, but {desk} is signed in at this PC. winget is registered per user, so it would "
        "appear for {me}, not for you. Nothing was changed. Sign in to Windows as an administrator or run OptimaX "
        "from your own account and try again."),
    "wg.no_desk": ("  · власника робочого столу визначити не вдалося — реєструємо для {me}",
                   "  · could not tell who owns the desktop — registering for {me}"),
    "wg.q_register": (
        "Крок 1, без завантаження: «Інсталятор програм» уже є в Windows — OptimaX повторно зареєструє його для "
        "{me} (Add-AppxPackage -RegisterByFamilyName) і перевірить, що winget запускається. Зміна записується в "
        "журнал: відкат прибере реєстрацію для {me}, а сам пакет лишиться в Windows, як і був.",
        "Step 1, no download: App Installer is already in Windows — OptimaX will re-register it for {me} "
        "(Add-AppxPackage -RegisterByFamilyName) and check that winget starts. The change goes into the journal: "
        "undo removes the registration for {me}, while the package itself stays in Windows as before."),
    "wg.q_repair": (
        "Крок 1, без завантаження: «Інсталятор програм» уже зареєстрований для {me}, але winget не працює. OptimaX "
        "зареєструє його повторно (Add-AppxPackage -RegisterByFamilyName) — це лише відновлює пакет. У журнал "
        "відкату така зміна не записується: стан «зареєстровано» той самий, що й до неї, повертати нічого.",
        "Step 1, no download: App Installer is already registered for {me}, but winget does not work. OptimaX will "
        "register it again (Add-AppxPackage -RegisterByFamilyName) — this only repairs the package. It is not "
        "written to the undo journal: the package stays registered just as before, so there is nothing to undo."),
    "wg.q_install": (
        "Крок 2: «Інсталятора програм» у Windows немає (LTSC, Server або його видалили). OptimaX завантажить "
        "близько {mb} МБ з власного релізу на GitHub — офіційні пакети Microsoft з релізу winget-cli "
        "(App Installer, VCLibs, UI.Xaml), перевірить SHA-256 кожного файлу і встановить їх для вашого "
        "облікового запису. Відкат із журналу прибере «Інсталятор програм»; фреймворки VCLibs і UI.Xaml "
        "лишаться — ними можуть користуватися інші програми.",
        "Step 2: App Installer is missing from Windows (LTSC, Server or removed). OptimaX will download about "
        "{mb} MB from its own GitHub release — the official Microsoft packages from the winget-cli release "
        "(App Installer, VCLibs, UI.Xaml), check the SHA-256 of every file and install them for your account. "
        "Undo from the journal removes App Installer; the VCLibs and UI.Xaml frameworks stay — other apps may "
        "use them."),
    "wg.t_register": ("winget: реєстрація «Інсталятора програм»",
                      "winget: App Installer registration"),
    "wg.t_install": ("winget: «Інсталятор програм» з релізу OptimaX",
                     "winget: App Installer from the OptimaX release"),
    "wg.repair_no_undo": ("  · пакет уже зареєстрований — повторна реєстрація лише відновлює його (без запису відкату)",
                          "  · the package is already registered — registering it again only repairs it (no undo "
                          "record)"),
    "wg.cleaned": ("  · розпаковані файли видалено з ProgramData",
                   "  · the unpacked files were removed from ProgramData"),
    "wg.btn_register": ("Зареєструвати", "Register"),
    "wg.btn_install": ("Завантажити й встановити", "Download and install"),
    "wg.s_check": ("Перевірка winget", "Checking winget"),
    "wg.s_register": ("Реєстрація «Інсталятора програм»",
                      "Registering App Installer"),
    "wg.s_verify": ("Перевірка winget --version", "Checking winget --version"),
    "wg.s_download": ("Завантаження з релізу OptimaX", "Downloading from the OptimaX "
                      "release"),
    "wg.s_unpack": ("Перевірка файлів", "Checking files"),
    "wg.s_install": ("Встановлення «Інсталятора програм»",
                     "Installing App Installer"),
    "wg.registering": ("[►] Реєстрація «Інсталятора програм» для {me}",
                       "[►] Registering App Installer for {me}"),
    "wg.installing": ("[►] Встановлення «Інсталятора програм» для {me}",
                      "[►] Installing App Installer for {me}"),
    "wg.absent": ("  · пакета в Windows немає — потрібне завантаження (крок 2)",
                  "  · the package is not in Windows — a download is needed (step 2)"),
    "wg.works": ("  ✓ winget працює {v}", "  ✓ winget works {v}"),
    "wg.ps_fail": ("  ✗ Add-AppxPackage: {err}", "  ✗ Add-AppxPackage: {err}"),
    "wg.reg_fail": ("Не вдалося зареєструвати «Інсталятор програм» — подробиці в журналі.",
                    "Could not register App Installer — see the log for details."),
    "wg.inst_fail": ("Не вдалося встановити «Інсталятор програм» — подробиці в журналі.",
                     "Could not install App Installer — see the log for details."),
    "wg.not_found_after": ("Команда виконалась, але winget так і не знайдено в папці пакета (або він не "
                           "запускається). Спробуйте перезавантажити ПК і повторити.",
                           "The command finished, but winget is still not found in the package folder (or does "
                           "not start). Restart the PC and try again."),
    "wg.no_asset": ("У релізах OptimaX немає файлів winget (OptimaX-WinGet-*.zip) — встановіть «Інсталятор "
                    "програм» з Microsoft Store.",
                    "The OptimaX releases have no winget files (OptimaX-WinGet-*.zip) — install App Installer "
                    "from the Microsoft Store."),
    "wg.downloading": ("[►] Завантаження {name} ({mb} МБ)",
                       "[►] Downloading {name} ({mb} MB)"),
    "wg.bad_file": ("Файл {name} не збігся із сумою — не встановлюємо.",
                    "{name} does not match its checksum — not installing."),
    "wg.arch": ("Для архітектури {arch} файлів winget немає.",
                "There are no winget files for the {arch} architecture."),
    "wg.no_deps": ("  · залежностей для {arch} у релізі немає — встановлюємо лише пакет",
                   "  · the release has no dependencies for {arch} — installing the package alone"),
}
