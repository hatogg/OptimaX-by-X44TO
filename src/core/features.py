"""
OptimaX — функції поверх ядра: налаштування програми, режим гри, список ігор, фоновий чистильник
пам'яті, автозавантаження, автозапуск із треєм, експорт/імпорт, майстер із питаннями.
"""
from __future__ import annotations

import json
import ntpath
import os
import subprocess
import sys
import threading
import time

import engine as E
from i18n import tr, CONFIG_PATH

# ───────────────────────── налаштування програми ─────────────────────────
DEFAULTS = {
    "language": None,
    "close_to_tray": True,
    "tray_hint_shown": False,
    "games": [],  # [{path, prio, dgpu, fso, boost, cores}]
    "booster": {"services": True, "kill": True, "purge": True, "power": True, "timer": True, "auto": True,
                "dnd": True, "balance": True, "profile": "custom", "found": False, "balance_always": False,
                "bg_low": True, "winkey": False, "wu_hold": False},
    "booster_state": None,
    "booster_left": None,  # 7.9: що режим гри не зміг повернути (powercfg чи служба відмовили) — спробує ще
    "wu_hours": None,  # 7.8: період активності Windows Update, який записав режим гри (wuhold.py)
    "hz_warned": {},  # 7.8: коли востаннє попереджали про знижену частоту екрана {екран: ts} (display.py)
    "games_prio_all": False,  # 7.4: високий пріоритет усім іграм — через IFEO, у журналі
    "games_prio_done": [],  # 7.4: exe, яким пріоритет поставила сама синхронізація (відкат користувача — не вертаємо)
    "cleaner": {"enabled": False, "standby_mb": 1024, "free_mb": 1024},
    "autostart_anywhere": False,  # 7.9: задача автозапуску вже без типових обмежень schtasks (fix_autostart)
    "snapshot": None,  # заміри «до»
    "first_run": True,
    "guard": {"enabled": True},
    "guard_state": None,  # {ts, os, reverted}
    "trial": None,  # {ids, ts, boot}
    "schedule": {"enabled": False, "day": 6, "hour": 12},
    "maint_last": None,
    "hotkeys": True,
    "refresh_power": {"enabled": False, "battery_hz": 60},
    "refresh_user_hz": None,  # 7.9 (аудит): ваша частота екрана до першого перемикання (power.py)
    "charge_limit": None,  # {method, pct}
    "fps_tests": {},  # {exe: {before, after}}
    "diag_last": None,
    "net": {},
    # channel: stable | beta (7.2; інше значення updater.channel() вважає stable)
    "updates": {"auto": True, "last_check": 0, "last_try": 0, "latest": None, "snooze": None, "notified": None,
                "channel": "stable"},
    "bench": [],  # результати тестів відеокарти
    "bench_gpu": "auto",  # на якій карті малює GPU-тест: auto (висока продуктивність) або ключ карти (gpuselect.py)
    "adblock": {"mode": "off", "light": None},  # off | filter | light
    "safety": None,  # останній пакет змін для перевірки стабільності {ts, ids, kind, boot, checked}
    "smart": None,  # незавершена розумна оптимізація (продовжується після перезавантаження)
    "smart_last": None,  # підсумок останньої розумної оптимізації
    "mem_check": None,  # 7.10: заміри «до» нової пам'яті чи XMP {ts, ram: [МГц, планок], runs}
    "first_skip": [],  # 7.10: «Спершу головне» — знахідки, які людина вирішила не виправляти (їх id)
    "smart_pref": {"provider": "gpu", "game": None},
    "tweak_evidence": {},  # що розумна оптимізація довела на цьому ПК: {id: {harm, solo, pack, none, ts}}
    "opt_mode": None,  # останній вибраний режим оптимізації
    "mining": {"auto": False, "last_scan": 0, "profiles": {}, "gl_driver": "d3d12", "seen": [], "check": True,
               "auto_exes": {}},  # 7.8: {шлях у нижньому регістрі (до аудиту — ім'я exe): шлях} — ігри, побачені
                                  # запущеними на весь екран (mining.remember_seen)
    "shader_state": {},  # Shader Cache Manager: драйвер, з яким кеш перевіряли востаннє
    "game_exes": None,  # {ts, names}: exe ігор зі Steam / Epic / GOG / Ubisoft — для автоматичного режиму гри
    "library": {"fps": True, "boost": True},  # бібліотека ігор: {ts, games, fps, boost}
    "play": {},  # сесії ігор: {sessions: [{exe, name, start, last, end, lost}], totals: {exe: секунд}}
    "game_fps": {},  # історія FPS по іграх: {exe: [{ts, avg, low1, low01, stutters_pm, smooth}]}
    "crash_last": None,  # останній розбір «Чому впав комп?»
    "health_last": None,  # остання перевірка «Здоров'я ПК» (healthcheck.py)
    "ac_last": None,  # 7.5: остання перевірка «Готовність до античитів» (acready.py)
    "share_results": None,  # 7.6: згода на анонімні результати тестів (telemetry.py): None — ще не питали
    "hid_fix": {},  # 7.9: виправлення «Неправильно визначило?»: {«vid:pid»: {kind, vendor, name}} (mice.fixes)
    "gameready_last": None,  # 7.6: остання перевірка «Готовність до ігор» (gameready.py)
    "ult_plan": "",  # 7.5.1: GUID схеми «Максимальна продуктивність», яку створив режим гри (щоб не плодити копії)
    "crash_seen": 0,  # час останнього аварійного перезавантаження, про яке вже розповіли
    "phone": {},  # монітор на телефоні: {enabled, token, port}
    "sensor_view": "meters",  # 7.7: «Датчики» — шкали (meters) чи таблиця (table)
    # «Чому зависає?» (freezecatch.py): ловець увімкнено, глибокий запис WPR, останній показаний фриз, час «Очистити»
    "freeze": {"enabled": False, "deep": False, "seen": 0, "cleared": 0},
    "seen_version": None,  # версія, для якої вже показано «Що нового»
    "simple_ui": False,  # простий вигляд
    "onboarded": False,  # 7.8: знайомство на першому запуску пройдено чи пропущено
    "disclaimer_ok": False,  # плашку про відповідальність на головній закрито («Зрозуміло»)
    "purpose": "",  # 7.8: для чого ПК (знайомство): games | work | mix; "" — не питали
    "theme": "dark",  # тема інтерфейсу: system (як у Windows) | dark | light
    "motion": True,  # плавні анімації
    "splash": True,  # заставка під час запуску
    "snow": True,  # 7.5.2: легкий сніг у вікні взимку (грудень — лютий)
    "ui_scale": 100,  # 7.6: масштаб інтерфейсу відносно масштабу Windows, % (100 — як у Windows)
    "auto_gpu_pref": "",  # 7.5.3: exe, якому OptimaX уже сама виставила «Високу продуктивність» (ноутбук, 2 карти)
    "rail_pinned": False,  # бічне меню закріплене розгорнутим (інакше розгортається при наведенні)
    "gpu_probe": None,  # що бачать DirectX і Vulkan (gpuinfo.probe)
    "hwc_last": {},  # Hardware Center: останній результат кожного тесту {test: result} (hwtests.result)
    "hwc_hist": [],  # Hardware Center: історія результатів (без рядів для графіків)
    "hwc_reports": [],  # Hardware Center: збережені звіти {path, ts, status, title}
    "pm_sessions": [],  # фонові процеси під час ігор (procmon.analyze), останні 20
    "bg_rules": {},  # 7.9: «Тихіший фон» по іграх (bgrules.py): {exe гри: {програма: low | keep}}
    "sound_mode": {},  # «Звук»: {пристрій: місце модуля, яке спрацювало} (soundengine.MODES)
    "sound_skip": [],  # 7.9: звукові пристрої, які «Звук» сам не підхоплює: відкотили вручну чи драйвер не пустив
    "sound": {},  # 7.9: сторінка «Звук» (soundcfg.clean): еквалайзер, мікрофон
    "stutters": [],  # 7.10: фризи ігор і що було тієї секунди (stutters.py), останні 20
    "game_reports": [],  # 7.9: звіти після гри (gamereport.py), останні 20
    "pm_auto": True,  # записувати фон під час ігор із бібліотеки
    "overlay": {"enabled": False, "mode": "standard", "corner": "tl", "size": 100, "opacity": 85, "hotkey": 0,
                "white": [], "black": [], "auto": True, "ping": False},  # FPS-оверлей (overlay.py); 7.8: ping
    "overlay_sessions": [],  # записані сесії оверлея: {path, game, ts, stats, diag}
    # 7.8: ховати оверлей над грою із суворим античитом (anticheat.py). Оверлей — звичайне вікно + ETW PresentMon,
    # у гру нічого не вбудовує, тож за замовчуванням працює й там
    "ac_cautious_overlay": False,
    "diag_hist": [],  # історія «Чому лагає?»: що обмежувало FPS і на якій карті малювала гра
    # кулери й андервольт відеокарти (gputune.py): профіль, заводські значення до першої зміни {ключ карти: знімок},
    # чи застосовано зараз, позначка «перевіряється» (pending) і «застосовувати під час запуску». 6.15 — тестовий
    # режим: поки enabled не ввімкнули самі, бібліотеки драйвера (NVML, ADLX) навіть не завантажуються
    "gpu_tune": {"profile": None, "orig": {}, "active": False, "on_start": False, "enabled": False},
    # профілі ігор (gameprof.py): {ключ гри бібліотеки: {enabled, power, gpu, prio, boost}} і проміжки, коли профіль
    # був активний (для історії FPS). Стан сесії для відновлення після аварії — не тут, а в захищеній папці
    "game_profiles": {},
    "game_profile_hist": {},
    # 7.6: «Еко» для роботи від зарядної станції чи ДБЖ (ecomode.py): налаштування й що повертати поза журналом
    # (ліміт відеокарти, частота екрана); сам стан «увімкнено» — запис журналу ECO_ID
    "eco": {"cpu_max": 70, "turbo_off": True, "gpu_limit": True, "gpu_pct": 70, "pause_bg": True, "hz60": False,
            "auto": False},
    "eco_state": None,
}


# 7.2.2: форма записів словників і списків, які читають у багатьох місцях (сторінки, звіт, картка результату) без
# власної перевірки: запис не тієї форми відкидається під час завантаження
_ENTRY = {"fps_tests": dict, "tweak_evidence": dict, "hwc_last": dict, "game_profiles": dict, "bg_rules": dict,
          "game_fps": list, "game_profile_hist": list}
_ITEMS = ("games", "bench", "hwc_hist", "hwc_reports", "pm_sessions", "overlay_sessions", "diag_hist",
          "game_reports", "stutters")


# 7.8 (аудит): значення з типовим None, які читачі вживають як словник. Будь-що інше (список, рядок, число) з
# підкинутого чи зіпсованого settings.json валило фоновий такт, головну сторінку, банер оновлення.
DICT_OR_NONE = {"booster_state", "booster_left", "snapshot", "guard_state", "trial", "maint_last", "charge_limit", "diag_last",
                "safety", "smart", "smart_last", "game_exes", "crash_last", "health_last", "ac_last", "gameready_last",
                "gpu_probe", "eco_state", "mem_check"}


# 7.9 (аудит 2): час, який приймає localtime() і на Windows (там від'ємний чи після 3000 року — виняток)
TS_MAX = 32_000_000_000


