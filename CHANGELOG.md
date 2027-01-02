# Історія змін · Changelog

Формат — за [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/), версії — `VERSION` в `engine.py`.

## [Не випущено]

### Додано

- **«Звук» → «Для аудіофілів».**
  - *Корекція під вашу модель навушників:* понад 6000 моделей із бази AutoEq (MIT), пошук за частиною назви, видно, чиї
    заміри. Діє лише на вибраному пристрої, тож колонок не псує.
  - *Crossfeed:* трохи змішує канали, як від колонок, — музика не «розірвана» між вухами.
  - *Порівняння A/B:* «З обробкою» / «Без обробки» на однаковій гучності, щоб чути різницю, а не «голосніше».
- **«Звук» → «Для музики»:** *глибокий бас* (чути й у малих навушниках), *динамічний бас* (слухаєте тихо — басу більше,
  враховує й гучність Windows) і *лампове тепло*. Діє на весь звук, у грі вимикається саме.
- **«Звук» у грі.** «Захист від вибухів»: різкі постріли й вибухи тихішають, а кроки лишаються як є. Crossfeed у грі
  вимикається сам і повертається після неї.
- **«Чому були фризи»** у звіті після гри: скільки їх, що було тієї самої секунди (пам'ять, диск, відеопам'ять, перегрів,
  процесор), п'ять найдовших із часом і що зробити. Причини не видно — так і сказано. Потрібен увімкнений FPS-оверлей.
- **Клік → екран у тесті FPS:** скільки мілісекунд від натискання миші до кадру, до й після змін (від 15 натискань за
  замір). Монітор і саму мишу програма не бачить, тож у число вони не входять.
- **Вікно без рамки** у профілі гри: поставте в грі віконний режим, і OptimaX розтягне її на весь екран. На P106 так
  зникає ліміт 60 FPS у монопольному повноекранному режимі (Minecraft). Ігор із суворим античитом не чіпає.
- **Миша сідає — OptimaX нагадає** на старті гри й після неї (15 % і менше). Заряд тепер видно й у бездротових Logitech.

- **Розумна оптимізація: «Спершу головне».** Вимкнений XMP, одна планка пам'яті, монітор не в тій відеокарті — про це
  OptimaX каже до змін Windows, з типовою оцінкою приросту й кнопкою «Як виправити».
- **Процесорний тест.** Кадр, як у грі, яку обмежує процесор: пам'ять, ядра, пробудження потоків. Його можна вибрати для
  розумної оптимізації замість GPU-тесту, який змін Windows майже не бачить.
- **XMP і друга планка — з доказом.** «Заміряти й виправити» міряє до, а коли пам'ять стане іншою, OptimaX сам
  запропонує замір «після» й покаже різницю.
- **Контрольний замір після відкату:** якщо FPS не повернувся, винні не відкочені зміни, а нагрів, фон чи решта, — і так
  сказано.

- **Плашка «Відмова від відповідальності» на головній** — до кнопки «Зрозуміло»: програма постачається «як є», а OptimaX
  не порушує законодавства України. Той самий текст завжди є в самому низу «Налаштувань».

### Виправлено

- **«Звук» міг увімкнутися й не закінчити:** Windows інколи завмирала, відкриваючи пристрій із новим модулем, а OptimaX
  чекав без межі. Тепер за 20 секунд він сам перезапускає звук і пробує ще раз; не вийшло — пристрій лишається, як був.

### Змінено

- **Розумна оптимізація на дуже слабкій графіці** міряє легшою сценою й точніше (до 30 FPS — два знаки), а де й вона
  нижча за 3 FPS — нічого не змінює. Моноблоки й міні-ПК з мобільним процесором отримують план і прогрів ноутбука.
- **Чесніші обіцянки про безпеку.** «Нічого не зламається» → «Зміни можна повернути»; сказано, що незворотні дії
  позначено, точка відновлення створюється, якщо система дозволяє, а програми видаляються лише після підтвердження.

<details>
<summary>English</summary>

- **Sound → For audiophiles:** correction for your headphone model (6000+ models from AutoEq, MIT), crossfeed, and an
  A/B comparison at matched loudness. Applies to the selected device only.
- **Sound → For music:** deep bass, dynamic bass (more at low volume, follows the Windows volume) and tube warmth; turns
  off in games.
- **Sound in games:** explosion guard (sudden loud sounds get quieter, footsteps stay), crossfeed turns off in games.
- **Why it stuttered** in the after-game report: causes, the five longest stutters and what to do. Needs the FPS overlay.
- **Click → screen latency** in the FPS test, before and after changes.
- **Smart optimization:** shows what really holds the PC back first (XMP, single memory stick, wrong GPU), re-measures
  after an automatic rollback, and uses a lighter scene on very weak graphics.
- **CPU test:** frames like in a CPU-bound game; can be used for smart optimization, and measures XMP or a second memory
  stick before and after.
- **Borderless window** in the game profile: lifts the exclusive-fullscreen 60 FPS cap on a P106.
- **Low mouse battery reminder** when a game starts and after it (15% or less); wireless Logitech battery is now read.
- **A “Disclaimer” notice on the home page** until you press “Got it”: the program is provided “as is”, and OptimaX does
  not violate the laws of Ukraine. The same text is always available at the bottom of Settings.
- **More honest safety promises:** “Nothing will break” is now “Changes can be undone”, with irreversible actions, restore
  points and program removal described as they really work.

</details>

## [7.9.0] — 2026-12-28

### Додано

- **«Звук» — новий розділ меню.** Діє для всіх програм та ігор одразу.
  - *Навушники:* еквалайзер із рухомими точками, пресети під 10 ігор, музику, кіно й ніч, окремо для кожного вуха, свої
    пресети; «Пресет під гру» вмикає потрібний сам і повертає ваш після гри.
  - *Мікрофон:* шумодав RNNoise, тиша в паузах, автогучність, м'які «с», компресор; готові голоси, ефекти (робот, рація,
    велетень…), «Мій голос» за записом 15 секунд і «Перевірити голос».
  - *Плагіни:* свої VST 2.
  - *Радіо- й Bluetooth-навушники:* видно, як під'єднано кожен пристрій; щойно ввімкнені підхоплюються самі. «Не бачить?»
    шукає пристрої ще раз і ставить універсальний драйвер Windows туди, де драйвер не працює.
  - Усе потрібне вже в інсталяторі: одна кнопка вмикає «Звук» на всіх пристроях, «Вимкнути» повертає все, як було.
  - Поки «Звук» увімкнено, Windows приймає звукові модулі без підпису Microsoft, а деяке відео із захистом DRM може не
    грати. OptimaX попереджає про це до ввімкнення.
- **Чи пустить античит — прямо на картці гри.** «Бібліотека» показує, чи готовий ПК до Vanguard, FACEIT, RICOCHET (Black
  Ops 7), Javelin (Battlefield 6), EAC і BattlEye: чого бракує (TPM 2.0, Secure Boot…) і кнопка «Що зробити».
- **Миші й клавіатури розпізнаються правильно.** Hator та інші марки на спільних чипах більше не звуться «SinoWealth»;
  Bluetooth-миша — один пристрій; дві безіменні миші не зливаються в одну; тачпад ноутбука — не миша. Безіменний приймач
  показуємо і в мишах, і в клавіатурах, доки не стане видно. «Неправильно визначило?» — вкажіть самі й, за бажання,
  надішліть автору (без серійного номера, текст видно до надсилання).
- **Rapoo VT9 Pro і VT2:** DPI, частота, у VT9 Pro — й батарея. **Hator Pulsar, Redragon M690 PRO / M910-KS, Cosmic Byte
  Kilonova:** частота й батарея, у Redragon і Kilonova — ще й DPI. Лише читання; протоколи — з OpenMouse. На живій
  Hator Pulsar ще не перевірено.
- **Ізоляцію ядра не радимо вимикати, якщо стоїть FACEIT чи Vanguard:** вони можуть її вимагати. «Діагностика» більше
  не пропонує цю зміну на таких ПК, а в експертному меню біля неї є попередження.
- **Нова заставка.** Нерівний графік часу кадру вирівнюється й складається в логотип «X»; поки OptimaX будує вікно,
  на екрані завершений логотип, а не смужка, що завмерла посередині.
- **Звіт після гри** («Ігри» → «Остання гра»): FPS, 1% low і фризи, хто вантажив процесор і що зробив режим гри. Чого не
  виміряно, так і написано. Біля кожної програми — «Приглушувати» чи «Не чіпати» саме для цієї гри. На процесорах до
  4 потоків фон рахується з двох знімків, до й після гри: посеред гри OptimaX нічого не опитує.
- **«Тихіший фон» — за фактом.** Крім браузерів і лаунчерів, режим гри приглушує програми, які вантажили процесор щонайменше
  у двох сесіях цієї гри, і тих, хто запустився вже посеред гри. Windows, захист, античит, голос, запис і стрім не
  чіпає ніколи.
- **PhysX у старих іграх на всіх ядрах (UnhobbleX).** У «Бібліотеці» для Borderlands 2, Metro 2033 і Last Light,
  Batman: Arkham Asylum і City, Mafia II, Mirror's Edge і Cryostasis Tech Demo — блок «PhysX на всіх ядрах»: чи UnhobbleX уже
  налаштовано і кнопка, що завантажує й відкриває її панель. UnhobbleX (villevu/UnhobbleX, ліцензія MIT) розкладає
  фізику PhysX, яку ці ігри рахують на одному ядрі, на всі ядра. OptimaX бере лише незмінний офіційний архів
  (сума вписана в програму): з релізу OptimaX або файлом, завантаженим зі сторінки автора; розпаковує в захищену
  папку й перевіряє файли перед кожним запуском. Файли гри змінює й повертає сама панель UnhobbleX.
- **Видалення Edge й іншого зайвого з Windows 11.** «Оптимізація» → експертне меню → «Вбудовані додатки»: Microsoft
  Edge (WebView2, закладки й паролі лишаються; без іншого браузера не видаляється), Microsoft 365 Copilot, віджети,
  «Зв'язок із телефоном», Candy Crush і LinkedIn. Кнопка «Вибрати зайве» позначає все, що Windows ставить сама, — разом
  із Copilot, Teams, новинами й Clipchamp, які вже були; перед видаленням видно список.
- **P106: рушій гри й автоматичний підбір режиму.** OptimaX визначає рушій (Unity, Unreal, Source, Godot, CryEngine, XNA,
  MonoGame та інші) і справжній графічний API гри та сама вибирає, на чому її запускати: напряму на карту, через DXVK чи
  Mesa. Під час гри перевіряє, яка карта малює; не та чи гра впала — після закриття пробує наступний режим. Ваш власний
  вибір не змінює, іграм з античитом і мережевим бібліотек не додає. Режим «Авто» тепер зветься «DXVK / Mesa за потреби».
- **Анонімні результати тестів — повніші й надійніші.** Хто дозволив, у того результат іде автору сам після кожного
  тесту з відсотком: «Розумна оптимізація», пара замірів FPS, GPU-тест. Тепер у ньому ще вердикт, скільки змін
  OptimaX відкотив сам, чи це ноутбук і чи живився він від мережі. Немає мережі — ще дві спроби, а не втрата запису.
  Без згоди, як і раніше, нічого не надсилається; хто погодився раніше, того OptimaX спитає ще раз, бо даних побільшало.
- **Насиченість кольорів NVIDIA на час гри** (профіль гри): 70–100 % як «Цифрова яскравість» у NVIDIA App; після
  виходу з гри — та, що була до неї (якщо за гру її не змінили вручну), і після збою OptimaX — під час наступного
  запуску.
- **Новий вигляд «Ігор».** Шапка режиму гри показує, скільки опцій справді діє, яка гра запущена й скільки часу;
  14 перемикачів — чотирма групами. Червоним — лише ввімкнене; те, що на цьому ПК не діє, — сіре, з поясненням.
- **«Бібліотека».** Шапка вибраної гри з часом у грі, FPS і 1% low, пошук гри, усі ігри одразу під нею; ігри без
  обкладинки — в одному стилі. Профіль гри — просто на її картці, а не в окремому вікні: зміни зберігаються одразу.
- **«Інструменти»** — чотирма групами, рівними рядами; у кожної плитки свій значок.
- **Усі вкладки — в одному стилі.** Однакові шапки зі шкалою, підписи груп і значки карток. Червоним — лише дія й
  увімкнене: перемикачі, вибраний профіль, шкала. Різнокольорові позначки й зелені кнопки прибрано.
- **Переривання для шутерів і MSI Mode** — тепер прямо в розділі «Ігри», а не в «Інструментах»: відеокарта й контролер миші — на окремих ядрах однією
  кнопкою, з відкатом. Гібридні Intel — лише P-ядра; двокристальні X3D (7950X3D, 9950X3D) — кристал без 3D V-Cache,
  щоб кристал, де грає гра, лишився вільним; ноутбуки — лише дискретна карта й миша. Найшвидші ядра (за журналом
  Windows) лишаються грі. Менше 6 ядер — OptimaX нічого не чіпає.
- **Дашборд у стилі «Ігор».** Оцінка — у шапці зі шкалою: одна поділка — один бал, під нею зони (від 65 «непогано»,
  від 85 «чудово»), бліді поділки показують, до скількох оцінка дійде після оптимізації. Рахує це OptimaX лише з тих
  змін, яких ще немає; це оцінка налаштувань, а не обіцянка FPS. Складові оцінки — плитками замість павутинки:
  червоні там, де є що покращити, натискання веде туди, де це роблять.
- **Диски: п'ять кольорів і шкала** ресурсу й температури (SSD із 33 % ресурсу був такий самий зелений, як новий).
- **Розумна оптимізація: прогрів** перед замірами на ноутбуках і після перезавантаження: холодні заміри «до» давали
  хибне «стало гірше».

### Виправлено

- **Чесніший FPS.** Фоновий запис відкидається, якщо гру згорнули чи закрили, і не рахує завантажень і пауз понад
  секунду: одна така пауза давала «1% low 5» на всю хвилину. «Що реально дало» більше не хвалить профіль, з яким 1% low
  провалився, і рахує ігрові сесії, а не окремі записи. Фоновий запис більше не обриває ручний тест.
- **Мікрофон:** обробка голосу діє й у програмах, які беруть його повз звичайну обробку Windows (Discord).
- **«Звук»:** якщо якийсь пристрій не вдалося повернути, OptimaX так і каже, і вимкнути можна ще раз.
- **Відкат.** Відкат у програмі після OptimaX-Rescue.cmd не губить початкове значення; вимкнення Windows, поки
  діє режим гри, не міняє схему живлення, яку ви обрали під час гри; видалення OptimaX ще раз пробує повернути те, що не зміг режим гри.
- **Другий незалежний аудит: відкат.** «Еко» вимикається й тоді, коли схему живлення закріплено; відкат старішої зміни
  живлення не збиває «Еко» чи профіль гри; порядок відкату не залежить від годинника; зміни з іншого облікового запису
  Windows не губляться. Стан Windows не прочитався — OptimaX нічого не змінює й каже про це; змінювати нічого — зміна
  «пропущена», а не «готово». Режим гри нічого не чіпає, якщо не вдалося записати, що повертати.
- **Чесні цифри.** Картка результату не показує приросту, якого не підтверджує сам тест; «Що реально дало» значно рідше
  помиляється, коли сесій мало; GPU-тест прогрівається й на настільному ПК, а «швидше» пише лише понад похибку.
- **Після гри** монітор повертається до своєї частоти, а невдале повернення OptimaX повторює сама; сон ПК не рахується
  як час гри; «Перезапустити» й «Вихід» посеред гри не чекають на кнопку «Закрити».
- **Майнінгова карта.** DXVK і Mesa не кладуться в папку з exe обох розрядностей; гра отримала античит з оновленням —
  підібраний OptimaX DXVK прибирається, а про вибраний вами вона попереджає; зникла бібліотека DXVK — це видно, і режим
  можна застосувати знову. Розпізнаються GameGuard, HackShield, BlackCipher та EQU8.
- **«Очищення» питає** перед скиданням мережі, очищенням історії та іншим, чого не повернути, і каже, що саме зникне.
- **Вікна й доступність.** Довгі запитання не обрізаються на невеликих екранах; «Миша» — з клавіатури й у вузькому вікні;
  перемикачі мають назви для програм читання з екрана; зіпсований файл налаштувань не заважає запуску.
- **Безпека.** Запуск з правами адміністратора й очищення тимчасових файлів краще захищені від підміни; імпорт профілю
  пропускає мережеві шляхи.
- **Гра з «Моїх ігор» більше не двоїться й зветься так, як у Steam** («ARC Raiders», а не «PioneerGame»): один запис з
  обкладинкою й запуском лаунчера (Steam, Epic, GOG, Ubisoft, Xbox); час гри, FPS і профіль лишаються.
- **«Звук»: пресети більше не тихіші.** Гучність, яку з'їдав запас від хрипіння, повертається, а піки тримає лімітер.
- **Чотири нові мови інтерфейсу: французька, китайська, гінді, польська.** Перекладено головні екрани й назви всіх оптимізацій; описи
  оптимізацій, журнал і рідкісні вікна поки англійською. Мову вибирають в інсталяторі чи в «Налаштуваннях».
- **Microsoft Defender блокував OptimaX після застосування плану** (`Behavior:Win32/DefenseEvasion.A!ml`; те саме з
  7.8.0). Він вважав атакою десятки змін і одразу по них примусовий перезапуск Провідника. Тепер OptimaX Провідник сама
  не перезапускає: зміни в ньому й на панелі завдань видно після перезавантаження або кнопкою «Перезапустити Провідник»,
  яка закриває його штатно, як інсталятори, а не примусово. «Глибоке очищення сміття» — лише в «Очищенні», не в плані;
  «Вимкнути зайві служби» — лише вручну: ці служби й так сплять, а їх масове повернення під час відкату теж блокувалося.
- **OptimaX більше не змінює налаштувань антивіруса.** План сам ставив Defender ліміт 20 % процесора, а Defender вважає
  підозрілою програму, що міняє його налаштування (`Behavior:Win32/DefenseEvasion.A!ml`). «Обмежити Defender» прибрано з
  плану, профілів, майстра й «Здоров'я ПК»; застосовану раніше можна відкотити в «Резервних копіях».
- **Незалежний аудит: режим гри й FPS.**
  - Увімкнений «Звук» зупиняв запис FPS, пошук нових ігор і перевірку, на якій карті йде гра (P106). Тепер ні; посеред гри
    пристрої перевіряються рідше, а на процесорах до 4 потоків — після гри.
  - Закрили одну гру з двох — режим гри лишається для другої.
  - Гра, запущена з приглушеного лаунчера, більше не лишається з нижчим пріоритетом; «Високий пріоритет» діє і для гри,
    запущеної з «Бібліотеки».
  - Балансувальник не чіпає лаунчерів, програм голосу й запису та позначених «Не чіпати». На процесорах до 4 потоків він
    і фоновий запис FPS під час гри не працюють: саме опитування забирало кадри.
  - Вікно OptimaX за грою нічого не міряє й не малює — і для ігор, для яких режим гри не вмикався.
- **«Розумна оптимізація».** За втрати 2–3 % винною ставала нешкідлива зміна; «до» й «після» у грі могли міряти на різних
  схемах живлення; після перевірки застосованих змін частина параметрів живлення не діяла, хоча значилася як залишена.
- **Андервольт, після якого ПК упав,** не застосовується знову, якщо після перезавантаження драйвер ще не був готовий.
- **«Відкотити все» зі «Звуком»** не повертає модулі старого звукового драйвера поверх нового. «Не бачить?» каже, кому
  поставлено драйвер Windows і як повернути попередній.
- **Пропозиція відкотити перерваний пакет** не зникає, якщо тим часом запустилася гра з профілем.
- **Сніг узимку** навантажує процесор удвічі менше.
- **Режим гри повертає схему живлення, навіть якщо Windows відмовила з першого разу.** Раніше після такої відмови
  «Максимальна продуктивність» лишалася назавжди; тепер OptimaX пробує ще у фоні. Те саме — зі службами й сповіщеннями.
- **Voicemeeter, Discord Canary і PTB, Krisp, Voicemod** та інші програми голосу й запису не приглушуються під час гри.
- **Режим гри.** Гра, запущена з приглушеного лаунчера (Epic, Battle.net, EA, Ubisoft, GOG), успадковувала нижчий пріоритет.
  Тепер лаунчери приглушуються, лише коли гра вже працює, а програмам, що успадкували нижчий пріоритет, він повертається.
- **Режим гри зупиняє менше служб:** лише пошук, оновлення й телеметрію. Друк, карти й звіти про помилки без роботи й так
  сплять, а зупинка SysMain могла сповільнити завантаження гри з HDD.
- **Ноутбуки: мінус FPS.** «Максимум процесора» (Ultimate Performance, агресивний Turbo, EPP 0, усі ядра без сну)
  забирає на ноутбуці вати у відеокарти. З 7.7.1 його не було в плані «Ігровий», але він повертався через «Ще змін: N»,
  профіль «Ноутбук», відповідь «Ігровий ПК» у майстрі, режим гри й пораду «Чому лагає?». Тепер це правило каталогу:
  на ноутбуці такі зміни — лише вручну й з попередженням.
- **«Режим живлення» Windows** лишається в плані ноутбука, що б не обмежувало FPS: раніше він випадав, щойно це
  виміряно. На слабкому ноутбуці він теж є.
- **Перевірка збірки на ноутбуці** показує зміни від старих версій, які й досі забирають FPS, і веде їх відкотити.
- **Розумна оптимізація не лишає мінуса.** Різниця «в межах похибки», але в мінус (від 1,5 % FPS чи 3 % 1% low), —
  зміни продуктивності відкочуються самі, а в підсумку видно, що заміряно і що повернуто.
- Підписи вкладок в «Інструментах» не скорочуються («Перевір…»), коли місця вистачає.
- **Аудит 7.9.** Відкат після перерваних змін, чесне «не вдалося» замість «готово» (файл підкачки, стиснення пам'яті,
  служби звуку й пошуку, DNS), точка відновлення, пробний режим, перенесення налаштувань.
- **Рівний шрифт на масштабі 100 %.** Дрібний текст «плив»: Windows округлювала ширину кожної літери.
- **DirectX 9–11 не встановлювався** («Готовність до ігор», «Програми»): замість веб-інсталятора з winget — повний пакет
  Microsoft (June 2010) з перевіркою підпису; winget для нього не потрібен. Не вийшло — видно причину й чого бракує.
- **Насиченість NVIDIA**, змінена в профілі під час гри, діє одразу.
- **Профіль гри на AMD Ryzen** пояснює, чому «Максимальна продуктивність» там зазвичай шкодить.
- **Таймер 0.5 мс** не пише «вже діє», коли Windows обмежує його самою OptimaX.
- Графік FPS з одним заміром — точка, а не порожнє поле; довідкові пункти перевірок більше не червоні; «Очищення» без
  повторів; «Назад» із «Ще змін: N» веде на дашборд.

- **«Ще змін: N» на головній** можна натиснути — відкривається перелік саме цих змін, звідки їх можна застосувати.
- **План майстра й перегляд змін** позначають уже застосоване («Уже діє») і не застосовують його вдруге.
- **Профілі «Експерта»** («Баланс» тощо) не вибирають уже застосоване і те, що на цьому залізі не підходить для
  автоматичного плану (на AMD Ryzen — «Максимальна продуктивність» і заборона паркування ядер).
- **Режим гри на AMD Ryzen і на ноутбуці** більше не вмикає «Максимальну продуктивність»: на Ryzen вона
  забирає запас Precision Boost — та сама причина, з якої оптимізацію ultimate_power не беруть автоматичні плани.
  Те саме для **профілю гри**, у якому її вибрано: раніше він цю перевірку обходив.
- **Схему живлення тримає групова політика** (зокрема «Закріпити план живлення»): профіль гри її не чіпає й пише
  чому, а не «жоден крок не вдався».
- **Таймер 0.5 мс.** Режим гри вимикав таймер, який тримала оптимізація «Точний таймер», а після перезапуску OptimaX
  оптимізація його не тримала. Тепер таймер оптимізації тримається з запуском програми, режим гри його не чіпає, а
  на Windows, де таймер діяв би лише на OptimaX (Windows 10 2004+ без GlobalTimerResolutionRequests), режим гри
  його пропускає, а над плитками пише чому: Windows враховує запит лише для програми, яка його зробила, — для OptimaX,
  а не для гри. На Windows 11 там само названо оптимізацію, що поширює таймер на всю систему.
- **«FPS за останні заміри» в «Бібліотеці»** — замість двох ліній без пояснень: на кожен замір два стовпці (середній
  FPS і 1% low) із числами, датою й позначкою, чи діяв профіль гри. Шкала від нуля з круглими поділками, нижче — зміна
  до попереднього заміру. Заміри з генерацією кадрів і без неї більше не змішуються.
- **Стрім.** Поки працює OBS, Streamlabs, TikTok LIVE Studio чи інша програма для стріму, режим гри не знижує
  пріоритет браузерів і Telegram (джерела-браузери, чат, донати), а балансувальник фону не чіпає процесів OBS,
  Streamer.bot, Chatterino, Mix It Up, VTube Studio і Voicemeeter.
- **«Оновити аналіз»** більше не запускає PowerShell щоразу: час завантаження Windows читається раз на
  завантаження, служби — напряму, перевірка після збою — раз на запуск програми. Короткий стрибок навантаження
  процесора до 20–25 % зник.
- **Хибний час замірів** (14:17 показувалося як 04:17). OptimaX звіряє свій час із годинником Windows і виправляє його,
  якщо часовий пояс змінився після її запуску чи не прочитався. Старі заміри теж показуються правильно.
- **«Блокувати Win» переставало діяти посеред важкої гри** (ARC Raiders на Windows 11). Коли процесор зайнятий, Windows
  мовчки знімає перехоплення клавіш, що не встигло відповісти, а OptimaX про це не знала. Тепер вона ставить його
  наново щоразу, коли гра виходить наперед (вхід у гру чи Alt+Tab назад); у журналі видно, скільки натискань
  заблоковано.
- **Нічний аудит 7.9** — весь код ще раз, частинами. Що помітно людині:
  - **Режим гри** не викидає кеш файлів через хвилину після старту гри: раніше він рахував лише порожні сторінки, яких
    Windows завжди тримає мало, тож очищав кеш навіть за вільних десятків гігабайтів, і гра перечитувала файли з диска.
  - **«Розумна оптимізація»** не пише «шкідливі прибрано», коли FPS досі нижчий, ніж до змін, а відкочує решту; заміри у
    грі зупиняються, якщо посеред них від'єднали зарядку.
  - **Після гри** повертається саме ваша схема живлення, навіть коли режим гри й профіль увімкнулися разом; насиченість
    і частота екрана повертаються після збою OptimaX і з другої спроби; «Потоки гри», змінені під час гри, діють одразу.
  - **Відкат.** OptimaX-Rescue.cmd працює в безпечному режимі; видалення OptimaX повертає й зміну, обірвану збоєм; служба,
    яку Windows не дає змінити, не зупиняється й не «висить» у журналі; DNS повертається разом із ручними IPv6-адресами;
    дві миші Logitech на одному приймачі не змішують свої записи.
  - **Відеокарта.** Вентилятори не застрягають на 100 % після збою датчика; «Скинути» не каже про невдачу на GTX 10xx і
    P106; Еко й андервольт беруть дискретну Radeon, а не вбудовану; GPU-тест показує справжню помилку, а готовий
    результат не губиться; на майнінговій карті зайняті грою файли — це «не вдалося», а не «готово».
  - **Залізо.** Перевірка збірки показує найгірший диск, а не перший, і бачить диск, що передбачає відмову; стан дисків
    не старший за добу; записане на SATA SSD — в одиницях виробника; 7945HX3D / 9955HX3D і Ryzen AI визначаються
    правильно; час завантаження Windows — від цього запуску, а не попереднього.
  - **«Блок реклами»** не вмикається сам після вимкнення, працює, коли мережа з'явилася пізніше за ПК, і після сну не
    переходить на незашифрований DNS. Тест bufferbloat не ставить «A+» без навантаження. Оверлей не показує старий пінг.
  - **Ігри й програми.** «Більше FPS» не піднімає дальність у Minecraft і Fortnite; «вже найновіша версія» — не помилка;
    winget не відповів — так і пишемо; «Зупинити» справді зупиняє DirectX.
  - **Вікна.** Кнопка не лишається «Виконується…»; «Ігри» вміщуються в найменше вікно; розклад зберігає вибрану годину;
    довгі сповіщення не обрізаються; підказки ведуть у розділи, які справді є.
- **Однакові функції — в одному місці.** Прибрано «Перевірку ПК перед покупкою». Кожна функція тепер має одну сторінку:
  - що обмежує FPS і що з цим робити, збої, дампи синіх екранів — «Діагностика» (були ще два такі розділи в
    «Інструментах»);
  - автоочищення пам'яті з порогами — «Пам'ять» (було й в «Іграх», і в «Очищенні»); таймер 0.5 мс — плитка режиму гри й
    оптимізація, без третього перемикача: якщо було ввімкнено «Тримати таймер», увімкніть оптимізацію «Точний таймер»;
  - батарея й стан ноутбука — «Ноутбук»; SFC і DISM — «Очищення»; обидва звіти — «Звіти»;
  - розгін, кулери й андервольт — «Кулери й андервольт»; розклад ядер — «Процесор»; час завантаження — поруч з
    автозапуском; перевірки заліза — лише «Перевірка збірки». Стрес-тест — процесор і відеокарта разом: пам'ять,
    відеопам'ять і диск перевіряють їхні розділи;
  - налаштування графіки гри й ліміт FPS — картка гри в «Бібліотеці» (були ще в «Готовності до ігор»); ігри, яких у
    бібліотеці немає, — там само внизу;
  - частота екранів — «Інструменти» → «Монітор»; перевірка античитів — «Готовність до ігор»;
  - разові дії (очищення, перевірка диска) — лише «Очищення», зміни з відкатом (гібернація, стиснення Windows) — лише
    експертне меню. Прибрано повтори «Скинути DNS і Winsock», «Очистити оперативну пам'ять» і «Перевірити драйвери»: те
    саме вже роблять «Очищення», «Пам'ять» і «Здоров'я ПК».
- **P106.** Старим іграм Unity OptimaX помилково клала Mesa (exe імпортує OpenGL, а малює на DirectX 11); у рядку гри після
  перевірки замість «DirectX 11 · NVIDIA» показувався сирий службовий текст; «Повернути все» прибирає й самі режими.
- **Застарілий стан на сторінках.** Після імпорту профілю перемикачі режиму гри, автоочищення, сторожа й частоти екрана
  показували старе; після відкату в «Резервних копіях» «Переривання для шутерів» далі казали «зроблено»; «Ноутбук» не
  помічав, що зарядку від'єднали; згода на анонімні результати не з'являлася в «Налаштуваннях». «До і після» без різниці
  — «0%», а не «—»; порожні рядки у відомостях про відеокарту прибрано.
- **Повний аудит 7.9** — ще раз увесь код, дев'ятьма незалежними перевірками. Що помітно людині:
  - **FPS.** «Розумна оптимізація» не лишає мінуса й тоді, коли винну зміну знайшла, а решта досі тягне вниз; план для
    ноутбука не будується, доки OptimaX не розпізнала залізо (раніше в ці секунди ноутбук вважався настільним ПК);
    на ПК до 12 ГБ SysMain лишається, бо без неї Windows не стискає пам'ять; GPU-тест більше не гальмує сам себе раз на
    секунду (1% low був хибно низький — старі бали з новими не порівнюються); на процесорах до 4 потоків фонових замірів
    під час гри немає; бібліотека не сканує диски, коли гра саме завантажується.
  - **Відкат.** Якщо дві зміни писали те саме значення, порядок відкату вже не важливий: повертається саме те, що було до
    OptimaX. Зміни живлення, застосовані посеред гри, лягають у вашу схему, а не в тимчасову. Windows не відповіла на
    запит — «не вдалося», а не «готово». Старе «ввімкнути брандмауер» більше не може вимкнути його під час відкату.
  - **Ноутбуки.** Автозапуск і відкладені задачі OptimaX працюють і від батареї, а від'єднана зарядка не закриває
    програму. «Слабкий ПК» не вимикає гібернацію. Після «60 Гц на батареї» повертається ваша частота екрана.
  - **P106 та інші майнінгові карти.** У базі — Mafia: Definitive Edition (режим DXVK). Режим DXVK працює й з іграми, чий
    exe не каже, на якому DirectX він працює, а коли не може — пише чому. Чужий launcher.exe, що впав, не повертає вашу
    гру на вбудовану графіку. Якщо гра малює не на тій карті, OptimaX радить DXVK. Античит у глибоких папках видно.
  - **Ігри.** Xbox і Game Pass з'явилися в «Бібліотеці»; оверлей не зникає раз на 15 хвилин; AFMF розпізнається; два
    процеси гри не псують FPS у «Чому лагає?» і не подвоюють час у грі.
  - **«Блок реклами».** Список URLhaus знову працює: його автор закрив стару адресу. DNS повертається й адаптеру, який
    саме від'єднано, і після збою фільтра; мережа, що блокує шифрований DNS, не дає пауз по 12 с.
  - **Диски й датчики.** Ресурс SSD — лише там, де атрибут справді його означає (WD, SanDisk і Silicon Motion показували
    100 %); є температура Samsung SATA; кілька відеокарт і дисків у «Чому лагає?» не змішуються.
  - **Безпека.** Змінні середовища користувача не завантажують чужих бібліотек в OptimaX; оновлення перевіряють лише
    сертифікати комп'ютера; чужий текст у вікнах — завжди просто текст. Порад додавати ігри у винятки антивіруса немає.
  - **Оновлення й закриття.** Оновлення ставиться й тоді, коли ввімкнено режим гри чи йде дія; «Вихід» із трею не обриває
    застосування змін; вимкнення ПК посеред гри одразу повертає схему живлення й сповіщення.

<details>
<summary>English</summary>

- Microsoft Defender blocked OptimaX after a plan was applied (7.8.0 too): dozens of changes followed by a forced Explorer
  restart looked like an attack. OptimaX no longer restarts Explorer by itself — Explorer and taskbar changes show after a
  restart or with Restart Explorer, which now closes it gracefully, the way installers do. Deep junk cleanup lives only
  on the Cleanup page, and Turn off unneeded services is manual only: those services sleep anyway.
- OptimaX no longer changes antivirus settings: “Limit Defender to 20% CPU” is gone from every plan, because Defender
  treats a program that edits its settings as suspicious. If applied earlier, it can be rolled back in Backups.
- Mice and keyboards are detected properly: Hator and other brands on shared chips are no longer called “SinoWealth”,
  a Bluetooth mouse is one device, unnamed mice are not merged, and “Detected wrong?” lets you set the type and brand.
  Read from the mouse: Rapoo VT9 Pro and VT2, Hator Pulsar (rate, battery;
  not yet tested on a real one), Redragon M690 PRO / M910-KS, Kilonova.
- Library: a game's card shows whether its anti-cheat (Vanguard, FACEIT, RICOCHET in Black Ops 7, Javelin in Battlefield
  6, EAC, BattlEye) will let this PC in, what is missing and a "How to fix" button. Turning off core isolation is no
  longer suggested, and shows a warning, when FACEIT or Vanguard is installed.
- Independent audit: with Sound on, FPS recording, new-game search and the P106 render check stopped working; closing one
  of two games turned game mode off for the other; a game started by a lowered launcher kept a lower priority; the
  balancer now skips launchers, voice/recording apps and "Don't touch" programs, and is off mid-game on CPUs with up to 4
  threads, as is background FPS recording. Nothing is measured or drawn while the OptimaX window is behind a game.
- Smart optimization no longer blames a harmless change for a 2–3% loss, measures "before" and "after" on the same power
  plan, and keeps power settings in effect after re-checking applied changes.
- An undervolt that crashed the PC is not applied again; undoing Sound keeps a newer audio driver's modules; the offer to
  revert an interrupted batch survives a game launch; winter snow costs half as much CPU.
- New start animation: a rough frame-time graph evens out and folds into the "X" logo.
- Library: older PhysX games (Borderlands 2, Metro 2033 / Last Light, Batman: Arkham Asylum / City, Mafia II, Mirror's
  Edge, Cryostasis Tech Demo) get a "PhysX on all cores" block that downloads and opens UnhobbleX (villevu/UnhobbleX, MIT). Only
  the unchanged official archive is accepted (checksum pinned in OptimaX), from the OptimaX release or a file
  downloaded from the author's page; files are checked before every launch; the UnhobbleX panel itself changes and
  restores game files.
- Remove Edge and other Windows 11 junk (Built-in apps): Microsoft Edge (WebView2, bookmarks and passwords stay; refused
  if there is no other browser), Microsoft 365 Copilot, Widgets, Phone Link, Candy Crush and LinkedIn; "Select junk"
  ticks everything Windows installs by itself, including Copilot, Teams, News and Clipchamp.
- Anonymous test results (still opt-in) are sent after every test that shows a percentage and now include the verdict,
  how many changes OptimaX rolled back itself, and whether it is a laptop on mains or battery. Two retries when offline. If you agreed
  earlier, OptimaX asks again, because more is sent now.
- Game profile: NVIDIA color vibrance 70–100% while the game runs, restored afterwards (and after an OptimaX crash).
- "N more changes" on the home page opens exactly those changes; the plan review marks what is already applied;
  Expert profiles skip applied changes and those unsuited to this hardware (Ultimate Performance and core parking on
  AMD Ryzen).
- Laptops losing FPS: maxing out the CPU (Ultimate Performance, aggressive Turbo, EPP 0, no core parking) takes watts
  from the GPU. It left the Gaming plan in 7.7.1 but came back through "N more changes", the Laptop profile, the "Gaming
  PC" wizard answer, game mode and diagnostics advice. It is now a catalog rule: on laptops these changes are manual
  only, with a warning; the build check lists the ones left by older versions. The Windows power mode always stays in
  the plan.
- Smart optimization never leaves a loss: a result within the margin but leaning lower (from 1.5% FPS or 3% 1% low) is
  rolled back automatically, and the summary says what was measured.
- Every page uses one style: headers with a scale, group captions, card icons; red only for actions and what is on.
- Game mode and game profiles no longer turn on Ultimate Performance on AMD Ryzen or on laptops; a power plan held by
  Group Policy is skipped with an explanation instead of an error. Game mode no longer turns off the timer held
  by the Precise timer optimization, and skips the timer where it would only affect OptimaX and
  explains why above the tiles.
- Library: "FPS over recent measurements" now shows labeled bars (average FPS and 1% low) with dates, a profile mark, a
  scale from zero and the change since the previous measurement; frame-generation measurements are kept separate.
- While OBS or another streaming app runs, game mode does not slow browsers or Telegram, and the background balancer
  leaves streaming tools alone.
- Refresh analysis no longer starts PowerShell every time (no CPU spike).
- New look for Games (header with live readouts, switches in four groups), Library (search, play time, FPS and 1% low in
  the header) and Tools (four groups in even rows). Disks use a five-step color scale for life left and temperature.
- Library: the game profile now sits right on the game's card instead of a separate window; changes are saved at once.
- Fairer FPS: a background sample is dropped if the game was minimized or closed, and loading or pauses over a second no
  longer count; a profile is never "better" when its 1% low collapsed.
- Second independent audit: Eco turns off even with a locked power plan, undo order no longer depends on the clock, changes
  made from another Windows account are kept, unknown Windows state means nothing is changed. The share card never shows a
  gain its own test denies. Cleanup asks before irreversible actions. DXVK is removed if a game gets an anti-cheat.
