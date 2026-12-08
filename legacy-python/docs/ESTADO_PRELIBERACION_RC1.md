# ALTIOR — Estado de candidata integrada 0.65.0-rc1

Fecha de revisión: 22 de octubre de 2026.

## Cambios aplicados en esta revisión

- Se unificó la etiqueta visible de versión en la ventana principal y el pie de la aplicación.
- Se actualizaron los nombres de instalación/inicio de macOS para que apunten a la misma carpeta de candidata.
- Se etiquetó el instalador de Windows como candidata local, no como producto final.
- Se añadieron pruebas automáticas de consistencia de versión, instaladores y referencias de navegación para los 26 módulos declarados.
- Se añadió `tools/release_gate.py`, una auditoría estática que enumera bloqueos de producción en vez de inferir que una función está operativa solo porque exista una pantalla.

## Verificaciones realizadas en este entorno

- `python -m compileall -q app.py altior tests tools`: correcto.
- `python -m unittest tests.test_release_candidate -v`: 3 pruebas aprobadas.
- `python tools/release_gate.py`: 4/4 comprobaciones estáticas aprobadas; el propio informe mantiene explícitamente los bloqueos de producción.
- `xvfb-run -a python tools/smoke_ui_v52.py`: correcto para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- La ejecución completa de `python -m unittest discover -s tests -q` excedió el límite de tiempo disponible en esta revisión. No se declara aprobada la suite completa en este informe.

## Bloqueos que impiden declarar versión final comercial

1. Integraciones reales con OAuth de correo, WhatsApp Business, SATJE y proveedor de facturación/firma electrónica requieren cuentas, credenciales y pruebas reales que no están disponibles aquí.
2. La sincronización requiere un servidor de producción desplegado, transporte seguro, monitoreo, pruebas de concurrencia y restauración extremo a extremo.
3. La autorización debe verificarse en todas las operaciones de servicio y no solo en los controles visuales de la interfaz.
4. El almacenamiento local de documentos, las copias, la gestión de claves y las sesiones requieren revisión de seguridad independiente antes de almacenar expedientes confidenciales.
5. Los scripts de instalación no son aplicaciones nativas firmadas/notarizadas. No se incluyen clientes nativos Android/iOS.
6. La Biblioteca Jurídica requiere cargar y verificar fuentes oficiales vigentes; la presencia de un documento local no garantiza su vigencia jurídica.
7. La prueba visual automatizada cubre solo una parte de las pantallas y no sustituye pruebas manuales en macOS y Windows.

## Decisión

**Estado: candidata integrada de preliberación; no autorizada para producción.** No utilizar con datos jurídicos reales o sensibles hasta cerrar los bloqueos y ejecutar una validación completa en los sistemas destino.
