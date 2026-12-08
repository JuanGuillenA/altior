# ALTIOR v44 — control del tamaño de carga HTTP

El endpoint de carga binaria ahora comprueba el encabezado `Content-Length` antes de leer el cuerpo y aplica un segundo límite durante la lectura por fragmentos. Si el contenido excede el máximo de 10 MB, la API responde HTTP 413 y no persiste el archivo.

Este cambio reduce el riesgo de consumir memoria con una solicitud de archivo sobredimensionada. No resuelve todos los riesgos de denegación de servicio: producción aún requiere límites de conexión y concurrencia, cuotas por firma/usuario, proxy inverso configurado, rate limiting, monitorización, almacenamiento externo y auditoría de seguridad. El resto de endpoints JSON también necesita un límite de tamaño de cuerpo aplicado a nivel de servidor/proxy.
