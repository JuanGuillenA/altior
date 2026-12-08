# ALTIOR v34 — Atomicidad de sincronización

## Cambios
- El acceso SQLite del servidor experimental usa un context manager que confirma o revierte transacciones y cierra siempre la conexión.
- La recepción de lotes obtiene un bloqueo de escritura (`BEGIN IMMEDIATE`) para serializar la comprobación de idempotencia y la inserción en SQLite.
- Se añadió una prueba concurrente que envía ocho veces el mismo evento y verifica que solo se persista una fila: una respuesta `aceptado` y siete `duplicado_idempotente`.

## Alcance y limitaciones
Este cambio mejora la consistencia de la recepción en un único archivo SQLite local. No sustituye PostgreSQL, control de acceso de producción, rate limiting, TLS/reverse proxy, rotación/revocación de tokens, pruebas de carga, ni despliegue seguro. La API sigue siendo experimental y no debe exponerse a Internet ni usarse con expedientes reales.
