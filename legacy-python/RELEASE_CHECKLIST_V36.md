# ALTIOR v36 — Control previo a liberación

## Controles automáticos de desarrollo
- [x] Manual de usuario español en Markdown, PDF y DOCX.
- [x] Compilación Python.
- [x] Suite automatizada de pruebas.
- [x] Script reproducible `tools/pre_release_check.py`.
- [x] Comprobación de ausencia de bases SQLite y claves privadas dentro del paquete fuente.

## Bloqueos que impiden liberación comercial
- [ ] API desplegada y endurecida en infraestructura de producción.
- [ ] Autenticación de producción, MFA, rotación y administración segura de secretos.
- [ ] Autorización por recurso y acción validada del lado servidor.
- [ ] Sincronización integral de entidades, adjuntos, borrados y versiones en varios dispositivos.
- [ ] Pruebas de carga, concurrencia multi-proceso, recuperación ante desastre y auditoría independiente.
- [ ] Clientes nativos Android/iOS y pruebas en dispositivos reales.
- [ ] Instaladores firmados/notarizados para Windows/macOS.
- [ ] Integraciones oficiales de SATJE, SRI, correo, WhatsApp Business, firma y pagos verificadas.
- [ ] Revisión de privacidad, contratos de encargados, retención y cumplimiento aplicable.
- [ ] Prueba de aceptación con usuarios y manual actualizado a la versión efectivamente liberada.

El script puede pasar sus controles de desarrollo y aun así mantener `release_allowed: false`. No usar con expedientes reales ni exponer la API a Internet.
