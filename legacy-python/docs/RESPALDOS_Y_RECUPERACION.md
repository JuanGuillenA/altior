# Respaldos cifrados y recuperación — ALTIOR v23

## Implementado

- Copia coherente de SQLite mediante la API de respaldo de SQLite.
- Cifrado autenticado AES-256-GCM.
- Derivación de clave desde una contraseña mediante PBKDF2-HMAC-SHA256 con 600.000 iteraciones y salt aleatorio.
- La contraseña no se almacena en la base ni en el archivo de respaldo.
- Validación `PRAGMA integrity_check` y comprobación de tabla `schema_version` antes de escribir el archivo restaurado.
- Restauración a un archivo nuevo; se rechaza sobrescribir la base activa o un destino existente.
- Integridad autenticada: una contraseña errónea o alteración del archivo impide restaurar.

## Uso y advertencias

1. En el menú **Respaldos**, el administrador crea un archivo `.altiorbak` y define una contraseña larga.
2. Guarda la contraseña por un canal distinto al archivo. Si se pierde, ALTIOR no puede recuperarla.
3. Para restaurar, selecciona el respaldo, introduce la contraseña y elige una ruta de base nueva.
4. La restauración se valida, pero no sustituye automáticamente la base en uso. El procedimiento de puesta en servicio debe probarse por separado.

El archivo de respaldo contiene la base SQLite completa, potencialmente con datos de más de una firma. Se debe guardar en un medio seguro y con acceso limitado. El cifrado local no sustituye copias externas, control de acceso al sistema operativo, pruebas periódicas de recuperación ni una política de retención. La gestión de claves y los respaldos de documentos externos a SQLite deben verificarse antes de producción.
