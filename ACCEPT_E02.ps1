$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$manifest = Get-Content SOURCE_MANIFEST.json -Raw | ConvertFrom-Json
foreach ($entry in $manifest.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $entry.Name -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value) { throw "Source hash mismatch: $($entry.Name)" }
}
$stamp = Get-Date -Format yyyyMMdd_HHmmss
$evidence = Join-Path $env:USERPROFILE "X_TRUST_E02_${stamp}_EVIDENCE"
New-Item -ItemType Directory -Path $evidence | Out-Null
function Stage($name) {
    $log = Join-Path $evidence "$name.log"
    & cmd.exe /d /c "$name.bat > `"$log`" 2>&1"
    if ($LASTEXITCODE -ne 0) { throw "Stage failed: $name (see $log)" }
}
try {
    if (!(Test-Path requirements-dnn-win311.lock) -and !(Test-Path requirements-dnn-win311.candidate.lock)) { Stage PREPARE_DNN_LOCK }
    if (!(Test-Path requirements-dnn-win311.lock)) {
        Write-Host 'Review the candidate lock and wheel provenance before approving.'
        Get-Content requirements-dnn-win311.candidate.lock
        if ((Read-Host 'Type APPROVE to approve this candidate dependency lock') -cne 'APPROVE') { throw 'Dependency lock not approved' }
        Copy-Item requirements-dnn-win311.candidate.lock requirements-dnn-win311.lock
    }
    Copy-Item requirements-dnn-win311.lock $evidence
    Stage INSTALL_DNN
    Stage TEST_E02
    Stage BUILD_CNN_EXE
    if (!(Test-Path dist\XTrustCNN\XTrustCNN.exe)) { throw 'EXE missing' }
    $exe = Join-Path $PSScriptRoot 'dist\XTrustCNN\XTrustCNN.exe'
    $proc = Start-Process -FilePath $exe -ArgumentList '--startup-smoke' -WorkingDirectory (Split-Path -Parent $exe) -PassThru
    if (!$proc.WaitForExit(60000)) { $proc.Kill(); throw 'Packaged startup smoke timed out' }
    if ($proc.ExitCode -ne 0) { throw "Packaged startup smoke failed: $($proc.ExitCode)" }
    Get-FileHash -LiteralPath $exe -Algorithm SHA256 | ConvertTo-Json | Set-Content (Join-Path $evidence exe_hash.json)
    'PACKAGED_STARTUP_PASS' | Set-Content (Join-Path $evidence startup.log)
    'AUTOMATED_STAGES_PASS; PHYSICAL_ACCEPTANCE_PENDING' | Set-Content (Join-Path $evidence status.txt)
} catch {
    $_.ToString() | Set-Content (Join-Path $evidence status.txt)
    throw
} finally {
    Copy-Item SOURCE_MANIFEST.json $evidence
    Compress-Archive -Path "$evidence\*" -DestinationPath "$evidence.zip"
    Write-Host "Evidence: $evidence.zip"
}