def is_num(v, lo: float = -1e12, hi: float = 1e12) -> bool:
    """Справжнє число в межах (не bool, не nan / inf)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def _ts(v) -> bool:
    return is_num(v, 0, TS_MAX)


# 7.9 (аудит 2): форма збережених результатів перевірок, які сторінки читають як є: список на місці словника чи рядок
# на місці числа не давав відкрити сторінку, доки перевірку не повторять. Опис: перевірка (функція), тип, [елемент]
# чи {поле: опис}; «поле!» — обов'язкове, None і відсутність решти — гаразд. Не та форма — результату немов немає,
# перевірку можна запустити знову. Описано лише поля, на яких сторінки падали.
_PAIR = lambda v: isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and isinstance(v[1], dict)  # noqa: E731
_CARD = {"name": str, "ven": is_num, "dev": is_num, "sub": is_num, "vram_mb": is_num, "shared_mb": is_num,
         "outputs": is_num, "driver": str}
_FORM = {
    "health_last": {"score": is_num, "checks!": [{"id!": str, "st!": str, "head!": _PAIR, "det": [_PAIR],
                                                  "fixes": [str], "opens": list}], "facts": {"ps": dict}},
    "crash_last": {"incidents": [{"ts!": _ts, "kind!": str, "code": is_num, "advice": [str], "game": str,
                                  "game_exe": str, "name": str, "events": list}],
                   "gpu": {"n": is_num, "last": _ts}, "whea": {"n": is_num, "last": _ts}, "memtest": dict,
                   "dumps": list},
    "gpu_probe": {"dxgi": [_CARD], "vulkan": [_CARD]},
}
_NET = {"dns": [{"id!": str, "name!": str, "ips!": [str], "ms": is_num, "ok": is_num}],
        "ping": [{"avg": is_num, "min": is_num, "jitter": is_num, "loss": is_num}],
        "bb": {"idle": is_num, "loaded": is_num, "increase": is_num, "mbps": is_num, "grade": str}}
_BENCH_NUM = ("avg", "low1", "low01", "min", "score", "dur", "drop", "temp_max", "power_max", "clock_avg")
_FPS_NUM = ("avg", "low1", "low01", "stutters_pm", "smooth", "game_avg", "click_ms")


def _fits(v, form) -> bool:
    if isinstance(form, dict):
        return isinstance(v, dict) and all(
            _fits(v[n], f) if v.get(n) is not None else not name.endswith("!")
            for name, f in form.items() for n in (name.rstrip("!"),))
    if isinstance(form, list):
        return isinstance(v, list) and all(_fits(x, form[0]) for x in v)
    return isinstance(v, form) if isinstance(form, type) else form(v)


def _numbers(row: dict, fields) -> dict:
    """Запис історії без показників, які не є числами, — сам запис лишається."""
    return {k: v for k, v in row.items() if k not in fields or v is None or is_num(v)}


def _strings(v) -> list:
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


def _shape(k: str, v):
    if k in DICT_OR_NONE and v is not None and not isinstance(v, dict):
        return None
    if k in DICT_OR_NONE and isinstance(v, dict) and "ts" in v and not _ts(v["ts"]):
        return None  # час — лише числом (datetime.fromtimestamp на рядку валив сторінку)
    if k in _FORM and v is not None and not _fits(v, _FORM[k]):
        return None
    # 7.9 (аудит 2): id змін — лише рядки: список у guard_state.reverted не давав OptimaX запуститися взагалі
    if k == "guard_state" and v:
        v = dict(v, reverted=_strings(v.get("reverted")))
    if k in ("trial", "safety") and v and "ids" in v:
        v = dict(v, ids=_strings(v["ids"]))
    if k == "net" and isinstance(v, dict):
        v = {nk: nv for nk, nv in v.items() if nk not in _NET or _fits(nv, _NET[nk])}
    if k == "smart_pref" and isinstance(v, dict) and not isinstance(v.get("game"), str):
        v = dict(v, game=None)
    if k == "cleaner" and isinstance(v, dict):  # межі — ті самі, що в полях сторінки «Пам'ять»
        v = {ck: min(max(int(cv), 256), 65536) if ck in ("standby_mb", "free_mb") and is_num(cv) else cv
             for ck, cv in v.items()}
    if k == "snapshot" and isinstance(v, dict):  # метрики (час завантаження, процеси…) — лише числа
        v = {mk: mv for mk, mv in v.items()
             if mv is None or (isinstance(mv, (int, float)) and not isinstance(mv, bool)) or mk == "ts"}
    if k == "game_exes" and isinstance(v, dict):
        names = v.get("names")
        v = dict(v, names=[n for n in names if isinstance(n, str)] if isinstance(names, list) else [])
        if not isinstance(v.get("ts"), (int, float)) or isinstance(v.get("ts"), bool):
            v["ts"] = 0
    if k == "updates" and isinstance(v, dict) and not isinstance(v.get("snooze") or {}, dict):
        v = dict(v, snooze={})
    if k == "tweak_evidence" and isinstance(v, dict):  # {id: {лічильник: число}}
        v = {ek: {ck: cv for ck, cv in ev.items() if isinstance(cv, int) and not isinstance(cv, bool)}
             for ek, ev in v.items() if isinstance(ek, str) and isinstance(ev, dict)}
    if k in _ENTRY and isinstance(v, dict):
        v = {ek: ev for ek, ev in v.items() if isinstance(ev, _ENTRY[k])}
        if k == "fps_tests":  # {exe: {before, after}} — заміри лише словниками
            v = {ek: {rk: rv for rk, rv in ev.items() if rk not in ("before", "after") or isinstance(rv, dict)}
                 for ek, ev in v.items()}
        if k == "game_fps":
            v = {ek: [_numbers(r, _FPS_NUM) for r in ev if isinstance(r, dict) and _ts(r.get("ts", 0))]
                 for ek, ev in v.items()}
    elif k in _ITEMS and isinstance(v, list):
        v = [x for x in v if isinstance(x, dict) and (x.get("ts") is None or _ts(x["ts"]))]
        if k == "bench":
            v = [_numbers(x, _BENCH_NUM) for x in v]
        if k == "games":
            v = [x for x in v if isinstance(x.get("path"), str)]
        if k == "pm_sessions":
            v = [x for x in v if isinstance(x.get("game") or "", str)]
    return v


def _same_type(default, v) -> bool:
    """Чи можна взяти збережене значення замість типового. Типове None — будь-що (ці значення перевіряє той, хто
    читає); інакше — той самий тип (bool не плутаємо з int, int і float — взаємозамінні числа)."""
    if default is None:
        return True
    if isinstance(default, bool) or isinstance(v, bool):
        return isinstance(default, bool) and isinstance(v, bool)
    if isinstance(default, (int, float)):
        return is_num(v)  # 7.9 (аудит 2): без nan, inf і чисел, які не вміщаються у віджети
    return isinstance(v, type(default))


class Config:
    """settings.json. 6.14: запис — через .tmp із fsync, попередня версія лишається в .bak; пошкоджений файл
    (обірваний запис, вимкнення живлення) не скидає мовчки всі налаштування — беремо .tmp або .bak, а сам файл
    відкладаємо поруч. problem: None | "restored" (відновлено з копії) | "lost" (копії немає, типові значення)."""

    def __init__(self, path: str = CONFIG_PATH):
        self.path = path
        self.bak = path + ".bak"
        self.data = json.loads(json.dumps(DEFAULTS))
        self.problem = None
        self.save_error = None
        self.readonly = False  # 7.9 (аудит): процес обслуговування не пише поверх файлу запущеного вікна
        self._error_seen = None
        self._lock = threading.RLock()  # 6.15: записують і фонові потоки — один .tmp, тож по черзі
        saved = self._load()
        for k, v in (saved or {}).items():
            if not isinstance(k, str):
                continue
            v = _shape(k, v)
            d = self.data.get(k)
            if isinstance(v, dict) and isinstance(d, dict):
                # те саме для відомих полів усередині (overlay.hotkey: [1] валив OptimaX під час запуску)
                d.update({sk: sv for sk, sv in v.items() if sk not in d or _same_type(d[sk], sv)})
            elif not _same_type(d, v):
                # 7.2.2: значення не того типу (settings.json пише будь-яка програма користувача, або файл зіпсовано) —
                # лишаємо типове. Раніше, наприклад, "play": [1] валив OptimaX ще до появи вікна
                continue
            else:
                self.data[k] = v

    @staticmethod
    def _read(p: str) -> dict:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict):
            raise ValueError("not an OptimaX settings file")
        return d

    def _load(self):
        if not os.path.exists(self.path):
            # першого запуску немає й копій; аварія між кроками запису — новіша версія в .tmp, інакше .bak
            for p in (self.path + ".tmp", self.bak):
                try:
                    d = self._read(p)
                except Exception:
                    continue
                self.problem = "restored"
                return d
            return None
        for i in range(5):
            try:
                return self._read(self.path)
            except OSError:
                # аудит 7.9: файл на мить заблокований (антивірус, резервне копіювання) — це не пошкодження. Раніше
                # замість нього одразу бралася старіша копія .bak, і останні налаштування губилися (як у журналі, 6.17)
                time.sleep(0.1 * (i + 1))
            except Exception:  # зіпсований вміст — нижче беремо копію
                break
        try:  # пошкоджений файл не перезаписуємо типовими значеннями — відкладаємо, щоб його можна було дослідити
            os.replace(self.path, f"{self.path}.corrupt-{int(time.time())}")
        except OSError:
            pass
        for p in (self.path + ".tmp", self.bak):
            try:
                d = self._read(p)
            except Exception:
                continue
            self.problem = "restored"
            return d
        self.problem = "lost"
        return None

    @property
    def lock(self):
        """7.8 (аудит): для «прочитати — змінити — записати» з кількох потоків (with CFG.lock: …), інакше одна зі
        змін губилася."""
        return self._lock

    def merge(self, key: str, fields: dict) -> dict:
        """7.8 (аудит): змінити кілька полів словника-налаштування атомарно (CFG["library"], CFG["mining"]…): інші
        потоки, що теж пишуть цей словник, не перезапишуть зміну своєю старою копією."""
        with self._lock:
            cur = self.data.get(key)
            new = dict(cur if isinstance(cur, dict) else {}, **fields)
            self[key] = new
            return new

    def __getitem__(self, k):
        return self.data.get(k)

    def __setitem__(self, k, v):
        with self._lock:
            self.data[k] = v
            self.save(skip_same=True)

    def save(self, skip_same: bool = False) -> bool:
        """6.15: по черзі (блокування) і зі знімка. Раніше два потоки, що зберігали одночасно, ділили один .tmp: один
        переносив його на місце, а другий уже не знаходив свого — і користувач бачив «Не вдається зберегти
        налаштування»; запис із відступами (повільний, на Python) ще й міг зловити зміну словника посеред обходу."""
        with self._lock:
            if self.readonly:
                return True
            try:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                text = json.dumps(self.data, ensure_ascii=False)  # одним кроком, до повільного запису
                # 7.1.1: те саме, що вже записано, не переписуємо (запис з fsync — у потоці інтерфейсу). Порівнюємо
                # зі знімком на диску, а не старе значення з новим: списки й словники часто змінюють на місці
                if skip_same and text == getattr(self, "_saved_text", None) and os.path.exists(self.path):
                    self.save_error = None  # на диску саме це — попередня невдача вже нічого не означає
                    return True
                # 7.3: OptimaX працює з правами адміністратора, а папку налаштувань може підмінити будь-яка програма
                # користувача: посилання на місці папки чи файлу — і запис/перейменування пішли б у чужий файл
                if E.IS_WIN and any(E.SF.is_reparse(p) for p in (os.path.dirname(self.path), self.path,
                                                                self.path + ".tmp", self.bak)):
                    raise OSError("settings folder is a link")
                snap = json.loads(text)
                tmp = self.path + ".tmp"
                # 7.9 (аудит 2): як журнал — чужий .tmp прибираємо, а не дописуємо: жорстке посилання на його місці
                # is_reparse не бачить, і налаштування лягали б поверх чужого файлу. backslashreplace: половинка
                # символу в чиїйсь назві (\ud800) стає звичайним записом JSON, а не зриває кожне збереження
                with E.SF.remove_then_create(tmp, "w", encoding="utf-8", errors="backslashreplace") as f:
                    json.dump(snap, f, ensure_ascii=False, indent=1)
                    f.flush()
                    os.fsync(f.fileno())
                if os.path.exists(self.path):
                    try:  # попередня версія — у .bak (лише цілий файл: зіпсований не витісняє добру копію)
                        self._read(self.path)
                        os.replace(self.path, self.bak)
                    except (OSError, ValueError):
                        pass
                os.replace(tmp, self.path)
                self._saved_text = text
                self.save_error = None
                return True
            except Exception as e:  # noqa: BLE001 — налаштування не повинні валити програму, але й мовчати не мають
                self.save_error = f"{type(e).__name__}: {e}"
                return False

    def take_save_error(self):
        """Нова помилка запису, про яку ще не казали користувачу (None — немає)."""
        err = self.save_error
        if err and err != self._error_seen:
            self._error_seen = err
            return err
        if not err:
            self._error_seen = None
        return None


CFG = Config()

# ───────────────────────── режим гри ─────────────────────────
HEAVY_KEYS = ("services", "kill", "purge")  # важкі дії режиму гри — після завантаження гри, якщо він увімкнувся сам
DEFER_S = 60
PURGE_FREE_MB = 1024  # очищати standby, лише коли вільної пам'яті менше
WU_SERVICES_WATCH = ("wuauserv", "DoSvc", "BITS")  # 7.8: те саме, що wuhold.WU_SERVICES (без імпорту в такті)
WU_WATCH_S = 120
# 7.9: лише ті, що посеред гри справді беруть диск, мережу чи процесор. Друк, карти й звіти про помилки без роботи
# просто сплять, а зупинка SysMain сповільнювала завантаження гри з HDD
BOOST_SERVICES = ["WSearch", "DiagTrack", "BITS", "DoSvc", "wuauserv"]
# що дозволено запустити назад: і служби, які зупинила попередня версія (оновилися посеред гри чи після збою)
BOOST_SERVICES_BACK = BOOST_SERVICES + ["SysMain", "WerSvc", "Spooler", "MapsBroker"]
BOOST_KILL = ["OneDrive.exe", "MicrosoftEdgeUpdate.exe", "Widgets.exe", "WidgetService.exe",
              "PhoneExperienceHost.exe", "YourPhone.exe", "CompatTelRunner.exe", "SkypeApp.exe"]
ONEDRIVE_EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "OneDrive", "OneDrive.exe")


def onedrive_exe() -> str:
    """OneDrive користувача, інакше встановлений для всіх (Program Files); "" — не знайдено."""
    paths = [ONEDRIVE_EXE] + [os.path.join(d, "Microsoft OneDrive", "OneDrive.exe")
                              for d in E.SF.program_files_dirs()]
    return next((p for p in paths if os.path.exists(p)), "")


def service_running(name: str) -> bool:
    if not E.IS_WIN:
        return name in ("WSearch", "SysMain", "DiagTrack", "BITS", "Spooler")
    rc, out = E.run(f"sc query {name}", 8, ro=True)
    return rc == 0 and "RUNNING" in out.upper()


# Профілі режиму гри (Game Booster 2.0). Лише готові набори наявних перемикачів — нічого понад те, що режим гри вже
# вміє й повертає після гри. latency — усе, що зменшує затримку, плюс високий пріоритет процесу гри на час режиму;
# stable — рівний frametime без різких дій: фонові програми не закриваються, пріоритет гри не змінюється.
BOOST_PROFILES = {
    "latency": dict(power=True, services=True, kill=True, purge=True, timer=True, dnd=True, balance=True, prio=True,
                    bg_low=True),
    "stable": dict(power=True, services=True, kill=False, purge=True, timer=True, dnd=True, balance=True, prio=False,
                   bg_low=True),
}
BOOST_KEYS = ("power", "services", "kill", "purge", "timer", "dnd", "balance", "bg_low")
# 7.6: фон, якому на час гри знижуємо пріоритет до «нижче звичайного» (не закриваємо): браузери, лаунчери та їхні
# вбудовані браузери. Discord і програми запису навмисно не тут — голос і запис мають іти рівно
BG_LOW = ("chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "vivaldi.exe", "steamwebhelper.exe",
          "EpicGamesLauncher.exe", "EpicWebHelper.exe", "Battle.net.exe", "EADesktop.exe", "upc.exe",
          "UbisoftConnect.exe", "GalaxyClient.exe", "Spotify.exe", "Telegram.exe")
# 7.9: приглушуємо, лише коли гра вже працює: процес успадковує нижчий пріоритет від того, хто його запустив, тож гра,
# запущена з приглушеного лаунчера, сама йшла б із пріоритетом «нижче звичайного»
BG_LAUNCHERS = {"epicgameslauncher.exe", "epicwebhelper.exe", "battle.net.exe", "eadesktop.exe", "upc.exe",
                "ubisoftconnect.exe", "galaxyclient.exe"}
BG_WATCH_S = 60  # с: як часто шукати нових фонових програм посеред гри
BG_MAX = 300  # записів «кого приглушено» за гру
# 7.9: стрім — поки працює програма трансляції, браузери (джерела-браузери OBS, панелі чату й донатів) і месенджери
# не приглушуємо: інакше підвисали б оверлеї й чат стрімера. Лаунчери й Spotify — як і раніше
STREAM_APPS = {"obs64.exe", "obs32.exe", "streamlabs obs.exe", "streamlabs desktop.exe", "xsplit.core.exe",
               "tiktok live studio.exe", "prismlivestudio.exe", "meld studio.exe", "twitch studio.exe",
               "streamer.bot.exe", "chatterino.exe", "mixitup.exe"}
STREAM_KEEP = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "vivaldi.exe", "telegram.exe"}
BELOW_NORMAL = 0x4000
HIGH_PRIORITY = 0x80


def behind_game(widget) -> bool:
    """7.9 (аудит): вікно OptimaX відкрите за грою — живі показники й анімації лише забирали б у неї кадри. Гра — і та,
    для якої режим гри не вмикався (гра зі Steam поза «Моїми іграми»)."""
    win = widget.window()
    tracker = getattr(win, "tracker", None)
    return bool(BOOSTER.active or getattr(tracker, "active", None)) and not win.isActiveWindow()


# класи пріоритету Windows, які режим гри може повертати процесу: idle, below normal, normal, above normal, high.
# 7.1.1: без realtime (0x100) — клас береться з settings.json (пише будь-яка програма користувача), а realtime
# від імені адміністратора може «покласти» систему; режим гри сам ставить лише high
PRIORITY_CLASSES = (0x40, 0x4000, 0x20, 0x8000, 0x80)
# запис журналу схеми живлення профілів ігор (gameprof.py): поки він є, схему тримає профіль, і режим гри її не чіпає
PROFILE_POWER_ID = "gprof:power"
ECO_ID = "eco_mode"  # 7.6: запис журналу режиму «Еко» (ecomode.py)


UI_SCALES = (90, 100, 110, 125, 150)  # 7.6: «Масштаб інтерфейсу»; 100 — як у Windows


def ui_scale() -> int:
    """Масштаб інтерфейсу з налаштувань: лише значення зі списку (settings.json пише будь-яка програма)."""
    v = CFG["ui_scale"]
    return v if isinstance(v, int) and not isinstance(v, bool) and v in UI_SCALES else 100


def apply_ui_scale(env=None) -> None:
    """До створення QApplication: Qt множить масштаб Windows на QT_SCALE_FACTOR. Свій QT_SCALE_FACTOR користувача
    (змінна середовища) не перезаписуємо."""
    env = os.environ if env is None else env
    v = ui_scale()
    if v != 100 and "QT_SCALE_FACTOR" not in env:
        env["QT_SCALE_FACTOR"] = f"{v / 100:g}"


def eco_active() -> bool:
    """7.6: увімкнено «Еко» — схему живлення тримає воно: ні режим гри, ні профілі ігор її не перемикають."""
    return E.JOURNAL.has(ECO_ID)
# 7.2: режим гри вмикають кнопка, автоматичний режим, «Бібліотека» і профілі ігор — з різних фонових потоків. Дві
# одночасні спроби увімкнути перезаписували б стан одна одної (і з ним — що повертати), тож по черзі
_BOOST_LOCK = threading.RLock()


def _boost_locked(fn):
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        with _BOOST_LOCK:
            return fn(*a, **kw)
    return wrapper


# 7.9: ознаки заліза для режиму гри (main передає їх після аналізу; без них — дешево з реєстру)
HW_HINT: dict = {}


def note_hw(hw: dict) -> None:
    HW_HINT.clear()
    HW_HINT.update({k: bool((hw or {}).get(k)) for k in ("amd_cpu", "x3d", "laptop", "nvidia")})


def _ryzen() -> bool:
    if "amd_cpu" in HW_HINT:
        return HW_HINT["amd_cpu"]
    if not E.IS_WIN:
        return False
    try:
        import hwnative as HN
        name = HN.cpu_name()[0].lower()
    except Exception:  # noqa: BLE001
        return False
    return "amd" in name or "ryzen" in name


def boost_power_skip() -> str:
    """7.9: чому режим гри не вмикає «Максимальну продуктивність» (Ultimate Performance): "ryzen" — на AMD Ryzen
    вона забирає запас Precision Boost (та сама причина, чому оптимізація ultimate_power не в автоматичних планах
    на Ryzen і заблокована на X3D); "battery" — ноутбук від батареї; "laptop" — ноутбук від зарядки: процесор забирає
    вати у відеокарти (engine.LAPTOP_HARM), досить «Режиму живлення» Windows. "" — вмикати можна."""
    if _ryzen():
        return "ryzen"
    try:
        import power as PW
        if not PW.on_ac():
            return "battery"
    except Exception:  # noqa: BLE001 — стан живлення не прочитався: як настільний ПК
        pass
    return "laptop" if _laptop() else ""


def _laptop() -> bool:
    """7.9: ноутбук — за аналізом заліза, а до нього — за батареєю (ДБЖ не рахується)."""
    if "laptop" in HW_HINT:
        return HW_HINT["laptop"]
    if not E.IS_WIN:
        return False
    try:
        import hardware as H
        return H._battery()
    except Exception:  # noqa: BLE001 — батарея не прочиталась: як настільний ПК
        return False


def timer_held_by_tweak() -> bool:
    """7.9: оптимізація «Точний таймер 0.5 мс» (timer_resolution) застосована — таймер тримає вона, весь час, поки
    працює OptimaX; режим гри його не вмикає й не знімає."""
    return E.JOURNAL.has("timer_resolution")


def boost_timer_why() -> str:
    """7.9: чому таймер режиму гри не діє на саму гру: "win10" | "win11"; "" — діє. З Windows 10 2004 запит точності
    таймера діє лише на процес, що його зробив (тут — OptimaX), якщо на Windows 11 не ввімкнено
    GlobalTimerResolutionRequests (це й робить оптимізація timer_resolution). На старіших Windows 10 таймер спільний
    для всіх."""
    if not E.IS_WIN:
        return ""
    build = E.win_build()
    if 0 < build < 19041:
        return ""
    v = E.reg_get(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\kernel", "GlobalTimerResolutionRequests")
    if build < 22000:  # перемикача GlobalTimerResolutionRequests тут немає
        return "win10"
    return "" if v and v[1] == 1 else "win11"


def boost_timer_useful() -> bool:
    return not boost_timer_why()


def boost_profile(game_path: str = None) -> str:
    """Профіль гри (з «Моїх ігор»), інакше загальний: custom | latency | stable."""
    if game_path:
        g = next((g for g in CFG["games"] or [] if g["path"].lower() == game_path.lower()), None)
        if g and g.get("profile") in BOOST_PROFILES:
            return g["profile"]
    p = (CFG["booster"] or {}).get("profile")
    return p if p in BOOST_PROFILES else "custom"


def boost_options(game_path: str = None) -> dict:
    prof = boost_profile(game_path)
    opt = dict(CFG["booster"] or {})
    if prof in BOOST_PROFILES:
        opt.update(BOOST_PROFILES[prof])
    return opt


# 7.9 (аудит): «Розумна оптимізація» міряє гру на вашій схемі живлення. Поки її вікно відкрите, режим гри й профілі
# свою схему не вмикають — інакше «до» і «після» міряли б на різних
OWN_PLAN = False


def boost_summary(state) -> dict:
    """7.9: що режим гри зробив — для звіту після гри. {} — режиму не було чи запис зіпсовано."""
    if not isinstance(state, dict) or not isinstance(state.get("ts"), (int, float)) or isinstance(state["ts"], bool):
        return {}
    lists = {k: state[k] if isinstance(state.get(k), list) else [] for k in ("services", "bglow", "prio")}
    return dict(ts=int(state["ts"]), power=bool(state.get("plan_set")), services=len(lists["services"]),
                bg=len({str(i[1]).lower() for i in lists["bglow"] if isinstance(i, (list, tuple)) and len(i) == 3}),
                prio=bool(lists["prio"]), dnd=state.get("dnd") is not None)


class GameBooster:
    """Тимчасовий режим гри: усе, що змінено, повертається після вимкнення (навіть після збою)."""
    _unsaved = False  # _kept: стан не записався — режим гри ввімкнено частково
    profile_again = False  # release_plan забрав схему профілю гри — gameprof має ввімкнути її знову

    def __init__(self, cfg: Config = CFG):
        self.cfg = cfg

    def _kept(self, state: dict, log) -> bool:
        """7.9 (аудит 2): стан «що повертати» — на диск ДО зміни. False — не записався (диск повний, файл зайнятий):
        тоді схему живлення, сповіщення й служби не чіпаємо, бо після аварії їх уже ніщо б не повернуло."""
        self.cfg["booster_state"] = state
        if not self.cfg.save_error:
            return True
        if not self._unsaved:
            for i in range(3):  # антивірус на мить тримає файл — як у журналу, це ще не відмова
                time.sleep(0.15 * (i + 1))
                if self.cfg.save():
                    return True
            self._unsaved = True
            log(tr("a2.boost_unsaved", err=self.cfg.save_error))
        return False

    @property
    def active(self) -> bool:
        return bool(self.cfg["booster_state"])

    def start(self, log, game: str = None, skip: tuple = (), auto: bool = False) -> dict:
        """Увімкнути режим гри (див. _start). 7.8: період активності Windows Update — уже після, поза _BOOST_LOCK:
        журнал бере CHANGE_LOCK, а профілі ігор (gameprof.sync) тримають CHANGE_LOCK і чекають на _BOOST_LOCK —
        у зворотному порядку два потоки заблокували б один одного."""
        res = self._start(log, game, skip, auto)
        # 7.9 (аудит): «увімкнули щойно» каже сам _start: попередній режим міг ще вимикатися, поки ми чекали на замок
        if res.pop("started", False) and self.active and (self.cfg["booster_state"] or {}).get("wu"):
            import wuhold as W
            r = W.hold(log, self.cfg)
            if r.get("partial"):
                res = dict(res, partial=1)
            if not self.active and W.pending():
                # 7.8 (аудит): режим гри вимкнули, поки ми зсували період (stop() між _start і hold ще не бачив
                # запису журналу) — інакше період лишився б зсунутим до наступної гри
                W.release(log, self.cfg)
        return res

    @_boost_locked
    def _start(self, log, game: str = None, skip: tuple = (), auto: bool = False) -> dict:
        """game — шлях exe гри, через яку режим увімкнувся автоматично (для її профілю); skip — дії, які на цей раз
        не виконувати (профіль гри сам задає схему живлення чи пріоритет); auto — режим увімкнувся сам, бо гра щойно
        запустилась: важкі дії (зупинка служб, закриття фонових програм, очищення standby) — через DEFER_S, коли гра
        вже завантажилась."""
        if self.active:
            return {"ok": True}
        opt = dict(boost_options(game) if self.cfg is CFG else self.cfg["booster"])
        for k in skip:
            opt[k] = False
        if E.JOURNAL.has(PROFILE_POWER_ID):  # схему живлення вже тримає профіль гри — повертати її буде він
            opt["power"] = False
        if eco_active():  # 7.6: від зарядної станції — схема «Еко», а не «Максимальна продуктивність»
            opt["power"] = False
            log(tr("eco.booster"))
        state = {"ts": int(time.time()), "services": [], "onedrive": False, "plan": None, "timer": False,
                 "dnd": None, "profile": boost_profile(game), "game": game or "", "prio": [],
                 "auto": bool(auto), "wu": bool(opt.get("wu_hold"))}  # 7.8: Windows Update на час гри (wuhold.py)
        log(tr("g.boost_on"))
        self._unsaved = False
        self._kept(state, log)  # одразу зберігаємо, щоб відновити після аварійного закриття
        why = boost_power_skip() if opt.get("power") else ""
        if why:  # 7.9: на Ryzen і від батареї «Максимальна продуктивність» лише шкодить — схему не чіпаємо
            opt["power"] = False
            log(tr(f"v79.power_skip_{why}"))
        if opt.get("power") and OWN_PLAN:
            # 7.9 (аудит): гра запустилася вже для замірів «Розумної оптимізації» — «до» йшло б на Ultimate, а
            # «після» на вашій схемі, і корисна зміна виглядала б шкідливою. Схему візьмемо, коли вікно закриють
            state["plan_again"] = True
        elif opt.get("power"):
            self._take_plan(state, log)
        heavy = {k: bool(opt.get(k)) for k in HEAVY_KEYS}
        if auto:  # 7.9 (аудит): гра вже йде — очищення кешу пам'яті лише змусило б її перечитувати свої файли
            heavy["purge"] = False
        if auto and any(heavy.values()):
            # 7.3: гра щойно запустилась і вантажиться — зупинка 9 служб, taskkill і очищення standby в цю мить
            # забирали диск і процесор у самої гри (CS2 запускалась помітно довше). Тепер — коли вона завантажилась
            state["deferred"] = dict(heavy, at=int(time.time()) + DEFER_S)
            self.cfg["booster_state"] = state
            log(tr("g.deferred", s=DEFER_S))
        else:
            self._heavy(state, heavy, log)
        self._light(state, opt, game, log)
        self.cfg["booster_state"] = state
        return {"ok": True, "started": True, **({"partial": 1} if self._unsaved else {})}

    def _take_plan(self, state: dict, log) -> None:
        """Схема режиму гри: «Максимальна продуктивність» до кінця гри."""
        old = E.active_scheme()
        if not old:  # 7.9 (аудит): не знаємо, що повертати після гри, — схему не чіпаємо
            log(tr("e.scheme_unread"))
            return
        if not self._kept(state, log):  # ще й до створення «Максимальної продуктивності»
            return
        new, created = E.ensure_ultimate(log, known=self.cfg["ult_plan"]) if E.IS_WIN else (E.HIGH_PERF, False)
        if created:  # 7.5.1: на німецькій, польській… Windows назва схеми інша — знаходимо її за GUID наступного разу
            self.cfg["ult_plan"] = new
        if new == old:
            return
        # 7.3: що повертати — у файл ДО зміни (як записи журналу): аварійне завершення посеред режиму гри
        # інакше лишало б «Максимальну продуктивність» назавжди
        state["plan"] = old
        state["plan_set"] = new
        if not self._kept(state, log):
            state["plan"] = state["plan_set"] = None
            return
        rc, out = E.run(f"powercfg -setactive {new}", 15, log)
        if rc == 0:  # 7.5.1: не «схему ввімкнено», якщо powercfg відмовив
            log(tr("g.plan"))
        else:  # 7.9: і не мовчки
            log(tr("v79.power_gp") if E.scheme_locked(out) else tr("e.plan_fail", msg=E.first_line(out)))
            if E.active_scheme() == old:  # нічого не змінилося: ні повертати, ні хвалитися у звіті нема чим
                state["plan"] = state["plan_set"] = None
                self.cfg["booster_state"] = state

    def left_due(self) -> bool:
        return isinstance(self.cfg["booster_left"], dict) and not self.active

    @E._serial
    @_boost_locked
    def retry_left(self, log) -> None:
        """Після гри щось не повернулося (powercfg завис, служба не запустилась) — ще кілька спроб у фоні."""
        left = self.cfg["booster_left"]
        if not self.left_due():
            return
        tries = left.get("tries")
        tries = tries + 1 if isinstance(tries, int) and not isinstance(tries, bool) else 1
        rest = self._back_basic(left, log)
        self.cfg["booster_left"] = dict(rest, tries=tries) if rest and tries < 10 else None

    def _back_basic(self, state: dict, log) -> dict:
        """Служби, схема живлення, сповіщення — назад. -> те, що не повернулося."""
        left = {}
        services = state.get("services")
        for s in services if isinstance(services, list) else []:
            if s in BOOST_SERVICES_BACK and E.run(["net", "start", s], 30, log)[0] != 0 and not service_running(s):
                left.setdefault("services", []).append(s)
                log(tr("g.svc_back_fail", svc=s))
        if not self._plan_back(state, log):
            left.update(plan=state.get("plan"), plan_set=state.get("plan_set"))
        dnd = state.get("dnd")
        if isinstance(dnd, int) and not isinstance(dnd, bool) and not _set_toasts(None if dnd == -1 else dnd):
            left["dnd"] = dnd
            log(tr("g.dnd_back_fail"))
        return left

    def plan_again_due(self) -> bool:
        """7.9 (аудит): release_plan віддав схему посеред гри, ваші зміни вже записано — час увімкнути її знову."""
        st = self.cfg["booster_state"]
        return isinstance(st, dict) and st.get("plan_again") is True and not OWN_PLAN

    @E._serial  # спершу замок змін: не посеред вашого пакета, який саме пише у вашу схему
    @_boost_locked
    def plan_again(self, log) -> None:
        if not self.plan_again_due():
            return
        state = self.cfg["booster_state"]
        state.pop("plan_again")
        self.cfg["booster_state"] = state
        if not (E.JOURNAL.has(PROFILE_POWER_ID) or eco_active() or boost_power_skip()):
            self._take_plan(state, log)

    def deferred_due(self) -> bool:
        st = self.cfg["booster_state"]
        d = st.get("deferred") if isinstance(st, dict) else None
        if not isinstance(d, dict):
            return False
        try:
            return int(time.time()) >= int(d.get("at") or 0)
        except (TypeError, ValueError):  # 7.4: зіпсований settings.json не має зупиняти фоновий такт
            return True

    @_boost_locked
    def finish_deferred(self, log) -> dict:
        """Відкладені важкі дії режиму гри — якщо він досі увімкнений."""
        state = self.cfg["booster_state"]
        d = state.get("deferred") if isinstance(state, dict) else None
        if not isinstance(d, dict):
            return {"ok": True}
        state.pop("deferred", None)
        self.cfg["booster_state"] = state
        self._unsaved = False
        self._heavy(state, {k: k != "purge" and d.get(k) is True for k in HEAVY_KEYS}, log)
        self.cfg["booster_state"] = state
        return {"ok": True, **({"partial": 1} if self._unsaved else {})}

    def _heavy(self, state: dict, opt: dict, log) -> None:
        if opt.get("services"):
            for s in BOOST_SERVICES:
                if service_running(s):
                    state["services"].append(s)
                    if not self._kept(state, log):
                        state["services"].remove(s)
                        break
                    # 7.9 (аудит): sc stop, а не net stop /y: залежні служби мовчки не зупиняються — Windows відмовить
                    rc = E.run(f"sc stop {s}", 30, log)[0]
                    if rc not in (0, E.TIMEOUT_RC):
                        state["services"].remove(s)
                        self.cfg["booster_state"] = state
            log(tr("g.services", n=len(state["services"])))
        if opt.get("kill"):
            names = {n.lower() for _, n in E.processes()}
            state["onedrive"] = "onedrive.exe" in names
            n = 0
            import anticheat as AC
            for p in BOOST_KILL:
                if p.lower() in names and p.lower() not in AC.AC_PROCS:  # 7.8: процеси античитів — ніколи
                    E.run(f"taskkill /f /im {p}", 8, log)
                    n += 1
                elif p.lower() in names:
                    log(tr("v78ac.log_kill", exe=p))
            log(tr("g.killed", n=n))
        if opt.get("purge"):
            # 7.3: лише коли вільної пам'яті справді мало. Standby — це кеш файлів (зокрема самої гри): Windows і так
            # віддає його під потреби миттєво, а очищення без потреби змушує гру перечитувати файли з диска
            import hardware as H
            m = H.memory_lists()
            # 7.9 (аудит): free_mb — лише порожні сторінки, а їх Windows тримає мало й при 32 ГБ: очищення спрацьовувало
            # майже завжди, і гра перечитувала свої файли з диска. «Мало пам'яті» — це мало разом із standby
            free = m.get("free_mb", 0) + m.get("standby_mb", 0)
            if free < PURGE_FREE_MB:
                E.purge_standby()
                log(tr("g.purged"))
            else:
                log(tr("g.purge_skip", mb=free))

    def _light(self, state: dict, opt: dict, game, log) -> None:
        if opt.get("timer"):
            if boost_timer_why():  # 7.9: діяв би лише на OptimaX, а не на гру — чесно пропускаємо
                log(tr("v79.timer_useless"))
            elif timer_held_by_tweak():  # таймер уже тримає оптимізація чи «Тримати таймер» — не дублюємо
                log(tr("v79.timer_held"))
            else:
                state["timer"] = E.set_timer_resolution(True)
                log(tr("g.timer"))
        if opt.get("dnd"):
            cur = E.reg_get(NOTIF_KEY, NOTIF_VAL)
            state["dnd"] = cur[1] if cur else -1
            if self._kept(state, log):
                _set_toasts(0)
                log(tr("g.dnd"))
            else:
                state["dnd"] = None
        ac = {}
        if opt.get("prio") and game:
            import anticheat as AC
            ac = AC.for_exe(game)
            if ac:  # 7.8: суворий античит — обережний режим: процес гри не відкриваємо на зміну
                log(tr("v78ac.log_boost", game=game_name(game), ac=AC.label(ac)))
        if opt.get("prio") and game and not ac:
            exe = os.path.basename(game.replace("\\", "/")).lower()
            if not self._raise_prio(state, exe, log):
                state["prio_want"] = exe  # 7.9 (аудит): запуск із «Бібліотеки» — гри ще немає, піднімемо, коли з'явиться
        state["bg_on"] = bool(opt.get("bg_low"))
        self._bg_next, self._bg_seen, self._game_pids = 0.0, {}, None
        if opt.get("bg_low") and E.IS_WIN:
            self._quiet(state, {ntpath.basename(game).lower()} if game else set(), log)
        if opt.get("winkey") and E.IS_WIN:
            # 7.6: Win не відкриває «Пуск» посеред гри — гачок клавіатури лише в OptimaX, без змін у Windows
            import winkey as WK
            log(tr("g.winkey") if WK.BLOCKER.start() else tr("g.winkey_fail"))

    def _raise_prio(self, state: dict, exe: str, log) -> int:
        """Високий пріоритет процесам гри; що повертати — у стан до зміни."""
        import monitor as M
        for pid, n in E.processes():
            if (n or "").lower() == exe:
                old = M._get_priority(pid) if E.IS_WIN else 0x20
                if old and old != HIGH_PRIORITY:
                    state["prio"].append([pid, n, old])
                    self.cfg["booster_state"] = state
                    if E.IS_WIN and not M._set_priority(pid, HIGH_PRIORITY):
                        state["prio"].pop()
        if state["prio"]:
            log(tr("g.prio_high", n=len(state["prio"])))
        return len(state["prio"])

    def prio_due(self, procs) -> bool:
        """Гра, якій треба високий пріоритет, щойно з'явилася серед процесів. procs — функція: знімок потрібен рідко."""
        st = self.cfg["booster_state"]
        want = st.get("prio_want") if isinstance(st, dict) else None
        return isinstance(want, str) and any((n or "").lower() == want for _pid, n in procs())

    @_boost_locked
    def prio_late(self, log) -> dict:
        state = self.cfg["booster_state"]
        exe = state.pop("prio_want", None) if isinstance(state, dict) else None
        if isinstance(exe, str) and isinstance(state.get("prio"), list):
            import anticheat as AC
            if not AC.for_exe(exe):  # суворий античит міг визначитися вже після ввімкнення режиму
                self._raise_prio(state, exe, log)
            self.cfg["booster_state"] = state
        return {"ok": True}

    # ── «Тихіший фон» (7.6; 7.9 — за фактом і посеред гри) ──
    last = None  # boost_summary останнього вимкненого режиму гри — для звіту після гри
    _bg_next = 0.0
    _bg_seen: dict = {}  # pid -> ім'я: кого вже розглянули — пріоритет, який ви повернули самі, вдруге не чіпаємо

    _game_pids = None  # процеси гри, які вже бачили; None — ще не дивилися

    def _bg_new(self, exes: set, procs: list) -> list:
        """Фонові програми цієї гри, яких ще не розглядали: [(pid, ім'я)]."""
        import bgrules as BR
        live = {pid: (n or "").lower() for pid, n in procs}
        self._bg_seen = {p: n for p, n in self._bg_seen.items() if live.get(p) == n}
        names = BR.wanted(exes) - exes
        if not exes & set(live.values()):
            names -= BG_LAUNCHERS
        if set(live.values()) & STREAM_APPS:
            names -= STREAM_KEEP
        return [(p, n) for p, n in live.items() if n in names and p not in self._bg_seen]

    def bg_due(self, exes: set, procs: list, now: float = None) -> bool:
        """У потоці інтерфейсу, раз на BG_WATCH_S: чи з'явився посеред гри хтось, кого треба приглушити. Процеси беремо
        зі знімка такту, без підпроцесів — тож і на слабкому процесорі."""
        st = self.cfg["booster_state"]
        now = time.time() if now is None else now
        if not (isinstance(st, dict) and st.get("bg_on") is True and exes) or now < self._bg_next:
            return False
        self._bg_next = now + BG_WATCH_S
        # 7.9 (аудит): і новий процес самої гри — запущена вдруге з приглушеного лаунчера успадковує його пріоритет
        old, self._game_pids = self._game_pids, {p for p, n in procs if (n or "").lower() in exes}
        return bool(old is not None and self._game_pids - old or self._bg_new(exes, procs))

    @_boost_locked
    def bg_watch(self, exes: set, log) -> dict:
        state = self.cfg["booster_state"]
        if isinstance(state, dict) and state.get("bg_on") is True and E.IS_WIN:
            self._quiet(state, exes, log)
            self.cfg["booster_state"] = state
        return {"ok": True}

    def _quiet(self, state: dict, exes: set, log) -> None:
        import gameprof as GP
        import monitor as M
        import secfs as SF
        procs = E.processes()
        if any((n or "").lower() in STREAM_APPS for _pid, n in procs) and not state.get("bglow"):
            log(tr("v79.stream_keep"))
        for k in ("bglow", "eco"):
            if not isinstance(state.get(k), list):
                state[k] = []
        base = {n.lower() for n in BG_LOW}
        windir = os.path.normcase(SF.windows_dir()) + os.sep
        homes = {os.path.dirname(p) for p in (os.path.normcase(E.process_path(pid) or "") for pid, n in procs
                                              if (n or "").lower() in exes) if p} if exes else set()
        hybrid = bool(GP._topology().get("p_mask"))
        fresh = []
        for pid, n in self._bg_new(exes, procs):
            self._bg_seen[pid] = n
            if len(state["bglow"]) >= BG_MAX:
                break
            if n not in base:  # ім'я з налаштувань: лише програма користувача, не служба, не Windows і не частина гри
                path = os.path.normcase(E.process_path(pid) or "")
                if not path or path.startswith(windir) or M.session_id(pid) == 0 or \
                        any(path.startswith(h + os.sep) for h in homes):
                    continue
            old = M._get_priority(pid)
            if old not in (0x20, 0x8000):  # лише звичайний чи вище звичайного — чужих налаштувань не чіпаємо
                continue
            state["bglow"].append([pid, n, old])
            self.cfg["booster_state"] = state  # що повертати — до зміни
            if not M._set_priority(pid, BELOW_NORMAL):
                state["bglow"].pop()
                continue
            fresh.append(n)
            # 7.7: гібридний Intel — ті самі фонові програми ще й у режим ефективності (EcoQoS): Windows тримає їх на
            # E-ядрах, P-ядра лишаються грі. Процеси, що самі керують EcoQoS (браузери), не чіпаємо
            if hybrid and M.eco_free(pid):
                state["eco"].append([pid, n])
                self.cfg["booster_state"] = state  # що повертати — до зміни
                if not M.set_eco(pid, True):
                    state["eco"].pop()
        if fresh:
            log(tr("g.bg_low", n=len(fresh)) + ": " + ", ".join(sorted(set(fresh))))
        if fresh and state["eco"]:
            log(tr("g.eco_bg", n=len(state["eco"])))
        self._lift(state, procs, log, only=exes)

    def _lift(self, state: dict, procs: list, log, only: set = None) -> int:
        """7.9: процеси, що успадкували «нижче звичайного» від приглушеної програми (її нові вікна й усе, що вона
        запустила), — назад до звичайного. only — лише ці exe (гра, запущена з приглушеного лаунчера)."""
        import anticheat as AC
        import monitor as M
        live = {pid: (n or "").lower() for pid, n in procs}
        ours = {i[0] for i in state.get("bglow") or [] if isinstance(i, (list, tuple)) and len(i) == 3
                and isinstance(i[1], str) and live.get(i[0]) == i[1].lower()}
        if not ours:
            return 0
        born = {pid for pid, parent in M.parents().items()
                if parent in ours and pid not in ours and pid in live and M.older(parent, pid)}
        n = 0
        for pid in born:
            if (only is not None and live[pid] not in only) or live[pid] in AC.AC_PROCS or AC.for_exe(live[pid]):
                continue
            if M._get_priority(pid) == BELOW_NORMAL and M._set_priority(pid, 0x20):
                n += 1
        if n and only is not None:
            log(tr("v79.bg_lift"))
        return n

    def stop(self, log) -> dict:
        """Вимкнути режим гри (див. _stop). 7.8: період активності Windows Update — після, поза _BOOST_LOCK (як у
        start). Повертається і тоді, коли стану режиму гри немає, а запис журналу лишився (аварія, скинуті
        налаштування)."""
        res = self._stop(log)
        self._wu_next = 0.0
        import wuhold as W
        if W.pending():
            r = W.release(log, self.cfg)
            if r.get("partial"):
                res = dict(res, partial=1)
        return res

    # ── 7.8: сторож служб Windows Update посеред гри ──
    # Правило слабких ПК (≤ 4 потоки): посеред гри — жодних підпроцесів. Сторож їх і не запускає: раз на 2 хв три
    # виклики Service Control Manager через ctypes (мікросекунди), а повторна зупинка — ControlService, теж без
    # net.exe. Тож він лишається ввімкненим і на слабкому CPU: служба оновлень, яку Windows запустила посеред гри
    # (сканування, завантаження, розпакування), забирає там значно більше, ніж коштує сам опит.
    _wu_next = 0.0

    def wu_due(self, now: float = None) -> bool:
        """Дешево, у потоці інтерфейсу: чи час сторожу подивитися на служби."""
        st = self.cfg["booster_state"]
        if not (isinstance(st, dict) and st.get("wu") is True and not st.get("deferred")):
            return False
        services = st.get("services")
        if not (isinstance(services, list) and any(s in services for s in WU_SERVICES_WATCH)):
            return False
        now = time.time() if now is None else now
        if not self._wu_next:
            self._wu_next = now + WU_WATCH_S
            return False
        return now >= self._wu_next

    @_boost_locked
    def wu_watch(self, log) -> dict:
        """Служби Windows Update, які зупинив режим гри, а Windows знову запустила, — зупинити ще раз (до 3 разів на
        службу за гру)."""
        import wuhold as W
        self._wu_next = time.time() + W.WATCH_S
        state = self.cfg["booster_state"]
        if not isinstance(state, dict) or not state.get("wu"):
            return {"ok": True}
        services = state.get("services") if isinstance(state.get("services"), list) else []
        ours = [s for s in W.WU_SERVICES if s in services]
        counts = state.get("wu_restops") if isinstance(state.get("wu_restops"), dict) else {}
        gave = state.get("wu_gave_up") if isinstance(state.get("wu_gave_up"), list) else []
        stop, give_up = W.watch_step(W.svc_running(ours), ours, counts, gave)
        state["wu_restops"] = counts
        state["wu_gave_up"] = gave + give_up
        self.cfg["booster_state"] = state  # лічильник — до зупинки
        fail = 0
        for s in stop:
            if W.svc_stop(s):
                log(tr("v78g.wu_restop", svc=s, n=counts[s], max=W.MAX_RESTOPS))
            else:
                fail += 1
                log(tr("v78g.wu_restop_fail", svc=s))
        for s in give_up:
            log(tr("v78g.wu_give_up", svc=s, max=W.MAX_RESTOPS))
        return {"ok": not fail, "partial": 1 if fail else 0, "stopped": len(stop) - fail}

    @_boost_locked
    def release_prio(self, exes, log) -> int:
        """7.8 (аудит): суворий античит визначився вже посеред гри (служба запустилася разом із нею) — високий
        пріоритет, який режим гри поставив її процесам, повертаємо одразу, а не аж після гри (профіль гри робить так
        само). Лише живий процес із тим самим ім'ям і досі нашим high; не вдалося — запис лишається для stop()."""
        state = self.cfg["booster_state"]
        prio = state.get("prio") if isinstance(state, dict) else None
        if not (isinstance(prio, list) and prio):
            return 0
        names = {str(x).lower() for x in exes or () if isinstance(x, str)}
        import monitor as M
        alive = {pid: (n or "").lower() for pid, n in E.processes()} if E.IS_WIN else {}
        keep, n = [], 0
        for item in prio:
            mine = (isinstance(item, (list, tuple)) and len(item) == 3 and isinstance(item[1], str)
                    and item[1].lower() in names)
            if not mine:
                keep.append(item)
                continue
            pid, name, old = item
            if not (E.IS_WIN and isinstance(pid, int) and not isinstance(pid, bool) and old in PRIORITY_CLASSES
                    and alive.get(pid) == name.lower() and M._get_priority(pid) == HIGH_PRIORITY):
                continue  # процес завершився чи пріоритет уже не наш — повертати нічого
            if M._set_priority(pid, old):
                n += 1
            else:
                keep.append(item)
        state["prio"] = keep
        self.cfg["booster_state"] = state
        return n

    def _plan_back(self, state: dict, log) -> bool:
        """Повернути схему живлення, яка була до режиму гри. False — не вдалося."""
        plan = state.get("plan")
        if not (isinstance(plan, str) and E.GUID_RE.fullmatch(plan)):
            return True
        plan = plan.lower()
        ours = state.get("plan_set")
        # 7.9 (аудит): посеред гри обрали іншу схему — це вже ваш вибір, його не перемикаємо
        if isinstance(ours, str) and E.active_scheme() not in ("", ours.lower(), plan):
            return True
        rc, _out = E.run(["powercfg", "-setactive", plan], 15, log)
        if rc != 0 and E.active_scheme() != plan:
            # схему видалили чи її тримає політика («Закріпити схему») — як у відкаті журналу: інакше
            # «Максимальна продуктивність» лишалася б після гри назавжди
            try:
                E._undo_powercfg("setactive", plan, log)
            except RuntimeError as e:
                log(f"  ⚠ {e}")
                return False
        return True

    @_boost_locked
    def release_plan(self, log) -> None:
        """7.9 (аудит): перед вашими змінами живлення — повернути вашу схему з тимчасової (профіль гри, режим гри):
        інакше зміни лягли б у тимчасову, а записом відкату стала б вона."""
        if E.JOURNAL.has(PROFILE_POWER_ID):
            E.undo_one(PROFILE_POWER_ID, log)
            self.profile_again = True
        state = self.cfg["booster_state"]
        if isinstance(state, dict) and state.get("plan") and self._plan_back(state, log):
            state["plan"] = None
            state["plan_again"] = True
            self.cfg["booster_state"] = state

    def session_end(self) -> None:
        """7.9 (аудит): вимкнення чи вихід із Windows посеред гри. Лише миттєве й найважливіше — ваша схема живлення й
        сповіщення; решту (і запис стану) повертає звичайне відновлення під час наступного запуску OptimaX."""
        plans = [r["c"].split()[-1] for r in (E.JOURNAL.get(PROFILE_POWER_ID) or {}).get("undo", [])
                 if r.get("t") == "cmd" and str(r.get("c")).startswith("powercfg -setactive ")]
        state = self.cfg["booster_state"]
        if isinstance(state, dict):
            plan, ours = state.get("plan"), state.get("plan_set")
            # 7.9 (аудит): посеред гри обрали іншу схему — це ваш вибір, як і під час звичайного вимкнення (_plan_back)
            if isinstance(plan, str) and not (isinstance(ours, str)
                                              and E.active_scheme_now() not in ("", ours.lower(), plan.lower())):
                plans.append(plan)
            dnd = state.get("dnd")
            if isinstance(dnd, int) and not isinstance(dnd, bool):
                _set_toasts(None if dnd == -1 else dnd)
        if plans:
            E.set_scheme_now(plans[0])

    @_boost_locked
    def _stop(self, log) -> dict:
        bad = 0  # аудит 7.9: що не повернулося — у підсумок («частково»), а не «усе повернуто»
        state = self.cfg["booster_state"]
        if not isinstance(state, dict) or not state:
            if state:  # не словник — файл налаштувань зіпсовано чи підмінено: відновлювати за ним нічого
                self.cfg["booster_state"] = None
            return {"ok": True}
        log(tr("g.boost_off"))
        self.last = dict(boost_summary(state) or {}, end=int(time.time())) if boost_summary(state) else None
        if E.IS_WIN:
            import winkey as WK
            if WK.BLOCKER.active:  # 7.9: щоб із журналу було видно, чи блокування справді спрацьовувало
                log(tr("v79.winkey_n", n=WK.BLOCKER.blocked))
            WK.BLOCKER.stop()
            WK.BLOCKER.blocked = 0
        # 6.14: стан режиму гри лежить у settings.json, куди може писати будь-яка програма користувача, а ці команди
        # виконуються з правами адміністратора. Тож із файлу беремо лише те, що режим гри сам міг туди записати
        # (служби зі свого списку, GUID схеми живлення), і передаємо аргументи списком — без cmd.exe.
        left = self._back_basic(state, log)
        bad += len(left.get("services") or ()) + ("plan" in left) + ("dnd" in left)
        old = self.cfg["booster_left"]  # не повернулося ще з минулої гри
        if left or isinstance(old, dict):
            left = dict(old or {}, **left)
            left["tries"] = 0
            self.cfg["booster_left"] = left
        if state.get("onedrive") is True and not E.DRY_RUN:
            # OneDrive — програма користувача: запускаємо її зі звичайними правами, а не з правами адміністратора,
            # які має OptimaX
            exe = onedrive_exe()
            if not (exe and E.start_as_user(exe, "/background", log)):
                bad += 1
                log(tr("v79a.onedrive_fail"))
        if state.get("timer") and not timer_held_by_tweak():  # 7.9: не знімаємо таймер, який тримає оптимізація
            E.set_timer_resolution(False)
        prio = state.get("prio")
        if isinstance(prio, list) and prio and E.IS_WIN:
            import monitor as M
            alive = {pid: (n or "").lower() for pid, n in E.processes()}
            for item in prio:
                if not (isinstance(item, (list, tuple)) and len(item) == 3):
                    continue
                pid, name, old = item
                if not (isinstance(pid, int) and not isinstance(pid, bool) and isinstance(name, str)
                        and old in PRIORITY_CLASSES):
                    continue
                # той самий процес ще працює — повертаємо пріоритет. 7.1.1: лише якщо в нього досі high, який
                # поставив режим гри: інакше чужий запис у settings.json міняв би пріоритет будь-якого процесу
                if alive.get(pid) == name.lower() and M._get_priority(pid) == HIGH_PRIORITY:
                    M._set_priority(pid, old)
        bg = state.get("bglow")  # 7.6: фонові програми — назад, лише якщо в них досі наш «нижче звичайного»
        if isinstance(bg, list) and bg and E.IS_WIN:
            import monitor as M
            import bgrules as BR
            procs = E.processes()
            alive = {pid: (n or "").lower() for pid, n in procs}
            self._lift(state, procs, log)
            for item in bg[:BG_MAX]:
                if not (isinstance(item, (list, tuple)) and len(item) == 3):
                    continue
                pid, name, old = item
                if not (isinstance(pid, int) and not isinstance(pid, bool) and isinstance(name, str)
                        and BR.bg_ok(name) and old in (0x20, 0x8000)):
                    continue
                if alive.get(pid) == name.lower() and M._get_priority(pid) == BELOW_NORMAL:
                    M._set_priority(pid, old)
        eco = state.get("eco")
        if isinstance(eco, list) and eco and E.IS_WIN:
            import monitor as M
            import bgrules as BR
            alive = {pid: (n or "").lower() for pid, n in E.processes()}
            for item in eco[:BG_MAX]:
                if not (isinstance(item, (list, tuple)) and len(item) == 2):
                    continue
                pid, name = item
                # 7.7: лише живий процес із тим самим ім'ям, який режим гри міг приглушити (settings.json пише будь-хто)
                if (isinstance(pid, int) and not isinstance(pid, bool) and isinstance(name, str)
                        and BR.bg_ok(name) and alive.get(pid) == name.lower()):
                    M.set_eco(pid, False)
        self.cfg["booster_state"] = None
        if bad:
            return {"ok": False, "partial": bad}
        log(tr("g.restored"))
        return {"ok": True}


