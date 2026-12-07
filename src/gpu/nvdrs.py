"""
OptimaX 7.5 — профілі драйвера NVIDIA для гри (замість NVIDIA Profile Inspector) через публічний NVAPI DRS.

Що можна змінити (ідентифікатори й значення — з NvApiDriverSettings.h публічного NVAPI SDK, MIT):
• режим керування живленням (PREFERRED_PSTATE) — «максимальна продуктивність» тримає частоти під час гри;
• режим низької затримки (PRERENDERLIMIT = 1 — це «Увімк.» у панелі NVIDIA; «Ультра» — недокументований параметр,
  його не чіпаємо);
• обмежувач кадрів драйвера (FRL_FPS);
• вертикальна синхронізація (VSYNCMODE);
• якість фільтрації текстур (QUALITY_ENHANCEMENTS).

Відкат — через журнал OptimaX (E.Tweak custom): для кожного параметра до зміни записуємо, що було в профілі гри
(власне значення або «не задано / заводське»), а якщо профілю гри не було — що профіль створила OptimaX. Відкат
повертає значення, видаляє наше або прибирає створений профіль. OptimaX-Rescue.cmd профілі драйвера не повертає
(без Python з NVAPI не поговорити) — каже, що це робиться в самій OptimaX.

Ефект налаштувань драйвера залежить від гри, тож OptimaX нічого не обіцяє: після зміни — тест FPS гри до/після.
"""
from __future__ import annotations

import ctypes
import os
import re

import engine as E
from i18n import tr

# параметр -> (ідентифікатор, {варіант: значення})
SETTINGS = {
    "power": (0x1057EB71, {"max": 0x1, "adaptive": 0x0, "optimal": 0x5}),
    "latency": (0x007BA09E, {"on": 0x1, "app": 0x0}),
    "fps": (0x10835002, {}),  # обмежувач кадрів: 0 — вимкнено, інакше FPS (до 1023)
    "vsync": (0x00A879CF, {"app": 0x60925292, "off": 0x08416747, "on": 0x47814940, "fast": 0x18888888}),
    "texfilter": (0x00CE2691, {"hperf": 0x14, "perf": 0x0A, "quality": 0x0, "hq": 0xFFFFFFF6}),
}
ORDER = ("power", "latency", "fps", "vsync", "texfilter")
FPS_CHOICES = (0, 60, 120, 144, 165, 240, 360)
FPS_MAX = 1023
IDS = {sid for sid, _v in SETTINGS.values()}
PROFILE_PREFIX = "OptimaX · "
EXE_RE = re.compile(r"^[\w .()+\-\[\]]{1,120}\.exe$", re.I)
# назва профілю — лише дані для NVAPI (не шлях): у NVIDIA є профілі з «:» («Call of Duty: …»)
PROFILE_RE = re.compile(r"^[^\x00-\x1f\x7f]{1,200}$")

# NVAPI
OK, SETTING_NOT_FOUND, PROFILE_NOT_FOUND, EXECUTABLE_NOT_FOUND = 0, -160, -163, -166
PATH_AMBIGUOUS = -182  # те саме ім'я exe в кількох профілях — потрібен повний шлях
INCOMPATIBLE_STRUCT = -9
QI = {"Initialize": 0x0150E828, "CreateSession": 0x0694D52E, "DestroySession": 0xDAD9CFF8,
      "LoadSettings": 0x375DBD6B, "SaveSettings": 0xFCBC7E14, "CreateProfile": 0xCC176068,
      "DeleteProfile": 0x17093206, "FindProfileByName": 0x7E4A9A0B, "CreateApplication": 0x4347A9DE,
      "FindApplicationByName": 0xEEE566B2, "SetSetting": 0x577DD202, "GetSetting": 0x73BF8338,
      "DeleteProfileSetting": 0xE4A26362, "GetProfileInfo": 0x61CD6FD6}
CURRENT_PROFILE = 0  # NVDRS_CURRENT_PROFILE_LOCATION
USTR = ctypes.c_uint16 * 2048


