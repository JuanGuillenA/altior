# ALTIOR — Especificación maestra de producto
**Versión del documento:** 1.0  
**Fecha:** 21 de octubre de 2026  
**Base revisada:** prototipo de escritorio ALTIOR v46 y observaciones de revisión de pantallas  
**Estado:** especificación funcional consolidada; pendiente de implementación y validación

## 1. Propósito y alcance

ALTIOR será una plataforma de gestión jurídica integral comercializada por su propietaria a firmas y profesionales jurídicos. Debe permitir administrar clientes, expedientes, agenda, documentos, escritos, comunicaciones, biblioteca jurídica y finanzas de cada firma. Debe ser multiplataforma, admitir trabajo local sin conexión cuando sea posible y sincronizar de forma segura cuando exista conectividad.

Este documento consolida los requisitos expresados durante la revisión. Es la referencia principal para diseñar, implementar, probar y aceptar la siguiente etapa. Las funciones que requieran infraestructura, proveedores o autorizaciones externas se identificarán como dependientes de integración; no deben presentarse como activas antes de ser probadas.

### Principios no negociables
1. No perder, sobrescribir ni mezclar datos existentes durante una actualización o migración.
2. Separar estrictamente los datos de cada firma.
3. Aplicar permisos por usuario y registrar las operaciones sensibles.
4. Mantener los módulos integrados dentro del espacio de trabajo de ALTIOR, evitando abrir páginas externas innecesarias.
5. Reutilizar los datos ya registrados mediante listas desplegables con búsqueda, cuando corresponda.
6. Usar selectores visuales de fecha y hora en toda la aplicación.
7. No confundir una acción preparada con una acción efectivamente realizada o confirmada por un servicio externo.
8. No considerar el prototipo v46 apto para datos jurídicos sensibles ni para explotación comercial hasta superar las pruebas, revisiones de seguridad e integraciones de producción.

## 2. Plataformas, arquitectura y operación

- Objetivo de plataformas: macOS, Windows, Android y iPhone.
- Funcionamiento local para las operaciones esenciales que puedan ejecutarse sin internet.
- Sincronización segura con un servidor central cuando haya conexión.
- La aplicación de escritorio Tkinter existente no se considera directamente reutilizable como interfaz móvil. Se deberá evaluar una interfaz multiplataforma y reutilizar la lógica de negocio y los contratos de datos mediante una migración gradual.
- La arquitectura deberá separar interfaz, lógica de negocio, persistencia local, API/servicios remotos e integraciones.
- No se debe copiar una base SQLite activa entre dispositivos como mecanismo de sincronización.
- La selección tecnológica, infraestructura, costes y proveedores deben documentarse antes de iniciar integraciones comerciales.

## 3. Diseño general y navegación

### 3.1 Panel principal
- Mantener un menú lateral con iconos y nombres de módulos.
- La estructura general del panel debe permanecer estable mientras cambia el contenido del módulo seleccionado.
- Los módulos Honorarios y Pagos, Fondos de Terceros, Contabilidad, Correo, WhatsApp, Configuración y los demás deben navegar dentro del espacio de trabajo principal.
- Los formularios y acciones deberán integrarse visualmente con el panel; no abrir páginas externas para cambiar de sección.
- Las ventanas auxiliares solo se utilizarán cuando aporten una función clara y no contradigan la navegación interna requerida.
- El diseño debe permitir desplazamiento, navegación por teclado, contraste suficiente y tamaños de pantalla razonables.

### 3.2 Navegación adelante/atrás
Los botones Atrás y Adelante deben tener una función real, no ser decorativos:
- Atrás vuelve a la vista anterior o al paso anterior, según el contexto.
- Adelante recupera la siguiente vista visitada o avanza el flujo guiado.
- Los botones deben conservar el contexto cuando sea posible.
- Si existen cambios sin guardar, se debe advertir antes de abandonar la vista.
- En formularios multipaso, no se deben borrar datos al avanzar o retroceder.
- Las flechas no deben simular navegación web si la pantalla utiliza un flujo interno diferente.