NOTIF_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Notifications\Settings"
NOTIF_VAL = "NOC_GLOBAL_SETTING_TOASTS_ENABLED"


def _set_toasts(value) -> bool:
    """Вмикає/вимикає спливаючі сповіщення Windows. None — повернути стандартну поведінку. -> чи вдалося."""
    if E.DRY_RUN or not E.IS_WIN:
        return True
    try:
        if value is None:
            E.reg_del_value(NOTIF_KEY, NOTIF_VAL)
        else:
            E.reg_set(NOTIF_KEY, NOTIF_VAL, int(value), "dword")
        import ctypes
        res = ctypes.c_ulong(0)
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Policy", 2, 2000, ctypes.byref(res))
    except OSError:
        return False
    return value is not None or E.reg_get(NOTIF_KEY, NOTIF_VAL) is None


BOOSTER = GameBooster()


def touches_plan(tid: str) -> bool:
    """Чи пише зміна в активну схему живлення (параметр, перемикання, закріплення)."""
    t = E.BY_ID.get(tid)
    for op in t.ops if t else ():
        if op[0] == "pw" or (op[0] == "reg" and op[1] == E.LOCK_KEY):
            return True
        if op[0] in ("cmd", "ps", "fn"):
            text = str(getattr(op[1], "cmd", op[1]))
            if "powercfg" in text and "powercfg -h " not in text:
                return True
    return False


