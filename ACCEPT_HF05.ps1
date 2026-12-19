# Windows PowerShell 5.1. Fresh candidate workspace only; no cleanup or downloads.
param(
    [string]$Shared = (Join-Path $env:USERPROFILE 'X_TRUST_SHARED')
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$stamp = (Get-Date -Format yyyyMMdd_HHmmss) + '_' + [guid]::NewGuid().ToString('N').Substring(0,8)
$evidence = Join-Path $env:USERPROFILE "X_TRUST_E02_HF05_${stamp}_EVIDENCE"
New-Item -ItemType Directory -Path $evidence | Out-Null
$envBefore = $env:XTRUST_WHEELHOUSE
$rows = New-Object System.Collections.ArrayList
function Stage([string]$name,[string]$command) {
    $log = Join-Path $evidence "$name.log"
    Write-Host "Running $name ... Log: $log" -ForegroundColor Cyan
    # Redirect in cmd.exe, not PowerShell 5.1 (native stderr is not a stage failure).
    & cmd.exe /d /s /c ('"{0} > "{1}" 2>&1"' -f $command,$log)
    $code = $LASTEXITCODE
    [void]$rows.Add([ordered]@{stage=$name;exit_code=$code;status=$(if($code -eq 0){'PASS'}else{'FAIL'});log=$name+'.log'})
    if ($code -ne 0) {
        Get-Content -LiteralPath $log -Tail 35
        throw "Stage failed: $name (see $log)"
    }
    Write-Host "$name PASS" -ForegroundColor Green
}
try {
    $free = (Get-PSDrive -Name ([IO.Path]::GetPathRoot($PSScriptRoot).Substring(0,1))).Free
    if ($free -lt 12GB) { throw 'At least 12 GB free workspace disk space required (conservative build allowance).' }
    if ((Test-Path build) -or (Test-Path dist)) {
        throw 'Existing build outputs found. Refusing to overwrite.'
    }
    $lock = Join-Path $Shared 'requirements-dnn-win311.lock'
    $wheelhouse = Join-Path $Shared 'dnn-wheelhouse'
    if (!(Test-Path -LiteralPath $lock -PathType Leaf) -or !(Test-Path -LiteralPath $wheelhouse -PathType Container)) {
        throw 'Previously approved dependency store not found. No download attempted.'
    }
    Copy-Item -LiteralPath $lock -Destination 'requirements-dnn-win311.lock'
    $env:XTRUST_WHEELHOUSE = $wheelhouse
    Copy-Item -LiteralPath $lock -Destination $evidence
    Stage 'PREFLIGHT' ('py -3.11 scripts\hf05_preflight.py verify "." "requirements-dnn-win311.lock" "{0}"' -f $wheelhouse)
    Stage 'INSTALL_DNN' 'call INSTALL_DNN.bat'
    Stage 'TEST_E02' 'call TEST_E02.bat'
    Stage 'BUILD_CNN_EXE' 'call BUILD_CNN_EXE.bat'
    $exe = Join-Path $PSScriptRoot 'dist\XTrustCNN\XTrustCNN.exe'
    if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'EXE missing' }
    $proc = Start-Process -FilePath $exe -ArgumentList '--startup-smoke' -WorkingDirectory (Split-Path -Parent $exe) -PassThru
    if (!$proc.WaitForExit(60000)) { $proc.Kill(); throw 'Packaged startup smoke timed out' }
    if ($proc.ExitCode -ne 0) { throw "Packaged startup smoke failed: $($proc.ExitCode)" }
    'PACKAGED_STARTUP_PASS' | Set-Content (Join-Path $evidence startup.log)
    Stage 'BUILD_MANIFEST' '.venv\Scripts\python.exe scripts\hf05_preflight.py build "dist\XTrustCNN"'
    (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash | Set-Content (Join-Path $evidence exe_sha256.txt)
    'AUTOMATED_STAGES_PASS; PHYSICAL_ACCEPTANCE_PENDING' | Set-Content (Join-Path $evidence status.txt)
    Write-Host 'HF05 AUTOMATED PASS - PHYSICAL ACCEPTANCE PENDING' -ForegroundColor Green
    Write-Host "EXE: $exe"
} catch {
    $_.ToString() | Set-Content (Join-Path $evidence status.txt)
    throw
} finally {
    $env:XTRUST_WHEELHOUSE = $envBefore
    @($rows.ToArray()) | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $evidence stages.json)
    if (Test-Path -LiteralPath SOURCE_MANIFEST.json) { Copy-Item -LiteralPath SOURCE_MANIFEST.json -Destination $evidence }
    Compress-Archive -Path "$evidence\*" -DestinationPath "$evidence.zip"
    Write-Host "Evidence: $evidence.zip"
}
