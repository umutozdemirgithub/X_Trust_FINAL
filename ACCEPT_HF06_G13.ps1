# PowerShell 5.1: prepared Windows Python 3.11.9 x64 environment; no automatic installation.
param([string]$Python = "", [switch]$Build)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (-not $Python) { $Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe" }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Prepared Windows Python executable required (-Python)." }
$Python = (Resolve-Path -LiteralPath $Python).Path
$stamp = (Get-Date -Format "yyyyMMdd_HHmmss_fff") + "_" + [guid]::NewGuid().ToString("N").Substring(0,8)
$evidence = Join-Path $PSScriptRoot (".validation\HF06_G13_" + $stamp)
$argsList = @("scripts/hf06_acceptance.py", "--target", "windows", "--evidence", $evidence)
if ($Build) { $argsList += "--build" }
& $Python @argsList
if ($LASTEXITCODE -ne 0) { throw "HF06-G13 automated gate failed. See $evidence.zip" }
Write-Host "AUTOMATED PASS; PHYSICAL ACCEPTANCE PENDING" -ForegroundColor Green
Write-Host "Evidence: $evidence.zip"
if ($Build) { Write-Host "Native candidate: ${evidence}_BUILD\dist\XTrust\XTrust.exe" }
