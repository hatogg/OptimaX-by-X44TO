@echo off
rem OptimaX by X44TO - build the installer Output\OptimaX-Setup-<version>.exe
rem Needs Python 3.10+ and Inno Setup 6.3+ or 7 (winget install JRSoftware.InnoSetup).
rem Optional code signing: set OPTIMAX_PFX=C:\path\cert.pfx and OPTIMAX_PFX_PASS=password first, or (no password)
rem OPTIMAX_CERT_SHA1=<thumbprint> of a certificate in the Windows store. packaging\sign.cmd does the signing, so
rem the password stays out of the build command line and the Inno Setup log (store mode has no password at all).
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

for %%F in (optimizer.py optimax_path.py src\core\engine.py src\hw\hardware.py src\hw\hwnative.py src\core\features.py src\hw\monitor.py src\games\fpstest.py src\net\netlab.py src\core\guard.py src\programs\apps.py src\programs\dxruntime.py src\core\power.py src\core\report.py src\core\hotkeys.py src\core\lifecycle.py src\core\updater.py src\ui\ui_kit.py src\pages\pages_optimize.py src\pages\pages_tools.py src\pages\pages_extra.py src\core\i18n.py src\lang\lang_ui.py src\lang\lang_engine.py src\lang\lang_tweaks.py src\lang\lang_extra.py src\lang\lang_setup.py src\lang\lang_lab.py src\gpu\gpubench.py src\net\adblock.py src\programs\benchtools.py src\pages\pages_lab.py src\core\rescue.py src\core\abtest.py src\ui\smart_ui.py src\ui\onboarding.py src\ui\sharecard.py src\lang\lang_safe.py src\lang\lang_v64.py src\lang\lang_mining.py src\lang\lang_gpu.py src\gpu\mining.py src\gpu\gpuinfo.py src\gpu\gpudiag.py src\gpu\gamedb.py src\gpu\gameengine.py src\pages\pages_mining.py src\hw\crashlog.py src\games\freezecatch.py src\games\library.py src\ui\qr.py src\net\phonemon.py src\core\bugreport.py src\core\whatsnew.py src\core\transfer.py src\pages\pages_library.py src\pages\pages_life.py src\lang\lang_life.py src\core\baseline.py src\core\verify.py src\core\modes.py src\core\selftest.py src\core\secfs.py src\core\shellrestart.py src\gpu\gpuselect.py src\hw\hwtests.py src\hw\cpusensors.py src\hw\storagehealth.py src\gpu\vramtest.py src\hw\hwinfo.py src\hw\dumpanalyzer.py src\hw\procmon.py src\gpu\overlay.py src\ui\overlay_ui.py src\hw\perfdiag.py src\hw\hwreport.py src\pages\pages_hwcenter.py src\pages\pages_hwc2.py src\lang\lang_hwc.py src\lang\lang_hwc2.py src\lang\lang_v613.py src\lang\lang_tune.py src\games\latencytest.py src\hw\native.py src\mouse\mice.py src\mouse\mouse_atk.py src\mouse\mouse_razer.py src\mouse\mouse_asus.py src\mouse\mouse_rapoo.py src\mouse\mouse_sino.py src\hw\boottime.py src\gpu\gputune.py src\pages\pages_gputune.py src\ui\ui_motion.py src\ui\game_ui.py src\hw\memtools.py src\pages\pages_memory.py src\hw\healthcheck.py src\lang\lang_health.py src\lang\lang_channel.py src\pages\pages_health.py src\pages\pages_diskinfo.py src\hw\cpuz.py src\pages\pages_cpuz.py src\hw\pawnio.py src\programs\wingetfix.py src\lang\lang_winget.py src\gpu\gpuz.py src\pages\pages_gpuz.py src\lang\lang_gpuz.py src\mouse\mousetools.py src\pages\pages_mouse.py src\lang\lang_mouse.py src\games\gameprof.py src\pages\pages_gameprof.py src\lang\lang_gameprof.py src\hw\sensors.py src\pages\pages_sensors.py src\lang\lang_sensors.py src\hw\acready.py src\pages\pages_acready.py src\lang\lang_v75.py src\hw\stability.py src\gpu\nvdrs.py src\pages\pages_nvdrs.py src\core\ecomode.py src\pages\pages_eco.py src\lang\lang_eco.py src\pages\pages_toolhub.py src\hw\gameready.py src\pages\pages_gameready.py src\pages\pages_devctl.py src\games\steamopt.py src\pages\pages_steam.py src\hw\bottleneck.py src\lang\lang_v76.py src\core\telemetry.py src\games\winkey.py src\lang\lang_v77.py src\core\whyzero.py src\games\gamepresets.py src\games\anticheat.py src\net\gameserver.py src\core\wuhold.py src\hw\display.py src\games\gamescene.py src\lang\lang_v78_tools.py src\lang\lang_v78_netpath.py src\net\netpath.py src\ui\netpath_ui.py src\lang\lang_v78_frames.py src\lang\lang_v78_ac.py src\lang\lang_v78_game.py src\lang\lang_v78_net.py src\lang\lang_v78_presets.py src\lang\lang_v78_smart.py src\lang\lang_v78_start.py src\lang\lang_v79.py src\gpu\vibrance.py src\games\unhobblex.py src\games\bgrules.py src\games\gamereport.py src\games\stutters.py src\games\borderless.py src\sound\soundcfg.py src\sound\soundengine.py src\sound\sounddev.py src\pages\pages_sound.py src\lang\lang_sound.py src\lang\lang_more.py) do (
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
rem 7.8 (security): compile our own PyInstaller bootloader from source. The prebuilt runw.exe from the wheel is the
rem same file in thousands of unrelated programs, and machine-learning antivirus engines (Microsoft Wacatac.B!ml,
rem Deep Instinct) often flag every program built on it. Needs Visual C++ build tools; the GitHub runner has them.
rem Without a compiler a local build falls back to the prebuilt bootloader with a warning; in CI that is an error.
set "PIV="
for /f "delims=" %%V in ('%PY% -m PyInstaller --version') do set "PIV=%%V"
set "BL_OLD="
for /f "delims=" %%H in ('%PY% packaging\release.py bootloader') do set "BL_OLD=%%H"
echo Compiling the PyInstaller !PIV! bootloader from source...
set "PYINSTALLER_COMPILE_BOOTLOADER=1"
%PY% -m pip install --force-reinstall --no-deps --no-cache-dir --no-binary pyinstaller "pyinstaller==!PIV!"
set "BL_RC=!errorlevel!"
set "PYINSTALLER_COMPILE_BOOTLOADER="
set "BL_NEW="
for /f "delims=" %%H in ('%PY% packaging\release.py bootloader') do set "BL_NEW=%%H"
if "!BL_RC!"=="0" if defined BL_NEW if /i not "!BL_NEW!"=="!BL_OLD!" (
    echo [OK] Own bootloader runw.exe sha256 !BL_NEW!
    goto :bootloader_done
)
if defined CI (
    echo [ERROR] Could not compile the PyInstaller bootloader. See the messages above.
    goto :fail
)
echo [WARN] Could not compile the PyInstaller bootloader ^(Visual C++ build tools needed^) - using the prebuilt one.
echo        Antivirus engines are more likely to flag a build with the prebuilt bootloader.
%PY% -m pip install --force-reinstall --no-deps "pyinstaller==!PIV!"
if errorlevel 1 goto :fail
:bootloader_done

set "ARGS=--noconfirm --clean --windowed --uac-admin --noupx --name OptimaX"
rem 7.5.3: modules live in folders (core, ui, pages...); imports stay flat - see optimax_path.py
set "ARGS=!ARGS! --paths src\core --paths src\ui --paths src\pages --paths src\lang --paths src\hw --paths src\gpu --paths src\games --paths src\mouse --paths src\net --paths src\programs --paths src\sound"
if exist assets\icon.ico set "ARGS=!ARGS! --icon assets\icon.ico"
if exist packaging\version_info.txt set "ARGS=!ARGS! --version-file packaging\version_info.txt"
for %%M in (lang_ui lang_engine lang_tweaks lang_extra lang_setup lang_lab lang_safe lang_v64 lang_mining lang_gpu mining gpuinfo gpudiag gamedb gameengine pages_mining crashlog freezecatch library qr phonemon bugreport whatsnew transfer pages_library pages_life lang_life baseline verify modes gpubench adblock benchtools rescue abtest smart_ui onboarding sharecard selftest secfs buildinfo PyQt6.QtNetwork PyQt6.QtOpenGL gpuselect hwtests cpusensors storagehealth vramtest hwinfo dumpanalyzer procmon overlay overlay_ui perfdiag hwreport pages_hwcenter pages_hwc2 lang_hwc lang_hwc2 lang_v613 lang_tune latencytest native mice mouse_atk mouse_razer mouse_asus mouse_rapoo mouse_sino boottime gputune pages_gputune healthcheck lang_health lang_channel pages_health pages_diskinfo cpuz pages_cpuz pawnio wingetfix dxruntime lang_winget gpuz pages_gpuz lang_gpuz mousetools pages_mouse lang_mouse gameprof pages_gameprof lang_gameprof sensors pages_sensors lang_sensors acready pages_acready lang_v75 stability nvdrs pages_nvdrs ecomode pages_eco lang_eco pages_toolhub gameready pages_gameready pages_devctl steamopt pages_steam bottleneck lang_v76 telemetry winkey lang_v77 whyzero gamepresets anticheat gameserver wuhold display gamescene lang_v78_tools lang_v78_netpath netpath netpath_ui lang_v78_frames lang_v78_ac lang_v78_game lang_v78_net lang_v78_presets lang_v78_smart lang_v78_start lang_v79 vibrance unhobblex bgrules gamereport stutters borderless soundcfg soundengine sounddev shellrestart pages_sound lang_sound lang_more game_ui) do set "ARGS=!ARGS! --hidden-import %%M"
rem 7.1: PawnIO modules (CI puts them into pawnio\ from the official release) - multiplier, voltage, SPD timings
if exist pawnio\IntelMSR.bin set "ARGS=!ARGS! --add-data "pawnio;pawnio""
rem 7.4: AGPL-3.0 - the license and third-party notices travel with the program
for %%F in (LICENSE THIRD_PARTY_NOTICES.txt) do (
    if exist "%%F" set "ARGS=!ARGS! --add-data "%%F;.""
)
rem 7.5.3: pictures live in assets\ (ui_kit.asset looks there)
for %%F in (icon.png bench.png msi.png restore.png spin-up.png spin-down.png autoeq.json.xz) do (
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
set "SIGNMODE="
if defined OPTIMAX_PFX set "SIGNMODE=1"
if defined OPTIMAX_CERT_SHA1 set "SIGNMODE=1"
if defined SIGNMODE (
    for /f "delims=" %%S in ('where signtool 2^>nul') do if not defined SIGNTOOL set "SIGNTOOL=%%S"
    if not defined SIGNTOOL for /f "delims=" %%S in ('dir /b /s "!KITS!\signtool.exe" 2^>nul ^| findstr /i "\\x64\\"') do if not defined SIGNTOOL set "SIGNTOOL=%%S"
    if not defined SIGNTOOL echo [WARN] signtool.exe not found - the build will not be signed.
)
set "OPTIMAX_SIGNTOOL=!SIGNTOOL!"
set "SIGNCMD=%CD%\packaging\sign.cmd"

echo.
echo [2] Building the program folder (dist\OptimaX)...
%PY% -m PyInstaller !ARGS! --onedir optimizer.py
if errorlevel 1 (
    echo [ERROR] PyInstaller failed. See the messages above.
    goto :fail
)
if exist MSI xcopy /e /i /y /q MSI dist\OptimaX\MSI >nul
rem 7.7: PresentMon (MIT, Intel) for FPS - CI puts the verified exe into packaging\tools; the program finds it in
rem tools\ next to OptimaX.exe and no longer has to download it (GitHub API "403 rate limit exceeded")
if exist packaging\tools\PresentMon-*-x64.exe (
    if not exist dist\OptimaX\tools mkdir dist\OptimaX\tools
    copy /y packaging\tools\PresentMon-*-x64.exe dist\OptimaX\tools\ >nul
)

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
            call "!SIGNCMD!" "dist\OptimaX\optimax-native.exe"
            if errorlevel 1 (
                echo [ERROR] Signing optimax-native.exe failed.
                goto :fail
            )
        )
    )
)

