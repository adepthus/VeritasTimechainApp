# ==============================================================================
# Veritas Timechain Suite (v21.7.0) - PowerShell Build Script
# Target: Windows 11 x64 (compatible with Windows 10 x64)
#
# Usage:
#   PowerShell -ExecutionPolicy Bypass -File 02_build_windows11.ps1
#
# This script mirrors 01_build_windows11.bat but with richer error handling
# and colored output native to PowerShell 5.1+ / PowerShell 7+.
# ==============================================================================
$ErrorActionPreference = "Stop"
$BuildVer = "21.7.0"

# Navigate to project root (script may live in repo root OR scripts/)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (Test-Path (Join-Path $ScriptDir "timechain.spec")) {
    $ProjDir = $ScriptDir
} elseif (Test-Path (Join-Path $ScriptDir "..\timechain.spec")) {
    $ProjDir = (Resolve-Path (Join-Path $ScriptDir "..")).Path
} else {
    $ProjDir = $ScriptDir
}
Set-Location $ProjDir
Write-Host "[*] Katalog projektu: $(Get-Location)" -ForegroundColor White

# ============================================================================
# [1/8] Detekcja i weryfikacja srodowiska
# ============================================================================
Write-Host "`n==============================================================================`n[1/8] Detekcja srodowiska kompilacji (Windows 11 x64)`n==============================================================================" -ForegroundColor Cyan

# Check VC++ Build Tools
$hasVCTools = $false
if (Get-Command "cl.exe" -ErrorAction SilentlyContinue) {
    $hasVCTools = $true
    Write-Host "[OK] Visual C++ Compiler (cl.exe) wykryty w PATH." -ForegroundColor Green
} else {
    $vsPaths = @(
        "$env:ProgramFiles\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC",
        "$env:ProgramFiles\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC",
        "${env:ProgramFiles(x86)}\Microsoft Visual Studio\2019\BuildTools\VC\Tools\MSVC"
    )
    foreach ($p in $vsPaths) {
        if (Test-Path $p) { $hasVCTools = $true; break }
    }
    if ($hasVCTools) {
        Write-Host "[OK] Visual Studio Build Tools wykryty." -ForegroundColor Green
    } else {
        Write-Host "[OSTRZEZENIE] Brak Visual C++ Build Tools. Wymagane do kompilacji niektorych pakietow pip." -ForegroundColor Yellow
    }
}

# Check VC++ Redistributable
try {
    $vcRedist = Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" -ErrorAction Stop
    Write-Host "[OK] Visual C++ Redistributable 2015-2022 (x64) zainstalowany." -ForegroundColor Green
} catch {
    Write-Host "[OSTRZEZENIE] Brak VC++ Redistributable. Pobierz: https://aka.ms/vs/17/release/vc_redist.x64.exe" -ForegroundColor Yellow
}

# ============================================================================
# [2/8] Czyszczenie
# ============================================================================
Write-Host "`n==============================================================================`n[2/8] Czyszczenie artefaktow poprzedniego buildu`n==============================================================================" -ForegroundColor Cyan

foreach ($dir in @("dist\VeritasTimechain", "build")) {
    if (Test-Path $dir) {
        Write-Host "[*] Usuwanie $dir..." -ForegroundColor Yellow
        Remove-Item -Path $dir -Recurse -Force
    }
}
Write-Host "[OK] Wyczyszczono." -ForegroundColor Green

# ============================================================================
# [3/8] Detekcja Pythona
# ============================================================================
Write-Host "`n==============================================================================`n[3/8] Detekcja interpretera Python`n==============================================================================" -ForegroundColor Cyan

$pyCmd = $null
$pyArgs = @()

if (Get-Command "py" -ErrorAction SilentlyContinue) {
    foreach ($ver in @("-3.12", "-3.11", "-3.10", "-3")) {
        try {
            $test = & py $ver --version 2>&1
            if ($LASTEXITCODE -eq 0) {
                $pyCmd = "py"
                $pyArgs = @($ver)
                Write-Host "[OK] Wykryto interpreter: py $ver = $test" -ForegroundColor Green
                break
            }
        } catch {}
    }
}

if (-not $pyCmd -and (Get-Command "python" -ErrorAction SilentlyContinue)) {
    try {
        $test = & python --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            $pyCmd = "python"
            Write-Host "[OK] Wykryto interpreter: python = $test" -ForegroundColor Green
        }
    } catch {}
}