## 4. Configuración e identidad visual

### 4.1 Identidad de la firma
Permitir configurar nombre de la firma, dirección, teléfono, correo, sitio web y logotipo. El logotipo se seleccionará desde el equipo mediante un botón para cargar imagen; no se debe exigir escribir manualmente una ruta. La aplicación deberá mostrar una vista previa y usar el logo en el encabezado y, cuando corresponda, en escritos, documentos y reportes.

### 4.2 Colores y tipografía
- Ofrecer paletas, muestras de color y selectores visuales; no exigir códigos HEX.
- Permitir seleccionar tipografía, tamaños de texto y opciones de apariencia disponibles.
- Mostrar una vista previa antes de aplicar.
- Los colores actuales de referencia son burdeos `#6D1F2B`, burdeos oscuro `#531720`, beige `#E8DDCB`, fondo marfil `#F7F4EF`, blanco y texto `#292929`; son una referencia inicial, no colores obligatorios.
- Aplicar los cambios de forma coherente a los módulos, encabezados, botones, paneles y formularios.

### 4.3 Botones obligatorios de configuración
- Guardar configuración.
- Vista previa.
- Aplicar y actualizar ahora, sin reiniciar la aplicación.
- Restablecer apariencia predeterminada.
- Los cambios deben conservarse por firma y no afectar a otra firma.

## 5. Clientes y expedientes

### 5.1 Clientes
- Crear, consultar, buscar, editar, archivar y restaurar clientes.
- No eliminar físicamente los registros que deban conservar historial.
- Reutilizar los datos del cliente en los demás módulos mediante listas desplegables con búsqueda.
- Permitir contacto no registrado únicamente en flujos donde sea razonable, sin obligar a crear una ficha completa.
- Proteger los datos personales y controlar los permisos de consulta y modificación.

### 5.2 Expedientes
- Código ALTIOR: `ALT-AAAA-NNNN`, secuencia anual única que no se reutiliza.
- Mantener códigos históricos al editar; archivar no elimina el historial y restaurar conserva la trazabilidad.
- Un cliente puede tener varios expedientes y números de proceso diferentes.
- Al seleccionar un cliente, los campos de expedientes relacionados deben filtrar por ese cliente.
- El número de proceso se podrá seleccionar si ya está registrado para el cliente; si se crea un proceso nuevo, se podrá introducir manualmente.
- Campos mínimos: cliente, código ALTIOR, materia, tipo de trámite, régimen/cuerpo normativo aplicable, tipo de procedimiento, número de proceso, contraparte, autoridad/unidad, instancia, juez o autoridad responsable, estado, fecha de inicio, abogado responsable, notas y documentos relacionados.
- La selección de materia debe actualizar el catálogo de trámites.
- La selección del régimen jurídico debe filtrar los tipos de procedimiento.
- Permitir «Otro / especificar» con registro manual controlado cuando el catálogo no incluya una opción.
- Los catálogos deben poder actualizarse sin cambiar el código del programa.

### 5.3 Materias jurídicas y trámites
El catálogo deberá incluir las ramas acordadas en la especificación original, incluidas, como mínimo, Civil, Familia, Penal, Laboral, Constitucional, Societario, Tránsito, Administrativo, Tributario, Contencioso-administrativo, Contencioso-tributario, Inquilinato, Mercantil y las demás áreas que se definan al validar el catálogo original.

Ejemplos de trámites de Familia: divorcio contencioso, divorcio por mutuo consentimiento, fijación/aumento/disminución de pensión alimenticia, tenencia, régimen de visitas, unión de hecho, reconocimiento o impugnación de paternidad y otros trámites aplicables. Estos ejemplos no constituyen un catálogo jurídico exhaustivo ni una afirmación de procedencia automática.

### 5.4 Procedimientos y régimen jurídico
- Distinguir la materia del tipo de trámite, el régimen jurídico aplicable y el tipo de procedimiento.
- Contemplar catálogos según corresponda: COGEP, COIP, COA, régimen constitucional, Código Tributario y normativa especial.
- Las opciones deberán ser validadas contra la normativa vigente. No ofrecer combinaciones incompatibles como si fueran válidas.
- La aplicación no debe decidir automáticamente un procedimiento legal sin regla verificada y revisión profesional.

