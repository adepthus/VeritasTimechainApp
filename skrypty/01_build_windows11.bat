@echo off
REM ==============================================================================
REM Veritas Timechain Suite (v21.5.0-rust) — Master Build Script
REM Target: Windows 11 x64 (compatible with Windows 10 x64)
REM
REM This script:
REM   [1] Detects Python 3.10-3.12 (py launcher or PATH)
REM   [2] Creates/recreates .venv with correct Python version
REM   [3] Generates multi-resolution celtic_knot.ico
REM   [4] Installs ALL Python dependencies (pip + requirements.txt)
REM   [5] Compiles Rust native core (PyO3 via maturin or cargo)
REM   [6] Builds .EXE via PyInstaller (timechain.spec)
REM   [7] Verifies output binary
REM   [8] Compiles Inno Setup installer (if ISCC available)
REM
REM Usage: Right-click -> "Run as administrator" (recommended)
REM   Or:  cmd /c 01_build_windows11.bat
REM ==============================================================================
setlocal enabledelayedexpansion

set "BUILD_VER=21.5.0-rust"
set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%"
) else if exist "%SCRIPT_DIR%..\timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%.."
) else (
    set "PROJ_DIR=%SCRIPT_DIR%"
)

REM --- Navigate to project root ---
pushd "%PROJ_DIR%"
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD KRYTYCZNY] Nie mozna przejsc do katalogu projektu: %PROJ_DIR%
    pause
    exit /b 1
)
echo [*] Katalog projektu: %CD%

echo ==============================================================================
echo [1/8] Detekcja i weryfikacja srodowiska kompilacji (Windows 11 x64)
echo ==============================================================================

REM --- Check for Visual C++ Build Tools (needed for some pip packages) ---
set "HAS_MSVC=0"
where cl.exe >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "HAS_MSVC=1"
    echo [OK] Visual C++ Compiler ^(cl.exe^) wykryty w PATH.
) else (
    REM Check common VS locations
    if exist "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC" (
        set "HAS_MSVC=1"
        echo [OK] Visual Studio 2022 Community wykryty.
    ) else if exist "C:\Program Files\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC" (
        set "HAS_MSVC=1"
        echo [OK] Visual Studio 2022 Build Tools wykryty.
    ) else if exist "C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Tools\MSVC" (
        set "HAS_MSVC=1"
        echo [OK] Visual Studio 2019 Build Tools wykryty.
    ) else (
        echo [OSTRZEZENIE] Nie wykryto Visual C++ Build Tools.
        echo               Niektore pakiety pip ^(np. simpleaudio^) wymagaja kompilatora C.
        echo               Zainstaluj: https://visualstudio.microsoft.com/visual-cpp-build-tools/
    )
)

REM --- Check for Visual C++ Redistributable (required at runtime) ---
reg query "HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Visual C++ Redistributable 2015-2022 ^(x64^) zainstalowany.
) else (
    echo [OSTRZEZENIE] Brak Visual C++ Redistributable 2015-2022 ^(x64^).
    echo               Aplikacja moze nie uruchomic sie na czystym systemie.
    echo               Pobierz: https://aka.ms/vs/17/release/vc_redist.x64.exe
)

REM --- Check Git (optional, for version info) ---
where git >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f "tokens=*" %%g in ('git describe --tags --always 2^>nul') do set "GIT_REV=%%g"
    echo [OK] Git wykryty. Rewizja: !GIT_REV!
) else (
    echo [INFO] Git nie wykryty w PATH ^(opcjonalne^).
)

echo ==============================================================================
echo [2/8] Czyszczenie artefaktow poprzedniego buildu
echo ==============================================================================
if exist "dist\VeritasTimechain" (
    echo [*] Usuwanie dist\VeritasTimechain...
    rmdir /s /q "dist\VeritasTimechain"
)
if exist "build" (
    echo [*] Usuwanie build\...
    rmdir /s /q "build"
)
echo [OK] Wyczyszczono.

echo ==============================================================================
echo [3/8] Detekcja interpretera Python (py launcher / PATH)
echo ==============================================================================
set "PY_CMD="

