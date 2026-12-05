@echo off
REM ==============================================================================
REM Veritas Timechain Widget — Quick Run Script (Windows 11 x64)
REM ==============================================================================
setlocal enabledelayedexpansion

echo [*] Uruchamianie Veritas Timechain Widget na Windows 11...

REM 1. Sprawdzenie .venv
if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
    python run.py
    if !ERRORLEVEL! NEQ 0 (
        echo.
        echo [BLAD] Aplikacja zakonczyla dzialanie z kodem bledu !ERRORLEVEL!.
        pause
    )
    goto :END
)

REM 2. Fallback do systemowego Pythona (bez wyciszania bledow)
set "RAN=0"
for %%P in ("py -3.12" "py -3.11" "py -3" "python") do (
    %%~P --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        set "RAN=1"
        echo [*] Uruchamianie przez: %%~P
        %%~P run.py
        if !ERRORLEVEL! NEQ 0 (
            echo.
            echo [BLAD] Aplikacja zakonczyla dzialanie z bledem !ERRORLEVEL!.
            echo        Sprawdz komunikat bledu powyzej.
            pause
        )
        goto :END
    )
)

if !RAN! EQU 0 (
    echo [BLAD] Nie znaleziono Pythona w systemie!
    echo        Zainstaluj Python 3.12 x64 ze strony https://www.python.org/
    echo        Lub uruchom skrypt: skrypty\01_build_windows11.bat
    pause
)

:END
