# ALTIOR — Manual de usuario y administración (borrador de desarrollo)

**Versión documental:** 0.68.0-rc14 · **Idioma:** español · **Estado:** candidata de escritorio en validación; no autorizada para producción.

> **Estado de esta candidata (28 de octubre de 2026):** la suite automatizada local registrada para esta copia ejecuta 278 pruebas aprobadas y el smoke test de interfaz cubre los módulos indicados en su salida. Esto no demuestra funcionamiento en equipos limpios ni reemplaza validaciones de macOS/Windows, integraciones de proveedores, auditoría independiente o certificación de seguridad. Los instaladores firmados/notarizados y las aplicaciones móviles no están incluidos en este ZIP.

> **Importante:** este manual describe el paquete de desarrollo. No certifica que ALTIOR esté listo para expedientes reales o uso comercial. Antes de usar información real deben completarse la revisión independiente de seguridad, la API de producción, el despliegue, las pruebas de aislamiento, la firma de instaladores y las integraciones autorizadas.

## 1. Requisitos y preparación

- Equipo con Python 3.10 o posterior y Tkinter.
- Dependencias de `requirements.txt`.
- Para pruebas de sincronización, un servidor experimental local. No publicarlo en Internet.
- No copie bases de datos reales ni certificados al directorio del paquete.

## 2. Instalación de desarrollo

1. Descomprima el paquete en una carpeta de trabajo.
2. Abra una terminal en la carpeta raíz.
3. Cree un entorno virtual: `python -m venv .venv`.
4. Active el entorno virtual según su sistema operativo.
5. Instale dependencias: `python -m pip install -r requirements.txt`.
6. Inicie la aplicación: `python app.py`.
7. Para ejecutar pruebas: `python -m unittest discover -s tests -v`.
8. Para verificar sintaxis: `python -m py_compile app.py altior/*.py`.

Los scripts de `packaging/` preparan compilaciones en el sistema operativo de destino. No equivalen a instaladores firmados, notarizados ni certificados.

## 3. Primer inicio y datos

La aplicación crea su base de datos en la carpeta de datos de usuario indicada por `altior/database.py`. Para pruebas aisladas, utilice una base temporal. No reemplace `altior.db` ni ninguna base preexistente con una base de demostración.

Antes de una migración: cierre ALTIOR, haga una copia verificada de la base y documentos, trabaje sobre una copia, compruebe integridad y recuentos antes/después y mantenga la copia original sin modificar hasta aceptar la migración.

## 4. Firmas, clientes y expedientes

- Cada registro operativo debe pertenecer a una firma (`firm_id`).
- Cree primero el cliente y luego vincule el expediente a ese cliente.
- Los códigos nuevos usan `ALT-AAAA-NNNN`; no cambie ni reutilice códigos históricos.
- Revise código, cliente, materia, autoridad, estado y fechas antes de guardar.
- El archivo lógico de un expediente no equivale a borrado físico.
- Los datos recibidos por sincronización no se aplican automáticamente: deben revisarse y, para entidades compatibles, marcarse como Revisado y aplicarse mediante el servicio de reconciliación.
- Si ya existe un registro local distinto, el servicio crea un conflicto en lugar de sobrescribirlo.

## 5. Agenda, audiencias y plazos

Registre tipo, título, fecha, prioridad, responsable y vínculos al expediente/cliente. Verifique manualmente los plazos legales contra la norma vigente y el expediente. Las fechas calculadas automáticamente no deben tratarse como criterio jurídico definitivo sin validación profesional. Considere feriados, reglas de notificación, suspensión de términos y normativa específica.

## 6. Documentos y escritos

Importe documentos únicamente desde ubicaciones autorizadas. Compruebe que cada documento esté asociado al expediente correcto. El módulo de integridad usa SHA-256 para detectar cambios respecto de una huella registrada; una huella no prueba autoría, validez legal ni autenticidad de una firma electrónica. Mantenga originales y versiones, y no sobrescriba documentos probatorios.

## 7. Biblioteca jurídica e IA

Registre fuente, emisor, número, fecha, versión y URL oficial. Marque como verificada una norma solo después de contrastarla con la fuente oficial. Los resultados generados por IA son apoyo de trabajo: confirme vigencia, citas, artículos y contexto antes de incorporarlos a un escrito. No cargue información confidencial en servicios externos sin autorización y evaluación de privacidad.