if (-not $pyCmd) {
    Write-Error "[BLAD KRYTYCZNY] Python 3.10+ nie znaleziony! Zainstaluj z https://www.python.org/downloads/"
    exit 1
}

# Verify x64 architecture
if ($pyArgs.Count -gt 0) {
    $arch = & $pyCmd $pyArgs[0] -c "import struct; print(struct.calcsize('P')*8)"
} else {
    $arch = & $pyCmd -c "import struct; print(struct.calcsize('P')*8)"
}
if ($arch.Trim() -ne "64") {
    Write-Error "[BLAD KRYTYCZNY] Wykryto Python $($arch)bit! Wymagana architektura x64."
    exit 1
}
Write-Host "[OK] Python architektura: x64" -ForegroundColor Green

# ============================================================================
# [4/8] Wirtualne srodowisko (.venv)
# ============================================================================
Write-Host "`n==============================================================================`n[4/8] Konfiguracja wirtualnego srodowiska (.venv)`n==============================================================================" -ForegroundColor Cyan

$venvPython = ".\.venv\Scripts\python.exe"
$venvPip = ".\.venv\Scripts\pip.exe"

if (Test-Path $venvPython) {
    $venvVer = (& $venvPython --version 2>&1) -replace '^Python\s+', ''
    if ($pyArgs.Count -gt 0) {
        $targetVer = (& $pyCmd $pyArgs[0] --version 2>&1) -replace '^Python\s+', ''
    } else {
        $targetVer = (& $pyCmd --version 2>&1) -replace '^Python\s+', ''
    }
    $venvMM = ($venvVer -split '\.')[0..1] -join '.'
    $targetMM = ($targetVer -split '\.')[0..1] -join '.'
    if ($venvMM -ne $targetMM) {
        Write-Host "[*] .venv ($venvVer) niezgodny z Python ($targetVer). Przebudowywanie..." -ForegroundColor Yellow
        Remove-Item -Path ".venv" -Recurse -Force
    } else {
        Write-Host "[OK] .venv zgodny z Python $venvVer" -ForegroundColor Green
    }
}

if (-not (Test-Path ".venv")) {
    Write-Host "[*] Tworzenie .venv..." -ForegroundColor Yellow
    if ($pyArgs.Count -gt 0) {
        & $pyCmd $pyArgs[0] -m venv .venv
    } else {
        & $pyCmd -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Error "[BLAD] Nie udalo sie utworzyc .venv!"
        exit 1
    }
}

Write-Host "[OK] .venv gotowy." -ForegroundColor Green

# ============================================================================
# [5/8] Instalacja zaleznosci
# ============================================================================
Write-Host "`n==============================================================================`n[5/8] Instalacja zaleznosci Python`n==============================================================================" -ForegroundColor Cyan

# Upgrade fundamentals
Write-Host "[*] Aktualizacja pip, setuptools, wheel..." -ForegroundColor Yellow
& $venvPython -m pip install --upgrade pip setuptools wheel 2>&1 | Out-Null

# Install build tools
Write-Host "[*] Instalacja maturin, pyinstaller..." -ForegroundColor Yellow
& $venvPython -m pip install --upgrade maturin pyinstaller 2>&1 | Out-Null

# Auto-install local Layer 1 core (veritas-lite) in editable mode BEFORE requirements*.txt
# so pip satisfies veritas-lite>=1.2.2 from sibling repo during pre-PyPI soak windows.
$veritasLiteDir = Join-Path $ProjDir "..\veritas-lite-clean"
if (Test-Path (Join-Path $veritasLiteDir "pyproject.toml")) {
    Write-Host "[*] Wykryto lokalny pakiet veritas-lite ($veritasLiteDir) - instalacja editable (-e)..." -ForegroundColor Yellow
    & $venvPip install --no-build-isolation -e $veritasLiteDir
    if ($LASTEXITCODE -ne 0) {
        & $venvPip install -e $veritasLiteDir
    }
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Zainstalowano lokalny veritas-lite (editable)." -ForegroundColor Green
    } else {
        Write-Host "[OSTRZEZENIE] Nie udalo sie zainstalowac opcjonalnego veritas-lite z $veritasLiteDir." -ForegroundColor Yellow
    }
} else {
    Write-Host "[INFO] Brak lokalnego ..\veritas-lite-clean (opcjonalne - pominieto)." -ForegroundColor DarkYellow
}

