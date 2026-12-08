# ALTIOR RC4 — Registro de cambios

Fecha: 22 de octubre de 2026

## Cambios incorporados

- Añadido contexto de autorización en `AltiorService`, asociado al usuario y rol autenticados.
- Aplicados controles de permiso en las operaciones principales de clientes, expedientes, agenda, honorarios, fondos de terceros, contabilidad, biblioteca jurídica y cálculos de plazos.
- La consulta del resumen contable global requiere `finance.summary`; el rol Contabilidad puede registrar y consultar movimientos ordinarios sin consultar ese resumen.
- La aplicación vincula la sesión autenticada al servicio principal al iniciar sesión y después del bloqueo por inactividad.
- Añadidas pruebas de autorización por rol y casos de denegación.
- Actualizadas las etiquetas de la candidata y los controles de consistencia.

## Pruebas ejecutadas

- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 251 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para las pantallas cubiertas por ese smoke test.
- `python tools/release_gate.py`: se ejecuta por separado y reporta explícitamente los bloqueos de producción.

## Límites conocidos

- Las comprobaciones de autorización nuevas cubren el servicio principal; no certifican el control de acceso de extremo a extremo de todos los servicios auxiliares o integraciones.
- El modo sin rol en `AltiorService` se conserva para mantenimiento, migraciones y pruebas existentes. No debe considerarse un contexto de usuario autenticado.
- La matriz de roles es una política inicial que requiere revisión por la firma y pruebas de seguridad independientes.
- Esta entrega no cifra documentos ordinarios en reposo ni acredita integraciones externas reales.
- No es una versión comercial final ni un instalador nativo firmado.
