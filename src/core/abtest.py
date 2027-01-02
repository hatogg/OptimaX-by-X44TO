"""
OptimaX — розумна оптимізація: замір до змін, застосування, замір після, і лишаємо тільки те, що не шкодить.

Session — лише логіка, без інтерфейсу й без системних викликів (її перевіряють тести на симульованих замірах):
    a = s.next()        наступна дія: measure | apply | undo | reboot | done
    s.feed(metric)      результат заміру: {"avg": FPS, "low1": FPS}
    s.ok(applied=[…])   дію apply/undo/reboot виконано (applied — що справді застосувалося)

Як шукаємо винних: якщо після змін стало гірше, відкочуємо половину підозрюваних і міряємо ще раз.
Повернулося до норми — винний у відкоченій половині, ні — в іншій. Так за 4–5 замірів знаходимо
1–2 зміни, які шкодять саме цьому ПК, а решту залишаємо.

Перевіряються лише зміни, що діють одразу. Ті, що потребують перезавантаження, міряються разом
(OptimaX перезавантажує ПК і продовжує сам); якщо регрес пояснити не вдалося — пропонуємо відкотити все.
"""
from __future__ import annotations

import math
import time

PERF_GROUPS = ("perf", "gaming", "hw", "lite", "svc", "visual", "laptop")
MIN_NOISE = 0.02  # навіть стабільний тест «гуляє» на 1–2% між запусками
MAX_ROUNDS = 12
MAX_CULPRITS = 2
# 7.5.3: заміри «після» показали «гірше» — спершу ще стільки замірів того ж стану, і лише тоді пошук шкоди: у 7.5.2
# бейдж «гірше» ставили три заміри «після», навіть коли 1% low ледь перевищив поріг, а пошук погіршення не підтвердив
RECHECK_RUNS = 2
# Скільки замірів «до» і «після» (6.4): медіана трьох прогонів не зсувається від одного невдалого, а розкид між
# ними показує похибку — приріст, менший за неї, не вважається доведеним.
BASE_RUNS = 3
AFTER_RUNS = 3
# 7.7.1: заміри «до» розкидані понад UNSTABLE (ноутбук гріється чи працює від батареї, у фоні оновлення) — ще заміри до
# BASE_RUNS_MAX; не вщухло — зупиняємося до будь-яких змін. З такою похибкою ні приріст, ні шкоду не довести, а пошук
# винної зміни бачить лише випадковість (звіт 7.7.0: похибка ±30.9%, −43%, причину не знайдено)
UNSTABLE = 0.10
BASE_RUNS_MAX = 5
MEDIAN_EFF = 1.57  # дисперсія медіани ≈ π/2 дисперсії середнього
# 7.8: похибка, з якою результат щось означає. Звіт i5-3570K + P106: 3+3 заміри з розкидом ~3,5% дали похибку ±10%, і
# −9,8% записано як «без змін». Тепер заміри «до» додаються, поки очікувана похибка не стане ≤ TARGET_MARGIN (GPU-тест
# сам — до BASE_RUNS_PRECISE; у грі кожен замір просить людину, тож до BASE_RUNS_MAX), а «після» — стільки ж, скільки
# «до». Лишилася похибка понад BLIND_MARGIN — чесно «тест не бачить різниці», а не «без змін».
TARGET_MARGIN = 0.04
BLIND_MARGIN = 0.05
LEAN = 1.5  # 7.9: % — скільки FPS «у межах похибки» вже вважаємо нахилом у мінус (1% low — удвічі більше)
BASE_RUNS_PRECISE = 8
# 7.9: прогрів — заміри, які не рахуються. Ноутбук перші хвилини тримає турбо, а нагрівшись, осідає: «до» виходило
# холодним, «після» гарячим, і навіть зміни без жодного ефекту давали −2…−3% (звіти 7.8: п'ять ноутбуків — і жодного
# плюса). А після перезавантаження тест ішов, поки Windows ще довантажувала автозапуск (i7-12650H + RTX 4060: −20,5% з
# похибкою ±37%). Тож на ноутбуці перед «до» і «після», а після перезавантаження — на будь-якому ПК, тест іде вхолосту,
# поки SETTLE_RUNS замірів поспіль не зійдуться в межах SETTLE_SPREAD (не більше SETTLE_MAX). У грі не робимо: там
# кожен замір просить людину.
SETTLE_RUNS = 3
SETTLE_MAX = 6
SETTLE_SPREAD = 0.02
# 7.9 (аудит 2): настільний ПК теж гріється: лише −2 % від нагріву ховали половину справжніх приростів у 3 %, а −4 % —
# майже всі. Прогрів тут коротший: поки два заміри поспіль не зійдуться (щонайбільше DESK_MAX), а після застосування змін —
# один (карта встигла охолонути)
DESK_MAX = 4
DESK_SPREAD = 0.005
# 7.10: контрольні заміри після автоматичного відкату. Звіт Ryzen 5 240 + RTX 4050: 263 → 254 FPS, 10 змін відкочено, а
# наступна сесія почалася з тих самих 253,5 — мінус дали нагрів чи фон, а не зміни. Тепер це видно одразу
VERIFY_RUNS = 3
# 7.10: нижче SLOW_FPS замір бере легшу сцену (scene = "lite"), бо за 30 с кадрів замало, а 1,3 → 1,2 FPS — це вже
# «−7,7 %» (звіти Pentium N3540). Нижче WEAK_FPS і на ній — тест про зміни Windows нічого не скаже: нічого не міняємо
SLOW_FPS = 25
WEAK_FPS = 3
MEASURE_LABELS = ("settle", "base", "base_more", "base_prec", "after", "recheck", "probe", "confirm", "check")
# Двосторонній 95% квантиль Стьюдента за ступенями свободи: розкид, оцінений лише з 3 прогонів, сам неточний,
# тож множник більший за «2 сигми» (з 3+3 замірами — 2.78, з 5+5 — 2.31).
_T95 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 12: 2.18,
        16: 2.12, 20: 2.09, 30: 2.04}