class DrsError(RuntimeError):
    def __init__(self, what: str, code: int = 0):
        super().__init__(f"{what}: NVAPI {code}")
        self.code = code


def valid_value(key: str, v) -> bool:
    if key not in SETTINGS or not isinstance(v, int) or isinstance(v, bool):
        return False
    if key == "fps":
        return v == 0 or 20 <= v <= FPS_MAX
    return v in SETTINGS[key][1].values()


def exe_ok(exe: str) -> bool:
    return isinstance(exe, str) and bool(EXE_RE.match(exe)) and "\\" not in exe and "/" not in exe


def our_profile(exe: str) -> str:
    return PROFILE_PREFIX + exe


# ───────────────────────── NVAPI (ctypes) ─────────────────────────
class _U32Union(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("u32", ctypes.c_uint32), ("rest", ctypes.c_uint8 * 4096)]  # union: DWORD / binary / рядок


class SETTING(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("version", ctypes.c_uint32), ("settingName", USTR), ("settingId", ctypes.c_uint32),
                ("settingType", ctypes.c_uint32), ("settingLocation", ctypes.c_uint32),
                ("isCurrentPredefined", ctypes.c_uint32), ("isPredefinedValid", ctypes.c_uint32),
                ("predefined", _U32Union), ("current", _U32Union)]


class PROFILE(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("version", ctypes.c_uint32), ("profileName", USTR), ("gpuSupport", ctypes.c_uint32),
                ("isPredefined", ctypes.c_uint32), ("numOfApps", ctypes.c_uint32), ("numOfSettings", ctypes.c_uint32)]


class APP_V3(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("version", ctypes.c_uint32), ("isPredefined", ctypes.c_uint32), ("appName", USTR),
                ("userFriendlyName", USTR), ("launcher", USTR), ("fileInFolder", USTR), ("flags", ctypes.c_uint32)]


class APP_V4(ctypes.Structure):
    _pack_ = 4
    _fields_ = APP_V3._fields_ + [("commandLine", USTR)]


def _ver(struct, n: int) -> int:
    return ctypes.sizeof(struct) | (n << 16)


def _ustr(s: str) -> USTR:
    u = USTR()
    data = s.encode("utf-16-le")[:4094]
    ctypes.memmove(u, data, len(data))
    return u


