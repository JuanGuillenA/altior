# ALTIOR RC5 — Registro de cambios

## Bloque: autorización de gestión documental
- Se añadió contexto de sesión (`actor_id`, `role`) al servicio documental.
- Se aplican permisos `documents.read` a la consulta de documentos y escritos, apertura de rutas, verificación de integridad e historial de versiones.
- Se aplican permisos `documents.write` a la importación, archivo/restauración y creación/edición de documentos y escritos.
- La aplicación propaga el usuario y rol autenticados al servicio documental tanto al inicio como después de desbloquear una sesión inactiva.
- Se añadieron pruebas para impedir lectura documental al rol Contabilidad, impedir modificaciones al rol Solo lectura y denegar roles desconocidos.

## Verificaciones
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 254 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_rc2.py`: aprobado; los 26 módulos se renderizan en entorno temporal.

## Limitaciones
- Las pruebas cubren los permisos del servicio documental, no la autorización integral de todos los servicios auxiliares.
- El almacenamiento documental no está cifrado en reposo por esta modificación.
- RC5 no es una versión comercial ni está autorizada para datos reales confidenciales.
