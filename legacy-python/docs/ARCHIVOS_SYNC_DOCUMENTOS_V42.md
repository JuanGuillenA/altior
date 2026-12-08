# ALTIOR v42 — integración parcial del archivo documental

La función `SyncFileTransport.upload_document(document_service, document_id)` integra la transferencia binaria con `DocumentService` en el dispositivo local.

## Flujo

1. Obtiene la ruta local mediante `DocumentService.file_path`, que comprueba que el documento está disponible para la firma actual.
2. Verifica el hash del contenido contra el hash registrado al importar el documento.
3. Si el hash no coincide, detiene la operación y no envía el archivo.
4. Envía el binario usando el ID del documento como identificador remoto.
5. Verifica la confirmación de hash y tamaño devuelta por la API.

## Ejemplo

```python
from altior.sync_files import SyncFileTransport

transport = SyncFileTransport("https://servidor-ejemplo", token_de_sesion)
try:
    resultado = transport.upload_document(document_service, document_id)
finally:
    transport.close()
```

## Lo que todavía no hace

- No sincroniza metadatos de `case_documents` ni garantiza que el registro remoto exista.
- No descarga el archivo en otro dispositivo ni lo asocia automáticamente a su registro documental local.
- No propaga cambios de título, categoría, cliente, expediente, archivo o estado.
- El servidor binario sigue siendo experimental y almacena en SQLite; no usarlo con documentos jurídicos reales.
- El límite por archivo sigue siendo 10 MB y no hay carga por partes.
