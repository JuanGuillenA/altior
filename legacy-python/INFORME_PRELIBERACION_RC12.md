# ALTIOR RC12 — Informe de preliberación

## Avance

RC12 integra un proveedor de clave que utiliza el almacén seguro del sistema operativo cuando está disponible. Los lanzadores de Windows y macOS exigen ese backend mediante `ALTIOR_REQUIRE_OS_KEYRING=1`. En desarrollo, el fallback de archivo sigue disponible si no se exige el almacén del sistema.

Los respaldos integrales pueden exportar la clave desde el keyring, pero la clave se escribe en el contenido temporal del respaldo y solo queda protegida por el cifrado AES-GCM exterior. La restauración coloca el archivo de clave en el destino; al abrir esa instalación, el servicio documental puede migrarla al almacén seguro del SO.

## Validación local

Las pruebas automatizadas cubren un backend de keyring simulado, migración de una clave local, ausencia de backend en modo de producción, cifrado documental y restauración integral. Las pruebas simuladas no reemplazan una validación en Keychain real ni Windows Credential Manager real.

## Pendientes críticos

- Ejecutar pruebas reales en macOS y Windows con almacenes del sistema.
- Validar actualizaciones de la app y recuperación de clave sin pérdida de documentos.
- Cifrar también los cuerpos de escritos y otros datos sensibles de SQLite, o adoptar una arquitectura de cifrado de base de datos adecuada.
- Revisar el manejo de temporales descifrados, integridad, aislamiento entre firmas y amenazas del sistema operativo.
- Integraciones productivas, servidor de sincronización desplegado y aplicaciones móviles siguen pendientes.

## Dictamen

RC12 continúa siendo una candidata de desarrollo. No se debe tratar como versión final comercial ni usar con expedientes reales hasta completar validaciones de destino y auditoría independiente.
