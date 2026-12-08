# Altior — Software de gestión jurídica (web, Ecuador)

> Los puntos marcados **(POR DEFINIR)** son decisiones pendientes: no los asumas, pregunta.
> Los marcados **(propuesto)** son sugerencias aún no confirmadas por el ingeniero.

## Qué es el proyecto

Aplicación web para despachos de abogados en Ecuador. Reúne en un solo sistema la gestión del
despacho (clientes, expedientes, audiencias, plazos, honorarios, contabilidad), una biblioteca
jurídica y las integraciones locales (SRI y Gmail en v1; SATJE, firma y WhatsApp automático en fase 2).

- Modelo de negocio: suscripción mensual con planes Independiente, Firma/Estudio y Corporativo, y prueba gratuita de 7 días sin tarjeta. Precios POR DEFINIR.
- Competidores de referencia: Lexis Ecuador (investigación jurídica) y MyCase (gestión de despacho, EE. UU.).
- Diferenciador: todo en uno, adaptado a la práctica jurídica ecuatoriana.
- Cliente/experto jurídico: un abogado que ya hizo un prototipo en Python (ver "Código legado").

Decisiones de producto de la v1 (alcance, permisos, reglas de negocio y pendientes). Mandan sobre la especificación del prototipo cuando no coinciden:

@docs/especificacion/decisiones-v1.md

## Cómo trabajamos

- **Juan Alberto Guillén es el ingeniero responsable**; Claude actúa como desarrollador.
- Siempre explica el plan antes de modificar código y espera aprobación en cambios que toquen
  autenticación, roles, base de datos, pagos o plazos legales.
- Un módulo a la vez: ficha → plan → pruebas → código → revisión de Juan.
- No hagas commits ni push. Al terminar cada paso, avisa con un resumen y un mensaje de commit sugerido (en español, una sola idea). Juan hace el commit desde GitHub Desktop.
- Si una regla jurídica o de negocio no está en `docs/especificacion/`, **pregunta**; no la inventes.
- Si algo es una suposición tuya, dilo explícitamente.
- Al terminar una tarea, actualiza `docs/` y este archivo si hubo decisiones nuevas.

## Stack

| Capa | Tecnología |
|---|---|
| Backend | Java 17, desarrollado en Visual Studio Code, patrón MVC; Spring Boot 4.2.x |
| Frontend | React con TypeScript, shadcn/ui con Tailwind; Node 26 LTS para compilar |
| Base de datos | PostgreSQL 18.x |
| Migraciones | Flyway (archivos SQL numerados, versionados en Git) |
| Contenedores | Docker; Docker Compose en local. En producción, contenedores sin estado con autoescalado |
| Almacenamiento de archivos | Interfaz propia, separado de la base de datos. Producción: almacenamiento de objetos del proveedor de nube. Local: SeaweedFS en Docker, compatible con S3. MinIO descartado |
| Claves de cifrado | Clave maestra en el servicio de claves (KMS) del proveedor, con cifrado por sobre, detrás de una interfaz propia |
| Control de versiones | Git + GitHub |
| CI/CD | GitHub Actions: CI (compilar y probar en cada subida); despliegue automático para más adelante |
| Hosting | Nube con autoescalado desde el inicio; proveedor y región POR DEFINIR |

Las versiones de parche se fijan al crear el esqueleto. Si Spring Boot 4.2 aún no está publicada, usar 4.1.x y avisar a Juan.

## Estructura del repositorio

```
CLAUDE.md
.claude/rules/        reglas por tema (seguridad, java, react)
.claude/agents/       subagentes (revisor de seguridad, auditor del legado)
.claude/commands/     comandos propios
docs/especificacion/  una ficha por módulo (llenada con el abogado)
docs/auditoria/       resultado del análisis del código en Python
docs/decisiones/      decisiones tomadas y su motivo
legacy-python/        código del abogado: SOLO LECTURA
backend/              Java
frontend/             React
docker-compose.yml
```

## Comandos

- Levantar todo (la primera vez: `cp .env.example .env` y llenar los valores): `docker compose up --build` → app en http://localhost:8080 y Mailpit en http://localhost:8025. Apagar: `docker compose down` (con `-v` borra los datos locales).
- Backend: `cd backend && ./mvnw verify` compila y prueba (necesita Docker: PostgreSQL 18 con Testcontainers). Flyway migra la base al arrancar el backend.
- Frontend (Node 26, `nvm use`): `cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build`. Desarrollo: `npm run dev`, con proxy de `/api` al backend en 127.0.0.1:8081.

## Reglas no negociables

