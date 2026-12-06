@echo off
REM Thin delegating wrapper — canonical Windows build script lives in scripts\01_build_windows11.bat
call "%~dp0scripts\01_build_windows11.bat" %*
exit /b %ERRORLEVEL%
