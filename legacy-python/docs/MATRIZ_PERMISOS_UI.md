# Matriz de permisos de interfaz — ALTIOR v22

## Qué se implementó

- Matriz central de permisos por rol y módulo.
- La navegación oculta por deshabilitación los módulos que el rol no puede abrir.
- `show_module` vuelve a comprobar el permiso, por lo que no depende solo de que el botón esté deshabilitado.
- La barra de acciones bloquea las acciones de escritura reconocidas cuando el rol carece del permiso de escritura del módulo.
- Pruebas de permisos de lectura, escritura, roles desconocidos y módulos sensibles.

## Límites que no deben confundirse con producción

La aplicación de escritorio aún no es una frontera de seguridad suficiente para datos jurídicos. Debe repetirse y reforzarse la autorización dentro de cada método de servicio y, en el futuro, dentro de la API del servidor; una interfaz local puede modificarse. Los botones nuevos deberán declarar su permiso y las operaciones sensibles deben validar permisos en el servicio, no solo en la interfaz. Falta auditoría de seguridad independiente, MFA, recuperación segura de cuenta y gestión centralizada de sesiones.

## Principio

Denegar por defecto. Un rol desconocido no obtiene permisos. Los permisos de lectura no implican permiso de escritura ni administración.

## Sesión local

La interfaz bloquea la sesión tras 15 minutos sin actividad y exige volver a autenticarse. Las cuentas marcadas para cambio obligatorio deben establecer una contraseña nueva antes de entrar. Este control depende del proceso de escritorio y no reemplaza la expiración/revocación de tokens ni el control de sesiones del servidor.
