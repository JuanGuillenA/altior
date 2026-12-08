# ALTIOR RC7 — Informe de preliberación

**Estado: candidata de desarrollo; NO es versión final comercial.**

## Resultados de este entorno
- Compilación Python: aprobada.
- Suite unitaria: 263 pruebas aprobadas.
- Prueba visual existente: aprobada; cubre únicamente Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Puerta estática de preliberación: ver `RESULTADO_PRELIBERACION_RC7.txt`.

## Cambio de seguridad
En la aplicación interactiva, los servicios de expedientes/clientes, documentos, correo y WhatsApp se configuran para denegar operaciones protegidas cuando no hay sesión autenticada. Se añadieron pruebas para cada servicio. El modo de mantenimiento/prueba sin sesión continúa disponible en las instancias que no activan `session_required`; esa posibilidad debe mantenerse restringida en el despliegue.

## Bloqueos críticos pendientes
1. Revisar autorización en todos los servicios auxiliares y probar separación entre firmas en cada consulta y mutación.
2. Implementar cifrado de documentos en reposo y gestión segura de claves, con pruebas de recuperación.
3. Validar respaldos/restauración y recuperación de errores en escenarios reales.
4. Desplegar y auditar el servidor de sincronización; probar conflictos y transferencia de todos los datos y archivos.
5. Validar integraciones reales: OAuth de correo, SATJE, WhatsApp Business, SRI/facturación y firma electrónica criptográfica.
6. Generar y probar instaladores firmados/notarizados para Windows/macOS y clientes Android/iOS.
7. Completar pruebas de interfaz y aceptación funcional en sistemas de destino, revisión de privacidad y auditoría independiente.

## Recomendación
No utilizar con expedientes reales o información confidencial hasta cerrar los bloqueos, validar el modelo de amenazas y realizar pruebas en los equipos y proveedores de destino.