def _own_plan_first(log) -> None:
    """engine.BEFORE_APPLY: лише пакети користувача (режим гри, профілі й «Еко» пишуть свої тимчасові зміни самі)."""
    op = E.JOURNAL.op() or {}
    if op.get("by") not in ("booster", "gameprof", "eco") and any(map(touches_plan, op.get("ids") or ())):
        BOOSTER.release_plan(log)


E.BEFORE_APPLY.insert(0, _own_plan_first)  # першим — і знімок «початкових» (baseline.py) бачить вашу схему

# ───────────────────────── ігри ─────────────────────────
IFEO = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options"
LAYERS = r"HKCU\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers"
GAME_OPTS = ("prio", "dgpu", "fso")


def game_name(path: str) -> str:
    """Назва гри: з бібліотеки лаунчера, якщо exe лежить у її папці (7.9), інакше — з імені exe."""
    low = path.lower()
    items = (CFG["library"] or {}).get("games")
    for g in items if isinstance(items, list) else []:
        if (isinstance(g, dict) and g.get("store") not in ("mine", "auto") and isinstance(g.get("dir"), str)
                and g["dir"] and isinstance(g.get("name"), str) and g["name"]
                and low.startswith(tuple(g["dir"].lower().rstrip("\\/") + s for s in "\\/"))):
            return g["name"]
    base = ntpath.splitext(ntpath.basename(path))[0]
    if base.islower() and len(base) <= 4:
        return base.upper()
    return base[:1].upper() + base[1:]