# Install ALL dependencies
Write-Host "[*] Instalacja zaleznosci z requirements.txt..." -ForegroundColor Yellow
& $venvPip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "[OSTRZEZENIE] Pelna instalacja requirements.txt zwrocila blad. Proba requirements-core.txt (zawiera pakiety Notary Desk)..." -ForegroundColor Yellow
    & $venvPip install -r requirements-core.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Error "[BLAD KRYTYCZNY] Instalacja zaleznosci krytycznych nie powiodla sie!"
        exit 1
    }
}

# Optional extras (msgpack for wire_format.py, psutil for shader_visualizer.py)
Write-Host "[*] Instalacja opcjonalnych pakietow (msgpack, psutil)..." -ForegroundColor Yellow
& $venvPip install msgpack psutil 2>&1 | Out-Null

# Verify critical imports (core + Notary Desk)
Write-Host "[*] Weryfikacja krytycznych importow (core + Notary Desk)..." -ForegroundColor Yellow
& $venvPython -c "import PyQt5; import requests; import PIL; import embit; import numpy; import qrcode; import cryptography; import pikepdf; import reportlab; import opentimestamps; import keyring; print('[OK] Zweryfikowano.')" 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Error "[BLAD KRYTYCZNY] Weryfikacja bibliotek nie powiodla sie! Uruchom: python check_deps.py"
    exit 1
}

# Generate ICO
Write-Host "[*] Generowanie celtic_knot.ico..." -ForegroundColor Yellow
try {
    & $venvPython -c "from PIL import Image; img=Image.open('celtic_knot.png'); img.save('celtic_knot.ico', format='ICO', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)]); print('[OK] celtic_knot.ico wygenerowany.')"
} catch {
    Write-Host "[INFO] Uzycie istniejacego celtic_knot.ico." -ForegroundColor DarkYellow
}

# ============================================================================
# [6/8] Kompilacja Rust (veritas_core)
# ============================================================================
Write-Host "`n==============================================================================`n[6/8] Kompilacja rdzenia Rust (veritas_core via PyO3)`n==============================================================================" -ForegroundColor Cyan

$venvMaturin = ".\.venv\Scripts\maturin.exe"
$cargoAvailable = [bool](Get-Command "cargo" -ErrorAction SilentlyContinue)

if ($cargoAvailable) {
    Write-Host "[*] Rust toolchain (cargo) wykryty. Kompilacja veritas_core..." -ForegroundColor Yellow

    # Method 1: maturin
    $rustSuccess = $false
    try {
        & $venvMaturin develop --release --manifest-path crates/veritas_core/Cargo.toml 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[OK] veritas_core skompilowany przez maturin!" -ForegroundColor Green
            $rustSuccess = $true
        }
    } catch {}

    # Method 2: cargo build
    if (-not $rustSuccess) {
        Write-Host "[*] Fallback: cargo build --release..." -ForegroundColor Yellow
        Push-Location crates\veritas_core
        & cargo build --release
        Pop-Location

        $dllCandidates = @(
            "crates\veritas_core\target\release\veritas_core.dll",
            "crates\veritas_core\target\release\libveritas_core.dll"
        )
        foreach ($dll in $dllCandidates) {
            if (Test-Path $dll) {
                Copy-Item $dll "veritas_core.pyd" -Force
                Write-Host "[OK] Skopiowano $dll -> veritas_core.pyd" -ForegroundColor Green
                break
            }
        }
    }
} else {
    if (Test-Path "veritas_core.pyd") {
        $pydSize = (Get-Item "veritas_core.pyd").Length
        Write-Host "[OK] Uzycie pre-kompilowanego veritas_core.pyd [$pydSize B]." -ForegroundColor Green
    } else {
        Write-Host "[INFO] Brak cargo i veritas_core.pyd. Aplikacja uzyje 100% Python fallbacku." -ForegroundColor DarkYellow
    }
}

# ============================================================================
# [7/8] Budowanie EXE (PyInstaller)
# ============================================================================
Write-Host "`n==============================================================================`n[7/8] Budowanie pakietu binarnego .EXE (PyInstaller)`n==============================================================================" -ForegroundColor Cyan

$venvPyInstaller = ".\.venv\Scripts\pyinstaller.exe"
& $venvPyInstaller --clean -y timechain.spec

if ($LASTEXITCODE -ne 0) {
    Write-Error "[BLAD KRYTYCZNY] PyInstaller zakonczyl sie bledem (exit code $LASTEXITCODE)!"
    exit 1
}

