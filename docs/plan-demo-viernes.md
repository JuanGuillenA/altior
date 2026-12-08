# Plan: demostración local de Altior para el viernes 11 de diciembre

> Plan aprobado por Juan el 8 de diciembre de 2026, con sus ajustes: reautenticación con TOTP o
> contraseña, el asistente no marca expedientes como restringidos, TOTP con tolerancia de un período,
> sin reutilización y con comparación en tiempo constante, y funciones `SECURITY DEFINER` con
> `search_path` fijo y EXECUTE solo para `altior_app`. Se copia tal como se aprobó. El avance y las
> decisiones posteriores se registran en `docs/progreso.md`.

## Contexto

Juan necesita para el viernes 11 una demostración local que funcione de verdad: `docker compose up --build`
levanta todo, el frontend tiene calidad de SaaS premium y todo lo que se ve sale del backend. Este código
será la base de la v1, así que el aislamiento entre despachos, los permisos y las contraseñas se construyen
como en producción. El repositorio hoy solo tiene documentación: `backend/` y `frontend/` están vacíos.
Mandan `CLAUDE.md`, `decisiones-v1.md`, `seguridad-y-privacidad.md` y el ADR 0001 (SeaweedFS y clave de
desarrollo). No hay commits ni push; Juan hace los commits.

**Estado:** aprobado por Juan con ajustes, incluidas las suposiciones 1 a 6. Se empieza por la etapa 1 y se
detiene al terminarla.

**Decisiones de Juan en esta sesión:**
- Un despacho autoregistrado queda en prueba con el plan Firma/Estudio y un cupo de 5 usuarios.
- Los administradores de los despachos de demostración se crean ya inscritos en 2FA con un secreto TOTP de
  `.env`, solo en el perfil local. El despacho registrado en vivo y el superadministrador muestran la
  inscripción con código QR.
- Confirmados por el encargo: quien autoregistra el despacho es su primer administrador (era "propuesto" en
  §3), y los expedientes de familia, niñez y adolescencia y penal nacen restringidos (P7). Al cerrar la
  etapa 2 se actualizan `decisiones-v1.md` y `CLAUDE.md`.

## Calendario y paradas

| Día | Etapa | Parada |
|---|---|---|
| Mar 8 (tarde) | 1. Base, Docker, sistema de diseño, CI | Juan revisa el aspecto visual antes de seguir |
| Mié 9 | 2. Cuentas, despachos, seguridad, superadministrador | Pruebas de aislamiento en verde |
| Jue 10 | 3. Clientes, expedientes, agenda, tareas, honorarios, inicio | |
| Vie 11 (mañana) | 4. Pulido, guion y ensayo desde una base vacía | |

Los datos de demostración se construyen en cada etapa (despachos y usuarios en la 2, datos del despacho en
la 3), no todos al final. Avance en `docs/progreso.md`, actualizado al cerrar cada bloque.

## Versiones verificadas hoy (registros públicos)

- Spring Boot **4.2.0** (publicada): Spring Security 7.2, Spring Session 4.2, Java 17.
- Imágenes: `postgres:18.7-alpine`, `node:26.14-alpine` (Node 26 es LTS «Lithium»),
  `eclipse-temurin:17.0.21.1_2-jdk/jre-noble`, `nginx:1.30-alpine`, `chrislusf/seaweedfs:4.57`,
  `axllent/mailpit:v1.34.1`.
- TypeScript **6.0.x**, no la 7.0: typescript-eslint todavía exige una versión anterior a la 6.1.

## Librerías propuestas (para aprobar)

**Backend.** Starters de Spring Boot: webmvc, security, data-jpa, validation, flyway, session-jdbc, mail y
actuator (este último solo expone `/actuator/health`). Además:
- `org.postgresql:postgresql` y `flyway-database-postgresql`.
- `bcprov-jdk18on` 1.87: Spring Security la necesita para Argon2id.
- Para pruebas: `spring-boot-testcontainers` y `testcontainers-postgresql` 2.0.5. Las pruebas de RLS
  necesitan un PostgreSQL 18 real.