Requisitos completos de seguridad y de la LOPDP (ninguna funcionalidad se da por terminada si incumple alguno):

@docs/especificacion/seguridad-y-privacidad.md

### Seguridad (lo que siempre debe estar a la vista)
1. **Aislamiento entre despachos en dos capas:** toda tabla con datos de un despacho lleva su identificador; la aplicación filtra por despacho y, además, PostgreSQL lo impone con Row-Level Security. Un usuario nunca puede ver datos de otro despacho.
2. **Ningún endpoint sin autenticación y sin control de rol.** Por defecto, todo está denegado.
3. **Control de permisos por objeto** en cada acceso por identificador: despacho, rol, asignación al expediente y marca "Confidencial / Restringido". Nunca confiar en que la interfaz oculta algo.
4. **Nada de secretos en el código ni en Git.** Los de la plataforma van en el gestor de secretos del proveedor de nube y se inyectan como variables de entorno; en local van en `.env`, que nunca entra a Git. Nunca leer ni editar archivos `.env`. Los secretos de cada despacho (certificados .p12, tokens de Gmail) no van en variables de entorno: se guardan cifrados por sobre, igual que los archivos.
5. Contraseñas con hash seguro, nunca en texto plano. **Los logs no contienen datos personales**, contenido de expedientes, contraseñas ni tokens.
6. Validar toda entrada en el servidor; consultas parametrizadas; protección contra XSS y CSRF.
7. HTTPS, cierre de sesión a los 60 minutos de inactividad, bloqueo por intentos fallidos. Verificación en dos pasos con app de códigos (TOTP): obligatoria para el superadministrador y el administrador del despacho; opcional para los demás, y el administrador puede exigirla.
8. Los archivos subidos se validan por tipo y tamaño y se cifran en el propio sistema antes de guardarlos, con cifrado por sobre: se cifran con claves de datos, y estas se guardan cifradas con una clave maestra que vive en el KMS del proveedor de nube. La clave maestra nunca sale del KMS: no está en el código, en Git, en variables de entorno ni junto a los archivos.
9. El almacenamiento de archivos nunca es público: **las descargas se hacen con enlaces firmados** de corta duración, generados solo después de verificar permisos (regla 3).
10. **Auditoría de solo agregar:** nadie, ni el administrador, puede editarla ni borrarla. Registra quién vio, creó, editó, exportó o borró qué y cuándo, con el valor anterior y el nuevo.
11. Respaldos cifrados, automáticos y diarios, con retención de 60 días y en otra región; restauración probada.
12. **Nada de datos reales fuera de producción:** desarrollo, pruebas y producción separados, con cuentas, claves y bases distintas.

### Nube y contenedores sin estado
- Puede haber varias instancias del backend a la vez, y cualquiera puede apagarse en cualquier momento.
- Nada se guarda en el disco local del contenedor: archivos al almacenamiento de objetos, datos a PostgreSQL y registros (logs) a la salida estándar.
- Las sesiones no viven en la memoria de un solo contenedor, y una tarea programada (por ejemplo, una alerta) no se ejecuta dos veces.
- Configuración solo por variables de entorno.
- Lo que depende del proveedor de nube (almacenamiento, claves) va detrás de una interfaz propia, con una implementación por proveedor y otra para local. Cambiar de proveedor no toca la lógica de negocio.
- En local no hay KMS: la interfaz de claves tiene una implementación solo para desarrollo, con una clave de prueba en `.env`, que el sistema rechaza fuera del perfil local.

### Privacidad (LOPDP)
- Datos de clientes y expedientes son sensibles y están bajo secreto profesional. El despacho es responsable del tratamiento; Altior, encargado.
- Minimizar los datos que se piden y se guardan.
- Exportación completa de un despacho en cualquier momento (datos en Excel o CSV y archivos en ZIP). Al cancelar: 60 días de gracia y luego borrado seguro.
- La biblioteca privada de un despacho (plantillas, minutas, documentos propios) solo la ve ese despacho.

### Roles
- Superadministrador (plataforma; puede haber más de uno): está por encima de los administradores de todos los despachos y los gestiona desde su panel (decisiones-v1.md §4). Ve solo datos de la cuenta. **Nunca ve clientes, expedientes ni documentos.**
- Administrador del despacho: acceso total dentro de su despacho, incluida contabilidad y reportes; crea los usuarios dentro del cupo de su plan.
- Abogado y asistente: permisos según la tabla de decisiones-v1.md §4. Ninguno accede a la contabilidad.
- Visibilidad de expedientes configurable (todo el despacho o solo los asignados) y marca "Confidencial / Restringido".
- **No existe rol de cliente:** el sistema es solo para abogados y su personal. Los clientes no tienen acceso; reciben mensajes por WhatsApp o correo.

