# ALTIOR 0.68.0-rc14 — Estado real y bloqueos de publicación

## Verificado en el paquete de revisión
- ZIP íntegro y código fuente extraído sin bases de datos reales ni claves privadas detectadas en el paquete.
- Compilación sintáctica de `app.py`, `altior`, `tests` y `tools`.
- Suite automatizada: 278 pruebas aprobadas en el entorno de revisión.
- Prueba de humo de interfaz aprobada cuando se ejecuta bajo Xvfb; no equivale a una aceptación manual de todos los módulos.
- Los servicios de negocio incluyen controles de permiso según la auditoría estática del proyecto.
- El control previo identifica expresamente que la publicación comercial sigue bloqueada.

## Bloqueos obligatorios antes de producción
1. **macOS:** compilar `.app`/DMG en un Mac real, probar en equipo limpio, firmar con Developer ID y notarizar.
2. **Windows:** compilar ejecutable e instalador en Windows real, probar instalación/actualización/desinstalación en equipo limpio y firmar Authenticode.
3. **Móvil:** no hay proyecto nativo Android/iOS en este paquete; el cliente actual es Tkinter de escritorio. Requiere desarrollo separado.
4. **Sincronización:** el servidor incluido es experimental. No está desplegado en infraestructura de producción ni validado con pruebas de recuperación y varios dispositivos reales.
5. **Integraciones:** Gmail/Outlook OAuth, SATJE, SRI/facturación, WhatsApp Business, firma electrónica y pagos no se consideran conectados sin autorización, credenciales y pruebas reales de cada proveedor.
6. **Seguridad y privacidad:** falta auditoría independiente, revisión de cumplimiento LOPDP, validación de cifrado de todos los datos en reposo, pruebas de penetración y recuperación ante desastre.
7. **Aceptación:** ejecutar pruebas manuales de los módulos, roles, migración, respaldo/restauración y actualización en sistemas de destino.

## Criterio de publicación
La suite verde no basta para liberar comercialmente. No usar esta candidata con expedientes reales ni venderla como producto final hasta cerrar los bloqueos, documentar la aprobación técnica/jurídica y pasar la puerta estricta:
`python tools/release_gate.py --strict-release`

El modo estricto debe devolver código distinto de cero mientras existan bloqueos conocidos. No se deben incluir en paquetes bases de datos reales, certificados, claves privadas, tokens ni secretos.