def _fso_value(path: str) -> str:
    cur = E.reg_get(LAYERS, path)
    tokens = [x for x in (str(cur[1]).split() if cur else []) if x != "~"]
    if "DISABLEDXMAXIMIZEDWINDOWEDMODE" not in tokens:
        tokens.append("DISABLEDXMAXIMIZEDWINDOWEDMODE")
    return "~ " + " ".join(tokens)


def game_tweak(path: str, opt: str) -> E.Tweak:
    exe = ntpath.basename(path)
    if opt == "prio":
        ops = [E.R(f"{IFEO}\\{exe}\\PerfOptions", "CpuPriorityClass", 3), E.R(f"{IFEO}\\{exe}\\PerfOptions", "IoPriority", 3)]
    elif opt == "dgpu":
        ops = [E.KV(E.DX_PREF, path, "GpuPreference", "2")]  # 7.9 (аудит): решта параметрів рядка лишається
    elif opt == "fso":
        ops = [E.D(lambda ctx, p=path: [E.R(LAYERS, p, _fso_value(p), "sz")])]
    else:  # 7.8 (аудит): невідома опція — не FSO «за замовчуванням»
        raise ValueError(f"game option {opt!r}")
    t = E.Tweak(f"game:{path.lower()}:{opt}", "game", ops)
    t._title = f"{game_name(path)}: {tr('games.opt.' + opt)}"
    return t


