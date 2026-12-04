# Launch the packaged application and capture a real screenshot of its
# main window into docs/screenshot.png.
param([string]$Exe, [int]$WaitSeconds = 8)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot | Split-Path
if (-not $Exe) { $Exe = Join-Path $root "dist\BZN_Map_Compatibility_Converter_v0.0.1\BZN_Map_Compatibility_Converter.exe" }

Start-Process -FilePath $Exe | Out-Null
$window = $null
for ($i = 0; $i -lt ($WaitSeconds * 2); $i++) {
    Start-Sleep -Milliseconds 500
    $window = Get-Process -Name "BZN_Map_Compatibility_Converter" -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -like "*BZN Map Compatibility*" } |
        Select-Object -First 1
    if ($window) { break }
}
if (-not $window) { throw "window not found for screenshot" }
Start-Sleep -Seconds 2  # let it settle and finish first paint

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class Win32Shot {
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
[Win32Shot]::SetForegroundWindow($window.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 400
$rect = New-Object Win32Shot+RECT
[Win32Shot]::GetWindowRect($window.MainWindowHandle, [ref]$rect) | Out-Null
$width = $rect.Right - $rect.Left
$height = $rect.Bottom - $rect.Top
$bitmap = New-Object System.Drawing.Bitmap($width, $height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size)
$docs = Join-Path $root "docs"
New-Item -ItemType Directory -Force -Path $docs | Out-Null
$out = Join-Path $docs "screenshot.png"
$bitmap.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose(); $bitmap.Dispose()
Stop-Process -Name "BZN_Map_Compatibility_Converter" -Force -ErrorAction SilentlyContinue
Write-Host "screenshot: $out (${width}x${height})"
