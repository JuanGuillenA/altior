# ALTIOR v43 — transferencia de documentos entre dispositivos (experimental)

Esta etapa añade dos operaciones complementarias:

- `SyncFileTransport.upload_document(document_service, document_id)`: verifica el archivo administrado en el dispositivo emisor y lo carga al servidor experimental.
- `SyncFileTransport.download_document(document_service, document_id, title=..., category=..., case_id=..., client_id=..., description=...)`: descarga el archivo, verifica el hash SHA-256 y tamaño declarados y lo registra en el archivo documental local.

El receptor debe proporcionar el título, la categoría y, si corresponde, los IDs de cliente y expediente válidos en su base local. No se importan IDs de expediente o cliente del emisor sin validación. El identificador del documento se conserva para permitir la asociación de la misma pieza documental entre dispositivos. Si ese ID ya existe, la importación se rechaza y no se sobrescribe el documento existente.

## Ejemplo

```python
transport = SyncFileTransport("https://servidor-ejemplo", token_de_sesion)
try:
    transport.upload_document(document_service_emisor, document_id)
    transport.download_document(
        document_service_receptor,
        document_id,
        title="Contrato revisado",
        category="Contrato",
        description="Importado desde dispositivo autorizado",
    )
finally:
    transport.close()
```

## Límites

- Esto no sincroniza automáticamente el catálogo documental completo, los metadatos ni las relaciones cliente/expediente.
- No hay lista de archivos remotos, resolución automática de conflictos, revocación selectiva de archivos ya descargados ni carga por partes.
- El backend de transferencia sigue siendo experimental, con SQLite y límite de 10 MB por archivo. No usar con documentos jurídicos reales hasta completar despliegue seguro y auditoría.
- La identidad de usuario y autorización por documento no están resueltas por esta función; el servidor solo asocia el token a una firma.
