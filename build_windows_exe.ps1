# Thin delegating wrapper — canonical Windows PowerShell build script lives in skrypty\02_build_windows11.ps1
& (Join-Path $PSScriptRoot "skrypty\02_build_windows11.ps1") @args
exit $LASTEXITCODE
