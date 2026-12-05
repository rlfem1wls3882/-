@echo off
chcp 65001 >nul
title JARVIS - HealingTouch
rem Wait for Wi-Fi and login after boot
echo JARVIS: waiting 45 seconds for the network...
timeout /t 45 /nobreak >nul
cd /d "%~dp0..\.."
claude "/jarvis"
