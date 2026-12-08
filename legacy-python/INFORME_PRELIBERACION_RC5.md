# Informe de preliberación — ALTIOR RC5

**Estado:** candidata de desarrollo; no autorizada para producción.

## Resultados observados
- Compilación Python: aprobada.
- Suite unitaria: 254 pruebas aprobadas.
- Prueba visual automatizada: 26 módulos renderizados en entorno temporal.
- Se añadieron tres pruebas de permisos documentales: lectura permitida al rol Solo lectura; modificación denegada; lectura denegada a Contabilidad; denegación por defecto a un rol desconocido.

## Alcance del cambio
El servicio documental ahora recibe el rol de la sesión local y comprueba permisos en operaciones de lectura y escritura. La aplicación transmite la identidad/rol después del login y al reabrir la sesión tras inactividad.

## Bloqueos que siguen abiertos
1. Revisar y proteger los demás servicios auxiliares (correo, WhatsApp, SATJE, firmas, plantillas, sincronización, integraciones, facturación, licencias y respaldos).
2. Implementar cifrado de documentos y base de datos en reposo con gestión de claves y recuperación comprobada.
3. Probar aislamiento entre firmas para todos los tipos de datos, operaciones, rutas de archivos y respaldos.
4. Validar restauración de respaldos en escenarios de fallo y compatibilidad.
5. Desplegar y auditar sincronización real entre dispositivos, incluyendo conflictos, reintentos e integridad de archivos.
6. Validar conexiones productivas y credenciales oficiales de proveedores externos.
7. Generar y probar paquetes nativos firmados/notarizados de escritorio y aplicaciones Android/iOS.
8. Ejecutar auditoría de seguridad independiente, pruebas de privacidad y pruebas manuales en sistemas destino.

**Conclusión:** RC5 mejora el control de permisos documentales, pero no es la versión final comercial. No utilizar con expedientes reales ni documentos confidenciales.
