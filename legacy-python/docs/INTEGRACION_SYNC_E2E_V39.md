# ALTIOR v39 — Pruebas de integración de sincronización

## Alcance probado
- Una entidad cliente se registra en la cola local del dispositivo A.
- El adaptador la envía a la API FastAPI experimental en proceso.
- El servidor almacena el evento con idempotencia.
- El dispositivo B descarga el evento y lo conserva en su bandeja pendiente de revisión.
- Un reintento idéntico se reconoce como duplicado idempotente.
- Una credencial desconocida recibe 401.

## Límites
Las pruebas utilizan bases temporales y transporte en proceso; no ejecutan tráfico a un servidor remoto ni sustituyen pruebas de concurrencia entre equipos físicos. El evento descargado no se aplica automáticamente a las entidades de negocio. La reconciliación sigue limitada a cliente, expediente y agenda. No usar con expedientes reales.
