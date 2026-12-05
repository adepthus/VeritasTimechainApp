@echo off
REM ==============================================================================
REM Veritas Timechain Suite — Weryfikacja Budowy (Windows 11 x64)
REM
REM Przeprowadza kompletna weryfikacje posiadanych plikow, bibliotek,
REM Rust binary, PyInstaller spec, Inno Setup, i poprawnosci cross-referencji.
REM
REM Wynik: Raport diagnostyczny w konsoli
REM ==============================================================================
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%"
) else if exist "%SCRIPT_DIR%..\timechain.spec" (
    set "PROJ_DIR=%SCRIPT_DIR%.."
) else (
    set "PROJ_DIR=%SCRIPT_DIR%"
)
pushd "%PROJ_DIR%"

echo ==============================================================================
echo Veritas Timechain — Weryfikacja Gotowosci Buildu (Windows 11 x64)
echo ==============================================================================
echo.
echo Katalog projektu: %CD%
echo.

set "ERRORS=0"
set "WARNINGS=0"

REM ============================================
REM 1. PLIKI KRYTYCZNE
REM ============================================
echo --- [1/7] Pliki krytyczne ---
for %%F in (
    run.py
    timechain_app_qt.py
    timechain.spec
    "skrypty\06_installer.iss"
    requirements.txt
    requirements-core.txt
    pyproject.toml
    LICENSE
    NOTICE
    celtic_knot.ico
    celtic_knot.png
    check_deps.py
    "packaging\pyi_rth_veritas.py"
    "crates\veritas_core\Cargo.toml"
    "crates\veritas_core\src\lib.rs"
    dual_chain_wallet.py
    dual_chain_wallet_dialog.py
    glass_terminal.py
) do (
    if exist %%F (
        echo   [OK] %%~F
    ) else (
        echo   [BLAD] %%~F BRAKUJE!
        set /a ERRORS+=1
    )
)

REM ============================================
REM 2. MODULY PYTHON (spec-referenced)
REM ============================================
echo.
echo --- [2/7] Moduly Python (referenced w timechain.spec) ---
set "MOD_OK=0"
set "MOD_MISS=0"
for %%M in (
    airgap_qr audio_reactive audit_trail bip39_engine
    block_fx_engine capture_engine derivation_paths
    dual_chain_wallet dual_chain_wallet_dialog
    electrum_client entropy_engine glass_terminal gossip_protocol gpu_engine
    hwi_engine i18n_engine identity_engine mesh_runtime mesh_transport
    multisig_engine nip05_engine node_engine nostr_gossip
    peer_discovery qt_compat qt_customizer qt_dialogs
    shader_cache shader_presets shader_visualizer screensaver
    sign_and_broadcast signature_utils sound_engine streaming_seal_engine
    timechain_app_qt timechain_config timestamp_engine
    tor_engine ui_theme veritas_engine veritas_stream_engine
    wire_format
    pyblock_quote wallet_utxo bip47_taproot_payment dependency_probe
    gel_prism watermark_ticker shader_step_budget
    veritas_ai_bundle veritas_ai_receipt veritas_ai_verify
    veritas_check veritas_iteration_loop veritas_manifest duress_lock
) do (
    if exist "%%M.py" (
        set /a MOD_OK+=1
    ) else (
        echo   [BLAD] %%M.py BRAKUJE!
        set /a MOD_MISS+=1
        set /a ERRORS+=1
    )
)
echo   Znalezione: !MOD_OK! / Brakujace: !MOD_MISS!

REM Integralnosc zrodel: sam "if exist" nie wykrywa uciętego pliku (np. qt_dialogs.py).
echo.
echo --- [2b] Integralnosc zrodel (kompilacja + klasy dialogow) ---
set "QT_QPA_PLATFORM=offscreen"
python -c "import sys,qt_dialogs as q; req=['PyQtSettingsDialog','PyQtVeritasSealDialog','VeritasNotaryDeskDialog','VeritasIdentityWizardDialog','PyQtMeshMonitorDialog','PyQtStreamBroadcasterDialog','PyQtStreamPlayerDialog']; miss=[n for n in req if not hasattr(q,n)]; print('  [BLAD] Brak klas: '+', '.join(miss)) if miss else print('  [OK] qt_dialogs: komplet klas dialogow'); sys.exit(1 if miss else 0)"
if !ERRORLEVEL! NEQ 0 (
    echo   [BLAD] qt_dialogs.py niekompletny lub nie importuje sie!
    set /a ERRORS+=1
)
python -m compileall -q -l . >nul
if !ERRORLEVEL! NEQ 0 (
    echo   [BLAD] Bledy skladni w plikach *.py katalogu glownego ^(python -m compileall -l .^)
    set /a ERRORS+=1
) else (
    echo   [OK] Wszystkie *.py w katalogu glownym kompiluja sie
)

REM ============================================
REM 3. PLIKI RUST
REM ============================================
echo.
echo --- [3/7] Pliki zrodlowe Rust ---
for %%R in (
    consensus.rs dsp.rs entropy.rs identity.rs imaging.rs
    keystore.rs lib.rs ots.rs sound.rs wire.rs
) do (
    if exist "crates\veritas_core\src\%%R" (
        echo   [OK] %%R
    ) else (
        echo   [BLAD] %%R BRAKUJE!
        set /a ERRORS+=1
    )
)

