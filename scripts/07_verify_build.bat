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
    "src\veritas_desktop\ui\timechain_app_qt.py"
    timechain.spec
    "scripts\06_installer.iss"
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
    "src\veritas_desktop\signing\dual_chain_wallet.py"
    "src\veritas_desktop\ui\dual_chain_wallet_dialog.py"
    "src\veritas_desktop\ui\glass_terminal.py"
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
echo --- [2/7] Moduly Python (src\veritas_desktop\*) ---
set "MOD_OK=0"
set "MOD_MISS=0"
for %%M in (
    "src\veritas_desktop\notary\_veritas_lite_bridge.py"
    "src\veritas_desktop\notary\audit_trail.py"
    "src\veritas_desktop\notary\streaming_seal_engine.py"
    "src\veritas_desktop\notary\timestamp_engine.py"
    "src\veritas_desktop\notary\veritas_engine.py"
    "src\veritas_desktop\notary\veritas_manifest.py"
    "src\veritas_desktop\notary\veritas_stream_engine.py"
    "src\veritas_desktop\notary\wire_format.py"
    "src\veritas_desktop\signing\airgap_qr.py"
    "src\veritas_desktop\signing\bip39_engine.py"
    "src\veritas_desktop\signing\bip47_taproot_payment.py"
    "src\veritas_desktop\signing\derivation_paths.py"
    "src\veritas_desktop\signing\dual_chain_wallet.py"
    "src\veritas_desktop\signing\duress_lock.py"
    "src\veritas_desktop\signing\entropy_engine.py"
    "src\veritas_desktop\signing\hwi_engine.py"
    "src\veritas_desktop\signing\identity_engine.py"
    "src\veritas_desktop\signing\multisig_engine.py"
    "src\veritas_desktop\signing\sign_and_broadcast.py"
    "src\veritas_desktop\signing\signature_utils.py"
    "src\veritas_desktop\signing\verify_taproot.py"
    "src\veritas_desktop\signing\wallet_utxo.py"
    "src\veritas_desktop\ai\veritas_ai_bundle.py"
    "src\veritas_desktop\ai\veritas_ai_receipt.py"
    "src\veritas_desktop\ai\veritas_ai_verify.py"
    "src\veritas_desktop\ai\veritas_check.py"
    "src\veritas_desktop\ai\veritas_iteration_loop.py"
    "src\veritas_desktop\network\electrum_client.py"
    "src\veritas_desktop\network\gossip_protocol.py"
    "src\veritas_desktop\network\mesh_runtime.py"
    "src\veritas_desktop\network\mesh_transport.py"
    "src\veritas_desktop\network\nip05_engine.py"
    "src\veritas_desktop\network\node_engine.py"
    "src\veritas_desktop\network\nostr_gossip.py"
    "src\veritas_desktop\network\peer_discovery.py"
    "src\veritas_desktop\network\pyblock_quote.py"
    "src\veritas_desktop\network\tor_engine.py"
    "src\veritas_desktop\ui\capture_engine.py"
    "src\veritas_desktop\ui\dependency_probe.py"
    "src\veritas_desktop\ui\dual_chain_wallet_dialog.py"
    "src\veritas_desktop\ui\glass_terminal.py"
    "src\veritas_desktop\ui\i18n_engine.py"
    "src\veritas_desktop\ui\qt_compat.py"
    "src\veritas_desktop\ui\qt_customizer.py"
    "src\veritas_desktop\ui\qt_dialogs.py"
    "src\veritas_desktop\ui\timechain_app_qt.py"
    "src\veritas_desktop\ui\timechain_config.py"
    "src\veritas_desktop\ui\ui_theme.py"
    "src\veritas_desktop\ui\watermark_ticker.py"
    "src\veritas_desktop\workbench\audio_reactive.py"
    "src\veritas_desktop\workbench\block_fx_engine.py"
    "src\veritas_desktop\workbench\gel_cyber_presets.py"
    "src\veritas_desktop\workbench\gel_prism.py"
    "src\veritas_desktop\workbench\gpu_engine.py"
    "src\veritas_desktop\workbench\screensaver.py"
    "src\veritas_desktop\workbench\shader_cache.py"
    "src\veritas_desktop\workbench\shader_presets.py"
    "src\veritas_desktop\workbench\shader_step_budget.py"
    "src\veritas_desktop\workbench\shader_visualizer.py"
    "src\veritas_desktop\workbench\sound_engine.py"
) do (
    if exist %%M (
        set /a MOD_OK+=1
    ) else (
        echo   [BLAD] %%~M BRAKUJE!
        set /a MOD_MISS+=1
        set /a ERRORS+=1
    )
)
echo   Znalezione: !MOD_OK! / Brakujace: !MOD_MISS!

REM Integralnosc zrodel: sam "if exist" nie wykrywa uciętego pliku (np. qt_dialogs.py).
echo.
echo --- [2b] Integralnosc zrodel (kompilacja + klasy dialogow) ---
set "QT_QPA_PLATFORM=offscreen"
set "PYTHONPATH=src;."
python -c "import sys, veritas_desktop; import veritas_desktop.ui.qt_dialogs as q; req=['PyQtSettingsDialog','PyQtVeritasSealDialog','VeritasNotaryDeskDialog','VeritasIdentityWizardDialog','PyQtMeshMonitorDialog','PyQtStreamBroadcasterDialog','PyQtStreamPlayerDialog']; miss=[n for n in req if not hasattr(q,n)]; print('  [BLAD] Brak klas: '+', '.join(miss)) if miss else print('  [OK] qt_dialogs: komplet klas dialogow'); sys.exit(1 if miss else 0)"
if !ERRORLEVEL! NEQ 0 (
    echo   [BLAD] qt_dialogs.py niekompletny lub nie importuje sie!
    set /a ERRORS+=1
)
python -m compileall -q -l . >nul && python -m compileall -q src >nul
if !ERRORLEVEL! NEQ 0 (
    echo   [BLAD] Bledy skladni w plikach *.py ^(compileall^)
    set /a ERRORS+=1
) else (
    echo   [OK] Wszystkie *.py kompiluja sie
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
echo --- [6/7] Skrypty budowania (scripts/) ---
for %%S in (
    "scripts\01_build_windows11.bat"
    "scripts\02_build_windows11.ps1"
    "scripts\03_install_rust_toolchain.bat"
    "scripts\04_install_python_deps.bat"
    "scripts\05_compile_rust_core.bat"
    "scripts\06_installer.iss"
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
    python scripts\check_frozen_abi.py "dist\VeritasTimechain\_internal"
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
    echo     1. scripts\04_install_python_deps.bat  ^(instalacja bibliotek^)
    echo     2. scripts\05_compile_rust_core.bat     ^(kompilacja Rust, opcjonalne^)
    echo     3. scripts\01_build_windows11.bat       ^(pelna kompilacja EXE + instalator^)
    echo.
    echo   Lub w jednym kroku:
    echo     scripts\01_build_windows11.bat          ^(zrobi wszystko automatycznie^)
) else (
    echo   [BLAD] Znaleziono !ERRORS! bledow krytycznych!
    echo          Napraw brakujace pliki przed proba kompilacji.
)

echo.

popd
pause