Sin Lombok ni MapStruct: records de Java 17 y conversión a mano. TOTP según RFC 6238 escrito con
`javax.crypto` (unas 60 líneas, probado con los vectores del RFC) en lugar de una librería.

**Frontend.**

| Uso | Librería |
|---|---|
| Base | Vite 8, React 19, TypeScript 6 estricto |
| Estilos | Tailwind 4, shadcn/ui (copia componentes y trae Radix, cva, clsx, tailwind-merge y tw-animate-css), lucide-react |
| Rutas | React Router 8, modo declarativo |
| Datos del servidor | TanStack Query 5, con un envoltorio propio sobre `fetch` (sin axios) |
| Formularios | React Hook Form, Zod 4 y @hookform/resolvers |
| Gráficos | Recharts 3, mediante el componente de gráficos de shadcn |
| Fechas | date-fns 4 en español; react-day-picker, que trae el calendario de shadcn |
| Avisos | sonner |
| Código QR del 2FA | qrcode.react |
| Tipografía | Inter Variable instalada con @fontsource-variable/inter, alojada en el propio sitio (sin CDN, compatible con la CSP) |
| Pruebas y calidad | Vitest, @testing-library/react, jsdom, ESLint con typescript-eslint |

El calendario (mes, semana y día) se construye con componentes propios sobre date-fns, no con FullCalendar,
para que siga el sistema de diseño.

## Arquitectura (núcleo de seguridad)

**Paquetes.** Raíz `ec.altior`, un paquete por módulo con las subcapas `modelo`, `repositorio`, `servicio`,
`controlador` y `dto`. Módulos: `seguridad`, `claves`, `auditoria`, `despachos`, `plataforma`, `usuarios`,
`clientes`, `expedientes`, `agenda`, `tareas`, `honorarios`, `inicio`, `demo` (solo perfil local),
`configuracion` y `comun`.

Los errores siguen el formato RFC 9457 (ProblemDetail) con mensajes en español. Por objeto ajeno o sin
permiso se responde 404, no 403, para no revelar que existe.

**Roles de PostgreSQL.** Los crea `docker/postgres/01-roles.sh` con contraseñas tomadas de `.env`.
- `altior_propietario`: dueño de las tablas; lo usa solo Flyway.
- `altior_app`: lo usa la aplicación. Es NOSUPERUSER y NOBYPASSRLS, no es dueño de nada, y en `auditoria`
  solo tiene SELECT e INSERT.
- Toda tabla de un despacho lleva `ENABLE` y `FORCE ROW LEVEL SECURITY`, con una política sobre
  `despacho_id = current_setting('altior.despacho_id', true)::uuid`.
- Claves foráneas compuestas `(despacho_id, id)`: ni por error se enlaza un cliente de otro despacho a un
  expediente.

**Contexto por transacción.** Un `JpaTransactionManager` propio ejecuta
`set_config('altior.despacho_id', …, true)` y `set_config('altior.ambito', …, true)` al iniciar cada
transacción. El valor es local a la transacción, así que nunca pasa a otra petición a través del pool de
conexiones. Sin contexto, PostgreSQL no devuelve filas: si algo falla, falla cerrado. Va con
`open-in-view=false`.
- El despacho sale siempre del usuario autenticado, nunca de la petición.
- Los repositorios reciben `despachoId` de forma explícita: es la primera capa.

**Plataforma.** El ámbito `plataforma` solo ve `despacho` (datos de la cuenta) y los superadministradores.
Las tablas de clientes, expedientes y demás no tienen política para ese ámbito: aunque el código tenga un
error, el superadministrador no recibe filas. Para la plataforma hay dos funciones `SECURITY DEFINER`
pequeñas:
- `autenticacion_buscar_usuario(correo)`: devuelve solo el id y el despacho.
- `plataforma_resumen_despachos()`: devuelve solo conteos.

Ambas se crean con `SET search_path = pg_catalog, public` fijo. Se revoca EXECUTE a PUBLIC y se concede
solo a `altior_app`. Queda documentado en el ADR 0002.

