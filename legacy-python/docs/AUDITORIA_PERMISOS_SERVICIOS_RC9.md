# Auditoría estática de permisos de servicios — RC9

## Resultado

El análisis AST de las clases `*Service` encontró **0 operaciones públicas de negocio sin decorador `_requires`**. Permanecen 13 métodos públicos sin ese decorador, todos clasificados como infraestructura de sesión/autorización, creación inicial de firma, autenticación o utilidades estáticas de permisos. La puerta de calidad aplica esta clasificación explícita.

## Cobertura añadida

- Catálogo de autoridades: lectura `legal.read`; cambios `legal.write`.
- Respaldos y restauración: `backups.manage`.
- Facturación local: lectura/escritura financiera.
- Integraciones: lectura `integrations.read`; configuración y verificación `integrations.manage`.
- Registros SATJE: lectura/escritura de expedientes.
- Licencias: `license.manage`.
- Reportes: `reports.read`.
- Usuarios: `users.manage`, excepto autenticación.
- Configuración de firma: `firm.configure`.
- Solicitudes de firma: lectura/escritura documental.
- Sincronización: lectura `sync.read`; operaciones de cola y conflicto `sync.manage`.
- Plantillas: lectura/escritura documental.

## Pruebas negativas

Se añadieron pruebas que verifican denegación sin sesión obligatoria, denegación a solo lectura para crear plantillas, restricciones de asistente al modificar el catálogo, restricciones de abogado al cambiar configuración de firma y restricciones al configurar integraciones.

## Riesgos aún no cerrados

La presencia de decoradores no prueba que la matriz de permisos sea correcta en todos los escenarios. Se requiere revisar autorización por entidad/caso, aislamiento multiempresa, posibles rutas alternativas de acceso, operaciones indirectas y servicios de sincronización en despliegue. La autenticación local y el control de roles no equivalen a una auditoría de seguridad independiente.