REM Veritas core binary
echo.
echo --- [3b] Binaria natywne Rust ---
if exist "veritas_core.pyd" (
    for %%F in (veritas_core.pyd) do echo   [OK] veritas_core.pyd [%%~zF B]
) else (
    echo   [BRAK] veritas_core.pyd ^(wymagana kompilacja lub fallback Python^)
    set /a WARNINGS+=1
)
if exist "veritas_core.so" (
    for %%F in (veritas_core.so) do echo   [OK] veritas_core.so [%%~zF B] ^(Linux^)
)

REM ============================================
REM 4. LOCALES
REM ============================================
echo.
echo --- [4/7] Pliki lokalizacji (locales/) ---
if exist "locales" (
    for %%L in (locales\*.json) do (
        echo   [OK] %%~nxL
    )
) else (
    echo   [BLAD] Katalog locales/ BRAKUJE!
    set /a ERRORS+=1
)

REM ============================================
REM 5. NARZEDZIA BUDOWANIA
REM ============================================
echo.
echo --- [5/7] Narzedzia budowania ---

where python >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f "tokens=*" %%v in ('python --version 2^>^&1') do echo   [OK] %%v
) else (
    py -3 --version >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        for /f "tokens=*" %%v in ('py -3 --version 2^>^&1') do echo   [OK] %%v ^(py launcher^)
    ) else (
        echo   [BLAD] Python nie znaleziony!
        set /a ERRORS+=1
    )
)

where cargo >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f "tokens=*" %%v in ('cargo --version 2^>^&1') do echo   [OK] %%v
) else (
    echo   [INFO] cargo nie znaleziony ^(opcjonalny, fallback Python^)
    set /a WARNINGS+=1
)

where pyinstaller >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo   [OK] PyInstaller dostepny
) else (
    if exist ".venv\Scripts\pyinstaller.exe" (
        echo   [OK] PyInstaller dostepny ^(.venv^)
    ) else (
        echo   [BRAK] PyInstaller ^(zainstaluj: pip install pyinstaller^)
        set /a WARNINGS+=1
    )
)

where iscc >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo   [OK] Inno Setup ^(ISCC^) dostepny
) else (
    set "ISCC_FOUND=0"
    for %%P in (
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
        "C:\Program Files\Inno Setup 6\ISCC.exe"
        "C:\Program Files\Inno Setup 7\ISCC.exe"
        "C:\Program Files (x86)\Inno Setup 7\ISCC.exe"
    ) do (
        if exist %%P (
            set "ISCC_FOUND=1"
            echo   [OK] Inno Setup: %%~P
        )
    )
    if "!ISCC_FOUND!"=="0" (
        echo   [INFO] Inno Setup nie znaleziony ^(opcjonalny, do budowy instalatora^)
        set /a WARNINGS+=1
    )
)

REM ============================================
REM 6. SKRYPTY BUDOWANIA
REM ============================================
echo.
echo --- [6/7] Skrypty budowania (skrypty/) ---
for %%S in (
    "skrypty\01_build_windows11.bat"
    "skrypty\02_build_windows11.ps1"
    "skrypty\03_install_rust_toolchain.bat"
    "skrypty\04_install_python_deps.bat"
    "skrypty\05_compile_rust_core.bat"
    "skrypty\06_installer.iss"
) do (
    if exist %%S (
        echo   [OK] %%~nxS
    ) else (
        echo   [BRAK] %%~nxS
    )
)

REM ============================================
REM 6b. ZBUDOWANA BINARKA (jesli istnieje)
REM ============================================
echo.
echo --- [6b] Zbudowana binarka dist\VeritasTimechain ---
if exist "dist\VeritasTimechain\VeritasTimechain.exe" (
    python skrypty\check_frozen_abi.py "dist\VeritasTimechain\_internal"
    if !ERRORLEVEL! NEQ 0 (
        echo   [BLAD] check_frozen_abi.py wykryl niezgodnosc ABI w bundlu.
        set /a ERRORS+=1
    ) else (
        echo   [OK] check_frozen_abi.py
    )
    "dist\VeritasTimechain\VeritasTimechain.exe" --selftest
    if !ERRORLEVEL! NEQ 0 (
        echo   [BLAD] --selftest zwrocil kod !ERRORLEVEL!. Zobacz %%LOCALAPPDATA%%\VeritasTimechain\startup_error.log
        set /a ERRORS+=1
    ) else (
        echo   [OK] VeritasTimechain.exe --selftest
    )
) else (
    echo   [INFO] Brak dist\VeritasTimechain\VeritasTimechain.exe ^(pomijam ABI/selftest^)
)

REM ============================================
REM 7. PODSUMOWANIE
REM ============================================
echo.
echo ==============================================================================
echo PODSUMOWANIE WERYFIKACJI
echo ==============================================================================
echo.
echo   Bledy krytyczne: !ERRORS!
echo   Ostrzezenia:     !WARNINGS!
echo.

if !ERRORS! EQU 0 (
    echo   [SUKCES] Projekt jest gotowy do kompilacji!
    echo.
    echo   Kolejnosc budowania:
    echo     1. skrypty\04_install_python_deps.bat  ^(instalacja bibliotek^)
    echo     2. skrypty\05_compile_rust_core.bat     ^(kompilacja Rust, opcjonalne^)
    echo     3. skrypty\01_build_windows11.bat       ^(pelna kompilacja EXE + instalator^)
    echo.
    echo   Lub w jednym kroku:
    echo     skrypty\01_build_windows11.bat          ^(zrobi wszystko automatycznie^)
) else (
    echo   [BLAD] Znaleziono !ERRORS! bledow krytycznych!
    echo          Napraw brakujace pliki przed proba kompilacji.
)

echo.

popd
pause
