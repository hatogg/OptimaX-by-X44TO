"""
OptimaX 7.8 — сценарії гри в профілі (gameprof.py): що зробити з екранами й сном, поки працює гра.

• solo — «лише основний екран»: інші екрани вимикаються на час гри (display.solo_primary), потім повертається
  збережена конфігурація;
• awake — «не гасити екран»: SetThreadExecutionState(ES_CONTINUOUS | ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED). Стан
  належить потоку, що його поставив (потік завершився — Windows його знімає), а sync профілів іде щоразу в новому
  робочому потоці. Тож тримає його окремий постійний потік OptimaX; із закриттям чи падінням OptimaX Windows знімає
  його сама — позначка для цього не потрібна;
• hz — «підняти частоту на час гри»: максимальна частота основного екрана без запису в реєстр; після гри — стара,
  лише якщо за час гри частоту ніхто не змінив.
• vivid (7.9) — насиченість кольорів NVIDIA (Digital Vibrance, vibrance.py) на час гри; після гри — та, що була,
  лише якщо за час гри її ніхто не змінив. Кілька ігор із різною насиченістю — найбільша.

Порядок подій: усе робить Manager.sync профілів (одна черга, E._serial + lock) — якщо гра впала через секунду,
повернення однаково відбудеться ПІСЛЯ застосування. Кінець гри чекає GRACE_S: лаунчер закрився, а процес гри ще
не з'явився (чи гра перезапускається) — сценарій не знімається й не застосовується вдруге.
Що повертати — у позначці в захищеній папці (E.admin_dir("state")) ДО зміни: після падіння OptimaX посеред гри
наступний запуск поверне екрани й частоту (recover).
"""
from __future__ import annotations

import ctypes
import json
import os
import threading
import time

import engine as E
from i18n import tr

SCENES = ("solo", "hz", "vivid", "awake")  # порядок застосування; повернення — у зворотному
SAVED = ("solo", "hz", "vivid")  # що повертати після аварії — у позначці
GRACE_S = 20
RETRY_S = 60  # 7.9 (аудит 2): не повернулося після гри — пробуємо ще раз не частіше
STATE_FILE = "gamescene.json"
ENUM_REGISTRY = -2  # ENUM_REGISTRY_SETTINGS
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2


class Queue:
    """Які сценарії потрібні зараз (чиста логіка). update({гра: {сценарії}}, now) — живі ігри; гра, що зникла,
    ще GRACE_S вважається живою (перехід лаунчер → гра, перезапуск)."""

    def __init__(self, grace: float = GRACE_S):
        self.grace = grace
        self.live: dict = {}
        self.ending: dict = {}

    def update(self, live: dict, now: float) -> None:
        for k, flags in live.items():
            self.ending.pop(k, None)
            self.live[k] = set(flags)
        for k in list(self.live):
            if k not in live and k not in self.ending:
                self.ending[k] = now + self.grace
        for k, t in list(self.ending.items()):
            if t <= now:
                self.ending.pop(k)
                self.live.pop(k, None)

    def wanted(self) -> set:
        return set().union(*self.live.values()) if self.live else set()

    def due(self, now: float) -> bool:
        return any(t <= now for t in self.ending.values())

    def clear(self) -> None:
        self.live.clear()
        self.ending.clear()


class _Awake:
    """Постійний потік, що тримає ES_DISPLAY_REQUIRED (стан SetThreadExecutionState прив'язаний до потоку)."""

    WAIT_S = 2.0  # скільки чекати, поки потік виконає виклик (мікросекунди; запас — на зайнятий GIL)

    def __init__(self, api=None):
        self.want = False
        self.ev = threading.Event()
        self.done = threading.Event()
        self.th = None
        self.ok = True
        self._api = api  # підставний SetThreadExecutionState для тестів

    def _run(self):
        if self._api is not None:
            set_state = self._api
        else:
            k32 = ctypes.windll.kernel32
            k32.SetThreadExecutionState.restype = ctypes.c_uint32
            k32.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
            set_state = k32.SetThreadExecutionState
        held = False
        while True:
            self.ev.wait()
            self.ev.clear()
            if self.want and not held:
                self.ok = bool(set_state(ES_CONTINUOUS | ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED))
                held = self.ok
            elif not self.want and held:
                set_state(ES_CONTINUOUS)
                held = False
            self.done.set()

    def set(self, on: bool) -> bool:
        """-> чи вдалося. 7.8: чекаємо, поки потік справді викличе SetThreadExecutionState, — інакше журнал і
        підсумок профілю брали self.ok від попереднього разу (за замовчуванням True) ще до виклику."""
        self.want = bool(on)
        if not E.IS_WIN and self._api is None:
            return True
        if self.th is None:
            self.th = threading.Thread(target=self._run, name="ox-awake", daemon=True)
            self.th.start()
        self.done.clear()
        self.ev.set()
        if not self.done.wait(self.WAIT_S):
            self.ok = False
        return self.ok if self.want else True


