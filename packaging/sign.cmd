@echo off
rem OptimaX by X44TO - sign one file: packaging\sign.cmd "path\file.exe"
rem Called by build_installer.bat and by Inno Setup (SignTool=std). The certificate password is read from the
rem environment here, so it never appears on the build command line or in the Inno Setup log ("Running Sign Tool").
rem Store mode (no password at all): set OPTIMAX_CERT_SHA1=<certificate thumbprint> instead of OPTIMAX_PFX.
rem Keep this file ASCII-only with CRLF line endings.
setlocal DisableDelayedExpansion
if "%~1"=="" exit /b 2
if not defined OPTIMAX_SIGNTOOL exit /b 3
if defined OPTIMAX_CERT_SHA1 goto :store
"%OPTIMAX_SIGNTOOL%" sign /f "%OPTIMAX_PFX%" /p "%OPTIMAX_PFX_PASS%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%~1"
exit /b
:store
"%OPTIMAX_SIGNTOOL%" sign /sha1 "%OPTIMAX_CERT_SHA1%" /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 "%~1"
exit /b