**Sesiones.**
- Spring Session JDBC en PostgreSQL. El principal es el id del usuario, no el correo, para que la tabla de
  sesiones no guarde datos personales.
- Cookie HttpOnly, Secure y SameSite=Strict. Cierre a los 60 minutos de inactividad.
- Protección CSRF con `csrf.spa()` (cookie XSRF y cabecera).
- Al cambiar la contraseña, el rol o el estado de un usuario o de su despacho se borran sus sesiones (S8).
- En cada petición se comprueba el estado del despacho: si está suspendido, dado de baja o con la prueba
  vencida, la sesión se rechaza.

**Inicio de sesión.**
- Paso 1, contraseña: la sesión queda con una autoridad parcial.
- Paso 2, TOTP o código de recuperación: sesión completa. El id de sesión cambia en cada paso.
- Los superadministradores y administradores sin 2FA pasan por una inscripción obligatoria: QR y 10 códigos
  de recuperación, guardados con hash y de un solo uso.
- El secreto TOTP se guarda cifrado por sobre (AES-GCM) mediante `ServicioClaves`. En local usa
  `ServicioClavesDesarrollo`, que se niega a arrancar fuera del perfil `local`. Las pruebas usan otra
  implementación propia.

**Contraseñas y abuso.**
- Argon2id con m=19 MiB, t=2 y p=1, y un mínimo de 12 caracteres.
- Bloqueo por cuenta e IP, guardado en PostgreSQL para que valga con varias instancias. Mensaje genérico
  ante correo o contraseña incorrectos, y comparación contra un hash ficticio cuando el correo no existe.
- Límite de registros por IP.

**Reautenticación (S10).** Para estas acciones hace falta haberse reautenticado en los últimos 5 minutos:
- las acciones del superadministrador;
- cambiar el rol de un usuario o desactivarlo;
- eliminar clientes o expedientes.

Se reautentica con un código TOTP si el usuario tiene 2FA, y con la contraseña si no lo tiene. Así, un
abogado sin 2FA también puede eliminar. Los intentos fallidos cuentan para el bloqueo.

**TOTP (RFC 6238).**
- Acepta una tolerancia de un período (±30 s) por desfase de reloj.
- Rechaza reutilizar un código ya usado: guarda el último período aceptado por usuario y no admite ese
  período ni uno anterior.
- Compara en tiempo constante (`MessageDigest.isEqual`).
- Pruebas: vectores del RFC, código del período anterior y del siguiente aceptado, código de dos períodos
  atrás rechazado, el mismo código usado dos veces rechazado la segunda vez, y comparación en tiempo
  constante en uso.

**Auditoría de solo agregar.**
- Tabla `auditoria` con: quién, rol, acción, entidad, id, valor anterior y nuevo (JSONB), IP y fecha.
- Se escribe en la misma transacción que el cambio. Los intentos fallidos se escriben en una transacción
  aparte.
- Un trigger impide UPDATE y DELETE incluso al dueño de la tabla.
- Registra también las consultas de fichas de clientes y expedientes («quién vio»).

**Enlaces de los correos.** Verificación e invitación llevan el token en el fragmento de la URL
(`#t=…`), que nunca llega a los logs del servidor. En la base se guarda solo el hash del token, con
vencimiento y uso único.

**Logs.** Van a la salida estándar e identifican a los usuarios por id, nunca por correo ni nombre. El log
de nginx no registra la cadena de consulta.

## Etapa 1: base y Docker

- **Backend:** esqueleto generado con Spring Initializr (Boot 4.2.0, Java 17, Maven Wrapper), perfiles
  `local`, `test` y `prod`, y seguridad con todo denegado salvo `/actuator/health`. Flyway V1 solo con la
  configuración base.
- **Frontend:**
  - Vite con el componente de shadcn ya inicializado.
  - Tokens de diseño, logotipo SVG y estructura: menú lateral plegable, que en el celular se vuelve
    desplegable (Sheet); encabezado con buscador, menú del usuario y selector de tema.
  - Modo oscuro diseñado aparte, y estados vacíos, de carga y de error.
  - Tarjetas «Próximamente» para Biblioteca, Fondos de terceros, Reportes, Contabilidad, Correo (Gmail),
    WhatsApp, SATJE y Facturación SRI.
  - Pantalla de la calculadora de plazos con el aviso «Reglas pendientes de validación».
