# ALTIOR RC6 — Registro de cambios

Fecha: 23 de octubre de 2026

## Cambios funcionales
- Se incorporó estado de sesión (actor y rol) a los servicios de correo y WhatsApp.
- Se añadieron controles de autorización en la capa de servicios para lectura, creación de borradores, registro de mensajes, archivado y envío SMTP explícito.
- La aplicación asigna el actor y rol autenticados a correo y WhatsApp al iniciar sesión y al recuperar una sesión bloqueada por inactividad.
- Se agregaron pruebas que verifican denegación de operaciones a roles sin permisos y lectura conforme a la matriz de roles existente.
- Se actualizó la etiqueta de versión de desarrollo a 0.66.0-rc6.

## Pruebas ejecutadas
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 258 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para las pantallas que cubre ese smoke test.

## Limitaciones
Esta candidata no es una versión comercial final. Los servicios que no tienen rol asignado mantienen un modo de compatibilidad para mantenimiento/pruebas; cada servicio auxiliar restante debe revisarse y la autorización debe cerrarse de forma uniforme. Correo sigue siendo un flujo local/SMTP explícito, no una integración OAuth/IMAP completa. WhatsApp sigue preparando enlaces y no envía por la API oficial de WhatsApp Business. No se han realizado auditoría independiente, prueba de penetración ni validación de integraciones con credenciales productivas.