## 8. Honorarios, fondos de terceros y contabilidad

Registre acuerdos, pagos, saldos y comprobantes con importes y fechas correctos. Los fondos de terceros deben mantenerse separados de los ingresos propios y conciliarse con sus comprobantes. La información contable del prototipo no reemplaza una revisión contable ni la obligación de cumplir las normas tributarias ecuatorianas.

## 9. SATJE y otras integraciones

### SATJE / Función Judicial
El prototipo admite registros y asociación manual de documentos. No se debe asumir que existe consulta automática oficial. Utilice únicamente métodos permitidos y credenciales autorizadas. No automatice la evasión de controles ni guarde contraseñas judiciales en texto plano.

### Correo
La conexión real depende de OAuth o de la configuración IMAP/SMTP autorizada y de los permisos del proveedor. No dé por enviado un correo hasta comprobar la respuesta del proveedor.

### WhatsApp
El módulo prototipo prepara enlaces y registra acciones manuales. No equivale a WhatsApp Business Platform y no confirma entrega. La mensajería automatizada requiere un proveedor oficial, credenciales y consentimiento.

### Facturación SRI y firma electrónica
Se requiere proveedor compatible, certificados vigentes, autorización y pruebas en el entorno correspondiente. Un borrador offline no es una factura autorizada. No almacene claves privadas sin una solución segura y aprobada.

### Pagos y suscripciones
Un comprobante adjunto no significa que el pago esté confirmado. La activación automática requiere confirmación verificable de una pasarela o revisión administrativa documentada.

## 10. Trabajo sin conexión y sincronización

- Los cambios locales pueden quedar en una cola pendiente.
- Al restablecer conexión, el transporte experimental puede enviar eventos y descargar eventos remotos.
- Las respuestas y la firma deben coincidir con la sesión configurada.
- Los eventos descargados quedan pendientes de revisión; no se aplican automáticamente.
- En v31, la pantalla Sincronización permite revisar o rechazar eventos entrantes, aplicar los que ya fueron revisados y consultar/resolver conflictos explícitos.
- La aplicación controlada de eventos solo admite clientes, expedientes y agenda. Otros tipos se rechazan por falta de adaptador específico.
- Para resolver un conflicto, elija conservar la versión local o aceptar campos remotos permitidos y escriba una justificación. La resolución queda auditada; no hay mezcla automática campo a campo.
- Un conflicto no se resuelve sobrescribiendo: se conserva evidencia para revisión.
- El servidor es experimental. La API valida tipos admitidos, ID, fecha, hash y tamaño de payload (1 MB por evento), pero esto no sustituye controles de producción. No exponga el servicio a Internet ni lo use con datos reales.

## 11. Respaldos y recuperación

1. Cierre la aplicación antes de una copia manual.
2. Genere el respaldo cifrado desde el módulo disponible o siga el procedimiento de administración.
3. Conserve la contraseña en un gestor seguro; no se puede recuperar si se pierde.
4. Verifique la integridad de la copia.
5. Pruebe restaurar en una carpeta separada.
6. Compruebe base, documentos, recuentos y permisos antes de aceptar la recuperación.
7. Mantenga una copia independiente y protegida contra modificación.

El respaldo integral cubre la base y los documentos administrados por el mecanismo incluido. No se debe asumir que incluye archivos almacenados fuera de la carpeta documental administrada.

## 12. Usuarios, permisos y seguridad

Use cuentas individuales, mínimo privilegio y contraseñas únicas. Cierre sesión al abandonar un equipo. No comparta credenciales. El prototipo incorpora controles iniciales, pero no equivale a una plataforma auditada: faltan controles completos de servidor, MFA de producción, gestión de secretos, revisión de dependencias y auditoría independiente.

## 13. Reportes y exportaciones

Antes de compartir un reporte, verifique firma, rango de fechas, destinatario y confidencialidad. Guarde las exportaciones en ubicaciones autorizadas y elimine copias temporales conforme a la política de retención de la firma.

## 14. Solución de problemas

