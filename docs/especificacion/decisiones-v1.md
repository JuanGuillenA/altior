# Altior — Decisiones de producto para la versión 1

Fuente: cuestionario respondido por el abogado (20 de noviembre de 2026) y decisiones de Juan
sobre sus contradicciones (30 de noviembre de 2026). El original está en
`docs/especificacion/cuestionario-respuestas-abogado.docx`.

> Este documento manda sobre la especificación del prototipo (`legacy-python/docs/`) cuando no coinciden.
> Lo marcado **POR DEFINIR** no se programa sin decisión. Lo marcado **(propuesto)** está sin confirmar.

## 1. Decisiones sobre las contradicciones

| # | Tema | Decisión |
|---|---|---|
| 1 | Infraestructura | Nube con autoescalado desde el inicio. Proveedor POR DEFINIR. El servidor del conocido de Juan sale del plan de producción. Respaldos diarios, retención de 60 días, en otra región. |
| 2 | Alcance geográfico | Solo Ecuador en v1. El país queda como un campo de datos (moneda, tipo de identificación); no hay motor ni panel de reglas por país. |
| 3 | Plataforma | Solo web responsiva: computador, tablet y celular, en cualquier sistema operativo. Sin aplicaciones nativas ni sincronización sin conexión (el prototipo las tenía; no se migran). |
| 4 | Factura electrónica SRI | Entra en v1. Método POR DEFINIR: integración directa con el SRI o proveedor autorizado por API. |
| 5 | Gmail | Conexión obligatoria en v1. Alcance exacto POR DEFINIR por la verificación de Google (ver sección 9). |
| 6 | Leyes públicas de la biblioteca | Las carga el superadministrador. Contenido global, de solo lectura para los despachos. Solo textos de fuentes oficiales. |
| 7 | Quién valida las reglas de plazos | PENDIENTE. Bloquea la calculadora de plazos. |

## 2. Alcance de la versión 1

"v1 ampliada" es una segunda entrega, después de la v1 y antes de la fase 2.

| Módulo | Versión |
|---|---|
| Inicio (panel del día) | v1 |
| Clientes | v1 |
| Expedientes | v1 |
| Audiencias y calendario | v1 |
| Calculadora de plazos y términos | v1 (bloqueada por la decisión 7) |
| Honorarios y pagos | v1 |
| Factura electrónica SRI | v1 (método por la decisión 4) |
| Gmail | v1 (alcance por la decisión 5) |
| Notificaciones internas y por correo | v1 |
| Suscripción y planes | v1 |
| Panel del superadministrador (plataforma) | v1 |
| Fondos de terceros | v1 ampliada |
| Reportes en Excel y PDF | v1 ampliada |
| Contabilidad básica (ingresos y egresos, solo administrador) | v1 ampliada |
| Biblioteca: plantillas propias del despacho y leyes públicas | v1 ampliada |
| Botón de WhatsApp que abre el chat con el cliente (enlace, sin API) | v1 (propuesto) |
| SATJE | Fase 2. En v1 solo un botón que abre el número de causa en otra pestaña |
| Firma electrónica | Fase 2 |
| WhatsApp automático (API de Meta) | Fase 2, complemento con costo |
| Bandeja de correo completa | Depende de la decisión 5 |
| Contabilidad completa | Fase 2 |
| IA en la biblioteca | Fase 2, módulo premium |
| Varios países | Futuro |

## 3. Comercial (módulo de suscripción)

- Planes: Independiente (1 usuario), Firma/Estudio (5 a 10 usuarios) y Corporativo (usuarios ilimitados, API y automatizaciones). Precios POR DEFINIR.
- Prueba gratuita de 7 días sin tarjeta.
- Registro de despachos (v1): autoregistro. Un despacho se registra solo, verifica su correo y queda "en prueba" 7 días; al vencer sin pago pasa a "suspendido". Quien lo registra queda como su primer administrador (propuesto). Protección contra registros abusivos: verificación de correo y límite de registros por dirección IP. El superadministrador también puede crear despachos a mano (§4).
- Cobro recurrente con tarjeta y por transferencia. Pasarela local (Kushki o PayPhone) y Stripe para el exterior: POR DEFINIR cuál entra en v1.
- Meta: 10 a 25 despachos en los primeros 6 meses.
- El administrador del despacho crea los usuarios dentro del cupo de su plan.

