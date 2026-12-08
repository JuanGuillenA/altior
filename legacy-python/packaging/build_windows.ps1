$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path "docs\MANUAL_USUARIO_ES.pdf")) { throw "Falta el manual PDF." }
if (-not (Test-Path ".venv-build\Scripts\python.exe")) { py -3 -m venv .venv-build }
$python = ".venv-build\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt pyinstaller
Write-Host "=== Ejecutando puerta de calidad (compilación, 278 pruebas según estado actual y controles estáticos) ==="
& $python tools/pre_release_check.py
if ($LASTEXITCODE -ne 0) { throw "Falló la puerta de calidad. No se generará el paquete." }
& $python -m PyInstaller --clean --noconfirm ALTIOR.spec
if (-not (Test-Path "dist\ALTIOR.exe")) { throw "PyInstaller no produjo dist\ALTIOR.exe" }
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($compiler) {
  & $compiler.Source "packaging\ALTIOR_windows.iss"
  if ($LASTEXITCODE -ne 0) { throw "Falló Inno Setup." }
  Write-Host "Instalador generado en dist\installer. Firma Authenticode y pruebas limpias siguen pendientes."
} else {
  Write-Host "Ejecutable generado en dist\ALTIOR.exe. Instala Inno Setup para generar el instalador EXE."
}
