# Estado de implementación — ALTIOR v58

## Implementado en esta iteración
- La biblioteca jurídica admite importar PDF con texto seleccionable además de TXT, Markdown, HTML y DOCX.
- La extracción de PDF conserva etiquetas de página para orientar la revisión manual.
- Se rechazan PDF cifrados, documentos con más de 1000 páginas, PDF dañados y PDF sin texto seleccionable.
- La interfaz informa que los PDF escaneados requieren OCR, que no está implementado.
- El texto importado sigue asociado a una fuente normativa y los artículos/documentos importados permanecen pendientes de verificación.

## Verificaciones ejecutadas
- Compilación Python: aprobada.
- Suite automatizada: 227 pruebas aprobadas.
- Prueba de humo de interfaz existente: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- La prueba de humo no cubre todas las pantallas ni equivale a una aceptación funcional integral.

## Límites y pendientes
- No hay OCR de PDF escaneados.
- La extracción PDF no garantiza fidelidad de tablas, columnas, notas al pie, numeración o formato.
- No se verifica automáticamente la autenticidad, versión, reformas o vigencia de una norma en fuentes oficiales.
- Siguen pendientes varias integraciones productivas, despliegue de servidor y pruebas de seguridad independientes.
- Los scripts de instalación no constituyen instaladores nativos firmados/notarizados.

**Advertencia:** no usar el texto extraído como única fuente para escritos, cómputos de plazos o decisiones jurídicas. Contrastar con la publicación oficial y revisar el documento original.