@E._serial
def set_game_option(path: str, opt: str, on: bool, log) -> dict:
    t = game_tweak(path, opt)
    if on and opt == "prio" and not prio_exe_ok(ntpath.basename(path)):
        # 7.8 (аудит): IFEO діє на всі процеси з цим ім'ям, а шлях гри — з settings.json чи імпортованого файлу:
        # svchost.exe, dwm.exe, launcher.exe тощо отримали б високий пріоритет по всій системі
        log(tr("toast.failed", what=game_name(path)))
        return {"ok": 0, "fail": 1}
    if on and opt == "prio":
        import anticheat as AC
        ac = AC.for_exe(path)
        if ac:  # 7.8 (аудит): суворий античит — і через IFEO пріоритет процесу гри не змінюємо (обережний режим)
            log(tr("v78ac.log_skip", game=game_name(path), ac=AC.label(ac)))
            return {"ok": 0, "fail": 1}
    if on:
        mined = "gpu:" + path.lower()  # mining.gpu_id: exe уже призначено на майнінгову карту тим самим значенням
        if opt == "dgpu" and E.JOURNAL.has(mined):
            # значення переходить під «Мої ігри»: інакше відкат майнінгових призначень видалив би його, а потім
            # відкат цієї гри повернув би «GpuPreference=2;» без жодного запису в журналі
            E.undo_ids([mined], log)
        prio = PRIO_ALL + ntpath.basename(path).lower()
        if opt == "prio" and E.JOURNAL.has(prio):
            # 7.4: те саме для «Високого пріоритету усім іграм» (той самий ключ IFEO): інакше наступна синхронізація
            # видалила б значення «Моїх ігор», а їхній відкат потім повернув би пріоритет назавжди, поза журналом
            E.undo_ids([prio], log)
            # передача, а не відкат користувача: коли «Мої ігри» знімуть свій пріоритет, синхронізація поверне свій
            CFG["games_prio_done"] = sorted(_prio_done() - {prio[len(PRIO_ALL):]})
        return E.apply_tweaks([t], log, header=False)
    u = E.undo_ids([t.id], log) or {}
    # 7.8 (аудит): відкат не вдався — так і кажемо (раніше «готово» й опція знята, а зміна лишалась)
    if u.get("partial") or u.get("error") or E.JOURNAL.has(t.id):
        return {"ok": 0, "partial": 1}
    return {"ok": 1}


# ───────── 7.4: високий пріоритет усім іграм (Бібліотека, Steam / Epic / GOG / Ubisoft) з першої мілісекунди ─────────
# Той самий механізм, що «Високий пріоритет» у «Моїх іграх»: Image File Execution Options\<exe>\PerfOptions —
# Windows ставить пріоритет сама, у момент запуску процесу (і без запущеного OptimaX). Через журнал, з відкатом.
PRIO_ALL = "gameprio:"
# імена, які бувають не лише в ігор: IFEO діє на БУДЬ-ЯКИЙ процес із таким ім'ям
GENERIC_EXES = {"launcher.exe", "game.exe", "start.exe", "setup.exe", "update.exe", "updater.exe", "uninstall.exe",
                "unins000.exe", "crashreporter.exe", "crashhandler.exe", "client.exe", "app.exe", "main.exe",
                "run.exe", "play.exe", "bootstrap.exe", "helper.exe", "service.exe", "installer.exe"}
# 7.4: рушії й інструменти, що приходять зі списком ігор (Java-гра без «свого» exe, Steam-програми, не ігри): IFEO
# підняв би пріоритет кожному такому процесу в системі
NOT_GAME_EXES = {"java.exe", "javaw.exe", "node.exe", "nw.exe", "electron.exe", "dotnet.exe", "python.exe",
                 "pythonw.exe", "pwsh.exe", "powershell.exe", "cmd.exe", "conhost.exe", "ffmpeg.exe", "7z.exe",
                 "steam.exe", "steamwebhelper.exe", "steamservice.exe", "steamerrorreporter.exe",
                 "steamerrorreporter64.exe", "epicgameslauncher.exe", "epicwebhelper.exe", "upc.exe",
                 "uplaywebcore.exe", "galaxyclient.exe", "msedgewebview2.exe", "cefsharp.browsersubprocess.exe",
                 "unitycrashhandler32.exe", "unitycrashhandler64.exe", "crashreportclient.exe", "msmpeng.exe",
                 "wallpaper32.exe", "wallpaper64.exe", "webwallpaper32.exe", "blender.exe", "vrserver.exe",
                 "vrmonitor.exe", "vrcompositor.exe", "vrdashboard.exe", "vrstartup.exe", "losslessscaling.exe",
                 "obs64.exe", "obs32.exe", "dxsetup.exe", "vc_redist.x64.exe", "vc_redist.x86.exe"}