REM Prefer py launcher with specific version
for %%V in (-3.12 -3.11 -3.10 -3) do (
    py %%V --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        set "PY_CMD=py %%V"
        goto :PYTHON_OK
    )
)

REM Fallback to python in PATH
python --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "PY_CMD=python"
    goto :PYTHON_OK
)

echo [BLAD KRYTYCZNY] Nie znaleziono interpretera Python w systemie!
echo                  Zainstaluj Python 3.10+ (zalecany 3.12 x64):
echo                  https://www.python.org/downloads/
echo                  UWAGA: Zaznacz "Add Python to PATH" podczas instalacji!
pause
exit /b 1

:PYTHON_OK
echo [OK] Interpreter: !PY_CMD!
for /f "tokens=*" %%v in ('!PY_CMD! --version 2^>^&1') do echo     Wersja: %%v

REM --- Verify Python architecture (must be x64) ---
!PY_CMD! -c "import struct; exit(0 if struct.calcsize('P')*8==64 else 1)" >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD KRYTYCZNY] Wykryto 32-bitowy Python! Wymagany jest Python x64.
    echo                  Pobierz wersje x64: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Architektura Python: x64

echo ==============================================================================
echo [4/8] Konfiguracja wirtualnego srodowiska (.venv)
echo ==============================================================================

REM Check existing .venv version compatibility
if exist ".venv\Scripts\python.exe" (
    for /f "tokens=2" %%v in ('.venv\Scripts\python.exe --version 2^>^&1') do set "VENV_VER=%%v"
    for /f "tokens=2" %%v in ('!PY_CMD! --version 2^>^&1') do set "TARGET_VER=%%v"
    for /f "tokens=1,2 delims=." %%a in ("!VENV_VER!") do set "VENV_MM=%%a.%%b"
    for /f "tokens=1,2 delims=." %%a in ("!TARGET_VER!") do set "TARGET_MM=%%a.%%b"
    if not "!VENV_MM!"=="!TARGET_MM!" (
        echo [*] .venv uzywa Python !VENV_VER!, ale docelowy to !TARGET_VER!.
        echo     Przebudowywanie .venv...
        rmdir /s /q ".venv"
    ) else (
        echo [OK] .venv zgodny z Python !VENV_VER!
    )
)

if not exist ".venv" (
    echo [*] Tworzenie wirtualnego srodowiska .venv...
    !PY_CMD! -m venv .venv
    if !ERRORLEVEL! NEQ 0 (
        echo [BLAD] Nie udalo sie utworzyc .venv!
        pause
        exit /b 1
    )
)

REM Activate venv
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [BLAD] Brak .venv\Scripts\activate.bat!
    pause
    exit /b 1
)
echo [OK] Aktywowano .venv: %VIRTUAL_ENV%

echo ==============================================================================
echo [5/8] Instalacja zaleznosci Python
echo ==============================================================================

REM --- Upgrade fundamentals ---
echo [*] Aktualizacja pip, setuptools, wheel...
python -m pip install --upgrade pip setuptools wheel >nul 2>&1

REM --- Install build tools ---
echo [*] Instalacja narzedzi budowania (maturin, pyinstaller)...
python -m pip install --upgrade maturin pyinstaller >nul 2>&1

REM --- Install ALL project dependencies ---
echo [*] Instalacja zaleznosci z requirements.txt...
python -m pip install -r requirements.txt
if !ERRORLEVEL! NEQ 0 (
    echo [OSTRZEZENIE] Czesc pakietow mogla sie nie zainstalowac.
    echo               Proba instalacji zaleznosci krytycznych...
    python -m pip install -r requirements-core.txt
    if !ERRORLEVEL! NEQ 0 (
        echo [BLAD KRYTYCZNY] Nie udalo sie zainstalowac krytycznych zaleznosci!
        pause
        exit /b 1
    )
)

REM --- Install optional build-time extras ---
echo [*] Instalacja opcjonalnych pakietow (msgpack, psutil)...
python -m pip install msgpack psutil 2>nul

