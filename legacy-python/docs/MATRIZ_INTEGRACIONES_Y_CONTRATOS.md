# ALTIOR — matriz de integraciones y contratos de implementación

Este documento define qué queda preparado en el producto y qué requiere habilitación externa. Una integración no se considera conectada hasta que se disponga de API oficial/autorizada, credenciales, entorno de pruebas y validación funcional con el proveedor.

## Contrato común de adaptadores

Cada integración debe implementarse detrás de una interfaz independiente y no desde la interfaz gráfica:

- `health_check()`: informa `available`, `needs_auth`, `offline` o `error`, con mensaje seguro sin secretos.
- `capabilities()`: enumera operaciones que el proveedor permite realmente.
- `connect()` / `disconnect()`: ciclo de autenticación y revocación; secretos únicamente en almacén seguro del sistema operativo o gestor de secretos.
- `execute(operation, payload, idempotency_key)`: operación explícita, validada, con clave de idempotencia cuando el proveedor la admita.
- `normalize_response(raw)`: transforma respuestas a modelos internos sin perder el identificador externo, fecha, fuente y estado original.
- `audit_event()`: registra usuario, firma, operación, resultado, fecha e identificador externo; nunca registra contraseñas, tokens ni datos de tarjeta.
- `retry_policy()`: reintentos limitados para errores temporales; nunca repetir automáticamente una operación financiera o de presentación legal sin idempotencia comprobada.

## Matriz por proveedor

| Integración | Preparación en ALTIOR | Requisito externo antes de activar | Regla de seguridad / aceptación |
|---|---|---|---|
| SATJE / Función Judicial | Módulo de actuaciones, asociación a expediente, referencias externas, importación manual, hash SHA-256 y estados de revisión. Servicio `JudicialPortalService` aislado. | Confirmación de API, convenio o método autorizado disponible; documentación técnica, cuenta institucional si corresponde y ambiente de pruebas. | No scraping de sesión, no saltar CAPTCHA/controles, no guardar contraseñas judiciales. Verificar proceso y documento antes de registrar plazos. |
| Gmail / Google Workspace | Bandeja/borradores locales, asociación a cliente/expediente y envío SMTP puntual. | OAuth consentido, scopes mínimos y configuración de API; IMAP/SMTP sólo si la política del proveedor lo permite. | Tokens en almacén seguro; no solicitar contraseña de correo dentro de ALTIOR. Prueba de envío, sincronización, revocación y errores. |
| Outlook / Microsoft 365 | Mismo contrato común y modelos de correo internos. | Registro de aplicación, OAuth, permisos mínimos y aprobación de administrador si aplica. | Separar buzones por usuario; respetar revocación y retención. |
| WhatsApp Business Platform | Contactos, autorización, mensajes preparados y registro manual. | Cuenta de Meta Business, número registrado, app aprobada, token y plantillas/permisos exigidos por Meta. | El modo actual `wa.me` es manual; no afirmar envío ni entrega desde un enlace. Webhooks firmados para estado real cuando el proveedor lo permita. |
| Facturación electrónica SRI | Borradores locales y estados diferenciados; datos de factura relacionados con cliente. | Proveedor compatible o integración técnica validada, certificado de firma vigente, ambiente de pruebas y credenciales autorizadas. | Nunca mostrar una factura como autorizada sin respuesta verificable del SRI/proveedor. Cola offline sólo conserva borradores pendientes. |
| Firma electrónica | Solicitudes y registro de evidencia/archivo firmado. | Proveedor certificado/compatible, API/documentación y método de validación criptográfica. | Un archivo y una huella no prueban por sí solos validez de firma. Validar certificado, integridad, cadena y sello de tiempo según proveedor. |
| Pasarela de pagos | Estados de suscripción, registro de pagos y referencias. | Cuenta de comercio, credenciales de sandbox/producción y webhooks firmados. | No almacenar PAN/CVV. Verificar firma del webhook, importe, moneda, orden e idempotencia. Transferencias se validan manualmente hasta conciliación. |
| Sincronización nube | Contrato de datos por firma/usuario, cambios con UUID, metadatos y auditoría. | API propia, autenticación, PostgreSQL administrado, almacenamiento privado, backups y despliegue. | Conflictos explícitos, idempotencia, TLS, cifrado en reposo, borrado lógico y pruebas de recuperación. No sincronizar directamente archivos SQLite entre dispositivos. |
| IA jurídica | Estructura para vincular fuentes y referencias normativas. | Proveedor elegido, revisión de privacidad, términos de tratamiento y API key guardada fuera de la base de datos. | No enviar expedientes confidenciales sin autorización y evaluación de protección de datos. Respuestas citan fuentes recuperadas y requieren revisión profesional. |
| OCR / biblioteca normativa | Metadatos de normas, artículos, documentos y estados de verificación. | Motor OCR local o proveedor aprobado; fuentes oficiales y proceso de actualización. | Conservar documento original, página y hash; marcar OCR como texto extraído y no como transcripción legal certificada. |

## Configuración por entorno

Mantener `development`, `sandbox` y `production` separados. Las URL base, client IDs, scopes, timeouts y límites se configuran fuera del código. Los secretos no se incluyen en `.env` versionados, SQLite, registros, reportes ni paquetes de instalación. La activación de producción requiere pruebas de integración, autorización del titular de la cuenta y procedimiento de revocación.

## Estado de este hito

- **Implementado localmente:** registro asistido SATJE, importación manual de documentos, enlace a expediente, detección de referencias duplicadas dentro de la firma, aislamiento por firma, auditoría y huella documental mediante el gestor documental existente.
- **Preparado a nivel de diseño:** contratos y requisitos de implementación de los proveedores de la matriz.
- **No conectado todavía:** APIs externas, credenciales reales, webhooks, sincronización remota multi-dispositivo, publicación en tiendas, certificación de firma, emisión/autorización SRI y pasarelas de pago.