- **`docker-compose.yml`:** postgres, seaweedfs, mailpit, backend y frontend, todos con healthcheck.
  - El frontend es nginx: sirve el build y hace de proxy de `/api` al backend en un solo origen, así que no
    hace falta CORS. También pone las cabeceras CSP, frame-ancestors, nosniff y Referrer-Policy.
  - Puertos solo en 127.0.0.1: la app en 8080, Mailpit en 8025, el backend en 8081 para desarrollo y
    PostgreSQL en 55432, para no chocar con el PostgreSQL local.
  - En PostgreSQL 18 el volumen se monta en `/var/lib/postgresql`.
- **`.env.example`:** solo marcadores y comandos para generar valores (`openssl rand`), sin secretos. Las
  variables obligatorias usan `${VAR:?mensaje}` para fallar con un mensaje claro. Juan crea su `.env` con
  `cp .env.example .env`. Yo nunca leo ni edito `.env`; para mis pruebas de humo uso un archivo desechable
  con valores aleatorios en el scratchpad (`docker compose --env-file …`).
- **Dockerfiles:** multietapa, se ejecutan con un usuario sin privilegios y con versiones fijas.
- **`.github/workflows/ci.yml`:** tres trabajos.
  - Backend: `./mvnw -B verify`, con Testcontainers.
  - Frontend: `npm ci`, lint, typecheck, test y build con Node 26.
  - Construcción de las dos imágenes.
- **Documentación:** sección «Comandos» de `CLAUDE.md`; `docs/progreso.md`; `.nvmrc` con 26.

**Dirección visual propuesta.**
- Azul marino profundo (`#0B1B33` en el menú lateral, `#1B3A6B` como primario) y grises fríos.
- Acento dorado suave: `#C5A253` para detalles y `#8C6D1F` cuando es texto sobre blanco, para cumplir AA.
- Estados: rojo `#B42318`, ámbar `#B54708` y verde `#067647`, con fondos tenues.
- Modo oscuro: fondo `#0B1220` y superficies escalonadas, no invertidas; el dorado algo más claro.
- Cifras tabulares (`tnum`) en tablas y montos.
- El contraste AA se verifica al implementar.

## Etapa 2: cuentas, despachos y seguridad

- **Migraciones:** roles, `despacho` y `usuario` con RLS, sesiones, intentos, solicitudes de registro,
  tokens, auditoría y funciones.
- **Autoregistro:**
  - «Probar gratis 7 días, sin tarjeta» pide nombre del despacho, nombre, correo y contraseña.
  - Se envía un correo con estilo de marca a Mailpit.
  - Al verificar se crean el despacho (en prueba hasta dentro de 7 días, Firma/Estudio, cupo 5) y su
    administrador, y se pasa a la inscripción del 2FA.
  - La solicitud se guarda pendiente: no se crean despachos sin verificar.
- **Superadministrador inicial:** se crea al arrancar desde `ALTIOR_SUPERADMIN_CORREO` y
  `ALTIOR_SUPERADMIN_CONTRASENA`. La operación es idempotente aunque arranquen dos instancias. Inscribe el
  2FA en su primer inicio.
- **Panel del superadministrador:**
  - Indicadores: despachos por estado, pruebas por vencer y usuarios activos.
  - Tabla de despachos: plan, estado, usuarios usados sobre el cupo y fin de la prueba.
  - Cambio de estado y de plan o cupo, con confirmación y código TOTP. Dar de baja exige además escribir el
    nombre del despacho.
  - La prueba vencida pasa a «suspendido» con un UPDATE idempotente, al iniciar sesión y en una tarea
    periódica que no duplica la auditoría.
- **Usuarios del despacho:** el administrador crea usuarios dentro del cupo y les asigna un rol. El usuario
  recibe una invitación por correo para fijar su contraseña. El administrador también puede cambiar el rol
  o desactivar al usuario, y eso revoca sus sesiones. En la configuración del despacho se elige la
  visibilidad de los expedientes (todo el despacho o solo los asignados) y si el 2FA es obligatorio para
  todos.
