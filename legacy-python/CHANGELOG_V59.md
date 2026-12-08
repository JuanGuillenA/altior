# ALTIOR v59 — OCR opcional para PDF escaneados

## Cambios
- La importación jurídica ofrece una opción explícita para intentar OCR en PDF sin texto seleccionable.
- El OCR opcional usa `pdf2image` y `pytesseract`, con Tesseract OCR (idiomas `spa` y `eng`) y Poppler instalados por separado en el sistema.
- Límite conservador de 20 páginas por importación OCR; no se acepta un límite configurable fuera de 1–20 páginas.
- Cada página reconocida queda marcada como texto OCR no verificado para distinguirla del texto nativo del PDF.
- Si faltan dependencias, idiomas o herramientas del sistema, se muestra un error orientativo; no se afirma que OCR se haya realizado.
- El OCR no certifica autenticidad, vigencia ni fidelidad jurídica. Revisar siempre números, nombres, artículos y texto frente a la publicación oficial.

## Pruebas
- Compilación: aprobada.
- `python -m unittest discover -s tests -q`: 229 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobada para las pantallas cubiertas por esa prueba.

## Límites
- OCR no se instala automáticamente; requiere dependencias Python opcionales y programas del sistema.
- El idioma de OCR configurado es `spa+eng`; se necesita que ambos modelos de idioma estén disponibles.
- La prueba OCR automatizada usa dependencias simuladas y no reemplaza una prueba manual con escáneres reales en macOS/Windows.
- ALTIOR sigue siendo una versión de desarrollo, no una versión final de producción.
