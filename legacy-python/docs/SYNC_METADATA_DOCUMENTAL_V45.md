# ALTIOR v45 — Catálogo de metadata documental experimental

## Funciones añadidas

- Al cargar un documento administrado por `DocumentService`, el cliente publica su metadata en la API experimental después de verificar el archivo local.
- La API solo registra metadata si el binario ya existe para la firma autenticada y coinciden SHA-256 y tamaño.
- Se incorporan endpoints para listar metadata de forma incremental por ID y consultar metadata individual.
- Otro dispositivo puede descargar el binario, verificar SHA-256 y tamaño contra la metadata, y registrar una copia local usando el nombre original y tipo MIME.
- Los documentos se consultan por firma; una credencial de otra firma no obtiene el catálogo ni los binarios.
- No se sobrescriben IDs documentales existentes ni se asocian automáticamente a expedientes/clientes que no hayan sido sincronizados y validados localmente.

## Limitaciones que permanecen

Esta etapa mejora la sincronización documental, pero no convierte ALTIOR en un producto de producción. El servidor usa SQLite y sigue siendo experimental; la transferencia está limitada a 10 MB por archivo. La metadata no es un sistema de control de versiones ni de borrado/archivo distribuido, y no se sincronizan automáticamente todas las entidades del sistema. Antes de usar expedientes reales se requiere almacenamiento cifrado administrado, despliegue TLS endurecido, autorización por roles, límites de frecuencia, monitorización, restauración probada y auditoría independiente.

## Pruebas añadidas

- Carga del binario y publicación de metadata.
- Descarga desde catálogo, validación de hash/tamaño y conservación del nombre original.
- Aislamiento del catálogo entre firmas.
- Rechazo de metadata sin binario coincidente.
