@echo off
title ForgeCAD Installer
echo.
echo  ============================================
echo   FORGECAD - 1-Click Installer (Windows)
echo  ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.9+ from python.org
    echo         Make sure to tick "Add Python to PATH" during install.
    pause
    exit /b 1
)

echo [1/4] Python found.

:: Upgrade pip silently
echo [2/4] Updating pip...
python -m pip install --upgrade pip --quiet

:: Install dependencies
echo [3/4] Installing ForgeCAD dependencies (this may take a few minutes)...
echo        - cadquery (CAD kernel)
echo        - vtk      (3D viewer)
echo        - PyQt5    (GUI)
echo.

python -m pip install cadquery vtk PyQt5 --quiet
if errorlevel 1 (
    echo [ERROR] Dependency installation failed. Check your internet connection.
    pause
    exit /b 1
)

echo [4/4] Creating desktop shortcut...

:: Create a .bat launcher next to this script
set SCRIPT_DIR=%~dp0
set LAUNCHER=%SCRIPT_DIR%run_forgecad.bat

(
echo @echo off
echo cd /d "%SCRIPT_DIR%"
echo python forgecad.py
) > "%LAUNCHER%"

:: Create desktop shortcut via PowerShell
powershell -Command ^
  "$ws = New-Object -ComObject WScript.Shell; ^
   $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\ForgeCAD.lnk'); ^
   $s.TargetPath = '%LAUNCHER%'; ^
   $s.WorkingDirectory = '%SCRIPT_DIR%'; ^
   $s.Description = 'ForgeCAD - STEP/IGES CAD Tool'; ^
   $s.Save()"

echo.
echo  ============================================
echo   Installation complete!
echo   Desktop shortcut created: ForgeCAD.lnk
echo   Or run:  python forgecad.py
echo  ============================================
echo.
echo Launching ForgeCAD now...
timeout /t 2 /nobreak >nul
python "%SCRIPT_DIR%forgecad.py"
