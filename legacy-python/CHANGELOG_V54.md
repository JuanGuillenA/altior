# ALTIOR v54 — Asistente de vinculación de correo

## Implementado en esta iteración
- Se añadió el botón «Vincular correo» en el módulo Correo.
- Asistente con selección de Gmail/Google Workspace, Outlook/Microsoft 365 o SMTP personalizado.
- Valores SMTP predeterminados para Gmail y Microsoft 365, editables por el usuario.
- Enlaces a la ayuda del proveedor para revisar los requisitos de autenticación.
- Prueba de autenticación SMTP con TLS; las credenciales se solicitan para la prueba y no se guardan.
- Mensajes claros de éxito/error y advertencia de que SMTP no equivale a sincronizar la bandeja entrante mediante OAuth/IMAP.
- Actualización de los scripts de instalación para que utilicen rutas y nombres v54.

## Verificación
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 215 pruebas aprobadas.

## Límites
Este asistente comprueba autenticación SMTP, no realiza OAuth ni sincronización automática de la bandeja de entrada. No hay aún un backend de producción ni deben usarse datos jurídicos confidenciales en esta versión de desarrollo.
