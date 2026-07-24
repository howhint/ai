$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$configPath = if (Test-Path -LiteralPath "connection.env") { "connection.env" } else { ".env" }
$settings = @{}
Get-Content -LiteralPath $configPath | ForEach-Object {
    $line = $_.Trim()
    if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
        $key, $value = $line.Split("=", 2)
        $settings[$key.Trim()] = $value.Trim().Trim('"').Trim("'")
    }
}

$url = $settings["OLLAMA_REMOTE_URL"].TrimEnd("/")
$apiKey = $settings["OLLAMA_REMOTE_API_KEY"]
if (-not $url -or -not $apiKey) {
    throw "$configPath is missing OLLAMA_REMOTE_URL or OLLAMA_REMOTE_API_KEY."
}

$headers = @{ Authorization = "Bearer $apiKey" }
$health = Invoke-RestMethod -Uri "$url/health" -Headers $headers -TimeoutSec 15

Write-Host "Connection successful."
Write-Host "Server: $url"
Write-Host "Model:  $($health.default_model)"
Write-Host "Ollama: $($health.ollama.ok)"
