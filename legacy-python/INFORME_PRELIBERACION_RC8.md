# ALTIOR RC8 — Informe de preliberación

**Estado:** candidata de desarrollo; no es una versión comercial final.

## Cambios de esta etapa

Se reforzaron los permisos de los archivos de respaldo integral y de los elementos restaurados en sistemas POSIX. La restauración mantiene su estrategia de destino nuevo, evita sobrescribir una instalación existente y verifica el contenido antes de copiarlo.

## Evidencia de pruebas

- Compilación Python: aprobada.
- Pruebas de respaldo integral: 6 aprobadas.
- Suite completa: 264 aprobadas.
- Smoke test visual: aprobado en Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.

## Riesgos y bloqueos abiertos

1. Los documentos de trabajo no están cifrados en reposo de manera general; los respaldos integrales sí usan cifrado autenticado.
2. Deben auditarse todos los servicios y la separación entre firmas con pruebas negativas y revisión independiente.
3. Debe validarse la sincronización en un despliegue real con múltiples dispositivos, fallos de red y conflictos.
4. Las integraciones productivas (SATJE, correo, WhatsApp Business, SRI/facturación y firma electrónica) requieren cuentas, credenciales, proveedores y pruebas reales.
5. Los scripts de instalación no equivalen a instaladores comerciales firmados/notarizados; las aplicaciones Android/iOS requieren trabajo de cliente móvil y pruebas en dispositivos.
6. No se han ejecutado pruebas de aceptación completas en todas las pantallas y sistemas operativos destino.

## Decisión

No autorizar aún el uso con expedientes reales ni declarar versión comercial final. Continuar con un diseño de cifrado de documentos en reposo que incluya gestión de claves y recuperación segura, sin introducir una clave junto a los archivos que anule la protección.

## Hallazgo adicional de revisión estática

El inventario `docs/AUDITORIA_PERMISOS_SERVICIOS_RC8.md` identifica 54 métodos públicos de clases `*Service` sin decorador `_requires`. Esto no demuestra por sí solo que todos sean vulnerables, pero confirma que no debe asumirse que el control de permisos esté completo. Cada método requiere clasificación y pruebas de autorización antes de producción. La puerta de calidad verifica compilación, pruebas y navegación; no certifica que todos estos métodos estén protegidos.
