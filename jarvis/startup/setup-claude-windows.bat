@echo off
chcp 65001 >nul
title Claude Code setup - HealingTouch JARVIS
echo Checking Claude Code...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$bin = Join-Path $env:USERPROFILE '.local\bin'; $exe = Join-Path $bin 'claude.exe'; if (-not (Test-Path $exe)) { Write-Host 'Installing Claude Code...'; irm https://claude.ai/install.ps1 | iex }; $p = [Environment]::GetEnvironmentVariable('Path','User'); if (-not $p) { $p = '' }; if ($p -notlike ('*' + $bin + '*')) { [Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';' + $bin).TrimStart(';'), 'User'); Write-Host 'Added to PATH:' $bin }; if (Test-Path $exe) { & $exe --version } else { Write-Host 'claude.exe not found - send this screen to JARVIS' }"
echo.
python -c "import sys" >nul 2>nul
if errorlevel 1 (
  echo [!] Python is not installed. Install it from https://www.python.org
  echo     and tick "Add python.exe to PATH" on the first screen.
) else (
  echo  Python OK
)
echo.
echo If you see a version number above, Claude Code is ready.
echo Next: close this window, then double-click install-windows.bat
pause
