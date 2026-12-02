@echo off
rem Finds blender.exe inside tools\blender (any 4.5 portable folder). Sets B. Used by the other .bat files.
rem Optional: blender_path.txt (full path to blender.exe) and assets_path.txt (folder with models, textures, skies)
rem in the main folder, for a Blender or asset download you already have elsewhere.
set "TS_PH=%~dp0..\assets\ph"
if exist "%~dp0..\assets_path.txt" set /p TS_PH=<"%~dp0..\assets_path.txt"
set "B="
if exist "%~dp0..\blender_path.txt" set /p B=<"%~dp0..\blender_path.txt"
if defined B if not exist "%B%" set "B="
if defined B exit /b 0
if exist "%~dp0blender" for /r "%~dp0blender" %%F in (blender.exe) do if exist "%%F" if not defined B set "B=%%F"
if defined B exit /b 0
echo.
echo  Blender is not in the tools\blender folder yet.
echo  1. Open blender.org/download/lts/4-5
echo  2. Download "Windows - Portable (.zip)"
echo  3. Right-click the zip - Extract All - choose this folder: %~dp0blender
echo  Then double-click this file again.
echo.
pause
exit /b 1
