# Reproducible release build for the BZN Map Compatibility Converter.
# Runs the test suite first, builds the onefile executable, assembles the
# portable distribution ZIP with README and licenses, and writes the
# build receipt with SHA-256 checksums.
param(
    [string]$Python = "python",
    [string]$Version = "0.0.2",
    [switch]$SkipTests
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot | Split-Path
Set-Location $root

$stamp = Get-Date -Format "yyyy-MM-ddTHHmmss"
$releaseName = "BZN_Map_Compatibility_Converter_v$Version"
$dist = Join-Path $root "dist"
$release = Join-Path $dist $releaseName
$exe = Join-Path $release "BZN_Map_Compatibility_Converter.exe"

if (-not $SkipTests) {
    Write-Host "== running test suite =="
    & $Python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "test suite failed" }
}

Write-Host "== icon =="
& $Python scripts\make_icon.py

Write-Host "== pyinstaller =="
& $Python -m PyInstaller --noconfirm --clean BZNConverter.spec
if ($LASTEXITCODE -ne 0) { throw "pyinstaller failed" }

New-Item -ItemType Directory -Force -Path $release | Out-Null
Copy-Item "dist\BZN_Map_Compatibility_Converter.exe" $release -Force
Copy-Item "README.txt" $release -Force
New-Item -ItemType Directory -Force -Path (Join-Path $release "LICENSES") | Out-Null
Copy-Item "LICENSES\*" (Join-Path $release "LICENSES") -Force

Write-Host "== zip =="
$zip = Join-Path $dist "$releaseName.zip"
Compress-Archive -Path (Join-Path $release "*") -DestinationPath $zip -Force

Write-Host "== receipt =="
$exeHash = (Get-FileHash $exe -Algorithm SHA256).Hash
$zipHash = (Get-FileHash $zip -Algorithm SHA256).Hash
$engineHash = (Get-FileHash "tools\bzn_compat.py" -Algorithm SHA256).Hash
$terHash = (Get-FileHash "tools\ter_v6_to_v5.py" -Algorithm SHA256).Hash
$receipt = [ordered]@{
    build_stamp    = $stamp
    version        = $Version
    python         = (& $Python --version) 2>&1 | Out-String
    pyinstaller    = (& $Python -m PyInstaller --version) 2>&1 | Out-String
    exe            = $exe
    exe_sha256     = $exeHash
    exe_bytes      = (Get-Item $exe).Length
    zip            = $zip
    zip_sha256     = $zipHash
    zip_bytes      = (Get-Item $zip).Length
    engine         = "tools/bzn_compat.py"
    engine_sha256  = $engineHash
    ter_tool       = "tools/ter_v6_to_v5.py"
    ter_tool_sha256 = $terHash
    signed         = $false
}
$receiptPath = Join-Path $dist "build-receipt.json"
$receipt | ConvertTo-Json | Set-Content $receiptPath -Encoding UTF8
$receipt | ConvertTo-Json
Write-Host "BUILD OK: $zip"
