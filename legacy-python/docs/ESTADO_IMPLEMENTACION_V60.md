# Estado de implementación — ALTIOR v60

## Implementado en esta iteración
- Extracción PDF mixta: conserva el texto seleccionable y permite aplicar OCR únicamente a páginas sin texto extraíble cuando el usuario activa esa opción.
- Límite de hasta 20 páginas que requieren OCR por importación.
- Marcador explícito de páginas OCR como «texto OCR no verificado».
- Ordenamiento de páginas extraídas por número de página.
- Pruebas para PDF mixtos y para el límite de OCR selectivo.

## Verificaciones ejecutadas
- `python -m compileall -q app.py altior tests`: aprobada.
- `python -m unittest discover -s tests -q`: **231 pruebas aprobadas**.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Las pruebas OCR emplean módulos simulados; no equivalen a una validación con PDF escaneados reales ni a pruebas nativas en macOS/Windows.

## Límites y pendientes
- La detección de páginas sin texto extraíble no garantiza que el texto existente sea completo o correcto.
- OCR puede confundir caracteres, cifras, tildes, nombres y numeración; requiere revisión humana contra la fuente oficial.
- No se verifica autenticidad, reformas ni vigencia normativa.
- Pendientes de producción: OAuth de correo, proveedor de pagos, WhatsApp Business, firma criptográfica productiva, sincronización segura desplegada, actualizador firmado y pruebas de instaladores nativos.
- Los scripts de instalación no son instaladores nativos firmados/notarizados.

**Conclusión:** v60 es una versión de desarrollo, no la versión final.
