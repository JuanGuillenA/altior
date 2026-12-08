# Estado de implementación — ALTIOR v61

## Implementado en esta iteración
- En cada importación desde la Biblioteca Jurídica se calcula SHA-256 del archivo de origen.
- La referencia guardada con cada registro importado incluye nombre de archivo, tamaño en bytes, digest SHA-256 y marca temporal UTC.
- Los artículos detectados mediante división automática conservan la referencia de procedencia y se identifican como una división heurística.
- El mensaje de procedencia aclara que el hash identifica el archivo, pero no prueba autenticidad ni vigencia.

## Verificaciones ejecutadas
- `python -m compileall -q app.py altior tests`: aprobada.
- `python -m unittest discover -s tests -q`: 234 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Limitaciones
- El hash no equivale a firma electrónica, sello de tiempo certificado ni verificación contra fuente oficial.
- La marca UTC registra cuándo se importó localmente; no autentica el archivo ni demuestra cuándo se publicó.
- Continúan pendientes OCR con documentos reales en sistemas objetivo, verificación de vigencia normativa, OAuth de correo, proveedor de pagos, WhatsApp Business, firma criptográfica productiva, sincronización segura desplegada, actualizador firmado y pruebas de instaladores nativos.
- Los scripts de instalación no son instaladores nativos firmados/notarizados.

**Conclusión: v61 es una versión de desarrollo; no es la versión final.**
