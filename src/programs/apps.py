"""
OptimaX — програми та місце на диску: оновлення всіх програм і встановлення популярних через winget,
пошук старих версій драйверів у сховищі драйверів, аналізатор зайнятого місця.
"""
from __future__ import annotations

import glob
import heapq
import os
import re
import stat
import time

import dxruntime as DX
import engine as E
import secfs as SF
from i18n import tr

# ───────────────────────── winget ─────────────────────────
CATALOG = [
    ("games", [("Valve.Steam", "Steam"), ("EpicGames.EpicGamesLauncher", "Epic Games"), ("GOG.Galaxy", "GOG Galaxy"),
               ("Blizzard.BattleNet", "Battle.net"), ("ElectronicArts.EADesktop", "EA app"),
               ("Ubisoft.Connect", "Ubisoft Connect")]),
    ("chat", [("Discord.Discord", "Discord"), ("Telegram.TelegramDesktop", "Telegram"), ("Zoom.Zoom", "Zoom")]),
    ("browsers", [("Google.Chrome", "Google Chrome"), ("Mozilla.Firefox", "Firefox"), ("Brave.Brave", "Brave"),
                  ("Opera.OperaGX", "Opera GX")]),
    ("tools", [("7zip.7zip", "7-Zip"), ("voidtools.Everything", "Everything"), ("ShareX.ShareX", "ShareX"),
               ("Microsoft.PowerToys", "PowerToys"), ("Notepad++.Notepad++", "Notepad++"), ("VideoLAN.VLC", "VLC"),
               ("OBSProject.OBSStudio", "OBS Studio")]),
    ("hw", [("Guru3D.Afterburner", "MSI Afterburner"), ("REALiX.HWiNFO", "HWiNFO"), ("CPUID.CPU-Z", "CPU-Z"),
            ("TechPowerUp.GPU-Z", "GPU-Z"), ("CrystalDewWorld.CrystalDiskInfo", "CrystalDiskInfo")]),
    ("runtime", [("Microsoft.VCRedist.2015+.x64", "Visual C++ 2015–2022 x64"),
                 ("Microsoft.VCRedist.2015+.x86", "Visual C++ 2015–2022 x86"),
                 ("Microsoft.DotNet.DesktopRuntime.8", ".NET Desktop Runtime 8"),
                 ("Microsoft.DirectX", "DirectX End-User Runtime")]),
]
WG_FLAGS = ["--silent", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]
DEMO_UPGRADES = [dict(name="Discord", id="Discord.Discord", version="1.0.9171", available="1.0.9182", source="winget"),
                 dict(name="Google Chrome", id="Google.Chrome", version="129.0.6668.90", available="130.0.6723.70",
                      source="winget"),
                 dict(name="7-Zip 23.01 (x64)", id="7zip.7zip", version="23.01", available="24.08", source="winget"),
                 dict(name="Steam", id="Valve.Steam", version="2.10.91.91", available="Unknown", source="winget")]
DEMO_INSTALLED = {"Valve.Steam", "Discord.Discord", "Google.Chrome", "7zip.7zip", "Microsoft.VCRedist.2015+.x64"}


WINGET_PKG = "Microsoft.DesktopAppInstaller"
_WINGET: dict = {}  # знайдений winget.exe (шукаємо через PowerShell — не щоразу)
WINGET_PS = (f"$p=@(Get-AppxPackage -Name {WINGET_PKG} -ErrorAction SilentlyContinue);"
             f"if(-not $p){{$p=@(Get-AppxPackage -AllUsers -Name {WINGET_PKG} -ErrorAction SilentlyContinue)}};"
             "$p | Sort-Object {[version]$_.Version} -Descending | ForEach-Object { $_.InstallLocation }")


def _ver_of(path: str):
    """Версія пакета з назви папки Microsoft.DesktopAppInstaller_<версія>_x64__… — для вибору найновішої."""
    m = re.search(r"_(\d+(?:\.\d+)*)_", os.path.basename(os.path.dirname(path)))
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)


