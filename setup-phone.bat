@echo off
setlocal
cd /d "%~dp0"
rem Keep pip downloads and temp files with IRIS, not on the system drive.
if not exist ".local\tmp" mkdir ".local\tmp"
set "TEMP=%~dp0.local\tmp"
set "TMP=%~dp0.local\tmp"
set "PIP_CACHE_DIR=%~dp0.local\pip-cache"
title IRIS phone setup
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m pip install --disable-pip-version-check --no-deps --only-binary=:all: --require-hashes --index-url https://pypi.org/simple -r requirements-tooling.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements-phone.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m iris.phone.setup
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Phone setup stopped. Review the message above.
pause
exit /b 1
