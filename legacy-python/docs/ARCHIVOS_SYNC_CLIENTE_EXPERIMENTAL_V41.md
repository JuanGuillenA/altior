# ALTIOR v41 — cliente de transferencia de archivos (experimental)

## Qué incorpora

- `altior.sync_files.SyncFileTransport` conecta con los endpoints binarios experimentales de la API.
- Carga archivos de hasta 10 MB con SHA-256 y comprobación de la respuesta remota.
- Descarga y valida SHA-256 y tamaño antes de escribir el archivo.
- Escribe la descarga a un temporal en el directorio destino, hace `fsync` y sustituye el destino atómicamente.
- No sobrescribe destinos existentes salvo que se solicite explícitamente `overwrite=True`.
- Valida identificadores remotos opacos y exige HTTPS excepto para hosts locales de prueba.
- Las pruebas verifican transferencia, integridad, idempotencia, rechazo de identificadores inválidos y protección contra sobrescritura.

## Ejemplo de uso

```python
from altior.sync_files import SyncFileTransport

as_sync = SyncFileTransport("https://servidor-ejemplo", token_de_sesion)
try:
    resultado = as_sync.upload("/ruta/archivo.pdf", "documento_123", content_type="application/pdf")
    descarga = as_sync.download("documento_123", "/ruta/descargas/archivo.pdf")
finally:
    as_sync.close()
```



## Límites importantes

- Es un adaptador experimental y no sincroniza automáticamente los registros `case_documents` de todos los dispositivos.
- El almacenamiento binario del servidor de prueba usa SQLite; no se recomienda para producción ni para documentos jurídicos reales.
- Límite por archivo: 10 MB; los documentos mayores necesitan un flujo de carga por partes o almacenamiento de objetos con URLs firmadas.
- El token es proporcionado por quien llama; esta clase no crea cuentas, no aplica permisos por usuario ni cifra archivos en reposo.
- HTTPS, gestión de claves, controles de acceso de mínimo privilegio, retención, auditoría, recuperación ante desastres y revisión de seguridad siguen siendo requisitos para producción.
- La descarga protege contra corrupción accidental y reemplazos no intencionados, pero no es un análisis antimalware.