# Verify binary
$exePath = "dist\VeritasTimechain\VeritasTimechain.exe"
if (Test-Path $exePath) {
    $exeSize = (Get-Item $exePath).Length
    Write-Host "[OK] $exePath istnieje [$exeSize B]" -ForegroundColor Green
} else {
    Write-Error "[BLAD KRYTYCZNY] Brak $exePath!"
    exit 1
}

Write-Host "[*] Kontrola ABI _internal (mieszanka cp3xx albo obcy interpreter)..." -ForegroundColor Yellow
& $venvPython "scripts\check_frozen_abi.py" "dist\VeritasTimechain\_internal"
if ($LASTEXITCODE -ne 0) {
    Write-Error "[BLAD] Kontrola ABI _internal nie powiodla sie."
    exit 1
}

Write-Host "[*] --selftest zamrozonej binarki..." -ForegroundColor Yellow
& $exePath --selftest
if ($LASTEXITCODE -ne 0) {
    Write-Error "[BLAD] --selftest zwrocil kod $LASTEXITCODE. Zobacz %LOCALAPPDATA%\VeritasTimechain\startup_error.log"
    exit 1
}
Write-Host "[OK] --selftest zakonczony kodem 0." -ForegroundColor Green

# Verify critical DLLs
Write-Host "[*] Weryfikacja komponentow Qt w bundle..." -ForegroundColor Yellow
$bundleOk = $true
foreach ($dll in @("Qt5Core.dll", "Qt5Gui.dll", "Qt5Widgets.dll", "Qt5OpenGL.dll")) {
    $found = Get-ChildItem "dist\VeritasTimechain" -Recurse -Filter $dll -ErrorAction SilentlyContinue
    if (-not $found) {
        Write-Host "[OSTRZEZENIE] Brak $dll w bundle!" -ForegroundColor Yellow
        $bundleOk = $false
    }
}
$qwindows = Get-ChildItem "dist\VeritasTimechain" -Recurse -Filter "*qwindows*" -ErrorAction SilentlyContinue
if (-not $qwindows) {
    Write-Host "[OSTRZEZENIE] Brak qwindows.dll (platforma Qt)!" -ForegroundColor Red
    $bundleOk = $false
}
if ($bundleOk) {
    Write-Host "[OK] Wszystkie krytyczne DLL Qt obecne w bundle." -ForegroundColor Green
}

# ============================================================================
# [8/8] Inno Setup Installer
# ============================================================================
Write-Host "`n==============================================================================`n[8/8] Kompilacja instalatora Windows (Inno Setup)`n==============================================================================" -ForegroundColor Cyan

$isccPath = $null
if (Get-Command "iscc.exe" -ErrorAction SilentlyContinue) {
    $isccPath = "iscc.exe"
} else {
    $candidates = @(
        "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "$env:ProgramFiles(x86)\Inno Setup 7\ISCC.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { $isccPath = $c; break }
    }
}

if ($isccPath) {
    Write-Host "[*] Wykryto Inno Setup: $isccPath" -ForegroundColor Yellow
    $iss = $null
    foreach ($c in @("scripts\06_installer.iss", "06_installer.iss", "installer.iss")) {
        if (Test-Path $c) { $iss = $c; break }
    }
    if ($iss) {
        & $isccPath $iss
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[OK] Instalator utworzony w dist_installer\" -ForegroundColor Green
        } else {
            Write-Host "[OSTRZEZENIE] Inno Setup zwrocil blad." -ForegroundColor Yellow
        }
    } else {
        Write-Host "[BLAD] Brak installer.iss / 06_installer.iss!" -ForegroundColor Red
    }
} else {
    Write-Host "[INFO] Brak Inno Setup. Zainstaluj z https://jrsoftware.org/" -ForegroundColor DarkYellow
}

# ============================================================================
# Summary
# ============================================================================
Write-Host "`n==============================================================================" -ForegroundColor Green
Write-Host "SUKCES! Veritas Timechain Suite v$BuildVer (Windows 11 x64) zbudowany!" -ForegroundColor Green
Write-Host "  EXE:         dist\VeritasTimechain\VeritasTimechain.exe" -ForegroundColor White
if ($isccPath) {
    Write-Host "  Instalator:  dist_installer\VeritasTimechain_Setup_v$BuildVer.exe" -ForegroundColor White
}
Write-Host "==============================================================================" -ForegroundColor Green
