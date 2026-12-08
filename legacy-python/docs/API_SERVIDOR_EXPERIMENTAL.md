# API experimental de sincronización ALTIOR v27

## Propósito
Probar el contrato de transporte de eventos entre clientes ALTIOR y un servicio remoto. Esta API acepta eventos JSON, valida su hash, evita aplicar dos veces el mismo evento y segmenta el almacenamiento por `firm_id` obtenido de una credencial.

## Arranque local de desarrollo
Instalar dependencias del proyecto y definir variables de entorno. Crear tokens de desarrollo de al menos 32 caracteres, por ejemplo:

```bash
export ALTIOR_SYNC_DB="./altior_sync_server.db"
export ALTIOR_SYNC_TOKENS='{"REEMPLAZAR_POR_TOKEN_LARGO_DE_DESARROLLO":"ID_DE_FIRMA"}'
uvicorn altior.sync_server:app --host 127.0.0.1 --port 8000
```

Usar tokens inventados solo para pruebas. No guardar tokens reales en el repositorio, no exponer este servidor directamente a Internet y no transmitir expedientes reales.

## Endpoints
- `GET /health`: estado técnico sin datos de clientes.
- `POST /v1/sync/events`: recibe un lote de hasta 200 eventos. Respuestas por evento: `aceptado`, `duplicado_idempotente`, `conflicto_idempotencia` o `rechazado`.
- `GET /v1/sync/events?after=<ISO-8601>&limit=100`: devuelve eventos de la firma autenticada; límite 1–200.

## Límites conocidos
Es un contrato experimental, no un backend comercial. La credencial es una tabla de tokens estática en una variable de entorno, no un sistema de identidad/rotación. El servidor almacena eventos, pero no aplica las mutaciones a las entidades del dominio ni resuelve conflictos de negocio. No hay TLS terminado en la aplicación, rate limiting, MFA, revocación central, retención, monitoreo, despliegue HA, pruebas de penetración ni autorización por rol. Para producción se requiere reverse proxy TLS correctamente configurado, gestor de secretos, identidad de usuario, autorización por firma/rol, límites de abuso, backups, observabilidad, migraciones y auditoría externa.
