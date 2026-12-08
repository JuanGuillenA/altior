# Recuperación integral e integridad documental — ALTIOR v25

## Alcance
- `DocumentService.verify_file()` compara el hash SHA-256 almacenado al importar con el contenido actual.
- `verify_all_files()` revisa archivos documentales activos y archivados de la firma; informa `ok`, `mismatch` o `missing`, sin modificar el archivo.
- `FullBackupService` crea un respaldo integral con instantánea coherente de SQLite y todos los archivos bajo `documentos/` de la instalación local.
- El manifiesto interno incluye SHA-256 por archivo. El paquete se cifra con AES-256-GCM y clave derivada mediante PBKDF2-HMAC-SHA256.
- La restauración valida la autenticidad del cifrado, rutas seguras, hashes de cada archivo y `PRAGMA integrity_check` antes de copiar a una carpeta nueva.
- No sobrescribe ni fusiona con destinos existentes.

## Uso
Desde **Respaldos** se puede crear/restaurar una copia solo de la base o una copia integral con documentos. Desde **Documentos** se puede verificar un archivo o todos los documentos de la firma.

## Límites
- Incluye la base SQLite y archivos administrados bajo `documentos/`; no incluye configuraciones del sistema operativo, archivos que el usuario haya guardado fuera del gestor, credenciales de proveedores, ni datos remotos que no se hayan sincronizado localmente.
- El respaldo es local; aún no implementa almacenamiento remoto redundante ni programación automática de copias.
- La contraseña no se almacena. Si se pierde, el respaldo no puede recuperarse.
- SHA-256 detecta cambios contra el manifiesto/hash registrado, pero no demuestra quién hizo el cambio ni sustituye controles de acceso.
- Antes de producción: probar recuperación en equipos distintos, restauración de versiones reales, retención de copias, política de claves, y simulacros documentados.
