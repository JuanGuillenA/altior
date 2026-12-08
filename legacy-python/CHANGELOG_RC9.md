# ALTIOR RC9 — Registro de cambios

## Objetivo

Cerrar el hallazgo estático de métodos de servicios de negocio sin autorización explícita identificado en RC8.

## Cambios implementados

- Añadí controles explícitos de permiso a operaciones de catálogo de autoridades, respaldos, respaldos integrales, facturación local, integraciones, registros SATJE, licencias, reportes, usuarios, configuración, firma electrónica, sincronización y plantillas.
- Extendí el decorador de autorización para servicios que no implementaban su propio método `require_permission`, con denegación si la sesión es obligatoria y no existe rol.
- Propagué el usuario y rol autenticados a los servicios protegidos al iniciar sesión y después del bloqueo por inactividad.
- Mantuve el flujo de inicio de sesión y creación inicial de administrador disponible antes de autenticar; tras el acceso, los servicios pasan a exigir sesión.
- Añadí pruebas negativas de permisos para plantillas, configuración de firma, catálogo jurídico e integraciones.
- Actualicé la puerta de calidad para revisar mediante AST que los métodos públicos de negocio de las clases `*Service` tengan permiso explícito.
- Actualicé la versión de candidata a `0.68.0-rc9`.

## Límites conocidos

La auditoría estática no demuestra por sí sola la ausencia de vulnerabilidades. Deben revisarse los flujos de autorización de extremo a extremo, los permisos por entidad/caso, el aislamiento de firmas, la seguridad del sistema de archivos, las integraciones externas y los despliegues productivos.
