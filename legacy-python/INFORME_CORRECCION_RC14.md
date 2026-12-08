# ALTIOR — corrección de pruebas RC14

Fecha: 27 de octubre de 2026

## Correcciones aplicadas

1. `tests/test_documents.py`: el caso de clave documental ausente ahora aísla el almacén del sistema operativo mediante un mock, de modo que el test simula correctamente la ausencia de clave tanto en el archivo local como en Keychain. No se cambia la protección de producción.
2. `tests/test_full_backups.py`: el caso de respaldo integral sin clave también aísla Keychain, verificando que el respaldo falle de forma segura cuando faltan todas las copias de la clave y hay documentos cifrados.
3. `tools/pre_release_check.py`: se excluyen entornos virtuales y directorios de compilación de la búsqueda de archivos sensibles. Los certificados CA públicos incluidos por `certifi` ya no se confunden con claves privadas; los archivos PEM que contienen material de clave privada siguen bloqueando la comprobación.
4. `packaging/build_macos.sh`: la compilación ejecuta primero la puerta de calidad y solo compila si pasa. El DMG local se denomina `ALTIOR-RC14-CORREGIDA-macOS.dmg`.
5. Se agregó `PREPARAR_ALTIOR_MAC.command` para ejecutar el proceso en un Mac con doble clic.

## Validación ejecutada en este entorno

- `python3 -m py_compile tests/test_documents.py tests/test_full_backups.py tools/pre_release_check.py`: correcto.
- Pruebas de documentos y respaldos: 21 pruebas aprobadas.
- Puerta de calidad: 278 pruebas aprobadas.
- Revisión estática: correcta, sin bases de datos ni claves privadas encontradas.

## Límite de entrega

La compilación de una aplicación macOS (`.app`/`.dmg`) requiere ejecutarse en macOS. Este paquete no incluye un instalador macOS ya compilado. El script de doble clic compilará la aplicación en el Mac y dejará el resultado en `dist/`, si la puerta de calidad y la compilación pasan. La distribución pública sigue requiriendo firma Developer ID, notarización y pruebas en un Mac limpio.
