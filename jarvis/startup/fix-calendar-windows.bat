@echo off
chcp 65001 >nul
title JARVIS - Google Calendar check and fix
cd /d "%~dp0..\.."
set "PYTHONIOENCODING=utf-8"
set "PY="
python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY (py -3 -c "import sys" >nul 2>nul && set "PY=py -3")
if not defined PY (
  echo [!] Python is not installed.
  echo     Install it from https://www.python.org
  echo     and tick "Add python.exe to PATH" on the first screen, then run this again.
  pause
  exit /b 1
)
echo JARVIS: checking why Google Calendar is not connected. This takes 1-3 minutes...
echo.
%PY% jarvis\scripts\desktop_doctor.py %*
echo.
pause
