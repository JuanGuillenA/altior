# ALTIOR RC12 — Registro de cambios

## Gestión de clave con almacén seguro del sistema operativo

- Añadí un proveedor de claves que prioriza el almacén seguro disponible mediante `keyring` (Keychain en macOS, almacén de credenciales en Windows, backend compatible en otros sistemas).
- Los lanzadores de macOS y Windows establecen `ALTIOR_REQUIRE_OS_KEYRING=1`; en estos flujos la aplicación no debe recurrir silenciosamente a una clave en archivo si el almacén seguro no está disponible.
- Los entornos de desarrollo pueden usar el fallback de archivo con permisos restrictivos, salvo que exijan explícitamente el almacén del SO.
- Si hay una clave local previa y el almacén del SO funciona, se migra tras confirmar que la clave quedó guardada; no se elimina la única copia si la confirmación falla.
- El respaldo integral exporta la clave desde el almacén seguro o el fallback y la incluye únicamente dentro del contenedor externo cifrado.
- Añadí pruebas con un backend simulado para preferencia de keyring, migración de clave local, modo de producción sin backend y ausencia de clave con documentos cifrados.
- Añadí `keyring` a las dependencias y una comprobación en la puerta de calidad.

## Límites

El backend real debe probarse en un Mac con Keychain desbloqueado y en Windows con el almacén de credenciales del usuario. El fallback de archivo se mantiene para desarrollo y no debe habilitarse en una distribución comercial.
