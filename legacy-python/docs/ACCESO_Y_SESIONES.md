# Acceso local y sesión — ALTIOR v21

## Implementado en el prototipo
- La interfaz solicita autenticación antes de mostrar los módulos.
- En una firma sin usuarios se guía la creación de la primera cuenta Administrador.
- Se usa `UserService.authenticate`, hash PBKDF2-HMAC-SHA256 con salt aleatorio y comparación constante.
- El servicio aplica bloqueo temporal tras cinco fallos y registra intentos en auditoría.
- Los servicios locales reciben el identificador del usuario autenticado como actor de auditoría.

## Límites que no deben ocultarse
- La sesión todavía no tiene expiración por inactividad, revocación remota ni MFA.
- El selector de firma y la administración multi-firma aún no forman parte del flujo de inicio de sesión.
- Los permisos por rol existen como matriz, pero no todas las acciones de UI están todavía conectadas a un control central de autorización; por tanto, no considerar este gate suficiente para producción.
- El cambio forzado de contraseña al primer acceso requiere un flujo completo antes de producción.
- No reemplaza la auditoría independiente, cifrado en reposo, backend remoto ni controles del sistema operativo.
