"""
OptimaX 7.10 — «Чому був фриз»: кожен фриз гри й те, що сталося тієї самої секунди.

Працює разом із FPS-оверлеєм: кадри в нього вже є (PresentMon), датчики — раз на секунду, тож нового навантаження майже
немає (лише лічильники дисків). Увесь запис кадрів не тримаємо: дивимось на останні 10 секунд і лишаємо самі фризи.

Чесність: «диск» означає «тієї секунди диск не встигав», а не доведену причину. Нічого незвичайного не видно — так і
кажемо («невідомо»), а не вгадуємо. Фризи з перших секунд після Alt+Tab не рахуємо: їх робить саме перемикання.
"""
from __future__ import annotations

import time

import features as F

KEEP = 20        # ігор у налаштуваннях
TOP = 5          # найдовших фризів у звіті
MAX_EVENTS = 2000
SETTLE_S = 1.2   # фриз оцінюємо, коли після нього вже є кадри й замір датчиків
BACK_S = 3.0     # після повернення в гру
START_S = 45     # на початку гри фриз без навантаження — найімовірніше, компіляція шейдерів
CAUSES = ("ram", "disk", "vram", "heat", "cpu", "shader", "unknown")


def cause(t: float, near: list) -> str:
    """Що було не так у секунди near (заміри hwtests.Sensors) довкола фризу на t-й секунді гри."""
    import monitor as M
    for s in near:
        total = s.get("ram_total")
        free = (total - s["ram_used"]) * 1024 if total and s.get("ram_used") is not None else None
        if M.ram_short(free, total * 1024 if total else None, s.get("pages_in")):
            return "ram"
    if any("disk" in s and M.disk_slow(s) for s in near):
        return "disk"
    if any(s.get("vram_total") and (s.get("vram_used") or 0) >= 0.97 * s["vram_total"] for s in near):
        return "vram"
    if any("thermal" in (s.get("gpu_throttle") or []) or (s.get("passive") or 100) < 100 for s in near):
        return "heat"
    if any((s.get("util") or 0) >= 95 for s in near):
        return "cpu"
    return "shader" if t < START_S else "unknown"


class Log:
    """Фризи однієї гри. tick() — раз на секунду з потоку оверлея."""

    def __init__(self, exe: str, now: float = None):
        self.exe, self.start = (exe or "").lower(), now or time.time()
        self.events, self.samples = [], []  # [(час, мс, причина)], [(час, замір)]
        self.done = self.start  # фризи до цього часу вже враховано
        self.seen = self.start
        self.seconds = 0.0

    def tick(self, frames: list, sample: dict, now: float = None) -> None:
        """frames — черга оверлея [(час, мс[, на екрані, вид])] за останні секунди."""
        import fpstest as FT
        now = now or time.time()
        if now - self.seen > BACK_S:  # гру згортали
            self.done = now + BACK_S
        else:
            self.seconds += now - self.seen
        self.seen = now
        self.samples = [x for x in self.samples if now - x[0] < 12] + [(now, sample)]
        until = now - SETTLE_S
        if until <= self.done or len(self.events) >= MAX_EVENTS:
            return
        fr = FT.build_frames([(x[1], x[2] if len(x) > 2 else None, x[3] if len(x) > 3 else None) for x in frames])
        for i in FT.stutter_index(fr):
            t = frames[fr.pos[i] if fr.pos else i][0]
            if self.done < t <= until:
                # замір описує секунду ДО себе, а довгий кадр почався раніше, ніж закінчився
                near = [s for ts, s in self.samples if t - fr[i] / 1000 - 0.2 <= ts <= t + 1.1]
                self.events.append((round(t, 1), round(fr[i]), cause(t - self.start, near)))
        self.done = until

    def summary(self) -> dict:
        n = {c: sum(1 for e in self.events if e[2] == c) for c in CAUSES}
        top = sorted(self.events, key=lambda e: -e[1])[:TOP]
        return dict(game=self.exe, start=int(self.start), end=int(self.seen), seconds=round(self.seconds),
                    causes={c: k for c, k in n.items() if k}, top=[list(e) for e in sorted(top)])

    def save(self) -> None:
        if self.seconds >= 60:
            F.CFG["stutters"] = (list(F.CFG["stutters"] or []) + [self.summary()])[-KEEP:]


def valid(r) -> bool:
    """settings.json може переписати будь-яка програма: лише очікувана форма."""
    num = (lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e11)
    return (isinstance(r, dict) and isinstance(r.get("game"), str) and num(r.get("start")) and num(r.get("end"))
            and isinstance(r.get("causes"), dict) and all(k in CAUSES and num(v) for k, v in r["causes"].items())
            and isinstance(r.get("top"), list) and all(
                isinstance(e, list) and len(e) == 3 and num(e[0]) and num(e[1]) and e[2] in CAUSES for e in r["top"]))


def of_game(exes, start: float, end: float):
    """Фризи цієї гри (перемикали вікно чи exe — записів кілька, складаємо) або None — оверлей не працював."""
    rows = [r for r in F.CFG["stutters"] or [] if valid(r) and r["game"] in exes and start - 60 <= r["start"] <= end + 60]
    if not rows:
        return None
    causes: dict = {}
    for r in rows:
        for c, n in r["causes"].items():
            causes[c] = causes.get(c, 0) + int(n)
    top = sorted((e for r in rows for e in r["top"]), key=lambda e: -e[1])[:TOP]
    return dict(causes=causes, top=sorted(top))
