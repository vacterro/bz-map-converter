# Remove all generated build artifacts, keeping sources, tools and tests.
param([switch]$All)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot | Split-Path
Set-Location $root
foreach ($item in @("build", "dist\BZN_Map_Compatibility_Converter",
                    "__pycache__", "app\__pycache__", "tests\__pycache__",
                    "scratch\re\*.i64", "scratch\re\bz*.exe")) {
    if (Test-Path $item) { Remove-Item $item -Recurse -Force }
}
if ($All) {
    foreach ($item in @("dist")) {
        if (Test-Path $item) { Remove-Item $item -Recurse -Force }
    }
}
Write-Host "clean done"
