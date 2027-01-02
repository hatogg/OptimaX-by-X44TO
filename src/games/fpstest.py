"""
OptimaX — тест FPS «до і після» через PresentMon (відкритий інструмент Intel, ліцензія MIT).

PresentMon не входить у програму: OptimaX шукає його поруч із собою або завантажує з офіційної сторінки
релізів на GitHub за вашою згодою.
"""
from __future__ import annotations

import optimax_path  # корінь репозиторію (запуск із вихідного коду)
import csv
import glob
import json
import math
import os
import random
import re
import subprocess
import time
import urllib.request

import engine as E
from i18n import tr

RELEASES_API = "https://api.github.com/repos/GameTechDev/PresentMon/releases/latest"
RELEASES_PAGE = "https://github.com/GameTechDev/PresentMon/releases"
LEGACY_TOOLS_DIR = os.path.join(E.DATA_DIR, "tools")  # до 6.7: папка користувача, куди могла писати будь-яка програма
ASSET_RE = re.compile(r"^PresentMon-[\d.]+-x64\.exe$", re.I)
MANIFEST = "presentmon.json"  # {"name": файл, "sha256": сума після завантаження}
_OK: dict = {}  # шлях -> (розмір, mtime_ns): сума вже звірена; папка захищена, тож повторно хешувати не треба


def tools_dir() -> str:
    """6.7: PresentMon запускається з правами адміністратора (і сам — під час гри з бібліотеки), тому лежить у
    %ProgramData%\\OptimaX\\tools, куди звичайні програми писати не можуть, а не в %APPDATA%."""
    return E.admin_dir("tools")



def _app_dir() -> str:
    import sys
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return optimax_path.ROOT  # 7.5.3: модуль лежить у папці, корінь — вище


def _read_manifest(d: str) -> dict:
    try:
        with open(os.path.join(d, MANIFEST), encoding="utf-8") as f:
            m = json.load(f)
        if isinstance(m, dict) and ASSET_RE.match(str(m.get("name", ""))) and \
                re.fullmatch(r"[0-9a-f]{64}", str(m.get("sha256", ""))):
            return m
    except (OSError, ValueError):
        pass
    return {}


def _write_manifest(d: str, name: str, sha: str) -> None:
    E._write_atomic(os.path.join(d, MANIFEST), {"name": name, "sha256": sha}, durable=False)


def _verified(path: str, sha: str) -> bool:
    try:
        st = os.stat(path)
    except OSError:
        return False
    key = (st.st_size, st.st_mtime_ns)
    if _OK.get(path) == key:
        return True
    import verify as V
    if V.sha256(path) != sha:
        return False
    _OK[path] = key
    return True


# 7.1.1: результат пошуку кешується на весь процес (оверлей і сторінки питають щоразу, а пошук — це glob, читання
# маніфесту й копіювання/перевірка підпису старого PresentMon). Знайдений файл щоразу перевіряється дешево (stat і
# сума з кешу _OK), тож підміну після завантаження все одно видно; «не знайдено» пам'ятаємо NEG_TTL секунд, щоб
# PresentMon, покладений вручну, з'явився без перезапуску. Скидання — forget_presentmon().
NEG_TTL = 30.0
_PM_CACHE: dict = {}


def forget_presentmon() -> None:
    _PM_CACHE.clear()


def find_presentmon():
    """PresentMon, який можна запускати з правами адміністратора: поруч зі встановленою OptimaX (Program Files) або
    завантажений нею в захищену папку й звірений із сумою, записаною під час завантаження. Будь-який інший
    PresentMon*.exe (наприклад, підкладений у папку портативної версії) не підходить."""
    if not E.IS_WIN:
        return "PresentMon-demo.exe"
    import secfs as SF
    c = _PM_CACHE.get("v")
    if c is not None:
        path, sha, ts = c
        if path is None:
            if time.time() - ts < NEG_TTL:
                return None
        elif not SF.is_reparse(path) and (_verified(path, sha) if sha else os.path.isfile(path)):
            return path
        _PM_CACHE.clear()
    path, sha = _find_presentmon(SF)
    _PM_CACHE["v"] = (path, sha, time.time())
    return path


def _find_presentmon(SF) -> tuple:
    """(шлях, сума з маніфесту або "" для копії поруч із встановленою OptimaX) або (None, "")."""
    if SF.self_trusted():
        app = _app_dir()
        for folder in (os.path.join(app, "tools"), app):
            hits = sorted(glob.glob(os.path.join(folder, "PresentMon*.exe")), reverse=True)
            hits = [h for h in hits if "service" not in h.lower() and SF.trusted_location(h)]
            if hits:
                return hits[0], ""
    try:
        d = tools_dir()
    except Exception:  # noqa: BLE001 — захищену папку створити не вдалося: краще без FPS, ніж неперевірений exe
        return None, ""
    m = _read_manifest(d)
    if not m:
        m = _adopt_legacy(d)
    if m:
        path = os.path.join(d, m["name"])
        if not SF.is_reparse(path) and _verified(path, m["sha256"]):
            return path, m["sha256"]
    return None, ""


def _adopt_legacy(d: str) -> dict:
    """PresentMon, завантажений версією до 6.7 у %APPDATA%: копіюємо в захищену папку й беремо, лише якщо копія має
    дійсний підпис Intel (перевіряємо саму копію — оригінал за цей час могли підмінити)."""
    import shutil
    import verify as V
    hits = sorted(glob.glob(os.path.join(LEGACY_TOOLS_DIR, "PresentMon-*-x64.exe")), reverse=True)
    hits = [h for h in hits if ASSET_RE.match(os.path.basename(h))]
    if not hits:
        return {}
    name = os.path.basename(hits[0])
    dest = os.path.join(d, name)
    try:
        if os.path.lexists(dest):
            os.remove(dest)
        shutil.copyfile(hits[0], dest)
        if not intel_signed(dest):
            os.remove(dest)
            return {}
        sha = V.sha256(dest)
        _write_manifest(d, name, sha)
        return {"name": name, "sha256": sha}
    except (OSError, V.VerifyError):
        return {}


INTEL_CN = "intel corporation"


