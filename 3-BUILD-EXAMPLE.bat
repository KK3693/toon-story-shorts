@echo off
title BUILD-EXAMPLE
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
set "E=%~dp0episodes\hanoi"
if not exist "%E%" mkdir "%E%"
set "TS_OUT=%E%"
echo Building the example episode (Hanoi rat bounty). About 2-5 minutes.
"%B%" -b --factory-startup --python tools\bl\ep01.py > "%E%\build_log.txt" 2>&1
if not exist "%E%\ep01.blend" (echo BUILD FAILED - send episodes\hanoi\build_log.txt to Claude & pause & exit /b 1)
"%B%" -b "%E%\ep01.blend" --python examples\ep01_hanoi\ep01_upgrade.py -- "%E%\ep01_final.blend" "%TS_PH%" >> "%E%\build_log.txt" 2>&1
if not exist "%E%\ep01_final.blend" (echo UPGRADE FAILED - send episodes\hanoi\build_log.txt to Claude & pause & exit /b 1)
echo BUILD DONE: episodes\hanoi\ep01_final.blend
pause