def winget_candidates() -> list:
    """Справжній winget.exe із папки пакета «Інсталятор програм» (Program Files\\WindowsApps), найновіша версія
    першою. Не з PATH: там стоїть псевдонім %LOCALAPPDATA%\\Microsoft\\WindowsApps\\winget.exe, а цю папку (і PATH
    користувача) може змінити будь-яка програма користувача — OptimaX запустила б її файл з правами адміністратора."""
    out = []
    _rc, text = E.ps(WINGET_PS, 30, ro=True)
    for loc in (text or "").splitlines():
        loc = loc.strip()
        if loc and os.path.isabs(loc):
            out.append(os.path.join(loc, "winget.exe"))
    found = []
    for pf in SF.program_files_dirs()[:1]:  # якщо папку WindowsApps узагалі можна прочитати
        found += glob.glob(os.path.join(pf, "WindowsApps", WINGET_PKG + "_*", "winget.exe"))
    return out + sorted(found, key=_ver_of, reverse=True)


def trusted_tool(path: str) -> bool:
    """Програму, яку OptimaX запускає з правами адміністратора, приймаємо лише з Program Files чи Windows (туди
    звичайна програма користувача писати не може), без посилань і з власником SYSTEM/адміністратори/TrustedInstaller."""
    return (bool(path) and os.path.isfile(path) and not SF.is_reparse(path) and SF.trusted_location(path)
            and SF.trusted_owner(path))


def winget_path():
    if not E.IS_WIN:
        return "winget"
    p = _WINGET.get("path")
    if p and trusted_tool(p):
        return p
    for cand in winget_candidates():
        if trusted_tool(cand):
            _WINGET["path"] = cand
            return cand
    return None  # як і раніше: «winget не знайдено»


WG_NEWEST, WG_NOT_FOUND = -1978335189, -1978335212  # 0x8A15002B — вже найновіша; 0x8A150014 — нічого не знайдено
# 0x8A150109 — встановлено, для завершення треба перезавантажити ПК (7.9, аудит: це не збій)
WG_REBOOT = -1978334967


def signed_rc(rc: int) -> int:
    """7.9 (аудит): Python на Windows віддає код процесу без знака (0x8A15002B = 2316632107), а коди winget у
    документації й тут — зі знаком (-1978335189): «вже найновіша версія» рахувалася невдачею."""
    return rc - 2**32 if rc >= 2**31 else rc


def _rows(out: str) -> list:
    """Рядки таблиці winget після лінії з дефісів."""
    lines = out.replace("\r", "\n").splitlines()
    for i, ln in enumerate(lines):
        if re.fullmatch(r"\s*-{10,}\s*", ln):
            return [x for x in lines[i + 1:] if x.strip()]
    return []


def parse_upgrades(out: str) -> list:
    res = []
    for ln in _rows(out):
        tok = ln.split()
        if len(tok) < 4 or tok[-1].lower() not in ("winget", "msstore"):
            continue
        src, avail, ver = tok[-1], tok[-2], tok[-3]
        rest = tok[:-3]
        if rest and rest[-1] in ("<", ">"):  # «< 1.2.3» — версія з пробілом
            ver = rest.pop() + " " + ver
        if len(rest) < 2:
            continue
        pkg = rest[-1]
        if "." not in pkg:
            continue
        res.append(dict(name=" ".join(rest[:-1]), id=pkg, version=ver, available=avail, source=src))
    return res


def list_upgrades(log) -> list:
    wg = winget_path()
    if not wg:
        raise RuntimeError(tr("apps.no_winget"))
    if not E.IS_WIN:
        log(tr("apps.found_upd", n=len(DEMO_UPGRADES)))
        return [dict(u) for u in DEMO_UPGRADES]
    rc, out = E.run([wg, "upgrade", "--include-unknown", "--accept-source-agreements"], 180, ro=True, enc="utf-8")
    ups, rc = parse_upgrades(out), signed_rc(rc)
    if not ups and rc not in (0, WG_NEWEST, WG_NOT_FOUND):
        if E.CANCEL.is_set():
            raise RuntimeError(tr("e.stopped").strip())
        # 7.9 (аудит): winget не відповів (тайм-аут, джерело недоступне) — це не «усі програми свіжі»
        raise RuntimeError(tr("apps.fail_code", rc=rc).strip())
    log(tr("apps.found_upd", n=len(ups)))
    return ups


