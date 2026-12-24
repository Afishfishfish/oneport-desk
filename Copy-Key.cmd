@echo off
setlocal
title OnePort Desk - copy
set "PY=%LOCALAPPDATA%\OnePortDesk\runtime\Scripts\python.exe"
if not exist "%PY%" (
  echo Run Install.cmd first.
  pause
  exit /b 1
)
"%PY%" -I -X utf8 "%~dp0app" copy
pause
