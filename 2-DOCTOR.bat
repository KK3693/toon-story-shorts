@echo off
title DOCTOR
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
echo Checking this PC (about a minute the first time)...
"%B%" -b --factory-startup --python tools\doctor.py 2>nul | findstr /v /c:"Blender quit" /c:"Read prefs" /c:"Fra:" /c:"Saved:" /c:"Time:" /c:"Color management" /c:"LTS (hash"
echo.
pause
