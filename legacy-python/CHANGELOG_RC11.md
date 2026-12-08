# ALTIOR RC11 — Registro de cambios

## Cifrado de archivos documentales administrados

- Los nuevos archivos cargados y los importados por el mecanismo experimental de sincronización se almacenan cifrados con AES-GCM por archivo.
- Se genera una clave local de 256 bits con permisos restrictivos en el sistema de archivos; la clave no se guarda en la base SQLite.
- Los archivos heredados en texto/binario plano se migran a formato cifrado al inicializar el servicio documental.
- Si falta la clave mientras existen archivos cifrados, ALTIOR falla de forma cerrada y no genera silenciosamente una clave nueva.
- La apertura autorizada descifra a un directorio temporal privado; la aplicación limpia ese directorio al cerrarse.
- El respaldo integral cifrado incluye la clave dentro del contenedor cifrado para permitir restaurar y abrir los documentos.
- Se añadieron pruebas para cifrado en reposo, apertura y verificación de integridad, migración de archivos heredados, ausencia de clave, restauración integral y bloqueo de respaldo cuando falta la clave.
- La puerta de calidad comprueba que la ruta de cifrado y la inclusión de clave en el respaldo permanezcan en el código.

## Limitaciones

La clave está en el directorio de datos con permisos restrictivos; no se integra todavía con Keychain/DPAPI/Secret Service. Por ello no protege frente a un atacante que obtenga la carpeta completa del usuario o comprometa la cuenta del sistema. Los textos de escritos y otros metadatos de la base SQLite no están cifrados por este cambio. Las copias descifradas temporales existen mientras se usan y se limpian al cerrar la aplicación; no se puede garantizar borrado forense en SSD.