- **Pantallas:** iniciar sesión, registro, verificación de correo, activar cuenta, 2FA (inscripción y
  código), panel de plataforma, usuarios y auditoría (administrador).
- **Datos de demostración (parte 1):**
  - Dos despachos ficticios con un administrador, dos abogados y un asistente cada uno.
  - Contraseña común tomada de `ALTIOR_DEMO_CONTRASENA`; los administradores, ya inscritos con
    `ALTIOR_DEMO_TOTP_SECRETO`.
  - Correos `@*.test`. Solo se cargan en el perfil `local`.
- **Pruebas (Testcontainers, PostgreSQL 18):**
  - `AislamientoBaseDatosTest`: conectado como `altior_app`:
    - con el contexto A solo se ven filas de A;
    - sin contexto no se ve ninguna, y en el ámbito plataforma no aparecen filas de los despachos;
    - las inserciones con el despacho B fallan y los UPDATE o DELETE sobre B afectan 0 filas;
    - el rol no es superusuario, no salta RLS y no es dueño de las tablas;
    - las funciones `SECURITY DEFINER` tienen el `search_path` fijo (`pg_proc.proconfig`), PUBLIC no puede
      ejecutarlas y solo `altior_app` tiene EXECUTE (`has_function_privilege`).
  - `AislamientoApiTest`: leer, editar y borrar datos del otro despacho por la API devuelve 404.
  - `AutenticacionTest`:
    - sin sesión se responde 401, y una ruta desconocida también queda denegada;
    - falta de CSRF: la petición se rechaza;
    - atributos de la cookie;
    - bloqueo por intentos;
    - el 2FA obligatorio no se puede saltar;
    - la sesión se revoca al desactivar al usuario.
  - `DespachoSuspendidoTest`: el inicio de sesión se rechaza y una sesión ya abierta se corta.
  - `PermisosPorRolTest`: el superadministrador recibe 403 en las rutas del despacho, y el abogado y el
    asistente en las de usuarios y auditoría.
  - `AuditoriaSoloAgregarTest`.
  - Pruebas unitarias de TOTP: vectores del RFC 6238, tolerancia de un período, rechazo de la reutilización
    y comparación en tiempo constante.
  - Pruebas de reautenticación: con TOTP si el usuario tiene 2FA y con contraseña si no lo tiene.

## Etapa 3: núcleo del despacho

- **Clientes:**
  - Ficha de persona natural o jurídica; la jurídica con razón social, RUC, representante legal y contactos.
  - Validación de cédula (módulo 10, provincia y tercer dígito) y de RUC (persona natural, sociedad privada
    y entidad pública), en el backend y repetida en el frontend.
  - Búsqueda sin distinguir tildes (extensión `unaccent`).
  - Ficha con sus expedientes, próximas audiencias y estado de cuenta.
- **Expedientes:**
  - Número de causa, materia (lista de §6), juzgado o unidad, juez, estado (activo, suspendido, archivado o
    en ejecución), fecha de inicio.
  - Varios clientes con su calidad procesal, y contrapartes.
  - Equipo asignado (abogados y asistentes) y marca «Confidencial / Restringido».
  - Actuaciones con fecha.
  - Búsqueda por los criterios de §5.
- **Agenda:**
  - Audiencias vinculadas al expediente, con el abogado responsable y participantes: cliente, contraparte,
    juez o unidad, peritos y testigos.
  - Vistas de mes, semana y día, y una lista; filtros por abogado y materia.
- **Tareas:** con responsable, fecha límite, prioridad y estado, y opcionalmente un expediente. Las vencidas
  se muestran en rojo y las próximas en ámbar.
- **Honorarios:**
  - Un acuerdo por expediente, de tipo fijo, cuotas, por hora, porcentaje o iguala.
  - Cuotas generadas y registro de tiempo.
  - Abonos, que el administrador puede anular con motivo (no se borran).
  - Estado de cuenta del cliente con su saldo.
  - Dinero en `NUMERIC(14,2)` y `BigDecimal`; USD con formato es-EC.
