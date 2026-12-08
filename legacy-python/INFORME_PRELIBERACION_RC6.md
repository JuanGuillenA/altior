# ALTIOR RC6 — Informe de preliberación

**Estado: candidata de desarrollo; no apta aún para producción.**

## Resultado de ejecución
- Compilación de Python: aprobada.
- Suite automatizada completa: 258 pruebas aprobadas.
- Smoke test visual disponible: aprobado en Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica. No cubre todos los flujos visuales de los 26 módulos.

## Alcance de esta etapa
Se reforzaron las comprobaciones de permisos para correo y WhatsApp en la capa de servicios. Los servicios ahora conservan actor y rol de la sesión, y la aplicación actualiza esa información tras el login y al reabrir una sesión bloqueada por inactividad. Las pruebas verifican que ciertos roles no autorizados no puedan ejecutar operaciones de escritura y que las lecturas respeten la matriz actual.

## Riesgos y bloqueos que continúan
1. Auditar y unificar autorización en todos los servicios auxiliares; el modo `role=None` continúa permitido para compatibilidad, por lo que no debe considerarse un límite de seguridad suficiente en una distribución productiva.
2. Cifrado de documentos en reposo y administración segura de claves: pendiente. Los respaldos cifrados no equivalen a cifrado transparente de todos los documentos almacenados.
3. Pruebas de recuperación y restauración en sistemas destino reales: pendientes.
4. Sincronización y servidor aún requieren despliegue, pruebas multiusuario y revisión de seguridad.
5. Integraciones oficiales de correo, WhatsApp Business, SATJE, firma electrónica y facturación requieren proveedores, credenciales, permisos y validación real.
6. Instaladores firmados/notarizados y aplicaciones Android/iOS nativas no están certificados por esta suite.
7. Revisión independiente de privacidad y seguridad pendiente.

No usar con expedientes reales o información confidencial hasta resolver los bloqueos y validar el entorno de producción.
