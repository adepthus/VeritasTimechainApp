@echo off
REM Thin delegating wrapper — canonical Rust toolchain setup script lives in skrypty\03_install_rust_toolchain.bat
call "%~dp0skrypty\03_install_rust_toolchain.bat" %*
exit /b %ERRORLEVEL%
