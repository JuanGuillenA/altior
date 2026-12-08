# Estado de implementación ALTIOR v52

## Implementado y probado en esta iteración

- Servicio de plantillas jurídicas con operaciones crear/leer/editar/archivar, aislamiento por firma y auditoría.
- Migración aditiva para `body_html`, autoridad y abogado responsable en escritos y sus versiones.
- Editor de escritos con formato básico y exportación HTML imprimible.
- Búsqueda de artículos jurídicos cargados localmente y botones diferenciados de búsqueda web, verificación oficial y conexión de IA pendiente.
- Estructura automática de documentos por cliente/expediente o carpeta general; se mantiene compatibilidad con documentos antiguos en raíz.
- Metadatos de autoridad y responsable en documentos.
- Preferencias persistentes de tipografía y selector de fecha en formularios adicionales.
- Cuadrícula horaria diaria en el calendario de Inicio.
- Catálogos ampliados de trámites y preservación de valores históricos al editar.
- Avisos de vencimiento de licencia y botones de checkout mensual/anual que requieren URL HTTPS del proveedor.

## Resultados de pruebas

- 211 pruebas unitarias/de integración: aprobadas.
- Smoke test de interfaz en Xvfb: aprobado para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Compilación sintáctica: aprobada.

## Pendiente para cumplir la especificación completa

1. Completar catálogo oficial y mantenible de autoridades/unidades judiciales por provincia, cantón, materia e instancia; validar legalmente los procedimientos y subtrámites.
2. Completar edición/formato jurídico (alineación real, sangrías, márgenes, interlineado, plantillas oficiales, DOCX/PDF y formato persistente al reabrir un escrito).
3. Terminar indexación de archivos PDF, OCR, importación de fuentes web y actualización/versionado de normas.
4. Implementar la conexión OAuth de correo y los flujos reales de recepción/envío.
5. Configurar y probar WhatsApp Business API; abrir WhatsApp personal no equivale a integración automática.
6. Implementar pasarela de pagos, webhook autenticado e idempotente, conciliación y activación/renovación automática.
7. Implementar integración real de firma electrónica con verificación criptográfica, preservación de originales y comprobación de certificados.
8. Desplegar sincronización productiva con TLS, autenticación, aislamiento multiempresa, copias de seguridad y monitoreo.
9. Implementar servidor de actualizaciones con firma de paquetes, canal estable/pruebas, migraciones y rollback.
10. Completar controles administrativos configurables para la visualización de resúmenes financieros y segundo factor/clave adicional.
11. Revisar selectores de fecha en todos los formularios restantes y probar calendario por día/mes/año con edición de eventos.
12. Crear y firmar instaladores nativos para macOS y Windows; crear paquetes móviles Android/iOS.
13. Ejecutar pruebas manuales de aceptación en equipos limpios, revisión de accesibilidad, auditoría de seguridad y pruebas de restauración.

## Límites

El paquete no es una aplicación de producción. No incluye un servidor externo ya desplegado, credenciales de proveedores, certificados de firma, cuenta comercial de pagos ni binarios móviles. Las pruebas automatizadas validan los flujos cubiertos, no certifican las integraciones que siguen pendientes.
