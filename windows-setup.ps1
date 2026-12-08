$ErrorActionPreference = 'Stop'

$RepoUrl = 'https://raw.githubusercontent.com/GonzaStd/daily-changelog/refs/heads/main'

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'Error: Git is not installed.'
}

$RootDir = git rev-parse --show-toplevel

if ($LASTEXITCODE -ne 0 -or -not $RootDir) {
    throw 'Error: Run this script from inside a Git repository.'
}

Set-Location $RootDir

$InstallDir = '.daily-changelog'
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

Write-Host 'Downloading Daily Changelog...'

Invoke-WebRequest "$RepoUrl/daily_tags.py" -OutFile "$InstallDir/daily_tags.py"
Invoke-WebRequest "$RepoUrl/cliff.toml" -OutFile "$InstallDir/cliff.toml"

if (-not (Test-Path '.gitignore')) {
    New-Item -ItemType File -Path '.gitignore' | Out-Null
}

$IgnoreEntry = '.daily-changelog/'

if (-not (Select-String -Path '.gitignore' -SimpleMatch $IgnoreEntry -Quiet)) {
    Add-Content -Path '.gitignore' -Value $IgnoreEntry
}

Write-Host 'Installation completed.'
Write-Host "Files installed in: $RootDir\$InstallDir"
