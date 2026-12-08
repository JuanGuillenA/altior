# ALTIOR v50 — Guía de conexiones para dejar listo el producto

Este archivo distingue entre configuración que puede hacer la propietaria y trabajo de desarrollo/despliegue. No pegar secretos, contraseñas, claves privadas ni datos de clientes en el código o en el chat.

## 1. Correo Gmail / Google Workspace
- Crear un proyecto en Google Cloud Console: https://console.cloud.google.com/
- Habilitar Gmail API y configurar pantalla de consentimiento OAuth.
- Registrar el identificador OAuth de escritorio o web según la arquitectura definitiva.
- Para OAuth web se necesita dominio HTTPS y URI de redirección exacta.
- Probar lectura, envío, renovación/revocación del token y alcance mínimo.
- No almacenar la contraseña de Gmail; guardar tokens con cifrado y mecanismo seguro del sistema operativo/servidor.

## 2. Outlook / Microsoft 365
- Registrar una aplicación en Microsoft Entra: https://entra.microsoft.com/
- Configurar permisos delegados mínimos para Microsoft Graph y URI de redirección.
- Un administrador del tenant puede necesitar consentir permisos.
- Probar bandeja, envío, renovación/revocación de tokens y aislamiento por firma.

## 3. WhatsApp Business
- Portal de desarrolladores: https://developers.facebook.com/
- Requiere una cuenta empresarial de Meta, una aplicación, número de teléfono apto, Phone Number ID, Business Account ID, token y webhook HTTPS verificado para automatización/estados.
- Plantillas y mensajes deben cumplir políticas y consentimiento aplicables.
- WhatsApp personal no equivale a WhatsApp Business Platform; para el personal se puede abrir la aplicación/web con destinatario y texto preparado, sin prometer automatización.
- Los tokens se guardan en servidor/gestor de secretos, nunca en la base local en texto plano.

## 4. Pagos de suscripciones ALTIOR
Antes de conectar pagos, la propietaria debe seleccionar un proveedor que opere en Ecuador y acepte el tipo de negocio/cuenta. Luego se necesitan:
- Cuenta comercial verificada y cuenta bancaria de liquidación a nombre de la entidad/persona comercial correspondiente.
- Planes, precios, moneda, política de renovación, cancelación, reembolso y período de gracia definidos.
- Credenciales de sandbox y producción, API keys y endpoint de webhook HTTPS.
- Validación criptográfica de webhook, idempotencia, reconciliación y pruebas de pagos aprobados, rechazados, duplicados y reembolsos.
- Transferencias bancarias se mantienen pendientes hasta conciliación verificada; no se reactivan licencias solo por subir una captura.
- No guardar número completo de tarjeta ni CVV en ALTIOR.

## 5. Firma electrónica Ecuador
- Portal oficial FirmaEC: https://www.firmadigital.gob.ec/descargar-firmaec/
- Antes de integrar, identificar si el certificado está en archivo .p12/.pfx, token USB o servicio remoto y verificar compatibilidad/API/CLI del proveedor.
- La clave privada y contraseña nunca deben sincronizarse ni guardarse en notas/logs.
- La firma debe verificarse criptográficamente; una imagen de firma no es equivalente.

## 6. Servidor y sincronización
Se necesita infraestructura administrada (servidor/VPS o nube), dominio, TLS/HTTPS, base de datos remota, almacenamiento de documentos, backups cifrados, monitorización, control de acceso, rotación de secretos y política de recuperación. El servidor experimental incluido en el repositorio no se debe exponer a internet sin revisión de seguridad, configuración de secretos y pruebas de aislamiento entre firmas.

## 7. Actualizaciones desde web
Se necesita dominio HTTPS y almacenamiento para paquetes, API de versiones, firma de paquetes, claves de firma protegidas, metadatos de versión/compatibilidad, distribución por licencia/canal, migraciones reversibles, copia previa y recuperación. La firma de actualización debe validarse en el cliente antes de instalar.

## 8. Instaladores nativos
### macOS
- Para compilar `.app`/`.dmg`, ejecutar `bash packaging/build_macos.sh` en un Mac con Python compatible.
- Para distribución pública sin advertencias de Gatekeeper se necesita Apple Developer Program, certificado Developer ID, firma y notarización; después, probar en un Mac limpio.
- El script `INSTALAR_MAC.command` instala la versión local de pruebas desde el código fuente, pero no es un `.pkg` firmado ni una app notarizada.

### Windows
- Ejecutar `packaging\build_windows.ps1` en Windows con PowerShell y Python 3.
- Para crear el instalador EXE se recomienda instalar Inno Setup: https://jrsoftware.org/isinfo.php
- Para distribución profesional se necesita certificado de firma de código Authenticode y pruebas en un Windows limpio.

### Android / iPhone
El código actual es una aplicación de escritorio Tkinter y no produce aplicaciones móviles. Se necesita desarrollar una interfaz móvil multiplataforma o nativa, probar APIs/almacenamiento móvil, configurar firma Android y cuenta de Google Play; para iPhone se requiere macOS/Xcode, cuenta Apple Developer y distribución por TestFlight/App Store o mecanismo empresarial autorizado.

## 9. SATJE y fuentes judiciales
No se presupone API oficial pública ni autorización de automatización. La conexión debe basarse en un método oficial/permitido y validado. Si no existe acceso autorizado, se debe usar una consulta asistida y registrar claramente que no está sincronizada.

## 10. Datos que debe proporcionar la propietaria en el momento de conectar
1. Proveedor de pagos elegido y cuenta comercial aprobada.
2. Precios/planes y política comercial mensual/anual.
3. Dominio HTTPS bajo su control para OAuth, webhooks, sincronización y actualizaciones.
4. Cuenta/certificados de firma de código para cada plataforma.
5. Tipo de correo y método de autorización deseado.
6. Tipo de certificado de firma electrónica y software actual.
7. Servidor y responsable de mantenimiento.

No se deben enviar contraseñas ni claves privadas por correo/chat; deben cargarse directamente en los paneles oficiales o gestor de secretos del despliegue.
