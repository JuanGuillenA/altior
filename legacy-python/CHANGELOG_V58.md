# ALTIOR v58 — Biblioteca Jurídica: importación de PDF con texto

## Cambios
- Se admite importar PDF con texto seleccionable usando `pypdf`.
- La extracción conserva marcadores de página (`[Página N]`) para facilitar la revisión del origen del texto.
- Se rechazan PDF cifrados, archivos dañados, documentos que superan 1000 páginas y PDF sin texto seleccionable.
- Los PDF escaneados no se someten a OCR; el mensaje indica expresamente esa limitación.
- El selector de archivos y las instrucciones de la interfaz incluyen PDF.
- Se agregaron pruebas para extracción por página, PDF sin texto y PDF cifrados.

## Verificación
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 227 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para las pantallas cubiertas por esa prueba.

## Límites
La extracción de texto no acredita autenticidad, integridad ni vigencia normativa. La extracción de PDF puede alterar el orden de columnas, tablas, notas al pie o caracteres; hay que contrastar el resultado con el documento original. OCR y descarga/validación automática en fuentes oficiales siguen pendientes.