REM --- Verify critical library imports ---
echo [*] Weryfikacja krytycznych bibliotek...
python -c "import PyQt5; import requests; import PIL; import embit; import numpy; import qrcode; import cryptography; print('[OK] Wszystkie krytyczne biblioteki zweryfikowane.')"
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD KRYTYCZNY] Weryfikacja bibliotek nie powiodla sie!
    echo                  Uruchom: python check_deps.py
    pause
    exit /b 1
)

REM --- Generate ICO icon ---
echo [*] Generowanie celtic_knot.ico (multi-resolution)...
python -c "from PIL import Image; img=Image.open('celtic_knot.png'); img.save('celtic_knot.ico', format='ICO', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)]); print('[OK] celtic_knot.ico wygenerowany.')" 2>nul
if not exist "celtic_knot.ico" (
    echo [INFO] Uzycie istniejacego celtic_knot.ico ^(lub brak Pillow^).
)

echo ==============================================================================
echo [6/8] Kompilacja rdzenia Rust (veritas_core via PyO3)
echo ==============================================================================
where cargo >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo [INFO] Brak kompilatora Rust ^(cargo^) w PATH.
    echo        Sprawdzam dzialanie pre-kompilowanego veritas_core.pyd...
    if exist "veritas_core.pyd" (
        python -c "import veritas_core; print('[OK] veritas_core.pyd dziala poprawnie.')" >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            echo [OK] Znaleziono veritas_core.pyd [dziala poprawnie].
        ) else (
            echo [OSTRZEZENIE] veritas_core.pyd istnieje, ale nie pasuje do obecnego Pythona ^(ABI/arch mismatch^)!
            echo               Zainstaluj Rust z https://rustup.rs aby skompilowac natywny modul.
        )
    ) else (
        echo [INFO] Brak veritas_core.pyd. Aplikacja uzyje 100%% Python fallbacku.
        echo        Aby zainstalowac Rust: https://rustup.rs
    )
    goto :SKIP_RUST
)

echo [*] Wykryto Rust toolchain. Rozpoczynam kompilacje veritas_core...

REM --- Method 1: maturin develop (preferred) ---
echo [*] Metoda 1: maturin develop --release...
maturin develop --release --manifest-path crates\veritas_core\Cargo.toml
if !ERRORLEVEL! EQU 0 (
    echo [OK] veritas_core skompilowany przez maturin!
    goto :RUST_DONE
) else (
    echo [INFO] Maturin nie powiodl sie, probuje bezposredniej metody cargo...
)

REM --- Method 2: Direct cargo build ---
echo [*] Metoda 2: cargo build --release...
pushd crates\veritas_core
cargo build --release
popd

REM --- Copy resulting DLL as .pyd ---
if exist "crates\veritas_core\target\release\veritas_core.dll" (
    copy /y "crates\veritas_core\target\release\veritas_core.dll" "veritas_core.pyd" >nul
    echo [OK] Skopiowano veritas_core.dll -^> veritas_core.pyd
) else if exist "crates\veritas_core\target\release\libveritas_core.dll" (
    copy /y "crates\veritas_core\target\release\libveritas_core.dll" "veritas_core.pyd" >nul
    echo [OK] Skopiowano libveritas_core.dll -^> veritas_core.pyd
) else (
    echo [OSTRZEZENIE] Nie znaleziono DLL Rust. Uzycie 100%% Python fallbacku.
)

:RUST_DONE
:SKIP_RUST

echo ==============================================================================
echo [7/8] Budowanie pliku wykonywalnego .EXE (PyInstaller)
echo ==============================================================================
echo [*] Uruchamianie PyInstaller z timechain.spec...
pyinstaller --clean -y timechain.spec
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD KRYTYCZNY] PyInstaller zakonczyl sie bledem!
    echo                  Sprawdz logi w katalogu build\
    pause
    exit /b 1
)

REM --- Verify output binary ---
if exist "dist\VeritasTimechain\VeritasTimechain.exe" (
    for %%F in ("dist\VeritasTimechain\VeritasTimechain.exe") do (
        echo [OK] VeritasTimechain.exe istnieje [%%~zF bajtow]
    )
) else (
    echo [BLAD KRYTYCZNY] Brak oczekiwanego pliku dist\VeritasTimechain\VeritasTimechain.exe
    pause
    exit /b 1
)

