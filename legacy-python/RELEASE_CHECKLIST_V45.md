# Checklist de liberación — ALTIOR v45

## Verificado en entorno de desarrollo
- [x] Compilación sintáctica de los módulos Python.
- [x] Pruebas unitarias y de integración local.
- [x] Carga binaria y publicación de metadata.
- [x] Descarga con verificación cruzada de hash/tamaño.
- [x] Aislamiento del catálogo documental por firma.
- [x] El paquete no debe incluir bases de datos ni claves privadas.

## Bloqueado para liberación de producción
- [ ] API desplegada con TLS, identidad, autorización por roles, rate limiting y monitorización de producción.
- [ ] Sincronización integral de todas las entidades, archivos, estados de archivo y conflictos.
- [ ] Aplicaciones nativas Android/iOS y pruebas en dispositivos físicos.
- [ ] Instaladores Windows/macOS firmados y verificados en sus sistemas destino.
- [ ] Integraciones oficiales probadas con credenciales y permisos del titular.
- [ ] Pruebas de restauración y auditoría independiente de seguridad/privacidad.