def intel_signed(path: str) -> bool:
    """Дійсний підпис, і видавець — саме Intel Corporation (7.7, аудит: не «містить intel» — так пройшов би
    будь-який сертифікат на кшталт «Intellisoft LLC»)."""
    import verify as V
    return V.signature(path)["status"] == "valid" and V._cn(V.signer(path)) == INTEL_CN


LATEST_PAGE = RELEASES_PAGE + "/latest"
TAG_RE = re.compile(r"/releases/tag/v?(\d+(?:\.\d+){1,3})/?$")


def asset_from_tag_url(url: str) -> dict:
    """7.7: адреса сторінки релізу (…/releases/tag/v2.6.0) -> ресурс консольної версії без GitHub API."""
    m = TAG_RE.search(url or "")
    if not m:
        return {}
    ver = m.group(1)
    name = f"PresentMon-{ver}-x64.exe"
    return {"name": name, "browser_download_url": f"{RELEASES_PAGE}/download/v{ver}/{name}", "size": 0}


def _latest_asset() -> dict:
    """Ресурс релізу: через GitHub API (з сумою), а якщо API відмовив (7.7: «403 rate limit exceeded» — 60 запитів
    на годину з однієї IP без входу; оновлення, Mesa й DXVK теж ходять туди) — зі сторінки останнього релізу, куди
    переадресовує github.com/…/releases/latest (там ліміту API немає, але й суми немає)."""
    import urllib.error
    try:
        req = urllib.request.Request(RELEASES_API, headers={"User-Agent": f"{E.APP_NAME}/{E.VERSION}",
                                                            "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rel = json.load(r)
        asset = next((a for a in rel.get("assets", []) if ASSET_RE.match(a.get("name", ""))), None)
        if asset:
            return asset
    except urllib.error.HTTPError as e:
        if e.code not in (403, 429):
            raise
    req = urllib.request.Request(LATEST_PAGE, headers={"User-Agent": f"{E.APP_NAME}/{E.VERSION}"}, method="HEAD")
    with urllib.request.urlopen(req, timeout=20) as r:
        final = r.geturl()
    asset = asset_from_tag_url(final)
    if not asset:
        raise RuntimeError(tr("fps.no_asset"))
    return asset


def download_presentmon(log) -> str:
    """Завантажує консольну версію PresentMon з останнього релізу на GitHub."""
    if not E.IS_WIN:
        log("  [dry-run] GitHub: GameTechDev/PresentMon → PresentMon-x64.exe")
        return "PresentMon-demo.exe"
    asset = _latest_asset()
    d = tools_dir()
    dest = os.path.join(d, asset["name"])
    log(tr("fps.downloading", name=asset["name"], mb=f"{asset.get('size', 0) / 2**20:.1f}") if asset.get("size")
        else tr("fps.downloading_nosize", name=asset["name"]))
    tmp = dest + ".part"
    req = urllib.request.Request(asset["browser_download_url"], headers={"User-Agent": f"{E.APP_NAME}/{E.VERSION}"})
    import secfs as SF
    with urllib.request.urlopen(req, timeout=60) as r, SF.remove_then_create(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
    if os.path.getsize(tmp) < 100_000:
        os.remove(tmp)
        raise RuntimeError(tr("fps.bad_download"))
    # PresentMon запускатиметься з правами адміністратора: сума з GitHub (якщо реліз її публікує) має збігтися,
    # а пошкоджений чи недовірений підпис — ніколи
    import verify as V
    try:
        digest = V.digest_of(asset)
        if digest:
            V.check_file(tmp, digest, publisher="", name=asset["name"])
        # 7.7 (аудит): сума з API лише доводить, що файл дійшов цілим (вона з того самого джерела, що й посилання),
        # а PresentMon запускатиметься з правами адміністратора — тож завжди вимагаємо дійсний підпис саме Intel
        if not intel_signed(tmp):
            raise V.VerifyError("fps.not_intel", name=asset["name"])
    except V.VerifyError:
        os.remove(tmp)
        raise
    sha = V.sha256(tmp)
    os.replace(tmp, dest)
    _write_manifest(d, asset["name"], sha)  # find_presentmon звірятиме файл із цією сумою перед кожним запуском
    _OK.pop(dest, None)
    forget_presentmon()
    log(tr("fps.downloaded"))
    return dest


def _percentile(sorted_vals, p):
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


MAX_FRAME_MS = 10_000.0  # 7.1.1: довший «кадр» — не фриз, а пауза (гру згорнули, alt-tab)
# 7.9 (аудит): у фоновому записі за хвилину 1% найгірших — це кілька десятків кадрів, тож одне завантаження рівня на
# 5–9 с давало «1% low 5» усій хвилині. Там ніхто не тримає сцену, як у тесті «до/після», тому кадр довший за секунду —
# завантаження чи пауза: не рахується ні в час, ні в 1% low. Справжні ривки коротші — вони лишаються
BG_FRAME_MS = 1000.0
MIN_COVER = 0.8  # 7.9 (аудит): фоновий запис: кадри покривають щонайменше 80% замовленого часу, інакше це уривок
# Ручний тест починається натисканням у OptimaX: перші 5–10 с ідуть на повернення в гру, а згорнута гра кадрів не дає.
# Тож тут уривок — менше половини (гру закрили чи запис обірвався), а не кожен повільний Alt+Tab
MIN_COVER_MANUAL = 0.5


class CaptureDiscarded(RuntimeError):
    """Фоновий запис не зараховано (гру згорнули чи закрили) — звичайна річ, а не помилка."""


# ───────────────────────── 7.8: чесні фризи ─────────────────────────
# До 7.8 фриз — «кадр у 2.5 раза довший за медіану всього запису», без нижньої межі: при 300 FPS кадр 8 мс ставав
# фризом, а зміна сцени (меню з лімітом, важка локація) зсувала медіану й «фризами» ставала половина запису.
# Тепер кадр порівнюємо з ковзною медіаною звичайних кадрів перед ним, а рівний перехід на інший FPS фризом не є.
STUTTER_X = 2.0  # фриз — щонайменше вдвічі довший за звичайний кадр…
STUTTER_ADD_MS = 8.0  # …довший за нього щонайменше на 8 мс (при 300 FPS «удвічі» — це ще не відчутно)…
STUTTER_MIN_MS = 20.0  # …і не коротший за 20 мс
WIN_MS = 1000.0  # ковзне вікно звичайних кадрів: остання секунда,
WIN_FRAMES = 30  # але не менше 30 кадрів (на 20 FPS секунда — це лише 20 кадрів, медіана б стрибала)
LEVEL_MS = 500.0  # довгі кадри, однакові понад пів секунди, — новий рівень FPS, а не фриз
LEVEL_FRAMES = 8  # і їх щонайменше стільки: один кадр на 1.5 с — це фриз, а не «рівний перехід»
LEVEL_TOL = 0.25  # «однакові» — у межах ±25% від їхньої медіани
LEVEL_SHARE = 0.8  # (так мають виглядати щонайменше 80% кадрів: реальна гра без поодиноких відхилень не буває)
RUN_FORCE_MS = 2000.0  # нерівна серія довгих кадрів понад 2 с — один фриз, далі звіряємося з новим рівнем


def _is_long(x: float, med: float) -> bool:
    return x >= STUTTER_X * med and x - med >= STUTTER_ADD_MS and x >= STUTTER_MIN_MS


def _med(sorted_vals: list) -> float:
    n = len(sorted_vals)
    return sorted_vals[n // 2] if n % 2 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2


def stutter_index(frametimes: list) -> list:
    """Фризи запису -> індекси (у frametimes) найдовшого кадру кожного фризу. Одна функція для всіх, хто рахує фризи
    (stats, «Чому лагає?», сесії оверлея).

    Фриз — кадр, що ≥ STUTTER_X × ковзної медіани звичайних кадрів (остання ≥ 1 с, але ≥ 30 кадрів), довший за неї
    ≥ STUTTER_ADD_MS і не коротший за STUTTER_MIN_MS. Кілька довгих кадрів підряд — один фриз. Якщо ж довгі кадри
    лишаються однаковими понад LEVEL_MS — це гра перейшла на інший FPS: вікно звичайних кадрів починається з них,
    а фризом рахується лише кадр серії, помітно довший за решту. Кадри > MAX_FRAME_MS (пауза, alt-tab) і нечислові
    значення пропускаються. Медіана — відсортоване вікно + bisect (вікно ~1 с), без квадратичності за записом."""
    import bisect
    import collections
    valid = [i for i, x in enumerate(frametimes) if isinstance(x, (int, float)) and 0.05 < x <= MAX_FRAME_MS]
    if len(valid) < WIN_FRAMES:
        return []
    # перші кадри ще не мають «історії»: звіряємо їх із медіаною перших WIN_FRAMES (один фриз її не зсуне)
    init = _med(sorted(frametimes[i] for i in valid[:WIN_FRAMES]))
    win, srt = collections.deque(), []
    total, primed = 0.0, False
    out, run = [], []  # run — поточна серія довгих кадрів [(індекс, мс)]

    def push(x):
        nonlocal total, primed
        win.append(x)
        bisect.insort(srt, x)
        total += x
        while len(win) > WIN_FRAMES and total - win[0] >= WIN_MS:
            y = win.popleft()
            del srt[bisect.bisect_left(srt, y)]
            total -= y
        primed = primed or len(win) >= WIN_FRAMES

    def reset(xs):
        nonlocal total, primed
        win.clear()
        srt.clear()
        total = 0.0
        primed = True  # новий рівень FPS: медіана — з його кадрів, навіть якщо їх ще менше 30
        for x in xs:
            push(x)

    def odd_groups(items, ref):
        """Кадри серії, помітно довші за її рівень: підряд — один фриз (індекс найдовшого)."""
        grp = []
        for i, x in items:
            if _is_long(x, ref):
                grp.append((i, x))
            elif grp:
                out.append(max(grp, key=lambda p: p[1])[0])
                grp = []
        if grp:
            out.append(max(grp, key=lambda p: p[1])[0])

    def level_tail():
        """Хвіст серії (останні ≥ LEVEL_MS і ≥ LEVEL_FRAMES кадрів), якщо він рівний, інакше None."""
        acc, k = 0.0, 0
        for _i, x in reversed(run):
            acc += x
            k += 1
            if acc > LEVEL_MS and k >= LEVEL_FRAMES:
                break
        if not (acc > LEVEL_MS and k >= LEVEL_FRAMES):
            return None
        tail = run[-k:]
        rm = _med(sorted(x for _i, x in tail))
        rest = [x for _i, x in tail if not _is_long(x, rm)]
        near = sum(1 for x in rest if abs(x - rm) <= LEVEL_TOL * rm)
        return (tail, rm) if rest and near >= LEVEL_SHARE * len(rest) else None

    for i in valid:
        x = frametimes[i]
        ref = _med(srt) if primed else init
        if not _is_long(x, ref):
            if run:  # серія скінчилася, не ставши новим рівнем, — один фриз
                out.append(max(run, key=lambda p: p[1])[0])
                run = []
            push(x)
            continue
        run.append((i, x))
        lv = level_tail()
        if lv:
            tail, rm = lv
            odd_groups(run, rm)  # перехід на інший FPS: фризи — лише кадри, помітно довші за новий рівень
            reset([x for _i, x in tail if not _is_long(x, rm)])
            run = []
        elif sum(x for _i, x in run) > RUN_FORCE_MS and len(run) >= LEVEL_FRAMES:
            out.append(max(run, key=lambda p: p[1])[0])  # довгий нерівний провал — один фриз, а не весь запис
            reset([x for _i, x in run[-WIN_FRAMES:]])
            run = []
    if run:
        out.append(max(run, key=lambda p: p[1])[0])
    return sorted(out)


# ───────────────────────── 7.8: генерація кадрів (DLSS FG, FSR FG, AFMF, XeSS-FG) ─────────────────────────
# PresentMon 2.3+ пише FrameType (Application — кадр гри; AMD_AFMF, Intel_XEFG, Repeated… — не гри) і
# MsBetweenDisplayChange (проміжок між змінами картинки на екрані). DLSS FG у FrameType не видно, але з NVIDIA Reflex
# MsBetweenSimulationStart є лише в кадрів самої гри. Згенеровані кадри Present-иться пачками, тож проміжки між
# Present при генерації — це фальшиві фризи; на екрані ж кадри рівні. Тому при генерації FPS, час кадру, 1%/0.1% і
# фризи — з MsBetweenDisplayChange, а окремо — «FPS самої гри».
TRACK_FG = "--track_frame_type"  # 7.9 (аудит): без цього ключа PresentMon стовпця FrameType не пише — AFMF не видно
PRESENT_COLS = ("msbetweenpresents", "frametime")
DISPLAY_COLS = ("msbetweendisplaychange", "displayedtime")
FRAMETYPE_COLS = ("frametype",)
SIM_COLS = ("msbetweensimulationstart",)
# 7.10: від кліку миші до кадру на екрані (PresentMon 2.x). Є лише в кадрах, на які вплинув клік. Монітор і сама миша
# сюди не входять — їх програма не бачить
CLICK_COLS = ("msclicktophotonlatency", "clicktophotonlatency")
CLICK_MIN = 15  # менше кліків за замір — медіана випадкова
UNKNOWN_TYPES = {"", "na", "n/a", "notset", "unspecified", "unknown", "none"}
FG_SHARE = 0.25  # генерація — коли не-ігрових кадрів ≥ 25% (найменше 2×: 50%); поодинокі — збої маркерів


def _num(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def col_index(head: list, names: tuple):
    """Індекс першого зі стовпців names (без урахування регістру: у PresentMon 1.x — msBetweenPresents)."""
    low = [h.strip().lower() for h in head]
    return next((low.index(c) for c in names if c in low), None)


def frame_kind(ftype, sim, seen_sim: bool):
    """Кадр гри чи згенерований -> "app" / "gen" / None (не визначити). ftype — значення FrameType (None — стовпця
    немає), sim — MsBetweenSimulationStart (None — стовпця немає), seen_sim — у цьому ланцюжку показу вже були кадри
    з MsBetweenSimulationStart (тоді кадр без нього — згенерований). Обережно: невідоме значення FrameType, якого
    немає в UNKNOWN_TYPES і яке не Application, вважаємо згенерованим (так PresentMon позначає AFMF, XeSS-FG)."""
    t = (ftype or "").strip().lower()
    if ftype is not None and t != "application" and t not in UNKNOWN_TYPES:
        return "gen"
    if sim is not None and seen_sim:
        v = _num(sim)
        return "app" if v is not None and v > 0 else "gen"
    if t == "application":
        return "app"
    return None


def fg_state(kinds) -> tuple:
    """Види кадрів -> (fg: True / False / None — не визначити, кадрів гри). None-кадри рахуються кадрами гри."""
    n = gen = known = 0
    for k in kinds:
        n += 1
        gen += k == "gen"
        known += k is not None
    if not known:
        return None, n
    fg = gen >= FG_SHARE * n
    return fg, (n - gen if fg else n)


class Frames(list):
    """7.8: час кадру, мс — як і раніше просто список чисел (усі, хто його читає, працюють як були), плюс що відомо
    про генерацію кадрів: fg (True / False / None — не визначити), game — кадрів самої гри, display — числа взято
    з MsBetweenDisplayChange, pos — індекси рядків, з яких узято кожне число (None — усі рядки по порядку)."""
    fg = None
    game = None
    display = False
    pos = None
    click = ()  # 7.10: затримки «клік → екран», мс


def build_frames(rows: list) -> Frames:
    """rows — [(мс між Present або None, мс між змінами на екрані або None, вид кадру)] одного ланцюжка показу ->
    Frames. Без генерації — як до 7.8: MsBetweenPresents. З генерацією — проміжки на екрані (якщо вони є)."""
    fg, game = fg_state(r[2] for r in rows)
    out = Frames()
    use_disp = bool(fg) and any(r[1] for r in rows)
    k = 1 if use_disp else 0
    pos = []
    for i, r in enumerate(rows):
        v = r[k]
        if v is None or (use_disp and v <= 0):  # 0 / NA — кадр не потрапив на екран
            continue
        out.append(v)
        pos.append(i)
    out.fg, out.display = fg, use_disp
    out.game = game if fg else None
    out.pos = None if len(pos) == len(rows) else pos
    return out


def _group_rows(path: str, key_cols: tuple, need_keys: bool = False) -> dict:
    """Рядки CSV, згруповані за стовпцями key_cols -> {ключ: [(present, display, ftype, sim)]}. Немає стовпця часу
    кадру (чи, з need_keys, першого стовпця ключа) — {}. 7.8: рядок без числа між Present (у PresentMon 2.x там
    буває NA) лишається, якщо є проміжок на екрані."""
    # 7.8 (аудит): utf-8-sig — CSV, пересохранений Excel / Блокнотом, починається з BOM, і перший стовпець
    # («Application») не впізнавався: parse_csv_by_app повертав порожньо
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rd = csv.reader(f)
        head = [h.strip() for h in next(rd, [])]
        pc, dc = col_index(head, PRESENT_COLS), col_index(head, DISPLAY_COLS)
        tc, sc = col_index(head, FRAMETYPE_COLS), col_index(head, SIM_COLS)
        cc = col_index(head, CLICK_COLS)
        keys = [head.index(c) for c in key_cols if c in head]
        if pc is None or (need_keys and key_cols[0] not in head):
            return {}
        groups: dict = {}
        for r in rd:
            try:
                k = tuple(r[i].strip() for i in keys)
            except IndexError:
                continue
            p = _num(r[pc]) if pc < len(r) else None
            d = _num(r[dc]) if dc is not None and dc < len(r) else None
            if p is None and not d:
                continue
            ft = (r[tc] if tc < len(r) else "") if tc is not None else None
            sm = (r[sc] if sc < len(r) else "") if sc is not None else None
            groups.setdefault(k, []).append((p, d, ft, sm, _num(r[cc]) if cc is not None and cc < len(r)
                                                 else None))
    return groups


def _frames_of(rows: list) -> Frames:
    """Рядки одного ланцюжка показу -> Frames. Файл уже записано, тож «чи були кадри з MsBetweenSimulationStart»
    відомо наперед — кожен кадр класифікується одразу, з першого рядка."""
    seen = any((_num(r[3]) or 0) > 0 for r in rows if r[3] is not None)
    out = build_frames([(r[0], r[1], frame_kind(r[2], r[3], seen)) for r in rows])
    out.click = [r[4] for r in rows if r[4] is not None and 0 < r[4] < 1000]
    return out


def stats(frametimes: list, fg=None, game_frames=None, max_ms: float = MAX_FRAME_MS) -> dict:
    """Середній FPS, 1% і 0.1% low, кількість фризів (stutter_index) і плавність:
    100 × медіанний час кадру / 99-й перцентиль — 100 означає ідеально рівні кадри, 50 — кожен сотий кадр
    удвічі довший за звичайний.
    7.8: fg — генерація кадрів (True / False / None — не визначити; за замовчуванням — з Frames.fg), game_frames —
    кадрів самої гри. При генерації ще game_avg (FPS самої гри) і fg_ratio (у скільки разів кадрів на екрані більше)."""
    # 7.1.1: раніше відкидалися всі кадри ≥ 1 с — і саме фризи (1.5 с, 2.5 с) зникали з середнього, 1%/0.1% low і
    # лічильника фризів. Тепер лишаємо кадри до MAX_FRAME_MS; довші — це пауза, згорнута гра чи alt-tab, а не
    # гра; їх відкидаємо, але рахуємо (gaps), щоб було видно, що замір переривався.
    ft = [x for x in frametimes if 0.05 < x <= max_ms]
    gaps = sum(1 for x in frametimes if isinstance(x, (int, float)) and x > max_ms)
    if len(ft) < 30:
        return {}
    fg = getattr(frametimes, "fg", None) if fg is None else fg
    game_frames = getattr(frametimes, "game", None) if game_frames is None else game_frames
    s = sorted(ft)
    n = len(s)
    worst1 = s[int(n * 0.99):] or s[-1:]
    worst01 = s[int(n * 0.999):] or s[-1:]
    med = _percentile(s, 0.5)
    p99 = _percentile(s, 0.99)
    step = max(1, n // 240)
    secs = sum(ft) / 1000
    stutters = len(stutter_index(ft))
    out = dict(frames=n, seconds=round(secs, 1), avg=round(1000 * n / sum(ft), 1),
               low1=round(1000 / (sum(worst1) / len(worst1)), 1), low01=round(1000 / (sum(worst01) / len(worst01)), 1),
               p99=round(p99, 2), stutters=stutters, stutters_pm=round(stutters * 60 / secs, 1) if secs else 0.0,
               smooth=round(100 * med / p99, 1) if p99 else 0.0, gaps=gaps,
               series=[round(sum(ft[i:i + step]) / len(ft[i:i + step]), 2) for i in range(0, n, step)][:240], fg=fg)
    click = getattr(frametimes, "click", ())
    if len(click) >= CLICK_MIN:
        out["click_ms"] = round(_median(click), 1)
    if fg and game_frames and secs:
        out["game_avg"] = round(game_frames / secs, 1)
        out["fg_ratio"] = round(out["avg"] / out["game_avg"], 2) if out["game_avg"] else None
    return out


def fg_mismatch(a, b) -> bool:
    """7.8: в одному замірі генерація кадрів була, в іншому — ні (обидва відомі), або серія прогонів змішана.
    Такі заміри не порівнюють: «приріст» був би просто ввімкненою генерацією."""
    def side(m):
        if not isinstance(m, dict):
            return None
        return "mixed" if m.get("fg_mixed") else m.get("fg")
    x, y = side(a), side(b)
    if "mixed" in (x, y):
        return True
    return isinstance(x, bool) and isinstance(y, bool) and x != y


# ───────────────────────── кілька прогонів: медіана, розкид, похибка ─────────────────────────
# Навіть у тій самій сцені FPS «гуляє» між запусками: кеш шейдерів, фонові задачі, частоти. Один замір «до»
# і один «після» не відрізняють приріст від випадковості, тож міряємо 3–5 разів, беремо медіану (один невдалий
# прогін її не зсуне) і рахуємо, яка різниця вже не пояснюється розкидом між прогонами.
METRICS = ("avg", "low1", "low01")
NOISE_FLOOR = {"avg": 0.02, "low1": 0.04, "low01": 0.08}  # менше цього не відрізнити навіть на ідеальному тесті
TYPICAL_CV = {"avg": 0.03, "low1": 0.06, "low01": 0.12}  # розкид, якщо прогін лише один і його не видно
MEDIAN_EFF = 1.57  # дисперсія медіани ≈ 1.57 × дисперсії середнього (π/2)


def _median(vals):
    v = sorted(x for x in vals if isinstance(x, (int, float)))
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def _cv(vals):
    """Відносне стандартне відхилення між прогонами (None — прогін один)."""
    v = [x for x in vals if isinstance(x, (int, float)) and x > 0]
    if len(v) < 2:
        return None
    mean = sum(v) / len(v)
    var = sum((x - mean) ** 2 for x in v) / (len(v) - 1)
    return math.sqrt(var) / mean if mean else None


def drop_outliers(runs: list) -> tuple:
    """Із 4+ прогонів прибирає явно невдалий (догрузка рівня, сповіщення, фонове оновлення): той, чий FPS
    відхиляється від медіани більше ніж на 3 робастні сигми й щонайменше на 8%. Лишається не менше трьох."""
    if len(runs) < 4:
        return list(runs), []
    avgs = [r["avg"] for r in runs]
    med = _median(avgs)
    mad = _median([abs(a - med) for a in avgs]) * 1.4826
    lim = max(3 * mad, 0.08 * med)
    keep = [r for r in runs if abs(r["avg"] - med) <= lim]
    if len(keep) < 3:
        return list(runs), []
    return keep, [r for r in runs if r not in keep]


def summarize_runs(runs: list) -> dict:
    """Кілька замірів однієї сцени -> медіани, розкид між прогонами, плавність. Сумісно з одиночним заміром:
    ключі avg / low1 / low01 / stutters / series / ts такі самі."""
    runs = [r for r in runs if r and r.get("avg")]
    if not runs:
        return {}
    keep, dropped = drop_outliers(runs)
    mid = min(keep, key=lambda r: abs(r["avg"] - _median([x["avg"] for x in keep])))
    out = {k: round(_median([r.get(k) for r in keep]), 1) for k in METRICS}
    out.update(runs=len(keep), dropped=len(dropped), values={k: [r.get(k) for r in keep] for k in METRICS},
               spread={k: (round(_cv([r.get(k) for r in keep]), 4) if _cv([r.get(k) for r in keep]) is not None
                           else None) for k in METRICS},
               stutters=int(round(_median([r.get("stutters", 0) for r in keep]))),
               stutters_pm=round(_median([r.get("stutters_pm", 0) for r in keep]), 1),
               smooth=round(_median([r.get("smooth", 0) for r in keep]), 1) if all("smooth" in r for r in keep)
               else None,
               seconds=mid.get("seconds"), frames=mid.get("frames"), series=mid.get("series", []),
               exe=mid.get("exe"), ts=max(r.get("ts", 0) for r in runs))
    # 7.8: генерація кадрів — однакова в усіх прогонах (інакше серія змішана й порівнювати її не можна)
    fgs = {r.get("fg") for r in keep}
    out["fg"] = next(iter(fgs)) if len(fgs) == 1 else None
    if len(fgs - {None}) > 1:
        out["fg_mixed"] = True
    click = [r["click_ms"] for r in keep if r.get("click_ms")]
    if click:
        out["click_ms"], out["click_runs"] = round(_median(click), 1), click
    if out["fg"]:
        game = [r["game_avg"] for r in keep if r.get("game_avg")]
        if game:
            out["game_avg"] = round(_median(game), 1)
            out["fg_ratio"] = round(out["avg"] / out["game_avg"], 2)
    return out


def as_summary(m: dict) -> dict:
    """Заміри 6.3 і старіших — один прогін без розкиду."""
    if not m:
        return {}
    if "runs" in m:
        return m
    return dict(m, runs=1, dropped=0, spread={k: None for k in METRICS}, values={k: [m.get(k)] for k in METRICS})


def margin(before: dict, after: dict, key: str) -> float:
    """Відносна похибка порівняння (95%): стандартна похибка різниці медіан × квантиль Стьюдента за кількістю
    прогонів (з 3+3 — 2.78, з 5+5 — 2.31), не менше за поріг шуму. Розкид невідомий (один прогін) — типовий."""
    from abtest import t95
    se2, df = 0.0, 0
    for m in (before, after):
        cv = (m.get("spread") or {}).get(key)
        if cv is not None:
            df += max(0, m.get("runs", 1) - 1)
        cv = TYPICAL_CV[key] if cv is None else max(cv, NOISE_FLOOR[key] / 4)
        se2 += MEDIAN_EFF * cv ** 2 / max(1, m.get("runs", 1))
    return max(NOISE_FLOOR[key], t95(df) * math.sqrt(se2))


def compare_runs(before: dict, after: dict) -> dict:
    """Порівняння «до/після»: зміна кожної метрики у %, її похибка і чи вона значуща; плавність; вердикт.
    better — FPS або 1% low виріс більше за похибку, а інше не впало більше за похибку; worse — хоч одне з них
    впало більше за похибку; same — різниця в межах похибки вимірювання."""
    b, a = as_summary(before), as_summary(after)
    if not (b.get("avg") and a.get("avg")):
        return {}
    if fg_mismatch(b, a):
        # 7.8: генерація кадрів в одному замірі була, а в іншому ні — FPS на екрані різний за природою, а не від
        # оптимізації. Приріст не рахуємо: ознака несумісних замірів (verdict «mismatch»), без metrics і d_*
        return dict(incompatible=True, verdict="mismatch", fg=(b.get("fg"), a.get("fg")), metrics={},
                    runs=(b.get("runs", 1), a.get("runs", 1)), confidence="low")
    res = {}
    for k in METRICS:
        if not (b.get(k) and a.get(k)):
            continue
        d = (a[k] - b[k]) / b[k]
        mg = margin(b, a, k)
        res[k] = dict(d=round(d * 100, 1), margin=round(mg * 100, 1), sig=abs(d) > mg,
                      dir=(1 if d > 0 else -1) if abs(d) > mg else 0)
    avg, low = res.get("avg", {}), res.get("low1", {})
    up = avg.get("dir") == 1 or low.get("dir") == 1
    down = avg.get("dir") == -1 or low.get("dir") == -1
    verdict = "worse" if down else "better" if up else "same"
    runs = min(b.get("runs", 1), a.get("runs", 1))
    conf = "low" if runs < 2 else "high" if runs >= 3 and avg.get("margin", 99) <= 3.5 else "medium"
    out = dict(metrics=res, verdict=verdict, confidence=conf, runs=(b.get("runs", 1), a.get("runs", 1)),
               d_avg=avg.get("d", 0.0), d_low=low.get("d", 0.0), m_avg=avg.get("margin", 0.0),
               m_low=low.get("margin", 0.0), d_stutter=a.get("stutters", 0) - b.get("stutters", 0),
               d_stutter_pm=round(a.get("stutters_pm", 0) - b.get("stutters_pm", 0), 1))
    if b.get("smooth") is not None and a.get("smooth") is not None:
        out["smooth"] = (b["smooth"], a["smooth"])
        out["d_smooth"] = round(a["smooth"] - b["smooth"], 1)
    if b.get("click_ms") and a.get("click_ms"):
        # значуще, лише коли прогони «до» й «після» взагалі не перетинаються (по 3+ прогони) і різниця ≥ 1 мс
        x, y = ([v for v in m.get("click_runs") or [] if isinstance(v, (int, float))] for m in (b, a))
        out["d_click"] = round(a["click_ms"] - b["click_ms"], 1)
        out["click_sig"] = bool(min(len(x), len(y)) >= 3 and abs(out["d_click"]) >= 1 and
                                (max(x) < min(y) or max(y) < min(x)))
    return out


def parse_csv(path: str) -> list:
    """CSV PresentMon одного заміру -> Frames (список часу кадру, мс, + генерація кадрів, 7.8)."""
    # 7.1.1: --process_name ловить усі процеси з цим ім'ям і всі їхні ланцюжки показу (лаунчер, другий екран,
    # оверлей): змішані в один ряд 144 і 30 FPS давали «середні» 87. Групуємо за (ProcessID, SwapChainAddress) і
    # беремо групу з найбільшою кількістю кадрів — це і є гра.
    groups = _group_rows(path, ("ProcessID", "SwapChainAddress"))
    return _frames_of(max(groups.values(), key=len)) if groups else Frames()


def parse_csv_by_app(path: str) -> dict:
    """Запис усіх процесів -> {exe (нижній регістр): Frames (час кадру, мс)}."""
    merged: dict = {}
    # 7.9 (аудит): як у parse_csv — ланцюжки показу одного exe (лаунчер, другий екран) не змішуємо, беремо найбільший
    for k, rows in _group_rows(path, ("Application", "ProcessID", "SwapChainAddress"), need_keys=True).items():
        app = k[0].lower()
        if len(rows) > len(merged.get(app, ())):
            merged[app] = rows
    return {app: _frames_of(rows) for app, rows in merged.items()}


DIAG_SESSION = "OptimaXDiag"
CAPTURE_SESSION = "OptimaX"
BG_SESSION = "OptimaXBg"  # 7.9 (аудит): своя — інакше --stop_existing_session фонового запису обривав тест FPS


def _end_session(pm: str, name: str) -> None:
    """7.1.1: kill() зупиняє лише процес PresentMon, а його ETW-сесія реального часу лишається в системі (до
    перезавантаження, і з кожним разом їх більшає). Закриваємо її тим самим PresentMon; коротко, у фоновому потоці."""
    if not (E.IS_WIN and pm):
        return
    try:
        subprocess.run([pm, "--terminate_existing_session", "--session_name", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=8, creationflags=E.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        pass  # не вийшло — сесію закриє наступний запуск (--stop_existing_session)


def start_capture_all(seconds: int) -> dict:
    """Запис кадрів усіх процесів у фоні (для «Чому лагає?»: гра стане відома лише після заміру)."""
    pm = find_presentmon()
    if not pm or not E.IS_WIN:
        return {}
    import verify as V
    if V.signature(pm)["status"] == "invalid":
        return {}
    out = os.path.join(tools_dir(), f"diag_{int(time.time())}.csv")
    cmd = [pm, "--output_file", out, "--timed", str(seconds + 2), "--terminate_after_timed", "--no_console_stats",
           "--stop_existing_session", TRACK_FG, "--session_name", DIAG_SESSION]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=E.CREATE_NO_WINDOW)
    return dict(proc=p, out=out, t0=time.time(), seconds=seconds, pm=pm)


def finish_capture_all(cap: dict) -> dict:
    p, out = cap.get("proc"), cap.get("out")
    if not p:
        return {}
    try:
        p.wait(timeout=12)
    except subprocess.TimeoutExpired:
        p.kill()
        _end_session(cap.get("pm"), DIAG_SESSION)
    try:
        return parse_csv_by_app(out) if os.path.exists(out) else {}
    finally:
        try:
            os.remove(out)
        except OSError:
            pass


_DEMO_RUN = [0]


def _demo_frametimes(seconds: int) -> list:
    """Поза Windows: правдоподібні кадри, що трохи кращають із кожною застосованою оптимізацією,
    з невеликим розкидом між прогонами, як у справжній грі."""
    n = E.JOURNAL.count()
    _DEMO_RUN[0] += 1
    rnd = random.Random(n * 7 + seconds + 1009 * _DEMO_RUN[0])
    base = {"gaming": 6.9, "laptop": 11.5, "old": 33.0, "x3d": 4.4, "xeon": 9.8}.get(E.DEMO, 8.0)
    base *= max(0.9, 1 - 0.004 * n) * (1 + rnd.uniform(-0.012, 0.012))
    spikes = 0.006 * max(0.35, 1 - 0.035 * n)
    out, t = [], 0.0
    while t < seconds * 1000:
        x = base * rnd.uniform(0.9, 1.12)
        if rnd.random() < spikes:
            x *= rnd.uniform(2.6, 4.5)
        out.append(x)
        t += x
    return out


def capture(exe: str, seconds: int, log, progress, pause_overlay: bool = True) -> dict:
    """Записує кадри гри exe протягом seconds секунд. Гра має бути запущена. FPS-оверлей на час заміру ховається;
    pause_overlay=False — для фонового запису під час звичайної гри: оверлей там частина гри. 7.9 (аудит): такий запис
    ще й відкидається (CaptureDiscarded), щойно гра втратила передній план або запис вийшов неповний."""
    if not pause_overlay:
        return _capture(exe, seconds, log, progress, True)
    import overlay as OV
    OV.PAUSED.set()
    try:
        return _capture(exe, seconds, log, progress)
    finally:
        OV.PAUSED.clear()


def _front_pid(exe: str) -> int:
    """PID гри на передньому плані або 0 — попереду вже інше. Ім'я захищеної гри може не читатися — тоді віримо PID."""
    import monitor as M
    pid = M.foreground_pid()
    name = os.path.basename((E.process_path(pid) or "").replace("\\", "/")).lower() if pid else ""
    return 0 if name and name != exe.lower() else pid


def _capture(exe: str, seconds: int, log, progress, background: bool = False) -> dict:
    pm = find_presentmon()
    if not pm:
        raise RuntimeError(tr("fps.no_pm"))
    if not E.IS_WIN:
        for i in range(seconds):
            if E.CANCEL.is_set():
                raise RuntimeError(tr("e.stopped").strip())  # 7.1.1: як і на Windows — обірваний замір не результат
            if progress:
                progress(i, seconds, tr("fps.recording", s=seconds - i))
            time.sleep(0.005)
        res = stats(_demo_frametimes(seconds))
        res.update(exe=exe, ts=int(time.time()))
        log(tr("fps.result_log", avg=res["avg"], low=res["low1"]))
        return res
    import verify as V
    if V.signature(pm)["status"] == "invalid":  # файл підмінили після завантаження
        raise RuntimeError(tr("vf.sig_invalid", name=os.path.basename(pm), code="WinVerifyTrust"))
    front = _front_pid(exe) if background else 0
    if background and not front:
        raise CaptureDiscarded(tr("v79.fps_lost", exe=exe))
    session = BG_SESSION if background else CAPTURE_SESSION
    out = os.path.join(tools_dir(), f"{'bg' if background else 'capture'}_{int(time.time())}.csv")
    cmd = [pm, "--process_name", exe, "--output_file", out, "--timed", str(seconds), "--terminate_after_timed",
           "--no_console_stats", "--stop_existing_session", TRACK_FG, "--session_name", session]
    log(f"  {' '.join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))}")
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=E.CREATE_NO_WINDOW)
    t0 = time.time()
    broken, away = "", 0
    while p.poll() is None:
        el = int(time.time() - t0)
        if progress:
            progress(min(el, seconds), seconds, tr("fps.recording", s=max(0, seconds - el)))
        if background:
            # 7.9 (аудит): alt-tab посеред запису — меню й гра у вікні позаду потрапляли в середній FPS. PID 0 (мить
            # перемикання вікон) — ще не втрата, якщо не двічі поспіль
            import monitor as M
            now = M.foreground_pid()
            away = 0 if now == front else away + (1 if not now else 2)
        if E.CANCEL.is_set() or el > seconds + 25 or away >= 2:
            broken = "stop" if E.CANCEL.is_set() else "away" if away >= 2 else "timeout"
            p.kill()
            _end_session(pm, session)
            break
        time.sleep(0.5)
    if broken:
        # 7.1.1: обірваний замір (Зупинити / PresentMon завис) — не результат: кілька секунд кадрів ставали
        # повноцінним заміром «до» чи «після» і псували порівняння
        try:
            os.remove(out)
        except OSError:
            pass
        if broken == "away":
            raise CaptureDiscarded(tr("v79.fps_lost", exe=exe))
        raise RuntimeError(tr("e.stopped").strip() if broken == "stop" else tr("fps.pm_timeout", s=seconds + 25))
    try:
        tail = (p.stdout.read() or b"").decode("utf-8", "replace").strip()
    except Exception:
        tail = ""
    if not os.path.exists(out):
        raise RuntimeError(tr("fps.no_frames", exe=exe) + (f" ({E.first_line(tail, 80)})" if tail else ""))
    frames = parse_csv(out)
    try:
        os.remove(out)
    except OSError:
        pass
    res = stats(frames, max_ms=BG_FRAME_MS if background else MAX_FRAME_MS)
    if not res:
        raise RuntimeError(tr("fps.no_frames", exe=exe))
    # 7.9 (аудит): гру закрили чи сесію PresentMon зупинили посеред запису — кілька секунд кадрів видавалися за повний
    # замір. У ручному тесті паузи рахуються (їх видно як gaps), фоновому запису потрібен сам час гри
    got = res["seconds"] if background else sum(x for x in frames if x > 0) / 1000
    if got < (MIN_COVER if background else MIN_COVER_MANUAL) * seconds:
        raise (CaptureDiscarded if background else RuntimeError)(tr("v79.fps_short", exe=exe, got=int(got), s=seconds))
    res.update(exe=exe, ts=int(time.time()))
    log(tr("fps.result_log", avg=res["avg"], low=res["low1"]))
    if res.get("game_avg"):  # 7.8: генерація кадрів — видно одразу, що FPS на екрані не дорівнює FPS гри
        log(tr("v78f.log_fg", game=res["game_avg"], x=res.get("fg_ratio") or "?"))
    return res


def capture_runs(exe: str, seconds: int, runs: int, log, progress, pause: float = 4.0, hw: dict = None) -> dict:
    """runs замірів по seconds секунд поспіль (гра має лишатися в тій самій сцені) -> summarize_runs().
    Невдалий прогін (гру згорнули) не зупиняє серію: результат рахується з тих, що вдалися.
    hw — паралельно з записом кадрів стежимо за процесором, відеокартою, пам'яттю, диском і температурами
    (monitor.lag_diagnosis): у результаті з'являється «bottleneck» — що саме обмежувало FPS у цій грі."""
    got, last_err = [], None
    total = seconds * runs
    diag, watcher = {}, None
    if hw is not None:
        import threading
        import monitor as M

        def watch():
            try:
                diag.update(M.lag_diagnosis(hw, total, lambda *_: None, None, game=exe))
            except Exception:  # діагностика — додаток до заміру FPS, а не його умова
                pass
        watcher = threading.Thread(target=E.inherit_cancel(watch), daemon=True)  # «Зупинити» зупиняє й стеження
        watcher.start()
    for i in range(runs):
        if E.CANCEL.is_set():
            break

        def prog(done, _n, text, i=i):
            if progress:
                progress(i * seconds + done, total, tr("fps.run_of", i=i + 1, n=runs) + " · " + text)
        try:
            r = capture(exe, seconds, log, prog)
        except RuntimeError as e:
            last_err = e
            log(tr("fps.run_failed", i=i + 1, err=str(e)))
            continue
        if E.CANCEL.is_set():  # 7.1.1: прогін, що закінчився вже після «Зупинити», — не рахуємо
            last_err = RuntimeError(tr("e.stopped").strip())
            break
        got.append(r)
        if i < runs - 1:  # коротка пауза: PresentMon закриває сесію, гра вирівнює частоти
            end = time.time() + (pause if E.IS_WIN else 0.01)
            while time.time() < end and not E.CANCEL.is_set():
                time.sleep(0.05)
    if watcher:
        watcher.join(15)
    if not got:
        raise last_err or RuntimeError(tr("fps.no_frames", exe=exe))
    res = summarize_runs(got)
    if diag.get("bottleneck"):
        res["bottleneck"] = diag["bottleneck"]
        res["findings"] = [f["key"] for f in diag.get("findings", [])]
    sp = (res.get("spread") or {}).get("avg")
    log(tr("fps.runs_log", n=res["runs"], avg=res["avg"], low=res["low1"],
           sp="—" if sp is None else f"±{sp * 100:.1f}%") + (tr("fps.dropped", n=res["dropped"]) if res["dropped"] else ""))
    return res


def compare(before: dict, after: dict) -> dict:
    """Сумісність зі старим кодом: те саме, що compare_runs (вердикт уже з урахуванням похибки)."""
    return compare_runs(before, after)


def changes_between(t0: int, t1: int) -> list:
    """Записи журналу, створені між двома замірами: їх пропонуємо відкотити, якщо стало гірше."""
    return [tid for tid, e in E.JOURNAL.data["applied"].items() if t0 <= e.get("ts", 0) <= t1]
