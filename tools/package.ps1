# Build the release ZIPs into release\ (git-ignored).  Windows version of tools/package.sh.
#   powershell -ExecutionPolicy Bypass -File tools\package.ps1            scripts-only ZIP
#   powershell -ExecutionPolicy Bypass -File tools\package.ps1 -Portable  also the portable ZIPs
param([switch]$Portable)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

$pythonEmbedUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
$ffmpegUrl = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip"

$version = (Select-String -Path vpx109_version.py -Pattern '^VERSION = "([^"]+)"').Matches[0].Groups[1].Value
$files = @(
  "migrate_vpx109.py", "migrate_vpx109_ui.py", "vpx109_layout.py", "vpx109_install.py", "vpx109_popper.py",
  "vpx109_finish.py", "vpx109_wizard.py", "vpx109_guide_page.py", "vpx109_audit.py", "vpx109_choose.py", "vpx109_displays.py", "vpx109_selfupdate.py", "vpx109_autostop.py", "vpx109_iniclean.py", "vpx109_version.py", "vpx109_notes.py", "vpx109_report.py", "vpx109_audit_report.py", "vpx109_popper_move.py", "vpx109_nix.py", "vpx109_tableini.py", "vpx109_b2sart.py", "vpx109_pupdmd.py", "vpx109_medialoop.py", "vpx109_winlog.py", "vpx109_history.py", "vpx109_recheck.py", "vpx109_refresh.py", "vpx109_popper_add.py", "vpx109_fsops.py", "vpx109_space.py", "vpx109_dbbackup.py", "vpx109_diag.py", "vpx109_proc.py", "vpx109_info.py",
  "run_wizard.bat", "run_wizard_console.bat", "run_wizard_cli.bat", "run_migrator_ui.bat", "README.md", "CHANGELOG.md", "LICENSE"
)
foreach ($f in (Get-ChildItem -Name "vpx109_*.py")) { if ($files -notcontains $f) { throw "$f is not in the file list: the ZIP would miss it" } }
foreach ($f in $files) { if (-not (Test-Path $f)) { throw "missing $f" } }
python migrate_vpx109.py --self-test | Out-Null
if ($LASTEXITCODE -ne 0) { throw "self-test failed" }

Remove-Item -Recurse -Force build, release -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path build, release | Out-Null
$name = "vpxwiz-$version"

New-Item -ItemType Directory -Force -Path "build\$name" | Out-Null
foreach ($f in $files) { Copy-Item $f "build\$name" }
Compress-Archive -Path "build\$name" -DestinationPath "release\$name-scripts.zip" -Force
Write-Host "built release\$name-scripts.zip"

if ($Portable) {
  Invoke-WebRequest -Uri $pythonEmbedUrl -OutFile build\python-embed.zip
  Invoke-WebRequest -Uri $ffmpegUrl -OutFile build\ffmpeg-lgpl.zip
  $port = "$name-portable"
  New-Item -ItemType Directory -Force -Path "build\$port\python" | Out-Null
  foreach ($f in $files) { Copy-Item $f "build\$port" }
  Expand-Archive -Path build\python-embed.zip -DestinationPath "build\$port\python" -Force
  # let the embedded Python import the sibling modules in the parent folder
  Get-ChildItem "build\$port\python\python*._pth" | ForEach-Object { Add-Content -Path $_.FullName -Value ".." }
  Copy-Item -Recurse "build\$port" "build\$port-ffmpeg"
  New-Item -ItemType Directory -Force -Path "build\$port-ffmpeg\tools" | Out-Null
  Expand-Archive -Path build\ffmpeg-lgpl.zip -DestinationPath build\ffmpeg-extract -Force
  $ff = Get-ChildItem build\ffmpeg-extract -Recurse -Filter ffmpeg.exe | Select-Object -First 1
  if (-not $ff) { throw "ffmpeg.exe not found in the FFmpeg archive" }
  Copy-Item $ff.FullName "build\$port-ffmpeg\tools\ffmpeg.exe"
  $lic = Get-ChildItem build\ffmpeg-extract -Recurse -Filter LICENSE.txt | Select-Object -First 1
  if ($lic) { Copy-Item $lic.FullName "build\$port-ffmpeg\tools\FFMPEG_LICENSE.txt" }
  @("This bundle includes an unmodified LGPL build of FFmpeg (tools\ffmpeg.exe)",
    "used solely as an external CLI tool for optional MP4->PNG frame extraction.",
    "Source & build scripts: https://github.com/BtbN/FFmpeg-Builds",
    "Upstream FFmpeg source: https://ffmpeg.org/download.html") | Set-Content "build\$port-ffmpeg\tools\FFMPEG_NOTICE.txt" -Encoding UTF8
  foreach ($d in @($port, "$port-ffmpeg")) {
    Compress-Archive -Path "build\$d" -DestinationPath "release\$d.zip" -Force
    Write-Host "built release\$d.zip"
  }
}
Remove-Item -Recurse -Force build
