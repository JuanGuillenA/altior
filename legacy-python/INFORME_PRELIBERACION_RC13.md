# ALTIOR RC13 — Informe de preliberación

## Cambio principal

El arranque ahora captura errores al inicializar el servicio documental y muestra un mensaje comprensible. La aplicación se cierra sin continuar hacia la pantalla principal si no puede preparar el cifrado o recuperar la clave. No se genera una clave sustituta que vuelva ilegibles documentos existentes.

## Alcance de verificación

La puerta de calidad comprueba la versión, referencias de los 26 módulos, permisos de servicios, permisos de reconciliación, cifrado documental, requisito de almacén seguro en los lanzadores, mensaje de error seguro, compilación, pruebas y recorrido visual disponible.

## Límites pendientes

La gestión real de Keychain y Windows Credential Manager todavía debe probarse en equipos de destino. El cifrado de textos de escritos y otros datos SQLite, la auditoría independiente, integraciones productivas, servidor de sincronización y clientes móviles continúan pendientes.

RC13 sigue siendo una candidata de desarrollo, no una versión final comercial.