### 5.5 Autoridades y unidades
- Incorporar catálogo actualizable de autoridades, unidades judiciales y órganos competentes.
- Contemplar primera instancia, segunda instancia y casación, según materia y competencia.
- Incluir provincia, cantón, dependencia/unidad, autoridad y nivel/instancia cuando corresponda.
- Filtrar por provincia, materia, jurisdicción y nivel de instancia.
- Permitir una autoridad no catalogada mediante ingreso manual controlado.
- No tratar el catálogo como estático: debe existir una vía de actualización y verificación de denominaciones y competencias.

## 6. Calendario, fechas, horas y agenda

### 6.1 Regla global
Toda la aplicación debe usar un selector visual de fecha accesible desde un pequeño icono de calendario junto al campo. El calendario se abrirá en el mismo contexto/formulario, no como página externa. En campos con hora, debe existir un selector visual de hora.

Aplicar a clientes, expedientes, agenda, audiencias, tareas, escritos, documentos, biblioteca jurídica, calculadora de plazos, honorarios, pagos, fondos, contabilidad, suscripciones, correo, historial, configuración y demás módulos donde haya fechas.

### 6.2 Autocompletado
- Completar automáticamente fechas habituales cuando sea seguro, por ejemplo la fecha actual en un nuevo registro.
- Mantener formato de fecha configurable por firma.
- Validar fechas y horas antes de guardar.
- No cambiar silenciosamente una fecha introducida ni convertir una fecha jurídica en fecha local sin dejarlo claro.

### 6.3 Agenda y panel de inicio
- Mostrar calendario con vistas de día, semana y mes, navegación de mes/año y una vista horaria.
- Mostrar nombres de actividades y horas, no únicamente puntos o marcas.
- Al seleccionar una actividad, abrir su detalle o editor dentro del panel.
- Mostrar próximas actividades, audiencias, tareas, vencimientos y alertas en Inicio.
- Mantener prioridades y avisos; distinguir alertas operativas de plazos legales verificados.
- Los paneles del inicio deberán poder configurarse cuando la arquitectura lo permita.

## 7. Escritos, plantillas y documentos

### 7.1 Escritos
- Seleccionar cliente de la lista de clientes guardados; permitir un caso nuevo/no registrado cuando corresponda.
- Seleccionar expediente del cliente, con opción de dejarlo vacío cuando no aplique.
- Elegir autoridad/unidad judicial y abogado responsable.
- Editor con fuente, tamaño, negrita, cursiva, alineación, justificación, sangrías, interlineado y márgenes.
- Plantillas reutilizables para tipos de escritos.
- Historial de versiones y conservación de borradores y documentos firmados.
- Impresión y exportación a formatos compatibles.
- Vinculación directa con Documentos y la carpeta del expediente.

### 7.2 Carpetas automáticas por cliente y expediente
- Crear una estructura documental por cliente y subcarpetas por expediente.
- Guardar automáticamente en la carpeta correcta los documentos generados o adjuntados que estén vinculados a un cliente/expediente.
- Al guardar material no vinculado a cliente, preguntar dónde almacenarlo y permitir carpeta general independiente.
- La interfaz deberá parecer una estructura de carpetas familiar y facilitar buscar, abrir, verificar, archivar y restaurar.
- No sobrescribir documentos probatorios; conservar originales y versiones.

### 7.3 Documentos
- Subir archivos desde computadora o dispositivo móvil.
- Asociar cada documento con cliente, expediente, abogado responsable y autoridad cuando corresponda.
- Buscar, abrir, revisar, archivar y restaurar.
- Guardar metadatos y ubicación administrada.
- Integridad mediante huellas de archivo puede detectar cambios, pero no demuestra por sí sola autoría, autenticidad ni validez legal.
- El almacenamiento local y remoto deberá cifrarse según el diseño de seguridad aprobado.

