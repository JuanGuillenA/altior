#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
echo "ALTIOR RC14 CORREGIDA — comprobación y compilación para macOS"
echo "No cierres esta ventana mientras trabaja."
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: este instalador debe compilarse en un Mac real."
  read -r -p "Pulsa Enter para cerrar..."
  exit 2
fi
bash packaging/build_macos.sh
status=$?
if [[ $status -eq 0 ]]; then
  echo "Proceso terminado. Revisa la carpeta dist."
else
  echo "El proceso se detuvo por un error; revisa el mensaje anterior."
fi
read -r -p "Pulsa Enter para cerrar..."
exit "$status"