## Alcance (detalle en decisiones-v1.md §2)

- **v1:** Inicio · Clientes · Expedientes · Audiencias y calendario · Calculadora de plazos y términos (bloqueada hasta saber quién valida las reglas) · Honorarios y pagos · Factura electrónica SRI · Gmail · Notificaciones internas y por correo · Suscripción y planes · Autoregistro de despachos con prueba de 7 días · Panel del superadministrador.
- **v1 ampliada** (segunda entrega, después de la v1 y antes de la fase 2): Fondos de terceros · Reportes en Excel y PDF · Contabilidad básica (solo administrador) · Biblioteca (plantillas del despacho y leyes públicas).
- **v1 (propuesto):** botón de WhatsApp que abre el chat con el cliente (enlace, sin API).
- **Fase 2:** SATJE (en v1, solo un botón que abre el número de causa en otra pestaña) · Firma electrónica · WhatsApp automático (API de Meta, complemento con costo) · Contabilidad completa · IA en la biblioteca (módulo premium).
- **Pendiente de decisión:** bandeja de correo completa (depende del alcance de Gmail).
- **Fuera de alcance:** aplicaciones nativas y sincronización sin conexión. Varios países, a futuro.
- **Solo Ecuador:** el país es un campo de datos (moneda, tipo de identificación); no se programa un motor ni un panel de reglas por país.

## Reglas jurídicas

- La calculadora de plazos y términos **no se programa sin las reglas validadas** (tipo de proceso, días hábiles, feriados nacionales y locales por cantón, suspensiones extraordinarias). Quién las valida: PENDIENTE.
- Pruebas automáticas con casos de ejemplo validados por el abogado, sin datos de clientes reales, y en cada cálculo un aviso obligatorio de que es una ayuda y debe verificarse.
- Reglas editables en un panel administrativo, solo para Ecuador (propuesto: las edita el superadministrador).

## Integraciones (método POR DEFINIR hasta verificar; detalle en decisiones-v1.md §9 y §10)

- **Pagos de la suscripción:** tarjeta con cobro recurrente y transferencia. Pasarela local (Kushki o PayPhone) y Stripe para el exterior: POR DEFINIR cuál entra en v1.
- **SRI (v1):** validación de formato de cédula y RUC, y factura electrónica, directa con el SRI o mediante un proveedor autorizado (POR DEFINIR).
- **Gmail (v1, obligatorio):** enviar desde el sistema, guardar correos en el expediente y verlos en el inicio. Alcance POR DEFINIR: enviar exige la verificación de Google; leer exige además una evaluación de seguridad anual. Outlook, después.
- **Fase 2:** SATJE (verificar si existe forma oficial de integrarse; no prometer visualización dentro de la app sin comprobarlo) · Firma electrónica (certificado .p12 o token de cada abogado; decidir si se firma en su equipo o en el servidor) · WhatsApp automático (API de Meta, costo por conversación a cargo del despacho, aprobación manual y consentimiento del cliente).

## Código legado (legacy-python/)

- Prototipo del abogado en Python, funcional pero desordenado. **Solo lectura: no modificar.**
- Uso: fuente de verdad de lo que el sistema hace hoy. Se audita y se **reescribe** en Java/React, no se traduce línea por línea. Si contradice a decisiones-v1.md, manda decisiones-v1.md.
- No se migran la aplicación de escritorio ni la sincronización sin conexión.
- Resultado de la auditoría: `docs/auditoria/`.
- No contiene (ni debe contener) claves ni datos reales de clientes. Si aparecen, avisar a Juan y no usarlos.
- Los datos reales solo entran al sistema nuevo por un archivo de importación (CSV o Excel) que carga el propio despacho. Nunca se copia la base de datos del abogado al repositorio ni a un entorno de desarrollo.

## Diseño

- Prioridad: que sea claro, limpio y útil de verdad; el diseño actual del prototipo se considera deficiente.
- Solo web responsiva: computador, tablet y celular (los abogados lo usan en juzgados). Probar en Chrome, Edge, Firefox y Safari.
- Minimalista y ejecutivo: azul marino, blanco y grises suaves, tipografía clara y modo oscuro opcional. Marca Altior; cada despacho sube su logotipo para sus PDF.
- Debe verse como un producto SaaS de calidad premium: visualmente atractivo y con detalles cuidados, sin parecer una plantilla genérica.
- Prototipar las pantallas principales (inicio, expediente, cliente, audiencias, honorarios) antes de programarlas.
- Sistema de diseño simple: pocos colores, una tipografía, espaciado coherente, tablas y formularios consistentes.

