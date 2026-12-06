@echo off
chcp 65001 >nul
title JARVIS - HealingTouch
rem Wait for Wi-Fi and login after boot
echo JARVIS: waiting 45 seconds for the network...
timeout /t 45 /nobreak >nul
cd /d "%~dp0..\.."
rem Find claude even if it is not on PATH yet
set "CLAUDE=claude"
where claude >nul 2>nul || set "CLAUDE=%USERPROFILE%\.local\bin\claude.exe"
"%CLAUDE%" "/jarvis"
