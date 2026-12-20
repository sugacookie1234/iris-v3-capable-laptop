@echo off
setlocal
cd /d "%~dp0"
title IRIS (Claude Code edition)
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.bat first.
  pause
  exit /b 1
)
rem Same IRIS data and window, with Claude Code as the brain. The original start-iris.bat is unchanged.
start "" ".venv\Scripts\pythonw.exe" -m iris.claude_edition
