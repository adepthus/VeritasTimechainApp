# Porownanie drzewa dist\VeritasTimechain z zainstalowana kopia.
# Uzycie:
#   powershell -File skrypty\compare_install_tree.ps1 -Right "C:\Program Files\Veritas Timechain"
param(
    [string]$Left = "dist\VeritasTimechain",
    [string]$Right = ""
)

$ErrorActionPreference = "Stop"
if (-not $Right) {
    Write-Error "Podaj -Right ze sciezka zainstalowanej kopii."
    exit 2
}
if (-not (Test-Path $Left)) { Write-Error "Brak drzewa: $Left"; exit 2 }
if (-not (Test-Path $Right)) { Write-Error "Brak drzewa: $Right"; exit 2 }

function Index-Tree([string]$Root) {
    $base = (Resolve-Path $Root).Path
    $map = @{}
    Get-ChildItem -Path $base -Recurse -File | ForEach-Object {
        $rel = $_.FullName.Substring($base.Length).TrimStart('\')
        $map[$rel] = (Get-FileHash -Algorithm SHA256 -Path $_.FullName).Hash
        if ($_.FullName.Length -gt 240) {
            Write-Host "[SCIEZKA] $($_.FullName.Length) znakow: $($_.FullName)" -ForegroundColor Yellow
        }
    }
    return $map
}

Write-Host "Lewa:  $Left"
Write-Host "Prawa: $Right"
$a = Index-Tree $Left
$b = Index-Tree $Right
$onlyLeft = @($a.Keys | Where-Object { -not $b.ContainsKey($_) })
$onlyRight = @($b.Keys | Where-Object { -not $a.ContainsKey($_) })
$differ = @($a.Keys | Where-Object { $b.ContainsKey($_) -and $a[$_] -ne $b[$_] })

Write-Host ("Tylko w dist:        {0}" -f $onlyLeft.Count)
Write-Host ("Tylko w instalacji:  {0}" -f $onlyRight.Count)
Write-Host ("Rozny hash:          {0}" -f $differ.Count)
$onlyLeft | Select-Object -First 30 | ForEach-Object { Write-Host "  dist-only  $_" }
$onlyRight | Select-Object -First 30 | ForEach-Object { Write-Host "  inst-only  $_" }
$differ | Select-Object -First 30 | ForEach-Object { Write-Host "  HASH       $_" }

try {
    $hits = @(Get-MpThreatDetection -ErrorAction Stop | Where-Object {
        ($_.Resources -join ' ') -match 'VeritasTimechain'
    })
    if ($hits.Count -gt 0) {
        Write-Host "[DEFENDER] Wykrycia dotyczace VeritasTimechain: $($hits.Count)" -ForegroundColor Red
        $hits | Select-Object -First 10 | ForEach-Object { Write-Host ("  " + $_.Resources) }
    } else {
        Write-Host "[DEFENDER] Brak wykryc dla VeritasTimechain." -ForegroundColor Green
    }
} catch {
    Write-Host "[DEFENDER] Get-MpThreatDetection niedostepne (uprawnienia lub brak modulu): $($_.Exception.Message)" -ForegroundColor Yellow
}

if ($onlyLeft.Count -or $onlyRight.Count -or $differ.Count) { exit 1 }
Write-Host "[OK] Drzewa sa zgodne co do plikow i SHA-256."
exit 0
