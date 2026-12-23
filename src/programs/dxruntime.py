"""
OptimaX 7.9 — додаткові бібліотеки DirectX 9–11 (d3dx9_43, xinput1_3, d3dx11_43…), яких немає в самій Windows.

До 7.9 їх ставив winget (Microsoft.DirectX), а це маленький веб-інсталятор dxwebsetup: він докачує частини сам і на
багатьох ПК не може. Тепер беремо повний пакет Microsoft «June 2010» і запускаємо його DXSETUP.

Межа довіри: адреса — константа (сайт Microsoft), файл лягає в папку, куди пишуть лише адміністратори, і запускається
тільки з дійсним підписом Microsoft Corporation. Чи все встановилось, вирішують самі файли, а не код повернення.
"""
from __future__ import annotations

import os
import shutil

import engine as E
import secfs as SF
from i18n import tr

PKG = "Microsoft.DirectX"
URL = ("https://download.microsoft.com/download/8/4/A/84A35BF1-DAFE-4AE8-82AF-AD2AE20B6B14/"
       "directx_Jun2010_redist.exe")
PUBLISHER = "Microsoft Corporation"
MIN_SIZE, MAX_SIZE = 90 << 20, 120 << 20  # пакет — 95,6 МБ
FILES = ("d3dx9_43.dll", "xinput1_3.dll", "d3dx11_43.dll")


def missing() -> list:
    """Яких файлів бракує в System32 і SysWOW64 (32-бітні ігри беруть звідти)."""
    win = SF.windows_dir() if E.IS_WIN else os.environ.get("WINDIR") or r"C:\Windows"
    dirs = [os.path.join(win, "System32")]
    if os.path.isdir(os.path.join(win, "SysWOW64")):
        dirs.append(os.path.join(win, "SysWOW64"))
    return [os.path.join(d, f) for d in dirs for f in FILES if not os.path.isfile(os.path.join(d, f))]


def microsoft_signed(path: str) -> bool:
    import verify as V
    return V.signature(path)["status"] == "valid" and V._cn(V.signer(path)) == PUBLISHER.lower()


def _download(dest: str, log, progress) -> None:
    import updater as U
    try:
        with U._open(URL, 60) as r, SF.remove_then_create(dest, "wb") as f:
            total, got = int(r.headers.get("Content-Length") or 0), 0
            while chunk := r.read(1 << 17):
                if E.CANCEL.is_set():
                    raise InterruptedError(tr("e.stopped").strip())
                got += len(chunk)
                if got > MAX_SIZE:
                    raise RuntimeError(tr("fps.bad_download"))
                f.write(chunk)
                if progress and total:
                    progress(got, total, tr("upd.downloading", mb=f"{got / 2**20:.0f}"))
    except InterruptedError as e:
        raise RuntimeError(str(e)) from None
    except OSError as e:  # сертифікат, антивірус чи проксі ламають з'єднання Python — системним завантажувачем
        log(f"  · {type(e).__name__}: {str(e)[:120]}")
        if os.path.lexists(dest):
            os.remove(dest)
        E.ps("[Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor 3072;"
             "$ProgressPreference='SilentlyContinue';"
             f"Invoke-WebRequest -UseBasicParsing -Uri {SF.psq(URL)} -OutFile {SF.psq(dest)}", 900, ro=True)
        if E.CANCEL.is_set():
            raise RuntimeError(tr("e.stopped").strip()) from None
        if not os.path.isfile(dest):
            raise RuntimeError(tr("v79.dx_no_net")) from None
    if not MIN_SIZE <= os.path.getsize(dest) <= MAX_SIZE:
        raise RuntimeError(tr("fps.bad_download"))


def _setup_log(size: int) -> list:
    """Нові рядки C:\\Windows\\DXError.log — чому відмовив сам DXSETUP."""
    try:
        with open(os.path.join(SF.windows_dir(), "DXError.log"), "rb") as f:
            f.seek(size)
            text = f.read(1 << 16).decode("mbcs" if E.IS_WIN else "latin-1", "replace")
    except (OSError, LookupError):
        return []
    return [x.strip()[:160] for x in text.splitlines() if x.strip() and not x.startswith("---")][-4:]


def install(log, progress=None) -> None:
    """Завантажити, перевірити, встановити. Не вийшло — RuntimeError із причиною."""
    if not E.IS_WIN or E.DRY_RUN:
        log("  [dry-run] DXSETUP.exe /silent")
        return
    if not missing():
        log("  " + tr("v79.dx_have"))
        return
    root = E.admin_dir("directx")
    pkg, out = os.path.join(root, "directx_Jun2010_redist.exe"), os.path.join(root, "setup")
    try:
        shutil.rmtree(out, ignore_errors=True)
        log("  " + tr("v79.dx_dl"))
        _download(pkg, log, progress)
        if not microsoft_signed(pkg):
            raise RuntimeError(tr("v79.dx_sig"))
        if progress:
            progress(1, 1, tr("v79.dx_run"))
        log("  " + tr("v79.dx_run"))
        os.makedirs(out)
        E.run([pkg, "/Q", "/C", f"/T:{out}"], 300, log)
        if E.CANCEL.is_set():  # 7.9 (аудит): «Зупинити» під час розпакування — DXSETUP з половини файлів не запускаємо
            raise RuntimeError(tr("e.stopped").strip())
        setup = os.path.join(out, "DXSETUP.exe")
        if not os.path.isfile(setup):
            raise RuntimeError(tr("v79.dx_unpack"))
        try:
            size = os.path.getsize(os.path.join(SF.windows_dir(), "DXError.log"))
        except OSError:
            size = 0
        # не зупиняємо посередині: DXSETUP копіює файли в System32
        rc, _ = E.run([setup, "/silent"], 900, log, stoppable=False)
        left = missing()
        if left:
            for x in _setup_log(size):
                log("  · " + x)
            raise RuntimeError(tr("v79.dx_left", rc=rc, files=", ".join(sorted({os.path.basename(p) for p in left}))))
        log("  " + tr("v79.dx_ok"))
    finally:
        shutil.rmtree(out, ignore_errors=True)
        if os.path.lexists(pkg):
            os.remove(pkg)