rem 7.9: Sound page - the audio engine (packaging\soundengine, unmodified files of the official Equalizer APO installer)
if not exist packaging\soundengine\EqualizerAPO.dll !PY! packaging\release.py soundengine packaging\soundengine
if exist packaging\soundengine\EqualizerAPO.dll (
    xcopy /e /i /y /q packaging\soundengine dist\OptimaX\soundengine >nul
) else (
    echo [WARN] No audio engine files - the Sound page will not work in this build.
)
rem 7.9: Sound page - optimax_sound.dll (microphone processing inside Equalizer APO) and optimax-sound.exe (voice recording).
rem Without cargo the program works, only the microphone is unavailable.
where cargo >nul 2>nul
if errorlevel 1 (
    echo [WARN] cargo not found - building without the sound module.
    if defined CI goto :fail
) else (
    echo [2c] Building the sound module ^(Rust^)...
    cargo build --release --locked --manifest-path native\sound\Cargo.toml
    if errorlevel 1 (
        echo [WARN] Rust build failed - building without the sound module.
        if defined CI goto :fail
    ) else (
        copy /y native\sound\target\release\optimax_sound.dll dist\OptimaX\ >nul
        copy /y native\sound\target\release\optimax-sound.exe dist\OptimaX\ >nul
        if defined SIGNTOOL (
            for %%S in (optimax_sound.dll optimax-sound.exe) do (
                call "!SIGNCMD!" "dist\OptimaX\%%S"
                if errorlevel 1 (
                    echo [ERROR] Signing %%S failed.
                    goto :fail
                )
            )
        )
    )
)

if defined SIGNTOOL (
    echo [3] Signing OptimaX.exe...
    call "!SIGNCMD!" "dist\OptimaX\OptimaX.exe"
    if errorlevel 1 (
        echo [ERROR] Signing failed.
        goto :fail
    )
)

echo.
echo [4] Building the installer with Inno Setup...
if defined SIGNTOOL (
    "!ISCC!" /DMyAppVersion=!VER! /DUseSign "/Sstd=cmd.exe /s /c $q$q!SIGNCMD!$q $f$q" packaging\OptimaX.iss
) else (
    "!ISCC!" /DMyAppVersion=!VER! packaging\OptimaX.iss
)
if errorlevel 1 (
    echo [ERROR] Inno Setup failed. See the messages above.
    goto :fail
)
rem 7.5.3: the release ships OptimaX-Rescue.cmd next to the installer (build.bat used to copy it)
copy /y packaging\OptimaX-Rescue.cmd Output\OptimaX-Rescue.cmd >nul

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