- **Inicio:**
  - Agenda de hoy como línea de tiempo (America/Guayaquil), tareas del día y próximos vencimientos.
  - Tarjetas de indicadores y gráfico de cobros de los últimos 6 meses frente a lo pendiente, filtrados
    según el rol.
- **Permisos:** se aplican en los servicios (matriz abajo); la lista y el detalle usan el mismo predicado de
  visibilidad.
- **Datos de demostración (parte 2):**
  - Clientes, expedientes (uno o dos restringidos), audiencias y tareas con fechas relativas al día en que
    se carga la base.
  - Acuerdos de los cinco tipos con abonos de los últimos meses.
  - Identificaciones `0000000001`, `0000000002`, etc., y RUC `00000000NN001`.
- **Pruebas:**
  - Validadores de cédula y RUC.
  - Cálculos de honorarios: el reparto de cuotas con centavos, la iguala por meses, el porcentaje, y el
    saldo con abonos aplicados en orden de vencimiento.
  - Matriz de permisos y expediente restringido.
  - Aislamiento de los módulos nuevos, añadidos a las pruebas de la etapa 2.
- **Solo si sobra tiempo:** documentos del expediente en SeaweedFS, con cifrado por sobre y enlace firmado.

**Matriz aplicada (aprobada por Juan).** El administrador del despacho puede todo dentro de su despacho, ve
los expedientes restringidos y es el único que quita la marca de restringido.

| Acción | Abogado | Asistente |
|---|---|---|
| Ver expedientes y sus audiencias y tareas | Según la visibilidad del despacho; restringidos solo si está asignado | Igual |
| Crear y editar clientes, expedientes, audiencias y tareas | Sí | Sí |
| Eliminar (borrado lógico y auditado) | Sí | No |
| Marcar como restringido | Sí | No |
| Ver honorarios | Solo de expedientes asignados | De expedientes visibles |
| Crear o editar el acuerdo de honorarios | No | No |
| Registrar abonos | No | Sí |
| Anular abonos | No | No |
| Registrar tiempo trabajado | Sí, en sus expedientes asignados | No |
| Usuarios, auditoría y configuración del despacho | No | No |

## Etapa 4: pulido y demostración

- Repaso de todas las pantallas en computador y en ancho de celular: estados vacíos, carga, errores claros,
  foco visible y navegación con teclado.
- `docs/demo-viernes.md`: guion con los usuarios de prueba. Pasos:
  1. `docker compose down -v` y `docker compose up --build`, para que «hoy» tenga datos.
  2. Registrar un despacho y verificar el correo en Mailpit.
  3. Inscribir el 2FA.
  4. Entrar con cada rol.
  5. Comprobar que el despacho A no ve nada del B.
  6. Suspender el despacho B desde el panel del superadministrador y ver que queda bloqueado.
- Ensayo completo partiendo de una base vacía.

## Suposiciones (aprobadas por Juan el 8 de diciembre)

1. **Estados del despacho:**
   - Desde «en prueba» o «activo» se puede pasar a suspendido o dado de baja.
   - Reactivar lleva de «suspendido» o «dado de baja» a «activo»; desde «dado de baja» solo durante los 60
     días de gracia.
   - El borrado al terminar la gracia no entra en la demo.
2. **Honorarios:**
   - El acuerdo indica un cliente pagador, que es uno de los clientes del expediente.
   - La iguala se devenga por mes iniciado.
   - El porcentaje no genera saldo hasta que se registra el monto del resultado.
   - Se permiten abonos mayores al saldo, y lo que sobra se muestra como «saldo a favor».
3. **Identificación:**
   - Única por despacho; tipos cédula, RUC y pasaporte (el pasaporte sin validación de formato).
   - El formato se valida al crear o cambiar la identificación, para que los datos de demostración
     `00000000NN` (que no existen en la realidad) puedan cargarse.
4. **Seguridad:**
   - Bloqueo tras 5 intentos fallidos durante 15 minutos.
   - Límite de 5 registros por IP al día.
   - Ambos configurables por variable de entorno.
