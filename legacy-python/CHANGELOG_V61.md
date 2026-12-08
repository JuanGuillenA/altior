# ALTIOR v61 — Trazabilidad de archivos importados

- La importación de documentos de la Biblioteca Jurídica ahora calcula SHA-256 del archivo original y registra nombre, tamaño en bytes y fecha/hora UTC de importación en la referencia de origen de cada artículo/documento importado.
- Si se divide un documento en posibles artículos, cada registro conserva la misma referencia de procedencia y la nota de que la división es heurística.
- Se informa explícitamente que el hash permite identificar los bytes importados, pero no demuestra autenticidad, origen oficial ni vigencia normativa.
- Se agregaron pruebas para hash estable, cambio de hash al cambiar el archivo y límite de tamaño.

## Verificación
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 234 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para las pantallas que cubre ese test.

## Límites
- No es una firma digital ni una validación contra un repositorio oficial.
- No verifica vigencia normativa ni integridad jurídica del contenido.
- Las pruebas de interfaz no cubren todos los módulos ni sustituyen pruebas nativas en macOS/Windows.
