@echo off
chcp 65001 >nul
set "TARGET=%~dp0start-jarvis-windows.bat"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
where claude >nul 2>nul
if errorlevel 1 (
  echo [!] Claude Code is not installed yet. Install it first: https://claude.com/claude-code
  pause
  exit /b 1
)
> "%STARTUP%\JARVIS.bat" echo @call "%TARGET%"
echo.
echo  OK! JARVIS will start automatically every time you log in to Windows.
echo  (registered: %STARTUP%\JARVIS.bat)
echo  To test now, double-click start-jarvis-windows.bat
echo  To remove, run uninstall-windows.bat
echo.
pause
