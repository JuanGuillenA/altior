# ALTIOR — Resultado de QA de la candidata integrada RC2

**Fecha de ejecución:** 22 de octubre de 2026  
**Ámbito:** entorno de desarrollo Linux con base de datos temporal.  
**Estado:** comprobaciones automatizadas aprobadas; liberación comercial NO autorizada.

## Resultados reproducibles

- `python -m compileall -q app.py altior tests`: correcto.
- `python -m unittest discover -s tests -q`: **244 pruebas aprobadas**.
- `xvfb-run -a python tools/smoke_ui_rc2.py`: **26 de 26 módulos se renderizaron** con una base temporal aislada.
- `python tools/release_gate.py`: **7 de 7 comprobaciones automatizadas aprobadas**. El resultado incluye explícitamente bloqueos de producción; no es una certificación de liberación.
- La prueba de interfaz verifica que cada módulo se puede abrir sin excepción en este entorno. No verifica todos los botones, flujos de datos, integraciones externas, permisos en todas las acciones ni experiencia visual en macOS/Windows.

## Cambios incorporados en RC2

1. Se agregó `tools/smoke_ui_rc2.py`, que recorre los 26 módulos declarados y comprueba que cada pantalla queda activa, usando una base de datos temporal.
2. Se amplió `tools/release_gate.py` para ejecutar compilación, suite unitaria y recorrido de interfaz actual, en vez de basarse únicamente en comprobaciones estáticas.
3. Se registraron los resultados actuales en este informe para evitar confundirlos con cifras históricas de versiones anteriores.

## Bloqueos que siguen abiertos

- No se ha completado una auditoría independiente de seguridad ni una revisión de autorización en cada operación de servicio.
- No se ha verificado cifrado de datos documentales en reposo.
- OAuth y sincronización de correo real requieren configuración y pruebas con cuentas de proveedor.
- SATJE, WhatsApp Business, facturación SRI y firma electrónica necesitan sus integraciones oficiales y pruebas de extremo a extremo.
- El servidor de sincronización no se ha desplegado ni sometido a pruebas de carga, aislamiento entre firmas y restauración en infraestructura de producción.
- No se han generado ni firmado/notarizado instaladores de producción para macOS/Windows ni aplicaciones nativas Android/iOS.
- La biblioteca jurídica requiere verificación de fuente, fecha y vigencia normativa antes de usarse como fuente jurídica autorizada.

## Criterio de uso

Esta candidata es adecuada para continuar pruebas técnicas con datos ficticios. No debe utilizarse con expedientes reales, documentos confidenciales, certificados privados o información personal hasta completar los bloqueos anteriores y realizar validación en los equipos y proveedores de destino.