## 8. Biblioteca jurídica e IA

### 8.1 Biblioteca
- Importar normas, códigos, Constitución, sentencias, jurisprudencia, resoluciones y documentos desde archivos y fuentes web autorizadas.
- Extraer metadatos cuando sea posible y permitir corregirlos manualmente.
- Metadatos: título, tipo, materia, emisor, número/Registro Oficial, fecha de publicación, URL oficial, versión/reforma, fecha de verificación, notas y estado de vigencia.
- Buscar artículo exacto, frase, palabra clave y texto completo; filtrar por materia, emisor, fecha, tipo y estado.
- Mostrar fragmentos y referencia de página; OCR para documentos escaneados cuando sea viable.
- Favoritos, búsquedas recientes y búsqueda sin conexión en documentos descargados.
- Asociar normas con expedientes y escritos.
- Al abrir una norma, mostrarla dentro de ALTIOR cuando sea técnicamente posible; enlace externo como alternativa.
- Diseño dividido: panel izquierdo con cuerpos normativos cargados y panel derecho con norma seleccionada y búsqueda dentro del documento.
- Mantener historial de navegación adelante/atrás en las vistas pertinentes.
- Una norma solo puede marcarse como verificada después de contrastar la fuente oficial.

### 8.2 IA jurídica y búsqueda web
- Separar claramente las acciones «Consultar IA Jurídica», «Buscar en Internet» y «Verificar fuera».
- La búsqueda web no debe depender de contratar IA jurídica.
- La IA puede ser un servicio opcional de pago; la aplicación principal y la biblioteca local deben seguir funcionando sin esa suscripción.
- Las respuestas deben distinguir citas textuales, resúmenes e interpretación; incluir fuentes y advertir cuando no se haya podido verificar la vigencia.
- No enviar datos confidenciales a proveedores externos sin permisos, análisis de privacidad y controles explícitos.

## 9. Calculadora de plazos y términos

- Integrada en el panel, sin ventana externa innecesaria.
- Campos: materia, procedimiento, término/plazo, evento que inicia el cómputo, fecha inicial, duración, unidad, norma aplicable, supuestos y observaciones.
- Permitir seleccionar expediente existente o dejarlo vacío y realizar cálculo independiente.
- Permitir entrada manual de trámite/actuación cuando no exista en los catálogos.
- Permitir editar libremente los parámetros y mostrar el resultado actualizado.
- Si los datos editados difieren de una regla verificada, mostrar advertencia.
- Diferenciar fecha estimada de fecha jurídicamente verificada.
- No afirmar que un cómputo es legalmente correcto sin verificar norma vigente, notificación, feriados, suspensiones y reglas específicas.
- Botón opcional «Vincular a la agenda»: elegir tipo de actividad, fecha/hora, responsable, prioridad y recordatorios.
- Mantener separados el vencimiento jurídico calculado y la fecha/hora de una tarea programada.

## 10. Correo electrónico

- Añadir botón «Vincular correo».
- Asistente de conexión para Gmail/Google Workspace y Outlook/Microsoft 365, según compatibilidad.
- Usar el flujo de autorización del proveedor cuando esté disponible; no guardar contraseñas de correo en texto plano.
- Bandeja de entrada integrada dentro de ALTIOR, con mensajes recibidos, no leídos, enviados y borradores según las capacidades autorizadas.
- Permitir redactar, responder, buscar, archivar y asociar correo con cliente/expediente.
- En Inicio, mostrar avisos de correo recibido con remitente, asunto y hora.
- Al pulsar el aviso, abrir el módulo de correo y el mensaje correspondiente.
- Sincronización de correo sujeta a la API/IMAP/OAuth y permisos del proveedor. Un mensaje preparado no debe mostrarse como enviado si el proveedor no confirmó la aceptación.

## 11. WhatsApp personal y WhatsApp Business

