# ALTIOR RC7 — Registro de cambios

## Objetivo
Endurecer el comportamiento de autorización de servicios protegidos cuando la aplicación de escritorio está en ejecución, y corregir el control de preliberación para que verifique la versión y ejecute la prueba visual existente en vez de comparar con etiquetas antiguas.

## Cambios
- Se añade `session_required` a los servicios principales, documentos, correo y WhatsApp.
- En modo aplicación, las operaciones decoradas con permisos se deniegan si no existe una sesión autenticada.
- Se conserva el modo sin sesión para pruebas aisladas y tareas explícitas de mantenimiento; no debe utilizarse como configuración de producción.
- Se añaden cinco pruebas de regresión para el comportamiento fail-closed.
- Se actualiza la versión de la aplicación e instalador de escritorio a `0.67.0-rc7`.
- Se corrige `tools/release_gate.py` para verificar la versión actual y ejecutar `tools/smoke_ui_v52.py`.

## Validación ejecutada
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 263 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado; cubre Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Auditoría de preliberación: resultados consignados en `RESULTADO_PRELIBERACION_RC7.txt`.

## Límites
Esto no certifica todos los servicios auxiliares, aislamiento multiempresa integral, cifrado en reposo, sincronización de producción, integraciones externas ni instaladores nativos firmados. RC7 no está aprobada para uso comercial ni para expedientes reales.
