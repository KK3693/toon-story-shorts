@echo off
rem Finds blender.exe inside tools\blender (any 4.5 portable folder). Sets B. Used by the other .bat files.
rem Optional: blender_path.txt (full path to blender.exe) and assets_path.txt (folder with models, textures, skies)
rem in the main folder, for a Blender or asset download you already have elsewhere.
set "TS_PH=%~dp0..\assets\ph"
if exist "%~dp0..\assets_path.txt" set /p TS_PH=<"%~dp0..\assets_path.txt"
set "B="
if exist "%~dp0..\blender_path.txt" set /p B=<"%~dp0..\blender_path.txt"
if defined B if not exist "%B%" set "B="
if defined B goto test
if exist "%~dp0blender" for /r "%~dp0blender" %%F in (blender.exe) do if exist "%%F" if not defined B set "B=%%F"
if defined B goto test
echo.
echo  Blender is not in the tools\blender folder yet.
echo  1. Open blender.org/download/lts/4-5
echo  2. Download "Windows - Portable (.zip)"
echo  3. Right-click the zip - Extract All - choose this folder: %~dp0blender
echo  Then double-click this file again.
echo.
pause
exit /b 1

:test
rem Smart App Control can block a brand-new Blender build (exit code 0xC0E90002).
"%B%" --version >nul 2>&1
if not "%errorlevel%"=="-1058471934" exit /b 0
echo.
echo  Windows Smart App Control blocked this Blender:
echo  %B%
echo  New Blender builds can be blocked until Windows trusts them. Fix:
echo  1. Open download.blender.org/release/Blender4.5/
echo  2. Download blender-4.5.16-windows-x64.zip and Unblock it
echo  3. Extract All into: %~dp0blender
echo  4. Delete the blocked folder, then double-click this file again.
echo.
pause
exit /b 1