echo [*] Kontrola ABI _internal ^(mieszanka cp3xx albo obcy interpreter^)...
python skrypty\check_frozen_abi.py "dist\VeritasTimechain\_internal"
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD] Kontrola ABI _internal nie powiodla sie.
    pause
    exit /b 1
)

echo [*] --selftest zamrozonej binarki...
"dist\VeritasTimechain\VeritasTimechain.exe" --selftest
if !ERRORLEVEL! NEQ 0 (
    echo [BLAD] --selftest nie powiodl sie. Zobacz %%LOCALAPPDATA%%\VeritasTimechain\startup_error.log
    pause
    exit /b 1
)
echo [OK] --selftest zakonczony kodem 0.

REM --- Verify critical DLLs in bundle ---
echo [*] Weryfikacja krytycznych komponentow w bundle...
set "BUNDLE_OK=1"
for %%D in (Qt5Core.dll Qt5Gui.dll Qt5Widgets.dll Qt5OpenGL.dll) do (
    dir /s /b "dist\VeritasTimechain\%%D" >nul 2>&1
    if !ERRORLEVEL! NEQ 0 (
        echo [OSTRZEZENIE] Brak %%D w bundle!
        set "BUNDLE_OK=0"
    )
)

REM --- Check qwindows.dll platform plugin ---
dir /s /b "dist\VeritasTimechain\*qwindows*" >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo [OSTRZEZENIE] Brak platformy qwindows.dll! Aplikacja moze nie uruchomic sie.
    set "BUNDLE_OK=0"
)

if "!BUNDLE_OK!"=="1" (
    echo [OK] Wszystkie krytyczne komponenty Qt/OpenGL obecne w bundle.
)

echo ==============================================================================
echo [8/8] Kompilacja instalatora Windows (Inno Setup)
echo ==============================================================================
set "ISCC_PATH="
where iscc.exe >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "ISCC_PATH=iscc.exe"
) else (
    for %%P in (
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
        "C:\Program Files\Inno Setup 6\ISCC.exe"
        "C:\Program Files\Inno Setup 7\ISCC.exe"
        "C:\Program Files (x86)\Inno Setup 7\ISCC.exe"
    ) do (
        if exist %%P (
            set "ISCC_PATH=%%~P"
            goto :ISCC_FOUND
        )
    )
)
:ISCC_FOUND

if defined ISCC_PATH (
    echo [*] Wykryto Inno Setup: "!ISCC_PATH!"
    set "ISS_FILE="
    if exist "installer.iss" set "ISS_FILE=installer.iss"
    if not defined ISS_FILE if exist "06_installer.iss" set "ISS_FILE=06_installer.iss"
    if not defined ISS_FILE if exist "skrypty\06_installer.iss" set "ISS_FILE=skrypty\06_installer.iss"
    if defined ISS_FILE (
        echo [*] Kompilacja !ISS_FILE!...
        "!ISCC_PATH!" "!ISS_FILE!"
        if !ERRORLEVEL! EQU 0 (
            echo [OK] Instalator utworzony w dist_installer\
            dir "dist_installer\VeritasTimechain_Setup_v*.exe" 2>nul
        ) else (
            echo [OSTRZEZENIE] Kompilacja Inno Setup zwrocila blad.
        )
    ) else (
        echo [BLAD] Brak installer.iss / 06_installer.iss!
    )
) else (
    echo [INFO] Nie wykryto Inno Setup ^(ISCC.exe^).
    echo        Zainstaluj Inno Setup 6.3+ z https://jrsoftware.org/isdl.php
    echo        Nastepnie uruchom: iscc installer.iss
)

echo.
echo ==============================================================================
echo SUKCES! Veritas Timechain Suite v%BUILD_VER% (Windows 11 x64) zbudowany!
echo ==============================================================================
echo.
echo  Plik wykonywalny: dist\VeritasTimechain\VeritasTimechain.exe
if defined ISCC_PATH (
    echo  Instalator:       dist_installer\VeritasTimechain_Setup_v%BUILD_VER%.exe
)
echo.
echo  Aby uruchomic aplikacje: dist\VeritasTimechain\VeritasTimechain.exe
echo ==============================================================================

popd
pause