def installed_ids(ids) -> set:
    if not E.IS_WIN:
        return {i for i in ids if i in DEMO_INSTALLED}
    # 7.9: DirectX — за файлами: у списку winget його немає
    have = {DX.PKG} if DX.PKG in ids and E.IS_WIN and not DX.missing() else set()
    wg = winget_path()
    if not wg:
        return have
    _, out = E.run([wg, "list", "--accept-source-agreements"], 180, ro=True, enc="utf-8")
    # 7.9 (аудит): лише цілий ID — «Discord.Discord.PTB» не означає, що встановлено «Discord.Discord»
    words = set(out.lower().split())
    return have | {i for i in ids if i.lower() in words}


def _winget_job(args_list, log, progress, verb: str) -> dict:
    wg = winget_path()
    if not wg:
        raise RuntimeError(tr("apps.no_winget"))
    ok = fail = 0
    reboot = False
    for n, (pkg, name) in enumerate(args_list):
        if E.CANCEL.is_set():
            break
        if progress:
            progress(n, len(args_list), name)
        log(f"\n[►] {name}")
        # 7.5.1: у таблиці winget довгий ID обрізано «…» — точний збіг за обрізаним ID завжди дає «не знайдено»;
        # без -e winget шукає за початком і відмовить сам, якщо під нього підходить кілька пакетів
        cut = pkg.endswith(("…", "..."))
        cmd = [wg, verb, "--id", pkg.rstrip("….")] + WG_FLAGS if cut else [wg, verb, "-e", "--id", pkg] + WG_FLAGS
        rc, out = E.run(cmd, 1800, log, enc="utf-8")
        rc = signed_rc(rc)
        lines = [x.strip() for x in out.replace("\r", "\n").splitlines()
                 if x.strip() and not re.fullmatch(r"[\s█▒░\-\\|/.0-9%KMGBkmgb]+", x.strip())]
        for x in lines[-3:]:
            log(f"  {x[:110]}")
        if rc in (0, WG_NEWEST, WG_REBOOT):
            ok += 1
            log(tr("e.done"))
            if rc == WG_REBOOT:
                reboot = True
                log(tr("v78n.wg_reboot"))
        else:
            fail += 1
            log(tr("apps.fail_code", rc=rc))
    if progress:
        progress(len(args_list), len(args_list), tr("e.finished"))
    log("\n" + tr("apps.summary", ok=ok, fail=fail))
    return {"ok": ok, "fail": fail, **({"reboot": True} if reboot else {})}


def install(items, log, progress=None) -> dict:
    """7.9: DirectX — повним пакетом Microsoft (dxruntime), а не веб-інсталятором із winget, який часто не ставиться."""
    rest = [x for x in items if x[0] != DX.PKG]
    res = {"ok": 0, "fail": 0}
    for _pkg, name in (x for x in items if x[0] == DX.PKG):
        log(f"\n[►] {name}")
        try:
            DX.install(log, progress)
            res["ok"] += 1
        except Exception as e:  # мережа, підпис, сам DXSETUP: причину — у журнал і на сторінку, решту ставимо далі
            log(f"  ✗ {e}")
            res["fail"] += 1
            res["why"] = str(e)
        if E.CANCEL.is_set():
            return res
    if rest:
        r = _winget_job(rest, log, progress, "install")
        res["ok"] += r["ok"]
        res["fail"] += r["fail"]
        if r.get("reboot"):
            res["reboot"] = True
    else:
        log("\n" + tr("apps.summary", ok=res["ok"], fail=res["fail"]))
    return res


def upgrade(items, log, progress=None) -> dict:
    return _winget_job(items, log, progress, "upgrade")


