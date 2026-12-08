@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Falta Python 3.10 o posterior con Tkinter.
  echo Descarga oficial: https://www.python.org/downloads/windows/
  echo Marca "Add Python to PATH" durante la instalacion.
  pause
  exit /b 1
)
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 (
  echo La version de Python debe ser 3.10 o posterior.
  pause
  exit /b 1
)
if not exist .venv py -3 -m venv .venv
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
echo.
echo Instalacion local de pruebas ALTIOR RC integrada 0.68.0-rc14 completada.
echo Ejecuta INICIAR_WINDOWS.bat para abrir el programa.
echo No usar todavia con datos juridicos sensibles.
pause
exit /b 0
:error
echo La instalacion fallo. Copia el error para diagnostico.
pause
exit /b 1
