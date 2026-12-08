# Archivos binarios en la API experimental — v40

Se añadieron dos rutas de prueba para transferir archivos binarios entre dispositivos mediante la API experimental:

- `PUT /v1/sync/files/{file_id}`: recibe un archivo con `Authorization: Bearer ...`, `X-Content-SHA256` y opcionalmente `X-Content-Type`.
- `GET /v1/sync/files/{file_id}`: devuelve el archivo y sus cabeceras de integridad.

## Controles implementados

- Aislamiento por `firm_id` derivado de la credencial autenticada; una firma no puede descargar el archivo de otra.
- ID restringido a caracteres alfanuméricos, guion y guion bajo; no se usa como ruta de sistema de archivos.
- Límite experimental de 10 MB, rechazo de contenido vacío y comprobación SHA-256 antes de almacenar y al descargar.
- Reintento idempotente si el mismo ID tiene el mismo hash y tamaño; conflicto HTTP 409 si se intenta reutilizar con contenido distinto.
- Respuestas de descarga con `Cache-Control: no-store` y `X-Content-Type-Options: nosniff`.
- Los archivos se guardan como BLOB en la misma SQLite experimental del servidor.

## Límites importantes

Esto **no es sincronización completa de documentos de ALTIOR** ni una solución lista para expedientes reales. El cliente de escritorio aún no conecta su archivo documental a estas rutas; no existe gestión de cuotas, antivirus/sandbox de archivos, cifrado de objetos en reposo configurado por KMS, almacenamiento de objetos escalable, protección de denegación de servicio a nivel de proxy ni auditoría independiente. El límite se aplica tras recibir el cuerpo HTTP, por lo que el proxy frontal también debe limitar tamaño y tiempo de petición. No exponer el servidor a Internet ni usar documentos confidenciales.

Antes de producción se requiere autenticación y autorización de usuarios por dispositivo, TLS en despliegue, limitación de frecuencia, gestión de claves, políticas de retención, registro de auditoría, escaneo de archivos, pruebas de carga y revisión de seguridad.