# ───────────────────────── старі драйвери ─────────────────────────
DRIVERS_SCRIPT = r"""
$use=@{}; Get-CimInstance Win32_PnPSignedDriver -ErrorAction SilentlyContinue | ForEach-Object { if ($_.InfName) { $use[$_.InfName.ToLower()]=1 } }
Get-WindowsDriver -Online -ErrorAction Stop | ForEach-Object {
  @{inf=$_.Driver; orig=$_.OriginalFileName; prov=$_.ProviderName; cls=$_.ClassName; ver=$_.Version;
    date=$(if($_.Date){$_.Date.ToString('yyyy-MM-dd')}); used=[bool]$use[$_.Driver.ToLower()]} } | ConvertTo-Json -Compress
"""
DEMO_DRIVERS = [
    ("oem41.inf", "nv_dispi.inf", "NVIDIA", "Display", "32.0.15.5612", "2024-06-24", False, 1180),
    ("oem57.inf", "nv_dispi.inf", "NVIDIA", "Display", "32.0.15.6094", "2024-08-14", False, 1215),
    ("oem63.inf", "nv_dispi.inf", "NVIDIA", "Display", "32.0.15.6603", "2024-11-25", True, 1240),
    ("oem12.inf", "hdxrt.inf", "Realtek Semiconductor Corp.", "MEDIA", "6.0.9235.1", "2021-09-03", False, 96),
    ("oem33.inf", "hdxrt.inf", "Realtek Semiconductor Corp.", "MEDIA", "6.0.9549.1", "2023-07-11", True, 98),
    ("oem20.inf", "netrtwlane.inf", "Realtek", "Net", "2024.0.10.204", "2023-12-01", True, 14),
]


def _ver_key(v: str):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.\-]", v or "0"))


