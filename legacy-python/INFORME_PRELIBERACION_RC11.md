# ALTIOR RC11 — Informe de preliberación

## Cambios de seguridad

RC11 cifra los binarios de `case_documents` con AES-GCM. Los nuevos archivos y las importaciones experimentales se cifran antes de almacenarse. Los archivos previos se migran a formato cifrado. La clave local se genera una vez y se restringen sus permisos. Si la clave falta y existen archivos cifrados, el servicio falla de forma cerrada para evitar hacerlos inaccesibles con una clave nueva.

La apertura de archivos descifra en un directorio temporal privado, que la aplicación limpia al cerrarse. El respaldo integral cifrado incorpora la clave dentro del paquete exterior cifrado para permitir la recuperación.

## Validación local

Validación ejecutada: compilación aprobada; 272 pruebas automatizadas aprobadas; puerta estática 10/10; prueba visual disponible aprobada para las pantallas cubiertas por `tools/smoke_ui_v52.py`. Se añadieron pruebas de cifrado, migración, falta de clave, restauración de documentos cifrados y bloqueo de respaldo cuando falta la clave.

## Limitaciones importantes

- La clave local todavía no se guarda en el almacén seguro del sistema operativo; si se copia toda la carpeta de datos, la clave puede quedar expuesta junto con los archivos.
- Los cuerpos de escritos y otros datos estructurados permanecen en SQLite sin cifrado de aplicación en este cambio.
- Los archivos temporales descifrados existen mientras se abren/usan; la limpieza al cerrar no equivale a borrado forense garantizado.
- Debe validarse la migración sobre copias de bases de datos reales antes de cualquier despliegue, con respaldo y restauración previos.
- Sigue pendiente auditoría independiente, pruebas en Windows/macOS, integraciones productivas, servidor de sincronización y clientes móviles.

## Dictamen

RC11 es una candidata de desarrollo con cifrado documental local parcial. No debe usarse con expedientes reales hasta que se complete la gestión segura de claves, el cifrado de datos restantes, la auditoría y las pruebas de instalación/restauración en destino.
