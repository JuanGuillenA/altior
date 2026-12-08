@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Primero ejecuta INSTALAR_WINDOWS.bat.
  pause
  exit /b 1
)
set ALTIOR_REQUIRE_OS_KEYRING=1
.venv\Scripts\python.exe app.py
if errorlevel 1 pause