def _dir_size(path: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def old_drivers(log) -> list:
    """Старі версії тих самих драйверів (не використовуються жодним пристроєм). Найновішу не чіпаємо."""
    if not E.IS_WIN:
        rows = [dict(inf=a, orig=b, prov=c, cls=d, ver=e, date=f, used=g, size_mb=h) for a, b, c, d, e, f, g, h in
                DEMO_DRIVERS]
    else:
        data = E.ps_json(DRIVERS_SCRIPT, 240) or []
        rows = []
        for d in E.as_list(data):
            if not isinstance(d, dict) or not d.get("inf"):
                continue
            orig = str(d.get("orig") or "")
            size = _dir_size(os.path.dirname(orig)) if orig and os.path.isdir(os.path.dirname(orig)) else 0
            rows.append(dict(inf=d["inf"], orig=os.path.basename(orig).lower(), prov=str(d.get("prov") or ""),
                             cls=str(d.get("cls") or ""), ver=str(d.get("ver") or ""), date=str(d.get("date") or ""),
                             used=bool(d.get("used")), size_mb=round(size / 2**20)))
    groups = {}
    for r in rows:
        groups.setdefault((r["orig"], r["prov"].lower(), r["cls"].lower()), []).append(r)
    old = []
    for items in groups.values():
        if len(items) < 2:
            continue
        items.sort(key=lambda r: (_ver_key(r["ver"]), r["date"]))
        newest = items[-1]
        old += [r for r in items[:-1] if not r["used"] and r is not newest]
    old.sort(key=lambda r: -r["size_mb"])
    log(tr("drv.found", n=len(old), mb=sum(r["size_mb"] for r in old)))
    return old


@E._serial  # 7.5.1: одна зміна системи за раз
def delete_drivers(items, log, progress=None) -> dict:
    ok = done = 0
    for i, r in enumerate(items):
        if E.CANCEL.is_set():
            break
        done += 1
        if progress:
            progress(i, len(items), f"{r['prov']} {r['ver']}")
        # 7.5.1: видалення пакета драйвера не переривати посередині («Зупинити» чекає кінця цього пакета)
        rc, out = E.run(["pnputil", "/delete-driver", r["inf"]], 60, log, stoppable=False)
        if rc == 0:
            ok += 1
            log(tr("drv.deleted", inf=r["inf"], prov=r["prov"], ver=r["ver"]))
        else:
            log(tr("drv.kept", inf=r["inf"]))
    if progress:
        progress(len(items), len(items), tr("e.finished"))
    log(tr("drv.summary", n=ok))
    # 7.8 (аудит): невдачі рахуємо — інакше «Готово», навіть коли жоден пакет не видалився
    return {"ok": ok, "fail": done - ok}


# ───────────────────────── аналізатор місця ─────────────────────────
REPARSE = 0x400


class DiskScan:
    """Розміри папок (до глибини MAX_DEPTH) і найбільші файли. Посилання та точки з'єднання не обходимо."""
    MAX_DEPTH = 7

    def __init__(self, root: str):
        self.root = os.path.normpath(root)
        self.sizes, self.children, self.own = {}, {}, {}
        self.files = []
        self.nfiles = self.ndirs = self.errors = 0

    def run(self, progress=None) -> "DiskScan":
        if not E.IS_WIN:
            return self._demo()
        stack = [(self.root, 0, None)]
        order = []
        t_last = 0.0
        while stack:
            if E.CANCEL.is_set():
                break
            path, depth, parent = stack.pop()
            order.append((path, depth, parent))
            kids, own = [], 0
            try:
                with os.scandir(path) as it:
                    for e in it:
                        try:
                            st = e.stat(follow_symlinks=False)
                            if getattr(st, "st_file_attributes", 0) & REPARSE:
                                continue
                            if stat.S_ISDIR(st.st_mode):
                                kids.append(e.path)
                                stack.append((e.path, depth + 1, path))
                                self.ndirs += 1
                            else:
                                own += st.st_size
                                self.nfiles += 1
                                if len(self.files) < 30:
                                    heapq.heappush(self.files, (st.st_size, e.path))
                                elif st.st_size > self.files[0][0]:
                                    heapq.heapreplace(self.files, (st.st_size, e.path))
                        except OSError:
                            self.errors += 1
            except OSError:
                self.errors += 1
            if own:
                self.own[path] = own
            if depth < self.MAX_DEPTH:
                self.children[path] = kids
            now = time.perf_counter()
            if progress and now - t_last > 0.25:
                t_last = now
                progress(0, 0, tr("disk.scanning", n=self.nfiles, path=path[-60:]))
        # згортаємо розміри знизу вгору: діти завжди йдуть у списку після батьків
        acc = {}
        for path, depth, parent in reversed(order):
            own = self.own.get(path, 0) if depth <= self.MAX_DEPTH else self.own.pop(path, 0)
            total = own + acc.pop(path, 0)
            if depth <= self.MAX_DEPTH:
                self.sizes[path] = total
            if parent is not None:
                acc[parent] = acc.get(parent, 0) + total
        self.files = sorted(self.files, reverse=True)
        return self

    def _demo(self) -> "DiskScan":
        r = self.root.rstrip("\\/") or "C:"
        self.root = r
        tree = {r: [("Windows", 31.2), ("Program Files", 24.8), ("Program Files (x86)", 19.6), ("Users", 88.4),
                    ("ProgramData", 6.1), ("hiberfil.sys", 12.7), ("pagefile.sys", 8.0)],
                f"{r}\\Users": [("User", 87.9), ("Public", 0.5)],
                f"{r}\\Users\\User": [("AppData", 41.6), ("Downloads", 27.3), ("Videos", 12.2), ("Documents", 4.9),
                                      ("Desktop", 1.9)],
                f"{r}\\Users\\User\\AppData": [("Local", 33.1), ("Roaming", 7.8), ("LocalLow", 0.7)],
                f"{r}\\Program Files (x86)": [("Steam", 17.9), ("Microsoft", 1.1), ("Google", 0.6)]}
        for parent, kids in tree.items():
            self.children[parent] = []
            for name, gb in kids:
                p = f"{parent}\\{name}"
                if "." in name:  # файл
                    self.own[parent] = self.own.get(parent, 0) + int(gb * 2**30)
                    self.files.append((int(gb * 2**30), p))
                    continue
                self.children[parent].append(p)
                self.sizes[p] = int(gb * 2**30)
        for parent in tree:
            self.sizes[parent] = self.own.get(parent, 0) + sum(self.sizes.get(k, 0) for k in self.children[parent])
        self.files += [(int(9.4 * 2**30), f"{r}\\Users\\User\\Downloads\\Cyberpunk2077_backup.zip"),
                       (int(4.1 * 2**30), f"{r}\\Users\\User\\Videos\\2026-10-12 21-04-55.mkv"),
                       (int(2.8 * 2**30), f"{r}\\Users\\User\\Downloads\\Win11_25H2_Ukrainian_x64.iso")]
        self.files.sort(reverse=True)
        self.nfiles, self.ndirs = 412_580, 96_114
        return self

    def items(self, path: str) -> list:
        """Вміст папки: [(шлях, розмір, це_папка)] від найбільшого, плюс «файли в цій папці»."""
        out = [(k, self.sizes.get(k, 0), True) for k in self.children.get(path, [])]
        if self.own.get(path):
            out.append((path, self.own[path], False))
        return sorted(out, key=lambda x: -x[1])
