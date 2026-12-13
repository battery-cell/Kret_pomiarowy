@echo off
setlocal EnableDelayedExpansion
title Kret Pomiarowy V4 - Investor FEA Showcase Launcher

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "SUITE=%ROOT%\Kret_Pomiarowy_V4_Full_FEA_Suite.FCStd"
set "BOOT=%ROOT%\fea_v4\boot_investor_fea.py"
set "HTML=%ROOT%\Kret_Pomiarowy_V4_Investor_Presentation.html"

echo ========================================================================
echo   Kret Pomiarowy V4 - Full Multi-Material FEA Showcase (Windows)
echo ========================================================================

set "FC_BIN="

REM 1. Optional explicit override
if defined FREECAD_BIN if exist "%FREECAD_BIN%" set "FC_BIN=%FREECAD_BIN%"

REM 2. Check PATH
if not defined FC_BIN (
    for %%P in (FreeCAD.exe freecad.exe) do (
        where %%P >nul 2>&1 && (
            for /f "delims=" %%F in ('where %%P') do if not defined FC_BIN set "FC_BIN=%%F"
        )
    )
)

REM 3. Check standard Windows FreeCAD install directories (newest version first)
if not defined FC_BIN (
    for %%B in ("%ProgramFiles%" "%LOCALAPPDATA%\Programs" "%ProgramFiles(x86)%" "C:\") do (
        if exist "%%~B" (
            for /f "delims=" %%D in ('dir /b /ad /o-n "%%~B\FreeCAD*" 2^>nul') do (
                if not defined FC_BIN (
                    if exist "%%~B\%%D\bin\freecad.exe" set "FC_BIN=%%~B\%%D\bin\freecad.exe"
                    if exist "%%~B\%%D\bin\FreeCAD.exe" set "FC_BIN=%%~B\%%D\bin\FreeCAD.exe"
                )
            )
        )
    )
)

REM 4. Check Scoop / Chocolatey paths
if not defined FC_BIN if exist "%USERPROFILE%\scoop\shims\freecad.exe" set "FC_BIN=%USERPROFILE%\scoop\shims\freecad.exe"

if defined FC_BIN (
    echo [OK] Found FreeCAD: "%FC_BIN%"
    echo [..] Launching live 3D FEA Showcase + Investor Control Panel...
    start "" "%FC_BIN%" "%SUITE%" "%BOOT%"
    exit /b 0
)

echo.
echo [INFO] FreeCAD was not detected automatically on this Windows PC.
echo        Opening the Zero-Install Interactive Investor Presentation in your browser...
if exist "%HTML%" start "" "%HTML%"
echo.
echo To view the live rotatable 3D FEA model, install FreeCAD 1.0+ from https://www.freecad.org
echo and double-click this launcher again.
pause
exit /b 0
