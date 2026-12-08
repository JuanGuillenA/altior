# ALTIOR RC14 — Informe de preliberación

## Cambio

RC14 añade cifrado autenticado AES-GCM de los campos de contenido `body` y `body_html` en escritos y versiones. Los métodos del servicio documental descifran solo después de comprobar permisos. La búsqueda de contenido se conserva mediante filtrado local de los registros accesibles.

Los datos heredados en texto plano se migran al iniciar `DocumentService`. Por ese motivo, antes de desplegar esta candidata sobre una instalación existente se debe crear y probar un respaldo integral y ensayar la migración en una copia.

## Pruebas

Se añadieron pruebas de cifrado en SQLite, lectura autorizada, búsqueda por contenido, historial de versiones y migración de texto heredado. Los resultados completos se registran en `RESULTADO_PUERTA_CALIDAD_RC14.txt` después de ejecutar la puerta de calidad.

## Pendientes

- Cifrar plantillas, correos y otros datos sensibles almacenados en SQLite.
- Validar Keychain real en macOS y Windows Credential Manager real.
- Auditoría independiente de autorización y aislamiento entre firmas.
- Validar migraciones, recuperación y apertura de documentos en equipos de destino.
- Integraciones productivas, servidor de sincronización desplegado y aplicaciones móviles.

RC14 sigue siendo una candidata de desarrollo, no una versión final comercial.
