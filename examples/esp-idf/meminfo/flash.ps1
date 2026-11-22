param(
    [string]$Port = "",
    [string]$Target = "esp32s3"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command idf.py -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: idf.py not found." -ForegroundColor Red
    Write-Host "Load ESP-IDF first, e.g.:" -ForegroundColor Yellow
    Write-Host "  . C:\Espressif\frameworks\esp-idf-v5.x\export.ps1"
    exit 1
}

Push-Location $PSScriptRoot
try {
    if (-not (Test-Path "sdkconfig")) {
        idf.py set-target $Target
    }
    idf.py build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    if ($Port) {
        idf.py -p $Port flash monitor
    } else {
        idf.py flash monitor
    }
} finally {
    Pop-Location
}
