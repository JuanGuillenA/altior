#!/usr/bin/env bash
set -euo pipefail
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Debes ejecutar este script en un Mac real; macOS no se compila de forma fiable desde Linux/Windows." >&2; exit 2
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x .venv-build/bin/python ]]; then
  python3 -m venv .venv-build
fi
.venv-build/bin/python -m pip install --upgrade pip
.venv-build/bin/python -m pip install -r requirements.txt pyinstaller

echo "=== Ejecutando comprobaciones previas y suite automatizada ==="
.venv-build/bin/python tools/pre_release_check.py

echo "=== Compilando aplicación macOS ==="
.venv-build/bin/python -m PyInstaller --clean --noconfirm packaging/ALTIOR_mac.spec
APP="$ROOT/dist/ALTIOR.app"
test -d "$APP"
# Ad-hoc signature permits local testing only; public distribution requires Developer ID + notarization.
codesign --force --deep --sign - "$APP" || true
if command -v hdiutil >/dev/null 2>&1; then
  hdiutil create -volname "ALTIOR" -srcfolder "$APP" -ov -format UDZO "$ROOT/dist/ALTIOR-RC14-CORREGIDA-macOS.dmg"
  echo "DMG local de prueba: dist/ALTIOR-RC14-CORREGIDA-macOS.dmg"
fi
echo "Aplicación creada: dist/ALTIOR.app"
echo "Distribución pública pendiente: firma Developer ID, notarización Apple y pruebas en equipos limpios. Esta compilación es para pruebas locales."
