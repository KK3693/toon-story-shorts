@echo off
title RENDER-ALL (safe to close and run again)
cd /d "%~dp0"
call tools\find_blender.bat || exit /b 1
set "E=%~dp0episodes\hanoi"
if not exist "%E%\ep01_final.blend" (echo Run 3-BUILD-EXAMPLE.bat first. & pause & exit /b 1)
if exist "%E%\ep01_frames" for %%F in ("%E%\ep01_frames\*.jpg") do if %%~zF==0 del "%%F"
echo Rendering all 1991 frames. Keep the PC awake. Finished frames are skipped if you run this again.
"%B%" -b "%E%\ep01_final.blend" -a
echo RENDER FINISHED
pause
