# Sincronización offline-first — diseño y estado

## Implementado en esta etapa

1. SQLite local registra cambios de entidades de negocio en `sync_outbox` mediante triggers para las tablas presentes al inicializar `SyncService`.
2. Cada evento contiene ID único, firma, entidad, ID local, operación, fecha, estado, intentos y última incidencia.
3. La cola y los conflictos quedan separados por `firm_id`.
4. Los conflictos no se resuelven por “última escritura gana”: se exige selección explícita y motivo auditable.
5. La interfaz muestra pendientes, errores, eventos marcados como sincronizados y conflictos abiertos.

## Todavía no implementado

- Servidor API multiempresa, identidad remota y control de acceso en backend.
- Transmisión HTTPS real, autenticación, idempotencia remota y respuestas del servidor.
- Descarga de cambios remotos y reconciliación de revisiones por entidad.
- Sincronización de blobs/documentos en almacenamiento de objetos privado.
- Cifrado de datos en reposo con gestión de claves y backups de servidor.
- Instalación de triggers/migraciones versionadas para bases existentes en producción.
- Pruebas multi-dispositivo, desconexión prolongada, duplicados, restauración y conflictos concurrentes reales.

## Contrato mínimo del futuro servidor

- Identidad autenticada por usuario/dispositivo y autorización por firma.
- Endpoint de envío por lote con clave idempotente por evento; respuesta individual por evento.
- Control de revisión/versionado por entidad y respuesta `conflict` cuando la versión base ya no sea vigente.
- Endpoint de cambios desde cursor para descargar novedades de la firma autorizada.
- Autorización independiente para metadatos y archivos; URL de descarga temporal o canal autenticado.
- Auditoría, límites, protección contra replay, backups y procedimiento probado de recuperación.

## Regla de seguridad

No copiar el archivo SQLite entre dispositivos ni marcar una operación como sincronizada sin confirmación verificable del servidor. Los eventos actuales son una cola local; la nube no está activa.

## Contrato de transporte preparado en v24

- `SyncService.build_transport_batch(limit)` genera sobres JSON serializables de eventos pendientes/error, con clave idempotente estable (`event_id`), payload de la entidad de la misma firma cuando existe y SHA-256 del sobre canónico.
- `SyncService.acknowledge_remote(results)` procesa respuestas individuales por `event_id`, solo dentro de la firma activa; IDs ajenos o estados desconocidos se rechazan.
- Los campos cuyo nombre indique password, token, secret, private key o credential se excluyen del payload.
- Estas funciones preparan el límite entre cliente y futuro adaptador de red, pero **no transmiten datos**. La hash no autentica al servidor ni sustituye TLS/firma de respuesta. El backend debe autenticar, autorizar, recalcular hashes, imponer idempotencia, validar el esquema y emitir respuestas firmadas o autenticadas.
- No debe conectarse a producción hasta completar revisión de privacidad por entidad, pruebas de payload para todas las tablas, versionado de esquema, autenticación de dispositivo y servidor y reconciliación de cambios descendentes.
