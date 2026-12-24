@echo off
setlocal
title OnePort Desk - Install
set "VENV=%LOCALAPPDATA%\OnePortDesk\runtime"
set "PY=%VENV%\Scripts\python.exe"
if not exist "%~dp0app\__main__.py" (
  echo Extract the full ZIP first.
  goto fail
)
call :finduv
if not defined UVBIN (
  where winget.exe >nul 2>&1
  if errorlevel 1 goto missing
  echo Installing uv via WinGet...
  winget.exe install --id astral-sh.uv --exact --source winget
  call :finduv
)
if not defined UVBIN goto missing
if not exist "%PY%" (
  "%UVBIN%" venv --python 3.12 "%VENV%" || goto fail
)
"%UVBIN%" pip install --python "%PY%" -r "%~dp0requirements.txt" || goto fail
"%PY%" -I -X utf8 "%~dp0app" init
if errorlevel 1 goto fail
exit /b 0
:finduv
set "UVBIN="
for %%I in (uv.exe) do set "UVBIN=%%~$PATH:I"
if not defined UVBIN if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UVBIN=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UVBIN if exist "%USERPROFILE%\.local\bin\uv.exe" set "UVBIN=%USERPROFILE%\.local\bin\uv.exe"
exit /b 0
:missing
echo Install uv from https://docs.astral.sh/uv/ and reopen this file.
:fail
echo Setup stopped. Check the message above.
pause
exit /b 1