## Convenciones

- **Todo en español:** interfaz, documentos, commits y también nombres en el código (clases, variables, tablas, endpoints), por ejemplo `Expediente`, `Cliente`, `calcularPlazo`. En los identificadores no se usan tildes ni la letra ñ (`anio`, `descripcion`) para evitar problemas de codificación; los textos visibles al usuario sí llevan tildes.
- Nombres del proyecto: paquete raíz Java `ec.altior`; artefactos `altior`.
- Backend con patrón MVC por capas: modelo (entidades), controlador (API), servicio (lógica de negocio) y repositorio (acceso a datos). La vista es el frontend en React. No poner lógica de negocio en los controladores.
- Pruebas obligatorias en: autenticación y roles, separación entre despachos, dinero y plazos.
- Sin código comentado ni funciones sin usar; sin dependencias nuevas sin avisar.

## Decisiones y pendientes

### Decididas
- [x] Nombre del producto: Altior (paquete `ec.altior`, artefactos `altior`)
- [x] Solo web responsiva; sin aplicaciones nativas ni sincronización sin conexión
- [x] Solo Ecuador; el país es un campo de datos, sin motor de reglas por país
- [x] Stack: Java 17 con Spring Boot y MVC (en Visual Studio Code), React con TypeScript, PostgreSQL con Flyway, Docker y Docker Compose, CI con GitHub Actions (compilar y probar en cada subida)
- [x] Versiones: Spring Boot 4.2.x, PostgreSQL 18.x y Node 26 LTS (parche exacto al crear el esqueleto)
- [x] Librería de componentes: shadcn/ui con Tailwind
- [x] Producción en nube con autoescalado y contenedores sin estado; el servidor del conocido de Juan sale de producción
- [x] Archivos en el almacenamiento de objetos del proveedor, detrás de una interfaz propia (MinIO descartado)
- [x] Cifrado por sobre de archivos y secretos de los despachos, con la clave maestra en el KMS del proveedor
- [x] En local: SeaweedFS y una clave solo de desarrollo (`docs/decisiones/0001-almacenamiento-y-claves-en-local.md`)
- [x] Respaldos diarios, retención de 60 días, en otra región
- [x] Todo en español (interfaz, documentos, commits y nombres en el código)
- [x] Roles, permisos, panel del superadministrador y autoregistro de despachos (decisiones-v1.md §3 y §4); sin rol de cliente
- [x] Verificación en dos pasos con app de códigos: obligatoria para el superadministrador y el administrador; opcional para los demás
- [x] Alcance de la v1, la v1 ampliada y la fase 2 (decisiones-v1.md §2)
- [x] El código en Python del abogado se audita y se reescribe, no se traduce
- [x] Forma de trabajo: Juan revisa y hace los commits desde GitHub Desktop; Claude Code desarrolla, sin commits ni push

### Pendientes técnicos y de seguridad
- [ ] Acceso de soporte temporal del superadministrador (seguridad-y-privacidad.md S4, propuesto). Mientras no se decida, nunca ve datos de los despachos
- [ ] Retención de la auditoría (S17) y objetivos de recuperación ante desastres (S21)
- [ ] Servicio de correo transaccional del sistema (verificación de registro, alertas y avisos) y configuración SPF, DKIM y DMARC del dominio; no confundir con la conexión a Gmail de cada abogado

### Pendientes de producto y negocio (ver también decisiones-v1.md §14)
- [ ] Proveedor de nube y quién paga la cuenta
- [ ] Región de la nube según la norma de transferencia internacional (LOPDP) si los datos quedan fuera de Ecuador
- [ ] Método de factura electrónica (directo con el SRI o proveedor autorizado)
- [ ] Alcance de Gmail en v1 (solo enviar o también leer)
- [ ] Quién valida las reglas de plazos y términos (bloquea la calculadora), y las reglas por tipo de proceso
- [ ] Pasarela de pago de v1 y precios de los planes
- [ ] Dominio y página pública (necesarios para la verificación de Google)
- [ ] Textos legales: términos, privacidad, responsabilidad por la calculadora
- [ ] Contrato de encargo con los despachos y lista de subencargados
- [ ] Evaluación de impacto (EIPD)
- [ ] Revisión legal por un abogado especialista en protección de datos
- [ ] Acuerdo entre Juan y el abogado (propiedad del código, soporte, responsabilidades)
