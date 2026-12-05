@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Czyszczenie Artefaktow Buildu
REM
REM Usuwa:
REM   - dist/        (PyInstaller output)
REM   - build/       (PyInstaller temp)
REM   - __pycache__/ (Python bytecode cache)
REM   - *.spec.bak   (spec backups)
REM   - .pytest_cache/
REM   - dist_installer/ (Inno Setup output)
REM
REM NIE usuwa: .venv, veritas_core.pyd/.so, node_modules
REM ==============================================================================
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%"
) else if exist "%SCRIPT_DIR%..\timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%.."
) else (
    echo [BLAD KRYTYCZNY] Nie znaleziono timechain.spec obok skryptu ani katalog wyzej.
    echo                  Odmowa dzialania poza repozytorium Veritas Timechain.
    pause
    exit /b 1
)
pushd "%PROJ_DIR%"
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD KRYTYCZNY] Nie mozna przejsc do katalogu projektu: %PROJ_DIR%
    pause
    exit /b 1
)
if not exist "timechain.spec" (
    echo [BLAD KRYTYCZNY] %CD% nie jest katalogiem repozytorium ^(brak timechain.spec^).
    popd
    pause
    exit /b 1
)
echo [*] Katalog projektu: %CD%

echo ==============================================================================
echo Veritas Timechain — Czyszczenie Artefaktow Buildu
echo ==============================================================================
echo.
echo OSTRZEZENIE: Zostaną usuniete katalogi dist/, build/, __pycache__/
echo              NIE zostana usuniete: .venv, veritas_core.pyd, pliki zrodlowe
echo.
echo Kontynuowac? (Ctrl+C aby przerwac)
pause

set "CLEANED=0"

REM Remove dist
if exist "dist" (
    echo [*] Usuwanie dist\...
    rmdir /s /q "dist"
    set /a CLEANED+=1
)

REM Remove build
if exist "build" (
    echo [*] Usuwanie build\...
    rmdir /s /q "build"
    set /a CLEANED+=1
)

REM Remove __pycache__
for /d /r . %%D in (__pycache__) do (
    if exist "%%D" (
        echo [*] Usuwanie %%D...
        rmdir /s /q "%%D"
        set /a CLEANED+=1
    )
)

REM Remove .pytest_cache
if exist ".pytest_cache" (
    echo [*] Usuwanie .pytest_cache\...
    rmdir /s /q ".pytest_cache"
    set /a CLEANED+=1
)

REM Remove dist_installer
if exist "dist_installer" (
    echo [*] Usuwanie dist_installer\...
    rmdir /s /q "dist_installer"
    set /a CLEANED+=1
)

REM Remove Rust target (optional - large, ~1GB+)
if exist "crates\veritas_core\target" (
    echo.
    echo [?] Znaleziono crates\veritas_core\target\ ^(cache kompilacji Rust^).
    echo     Usunięcie zaoszczedzi ~1-2 GB, ale nastepna kompilacja bedzie dluzszao.
    set /p "DEL_RUST=Usunac? [y/N]: "
    if /i "!DEL_RUST!"=="y" (
        echo [*] Usuwanie crates\veritas_core\target\...
        rmdir /s /q "crates\veritas_core\target"
        set /a CLEANED+=1
    )
)

echo.
echo [OK] Wyczyszczono !CLEANED! katalogow.
echo.

popd
pause
