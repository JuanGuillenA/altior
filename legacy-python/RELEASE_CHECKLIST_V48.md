# ALTIOR v48 — pruebas internas

## Cambios incrementales sobre v47
- Migración de esquema v7 que añade columnas propias `submatter`, `legal_regime` y `responsible_attorney` sin eliminar las columnas ni registros previos.
- El formulario de expediente guarda esos campos en sus propias columnas, ya no los concatena a notas.
- Filtro inicial del tipo de procedimiento por régimen seleccionado.
- Mantiene selector de fecha, selector visual de color, carga de ruta de logotipo e instalación local guiada.
- Especificación maestra incluida en `docs/ESPECIFICACION_MAESTRA_V48.md`.

## Pruebas ejecutadas en entorno de construcción
- `python -m py_compile app.py altior/*.py`: aprobado.
- `python -m unittest discover -s tests -p test_settings.py -q`: 6 aprobadas.
- `python -m unittest discover -s tests -p test_service.py -q`: 5 aprobadas.
- `python -m unittest discover -s tests -p test_integrated.py -q`: 4 aprobadas.
- Prueba manual de creación y lectura de expediente con los nuevos campos: pendiente de documentar antes de liberar.
- Suite completa, integración gráfica en macOS/Windows y prueba de migración sobre una copia real de v46: pendientes.

## Límites
- Sigue siendo prototipo local de pruebas.
- Catálogos jurídicos y autoridades no son todavía catálogos oficiales completos.
- Los campos adicionales se guardan de forma persistente, pero el resto de módulos no está totalmente integrado con ellos.
- Correo, WhatsApp, pagos, suscripciones, sincronización de producción y actualizaciones centralizadas requieren integración y pruebas externas.
- No incluye aplicaciones Android/iPhone ni instaladores nativos firmados/notarizados.
- No usar con datos sensibles o expedientes reales.
