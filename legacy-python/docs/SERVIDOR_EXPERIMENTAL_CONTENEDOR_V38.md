# v38 — Contenedor local para pruebas de sincronización

Añade Dockerfile y Compose para ejecutar el servidor experimental solo en `127.0.0.1`, como usuario no privilegiado, sin capabilities y con volumen de datos separado. Los puertos no quedan publicados en interfaces de red externas por defecto.

No se ha desplegado ningún servicio remoto. La base sigue siendo SQLite y no debe usarse con expedientes reales ni para producción. El contenedor permite validar el transporte en un entorno repetible y preparar futuras pruebas de cliente-servidor.
