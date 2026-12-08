# ALTIOR v56 — Biblioteca Jurídica: importación de texto

## Cambios
- Añadida la importación de documentos locales TXT, Markdown, HTML y DOCX en la Biblioteca Jurídica.
- El texto extraído se guarda como un registro documental vinculado a una fuente normativa existente y queda disponible en la búsqueda local de artículos.
- Validación de formato, existencia, límite de 15 MB, contenido vacío y máximo de 2 millones de caracteres extraídos.
- El importador HTML elimina bloques `script` y `style` antes de limpiar etiquetas.
- El registro queda marcado como **Pendiente de verificación**. La importación no certifica fuente, vigencia ni autenticidad.
- Mensaje explícito de que los PDF escaneados/OCR no están soportados en esta versión.

## Límites
- No descarga normas desde Internet, no verifica automáticamente vigencia ni reforma, no realiza OCR, y no garantiza conservar estructura jurídica, tablas, notas al pie o formato original de DOCX.
- El documento importado se guarda como un único registro, no se separa automáticamente por artículos.
- Continúa siendo una versión de desarrollo local; las integraciones externas y la seguridad de producción siguen pendientes.
