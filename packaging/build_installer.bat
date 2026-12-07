@echo off
rem OptimaX by X44TO - build the installer Output\OptimaX-Setup-<version>.exe
rem Needs Python 3.10+ and Inno Setup 6.3+ or 7 (winget install JRSoftware.InnoSetup).
rem Optional code signing: set OPTIMAX_PFX=C:\path\cert.pfx and OPTIMAX_PFX_PASS=password first.
rem Optional update channel for winget manifests: set OPTIMAX_UPDATE_REPO=owner/repo
rem Keep this file ASCII-only with CRLF line endings, otherwise cmd.exe misreads it.
set "KITS=%ProgramFiles(x86)%\Windows Kits\10\bin"
set "PF86=%ProgramFiles(x86)%"
setlocal EnableDelayedExpansion
rem 7.5.3: the script lives in packaging\ - build from the repository root
cd /d "%~dp0.."

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org
    echo         and tick "Add python.exe to PATH" in the installer.
    goto :fail
)

for %%F in (optimizer.py optimax_path.py core\engine.py hw\hardware.py hw\hwnative.py core\features.py hw\monitor.py games\fpstest.py net\netlab.py core\guard.py programs\apps.py core\power.py core\report.py core\hotkeys.py core\lifecycle.py core\updater.py ui\ui_kit.py pages\pages_optimize.py pages\pages_tools.py pages\pages_extra.py core\i18n.py lang\lang_ui.py lang\lang_engine.py lang\lang_tweaks.py lang\lang_extra.py lang\lang_setup.py lang\lang_lab.py gpu\gpubench.py net\adblock.py programs\benchtools.py pages\pages_lab.py core\rescue.py core\abtest.py ui\smart_ui.py ui\sharecard.py lang\lang_safe.py lang\lang_v64.py lang\lang_mining.py lang\lang_gpu.py gpu\mining.py gpu\gpuinfo.py gpu\gpudiag.py gpu\gamedb.py pages\pages_mining.py hw\crashlog.py games\freezecatch.py games\library.py ui\qr.py net\phonemon.py core\bugreport.py core\whatsnew.py core\transfer.py pages\pages_library.py pages\pages_life.py lang\lang_life.py core\baseline.py core\verify.py core\modes.py core\selftest.py core\secfs.py gpu\gpuselect.py hw\hwtests.py hw\cpusensors.py hw\storagehealth.py gpu\vramtest.py hw\hwinfo.py hw\dumpanalyzer.py hw\procmon.py gpu\overlay.py ui\overlay_ui.py hw\perfdiag.py hw\inspection.py hw\hwreport.py pages\pages_hwcenter.py pages\pages_hwc2.py lang\lang_hwc.py lang\lang_hwc2.py lang\lang_v613.py lang\lang_tune.py games\latencytest.py hw\native.py mouse\mice.py mouse\mouse_atk.py mouse\mouse_razer.py mouse\mouse_asus.py hw\boottime.py gpu\gputune.py pages\pages_gputune.py ui\ui_motion.py hw\memtools.py pages\pages_memory.py hw\healthcheck.py lang\lang_health.py lang\lang_channel.py pages\pages_health.py pages\pages_diskinfo.py hw\cpuz.py pages\pages_cpuz.py hw\pawnio.py programs\wingetfix.py lang\lang_winget.py gpu\gpuz.py pages\pages_gpuz.py lang\lang_gpuz.py mouse\mousetools.py pages\pages_mouse.py lang\lang_mouse.py games\gameprof.py pages\pages_gameprof.py lang\lang_gameprof.py hw\sensors.py pages\pages_sensors.py lang\lang_sensors.py hw\acready.py pages\pages_acready.py lang\lang_v75.py hw\stability.py gpu\nvdrs.py pages\pages_nvdrs.py) do (
    if not exist "%%F" (
        echo [ERROR] %%F not found next to this script.
        goto :fail
    )
)

for /f "delims=" %%V in ('%PY% packaging\release.py version') do set "VER=%%V"
if not defined VER (
    echo [ERROR] Could not read the version from engine.py.
    goto :fail
)
echo Version: !VER!
%PY% packaging\release.py version-info >nul
rem buildinfo.py: update repo (OPTIMAX_UPDATE_REPO=owner/repo) and commit, read by the built program
%PY% packaging\release.py buildinfo >nul
if errorlevel 1 goto :fail

echo.
echo [1] Installing PyQt6 and PyInstaller...
rem PyQt6 is pinned in requirements.txt: Qt 6.13+ no longer runs on Windows 10
%PY% -m pip install --upgrade -r requirements.txt "pyinstaller>=6.10,<7"
if errorlevel 1 (
    echo [ERROR] pip install failed. See the messages above.
    goto :fail
)