AWAKE = _Awake()


def state_path() -> str:
    return os.path.join(E.admin_dir("state"), STATE_FILE)


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def write_state(state) -> str:
    try:
        p = state_path()
        if not state:
            if os.path.exists(p):
                os.remove(p)
        else:
            E._write_atomic(p, state, durable=True)
        return ""
    except OSError as e:
        return f"{type(e).__name__}: {e}"


def needs_recovery() -> bool:
    st = load_state()
    return bool(st and any(st.get(k) for k in SAVED))


def _on_battery() -> bool:
    import power
    return not power.on_ac()


class Scenes:
    """Застосовані сценарії та що повертати."""

    def __init__(self):
        self.q = Queue()
        self.applied: dict = {}  # сценарій -> що повертати (solo: топологія, hz: {device, old, new}, awake: True,
        # vivid: [[екран, старий, новий]])
        self.levels: dict = {}  # 7.9: гра -> насиченість, % (сценарій vivid)
        self.vivid_pct = 0  # насиченість, яку застосовано зараз
        self.screens: dict = {}  # 7.9 (аудит 2): які екрани були, коли міняли насиченість (vibrance.screens)
        self.gone = False  # насиченість повернуто всюди, крім екрана, якого зараз немає
        self.failed: set = set()  # про що невдале повернення вже сказало в журналі
        self.retry_at = 0.0
        self.err = ""

    def due(self, now: float = None) -> bool:
        now = time.time() if now is None else now
        # 7.9 (аудит 2): ігор немає, а щось не повернулося (драйвер був зайнятий, екран від'єднано) — раніше це чекало
        # закриття OptimaX, а в треї вона живе тижнями
        return self.q.due(now) or bool(self.applied and not self.q.live and now >= self.retry_at)

    def _save(self, log) -> bool:
        """Позначка «що повертати» -> чи записалася."""
        state = {k: v for k, v in self.applied.items() if k in SAVED and v}
        if state.get("vivid") and self.screens:
            state["screens"] = self.screens
        err = write_state(dict(state, ts=int(time.time())) if state else None)
        if err and err != self.err:
            log(tr("v78g.scene_state_fail", err=err))
        self.err = err
        return not err

    def _marked(self, s: str, info, log) -> bool:
        """7.9 (аудит 2): записати, що повертати, ДО зміни. Не записалося (диск повний, папка недоступна) — екран не
        чіпаємо: після падіння OptimaX повертати було б нічим."""
        self.applied[s] = info
        if self._save(log):
            return True
        self.applied[s] = None
        return False

    def sync(self, live: dict, log, now: float = None, levels: dict = None) -> dict:
        """live — {ключ гри: {сценарії}} ігор із профілем, що працюють зараз; levels — {ключ гри: насиченість %}
        для сценарію vivid. -> {ok, fail}."""
        res = {"ok": 0, "fail": 0}
        self.levels.update(levels or {})
        now = time.time() if now is None else now
        self.retry_at = now + RETRY_S
        self.q.update({k: {s for s in v if s in SCENES} for k, v in live.items()}, now)
        want = self.q.wanted()
        # 7.9 (аудит): насиченість змінили в профілі під час гри або закрилася гра з більшою — повертаємо початкову й
        # ставимо нову (раніше нове значення діяло лише після перезапуску гри)
        again = {"vivid"} if "vivid" in want and self._vivid_want() != self.vivid_pct else set()
        for s in reversed(SCENES):  # спершу повернення (частоту — до топології)
            if s in self.applied and (s not in want or s in again):
                ok = self._restore(s, log)
                res["ok" if ok else "fail"] += 1
        if self.gone and "vivid" in want:
            # 7.9 (аудит 2): борг лишився тільки за від'єднаним екраном — він не має вимикати насиченість на решті
            self.applied.pop("vivid", None)
            self.gone = False
        for s in SCENES:
            if s in want and s not in self.applied:
                ok = self._apply(s, log)
                if ok is not None:
                    res["ok" if ok else "fail"] += 1
        return res

    def _apply(self, s: str, log):
        """-> True / False / None (не застосовне тут — не збій)."""
        if s == "vivid":
            return self._apply_vivid(log)
        if s == "awake":
            self.applied["awake"] = True
            ok = AWAKE.set(True)
            log(tr("v78g.awake_on") if ok else tr("v78g.awake_fail"))
            return ok
        import display as D
        if s == "solo":
            saved = D.save_topology()
            if not saved:
                log(tr("v78g.solo_none"))
                self.applied["solo"] = None  # нема що вимикати — і повертати нічого
                return None
            if not self._marked("solo", saved, log):
                return False
            if D.solo_primary(log):
                return True
            self.applied["solo"] = None
            self._save(log)
            return False
        if s == "hz":
            import features as F
            prim = next((d for d in D.displays() if d["primary"]), None)
            if not prim or not D.hz_lower(prim["cur"], prim["max"]):
                self.applied["hz"] = None
                log(tr("v78g.hz_game_same"))
                return None
            rfp = (F.CFG["refresh_power"] or {}).get("enabled")
            if F.eco_active() or (prim["internal"] and _on_battery()) or (rfp and _on_battery()):
                self.applied["hz"] = None  # від батареї й «Еко» низька частота — вибір, а не недогляд
                log(tr("v78g.hz_game_battery"))
                return None
            info = {"device": prim["device"], "old": int(prim["cur"]), "new": int(prim["max"])}
            if not self._marked("hz", info, log):
                return False
            rc = D.set_rate(info["device"], info["new"], persist=False)
            if rc != D.DISP_CHANGE_SUCCESSFUL:
                self.applied["hz"] = None
                self._save(log)
                log(tr("v78g.hz_fail", hz=info["new"], rc=rc))
                return False
            log(tr("v78g.hz_game_on", old=info["old"], new=info["new"]))
            return True
        return None

    def _vivid_want(self) -> int:
        """Найбільша насиченість серед живих ігор, %."""
        return max((self.levels.get(k) or 0 for k, f in self.q.live.items() if "vivid" in f), default=0)

    def _apply_vivid(self, log):
        import vibrance as VB
        pct = self.vivid_pct = self._vivid_want()
        if pct not in VB.LEVELS:
            self.applied["vivid"] = None
            return None
        items = VB.plan(pct)
        if not items:
            self.applied["vivid"] = None
            log(tr("v79.vivid_same", pct=pct) if VB.available() else tr("v79.vivid_na"))
            return None
        self.screens, self.gone = VB.screens(), False
        if not self._marked("vivid", items, log):
            return False
        failed = VB.set_levels(items)
        done = [it for it in items if it not in failed]
        self.applied["vivid"] = done or None
        self._save(log)
        if not done:
            log(tr("v79.vivid_fail"))
            return False
        log(tr("v79.vivid_on", pct=pct))
        return True

    def _restore(self, s: str, log) -> bool:
        info = self.applied.pop(s, None)
        if s == "awake":
            AWAKE.set(False)
            log(tr("v78g.awake_off"))
            return True
        ok = self._back(s, info, log)
        if not ok:
            self.applied[s] = info  # не вдалося — due() спробує ще, а також закриття OptimaX / наступний запуск
        self._save(log)
        return ok

    def _back(self, s: str, info, log) -> bool:
        """7.9 (аудит 2): повернути сценарій; про ту саму невдачу журнал пише раз, а не щохвилини."""
        out = []
        if s == "vivid":
            import vibrance as VB
            items = VB.valid_items(info)
            if not items:
                return True  # нічого не міняли чи зіпсована позначка — повертати нічого
            state = VB.restore(items, self.screens, self.gone)
            self.gone = state == "gone"
            ok = state == "ok"
            out.append(tr({"ok": "v79.vivid_back", "fail": "v79.vivid_back_fail"}.get(state, "v79.vivid_wait")))
        else:
            ok = restore_one(s, info, out.append)
        if ok or s not in self.failed:
            for line in out:
                log(line)
        (self.failed.discard if ok else self.failed.add)(s)
        return ok

    def stop_all(self, log) -> dict:
        """OptimaX закривається: повернути все одразу (без очікування GRACE_S)."""
        self.q.clear()
        return self.sync({}, log)

    def recover(self, log) -> dict:
        """Запуск після аварії посеред гри: повернути екрани й частоту з позначки."""
        st = load_state() or {}
        res = {"did": False, "fail": 0}
        self.screens = st["screens"] if isinstance(st.get("screens"), dict) else {}
        self.retry_at = time.time() + RETRY_S
        for s in ("vivid", "hz", "solo"):
            if st.get(s):
                res["did"] = True
                if not self._back(s, st.get(s), log):
                    res["fail"] += 1
                    # 7.9 (аудит): що не повернулося (драйвер ще не готовий одразу після входу) — лишається за нами:
                    # наступна синхронізація чи закриття OptimaX спробує ще. Раніше запис лежав лише у файлі, і перша
                    # ж гра зі сценарієм затирала його — насиченість чи частота лишалися ігровими назавжди
                    self.applied[s] = st[s]
        self._save(log)
        return res


