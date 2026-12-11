"""Тексти розділу «Відеокарта» (паспорт як у GPU-Z): (uk, en)."""
STRINGS = {
    "gz.title": ("Відеокарти", "Graphics cards"),
    "gz.none": ("Відеоадаптерів на шині PCI не знайдено.",
                "No graphics adapters found on the PCI bus."),
    "gz.loading": ("Читаю відомості про відеокарти…", "Reading graphics card info…"),
    "gz.failed": ("Не вдалося прочитати відеокарти — спробуйте «Оновити»",
                  "Could not read the graphics cards — try Refresh"),
    "gz.refresh": ("Оновити", "Refresh"),
    "gz.probe": ("Перевірити DirectX / Vulkan", "Check DirectX / Vulkan"),
    "gz.probing": ("Перевіряю…", "Checking…"),
    "gz.g.device": ("Пристрій", "Device"),
    "gz.g.bus": ("Шина", "Bus interface"),
    "gz.g.memory": ("Пам'ять", "Memory"),
    "gz.g.sensors": ("Частоти й датчики", "Clocks and sensors"),
    "gz.g.api": ("Графічні API", "Graphics APIs"),
    "gz.g.notes": ("Висновки", "Notes"),
    "gz.name": ("Назва", "Name"),
    "gz.vendor": ("Виробник GPU", "GPU vendor"),
    "gz.subvendor": ("Виробник плати", "Subvendor"),
    "gz.device_id": ("ID пристрою", "Device ID"),
    "gz.revision": ("Ревізія", "Revision"),
    "gz.role": ("Роль", "Role"),
    "gz.kind.dgpu": ("дискретна", "discrete"),
    "gz.kind.igpu": ("вбудована", "integrated"),
    "gz.kind.mining": ("майнінгова, без відеовиходів",
                       "mining card, no video outputs"),
    "gz.display": ("монітор підключено до неї", "drives the monitor"),
    "gz.driver": ("Драйвер", "Driver version"),
    "gz.driver_date": ("Дата драйвера", "Driver date"),
    "gz.vbios": ("Відео-BIOS", "BIOS version"),
    "gz.src_reg": ("за драйвером", "per driver"),
    "gz.location": ("Адреса PCI", "PCI address"),
    "gz.bus_cur": ("Зараз", "Current link"),
    "gz.bus_max": ("Максимум карти", "Card maximum"),
    "gz.rebar": ("Resizable BAR", "Resizable BAR"),
    "gz.rebar_on": ("Так — BAR {mb} MB", "Yes — BAR {mb} MB"),
    "gz.rebar_off": ("Ні — BAR {mb} MB", "No — BAR {mb} MB"),
    "gz.mem_size": ("Обсяг", "Memory size"),
    "gz.mem_shared": ("{mb} MB (+ до {shared} MB з ОЗП)",
                      "{mb} MB (+ up to {shared} MB of system RAM)"),
    "gz.mem_type": ("Тип", "Memory type"),
    "gz.bus_width": ("Ширина шини", "Bus width"),
    "gz.mem_used": ("Зайнято", "Memory used"),
    "gz.clock": ("Частота GPU", "GPU clock"),
    "gz.clock_max": ("Частота GPU, макс.", "GPU clock, max"),
    "gz.mem_clock": ("Частота пам'яті", "Memory clock"),
    "gz.mem_clock_max": ("Частота пам'яті, макс.", "Memory clock, max"),
    "gz.temp": ("Температура", "Temperature"),
    "gz.load": ("Завантаження", "GPU load"),
    "gz.power": ("Споживання", "Board power"),
    "gz.fan": ("Вентилятор", "Fan"),
    "gz.dx12": ("DirectX 12", "DirectX 12"),
    "gz.dx12_yes": ("Так (пристрій D3D12, рівень 11_0)",
                    "Yes (D3D12 device, feature level 11_0)"),
    "gz.dx12_no": ("Ні — пристрій D3D12 не створюється",
                   "No — a D3D12 device cannot be created"),
    "gz.vulkan": ("Vulkan", "Vulkan"),
    "gz.opengl": ("OpenGL", "OpenGL"),
    "gz.drv": ("драйвер", "driver"),
    "gz.f.full": ("Лінія працює на повну: {link}.",
                  "The link runs at full: {link}."),
    "gz.f.narrow": ("Карта працює на x{cur} замість x{max}: слот з меншою кількістю ліній, райзер або лінії, поділені "
                    "з іншим пристроєм (NVMe). Для майнінгу це байдуже, для ігор — вузьке місце, особливо коли кадри "
                    "йдуть шиною на вбудовану графіку.",
                    "The card runs at x{cur} instead of x{max}: a slot with fewer lanes, a riser, or lanes shared with "
                    "another device (NVMe). Irrelevant for mining, a bottleneck for games — especially when frames "
                    "travel over the bus to the integrated graphics."),
    "gz.f.slow_idle": ("Зараз PCIe {cur} замість {max}: у простої карта знижує швидкість лінії, щоб заощадити енергію. "
                       "Це не несправність — перевірте під навантаженням: запустіть гру чи GPU-тест і натисніть "
                       "«Оновити».",
                       "PCIe {cur} instead of {max} right now: at idle the card lowers the link speed to save power. "
                       "That is not a fault — check under load: start a game or the GPU test and press Refresh."),
    "gz.f.slow_pnp": ("Windows повідомляє PCIe {cur} замість {max}. Це значення може відображати стан на момент "
                      "запуску пристрою, а в простої карти знижують швидкість лінії, щоб заощадити енергію, — тож це "
                      "ще не несправність. Стан лінії під навантаженням для цієї карти тут не читається.",
                      "Windows reports PCIe {cur} instead of {max}. This value may reflect the state when the device "
                      "started, and cards lower the link speed at idle to save power — so it is not a fault by "
                      "itself. The link state under load is not read for this card here."),
    "gz.src_win": ("за Windows", "per Windows"),
    "gz.f.slow_load": ("Під навантаженням ({util}%) лінія PCIe {cur} замість {max}: слот чи плата підтримують лише "
                       "{cur}, або покоління обмежене в BIOS.",
                       "Under load ({util}%) the link is PCIe {cur} instead of {max}: the slot or board only supports "
                       "{cur}, or the generation is limited in the BIOS."),
    "gz.f.igpu_bus": ("Вбудована графіка — частина процесора, окремої лінії PCIe-слота в неї немає.",
                      "Integrated graphics is part of the CPU — it has no PCIe slot link of its own."),
    "gz.f.no_link": ("Windows не повідомила стан лінії PCIe для цієї карти.",
                     "Windows did not report the PCIe link state for this card."),
    "gz.f.rebar_off": ("Resizable BAR вимкнено, хоча ця карта його підтримує: увімкніть у BIOS «Above 4G Decoding» і "
                       "«Re-Size BAR Support».",
                       "Resizable BAR is off although this card supports it: enable Above 4G Decoding and Re-Size BAR "
                       "Support in the BIOS."),
    "gz.f.mining": ("Майнінгова карта без відеовиходів: монітор під'єднано до іншої карти, тож кадри гри копіюються "
                    "через шину PCIe.",
                    "Mining card without video outputs: the monitor is on another card, so game frames are copied "
                    "over the PCIe bus."),
    "gz.f.no_nvml": ("NVML (бібліотека драйвера NVIDIA) недоступна для цієї карти — частоти, температура й ширина шини "
                     "пам'яті невідомі.",
                     "NVML (the NVIDIA driver library) is not available for this card — clocks, temperature and "
                     "memory bus width are unknown."),
    "gz.f.sensors_other": ("Частоти й датчики тут читаються лише для NVIDIA (через NVML); для цієї карти — «—».",
                           "Clocks and sensors are read only for NVIDIA here (via NVML); for this card they are “—”."),
    "gz.f.no_probe": ("DirectX і Vulkan ще не перевірено — натисніть «Перевірити DirectX / Vulkan».",
                      "DirectX and Vulkan have not been checked yet — press Check DirectX / Vulkan."),
}
