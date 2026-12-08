# ALTIOR v57 — Separación heurística de artículos al importar

## Cambios
- Al importar un TXT, Markdown, HTML o DOCX, ALTIOR intenta reconocer encabezados de artículos explícitos como «Artículo 1.» y «Art. 2.-».
- Si identifica al menos dos números distintos con una estructura clara, crea registros de búsqueda separados por posible artículo y conserva el encabezado y el texto de cada segmento.
- Si la estructura es ambigua o solo encuentra un artículo, conserva el documento completo en un registro, para evitar fragmentación especulativa.
- Cada segmento importado queda como «Pendiente de verificación» y anota que la separación fue heurística.
- Se agregaron pruebas para detección, contenido y comportamiento conservador ante estructura ambigua.

## Límites conocidos
- La detección es heurística: puede interpretar mal formatos jurídicos atípicos, disposiciones transitorias, artículos innumerados, tablas o encabezados multilínea. Debe revisarse el resultado antes de citar.
- No se agregó soporte PDF/OCR, descarga de fuentes oficiales, ni comprobación automática de vigencia.
- Esta versión sigue siendo prototipo local; no constituye una aplicación lista para producción.
