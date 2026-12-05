@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Kompilacja Natywnego Rdzenia Rust (Windows 11 x64)
REM
REM Kompiluje crate veritas_core (PyO3) do veritas_core.pyd
REM Wymaga: Rust toolchain (rustc, cargo), Python 3.10+, maturin
REM
REM Wynik:  veritas_core.pyd (w katalogu projektu)
REM ==============================================================================
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%crates\veritas_core\Cargo.toml" (
    set "PROJ_DIR=%SCRIPT_DIR%"
) else if exist "%SCRIPT_DIR%..\crates\veritas_core\Cargo.toml" (
    set "PROJ_DIR=%SCRIPT_DIR%.."
) else (
    set "PROJ_DIR=%SCRIPT_DIR%"
)
pushd "%PROJ_DIR%"

echo ==============================================================================
echo Veritas Timechain — Kompilacja veritas_core (Rust PyO3)
echo ==============================================================================

REM 1. Check Rust
where cargo >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD] Brak kompilatora Rust!
    echo        Uruchom najpierw: skrypty\03_install_rust_toolchain.bat
    echo        Lub zainstaluj recznie: https://rustup.rs
    pause
    exit /b 1
)
echo [OK] Rust toolchain:
rustc --version
cargo --version

REM 2. Check Cargo.toml
if not exist "crates\veritas_core\Cargo.toml" (
    echo [BLAD] Brak crates\veritas_core\Cargo.toml!
    pause
    exit /b 1
)
echo [OK] Cargo.toml znaleziony.

REM 3. Activate venv (for maturin)
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
    echo [OK] Aktywowano .venv
) else (
    echo [OSTRZEZENIE] Brak .venv. Maturin moze nie dzialac poprawnie.
)

REM 4. Try maturin develop (preferred - installs directly into venv)
echo.
echo [*] Metoda 1: maturin develop --release...
maturin develop --release --manifest-path crates\veritas_core\Cargo.toml
if !ERRORLEVEL! EQU 0 (
    echo [OK] veritas_core skompilowany i zainstalowany przez maturin!
    
    REM Copy .pyd to project root for PyInstaller
    for /r ".venv\Lib" %%F in (veritas_core*.pyd) do (
        copy /y "%%F" "veritas_core.pyd" >nul
        echo [OK] Skopiowano %%F -^> veritas_core.pyd
    )
    goto :VERIFY
)

REM 5. Fallback: direct cargo build
echo [*] Metoda 2: cargo build --release...
pushd crates\veritas_core
cargo build --release
set "CARGO_EXIT=!ERRORLEVEL!"
popd

if !CARGO_EXIT! NEQ 0 (
    echo [BLAD] Kompilacja cargo nie powiodla sie!
    echo        Sprawdz logi powyzej pod katem bledow.
    pause
    exit /b 1
)

REM 6. Copy DLL -> .pyd
if exist "crates\veritas_core\target\release\veritas_core.dll" (
    copy /y "crates\veritas_core\target\release\veritas_core.dll" "veritas_core.pyd" >nul
    echo [OK] veritas_core.dll -^> veritas_core.pyd
) else if exist "crates\veritas_core\target\release\libveritas_core.dll" (
    copy /y "crates\veritas_core\target\release\libveritas_core.dll" "veritas_core.pyd" >nul
    echo [OK] libveritas_core.dll -^> veritas_core.pyd
) else (
    echo [BLAD] Nie znaleziono wynikowej DLL w crates\veritas_core\target\release\
    dir "crates\veritas_core\target\release\*.dll" 2>nul
    pause
    exit /b 1
)

:VERIFY
echo.
echo ==============================================================================
echo Weryfikacja veritas_core.pyd
echo ==============================================================================

if not exist "veritas_core.pyd" (
    echo [BLAD] veritas_core.pyd nie istnieje!
    pause
    exit /b 1
)

for %%F in (veritas_core.pyd) do echo [OK] veritas_core.pyd [%%~zF bajtow]

REM Test import
python -c "import veritas_core; print(f'  Wersja: {veritas_core.__version__}'); print(f'  Backend: {veritas_core.BACKEND}')" 2>nul
if !ERRORLEVEL! EQU 0 (
    echo [OK] Import veritas_core pomyslny!
) else (
    echo [OSTRZEZENIE] Import veritas_core nie powiodl sie.
    echo               Moze byc niezgodnosc wersji Pythona lub brak zaleznosci DLL.
)

REM List exported functions
echo.
echo [*] Eksportowane funkcje:
python -c "
import veritas_core as vc
funcs = [x for x in dir(vc) if not x.startswith('_')]
for f in funcs:
    print(f'  • {f}')
print(f'  Razem: {len(funcs)} eksportow')
" 2>nul

echo.
echo ==============================================================================
echo Kompilacja Rust zakonczona pomyslnie!
echo ==============================================================================

popd
pause