- Microphone processing also works in apps that bypass the usual Windows processing (Discord). Undoing in the app after
  OptimaX-Rescue.cmd keeps the original value.
- DirectX 9–11 now installs from the full Microsoft package (June 2010) instead of the winget web installer, and shows
  the reason if it fails.
- Interrupts for shooters and MSI mode, now in Games: the graphics card and mouse controller each get their own core with
  one click and a rollback. P-cores only on hybrid Intel, the die without 3D V-Cache on dual-die X3D, dedicated graphics
  and mouse only on laptops; nothing is changed below 6 cores.
- The dashboard matches Games: the score sits in a header with a 0–100 scale, zones and how far the score would go after
  optimization (it rates your settings, not an FPS gain); the parts of the score are clickable tiles.
- Smart optimization warms up before measuring on laptops and after a restart, so cold "before" runs no longer cause a
  false "got worse".
- 7.9 audit: rollback after interrupted changes, honest failures instead of "done", restore point, trial mode, settings
  transfer; even letter spacing at 100% scaling; vibrance changed mid-game applies at once; Ryzen note for Ultimate
  Performance in game profiles; the timer note no longer claims to work where Windows limits it to OptimaX.
- Wrong time on measurements (14:17 shown as 04:17): OptimaX now checks itself against the Windows clock.
- "Block the Win key" no longer stops working in heavy games (ARC Raiders on Windows 11): Windows silently drops a
  keyboard hook that answers late, so OptimaX now reinstalls it every time a game comes to the front.
- 7.9 night audit, the whole code once more. Game mode no longer drops the file cache a minute into a game (it counted
  only empty pages, which Windows always keeps low); smart optimization no longer says "harmful removed" while FPS is
  still lower and stops if the charger is unplugged; your own power plan, vibrance and refresh rate come back reliably;
  OptimaX-Rescue.cmd works in Safe Mode, uninstalling also reverts a change interrupted by a crash, refused services no
  longer get stuck, manual IPv6 DNS is kept; GPU fans no longer stick at 100%, reset works on GTX 10xx and P106, Eco
  picks the discrete Radeon, finished GPU tests are not lost; the build check shows the worst drive and drive data is at
  most a day old; the ad blocker no longer turns itself back on and follows network changes; "More FPS" never raises view
  distance; "already the newest version" is not an error; buttons no longer stick on "Working…", Games fits the smallest
  window, and hints point to sections that exist.
- Duplicate features now live in one place. The pre-purchase PC check is gone. What limits FPS, crashes and blue screen
  dumps — Diagnostics; automatic memory clearing — Memory; battery and laptop status — Laptop; SFC / DISM — Cleanup; both
  reports — Reports; overclocking, fans and undervolting — Fans & undervolt; core layout — CPU; boot time — next to
  Startup; hardware checks — Build check only. The separate "keep the 0.5 ms timer" switch is gone: use the Precise timer
  optimization or the game mode tile. Game graphics presets and the FPS limit — the game's card in Library; display
  refresh rate — Tools → Display; anti-cheat check — Game readiness; one-time actions — Cleanup only; reversible space
  savers — the Expert menu only.
- P106: OptimaX detects the game's engine and real graphics API and picks what to run it on — straight on the card, DXVK
  or Mesa. While you play it checks which card renders; on the wrong card or after a crash it tries the next mode once
  the game is closed. Your own choice stays; anti-cheat and online games get no extra libraries. The Auto mode is now
  called "DXVK / Mesa as needed". Old Unity games no longer get Mesa by mistake.
- Pages no longer show an outdated state after importing a profile, rolling back interrupts, unplugging the charger or
  answering the anonymous results question. Before and after shows 0% instead of a dash when nothing changed; empty rows
  in graphics card details are gone; the update window shows English release notes in English.
- 7.9 full audit, nine independent passes over the whole code. FPS: smart optimization no longer keeps a loss after
  removing one culprit; no plan is built before the hardware is known (a laptop could pass for a desktop); SysMain stays
  on PCs with up to 12 GB of RAM because memory compression needs it; the GPU test no longer stalls itself once a second
  (old scores are not comparable); no background sampling in games on CPUs with up to 4 threads. Rollback: two changes to
  one value return to the original in any order; power changes made during a game go to your own plan; no answer from
  Windows is a failure, not "done". Laptops: autostart and delayed tasks work on battery and unplugging no longer closes
  OptimaX; Weak PC keeps hibernation; your refresh rate comes back. Mining cards: Mafia: Definitive Edition in the
  database, DXVK works when the exe hides its API and says why when it cannot, another game's crashed launcher no longer
  resets your game. Games: Xbox / Game Pass in the Library, AFMF is detected, the overlay no longer hides every 15
  minutes. Ad blocker: the URLhaus list works again (its author closed the old address), DNS is restored for unplugged
  adapters and after a filter crash. Drives: SSD life only where the attribute really means it. Security: user environment
  variables cannot load foreign libraries into OptimaX, updates trust only machine certificates, foreign text is always
  plain text. Updates install while game mode is on; quitting from the tray no longer cuts off a running change.
- **New Sound section** for every app and game at once: a headphone equalizer with game presets, per-ear tuning and night
  mode; a microphone with RNNoise noise reduction, ready voices, effects and a 15-second "My voice" setup;
  VST 2 plugins. Everything is in the installer: one button turns it on, one puts it all back.
  While Sound is on, Windows accepts audio modules without a Microsoft signature and some DRM-protected video may not play.
- **After-game report** (Games → Last game): FPS, 1% low, stutters, who loaded the CPU and what game mode did, with a
  "Quiet it" / "Leave it" choice for every app in that game.
- **Quieter background goes by facts:** besides browsers and launchers, game mode quiets apps that loaded the CPU in at least
  two sessions of that game, and those started mid-game. Windows, protection, anti-cheat, voice and recording are never touched.
- Game mode: a game started from a quieted launcher no longer inherits its lower priority; only search, update and telemetry
  services are paused.
- **A game from "My games" no longer appears twice and uses its Steam name** ("ARC Raiders", not "PioneerGame").
- **Sound presets are no longer quieter:** the level lost to headroom is restored, and a limiter holds the peaks.
- **Four new interface languages: French, Chinese, Hindi and Polish.** The main screens and every optimization name are translated;
  optimization descriptions, the log and rare dialogs are still in English. Pick the language in the installer or Settings.

</details>

## [7.8.0] — 2026-12-19

### Додано

- **Знайомство на першому запуску й проста головна для новачків.** Три кроки людською мовою: для чого комп'ютер (ігри,
  навчання й робота чи всього потроху), простий вигляд чи всі можливості, і чому нічого не зламається (список змін
  до застосування, точка відновлення, відкат у «Резервних копіях», файли не видаляються). Кнопка «Показати, що
  покращити» відкриває план із переглядом змін: для навчання й роботи — обережний «Безпечний», на слабкому ПК —
  «Слабкий ПК». Проста головна — «Головна» замість «Дашборду»: одна велика кнопка «Прискорити ПК», три плитки «що
  ще можна зробити», картка «Нічого не зламається», без живих відсотків і нижньої панелі; меню з підписами, а для
  навчання й роботи — без ігрових розділів. Пройти знайомство ще раз — у «Налаштуваннях». Оновлення зі старих версій
  його не показують.
- **FPS з генерацією кадрів.** З DLSS FG, FSR FG, AFMF чи XeSS-FG згенеровані кадри приходять пачками, і проміжки між
  ними виглядали як фризи, а FPS — неправильним. Тепер кожен кадр розпізнається одразу (тип кадру PresentMon або
  кадри без старту симуляції), FPS, 1% low і фризи рахуються за показом на екрані, а окремо — FPS самої гри
  («150 FPS · 75 гра (FG)» в оверлеї). Заміри «до/після», де генерація була лише в одному, не порівнюються.
- **Античит гри й обережний режим.** OptimaX визначає античит кожної гри ще до запуску — за файлами в папці гри й
  списком відомих ігор, а під час запуску ще й за службами, що стартували разом із грою (тоді змінений пріоритет
  одразу повертається), — і показує його в бібліотеці. Для ігор бібліотеки й відомих ігор із суворим античитом
  (Vanguard, ACE, Ricochet, Javelin, HoYoverse, NetEase, GameGuard, XIGNCODE3, Denuvo AC, FACEIT) пріоритет,
  спорідненість і EcoQoS процесу гри не змінюються — лише система.
- **Сервер гри й пінг до нього.** Короткі вікна ETW (12 с на старті гри, далі раз на 3 хв, а поки сервер не знайдено —
  раз на хвилину; не всю гру) знаходять сервер, пінг рахується без ping.exe; сервер, що не відповідає на ping, — пінг
  до вузла перед ним з позначкою «≈»; поки сервер не знайдено — пінг до 1.1.1.1, щоб було видно сам інтернет.
  Сервер запам'ятовується для кожної гри; блок «Сервери ігор» на сторінці «Мережа» працює й до запуску гри, пінг —
  також в оверлеї (опція). На процесорах до 4 потоків типово вимкнено.
- **Windows Update на час гри** (опція режиму гри): служби оновлень, які зупинив режим гри, а Windows запустила знову,
  зупиняються повторно (перевірка раз на 2 хв, до 3 разів, без підпроцесів), а «Період активності» покриває наступні
  10 годин — Windows не планує перезавантаження на час гри (крім обов'язкових за крайнім терміном і коли період
  задає групова політика).
  Після гри все повертається, якщо користувач сам нічого не змінив; після збою — при наступному запуску й у
  OptimaX-Rescue.cmd.
- **Частота екранів.** На старті гри — попередження, якщо монітор працює на нижчій частоті, ніж може (не від
  батареї ноутбука, раз на добу). У «Готовності до ігор» — «Підняти частоту»: спершу пробно, без запису в реєстр,
  і «Залишити?» на 15 с — без відповіді частота повертається.
- **Сценарії в профілі гри:** лише основний екран на час гри, не гасити екран, підняти частоту на час гри — з
  поверненням після гри і після збою.
- **Карта маршруту в «Мережі»:** ПК → роутер → провайдер → … → сервер гри (або 1.1.1.1). Кожен вузол — пінг,
  графік за хвилину, внесок у затримку, джитер і втрати; найгірший відрізок підсвічено, а над картою — де саме
  затримка (Wi-Fi, роутер, провайдер чи далі) і що з цим зробити. Вузли, що не відповідають на ping, так і
  позначені — без вигаданих цифр. Заміри йдуть лише поки сторінку видно.
- **Налаштування гри для Call of Duty: Warzone, Modern Warfare 4, Black Ops 7 і Black Ops 6** (усі через cod.exe):
  файл s.1.0.codNN.txt у %LOCALAPPDATA%\Activision\Call of Duty\players. «Більше FPS»: тіні Low (не Very_Low —
  тіні гравців за рогом лишаються), фільтрація тіней Low, частинки «very low», ambient occlusion, об'ємне освітлення
  й відображення — мінімум, VSync вимкнено; за нестачі відеопам'яті — нижчі текстури й ціль VRAM 70%. Значення лише
  знижуються (крім Reflex у «Змагальному»), а значення-переліки пишуться, лише якщо гра сама перелічує їх у коментарі
  рядка; ліміт FPS (частота − 3, у межах гри 30–300) — окремо.
  Відкат повертає тільки змінені параметри.
- **Налаштування графіки для будь-якої гри на Unreal Engine 4/5 і для Deadlock**, упор для кожної гри («Більше FPS»,
  «Баланс», «Якість») і окремий ліміт FPS трохи нижче частоти монітора (типово вимкнений).

### Змінено

- **«Інструменти»: 21 плитка замість 32.** Схожі сторінки стали вкладками однієї плитки (наприклад, «Пристрої» —
  миша, периферія й керування пристроями). «Мережа» — окремий пункт бокового меню, «Блок реклами» — її вкладка.
- **Фризи рахуються чесно.** Раніше фриз — кадр довший за 2,5 медіани всього запису: при 300 FPS кадр 8 мс був
  «фризом», а зміна сцени зсувала медіану. Тепер — щонайменше вдвічі довший за ковзну медіану, на 8 мс довший і не
  коротший за 20 мс; серія довгих кадрів — один фриз, перехід на інший FPS — не фриз.
- **Оптимізація повноекранного режиму** (`fso_global`) більше не входить в автоматичні плани й профілі: приросту на
  Windows 10 1903+/11 не доведено, а поверх такої гри не видно оверлей OptimaX. Вручну зміна доступна з чесним описом.

### Виправлено

- **Розумна оптимізація: −9,8% під написом «без змін».** Звіт i5-3570K + P106: 3 заміри до і 3 після з розкидом
  ~3,5% давали похибку ±10%, тож −9,8% вважалося «в межах похибки», а 11 змін лишались. Тепер заміри «до» додаються,
  поки очікувана похибка не стане до ±4% (GPU-тест — до 8 замірів, у грі — до 5), а «після» — стільки ж. Якщо похибка
  все одно понад ±5%, результат — «тест не бачить різниці менше ±X%», без пошуку шкоди в шумі; якщо FPS при цьому
  скоріше впав, зміни продуктивності відкочуються самі. Такі сесії більше не позначають зміни як «без ефекту».
- **Майнінгова карта: повноекранна гра поза бібліотекою знову впиралася в 60 FPS.** Вікно-піксель, що знімає ліміт,
  ставилося лише над відомими іграми. Тепер — і над невідомою програмою на весь монітор, яку малює майнінгова карта,
  якщо вона з папки гри (не браузер, плеєр чи лаунчер), а в журналі видно, яка карта малює гру на весь екран.
- **Автоматичне виявлення ігор на ПК.** Окрім Steam, Epic, GOG і Ubisoft — ігри з «Програм та засобів» Windows
  (Riot, EA, Battle.net, Rockstar, окремі інсталятори), з папок на корені дисків і в «Games» / «Игры» / «Ігри» (за
  ознаками рушія: Unity, Unreal, Steam API, архіви даних), а також ігри, які OptimaX побачила запущеними на весь
  екран. Вони потрапляють у бібліотеку, автоматичний режим гри й (якщо ввімкнено) призначення на майнінгову карту.
  Пошук ігор не працює, поки йде гра (обхід дисків на HDD дав би фризи), — лише після її закриття; про ігри, які
  нові джерела знайшли вперше після оновлення, OptimaX не сповіщає.
- **Ігрові режими для будь-якого ПК, не лише для P106.** Новий режим «Змагальний»: вертикальна синхронізація —
  вимкнено; розмиття в русі, глибина різкості, зерно, хроматична аберація й лінзові ефекти — вимкнено там, де вони є у
  файлі гри; NVIDIA Reflex — увімкнено в CS2, Call of Duty і Battlefield (лише якщо був вимкнений; «+ Boost»
  лишається); тіні, текстури й дальність — як були. Є для всіх ігор із пресетом. Нові ігри: Apex Legends, PUBG,
  VALORANT, GTA V і GTA V Enhanced, Battlefield 2042 / 6, Rainbow Six Siege, Rust — лише параметри, назви яких
  підтверджено у справжніх файлах цих ігор; ключ, якого у файлі немає, не дописується. Режим вибирається просто на
  картці гри в Бібліотеці (той самий вибір, що й у «Готовності до ігор»), відкат — «Повернути», рівно до старих
  значень. Rainbow Six: якість змінюється лише з пресетом Custom (інакше гра її не бере) — тоді тільки vsync.
- **Аудит коду 7.8 (безпека).** Підкинутий у %APPDATA% файл незавершеної зміни більше не переноситься в захищений
  журнал і не відкочується з правами адміністратора (міг записати будь-що в HKLM); зі старого журналу переносяться
  лише параметри, які змінює сам каталог. Очищення папок і перенесення кешу шейдерів перевіряють посилання перед
  кожним видаленням / переносом, а відновлення кешу створює папки по одній. Обслуговування за розкладом бере папки з
  Windows API, а не зі змінних середовища. «Високий пріоритет» з «Моїх ігор» / імпорту — лише для імен ігор (не
  svchost.exe тощо). Знімок налаштувань відеокарти з settings.json обмежено межами OptimaX.
- **Аудит коду 7.8 (чесність і стабільність).** Перевірка пам'яті Windows читалася навпаки (справна пам'ять —
  «помилки»). Автозапуск, розклад, режим майнінгової гри, «Без змін» розумної оптимізації, таймер, звільнення
  пам'яті, дефрагментація й SFC/DISM більше не кажуть «готово» при збої. Під час закриття OptimaX фоновий такт уже
  не вмикає режим гри знову. Автовиявлення ігор не бере браузери й Electron-програми (resources.pak), не створює
  двійників гри й шукає античит у корені гри. Клавіша Win у грі не «залипає». Фільтр реклами не запускає
  PowerShell і не чистить кеш DNS щохвилини. Захист від античиту впізнає codNN-cod.exe. Оновлення беруть лише
  теги й сторінки свого репозиторію. Швидке очищення не чіпає Prefetch.
- **Аудит коду 7.8 (другий прохід).** Відкат OneDrive знову встановлює її справжнім winget (і для старих записів
  журналу). Rescue-файл не рахує збоєм службу чи задачу, яку Windows уже прибрала. Команди, які вже в потрібному
  стані (Recall, класичне меню, зарезервоване сховище, динамічний таймер), не перезаписуються й не дають «невдачу».
  Точка відновлення не вмикає захист системи сама — каже, що він вимкнений. Пошкоджений settings.json більше не
  валить фоновий такт, головну сторінку й рекомендації ігор. Фільтр реклами, «Мої ігри», видалення драйверів,
  перевірка пам'яті, режими майнінгової карти, режим гри й банер відкату чесно показують збій. Майнінгова карта:
  одночасні кроки не перетинаються. SFC / DISM не запускаються двічі подвійним кліком; «Зупинити» в розумній
  оптимізації не відкочує двічі. Зависання відеодрайвера рахуються випадками, а не подіями; гарячий диск — «увага»,
  а не «поріг відмови». Аварійна зупинка CPU-тесту — вище 96 °C (Ryzen штатно тримає 95). Попередження про XMP не
  показується на ноутбуках. Сторінка «Еко» й аналіз збоїв не гальмують вікно.
- **Аудит коду 7.8 (третій прохід).** OneDrive не видаляється, поки Робочий стіл чи Документи лежать у ній (файли «лише
  в хмарі» стали б недоступні). Compact OS не розпаковує систему, стиснуту ще до OptimaX. Відкат DNS шукає адаптер за
  GUID, а частота екрана — за самим монітором, а не за номером виходу, який змінюється після перепідключення.
  «Еко»: стара частота екрана записується до зміни, видалення OptimaX повертає її й ліміт відеокарти; ярлики не
  створюються від імені іншого адміністратора. Фільтр реклами після зміни налаштувань чекає, поки служба справді
  перезапуститься, а ні — повертає DNS (інтернет не зникає). Посеред гри OptimaX не запускає перевірку DirectX
  (фриз). Запис сесії оверлея зберігається, коли оверлей вимкнули чи гру закрили. Ловець фризів пише запис WPR у
  фоні. Обкладинки бібліотеки вантажаться у фоні; CPU-Z, DiskInfo і сервери ігор не опитуються на прихованих
  сторінках. Розгін AMD — лише андервольт, не вище заводської напруги. Exe з папок Windows, куди може писати
  користувач (Temp, Tasks тощо), більше не вважаються «системними»; Rust-модуль перевіряє ще й власника файлу.
  Ігри, побачені на весь екран, запам'ятовуються за повним шляхом (дві гри з game.exe), без Electron-програм.
  Перевірка суми оновлення через PowerShell знову працює; пароль сертифіката більше не потрапляє в командний рядок
  збирача й журнал збірки.
- **Безпека й хибні спрацювання антивірусів.** Команди PowerShell — відкритим текстом (`-Command`) з політикою
  `RemoteSigned`, а не закодованими (`-EncodedCommand`) з `Bypass`; у сценарії аварійного відкату так само, а
  значення, які розібрав би `cmd.exe` (лапки, переноси рядка, не-ASCII), — як і раніше в base64. Збірка компілює
  власний завантажувач PyInstaller замість готового, спільного з тисячами інших програм. Прибрано код, що вимикав
  Microsoft Defender (зміна не пропонується з 6.9; відкат у тих, хто застосував її раніше, лишився). У «Підпис коду й
  приватність» — що робить OptimaX, щоб антивіруси не помилялися, і куди повідомляти про хибне спрацювання.
- **Аудит коду 7.8 (четвертий прохід, сім незалежних перевірок).** Межа андервольту й відновлення карти AMD беруть
  заводські значення із захищеної копії, а не з settings.json (туди «заводську» напругу могла вписати будь-яка
  програма). Генерацію кадрів, увімкнену між «до» й «після», розумна оптимізація тепер справді помічає. Позначка
  перерваного пакета не зникає через фоновий відкат під час запуску. Відкат OneDrive має 30 хв на winget, а не 2.
  Recall і зарезервоване сховище: збій запиту стану більше не дає «готово» без дії. Відкат DNS чесно каже «не
  вдалося», якщо адаптери не прочитались чи Windows відмовила. «Еко» не забуває частоту екрана, яку не вдалося
  повернути. Вимкнення планового обслуговування спрацьовує й тоді, коли задачу вже прибрали. Налаштування бібліотеки
  й майнінгової карти з кількох потоків більше не губляться. Посеред гри — менше роботи: кеш перевірки відеокарт лише
  цього запуску Windows, сервер гри пишеться раз на 5 хв, процес гри під суворим античитом не відкривається.
  Пам'ять серверів не валить сторінку «Мережа»; збереження фільтра реклами каже, якщо служба не запустилась знову;
  трасування маршруту стає на паузу для гри на слабкому ПК; 6 ГГц Wi-Fi не видається за 5 ГГц. Картка режиму гри
  застосовує саме видимий режим; ліміт FPS у Call of Duty ставиться й тоді, коли в грі було 0; Unreal-гру з
  невідомим exe не змінюємо (не перевірити, чи вона запущена). Клавіша Win не залипає, ловець фризів дописує запис
  при зупинці, файли UTF-16 BE лишаються BE. Тексти режимів, Windows Update й античиту — точно про те, що робиться.
- **Журнал і картка пояснюють, що GPU-тест майже не бачить змін Windows** (вони діють на процесор і фон), і радять
  міряти у своїй грі. Для майнінгової карти без виходів «Чому приросту майже немає» називає стелю: кадри копіюються у
  вбудовану графіку, і приріст тут дають DXVK та налаштування гри, а не зміни Windows.

<details>
<summary>English</summary>

- First-run welcome and a simpler home for newcomers: three plain-language steps (what the PC is for, simple view or
  all features, why nothing will break), then "Show what to improve" opens the plan with its change review — a
  careful Safe plan for study and work, Low-end on weak PCs. The simple home is "Home" with one big "Speed up my PC"
  button, three next-step tiles and a "Nothing will break" card, without live percentages or the bottom bar; the
  menu shows labels and, for study and work, hides the game sections. Run it again from Settings; upgrades don't
  show it.
- FPS with frame generation (DLSS FG, FSR FG, AFMF, XeSS-FG): on-screen FPS, 1% low and stutters come from displayed
  frames, the game's own FPS is shown separately ("150 FPS · 75 game (FG)"); before/after runs with generation in only
  one of them aren't compared.
- Each game's anti-cheat is detected before launch and shown in the library; with a strict anti-cheat OptimaX never
  changes the game process's priority, affinity or EcoQoS.
- Game server and ping: short ETW windows find the server, ping without ping.exe (≈ hop before the server when it
  ignores ping), remembered per game; Network page and overlay. Off by default on CPUs with up to 4 threads.
- Windows Update during games (Game mode option): update services that Game mode stopped and Windows restarted are
  stopped again (checked every 2 min, up to 3 times) and active hours cover the next 10 hours, so Windows doesn't
  schedule a restart mid-game (except deadline-enforced ones or when a group policy sets active hours); everything is
  restored after the game unless you changed it yourself, after a crash and in OptimaX-Rescue.cmd.
- Refresh rate: a warning at game start when the monitor runs below its max; "Raise refresh rate" with a 15-second
  keep-or-revert dialog. Game profile scenarios: main screen only, keep the screen on, raise refresh rate.
- Graphics settings for any Unreal Engine 4/5 game and Deadlock, per-game focus (More FPS / Balance / Quality) and an
  optional FPS cap just below the refresh rate.
- Call of Duty (Warzone, MW4, BO7, BO6) game settings preset in s.1.0.codNN.txt: lower shadows (Low, player shadows
  kept), particles, AO, volumetrics, reflections, VSync off; textures and VRAM target on low-VRAM cards; values are
  only lowered (except Reflex in Competitive) and enumerated values are only written when the line's own comment lists
  them; optional FPS cap (within the game's 30–300); per-key rollback.
- Network: a route map from the PC to the game server — ping, a one-minute graph, contribution, jitter and loss
  for every hop, and where the delay comes from (Wi-Fi, router, provider or further).
- Tools: 21 tiles instead of 32 (similar pages became tabs); Network is its own menu item with Ad block as a tab.
- Stutters are counted honestly (rolling median, 20 ms / +8 ms floors, a run is one stutter, an FPS level change isn't
  one). Disabling fullscreen optimizations is no longer part of automatic plans.
- Smart optimization: −9.8% was shown as "no change" (3+3 runs, ±10% margin). It now adds runs until the expected
  margin is within ±4% (GPU test up to 8, game up to 5); if it stays above ±5% the result says the test can't see a
  difference, skips the noise-driven search and rolls performance changes back when FPS leaned lower. The card warns
  that the GPU test barely sees Windows changes; mining cards get an honest FPS-ceiling explanation.
- Game modes for any PC, not just the P106: a new Competitive mode (VSync off; motion blur, depth of field, film
  grain, chromatic aberration and lens effects off where the game's file has them; NVIDIA Reflex on in CS2, Call of
  Duty and Battlefield, Boost kept; shadows, textures and view distance stay) for every game with a preset, plus Apex
  Legends, PUBG, VALORANT, GTA V / Enhanced, Battlefield 2042 / 6, Rainbow Six Siege and Rust (only confirmed setting
  names; missing keys are never added). Pick the mode on the game's card in the Library; Restore brings back the exact
  old values.
- Code audit (security): a planted legacy pending-change file is no longer migrated/replayed as admin; legacy journal
  migration accepts only catalog targets; cleanup and shader-cache moves re-check links; maintenance paths come from
  the Windows API; game priority refuses system/generic exe names; GPU snapshot values are clamped.
- Code audit (honesty/stability): Windows Memory Diagnostic result was read backwards; several actions no longer
  report "done" on failure; closing no longer re-enables game mode; auto game discovery ignores Chromium/Electron
  apps and duplicate entries; the Win key no longer sticks; ad-block DNS checks are lighter; codNN-cod.exe is
  recognized as anti-cheat protected; updater accepts only our repo's tags and pages.
- Code audit (second pass): OneDrive rollback reinstalls it with the real winget (old journal records too); the
  Rescue file no longer counts a service/task Windows already removed as a failure; commands already in the target
  state are skipped instead of failing; restore points no longer turn System Protection on by themselves; a damaged
  settings.json no longer breaks the background tick, home page or game advice; several pages show failures
  honestly; mining-card steps can't overlap; SFC/DISM can't be queued twice; driver resets are counted per incident;
  a hot disk is "caution", not "failing"; CPU test emergency stop above 96 °C; no XMP warning on laptops.
- Code audit (third pass): OneDrive isn't removed while Desktop/Documents live in it; Compact OS isn't undone if it was
  on before OptimaX; DNS rollback finds the adapter by GUID and refresh-rate rollback finds the monitor itself; Eco
  records the old refresh rate before changing it and uninstall restores it and the GPU limit; the ad-block service
  restart waits for the service and restores DNS if it doesn't come back; no DirectX probe mid-game; overlay
  recordings are saved when the overlay or game closes; library covers, CPU-Z/DiskInfo/server timers no longer load
  the UI; AMD tuning only undervolts; user-writable Windows subfolders aren't trusted; auto-detected games are keyed
  by full path and skip Electron apps; the PowerShell update-checksum fallback works again; the signing password is
  no longer on the build command line or in the build log.
- Security and antivirus false positives: PowerShell commands run in plain text (`-Command`) with the `RemoteSigned`
  policy instead of encoded (`-EncodedCommand`) with `Bypass`; the emergency-rollback script too, while values that
  `cmd.exe` would parse (quotes, line breaks, non-ASCII) stay base64. The build compiles its own PyInstaller
  bootloader instead of the prebuilt one shared by thousands of programs. The code that disabled Microsoft Defender
  is gone (not offered since 6.9; rollback for earlier users stays). Code signing & privacy now explains what OptimaX
  does to avoid false positives and where to report one.
- Code audit (fourth pass, seven independent reviews): AMD undervolt limit and restore use stock values from a
  protected copy, not settings.json; Smart optimization really notices frame generation switched on between before
  and after; the interrupted-batch marker survives background rollbacks at startup; OneDrive rollback gets 30 min for
  winget; a failed Recall / reserved-storage state query no longer reports "done"; DNS rollback reports failure when
  adapters can't be read; Eco keeps a refresh rate it couldn't restore; turning scheduled maintenance off works when
  the task is already gone; library and mining-card settings written from several threads are no longer lost; less
  work mid-game; saved game servers can't break the Network page; saving ad-block settings warns if the service
  didn't come back; route tracing pauses for games on weak PCs; 6 GHz Wi-Fi isn't reported as 5 GHz; the Library
  game-mode card applies the mode shown; the Call of Duty FPS cap is set when the game had 0; Unreal games with an
  unknown exe aren't changed; the Win key can't stick; the freeze catcher finishes its recording on stop; UTF-16 BE
  files stay BE. Mode, Windows Update and anti-cheat texts now say exactly what happens.
- Mining card: fullscreen games outside the library were capped at 60 FPS again — the unlock window now also covers
  an unknown fullscreen app the mining card renders if it sits in a game folder (not browsers, players or
  launchers). Games are now found automatically beyond Steam/Epic/GOG/Ubisoft: Windows "Apps & features" entries,
  game folders on drive roots and in Games folders (by engine markers), and games seen running fullscreen.

</details>

## [7.7.1] — 2026-12-12

### Змінено

- **Ноутбук: план «Ігровий» без «максимуму процесора».** Звіт 7.7.0: Core Ultra 7 255HX + RTX 5060 Laptop, GPU-тест
  після розумної оптимізації 385 → 219 FPS. Процесор і відеокарта ноутбука ділять живлення й охолодження, і EPP 0 з
  агресивним Turbo («Максимум від розетки») забирали вати у відеокарти. Тепер на ноутбуці план, як і на портативній
  консолі, не містить змін, що тиснуть на процесор; продуктивність від зарядки дає «Режим живлення» Windows. Вручну
  ці зміни доступні, як і раніше.

### Виправлено

- **Розумна оптимізація: стало гірше, а причину не знайдено — зміни лишались.** Тепер зміни продуктивності
  відкочуються самі, без кнопки (інші — приватність, реклама, мережа — лишаються). Що не вдалося відкотити, лишається
  на кнопці «Відкотити всі зміни продуктивності». Анонімний результат (якщо дозволено) рахує зміни вже після відкату.
- **Розумна оптимізація на нестабільних замірах.** Розкид між замірами «до» понад 10% (нагрів, батарея, фонове
  оновлення) — ще два заміри; не вщухло — OptimaX нічого не змінює й підказує, що зробити. Раніше з похибкою ±30%
  сесія застосовувала зміни, і пошук винної бачив лише випадковість.

<details>
<summary>English</summary>

- Laptops: the Gaming plan no longer maxes out the CPU (EPP 0, aggressive Turbo) — on a laptop that takes watts from
  the GPU (7.7.0 report: Core Ultra 7 255HX + RTX 5060 Laptop, GPU test 385 → 219 FPS). The Windows power mode gives
  performance on the charger; the changes stay available manually.
- Smart optimization: when it's worse and no single cause is found, performance changes are now rolled back
  automatically (privacy, ads and network changes stay); anything that couldn't be undone stays on the button.
- Smart optimization: if the measurements before changes spread more than 10% (heat, battery, background updates),
  two more are taken; if it doesn't settle, nothing is changed and OptimaX says what to do.

</details>

## [7.7.0] — 2026-12-11

### Додано

- **Ноутбук: гра на вбудованій графіці.** На ноутбуці з двома відеокартами OptimaX помічає ігри бібліотеки, яким
  Windows не закріпила дискретну карту, і однією кнопкою ставить їм «Висока продуктивність» через профіль гри (з
  відкатом). Такі ігри часто малює вбудована графіка — у рази повільніше.
- **Ноутбук: «Режим живлення» Windows.** Нова зміна «Режим живлення: Найкраща продуктивність» (повзунок Windows на
  «Збалансованій» схемі, від зарядки) з відкатом; від батареї OptimaX її не застосовує й пише чому. «Перевірка
  збірки» показує, коли ноутбук працює від батареї.
- **Чому приросту немає.** Результат розумної оптимізації без приросту пояснює причину: що саме обмежує FPS (з
  типовим приростом після виправлення), GPU-тест, у якому не видно змін для процесора, або «ПК уже налаштований».
  Кнопка «Що обмежує FPS» відкриває «Готовність до ігор».
- **Налаштування ігор для слабкого ПК** («Готовність до ігор»): CS2, Fortnite, Minecraft Java — тіні, деталі,
  згладжування й ефекти на мінімум у файлі гри. Змінюються лише наявні параметри з білого списку; відкат повертає
  лише їх. Гра має бути закрита.
- **Нові процесори:** мікрокод Intel 13/14 покоління (Vmin Shift, потрібен 0x12B+) і Core Ultra 200S (0x114+,
  Windows 24H2), оновлення Windows з прогнозом розгалужень для Ryzen 5000–9000, драйвер 3D V-Cache для двокристальних
  X3D. На гібридному Intel режим гри переводить фонові програми в режим ефективності (E-ядра).
- **Майнінгова карта: DXVK без ліміту кадрів.** Разом із DXVK OptimaX кладе в папку гри (поруч з exe і в корінь
  гри) свій dxvk.conf: VSync вимкнено, навіть якщо гра його вмикає, а на процесорі з ≤ 4 потоками компіляція
  шейдерів лишає грі один потік. З відкатом разом із DXVK; чужий dxvk.conf гри чи користувача не замінюється. Монітор
  60 Гц однаково показує до 60 кадрів — вищий FPS дає меншу затримку, а карта працює на 100%.
- **Майнінгова карта: без ліміту 60 FPS у повноекранній грі.** Гра на весь монітор переходить у прямий режим виводу
  й чекає оновлення екрана, а кадр з майнінгової карти ще копіюється на карту з монітором — рівно 60 FPS. OptimaX
  тримає над відомою грою невидиме вікно 2×2 пікселі, і Windows повертає звичайне компонування (P106-100 + HD 4000,
  Unity-гра: 60 → 100+). Ціна — близько кадру затримки компонування; перемикач на сторінці «Майнінгова карта».
- **«Датчики»: шкали й графіки.** Картка на пристрій: дугові шкали температури (колір — за порогом сповіщень) і
  завантаження, решта показників рядками, заповнення пам'яті смугою, графік за останні 2 хвилини. Таблиця з мін /
  макс / середнім — перемикачем «Шкали / Таблиця».
- **«Відеокарта»: живі шкали.** Температура, завантаження, частоти ядра й пам'яті (частка від максимуму карти),
  споживання, вентилятор, відеопам'ять і лінія PCIe смугами, графік за 2 хвилини; паспорт — картками груп, порожні
  групи вбудованої графіки не показуються. На ПК з майнінговою картою спершу відкривається вона.
- **Монітор на телефоні** переїхав з «Діагностики» в окрему плитку «Інструментів».
- **Майнінгова карта: захист від падінь.** Якщо ПК перезавантажився посеред гри на майнінговій карті (раптове
  вимкнення, синій екран відеодрайвера) або гра впала, OptimaX під час наступної перевірки робить для цієї гри крок
  назад: спершу прибирає «без ліміту кадрів», а якщо збій повторився — повертає гру до оригіналу, і каже про це.
  Повернути — вибрати режим гри ще раз.

### Виправлено

- **Монітор на телефоні не показував FPS** (R.E.P.O. на P106-100: «—»): PresentMon шукав процес за ім'ям exe в
  нижньому регістрі. Тепер FPS — тим самим потоком, що й FPS-оверлей (за PID гри, з кадрами її інших процесів), плюс
  1% low.
- **«Завантажити PresentMon» — «HTTP Error 403: rate limit exceeded».** GitHub API без входу дає 60 запитів на
  годину з однієї IP. Тепер PresentMon (MIT, підпис Intel) іде разом з інсталятором у tools\ і нічого не
  завантажується; а якщо завантажувати все ж треба — при відмові API OptimaX бере версію зі сторінки останнього
  релізу й приймає файл лише з дійсним підписом Intel.
- **Аудит 7.7.** Захист від падінь: крок назад лише після справжнього відкату (інакше — чесне «не вдалося»), збій
  старший за вибраний режим не рахується, відключення світла лише прибирає «без ліміту», журнал подій читається без
  блокування інших змін; dxvk.conf, який користувач відкотив сам, не повертається; вікно-піксель — лише над грою,
  яку малює NVIDIA, і щотакту знову нагору; PresentMon запускається лише з підписом саме Intel Corporation; файли
  пресетів ігор перевіряються на підміну папки посиланням перед заміною; VSync-off тестової збірки відкочується
  під час запуску.
- **Відкат Ultimate після перезавантаження з закріпленою схемою** падав з «powercfg -setactive: Group policy
  override settings exist…»: OptimaX оновлює політики комп'ютера й пробує ще раз; якщо Windows перечитує
  закріплення лише під час запуску — так і пише, а чужу групову політику називає й не чіпає.

<details>
<summary>English</summary>

- Laptops: games rendered by the integrated graphics are spotted and moved to the discrete GPU through the game
  profile (with undo); new change "Power mode: Best performance" for the Windows power slider on the charger.
- Smart optimization explains a zero result: what limits FPS and the typical gain from fixing it, a GPU test that
  can't show CPU-side changes, or an already tuned PC.
- Game settings for low-end PCs in Game readiness: CS2, Fortnite, Minecraft Java; undo restores only the changed
  settings.
- New CPUs: Intel 13th/14th gen and Core Ultra 200S microcode, the Windows branch prediction update for Ryzen
  5000–9000, the 3D V-Cache driver for dual-CCD X3D; in game mode background apps use efficiency mode on hybrid Intel.
- Mining cards: DXVK games get OptimaX's dxvk.conf (no VSync cap, shader compilation leaves a thread free on
  4-thread CPUs), undone with DXVK; a foreign dxvk.conf is kept. After a PC restart or game crash during a game on
  the mining card, OptimaX steps back for that game: first the frame cap removal, then the original mode.
- Mining cards: no 60 FPS cap in fullscreen games — an invisible 2×2 pixel window over the game keeps Windows from
  direct (independent flip) presentation (P106-100 + HD 4000: 60 → 100+), about one frame of compositor latency.
- Sensors and GPU: gauges with 2-minute graphs (the sensors table is one click away), the GPU passport as group
  cards; the phone monitor moved to its own Tools tile.
- Fixed: the phone monitor showed no FPS (PresentMon looked for a lower-cased exe name); it now uses the overlay's
  frame stream by game PID and adds 1% low.
- Fixed: "Download PresentMon" failed with "HTTP Error 403: rate limit exceeded" — PresentMon now ships in the
  installer (tools\), and the download falls back to the latest release page with an Intel signature check.
