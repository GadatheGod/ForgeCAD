@echo off
title ForgeCAD Pro Installer
echo.
echo  ============================================
echo   FORGECAD PRO — 1-Click Installer (Windows)
echo  ============================================
echo.
python --version >nul 2>&1
if errorlevel 1 ( echo [ERROR] Python not found. Install from python.org && pause && exit /b 1 )
echo [1/4] Python found.
echo [2/4] Updating pip...
python -m pip install --upgrade pip --quiet
echo [3/4] Installing dependencies (cadquery, vtk, PyQt5)...
python -m pip install cadquery vtk PyQt5 --quiet
if errorlevel 1 ( echo [ERROR] Install failed. Check internet. && pause && exit /b 1 )
echo [4/4] Creating desktop shortcut...
set SCRIPT_DIR=%~dp0
set LAUNCHER=%SCRIPT_DIR%run_forgecad.bat
(echo @echo off & echo cd /d "%SCRIPT_DIR%" & echo python forgecad.py) > "%LAUNCHER%"
powershell -Command "$ws=New-Object -ComObject WScript.Shell;$s=$ws.CreateShortcut([Environment]::GetFolderPath('Desktop')+'\ForgeCAD Pro.lnk');$s.TargetPath='%LAUNCHER%';$s.WorkingDirectory='%SCRIPT_DIR%';$s.Description='ForgeCAD Pro';$s.Save()"
echo.
echo  ============================================
echo   Done! Desktop shortcut: ForgeCAD Pro.lnk
echo   Or run: python forgecad.py
echo  ============================================
timeout /t 2 /nobreak >nul
python "%SCRIPT_DIR%forgecad.py"
