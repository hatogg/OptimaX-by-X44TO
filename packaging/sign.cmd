@echo off
rem OptimaX by X44TO - sign one file: packaging\sign.cmd "path\file.exe"
rem Called by build_installer.bat and by Inno Setup (SignTool=std). The certificate password is read from the
rem environment here, so it stays out of the build command line and the Inno Setup log ("Running Sign Tool"). It is
rem still on signtool.exe's own command line while it runs - store mode has no password at all and is recommended:
rem set OPTIMAX_CERT_SHA1=<certificate thumbprint> instead of OPTIMAX_PFX. A password must not contain a quote (").
rem Keep this file ASCII-only with CRLF line endings.
setlocal DisableDelayedExpansion
if "%~1"=="" exit /b 2
if not defined OPTIMAX_SIGNTOOL exit /b 3
if defined OPTIMAX_CERT_SHA1 goto :store
if not defined OPTIMAX_PFX_PASS goto :pfx
rem A quote in the password would break the signtool line below. Checked with delayed expansion: its result is not
rem parsed again, so the password cannot turn into commands here (%%-expansion inside IF would be parsed).
setlocal EnableDelayedExpansion
set "Q=!OPTIMAX_PFX_PASS:"=!"
if not "!Q!"=="!OPTIMAX_PFX_PASS!" (
    echo [ERROR] OPTIMAX_PFX_PASS contains a quote character - signtool would get broken arguments.
    exit /b 4
)
endlocal
:pfx
"%OPTIMAX_SIGNTOOL%" sign /f "%OPTIMAX_PFX%" /p "%OPTIMAX_PFX_PASS%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%~1"
exit /b
:store
"%OPTIMAX_SIGNTOOL%" sign /sha1 "%OPTIMAX_CERT_SHA1%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%~1"
exit /b
