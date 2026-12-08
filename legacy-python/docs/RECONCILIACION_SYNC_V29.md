# Reconciliación de sincronización v29

El servicio `altior.sync_reconcile.SyncReconciler` ofrece aplicación controlada después de revisión explícita. En esta versión solo admite `client`, `case` y `agenda_item`.

## Flujo
1. `SyncTransportClient.pull_inbox()` valida el hash y guarda el evento entrante en bandeja pendiente.
2. El revisor documenta una razón y marca el evento `Revisado`.
3. `SyncReconciler.apply_reviewed(event_id)` valida firma, esquema y referencias.
4. Un nuevo registro se inserta; una fila local existente idéntica se trata como no-op.
5. Una fila local existente que difiere genera conflicto y no se sobrescribe.
6. DELETE archiva cliente/expediente o cancela agenda; nunca borra físicamente en este adaptador.
7. Los cambios aplicados generan evento de auditoría.

## Límites de seguridad
- La revisión es un paso del flujo, no sustituye autorización de servidor ni MFA.
- El contenido JSON remoto debe considerarse no confiable.
- Los tipos de entidad no soportados se rechazan.
- No usar con expedientes reales hasta terminar despliegue, revisión de seguridad y pruebas multi-dispositivo.
