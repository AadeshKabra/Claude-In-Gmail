<#
.SYNOPSIS
  Copies the shared spec (core/*.md) into the Skill's references folder
  and packages the Skill as dist/gmail-rephrase.zip for upload to Claude.

.EXAMPLE
  .\scripts\build-skill.ps1
#>
$ErrorActionPreference = 'Stop'

$root      = Split-Path -Parent $PSScriptRoot
$coreDir   = Join-Path $root 'core'
$skillName = 'gmail-rephrase'
$skillDir  = Join-Path $root "skill\$skillName"
$refDir    = Join-Path $skillDir 'references'
$distDir   = Join-Path $root 'dist'
$zipPath   = Join-Path $distDir "$skillName.zip"

# 1. Sync core/ into references/ (references/ is generated: start clean)
if (Test-Path $refDir) { Remove-Item -Recurse -Force $refDir }
New-Item -ItemType Directory -Force $refDir | Out-Null

$header = "<!-- Generated from core/ by scripts/build-skill.ps1. Edit the file in core/, not this copy. -->`n`n"
Get-ChildItem -Path $coreDir -Filter '*.md' | ForEach-Object {
    $text = [System.IO.File]::ReadAllText($_.FullName)
    [System.IO.File]::WriteAllText((Join-Path $refDir $_.Name), $header + $text, (New-Object System.Text.UTF8Encoding $false))
    Write-Host "  synced  core/$($_.Name)"
}

# 2. Zip with forward-slash entry names (Compress-Archive in PowerShell 5.1
#    writes backslashes, which some unzip tools treat as part of the file name)
New-Item -ItemType Directory -Force $distDir | Out-Null
if (Test-Path $zipPath) { Remove-Item -Force $zipPath }

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::Open($zipPath, 'Create')
try {
    Get-ChildItem -Path $skillDir -Recurse -File | ForEach-Object {
        $relative = $_.FullName.Substring($skillDir.Length + 1).Replace('\', '/')
        $entry    = "$skillName/$relative"
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $_.FullName, $entry) | Out-Null
        Write-Host "  zipped  $entry"
    }
} finally {
    $zip.Dispose()
}

Write-Host "`nBuilt $zipPath"
