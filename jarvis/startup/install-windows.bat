@echo off
chcp 65001 >nul
set "TARGET=%~dp0start-jarvis-windows.bat"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
where claude >nul 2>nul
if errorlevel 1 (
  if not exist "%USERPROFILE%\.local\bin\claude.exe" (
    echo [!] Claude Code is not installed yet.
    echo     Open PowerShell and run:  irm https://claude.ai/install.ps1 ^| iex
    pause
    exit /b 1
  )
  echo  Claude Code found in %USERPROFILE%\.local\bin
)
rem chcp first so a Korean folder name is read correctly at login
> "%STARTUP%\JARVIS.bat" echo @chcp 65001 ^>nul
>> "%STARTUP%\JARVIS.bat" echo @call "%TARGET%"
echo.
echo  OK! JARVIS will start automatically every time you log in to Windows.
echo  (registered: %STARTUP%\JARVIS.bat)
echo  To test now, double-click start-jarvis-windows.bat
echo  To remove, run uninstall-windows.bat
echo.
pause