- 7.7 audit: the crash guard only steps back after a real undo and ignores crashes older than the chosen mode or
  plain power cuts beyond the frame cap; a dxvk.conf the user undid stays off; the pixel window only covers games
  on the NVIDIA card; PresentMon must be signed by Intel Corporation; game preset files are re-checked for folder
  swaps before replacing.
- Fixed: undoing Ultimate Performance after a restart with a locked plan failed with "Group policy override"; OptimaX
  now refreshes computer policy and retries, and names a foreign Group Policy without touching it.

</details>

## [7.6.0] — 2026-12-11

### Додано

- **«Інструменти» — усе плитками.** Hardware Center із вкладками, «Миша», «Ноутбук», «Очищення», «Автозавантаження»,
  «Програми», «Мережа» й «Блок реклами» — тепер одна сторінка з плитками в трьох групах (Ігри, Залізо, Windows і
  мережа). Плитка відкриває інструмент на всю сторінку, у шапці — «←» назад до плиток.
- **«Готовність до ігор»:** Visual C++ 2015–2022 (x64 і x86), DirectX 9–11 (d3dx9_43 / xinput1_3 / d3dx11_43, яких
  немає в самій Windows), .NET Framework 4.8, файл підкачки — з кнопкою «Встановити» (офіційні пакети winget), плюс
  усе з «Перевірки збірки», що впливає на FPS: XMP, Resizable BAR, частота монітора, VBS, HAGS, драйвер.
- **«Що обмежує FPS»:** під час гри міряє відеокарту й найзавантаженіше ядро (не загальне завантаження — на 14
  потоках воно може бути 25 % при ігровому ядрі на 100 %) і каже: відеокарта, процесор, ліміт кадрів чи баланс — з
  порадами саме для цього випадку й розкладом ядер (P/E, двокристальний X3D). Нічого не змінює.
- **«Оптимізація Steam»:** автозапуск Steam разом із Windows — через журнал; оверлей, завантаження під час гри,
  кешування шейдерів, прискорення інтерфейсу й легкий режим бібліотеки — кнопкою до потрібної сторінки налаштувань
  Steam (свої файли Steam перезаписує сам, тож OptimaX їх не правлять).
- **«Керування пристроями»:** MSI Mode і прив'язка переривань переїхали сюди з «Перевірки збірки», плюс пріоритет
  переривань пристрою (DevicePriority) — через журнал.
- **Профіль гри — «Потоки гри»:** без потоку 0, лише P-ядра (Intel 12–14 покоління) чи лише кристал із V-Cache
  (двокристальні X3D) — показуються лише режими, що мають сенс на цьому процесорі. І **затримка після запуску**:
  пріоритет і потоки ставляться, коли гра вже завантажилась.
- **Анонімні результати тестів — лише за згодою.** Після першої «Розумної оптимізації», пари замірів FPS чи
  GPU-тесту OptimaX один раз питає, чи можна надсилати такі результати, і показує дослівно, що піде: версія,
  збірка Windows, моделі процесора й відеокарти, обсяг пам'яті, цифри до/після, exe гри. Без імені, шляхів,
  серійних номерів і будь-якого ідентифікатора. Вимикається в «Налаштуваннях». Ідуть через ретранслятор автора
  (`tools/stats-relay`), токена бота в програмі немає.
- **Режим гри — плитками, і «Тихіший фон»:** браузери й лаунчери (зокрема steamwebhelper) на час гри отримують
  пріоритет «нижче звичайного» і повертаються після неї; Discord і запис не чіпаємо. У профілях «Мінімальна
  затримка» й «Рівний фреймтайм» — увімкнено.
- **«Масштаб інтерфейсу»** у «Налаштуваннях» → «Вигляд»: 90 %, як у Windows, 110 %, 125 %, 150 % — поверх масштабу
  Windows, для 4K без масштабування, маленьких ноутбуків і телевізорів. Діє після перезапуску.
- **Режим гри — «Блокувати Win».** Поки гра на передньому плані, Win не відкриває «Пуск» і не викидає на робочий
  стіл; у браузері, провіднику й на робочому столі працює як завжди. Це гачок клавіатури в самій OptimaX — у
  Windows нічого не змінюється, а якщо OptimaX закрилася, Win одразу працює. За замовчуванням вимкнено.
- **Еко-режим для роботи від зарядної станції чи ДБЖ** (нова сторінка «Еко»). Ідея користувача: коли вимикають
  світло, ПК з усіма оптимізаціями працює на повну й швидко розряджає станцію. Еко — один запис журналу:
  - окрема схема живлення «OptimaX Eco» (копія «Економії енергії»): без турбо-бусту, максимальний стан процесора
    70% (налаштовується 30–99%). Ваша схема з усіма змінами OptimaX не змінюється — «Повернути продуктивність»
    вмикає саме ту схему, що була, і видаляє нашу. Закріплену схему (зміна «Закріпити схему живлення») політика
    на час Еко теж тримає на «OptimaX Eco» й повертається першою;
  - ліміт потужності відеокарти — 70% від стандартного (NVIDIA через NVML; AMD — найнижчий дозволений драйвером
    зсув). Той самий запис журналу, що й у розділі кулерів: «Відкотити все» й OptimaX-Rescue.cmd повертають
    заводські значення. Драйвер скидає ліміт після перезавантаження — поки Еко ввімкнено, OptimaX ставить його знову;
  - фонові служби (індексування, SysMain, телеметрія, звіти про помилки, BITS, оптимізація доставки, карти), які
    зараз працюють, зупиняються без зміни типу запуску; оновлення Windows — на паузі 7 днів (закінчиться сама).
    Програми користувача не закриваються;
  - за бажанням — частота екрана 60 Гц, повертається попередня.
- **Перемикання без вікна OptimaX:** гаряча клавіша Ctrl+Alt+Shift+E (з Shift — щоб не забирати AltGr+E, знак €),
  пункт у треї, ярлики «OptimaX Еко» / «OptimaX Продуктивність» на робочому столі — через задачі планувальника з
  найвищими правами (без вікна UAC, працюють і від батареї, і коли OptimaX закрита: тоді вона запускається в трей).
  Запущена копія отримує команду через той самий канал, що й «показати вікно»; приймаються лише дві відомі команди.
  Параметр запуску `--profile=eco|perf`.
- **Автоматично від батареї:** ДБЖ, підключене кабелем USB, Windows бачить як батарею — Еко вмикається саме, а коли
  світло повертається, знову «Продуктивність» (лише якщо Еко ввімкнулося автоматично). Зарядні станції комп'ютеру
  про відключення не повідомляють — для них ярлики й гаряча клавіша; сторінка показує, чи бачить Windows батарею.

### Виправлено

- **Картка «Мій ПК після OptimaX» показувала приріст у межах похибки:** «+5%» GPU-тесту при +0,6% у Cyberpunk 2077.
  Тепер різниця, меншу за похибку замірів (не менше 2%), картка показує як «≈ 0% · в межах похибки», а не приріст.
  Звіт: i5-14600K + RX 7800 XT.
- **Картка й дашборд підписували вбудовану графіку** (UHD Graphics 770) замість дискретної відеокарти, коли
  вбудована ввімкнена. Тепер — головна дискретна карта.
- **Відкат «Вимкнути віджети й новини»: «PermissionError: [WinError 5] Access is denied».** Якщо значення в реєстрі
  вже початкове (наприклад, після «Відновлення системи»), відкат вважається виконаним без запису. Якщо Windows не
  дає змінити розділ навіть адміністратору — зрозуміле повідомлення замість PermissionError; крок лишається в журналі.
- **Тест клавіатури: PrtSc і Win не зараховувались.** У Windows 11 PrtSc забирають «Ножиці», Win — меню «Пуск»;
  тепер обидві читаються напряму (Raw Input, лише поки відкрито тест і лише для його вікна). Fn Windows фізично не
  бачить, але клавіатура перетворює Fn+F1…F12 на медіа-клавіші: тепер у тесті є Fn (на місці правої Win) і ряд
  медіа-клавіш — прийшла медіа-клавіша, значить, Fn працює.
- **FPS-оверлей працював «через раз»:**
  - FPS стрибав чи на мить падав до 0: PresentMon віддає кадри пачками, а лічильник рахував, скільки рядків прочитано
    за останню секунду. Тепер FPS — із часу кадрів самої гри;
  - після Alt+Tab оверлей перезапускав PresentMon і кілька секунд показував «—». Тепер, поки гра жива, кадри
    рахуються й у фоні, а після повернення оверлей з'являється одразу з цифрами;
  - гра у вікні, якої немає в бібліотеці, не визначалась. Тепер — велике вікно програми з папки ігор (Steam, Epic,
    Riot, GOG, Xbox, Ubisoft, EA, Rockstar чи «Games»); лаунчери з цих папок не рахуються;
  - помилка в одному такті більше не зупиняє оверлей до перезапуску OptimaX — вона пишеться в журнал;
  - над віртуальною машиною (VirtualBox, VMware, Hyper-V) і віддаленим робочим столом на весь екран оверлей
    більше не з'являється, і Win там не блокується.
- **Миша без власного протоколу (Rapoo тощо) показувала частоту «—»,** а заміряна частота з'являлася лише з однією
  мишею. Тепер частота рахується, поки рухаєте мишею над полем «Перевірка», і належить саме тій миші (за VID/PID),
  тож працює й з кількома мишами.
- **Вікно профілю гри на екранах 768–900 px:** рядки стискалися, і перемикачі (схема живлення, відеокарта,
  пріоритет) ставали порожніми смугами. Тепер вміст прокручується, кнопки завжди внизу, перемикачі не стискаються.
- **Відкат «Максимального плану живлення»** (розумна оптимізація писала «Не перевірено (не вдалося відкотити чи
  повернути): Максимальний план живлення»). Відкат схем живлення тепер перевіряє систему, а не просто виконує
  записану команду: попередньої схеми вже немає — вмикається «Збалансована» замість відкату, що ніколи не вдасться й
  тримає зміну в журналі; схему Ultimate видалили вручну — видаляти нічого.
- **«Закріпити схему живлення» разом з Ultimate:** після відкату й повторного застосування Ultimate (кожен крок
  розумної оптимізації) політика вказувала на вже видалену схему. Тепер закріплення йде за схемою, яку вмикає
  OptimaX; перевірено й на справжній Windows у CI.
- **Відкат Ultimate після перезавантаження з закріпленою схемою** падав з «powercfg -setactive: Group policy
  override settings exist…»: служба живлення тримає закріплення, прочитане під час запуску Windows, хоч OptimaX
  уже переписала його. Тепер OptimaX оновлює політики комп'ютера й пробує ще раз; якщо Windows перечитує
  закріплення лише під час запуску — так і пише (повторіть відкат після перезавантаження, закріплення вже на
  потрібній схемі), а чужу групову політику називає й не чіпає.

### Змінено

- **Російської мови в OptimaX більше немає** — ні в програмі, ні в інсталяторі, ні в OptimaX-Rescue.cmd. Хто мав
  російську (у налаштуваннях, з інсталятора чи за мовою Windows), отримує українську; англійська лишається.

- Поки Еко ввімкнено, режим гри й профілі ігор не перемикають схему живлення на «Максимальну продуктивність».
  Якщо в мить ввімкнення Еко схему тримав режим гри чи профіль гри, спершу повертається їхня схема — тоді
  «Продуктивність» поверне саме вашу.
- Еко відкотили на сторінці «Резервні копії» в обхід «Продуктивності» — OptimaX сама повертає ліміт відеокарти й
  частоту екрана.
- Видалення OptimaX прибирає задачі й ярлики Еко.

<details>
<summary>English</summary>

- **Tools as tiles:** Hardware Center, Mouse, Laptop, Cleanup, Startup, Apps, Network and Ad blocker are now one
  page of tiles (Games, Hardware, Windows & network); each tile opens its tool full-page with a ← back button.
- **Game readiness:** Visual C++ 2015–2022 x64/x86, DirectX 9–11 extra libraries, .NET Framework 4.8 and the
  pagefile, with one-click winget installs, plus the build checks that matter for FPS (XMP, ReBAR, refresh rate,
  VBS, HAGS, driver).
- **What limits FPS:** measures the GPU and the busiest CPU core while you play and says GPU-, CPU- or cap-bound,
  with advice for that case and the core layout (P/E, dual-CCD X3D). Read-only.
- **Steam optimization:** Steam autostart via the journal; overlay, downloads while playing, shader pre-caching, UI
  acceleration and library light mode via a button to the right Steam settings page.
- **Device control:** MSI mode and interrupt binding moved here from Build check, plus interrupt priority.
- **Game profiles:** Game threads (without thread 0, P-cores only, V-Cache only — only what fits the CPU) and a
  delay after launch. **Game mode** as tiles, with **Quieter background** (browsers and launchers at below-normal
  priority while playing, restored afterwards; Discord and recording untouched).
- **Anonymous test results, opt-in only:** after your first test OptimaX asks once, showing exactly what would be
  sent (version, Windows build, CPU/GPU models, RAM size, before/after numbers, game exe — no name, paths, serial
  numbers or IDs). Off in Settings. Sent via the author's relay; no bot token in the program.
- Fixed: the share card showed a gain within measurement noise (+5 % GPU test vs +0.6 % in game) and the integrated
  GPU instead of the discrete one; the widgets rollback failed with PermissionError (now done if the value is already
  restored, and a readable message otherwise); PrtSc and Win weren't counted in the keyboard test (now via Raw
  Input) and Fn now lights up from Fn+media keys; mice without a vendor protocol (Rapoo) now get their polling rate
  measured per device.
- **Interface scale** in Settings → Look (90 %, as Windows, 110 %, 125 %, 150 %, on top of the Windows scale).
- **Russian is removed** from the program, the installer and OptimaX-Rescue.cmd; anyone who had Russian gets
  Ukrainian, English stays.
- **Game mode — Block Win key** (off by default): while a game is in front, Win doesn't open Start; elsewhere it works
  as usual. A keyboard hook inside OptimaX — nothing in Windows is changed.
- Fixed the FPS overlay working only sometimes: FPS is now computed from the game's frame times instead of PresentMon
  line arrivals (bursts made it jump or drop to 0); Alt+Tab no longer restarts PresentMon (no more seconds of "—" on
  return); windowed games outside the library are detected from game folders; an error in one tick no longer stops
  the overlay.
- **Eco mode for running on a power station or UPS** (new Eco page), suggested by a user. One journal entry: a
  separate "OptimaX Eco" power plan (turbo off, max processor state 70%, adjustable) — your own plan and all OptimaX
  changes stay untouched and Performance switches back to exactly that plan; a graphics card power limit (70% of
  stock on NVIDIA, lowest allowed offset on AMD; re-applied after a reboot while Eco is on); running background
  services (indexing, SysMain, telemetry, BITS…) stopped without changing their start type and Windows Update paused
  for 7 days; optional 60 Hz refresh rate.
- Switch without opening OptimaX: Ctrl+Alt+Shift+E, the tray menu, Eco / Performance desktop shortcuts (scheduled
  tasks with highest privileges — no UAC prompt, they also work on battery and start OptimaX in the tray if it is
  closed), `--profile=eco|perf`.
- Automatic Eco when Windows reports battery power (a USB-connected UPS, laptops) and back to Performance when power
  returns.
