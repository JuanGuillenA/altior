# ALTIOR — candidata integrada de preliberación (0.65.0-rc5)

Esta carpeta contiene una candidata integrada de desarrollo del cliente de escritorio. **No es una liberación comercial ni debe usarse con expedientes reales.**

## Cambios reales de esta iteración (RC4)

- El servicio principal incorpora controles de permisos por rol para operaciones de clientes, expedientes, agenda, finanzas, biblioteca jurídica y plazos.
- La aplicación vincula la sesión autenticada al servicio principal, también tras volver a iniciar sesión después del bloqueo por inactividad.
- El resumen contable global exige un permiso distinto del registro de movimientos.
- Se añadieron cinco pruebas de autorización por rol; el conjunto llega a 251 pruebas aprobadas.
- El control de calidad actual ejecuta compilación, suite unitaria y smoke UI; conserva bloqueos explícitos de producción.


- Preferencias de tipografía persistentes (familia y tamaño), además de los selectores visuales de color y restauración de paleta ya presentes.
- Calendario principal con navegación mensual y una cuadrícula diaria de horas, con actividades clicables.
- Plantillas jurídicas por firma: crear, editar, archivar y reutilizar; el servicio tiene aislamiento por firma y auditoría.
- Editor de escritos con herramientas básicas de negrita, cursiva, subrayado, fuente y tamaño, más exportación HTML imprimible.
- Metadatos del escrito para autoridad/unidad judicial y abogado responsable, guardados con el escrito y sus versiones.
- Biblioteca/IA Jurídica: búsqueda local de artículos cargados y acciones separadas para búsqueda web, verificación en fuentes oficiales y acceso a la configuración de IA.
- Catálogo ampliado de trámites por materia y preservación de valores históricos no incluidos en el catálogo inicial.
- Almacenamiento documental organizado automáticamente por cliente y expediente, o en una carpeta general si no hay vínculo; campos para autoridad y responsable.
- Selectores visuales de fecha en filtros de reportes, movimiento de fondos, facturación y fechas de licencia.
- Alerta local de vencimiento de suscripción a cinco días y botones de compra mensual/anual que quedan listos para abrir enlaces HTTPS configurados.
- Pruebas de servicios para plantillas, aislamiento, estructura de carpetas y persistencia de metadatos.

## Instalación de desarrollo

### macOS
1. Descomprime el paquete.
2. Abre Terminal y entra en la carpeta donde descomprimiste ALTIOR.
3. Ejecuta `bash INSTALAR_MAC.command`.
4. Inicia con `"$HOME/Applications/ALTIOR-RC-integrada.command"`.

### Windows
1. Instala Python 3.10 o posterior con Tkinter.
2. Ejecuta `INSTALAR_WINDOWS.bat` y después `INICIAR_WINDOWS.bat`.

## Validación ejecutada en este entorno (RC4)

- `python -m compileall -q app.py altior tests`: correcto.
- `python -m unittest discover -s tests -q`: 251 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobado para las pantallas cubiertas; además, la puerta de calidad ejecutó `tools/smoke_ui_rc2.py` y renderizó 26 de 26 módulos en una base temporal aislada.
- `python tools/release_gate.py`: 7 de 7 comprobaciones automatizadas aprobadas; el informe mantiene bloqueos explícitos de producción.
- Informe detallado: `docs/RESULTADO_QA_RC2.md`.

Las pruebas no sustituyen validación manual en macOS/Windows, pruebas de proveedor ni auditoría independiente de seguridad.

## Servicios que aún requieren configuración externa o desarrollo adicional

- Correo real: OAuth de Google/Microsoft y prueba de lectura/envío.
- WhatsApp Business API: cuenta Meta, número, token y webhook; WhatsApp personal solo abre el canal local compatible.
- Pagos de suscripción: proveedor con checkout HTTPS y webhook de confirmación. Los botones usan `ALTIOR_CHECKOUT_URL_MONTHLY` y `ALTIOR_CHECKOUT_URL_ANNUAL`; sin esas URLs no se inicia un cobro. No se guardan datos de tarjeta.
- Firma electrónica: integración con FirmaEC/token/servicio compatible y verificación criptográfica real.
- Sincronización: el backend experimental debe desplegarse con HTTPS, credenciales, almacenamiento privado, monitoreo y pruebas de restauración; no está conectado a una nube de producción.
- Actualizaciones centralizadas: falta el servicio de publicación, firma de paquetes, canal de actualización y recuperación de versiones.
- Aplicaciones móviles Android/iPhone e instaladores nativos firmados/notarizados: no están incluidos como binarios compilados.
- Biblioteca jurídica: el índice local solo cubre normas/artículos que se carguen; OCR, importación integral de PDF/web y actualización automática de vigencia requieren desarrollo y pruebas adicionales.
- Revisión de permisos de servicios auxiliares, cifrado de datos locales y pruebas de seguridad de producción. La autorización añadida en RC4 cubre el servicio principal, no todos los servicios auxiliares.

No se debe interpretar la presencia de un botón como prueba de que un proveedor externo está conectado. No usar con datos sensibles hasta completar estos hitos.


## v63: prevención de importaciones jurídicas duplicadas
La Biblioteca Jurídica ahora compara la huella SHA-256 de un archivo contra las referencias de importaciones previas dentro de la misma firma y avisa antes de volver a importarlo. La detección es una advertencia, no un bloqueo: puede ser válido asociar el mismo archivo a más de una fuente.

## Cambios acumulados hasta v64

La candidata conserva los cambios funcionales de v64, corrige etiquetas de versión incoherentes y añade una puerta estática de preliberación.
La restauración de respaldos integrales ahora valida entradas ZIP, rutas, enlaces simbólicos, tamaño descomprimido, ratios de compresión, manifiesto y coincidencia exacta de los archivos incluidos. Consulta `docs/ESTADO_IMPLEMENTACION_V64.md` y `RESULTADOS_PRUEBAS_V64.txt`. Esta sigue siendo una versión de desarrollo.


## RC5: autorización del servicio documental

Ver `CHANGELOG_RC4.md` e `INFORME_PRELIBERACION_RC4.md`. La candidata sigue sin estar autorizada para producción; los permisos de servicios auxiliares, cifrado local, integraciones productivas, sincronización desplegada y binarios nativos firmados siguen pendientes.


## RC5: autorización del servicio documental

El servicio documental ahora aplica `documents.read` y `documents.write` según el rol autenticado. La aplicación propaga el contexto de sesión al iniciar sesión y después de una sesión inactiva. Se agregaron pruebas para lectura, modificación y denegación por rol desconocido.

Ver `CHANGELOG_RC5.md` e `INFORME_PRELIBERACION_RC5.md`. El producto continúa siendo una candidata de desarrollo, no autorizada para producción.