def restore_one(s: str, info, log) -> bool:
    import display as D
    if not info:
        return True
    if s == "solo":
        return D.restore_topology(info, log)
    if s == "hz":
        if not (isinstance(info, dict) and D.valid_device(info.get("device"))
                and all(isinstance(info.get(k), int) and not isinstance(info.get(k), bool) and 1 < info[k] <= D.MAX_HZ
                        for k in ("old", "new"))):
            return True  # зіпсована позначка — повертати за нею нічого
        cur = D.modes_of(info["device"]).get("cur")
        if cur is not None and not D.hz_same(cur, info["new"]):
            log(tr("v78g.hz_game_changed", hz=cur))  # частоту за час гри змінили не ми — лишаємо
            return True
        old = max(info["old"], _registry_hz(info["device"]))
        rc = D.set_rate(info["device"], old, persist=False)
        if rc != D.DISP_CHANGE_SUCCESSFUL and not D.reset_to_registry(info["device"]):
            log(tr("v78g.hz_back_fail", hz=old, rc=rc))
            return False
        log(tr("v78g.hz_back", hz=old))
        return True
    return True


def _registry_hz(device: str) -> int:
    """7.9 (аудит 2): частота робочого столу з реєстру — або 0 (не прочиталась, інша роздільність: там досі чийсь
    повноекранний режим, його не чіпаємо). Гра могла ввімкнути свій режим (60 Гц) ще до того, як OptimaX її помітила:
    тоді «початкова» частота — ігрова, і після гри робочий стіл 144 Гц лишався на 60. Беремо лише вищу за записану:
    нижча в реєстрі означає, що вищу поставлено тимчасово ще до гри, — її й повертаємо, як раніше."""
    import display as D
    if not E.IS_WIN or E.DRY_RUN:
        return 0
    try:
        u, reg, cur = D._u32(), D._dm(), D._dm()
        if not (u.EnumDisplaySettingsW(device, ENUM_REGISTRY, ctypes.byref(reg))
                and u.EnumDisplaySettingsW(device, D.ENUM_CURRENT, ctypes.byref(cur))):
            return 0
    except (OSError, AttributeError):
        return 0
    if (reg.dmPelsWidth, reg.dmPelsHeight) != (cur.dmPelsWidth, cur.dmPelsHeight):
        return 0
    hz = int(reg.dmDisplayFrequency)
    return hz if 1 < hz <= D.MAX_HZ else 0


SCENE = Scenes()
