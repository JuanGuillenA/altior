# ALTIOR RC8 — Registro de cambios

## Protección de respaldos y restauraciones

- El archivo de respaldo integral se crea con permisos POSIX restrictivos (`0600`) antes de publicarse mediante reemplazo atómico.
- La restauración crea el directorio destino con permisos `0700` y los archivos restaurados con `0600` en sistemas POSIX.
- Las carpetas internas de la restauración se restringen a `0700`; se evita depender exclusivamente del `umask` del usuario.
- Se conserva la política de restaurar solo a un directorio nuevo, validar el formato autenticado, verificar el manifiesto SHA-256 y comprobar la integridad de SQLite.
- Se agregó una prueba automatizada para permisos de respaldo, base de datos, documentos y carpetas restauradas.

## Validaciones ejecutadas

- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest tests.test_full_backups -v`: 6 pruebas aprobadas.
- `python -m unittest discover -s tests -q`: 264 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Límites conocidos

Esta modificación endurece permisos locales en sistemas POSIX, pero no cifra los archivos documentales normales en reposo ni sustituye ACL equivalentes en Windows, auditoría independiente o pruebas de instalación en todos los sistemas destino. La prueba visual cubre solo las pantallas enumeradas.