- Permitir seleccionar si se desea abrir WhatsApp personal o WhatsApp Business, según el caso.
- Desplegable de clientes registrados y búsqueda por nombre; teléfono recuperado de la ficha del cliente.
- Desplegable de expedientes vinculados al cliente.
- Plantillas de mensajes, redacción libre y botón para abrir WhatsApp con destinatario/texto preparado cuando sea compatible.
- Registrar autorización del cliente antes de preparar comunicaciones cuando corresponda.
- Registrar fecha, destinatario, mensaje, cliente, expediente y estado.
- Diferenciar «preparado», «registrado manualmente como enviado» y «confirmado por integración».
- La apertura de WhatsApp no equivale a envío ni confirma entrega/lectura.
- La automatización de WhatsApp Business requiere una integración compatible y autorizada; no se debe asumir disponibilidad sin configuración y pruebas.

## 12. Honorarios, pagos y fondos de terceros

### 12.1 Honorarios y pagos
- Seleccionar clientes y expedientes desde listas desplegables.
- Registrar acuerdo, importe, vencimiento, abonos, medio de pago, referencia y notas.
- Mostrar total acordado, total efectivamente abonado y saldo pendiente.
- Registrar historial de pagos y mantener trazabilidad de correcciones y anulaciones.
- Cambiar de subvista dentro del panel principal, sin abrir páginas externas para navegar entre Honorarios, Pagos, clientes y reportes.

### 12.2 Fondos de terceros
- Mantener separados los fondos recibidos para gastos de clientes del dinero propio de la firma.
- Registrar recepción, finalidad, beneficiario, pagos, devoluciones y saldo disponible.
- Seleccionar cliente y expediente mediante desplegables, con relación opcional cuando no aplique.
- Mostrar movimientos e historial; cerrar y reabrir fondos con trazabilidad.
- No mezclar fondos de terceros con honorarios ni ingresos propios de la firma.

## 13. Contabilidad y permisos financieros

- Los abonos de Honorarios y Pagos deben alimentar automáticamente los movimientos contables correspondientes, una sola vez y sin duplicación.
- Mostrar ingresos efectivamente recibidos, gastos, neto contable y saldos pertinentes.
- Distinguir honorarios acordados de dinero cobrado; no presentar el total acordado como recaudación.
- Mantener fondos de terceros fuera de los ingresos propios de la firma.
- Las acciones de registro pueden permitirse a personal autorizado según rol.
- Los reportes globales de recaudación, gastos, saldos y resultados deben restringirse a la propietaria/administradora autorizada y a los usuarios a quienes ella conceda acceso.
- Permitir conceder o retirar acceso al módulo y, por separado, a reportes financieros confidenciales.
- Añadir verificación adicional para los datos financieros sensibles; una contraseña adicional no reemplaza la autorización por rol.
- Registrar auditoría de consultas administrativas relevantes, cambios, aprobaciones y exportaciones.
- No presentar los reportes del prototipo como estados financieros, conciliación bancaria ni asesoramiento tributario certificado.

## 14. Suscripciones comerciales de ALTIOR

Este módulo es para que los compradores de ALTIOR paguen a la propietaria/comercializadora de ALTIOR. No habilita a los compradores a revender el software.

### 14.1 Planes y cobro
- Permitir elegir plan mensual o anual, con precio, condiciones, fecha de renovación y estado claramente visibles.
- Permitir tarjeta de débito/crédito y transferencia bancaria; otros medios solo cuando se habiliten mediante proveedor compatible.
- Los pagos con tarjeta deben procesarse mediante una pasarela segura. ALTIOR no debe almacenar el número completo de tarjeta ni CVV.
- Las transferencias deben quedar pendientes hasta conciliación/verificación real.
- La cuenta receptora debe pertenecer a la comercializadora de ALTIOR y configurarse en el proveedor de pagos.
- Mostrar recibos/referencias y el historial de pagos, renovaciones y devoluciones.

