$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
}
.venv\Scripts\python -m pip install --quiet -r Requirements-build.txt
if (-not $?) { exit 1 }

$hidden = @(
    "BleLink", "DemoController", "OsBond",
    "winrt.windows.devices.bluetooth", "winrt.windows.devices.enumeration", "winrt.windows.foundation"
)

.venv\Scripts\flet pack Main.py `
    --name Verdyra `
    --icon assets\AppIcon.ico `
    --add-data "assets;assets" `
    --hidden-import $hidden `
    --product-name "Verdyra" `
    --file-description "Verdyra hydroponics monitor" `
    --product-version 0.13.0 --file-version 0.13.0 `
    --distpath dist -y
if (-not $?) { exit 1 }
Write-Host "Built dist\Verdyra.exe"
