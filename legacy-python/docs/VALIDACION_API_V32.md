# Validación de eventos en API experimental — v32

La API de sincronización ahora valida:

- Token Bearer mapeado a una firma en configuración de entorno (mecanismo experimental, no gestión de identidad de producción).
- Tipos admitidos: `client`, `case` y `agenda_item`.
- Operaciones permitidas: `INSERT`, `UPDATE`, `DELETE`.
- Coherencia entre `payload.id` y `entity_id` cuando el payload incluye `id`.
- Formato ISO de la fecha de evento.
- Hash SHA-256 del JSON canónico.
- Tamaño máximo de payload de 1 MB por evento.
- Idempotencia por firma e identificador de evento.

Se añadieron pruebas para tipo no soportado, ID incongruente, timestamp inválido y payload demasiado grande.

## Límites críticos

Esta validación no sustituye autenticación de producción, expiración/rotación de tokens, autorización por entidad y rol, rate limiting, límites del cuerpo HTTP a nivel de proxy, monitorización, backups ni auditoría independiente. El endpoint continúa siendo experimental y no debe exponerse a Internet ni procesar datos reales.
