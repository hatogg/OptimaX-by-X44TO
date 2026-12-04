@echo off
rem OptimaX by X44TO - portable build: one OptimaX.exe that runs without installation.
rem For a full installer (Start menu, uninstall, updates) use build_installer.bat.
rem Self-test of the result: Output\OptimaX-<ver>-portable.exe --selftest=report.json --selftest-ui
rem Keep this file ASCII-only with CRLF line endings, otherwise cmd.exe misreads it.
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org
    echo         and tick "Add python.exe to PATH" in the installer.
    goto :fail
)

for %%F in (optimizer.py engine.py hardware.py hwnative.py features.py monitor.py fpstest.py netlab.py guard.py apps.py power.py report.py hotkeys.py lifecycle.py updater.py ui_kit.py pages_optimize.py pages_tools.py pages_extra.py i18n.py lang_ui.py lang_engine.py lang_tweaks.py lang_extra.py lang_setup.py lang_lab.py gpubench.py adblock.py benchtools.py pages_lab.py rescue.py abtest.py smart_ui.py sharecard.py lang_safe.py lang_v64.py lang_mining.py lang_gpu.py mining.py gpuinfo.py gpudiag.py gamedb.py pages_mining.py crashlog.py freezecatch.py library.py qr.py phonemon.py bugreport.py whatsnew.py transfer.py pages_library.py pages_life.py lang_life.py baseline.py verify.py modes.py selftest.py secfs.py gpuselect.py hwtests.py cpusensors.py storagehealth.py vramtest.py hwinfo.py dumpanalyzer.py procmon.py overlay.py overlay_ui.py perfdiag.py inspection.py hwreport.py pages_hwcenter.py pages_hwc2.py lang_hwc.py lang_hwc2.py lang_v613.py lang_tune.py latencytest.py native.py mice.py mouse_atk.py mouse_razer.py mouse_asus.py boottime.py gputune.py pages_gputune.py ui_motion.py memtools.py pages_memory.py healthcheck.py lang_health.py lang_channel.py pages_health.py pages_diskinfo.py cpuz.py pages_cpuz.py pawnio.py wingetfix.py lang_winget.py gpuz.py pages_gpuz.py lang_gpuz.py mousetools.py pages_mouse.py lang_mouse.py gameprof.py pages_gameprof.py lang_gameprof.py sensors.py pages_sensors.py lang_sensors.py acready.py pages_acready.py lang_v75.py stability.py nvdrs.py pages_nvdrs.py) do (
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
if exist icon.ico set "ARGS=!ARGS! --icon icon.ico"
if exist version_info.txt set "ARGS=!ARGS! --version-file version_info.txt"
for %%M in (lang_ui lang_engine lang_tweaks lang_extra lang_setup lang_lab lang_safe lang_v64 lang_mining lang_gpu mining gpuinfo gpudiag gamedb pages_mining crashlog freezecatch library qr phonemon bugreport whatsnew transfer pages_library pages_life lang_life baseline verify modes gpubench adblock benchtools rescue abtest smart_ui sharecard selftest secfs buildinfo PyQt6.QtNetwork PyQt6.QtOpenGL gpuselect hwtests cpusensors storagehealth vramtest hwinfo dumpanalyzer procmon overlay overlay_ui perfdiag inspection hwreport pages_hwcenter pages_hwc2 lang_hwc lang_hwc2 lang_v613 lang_tune latencytest native mice mouse_atk mouse_razer mouse_asus boottime gputune pages_gputune healthcheck lang_health lang_channel pages_health pages_diskinfo cpuz pages_cpuz pawnio wingetfix lang_winget gpuz pages_gpuz lang_gpuz mousetools pages_mouse lang_mouse gameprof pages_gameprof lang_gameprof sensors pages_sensors lang_sensors acready pages_acready lang_v75 stability nvdrs pages_nvdrs) do set "ARGS=!ARGS! --hidden-import %%M"
rem 7.1: PawnIO modules (CI puts them into pawnio\ from the official release) - multiplier, voltage, SPD timings
if exist pawnio\IntelMSR.bin set "ARGS=!ARGS! --add-data "pawnio;pawnio""
rem 7.4: AGPL-3.0 - the license and third-party notices travel with the program
for %%F in (icon.png bench.png msi.png restore.png LICENSE THIRD_PARTY_NOTICES.txt) do (
    if exist "%%F" set "ARGS=!ARGS! --add-data "%%F;.""
)

echo.
echo [2] Building the portable EXE...
%PY% -m PyInstaller !ARGS! --onefile optimizer.py
if errorlevel 1 (
    echo [ERROR] PyInstaller failed. See the messages above.
    goto :fail
)
if not exist Output mkdir Output
copy /y dist\OptimaX.exe "Output\OptimaX-!VER!-portable.exe" >nul
copy /y packaging\OptimaX-Rescue.cmd Output\OptimaX-Rescue.cmd >nul

rem Copy the MSI Afterburner folder next to the EXE, if present
if exist MSI xcopy /e /i /y /q MSI dist\MSI >nul

echo.
echo Done: dist\OptimaX.exe  and  Output\OptimaX-!VER!-portable.exe
echo.
if not defined CI pause
exit /b 0

:fail
echo.
echo Build failed.
if not defined CI pause
exit /b 1
