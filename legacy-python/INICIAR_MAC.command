#!/bin/bash
set -euo pipefail
TARGET="$HOME/Applications/ALTIOR-RC-integrada"
if [ ! -x "$TARGET/.venv/bin/python" ]; then
  echo "Primero ejecuta INSTALAR_MAC.command desde la carpeta del paquete."
  read -r -p "Pulsa Enter para cerrar..."; exit 1
fi
cd "$TARGET"
export ALTIOR_REQUIRE_OS_KEYRING=1
exec "$TARGET/.venv/bin/python" "$TARGET/app.py"
