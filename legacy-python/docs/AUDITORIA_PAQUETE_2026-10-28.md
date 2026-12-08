# Auditoría inicial del paquete ALTIOR — 2026-10-28

## Paquete revisado
- Archivo de entrada: `project 2.zip`.
- Integridad ZIP: correcta.
- Archivos de proyecto extraídos (sin metadatos `__MACOSX`): 263.
- Versión que declara la aplicación: `0.68.0-rc14`.
- El repositorio también contiene changelogs y resultados históricos de V52–V64. Esos números son iteraciones de desarrollo y no sustituyen al identificador de versión de la aplicación.

## Cambios de mantenimiento aplicados
- Se añadieron `openpyxl` y `reportlab` a `requirements.txt`, porque las funciones de exportación XLSX/PDF los importan y los errores de la máquina de desarrollo mostraron que no estaban instalados.
- Se alineó la versión del instalador Inno Setup con la candidata de escritorio `0.68.0-rc14`.
- Se actualizó la guía de compilación para aclarar la distinción entre versión de candidata y changelogs de desarrollo.
- Se cambió el verificador previo para informar la versión declarada en `app.py`, en lugar de mostrar una versión histórica fija.

## Verificaciones realizadas en el entorno de revisión
- `compileall` para `app.py`, `altior` y `tests`: correcto.
- `python -m unittest discover -s tests -q`: 278 pruebas ejecutadas; todas aprobadas.
- Nota: el entorno de revisión emite una advertencia de inicialización de una herramienta de hojas de cálculo ajena al proyecto; no impidió que la suite de ALTIOR terminara con código de salida 0.

## Bloqueos que siguen abiertos antes de una liberación comercial
1. Compilar y probar el paquete macOS en un Mac real; firma Developer ID y notarización de Apple pendientes.
2. Compilar y probar el instalador de Windows en Windows limpio; firma Authenticode pendiente.
3. Probar instalación, actualización, desinstalación, migración, respaldo y restauración en equipos de destino.
4. No se han entregado aplicaciones nativas Android/iOS en este paquete.
5. No se ha desplegado ni probado en producción el servidor de sincronización multi-dispositivo; la sincronización integral de todas las entidades requiere validación.
6. OAuth/correo, SATJE, WhatsApp Business, SRI/facturación y firma electrónica no están confirmados como integraciones productivas; requieren credenciales autorizadas y pruebas de extremo a extremo.
7. Falta auditoría independiente de seguridad/privacidad y validación de recuperación con datos de prueba representativos.
8. La suite automatizada no reemplaza pruebas manuales de aceptación ni autoriza utilizar esta candidata con expedientes reales.

## Decisión
Esta revisión no declara ALTIOR listo para comercialización. Los cambios de mantenimiento anteriores son preparatorios. Los instaladores finales deben generarse y probarse en sus sistemas operativos de destino y solo después de cerrar los bloqueos pertinentes.
