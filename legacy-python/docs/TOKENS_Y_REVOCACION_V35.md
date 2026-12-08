# ALTIOR v35 — Tokens de sincronización

La API experimental guarda un hash SHA-256 del token y lo asocia a una firma, estado activo, fecha opcional de expiración y fecha de revocación. El token original no se almacena en la tabla. `provision_token()` y `revoke_token()` están disponibles para pruebas y administración controlada desde código.

Los tokens de la variable de entorno `ALTIOR_SYNC_TOKENS` se importan como bootstrap de desarrollo mediante `INSERT OR IGNORE`; una revocación no se reactiva al volver a inicializar el módulo. Para la expiración se exige ISO-8601 con zona horaria.

**Limitación crítica:** esto no es un gestor de identidad completo. No hay endpoint administrativo protegido, MFA, emisión segura de tokens, rotación automatizada, control de acceso por recurso, rate limiting ni gestión de secretos. No exponer a Internet ni usar con datos reales.