## 4. Usuarios y permisos

Roles: superadministrador (plataforma), administrador del despacho, abogado y asistente.

| Información | Abogado | Asistente |
|---|---|---|
| Clientes y expedientes | Ver y editar (asignados o todos, según configuración) | Ver y editar, sin eliminar |
| Audiencias y calendario | Ver y editar | Ver y editar |
| Honorarios y pagos | Solo ver, de sus casos asignados | Ver y registrar abonos, sin eliminar |
| Fondos de terceros | Ver y registrar gastos | Ver y registrar gastos |
| Contabilidad de la firma | Sin acceso | Sin acceso |
| Reportes | Operativos y de sus casos | Solo operativos (agenda y tareas) |
| Biblioteca | Ver y subir | Ver y descargar |

- El administrador del despacho ve y cambia todo dentro de su despacho.
- Visibilidad de expedientes configurable por el administrador: todo el despacho o solo los asignados.
- Expediente marcable como "Confidencial / Restringido": visible solo para usuarios autorizados.
- Salida de un abogado: se desactiva su acceso y sus casos se reasignan en bloque, conservando historial y auditoría.

### Panel del superadministrador (plataforma) — v1

- El superadministrador está por encima de los administradores de todos los despachos. Puede haber más de uno (no es solo Juan).
- Además del autoregistro (§3), crea despachos a mano y su primer administrador, asigna plan y cupo de usuarios, y administra la biblioteca global.
- Puede cambiar cualquier estado de un despacho: en prueba, activo, suspendido (acceso bloqueado, datos intactos), dado de baja (empiezan los 60 días de gracia con exportación y luego el borrado) y reactivado durante la gracia.
- Ve solo datos de la cuenta: estado, plan, usuarios usados, almacenamiento y pagos de la suscripción. Nunca ve clientes, expedientes ni documentos.
- Cada acción suya pide confirmación y 2FA, queda en la auditoría y avisa por correo al administrador del despacho (propuesto).
- Dar de baja pide una segunda confirmación escribiendo el nombre del despacho.

## 5. Clientes y expedientes

- Ficha distinta para persona natural y persona jurídica (razón social, RUC, representante legal, contactos).
- Un expediente puede tener varios clientes, y un cliente varios expedientes.
- Búsqueda por número de causa, nombre del cliente, cédula o RUC, contraparte, materia, juzgado y estado (activo, suspendido, archivado, en ejecución).
- La búsqueda por contraparte sirve también para detectar conflictos de interés.
- Validación de formato de cédula y RUC.
- Ficha del cliente: contacto, expedientes activos y cerrados, próximas audiencias, estado de cuenta, documentos por expediente y bitácora de notificaciones enviadas.

## 6. Audiencias, plazos y alertas

- Materias (Ecuador): civil (COGEP), penal (COIP), laboral, familia, niñez y adolescencia, constitucional (LOGJCC), contencioso administrativo y tributario, tránsito, inquilinato, mercantil, societario y propiedad intelectual.
- Personas vinculadas a una audiencia: cliente, abogado responsable, contraparte, juez o unidad judicial, peritos y testigos.
- Feriados nacionales, feriados locales por cantón y suspensiones extraordinarias de términos.
- Reglas de plazos editables en un panel administrativo (propuesto: las edita el superadministrador). Solo Ecuador.
- Cada cálculo muestra un aviso legal obligatorio: es una ayuda y debe verificarse.
- Alertas configurables por usuario; por defecto 3 días antes, 1 día antes y el mismo día a las 07:30, cada una más visible que la anterior.
- Medios en v1: notificación interna y correo.
- Calendario por mes, semana, día y hora, y lista de pendientes, con filtros por abogado y materia.
- Estado del prototipo: no calcula días hábiles ni feriados; solo genera un borrador.

## 7. Dinero

