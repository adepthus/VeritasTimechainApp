@echo off
REM Thin delegating wrapper — canonical Windows build script lives in skrypty\01_build_windows11.bat
call "%~dp0skrypty\01_build_windows11.bat" %*
exit /b %ERRORLEVEL%
