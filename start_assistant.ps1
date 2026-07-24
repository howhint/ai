$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path -LiteralPath "connection.env") -and -not (Test-Path -LiteralPath ".env")) {
    throw "connection.env is missing from this folder. Copy the complete laptop folder again."
}

Write-Host "Testing the cross-town server connection..."
& "$PSScriptRoot\test_connection.ps1"
if ($LASTEXITCODE -ne 0) {
    throw "The server connection test failed."
}

Write-Host ""
Write-Host "Starting the desktop assistant..."
python "$PSScriptRoot\desktop_assistant.py"
