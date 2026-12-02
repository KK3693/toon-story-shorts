@echo off
title RENDER-TEST (first 5 seconds)
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
set "E=%~dp0episodes\hanoi"
if not exist "%E%\ep01_final.blend" (echo Run 3-BUILD-EXAMPLE.bat first. & pause & exit /b 1)
if exist "%E%\ep01_frames" for %%F in ("%E%\ep01_frames\*.jpg") do if %%~zF==0 del "%%F"
echo Rendering frames 1-150 (5 seconds). Frames appear in episodes\hanoi\ep01_frames
"%B%" -b "%E%\ep01_final.blend" -s 1 -e 150 -a
echo RENDER TEST DONE
pause
