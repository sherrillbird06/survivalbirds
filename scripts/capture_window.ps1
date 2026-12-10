# Saves what a Roblox Studio window shows as a JPEG, for the fixed capture set
# (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Tasks 3-4). It maximises and fronts the window
# (Studio stops drawing when it's minimised), then has the window render itself with PrintWindow, so
# other windows over it don't get in the shot. -Crop "left,top,right,bottom" trims that many pixels
# (Studio's panels round the 3D view).
#   powershell -File scripts/capture_window.ps1 -ProcessId 31480 -Out shot.jpg [-Crop "0,0,0,0"]
param(
    [Parameter(Mandatory = $true)][int]$ProcessId,
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$Crop = "0,0,0,0"
)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class Win {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
}
"@
[Win]::SetProcessDPIAware() | Out-Null
$h = (Get-Process -Id $ProcessId).MainWindowHandle
[Win]::ShowWindow($h, 3) | Out-Null
[Win]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 700
$r = New-Object Win+RECT
[Win]::GetWindowRect($h, [ref]$r) | Out-Null
$c = $Crop.Split(",") | ForEach-Object { [int]$_ }
$fw = $r.R - $r.L; $fh = $r.B - $r.T
$full = New-Object System.Drawing.Bitmap $fw, $fh
$g = [System.Drawing.Graphics]::FromImage($full)
$dc = $g.GetHdc()
[Win]::PrintWindow($h, $dc, 2) | Out-Null # PW_RENDERFULLCONTENT: DirectX content too
$g.ReleaseHdc($dc); $g.Dispose()
$w = $fw - $c[0] - $c[2]; $hgt = $fh - $c[1] - $c[3]
$bmp = $full.Clone((New-Object System.Drawing.Rectangle $c[0], $c[1], $w, $hgt), $full.PixelFormat)
$full.Dispose()
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$params = New-Object System.Drawing.Imaging.EncoderParameters 1
$params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$bmp.Save($Out, $codec, $params)
$bmp.Dispose()
"$Out ${w}x$hgt"
