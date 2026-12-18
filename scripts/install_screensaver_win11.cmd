@echo off
cd /d "%~dp0.."
chcp 65001 >nul
title Veritas Timechain Screensaver 256 — Instalator Windows 11
color 0B

echo ===============================================================================
echo            VERITAS TIMECHAIN GPU SHADER SCREENSAVER 256
echo                       Instalator Windows 11
echo ===============================================================================
echo.
echo Moduł wygaszacza ekranu GPU z Master Bankiem 256 presetów matematycznych,
echo zsynchronizowanych z muzyką trance 145 BPM i telemetrią sieci Bitcoin.
echo.
echo [1] Uruchom wygaszacz na pełnym ekranie (Test / F11)
echo [2] Otwórz okno ustawień konfiguracyjnych (/c)
echo [3] Skompiluj do natywnego pliku Windows .scr (wymaga PyInstaller)
echo [4] Zarejestruj wygaszacz w rejestrze Windows 11 (Autostart po bezczynności)
echo [5] Wyjście
echo.
set /p choice="Wybierz opcję [1-5]: "

if "%choice%"=="1" (
    echo Uruchamianie wygaszacza na pełnym ekranie...
    python src\veritas_desktop\workbench\screensaver.py /s
    goto end
)

if "%choice%"=="2" (
    echo Otwieranie panelu konfiguracyjnego Windows 11...
    python src\veritas_desktop\workbench\screensaver.py /c
    goto end
)

if "%choice%"=="3" (
    echo.
    echo Kompilacja do pliku VeritasScreensaver.scr za pomocą PyInstaller...
    pip install pyinstaller
    pyinstaller --noconfirm --onedir --windowed --paths src --name "VeritasScreensaver" src\veritas_desktop\workbench\screensaver.py
    if exist "dist\VeritasScreensaver\VeritasScreensaver.exe" (
        copy "dist\VeritasScreensaver\VeritasScreensaver.exe" "dist\VeritasScreensaver\VeritasScreensaver.scr"
        echo.
        echo [SUKCES] Utworzono dist\VeritasScreensaver\VeritasScreensaver.scr!
        echo Możesz kliknąć prawym przyciskiem myszy na plik .scr i wybrać "Zainstaluj".
    ) else (
        echo [UWAGA] Sprawdź folder dist/VeritasScreensaver.
    )
    pause
    goto end
)

if "%choice%"=="4" (
    echo.
    echo Rejestracja wygaszacza w systemie Windows 11...
    reg add "HKCU\Control Panel\Desktop" /v ScreenSaveActive /t REG_SZ /d 1 /f
    reg add "HKCU\Control Panel\Desktop" /v ScreenSaveTimeOut /t REG_SZ /d 300 /f
    echo Włączono wygaszacz w rejestrze Windows 11 z limitem 5 minut (300 sek).
    pause
    goto end
)

:end
echo.
echo Dziękujemy za korzystanie z Veritas Timechain Suite.
timeout /t 2 >nul