5. **Usuarios nuevos:** el administrador no escribe la contraseña de nadie; el usuario la fija desde la
   invitación.
6. **Fuera de esta entrega:** comprobar contraseñas filtradas (S5, propuesto), avisar por correo al
   administrador cuando actúa el superadministrador (§4, propuesto), recuperar la contraseña y crear
   despachos a mano desde el panel (este último solo si sobra tiempo, porque reutiliza la invitación).

## Riesgos para el viernes

1. **Alcance:** es mucho para tres días y medio con cuatro paradas de revisión. Si el tiempo no alcanza,
   recorto en este orden:
   1. Documentos.
   2. Honorarios por hora y por porcentaje (dejando fijo, cuotas e iguala).
   3. El resto de honorarios.
   4. Las vistas de semana y día del calendario (quedarían mes y lista).

   Nunca recorto el aislamiento, los permisos ni sus pruebas.
2. **Cookie Secure sobre http://localhost:**
   - Chrome, Edge y Firefox la aceptan. Safari puede rechazarla.
   - Un celular conectado por la red local no puede iniciar sesión, porque no es HTTPS.
   - La demo se hace en Chrome, y la vista de celular con el modo responsivo del navegador. Para usar un
     teléfono real haría falta HTTPS local, que queda fuera.
3. **Versiones nuevas:** Spring Boot 4.2.0 y Vite 8 son versiones .0. Si alguna integración falla
   (Spring Session, Flyway o Testcontainers 2), lo resuelvo dentro de la misma familia de versiones y aviso.
4. **Node local:** en este equipo está la versión 22.14, instalada con nvm (en `~/.nvm`). Docker y la CI
   usan la 26, y las herramientas funcionan con la 22. Para alinearlo: `nvm install 26`, que te pediré
   antes de ejecutar.
5. **Primera construcción:** la primera `docker compose up --build` descarga Maven y npm (varios minutos).
   Conviene hacerla antes del viernes.
6. **El aspecto visual es subjetivo:** por eso la parada de la etapa 1 sirve para corregir la dirección
   antes de construir pantallas. `CLAUDE.md` pide prototipar las pantallas principales; esta demo hará ese
   papel ante el abogado.
7. **RLS que falla cerrado:** una consulta fuera de transacción devuelve vacío, no un error. Lo mitigan
   `open-in-view=false`, los servicios transaccionales y las pruebas.

## Verificación

- **Cada etapa:**
  - `cd backend && ./mvnw -B verify`.
  - `cd frontend && npm run lint && npm run typecheck && npm test && npm run build`.
  - `docker compose up --build` y `docker compose ps`, con todo «healthy».
  - Te muestro la salida real de las pruebas y un mensaje de commit sugerido.
- **Etapa 1:**
  - http://localhost:8080 muestra la estructura en claro y oscuro, y en el ancho de celular.
  - `curl -i http://localhost:8081/api/x` responde 401 y `/actuator/health` responde UP.
  - Mailpit responde en http://localhost:8025.
- **Etapa 2:** recorrido manual de registro, Mailpit, verificación, 2FA, panel, suspensión y bloqueo, más
  las pruebas de aislamiento, autenticación y permisos en verde.
- **Etapa 3:** recorrido con cada rol (abogado sin acceso a abonos, asistente sin eliminar, restringidos
  ocultos), más las pruebas de dinero y permisos.
- **Etapa 4:** ensayo del guion completo desde `docker compose down -v`.

## Documentos que se actualizan

- `CLAUDE.md`: sección «Comandos» y decisiones nuevas.
- `decisiones-v1.md` §3 (plan y cupo de la prueba, primer administrador confirmado) y la referencia a P7.
- `docs/progreso.md`.
- `docs/decisiones/0002-aislamiento-con-rls.md`: roles de la base, contexto por transacción, ámbito
  plataforma y protección de las funciones `SECURITY DEFINER` (`search_path` fijo, EXECUTE solo para
  `altior_app`).
- `docs/demo-viernes.md`.