- Fixed: Ultimate Performance rollback (Smart Optimization reported it as "could not be rolled back or
  re-applied") — if the previous plan is gone, Balanced is used; a deleted Ultimate plan counts as rolled back; the
  power plan lock follows the plan OptimaX switches to instead of pointing at a deleted one.
- Fixed: Ultimate Performance rollback after a restart with a locked plan failed with "Group policy override
  settings exist…". OptimaX now refreshes computer policy and retries; if Windows only reads the lock at startup
  it says so (undo again after restarting), and a foreign Group Policy is named and left alone.
- While Eco is on, game mode and game profiles no longer switch the power plan; Eco rolled back from Backups also
  restores the GPU limit and refresh rate; uninstalling removes the Eco tasks and shortcuts.

</details>

## [7.5.3] — 2026-12-07

### Виправлено

- **«Розумна оптимізація» зупинялася через одну зміну:** якщо зміну не вдавалося тимчасово відкотити (лишалася
  застосованою) чи повернути (лишалася відкоченою), увесь пошук шкоди зупинявся з «не вдалося відкотити чи повернути
  змін для заміру». Тепер таку зміну прибрано з пошуку (її стан далі не змінюється, тож порівняння лишається чесним),
  а решту перевірено; у підсумку вона названа окремо. Звіт користувача: «Оптимізація ігор у вікні», Radeon RX 6400.
- **Відкат параметра в спільному рядку реєстру** (DirectX: ігри у вікні, VRR, Auto HDR) тепер перевіряє справжній
  результат, як і звичайний запис: якщо рядок тут же переписала Windows чи інша програма, відкат не вважається
  вдалим.
- **«Гірше» через випадковий замір:** якщо заміри «після» вийшли гіршими, OptimaX тепер робить ще 2 заміри того ж
  стану і лише тоді шукає винну зміну. У 7.5.2 один невдалий набір замірів (1% low −4,8% при порозі 4%) давав бейдж
  «гірше, причину не знайдено», хоча 12 замірів пошуку погіршення не підтвердили. Звіт користувача: Ryzen.
- **Підсумок «Розумної оптимізації»** називає метрику, що вирішила вердикт, і її похибку («Вирішив 1% low: −4,8% при
  похибці ±4,1%»), а колір великого числа — за вердиктом, а не за знаком середнього FPS.
- **Ноутбук із двома відеокартами:** OptimaX при запуску сама виставляє собі «Високу продуктивність» у налаштуваннях
  «Графіка» Windows (через журнал, відкат — у «Резервних копіях»; раз для цього exe — відкотили, вдруге не ставить),
  щоб GPU-тест і «Розумна оптимізація» працювали на дискретній карті. Звіти: RTX 4060, Ryzen + RTX 2050.
- **Ноутбук без переліку відеокарт:** якщо перелік карт не отримано, а GPU-тест сам побачив, що NVIDIA простоювала,
  OptimaX пропонує «Високу продуктивність» для себе в налаштуваннях «Графіка» Windows (за згодою, з відкатом), а не
  одразу пише «перевести тест не вдалося». Причина, чому перелік не отримано, — у журналі. Звіт: Ryzen + RTX 2050.
- Тест «інший користувач» на справжній Windows (CI) враховує, що функція там працює.
- **Перевірка відеокарт** записує перелік DirectX ще до Vulkan: падіння чи зависання у Vulkan (сторонній шар оверлея,
  старий драйвер) раніше губило весь перелік, і GPU-тест не знав, яку карту просити. Невдала перевірка більше не
  береться з кешу на 6 годин, а повторюється.
- **GPU-тест не запускався з «[WinError 2] The system cannot find the file specified»:** тепер помилка називає файл
  і причину — exe OptimaX перемістили, перейменували чи забрав антивірус після запуску (звіт: RTX 3060 Laptop, 7.5.0).
- **FPS-оверлей:** PresentMon завершується разом з OptimaX, а не лишається працювати у фоні після її падіння.
- **«Вимкнути AMD ULPS»** — лише для дискретної Radeon: вбудовану графіку Ryzen із UMA 1–2 ГБ уже не вважаємо
  відеокартою AMD; на ноутбуці твік позначено попередженням (без ULPS дискретна карта не засинає).

### Змінено

- **Портативної версії більше немає — лише інсталятор.** Портативний exe лежав там, куди його поклали (часто в
  «Завантаженнях»), а OptimaX з правами адміністратора запускає саму себе для GPU-тесту й перевірок: файл, який
  перемістили чи забрав антивірус, ламав тест («[WinError 2]», звіт: RTX 3060 Laptop), а підмінений іншою програмою —
  запустився б з правами адміністратора. Автозапуск, розклад і DNS-фільтр і так працювали лише у встановленій версії.
  Оновлення тепер лише інсталятором; портативні 7.5.0–7.5.2 за кнопкою «Оновити» відкриють сторінку релізу.
- **Код розкладено по папках** (для розробників): уся програма — у `src/` (`core/`, `ui/`, `pages/`, `lang/`, `hw/`,
  `gpu/`, `games/`, `mouse/`, `net/`, `programs/`); картинки — в `assets/`, скрипти збірки й `version_info.txt` — у
  `packaging/`, правила для учасників (CONTRIBUTING, SECURITY, CODE_OF_CONDUCT) — у `.github/`. Імпорти
  лишилися пласкими (`import engine as E`) — папки в `sys.path` додає `optimax_path.py`. Програма для користувача не
  змінилася.

### Додано

- Докладніший журнал «Розумної оптимізації»: версія, збірка Windows і відеокарти на початку; для параметрів у
  спільному рядку — що саме лежить у рядку, коли перевірка не збіглася; попередження, якщо OptimaX запущено від
  імені іншого користувача, ніж той, що увійшов у Windows (зміни HKCU тоді йдуть в інший профіль).
- Журнал зберігається й у файл `%ProgramData%\OptimaX\logs\smart.log`; кнопка «Копіювати журнал» у вікні.

<details>
<summary>English</summary>

- Smart optimization no longer stops the whole harm search when one change can't be rolled back or re-applied for
  a measurement: that change is left out of the search (its state no longer changes, so comparisons stay fair) and
  is named in the summary. Reported for "Optimizations for windowed games" on a Radeon RX 6400.
- Rolling back a parameter in a shared registry string (DirectX windowed games, VRR, Auto HDR) now verifies the
  real result.
- More detailed Smart optimization log (version, Windows build, GPUs; the actual string when a check fails; a
  warning when OptimaX runs as a different user than the one signed in), saved to
  `%ProgramData%\OptimaX\logs\smart.log`, plus a Copy log button.
- When the runs after the changes come out worse, Smart optimization now takes 2 more runs of the same state before
  searching for a culprit. In 7.5.2 one unlucky set (1% low −4.8% against a 4% threshold) gave “worse, no single
  cause found” even though the 12 search runs didn't confirm it. Reported on a Ryzen PC.
- The Smart optimization summary names the metric that decided the verdict and its error, and the big number is
  coloured by the verdict, not by the sign of the average FPS.
- Laptop with two GPUs: on start OptimaX sets High performance for itself in the Windows Graphics setting (through
  the journal, revert under Backups; once per exe — if reverted, it isn't set again), so the GPU test and Smart
  optimization run on the discrete card.
- The GPU check writes the DirectX list before Vulkan, so a crash or hang in Vulkan no longer loses it; a failed
  check is retried instead of served from the 6-hour cache.
- The GPU test's bare "[WinError 2] The system cannot find the file specified" now names the file and the likely cause
  (the OptimaX exe was moved, renamed or taken by antivirus after it started).
- FPS overlay: PresentMon now exits together with OptimaX.
- "Turn off AMD ULPS" only targets a discrete Radeon (Ryzen integrated graphics with 1–2 GB UMA no longer counts) and
  is marked with a warning on laptops.
- Laptop without a GPU list: if the list of graphics cards couldn't be read but the GPU test saw the NVIDIA card sit
  idle, OptimaX offers High performance for itself in the Windows Graphics setting (with consent and rollback)
  instead of failing straight away. Why the list is missing is logged. Reported on Ryzen + RTX 2050.
- The portable version is gone — installer only. The portable exe lived wherever it was put, and OptimaX (running as
  administrator) launches itself for the GPU test and checks: a moved or quarantined file broke the test, and a file
  swapped by another program would have run as administrator. Updates now come only through the installer.
- For developers: the code now lives in `src/` (`core/`, `ui/`, `pages/`, `lang/`, `hw/`, `gpu/`, `games/`,
  `mouse/`, `net/`, `programs/`), pictures in `assets/`, build scripts in `packaging/`, contributor files in `.github/`. Imports stay flat;
  `optimax_path.py` puts the folders on `sys.path`. Nothing changes for users.

</details>

## [7.5.2] — 2026-12-07

### Додано

- **Сніг узимку:** легкий сніг у вікні з грудня по лютий. Перемальовує лише ділянки навколо сніжинок, стоїть на
  паузі, коли OptimaX згорнута, у треї чи неактивна (і під час гри), вимикається в «Налаштування → Вигляд» і разом із
  «Плавними анімаціями».

### Виправлено

- **«Розумна оптимізація» на AMD:** пошук шкоди зупинявся з «не вдалося відкотити чи повернути змін для заміру: 1»,
  коли повернута зміна вже діяла в системі (службу вже вимкнено, задачі немає) і тому не мала записів відкату. Тепер
  це не вважається збоєм; зупиняють пошук лише справжня помилка, частковий результат чи пропуск. Звіт користувача:
  Radeon RX 6400.
- **Тест клавіатури:** Home, End, PgUp, PgDn, Ins, Del, стрілки, правий Ctrl і Alt, Menu, PrtSc, / і Enter
  цифрового блоку світили не ту клавішу (цифровий блок, лівий Ctrl / Alt). Qt з 6.7 віддає ознаку розширеної
  клавіші як 0xE0xx замість 0x1xx, і вона губилася; тепер її беремо з обох форм і з nativeModifiers. Звіт
  користувача: клавіатура Hator.
- **Миша не знаходилась:** приймач VXE R1 SE+ («Wireless mouse-1k dongle», Compx 3554:f58f) першим інтерфейсом має
  клавіатуру, і OptimaX записувала його в клавіатури. Тепер мишею вважається відомий приймач, пристрій ATK / VXE
  (VID 0x373B) або пристрій зі словом «mouse» у назві (якщо в ньому є колекція миші). Марка — VXE / ATK, а не Compx.

### Змінено

- «Перевірка збірки» більше не радить оновити драйвер відеокарти лише через його дату: дата в Windows часто стара
  й у свіжого драйвера. Попередження, якщо драйвера немає взагалі, лишилося.

<details>
<summary>English</summary>

- Added light snow in the window from December to February: only small areas around the flakes are repainted, it
  pauses while OptimaX is minimized, in the tray or inactive (and during games), and can be turned off in Settings →
  Appearance or together with Smooth animations.
- Smart optimization (AMD, RX 6400 report): the harm search stopped with "could not roll back or re-apply 1 change"
  when a re-applied change was already in effect and therefore had no undo records. That is no longer a failure.
- Keyboard test: Home/End/PgUp/PgDn/Ins/Del, the arrows, right Ctrl/Alt, Menu, PrtSc, numpad / and Enter lit the
  wrong key — Qt 6.7+ reports the extended flag as 0xE0xx, which the 0x1FF mask dropped.
- Mice on receivers that expose a keyboard interface first (VXE R1 SE+, Compx 3554:f58f) were listed as keyboards;
  known receivers, ATK / VXE devices and devices named "mouse" (with a mouse collection) are now mice.
- The build check no longer suggests updating the graphics driver just because of its date; the "no driver" warning
  stays.

</details>

## [7.5.1] — 2026-12-05

Повний аудит коду шістьма незалежними перевірками: ядро й журнал, інтерфейс, залізо й сенсори, тести, розгін GPU,
миші й мережа.

### Виправлено

- **AMD Ryzen: автоматичні плани більше не забирають буст.** OptimaX розпізнає процесор (AMD чи Intel) і на Ryzen
  не додає в майстер, режими й «Розумну оптимізацію» Ultimate Performance, заборону паркування ядер і мінімальний
  стан процесора 100%: Precision Boost / CPPC піднімають частоту робочих ядер, коли решта сплять, а ці зміни тримали
  всі ядра активними. Звіт користувача: 9800X3D + RTX 5070, Windows 11, CS2 — frametime 1,9 → 5–6 мс. Вручну ці
  зміни доступні з попередженням; заборона простою на Ryzen заблокована (ядра крутяться в циклі й забирають ресурси
  сусіднього потоку SMT). Intel — без змін.
- «Економія енергії» на Ryzen і обмеження частоти в моніторі ведуть до налаштувань живлення Windows
  («Збалансований»), а не до Ultimate Performance.
- **Стрес-тести** (CPU, GPU, відеопам'ять, профілі стабільності) тривали після закриття чи падіння OptimaX — уже без
  аварійної зупинки за температурою. Тепер процеси тестів у об'єкті завдання Windows і завершуються разом із
  програмою; PresentMon «Монітора на телефоні» — теж. Тест GPU у «Бенчмарках» зупиняється при перегріві.
- **Результати тестів:** «PASS» більше не ставиться, якщо частина тесту не стартувала (нема OpenGL 3.3, місця на
  диску), її зупинили посеред комбінованого тесту чи навантаження малювала не ігрова карта; помилка старту тесту CPU
  — «немає даних», а не «стабільно». Кадри нічного GPU-тесту зберігаються компактно (не сотні МБ).
- **«Розумна оптимізація»:** відкат чи повернення змін для заміру не вдалися — пошук зупиняється, а не звинувачує не
  ту зміну; тимчасово відкочені зміни повертаються, якщо перевірку застосованих зупинили на першому замірі чи
  відмовилися продовжувати сесію після перезапуску; заміри від батареї й від мережі не порівнюються; замір у грі
  зупиняється одразу.
- **Розгін відеокарти:** «Перевірити» тепер вимагає, щоб на карті стояли значення профілю (після збою чи
  перезавантаження тест ішов на заводських, і «перевіреним» ставав профіль, що впав); профіль, що не пройшов
  перевірку, не застосовується під час запуску; позначка «йде перевірка» не лишається після закриття; андервольт
  NVIDIA обмежує частоту паспортним boost (раніше верх кривої — зсув діяв як розгін); зміни карти — по одній, разом
  з іншими змінами й відкатами; зсув із settings.json обмежено; карта, недоступна під час входу, відкривається знову.
- **Журнал відкату:** журнал, заблокований антивірусом, більше не затирає OptimaX-Rescue.cmd порожнім сценарієм, не
  дає інсталятору видалити журнал і показує попередження; при повному диску невідкочене лишається в записі для
  наступного запуску; параметр видаленої схеми живлення не «висить» у журналі; відкат енергозбереження двох мережевих
  карт поміщається в рядок cmd.exe; тайм-аут стиснення пам'яті не губить запис відкату.
- **Чесні результати дій:** видалення вбудованих програм, перевірка диска (запит підтвердження буває не англійською),
  скидання DNS/Winsock, TRIM, очищення WinSxS і пристроїв повідомляють про помилку, а не «готово»; DNS «легкого»
  режиму блокувальника — лише якщо справді змінено; імпорт налаштувань ігор позначає лише застосовані опції.
- **DNS блокувальника реклами:** повертається за GUID адаптера (номер міг змінитися), обидві родини — IPv4 і IPv6;
  адаптери, яким не вдалося повернути DNS, лишаються в резервній копії й показують «частково».
- **Залізо:** відеокарта на «Базовому відеоадаптері Microsoft» не зникає, а перевірка пропонує драйвер; ПК з USB-ДБЖ
  не вважається ноутбуком; Intel Arc Pro — дискретна; температура Ryzen 1600X/1700X/1800X/2700X і Threadripper 1000/2000
  — без зсуву Tctl; LUID відеокарт після оновлення драйвера без перезавантаження оновлюються (не фальшиві 0 %);
  визначення заліза не чекає завислий диск понад тайм-аут.
- **Миші:** миша з комплекту Logitech MK на одному приймачі з клавіатурою видна; ATK ZERO + не плутається з
  F1 Ultimate 2.0 (DPI писався б не туди); бездротова ATK, що не відповіла CID/MID, не блокує відкат; слід миші на
  8 кГц не накопичує пам'ять.
- **Чуйність:** заміри процесів під час гри, очищення резервної пам'яті й збереження довгих сесій оверлея — у фоні;
  вікно вміщається на екранах 1366×768 і консолях; режим гри, вимкнений вручну, не вмикається знову, поки гра
  працює; результат FPS-тесту — тій грі, яку міряли; меню й таймери не накопичуються; помилка під час запуску не
  лишає процес без вікна.
- **Інше:** режим гри не створює нову схему «Максимальна продуктивність» на кожному запуску неангломовної Windows;
  мастер «мінімальна затримка» не додає параметри «лише вручну»; недокачане оновлення видаляється; оновлення winget з
  обрізаним ID; тест затримки на ПК з понад 64 потоками; шлях гри Epic лише всередині її теки.

### Додано

- «Перевірка збірки»: картка «AMD Ryzen» — якщо зміни, що забирають буст, уже застосовано, називає їх і веде до
  «Резервних копій». Картка платформи «Процесор AMD Ryzen» у Hardware Center. Демо-залізо `OPTIMAX_DEMO=ryzen`
  (9800X3D + RTX 5070).

<details>
<summary>English</summary>

**Fixed (full code audit):** stress tests no longer keep running after OptimaX closes or crashes (Windows job object);
the GPU test in Benchmarks stops on overheating; no PASS for a test part that failed to start, was stopped or ran on
the wrong GPU. Smart optimization stops when a rollback for a measurement fails, restores temporarily undone changes
on stop/decline and doesn't compare battery vs AC runs. GPU tuning: verification requires the profile to be live,
a failed profile isn't applied at startup, NVIDIA undervolt caps at the rated boost clock, GPU changes are
serialized. Journal: a locked journal no longer overwrites OptimaX-Rescue.cmd or lets the uninstaller delete it;
undo records survive a full disk; deleted power plans don't leave stuck records. Honest results for app removal,
chkdsk, DNS/Winsock reset, TRIM and WinSxS cleanup. Ad blocker DNS is restored per adapter GUID, IPv4 and IPv6.
Hardware: driverless GPUs, UPS vs laptop, Intel Arc Pro, AMD Tctl offsets, stale GPU LUIDs. Mice: Logitech MK combos,
ATK model detection. Responsiveness: background process sampling, standby purge and overlay session saving; the window
fits small screens.

**Fixed (AMD Ryzen):** OptimaX detects the CPU (AMD or Intel) and on Ryzen keeps Ultimate Performance, core parking
disable and 100% minimum processor state out of automatic plans — Precision Boost / CPPC boosts busy cores while
the rest sleep (user report: 9800X3D + RTX 5070, Windows 11, CS2 — frametime 1.9 → 5–6 ms). They stay available
manually with a warning; processor idle disable is blocked on Ryzen; Intel is unchanged. Power saver on Ryzen points to
Windows power settings (Balanced). **Added:** a Build check card for already-applied boost-costing changes, an AMD
Ryzen platform card, demo hardware `OPTIMAX_DEMO=ryzen`.

</details>

## [7.5.0] — 2026-12-04

### Додано

- **«Готовність до античитів»** («Діагностика»): чи пустять гру FACEIT, Riot Vanguard, RICOCHET (Black Ops 7),
  EA Javelin (Battlefield 6), Easy Anti-Cheat і BattlEye. Лише читання: Windows 11, TPM 2.0, Secure Boot, VBS,
  Memory Integrity (HVCI), IOMMU, віртуалізація, тестовий режим підпису драйверів, налагодження ядра, апаратний захист
  стека. Вимоги кожного античита — з офіційних сторінок (кнопки «Джерело», дата звірки); «може попросити» не
  видається за «обов'язково». Що вмикається лише в BIOS — OptimaX підказує, де саме. Якщо VBS вимкнула сама OptimaX —
  так і пише й веде до «Резервних копій». Розділ і у звіті.
- **Профілі стабільності** (Hardware Center → «Стрес-тести»): «Швидкий» (15 хв), «Стандарт» (1 год), «Нічний»
  (8 год). Процесор і пам'ять разом, потім відеокарта, потім відеопам'ять; перша ж помилка зупиняє профіль —
  «Помилка на N-й хвилині»; після — нові події WHEA за час профілю. Аварійна зупинка за температурою, як у стрес-тесті.
  GPU-фази — на вибраній ігровій карті; якщо стрес малювала вбудована — так і сказано, «стабільно» не пишемо.
- **«Драйвер NVIDIA»** («Бібліотека» → гра): режим керування живленням, режим низької затримки, обмежувач кадрів,
  вертикальна синхронізація, якість фільтрації текстур — для кожної гри через публічний NVAPI DRS (як NVIDIA Profile
  Inspector). Що було в профілі до зміни, записується в журнал; «Повернути як було» відновлює точно це, а профіль,
  який створила OptimaX, прибирає.

### Виправлено

- **«Розумна оптимізація» падала на першому замірі** на ноутбуках з двома відеокартами (AMD Radeon + RTX 2050) і на
  ПК з майнінговою картою (Intel HD 510 + P104-100): GPU-тест малювала вбудована графіка, а ігрова карта
  простоювала. Перелік карт з'являвся лише після сторінки GPU-тесту — тепер OptimaX читає його сама перед першим
  заміром і просить ігрову карту; майнінговій карті пропонує Mesa, AMD без монітора — «Високу продуктивність» Windows
  (через журнал відкату). Якщо тест усе одно малювала вбудована, — поки нічого не заміряно, пробує «Високу
  продуктивність», потім Mesa. Спосіб (Mesa чи ні) тримається до кінця сесії й після перезавантаження.

<details>
<summary>English</summary>

**Added:** Anti-cheat readiness (Diagnostics) — will FACEIT, Riot Vanguard, RICOCHET (Black Ops 7), EA Javelin
(Battlefield 6), Easy Anti-Cheat and BattlEye let a game run; read-only checks of Windows 11, TPM 2.0, Secure Boot,
VBS, Memory Integrity, IOMMU, virtualization, driver test-signing, kernel debugging and kernel stack protection, with
requirements taken from the developers' official pages (Source buttons, check date) and BIOS hints. Stability
profiles (Hardware Center → Stress tests): Quick 15 min, Standard 1 h, Overnight 8 h — CPU + RAM, then GPU, then
video memory; the first error stops the profile with its minute; new WHEA events are checked afterwards. NVIDIA driver
(Library → game): power management, low latency, frame limiter, VSync and texture filtering quality per game via the
public NVAPI DRS, with the previous profile values in the rollback journal.

**Fixed:** Smart Optimization failed at the first measurement on dual-GPU laptops and PCs with a mining card — the
integrated GPU ran the test while the gaming card sat idle. OptimaX now reads the GPU list itself, asks for the
gaming card, offers Mesa or Windows High performance, and retries before anything is measured.

</details>

## [7.4.2] — 2026-12-02

### Додано

- **Telegram-канал OptimaX** — [t.me/OptimaX_by_X44TO](https://t.me/OptimaX_by_X44TO): новини, бети й анонси
  оновлень. Після оновлення вікно «Що нового» запрошує підписатися (кнопка «Підписатися в Telegram»; канал
  відкривається лише за нею, звичайним браузером користувача, без прав адміністратора); постійна кнопка —
  «Налаштування» → «Telegram-канал».

<details>
<summary>English</summary>

**Added:** the OptimaX Telegram channel, [t.me/OptimaX_by_X44TO](https://t.me/OptimaX_by_X44TO) — news, betas and
update announcements. After an update the What's New window invites you to join (a Join on Telegram button; the
channel opens only when clicked, in your own browser without admin rights); a permanent button is in Settings →
Telegram channel.

</details>

## [7.4.1] — 2026-12-02

Прив'язка переривань до ядра (Hardware Center → «Перевірка збірки» → MSI Mode) — за топологією процесора.

### Виправлено

- **Відеокарті й миші радилось те саме ядро.** «Рекомендовано» рахувалося для кожного пристрою окремо: доки нічого не
  прив'язано, і відеокарта, і USB-контролер миші бачили «CPU 2 · рекомендовано», хоча сенс 7.4 — розвести їх. Тепер
  рекомендації роздаються разом і різні: відеокарті — перше дозволене ядро, миші — наступне; уже прив'язаний пристрій
  лишається на своєму.

### Змінено

- **Ядро 0 і E-ядра — ніколи.** Ядро 0 (обидва його потоки SMT) і так обслуговує більшість переривань і служб
  Windows, енергоощадні E-ядра (Intel 12-го покоління й новіші) повільніші: у списку їх більше немає, «Підібрати за
  DPC/ISR» їх не пропонує (раніше ядро 0 могло виграти, якщо в замірі було тихим), а запис прив'язки до них
  відмовляє — навіть якщо його попросити напряму. Ядра визначаються за GetLogicalProcessorInformationEx
  (RelationProcessorCore, EfficiencyClass), як і раніше.
- **Запобіжник для малих процесорів.** Менше 4 фізичних продуктивних ядер — прив'язку не радимо й не ставимо, лише
  «Авто»: окреме ядро під повним навантаженням стає вузьким місцем.
- **Прив'язка до процесора, якого вже немає** (у BIOS вимкнули ядра чи SMT) — позначка в рядку пристрою й
  попередження під час запуску з тим, куди піти, щоб повернути «Авто».
- CI на справжній Windows тепер перевіряє й прив'язку переривань: запис → перевірка → відкат через журнал на PCI-
  пристрої машини CI.
- `MSISupported` разом із прив'язкою свідомо не вмикається: прив'язка працює й без MSI, а примусовий MSI підходить не
  кожному пристрою — це окремий перемикач, як і раніше.

<details>
<summary>English</summary>

**Fixed:** the GPU and the mouse's USB controller were both recommended the same core until one of them was bound;
recommendations are now planned together and differ (GPU first, then the mouse).

**Changed:** core 0 and efficiency E-cores are never offered, picked by the DPC/ISR measurement or written, even on a
direct request; CPUs with fewer than 4 performance cores keep Auto; a binding to a CPU that no longer exists is
flagged in the device row and at startup; Windows CI now round-trips the interrupt affinity policy on a PCI device.
MSISupported is deliberately not forced together with the binding.

</details>

## [7.4.0] — 2026-12-02

Стабільна версія — той самий код, що й бета 7.4.0-beta.1 (вийшла вранці того ж дня, без звітів про помилки), тепер
для всіх. Оновлення з 7.2.1 отримує все нижче й усе з 7.3.0, яка окремо не випускалася.

Відзивчивість системи й швидкодія самого OptimaX: балансувальник фону працює й поза режимом гри, переривання миші
(USB-контролера) — на окреме тихе ядро за виміром DPC/ISR, час завантаження Windows до й після змін, вимір DPC/ISR
на Rust. Нове — як завжди: зміни системи лише через журнал, з відкатом. Включає все з 7.3.0, яка окремо не
випускалася, і виправлення за незалежним аудитом коду перед випуском (п'ять перевірок паралельно). Що нового в
7.3.0 (миші й клавіатури, Rust, оверлей, «що реально дало», безпека) — [розділ 7.3.0 у CHANGELOG](https://github.com/hatogg/OptimaX-by-X44TO/blob/main/CHANGELOG.md#730--2026-12-02).

### Додано

- **Балансувальник фону завжди** («Ігри» → режим гри → «Балансувальник фону завжди»). І поза режимом гри: коли
  процесор зайнятий щонайменше на 60 %, фонова програма, що забирає понад 15 % усього процесора, тимчасово отримує
  пріоритет «нижче звичайного», а на Windows 11 — ще й режим ефективності (EcoQoS; якщо програма вже керує ним
  сама — не чіпається). Приглушуються лише процеси зі звичайним чи вищим за звичайний пріоритетом (HIGH і REALTIME —
  ні), і ніколи — активна програма з усіма її процесами (вкладки браузера, Electron) та жодна відома гра; користувач перейшов у приглушену програму чи вона 3 такти (12 с) спокійна — усе повертається. Пріоритет
  повертається лише тому самому процесу (перевірка часу створення: номер процесу Windows може віддати іншому);
  список приглушених зберігається в захищеній папці (%ProgramData%\OptimaX\state, не в settings.json, який пише
  будь-яка програма), тож після аварійного завершення OptimaX пріоритети повертаються під час наступного запуску. У реєстр нічого не пишеться. Типово вимкнено.
- **Високий пріоритет усім іграм** («Ігри» → режим гри → «Високий пріоритет усім іграм»). Ігри з «Бібліотеки» й
  знайдені в Steam / Epic / GOG / Ubisoft отримують високий пріоритет процесора й диска одразу під час запуску:
  `Image File Execution Options\<exe>\PerfOptions` (CpuPriorityClass = 3, IoPriority = 3) — пріоритет ставить сама
  Windows, з першої мілісекунди й навіть без запущеного OptimaX. Через журнал, з відкатом; нові ігри бібліотеки
  додаються самі (раз на ~5 хв), вимкнення — відкат усіх. Лише безпечні імена exe: не системні (немає в System32 /
  Windows), не загальні (launcher.exe, game.exe…), без шляху — IFEO діє на будь-який процес із цим ім'ям. Гра з
  «Моїх ігор» із власним «Високим пріоритетом» не дублюється. Самого FPS не додає — допомагає, коли поруч працюють
  важкі фонові програми.
- **«Миша» — окремий пункт меню** (під Hardware Center; старі посилання з Hardware Center ведуть туди). Ліворуч —
  ваші миші й клавіатури, праворуч — вибрана миша: шапка з назвою, станом, протоколом, частотою, DPI і батареєю
  (Razer), вкладки «Продуктивність» (чутливість — повзунок, поле й −/+; частота — стовпчики, клік змінює),
  «Перевірка» (слід руху й тест частоти), «Вказівник Windows» і «Чутливість в іграх».
- **Миші ATK / VXE — DPI й частота прямо в OptimaX.** Протокол пам'яті миші (EEPROM, службова колекція HID
  0xFF02) перенесено з OpenMouse (AGPL-3.0): назва моделі з каталогу ATK HUB (192 USB-ідентифікатори, 148 моделей) чи за відповіддю CID/MID,
  частота опитування 125–8000 Гц (приймач 1K — до 1000 Гц) і DPI активного ступеня — з точною сіткою кожного сенсора
  (PAW3950 / 3950 Ultra / 3395 / 3395 SE / 3955 / 3311 / 3315, CORE26K; кодування перевірено на еталонах самого
  OpenMouse). Як і для Logitech — лише через журнал: до першої зміни в журнал іде знімок сирих байтів пари частоти
  й усіх ступенів DPI, кожен запис перевіряється читанням, а «Повернути як було» записує ці байти назад і теж
  перевіряє. Журнал може записати лише за адресами частоти й ступенів DPI — жодної іншої пам'яті миші. Сенсор
  невідомий — DPI не змінюємо (лише частоту). Поки не підтримано (лишається OpenMouse): VXE R1 через приймач
  0x1085 і приймачі Compx (0x3554). На справжній миші ATK ще не перевірено.
- **Миші Razer — поточний DPI і частота.** Протокол Razer (90-байтові звіти функції; команди звірено з
  OpenRazer) перенесено з OpenMouse разом із його таблицею 111 моделей: свій transaction id для кожної, стеля DPI,
  частота старою командою (дільник 1000) чи HyperPolling (дільник 8000, до 8000 Гц) з підтвердженням там, де
  модель його вимагає. Миша «зайнята» — читаємо ще раз, зіпсований пакет — запит наново, чужий transaction id —
  тиша, а не зміна. Як і для інших мишей — лише через журнал: знімок DPI й частоти до першої зміни, кожен запис і
  відкат перевіряються читанням. Модель, яку в OpenMouse ще не перевіряли на справжній миші (перевірено: Viper V2
  Pro, Viper V3 Pro, Viper V3 HyperSpeed, DeathAdder V3 Pro, Naga V2 Pro, Mouse Dock Pro, Diamondback Chroma), має
  про це напис. Ступені DPI на кнопці миші не змінюються. Razer Synapse краще закрити — він тримає той самий канал.
- **Миші ASUS ROG / TUF — DPI і частота.** Протокол ASUS (64-байтові звіти, блок налаштувань із libratbag)
  перенесено з OpenMouse разом із таблицею моделей: ROG Harpe Ace Aim Lab Edition (дротом, своїм приймачем і через
  ROG Omni), ROG Gladius II / II Core, ROG Strix Impact III, TUF Gaming M3 / M5. DPI активного ступеня (колір
  ступеня лишається), частота 125–1000 Гц, з прискорювачем Omni — до 8000 Гц, батарея. Кожна зміна зберігається в
  пам'яті миші й перевіряється читанням; знімок у журналі — усі ступені DPI й частота. На справжній миші в
  OpenMouse перевірено лише Gladius II; Armoury Crate краще закрити.
- **OpenMouse для мишей інших брендів.** Миша, яку OptimaX сама не налаштовує (Pulsar, Lamzu, MCHOSE,
  Endgame Gear, Finalmouse, VXE R1…), отримала на своїй сторінці кнопку «Налаштувати в OpenMouse» — відкритий
  браузерний центр керування (DPI, частота, кнопки, профілі) через WebHID. Відкривається в типовому браузері, якщо
  він на Chromium, інакше в Edge, і без прав адміністратора; зміни, зроблені там, не потрапляють у журнал відкату
  OptimaX (про це сказано).
- **Ядро для переривань USB-контролера миші.** У MSI Mode з'явилися USB-контролери — лише вибір ядра (режим MSI їм,
  як і раніше, не перемикається), з позначкою «Миша» на контролері, до якого вона підключена (ланцюжок батьківських
  пристроїв від миші до PCI). «Підібрати за DPC/ISR» для відеокарти не рахує її власних DPC, а для USB-контролера
  рахує все: usbxhci спільний для всіх контролерів, тож навантаження саме цього від інших не відрізнити (так і
  написано у вікні). Ядро, уже зайняте іншим пристроєм, — у кінці списку з позначкою, тож відеокарта й миша
  опиняються на різних тихих ядрах. Частка часу ядра — середня на логічний процесор (два потоки SMT).
- **Час завантаження Windows** (Hardware Center → «Діагностика й звіти» → «Завантаження»). З журналу, який веде сама
  Windows (Diagnostics-Performance): стовпчики «до робочого столу + після до спокою» за останні 15 завантажень,
  пунктир — перша зміна OptimaX, медіани до й після неї (щонайменше по 3 завантаження з кожного боку; час —
  початок завантаження, BootStartTime; перезавантаження після оновлень Windows не порівнюються), і що
  сповільнює завантаження за 30 днів — програми, драйвери, служби, пристрої (події 101–109). Лише читання.
- **Вимір DPC/ISR на Rust** (`optimax-native --hw-test=latency_etw`): ті самі обчислення, що в Python
  (ExecStats, DriverMap), зокрема точна зайнятість ядер, але ~0.4 мкс на подію замість ~5 мкс — менше впливу на
  систему й менше втрачених подій під час піків. Тест порівнює результат Rust із Python на тих самих подіях
  (`--etw-replay`); Rust-версія впала — далі Python, як і раніше. У «Тесті затримки» видно, чим міряли.

### Виправлено

- **Температура відеокарт AMD.** Radeon (зокрема RX 9070 XT) на головній показували «Датчик недоступний»: OptimaX
  читав температуру лише NVIDIA (NVML). Тепер AMD — через ADLX драйвера Adrenalin, лише читання: головна (наживо,
  раз на 3 с у фоні), «Датчики» (температура, найгарячіша точка, споживання), «Чому лагає?» і стрес-тести. Карта —
  дискретна, з найбільшою відеопам'яттю, а не вбудована в процесор. Сеанс ADLX спільний із налаштуванням
  відеокарти й завершується лише разом з останнім, хто ним користується; найгарячішу точку не порівнюємо з
  порогом перегріву самої карти.
- **Значок у треї зникав після автозапуску.** OptimaX стартує з Windows прихованим (--tray) ще до того, як панель
  задач готова приймати значки, і значок не додавався, а повідомлення Провідника «панель задач створено» до процесу
  адміністратора не доходить. OptimaX працював, але відкрити його було нема з чого. Тепер після автозапуску значок
  додається ще тричі (5 с, 20 с, 1 хв), а коли панель задач з'являється чи Провідник перезапускається — знову.
- **Відкат служби знову її запускає.** Твік зупиняв службу й міняв тип запуску, а відкат повертав лише тип — служба
  з автоматичним запуском стояла зупиненою до перезавантаження.
- **OptimaX-Rescue.cmd: невдале видалення значення — збій.** Раніше будь-яке `reg delete` вважалося «уже видалено»,
  навіть коли доступ заборонено: запис ішов у done.txt і зникав із журналу, а значення лишалося. Тепер — лише якщо
  `reg query` підтверджує, що значення немає.
- Легенда графіка завантажень змінює кольори разом із темою.

### Виправлено за аудитом перед випуском

- **Відкат миші ATK — лише для тієї самої миші.** Знімок знав тільки USB-ідентифікатор приймача: якщо до нього вже
  під'єднано іншу модель з іншим сенсором, «Повернути як було» записав би їй байти першої миші за адресами, яких її
  пам'ять не використовує. Тепер у знімку — CID/MID і сенсор; інша миша — відмова без жодного запису, запис лишається
  в журналі до повернення тієї миші.
- **Зміна миші — лише зі знімком, який відкат зможе повернути.** Миша з нестандартним кодом частоти (ATK), частотою
  поза стандартними (Razer) чи ступенем поза межами (ASUS) змінювалася й показувала «готово», а відкат потім
  відкидав такий знімок — миша лишалася зміненою. Тепер такий знімок — «не вдалося», нічого не змінено.
- **Дротові миші ASUS (Gladius II, TUF M3 / M5, Strix Impact III, Harpe) не відповідали б ніколи.** Буфер читання був
  64 байти, а Windows для їхньої колекції вимагає 65 (звіт + ідентифікатор). Тепер — за розміром звіту колекції.
  Від'єднана миша більше не крутить процесор на 100 % до тайм-ауту.
- **Скан мишей і зміна — по черзі.** «Оновити» під час зміни ловив відповідь Razer на свою пробу, і зміна, що
  відбулася, показувалася як невдала. Друга швидка зміна DPI (800 → 1600 → знову 800 до оновлення картки) більше не
  губиться. Відкат Logitech перевіряється читанням, як і в інших. Помилка відкату не каже «поверну, коли
  під'єднаєте» — автоматично нічого не повертається.
- **«Високий пріоритет усім іграм» разом із «Мої ігри → Високий пріоритет»** (той самий ключ реєстру) губили запис:
  синхронізація видаляла значення «Моїх ігор», а їхній відкат потім лишав високий пріоритет назавжди, поза журналом.
  Тепер значення переходить під «Мої ігри» й назад. Відкочене користувачем (резервні копії, «зміни між тестами FPS»,
  OptimaX-Rescue.cmd) синхронізація більше не повертає через 5 хв; вимкнення посеред першої синхронізації прибирає
  все. Рушії й не-ігри (java / javaw, node, Steam, Wallpaper Engine, SteamVR, Blender…) пріоритет не отримують —
  інакше Java-гра підняла б його кожному Java-процесу в системі. Теки Steam з абсолютним шляхом чи «..» — не ігри.
  Невдалий відкат записів — «частково», а не «готово».
- **FPS-оверлей.** Запис сесії зупиняється й зберігається, щойно гру закрили (і перед перемиканням на іншу гру — раніше
  перша сесія губилася); FPS не «застигає» на останньому значенні, коли гра чи PresentMon зупинились; PresentMon, що
  завершився посеред гри, запускається знову (до 3 разів), а його помилка видна одразу. ETW-сесія PresentMon
  закривається після гри, а не висить до перезавантаження. Повідомлення не обрізаються посеред слова, а в нижніх кутах
  оверлей росте вгору, не виїжджаючи за край екрана. Чужі програми (Spotify, WebView, шпалери) більше не підставляють
  свої кадри — лише процеси з теки гри.
- **Журнал ядра ETW.** На класичний «NT Kernel Logger» вимір DPC/ISR (Rust і Python) переходить лише на старих Windows
  без системних сесій, а не щоразу, коли зайняті всі місця для сесій; зупиняється він за дескриптором (чужу сесію з
  тим самим ім'ям не зачепить) і навіть після аварійного завершення optimax-native.
- **Межа довіри.** Тест пам'яті Windows (mdsched.exe), WPR, ADLX (amdadlx64.dll) і папки дампів беруться лише зі
  справжньої System32 / Windows, а не з %SystemRoot% чи короткого імені DLL — їх могла підмінити програма
  користувача, а OptimaX працює від імені адміністратора.
- **Температура AMD у стрес-тестах** справді є (раніше лише NVIDIA, і аварійна зупинка на 92 °C на Radeon не
  спрацювала б); на ПК з NVIDIA і вбудованою AMD температура вбудованої більше не видається за температуру відеокарти.
- Балансувальник не перетирає пріоритет, який користувач змінив сам, і не пише «повернуто», коли не вдалося.
  «Авто» для переривань прибирає й чужу політику пристрою; перезавантаження просить лише тоді, коли щось змінилося.
- Сторінка «Миша» не обрізається праворуч на найменшому вікні (довгі назви мишей і вкладки скорочуються «…»);
  шкала DPI — до стелі сенсора миші (Razer / ATK / ASUS — до 26–45 тис.), а не 8000; англійські групи Hardware Center
  без «Tests _tuning»; підпис медіани часу завантаження — кількість саме тих завантажень, з яких її пораховано.

### Змінено

- **Ліцензія — GNU AGPL-3.0-or-later** (рішення автора, щоб перенести протоколи мишей з OpenMouse). Версії до 7.2.1
  включно лишаються під MIT. LICENSE — дослівний текст FSF; ліцензії сторонніх компонентів — у
  THIRD_PARTY_NOTICES.txt (у збірці й інсталяторі поруч із програмою); у «Налаштуваннях» — рядок про ліцензію й
  кнопка «Сирці й ліцензії».
- «Що нового» для 7.4.0 показує й новини 7.3.0 — вона окремо не випускалася.
- Швидший запуск: логотип декодується й масштабується раз, а сервер для другої копії (QtNetwork) відкривається
  після першого кадру; друга копія, запущена в цю мить, чекає до 4 с, а не відкриває ще одне вікно.

<details>
<summary>English</summary>

**Added:** the background balancer can run outside game mode too (only when the CPU is ≥ 60 % busy; never touches
the active window; EcoQoS on Windows 11; PID-reuse check; priorities restored after an OptimaX crash). USB
controllers in MSI Mode get a core picker with a Mouse tag; Pick by DPC/ISR ignores the device's own DPCs and puts
cores used by another device last, so the GPU and the mouse end up on different quiet cores. Windows boot time
(Hardware Center → Diagnostics & reports → Boot): the last 15 boots split into to-desktop and post-boot, the first
OptimaX change marked, before/after medians, and what slowed the boot in the last 30 days. DPC/ISR measurement in
Rust (~0.4 µs vs ~5 µs per event), checked against Python on the same events; falls back to Python on failure.

**Mice:** ATK / VXE mice (VID 0x373B) — polling rate and active-stage DPI read and written natively, protocol
ported from OpenMouse (AGPL-3.0); per-sensor DPI encoding checked against OpenMouse's own vectors; raw-byte snapshot
in the journal before the first change, every write and the restore verified by reading back; DPI is left alone
when the sensor is unknown. Not yet tested on real ATK hardware. Razer mice (111 models from OpenMouse's table, per-model
transaction id): current DPI and polling rate (legacy or HyperPolling up to 8000 Hz), snapshot before the first
change, every write and the restore read back. ASUS ROG / TUF mice (Harpe Ace Aim Lab, also via the ROG Omni
receiver; Gladius II; Strix Impact III; TUF M3 / M5): active-stage DPI and polling rate, saved to the mouse and
read back. Other brands get a button that opens OpenMouse.
High priority for all games via IFEO PerfOptions, through the journal.

**Mouse page:** Mouse is now its own menu item under Hardware Center — device list on the left, the selected
mouse on the right with a header (state, protocol, rate, DPI, battery) and Performance / Check / Windows pointer /
Game sensitivity tabs; polling rate as clickable bars.

**Fixed:** AMD Radeon temperature (e.g. RX 9070 XT) on the dashboard, sensors, lag check and stress tests — read
through ADLX (read-only), on the discrete card, in one shared ADLX session. The tray icon no longer goes missing after autostart or an
Explorer restart. Undoing a service tweak starts the service again. OptimaX-Rescue.cmd treats a failed `reg delete`
as a failure unless `reg query` confirms the value is gone. The boot chart legend follows the theme.

**Fixed after the pre-release audit:** ATK mouse rollback refuses a different mouse on the same receiver (the
snapshot now stores CID/MID and sensor) instead of writing the first mouse's bytes into it; a mouse change whose
snapshot rollback couldn't restore is refused instead of reported done; wired ASUS mice now answer (the read buffer
follows the collection's report size, 65 bytes); mouse scans and changes no longer interleave, a quick second DPI
change isn't dropped, Logitech restore is verified by reading back. High priority for all games and My Games → High
priority (same IFEO key) hand the value over instead of leaving it outside the journal; user rollbacks are no longer
re-applied by the 5-minute sync; runtimes and non-games (java, node, Steam, Wallpaper Engine…) are excluded. FPS
overlay: the recording is saved when the game closes, FPS doesn't freeze when the game or PresentMon stops, a dead
PresentMon is restarted, its ETW session is closed, texts are elided and bottom corners grow upwards. The kernel ETW
logger is only used on Windows without system sessions and is stopped by handle, even after a native crash. System
tools and DLLs (mdsched, WPR, ADLX, dump folders) come only from the real System32 / Windows folder. AMD temperature
in stress tests. Smaller UI fixes (Mouse page at the smallest window, DPI scale to the sensor's ceiling, HWC group
names, boot median count).

**Changed:** the licence is now GNU AGPL-3.0-or-later (7.2.1 and earlier stay MIT; verbatim FSF text, third-party
notices shipped with the app, a licence line and Source button in Settings); faster start — the logo is decoded once and the second-instance server opens after the first frame.

</details>

## [7.3.0] — 2026-12-02

Миші й клавіатури в Hardware Center (DPI і частота для Logitech, тест клавіатури з розкладкою), перші фонові
процеси на Rust, виправлений FPS-оверлей, «що реально дало» в профілях ігор, подання в winget і виправлення за
аудитом 7.2.x (версія 7.2.2 окремо не випускалася). Журнал змін і відкат — як і раніше.

### Додано

- **«Миша» → «Підключені миші».** Картка кожної миші: назва з самого пристрою (HID), виробник за кодом USB, ознака
  «під'єднано», DPI і частота опитування. Миші Logitech відповідають протоколом HID++ 2.0 через свою службову
  колекцію — OptimaX надсилає лише запити «прочитати» (IRoot.getFeature, DeviceName, AdjustableDPI.getSensorDpi,
  ReportRate.getReportRate), тож сканування в миші нічого не змінює; підтримано й мишу за приймачем (індекси 1–6). Для інших
  мишей DPI без програми виробника невідомий — «—», а частота береться з тесту Raw Input, якщо миша одна. Іконка —
  власний малюнок, а не фото виробника.
  Клік по картці — сторінка миші: поле «рухайте мишею тут», де кожна точка — один звіт миші з Raw Input (на
  1000 Гц слід густий, на 125 Гц — рідкий), шкала DPI з поточним значенням, велика цифра частоти й «Перевірка
  миші» (тест частоти). Клавіатури з «мишачою» колекцією для
  макросів мишами не вважаються: Logitech каже тип сама (HID++ getDeviceType), інакше вирішує перший інтерфейс і
  назва.
- **Зміна DPI й частоти миші Logitech (HID++).** Повзунок DPI (значення — лише ті, що миша сама назвала в
  getSensorDpiList) і кнопки частоти (з getReportRateList). Кожна зміна — запис журналу: перша знімає режим
  профілю, DPI й частоту ДО OptimaX (повторні знімок не перезаписують). Миша з профілем у своїй пам'яті
  переводиться в режим «від програми» — сам профіль не переписується, тож «Повернути як було» просто вмикає його
  назад. Після запису значення читається з миші: не збіглося — «частково», а не «готово». Миша не під'єднана —
  запис лишається в журналі. OptimaX-Rescue.cmd мишу не чіпає (без Python протоколом не поговорити) і лишає запис
  для OptimaX. Точне налаштування: повзунок прилипає до 400 / 800 / 1200 / 1600 / 3200 / 6400, із Shift і
  стрілками — по одному кроку миші; поле для точного числа (Enter) і кнопки −/+ (кілька натискань поспіль — одна
  зміна).
- **«Миша й клавіатура» → «Клавіатури».** Картки підключених клавіатур: назва з пристрою, виробник, USB чи
  вбудована PS/2 (ноутбуки — через клас пристроїв Keyboard, без RDP і програмних), частота — лише якщо клавіатура
  каже сама (Logitech, HID++). Клік — перевірка клавіш. Миша з «клавіатурою» для макрокнопок лишається мишею.
  Один пристрій — одна картка: «Стандартна клавіатура PS/2» на настільному ПК (примара, яку BIOS повідомляє
  навіть без підключеної клавіатури) не показується поруч із USB-клавіатурою — лише на ноутбуці (є батарея) або
  коли інших клавіатур немає; записи з однаковою назвою й виробником (кабель і приймач, кілька інтерфейсів)
  об'єднуються.
- **Тест клавіатури з розкладкою.** Намальована повна клавіатура (104 клавіші) за скан-кодами — фізичне місце
  клавіші, тож мова розкладки не важлива. Натиснута зараз світиться, перевірена — зелена рамка; «перевірено N з
  104», скільки клавіш затиснуто разом і максимум (чи не губить клавіатура одночасні натискання), дребезг — повторне
  спрацювання швидше за 30 мс, скан-код останньої клавіші. Esc, Tab, Space і Enter — клавіші тесту, а не кнопки
  вікна; PrtSc зараховується й за відпусканням.
- **Прив'язка переривань відеокарти до ядра.** «Перевірка збірки» → MSI Mode: у рядку відеокарти — «Переривання на
  ядрі: Авто / CPU N». Драйвер обслуговує переривання й DPC на вибраному ядрі (Interrupt Affinity Policy:
  `DevicePolicy` = 4 і маска `AssignmentSetOverride` у `Device Parameters\Interrupt Management\Affinity Policy`).
  У списку — перше логічне ядро кожного фізичного (без другого потоку SMT), P / E на гібридних Intel; рекомендовано
  друге продуктивне ядро, бо ядро 0 і так зайняте Windows. **«Підібрати за DPC/ISR»** (30 с / 2 хв / 5 хв) слухає
  журнал подій ядра (ETW, як LatencyMon; власна сесія «OptimaX IRQ» з буферами до 64 МБ, тож «Тест затримки» не
  зупиняється) і для кожного фізичного ядра (обидва потоки SMT) рахує:
  - точну частку часу в DPC/ISR — об'єднання проміжків, тож переривання посеред DPC не рахується двічі; власні DPC
    відеокарти окремо, бо вони переїдуть разом із нею;
  - похибку — 2 σ середнього за посекундними замірами;
  - тривалість 99 % і 99.9 % викликів (гістограма з кроком 10 %) і найдовший виклик.

  Найкраще ядро — з найменшою часткою, якщо різниця з наступним більша за похибку; якщо кілька рівні — те, де 99.9 %
  викликів коротші, і так і пише. Процес виміру на гібридних Intel працює на останньому E-ядрі, щоб не заважати
  виміру P-ядер. Загублено понад 0.5 % подій ETW — прив'язку не пропонує, радить повторити. Через журнал: «Авто» відкочує до початкового стану, а
  прив'язку від іншої програми теж прибирає з можливістю повернути. Не в профілях — ефект залежить від системи,
  порада виміряти «Тестом затримки» до й після. Мережевих карт не стосується (у них RSS — одне ядро шкодить);
  > 64 логічних процесорів — не пропонується. Потрібне перезавантаження.
- **optimax-native.exe (Rust, папка `native/`)** — швидкі фонові процеси з тим самим інтерфейсом, що й Python-версії
  (`--hw-test=<тест> --out=<json>`), тож програма лише вибирає, який exe запустити. Без сторонніх залежностей: лише
  стандартна бібліотека Rust і функції Windows, оголошені вручну. Інсталятор збирає його через cargo (немає cargo чи
  збірка не вдалася — інсталятор без нього).
- **«Затримка системи» → зупинки програми на Rust.** Порт `latencytest.stall_child` 1:1: ті самі пороги, кошики
  гістограми, формат стану й зупинка файлом `.stop`. Один оберт циклу виміру — десятки наносекунд замість сотень
  (на тестовій машині 33 нс проти 219 нс), без пауз інтерпретатора й збирача сміття, які в Python могли видаватися
  за зупинки системи. У результаті — рядок «Вимір: Rust / Python».
- **«Що реально дало» — звичайні ігри.** У профілі гри — FPS фонових записів бібліотеки (звичайна гра, не тест) у
  сесіях із профілем проти сесій без нього: медіана FPS і 1% low з кожного боку й кількість сесій. Сцени й карти в
  сесіях різні, тож різниця вважається ефектом, лише якщо вона більша за 5 % і вдвічі більша за розкид самих сесій
  (медіанне відхилення); інакше — «різниці не видно». Менше трьох сесій з якогось боку — нічого не показується. Така
  різниця (покращення чи погіршення) потрапляє й на картку результату для соцмереж.
- **winget:** release.yml після стабільного релізу подає маніфести з цього релізу в microsoft/winget-pkgs
  (`winget install X44TO.OptimaX`) офіційним wingetcreate — якщо в репозиторії є секрет `WINGET_TOKEN`. Без нього
  крок пропускається; реліз від нього не залежить.

### Змінено

- **Hardware Center: замість 21 пункту вгорі — 6 груп** (Огляд, Компоненти, Тести й тюнінг, Периферія, Ігри,
  Діагностика й звіти); розділи вибраної групи — другим рядком, група пам'ятає, де ви зупинились. Усі розділи й
  посилання на них лишилися.

### Виправлено

- **FPS-оверлей показував «— FPS», хоча датчики працювали.** PresentMon слухав лише процес активного вікна
  (`--process_id`), а в багатьох ігор вікно належить одному процесу, а кадри малює інший (лаунчер, окремий процес
  рендеру). Тепер оверлей пише кадри всіх процесів і показує ті, що малює гра: процес вікна → процес із тим самим
  exe → найактивніший процес, крім системних (DWM) і програм зі списку «ніколи» (браузери, Discord…); чужий процес
  підписано «кадри: …». Помилку PresentMon (немає прав адміністратора, сесія не стартувала) видно прямо в оверлеї
  замість мовчазного «—».
- **Тексти, що перекривали один одного:** однакові ключі в різних мовних файлах тихо підміняли текст. Картка
  результату для соцмереж мала заголовок «Кеш шейдерів» замість «Мій ПК після OptimaX», системний звіт називався
  «Звіт про залізо», а в ньому замість «немає» стояло «Звітів ще немає.». Ключі розведено, тест стежить, щоб не
  повторилося.
- **Профіль гри — схема живлення після режиму гри:** якщо схему тримав режим гри (ввімкнений вручну чи профілем), а
  його вимкнули посеред гри, схема з профілю так і не вмикалася до перезапуску гри. Тепер — одразу, щойно режим гри
  її віддасть.
- **Профіль гри — режим гри посеред гри:** «Режим гри» в профілі, ввімкнений під час гри, діяв лише з наступного
  запуску. Тепер вмикається одразу (вимкнений вручну — як і раніше, сам не вмикається знову).

- **Портативні консолі:** Legion Go S (тип машини 83L3, 83N6) і Legion Go 2 (83N0, 83N1) не розпізнавалися — Lenovo
  пише в модель лише тип машини, а відомим був тільки перший Legion Go (83E1). Тепер — усі п'ять, і з повним номером
  моделі (`83L3001VUS`) теж; інший код Lenovo чи той самий код в іншого виробника консоллю не вважається.
- **Профіль гри:** пріоритет, змінений у профілі під час гри, діяв лише після перезапуску гри, а поставлений раніше не
  повертався. Тепер OptimaX одразу повертає свій пріоритет і застосовує новий (або лишає початковий для «Не змінювати»).
- **Пошкоджені налаштування:** значення не того типу в settings.json (наприклад, `"play": [1]` чи
  `"overlay": {"hotkey": [1]}`) валили OptimaX ще до появи вікна. Тепер такі значення (і відомі поля всередині них, і
  записи замірів FPS, історії FPS, бенчмарків, списку ігор) замінюються типовими під час завантаження; правильні
  значення поруч зберігаються. Пороги сповіщень «Датчиків» — так само.

### Безпека й надійність (незалежний аудит перед випуском)

П'ять незалежних перевірок коду (журнал і зміни системи, межа довіри, Rust, точність вимірів, інтерфейс). Те, що
стосувалося вже випущених версій, виправлено тут:
- **cmd.exe — з /d.** Рядкові команди (`powercfg`, `sc`, `net`…) ішли через `cmd.exe /c` без `/d`, а cmd.exe
  спершу виконує `HKCU\Software\Microsoft\Command Processor\AutoRun` — те, що туди записала будь-яка програма
  користувача, запускалося б з правами адміністратора OptimaX (і без запиту UAC під час входу). Тепер
  `"cmd.exe" /d /s /c "…"` — сама команда та сама.
- **PATH і PATHEXT — лише системні.** PATH і PATHEXT користувача (HKCU\Environment) пише будь-яка його програма:
  `.BAT` у PATHEXT і `powercfg.bat` у теці з його PATH — і замість powercfg.exe запустився б цей файл. Процес OptimaX
  бере PATH лише з HKLM і PATHEXT `.COM;.EXE;.BAT;.CMD`; OptimaX-Rescue.cmd так само задає їх на початку.
- **Посилання, папки й документи — обробником користувача.** os.startfile / webbrowser / QDesktopServices з процесу
  адміністратора брали обробник і з HKCU\Software\Classes (так обходять UAC через ms-settings:). Тепер усе —
  через explorer.exe, без прав адміністратора; mdsched і MSI Afterburner — самим exe.
- **Шляхи з settings.json не запускаються.** Тека гри в «Бібліотеці» — лише справжня папка; історія звітів і сесії
  оверлея — лише документи (.html, .pdf, .json, .csv, .txt), не exe й не посилання; кнопки знахідок «Чому лагає?» —
  лише `ms-settings:` і `https://`.
- **Файли збою й позначка роботи** — у захищеній %ProgramData%\OptimaX\state, а не в %APPDATA%: там будь-яка
  програма могла поставити посилання, і OptimaX з правами адміністратора переписав чи видалив би чужий файл.
  settings.json не зберігається, якщо папку чи файл підмінено посиланням.
- **Інструменти бенчмарків** запускаються, лише якщо exe належить системі чи адміністраторам (у папці Windows є й
  теки, куди пише будь-хто), і не через посилання.
- **Балансувальник фону не приглушує саму гру.** Виняток були лише «Мої ігри», тож гра, запущена з «Бібліотеки» чи
  знайдена в Steam / Epic, на весь сеанс отримувала нижчий пріоритет. Тепер — усі відомі exe ігор. І приглушений
  процес не «забувається» через один збій знімка процесів.
- **Гра запускається швидше з OptimaX.** Режим гри, що вмикався сам разом із запуском гри, саме тоді зупиняв 9
  служб, закривав фонові програми й очищав standby-список, — забираючи диск і процесор у гри, що вантажилась (CS2
  запускалась помітно довше). Тепер ці дії — через 60 с, коли гра вже завантажилась (увімкнений вручну режим — як
  раніше, одразу). А standby (кеш файлів, зокрема самої гри) очищається лише тоді, коли вільної пам'яті менше
  1 ГБ: Windows і так віддає його миттєво, а очищення без потреби змушувало гру перечитувати файли з диска.
  **Фоновий чистильник пам'яті** (якщо ввімкнений) очищав standby кожні 4 с, поки вільної пам'яті мало, — а під час
  завантаження гри її мало завжди, тож кеш щойно прочитаних файлів гри зникав знову й знову. Тепер — не частіше ніж
  раз на 5 хвилин і не в перші 2 хвилини після запуску гри. **Балансувальник** не чіпає активне вікно (і процеси тієї
  самої програми) — навіть гру, якої немає в жодному списку, — і процеси з пріоритетом HIGH / REALTIME.
- **Режим гри записує, що повертати, до зміни** (схема живлення, служби, сповіщення, пріоритет): аварійне
  завершення посеред запуску більше не лишає «Максимальну продуктивність» назавжди.
- **DPI і частота миші:** якщо поточне значення не прочиталося (загублена відповідь бездротової миші — тепер ще одна
  спроба), зміна не виконується і не пишеться «готово» — раніше «повернути» казало «повернуто», а DPI лишався новим.
- **Одна копія OptimaX.** Якщо перша копія не відповідає (ще будує вікно), друга чекає до 4 с, а потім показує
  повідомлення й закривається — раніше відкривалася друга копія, і дві переписували журнал відкату одна одної.
- **MSI Mode:** відкат старого значення й нове — одна зміна (між ними не вклиниться інша).
- **Тест затримки:** підсумок не губиться, якщо OptimaX саме читає файл стану (на Windows заміна тоді не вдається —
  тепер ще раз до ~2 с), і Rust-версію через це не вимикає.
- Сторінка миші: після двох швидких змін показ не лишається застарілим; поле сліду не лишає Raw Input після
  перебудови сторінки; тест клавіатури не валить картку; підбір ядра за DPC/ISR не губить рядок, якщо список
  перебудовано посеред виміру.

### Безпека й запасний шлях (Rust)

- Rust-exe запускається лише з Program Files поруч з OptimaX.exe (OptimaX працює як адміністратор, а exe з папки, куди
  може писати будь-яка програма, запускати не можна) і лише після самоперевірки `--self-test`. Портативна версія —
  завжди Python.
- Якщо Rust-версія тесту впала, до кінця запуску OptimaX цей тест іде на Python. `OPTIMAX_NATIVE=0` вимикає Rust.
- Самоперевірка встановленої програми (`--selftest`) і CI перевіряють, що `optimax-native.exe` встановлено й він
  проходить перевірку; тести звіряють пороги й формат стану з Python-версією.

<details>
<summary>English</summary>

Mice and keyboards in Hardware Center (DPI and rate for Logitech, a keyboard test with a layout), OptimaX's first
background processes in Rust, a fixed FPS overlay, "what it really did" in game profiles, winget submission and
fixes from the 7.2.x audit (7.2.2 was not released separately). The journal and rollback are unchanged.

**Added — Mouse → Connected mice:** a card per mouse with the name the device reports (HID), the maker by USB
vendor ID, a connected marker, DPI and polling rate. Logitech mice answer HID++ 2.0 on their vendor collection —
OptimaX sends read requests only (IRoot.getFeature, DeviceName, AdjustableDPI.getSensorDpi, ReportRate.getReportRate),
so nothing in the mouse changes; mice behind a receiver (indexes 1–6) work too. Other mice don't expose DPI without
the maker's app — shown as "—" — and the rate comes from the Raw Input test when there's a single mouse. The icon is
our own drawing, not a maker photo.

**Added — Logitech mouse DPI and rate (HID++):** a DPI slider (only values the mouse lists in
getSensorDpiList) and rate buttons (from getReportRateList). Every change is a journal record: the first one
snapshots the profile mode, DPI and rate from before OptimaX (later changes keep that snapshot). A mouse on its
onboard profile is switched to host mode — the profile itself isn't rewritten, so Restore just turns it back on.
The value is read back after writing; a mismatch is "partial", not "done". If the mouse is unplugged the record stays
in the journal. OptimaX-Rescue.cmd leaves the mouse alone and keeps the record for OptimaX.

**Changed — Hardware Center: 6 groups instead of 21 items at the top** (Overview, Components, Tests & tuning,
Peripherals, Gaming, Diagnostics & reports); the selected group's sections form a second row, and each group
remembers where you were. All sections and links to them remain.

**Added — Keyboard test with a layout:** a full 104-key board drawn by scan code (the physical key, so the input
language doesn't matter). The held key lights up, tested keys get a green outline; "tested N of 104", how many keys
are held at once and the maximum (does the keyboard drop simultaneous presses), chatter — a repeat faster than
30 ms — and the last key's scan code. Esc, Tab, Space and Enter are test keys, not dialog buttons; PrtSc also counts
on release.

**Added — GPU interrupt affinity:** Build check → MSI Mode now has "Interrupts on core: Auto / CPU N" on the GPU
row (Interrupt Affinity Policy: `DevicePolicy` = 4 plus an `AssignmentSetOverride` mask). The list holds the first
logical CPU of each physical core, P / E on hybrid Intel; the second performance core is recommended because core 0
is already busy with Windows. **Pick by DPC/ISR** (30 s / 2 min / 5 min) listens to the kernel event log (ETW, like
LatencyMon; its own "OptimaX IRQ" session with up to 64 MB of buffers) and per physical core (both SMT threads)
computes the exact DPC/ISR time share (interval union, so an interrupt inside a DPC is not counted twice; the GPU's own
DPCs apart, since they move with it), its error (2 σ of per-second samples), 99 % / 99.9 % call duration and the
longest call. The winner has the lowest share if the gap exceeds the error; on a tie, the shortest 99.9 % calls — and
it says so. On hybrid Intel the probe runs on the last E-core. Over 0.5 % lost ETW events — no binding is offered.
Goes through the journal: Auto rolls back to the original state, and a binding set by
another tool is removed reversibly too. Not in profiles — the effect depends on the system, so measure with the
Latency test before and after. Not offered for network cards (RSS) or on > 64 logical CPUs. Restart required.

**Added — optimax-native.exe (Rust, `native/`):** fast background processes with the same interface as the Python
ones (`--hw-test=<test> --out=<json>`), so the app only picks which exe to start. No third-party crates — the Rust
standard library and hand-declared Windows functions only. The installer builds it with cargo (no cargo or a failed
build — the installer ships without it).

**Added — System latency stalls in Rust:** a 1:1 port of `latencytest.stall_child` — same thresholds, histogram
buckets, state format and `.stop` file. One probe loop iteration takes tens of nanoseconds instead of hundreds (33 ns
vs 219 ns on the test machine), with no interpreter or garbage-collector pauses that Python could mistake for system
stalls. The result shows "Measured by: Rust / Python".

**Fixed — FPS overlay showed "— FPS" while sensors worked:** PresentMon only listened to the foreground window's
process (`--process_id`), but many games own the window in one process and render in another (launcher, separate
render process). The overlay now records all processes and shows the game's frames: window process → same exe →
the busiest non-system process (never DWM, browsers, Discord…); a different process is labelled "frames: …".
PresentMon errors (no admin rights, session failed to start) are shown in the overlay instead of a silent "—".

**Security and reliability (independent pre-release audit):** string commands now run as `"cmd.exe" /d /s /c "…"`
(cmd.exe without /d runs the user-writable HKCU AutoRun as admin); the OptimaX process and OptimaX-Rescue.cmd use the
system PATH and PATHEXT only; URLs, folders and documents open through explorer.exe (no HKCU handlers as admin);
paths from settings.json are never launched (folders, documents and `ms-settings:` / `https://` only); crash files and
the running flag live in protected %ProgramData%\OptimaX\state and settings are not saved through links; bench tools
must be owned by the system or admins; the background balancer no longer lowers games launched from the Library or
found in Steam / Epic; games load faster with OptimaX — when game mode switches on by itself as a game starts,
stopping services, closing background apps and the standby purge wait 60 s until the game has loaded, and the
standby list is purged only when under 1 GB is free; the background memory cleaner purges at most every 5 min and
never in the first 2 min of a game; the balancer never touches the foreground app or HIGH / REALTIME processes; game mode records what to restore before each change; a mouse DPI / rate change is refused if
the current value could not be read; a second OptimaX never starts (it waits up to 4 s, then says so); MSI change and
rollback are one serial change; latency test results are not lost when the state file is being read; several mouse
page and IRQ picker UI fixes.

**Safety and fallback:** the Rust exe runs only from Program Files next to OptimaX.exe (OptimaX runs as admin and
never starts an exe from a user-writable folder) and only after its `--self-test` passes. The portable version always
uses Python. If the Rust test fails, that test runs on Python for the rest of the session; `OPTIMAX_NATIVE=0` turns
Rust off. The installed self-test and CI check that `optimax-native.exe` is installed and passes; tests compare
thresholds and the state format with the Python version.

**Added — What it really did, regular play:** the game profile compares library background FPS captures (regular
play, not a test) from sessions with the profile vs without it: median FPS and 1% low on each side plus the session
count. Scenes and maps differ between sessions, so a difference counts as an effect only if it exceeds 5 % and twice
the sessions' own spread (median deviation); otherwise "no visible difference". Fewer than three sessions on either
side — nothing is shown. Such a difference (better or worse) also goes on the social result card.

**Added — winget:** after a stable release, release.yml submits that release's manifests to microsoft/winget-pkgs
(`winget install X44TO.OptimaX`) with the official wingetcreate — if the repository has a `WINGET_TOKEN` secret.
Without it the step is skipped; the release doesn't depend on it.

**Fixed — Texts overriding each other:** identical keys in different language files silently replaced the text.
The social result card was titled "Shader cache" instead of "My PC after OptimaX", and the system report was called
"Hardware report". The keys are now separate, and a test keeps it that way.

**Fixed — Game profile power plan after game mode:** if game mode (turned on manually or by the profile) held the
power plan and was turned off mid-game, the profile's plan never applied until the game restarted. Now it applies as
soon as game mode releases it.

**Fixed — Game mode mid-game:** turning on Game mode in a profile while the game was running only took effect on the
next launch. Now it starts right away (if you turned it off by hand, it still doesn't turn itself back on).

**Fixed — Handhelds:** Legion Go S (machine types 83L3, 83N6) and Legion Go 2 (83N0, 83N1) weren't detected, because
Lenovo reports only the machine type as the model and only the first Legion Go (83E1) was known. All five are now
recognized, including the full model number (`83L3001VUS`); other Lenovo codes, or the same code from another vendor,
are not.

**Fixed — Game profile:** a priority changed while the game was running only took effect after the game restarted,
and the one set earlier wasn't reverted. OptimaX now reverts its priority and applies the new one right away.

**Fixed — Damaged settings:** a value of the wrong type in settings.json (e.g. `"play": [1]` or
`"overlay": {"hotkey": [1]}`) crashed OptimaX before the window appeared. Such values — including known fields inside
them and malformed FPS test, FPS history, benchmark and game list entries — now fall back to defaults on load, while
valid values next to them are kept. Sensor alert thresholds too.

</details>

## [7.2.1] — 2026-11-27

Підтримка портативних консолей на Windows і виправлення простого вигляду — обидва за відгуками користувачів.

### Додано

- **Портативна консоль** — новий тип пристрою в майстрі й на дашборді. ROG Ally / Ally X / ROG Xbox Ally, Legion Go,
  MSI Claw, Steam Deck з Windows, AYANEO, OneXPlayer, AOKZOE, ZOTAC ZONE розпізнаються за виробником і моделлю
  (лише точні назви й лише з батареєю); будь-який інший — вибором «Портативна консоль» у майстрі. Основа — профіль
  ноутбука (батарея, нагрів), але: майстер одразу пропонує «Переважно ігри»; у плані немає змін, що підвищують
  споживання процесора (`laptop_ac_max`, Turbo, мінімальний стан процесора тощо) — процесор і відеокарта APU ділять
  один ліміт потужності, і такі зміни забирають вати у відеокарти; немає змін, що ламають звичне на консолі
  (`fso_global` — оверлеї Armoury Crate / Steam і VRR працюють у вікні без рамки, `bg_apps_off` — фонові
  завантаження Xbox-застосунку, `disable_mouse_accel` — джойстик у режимі миші, `disable_xbox_gamebar`); додано
  `windowed_opt` (оптимізації для ігор у вікні, Windows 11). «Слабким ПК» консоль не вважається, навіть якщо частину
  пам'яті забрала відеокарта. На сторінці платформи — пояснення: TDP і пам'ять під відеокарту задаються в Armoury
  Crate SE / Legion Space, OptimaX їх не змінює.

### Виправлено

- **Простий вигляд:** після переходу в нього кнопка в шапці дашборда й далі казала «Простий вигляд» і нічого не
  робила, а «Усі можливості» була малопомітним текстом у кутку картки — здавалося, що повернутися не можна. Тепер
  кнопка в шапці перемикає в обидва боки («Усі можливості» в простому вигляді), а кнопка на картці — звичайна
  обведена.

<details>
<summary>English</summary>

**Added — Handheld console** as a device type in the wizard and on the dashboard. ROG Ally / Ally X / ROG Xbox Ally,
Legion Go, MSI Claw, Steam Deck on Windows, AYANEO, OneXPlayer, AOKZOE and ZOTAC ZONE are detected by vendor and
model (exact names only, battery required); anything else can be picked in the wizard. It builds on the laptop
profile, but the wizard defaults to “Mostly games”; the plan leaves out changes that raise CPU power
(`laptop_ac_max`, Turbo, minimum processor state…) because the APU's CPU and GPU share one power limit; it skips
changes that break handheld habits (`fso_global` — Armoury Crate / Steam overlays and VRR work in borderless
windows, `bg_apps_off` — Xbox app background downloads, `disable_mouse_accel` — stick-as-mouse, and
`disable_xbox_gamebar`) and adds `windowed_opt` (Windows 11). A handheld is never treated as a low-end PC because the
GPU reserved part of the RAM. The platform page explains that TDP and graphics memory are set in Armoury Crate SE /
Legion Space and OptimaX doesn't touch them.

**Fixed — Simple view:** the dashboard header button kept saying “Simple view” and did nothing once you were in it,
and “All features” was faint text in the card corner, so there seemed to be no way back. The header button now
toggles both ways and the card button is a regular outlined button.
</details>

## [7.2.0] — 2026-11-26

Аналоги GPU-Z і AIDA64 у Hardware Center, профілі для кожної гри, модуль миші, «Відновити winget» і канал
оновлень «Стабільний / Бета».

### Додано

- **«Відеокарта» — паспорт як у GPU-Z.** Для кожної відеокарти (і для пари «HD 4000 на моніторі + P106-100 без виходів»): назва, виробник плати, ID пристрою й ревізія, адреса PCI, версія й дата драйвера, BIOS відеокарти; лінія PCIe — поточне й максимальне покоління та ширина (SetupAPI), Resizable BAR; пам'ять — обсяг, тип і ширина шини там, де є надійне джерело (NVML, реєстр), інакше «—»; частоти, температура, навантаження, споживання й вентилятор з NVML. Карти зіставляються з NVML за номером шини PCI — дві однакові P106 не плутаються. Підказки: менше ліній, ніж підтримує карта (райзер x1), — попередження; нижче покоління в простої — лише інформація (карта економить енергію), під навантаженням ≥ 50 % — попередження. DirectX 12 / Vulkan — лише з перевірки `gpuinfo`, OpenGL — з останнього GPU-тесту. Кількості шейдерів / ROP / TMU немає — надійного джерела нема. «Копіювати звіт». Лише читання.
- **«Датчики» — як AIDA64 / HWiNFO.** Нова вкладка Hardware Center: процесор, кожна відеокарта, пам'ять, кожен диск і термозона плати; поточне, мінімум, максимум і середнє з одиницями. Джерела — вже наявні: лічильники Windows, `cpusensors`, PawnIO (VID, частота ядра, температура пакета й найгарячішого ядра Intel, Tctl і споживання AMD), кешована сесія NVML, SMART дисків (NVMe — раз на 10 с, ATA — раз на 60 с). Датчик, що не відповів, — «—». «Скинути мін/макс», запис у CSV (UTF-8, лише у вибраний файл, без посилань і junction). Попередження про перегрів (за замовчуванням CPU 95, GPU 87, SSD 70, HDD 55 °C; налаштовуються): після трьох замірів поспіль, знімається на 5 °C нижче; червоний рядок, банер і сповіщення (у треї, якщо вікно сховане). Опитування раз на секунду лише тоді, коли вкладка на екрані й вікно не згорнуте; під час запису в CSV — і у згорнутому вікні.
- **Game Booster 2.0 — профіль для кожної гри.** Кнопка «Профіль» на картці гри в «Бібліотеці»: схема живлення на час гри (лишити / Висока продуктивність / Максимальна), відеокарта (лишити / потужна — P106 на майнінг-ПК / економна), пріоритет (Звичайний / Вище звичайного / Високий — ніколи «Реального часу») і режим гри. Вмикається, коли гра запустилася, і повертається, коли закрилася, — через журнал відкату; дві гри одночасно, вихід OptimaX, збій (відновлення під час наступного запуску) і OptimaX-Rescue.cmd теж повертають усе. Схема живлення — один запис на всі профільні ігри, початкова запам'ятовується один раз. Пріоритет — лише для процесів із папки гри, а повертається, лише якщо він досі наш. Значення з settings.json перевіряються за білим списком і ніколи не запускаються; стан запущених профілів зберігається в захищеній папці OptimaX, а не в settings.json. У профілі — останні заміри FPS «до / після» цієї гри; на картці — «● Профіль активний».
- **«Миша».** Нова вкладка Hardware Center: справжня частота опитування через Raw Input (середнє й медіана, стабільність, найближчий стандарт 125…8000 Гц; паузи відкидаються, замало рухів — так і каже; RDP / віртуалка — окреме повідомлення); налаштування вказівника Windows (швидкість, позначка, множник, «підвищена точність»); «Швидкість 10 + без прискорення» й «Повернути» — через журнал (наявна оптимізація `disable_mouse_accel`); перерахунок чутливості між іграми через см/360° та eDPI (CS2, CS:GO, Apex Legends, TF2, Quake Live — 0.022; Valorant — 0.07; Overwatch 2 — 0.0066).
- **«Відновити winget».** На сторінці «Програми» й після невдалого встановлення бенчмарка, ніколи не під час запуску. Спершу лише перевірка стану. Крок 1 без завантаження — повторна реєстрація вже наявного «Інсталятора програм» (`Add-AppxPackage -RegisterByFamilyName`), потім пошук winget лише в папці пакета й `winget --version` за повним шляхом. Якщо OptimaX запущено від іншого облікового запису адміністратора, ніж робочий стіл, — нічого не змінює й називає обидва облікові записи. Крок 2, лише якщо пакета немає зовсім (LTSC, Server): `OptimaX-WinGet-<версія>.zip` з релізу OptimaX — перевірка SHA-256 кожного файлу, збереження в захищеній папці, встановлення із залежностями для архітектури ПК; розпакована копія після цього видаляється. Реєстрація й встановлення записуються в журнал відкату: повернення прибирає «Інсталятор програм», а спільні VCLibs / UI.Xaml лишаються, бо ними користуються інші програми. Windows 10 до 1809 — «не підтримується».
- **Канал оновлень «Стабільний / Бета»** у «Налаштуваннях». Стабільний — лише звичайні релізи; бета — найновіший реліз з урахуванням бета-версій (`v7.2.0-beta.1` < `v7.2.0` < `v7.2.1-beta.1`). Перехід з бети на стабільний нічого не відкочує: стабільна версія пропонується, щойно вона новіша за встановлену бету. Позначка «бета» — у вікні оновлення, «Про програму» й «Що нового».

### Змінено

- **Випуск:** workflow `release.yml` отримав перемикач `prerelease` (бета-версія публікується лише з ним, стабільна — лише без нього) і job `winget_app`, що дзеркалить офіційний реліз microsoft/winget-cli у реліз OptimaX — із digest GitHub, закріпленими сумами й звіркою з файлом сум Microsoft. Інсталятор бета-версії: у `VersionInfoVersion` іде лише числова частина.
- **Режим гри:** запуск і зупинка — по черзі (блокування); поки профіль гри тримає схему живлення, режим гри її не чіпає; гра з профілем не отримує ще й прискорення «Бібліотеки».

<details>
<summary>English</summary>

**Added — GPU passport, a GPU-Z inside OptimaX:** for every adapter (including an HD 4000 + headless P106-100 pair): name, board vendor, device ID and revision, PCI address, driver version and date, video BIOS; PCIe link — current and maximum generation and width (SetupAPI) — and Resizable BAR; memory size, and type and bus width only where a reliable source exists (NVML, registry), otherwise “—”; clocks, temperature, load, power and fan from NVML, matched by PCI bus so identical cards aren't mixed up. Fewer lanes than supported (x1 riser) is a warning; a lower generation at idle is info only (power saving), under ≥ 50% load a warning. DirectX 12 / Vulkan only from the `gpuinfo` check, OpenGL from the last GPU test; no shader / ROP / TMU counts. Copy report. Read-only.

**Added — Sensors, like AIDA64 / HWiNFO:** CPU, each GPU, RAM, each drive and the board thermal zone with current, min, max and average. Existing sources only (Windows counters, `cpusensors`, PawnIO, the cached NVML session, drive SMART); a reader that fails shows “—”. Reset min/max, CSV logging to the chosen file only (no links or junctions). Overheating alerts (defaults CPU 95, GPU 87, SSD 70, HDD 55 °C, adjustable) after three readings in a row with 5 °C hysteresis. Polls once a second only while the tab is visible and the window isn't minimized (and while recording to CSV).

**Added — Game Booster 2.0, a profile per game:** a Profile button on the Library game card — power plan, GPU (keep / high performance — the P106 on mining PCs / power saving), priority (Normal / Above normal / High, never Realtime) and game mode. Applied when the game starts and restored when it exits, through the rollback journal; two games at once, OptimaX exit, a crash (restored on next start) and OptimaX-Rescue.cmd restore everything too. settings.json values are whitelisted and never executed. The profile shows that game's latest before / after FPS results.

**Added — Mouse:** the real polling rate via Raw Input (average and median, stability, nearest standard rate), Windows pointer settings, “Speed 10 + no acceleration” and undo through the journal, and sensitivity conversion between games via cm/360° and eDPI (CS2, CS:GO, Apex Legends, TF2, Quake Live 0.022; Valorant 0.07; Overwatch 2 0.0066).

**Added — Restore winget:** on the Apps page and after a failed benchmark install, never at startup. Step 1 without any download re-registers an existing App Installer, then finds winget only in the package folder and checks `winget --version` by full path; if OptimaX runs under a different admin account than the desktop, nothing is changed. Step 2, only if the package is missing entirely (LTSC, Server): a zip from the OptimaX release with every file's SHA-256 verified, kept in a protected folder and installed with the dependencies for this PC's architecture. Registering and installing go through the rollback journal: undo removes App Installer and keeps the shared VCLibs / UI.Xaml.

**Added — Stable / Beta update channel** in Settings. Switching from beta to stable never downgrades: the stable build is offered once it is newer than the installed beta. A beta marker in the update dialog, About and What's new.

**Changed:** `release.yml` has a `prerelease` input and a `winget_app` job that mirrors the official microsoft/winget-cli release with GitHub digests and pinned sums; beta installers use only the numeric part for `VersionInfoVersion`. Game mode start/stop is serialized, leaves the power plan to an active game profile, and a profiled game isn't boosted twice by the Library.
</details>

## [7.1.1] — 2026-11-21

Виправлення за повним аудитом коду (п'ять незалежних перевірок: ядро й відкат, безпека, відеокарта й залізо,
вимірювання, інтерфейс). Нових функцій немає — лише безпека, чесність результатів і швидкодія.

### Виправлено — безпека

- **Тимчасові файли процесу з правами адміністратора — у захищеній папці.** TEMP/TMP OptimaX і її тестів (результати тестів, профіль WPR, звіт батареї, перевірка відеокарти) тепер `%ProgramData%\OptimaX\tmp`, куди звичайні програми не пишуть. Раніше будь-яка програма користувача могла підмінити файл між записом і читанням або поставити посилання на місці файлу, який OptimaX перезаписувала чи видаляла.
- **Очищення тимчасових файлів не йде за посиланнями.** Junction усередині %TEMP% більше не дозволяє видалити вміст будь-якої папки (наприклад, у Program Files); посилання будь-де на шляху — папка не чиститься. Папка користувача береться з Windows API, а не зі змінної TEMP.
- **Кеш шейдерів:** резервна копія — у захищеній папці, а шляхи відновлення ніколи не беруться з файлу (раніше підкинутий index.txt дозволяв покласти файл будь-куди, зокрема в System32); папки-посилання пропускаються.
- **Підроблений «журнал відкату».** Папку в ProgramData, створену чужим користувачем до першого запуску OptimaX, програма відкладає вбік і створює нову, а не захищає разом з підкинутим вмістом.
- **Програми лише за повним шляхом із довіреного місця:** explorer.exe, rstrui.exe, cctk.exe (Dell), FurMark і тести з winget / HKCU; програми не з Program Files запускаються зі звичайними правами. `SystemDrive`, `ProgramFiles`, `LOCALAPPDATA` теж закріплені на справжніх значеннях.
- **Команди без оболонки:** chkdsk, оптимізація диска, sc і schtasks у твіках — списком аргументів, а не рядком для cmd.exe (назву задачі чи `SystemDrive` не можна перетворити на команду).
- **Лапки PowerShell:** ‘ ’ ‚ ‛ PowerShell теж вважає одинарними лапками — тепер вони екрануються всюди.
- **OptimaX-Rescue.cmd** не розкриває змінних середовища: справжня ProgramData читається з HKLM, шляхи до find.exe і explorer.exe записуються буквально. Аварійний відкат тепер повертає й DNS фільтра реклами.
- **Фільтр реклами (DNS):** окремий обмежений пул для TCP (16 з'єднань, 3 с простою) — 48 «мовчазних» з'єднань більше не зупиняють DNS усього ПК; відповідь сервера звіряється з адресою, власним ID і питанням.
- **Режим гри** не відновлює пріоритет REALTIME і чужі процеси зі settings.json; **A/B-сесія** зі settings.json не застосує ризикований твік; **базовий знімок** перевіряє тип і значення перед записом у реєстр.
- **Відлагоджувач (cdb)** не підвантажує розширення зі змінних `_NT_*`; **DNS / DoH** повертаються повністю (DoH-шаблони теж); **звіт про помилку** ховає IP-адреси й токен телефонного монітора; **оновлення** без прав адміністратора не можна підмінити між перевіркою й запуском.
- **CI:** пароль сертифіката підпису — лише в кроці збірки інсталятора, файл сертифіката видаляється одразу після; архіви Mesa і DXVK без контрольної суми GitHub не потрапляють у збірку.

### Виправлено — чесні результати

- **Фрізи довші за секунду** більше не випадають зі статистики FPS (avg, 1% / 0.1% low, ривки); пауза понад 10 с (alt-tab) рахується окремо.
- **Перерваний чи завислий замір FPS** не зберігається як «до / після», а сесія ETW PresentMon закривається.
- **Кілька swapchain** (лаунчер, відео) не змішуються з грою — береться найбільший потік кадрів.
- **A/B-тест** підтверджує винуватця другим заміром, а поріг для 1% low — за його власним розкидом (менше «винних» нешкідливих твіків).
- **Латентність:** пізні події ETW більше не створюють «фантомних» секунд.
- **Андервольт:** Intel 10–13-го покоління для ноутбуків (i5-1135G7, i7-1255U…) більше не вважаються розблокованими.
- **Автопідбір андервольту** зупиняється, якщо тест ішов на іншій відеокарті (раніше нестабільний профіль міг стати «перевіреним»); тест «висне» понад 30 с — це збій.
- **Вентилятори** повертаються в авто для всіх, які змінювалися; **дві однакові відеокарти** (2× P106) більше не плутаються при скиданні й після збою.
- **Тест пам'яті / VRAM,** що нічого не перевірив, — «Н/Д», а не «Пройдено»; FurMark без результату — не «готово».
- **Журнал:** повторне застосування твіку зберігає відкат для нових пристроїв; запис відкату — до зміни (Ultimate Performance, Defender, OneDrive, аудіоефекти, гібернація); тайм-аут не стирає запис; видалення значення реєстру перевіряється.

### Змінено — швидкодія

- **У треї майже не навантажує процесор:** головна сторінка не анімується, коли вікно сховане (було ~150 оновлень на секунду), налаштування відеокарти, CPU-Z і фільтр реклами не опитуються у згорнутому вікні.
- **Запуск у трей** (`--tray`) не будує сторінки, доки вікно не відкрили; пошук winget і обкладинок ігор Steam більше не підвішує вікно.
- **Менше процесів:** схема живлення й задачі планувальника читаються один раз за пакет; температура NVIDIA — без повторної ініціалізації NVML кожні 3 с; підрахунок помилок VRAM — без побайтового циклу; settings.json не перезаписується без змін.

<details>
<summary>English</summary>

Fixes from a full code audit (five independent reviews: core and rollback, security, GPU and hardware, measurements, UI). No new features — security, honest results and performance only.

**Security:** temp files of the elevated process and its tests now live in a protected `%ProgramData%\OptimaX\tmp`; temp cleanup no longer follows junctions and takes the user's temp folder from the Windows API; the shader-cache backup is protected and restore targets never come from a file; a pre-planted ProgramData folder is quarantined instead of hardened in place; explorer.exe, rstrui.exe, cctk.exe, FurMark and winget/HKCU tools run only by full trusted path (untrusted ones de-elevated); SystemDrive, Program Files and LOCALAPPDATA are pinned; chkdsk, disk optimization, sc and schtasks run without a shell; PowerShell quoting covers ‘ ’ ‚ ‛; OptimaX-Rescue.cmd expands no environment variables and now also restores the ad-block DNS; the DNS filter has a bounded TCP pool and validates upstream answers; game mode, A/B sessions and the baseline no longer trust settings data; cdb ignores `_NT_*` variables; DNS/DoH undo is complete; bug reports mask IPs and tokens; non-admin updates can't be swapped before launch; CI keeps the signing password in one step and requires GitHub digests for Mesa/DXVK.

**Honest results:** freezes over 1 s stay in FPS stats; a stopped or hung capture is not saved as before/after and its ETW session is closed; extra swapchains are not mixed in; the A/B test confirms a culprit with a second run and uses each metric's own spread; late ETW events no longer create phantom seconds; locked 10th–13th gen Intel mobile CPUs are not offered undervolting; GPU auto-tune stops when the stress test ran on another GPU and treats a 30 s hang as a crash; fans all return to auto; identical GPUs are no longer mixed up; a RAM/VRAM test that tested nothing is N/A; re-applying a tweak keeps undo for new devices, undo records are written before the change and kept on timeouts.

**Performance:** near-zero CPU in the tray (Home no longer animates while hidden; GPU tuning, CPU-Z and the ad-block page don't poll while minimized); `--tray` start builds pages only when the window opens; winget and Steam cover lookups no longer freeze the window; fewer process spawns for power schemes and tasks, a cached NVML session, a faster VRAM error count, and settings.json isn't rewritten when unchanged.
</details>

## [7.1.0] — 2026-11-20

Аналоги CrystalDiskInfo і CPU-Z всередині OptimaX і виправлення за відгуками користувачів 7.0.0 (7.0.1 окремо не
виходила).

### Додано

- **«Процесор» у Hardware Center — як CPU-Z.** Вкладки «Процесор», «Кеш», «Плата», «Пам'ять», «Слоти», «Графіка». Процесор: назва, кодове ім'я й техпроцес (Intel від Merom до Arrow Lake, AMD від Bulldozer до Zen 5), роз'єм, специфікація, сімейство / модель / степінг, набір інструкцій (SSE…AVX-512, AES, SHA, VT-x / AMD-V) — з інструкції CPUID; ядра (P + E) і потоки; частота наживо. Кеш L1 / L2 / L3 з розміром і асоціативністю. Плата: виробник, модель, чипсет, BIOS, Secure Boot, графічний інтерфейс (PCIe x16, зараз x8 тощо). Пам'ять і слоти: тип, обсяг, канали, частота DRAM, кожен модуль — виробник, партномер, ранг, напруга. «Копіювати звіт» — текстом, як «Save report» у CPU-Z.
- **PawnIO — множник, напруга, шина й таймінги без власного драйвера.** Якщо встановлено безкоштовний підписаний драйвер [PawnIO](https://pawnio.eu), OptimaX читає множник і напругу ядра (Intel; AMD Zen 1–3), справжню шину, а з SPD модулів DDR4 / DDR5 — таймінги JEDEC, виробника, партномер, тиждень випуску й наявність XMP / EXPO. Без PawnIO ці поля чесно кажуть «потрібен PawnIO» з кнопкою на сайт драйвера. OptimaX драйвер не ставить і говорить з ним лише через DeviceIoControl; офіційні підписані модулі PawnIO (LGPL 2.1) лежать у збірці, драйвер сам перевіряє їхній підпис. У регістри процесора нічого не пишеться; єдиний запис — вибір сторінки SPD, після читання вона повертається як була, а шина ділиться з HWiNFO / CPU-Z через загальний м'ютекс.

- **«Диски» в Hardware Center — як CrystalDiskInfo.** Вкладки всіх дисків зі станом і температурою; для вибраного — стан («Добре / Увага / Погано») із залишком ресурсу, температура, прошивка, серійний номер, інтерфейс, режим (SATA/600 чи PCIe 4.0 x4 — зараз і максимум), стандарт (ACS-3, SATA 3.2, NVM Express 1.4), функції (S.M.A.R.T., NCQ, TRIM, APM, DevSleep…), оберти, записано й прочитано (для SATA — в одиницях свого виробника: Kingston, Samsung, Crucial, Intel), записано в NAND, увімкнення й години роботи. Повна таблиця SMART (ID, атрибут, поточне, найгірше, поріг, сире значення в hex або dec) з назвами атрибутів і уточненнями виробників; для NVMe — весь журнал здоров'я рядками. Під таблицею — висновки простими словами. «Копіювати звіт» кладе текст у буфер, як «Edit → Copy» у CrystalDiskInfo. Серійні номери приховані, доки їх не відкрити. Дані оновлюються кожні 5 хвилин, поки розділ відкритий. Паспорт диска — з ATA IDENTIFY і NVMe Identify Controller, лінія PCIe — з контролера NVMe. Лише читання.

### Змінено

- **«Диски» читаються самі.** Стан дисків читається, щойно відкрито розділ (не треба натискати «Перевірити»), і оновлюється кожні 5 хвилин, поки він на екрані (згорнуте вікно диски не опитує); «Оновити» — щоб прочитати зараз.

### Виправлено

- **Новий Samsung / Intel / WD SSD — «зношений».** Залишок ресурсу брався й із «сирого» значення SMART, а воно в різних виробників означає різне: у Samsung B1 — кількість циклів стирання (новий диск виходив «зношеним на 97 %»), в Intel E9 — 0, у WD A9 — відсоток залишку. Тепер — лише нормалізоване значення (100 = новий); «сире» — тільки в Crucial / Micron CA.
- **Resizable BAR на NVIDIA та Intel Arc.** На x64 опис ресурсу в карті ресурсів займає 20 байтів, а не 16 — другий і далі дескриптори читалися зі зсувом, і велика BAR1 / BAR2 губилася (AMD з BAR0 вгорі списку працювала випадково).
- **SMART: гарячий диск — не «поріг відмови».** Температурні атрибути Seagate (BE, C2) більше не вважаються відмовою, а «диск сам передбачає відмову» (PredictFailure) — окремим зрозумілим рядком замість «атрибут predict».
- **Віртуальні адаптери VPN** (TAP, Hamachi, Radmin, WireGuard, ZeroTier), що кажуть про себе «802.3», не вважаються Ethernet. Якщо зміна параметрів мережевої карти не вдалася — результат «частково», а не «готово».
- **«Диски».** Ревізія SATA показувалася на одну нижчою (SATA 3.2 як 3.1); SanDisk — записано в GiB, а не в секторах; невідомому виробнику одиниці запису не вгадуються; диск без SMART (лише «Healthy» від Windows, напр. USB) — «Невідомо», а не «Добре»; у HDD немає вигаданого «100 %» ресурсу; запас NVMe, що дорівнює порогу, — ще не «Погано»; у SATA-диска режим SATA, а не лінія PCIe контролера; збій журналу NVMe не стирає паспорт; у скопійованому звіті ховається лише рядок серійного номера; після оновлення лишається вибраним той самий диск.
- **Resizable BAR «вимкнено», хоча він увімкнений** (AMD SmartAccess Memory, RX 7800 XT). WMI не показує вікон пам'яті понад 4 ГБ, а саме таким стає BAR відеокарти з Resizable BAR. Тепер розмір BAR читається з карти ресурсів PnP (`HKLM\HARDWARE\RESOURCEMAP`), а «вимкнено» OptimaX каже лише тоді, коли прочитала її повністю.
- **Зношений SSD — «диски в порядку».** Частина SATA-дисків (наприклад, Kingston A400) не віддає знос у лічильники Windows, а Windows пише «Healthy», доки диск не відмовив. Тепер OptimaX читає атрибути SMART: залишок ресурсу (E7, A9, CA, B1, E9) і атрибути на порозі відмови. Лишилося ≤ 10% ресурсу чи атрибут на порозі — «Проблема з диском» у «Здоров'ї ПК» і порада в «Що гальмує».
- **Interrupt Moderation і Flow Control, вимкнені вручну, не видно.** Частина адаптерів Realtek 2.5G і USB віддає «тип носія не вказано» — тепер Ethernet видно й за MediaType 802.3 (і для застосування твіку теж). Стан рахується за підключеними адаптерами: невикористаний другий порт на платі більше не робить твік «не застосованим».

<details>
<summary>English</summary>

**Changed:** Drives are read as soon as the section opens and refresh every 5 minutes while it is on screen (not while minimized); Refresh reads them right away. **Fixed after an internal review:** new Samsung / Intel / WD SSDs shown as worn out (wear now comes only from the normalized SMART value; raw only for Crucial / Micron CA); Resizable BAR on NVIDIA and Intel Arc (x64 resource descriptors are 20 bytes, not 16); hot Seagate drives no longer flagged as at failure threshold, and drive-predicted failure has its own message; VPN adapters (TAP, Hamachi, Radmin, WireGuard, ZeroTier) are not Ethernet, and a failed NIC change is reported as partial; Drives: SATA revision one too low, SanDisk writes in GiB, no guessed units for unknown vendors, no SMART → Unknown rather than Good, no fake 100% life on HDDs, NVMe spare equal to threshold is not Bad, SATA mode instead of the controller's PCIe link, the copied report masks only the serial line.

**Added — CPU in Hardware Center, a CPU-Z inside OptimaX:** CPU, Caches, Mainboard, Memory, SPD and Graphics tabs. CPU name, code name and process node (Intel from Merom to Arrow Lake, AMD from Bulldozer to Zen 5), package, specification, family / model / stepping, instruction sets — from the CPUID instruction; P + E cores and threads; live clock. L1 / L2 / L3 caches with size and associativity. Mainboard vendor, model, chipset, BIOS, Secure Boot and graphic interface. Memory type, size, channels, DRAM frequency and every module's vendor, part number, ranks and voltage. Copy report, like CPU-Z's Save report. **PawnIO:** with the free signed [PawnIO](https://pawnio.eu) driver installed, OptimaX reads the multiplier and core voltage (Intel; AMD Zen 1–3), the real bus clock, and from DDR4 / DDR5 SPD the JEDEC timings, vendor, part number, manufacturing week and XMP / EXPO presence. Without PawnIO these fields honestly say “needs PawnIO”. OptimaX installs no driver and talks to PawnIO only through DeviceIoControl; the official signed PawnIO modules (LGPL 2.1) ship in the build and the driver verifies their signatures itself. Nothing is written to CPU registers; the only write is the SPD page select, restored afterwards, with the bus shared with HWiNFO / CPU-Z through the common mutex.

**Added — Drives in Hardware Center, a CrystalDiskInfo inside OptimaX:** tabs for every drive with health and temperature; for the selected drive — health (Good / Caution / Bad) with remaining endurance, temperature, firmware, serial number, interface, transfer mode (SATA/600 or PCIe 4.0 x4, current and max), standard, features (S.M.A.R.T., NCQ, TRIM, APM, DevSleep…), rotation rate, total host reads/writes (in each vendor's units for SATA: Kingston, Samsung, Crucial, Intel), NAND writes, power-on count and hours. The full SMART table (ID, attribute, current, worst, threshold, raw in hex or dec) with vendor-specific attribute names; for NVMe the whole health log as rows. Plain-language conclusions below the table. Copy report puts a text report on the clipboard, like CrystalDiskInfo's Edit → Copy. Serial numbers stay hidden until you reveal them. Data refreshes every 5 minutes while the section is open. Read-only. 7.0.1 was never released on its own; its fixes are part of 7.1.0:

Fixes from user reports on 7.0.0. **Resizable BAR reported off while it is on** (AMD SmartAccess Memory, RX 7800 XT): WMI does not show memory windows above 4 GB, which is exactly what a resized GPU BAR becomes; the BAR size now comes from the PnP resource map, and OptimaX says “off” only when it read that map in full. **A worn-out SSD shown as fine:** some SATA drives (e.g. Kingston A400) don't report wear to Windows counters and Windows says “Healthy” until the drive fails; OptimaX now reads SMART attributes — remaining endurance (E7, A9, CA, B1, E9) and attributes at their failure threshold; ≤ 10% left or an attribute at threshold is a drive problem in PC health and in What slows it down. **Interrupt Moderation and Flow Control turned off by hand were not seen:** some Realtek 2.5G and USB adapters report an unspecified physical medium — Ethernet is now also recognised by MediaType 802.3 (for applying the tweak too), and the state counts connected adapters only, so an unused second port no longer makes the tweak “not applied”.
</details>

## [7.0.0] — 2026-11-15

Перший реліз після 6.15: новий вигляд програми й сайту, а також усе, що було в 6.16 («Здоров'я ПК») і 6.17 (виправлення за незалежним аудитом коду) — ці дві версії окремо не випускалися, їхні розділи нижче.

### Змінено

- **Новий вигляд (сайт і програма).** Графітові нейтральні тони й один червоний акцент X44TO замість синьо-фіолетових градієнтів: акцент лише на основній дії, вибраному пункті й ключовому числі, стани — зеленим, жовтим і червоним, як і раніше. Без світіння й кольорових плиток іконок, підписи звичайним регістром, шрифт легший (400/500). Показники — моноширинним шрифтом з одиницями, як на приладі, а під графіками й на картці результату — риски шкали. Новий логотип: графітова плитка з червоно-світлим «X» (icon.ico, сайт). На екрані режимів основна кнопка лише в рекомендованого режиму; перемикачі — світлі, не акцентні; «безпечні» зміни позначені зеленим, а не кольором акценту.

<details>
<summary>English</summary>

The first release after 6.15: a new look for the app and the site, plus everything from 6.16 (PC health) and 6.17 (fixes from an independent code audit) — those two versions were never released on their own; their sections are below.

**New look (site and app):** graphite neutrals and a single X44TO red accent instead of blue-violet gradients — the accent marks only the primary action, the selection and the key figure; states stay green, amber and red. No glows or colored icon tiles, sentence-case labels, lighter type (400/500). Readings use a monospaced face with units, like an instrument, with scale ticks under charts and on the result card. New logo: a graphite tile with a red-and-white “X” (icon.ico, site). The modes screen has one primary button, on the recommended mode; switches are light rather than accent-colored; safe changes are marked green rather than with the accent color.
</details>

## [6.17] — 2026-11-15

Виправлення за незалежним аудитом коду: безпека, гарантія відкату, чесні результати й чесніші описи оптимізацій.

### Безпека

- **Оновлення.** Збережена знайдена версія (settings.json, куди може писати будь-яка програма користувача) більше не дає адреси, імені чи суми файлу: завантаження завжди бере реліз з GitHub заново. Ім'я файлу — лише за шаблоном інсталятора чи портативної версії, адреса — лише з релізів репозиторію OptimaX; шлях не може вийти з папки завантажень. У зібраній програмі змінна `OPTIMAX_UPDATE_REPO` не читається. Перевірка підпису не приймає файл, якщо видавця не вдалося прочитати.
- **OptimaX-Rescue.cmd.** Старі рядкові значення реєстру з лапками, `&` чи переносами рядка більше не стають командами: такі значення відновлює PowerShell із base64. Ідентифікатори з `&`, `%`, `^` екрануються.
- **Старий журнал відкату** з `%APPDATA%` переноситься лише з командами каталогу OptimaX; файлові записи — з контрольною сумою і не в системні папки. Якщо захищену папку створити не вдалося, OptimaX не змінює систему, замість того щоб писати журнал туди, де його можна підмінити.
- **winget і cdb** запускаються лише з Program Files / пакета «Інсталятор програм», не з PATH; кеш символів і копія дампу — у захищеній папці.
- **DNS-фільтр** у режимі «Домашня мережа» не слухає на адресах провайдерського CGNAT (100.64.0.0/10).
- **Ігри на майнінговій карті:** розпізнаються EA Javelin, Tencent ACE, NetEase, FACEIT, Denuvo Anti-Cheat, а Vanguard / EAC / BattlEye / FACEIT, встановлені в системі, блокують DXVK і OpenGL для своїх ігор.

### Виправлено

- **Відкат.** Зміни й відкати виконуються строго по одній (дві паралельні дії затирали попередній запис одна одної). Запис відкату команд, задач, мережевих адаптерів, ліміту Defender і стиснення пам'яті з'являється до зміни; команду, що змінює систему, «Зупинити» не обриває посередині. Після часткового відкату повторне застосування знову записує те, що змінило. Тайм-аут відкату більше не вважається «вже повернуто». Тимчасово заблокований антивірусом журнал не йде в карантин. Мережеві адаптери повертаються за описом, а не за ім'ям (після перевстановлення драйвера «Ethernet» стає «Ethernet 2»).
- **Rescue.cmd** не позначає запис виконаним, якщо хоч один крок не вдався (раніше такий запис зникав із журналу), і активує план живлення лише тоді, коли він був активним.
- **Чесні результати:** скидання Windows Update, файл підкачки, зміна DNS і DoH кажуть «частково» чи «не вдалося», якщо крок не вдався.
- Перевірка поверхні диска рахує точний розмір диска (раніше читання за кінцем eMMC чи віртуального диска ставало «помилками читання»). Глибокий запис фризів прибирає залишок сесії WPR після аварійного завершення ловця. Сині екрани більше не губляться серед сотень скидань відеодрайвера. Запис фону з оверлея не подвоює час і обсяг диска; оверлей не падає, коли запис вимикають. Не витікає дескриптор токена без прав адміністратора; таймер сторінки «Пам'ять» не працює у фоні; вихід із програми з увімкненим режимом гри не заморожує вікно. «Здоров'я ПК» правильно рахує час роботи понад 24 доби.

### Змінено

- **«Точний таймер 0.5 мс»** — лише Windows 11 (на Windows 10 2004+ запит таймера діє тільки на саму OptimaX), і запит не скасовується, коли OptimaX у треї. Опис більше не обіцяє нижчої DPC-затримки.
- **Dynamic Tick** і **«Заборонити простій процесора»** — більше не в профілях, лише вручну з перевіркою «до/після».
- **System Responsiveness** = 10 замість 0 (Windows значення менше 10 замінює на 20, тож 0 нічого не змінював); описи «Пріоритет активного вікна» й «Вимкнути призупинення USB» чесніші.

<details>
<summary>English</summary>

Fixes from an independent code audit: security, the rollback guarantee, honest results and more honest optimization texts.

**Security:** the cached newer version (settings.json, writable by any user program) no longer supplies a file URL, name or hash — downloads always re-fetch the release from GitHub; the file name must match the installer/portable pattern, the URL must come from OptimaX's own releases, and the path can't leave the downloads folder; `OPTIMAX_UPDATE_REPO` is ignored in built apps; signature checks fail closed when the publisher can't be read. OptimaX-Rescue.cmd no longer turns old registry strings with quotes, `&` or line breaks into commands (they are restored through base64 PowerShell) and escapes ids with `&`, `%`, `^`. The old journal in `%APPDATA%` migrates only catalog commands and file records with a checksum outside system folders; if the protected folder can't be created OptimaX changes nothing. winget and cdb run only from Program Files / the App Installer package, never from PATH; the symbol cache and dump copy live in the protected folder. The LAN DNS filter no longer listens on carrier-grade NAT addresses (100.64.0.0/10). Mining-card games detect EA Javelin, Tencent ACE, NetEase, FACEIT and Denuvo Anti-Cheat, and installed Vanguard / EAC / BattlEye / FACEIT block DXVK and OpenGL for their games.

**Fixed:** changes and rollbacks run strictly one at a time; undo records for commands, tasks, network adapters, the Defender limit and memory compression exist before the change, and Stop never cuts a system-changing command in half; re-applying after a partial rollback records the steps again; a rollback timeout is no longer “already undone”; a journal briefly locked by an antivirus is not quarantined; adapters are restored by description, not name. Rescue.cmd no longer marks an entry done when a step failed and re-activates a power plan only if it was active. Windows Update reset, page file, DNS and DoH report partial/failed honestly. The surface scan uses the exact disk size; a leftover WPR session is cancelled; blue screens are no longer crowded out by GPU driver resets; overlay recordings don't double time and disk I/O and the overlay doesn't crash when recording stops; no token handle leak without admin rights; the Memory page timer stops in the background; quitting with Game Mode on no longer freezes the window; PC health counts uptime over 24 days correctly.

**Changed:** Precise 0.5 ms timer is Windows 11 only and stays in effect while OptimaX is in the tray; Dynamic Tick and Disable processor idle are manual only; System Responsiveness = 10 instead of 0 (Windows replaces values below 10 with 20); clearer texts for Foreground window priority and USB selective suspend.

</details>

## [6.16] — 2026-11-15

«Здоров'я ПК»: одна перевірка Windows з оцінкою, поясненнями простими словами й безпечними виправленнями з відкатом.

### Додано

- **«Здоров'я ПК»** — перша картка на сторінці «Діагностика». 14 перевірок за хвилину, лише читання: диски (стан, знос, температура, вільне місце), стабільність (сині екрани, раптові вимкнення, WHEA, перевірка пам'яті — той самий розбір оновлює «Чому впав комп?»), пристрої з кодом помилки в Диспетчері пристроїв, Windows Update (останнє оновлення без урахування оновлень Defender, невдалі з кодом помилки — якщо пізніше не встановилися, очікування перезавантаження, пауза й чи її поставила OptimaX), антивірус (захист у реальному часі, вік сигнатур, швидке сканування, активні загрози; інший антивірус із Центру безпеки — гаразд; вимкнення політикою — з підказкою, якщо це давня зміна OptimaX), брандмауер за профілями, UAC, SMBv1, віддалений робочий стіл без NLA, автовхід із паролем у реєстрі, автозапуск з USB, точність годинника проти time.windows.com і служба часу, служби й пристрої звуку, час без перезавантаження з урахуванням «Швидкого запуску». Оцінка 0–100 і картки «Проблема / Увага / До відома / Гаразд»; на кожній — чому це важливо, що робити і команда PowerShell для самоперевірки. Усі межі — числами в `healthcheck.py` з причиною поруч.
- **«Виправити все безпечне»**: один план із дій, які нічого не вимикають (оновити сигнатури, увімкнути захист у реальному часі, синхронізувати час, пошук нового обладнання, перезапуск звуку) — з поясненням і командою кожної, будь-що можна зняти, невдала дія не зупиняє наступну. Потім повторна перевірка зачеплених карток і підсумок для кожної дії: «Виправлено», «Досі проблема», «Не вдалося» чи «Після перезавантаження».
- **Виправлення з вашого рішення** — окремою кнопкою з тим, що може перестати працювати: швидке сканування Defender (5–15 хвилин навантажує диск і процесор), увімкнути брандмауер (лише для вимкнених профілів), UAC, вимкнути SMBv1, NLA для віддаленого робочого столу, вимкнути автовхід і видалити пароль з реєстру, вимкнути автозапуск, увімкнути службу часу, скинути компоненти Windows Update. Зміни налаштувань — через журнал відкату («Резервні копії», `OptimaX-Rescue.cmd`), перед першою — точка відновлення. Не пропонуються, коли налаштування задає групова політика.
- Підсумок перевірки — у звіті для форуму (без імен ПК, користувача й мереж).

### Безпека й приватність

- Пароль автовходу OptimaX не читає — лише перевіряє, чи такий параметр є; виправлення видаляє його без збереження в журналі.
- Жодна команда «Здоров'я ПК» не вимикає антивірус і не додає йому виключень (це перевіряє тест). Якщо Defender гальмує ігри, картка пропонує не вимкнути, а обмежити його наявною зміною «Обмежити Defender до 20% процесора» (з відкатом).

<details>
<summary>English</summary>

**Added:** **PC health** — the first card on the Diagnostics page: 14 read-only checks in about a minute — drives (health, wear, temperature, free space), stability (blue screens, sudden shutdowns, WHEA, memory test; the same read updates Why did the PC crash?), devices with an error code in Device Manager, Windows Update (last update not counting Defender updates, failed ones with their error code unless they installed later, pending restart, pause and whether OptimaX set it), antivirus (real-time protection, signature age, quick scan, active threats; another antivirus from Security Center is OK; turned off by policy — with a hint when an old OptimaX change did it), firewall per profile, UAC, SMBv1, Remote Desktop without NLA, automatic sign-in with a password in the registry, AutoPlay, clock accuracy against time.windows.com and the time service, audio services and devices, uptime (Fast Startup aware). A 0–100 score and Problem / Warning / Info / OK cards, each with why it matters, what to do and a PowerShell command to check it yourself; every limit is a number in `healthcheck.py` with its reason. **Fix all safe issues**: one plan of steps that turn nothing off (update signatures, turn real-time protection on, sync time, scan for hardware changes, restart sound), each with its explanation and command, untick anything, a failed step doesn't stop the next; then a re-check of the affected cards and a result per step: Fixed, Still a problem, Failed or After a restart. **Your-decision fixes** have their own button and say what may stop working: a Defender quick scan (loads the drive and CPU for 5–15 minutes), turn on the firewall (only the profiles that are off), UAC, turn off SMBv1, NLA for Remote Desktop, turn off automatic sign-in and delete the registry password, turn off AutoPlay, turn on the time service, reset Windows Update components. Settings changes go through the rollback journal (Backup page, `OptimaX-Rescue.cmd`) with a restore point before the first; none is offered when a group policy sets the value. The check summary is in the forum report, without PC, user or network names.

**Security & privacy:** OptimaX never reads the automatic sign-in password, only checks that the value exists; the fix deletes it without saving it to the journal. No PC health command turns the antivirus off or adds exclusions (a test checks this). If Defender slows games, the card offers the existing “Limit Defender to 20% CPU” change (with undo) instead of turning it off.

</details>

## [6.15] — 2026-11-14

Тест затримки системи, кулери й андервольт відеокарти — без драйвера ядра. **Кулери й андервольт працюють у тестовому режимі:** на справжніх картах NVIDIA й AMD їх ще перевіряють, тож розділ вимкнений, доки ви самі його не ввімкнете, і позначений «тест».

### Додано

- **Тест затримки системи** (Hardware Center → «Затримки», 1–5 хв). Найдовші зупинки програми на кожному ядрі: потік найвищого пріоритету безперервно читає лічильник часу й щосекунди переходить на наступне ядро. З правами адміністратора — ще й найдовші DPC і переривання (ISR) та драйвери, які їх дають (власна сесія журналу подій ядра, лише читання), з порадою за видом пристрою: мережа, відеокарта, звук, накопичувач, USB, живлення, антивірус. Висновок — за найгіршим значенням, як у LatencyMon: від 1 мс — попередження, від 4 мс — погано. Драйвер не встановлюється.
- **Кулери й андервольт відеокарти — тестовий режим** (Hardware Center → «Кулери й андервольт · тест»). Розділ вимкнений за замовчуванням і вмикається перемикачем із попередженням: поки його не ввімкнули, OptimaX навіть не завантажує бібліотеки драйвера відеокарти. На справжніх картах NVIDIA й AMD його ще перевіряють, тож можливі помилки драйвера, а на AMD — і аварійне закриття OptimaX під час звернення до драйвера; вимкнення розділу повертає заводські значення. Працює через офіційні бібліотеки драйвера — NVML (NVIDIA) і ADLX (AMD), без драйвера ядра. Вентилятори: «Авто», крива (тиха, збалансована, холодна чи своя з 5 точок) або фіксована швидкість. Ліміт потужності. Андервольт: NVIDIA — найвища частота обмежена заводською, крива частота-напруга зсунута вгору; AMD — напруга (RDNA 2 і новіші). «Перевірити стабільність» — 5-хвилинний стрес-тест; «Підібрати автоматично» — кроки зі стрес-тестом і перевіркою кадру до біта, відступ на два кроки від першої помилки й фінальна перевірка, з потужністю й температурою до/після. Для кожної функції видно, чи дозволяє її карта, а якщо ні — чому.
- **Захист.** Нічого не змінюється без «Застосувати»; заводські значення запам'ятовуються перед першою зміною, і їх повертають «Скинути», відкат у журналі й `OptimaX-Rescue.cmd` (крок `OptimaX.exe --gpu-reset`). Від 85 °C вентилятори на 100 %, нижче 30 % крива не опускається. Крива вентиляторів NVIDIA працює, поки працює OptimaX; якщо програма закриється чи впаде, сторожовий процес поверне вентилятори драйверу. Збій програми чи системи після зміни частоти чи напруги — під час наступного запуску заводські значення й без автозастосування. «Застосовувати під час запуску» — лише профілю, що пройшов перевірку стабільності.

### Змінено

- Поради щодо андервольтингу ведуть у новий розділ. Напругу **процесора** й кулери материнської плати OptimaX, як і раніше, не змінює: для цього потрібен драйвер ядра (WinRing0 Windows Defender позначає як вразливий, PawnIO блокує античит FACEIT).

<details>
<summary>English</summary>

**Added:** a system latency test (Hardware Center → Latency, 1–5 min) — the longest program stalls on every core (a highest-priority thread reads the time counter and moves to the next core every second) and, with administrator rights, the longest DPCs and interrupts (ISRs) and the drivers behind them from a read-only kernel event log session, with advice by device type; the verdict uses the worst value like LatencyMon (1 ms — warning, 4 ms — bad); no driver is installed. **GPU fans & undervolt — test mode** (Hardware Center → Fans & undervolt · test): off by default and turned on with a switch and a warning — until then OptimaX doesn't even load the graphics driver libraries; it is still being checked on real NVIDIA and AMD cards, so driver errors are possible, and on AMD OptimaX may even close unexpectedly while talking to the driver; turning the section off restores the factory values. It works through the driver's official libraries — NVML (NVIDIA) and ADLX (AMD), no kernel driver: fans on auto, a curve (quiet, balanced, cool or a custom 5-point one) or a fixed speed; power limit; undervolt — NVIDIA caps the max clock at the factory one and shifts the voltage-frequency curve up, AMD lowers the voltage (RDNA 2 and newer); a 5-minute stability check and auto-tune (stress-tested steps with a bit-exact frame check, two steps back from the first error and a final check, power and temperature before/after). Each feature shows whether the card allows it and, if not, why. **Safety:** nothing changes until Apply; the factory values are saved before the first change and restored by Reset, journal rollback and `OptimaX-Rescue.cmd` (`OptimaX.exe --gpu-reset`); 100 % fans from 85 °C, the curve never below 30 %; the NVIDIA fan curve runs while OptimaX runs, and a watchdog process gives the fans back to the driver if OptimaX closes or crashes; a crash after a clock or voltage change restores the factory values on the next start without auto-apply; only a stability-checked profile can be applied at start.

**Changed:** undervolting advice now leads to the new section. OptimaX still never changes the **CPU** voltage or motherboard fans: that needs a kernel driver (Windows Defender flags WinRing0 as vulnerable, FACEIT blocks PawnIO).

</details>

## [6.14] — 2026-11-13

Чесні результати: OptimaX каже «частково», коли щось не вдалося, бачить, що вже налаштовано вручну, і не радить докупити пам'ять, коли її вдосталь. «Зупинити» зупиняє саме те, що треба. Запуск — удвічі-втричі швидший, переходи — плавні.

### Змінено

- **Швидший запуск.** На ноутбуці з i5-7300U вікно повністю готове за ≈1,8 с замість ≈5 с, а найдовша пауза, коли вікно не відповідає, — ≈0,3 с замість 2,8 с. Експертне меню (≈130 рядків) будується, коли його відкривають; решта сторінок — у фоні вже після появи вікна, з паузами; результат аналізу заліза більше не змушує будувати сім сторінок поспіль.
- **Плавні переходи.** Перехід від заставки до вікна і між сторінками — ≈60 кадрів/с без ривків (було 6–28 кадрів/с, поки добудовувалися сторінки). Фонова побудова сторінок чекає, поки йде анімація; перехід більше не перемальовує сторінку під собою з живими графіками.

### Виправлено

- **«Готово» лише тоді, коли все справді вдалося.** Оптимізація, у якої не вдався крок (захищена служба, вимкнення Defender, заблоковане «Захистом від підробки», команда, параметр живлення), тепер «частково», а не «✓ готово»; служба перевіряється після зміни. Вікно виконання показує жовте «Завершено з помилками: N» з кнопкою «Показати, що не вдалося»; сповіщення розрізняють «готово», «частково», «зупинено» й «не вдалося».
- **«Зупинити» зупиняє саме цю дію.** Раніше прапорець був один на всю програму: нова фонова дія могла скинути щойно натиснуту зупинку, а зупинка у вікні переривала чужі дії. Тепер у кожної дії свій, і він зупиняє також перевірки й PowerShell.
- **Зупинене чи обірване оновлення** більше не показується як «файл не пройшов перевірку»: для зупинки, мережі й справжньої помилки перевірки — різні тексти.
- **Точка відновлення «створена»** лише тоді, коли справді з'явилася нова: раніше стара точка OptimaX давала хибне «створено».
- **Видалення програми не стирає журнал змін**, поки в системі лишаються невідкочені зміни: налаштування видаляються, а журнал і аварійний відкат лишаються, і `OptimaX-Rescue.cmd` кладеться на робочий стіл.
- **Пошкоджений `settings.json`** (вимкнення світла під час запису) більше не скидає мовчки всі налаштування: є резервна копія, а про проблему чи помилку запису OptimaX повідомляє.
- Вимкнення перемикача твіка повідомляє, що справді сталося, а не завжди «відкочено 1».
- **«Чому лагає?» і «Чому зависає?» більше не радять докупити пам'ять, коли її вдосталь.** Картка «Бракує оперативної пам'яті» спрацьовувала від самого лічильника Pages Input/sec, а його піднімає й звичайне читання файлів гри — тож на ПК з 21 вільним ГБ з 32 програма бачила «нестачу». Тепер «бракує пам'яті» — лише коли вільно менше 12 % або 2 ГБ **і** Windows справді підкачує (Pages Input/sec або виділена пам'ять близько до ліміту); понад 25 % вільного — ніколи. Нова картка «Фризи від диска»: якщо пам'яті вистачає, а фризи збігаються з повільним читанням диска (затримка понад 30 мс або велика черга), видно, який диск (HDD/SSD/NVMe) і яка затримка, з порадою перенести гру на SSD або запустити тест ще раз. Пам'яті вистачає і диск швидкий — жодної з цих карток. Пороги — константами в `monitor.py`.
- **Твіки бачать справжній стан системи, а не лише власний журнал.** Якщо Interrupt Moderation і Flow Control (а так само енергозбереження адаптерів, роумінг Wi-Fi, параметри живлення, задачі, служби, видалені програми) вже налаштовані вручну, OptimaX показує «вже застосовано» і під час застосування нічого не змінює («✓ вже застосовано — нічого не змінюю»). Дороге читання (PowerShell, powercfg) іде у фоні, не гальмуючи вікно.
- **«Вимкнути Copilot» чесно перевіряє результат.** Значення й гілки реєстру перевірено (`TurnOffWindowsCopilot = 1` для користувача й для всього ПК, кнопка на панелі прихована), застосування й відкат не переплутані — це закріплено тестами. Кожен запис у реєстр тепер перечитується одразу після запису. На нових збірках Windows 11 Copilot — окрема програма, якої політика не стосується: якщо вона встановлена, OptimaX каже «частково» й підказує, як її видалити, а не пише «готово».

<details>
<summary>English</summary>

**Changed:** faster start — on an i5-7300U laptop the window is fully ready in about 1.8 s instead of about 5 s, and the longest "not responding" pause is about 0.3 s instead of 2.8 s (the expert menu is built when opened, other pages in the background after the window appears). Smooth transitions — the splash hand-over and page changes run at about 60 fps without hitches.

**Fixed:** "Done" only when everything really worked — a tweak with a failed step is now "partly", and the run window shows "Finished with errors: N" with a list of what failed. Stop stops only the action you stop, including checks and PowerShell. A stopped or broken update download is no longer reported as a failed file check. A restore point counts as created only if a new one really appeared. Uninstalling keeps the change journal and emergency rollback while changes are still in place (and puts `OptimaX-Rescue.cmd` on the desktop). A damaged `settings.json` no longer silently resets all settings. Switching a tweak off reports what really happened.

"Why does it lag?" and "Why does it freeze?" no longer tell you to buy more RAM when there is plenty — the card used to fire on Pages Input/sec alone, which also rises when a game simply reads its files. "Not enough RAM" now needs less than 12 % or 2 GB free **and** real paging (Pages Input/sec, or committed memory near the limit), and never shows above 25 % free. A new "stutter from the disk" card names the disk (HDD/SSD/NVMe) and its read latency when stutters line up with slow reads, and suggests moving the game to an SSD or running the test again; with enough RAM and a fast disk neither card appears. Tweaks now read the real system state rather than only OptimaX's own journal: network adapter settings (Interrupt Moderation, Flow Control, power saving, Wi-Fi roaming), power settings, tasks, services and removed apps that are already set show "already applied" and are left untouched. "Turn off Copilot" verifies its result: the policy values and keys are checked by tests, apply and undo are not swapped, every registry write is read back, and if the new Copilot app (which the policy does not cover) is installed, the result is "partly" with a pointer to removing the app instead of "done".

</details>

## [6.13.1] — 2026-11-11

Виправлення 6.13: програма зависала на заставці під час запуску.

### Виправлено

- **Заставка під час запуску більше не зависає.** У 6.13 після заставки головне вікно лишалося повністю прозорим, а сама заставка висіла поверх усього: анімація, що передає місце вікну, жила в тимчасовій змінній і зникала раніше, ніж встигала спрацювати. Запуск у трей (автозапуск) це не зачіпало. Тепер анімація тримається до кінця, а якщо комп'ютер у цю мить зайнятий — вікно все одно з'являється за півтори секунди.
- Якщо головне вікно не вдалося створити, заставка закривається, а не лишається на екрані.
- Новий тест перевіряє саме цей шлях запуску — із заставкою, зокрема на зайнятому комп'ютері. Раніше самоперевірка створювала вікно без заставки, тож помилку не ловила.

**Якщо у вас 6.13 і вона «висить» на заставці:** закрийте OptimaX через «Диспетчер завдань» і встановіть 6.13.1 з цієї сторінки поверх. Налаштування й журнал змін залишаться.

<details>
<summary>English</summary>

**Fixed:** the program hung on the startup splash screen in 6.13 — the main window stayed fully transparent under the splash, because the hand-over animation lived in a temporary variable and was destroyed before it could run (starting to the tray was not affected). The animation is now kept alive, the window appears within a second and a half even if the PC is busy at that moment, and a failure to create the main window closes the splash instead of leaving it on screen. A new test covers this exact startup path. If your 6.13 is stuck on the splash: end OptimaX in Task Manager and install 6.13.1 over it — settings and the change journal are kept.

</details>

## [6.13] — 2026-11-11

Новий дизайн: дашборд, бічне меню, що розгортається, плавні анімації, світла й темна тема — і сторінка «Пам'ять». А ще надійніший відкат: крок, який не вдалося повернути, більше не губиться.

### Додано

- **Світла й темна тема — або як у Windows.** «Налаштування → Вигляд» з мініатюрами тем і кнопка внизу меню. Тема перемикається одразу, без перезапуску: нова розходиться колом від кнопки. Заголовок вікна Windows теж світлий або темний. Обидві палітри — в `ui_kit.THEMES`, кожен колір унікальний, тож перемикання перефарбовує навіть уже підставлені в стилі кольори (`remap_hex`).
- **Сторінка «Пам'ять».** Кільце-шкала зайнятої RAM і живий графік останньої хвилини, «Використовується / Доступно / Кеш (standby) / Усього» — так само, як рахує «Диспетчер завдань». Список «Хто займає пам'ять»: програми з усіма процесами разом і станом — активна, у фоні чи спить.
- **«Звільнити пам'ять» — чесно.** Скляне вікно з кроками: стиснути робочі набори лише програм, що сплять у фоні (майже не брали процесор, не активне вікно, не гра з бібліотеки чи Steam/Epic/GOG, не системний процес, не антивірус і не звук), очистити кеш standby, заміряти. Результат «було → стало», а через хвилину — скільки втрималося і скільки Windows забрала назад. Примусово стискати все підряд, як деякі «прискорювачі», OptimaX не стане: велика цифра «звільнено» потім обертається фризами в грі. Новий модуль `memtools.py`.
- **Дашборд замість «Аналізу».** Оцінка продуктивності з 0 до 100 з анімованою шкалою і радаром складових: оптимізація, приватність, перевірка збірки, баланс заліза, пам'ять і диск. «З чого складається?» показує кожну складову та її вагу — оцінка лише з того, що OptimaX справді перевірив. Швидкі дії (звільнити пам'ять, очищення, режим гри, «Чому лагає?») і живі графіки процесора, пам'яті, диска й температури відеокарти.
- **Рух.** Сторінки змінюються плавно (стара тане, нова підіймається), числа набігають, графіки прокручуються, сповіщення виїжджають, діалоги проявляються, вибраний пункт меню переїжджає, а не перестрибує. Заставка під час запуску. «Плавні анімації» і заставку можна вимкнути в «Налаштуваннях → Вигляд».
- Нові модулі `ui_motion.py` (анімації й нові елементи) і `pages_memory.py`.

### Змінено

- **Бічне меню**: згорнуте — лише іконки, при наведенні розгортається поверх сторінки з підписами. Кнопкою «Закріпити меню» (або в налаштуваннях) воно лишається розгорнутим, як раніше. Версія — під назвою програми.
- Нова палітра: глибший синій, м'ятний для «добре», скло й світіння на головних картках.
- **Файл підкачки, заданий вручну, OptimaX більше не змінює.** Раніше «Оптимізувати файл підкачки» міняла розмір і в цьому випадку, а повернути ваші значення було нічим.

### Виправлено

- **Відкат, який не спрацював, більше не вважається виконаним.** Якщо крок відкату — команда, задача планувальника, PowerShell чи параметр живлення — завершився помилкою, зупинкою або тайм-аутом, він лишається в журналі як частковий, і відкат можна повторити. Раніше код повернення перевірявся лише для реєстру та служб: такий пункт зникав із журналу, хоча система не поверталась. Команда, якій уже нічого повертати (значення чи задачі більше немає), як і раніше, не помилка.
- **Приховані параметри живлення тепер мають запис відкату.** `powercfg /query` не показує приховані параметри (наприклад, паркування ядер), тож старе значення не читалося, і зміна лишалася без запису. Тепер значення читається через `powercfg /qh`, запис відкату робиться до зміни, а параметр, старе значення якого прочитати не вдалося, не змінюється.
- **Мережеві адаптери:** попередження PowerShell перед відповіддю більше не лишає зміни без запису відкату.
- Якщо після відкату журнал не вдалося записати на диск, про це сказано в журналі виконання.

### Безпека

- **Режим гри не довіряє своєму стану з файла налаштувань.** Служби та схема живлення, які він повертає після гри, беруться лише зі свого списку й передаються без `cmd.exe`. Раніше рядок із `settings.json`, куди може писати будь-яка програма користувача, потрапляв у команду з правами адміністратора — зокрема автоматично під час запуску.
- **OneDrive після режиму гри запускається зі звичайними правами користувача**, а не з правами адміністратора, з якими працює OptimaX.
- Знімок початкових налаштувань: режим служби приймається лише з відомих значень, команда — без `cmd.exe`.
- Очищення ніколи не видаляє власні дані OptimaX (журнал відкату, Rescue), навіть якщо `%TEMP%` вказує на них.

<details>
<summary>English</summary>

**Fixed:** a rollback step that failed (a command, a scheduled task, PowerShell or a power setting) is no longer counted as done — it stays in the journal as partial and can be retried; before, only registry and service steps were checked, so the entry vanished while the system was not restored. Hidden power settings (such as core parking) now get a rollback record: they are read with `powercfg /qh`, the record is written before the change, and a setting whose old value cannot be read is left alone. A PowerShell warning no longer leaves network adapter changes without a rollback record. A manually sized page file is no longer changed.

**Security:** Game Mode no longer trusts its saved state from the settings file — services and the power plan are taken only from its own list and passed without `cmd.exe` (a line from `settings.json`, writable by any user program, used to reach an administrator command line, even automatically at startup). OneDrive is restarted with normal user rights after Game Mode, not as administrator. The baseline snapshot accepts only known service modes. Cleanup never deletes OptimaX's own data (rollback journal, Rescue).

**Added:** light and dark themes (or follow Windows) in Settings → Appearance and on a button at the bottom of the menu; the theme switches instantly with a circular reveal, including the Windows title bar. New Memory page: a gauge and a live chart of RAM in use, In use / Available / Standby cache / Total as Task Manager counts it, and the apps holding memory with their state (active, background, asleep). Free up memory works honestly: it trims working sets only of apps asleep in the background (never the active window, games, system processes, antivirus or audio), clears the standby cache and measures before → after, then checks a minute later how much stayed free. New module `memtools.py`. The Analysis page became a Dashboard: a 0–100 performance score with an animated scale and a radar of its parts (optimization, privacy, build check, hardware balance, memory, disk), explained by “How is it calculated?”, quick actions and live CPU, memory, disk and GPU temperature charts. Motion everywhere: page transitions, counting numbers, scrolling charts, sliding toasts, fading dialogs, a sliding menu highlight and a splash screen; animations and the splash can be turned off. New modules `ui_motion.py` and `pages_memory.py`.

**Changed:** the side menu shows icons only and slides out on hover over the page; pin it to keep it expanded. New palette: deeper blue, mint for “good”, glass and glow on the main cards.

</details>

## [6.12] — 2026-11-08

«Чому зависає?» — ловець фризів, коли на 1–5 секунд зависає все одразу: картинка, відео й звук ([#10](https://github.com/hatogg/OptimaX-by-X44TO/issues/10)).

### Додано

- **Картка «Чому зависає?» на сторінці «Діагностика».** Перемикач «Ловити фризи у фоні» запускає окремий легкий процес (`OptimaX.exe --freeze-watch`, без Qt), поки OptimaX відкрита або в треї. Потік із пріоритетом TIME_CRITICAL прокидається кожні 50 мс і міряє запізнення за QueryUnbiasedInterruptTime: звичайне навантаження його не затримує, а сон і гібернація не рахуються. Окремий процес — щоб «фризом» не вважався зайнятий інтерфейс самої OptimaX.
- **Чорна скринька й вердикт.** Щосекунди лічильники Windows: DPC і переривання (усього й на найгарячішому ядрі), процесор, черга й зайнятість диска, вільна пам'ять, читання з підкачки, найактивніший процес. Збір, що охоплює фриз, і журнал System за хвилину до й пів хвилини після (WHEA, скидання накопичувача 129 / 153, відеодрайвер 4101 і nvlddmkm, USB, ACPI, TPM, мережеві драйвери) дають причину: апаратна помилка, накопичувач, відеодрайвер, шторм DPC драйвера (мережевого, USB чи іншого), перевантажений диск, брак пам'яті, процесор — або «Windows нічого не робила»: зупинка поза Windows (прошивка чи залізо). Сон і modern standby поруч — не фриз, такі записи відкидаються. Підсумок — найчастіша причина й рід: залізо, драйвер, програма чи прошивка — з порадами.
- **Перевірка AMD fTPM.** Якщо TPM вбудований у процесор AMD (Win32_Tpm: виробник «AMD»), картка попереджає про відомі фризи fTPM із заїканням звуку, показує дату BIOS і пояснює, як безпечно перевірити (з попередженням про BitLocker), а «тихі» фризи на такому ПК позначаються як fTPM.
- **Глибокий запис драйверів (WPR).** За бажанням вбудований у Windows WPR тримає DPC, переривання й завантажені драйвери в кільцевому буфері (64 МБ, профіль `OptimaX.wprp`) і зберігає `.etl` саме в момент фризу — для Windows Performance Analyzer чи звіту. Лишаються три останні записи; ловець сам скасовує запис, коли зупиняється.
- Про новий фриз — банер на головній і сповіщення (з трею теж). Самоперевірка на Windows перевіряє годинник, запит журналу, TPM і що WPR приймає профіль OptimaX. Новий модуль `freezecatch.py`.

<details>
<summary>English</summary>

**Added:** Why does it freeze? on the Diagnostics page — a background freeze catcher for 1–5 second hangs where picture, video and sound stop at once (#10). A separate lightweight process (`OptimaX.exe --freeze-watch`, no Qt) runs a TIME_CRITICAL thread that wakes every 50 ms and measures lateness with QueryUnbiasedInterruptTime, so ordinary load doesn't trip it and sleep doesn't count. A per-second black box of Windows counters (DPCs and interrupts in total and on the hottest core, CPU, disk queue and busy time, free memory, page-file reads, top process) plus the System log around the freeze (WHEA, storage resets 129/153, graphics driver 4101 and nvlddmkm, USB, ACPI, TPM, network drivers) give a cause: hardware error, drive, graphics driver, a driver's DPC storm, overloaded disk, low memory, CPU, or “Windows was doing nothing” — a stall outside Windows (firmware or hardware). Sleep and modern standby are filtered out. A summary names the most common cause and whether it's hardware, a driver, software or firmware, with advice. AMD fTPM is detected (Win32_Tpm) with a warning, the BIOS date and a safe way to test it; quiet freezes on such PCs are marked as fTPM. Optional deep recording keeps DPCs, interrupts and loaded drivers in a 64 MB WPR ring buffer and saves an `.etl` at the moment of the freeze for Windows Performance Analyzer. New freezes show a home banner and a notification. The self-test on Windows checks the clock, the event query, the TPM and that WPR accepts the profile. New module `freezecatch.py`.

</details>

## [6.11] — 2026-11-08

Прибрано зайве — за стратегією «головне нагорі» — і чесний каталог оптимізацій.

### Змінено

- **Сторінка «Залізо» стала розділом Hardware Center «Перевірка збірки».** Характеристики вона дублювала з розділу «Залізо» Hardware Center, а перевірку збірки з кнопками «Виправити», особливості платформи, MSI Mode й розгін відеокарти тепер видно поруч із тестами заліза. Кнопка «Усі перевірки» на головній веде туди. У меню на один пункт менше.
- **Сторінку «Вигляд» прибрано.** Перемикачі Провідника й панелі завдань і так були в експертному меню, а значки, розширення файлів, тема, Alt+Tab, Aero Shake і залипання клавіш тепер там у новій групі «Вигляд» — з переглядом змін перед застосуванням, як усі оптимізації. Редактора кольорів виділення більше немає; застосовані раніше кольори видно й відкочуються в «Резервних копіях».
- **Розгін відеокарти — без DeepSeek.** Замість кнопки, що копіювала характеристики й відкривала сторонній AI-чат, — чотири безпечні кроки з MSI Afterburner і кнопка стрес-тесту OptimaX для перевірки кожного кроку.
- **Каталог чесно поділено на дві частини.** «Швидкість» — те, що видно в замірах (процесор і пам'ять, ігри, залізо й драйвери, мережа, ноутбук, легкість, служби); «Зручність і приватність» — менше реклами, стеження й зайвого (AI і реклама Windows 11, конфіденційність, Провідник, вигляд, оновлення, звук, система, місце на диску, обслуговування, вбудовані додатки). В експертному меню й у [списку оптимізацій](docs/uk/tweaks.md) — окремими частинами з поясненням, що від другої FPS не росте. Обіцянка «доводимо цифрами» тепер стосується саме першої.
- Чипи розділів Hardware Center переносяться за шириною й не обрізають назви («Діагностика Windows», «Перевірка перед покупкою»).

### Сайт

- Розділ «Чого OptimaX не робить»: без телеметрії, нічого без підтвердження, захист Windows лишається, без реклами й нав'язаних програм; як перевірити файл за `SHA256SUMS.txt` і посилання на [політику приватності й підпису коду](docs/uk/code-signing.md).
- Підтримка розробки — банка Монобанку: кнопка Sponsor на GitHub, розділ «Підтримати» в README, посилання й питання в FAQ на сайті. У програмі — лише один раз, у «Що нового» цієї версії.

<details>
<summary>English</summary>

**Changed:** the Hardware page is now the Build check section of Hardware Center (its specs duplicated Hardware info; the build check with Fix buttons, platform notes, MSI Mode and GPU overclocking now sit next to the hardware tests), so the menu is one item shorter. The Appearance page is gone: File Explorer and taskbar switches were already in the Expert menu, and icons, file extensions, theme, Alt+Tab, Aero Shake and Sticky Keys move there as a new Appearance group with a preview before applying; the selection colour editor is removed, and colours applied earlier stay visible and reversible in Backups. GPU overclocking no longer copies a prompt for DeepSeek: four safe steps with MSI Afterburner and a button for the OptimaX stress test instead. The catalog is split honestly into Speed (what shows up in measurements) and Comfort and privacy (fewer ads, less tracking and clutter — no FPS promised), in the Expert menu and in the list of optimizations. Hardware Center section chips wrap instead of cutting their names.

**Site:** a “What OptimaX never does” section (no telemetry, nothing without your OK, Windows protection stays on, no ads or bundled apps) with how to check a file against `SHA256SUMS.txt` and a link to the privacy and code signing policy; a Monobank jar for supporting development — a Sponsor button on GitHub, a Support section in the README, a site link and FAQ entry, and once in this version's What's new.

</details>

## [6.10.1] — 2026-11-08

Виправлення інсталятора, простіше меню й підготовка до підпису коду.

### Виправлено

- **Помилка 740 наприкінці встановлення.** Галочку «Запустити OptimaX» Inno Setup виконував від імені звичайного користувача через `CreateProcess`, а `OptimaX.exe` вимагає прав адміністратора — Windows відповідала «CreateProcess збій; код 740. The requested operation requires elevation». Тепер запуск іде через ShellExecute (`shellexec`): Windows показує запит UAC, і програма відкривається від того самого користувача. Тихе встановлення в CI цей крок пропускає, тож додано окрему перевірку в `test_static.py`.

### Змінено

- **Меню.** «Мережа» й «Блок реклами» перенесено з «Пристрою» в «Інструменти»; «Ноутбук» видно лише на ноутбуці (поки залізо не визначене — пункт лишається); у «Діагностиці» першим іде «Чому лагає?», а «Чому впав комп?» і монітор на телефоні — нижче. Банер про збій ПК і кнопка в Hardware Center прокручують сторінку саме до картки збоїв.

### Додано

- **Підготовка до підпису коду через SignPath** (безкоштовно для відкритого коду): job «Code signing (SignPath)» у `release.yml` підписує `OptimaX.exe` і портативну версію, збирає інсталятор із підписаним exe, підписує його й перераховує `SHA256SUMS.txt` і маніфести winget. Вмикається змінною `SIGNPATH_ORGANIZATION_ID` і секретом `SIGNPATH_API_TOKEN` після схвалення заявки; без них реліз виходить, як і раніше. Політика підпису й приватності — [docs/uk/code-signing.md](docs/uk/code-signing.md), конфігурації артефактів — `.signpath/artifact-configurations`.

<details>
<summary>English</summary>

**Fixed:** the “Launch OptimaX” box at the end of setup failed with “CreateProcess failed; code 740. The requested operation requires elevation” because Inno Setup ran the admin-manifested exe as the original user through `CreateProcess`; it now uses ShellExecute (`shellexec`), so Windows shows a UAC prompt. Silent installs in CI skip this step, so `test_static.py` now checks it.

**Changed:** Network and Ad blocker moved from Device to Tools; Laptop shows on laptops only; Diagnostics opens with Why is it lagging?, with Why did the PC crash? and the phone monitor below; the crash banner and the Hardware Center button scroll straight to the crash card.

**Added:** groundwork for free open-source code signing through SignPath: a “Code signing (SignPath)” job in `release.yml` signs `OptimaX.exe` and the portable version, rebuilds the installer with the signed exe, signs it and recomputes `SHA256SUMS.txt` and the winget manifests. It turns on with the `SIGNPATH_ORGANIZATION_ID` variable and the `SIGNPATH_API_TOKEN` secret once the application is approved; without them releases go out as before. Policy and privacy: [docs/en/code-signing.md](docs/en/code-signing.md).

</details>

## [6.10] — 2026-11-07

Точність Hardware Center: справжня температура процесора, датчики потрібної відеокарти, точніші відомості про пам'ять.

### Виправлено

- **Температура процесора бралася з теплової зони ACPI** і підписувалась як «CPU». На більшості настільних плат це датчик плати або стала — на H67/Z77 часто рівно 27,8 °C, — тож під стрес-тестом процесор «мав» 28 °C, а перевірка збірки писала «температура в простої в нормі». Тепер OptimaX читає справжню температуру з програм датчиків, які вже запущені: Core Temp (спільна пам'ять, увімкнена за замовчуванням), HWiNFO («Shared Memory Support»), AIDA64 і LibreHardwareMonitor (вебсервер). Без них теплова зона показується з підписом «ACPI», а зона, що за весь тест під навантаженням не зрушила й на пів градуса, відкидається з поясненням, що запустити. Так само в «Чому лагає?», стрес-тестах, розділі «Ноутбук», оверлеї (там зону не показуємо зовсім) і звітах. Новий модуль `cpusensors.py`.
- **Датчики NVIDIA бралися з першої карти на шині.** У збірці з GT 710 для картинки й P106 для ігор температура, частоти й споживання в Hardware Center, тесті GPU, оверлеї й аналізаторі майнінгових карт належали GT 710. Тепер — карта, вибрана для тесту, та, на якій справді малює тест чи гра, або майнінгова карта; без назви — карта з найбільшою пам'яттю.
- **Швидкість модулів пам'яті вдвічі менша.** SMBIOS до 3.1 пише «налаштовану швидкість» у МГц, і таблиця модулів показувала DDR3-1333 як 667 МТ/с (загальна швидкість уже це враховувала, таблиця — ні).
- **Тип модуля** визначався за кодами WMI замість кодів SMBIOS: RIMM показувався як SODIMM. **Виробник** — назва замість коду JEDEC зі старих BIOS («80CE000080CE» → Samsung, «0198» → Kingston). Порожні слоти без типу й виробника.
- Відеопам'ять вбудованої графіки — «64 МБ», а не «0.1 GB», у Hardware Center і звітах.
- Висновки зі збережених тестів старших версій показуються з типовими підстановками замість «{src}».

### Сайт і пошук

- Сайт збирається в окрему статичну сторінку для кожної мови з текстом прямо в HTML (`tools/build_site.py`): раніше пошуковий робот бачив порожні заголовки або англійський текст під українською сторінкою. Власні заголовки й описи, canonical, hreflang, Open Graph, schema.org і `sitemap.xml`.

<details>
<summary>English</summary>

**Fixed:** the CPU temperature came from the ACPI thermal zone labelled as “CPU”; on most desktop boards that's a motherboard sensor or a constant (often exactly 27.8 °C on H67/Z77), so a stress-tested CPU “ran” at 28 °C. OptimaX now reads the real temperature from sensor programs that are already running — Core Temp (shared memory, on by default), HWiNFO (“Shared Memory Support”), AIDA64 and LibreHardwareMonitor (web server). Without them the zone is labelled “ACPI”, and a zone that didn't move by half a degree under load is discarded with a hint on what to run; the same in Why is it lagging?, stress tests, the Laptop section, the overlay (which hides the zone) and reports. NVIDIA sensors came from the first card on the bus (the GT 710 in a GT 710 + P106 build); now they come from the card picked for the test, the one actually rendering, or the mining card. Per-module memory speed was halved on SMBIOS < 3.1 boards (DDR3-1333 shown as 667); module form factor used WMI codes instead of SMBIOS ones; JEDEC vendor codes from old BIOSes are decoded; integrated GPU memory shows in MB; findings saved by older versions render without “{src}”.

**Site and search:** the site is built into a static page per language with the text in the HTML, its own titles and descriptions, canonical, hreflang, Open Graph, schema.org and `sitemap.xml`.

</details>

## [6.9] — 2026-11-07

Ревізія каталогу оптимізацій: чесніші режими, надійніший відкат, нічого, що не діє.

### Виправлено

- **Дві оптимізації змінювали те саме значення** (7 пар в «Ігровому» режимі: `cpu_scheduling` і `rt_boost` — обидві Win32PrioritySeparation, `timer_resolution` і `dynamic_tick` — той самий `bcdedit`, мережеві пакети, Cortana, служби телеметрії тощо). Друга записувала в журнал як «початкове» значення, яке вже поставила перша, тож відкат однієї з пари або нічого не змінював, або мовчки скасовував іншу, а пошук винної зміни половинним поділом міг помилитися. Тепер кожне налаштування має одну оптимізацію-власника, а взаємовиключні режими ноутбука позначені як конфліктні. Тест `test_catalog.py` не дасть цьому повторитися.
- **Оптимізації DirectX** («Оптимізація вікон», VRR у вікні, Auto HDR) пишуть у спільний рядок `DirectXUserGlobalSettings`, і відкат однієї повертав увесь рядок, скасовуючи інші. Нова операція `KV` змінює й повертає лише свій параметр, зберігаючи порядок решти, і так само працює в `OptimaX-Rescue.cmd`.
- **«Доведено» отримувала кожна зміна пакета**, якщо пакет загалом дав приріст: одна справжня зміна робила доведеними й сусідні. Тепер «допомогла» — лише зміна, яку заміряли окремо, а приріст пакета рахується окремо («були в пакетах із приростом»). Старі записи вважаються приростом пакета.
- **README обіцяв «залишає лише те, що допомогло»**, хоча розумна оптимізація залишає все, що не шкодить. Текст виправлено.
- Опис фіксованої підкачки згадував очищення під час вимкнення, якого немає з 6.3.2; «Очистити дані пристроїв» стирала історію UserAssist, хоча обіцяла лише сканування пристроїв.

### Змінено

- **Не в планах за замовчуванням**: «Очистити історію Провідника» (стирає й вигляд папок — це приватність, а не швидкість) та «Очистити оперативну пам'ять» (ефект на хвилини) — обидві невідворотні; «Вимкнути Nagle» й «Прибрати обмеження мережі» (TCP, а шутери працюють через UDP); фіксована підкачка (без запасу важкій грі може забракнути пам'яті); прискорення миші (звичка — додає лише мета «мінімальна затримка»); вимкнення індексування (лише для старих ПК). Усе це лишається в експертному меню.
- **Прибрано з каталогу** (застосоване раніше позначене в «Резервних копіях» і відкочується як завжди; сторож не пропонує застосувати знову): «Вимкнути Windows Defender» (захист від підробки ігнорує ці політики), «Примусовий HPET» (знижує FPS), «Ядро Windows завжди в пам'яті» (IoPageLockLimit — параметр часів XP), «Оптимізація TCP/IP і DNS», «Прискорення мережевого стеку», «Compound TCP» (значення за замовчуванням, застарілі параметри або заміна CUBIC), «Real-Time Thread Boost» (дубль двох інших).
- Пакет служб більше не вимикає DiagTrack і dmwappushservice — це робить «Вимкнути телеметрію».

### Швидкодія

- Вікно з'являється з головною сторінкою, а решта шістнадцяти добудовується у вільні проходи циклу подій (або в момент першого звернення).
- Вибрані вбудовані додатки видаляються одним запуском PowerShell на весь пакет змін замість окремого PowerShell і `Get-AppxPackage` для кожного.

### Прибирання

- Мертві обгортки в `mining.py`, `phonemon.demo_url`, невикористані імпорти, некоректні `# noqa`.

<details>
<summary>English</summary>

**Fixed:** pairs of optimizations changing the same value (7 in the Gaming mode) — the second recorded the first one's value as the “original”, so rolling one back either did nothing or silently cancelled the other, and the culprit search could go wrong; every setting now has a single owner, mutually exclusive laptop modes are marked as conflicts, and `test_catalog.py` keeps it that way. The DirectX optimizations (windowed, VRR, Auto HDR) share the `DirectXUserGlobalSettings` string and rolling one back restored the whole string; the new `KV` operation changes and restores only its own part, also in `OptimaX-Rescue.cmd`. “Proven” went to every change in a batch that gained FPS; now only a change measured on its own is proven, and batch gains are counted separately. The README promised “keeps only what helped” while smart optimization keeps everything that doesn't hurt — fixed. Stale texts for the fixed page file and “Clean device data” (which also wiped UserAssist).

**Changed:** no longer in default plans — clearing Explorer history and RAM (both irreversible), Nagle and network throttling (TCP only; shooters use UDP), the fixed page file, mouse acceleration (added only by the “lowest latency” goal), search indexing (old PCs only); all stay in the expert menu. **Removed from the catalog** (already applied ones are marked in Backups and roll back as usual; the guard won't re-apply them): turning off Defender (Tamper Protection ignores it), forced HPET, IoPageLockLimit, three network packs, and a duplicate CPU priority tweak. The services pack no longer touches DiagTrack and dmwappushservice.

**Performance:** the window appears with the home page while the other pages are built in idle event-loop passes; selected built-in apps are removed in one PowerShell run per batch.

</details>

## [6.8.1] — 2026-11-06

Майнінгова карта поруч з другою відеокартою NVIDIA, до якої підключено монітор (P106 + GT 710).

### Додано

- **Чесне попередження для пари NVIDIA + NVIDIA.** Офіційний драйвер NVIDIA дає майнінговій карті малювати лише разом з вбудованою графікою Intel / AMD. Поруч з іншою NVIDIA вона працює тільки для обчислень (режим TCC, DirectX її не бачить), а переведена в WDDM (`nvidia-smi -dm 0`) зупиняється з кодом 43; `EnableMsHybrid` (1 — майнінговій, 2 — карті з монітором) цього не змінює. Перевірено на P106-100 + GT 710 з драйвером 472.12. Тепер Universal GPU Renderer і «Чому лагає?» в такому разі кажуть «P106 поруч з GT 710: для ігор не працює» з порадою (монітор — на материнську плату, у BIOS Primary Display = iGPU), а пошук ігор, призначивши їх, попереджає, що діяти це почне лише тоді. P106 знаходиться за PCI ID у розділах драйверів, навіть коли DirectX її не бачить. OptimaX нічого не пише в розділи драйверів.

### Виправлено

- **Карту з монітором NVIDIA OptimaX вважала майнінговою**, коли DirectX бачив лише її: Universal GPU Renderer показував «P106-100 — драйвер бачить її як GeForce GT 710», радив перевстановити драйвер, а перевірка гри міряла не ту карту. Тепер єдина карта з виходами ніколи не стає «майнінговою».
- **З двома картами NVIDIA перевірка «на якій карті малює гра» могла сказати «малює P106»**, коли малювала інша: вона вірила тому, що гра завантажила драйвер NVIDIA, а він в обох карт той самий. Тепер у такій парі вирішують лише лічильники «GPU Engine» за LUID карти. Повідомлення «малює вбудована» стали «малює карта з монітором».
- **Перевірка DirectX / Vulkan більше не живе в кеші довше, ніж до перезавантаження** — після зміни драйвера чи режиму карти (TCC / WDDM) OptimaX бачить актуальний стан.

<details>
<summary>English</summary>

**Added — an honest warning for an NVIDIA + NVIDIA pair.** The official NVIDIA driver lets a mining card render only together with Intel / AMD integrated graphics. Next to another NVIDIA card it works for compute only (TCC mode, invisible to DirectX), and switched to WDDM (`nvidia-smi -dm 0`) it stops with code 43; `EnableMsHybrid` (1 for the mining card, 2 for the card with the monitor) doesn't change that — tested on a P106-100 + GT 710 with driver 472.12. Universal GPU Renderer and “Why does it lag?” now say “P106 next to GT 710: doesn't work for games” with advice (monitor to the motherboard, Primary Display = iGPU in the BIOS), and the game scan warns that its assignments only take effect then. The P106 is found by PCI ID among the driver keys even when DirectX can't see it. OptimaX writes nothing to the driver keys.

**Fixed:** when DirectX saw only the NVIDIA card with the monitor, OptimaX took it for the mining card (“P106-100 — the driver sees it as GeForce GT 710”), suggested reinstalling the driver, and the game check measured the wrong card — a lone card with outputs is never treated as the mining card now. With two NVIDIA cards the “which card renders the game” check could say “the P106” while the other card rendered — it trusted the loaded NVIDIA driver, which both cards share; in such a pair only the GPU Engine counters per card LUID decide now, and “the integrated GPU renders” messages now say “the card with the monitor”. The DirectX / Vulkan check no longer outlives a restart in the cache.

</details>

## [6.8] — 2026-11-06

Hardware Center: діагностика, тести й звіти про залізо в одному місці, FPS-оверлей в іграх і перевірка ПК перед покупкою. Докладно — [docs/uk/hardware-center.md](docs/uk/hardware-center.md).

### Додано

- **Hardware Center** (група «Пристрій»): відомості про залізо (інструкції процесора, слоти пам'яті, плата, BIOS/UEFI і Secure Boot, EDID моніторів з оцінкою колірного охоплення, мережеві адаптери), тести процесора (одне ядро, усі ядра, стрес-тест із самоперевіркою обчислень, тротлінгом, Power Limit і нестабільною частотою), оперативної пам'яті (6 шаблонів), відеопам'яті (буфери OpenGL на вибраній карті), дисків (SMART, журнал NVMe, швидкість без кешу Windows лише у власному тимчасовому файлі, читання поверхні, chkdsk лише для читання), батареї, монітора (кольоровий тест), клавіатури, миші, динаміків, камери й мікрофона; комбіновані стрес-тести (CPU, GPU, CPU + GPU, RAM, VRAM, диск) з аварійною зупинкою за температурою. Кожен тест — окремим процесом, з прогресом і зупинкою; результат PASS / WARN / FAIL / SKIPPED / N/A.
- **Фонові процеси під час ігор**: хто навантажував процесор, пам'ять, диск і відеокарту, збіг піків із падіннями FPS, що можна зробити (OptimaX нічого не закриває сама). **Що обмежує продуктивність** — з доказами, впевненістю, очікуванням і ризиками; **поради щодо андервольтингу** без змін у системі.
- **Діагностика Windows**: сині екрани, раптові вимкнення, TDR, WHEA, пристрої з помилкою драйвера; аналіз дампів через cdb.exe, якщо він встановлений; SFC і DISM за підтвердженням.
- **Перевірка ПК перед покупкою**: 14 кроків, порівняння із заявленою конфігурацією, на гібридному ноутбуці — обидві відеокарти й підтвердження, що дискретна справді малює.
- **Звіти**: HTML, JSON, PDF, перегляд, історія, порівняння двох звітів; без назви ПК та імені користувача, якщо не дозволити.
- **FPS-оверлей в іграх**: FPS, 1% / 0.1% low, час кадру, датчики, режим показу; без DLL-ін'єкції (PresentMon + прозоре вікно поверх гри), гарячі клавіші, запис сесії в CSV/JSON зі звітом.

### Обмеження

- cdb.exe у складі OptimaX немає — аналіз дампів працює, якщо встановлено Debugging Tools for Windows.
- Температуру ядер процесора Windows без драйвера датчиків не дає — показується «н/д».
- Відеопам'ять і оперативна пам'ять перевіряються частково; мережа по процесах — лише для всієї системи.

### Виправлено

- **GPU-тест на ноутбуці з двома відеокартами малював вбудована графіка**, а RTX 4060 простоювала, і перемкнути це було ніяк (відгук користувача портативної версії). На сторінці «Бенчмарки» тепер є рядок **«Відеокарта»** (коли карт кілька): «Автоматично — висока продуктивність» або конкретна карта. Вибір зберігається за моделлю карти (VEN/DEV/SUBSYS), а не за LUID, який змінюється після перезавантаження. OptimaX просить карту способом, що їй підходить: NVIDIA Optimus — змінна драйвера лише для процесу тесту (система не змінюється); AMD / Intel Arc — налаштування «Графіка» Windows для exe OptimaX за згодою й через журнал відкату; майнінгова карта — Mesa, як і раніше. Після заміру OptimaX звіряє GL_RENDERER з вибраною картою і лічильники Windows «GPU Engine» процесу тесту (3D за LUID адаптера) й підписує результат «підтверджено», «за драйвером OpenGL», «ймовірно» або «не та карта». Результат на не тій карті не порівнюється з іншими (ні в історії, ні в розумній оптимізації), а під ним з'являються кнопки «Спробувати через Mesa», «Дозволити «Високу продуктивність»» і «Вибрати відеокарту». Ноутбук від батареї — попередження й позначка в результаті. Розумна оптимізація міряє на тій самій вибраній карті.
- **Датчики NVIDIA не читалися** в «Чому лагає?» і в моніторі на телефоні, а «Виміряти» на ПК з майнінговою картою завжди завершувався помилкою: `Nvml.ok` — властивість, а її викликали як функцію, і виняток тихо ковтався.

<details>
<summary>English</summary>

**Added — Hardware Center** (Device group, see [docs/en/hardware-center.md](docs/en/hardware-center.md)): hardware info (CPU instruction sets, memory slots, board, BIOS/UEFI and Secure Boot, monitor EDID with a color gamut estimate, network adapters); CPU tests (single core, all cores, a self-checking stress test with throttling, power-limit and unstable-clock detection), RAM (6 patterns), VRAM (OpenGL buffers on the chosen card), disks (SMART, the NVMe log, cache-bypassing speed in its own temporary file only, surface read, read-only chkdsk), battery, display (color test), keyboard, mouse, speakers, camera and microphone; combined stress tests (CPU, GPU, CPU + GPU, RAM, VRAM, disk) with a temperature emergency stop. Each test runs as its own process with progress and stop; results are PASS / WARN / FAIL / SKIPPED / N/A. Background processes during games (who loaded the system, peaks vs FPS drops, options — OptimaX closes nothing itself); what limits performance (evidence, confidence, expectations, risks); undervolting advice with no system changes. Windows diagnostics (blue screens, sudden shutdowns, TDR, WHEA, devices with driver errors), dump analysis via cdb.exe when installed, SFC and DISM after confirmation. A 14-step pre-purchase PC check with an advertised-configuration comparison and, on hybrid laptops, proof that the discrete GPU really renders. Reports: HTML, JSON, PDF, preview, history, comparing two reports, without the PC and user name unless allowed. **FPS overlay**: FPS, 1% / 0.1% lows, frametime, sensors, present mode; no DLL injection (PresentMon + a transparent window over the game), hotkeys, session recording to CSV/JSON with a report. **Limits:** OptimaX doesn't ship cdb.exe; CPU core temperatures need a sensor driver (shown as N/A); VRAM and RAM are tested partly; network is per system, not per process.

**Fixed:** on a laptop with two GPUs the GPU test ran on the integrated graphics while the RTX 4060 sat idle, with no way to switch (a portable-version user report). The Benchmarks page now has a **Graphics card** row when there is more than one card: “Auto — high performance” or a specific card, remembered by the card's model (VEN/DEV/SUBSYS) rather than the LUID, which changes after a reboot. OptimaX asks for the card the way that suits it: NVIDIA Optimus — a driver variable for the test process only (nothing in the system changes); AMD / Intel Arc — the Windows Graphics setting for the OptimaX exe, with consent and through the rollback journal; a mining card — Mesa, as before. After the run OptimaX matches GL_RENDERER with the chosen card and reads the Windows “GPU Engine” counters of the test process (3D per adapter LUID), labelling the result confirmed / per the OpenGL driver / likely / wrong card. A run on the wrong card is never compared with others (in the history or in smart optimization), and Try via Mesa, Allow High performance and Pick a graphics card buttons appear under it. On battery the laptop shows a warning and the result is marked. Smart optimization measures on the same chosen card. NVIDIA sensors were never read in Why is it lagging? and the phone monitor, and Measure on a mining-card PC always failed: `Nvml.ok` is a property but was called as a function, and the exception was swallowed.

</details>

## [6.7] — 2026-11-02

Безпека й швидкість самої програми: усе, що OptimaX з правами адміністратора читає й запускає, тепер лежить у захищеній папці.

### Безпека

- **Журнал відкату** переїхав з `%APPDATA%\OptimaX` у `%ProgramData%\OptimaX\state`, куди звичайні програми писати не можуть. Під час першого запуску журнал переноситься сам. Кожен запис перед відкатом перевіряється, а пошкоджений чи чужий не виконується й не потрапляє в OptimaX-Rescue.cmd. Команди відкату служб, задач і живлення передаються списком аргументів, а не рядком для cmd.
- **Задачі планувальника з правами адміністратора** (автозапуск, пробний період, Safety, обслуговування за розкладом, розумна оптимізація, DNS-фільтр від SYSTEM) створюються лише для OptimaX, встановленої в Program Files. Портативна копія про це повідомляє. Задачі старіших версій, що запускали exe поза Program Files, прибираються під час запуску, а DNS-фільтр при цьому вимикається коректно, з поверненням DNS.
- **PresentMon** лежить у `%ProgramData%\OptimaX\tools`. Сума записується під час завантаження й звіряється перед кожним запуском. Копія, завантажена старішою версією, береться лише з дійсним підписом Intel.
- **Папки в ProgramData** (`state`, `tools`, `updates`, `rescue`, `adblock`, шари для майнінгових карт) захищаються однаково (новий модуль `secfs.py`): власник — адміністратори, запис — лише адміністраторам і SYSTEM, а посилання на місці папки відкладається вбік.
- **Системні програми** (powershell.exe, schtasks, icacls, taskkill…) запускаються за повним шляхом із System32, а системні змінні середовища процесу беруться з Windows. PowerShell завантажує лише системні модулі.
- **Файли для ігор** (DXVK, Mesa) не кладуться в системні папки Windows, навіть якщо «папка гри» веде туди.
- **«Вимкнути ізоляцію ядра (VBS / HVCI)»** більше не входить у профіль Full і в ціль «FPS» майстра — лише вручну.
- Збірка: версія PyInstaller обмежена (`>=6.10,<7`). У релізі право запису має лише крок публікації.

### Швидше

- Аналіз заліза під час запуску не запускає три процеси PowerShell повторно до перезавантаження ПК. Кеш скидається раніше, якщо змінився драйвер відеокарти, диски чи мережеві адаптери.
- Перелік задач планувальника (перевірка твіків, задачі NVIDIA) іде через COM-інтерфейс планувальника, а не через Get-ScheduledTask.

<details>
<summary>English</summary>

**Security:** the rollback journal moved from `%APPDATA%\OptimaX` to `%ProgramData%\OptimaX\state`, which ordinary programs can't write to (migrated automatically on first start). Every record is validated before rollback; a damaged or foreign one is neither run nor written into OptimaX-Rescue.cmd. Service, task and power rollbacks pass argument lists instead of cmd strings. Scheduled tasks with administrator or SYSTEM rights (autostart, trial, Safety, scheduled maintenance, smart optimization, DNS filter) are created only for OptimaX installed in Program Files; older tasks that ran an exe outside Program Files are removed on start, and the DNS filter is turned off properly, restoring DNS. PresentMon lives in `%ProgramData%\OptimaX\tools`, its hash is recorded at download and checked before every launch; a copy downloaded by an older version is adopted only with a valid Intel signature. ProgramData folders (`state`, `tools`, `updates`, `rescue`, `adblock`, mining-card layers) are secured the same way by the new `secfs.py`: owned by Administrators, writable only by Administrators and SYSTEM, and a link in place of the folder is moved aside. System programs run by full System32 path, the process's system environment variables come from Windows, and PowerShell loads only system modules. Game files (DXVK, Mesa) are never placed into Windows folders. “Turn off core isolation (VBS / HVCI)” is no longer part of the Full profile or the wizard's FPS goal — manual only. Build: PyInstaller is bounded to `>=6.10,<7`; in the release workflow only the publish job can write. **Faster:** hardware detection at start reuses the three PowerShell queries until the next reboot (sooner if the GPU driver, disks or network adapters change); scheduled-task listing uses the Task Scheduler COM interface instead of Get-ScheduledTask.

</details>

## [6.6] — 2026-10-31

«Чому впав комп?», бібліотека ігор, простий вигляд, монітор ПК на телефоні, перенесення налаштувань і звіт про помилку одним натисканням.

### Додано

- **«Чому впав комп?»** (сторінка «Діагностика»): сині екрани й раптові перезавантаження за 30 днів із журналу Windows простими словами — що сталося (синій екран з кодом і назвою, раптове вимкнення без синього екрана, вимкнення кнопкою), що найчастіше винне (відеодрайвер чи карта, пам'ять, драйвер пристрою, диск, процесор, живлення, перегрів) і що зробити. А також скидання відеодрайвера (Display 4101, nvlddmkm), апаратні помилки WHEA, коди з дампів у `C:\Windows\Minidump`, результат перевірки пам'яті Windows і кнопка «Перевірити пам'ять». OptimaX знає, яка гра працювала в момент збою; на ПК з майнінговою картою порада повернути грі режим «Оригінал» відкриває саме цей вибір. Про новий збій OptimaX повідомляє на головній після запуску.
- **Бібліотека ігор**: ігри зі Steam, Epic, GOG, Ubisoft і «Моїх ігор» з обкладинками (лише локальний кеш Steam; для інших — іконка exe), кнопкою «Грати» (через лаунчер гри й від імені користувача, а не адміністратора) і режимом гри, що вмикається під час запуску й вимикається сам, коли гра закриється. Час гри, останній запуск і сесії; запис FPS під час гри через PresentMon (60 секунд через 2 хвилини гри, далі раз на 15 хвилин) і графік середнього FPS та 1% low для кожної гри; на ПК з майнінговою картою — режим рендерингу гри й остання перевірка.
- **Простий вигляд** (Налаштування → «Вигляд і допомога» чи кнопка на головній): у меню лише головне, а на головній — оцінка ПК, одна кнопка «Оптимізувати» (план рекомендованого режиму у звичайному перегляді змін) і проблеми з кнопкою «Виправити».
- **«Що нового»** — коротке вікно один раз після оновлення (не після першого встановлення) і кнопка в налаштуваннях.
- **Перенесення налаштувань**: набір застосованих оптимізацій і налаштування програми (режим гри, чистильник пам'яті, бібліотека, «Мої ігри», режими ігор на майнінговій карті) — у файл, а потім на інший ПК чи після перевстановлення Windows. Під час завантаження оптимізації відкриваються в перегляді змін із перевіркою сумісності з цим залізом, «Мої ігри» додаються лише ті, чий exe є на цьому ПК, а позначки, що змінюють систему, проходять через журнал відкату.
- **Монітор ПК на телефоні**: температури, завантаження процесора й відеокарти, відеопам'ять, частота, споживання й FPS гри — на телефоні в домашній мережі, без додатків, за QR-кодом. Сторінка лише показує показники; адреса з секретним кодом («Новий код» робить старий недійсним), відповідає лише пристроям домашньої мережі; правило брандмауера — лише для приватних мереж і локальної підмережі, прибирається, коли монітор вимкнути, і під час видалення OptimaX.
- **Звіт про помилку одним натисканням**: помилка в інтерфейсі більше не закриває програму — OptimaX пропонує надіслати звіт: сторінка нового issue на GitHub із готовим текстом, з якого прибрано ім'я користувача, ім'я ПК, шляхи профілю й пошту; надсилаєте ви самі. Аварійне закриття самої програми записується, і звіт пропонується під час наступного запуску (вимкнення ПК з OptimaX у треї збоєм не вважається). «Повідомити про проблему» — у налаштуваннях.

### Виправлено

- На ПК з майнінговою картою перевірка карти показувала монітор на P106 («монітор: NVIDIA GeForce GTX 1060 6GB»): на гібридному ПК DirectX показує виходи вбудованої графіки на тій карті, на якій працює процес. Карта відомої майнінгової моделі (за ID пристрою PCI) монітором більше не вважається.
- Балансувальник фону на час гри передавав перевірці рендерингу список «Моїх ігор» замість запущених процесів.

### Обмеження

- Причина синього екрана називається за кодом і категорією: «винного драйвера» з дампу без символів налагодження OptimaX не визначає.
- Обкладинки — лише з локального кешу Steam; FPS записується, лише якщо завантажено PresentMon.
- Монітор на телефоні працює лише в одній мережі з ПК (не через інтернет) і в мережі, яку Windows вважає приватною.

<details>
<summary>English</summary>

Why did the PC crash?, a game library, a simple view, a phone monitor, settings transfer and one-click error reports. **Why did the PC crash?** (Diagnostics page): blue screens and sudden restarts of the last 30 days from the Windows log in plain words — what happened (a blue screen with its code and name, a sudden shutdown without one, a power-button shutdown), what is usually to blame (graphics driver or card, memory, a device driver, disk, CPU, power, overheating) and what to do; plus graphics driver resets (Display 4101, nvlddmkm), WHEA hardware errors, codes from the dumps in `C:\Windows\Minidump`, the Windows memory test result and a Test memory button. OptimaX knows which game was running at the moment of the crash; on a PC with a mining card the advice to return the game to the Original mode opens exactly that choice; a new crash is reported on the home page after start. **Game library**: games from Steam, Epic, GOG, Ubisoft and My games with covers (Steam's local cache only; other games get the exe's icon), a Play button (through the game's launcher and as the user, not the administrator) and game mode that turns on at launch and off when the game closes; play time, last played and sessions; FPS recorded while playing through PresentMon (60 seconds after 2 minutes of play, then every 15 minutes) and a chart of average FPS and 1% lows per game; on a PC with a mining card, the game's render mode and its last check. **Simple view** (Settings → View and help, or the button on the home page): only the essentials in the menu, and on the home page a PC score, one Optimize button (the recommended mode's plan in the usual change review) and problems with a Fix button. **What's new** — a short window once after an update (not after the first install) and a button in Settings. **Settings transfer**: the applied optimizations and the program's settings (game mode, memory cleaner, library, My games, render modes of games on a mining card) to a file, then onto another PC or after reinstalling Windows; on loading, optimizations open in the change review with a compatibility check against this hardware, My games are added only when the exe exists on this PC, and flags that change the system go through the rollback journal. **Phone monitor**: temperatures, CPU and GPU load, video memory, clock, power draw and the game's FPS on your phone over the home network, no app, via a QR code; the page only shows readings, the address carries a secret code (New code invalidates the old one), only home-network devices get answers, and the firewall rule covers private networks and the local subnet only and is removed when the monitor is turned off and on uninstall. **One-click error reports**: an error in the interface no longer closes the program — OptimaX offers to send a report: a new GitHub issue page with the text filled in and the user name, PC name, profile paths and email removed; you send it yourself. A crash of the program itself is recorded and the report is offered on the next start (shutting the PC down with OptimaX in the tray is not a crash); Report a problem is in Settings. **Fixed:** on a PC with a mining card the card check showed the monitor on the P106 (“monitor: NVIDIA GeForce GTX 1060 6GB”) — on a hybrid PC DirectX reports the integrated GPU's outputs on the card the process runs on, so a card of a known mining model (by PCI device ID) is no longer taken for the display; the background balancer passed the list of My games instead of the running processes to the render check. **Limits:** a blue screen's cause is named by its code and category — OptimaX doesn't find the “guilty driver” in a dump without debug symbols; covers come only from Steam's local cache and FPS is recorded only when PresentMon is downloaded; the phone monitor works only on the same network as the PC (not over the internet) and on a network Windows treats as private.

</details>

## [6.5] — 2026-10-31

Universal GPU Renderer: ігри на майнінговій карті (P106 / P104 / CMP) — режим рендерингу для кожної гри, перевірка, на якій карті гра малює насправді, аналізатори драйвера, PCIe, пам'яті й кешу шейдерів.

### Додано

- **Режим рендерингу для кожної гри** (кнопка «Режим» у розділі «Ігри на P106»): «Авто» (DirectX 10–12 і Vulkan — напряму, DirectX 9 — через DXVK, OpenGL — через Mesa), «Напряму на карту», «DXVK» (і для DirectX 10 / 11), «OpenGL через Mesa» та «Оригінал» (OptimaX повертає все, що зробила для гри, і більше її не чіпає). Режим, результати перевірок і позначки «працює / не працює» зберігаються в профілі гри; профілі експортуються й імпортуються (JSON), «Видалити профіль» повертає оригінальний стан.
- **Перевірка сумісності до змін.** Перед застосуванням видно, що саме зміниться. Шар кладеться лише якщо він завантажений і звірений із сумами, є exe потрібної розрядності, у грі немає античиту (EasyAntiCheat, BattlEye, XIGNCODE3, GameGuard, PunkBuster, Vanguard), DirectX бачить майнінгову карту, а на ній є Vulkan (DXVK, Zink) чи DirectX 12 (Mesa d3d12). Для DirectX 9 — лише d3d9 / d3d8, для DirectX 10 / 11 — dxgi / d3d11 / d3d10core. Якщо щось не вдалося посеред зміни, гра повертається до попереднього режиму.
- **Визначення API кожного exe**: DirectX 9 / 10 / 11 / 12, OpenGL, Vulkan — з таблиці імпорту exe і рушія (UnityPlayer.dll, shaderapidx9.dll у Source); розрядність x64 / x86.
- **GPU Renderer Monitor — на якій карті гра малює насправді.** Кнопка «Перевірити» (і автоматично через 40 секунд після запуску гри) дивиться лічильники Windows «GPU Engine» процесу гри й те, драйвер якої карти гра завантажила (NVIDIA / Intel / AMD / WARP) і через що малює (DXVK, Mesa d3d12 / Zink, нативний DirectX, OpenGL, Vulkan). Для HD 4000 та інших драйверів WDDM 1.x, у яких лічильників немає, вирішує драйвер у процесі. «Висока продуктивність» у «Графіці» доказом не вважається.
- **Перевірка DirectX і Vulkan** в окремому процесі (збій драйвера не закриє OptimaX): адаптери DXGI з виходами й відеопам'яттю, чи створюється DirectX 12 на кожному, пристрої Vulkan з версіями API й драйвера та LUID.
- **P106 Driver Analyzer**: модель за PCI ID і назва від драйвера, версія драйвера, DirectX 12, Vulkan, карта з монітором; проблеми — DirectX не бачить карту (стандартний драйвер вимкнув 3D), немає Vulkan, вбудована графіка без драйвера.
- **PCIe Link Analyzer і GPU Memory Analyzer** («Виміряти» з запущеною грою, а також у «Чому лагає?»): покоління й ширина PCIe під навантаженням проти можливих, трафік лінії, скільки займає передача кадрів на вбудовану графіку з монітором; заповнення відеопам'яті, вихід гри в спільну пам'ять, вільна RAM.
- **Shader Cache Manager**: розмір кешів DirectX / NVIDIA / Intel / AMD / Mesa, порожні (пошкоджені) файли, зміна драйвера; очищення з резервною копією й відновлення.
- **Game Compatibility Database**: відоме про рушій і API популярних ігор (рекомендований режим, античит, параметри запуску на кшталт `-vulkan` чи `-window-mode borderless`) і ваші результати — окремо. Ваші позначки мають перевагу.
- **Zink**: OpenGL через Mesa можна перемкнути з DirectX 12 на Zink (Vulkan) — експериментально, для ігор, у яких Mesa ввімкнено.
- **Нові ігри**: фоновий пошук повідомляє про нові встановлені ігри.
- **«Чому лагає?» 2.0**: на якій карті малювала гра (DirectX 9 / OpenGL без шару, повноекранний режим — з кнопкою вибору режиму, без змін без підтвердження), кадри PresentMon усіх процесів паралельно із заміром (якщо PresentMon завантажено) і причини фризів (підкачка, диск, відеопам'ять, процесор, компіляція шейдерів), PCIe, пам'ять і драйвер карти NVIDIA, споживання й частота. **Історія замірів** (GPU Bottleneck History) з виявленням просідань FPS.
- **Game Booster 2.0**: профілі «Мінімальна затримка» (усі перемикачі + високий пріоритет процесу гри на час режиму) і «Стабільний frametime» (без закриття фонових програм і зміни пріоритету) — загальні або для окремої гри; авторежим гри і для ігор зі Steam / Epic / GOG / Ubisoft без додавання в «Мої ігри».

### Змінено

- Твік «Вимкнути Fullscreen Optimizations» заблоковано на ПК з майнінговою картою: справжній повноекранний режим можливий лише на карті з монітором, і гра переходила на вбудовану графіку. Якщо його вже застосовано, розділ «Ігри на P106» пропонує повернути.
- Архів DXVK у релізі містить і бібліотеки DirectX 10 / 11 (dxgi, d3d11, d3d10core). Встановлений раніше DXVK лише з DirectX 9 працює як і раніше; для режиму DXVK у DirectX 10 / 11 його можна завантажити ще раз.

### Обмеження

- DirectX 12 працює напряму: VKD3D-Proton не використовується. Системні DirectX / Vulkan / OpenGL-бібліотеки й драйвери Windows не змінюються — шари лише в папках ігор.
- Zink на Windows експериментальний; DXVK і Mesa працюють не з кожною грою. Результат перевіряє «Перевірити», невдалий режим позначається й повертається.
- Автоматичні тести перевіряють логіку на фальшивій Windows і в CI на Windows Server; на справжній P106-100 з HD 4000 цю версію перевірено не повністю.

<details>
<summary>English</summary>

Universal GPU Renderer: games on a mining card (P106 / P104 / CMP) — a render mode per game, a check of which card really renders it, and driver, PCIe, memory and shader cache analyzers. **A render mode per game** (the Mode button in “Games on the P106”): Auto (DirectX 10–12 and Vulkan natively, DirectX 9 via DXVK, OpenGL via Mesa), Native GPU, DXVK (for DirectX 10 / 11 too), OpenGL translation, and Original (OptimaX reverts everything it did for the game and leaves it alone); mode, check results and “works / doesn't work” marks live in the game's profile, profiles export and import as JSON, and “Remove profile” restores the original state. **Compatibility is checked before any change** and the exact changes are shown: a layer is used only if it is downloaded and matches its checksums, the exe has the right bitness, the game has no anti-cheat (EasyAntiCheat, BattlEye, XIGNCODE3, GameGuard, PunkBuster, Vanguard) and the card has Vulkan (DXVK, Zink) or DirectX 12 (Mesa d3d12); DirectX 9 gets only d3d9 / d3d8, DirectX 10 / 11 — dxgi / d3d11 / d3d10core; if something fails midway the game returns to its previous mode. **API detection per exe** (DirectX 9 / 10 / 11 / 12, OpenGL, Vulkan, from the exe's and the engine's import tables) and bitness. **GPU Renderer Monitor** — the Check button (and automatically 40 seconds after a game starts) reads the Windows “GPU Engine” counters of the game's process and which GPU's driver the game loaded (NVIDIA / Intel / AMD / WARP) and what it renders through (DXVK, Mesa d3d12 / Zink, native DirectX, OpenGL, Vulkan); for HD 4000 and other WDDM 1.x drivers without counters the driver in the process decides; the Graphics “High performance” setting is never taken as proof. **DirectX and Vulkan probe** in a separate process. **P106 Driver Analyzer**, **PCIe Link Analyzer** and **GPU Memory Analyzer** (generation and width under load, link traffic, the frame copy to the integrated GPU, VRAM, spill to shared memory, free RAM), **Shader Cache Manager** (sizes, empty files, driver changes, clearing with a backup and restore), **Game Compatibility Database** (known engine / API facts and launch options, kept apart from your own results, which take precedence), **Zink** as an experimental alternative to Mesa's DirectX 12 driver, **new game notifications**. **Why lag? 2.0**: which card rendered the game (with a button to pick a mode; nothing changes without confirmation), PresentMon frames of all processes alongside the run and stutter causes (paging, disk, VRAM, CPU, shader compilation), PCIe, memory and NVIDIA driver findings, plus a **measurement history** with FPS regression detection. **Game Booster 2.0**: “Lowest latency” and “Stable frametime” profiles, global or per game, and auto game mode for Steam / Epic / GOG / Ubisoft games too. **Changed:** “Disable Fullscreen Optimizations” is blocked on mining-card PCs (exclusive fullscreen moved games to the integrated GPU), with an offer to revert it if applied; the DXVK release archive now includes the DirectX 10 / 11 libraries. **Limits:** DirectX 12 runs natively (no VKD3D-Proton); Windows system libraries and drivers are never changed; Zink is experimental and DXVK / Mesa don't work with every game, so results are verified with Check; automated tests cover the logic on a fake Windows and in CI on Windows Server — this version is not yet fully verified on a real P106-100 with HD 4000.

</details>

## [6.4.3] — 2026-10-30

Ігри на майнінговій відеокарті: OptimaX сама переносить їх із вбудованої графіки на P106 / P104 / CMP — і DirectX 10–12, і (через перекладачі) DirectX 9 та OpenGL.

### Додано

- **Ігри на P106-100** (з'являється на сторінці «Ігри», якщо в ПК майнінгова карта без відеовиходів). OptimaX знаходить встановлені ігри (Steam, Epic, GOG, Ubisoft і «Мої ігри») і призначає кожен їхній exe на майнінгову карту — як «Висока продуктивність» у налаштуваннях «Графіка» Windows, тільки для всіх ігор одразу й з відкатом. Ваш власний вибір у «Графіці» не перезаписується. Перемикач «Автоматично призначати нові ігри» перевіряє нові ігри раз на 15 хвилин.
- **DirectX 9 через DXVK.** Ігри на DirectX 9 (CS:Source, Half-Life 2, старі ігри) бачать лише відеокарту з монітором, тож «Графіка» Windows на них не діє. Для кожної такої гри тепер можна ввімкнути DXVK: він перекладає DirectX 9 на Vulkan, і гру малює майнінгова карта. На Windows DXVK працює не з кожною грою — тоді його просто вимкнути тією ж кнопкою.
- **OpenGL через Mesa.** Так само для OpenGL: Mesa перекладає OpenGL на DirectX 12.
- DXVK і Mesa завантажуються одним натисканням з релізу OptimaX (з перевіркою суми), лежать у папці, куди може писати лише адміністратор, і звіряються із сумами перед кожним копіюванням. Бібліотеки тієї ж розрядності, що й гра (x64 чи x86), кладуться поруч з exe, а файл, що лежав там раніше, відкладається й повертається відкатом (і через OptimaX-Rescue.cmd).
- **GPU-тест і розумна оптимізація на майнінговій карті.** Коли Mesa завантажена, тест малює P106, а не вбудована графіка. Бали з Mesa порівнюються лише з балами з Mesa.

### Виправлено

- Підказка «Як грати на майнінговій карті» помилково пояснювала, що ігри на DirectX 9 дають синій екран на майнінговій карті. Насправді DirectX 9 (як і OpenGL) просто не бачить карту без монітора; підказка тепер веде до DXVK і Mesa.

<details>
<summary>English</summary>

Games on a mining graphics card: OptimaX moves them from the integrated graphics to the P106 / P104 / CMP by itself — DirectX 10–12 directly, DirectX 9 and OpenGL through translation layers. **Games on the P106-100** (on the Games page when the PC has a mining card without video outputs): OptimaX finds installed games (Steam, Epic, GOG, Ubisoft and My games) and assigns each of their exe files to the mining card — like “High performance” in Windows Graphics settings, but for every game at once and with rollback. Your own Graphics choice is never overwritten. The “Assign new games automatically” switch checks for new games every 15 minutes. **DirectX 9 via DXVK:** DirectX 9 games (CS:Source, Half-Life 2, older titles) only see the card with the monitor, so Windows Graphics settings don't apply; DXVK can now be enabled per game to translate DirectX 9 to Vulkan so the mining card renders it (not every game runs with DXVK on Windows — then disable it with the same button). **OpenGL via Mesa:** the same for OpenGL, translated to DirectX 12. DXVK and Mesa download in one click from the OptimaX release (checksum verified), live in an admin-only folder and are re-verified before every copy; libraries of the game's bitness (x64 or x86) go next to the exe, and any file already there is set aside and restored by rollback (and by OptimaX-Rescue.cmd). **GPU test and smart optimization on the mining card:** with Mesa downloaded the test renders on the P106 instead of the integrated graphics; Mesa scores are compared only with other Mesa scores. **Fixed:** the “How to game on a mining card” tip wrongly said DirectX 9 games blue-screen on mining cards; DirectX 9 (like OpenGL) simply can't see a card without a monitor, and the tip now points to DXVK and Mesa.

</details>

## [6.4.2] — 2026-10-30

GPU-тест без обмеження FPS частотою монітора.

### Змінено

- Підказка «Як грати на майнінговій карті» більше не каже, що FPS обмежений частотою вбудованої графіки, і не радить обмежувати його через RTSS.

### Виправлено

- **GPU-тест на весь екран більше не впирається в 60 FPS.** Повноекранне вікно тесту Windows виводила в обхід композиції, і драйвер синхронізував кадри з частотою монітора, хоч тест і вимикає вертикальну синхронізацію: у вікні було 100+ FPS, на весь екран — рівно 60. Тепер вікно лишається під композицією (рамка в 1 px, як радить Qt), і на весь екран FPS такий самий, як у вікні.
- **Без паузи між кадрами.** Qt чекав 5 мс перед кожним наступним кадром (а таймер Windows міг ще й подовжити цю паузу), тож потужні відеокарти не розкривалися навіть у вікні. Тепер новий кадр починається одразу.
- Бали виправленого тесту не порівнюються зі старими замірами — ні в історії, ні в картці «було → стало», щоб виправлення тесту не виглядало як приріст від оптимізації. Перший замір після оновлення стає новою точкою відліку.

<details>
<summary>English</summary>

The GPU test without an FPS cap at the monitor refresh rate. **The fullscreen GPU test is no longer capped at 60 FPS.** Windows presented the fullscreen test window bypassing composition, and the driver synced frames to the monitor refresh rate even though the test turns vsync off: 100+ FPS in a window, exactly 60 in fullscreen. The window now stays composited (a 1 px border, as Qt recommends), so fullscreen FPS matches windowed. Qt also waited 5 ms before every next frame (which the Windows timer could stretch further), holding back fast GPUs even in a window; the next frame now starts right away. Scores of the fixed test are not compared with older runs, neither in the history nor on the before/after card, so the fix does not look like an optimization gain; the first run after the update is the new baseline. The “How to game on a mining card” tip no longer says FPS is capped by the integrated graphics refresh rate or suggests capping it with RTSS.

</details>

## [6.4.1] — 2026-10-30

Майнінгові відеокарти та чесний GPU-тест на ПК, де картинку виводить вбудована графіка.

### Додано

- **Майнінгові відеокарти.** OptimaX розпізнає P106-090/100, P104-100/101, P102-100 і CMP 30HX–170HX за ідентифікатором PCI — навіть коли пропатчений драйвер показує їх як GeForce (P106-100 — «GTX 1060 6GB»). На сторінці «Залізо» карта підписана як майнінгова без відеовиходів, а перевірка ПК замість хибного «перекиньте кабель монітора у відеокарту» пояснює, як на ній грати: призначити ігри на карту, лише пропатчений драйвер, обмеження FPS частотою вбудованої графіки, старі ігри (DirectX 9, Adobe AIR) — на вбудованій, заміри — у грі.
- Для майнінгових карт OptimaX не радить оновлювати драйвер з nvidia.com (звичайний драйвер вимикає 3D), не пропонує й блокує апаратне планування GPU (з пропатченими драйверами воно часто закінчується синім екраном).

### Виправлено

- **GPU-тест на гібридних системах.** Якщо вікно тесту малює вбудована графіка, а NVIDIA простоює (ноутбуки з Optimus, майнінгові P106/P104/CMP, картинка з яких іде через вбудоване відео), результат тепер підписаний картою, що справді малювала, а датчики NVIDIA, що простоює, не показуються поруч із FPS вбудованої графіки. У вікні тесту з'являється попередження, у картці результату — пояснення. Раніше такий результат підписувався іменем NVIDIA з її «холодними» датчиками.
- **Розумна оптимізація** не приймає замір GPU-тесту, зроблений на вбудованій графіці при наявній NVIDIA, і пропонує міряти у грі (PresentMon) — інакше рішення про твіки ухвалювалися б за швидкодією не тієї відеокарти.
- **Історія балів** порівнює результат лише з попереднім заміром на тій самій відеокарті.
- Рядки датчиків і помилок у вікні тесту більше не накладаються на смугу прогресу в стрес-тесті з NVIDIA.

<details>
<summary>English</summary>

Mining graphics cards and an honest GPU test on PCs where the integrated graphics display the picture. **Mining cards:** OptimaX recognises P106-090/100, P104-100/101, P102-100 and CMP 30HX–170HX by their PCI ID, even when a patched driver presents them as GeForce (a P106-100 shows up as “GTX 1060 6GB”). The Hardware page labels the card as a mining card without video outputs, and the PC check explains how to game on it instead of the wrong “move the monitor cable to the graphics card”: assign games to the card, use only the patched driver, FPS is capped by the integrated graphics refresh rate, run old games (DirectX 9, Adobe AIR) on the integrated graphics, measure in the game. OptimaX no longer suggests a driver from nvidia.com for these cards (the regular driver disables 3D) and blocks hardware-accelerated GPU scheduling on them (with patched drivers it often ends in a blue screen). **GPU test on hybrid systems:** when the test window is rendered by the integrated graphics while an NVIDIA card sits idle (Optimus laptops, mining cards), the result is labelled with the GPU that actually rendered it and the idle card’s sensors are no longer shown; the test window warns about it and the result card explains it. Smart optimization rejects such a measurement and suggests measuring in the game (PresentMon). Scores are compared only with a previous run on the same GPU. The sensor line no longer overlaps the progress bar in the stress test.

</details>

## [6.4] — 2026-10-30

OptimaX не просто змінює Windows, а доводить, що кожна оптимізація справді допомагає, — і ще надійніше повертає все назад.

### Безпека й відкат

- **Жодної зміни без запису.** Запис відкату тепер потрапляє на диск *до* того, як зміниться система. Якщо OptimaX аварійно закриється посеред оптимізації (виліт, синій екран, зникло світло), під час наступного запуску вона сама поверне те, що встигло змінитися, а пакет змін, який не дійшов до кінця, запропонує відкотити. Раніше частина змін могла лишитися в системі без запису.
- **Оптимізація або вся, або ніяк.** Якщо посеред пункту трапилася помилка (немає доступу до ключа реєстру тощо), уже змінене в цьому пункті одразу повертається, а пакет продовжується.
- **Журнал не загубиться.** Попередня версія журналу зберігається як резервна копія; пошкоджений файл відкладається, а журнал відновлюється з копії. Раніше пошкоджений журнал мовчки заміщувався порожнім, і відкат ставав неможливим. Якщо журнал не вдається записати (диск повний, антивірус), OptimaX зупиняється й нічого не змінює.
- **Знімок початкових налаштувань Windows.** Перед першою зміною OptimaX запам'ятовує всі параметри, які може змінити. Навіть якщо журнал загубиться, «Резервні копії» → «Початкові налаштування Windows» знайде зміни OptimaX без запису й поверне їх.
- **Частковий відкат більше не губить кроки.** Те, що не вдалося повернути, лишається в журналі з позначкою — відкат можна повторити або скористатися OptimaX-Rescue.cmd.
- **Конфлікти.** Зміни, що перезаписують одна одну (наприклад, «Агресивний Turbo» і «Тихий режим»), ніколи не застосовуються разом: в експертному меню друга вимикається, у перегляді — позначається, а в пакеті пропускається з поясненням.
- **Права адміністратора** перевіряються для кожної зміни: без них системні параметри пропускаються з поясненням, а не ламаються на півдорозі.
- **Безпечне оновлення.** Завантажене оновлення запускається лише після перевірки SHA-256 (сума з GitHub і `SHA256SUMS.txt` релізу — мусять збігатися) і цифрового підпису Windows. Пошкоджений або чужий підпис — ніколи; підписана OptimaX приймає лише оновлення того самого видавця. Файл лежить у папці, куди звичайні програми не можуть писати, і перевіряється ще раз безпосередньо перед запуском. PresentMon перевіряється так само.

### Точні заміри

- **Тест FPS: 3 або 5 прогонів** поспіль, медіана (один невдалий прогін її не зсуне), явно невдалий прогін відкидається. Видно розкид між прогонами, 0.1% low, фризи за хвилину й плавність кадрів.
- **Порівняння «до/після» з похибкою.** Для FPS, 1% і 0.1% low показано зміну ± похибку вимірювання (95%, з урахуванням кількості прогонів). «Приріст підтверджено» — лише коли зміна більша за похибку, інакше «різниці немає».
- **Розумна оптимізація:** по 3 заміри до і після, медіана, 0.1% low; у результаті — похибка й чи перевищує її приріст. Якщо доведеного приросту немає, одна кнопка прибирає зміни продуктивності без ефекту.

### Діагностика й режими

- **Що обмежує продуктивність.** «Чому лагає?» класифікує кожну секунду (процесор, відеокарта, пам'ять, диск, перегрів, ліміт живлення) і називає головне обмеження з часткою часу та порадою. Тест FPS у грі визначає це автоматично, паралельно із записом кадрів.
- **Режими оптимізації:** «Безпечний», «Ігровий», «Слабкий ПК», «Ручний» — нова вкладка на сторінці «Оптимізація». План складається під конкретний ПК: залізо, головне обмеження (наприклад, на ПК, що впирається у відеокарту, твіки процесора не застосовуються, а на перегрітому — нічого, що гріє) і результати розумної оптимізації (шкідливе на цьому ПК не пропонується ніколи). Для кожної виключеної зміни видно причину. «Ігровий» і «Слабкий ПК» за замовчуванням перевіряють результат замірами.

### Перевірки

- Нові автотести: аварія посеред оптимізації й пакета, помилка посеред пункту, незаписуваний і пошкоджений журнал, частковий відкат, знімок початкових налаштувань, конфлікти, права адміністратора (на фальшивій Windows); підміна оновлення до й після завантаження, розбіжні суми, політика підпису, WinVerifyTrust на справжній Windows; статистика FPS (хибне «краще/гірше» на чистому шумі — не частіше ~5% у кожен бік); режими й визначення обмеження. Самоперевірка `--selftest` зібраного exe перевіряє журнал, перевірку файлів, режими й похибку FPS.

<details>
<summary>English</summary>

OptimaX doesn't just change Windows — it proves that every optimization actually helps, and rolls everything back even more reliably. **Safety and rollback:** the rollback record now reaches the disk *before* the system changes; if OptimaX crashes in the middle of a change (a crash, a blue screen, a power cut), it reverts what had already changed on the next start and offers to roll back the unfinished batch (some changes used to stay in the system without a record). An item is applied entirely or not at all: if an error hits in the middle (no access to a registry key and so on), what that item had already changed is reverted at once and the batch goes on. The journal keeps a backup copy; a damaged file is set aside and the journal is restored from the copy (a damaged journal used to be silently replaced by an empty one). If the journal can't be written (disk full, antivirus), OptimaX stops and changes nothing. Before its first change OptimaX records every setting it may change, so even if the journal is lost, Backups → Original Windows settings finds OptimaX changes without a record and reverts them. A partial rollback no longer loses steps: what couldn't be reverted stays in the journal, marked, to retry or to revert with OptimaX-Rescue.cmd. Conflicting changes (such as Aggressive Turbo and Cool mode) are never applied together. Administrator rights are checked per change. Updates run only after a SHA-256 check (the GitHub digest and the release's `SHA256SUMS.txt` must agree) and a Windows digital signature check; a broken or foreign signature is never accepted, and a signed OptimaX only accepts updates from the same publisher; the file is stored where regular apps can't write and re-checked right before launch; PresentMon is checked the same way. **Precise measurements:** the FPS test does 3 or 5 runs and takes the median, drops an obviously bad run, and shows the run-to-run spread, 0.1% lows, stutters per minute and frame pacing; before/after shows each change ± the measurement error (95%, depending on the number of runs) and only calls it a confirmed gain when it exceeds the error; smart optimization measures 3 times before and after, uses medians and 0.1% lows, shows the error, and offers to remove performance changes with no proven effect. **Diagnosis and modes:** “Why does it lag?” classifies every second (CPU, GPU, memory, drive, overheating, power limit) and names the main limit with its share of time and advice; the in-game FPS test detects it automatically while recording frames. New Safe, Gaming, Low-end PC and Manual modes build the plan for your PC: hardware, the main limit (CPU tweaks are skipped on a GPU-bound PC, nothing that adds heat on an overheating one) and smart-optimization results (what hurt this PC is never offered); every left-out change shows why. **Checks:** new automated tests cover crashes and errors mid-change, unwritable and damaged journals, partial rollback, the settings snapshot, conflicts, admin rights, update tampering, checksum and signature policy, WinVerifyTrust on real Windows, FPS statistics (false better/worse on pure noise stays at ~5% each way), modes and bottleneck detection; `--selftest` of the built exe checks them too.

</details>

## [6.3.5] — 2026-10-25

### Виправлено

- **Залізо більше не показується як «Не визначено».** Раніше всі характеристики збиралися одним великим запитом PowerShell: якщо служба дисків Windows відповідала довго (часто на ПК з HDD чи USB-дисками), антивірус або політика компанії обмежували PowerShell чи WMI, увесь запит не вдавався — і процесор, пам'ять, відеокарта й диск ставали «Не визначено». Тепер запити розділено й виконуються одночасно, а все головне OptimaX додатково читає напряму з Windows — з таблиць SMBIOS, реєстру й драйверів пристроїв — без PowerShell.
- **Правильні цифри заліза:**
  - частота процесора підписана як базова: Windows повідомляє саме її, а не частоту прискорення, тож «до 3,40 ГГц» для процесора з турбо 5,4 ГГц вводило в оману;
  - на ПК із двома процесорами (Xeon на платах X99 тощо) ядра й потоки рахуються для обох, а не лише для першого;
  - тип пам'яті визначається для LPDDR4/LPDDR5 і DDR2 (раніше поле лишалося порожнім, а частина кодів SMBIOS розпізнавалася неправильно);
  - частота пам'яті на старих BIOS більше не показується вдвічі меншою (1600 замість 3200 МГц) — і перевірка збірки не радить увімкнути XMP, який уже ввімкнено;
  - обсяг відеопам'яті береться з драйвера саме цієї відеокарти, а не обрізається до 4 ГБ; невеликий обсяг показується в МБ, а не як «0 ГБ»;
  - тип системного диска (SSD чи HDD) визначається, навіть коли Windows його не повідомляє; шина показується назвою (SATA, NVMe, USB), а не числом; невідомий стан диска більше не вважається несправністю;
  - назва Windows без «Майкрософт», а замість «To be filled by O.E.M.» — виробник материнської плати;
  - коли щось справді не вдалося визначити, програма не показує «0 ГБ», «? МГц» чи «модулів: 0» і не робить за такими даними висновків у перевірці збірки.
- **Повідомлення про нову версію знову з'являється.**
  - Перевірка оновлень більше не чекає на аналіз заліза (якщо аналіз не вдавався, вона не відбувалася зовсім) і виконується під час запуску та кожні 6 годин, а не раз на 20 годин — програма часто тижнями працює в треї.
  - Невдала перевірка (немає інтернету) більше не відкладає наступну на 20 годин, а ручна перевірка в такому разі не пише «У вас найновіша версія».
  - Знайдена версія запам'ятовується: після перезапуску банер не зникає.
  - Про нову версію сповіщає спливаюче повідомлення — у вікні або в треї (натискання відкриває OptimaX), а в бічному меню на кожній сторінці з'являється кнопка «Оновити до …», навіть коли головну сторінку займає інший банер.
  - Кнопка «Пропустити» стала «Пізніше» й ховає повідомлення на добу, а не назавжди.
  - Якщо GitHub API недоступний (ліміт запитів на спільну IP-адресу провайдера) або Python не довіряє сертифікату, OptimaX перевіряє сторінку релізу напряму чи через системний завантажувач Windows; так само докачується й саме оновлення.

<details>
<summary>English</summary>

**Fixed: hardware no longer shows up as “Unknown”.** All specs used to come from one big PowerShell query: if the Windows storage service was slow to answer (common on PCs with HDDs or USB drives), or an antivirus or company policy restricted PowerShell or WMI, the whole query failed and the CPU, memory, graphics card and drive all became “Unknown”. The queries are now split and run in parallel, and OptimaX also reads everything important straight from Windows — SMBIOS tables, the registry and device drivers — without PowerShell. **Correct hardware numbers:** the CPU clock is labelled as the base clock (that's what Windows reports, so “up to 3.40 GHz” for a CPU that boosts to 5.4 GHz was misleading); dual-CPU systems (X99 Xeon boards and the like) count cores and threads of both CPUs; LPDDR4/LPDDR5 and DDR2 memory types are recognised (the field used to be empty, and some SMBIOS codes were mapped wrong); memory speed on older BIOSes is no longer shown at half (1600 instead of 3200 MHz), so the build check no longer suggests enabling XMP that is already on; VRAM comes from that graphics card's own driver instead of being capped at 4 GB, and small amounts show in MB rather than “0 GB”; the system drive type (SSD or HDD) is detected even when Windows doesn't report it, the bus is shown by name (SATA, NVMe, USB) instead of a number, and an unknown drive health is no longer treated as a fault; the Windows name drops the localised “Microsoft”, and “To be filled by O.E.M.” is replaced by the motherboard maker; when something really can't be detected, the app no longer shows “0 GB”, “? MHz” or “0 modules” or draws build-check conclusions from it. **The new version notice shows up again:** the update check no longer waits for the hardware analysis (if that failed, the check never ran) and runs at startup and every 6 hours instead of once per 20 hours, since the app often lives in the tray for weeks; a failed check (no internet) no longer postpones the next one by 20 hours, and a manual check no longer says “You have the latest version” when it failed; a found version is remembered, so the banner survives a restart; a pop-up notice appears in the window or the tray (clicking it opens OptimaX), and an “Update to …” button shows in the sidebar on every page even when another banner occupies the home page; “Skip” is now “Later” and hides the notice for a day instead of forever; when the GitHub API is unavailable (the request limit of a shared ISP address) or Python doesn't trust the certificate, OptimaX checks the release page directly or through the Windows downloader, and downloads the update itself the same way.

</details>

## [6.3.4] — 2026-10-22

Перша версія, у якій повна перевірка на справжній Windows (Server 2022 і 2025) проходить від початку до кінця: кожна оптимізація застосовується, перевіряється й відкочується поодинці і пакетом — через журнал програми та через `OptimaX-Rescue.cmd` — і система щоразу повертається точно в початковий стан.

### Виправлено

- **Відкат «Вимкнути гібернацію» більше не вмикає гібернацію, якщо до OptimaX вона була вимкнена.** Раніше після відкату на диску несподівано з'являвся файл hiberfil.sys на кілька гігабайтів, а на ПК без підтримки гібернації відкат завершувався помилкою.
- **Оптимізації NTFS** (оновлення часу доступу, короткі імена 8.3) тепер відкочуються до вашого точного початкового значення, а не до стандартного.
- **`OptimaX-Rescue.cmd`** записує кожен крок, який не вдалося повернути, у `failed.txt` поруч із собою: після аварійного відкату (зокрема в безпечному режимі) видно, що саме не повернулося.

<details>
<summary>English</summary>

The first version whose full check on real Windows (Server 2022 and 2025) runs from start to finish: every tweak is applied, verified and rolled back on its own and as a batch — via the program's journal and via `OptimaX-Rescue.cmd` — and the system returns exactly to its original state each time. **Fixed:** rolling back “Turn off hibernation” no longer turns hibernation on when it was off before OptimaX (a multi-GB hiberfil.sys used to appear after rollback, and on PCs without hibernation support the rollback failed). The NTFS tweaks (last access updates, 8.3 short names) now roll back to your exact original value instead of the default. `OptimaX-Rescue.cmd` writes every step it couldn't restore to `failed.txt` next to itself, so after an emergency rollback (including in Safe Mode) you can see what didn't go back.

</details>

## [6.3.3] — 2026-10-21

### Виправлено

- **Застосування змін могло «висіти» 20–40 хвилин на останньому кроці.** «Глибоке очищення сміття» запускало `DISM /StartComponentCleanup`, яке на ноутбуках із HDD триває до години, а обмеження часу для команд на Windows не спрацьовувало: програма чекала, доки DISM та його дочірні процеси закінчать самі. Кнопка «Зупинити» теж не могла їх перервати.
- Тепер довгі команди справді зупиняються після тайм-ауту або кнопкою «Зупинити» — разом з усіма дочірніми процесами.
- «Глибоке очищення сміття» займає до хвилини: кеш оновлень Windows, Edge і тимчасові файли. Прибирання старих копій оновлень (WinSxS) — окрема дія «Прибрати старі копії оновлень» у розділі «Очищення», з прогресом і кнопкою «Зупинити». Очищення більше не відкриває вікно Microsoft Store (wsreset) і не видаляє Prefetch, за яким Windows швидше запускає програми.

<details>
<summary>English</summary>

**Fixed:** applying changes could sit on the last step for 20–40 minutes. “Deep junk cleanup” ran `DISM /StartComponentCleanup`, which takes up to an hour on laptops with an HDD, and command timeouts didn't work on Windows: the program waited until DISM and its child processes finished by themselves, and Stop couldn't interrupt them. Long commands now really stop on timeout or Stop, together with all their child processes. Deep junk cleanup takes up to a minute (Windows Update and Edge caches, temporary files); removing old update copies (WinSxS) is a separate “Remove old update copies” action under Cleanup, with progress and Stop. The cleanup no longer opens the Microsoft Store window (wsreset) and no longer deletes Prefetch, which Windows uses to start programs faster.

</details>

## [6.3.2] — 2026-10-21

Перевірка безпеки всього каталогу оптимізацій. Готові профілі й майстер більше не роблять нічого, що важко відкотити або що ламає звичні речі.

### Виправлено

- **Майстер і профіль «Full» більше не вимикають Windows Defender і не видаляють OneDrive.** Зі стороннім антивірусом Defender і так сам переходить у пасивний режим, а вимкнений політикою лишив би ПК без захисту, якщо той антивірус видалити. Видалення OneDrive робило недоступними файли, які зберігаються лише в хмарі. Обидва пункти лишилися в експертному меню з червоним попередженням.
- **«Скинути DNS і Winsock» прибрано з усіх профілів:** `netsh int ip reset` стирає статичну IP-адресу, ручні DNS і ламає частину VPN. Тепер лише вручну.
- **Оптимізація файлу підкачки більше не вмикає його очищення під час кожного вимкнення** — через це вимкнення й перезавантаження ставали повільними.
- **MSI Mode** показує лише відеокарти, мережу й звук. Контролери дисків (SATA, NVMe) і USB прибрано: змінений режим переривань на них міг зробити Windows такою, що не завантажується, або вимкнути USB-клавіатуру й мишу.
- **Ноутбуки:** блокування схеми живлення на ноутбуках не застосовується (заважало економії батареї); профіль «Ноутбук» більше не вимикає прискорення вказівника (тачпад ставав незручним); завдання, яке налаштовує мобільний інтернет LTE, більше не вимикається.
- Примусовий HPET прибрано з профілю «Full»: на сучасних ПК він зазвичай знижує FPS.
- Мережеві оптимізації більше не викликають команди `chimney` і `netdma`, яких у Windows 10 і 11 уже немає.
- **Після відновлення системи** сторож налаштувань більше не пропонує першим ділом «Застосувати знову»: якщо не діє більшість змін, він пояснює, що це схоже на відновлення системи, і пропонує забути ці записи журналу, не чіпаючи систему.
- **Автоматичне виправлення:** якщо раніше застосували очищення файлу підкачки або вимкнення завдання LTE, OptimaX під час запуску повертає їх до ваших початкових значень (разом зі службами з 6.3.1).

<details>
<summary>English</summary>

A safety review of the whole tweak catalogue: ready-made profiles and the wizard no longer do anything that is hard to roll back or breaks everyday things. **Fixed:** the wizard and the Full profile no longer turn off Windows Defender or remove OneDrive (with another antivirus Defender goes passive by itself; a policy-disabled Defender would leave the PC unprotected if that antivirus is removed; removing OneDrive made cloud-only files unavailable) — both stay in the expert menu with a red warning. “Reset DNS and Winsock” is no longer in any profile: `netsh int ip reset` wipes static IP and manual DNS settings and breaks some VPNs. The page file optimization no longer clears the page file at every shutdown, which made shutdowns and restarts slow. MSI Mode lists only graphics, network and audio devices: storage (SATA, NVMe) and USB controllers are gone, since a changed interrupt mode there could leave Windows unbootable or disable USB keyboards and mice. Laptops: the power plan lock no longer applies (it got in the way of battery saver), the Laptop profile no longer turns off pointer acceleration (it made touchpads awkward), and the LTE provisioning task is no longer disabled. Forced HPET is out of the Full profile, as it usually lowers FPS on modern PCs. Network tweaks no longer call the `chimney` and `netdma` options that Windows 10 and 11 no longer have. After a System Restore the settings guard no longer leads with “Re-apply”: when most changes are no longer in effect it explains this looks like a restore and offers to forget those journal records without touching the system. If you applied page file clearing or the LTE task change earlier, OptimaX restores your original values on start (together with the 6.3.1 service fix).

</details>

## [6.3.1] — 2026-10-21

### Виправлено

- **Клавіатура, клавіші Fn або тачпад могли перестати працювати на ноутбуках** після оптимізації «Вимкнути зайві служби». У 6.3 вона переводила в ручний запуск *усі* служби з автозапуском, які не працювали в мить застосування, — серед них бувають службові програми виробника ноутбука. Тепер оптимізація вимикає лише фіксований список служб Windows (телеметрія, звіти про помилки, факс, демо-режим, офлайн-карти, віддалений реєстр, геолокація, гаманець тощо).
- **Автоматичне виправлення:** якщо цю оптимізацію застосували у 6.3, OptimaX 6.3.1 під час першого запуску сам повертає зачепленим службам їхній початковий тип запуску з журналу змін і просить перезавантажити ПК. Решта ваших оптимізацій лишається.
- Оптимізація більше не вимикає «Спільний доступ до інтернету» (SharedAccess): без нього не працює мобільна точка доступу.

<details>
<summary>English</summary>

**Fixed:** the keyboard, Fn keys or touchpad could stop working on laptops after the “Turn off unneeded services” optimization. In 6.3 it switched *every* automatic service that wasn't running at that moment to manual start, which can include laptop maker services. It now turns off only a fixed list of Windows services (telemetry, error reporting, fax, retail demo, offline maps, remote registry, location, wallet and so on). If you applied it in 6.3, OptimaX 6.3.1 restores the original start type of the affected services from the change journal on first start and asks you to restart; your other optimizations stay. The optimization no longer turns off Internet Connection Sharing (SharedAccess), which Mobile hotspot needs.

</details>

## [6.3] — 2026-10-21

### Нове

- **Розумна оптимізація.** Заміри FPS до і після (GPU-тест OptimaX або ваша гра через PresentMon); залишається лише те, що допомогло, а шкідливу зміну програма знаходить половинним поділом і прибирає. Режим «Перевірити мої зміни» для вже застосованого. Продовжує роботу після перезавантаження.
- **Аварійний відкат.** Після змін OptimaX три дні стежить за синіми екранами, аварійними перезавантаженнями й збоями відеодрайвера і пропонує відкотити саме останній пакет.
- **OptimaX-Rescue.cmd** повертає зміни без програми, також із безпечного режиму; ярлик «OptimaX — аварійний відкат» у меню «Пуск». Без меню: `/last` або `/all`.
- **Картка результату** для соцмереж і форумів: FPS до/після, завантаження, процеси, пам'ять, служби, пінг, заблокована реклама.
- **Самоперевірка** `--selftest` / `--selftest-ui` — для зібраного exe і CI.
- **CI на справжній Windows:** кожен твік застосовується, перевіряється й відкочується на Windows Server 2022 і 2025; збірка інсталятора й портативної версії, тихе встановлення й видалення; реліз за тегом.

### Виправлено

- Відкат кількох змін, застосованих у ту саму секунду, тепер завжди йде від новішої до старішої: значення, яке змінили два твіки, повертається до початкового, а не до проміжного. Стосувалося відкату з журналу, пробного режиму, «змін між тестами FPS» і Rescue-файлу.
- Rescue-файл більше не рахує збоєм видалення, яке не знайшло що видаляти.
- Запускач Rescue повертає правильний код виходу.
- Попередній перегляд картки результату показує всю картку.
- Звіт для форуму показує лише ім'я файлу гри, без шляху з іменем користувача Windows.
- Зібрана програма падала одразу після запуску (код 0xC000041D) — через реєстрацію гарячих клавіш на вікні. Тепер клавіші працюють в окремому потоці.
- Інсталятор відмовлявся ставитися на Windows 10 старші за 1903. Тепер підходить будь-яка 64-бітна Windows 10 і 11; на збірках, старших за 1809, інсталятор попереджає й дає вибір. Збірка тепер бере PyQt6 не новіший за 6.12: Qt 6.13+ уже не працює на Windows 10. Параметри, яких немає у вашій збірці Windows (планування GPU і вимкнення зарезервованого сховища — з 2004, схема «Максимальна продуктивність» — з 1803), позначаються недоступними.

<details>
<summary>English</summary>

**New:** smart optimization (before/after FPS measurements, keeps what helps, finds a harmful change by halving, resumes after a restart, “Check my changes”); emergency rollback with crash watch for three days after changes; OptimaX-Rescue.cmd that rolls back without the program, also from Safe Mode, plus a Start menu shortcut and `/last` / `/all` switches; a result card for social networks; `--selftest` / `--selftest-ui`; CI that applies, verifies and rolls back every tweak on Windows Server 2022 and 2025, builds the installer and portable version, tests silent install/uninstall and publishes releases from tags.

**Fixed:** rolling back several changes applied within the same second now always goes newest to oldest, so a value changed by two tweaks returns to its original state (journal rollback, trial mode, “changes between FPS tests” and the Rescue file); the Rescue file no longer counts a delete that found nothing to delete as a failure; the Rescue launcher returns the right exit code; the result card preview shows the whole card; the forum report shows only the game's file name, without a path containing the Windows user name. The built program no longer crashes right after start (0xC000041D, hotkey registration on the window; hotkeys now run in their own thread). The installer no longer refuses Windows 10 older than 1903: any 64-bit Windows 10 or 11 is accepted, builds older than 1809 get a warning and a choice, and settings your Windows build doesn't have (GPU scheduling and turning off reserved storage need 2004, the Ultimate Performance plan needs 1803) are shown as unavailable.

</details>

## 6.2

### Нове

- **GPU-тест OptimaX** — власна 3D-сцена з балами, 1% low і порівнянням «до/після» (1080p, 1440p, 4K) та **стрес-тест** 5–60 хв із покадровою перевіркою стабільності й датчиками.
- Інші бенчмарки в один клік: FurMark 2 з автоматичним результатом, Unigine Superposition, Cinebench R23, OCCT, CrystalDiskMark, 3DMark.
- **Блок реклами як Pi-hole:** власний DNS-фільтр на ПК зі статистикою, журналом запитів, 13 списками, DNS-over-HTTPS і захистом домашньої мережі; **легкий режим** — AdGuard DNS чи Control D в один клік.

<details>
<summary>English</summary>

**New:** the OptimaX GPU test (own 3D scene, score, 1% low, before/after at 1080p, 1440p, 4K) and a 5–60 minute stress test with frame-exact stability checks and sensors; one-click third-party benchmarks (FurMark 2 with an automatic result, Unigine Superposition, Cinebench R23, OCCT, CrystalDiskMark, 3DMark); a Pi-hole-style ad blocker on the PC with statistics, query log, 13 lists, DNS-over-HTTPS and home network protection, plus a light mode with AdGuard DNS or Control D.

</details>

## 6.1

### Нове

- Повноцінна програма для Windows: **інсталятор** (Inno Setup) українською, російською й англійською, меню «Пуск», запис у «Програмах», автозапуск у трей.
- **Видалення** з вибором: повернути всі зміни чи залишити; прибирання задач планувальника.
- Одна копія програми, **оновлення** з GitHub Releases, портативна версія, підпис коду, маніфести winget.

<details>
<summary>English</summary>

**New:** a full Windows app: an installer (Inno Setup) in Ukrainian, Russian and English, Start menu, Apps entry, autostart to the tray; uninstall with a choice to roll back all changes or keep them, and cleanup of scheduled tasks; single instance, updates from GitHub Releases, a portable version, code signing, winget manifests.

</details>

## 6.0

### Нове

- Велике оновлення каталогу: 46 нових оптимізацій і функцій.

<details>
<summary>English</summary>

**New:** a big catalogue update with 46 new optimizations and features.

</details>

[6.8]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.8
[6.7]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.7
[6.6]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.6
[6.5]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.5
[6.4.3]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.4.3
[6.4.2]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.4.2
[6.4.1]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.4.1
[6.4]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.4
[6.3.5]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3.5
[6.3.4]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3.4
[6.3.3]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3.3
[6.3.2]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3.2
[6.3.1]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3.1
[6.3]: https://github.com/hatogg/OptimaX-by-X44TO/releases/tag/v6.3