class Nvapi:
    """Сесія DRS через nvapi64.dll із System32 (лише за повним шляхом — межа довіри)."""

    def __init__(self):
        if not E.IS_WIN:
            raise DrsError("nvapi", -2)
        import secfs as SF
        path = os.path.join(SF.system_dir(), "nvapi64.dll")  # межа довіри: не з PATH і не зі змінних середовища
        if not os.path.isfile(path):
            raise DrsError("nvapi64.dll", -2)
        self.dll = ctypes.CDLL(path)
        qi = self.dll.nvapi_QueryInterface
        qi.restype = ctypes.c_void_p
        qi.argtypes = [ctypes.c_uint32]
        self._qi = qi
        self.f = {}
        self._call("Initialize", [], [])
        h = ctypes.c_void_p()
        self._call("CreateSession", [ctypes.POINTER(ctypes.c_void_p)], [ctypes.byref(h)])
        self.h = h
        self.app_struct = APP_V4
        try:
            self._call("LoadSettings", [ctypes.c_void_p], [self.h])
        except Exception:
            self.close()  # сесія вже створена — не лишаємо її відкритою
            raise

    def _fn(self, name: str, argtypes):
        if name not in self.f:
            addr = self._qi(QI[name])
            if not addr:
                raise DrsError(name, -3)
            self.f[name] = ctypes.CFUNCTYPE(ctypes.c_int, *argtypes)(addr)
        return self.f[name]

    def _call(self, name: str, argtypes, args, ok=(OK,)) -> int:
        rc = self._fn(name, argtypes)(*args)
        if rc not in ok:
            raise DrsError(name, rc)
        return rc

    def find_app(self, exe: str):
        """-> дескриптор профілю, у якому є exe, або None."""
        for struct, n in ((self.app_struct, 4 if self.app_struct is APP_V4 else 3), (APP_V3, 3)):
            app = struct()
            app.version = _ver(struct, n)
            prof = ctypes.c_void_p()
            rc = self._fn("FindApplicationByName", [ctypes.c_void_p, ctypes.POINTER(USTR),
                                                    ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p])(
                self.h, ctypes.byref(_ustr(exe)), ctypes.byref(prof), ctypes.byref(app))
            if rc == INCOMPATIBLE_STRUCT and struct is not APP_V3:
                self.app_struct = APP_V3  # старіший драйвер: NVDRS_APPLICATION_V3
                continue
            if rc == EXECUTABLE_NOT_FOUND:
                return None
            if rc == PATH_AMBIGUOUS:
                raise DrsError(tr("nvp.ambiguous"), rc)
            if rc != OK:
                raise DrsError("FindApplicationByName", rc)
            return prof
        return None

    def profile_name(self, prof) -> str:
        p = PROFILE()
        p.version = _ver(PROFILE, 1)
        self._call("GetProfileInfo", [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p],
                   [self.h, prof, ctypes.byref(p)])
        return bytes(p.profileName).decode("utf-16-le", "replace").split("\x00", 1)[0]

    def find_profile(self, name: str):
        prof = ctypes.c_void_p()
        rc = self._call("FindProfileByName", [ctypes.c_void_p, ctypes.POINTER(USTR), ctypes.POINTER(ctypes.c_void_p)],
                        [self.h, ctypes.byref(_ustr(name)), ctypes.byref(prof)], ok=(OK, PROFILE_NOT_FOUND))
        return prof if rc == OK else None

    def create_profile(self, name: str):
        p = PROFILE()
        p.version = _ver(PROFILE, 1)
        p.profileName = _ustr(name)
        prof = ctypes.c_void_p()
        self._call("CreateProfile", [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                   [self.h, ctypes.byref(p), ctypes.byref(prof)])
        return prof

    def add_app(self, prof, exe: str) -> None:
        struct = self.app_struct
        app = struct()
        app.version = _ver(struct, 4 if struct is APP_V4 else 3)
        app.appName = _ustr(exe)
        self._call("CreateApplication", [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p],
                   [self.h, prof, ctypes.byref(app)])

    def get(self, prof, sid: int):
        """-> (значення, власне_значення_профілю) або None, якщо параметр ніде не заданий."""
        s = SETTING()
        s.version = _ver(SETTING, 1)
        rc = self._call("GetSetting", [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p],
                        [self.h, prof, sid, ctypes.byref(s)], ok=(OK, SETTING_NOT_FOUND))
        if rc != OK:
            return None
        own = s.settingLocation == CURRENT_PROFILE and not s.isCurrentPredefined
        return int(s.current.u32), own

    def set(self, prof, sid: int, value: int) -> None:
        s = SETTING()
        s.version = _ver(SETTING, 1)
        s.settingId = sid
        s.settingType = 0  # NVDRS_DWORD_TYPE
        s.current.u32 = value & 0xFFFFFFFF
        self._call("SetSetting", [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p], [self.h, prof, ctypes.byref(s)])

    def delete_setting(self, prof, sid: int) -> None:
        self._call("DeleteProfileSetting", [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32], [self.h, prof, sid],
                   ok=(OK, SETTING_NOT_FOUND))

    def delete_profile(self, prof) -> None:
        self._call("DeleteProfile", [ctypes.c_void_p, ctypes.c_void_p], [self.h, prof], ok=(OK, PROFILE_NOT_FOUND))

    def save(self) -> None:
        self._call("SaveSettings", [ctypes.c_void_p], [self.h])

    def close(self) -> None:
        try:
            self._fn("DestroySession", [ctypes.c_void_p])(self.h)
        except Exception:
            pass


class FakeDrs:
    """Профілі драйвера в пам'яті: демо поза Windows і тести (та сама поведінка, що й у NVAPI)."""
    store = None  # {профіль: {"apps": set, "s": {sid: значення}, "pre": {sid: значення}}}

    def __init__(self):
        if FakeDrs.store is None:
            FakeDrs.reset()
        self.data = {k: dict(apps=set(v["apps"]), s=dict(v["s"]), pre=dict(v["pre"]))
                     for k, v in FakeDrs.store.items()}

    @classmethod
    def reset(cls):
        # як у справжньому драйвері: у CS2 є власний профіль NVIDIA з заводським значенням
        cls.store = {"Counter-Strike 2": dict(apps={"cs2.exe"}, s={}, pre={0x00A879CF: 0x08416747}),
                     "_GLOBAL_": dict(apps=set(), s={0x1057EB71: 0x5}, pre={})}

    def find_app(self, exe):
        exe = exe.replace("/", "\\").rsplit("\\", 1)[-1]  # як драйвер: повний шлях знаходить і запис з ім'ям
        return next((k for k, v in self.data.items() if exe.lower() in {a.lower() for a in v["apps"]}), None)

    def profile_name(self, prof) -> str:
        return prof

    def find_profile(self, name):
        return name if name in self.data else None

    def create_profile(self, name):
        if name in self.data:
            raise DrsError("CreateProfile", -164)
        self.data[name] = dict(apps=set(), s={}, pre={})
        return name

    def add_app(self, prof, exe):
        if self.find_app(exe):
            raise DrsError("CreateApplication", -167)
        self.data[prof]["apps"].add(exe)

    def get(self, prof, sid):
        p = self.data[prof]
        if sid in p["s"]:
            return p["s"][sid], True
        if sid in p["pre"]:
            return p["pre"][sid], False
        g = self.data["_GLOBAL_"]["s"]
        return (g[sid], False) if sid in g else None

    def set(self, prof, sid, value):
        self.data[prof]["s"][sid] = value

    def delete_setting(self, prof, sid):
        self.data[prof]["s"].pop(sid, None)

    def delete_profile(self, prof):
        self.data.pop(prof, None)

    def save(self):
        FakeDrs.store = {k: dict(apps=set(v["apps"]), s=dict(v["s"]), pre=dict(v["pre"])) for k, v in self.data.items()}

    def close(self):
        pass


BACKEND = None  # тести: підмінити справжній NVAPI (FakeDrs) і на Windows без карти NVIDIA


def session():
    if BACKEND is not None:
        return BACKEND()
    return Nvapi() if E.IS_WIN else FakeDrs()


# ───────────────────────── читання ─────────────────────────
def _where(exe: str, path: str = "") -> str:
    """Що шукати в базі драйвера: повний шлях (так драйвер вибирає саме той профіль, що діятиме, і не плутає
    однакові імена exe), а без нього — ім'я файлу."""
    if path and isinstance(path, str) and path.lower().endswith("\\" + exe.lower()) and len(path) < 1000 \
            and "\x00" not in path:
        return path
    return exe


def read(exe: str, path: str = "") -> dict:
    """Що зараз діє для гри: {параметр: значення}, профіль і чи він наш. Лише читання."""
    if not exe_ok(exe):
        raise ValueError(exe)
    s = session()
    try:
        prof = s.find_app(_where(exe, path))
        out = dict(profile=s.profile_name(prof) if prof is not None else "", values={})
        if prof is None:
            return out
        for key in ORDER:
            got = s.get(prof, SETTINGS[key][0])
            if got is not None:
                out["values"][key] = got[0]
        return out
    finally:
        s.close()


# ───────────────────────── зміна через журнал ─────────────────────────
def tweak_id(exe: str) -> str:
    return f"nvdrs:{exe.lower()}"


def change_tweak(exe: str, wanted: dict, path: str = "") -> E.Tweak:
    """Зміна профілю драйвера гри як запис журналу. wanted — {параметр: значення} (лише перевірені значення)."""
    if not exe_ok(exe):
        raise ValueError(exe)
    wanted = {k: v for k, v in (wanted or {}).items() if valid_value(k, v)}

    def op(ctx):
        if E.DRY_RUN and E.IS_WIN:
            ctx.log(f"  [dry-run] NVIDIA DRS {exe}: {wanted}")
            return
        try:
            s = session()
        except (DrsError, OSError) as e:
            ctx.log(tr("nvp.no_api", err=str(e)))
            ctx.fail("NVAPI")
            return
        try:
            _apply(s, exe, wanted, ctx, _where(exe, path))
        except DrsError as e:
            ctx.log(tr("nvp.err", err=str(e)))
            ctx.fail("NVAPI")
        finally:
            s.close()
    op.cmd = f"NVIDIA DRS {exe}"
    t = E.Tweak(tweak_id(exe), "system", [E.F(op)], custom=True)
    t._title = tr("nvp.tw_title", exe=exe)
    return t


def _apply(s, exe: str, wanted: dict, ctx, where: str = "") -> None:
    prof = s.find_app(where or exe)
    name = s.profile_name(prof) if prof is not None else our_profile(exe)
    if not PROFILE_RE.match(name or ""):
        raise DrsError("profile name", -5)
    # 7.5 (аудит): журнал тримає найперший знімок кожного параметра (ключ — exe і параметр). Якщо гру тим часом
    # перенесли в інший профіль, нова зміна лягла б без запису відкату — тож спершу «Повернути як було»
    prev = {u.get("prof") for u in (E.JOURNAL.get(tweak_id(exe)) or {}).get("undo") or [] if isinstance(u, dict)}
    if prev and prev != {name}:
        ctx.log(tr("nvp.moved_apply", prof=", ".join(sorted(str(x) for x in prev))))
        ctx.fail("NVAPI")
        return
    recs = []

    def note(rec):
        ctx.undo.append(rec)  # запис відкату — до зміни
        recs.append(rec)
    saved = False
    try:
        if prof is None:
            # профілю гри немає — створюємо свій; відкат прибере його цілком
            note(dict(t="nvdrs", p=exe, n="profile", prof=name))
            prof = s.find_profile(name) or s.create_profile(name)
            s.add_app(prof, exe)
        for key in ORDER:
            if key not in wanted:
                continue
            sid = SETTINGS[key][0]
            got = s.get(prof, sid)
            old = got[0] if got is not None and got[1] else None  # None — у профілі не задано: відкат видалить наше
            note(dict(t="nvdrs", p=exe, n=f"0x{sid:08X}", prof=name, old=old))
            s.set(prof, sid, wanted[key])
        s.save()
        saved = True
    finally:
        if not saved:
            for rec in recs:  # до SaveSettings у драйвері нічого не змінилося — записи відкату не потрібні
                ctx.undo.discard(rec)
    # перевірка в новій сесії: читаємо збережену базу драйвера, а не копію в пам'яті поточної сесії
    v = session()
    try:
        vp = v.find_profile(name)
        for key in ORDER:
            if key in wanted:
                got = v.get(vp, SETTINGS[key][0]) if vp is not None else None
                if not got or got[0] != wanted[key]:
                    ctx.log(tr("nvp.verify", what=tr(f"nvp.k.{key}")))
                    ctx.fail(key)
                else:
                    ctx.log(tr("nvp.ok", what=tr(f"nvp.k.{key}"), v=label(key, wanted[key])))
    finally:
        v.close()


def valid_rec(rec: dict) -> bool:
    """Запис відкату з журналу: лише відомі параметри й числа (журнал — дані, а не команди)."""
    if not isinstance(rec, dict) or rec.get("t") != "nvdrs" or not exe_ok(rec.get("p")):
        return False
    if not (isinstance(rec.get("prof"), str) and PROFILE_RE.match(rec["prof"])):
        return False
    if rec.get("n") == "profile":
        return rec["prof"] == our_profile(rec["p"])  # видаляти можна лише профіль, який створила OptimaX
    n = rec.get("n")
    if not (isinstance(n, str) and re.fullmatch(r"0x[0-9A-F]{8}", n) and int(n, 16) in IDS):
        return False
    old = rec.get("old")
    return old is None or (isinstance(old, int) and not isinstance(old, bool) and 0 <= old <= 0xFFFFFFFF)


def restore(rec: dict, log) -> None:
    """Відкат одного запису. Гри / профілю вже немає — нема чого повертати (не помилка)."""
    if not valid_rec(rec):
        raise ValueError(tr("e.undo_bad", what=str(rec)[:80]))
    if E.DRY_RUN and E.IS_WIN:
        log(f"  [dry-run] undo nvdrs {rec['p']} {rec['n']}")
        return
    try:
        s = session()
    except (DrsError, OSError) as e:
        raise RuntimeError(tr("nvp.no_api", err=str(e))) from None
    try:
        ours = s.find_profile(rec["prof"])
        if ours is None:
            # профілю з такою назвою немає. Гру перенесли в профіль з іншою назвою (перейменували) — наші значення
            # там лишилися: чесно кажемо, запис лишається в журналі. Профіль видалили — разом з нашими значеннями.
            try:
                app = s.find_app(rec["p"])
            except DrsError:
                app = None
            if app is not None and s.profile_name(app) != rec["prof"]:
                raise RuntimeError(tr("nvp.moved", prof=rec["prof"], now=s.profile_name(app)))
            return
        if rec["n"] == "profile":
            s.delete_profile(ours)
            s.save()
            log(tr("nvp.removed", prof=rec["prof"]))
            return
        sid = int(rec["n"], 16)
        if rec.get("old") is None:
            s.delete_setting(ours, sid)
        else:
            s.set(ours, sid, int(rec["old"]))
        s.save()
    except DrsError as e:
        raise RuntimeError(tr("nvp.err", err=str(e))) from None
    finally:
        s.close()


# ───────────────────────── розумний ліміт кадрів ─────────────────────────
# 7.5.3: коли гра впирається в процесор, кадри скачуть від максимуму до 1% low (CS2 на i5-3570K: 190 → 85). Ліміт
# трохи вище 1% low лишає процесору запас — рівніший фреймтайм ціною кількох кадрів середнього FPS. Число — із заміру
# саме цієї гри; результат перевіряє тест FPS до/після, а не обіцянка
SMART_HEADROOM = 1.15  # ліміт = 1% low + 15%
SMART_BELOW_AVG = 0.95  # і нижче середнього FPS — інакше ліміт не діє
SMART_MIN = 30
SMART_RUNS = 3  # медіана останніх замірів: один невдалий не задає ліміт


def smart_cap(low1, avg) -> int:
    """-> ліміт FPS або 0, якщо даних замало."""
    try:
        low1, avg = float(low1 or 0), float(avg or 0)
    except (TypeError, ValueError):
        return 0
    if low1 <= 0 or avg <= 0 or low1 > avg:
        return 0
    cap = int(round(low1 * SMART_HEADROOM / 5) * 5)
    cap = min(cap, int(avg * SMART_BELOW_AVG))
    return cap if SMART_MIN <= cap <= FPS_MAX else 0


def smart_from_history(rows) -> dict:
    """rows — історія FPS гри (library.fps_history). -> {cap, low1, avg, runs} або {}."""
    good = [r for r in rows or [] if isinstance(r, dict) and r.get("low1") and r.get("avg")][-SMART_RUNS:]
    if not good:
        return {}

    def med(key):
        vals = sorted(float(r[key]) for r in good)
        return vals[len(vals) // 2]
    low1, avg = med("low1"), med("avg")
    cap = smart_cap(low1, avg)
    return dict(cap=cap, low1=round(low1), avg=round(avg), runs=len(good)) if cap else {}


# ───────────────────────── тексти ─────────────────────────
def label(key: str, value) -> str:
    if key == "fps":
        return tr("nvp.fps_off") if not value else tr("nvp.fps_n", n=value)
    for name, v in SETTINGS[key][1].items():
        if v == value:
            return tr(f"nvp.v.{key}.{name}")
    return f"0x{int(value) & 0xFFFFFFFF:08X}"


def choices(key: str) -> list:
    """[(значення, підпис)] для вибору в інтерфейсі."""
    if key == "fps":
        return [(v, label(key, v)) for v in FPS_CHOICES]
    return [(v, tr(f"nvp.v.{key}.{n}")) for n, v in SETTINGS[key][1].items()]
