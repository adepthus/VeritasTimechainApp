@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Instalacja Rust Toolchain (Windows 11 x64)
REM
REM Instaluje:
REM   - rustup (oficjalny manager toolchainow Rust)
REM   - stable-x86_64-pc-windows-msvc target
REM   - maturin (do budowania PyO3 extensions)
REM
REM Wymagania:
REM   - Visual C++ Build Tools 2019/2022 (dla linkera MSVC)
REM   - Python 3.10+ (dla maturin)
REM   - Dostep do Internetu
REM
REM Usage: Right-click -> "Run as administrator"
REM ==============================================================================
setlocal enabledelayedexpansion

echo ==============================================================================
echo Veritas Timechain — Instalacja Rust Toolchain (Windows 11 x64)
echo ==============================================================================

REM 1. Check if Rust is already installed
where rustup >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] rustup juz zainstalowany.
    rustup --version
    rustc --version
    cargo --version
    echo.
    echo [*] Aktualizacja toolchaina...
    rustup update stable
    goto :INSTALL_MATURIN
)

REM 2. Check for Visual C++ Build Tools (required for MSVC linker)
echo [*] Sprawdzanie Visual C++ Build Tools...
set "HAS_MSVC=0"
where cl.exe >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "HAS_MSVC=1"
    echo [OK] cl.exe wykryty w PATH.
) else (
    for %%P in (
        "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC"
        "C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC"
        "C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Tools\MSVC"
    ) do (
        if exist %%P (
            set "HAS_MSVC=1"
            echo [OK] Visual Studio Build Tools znalezione.
            goto :MSVC_CHECKED
        )
    )
)
:MSVC_CHECKED

if "!HAS_MSVC!"=="0" (
    echo [OSTRZEZENIE] Nie znaleziono Visual C++ Build Tools!
    echo               Rust na Windows wymaga linkera MSVC.
    echo.
    echo   Zainstaluj "Build Tools for Visual Studio 2022":
    echo   https://visualstudio.microsoft.com/visual-cpp-build-tools/
    echo.
    echo   Podczas instalacji zaznacz:
    echo     [x] "C++ Build Tools" workload
    echo     [x] "Windows 11 SDK"
    echo.
    echo Kontynuowac mimo to? ^(Rust zainstaluje sie, ale kompilacja moze nie dzialac^)
    pause
)

REM 3. Download and install rustup
echo [*] Pobieranie rustup-init.exe...
set "RUSTUP_URL=https://win.rustup.rs/x86_64"
set "RUSTUP_INIT=%TEMP%\rustup-init.exe"

REM Try PowerShell download (preferred, no external tools needed)
powershell -Command "Invoke-WebRequest -Uri '%RUSTUP_URL%' -OutFile '%RUSTUP_INIT%' -UseBasicParsing" 2>nul
if not exist "%RUSTUP_INIT%" (
    REM Fallback: try curl (available on Windows 11)
    curl -o "%RUSTUP_INIT%" "%RUSTUP_URL%" 2>nul
)
if not exist "%RUSTUP_INIT%" (
    echo [BLAD] Nie udalo sie pobrac rustup-init.exe!
    echo        Pobierz recznie: https://rustup.rs
    pause
    exit /b 1
)

echo [*] Uruchamianie rustup-init.exe (instalacja domyslna: stable-x86_64-pc-windows-msvc)...
"%RUSTUP_INIT%" -y --default-toolchain stable --default-host x86_64-pc-windows-msvc
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD] Instalacja rustup nie powiodla sie!
    pause
    exit /b 1
)

REM 4. Refresh PATH
set "PATH=%USERPROFILE%\.cargo\bin;%PATH%"
echo [OK] Rust zainstalowany:
rustc --version
cargo --version

:INSTALL_MATURIN
echo.
echo ==============================================================================
echo Instalacja maturin (do budowania veritas_core PyO3)
echo ==============================================================================

REM Check Python
set "PY_CMD="
py -3 --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "PY_CMD=py -3"
) else (
    python --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        set "PY_CMD=python"
    )
)

if defined PY_CMD (
    echo [*] Instalacja maturin przez pip...
    !PY_CMD! -m pip install --upgrade maturin
    echo [OK] maturin zainstalowany.
) else (
    echo [INFO] Python nie wykryty. Instalacja maturin pominieta.
    echo        Zainstaluj Python 3.10+, nastepnie: pip install maturin
)

REM 5. Install cargo-expand and other useful tools (optional)
echo.
echo [*] Instalacja dodatkowych narzedzi Cargo (opcjonalnie)...
cargo install cargo-edit >nul 2>&1

echo.
echo ==============================================================================
echo GOTOWE! Rust toolchain zainstalowany i gotowy do kompilacji.
echo ==============================================================================
echo.
echo Nastepne kroki:
echo   1. Zamknij i otworz ponownie terminal CMD/PowerShell
echo   2. Sprawdz: rustc --version ^&^& cargo --version
echo   3. Skompiluj veritas_core: uruchom 01_build_windows11.bat
echo.
pause
