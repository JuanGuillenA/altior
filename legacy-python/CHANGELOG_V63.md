# ALTIOR v63 — Detección de importaciones jurídicas duplicadas

## Cambio
- Se agregó `find_legal_import_by_hash`, limitado a la firma activa, para encontrar registros de biblioteca que ya contienen la misma huella SHA-256 en la referencia de procedencia.
- La pantalla de importación advierte sobre posibles duplicados y permite cancelar o continuar explícitamente.
- Se añadieron pruebas de aislamiento entre firmas, validación de huella y ausencia de coincidencias parciales.

## Límites
- La huella identifica bytes idénticos, no autenticidad ni vigencia jurídica.
- La advertencia se basa en registros importados que conservan SHA-256 en `source_reference`; no es un sistema completo de deduplicación documental ni elimina duplicados automáticamente.
- La prueba de interfaz existente no recorre el flujo completo de la Biblioteca Jurídica.