_EXE_RE = __import__("re").compile(r"[\w .()+\-]{1,60}\.exe", __import__("re").I)


def prio_exe_ok(exe: str) -> bool:
    """Ім'я exe гри, якому можна дати високий пріоритет: не системне, не загальне, без шляху й керівних символів.
    Список ігор лежить у settings.json (пише будь-яка програма), а запис у HKLM робить процес адміністратора."""
    import monitor as M
    import secfs as SF
    exe = str(exe or "").strip().lower()
    if not _EXE_RE.fullmatch(exe) or exe in GENERIC_EXES or exe in NOT_GAME_EXES or exe in M.PROTECTED:
        return False
    if E.IS_WIN:
        for d in (SF.system_dir(), SF.windows_dir(), os.path.join(SF.windows_dir(), "SysWOW64")):
            if os.path.exists(os.path.join(d, exe)):
                return False
    return True


def prio_all_tweak(exe: str) -> E.Tweak:
    key = f"{IFEO}\\{exe}\\PerfOptions"
    t = E.Tweak(PRIO_ALL + exe, "game", [E.R(key, "CpuPriorityClass", 3), E.R(key, "IoPriority", 3)], custom=True)
    t._title = f"{game_name(exe)}: {tr('games.opt.prio')}"
    return t


def prio_all_applied() -> set:
    """exe, яким зараз стоїть «Високий пріоритет усім іграм» (за журналом)."""
    return {tid[len(PRIO_ALL):] for tid in E.JOURNAL.newest_first() if tid.startswith(PRIO_ALL)}


def _prio_done() -> set:
    raw = CFG["games_prio_done"]
    return {str(n).lower() for n in raw if isinstance(n, str)} if isinstance(raw, list) else set()


def prio_all_state(names) -> tuple:
    """-> (що додати, що прибрати) для бажаного стану (CFG["games_prio_all"])."""
    have = prio_all_applied()
    # гра з «Моїх ігор» із власним «Високим пріоритетом» — той самий ключ реєстру, двічі не пишемо
    mine = {ntpath.basename(g["path"]).lower() for g in CFG["games"] or [] if g.get("prio") and g.get("path")}
    want = {str(n).lower() for n in names if prio_exe_ok(n)} - mine if CFG["games_prio_all"] else set()
    if want:  # 7.8: ігри із суворим античитом — обережний режим, їхньому процесу пріоритет не ставимо (і прибираємо)
        import anticheat as AC
        want -= AC.strict_exes()
    # 7.4: запис, який поставила синхронізація, а тепер його немає в журналі, — користувач відкотив його сам
    # (резервні копії, «зміни між тестами FPS», OptimaX-Rescue.cmd): назад не ставимо
    want -= _prio_done() - have
    return sorted(want - have), sorted(have - want)


@E._serial
def sync_prio_all(names, log) -> dict:
    add, drop = prio_all_state(names)
    res = {"ok": 1}
    removed = 0
    if drop:
        u = E.undo_ids([PRIO_ALL + n for n in drop], log) or {}
        removed = int(u.get("undone") or 0)
        if u.get("partial") or removed < len(drop):  # 7.4: чесно — не всі записи відкотилися
            res.update(ok=0, partial=1)
    if add:
        r = E.apply_tweaks([prio_all_tweak(n) for n in add], log, header=False)
        if isinstance(r, dict):
            res.update({k: v for k, v in r.items() if k not in ("ok", "partial")})
            res["ok"] = res["ok"] and r.get("ok", 0)
            res["partial"] = res.get("partial") or r.get("partial") or 0
    now = prio_all_applied()
    done = (_prio_done() | (set(add) & now)) - (set(drop) - now)
    CFG["games_prio_done"] = sorted(done & now) if CFG["games_prio_all"] else []
    res.update(added=len(set(add) & now), removed=removed)
    return res


def add_game(path: str) -> bool:
    games = CFG["games"] or []
    if any(g["path"].lower() == path.lower() for g in games):
        return False
    games.append({"path": path, "prio": False, "dgpu": False, "fso": False, "boost": True, "cores": False})
    CFG["games"] = games
    return True


def remove_game(path: str, log) -> dict:
    ids = [f"game:{path.lower()}:{o}" for o in GAME_OPTS if E.JOURNAL.has(f"game:{path.lower()}:{o}")]
    if ids:
        E.undo_ids(ids, log)
    left = [i for i in ids if E.JOURNAL.has(i)]
    if left:  # 7.8 (аудит): відкат не вдався — гру лишаємо в списку, щоб її зміни було видно й можна повторити
        return {"ok": 0, "partial": 1}
    CFG["games"] = [g for g in CFG["games"] if g["path"].lower() != path.lower()]
    return {"ok": 1}


def update_game(path: str, **kw) -> None:
    games = CFG["games"]
    for g in games:
        if g["path"].lower() == path.lower():
            g.update(kw)
    CFG["games"] = games


def sys_dirs() -> tuple:
    """7.4: Windows і WindowsApps — за відомими папками системи, а не за %SystemRoot% / %ProgramFiles%, які
    перевизначає будь-яка програма користувача."""
    import secfs as SF
    if not E.IS_WIN:
        return ("c:\\windows\\", "c:\\program files\\windowsapps\\")
    pf = SF.program_files_dirs() or [r"C:\Program Files"]
    dirs = [SF.windows_dir() or r"C:\Windows"] + [ntpath.join(d, "WindowsApps") for d in pf]
    return tuple(ntpath.join(d, "").lower() for d in dirs if d)
SKIP_EXE = {"explorer.exe", "svchost.exe", "python.exe", "pythonw.exe", "optimax.exe", "steam.exe",
            "steamwebhelper.exe", "epicgameslauncher.exe", "discord.exe", "chrome.exe", "msedge.exe", "firefox.exe",
            "opera.exe", "browser.exe", "telegram.exe", "spotify.exe", "code.exe", "nvcontainer.exe",
            "nvidia share.exe", "radeonsoftware.exe", "msiafterburner.exe", "rtsshooksloader64.exe"}


def running_apps() -> list:
    """Запущені зараз програми, схожі на ігри: [(назва, шлях)]."""
    if not E.IS_WIN:
        return [("Cs2", r"C:\Games\Counter-Strike Global Offensive\game\bin\win64\cs2.exe"),
                ("Valorant", r"C:\Riot Games\VALORANT\live\VALORANT.exe")]
    seen, res = set(), []
    me = os.path.abspath(sys.executable).lower()
    sysd = sys_dirs()
    for pid, name in E.processes():
        low = name.lower()
        if low in SKIP_EXE or low in seen or not low.endswith(".exe"):
            continue
        path = E.process_path(pid)
        if not path or path.lower() == me or path.lower().startswith(sysd):
            continue
        seen.add(low)
        res.append((game_name(path), path))
    return sorted(res)


def running_game_names() -> set:
    return {n.lower() for _, n in E.processes()}


GAME_EXES_EVERY = 24 * 3600


def remember_game_exes(games: list) -> dict:
    """exe ігор, знайдених у Steam / Epic / GOG / Ubisoft (mining.discover), — для автоматичного режиму гри.
    Допоміжні exe (лаунчери, античит) в mining.scan_exes уже відсіяні."""
    import ntpath
    names = sorted({ntpath.basename(x["path"]).lower() for g in games or [] for x in g.get("exes") or []
                    if x.get("api") != "other"})
    CFG["game_exes"] = {"ts": int(time.time()), "names": names[:500]}
    return {"n": len(names)}


def game_exes_due() -> bool:
    # 7.9 (аудит 2): час у майбутньому (годинник переводили) — теж пора
    return not 0 <= time.time() - float((CFG["game_exes"] or {}).get("ts") or 0) < GAME_EXES_EVERY


def mark_game_exes() -> None:
    cur = dict(CFG["game_exes"] or {})
    cur["ts"] = int(time.time())
    CFG["game_exes"] = cur


# ───────────────────────── автозавантаження ─────────────────────────
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"
RUN_SOURCES = [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Run", "Run", "st.src.user"),
    ("HKLM", r"Software\Microsoft\Windows\CurrentVersion\Run", "Run", "st.src.all"),
    ("HKLM", r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "Run32", "st.src.all"),
]


def _approved_state(hive: str, sub: str, name: str) -> bool:
    v = E.reg_get(f"{hive}\\{APPROVED}\\{sub}", name)
    if not v or not isinstance(v[1], (bytes, bytearray)) or not v[1]:
        return True
    return v[1][0] in (0x02, 0x06)


def _exe_from_cmd(cmd: str) -> str:
    cmd = os.path.expandvars(cmd.strip())
    if cmd.startswith('"'):
        return cmd[1:].split('"', 1)[0]
    low = cmd.lower()
    i = low.find(".exe")
    return cmd[:i + 4] if i > 0 else cmd.split(" ")[0]


DEMO_STARTUP = [
    dict(id="reg|HKCU|Run|Discord", name="Discord", cmd=r"C:\Users\User\AppData\Local\Discord\Update.exe --processStart Discord.exe",
         src="st.src.user", kind="reg", enabled=True),
    dict(id="reg|HKCU|Run|Steam", name="Steam", cmd=r'"C:\Program Files (x86)\Steam\steam.exe" -silent',
         src="st.src.user", kind="reg", enabled=True),
    dict(id="reg|HKLM|Run|SecurityHealth", name="Windows Security notification icon",
         cmd=r"%windir%\system32\SecurityHealthSystray.exe", src="st.src.all", kind="reg", enabled=True),
    dict(id="folder|HKCU|StartupFolder|Spotify.lnk", name="Spotify", cmd="Spotify.lnk", src="st.src.folder",
         kind="folder", enabled=False),
    dict(id=r"task|\GoogleUpdateTaskMachineUA", name="GoogleUpdateTaskMachineUA",
         cmd=r"C:\Program Files (x86)\Google\Update\GoogleUpdate.exe /ua", src="st.src.task", kind="task", enabled=True),
]
_demo_state: dict = {}


def startup_items() -> list:
    if not E.IS_WIN:
        return [dict(d, enabled=_demo_state.get(d["id"], d["enabled"])) for d in DEMO_STARTUP]
    items = []
    for hive, path, sub, src in RUN_SOURCES:
        for name, val, _t in E.reg_values(f"{hive}\\{path}"):
            if not name:
                continue
            items.append(dict(id=f"reg|{hive}|{sub}|{name}", name=name, cmd=str(val), src=src, kind="reg",
                              enabled=_approved_state(hive, sub, name), file=_exe_from_cmd(str(val))))
    folders = [("HKCU", os.path.join(E.APPDATA, r"Microsoft\Windows\Start Menu\Programs\Startup")),
               ("HKLM", os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"),
                                     r"Microsoft\Windows\Start Menu\Programs\StartUp"))]
    for hive, folder in folders:
        try:
            files = [f for f in os.listdir(folder) if f.lower() != "desktop.ini"]
        except OSError:
            files = []
        for f in files:
            items.append(dict(id=f"folder|{hive}|StartupFolder|{f}", name=os.path.splitext(f)[0], cmd=f,
                              src="st.src.folder", kind="folder", enabled=_approved_state(hive, "StartupFolder", f),
                              file=os.path.join(folder, f)))
    data = E.ps_json(
        "Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\\Microsoft\\*' -and $_.TaskName -ne 'OptimaX' -and "
        "($_.Triggers | Where-Object { $_.CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger' }) } | "
        "Select-Object @{n='p';e={$_.TaskPath + $_.TaskName}}, @{n='s';e={[string]$_.State}}, "
        "@{n='x';e={($_.Actions | Select-Object -First 1).Execute}} | ConvertTo-Json -Compress", 60)
    for t in E.as_list(data):
        if not isinstance(t, dict) or not t.get("p"):
            continue
        items.append(dict(id=f"task|{t['p']}", name=t["p"].rsplit("\\", 1)[-1], cmd=str(t.get("x") or ""),
                          src="st.src.task", kind="task", enabled=t.get("s") != "Disabled",
                          file=os.path.expandvars(str(t.get("x") or "").strip('"'))))
    return sorted(items, key=lambda i: (not i["enabled"], i["name"].lower()))


def set_startup(item: dict, on: bool, log) -> dict:
    if not E.IS_WIN or E.DRY_RUN:
        _demo_state[item["id"]] = on
        log(f"  [dry-run] startup {item['name']} → {'on' if on else 'off'}")
        return {"ok": True}
    kind = item["kind"]
    if kind == "task":
        path = item["id"].split("|", 1)[1]
        rc, out = E.run(["schtasks", "/Change", "/TN", path, "/Enable" if on else "/Disable"], 20, log)
        return {"ok": rc == 0, "error": None if rc == 0 else E.first_line(out)}
    _, hive, sub, name = item["id"].split("|", 3)
    stamp = int((time.time() + 11644473600) * 10**7).to_bytes(8, "little")
    data = bytes([2, 0, 0, 0]) + bytes(8) if on else bytes([3, 0, 0, 0]) + stamp
    try:
        E.reg_set(f"{hive}\\{APPROVED}\\{sub}", name, data, "bin")
        return {"ok": True}
    except OSError as e:
        return {"ok": False, "error": str(e)}


