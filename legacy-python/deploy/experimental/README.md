# Servidor experimental en contenedor

**Uso exclusivo en laboratorio local.** No es una receta de producción ni una configuración lista para Internet.

1. Instale Docker Desktop o Docker Engine con Compose.
2. Copie `.env.example` a `.env`.
3. Sustituya el token de ejemplo por una credencial aleatoria de prueba y una firma ficticia.
4. Desde la raíz del paquete ejecute `docker compose -f deploy/experimental/compose.yaml --env-file deploy/experimental/.env up --build`.
5. Pruebe `http://127.0.0.1:8000/health` desde el propio equipo.
6. Para detener: `docker compose -f deploy/experimental/compose.yaml --env-file deploy/experimental/.env down`.

No configure un reenvío de puertos del router. No coloque este servidor directamente en Internet. El servicio aún usa SQLite y el esquema experimental de sincronización; antes de producción se requieren PostgreSQL o un almacén transaccional adecuado, TLS gestionado por un proxy confiable, administración de identidades, límites por usuario, rate limiting, observabilidad, secretos gestionados, restauración probada y auditoría independiente.

El archivo `.env` contiene secretos y no debe compartirse ni incluirse en ZIPs o repositorios.