### 14.2 Estado de suscripción y avisos
- Estados diferenciados: activa, próxima a vencer, pago pendiente, vencida, suspendida, cancelada y en revisión cuando corresponda.
- Aviso cinco días antes del vencimiento con botón para renovar.
- Al recibir confirmación autenticada del proveedor, activar o renovar automáticamente la suscripción.
- La reactivación no debe basarse en una captura o declaración del usuario; debe verificarse la liquidación del pago o la confirmación fiable del proveedor.
- Definir política de gracia/suspensión y conservar acceso a exportación/recuperación de datos de forma segura.
- Panel administrativo privado para revisar clientes, planes, pagos, vencimientos, renovaciones, liquidaciones y licencias.
- Separar ingresos comerciales de ALTIOR de los fondos de clientes jurídicos.

## 15. Firma electrónica, facturación y portales externos

### 15.1 Firma electrónica
- Permitir preparar y revisar el escrito, exportar a formato compatible, iniciar el proceso de firma con herramienta autorizada y guardar el original, el firmado y el resultado de verificación.
- La integración dependerá del tipo de certificado (archivo, token o servicio remoto) y de las capacidades reales del proveedor.
- La clave privada y la contraseña del certificado no deben enviarse a ChatGPT ni guardarse en notas o logs de ALTIOR.
- Distinguir firma criptográfica verificable de imagen de firma o firma escaneada.
- No declarar validez sin comprobar la firma y los datos de validación.

### 15.2 Facturación electrónica
- Integración con proveedor/servicio autorizado en Ecuador, luego de verificar API, requisitos, costes y credenciales.
- No afirmar que una factura se autorizó hasta recibir respuesta verificable del servicio correspondiente.
- Mantener estados, comprobantes y trazabilidad de errores.

### 15.3 SATJE / Función Judicial y otras fuentes
- Usar únicamente mecanismos autorizados; no asumir API pública ni automatizar CAPTCHA o controles de acceso.
- Registrar fuente, fecha, referencia, documentos importados y su asociación con el expediente.
- Si la consulta automatizada no está disponible, permitir el flujo asistido/manual y señalar claramente su estado.

## 16. Sincronización offline-first y seguridad

- La cola de sincronización debe ser automática y técnica; el usuario ordinario no debe tener que administrar manualmente eventos.
- Mostrar estados simples: sincronizado, cambios pendientes, sin conexión, error o conflicto que requiere atención.
- Sincronizar entidades y documentos autorizados con identificadores idempotentes, reintentos y control de versiones.
- No sobrescribir cambios locales/remotos silenciosamente; los conflictos deben resolverse con trazabilidad.
- Separar datos por firma en el cliente y servidor.
- Aplicar autenticación, permisos, sesiones, MFA para operaciones sensibles cuando se apruebe el diseño, cifrado en tránsito y protección de almacenamiento local/remoto.
- Gestionar claves y secretos mediante mecanismos seguros.
- Probar copias cifradas, restauración, recuperación y revocación de acceso.
- La versión local actual indica que no hay servidor de producción conectado; no anunciar sincronización real hasta que exista y se pruebe el backend.

## 17. Actualizaciones centralizadas del software

- La propietaria publica una actualización desde un panel web/servidor central.
- Puede registrar número de versión, cambios, compatibilidad, canal de publicación y fecha.
- Los clientes autorizados reciben un aviso dentro de ALTIOR y pueden descargar e instalar desde el propio programa.
- No requerir que la propietaria visite cada cliente ni instale manualmente cada actualización.
- Paquetes firmados, comprobación de integridad, canal autenticado y verificación de compatibilidad por sistema operativo.
- Copia de seguridad previa cuando la actualización afecte datos o esquema; migraciones versionadas y reversibles.
- Mostrar progreso, resultado y versión instalada.
- Opción de aplazar actualizaciones no críticas y política clara para actualizaciones críticas.
- Mecanismo de recuperación/reversión ante fallo.
- Las actualizaciones del programa son distintas de la sincronización de datos.
- En ausencia de internet, la actualización queda pendiente sin borrar los datos locales.

## 18. Acceso, roles y auditoría