# ───────────────────────── автозапуск OptimaX і трей ─────────────────────────
TASK_NAME = "OptimaX"


def _self_command() -> list:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return [pyw if os.path.exists(pyw) else exe, os.path.abspath(sys.argv[0])]


# Задачі планувальника, які запускають OptimaX з правами адміністратора (DNS-фільтр від SYSTEM — в adblock.TASK)
ELEVATED_TASKS = (TASK_NAME, "OptimaX Trial", "OptimaX Maintenance", "OptimaX Safety", "OptimaX Smart",
                  "OptimaX Eco", "OptimaX Performance")  # 7.6: ярлики «Еко» / «Продуктивність» (ecomode.TASKS)


def elevated_tasks_ok(log=None) -> bool:
    """6.7: задачі з правами адміністратора чи SYSTEM — лише для копії OptimaX у Program Files. Портативний exe у
    «Завантаженнях» (чи будь-якій іншій папці користувача) може підмінити будь-яка програма, а задача запускала б
    підмінений файл з найвищими правами при кожному вході в систему."""
    import secfs as SF
    ok = SF.self_trusted()
    if not ok and log:
        log(tr("e.task_untrusted"))
    return ok


def audit_tasks(log=lambda *_: None) -> list:
    """Задачі з правами адміністратора, створені старішими версіями для exe поза Program Files (портативна копія),
    прибираємо: такий exe може підмінити будь-яка програма. DNS-фільтр вимикаємо через нього самого, щоб Windows
    не лишилася з DNS 127.0.0.1 без служби. -> назви прибраних задач."""
    if not E.IS_WIN or E.DRY_RUN:
        return []
    import secfs as SF
    import adblock as AB
    gone = []
    for name in ELEVATED_TASKS + (AB.TASK,):
        cmd = E.task_command(name)
        if not cmd or SF.trusted_location(cmd):
            continue
        if name == AB.TASK:
            try:
                AB.Backend(CFG).disable(log)
            except Exception as e:  # noqa: BLE001 — задачу однаково прибираємо, DNS повертаємо самі
                log(f"  ⚠ {type(e).__name__}: {e}")
                AB.remove_task(log)
                AB.restore_system_dns(log)
        else:
            E.run(["schtasks", "/Delete", "/TN", name, "/F"], 20, log)
        log(tr("e.task_removed", name=name, path=cmd))
        gone.append(name)
    fix_autostart()
    return gone


def autostart_enabled() -> bool:
    if not E.IS_WIN:
        return bool(CFG["demo_autostart"])
    rc, _ = E.run(["schtasks", "/Query", "/TN", TASK_NAME], 10, ro=True)
    return rc == 0


def delete_task(name: str, log=lambda *_: None) -> bool:
    """Прибрати задачу планувальника. Аудит 7.9: її вже немає (прибрали вручну чи чистильником) — теж успіх."""
    if E.run(["schtasks", "/Delete", "/TN", name, "/F"], 20, log)[0] == 0:
        return True
    return E.run(["schtasks", "/Query", "/TN", name], 20, ro=True)[0] == 1  # тайм-аут — не «немає»


def set_autostart(on: bool, log=lambda *_: None) -> bool:
    if not E.IS_WIN or E.DRY_RUN:
        CFG["demo_autostart"] = on
        return True
    if on:
        if not elevated_tasks_ok(log):
            return False
        tr_cmd = subprocess.list2cmdline(_self_command() + ["--tray"])
        rc, out = E.run(["schtasks", "/Create", "/TN", TASK_NAME, "/TR", tr_cmd, "/SC", "ONLOGON", "/RL", "HIGHEST",
                         "/IT", "/DELAY", "0000:20", "/F"], 20, log)
        if rc == 0:
            CFG["autostart_anywhere"] = E.task_anywhere(TASK_NAME, log)
        return rc == 0
    return delete_task(TASK_NAME, log)


def fix_autostart() -> None:
    """7.9 (аудит): задачу автозапуску, створену до 7.9, один раз позбавити типових обмежень (E.task_anywhere):
    ноутбук від батареї OptimaX не запускав, а від'єднаний від мережі — закривав її."""
    if not CFG["autostart_anywhere"] and E.IS_WIN and not E.DRY_RUN and autostart_enabled():
        CFG["autostart_anywhere"] = E.task_anywhere(TASK_NAME)


# ───────────────────────── експорт / імпорт ─────────────────────────
def export_profile(path: str, selected: list, profile: str) -> None:
    data = {"app": E.APP_NAME, "version": E.VERSION, "selected": selected, "profile": profile,
            "games": CFG["games"], "booster": CFG["booster"], "cleaner": CFG["cleaner"],
            "language": CFG["language"], "guard": CFG["guard"],
            "schedule": CFG["schedule"], "hotkeys": CFG["hotkeys"], "refresh_power": CFG["refresh_power"]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def typed(key: str, src: dict) -> dict:
    """Аудит 7.9: поля налаштування-словника з чужого файлу — лише відомі й того самого типу, що типові. Файл — дані:
    рядок замість числа ("standby_mb": "багато") інакше валив фоновий такт до перезапуску OptimaX."""
    d = DEFAULTS[key]
    return {k: v for k, v in src.items() if k in d and _same_type(d[k], v)}


def import_profile(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get("app") != E.APP_NAME:
        raise ValueError(tr("set.import_bad"))
    sel = data.get("selected")
    data["selected"] = [i for i in (sel if isinstance(sel, list) else []) if isinstance(i, str) and i in E.BY_ID]
    for k in ("booster", "cleaner", "guard", "refresh_power"):
        if isinstance(data.get(k), dict):
            CFG.merge(k, typed(k, data[k]))
    if isinstance(data.get("games"), list):
        # 7.9 (аудит 2): той самий відбір, що в «Перенесенні»: мережевий шлях із чужого файлу змусив би OptimaX з
        # правами адміністратора звернутися до того сервера (NTLM-відбиток), а решта полів — лише відомі й свого типу
        import transfer as TR
        known = {g["path"].lower() for g in CFG["games"]}
        fresh, skipped = [], 0
        for g in data["games"]:
            p = g.get("path") if isinstance(g, dict) else None
            if not (isinstance(p, str) and TR._local_exe(p)):
                skipped += 1
            elif p.lower() not in known:
                known.add(p.lower())
                item = {"path": p, "prio": False, "dgpu": False, "fso": False, "boost": True, "cores": False}
                item.update({k: g[k] for k in item if k != "path" and isinstance(g.get(k), bool)})
                if g.get("profile") in ("custom", *BOOST_PROFILES):
                    item["profile"] = g["profile"]
                fresh.append(item)
        CFG["games"] = CFG["games"] + fresh
        data["skipped_games"] = skipped
    return data


# ───────────────────────── майстер (опитувальник) ─────────────────────────
WIZARD = [
    {"id": "device", "opts": ["gaming", "laptop", "handheld", "old", "xeon"]},
    {"id": "usage", "opts": ["games", "mixed", "work"]},
    {"id": "goal", "opts": ["latency", "fps", "quiet"], "when": ("usage", ("games", "mixed"))},
    {"id": "ms", "opts": ["onedrive", "xbox", "search", "copilot"], "multi": True},
]
DEVICE_PROFILE = {"gaming": "M", "laptop": "T", "handheld": "T", "old": "O", "xeon": "X"}
# 7.2.1: портативна консоль (ROG Ally, Legion Go, MSI Claw, Steam Deck з Windows). Основа — профіль ноутбука, але:
# • без HOT: процесор і відеокарта APU ділять один ліміт потужності — «максимум процесора» забирає вати у
#   відеокарти, і в іграх, що впираються у відеокарту, FPS падає. Сам ліміт (TDP) задає Armoury Crate SE /
#   Legion Space — OptimaX його не чіпає;
# • HANDHELD_SKIP — зміни, що ламають звичне на консолі: оверлеї Armoury Crate / Steam і VRR працюють у вікні без
#   рамки (не в ексклюзивному повноекранному), Xbox-застосунок качає ігри у фоні, джойстик у режимі миші;
# • HANDHELD_ADD — оптимізації для ігор у вікні без рамки (Windows 11): flip-модель, VRR, менша затримка.
HANDHELD_SKIP = ["fso_global", "bg_apps_off", "disable_mouse_accel", "disable_xbox_gamebar"]
HANDHELD_ADD = ["windowed_opt"]
# 6.9: без мережевих змін (шутери працюють через UDP, а Nagle стосується лише TCP); з вимкненим прискоренням миші —
# це звичка, тож її додає лише явно вибрана мета «мінімальна затримка»
# 7.5.1: без processor_idle і dynamic_tick — вони «лише вручну» (каталог, 6.17): заборона простою знижує частоту на
# CPU з Turbo/PBO, а disabledynamictick Microsoft радить лише для налагодження
# 7.8: без fso_global — лише вручну (конфлікт з оверлеєм, приросту на Windows 10 1903+ / 11 не доведено)
LATENCY = ["timer_resolution", "msi_gpu", "turbo_aggressive", "disable_mouse_accel"]
FPS = ["msi_gpu", "turbo_aggressive"]  # 6.7: без disable_vbs — захист ядра вимикають лише вручну
HOT = ["ultimate_power", "processor_idle", "power_throttling", "turbo_aggressive", "core_parking", "min_cpu_state",
       "laptop_ac_max", "pcie_aspm", "hybrid_cores"]  # 7.9: + усі P-ядра без сну
AI_FEATURES = ["ai_copilot", "ai_recall", "ai_click_to_do", "ai_apps", "ai_edge", "search_no_bing"]
GAME_ONLY = ["disable_mouse_accel", "timer_resolution", "dynamic_tick", "msi_gpu"]


def wizard_defaults(hw: dict) -> dict:
    dev = hw.get("device", "gaming")
    return {"device": dev, "usage": "games" if dev == "handheld" else "mixed", "goal": "fps", "ms": []}


def build_plan(ans: dict, hw: dict) -> list:
    if ((hw or {}).get("laptop") or (hw or {}).get("mobile_cpu")) and ans.get("device") in ("gaming", "xeon"):
        # 7.9: «Ігровий ПК» у майстрі вибирають і власники ігрових ноутбуків — план усе одно ноутбука: без «максимуму
        # процесора» і з «Режимом живлення»
        ans = dict(ans, device="handheld" if hw.get("handheld") else "laptop")
    prof = DEVICE_PROFILE.get(ans.get("device"), "M")
    ids = {t.id for t in E.TWEAKS if prof in t.p}
    usage, goal = ans.get("usage"), ans.get("goal")
    desktop = ans.get("device") in ("gaming", "xeon")
    if usage in ("games", "mixed"):
        if goal == "latency":
            ids |= {i for i in LATENCY if desktop or i not in HOT}
        elif goal == "fps":
            ids |= {i for i in FPS if desktop or i not in HOT}
        elif goal == "quiet":
            ids -= set(HOT)
            ids.add("cool_mode")
    else:
        ids -= set(GAME_ONLY)
    # 7.7.1: ноутбук теж без HOT (звіт 7.7.0: Core Ultra 7 255HX + RTX 5060 Laptop, GPU-тест 385 → 219 FPS після
    # розумної оптимізації): процесор і відеокарта ноутбука ділять живлення й охолодження, і «максимум процесора»
    # (EPP 0, агресивний Turbo) забирає вати у відеокарти. Від зарядки продуктивність дає «Режим живлення» Windows
    # (laptop_power_mode) — ліміт між процесором і відеокартою тоді розподіляють Windows і утиліта виробника. Вручну
    # зміни з HOT доступні, як і раніше
    if ans.get("device") == "laptop":
        ids -= set(HOT)
    if ans.get("device") == "handheld":
        ids -= set(HOT) | set(HANDHELD_SKIP)
        if usage in ("games", "mixed"):
            ids |= set(HANDHELD_ADD)
    ms = set(ans.get("ms") or [])
    ids.discard("remove_onedrive")  # видалення OneDrive — лише вручну: файли «лише в хмарі» стають недоступні
    if "xbox" in ms:
        ids.discard("disable_xbox_gamebar")
    if "search" in ms:
        ids.discard("disable_search_index")
    if "copilot" in ms:
        ids -= set(AI_FEATURES)
    order = {t.id: i for i, t in enumerate(E.TWEAKS)}
    plan = []
    for i in sorted(ids, key=lambda x: order.get(x, 999)):
        t = E.BY_ID.get(i)
        if not t or t.group in ("visual",):
            continue
        if E.compat(t, hw)[0] in ("na", "block") or not E.auto_ok(t, hw):  # 7.5.1: правила платформи (Ryzen)
            continue
        plan.append(i)
    return plan
