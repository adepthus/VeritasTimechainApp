@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Budowanie Wygaszacza Ekranu (.SCR) (Windows 11)
REM
REM Buduje src\veritas_desktop\workbench\screensaver.py jako VeritasScreensaver.scr (renaming .exe -> .scr)
REM Wygaszacz moze byc zainstalowany systemowo.
REM
REM Wymagania: .venv z zainstalowanymi zaleznosci, PyInstaller
REM ==============================================================================
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "PROJ_DIR=%SCRIPT_DIR%.."
pushd "%PROJ_DIR%"

echo ==============================================================================
echo Veritas Timechain — Budowanie Wygaszacza Ekranu (.SCR)
echo ==============================================================================

REM Activate venv
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [BLAD] Brak .venv! Uruchom najpierw 04_install_python_deps.bat
    pause
    exit /b 1
)

REM Check screensaver.py
if not exist "src\veritas_desktop\workbench\screensaver.py" (
    echo [BLAD] Brak src\veritas_desktop\workbench\screensaver.py!
    pause
    exit /b 1
)

REM Build screensaver
echo [*] Budowanie wygaszacza ekranu...
pyinstaller --noconfirm --onefile --windowed ^
    --paths src ^
    --name VeritasScreensaver ^
    --icon celtic_knot.ico ^
    --add-data "celtic_knot.png;." ^
    --add-data "locales;locales" ^
    --add-data "src\veritas_desktop\workbench\shader_presets.py;veritas_desktop\workbench" ^
    --hidden-import PyQt5.QtCore ^
    --hidden-import PyQt5.QtGui ^
    --hidden-import PyQt5.QtWidgets ^
    --hidden-import PyQt5.QtOpenGL ^
    --hidden-import OpenGL ^
    --hidden-import OpenGL.GL ^
    --hidden-import OpenGL.GL.shaders ^
    --hidden-import veritas_desktop ^
    --hidden-import veritas_desktop.workbench.shader_presets ^
    --hidden-import veritas_desktop.workbench.shader_visualizer ^
    --hidden-import veritas_desktop.workbench.shader_cache ^
    --hidden-import veritas_desktop.workbench.sound_engine ^
    --hidden-import veritas_desktop.workbench.audio_reactive ^
    --hidden-import veritas_desktop.ui.timechain_config ^
    --hidden-import veritas_desktop.signing.identity_engine ^
    --hidden-import veritas_desktop.ui.qt_compat ^
    --hidden-import veritas_desktop.workbench.gpu_engine ^
    --hidden-import veritas_desktop.ui.glass_terminal ^
    --hidden-import numpy ^
    --exclude-module tkinter ^
    --exclude-module matplotlib ^
    --exclude-module scipy ^
    --exclude-module pandas ^
    src\veritas_desktop\workbench\screensaver.py

if !ERRORLEVEL! NEQ 0 (
    echo [BLAD] Budowanie wygaszacza nie powiodlo sie!
    pause
    exit /b 1
)

REM Rename .exe to .scr
if exist "dist\VeritasScreensaver.exe" (
    copy /y "dist\VeritasScreensaver.exe" "dist\VeritasScreensaver.scr" >nul
    echo [OK] dist\VeritasScreensaver.scr utworzony.
    echo.
    echo Aby zainstalowac wygaszacz:
    echo   1. Kliknij prawym przyciskiem na dist\VeritasScreensaver.scr
    echo   2. Wybierz "Zainstaluj"
    echo   Lub: skopiuj do C:\Windows\System32\
) else (
    echo [BLAD] Brak dist\VeritasScreensaver.exe!
)

echo.
popd
pause
