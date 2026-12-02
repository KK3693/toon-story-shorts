@echo off
title CHECK
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
if not exist "%~dp0check" mkdir "%~dp0check"
echo Checking every .mp4 in the check folder against the measured style.
echo This takes about 1-2 minutes per video. Please wait...
"%B%" -b --factory-startup --python tools\check.py -- "%~dp0check" --report "%~dp0check\report.txt" > "%~dp0check\check_log.txt" 2>&1
echo.
if exist "%~dp0check\report.txt" (type "%~dp0check\report.txt") else (echo CHECK FAILED - send check\check_log.txt to Claude)
echo.
pause
