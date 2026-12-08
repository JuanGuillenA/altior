# Estado de implementación — ALTIOR v62

## Implementado en esta iteración
- Endurecimiento de la importación DOCX: máximo 50 MiB de contenido descomprimido y máximo 20 MiB para `word/document.xml`.
- Validación de presencia única del documento XML principal y rechazo de la entrada marcada como cifrada.
- Lectura limitada del XML para no materializar contenido por encima del límite configurado.
- Pruebas de regresión para un DOCX con contenido descomprimido excesivo y para un paquete que no contiene `word/document.xml`.

## Verificaciones ejecutadas
- `python -m compileall -q app.py altior tests`: aprobada.
- `python -m unittest discover -s tests -q`: 236 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Limitaciones
- Estos controles no equivalen a una auditoría de seguridad completa ni certifican todos los formatos de entrada.
- Continúan pendientes OCR con documentos reales en sistemas objetivo, verificación de vigencia normativa, OAuth de correo, proveedor de pagos, WhatsApp Business, firma criptográfica productiva, sincronización segura desplegada, actualizador firmado y pruebas de instaladores nativos.
- Los scripts de instalación no son instaladores nativos firmados/notarizados.

**Conclusión: v62 es una versión de desarrollo; no es la versión final.**
