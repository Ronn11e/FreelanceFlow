<#
.SYNOPSIS
    Fills the [[PLACEHOLDER]] fields in the final report from the Sepolia
    deployment record, then updates the table of contents and exports the PDF.

.DESCRIPTION
    Run once, after "npm run deploy:sepolia" and "npx hardhat verify ...".

    The script reads deployment/deployment-sepolia.json (written by
    scripts/deploy.js), replaces the eight placeholders in the Word report,
    updates the TOC field, saves the .docx and exports the matching .pdf.

    Placeholders replaced:
        [[CONTRACT_ADDRESS]]  [[TX_HASH]]  [[BLOCK_NUMBER]]
        [[DEPLOYER_ADDRESS]]  [[DEPLOYED_AT]]  [[ETHERSCAN_URL]]
        [[REPO_URL]]  [[SUBMISSION_DATE]]

.EXAMPLE
    .\scripts\fill-report-placeholders.ps1 -RepoUrl "https://github.com/<user>/<repo>"

.NOTES
    Requires Microsoft Word (COM). Paths default to the repository layout.
#>

[CmdletBinding()]
param(
    [string]$DeploymentJson = "",
    [string]$Report = "",
    [string]$RepoUrl = "",
    [string]$SubmissionDate = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

if (-not $DeploymentJson) { $DeploymentJson = Join-Path $root "deployment\deployment-sepolia.json" }
if (-not $Report) { $Report = Join-Path $root "report\CSIT5760_Final_Project_Report_LinYirong_21191905.docx" }

foreach ($path in @($DeploymentJson, $Report)) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Not found: $path"
    }
}

$dep = Get-Content -LiteralPath $DeploymentJson -Raw | ConvertFrom-Json

if ($dep.chainId -ne 11155111) {
    throw "deployment-sepolia.json reports chainId $($dep.chainId); expected 11155111 (Sepolia)."
}

$invariant = [Globalization.CultureInfo]::InvariantCulture
$raw = $dep.blockTimestamp
if ($raw -is [datetime]) {
    $deployedAt = $raw.ToUniversalTime().ToString("dd MMMM yyyy HH:mm UTC", $invariant)
} elseif ([string]$raw -match '^\d{4}-\d{2}-\d{2}T') {
    $deployedAt = ([datetime]::Parse([string]$raw, $invariant)).ToUniversalTime().ToString("dd MMMM yyyy HH:mm UTC", $invariant)
} else {
    $deployedAt = [string]$raw
}

if (-not $SubmissionDate) { $SubmissionDate = "30 November 2026" }
if (-not $RepoUrl) {
    Write-Warning "RepoUrl not supplied; [[REPO_URL]] will be left in the report."
    $RepoUrl = "[[REPO_URL]]"
}

$map = [ordered]@{
    "[[CONTRACT_ADDRESS]]" = $dep.address
    "[[TX_HASH]]"          = $dep.transactionHash
    "[[BLOCK_NUMBER]]"     = [string]$dep.blockNumber
    "[[DEPLOYER_ADDRESS]]" = $dep.deployer
    "[[DEPLOYED_AT]]"      = $deployedAt
    "[[ETHERSCAN_URL]]"    = $dep.etherscanUrl
    "[[REPO_URL]]"         = $RepoUrl
    "[[SUBMISSION_DATE]]"  = $SubmissionDate
}

$pdfPath = [IO.Path]::ChangeExtension($Report, ".pdf")

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$doc = $null

try {
    $doc = $word.Documents.Open($Report, $false, $false)

    foreach ($key in $map.Keys) {
        $value = $map[$key]
        $find = $doc.Content.Find
        $find.ClearFormatting()
        $find.Replacement.ClearFormatting()
        $find.MatchWildcards = $false
        $find.MatchCase = $true
        $find.Text = $key
        $find.Replacement.Text = [string]$value
        # 2 = wdReplaceAll
        $null = $find.Execute($key, $false, $false, $false, $false, $false, $true, 1, $false, [string]$value, 2)
    }

    # report the leftovers so a stale placeholder cannot ship unnoticed
    $leftovers = @()
    foreach ($key in $map.Keys) {
        if ($key -eq "[[REPO_URL]]" -and $RepoUrl -eq "[[REPO_URL]]") { continue }
        $f = $doc.Content.Find
        $f.ClearFormatting()
        $f.MatchWildcards = $false
        $f.Text = $key
        if ($f.Execute($key)) { $leftovers += $key }
    }
    if ($leftovers.Count -gt 0) {
        Write-Warning ("Still present in the document: " + ($leftovers -join ", "))
    }

    if ($doc.TablesOfContents.Count -gt 0) { $doc.TablesOfContents.Item(1).Update() }
    $doc.Repaginate()

    $doc.Save()
    $doc.ExportAsFixedFormat($pdfPath, 17)

    $pages = $doc.ComputeStatistics(2)
    Write-Host "Report updated: $Report"
    Write-Host "PDF exported  : $pdfPath ($pages pages)"
    Write-Host "Contract      : $($dep.address)"
    Write-Host "Etherscan     : $($dep.etherscanUrl)"
}
finally {
    if ($doc -ne $null) { $doc.Close(0) }
    $word.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
