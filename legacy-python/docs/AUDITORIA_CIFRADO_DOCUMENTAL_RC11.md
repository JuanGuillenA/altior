# Cifrado documental en reposo — RC11

## Implementado

- Los binarios gestionados en `case_documents` se almacenan con el encabezado `ALTDOCE1` y cifrado autenticado AES-GCM.
- Cada archivo usa un nonce aleatorio y datos asociados que vinculan el cifrado con el identificador de firma y documento.
- La base de datos conserva SHA-256 del contenido original; la verificación descifra y compara el hash original.
- Los archivos heredados se migran al abrir el servicio documental.
- Si faltan la clave o el formato cifrado está alterado, el servicio falla de forma explícita; el sistema no genera una clave sustituta cuando detecta archivos cifrados existentes.
- El respaldo integral incluye la clave solo dentro del archivo externo cifrado, y se niega a crear el respaldo si hay documentos cifrados pero falta la clave.
- La apertura autorizada crea una copia temporal con permisos restrictivos; el servicio limpia el directorio temporal al cerrarse.

## Evidencia

Las pruebas RC11 verifican que el archivo físico no contiene el texto original, que la lectura autorizada recupera el contenido, que la modificación del cifrado se detecta, que los archivos heredados se migran, que la falta de clave se maneja de forma segura y que el respaldo integral restaura la clave y los documentos.

## Riesgos pendientes

- La clave está en el directorio de datos y protegida por permisos del sistema de archivos; no está integrada todavía con macOS Keychain, Windows DPAPI/Credential Manager o Secret Service. La copia de todo el directorio puede exponer clave y datos.
- La migración de archivos heredados necesita ejecutarse primero sobre una copia y respaldarse antes de producción. El borrado del archivo original no garantiza borrado forense en SSD ni de snapshots.
- Los textos de escritos, metadatos sensibles, índices y otros valores de SQLite permanecen sin cifrado de aplicación.
- Las copias temporales descifradas existen durante el uso; el borrado al cerrar no equivale a protección contra malware, procesos con privilegios o análisis forense.
- Windows/macOS y escenarios de fallo de almacenamiento deben validarse en equipos de destino.

## Dictamen

RC11 añade cifrado parcial de binarios documentales, pero no constituye cifrado integral de la instalación ni certificación de seguridad. No debe usarse todavía con expedientes reales sin revisión independiente y validación de claves/recuperación en el sistema de destino.