- **No abre:** compruebe Python, dependencias, permisos de la carpeta de datos y mensajes de terminal.
- **Base bloqueada:** cierre instancias duplicadas y espere a que termine una operación; no borre archivos WAL/SHM mientras SQLite está activo.
- **Error de sincronización:** compruebe conectividad, URL HTTPS, token, firma configurada y estado de la cola. No reenvíe manualmente eventos con nuevos identificadores para sortear errores.
- **Conflicto:** revise las versiones local y remota, documente la decisión y aplique solo mediante el flujo autorizado.
- **Archivo alterado:** conserve el archivo original y la evidencia; no recalibre la huella para ocultar una modificación.
- **Respaldo no abre:** compruebe contraseña y archivo, y pruebe con una copia; nunca sobrescriba la única base disponible.
- **Integración no funciona:** registre proveedor, hora, código de error y entorno; no incluya tokens ni contraseñas en el reporte.

## 15. Estado de la sincronización en v35
El servidor experimental cierra conexiones SQLite correctamente y serializa la recepción de eventos para evitar duplicados concurrentes. Los tokens se almacenan como hashes, admiten revocación y expiración opcional. La provisión por entorno es únicamente para desarrollo. Estas medidas no reemplazan una identidad de producción, MFA, administración segura, pruebas multi-servidor ni auditoría independiente.

## 16. Control previo a liberación
La carpeta incluye `tools/pre_release_check.py`. Ejecútelo desde la raíz con `python tools/pre_release_check.py`; revisa los archivos requeridos, la presencia de archivos sensibles en el paquete, la compilación y las pruebas automatizadas. Aunque esos controles pasen, el informe mantiene la liberación bloqueada hasta completar los requisitos de producción indicados a continuación.

## 17. Funciones pendientes de producción

- API desplegada y endurecida con autenticación, autorización por entidad y monitorización.
- Sincronización integral de todas las entidades, versiones y conflictos con pruebas multi-dispositivo.
- Clientes móviles nativos Android/iOS.
- Instaladores firmados/notarizados para Windows/macOS.
- Conexiones oficiales y verificadas de SATJE, SRI, correo, WhatsApp Business, firma y pagos.
- MFA, gestión central de secretos, análisis de vulnerabilidades y auditoría independiente.
- Validación de cumplimiento de LOPDP, retención, contratos con proveedores y recuperación ante desastre.

## 18. Soporte y reporte de incidentes

Incluya versión, sistema operativo, pasos reproducibles y mensaje de error. No envíe bases de datos, expedientes, certificados, tokens ni contraseñas por canales de soporte no autorizados. Ante una posible exposición, preserve registros y siga el procedimiento de respuesta a incidentes de la organización.


## 17. Instalación de escritorio preparada en v37

### Windows
La plantilla de compilación está en `packaging/build_windows.ps1`. Debe ejecutarse en Windows. Si Inno Setup está instalado, el script intenta crear el instalador desde `packaging/ALTIOR_windows.iss`. El instalador aún requiere firma de código y pruebas en un equipo limpio antes de distribuirse.

### macOS
Ejecute `bash packaging/build_macos.sh` en un Mac. El script produce una app `.app` con PyInstaller. Para distribución a otros usuarios se requieren firma Developer ID, notarización de Apple y pruebas de compatibilidad. La compilación de macOS no se puede validar desde un host Linux.

### Qué significa “listo para conectar” en integraciones
ALTIOR puede preparar el diseño y los puntos de configuración de los conectores, pero la conexión efectiva requiere las credenciales y autorizaciones oficiales del titular, el alta en el portal del proveedor, permisos mínimos, URLs de retorno/webhooks, pruebas en sandbox y una verificación de extremo a extremo. No pegue claves API en el código ni en documentos; utilice el mecanismo seguro de secretos del entorno de despliegue. Pagar un servicio no sustituye esos pasos técnicos.

### Actualización y conservación de datos
Antes de instalar una nueva versión, cierre ALTIOR y haga una copia verificada de la base y los documentos administrados. No desinstale ni borre la carpeta de datos de usuario como método de actualización. Instale la versión nueva, valide la apertura y los recuentos y conserve la copia anterior hasta aceptar la actualización.


## 18. Prueba de integración de sincronización (administración técnica)

Para ejecutar las pruebas automatizadas de integración, active el entorno virtual y ejecute `python -m unittest tests.test_sync_end_to_end -v`. Estas pruebas crean bases temporales, verifican el envío de un evento de cliente a la API experimental y su recepción en la bandeja de un segundo dispositivo de prueba. También verifican reintentos idempotentes y rechazo de un token inválido. No se usan datos reales ni se contacta un servidor remoto. Un resultado correcto no certifica sincronización de producción.
