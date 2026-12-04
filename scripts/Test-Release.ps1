# Wave D: verify the packaged release the way a player receives it.
# Extracts the ZIP into a fresh directory, runs the executable's built-in
# self-test (engine parity inside the frozen app), launches the GUI and
# confirms the window appears, then closes it. Prints a test receipt.
param(
    [string]$Zip,
    [int]$LaunchTimeoutSeconds = 20
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot | Split-Path
if (-not $Zip) { $Zip = (Get-ChildItem (Join-Path $root "dist") -Filter "*.zip" |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName }
Write-Host "zip: $Zip"

$probe = Join-Path $env:TEMP ("bzmapconverter_test_" + [guid]::NewGuid().ToString("N"))
Expand-Archive -Path $Zip -DestinationPath $probe -Force
$exe = Join-Path $probe "BZN_Map_Compatibility_Converter.exe"
if (-not (Test-Path $exe)) { throw "executable missing in zip" }

Write-Host "== self-test (frozen engine) =="
$self = & $exe --self-test | Out-String
Write-Host $self
if ($LASTEXITCODE -ne 0) { throw "packaged self-test failed" }

Write-Host "== gui launch =="
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$process = Start-Process -FilePath $exe -PassThru
# Onefile windowed build: the launcher waits while the real app runs as a
# child process that owns the window.
$window = $null
for ($i = 0; $i -lt ($LaunchTimeoutSeconds * 2); $i++) {
    Start-Sleep -Milliseconds 500
    $window = Get-Process -Name "BZN_Map_Compatibility_Converter" -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -like "*BZN Map Compatibility*" } |
        Select-Object -First 1
    if ($window) { break }
}
if (-not $window) { throw "main window not found" }
$coldMs = $sw.ElapsedMilliseconds
Write-Host "window appeared after: $coldMs ms (cold, includes onefile extract)"
Write-Host "window: $($window.MainWindowTitle)"
$memory = $window.WorkingSet64
$cpu = $window.CPU
Write-Host "working set: $([math]::Round($memory / 1MB, 1)) MiB"

# Measure idle CPU: sample twice with a gap.
Start-Sleep -Seconds 5
$window.Refresh()
$cpu2 = (Get-Process -Id $window.Id).CPU
Write-Host "cpu seconds delta over 5s idle: $([math]::Round($cpu2 - $cpu, 3))"

Stop-Process -Name "BZN_Map_Compatibility_Converter" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

$receipt = [ordered]@{
    zip          = $Zip
    fresh_dir    = $probe
    self_test    = "PASS"
    gui_window   = "PASS"
    cold_window_ms  = $coldMs
    working_set_mib = [math]::Round($memory / 1MB, 1)
    cpu_idle_delta_s = [math]::Round($cpu2 - $cpu, 3)
    timestamp    = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"
}
$receiptPath = Join-Path $root "dist\test-receipt.json"
$receipt | ConvertTo-Json | Set-Content $receiptPath -Encoding UTF8
$receipt | ConvertTo-Json
Write-Host "TEST OK"