def t95(df: int) -> float:
    """Множник похибки для df ступенів свободи; без оцінки розкиду (df ≤ 0) — 2, як для відомого розкиду."""
    if df <= 0:
        return 2.0
    # 7.8 (аудит): df між рядками таблиці — квантиль найближчого МЕНШОГО df (він більший, тобто обережніший);
    # раніше брався більший df, і похибка виходила до ~2% заниженою
    best = None
    for k in sorted(_T95):
        if k <= df:
            best = _T95[k]
    return best if df <= 30 else 1.96


def split_plan(ids, tweaks: dict) -> tuple:
    """-> (live — продуктивність, діють одразу; boot — продуктивність після перезавантаження; other — решта)."""
    live, boot, other = [], [], []
    for tid in ids:
        t = tweaks.get(tid)
        if t is None:
            continue
        if t.group in PERF_GROUPS and t.reversible and not t.custom:
            (boot if t.reboot else live).append(tid)
        else:
            other.append(tid)
    return live, boot, other


def _median(vals: list) -> float:
    v = sorted(vals)
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def mean_metric(ms: list) -> dict:
    """Центр кількох замірів — медіана кожної метрики (назва лишилася з 6.3, де це було середнє)."""
    if not ms:
        return {"avg": 0.0, "low1": 0.0, "low01": 0.0}
    return {k: round(_median([m.get(k) or m["avg"] for m in ms]), 2) for k in ("avg", "low1", "low01")}


BENCH_NOISE = 2.5  # %: менше за це два поодинокі GPU-тести різняться й самі (розкид 0,6–1 % на кожен)


def bench_noise(hist: list, res: dict) -> float:
    """7.9 (аудит 2): похибка (%) порівняння двох балів GPU-тесту на цьому ПК. Власний розкид тесту — різниці між
    сусідніми такими самими тестами, між якими OptimaX нічого не змінював (delta при changes = 0): 95 % таких різниць
    менші за 2,9 їхньої медіани. Досі «стало швидше» писалося від +1 %, а це половина звичайних повторів."""
    import gpubench as GB
    ds = [abs(h["delta"]) for h in hist or [] if h is not res and h.get("delta") is not None and h.get("changes") == 0
          and h.get("ts") != res.get("ts") and all(h.get(k) == res.get(k) for k in ("preset", "mode"))
          and h.get("kind", "own") == res.get("kind", "own") and GB.same_gpu(h, res)]
    return round(max(BENCH_NOISE, 2.9 * _median(ds) if len(ds) >= 3 else 0), 1)


def cv(ms: list, key: str = "avg"):
    """Відносний розкид між замірами (None, якщо замір один)."""
    v = [m[key] for m in ms if m.get(key)]
    if len(v) < 2:
        return None
    mean = sum(v) / len(v)
    return math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1)) / mean if mean else None


def rel(x: float, base: float) -> float:
    return (x - base) / base if base else 0.0


def _metric_ok(m) -> bool:
    return isinstance(m, dict) and all(isinstance(m.get(k), (int, float)) and not isinstance(m.get(k), bool)
                                       for k in ("avg", "low1")) and m["avg"] > 0


