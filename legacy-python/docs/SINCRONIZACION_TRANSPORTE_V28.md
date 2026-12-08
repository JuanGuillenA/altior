# ALTIOR v28 — Transporte de sincronización (experimental)

## Qué incorpora
- Adaptador HTTPX para enviar eventos de la cola local a `/v1/sync/events`.
- Hash canónico SHA-256 del payload compatible con la API experimental.
- Reintentos idempotentes a partir del `event_id`.
- Estados de cola según confirmación del servidor; los eventos sin confirmación quedan en error y son reintentables.
- Descarga incremental con cursor compuesto por `created_at` y `event_id` para no perder eventos que compartan la misma marca de tiempo.
- Bandeja local `sync_inbox` aislada por firma, validación de hash y revisión humana obligatoria.
- HTTPS obligatorio salvo hosts locales de pruebas.

## Límite deliberado de seguridad
Los eventos entrantes **no se aplican automáticamente** a clientes, expedientes, finanzas ni documentos. Se almacenan para revisión; aplicar cambios requiere una capa de reconciliación por entidad, autorización por rol, control de versiones y pruebas de conflicto. No usar en producción ni exponer el servidor experimental a Internet.

## Ejemplo de uso desde código
```python
from altior.sync_transport import SyncTransportClient

transport = SyncTransportClient(db, sync_service, "https://servidor-autorizado.example", token_de_sesion)
try:
    resultado_envio = transport.push_pending(limit=100)
    resultado_descarga = transport.pull_inbox(limit=100)
finally:
    transport.close()
```
No se deben guardar tokens en código fuente ni en preferencias en texto plano. En producción se requiere un gestor de secretos, tokens de corta duración, rotación, MFA/SSO según el despliegue, límites de tasa, TLS bien configurado, monitorización y auditoría de servidor.

## Pruebas
`tests/test_sync_transport.py` valida política HTTPS, hash de payload, confirmaciones, errores de red reintentables, bandeja de entrada y aislamiento entre firmas.