- Honorarios: monto fijo, cuotas, por hora, porcentaje del resultado (cuota litis) e iguala mensual. "Por hora" implica registrar el tiempo trabajado por caso.
- Fondos de terceros, separados de los honorarios: tasas judiciales, peritos, notaría y certificaciones, viajes y diligencias, dinero del cliente en custodia.
- Contabilidad (solo administrador): ingresos y gastos, clientes que deben, pagos al personal, gastos fijos y cuentas por pagar. En v1, versión básica.
- Reportes: ingresos por mes, honorarios pendientes, expedientes por abogado, audiencias de la semana y horas por caso. En Excel y PDF.
- Estados de cuenta y la representación en PDF de la factura (RIDE) con el logotipo del despacho.

## 8. Biblioteca jurídica

- Repositorio privado por despacho (plantillas, minutas, documentos propios), visible solo para su despacho.
- Leyes públicas globales cargadas por el superadministrador desde fuentes oficiales. No se copian notas, concordancias ni compilaciones de servicios comerciales.
- Búsquedas: artículo por número, palabra clave, texto seleccionado, favoritos y copiar artículo con cita.

## 9. Comunicaciones

- Correo: Gmail obligatorio en v1. Uso pedido: enviar correos desde el sistema, guardar correos en el expediente y ver correos en el inicio. Outlook queda para después.
- Restricción de Google: enviar (`gmail.send`) exige verificación de la app. Leer correos (`gmail.readonly` y similares) exige verificación y una evaluación de seguridad anual por un tercero. Alcance de v1 POR DEFINIR.
- WhatsApp automático (fase 2): aviso de audiencia, avance del caso, recordatorio de pago, bienvenida y documento listo. Aprobación manual en un clic. Consentimiento registrado en la ficha del cliente (LOPDP). El costo lo asume cada despacho.

## 10. Integraciones

- SATJE (fase 2): estado y movimientos del proceso, aviso de nueva actuación y guardar providencias en el expediente. El abogado prefiere integración si es posible.
- Firma electrónica (fase 2): firmar PDF y escritos. Cada abogado usa su propio certificado .p12 o token; todos los abogados tienen firma.
- SRI: validación de formato de RUC y cédula, y factura electrónica (decisión 4).

## 11. Seguridad y datos

- Despacho que cancela: 60 días de gracia y luego borrado seguro.
- Exportación completa en cualquier momento: datos en Excel o CSV y archivos en ZIP.
- Respaldos diarios automáticos, retención de 60 días, en otra región.
- Verificación en dos pasos: obligatoria para el administrador; opcional para los demás, y el administrador puede hacerla obligatoria.
- Cierre de sesión a los 60 minutos de inactividad.
- Auditoría completa: quién vio y quién cambió, con fecha, hora, acción y valor anterior y nuevo.

## 12. Diseño

- Responsivo. Minimalista y ejecutivo: azul marino, blanco y grises suaves, tipografía clara y modo oscuro opcional.
- Marca propia Altior. Cada despacho sube su logotipo para sus PDF.
- Panel de inicio: audiencias de hoy, plazos por vencer, tareas del día, calendario, resumen de cobros, notificaciones, correos y botón de WhatsApp.

## 13. Datos del prototipo

- El zip entregado está limpio (sin claves ni bases de datos). El abogado indica que su equipo sí tiene datos reales en parte.
- Migración de clientes y expedientes activos: solo mediante un archivo de importación (CSV o Excel) que el propio despacho carga en el sistema nuevo. Nunca se copia la base de datos del abogado al repositorio ni a un entorno de desarrollo.
- Lo que más le molesta del prototipo: no es multiusuario, no automatiza plazos ni alertas, la interfaz no escala y el código está acoplado.

## 14. Pendientes

- [ ] Proveedor de nube y quién paga la cuenta.
- [ ] Región de los datos y transferencia internacional (LOPDP) si quedan fuera de Ecuador.
- [ ] Método de factura electrónica (directo SRI o proveedor).
- [ ] Alcance de Gmail en v1 (solo enviar o también leer).
- [ ] Persona que valida las reglas de plazos y términos.
- [ ] Pasarela de pago de v1 y precios de los planes.
- [ ] Dominio y página pública (necesarios para la verificación de Google).