set "ARGS=--noconfirm --clean --windowed --uac-admin --noupx --name OptimaX"
rem 7.5.3: modules live in folders (core, ui, pages...); imports stay flat - see optimax_path.py
set "ARGS=!ARGS! --paths core --paths ui --paths pages --paths lang --paths hw --paths gpu --paths games --paths mouse --paths net --paths programs"
if exist assets\icon.ico set "ARGS=!ARGS! --icon assets\icon.ico"
if exist packaging\version_info.txt set "ARGS=!ARGS! --version-file packaging\version_info.txt"
for %%M in (lang_ui lang_engine lang_tweaks lang_extra lang_setup lang_lab lang_safe lang_v64 lang_mining lang_gpu mining gpuinfo gpudiag gamedb pages_mining crashlog freezecatch library qr phonemon bugreport whatsnew transfer pages_library pages_life lang_life baseline verify modes gpubench adblock benchtools rescue abtest smart_ui sharecard selftest secfs buildinfo PyQt6.QtNetwork PyQt6.QtOpenGL gpuselect hwtests cpusensors storagehealth vramtest hwinfo dumpanalyzer procmon overlay overlay_ui perfdiag inspection hwreport pages_hwcenter pages_hwc2 lang_hwc lang_hwc2 lang_v613 lang_tune latencytest native mice mouse_atk mouse_razer mouse_asus boottime gputune pages_gputune healthcheck lang_health lang_channel pages_health pages_diskinfo cpuz pages_cpuz pawnio wingetfix lang_winget gpuz pages_gpuz lang_gpuz mousetools pages_mouse lang_mouse gameprof pages_gameprof lang_gameprof sensors pages_sensors lang_sensors acready pages_acready lang_v75 stability nvdrs pages_nvdrs) do set "ARGS=!ARGS! --hidden-import %%M"
rem 7.1: PawnIO modules (CI puts them into pawnio\ from the official release) - multiplier, voltage, SPD timings
if exist pawnio\IntelMSR.bin set "ARGS=!ARGS! --add-data "pawnio;pawnio""
rem 7.4: AGPL-3.0 - the license and third-party notices travel with the program
for %%F in (LICENSE THIRD_PARTY_NOTICES.txt) do (
    if exist "%%F" set "ARGS=!ARGS! --add-data "%%F;.""
)
rem 7.5.3: pictures live in assets\ (ui_kit.asset looks there)
for %%F in (icon.png bench.png msi.png restore.png) do (
    if exist "assets\%%F" set "ARGS=!ARGS! --add-data "assets\%%F;assets""
)

set "ISCC="
for %%P in ("!PF86!\Inno Setup 7\ISCC.exe" "%ProgramFiles%\Inno Setup 7\ISCC.exe" "!PF86!\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do (
    if not defined ISCC if exist "%%~P" set "ISCC=%%~P"
)
if not defined ISCC for /f "delims=" %%I in ('where iscc 2^>nul') do if not defined ISCC set "ISCC=%%I"
if not defined ISCC (
    echo [ERROR] Inno Setup not found. Install it with:
    echo         winget install JRSoftware.InnoSetup
    echo         or from https://jrsoftware.org/isdl.php and run this script again.
    goto :fail
)

set "SIGNTOOL="
if defined OPTIMAX_PFX (
    for /f "delims=" %%S in ('where signtool 2^>nul') do if not defined SIGNTOOL set "SIGNTOOL=%%S"
    if not defined SIGNTOOL for /f "delims=" %%S in ('dir /b /s "!KITS!\signtool.exe" 2^>nul ^| findstr /i "\\x64\\"') do if not defined SIGNTOOL set "SIGNTOOL=%%S"
    if not defined SIGNTOOL echo [WARN] signtool.exe not found - the build will not be signed.
)

echo.
echo [2] Building the program folder (dist\OptimaX)...
%PY% -m PyInstaller !ARGS! --onedir optimizer.py
if errorlevel 1 (
    echo [ERROR] PyInstaller failed. See the messages above.
    goto :fail
)
if exist MSI xcopy /e /i /y /q MSI dist\OptimaX\MSI >nul

rem 7.4: optimax-native.exe (Rust, native\) - fast background tests. No cargo - the program works without it
rem (Python versions of the same tests); a failed Rust build does not stop the installer either.
where cargo >nul 2>nul
if errorlevel 1 (
    echo [WARN] cargo not found - building without optimax-native.exe ^(Python versions will be used^).
) else (
    echo [2b] Building optimax-native.exe ^(Rust^)...
    cargo build --release --locked --manifest-path native\Cargo.toml
    if errorlevel 1 (
        echo [WARN] Rust build failed - building without optimax-native.exe.
    ) else (
        copy /y native\target\release\optimax-native.exe dist\OptimaX\ >nul
        if defined SIGNTOOL (
            "!SIGNTOOL!" sign /f "%OPTIMAX_PFX%" /p "%OPTIMAX_PFX_PASS%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "dist\OptimaX\optimax-native.exe"
            if errorlevel 1 (
                echo [ERROR] Signing optimax-native.exe failed.
                goto :fail
            )
        )
    )
)

if defined SIGNTOOL (
    echo [3] Signing OptimaX.exe...
    "!SIGNTOOL!" sign /f "%OPTIMAX_PFX%" /p "%OPTIMAX_PFX_PASS%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "dist\OptimaX\OptimaX.exe"
    if errorlevel 1 (
        echo [ERROR] Signing failed.
        goto :fail
    )
)

echo.
echo [4] Building the installer with Inno Setup...
if defined SIGNTOOL (
    "!ISCC!" /DMyAppVersion=!VER! /DUseSign "/Sstd=$q!SIGNTOOL!$q sign /f $q%OPTIMAX_PFX%$q /p $q%OPTIMAX_PFX_PASS%$q /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $f" packaging\OptimaX.iss
) else (
    "!ISCC!" /DMyAppVersion=!VER! packaging\OptimaX.iss
)
if errorlevel 1 (
    echo [ERROR] Inno Setup failed. See the messages above.
    goto :fail
)

echo.
echo [5] winget manifests...
%PY% packaging\release.py winget "Output\OptimaX-Setup-!VER!.exe"

echo.
echo Done: Output\OptimaX-Setup-!VER!.exe
echo.
if not defined CI pause
exit /b 0

:fail
echo.
echo Build failed.
if not defined CI pause
exit /b 1
