# ALTIOR v48 — pruebas internas

## Cambios incluidos en esta entrega
- Configuración de firma con selectores visuales de color, opción para cargar archivo de logotipo y acción «Actualizar ahora».
- Formulario de expedientes con catálogos iniciales de materias, trámites de ejemplo, régimen/procedimiento e instancia; selector visual de fecha de inicio.
- Selector visual reutilizable de fecha y hora disponible para incorporar en otros formularios.
- Instalación guiada de escritorio para macOS y Windows usando Python local.
- Especificación maestra incorporada en `docs/ESPECIFICACION_MAESTRA_V48.md`.

## Verificación ejecutada
- `python -m py_compile app.py altior/*.py`: correcto.
- `python -m unittest discover -s tests -p test_settings.py -q`: 6 pruebas correctas.
- `python -m unittest discover -s tests -p test_service.py -q`: 5 pruebas correctas.
- La suite completa no terminó dentro del límite de ejecución del entorno de construcción; no se declara como aprobada.

## Límites importantes
- El formulario conserva temporalmente trámite, régimen y abogado responsable en las notas porque el esquema actual no tiene aún columnas dedicadas para esos campos. La migración de datos debe hacerse con una nueva versión de esquema y pruebas.
- La lista de trámites y procedimientos es un catálogo inicial de interfaz, no un dictamen sobre procedencia jurídica. Requiere revisión profesional y actualización normativa.
- La autoridad/unidad judicial sigue admitiendo entrada manual; falta catálogo oficial completo, filtrado y mantenimiento.
- Los colores se aplican al panel principal sin reiniciar, pero algunos elementos ya abiertos pueden requerir reabrir el módulo. La vista previa del logotipo aún no representa la imagen dentro de todos los documentos.
- Correo, WhatsApp, firma electrónica, facturación, cobros de suscripción, servidor/sincronización y actualizaciones web no se consideran integraciones de producción.
- No se compilaron binarios nativos macOS/Windows ni apps Android/iPhone en este entorno. Para binarios nativos hay que compilar en cada sistema objetivo; la firma/notarización requiere credenciales del titular.
- No usar con expedientes reales ni datos sensibles. Usar solo datos ficticios en pruebas internas.
