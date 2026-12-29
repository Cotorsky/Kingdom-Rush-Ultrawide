@echo off
setlocal
cd /d "%~dp0"
python -c "import sys; sys.exit(sys.version_info[:2] < (3,11))" >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 or newer is required. Tested with Python 3.13 x64.
  pause
  exit /b 1
)
echo Kingdom Rush - Ultrawide and Controller
echo Close all selected games. This will change game EXE files.
echo.
echo 1. Classic
echo 2. Frontiers
echo 3. Origins
echo 4. Vengeance
echo 5. Alliance
echo 6. All detected games
choice /c 123456Q /m "Select a game or Q to quit"
if errorlevel 7 exit /b
if errorlevel 6 (set "sel=") else if errorlevel 5 (set "sel=--game alliance") else if errorlevel 4 (set "sel=--game vengeance") else if errorlevel 3 (set "sel=--game origins") else if errorlevel 2 (set "sel=--game frontiers") else (set "sel=--game classic")
echo.
echo 1. Status only
echo 2. Ultrawide only
echo 3. Controller only
echo 4. Both
echo 5. Restore original
echo Vengeance controller support requires additional tools. See README.
choice /c 12345Q /m "Select a profile or Q to quit"
if errorlevel 6 exit /b
if errorlevel 5 (set "cmd=restore") else if errorlevel 4 (set "cmd=install --ultrawide --controller") else if errorlevel 3 (set "cmd=install --controller") else if errorlevel 2 (set "cmd=install --ultrawide") else (set "cmd=status")
python -B patch.py %cmd% %sel%
set "result=%errorlevel%"
pause
exit /b %result%
