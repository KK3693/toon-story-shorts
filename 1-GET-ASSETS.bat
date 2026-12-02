@echo off
title GET-ASSETS
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
echo Downloading the free Poly Haven files (about 175 MB). Leave this window open.
"%B%" -b --factory-startup --python tools\get_assets.py
pause