class Session:
    def __init__(self, live=(), boot=(), other=(), mode: str = "new", provider: str = "gpu", game: str = None,
                 laptop: bool = False):
        self.mode = mode  # new — нові зміни; audit — перевірка вже застосованих
        self.provider = provider  # gpu / cpu — тести OptimaX; game — ваша гра через PresentMon
        self.game = game
        self.live, self.boot, self.other = list(live), list(boot), list(other)
        self.stage = "init"
        self.base, self.after, self.probes = [], [], []
        self.current = None  # замір поточного стану (усе застосоване, крім прибраних)
        self.overall = None  # результат «після» щодо «до»: better | same | worse
        self.queue, self.half, self.removed = [], [], []
        self.scan_halves, self.scan_i = [], 0
        self.purpose = None
        self.rounds = 0
        self.result = None
        self.final = None
        self.pending = None
        self.checks = []  # 7.1.1: заміри перевірки поточного підозрюваного (винним він стає лише за двома)
        self.recheck = []  # 7.5.3: контрольні заміри, коли «після» вийшло гірше (вони ж додаються до after)
        self.skipped = []  # 7.5.3: зміни, які не вдалося тимчасово відкотити чи повернути, — у пошуку не беруть участі
        self.events = []  # [(ключ, параметри)] — для журналу в інтерфейсі
        self.power = ""  # 7.5.1: "ac" / "battery" — від чого живився ноутбук під час першого заміру
        self.laptop = int(bool(laptop))  # 7.9: ноутбук — прогрів перед «до» і «після»
        self.booted = 0  # 7.9: зміни діють після перезавантаження — «після» починається з прогріву
        self.warm = []  # 7.9: заміри прогріву поточного кроку (у порівняння не йдуть)
        self.scene = ""  # 7.10: "lite" — легша сцена GPU-тесту, одна на всю сесію
        self.verify = []  # 7.10: контрольні заміри після відкату (сесію вже підсумовано, у файл не пишемо)
        self.gpu_via = ""  # 7.4.3: "mesa" — GPU-тест цієї сесії йде через Mesa (бали з Mesa — лише між собою)
        self.ts = int(time.time())

    # ── збереження (продовжити після перезавантаження) ──
    def to_dict(self) -> dict:
        return {k: v for k, v in vars(self).items()}

    @classmethod
    def from_dict(cls, d: dict, tweaks: dict = None) -> "Session":
        """7.1.1: settings.json пише будь-яка програма користувача, а відновлена сесія виконує свою дію pending з
        правами адміністратора. Тож беремо лише відомі ключі потрібних типів, а id змін — лише з каталогу, не
        ризиковані, не «лише вручну» й не прибрані; pending — лише з id власного плану сесії, інакше її відкидаємо
        (next() збудує дію заново з перевірених списків). tweaks — каталог (за замовчуванням engine.BY_ID)."""
        if tweaks is None:
            import engine as E
            tweaks = E.BY_ID
        s = cls()
        d = d if isinstance(d, dict) else {}
        for k, v in d.items():
            if k in _FIELDS and isinstance(v, _FIELDS[k]) and not isinstance(v, bool):
                setattr(s, k, v)
        s.events = [e for e in s.events if isinstance(e, (list, tuple)) and len(e) == 2 and isinstance(e[0], str)
                    and isinstance(e[1], dict)]
        if s.mode not in ("new", "audit") or s.stage not in _STAGES or s.provider not in ("gpu", "cpu", "game"):
            raise ValueError("bad smart session")
        if s.gpu_via not in ("", "mesa"):
            s.gpu_via = ""
        if s.scene not in ("", "lite"):
            s.scene = ""
        if s.power not in ("", "ac", "battery"):
            s.power = ""

        def ok_id(tid) -> bool:
            t = tweaks.get(tid) if isinstance(tid, str) else None
            return bool(t) and not (getattr(t, "risky", "") or getattr(t, "retired", "") or getattr(t, "custom", False)
                                    or not getattr(t, "p", ""))
        plan = [i for i in s.live + s.boot + s.other if ok_id(i)]
        live, boot, other = split_plan(plan, tweaks)
        s.live = [i for i in s.live if i in live]
        s.boot = [i for i in s.boot if i in boot]
        s.other = [i for i in s.other if i in plan and i not in s.live + s.boot]
        own = set(s.live + s.boot + s.other)
        s.skipped = [i for i in dict.fromkeys(s.skipped) if ok_id(i) and i not in own]
        for k in ("queue", "half", "removed"):
            setattr(s, k, [i for i in getattr(s, k) if i in own])
        s.scan_halves = [[i for i in h if i in own] for h in s.scan_halves if isinstance(h, list)]
        for k in ("base", "after", "probes", "checks", "recheck", "warm"):
            setattr(s, k, [m for m in getattr(s, k) if _metric_ok(m)])
        for k in ("current", "final"):
            if getattr(s, k) is not None and not _metric_ok(getattr(s, k)):
                setattr(s, k, None)
        a = s.pending
        if a is not None:
            ids = a.get("ids", [])
            # 7.8 (аудит): замір — лише з відомою міткою (feed читає a["label"])
            if a.get("do") not in ("measure", "apply", "undo", "reboot") or not isinstance(ids, list) or \
                    any(i not in own for i in ids) or (a.get("do") in ("apply", "undo") and not ids) or \
                    (a.get("do") == "measure" and a.get("label") not in MEASURE_LABELS):
                s.pending = None
        return s

    # ── оцінка ──
    @property
    def baseline(self) -> dict:
        return mean_metric(self.base)

    @property
    def noise(self) -> float:
        """Розкид одного заміру щодо інших (за замірами «до»)."""
        c = cv(self.base)
        return MIN_NOISE if c is None else max(MIN_NOISE, c)

    def unstable(self) -> bool:
        """7.7.1: заміри «до» надто різні, щоб порівнювати з ними."""
        c = cv(self.base)
        return c is not None and c > UNSTABLE

    def max_base(self) -> int:
        """7.8: скільки замірів «до» можна зробити заради точності."""
        return BASE_RUNS_MAX if self.provider == "game" else BASE_RUNS_PRECISE

    def expected_margin(self) -> float:
        """7.8: похибка, яка буде, якщо «після» дасть стільки ж замірів із тим самим розкидом, що й «до»."""
        c, n = cv(self.base), len(self.base)
        if c is None:
            return MIN_NOISE
        return max(MIN_NOISE, t95(2 * n - 2) * math.sqrt(MEDIAN_EFF * 2 * c * c / n))

    def settling(self) -> bool:
        """7.9: чи потрібен ще один замір прогріву перед «до» / «після»."""
        most, runs, spread = self._settle_plan()
        if self.provider == "game" or len(self.warm) >= most:
            return False
        v = [m["avg"] for m in self.warm[-runs:]]
        return len(v) < runs or (max(v) - min(v)) / _median(v) > spread

    def _settle_plan(self) -> tuple:
        """-> (не більше замірів прогріву, скільки поспіль мають зійтися, у яких межах)."""
        if self.laptop or (self.stage == "after" and self.booted):
            return SETTLE_MAX, SETTLE_RUNS, SETTLE_SPREAD
        return (1, 1, DESK_SPREAD) if self.stage == "after" else (DESK_MAX, 2, DESK_SPREAD)

    def _settle(self) -> dict:
        return self._act("measure", label="settle", n=len(self.warm) + 1, of=self._settle_plan()[0])

    def after_runs(self) -> int:
        """Стільки ж замірів «після», скільки «до»: інакше похибка «після» не менша за ту, що вимагали від «до»."""
        return max(AFTER_RUNS, len(self.base))

    def blind(self) -> bool:
        """7.8: похибка порівняння така, що різниці, яку дають зміни Windows, тест не побачить."""
        return bool(self.base and self.after) and self.margin("avg") > BLIND_MARGIN

    def margin(self, key: str = "avg", after: list = None) -> float:
        """Похибка порівняння медіан «до» і «після»: 2 стандартні похибки різниці (≈95%), не менше MIN_NOISE."""
        floor = {"avg": MIN_NOISE, "low1": 2 * MIN_NOISE, "low01": 4 * MIN_NOISE}[key]
        cb = cv(self.base, key)
        after = self.after if after is None else after
        ca = cv(after, key) if len(after) > 1 else cb
        df = (len(self.base) - 1 if cb is not None else 0) + (len(after) - 1 if len(after) > 1 else 0)
        cb = floor if cb is None else cb
        ca = floor if ca is None else ca
        se2 = MEDIAN_EFF * (cb ** 2 / max(1, len(self.base)) + ca ** 2 / max(1, len(after)))
        return max(floor, t95(df) * math.sqrt(se2))

    def _cmp(self, m: dict, ref: dict) -> str:
        # 7.1.1: поріг для 1% low — за розкидом самого 1% low, а не «3 × розкид середнього FPS»: 1% low «гуляє»
        # сильніше, і випадкове коливання часто сприймалося як «без цієї зміни краще»
        c = cv(self.base, "low1")
        na, nl = self.noise, (2 * MIN_NOISE if c is None else max(2 * MIN_NOISE, c))
        ta, tl = max(na * 1.5, 0.02), max(nl * 1.5, 0.04)
        da, dl = rel(m["avg"], ref["avg"]), rel(m["low1"], ref["low1"])
        if da < -ta or dl < -tl:
            return "worse"
        if da > ta or dl > tl:
            return "better"
        return "same"

    def verdict(self, m: dict) -> str:
        """better | same | worse щодо заміру до змін, з урахуванням розкиду між замірами."""
        return self._cmp(m, self.baseline)

    def after_verdict(self) -> str:
        """Медіана замірів «після» проти медіани «до»: зміна має перевищити похибку (margin), інакше same."""
        return self.decided()[0]

    def decided(self) -> tuple:
        """7.5.3: (вердикт, метрика, що його визначила: avg | low1 | "") — щоб підсумок показав саме її похибку,
        а не похибку середнього FPS, коли «гірше» поставив 1% low."""
        m, b = mean_metric(self.after), self.baseline
        da, dl = rel(m["avg"], b["avg"]), rel(m["low1"], b["low1"])
        ma, ml = self.margin("avg"), self.margin("low1")
        if da < -ma:
            return "worse", "avg"
        if dl < -ml:
            return "worse", "low1"
        if da > ma:
            return "better", "avg"
        if dl > ml:
            return "better", "low1"
        return "same", ""

    def delta(self, m: dict) -> dict:
        b = self.baseline
        out = {"avg": round(rel(m["avg"], b["avg"]) * 100, 1), "low1": round(rel(m["low1"], b["low1"]) * 100, 1)}
        if m.get("low01") and b.get("low01"):
            out["low01"] = round(rel(m["low01"], b["low01"]) * 100, 1)
        return out

    # ── кроки ──
    def _act(self, do: str, **kw) -> dict:
        self.pending = dict(do=do, **kw)
        return self.pending

    def _log(self, key: str, **kw) -> None:
        self.events.append((key, kw))

    def applied_live(self) -> list:
        return [i for i in self.live if i not in self.removed]

    def exclude(self, ids) -> list:
        """7.5.3: зміни, які не вдалося тимчасово відкотити (лишилися застосованими) чи повернути (лишилися
        відкоченими), прибираємо з пошуку, а не зупиняємо всю сесію (у 7.5.1–7.5.2 одна така зміна — напр.
        «Оптимізація ігор у вікні» — зупиняла пошук). Їхній стан далі не змінюється, тож у кожному наступному
        замірі він однаковий і порівняння лишається чесним. -> які id справді прибрано."""
        bad = [i for i in dict.fromkeys(ids) if i in self.live or i in self.boot]
        if not bad:
            return []
        for i in bad:
            if i not in self.skipped:
                self.skipped.append(i)

        def drop(xs):
            return [x for x in xs if x not in bad]
        self.live, self.boot = drop(self.live), drop(self.boot)
        self.queue, self.half = drop(self.queue), drop(self.half)
        self.scan_halves = [drop(h) for h in self.scan_halves]
        return bad

    def _halves(self, ids: list) -> tuple:
        k = len(ids) // 2
        return ids[:k], ids[k:]

    def next(self) -> dict:
        if self.pending:
            return self.pending
        st = self.stage
        if st in ("probe", "reapply", "confirm", "restore") and not self.half:
            # 7.5.3: усю перевірювану половину прибрано з пошуку (exclude) — міряти нема чого, ідемо далі
            self.checks = []
            if self.purpose == "scan" and st in ("probe", "reapply"):
                self.scan_i += 1
                self.stage = "scan"
            else:
                self.stage = "search"
            return self.next()
        if st == "init":
            if self.mode == "audit" and self.live:
                return self._act("undo", ids=list(self.live), why="audit")
            self.stage = "base"
            return self.next()
        if st == "base":
            if not self.base and self.settling():
                return self._settle()
            if len(self.base) < BASE_RUNS:
                return self._act("measure", label="base", n=len(self.base) + 1)
            if self.mode == "new" and self.unstable():  # у «перевірці» зміни вже відкочено — там не зупиняємось
                if len(self.base) < BASE_RUNS_MAX:
                    return self._act("measure", label="base_more", n=len(self.base) + 1)
                return self._finish("unstable")
            em = self.expected_margin()
            if em > TARGET_MARGIN and len(self.base) < self.max_base():
                return self._act("measure", label="base_prec", n=len(self.base) + 1, of=self.max_base(),
                                 m=round(em * 100, 1))
            self.stage = "apply"
            return self.next()
        if st == "apply":
            ids = (self.other + self.live + self.boot) if self.mode == "new" else list(self.live)
            return self._act("apply", ids=ids, why="apply")
        if st == "reboot":
            return self._act("reboot")
        if st == "after":
            if not self.after and self.settling():
                return self._settle()
            if len(self.after) < self.after_runs():  # стільки ж, скільки «до»: приріст має перевищити похибку
                return self._act("measure", label="after", n=len(self.after) + 1, of=self.after_runs())
            if self.provider != "game" and self.blind() and len(self.after) < BASE_RUNS_PRECISE:
                # 7.9: «до» було рівним, а «після» розкидало (фонове завантаження, нагрів) — ще заміри, а не вердикт
                # за трьома. Умова — лише похибка, а не знак результату, тож «добирати» до бажаного не можна
                return self._act("measure", label="after", n=len(self.after) + 1, of=BASE_RUNS_PRECISE)
            v = self.after_verdict()
            self.current = self.final = mean_metric(self.after)
            self.overall = v
            if v == "worse" and not self.recheck:
                # 7.5.3: перш ніж шукати винну — ще 2 заміри того ж стану. Один невдалий набір «після» (у 7.5.2:
                # 1% low −4.8% на Ryzen) інакше давав або «гірше, причину не знайдено», або «винну» навмання: будь-який
                # звичайний замір без підозрюваної виглядав «кращим» за той невдалий набір
                self._log("sm.ev_recheck", **self.delta(self.current))
                self.stage = "recheck"
                return self.next()
            return self._after_done(v)
        if st == "recheck":
            if len(self.recheck) < RECHECK_RUNS:
                return self._act("measure", label="recheck", n=len(self.recheck) + 1)
            # контрольні заміри вже в after: вердикт — за всіма замірами поточного стану, з похибкою за ними ж
            v = self.after_verdict()
            self.current = self.final = mean_metric(self.after)
            self.overall = v
            if v != "worse":
                self._log("sm.ev_recheck_ok")
            return self._after_done(v)
        if st == "scan":
            if self.scan_i >= len(self.scan_halves) or self.rounds >= MAX_ROUNDS:
                return self._finish("fixed" if self.removed else self.overall)
            self.half, self.purpose = list(self.scan_halves[self.scan_i]), "scan"
            self.stage = "probe"
            return self._act("undo", ids=list(self.half), why="probe")
        if st == "search":
            if self.rounds >= MAX_ROUNDS or not self.queue:
                return self._finish("fixed" if self.removed else ("unexplained" if self.overall == "worse"
                                                                  else self.overall))
            if len(self.queue) == 1:
                self.half, self.stage = list(self.queue), "confirm"
                return self._act("undo", ids=list(self.half), why="culprit")
            self.half, self.purpose = list(self._halves(self.queue)[0]), "search"
            self.stage = "probe"
            return self._act("undo", ids=list(self.half), why="probe")
        if st == "probe":
            return self._act("measure", label="probe", n=self.rounds + 1)
        if st == "reapply":
            return self._act("apply", ids=list(self.half), why="reapply")
        if st == "confirm":
            return self._act("measure", label="check", n=len(self.removed) + 1)
        if st == "restore":
            return self._act("apply", ids=list(self.half), why="restore")
        if st == "verify":
            if len(self.verify) < VERIFY_RUNS:
                return self._act("measure", label="verify", n=len(self.verify) + 1, of=VERIFY_RUNS)
            self.stage = "done"
            return dict(do="done", result=self.result)
        if st == "done":
            return dict(do="done", result=self.result)
        raise ValueError(st)

    def verify_result(self) -> str:
        """7.10: чи повернувся FPS після відкату. back — так; low — досі нижчий понад похибку, тож мінус дали не
        відкочені зміни; unclear — заміри надто різні, щоб сказати; "" — перевірку не завершено."""
        if len(self.verify) < VERIFY_RUNS or not self.base:
            return ""
        m, b = mean_metric(self.verify), self.baseline
        if any(rel(m[k], b[k]) < -self.margin(k, self.verify) for k in ("avg", "low1")):
            return "low"
        return "unclear" if self.margin("avg", self.verify) > BLIND_MARGIN else "back"

    def _after_done(self, v: str) -> dict:
        """Вердикт «після» відомий (з контрольними замірами, якщо були): шукати шкоду чи завершувати."""
        live = self.applied_live()
        if v == "same" and self.blind():
            # 7.8: з такою похибкою «у межах похибки» нічого не каже, а пошук шкідливої половини бачив би лише шум
            return self._finish("blind")
        if v == "worse":
            self._log("sm.ev_worse", **self.delta(self.current))
            if not live:
                return self._finish("unexplained")
            self.queue, self.stage = live, "search"
        elif len(live) >= 4:  # навіть якщо загалом краще — шукаємо зміну, що тихо з'їдає частину приросту
            self.scan_halves, self.scan_i, self.stage = list(self._halves(live)), 0, "scan"
        else:
            return self._finish(v)
        return self.next()

    def _finish(self, result: str) -> dict:
        if result == "fixed" and self.final and self.verdict(self.final) == "worse":
            # 7.9 (аудит): одну винну прибрано, а FPS досі нижчий, ніж до змін (шкодить ще щось, зокрема зміни після
            # перезавантаження: їх поодинці не міряємо). Зелене «шкідливі прибрано» лишало людині цей мінус
            result = "unexplained"
        self.result = result
        self.stage = "done"
        self.pending = None
        kw = {"n": len(self.removed)}
        if result == "blind":
            kw["m"] = round(self.margin("avg") * 100, 1)
        self._log(f"sm.ev_{result}", **kw)
        return dict(do="done", result=result)

    def ok(self, applied=None) -> None:
        """Дію apply/undo/reboot виконано. applied — id, які після дії справді є в журналі змін."""
        a, self.pending = self.pending, None
        if not a:
            return
        why = a.get("why")
        if a["do"] == "reboot" or why == "apply":
            self.warm = []  # 7.9: «після» прогрівається заново
        if a["do"] == "undo" and why == "audit":
            self.stage = "base"
        elif a["do"] == "apply" and why == "apply":
            if applied is not None:
                have = set(applied)
                self.live = [i for i in self.live if i in have]
                self.boot = [i for i in self.boot if i in have]
            self._log("sm.ev_applied", n=len(a["ids"]))
            self.stage = "reboot" if (self.boot and self.mode == "new") else "after"
        elif a["do"] == "apply" and why == "reapply":
            if self.purpose == "scan" and self.stage == "reapply":
                self.stage = "scan"
            else:
                self.stage = "search"
        elif a["do"] == "apply" and why == "restore":
            if self.half:  # 7.5.3: підозрювану могли щойно прибрати з пошуку (exclude)
                self._log("sm.ev_false", id=self.half[0])
            self.stage = "search"
            self.queue = []  # підозра не підтвердилась — більше не шукаємо
        elif a["do"] == "reboot":
            self.booted = 1
            self.stage = "after"

    def feed(self, m: dict) -> None:
        a, self.pending = self.pending, None
        src = m
        m = {"avg": float(m["avg"]), "low1": float(m.get("low1") or m["avg"]),
             "low01": float(m.get("low01") or m.get("low1") or m["avg"])}
        for k in ("fg", "fg_mixed"):  # 7.8 (аудит): позначка генерації кадрів — для перевірки «до/після» у діалозі
            if isinstance(src.get(k), bool):
                m[k] = src[k]
        label_ = a["label"] if a else "base"
        if label_ == "verify":
            self.verify.append(m)
        elif label_ == "settle":
            self.warm.append(m)
            self._log("sm.ev_settle", n=len(self.warm), avg=round(m["avg"], 1))
        elif label_ in ("base", "base_more", "base_prec"):
            self.base.append(m)
            self._log("sm.ev_base", n=len(self.base), avg=round(m["avg"], 1))
        elif label_ == "after":
            self.after.append(m)
            self._log("sm.ev_after", avg=round(m["avg"], 1), d=self.delta(m)["avg"])
        elif label_ == "recheck":
            self.recheck.append(m)
            self.after.append(m)  # той самий стан, що й «після»: більше замірів — точніша медіана й похибка
            self._log("sm.ev_after", avg=round(m["avg"], 1), d=self.delta(m)["avg"])
        elif label_ == "probe":
            self.rounds += 1
            self.probes.append(m)
            hit = self._cmp(m, self.current) == "better"  # без цієї половини стало краще → шкода в ній
            self._log("sm.ev_probe_hit" if hit else "sm.ev_probe_miss", n=len(self.half))
            if self.purpose == "scan":
                if hit:
                    self.queue, self.purpose = list(self.half), "search"
                else:
                    self.scan_i += 1
            else:
                self.queue = self.half if hit else [i for i in self.queue if i not in self.half]
            self.stage = "reapply"
        elif label_ == "check":
            self.probes.append(m)
            c = self.half[0]
            # 7.1.1: один замір проти поточного стану в ~6–9% сесій «знаходив» винною нешкідливу зміну (і писав це в
            # докази harm). Тепер винна — лише якщо й другий замір без неї кращий за поріг, і медіана обох теж;
            # перший невдалий замір одразу знімає підозру.
            self.checks = list(self.checks or []) + [m]

            def gain(x: dict) -> bool:
                return (self._cmp(x, self.current) == "better"
                        # 7.9 (аудит): «вже не гірше» щось доводить, лише якщо поточний стан сам гірший за verdict():
                        # за втрати 2–3 % він і так «без змін», і винною ставала перша-ліпша нешкідлива зміна
                        or (self.overall == "worse" and self.verdict(self.current) == "worse"
                            and self.verdict(x) != "worse"))
            ok = gain(m)
            if ok and len(self.checks) < 2:
                return  # стадія confirm лишається: next() попросить другий замір
            m = mean_metric(self.checks)
            ok = ok and gain(m)
            self.checks = []
            if ok:
                self.removed.append(c)
                self.current = self.final = m
                self._log("sm.ev_culprit", id=c)
                live = self.applied_live()
                if len(self.removed) >= MAX_CULPRITS or self.rounds >= MAX_ROUNDS:
                    self.queue, self.stage = [], "search"
                elif self.verdict(m) == "worse":
                    self.queue, self.stage = live, "search"
                elif len(live) >= 4:  # може бути ще одна — швидко перевіряємо обидві половини
                    self.scan_halves, self.scan_i, self.stage = list(self._halves(live)), 0, "scan"
                else:
                    self.queue, self.stage = [], "search"
            else:
                self.stage = "restore"  # без неї не краще — повертаємо

    # ── підсумок ──
    def summary(self) -> dict:
        final = self.final or (mean_metric(self.after) if self.after else None)
        delta = self.delta(final) if (final and self.base) else None
        mg = round(self.margin("avg") * 100, 1) if (self.base and self.after) else None
        # 7.5.3: за якою метрикою вирішено і її похибка — лише коли final і є медіаною «після» (без прибраних змін)
        by, mg_low = "", None
        if self.base and self.after and not self.removed:
            by = self.decided()[1]
            mg_low = round(self.margin("low1") * 100, 1)
        return dict(result=self.result, mode=self.mode, provider=self.provider, game=self.game,
                    base=self.baseline if self.base else None, final=final, delta=delta,
                    # 7.8 (аудит): після прибраної винної «final» — медіана двох-трьох перевірок, а похибка mg — від
                    # замірів «до/після» без неї: порівнювати їх не можна, тож і «понад похибку» не стверджуємо
                    margin=mg, significant=bool(delta and mg is not None and abs(delta["avg"]) > mg
                                                and not self.removed),
                    margin_low1=mg_low, by=by,
                    runs={"base": len(self.base), "after": len(self.after)}, removed=list(self.removed),
                    skipped=list(self.skipped),
                    kept=[i for i in self.live + self.boot + self.other if i not in self.removed],
                    measured=[i for i in self.live + self.boot if i not in self.removed],
                    # 7.8 (аудит): «доведено окремо» можна сказати лише про зміну, заміряну БЕЗ інших змін поруч
                    solo_ok=bool(self.mode == "audit" or not self.other) and not self.boot and not self.removed,
                    measures=len(self.base) + len(self.after) + len(self.probes), ts=self.ts)


