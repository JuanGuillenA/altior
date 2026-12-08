# Estado de implementación — ALTIOR v57

## Implementado en esta iteración
- Importación local TXT, Markdown, HTML y DOCX vinculada a una fuente normativa registrada.
- Detección heurística de encabezados explícitos de artículos; cuando hay al menos dos números distintos, guarda segmentos separados para la búsqueda local.
- Si no se detecta una estructura clara, mantiene el documento completo como registro único.
- Los artículos importados quedan como «Pendiente de verificación».

## Verificación
- Pruebas unitarias para formatos admitidos, HTML, DOCX, archivos ausentes/vacíos, formato no soportado, segmentación de artículos y casos ambiguos.
- Pendiente registrar aquí los resultados completos de la suite automatizada y la prueba de interfaz de esta versión.

## Pendiente
- Importación de PDF con texto y OCR de escaneos.
- Revisión visual/semántica de artículos importados, estructura jerárquica, notas y disposiciones transitorias.
- Descarga de fuentes oficiales y verificación de reformas/vigencia.
- Integraciones productivas OAuth, pagos, WhatsApp Business, firma electrónica, sincronización remota y actualizador firmado.
- Instaladores nativos firmados/notarizados.

**Advertencia:** la segmentación automática puede equivocarse. Revisa el documento contra una fuente oficial antes de usarlo en escritos, cálculos de plazos o asesoría jurídica. No usar como única fuente para casos reales.
