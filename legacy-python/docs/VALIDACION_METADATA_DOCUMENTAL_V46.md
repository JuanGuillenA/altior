# ALTIOR v46 — Validación de metadata documental

## Cambios de esta etapa
- Se añadieron pruebas negativas para impedir publicar metadata si no existe previamente el binario.
- Se verifica que la API rechace hash o tamaño de metadata que no coincide con el binario almacenado.
- Se reforzaron las comprobaciones de integración para conservar el nombre original y el tipo MIME esperado al recibir un documento.

## Resultado esperado
La metadata no puede usarse para declarar un contenido distinto del binario que se cargó. Estas comprobaciones reducen errores de sincronización, pero no sustituyen controles de permisos, cifrado del almacenamiento, versionado, eliminación distribuida ni auditoría independiente.
