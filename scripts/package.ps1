<#
.SYNOPSIS
    Builds the CSIT5760 submission package and its zip.

.DESCRIPTION
    Assembles 21191905_LinYirong_CSIT5760_FinalProject/ next to the project
    folder and compresses it. Excludes node_modules/, .env, artifacts/, cache/,
    coverage/ and coverage.json, as required by the guideline.

    Required inputs: report/CSIT5760_Final_Project_Report_LinYirong_21191905.pdf
    (exported by fill-report-placeholders.ps1) and deployment/deployment-sepolia.json.

.EXAMPLE
    .\scripts\package.ps1
#>

[CmdletBinding()]
param(
    [string]$Destination = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $Destination) { $Destination = Split-Path -Parent $root }

$name = "21191905_LinYirong_CSIT5760_FinalProject"
$pkg = Join-Path $Destination $name
$zip = Join-Path $Destination "$name.zip"

$reportPdf = Join-Path $root "report\CSIT5760_Final_Project_Report_LinYirong_21191905.pdf"
$deployJson = Join-Path $root "deployment\deployment-sepolia.json"

$blockers = @()
if (-not (Test-Path -LiteralPath $reportPdf)) { $blockers += "missing report PDF" }
if (-not (Test-Path -LiteralPath $deployJson)) { $blockers += "missing deployment/deployment-sepolia.json (Sepolia not deployed)" }
if ($blockers.Count -gt 0) {
    throw ("Cannot build the package: " + ($blockers -join "; "))
}

if (Test-Path -LiteralPath $pkg) { Remove-Item -LiteralPath $pkg -Recurse -Force }
New-Item -ItemType Directory -Path $pkg -Force | Out-Null

Copy-Item -LiteralPath $reportPdf -Destination (Join-Path $pkg "report.pdf")

foreach ($dir in @("contracts", "test", "deployment", "audit", "screenshots", "scripts", "report")) {
    $src = Join-Path $root $dir
    if (Test-Path -LiteralPath $src) {
        Copy-Item -LiteralPath $src -Destination (Join-Path $pkg $dir) -Recurse -Force
    } else {
        Write-Warning "Not present, skipped: $dir"
    }
}

# The report generator is a repository tool, not a submission artefact: the
# package ships the PDF, the DOCX and the figures, not the script that built them.
Remove-Item -LiteralPath (Join-Path $pkg "report\build_report.py") -ErrorAction SilentlyContinue

foreach ($file in @("README.md", "REVIEW_CHECKLIST.md", "hardhat.config.js", "package.json", "package-lock.json", ".env.example", ".gitignore")) {
    $src = Join-Path $root $file
    if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination $pkg -Force }
}

if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path $pkg -DestinationPath $zip -CompressionLevel Optimal -Force

$forbidden = Get-ChildItem -LiteralPath $pkg -Recurse -Force |
    Where-Object { $_.Name -in @(".env", "node_modules", "artifacts", "cache", "coverage", "coverage.json") }
if ($forbidden.Count -gt 0) {
    Write-Warning ("Forbidden entries inside the package: " + (($forbidden | ForEach-Object FullName) -join ", "))
}

$shots = @("deployment.png", "verification.png", "testing.png") |
    Where-Object { -not (Test-Path -LiteralPath (Join-Path $pkg "screenshots\$_")) }
if ($shots.Count -gt 0) {
    Write-Warning ("Screenshots still missing: " + ($shots -join ", "))
}

$sizeMb = [math]::Round((Get-Item -LiteralPath $zip).Length / 1MB, 2)
Write-Host "Package: $pkg"
Write-Host "Zip    : $zip ($sizeMb MB)"
Get-ChildItem -LiteralPath $pkg | Select-Object Name, Length | Format-Table -AutoSize | Out-String | Write-Host
