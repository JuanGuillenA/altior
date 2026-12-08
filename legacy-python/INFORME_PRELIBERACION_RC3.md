# Informe de preliberación — ALTIOR RC3

**Fecha:** 22 de octubre de 2026  
**Estado:** Candidata de preliberación; no aprobada para producción con expedientes reales.

## Cambios verificados en RC3
1. Se aplican permisos restrictivos a carpetas y archivos locales cuando el sistema operativo admite los modos POSIX.
2. Se añade limpieza del archivo copiado si falla el registro en base de datos o la auditoría durante `add_file`.
3. Se aplica el modo restrictivo a archivos importados mediante sincronización experimental.
4. Se añaden dos pruebas específicas de protección local y limpieza ante error.

## Resultados
- Compilación: aprobada.
- Pruebas unitarias: 246 aprobadas.
- Smoke UI disponible: aprobado para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Riesgos abiertos
- No hay cifrado de documentos en reposo gestionado por la aplicación.
- La seguridad debe validar permisos en la capa de servicios, sesiones y aislamiento multi-firma; la interfaz no es una frontera de seguridad suficiente.
- Las integraciones externas requieren credenciales, cuentas, proveedores y pruebas productivas reales.
- La sincronización requiere despliegue y pruebas de extremo a extremo con varios dispositivos.
- Faltan pruebas completas en los sistemas objetivo, firma/notarización de instaladores y arquitectura nativa para móviles.
- La prueba de humo no representa cobertura funcional de todos los módulos.

## Recomendación
No cargar expedientes reales ni datos personales/confidenciales hasta completar revisión de seguridad, cifrado/gestión de claves, validación de autorización en servicios, recuperación de respaldos y pruebas de despliegue.
