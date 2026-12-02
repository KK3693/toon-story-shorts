@echo off
title CHECK
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
if not exist "%~dp0check" mkdir "%~dp0check"
echo Checking every .mp4 in the check folder against the measured style...
"%B%" -b --factory-startup --python tools\check.py -- "%~dp0check" 2>nul | findstr /v /c:"Blender quit" /c:"Read prefs" /c:"Fra:" /c:"Saved:" /c:"Time:" /c:"Append frame" /c:"Color management" /c:"LTS (hash"
echo.
pause
