# X-Trust source acceptance (Windows PowerShell 5.1). No build, deletion or overwrite.
param([string]$Python = "", [switch]$InstallImbalanceDependencies)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (-not $Python) { $Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe" }
if (-not (Test-Path -LiteralPath $Python)) { throw "Provide the Python executable of an isolated, prepared Windows venv via -Python." }
$Python = (Resolve-Path -LiteralPath $Python).Path
& $Python -c "import sys; assert sys.version_info[:3]==(3,11,9),sys.version"
if ($LASTEXITCODE -ne 0) { throw "Python 3.11.9 required." }
$stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
$evidence = Join-Path $PSScriptRoot (".validation\HF06_G12_" + $stamp)
New-Item -ItemType Directory -Path $evidence | Out-Null
$env:PYTHONPATH = Join-Path $PSScriptRoot "src"
$env:OMP_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
if ($InstallImbalanceDependencies) {
    & $Python -m pip install --no-deps --require-hashes -r requirements-g08-addon.lock
    if ($LASTEXITCODE -ne 0) { throw "G08 dependencies failed." }
}
& $Python -c "import imblearn, torch, PySide6; assert imblearn.__version__=='0.14.2'; print(torch.__version__,PySide6.__version__)"
if ($LASTEXITCODE -ne 0) { throw "Prepared dependencies required, including PyTorch and PySide6." }
function Invoke-Gate([string]$Name, [string[]]$Arguments) {
    & $Python @Arguments 2>&1 | Tee-Object -FilePath (Join-Path $evidence "$Name.log")
    $code = $LASTEXITCODE
    Set-Content -LiteralPath (Join-Path $evidence "$Name.exit.txt") -Value $code
    if ($code -ne 0) { throw "$Name failed: $code" }
}
Invoke-Gate "source_manifest" @("-c", "import sys; from pathlib import Path; sys.path.insert(0,'scripts'); from hf05_preflight import verify_source; print(verify_source(Path.cwd()))")
Invoke-Gate "architecture" @("scripts/check_architecture.py")
Invoke-Gate "lock" @("scripts/check_lock.py", "requirements-win311.lock")
Invoke-Gate "regression" @("scripts/run_scientific_tests.py")
$oldPlatform = $env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM = "offscreen"
    Invoke-Gate "qml" @("scripts/qml_smoke.py")
    Invoke-Gate "g08_qml" @("scripts/imbalance_qml_smoke.py")
    Invoke-Gate "g09_qml" @("scripts/temporal_qml_smoke.py")
    Invoke-Gate "g10_modes_qml" @("scripts/modes_qml_smoke.py")
    Invoke-Gate "g11_studio_qml" @("scripts/studio_qml_smoke.py")
    Invoke-Gate "g12_scientific_qml" @("scripts/scientific_audit_qml_smoke.py")
    Invoke-Gate "science_qml" @("scripts/science_smoke.py")
    Invoke-Gate "cnn_qml" @("scripts/cnn_workflow_smoke.py")
} finally { $env:QT_QPA_PLATFORM = $oldPlatform }
Write-Host "G12 automated source gates PASS. Physical Windows/EXE acceptance remains separate."
Write-Host "Evidence: $evidence"
