# ALTIOR v64 — Endurecimiento de restauración de respaldos

## Cambios
- La restauración valida el número de entradas, rutas duplicadas, rutas absolutas y traversal, enlaces simbólicos, tamaño total descomprimido y ratios de compresión.
- El manifiesto debe tener formato reconocido, huellas SHA-256 válidas y una lista de archivos que coincida exactamente con el contenido extraído.
- La restauración continúa creando un directorio nuevo y no sobrescribe la base activa ni un destino existente.
- Se añadieron pruebas para alteración del respaldo y destino dentro del directorio de datos activo.

## Límites
- Los límites de extracción son defensas de aplicación, no una auditoría de seguridad completa.
- No se ha probado recuperación de producción en todos los sistemas operativos ni en volúmenes grandes reales.
- El instalador sigue siendo un script de instalación local de pruebas, no un instalador comercial firmado/notarizado.