# 7.1.1: що можна відновити з settings.json, і якого типу
_STAGES = ("init", "base", "apply", "reboot", "after", "scan", "search", "probe", "reapply", "confirm", "restore",
           "recheck", "done")
_OPT_STR, _OPT_DICT = (str, type(None)), (dict, type(None))
_FIELDS = {"mode": str, "provider": str, "game": _OPT_STR, "live": list, "boot": list, "other": list, "stage": str,
           "base": list, "after": list, "probes": list, "current": _OPT_DICT, "overall": _OPT_STR, "queue": list,
           "half": list, "removed": list, "scan_halves": list, "scan_i": int, "purpose": _OPT_STR, "rounds": int,
           "result": _OPT_STR, "final": _OPT_DICT, "pending": _OPT_DICT, "checks": list, "events": list, "ts": int,
           "gpu_via": str, "scene": str, "power": str, "skipped": list, "recheck": list,
           "laptop": int, "booted": int, "warm": list}


def compare(before: list, after: list) -> dict:
    """7.10: дві серії замірів одного тесту (до й після нової пам'яті) -> середні, зміна й похибка у %, вердикт."""
    s = Session()
    s.base, s.after = list(before), list(after)
    b, a = s.baseline, mean_metric(s.after)
    return dict(before=b, after=a, margin=round(s.margin() * 100, 1), result=s.decided()[0], **s.delta(a))