- Cuentas individuales; mínimo privilegio.
- Roles iniciales sugeridos: propietaria/administradora, abogado, asistente, contabilidad y solo lectura, con permisos configurables.
- El propietario de la firma puede conceder o retirar permisos según módulo y tipo de información.
- El acceso a datos financieros globales requiere permiso explícito y verificación adicional.
- Registrar quién creó, editó, archivó, restauró, aprobó, exportó o firmó un registro y cuándo.
- No confiar únicamente en ocultar botones: el permiso debe validarse también en la operación/servicio.
- Separación de firmas obligatoria en cada consulta y modificación.

## 19. Criterios de aceptación

La siguiente etapa solo se considerará aceptada cuando, como mínimo:

1. Los datos actuales estén respaldados y migrados sin pérdida, con recuentos y relaciones verificados.
2. Crear, seleccionar, editar, archivar y restaurar clientes y expedientes funcione de extremo a extremo.
3. Los códigos `ALT-AAAA-NNNN` sean únicos y no se reutilicen.
4. Las listas desplegables filtren clientes, expedientes, autoridades, trámites y procedimientos correctamente.
5. El calendario y selector de hora funcionen en todos los formularios pertinentes.
6. Atrás/Adelante funcionen y adviertan de cambios sin guardar.
7. Configuración visual se guarde y aplique sin reiniciar, con selector de colores y carga de logo.
8. Los módulos financieros actualicen los saldos y reportes sin duplicar movimientos.
9. Los permisos se validen en cada operación sensible y una firma no pueda consultar datos de otra.
10. Correo y WhatsApp muestren claramente qué está conectado, preparado, enviado o confirmado.
11. Suscripciones, pagos, renovación y licencias se prueben con un proveedor real en entorno de pruebas antes de activar cobros.
12. Actualizaciones se prueben con firma, integridad, copia de seguridad, compatibilidad y recuperación.
13. La aplicación funcione en los sistemas operativos soportados con pruebas automatizadas y de aceptación.
14. La restauración de un respaldo se pruebe de manera independiente.
15. Las funciones pendientes se etiqueten como pendientes, nunca como operativas.
16. Se complete una revisión de seguridad independiente antes de usar datos jurídicos sensibles o comercializar.

## 20. Orden recomendado de implementación

**Fase 0 — Preservación y auditoría**
- Congelar la versión v46, respaldar base y documentos, verificar integridad y documentar datos.
- No reemplazar la base activa por un respaldo antiguo.
- Definir migraciones reversibles.

**Fase 1 — Núcleo y experiencia de uso**
- Corregir clientes y expedientes; navegación; calendario global; desplegables y catálogos; configuración visual; logo; formularios y trazabilidad.

**Fase 2 — Flujo jurídico**
- Agenda y calendario; escritos/plantillas; documentos y carpetas; biblioteca jurídica; calculadora de plazos; autoridades y catálogos validados.

**Fase 3 — Comunicaciones e integraciones**
- Correo con autorización; WhatsApp personal/Business; firma electrónica; facturación electrónica; fuentes judiciales autorizadas.

**Fase 4 — Finanzas y control**
- Integración Honorarios/Pagos/Contabilidad; fondos de terceros separados; roles y reportes financieros restringidos.

**Fase 5 — Comercialización de ALTIOR**
- Planes mensual/anual, tarjetas y transferencias, confirmación de pagos, licencias, alertas de vencimiento y panel comercial.

**Fase 6 — Plataforma y operación**
- API/servidor, sincronización real, copias/restauración, actualizaciones firmadas desde web, instaladores por plataforma, pruebas de seguridad y piloto controlado.

## 21. Estado y límites del entregable

Este documento consolida los requisitos y define los criterios de aceptación. No constituye por sí mismo una aplicación actualizada ni certifica que los módulos estén implementados. El prototipo v46 y sus servicios experimentales deben conservarse como base de trabajo, pero no deben usarse con expedientes sensibles ni considerarse listos para venta antes de completar el trabajo y las verificaciones descritas.

Los catálogos jurídicos, los proveedores de pagos, las API de correo, los mecanismos de firma electrónica y las fuentes oficiales deberán validarse en la fase correspondiente. No se debe inventar disponibilidad de integraciones ni automatizar actuaciones no autorizadas.
