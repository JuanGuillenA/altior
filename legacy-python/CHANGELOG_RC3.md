# ALTIOR RC3 — endurecimiento documental local

Fecha: 22 de octubre de 2026.

## Cambios implementados
- Los directorios locales de documentos de la firma y sus carpetas de cliente/expediente intentan limitar permisos POSIX a propietario (`0700`).
- Los archivos documentales copiados intentan limitar permisos POSIX a propietario (`0600`). En sistemas donde `chmod` no represente controles ACL completos, esto no se considera garantía de seguridad.
- Si falla el registro documental o su auditoría después de copiar el archivo, el servicio intenta retirar el binario huérfano para evitar dejar un archivo sin metadatos.
- La importación de archivos sincronizados también aplica el modo restrictivo al archivo local.
- Se añadieron pruebas para permisos POSIX y limpieza del archivo cuando falla la operación.

## Verificaciones ejecutadas
- `python -m compileall -q app.py altior tests`: OK.
- `python -m unittest discover -s tests -q`: 246 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: OK; la prueba visual cubre Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Limitaciones y advertencias
- Esto no cifra archivos en reposo ni protege contra administradores del sistema, malware, copias externas o acceso físico.
- No sustituye ACL de Windows/macOS, cifrado de disco, control de permisos en servicios, auditoría independiente ni pruebas de despliegue.
- La prueba de interfaz disponible no cubre todas las interacciones de los 26 módulos.
- Las integraciones productivas, sincronización desplegada, aplicaciones móviles y paquetes firmados continúan pendientes de validación.
- Estado: candidata de preliberación, no versión final comercial.
