@echo off
chcp 65001 >nul
title JARVIS - HealingTouch
rem Wait for login to settle, then wait until claude.ai answers (max about 2 minutes)
echo JARVIS: waiting for the network...
timeout /t 20 /nobreak >nul
set /a TRIES=0
:waitnet
curl -s -o nul -m 5 https://claude.ai >nul 2>nul
if not errorlevel 1 goto netok
set /a TRIES+=1
if %TRIES% GEQ 20 goto netok
timeout /t 5 /nobreak >nul
goto waitnet
:netok
cd /d "%~dp0..\.."
rem Find claude even if it is not on PATH yet
set "CLAUDE=claude"
where claude >nul 2>nul || set "CLAUDE=%USERPROFILE%\.local\bin\claude.exe"
rem Calendar read tools are allowed here too, so the report works even before the folder is trusted
set "CAL=mcp__claude_ai_Google_Calendar__list_calendars,mcp__claude_ai_Google_Calendar__list_events,mcp__claude_ai_Google_Calendar__search_events,mcp__claude_ai_Google_Calendar__get_event"
"%CLAUDE%" "/jarvis" --allowedTools "%CAL%"