def lean_down(sm: dict) -> bool:
    """7.8: тест не бачить різниці, а результат скоріше гірший — приросту не доведено, зміни відкочуємо. 7.9: і за
    1% low, а не лише за середнім FPS (звіт i3-7100U + 940MX: FPS 0%, 1% low −15% — 25 змін лишилися)."""
    d = sm.get("delta") or {}
    avg, low = d.get("avg") or 0, d.get("low1") or 0
    # 7.9 (аудит): і «fixed» — винну прибрали, а решта досі в мінусі в межах похибки: теж не лишаємо
    if sm.get("result") == "same" or (sm.get("result") == "fixed" and avg < LEAN):
        # 7.9: «у межах похибки», але в мінус (ноутбуки 7.8: −2…−3% — і зміни лишалися). Приросту не доведено, тож
        # тримати їх нема заради чого. Менше за LEAN — шум одного тесту
        return avg <= -LEAN or low <= -2 * LEAN
    return sm.get("result") == "blind" and min(avg, low) < 0


def update_evidence(ev: dict, sm: dict, now: int = None) -> dict:
    """Що розумна оптимізація довела про зміни на цьому ПК (для режимів оптимізації). Лічильники між сесіями:
    harm — зміну знайдено шкідливою (відкочено);
    solo — її заміряли окремо, і вона дала приріст понад похибку: допомогла саме вона;
    pack — приріст дав пакет, у якому вона була. Яка зміна з пакета допомогла, з цього не видно, тож «доведеною»
           вона не вважається (до 6.9 такий приріст зараховувався кожній зміні пакета як доведений — ключ help);
    none — пакет не дав різниці понад похибку."""
    ev = {k: dict(v) for k, v in (ev or {}).items()}
    now = int(time.time()) if now is None else now
    for tid in sm.get("removed") or []:
        e = ev.setdefault(tid, {})
        e["harm"] = e.get("harm", 0) + 1
        e["ts"] = now
    d = (sm.get("delta") or {}).get("avg") or 0
    measured = list(sm.get("measured") or [])
    outcome = None
    if sm.get("result") in ("better", "fixed") and sm.get("significant") and d > 0:
        # 7.8 (аудит): разом із ним застосовано мережеві / приватні зміни, чи «після» — після перезавантаження, чи
        # прибрано винну (медіана двох перевірок — оптимістична) — приріст не можна приписати одній зміні
        outcome = "solo" if len(measured) == 1 and sm.get("solo_ok", True) else "pack"
    elif sm.get("result") == "same" and (sm.get("margin") or 0) <= BLIND_MARGIN * 100:
        # 7.8: «без ефекту» — лише коли тест міг би ефект побачити; «blind» (похибка завелика) нічого не доводить
        outcome = "none"
    if outcome:
        for tid in measured:
            e = ev.setdefault(tid, {})
            e[outcome] = e.get(outcome, 0) + 1
            e["ts"] = now
    return ev


def evidence_state(e: dict) -> str:
    """harmful | proven | pack | no_effect | unknown — для однієї зміни за накопиченими сесіями.
    proven — допомогла, коли її міряли окремо; pack — була в пакеті, що дав приріст (заслуга не розподілена)."""
    e = e or {}
    solo, pack = e.get("solo", 0), e.get("pack", 0) + e.get("help", 0)  # help — запис до 6.9 = приріст пакета
    if e.get("harm", 0) > 0 and e.get("harm", 0) >= solo + pack:
        return "harmful"
    if solo > 0:
        return "proven"
    if pack > 0:
        return "pack"
    if e.get("none", 0) >= 2:
        return "no_effect"
    return "unknown"
