"""OptimaX 7.8 — рядки інтерфейсу (net). Кожен ключ: (українська, English)."""

STRINGS = {
    "v78n.wg_reboot": ("  Перезавантажте ПК, щоб завершити встановлення.",
                       "  Restart the PC to finish the installation."),
    "v78n.ping_refused": ("  · {host}: порт {port} закритий, але сервер відповідає. Вкажіть інший порт (адреса:порт).",
                          "  · {host}: port {port} is closed, but the server answers. Try another port (address:port)."),
    # ── оверлей: рядок пінгу (gameserver.overlay_line) ──
    "v78n.ov.ping": ("Пінг {ms} мс", "Ping {ms} ms"),
    "v78n.ov.approx": ("≈ {ms} мс", "≈ {ms} ms"),
    "v78n.ov.none": ("— мс · сервер не знайдено", "— ms · server not found"),
    "v78n.ov.inet": ("{ms} мс · інтернет", "{ms} ms · internet"),
    "v78n.ov.search": ("— мс · шукаю сервер…", "— ms · looking for the server…"),
    "v78n.ov.wait": ("— мс · міряю…", "— ms · measuring…"),
    "v78n.ov.noreply": ("— мс · сервер не відповідає на ping", "— ms · the server doesn't answer ping"),
    "v78n.ov.admin": ("— мс · потрібні права адміністратора", "— ms · administrator rights needed"),
    "v78n.ov.error": ("— мс · журнал мережі недоступний", "— ms · network event log unavailable"),
    "v78n.ov.off": ("— мс · пінг до сервера вимкнено (Мережа)", "— ms · server ping is off (Network)"),
    "v78n.ov.opt": ("Показувати пінг до сервера гри (сторінка «Мережа» → «Сервери ігор»)",
                    "Show the ping to the game server (Network page → Game servers)"),

    # ── сторінка «Мережа»: блок «Сервери ігор» ──
    "v78n.title": ("Сервери ігор", "Game servers"),
    "v78n.sub": ("Під час гри OptimaX коротко (12 с на старті, далі раз на 3 хв, а поки сервер не знайдено — раз на "
                 "хвилину) дивиться журнал мережі Windows, з якою адресою гра обмінюється найбільше, і раз на 2 с "
                 "міряє пінг до неї. Якщо сервер не відповідає на ping — пінг до останнього вузла перед ним, з "
                 "позначкою «≈». Поки сервер не знайдено — пінг до 1.1.1.1 (Cloudflare), щоб було видно сам інтернет.",
                 "While you play, OptimaX briefly (12 s at launch, then once every 3 min, or once a minute until the "
                 "server is found) reads the Windows network event log to see which address the game exchanges the "
                 "most traffic with, and pings it every 2 s. If the server doesn't answer ping, the last hop before "
                 "it is measured and marked with «≈». Until the server is found, OptimaX pings 1.1.1.1 (Cloudflare) "
                 "to show the internet itself."),
    "v78n.enable": ("Шукати сервер гри й міряти пінг під час гри",
                    "Find the game server and measure ping while playing"),
    "v78n.weak": ("На процесорі з 4 потоками чи менше типово вимкнено: фонова робота посеред гри там помітна. "
                  "Можна увімкнути самому.",
                  "Off by default on CPUs with 4 threads or fewer: background work mid-game is noticeable there. "
                  "You can turn it on yourself."),
    "v78n.admin_note": ("Для журналу мережі потрібні права адміністратора — без них сервер не знайти. Пінг до вже "
                        "збереженого сервера («Перевірити») працює й так.",
                        "The network event log needs administrator rights; without them the server can't be found. "
                        "Pinging an already saved server (Check) still works."),
    "v78n.empty": ("Ще немає жодного сервера: він з'явиться тут після гри з увімкненою функцією.",
                   "No servers yet: one appears here after you play with this feature on."),
    "v78n.line": ("{ep} · {proto} · бачено {when}", "{ep} · {proto} · seen {when}"),
    "v78n.median": ("медіана {ms} мс", "median {ms} ms"),
    "v78n.via_hop": ("сервер не відповідає на ping — міряємо вузол перед ним {hop}",
                     "the server doesn't answer ping, so the hop before it is measured: {hop}"),
    "v78n.check": ("Перевірити", "Check"),
    "v78n.res_ok": ("{ms} мс · {ok}/{n}", "{ms} ms · {ok}/{n}"),
    "v78n.res_approx": ("≈ {ms} мс · {ok}/{n}", "≈ {ms} ms · {ok}/{n}"),
    "v78n.res_none": ("не відповідає на ping", "doesn't answer ping"),
    "v78n.live": ("зараз у грі", "in game now"),
    "v78n.check_log": ("  · пінг {addr}: {ms} мс, відповідей {ok}/{n}", "  · ping {addr}: {ms} ms, {ok}/{n} replies"),
    "v78n.orphans": ("Зупинено залишені сесії журналу мережі: {n}", "Stopped leftover network log sessions: {n}"),
}
