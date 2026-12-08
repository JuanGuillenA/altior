#!/bin/bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="$HOME/Applications/ALTIOR-RC-integrada"
mkdir -p "$HOME/Applications"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Falta Python 3.10 o posterior. Instálalo desde https://www.python.org/downloads/macos/ y vuelve a ejecutar este archivo."
  read -r -p "Pulsa Enter para cerrar..."; exit 1
fi
python3 - <<'PYVER' || { echo "Se requiere Python 3.10 o posterior."; read -r -p "Pulsa Enter para cerrar..."; exit 1; }
import sys
raise SystemExit(0 if sys.version_info >= (3,10) else 1)
PYVER
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  echo "Este Python no incluye Tkinter. Instala Python oficial para macOS y vuelve a intentarlo."
  read -r -p "Pulsa Enter para cerrar..."; exit 1
fi
if [ -d "$TARGET" ]; then
  BACKUP="$TARGET.backup-$(date +%Y%m%d-%H%M%S)"
  mv "$TARGET" "$BACKUP"
  echo "Se conservó la instalación anterior en: $BACKUP"
fi
mkdir -p "$TARGET"
/usr/bin/ditto "$HERE" "$TARGET"
cd "$TARGET"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
cat > "$HOME/Applications/ALTIOR-RC-integrada.command" <<LAUNCH
#!/bin/bash
cd "$TARGET"
exec "$TARGET/.venv/bin/python" "$TARGET/app.py"
LAUNCH
chmod +x "$HOME/Applications/ALTIOR-RC-integrada.command"
echo
echo "Instalación local completada."
echo "Para iniciar: abre ~/Applications/ALTIOR-RC-integrada.command"
echo "Esta instalación no es una app firmada/notarizada y no debe usarse con datos sensibles."
read -r -p "Pulsa Enter para cerrar..."
