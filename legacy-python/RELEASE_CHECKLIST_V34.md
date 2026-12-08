# Lista de liberación v34 — solo desarrollo

- [x] Cierre garantizado de conexiones SQLite de la API experimental.
- [x] Rollback de transacción cuando ocurre una excepción.
- [x] Serialización de comprobación de idempotencia e inserción con `BEGIN IMMEDIATE`.
- [x] Prueba concurrente de ocho solicitudes con el mismo evento.
- [x] Compilación Python.
- [x] Suite completa de pruebas automatizadas.
- [ ] Autenticación de producción, revocación/rotación de credenciales y MFA.
- [ ] Autorización por recurso y acción en servidor.
- [ ] Almacenamiento de secretos administrado y configuración segura.
- [ ] TLS/reverse proxy, rate limiting, logging y monitorización.
- [ ] Pruebas de carga, concurrencia multi-proceso, fuzzing y auditoría independiente.
- [ ] Despliegue, migraciones y restauración ensayados en infraestructura controlada.
- [ ] Sincronización integral de documentos y todas las entidades.
- [ ] Clientes nativos móviles y compilaciones de escritorio firmadas.

**No usar con expedientes reales ni exponer la API a Internet.**
