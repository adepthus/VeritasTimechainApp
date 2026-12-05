@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Instalacja Zaleznosci Python (Windows 11 x64)
REM
REM Instaluje WSZYSTKIE biblioteki wymagane przez aplikacje:
REM   - Krytyczne:  PyQt5, Pillow, requests, embit, numpy, cryptography, PyOpenGL,
REM                 PySocks, qrcode, websocket-client
REM   - Opcjonalne: mss, opencv-python, pynput, pyperclip, simpleaudio, soundcard,
REM                 screeninfo, pikepdf, reportlab, opentimestamps, keyring,
REM                 z3-solver, hwi, msgpack, psutil
REM   - Build:      pyinstaller, maturin, wheel, setuptools
REM
REM Usage: uruchom z katalogu projektu lub z katalogu skrypty/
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
echo Veritas Timechain — Instalacja Wszystkich Zaleznosci Python
echo ==============================================================================

REM 1. Detect Python
set "PY_CMD="
for %%V in (-3.12 -3.11 -3.10 -3) do (
    py %%V --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        set "PY_CMD=py %%V"
        goto :PY_OK
    )
)
python --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "PY_CMD=python"
    goto :PY_OK
)
echo [BLAD] Brak Pythona w systemie! Zainstaluj Python 3.10+ z https://www.python.org/
pause
exit /b 1

:PY_OK
echo [OK] Interpreter: !PY_CMD!

REM 2. Create/verify .venv
if not exist ".venv" (
    echo [*] Tworzenie wirtualnego srodowiska .venv...
    !PY_CMD! -m venv .venv
)
call .venv\Scripts\activate.bat

REM 3. Upgrade pip
echo [*] Aktualizacja pip, setuptools, wheel...
python -m pip install --upgrade pip setuptools wheel

REM 4. Install ALL requirements
echo.
echo [*] Instalacja zaleznosci z requirements.txt...
echo     (Obejmuje 24 pakiety: PyQt5, Pillow, requests, embit, numpy, qrcode,
echo      cryptography, PyOpenGL, PySocks, mss, opencv-python, pynput, pyperclip,
echo      simpleaudio, soundcard, screeninfo, pikepdf, reportlab, opentimestamps,
echo      keyring, z3-solver, hwi, websocket-client, tkinterdnd2)
echo.
python -m pip install -r requirements.txt

REM 5. Install extras not in requirements.txt
echo.
echo [*] Instalacja dodatkowych pakietow (msgpack, psutil)...
python -m pip install msgpack psutil 2>nul

REM 6. Install build tools
echo.
echo [*] Instalacja narzedzi budowania (pyinstaller, maturin)...
python -m pip install pyinstaller maturin

REM 7. Verification
echo.
echo ==============================================================================
echo Weryfikacja zainstalowanych bibliotek
echo ==============================================================================

echo.
echo --- KRYTYCZNE (wymagane do uruchomienia) ---
for %%P in (PyQt5 PIL requests embit numpy qrcode cryptography OpenGL socks websocket) do (
    python -c "import %%P" >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        echo   [OK] %%P
    ) else (
        echo   [BRAK] %%P
    )
)

echo.
echo --- OPCJONALNE (funkcjonalnosc rozszerzona) ---
for %%P in (mss cv2 pynput pyperclip simpleaudio soundcard screeninfo pikepdf reportlab opentimestamps keyring hwilib z3 msgpack psutil) do (
    python -c "import %%P" >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        echo   [OK] %%P
    ) else (
        echo   [---] %%P ^(opcjonalne^)
    )
)

echo.
echo --- NARZEDZIA BUDOWANIA ---
for %%P in (PyInstaller maturin) do (
    python -c "import %%P" >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        echo   [OK] %%P
    ) else (
        echo   [---] %%P
    )
)

echo.
echo ==============================================================================
echo Instalacja zakonczona!
echo ==============================================================================
echo.
echo Nastepne kroki:
echo   - Uruchom diagnostyke: python check_deps.py
echo   - Zbuduj aplikacje:    skrypty\01_build_windows11.bat
echo.

popd
pause
