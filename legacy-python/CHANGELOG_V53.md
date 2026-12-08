# ALTIOR v53 — Iteración de catálogo de autoridades

## Implementado en esta iteración
- Nuevo servicio `AuthorityCatalogService`, con datos aislados por firma.
- Catálogo semilla de tipos de autoridades y niveles de instancia: primera instancia, segunda instancia, casación, administración, fiscalía y asistencia jurídica.
- Campos de provincia, cantón, materia, dependencia, URL oficial y fecha de verificación.
- Búsqueda y filtros; crear, editar y desactivar registros sin borrar el historial.
- Auditoría de las operaciones del catálogo.
- Nuevo botón «Catálogo de autoridades» en Expedientes; permite mantener el catálogo y usarlo como base del desplegable de autoridad.
- El catálogo semilla es orientativo y NO representa un padrón oficial completo de todas las unidades del Ecuador. Debe completarse y verificarse contra fuentes oficiales antes del uso profesional.

## Verificación
- `python -m compileall -q app.py altior tests`: aprobado.
- `python -m unittest discover -s tests -q`: 215 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado; smoke test existente de Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Pendiente
La implementación completa del catálogo oficial, la consulta automática de fuentes oficiales, la integración de correo/WhatsApp Business, pasarela de pagos real, firma electrónica, servidor de sincronización productivo, servidor de actualizaciones y aplicaciones móviles no queda resuelta por esta iteración.
