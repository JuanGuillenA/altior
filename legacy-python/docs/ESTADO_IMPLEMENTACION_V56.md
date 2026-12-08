# Estado de implementación — ALTIOR v57

## Implementado en esta iteración
- Importación de texto local a Biblioteca Jurídica desde TXT, Markdown, HTML y DOCX.
- Vinculación con una fuente normativa registrada.
- Texto importado disponible mediante la búsqueda local existente.
- Validaciones de tipo, tamaño, archivo ausente y documento vacío.
- Etiquetado inicial como «Pendiente de verificación» y aviso para revisar vigencia y fuente.

## Verificado
- Pruebas unitarias para TXT, HTML, DOCX, formato no soportado y archivo ausente/vacío.
- Compilación de módulos Python.
- Suite automatizada completa y prueba de humo de interfaz (ver `RESULTADOS_PRUEBAS_V57.txt`).

## Pendiente
- Importación de PDF con texto y OCR de PDF escaneados.
- Separación automática por artículos y estructura jerárquica.
- Descarga autorizada de fuentes oficiales y actualización de versiones.
- Validación humana/automatizada de vigencia legal, búsqueda semántica y citación avanzada.
- Integraciones productivas OAuth, pagos, WhatsApp Business, firma electrónica, sincronización remota y actualizador firmado.
- Instaladores nativos firmados/notarizados para cada sistema operativo.

**Advertencia:** la importación solo extrae y almacena texto; no verifica la validez jurídica de una norma. No usar como única fuente para decidir plazos o asesorar casos reales.
