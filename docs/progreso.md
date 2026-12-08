# Progreso de la demostración del viernes 11 de diciembre de 2026

Documento vivo para que cualquier sesión pueda continuar sin perder contexto.
El plan aprobado por Juan (8 de diciembre), con todos sus ajustes, está en `docs/plan-demo-viernes.md`.
Tiene cuatro etapas; se detiene al final de cada una para su revisión. Juan hace los commits desde
GitHub Desktop: aquí no se hacen commits ni push.

## Estado

| Etapa | Estado |
|---|---|
| 1. Base, Docker, sistema de diseño y CI | Aprobada por Juan y commiteada (`cc7b592`, 8 de diciembre) |
| 2. Cuentas, despachos, seguridad y superadministrador | Pendiente |
| 3. Clientes, expedientes, agenda, tareas, honorarios e inicio | Pendiente |
| 4. Pulido, datos de demostración y guion | Pendiente |

## Etapa 1: qué quedó hecho

**Backend** (`backend/`)
- Spring Boot 4.2.0 con Java 17, Maven Wrapper y paquete raíz `ec.altior`.
- Seguridad (`configuracion/SeguridadConfig`): todo denegado salvo `GET /actuator/health`. Sin sesión
  responde 401; CSRF para aplicaciones de una sola página (`csrf.spa()`); cabeceras CSP, X-Frame-Options,
  nosniff y Referrer-Policy. Sin el usuario en memoria que Spring Boot crea por defecto.
- Sesión configurada desde ya: cookie `ALTIOR_SESION` HttpOnly, Secure y SameSite=Strict, cierre a los 60
  minutos. Sesiones en PostgreSQL con Spring Session JDBC (tablas en `V1__base.sql`).
- Base de datos: `docker/postgres/01-roles.sh` crea `altior_propietario` (dueño, lo usa Flyway) y
  `altior_app` (la aplicación: sin superusuario, sin BYPASSRLS y sin ser dueño de nada). `V1__base.sql`
  quita los permisos por defecto de PUBLIC y concede a `altior_app` solo lo explícito.
- Pruebas (Testcontainers con `postgres:18.7-alpine` y el mismo script de roles):
  `SeguridadPorDefectoTest` (6) y `RolesDeBaseDeDatosTest` (3).
- Perfil `prod`: registros estructurados (ECS) a la salida estándar.

**Frontend** (`frontend/`)
- Vite 8, React 19, TypeScript 6 estricto, Tailwind 4, shadcn/ui (estilo radix-vega) y lucide.
- Sistema de diseño en `src/index.css`: azul marino, grises fríos, dorado suave de acento y colores de
  estado (vencido, próximo y pagado), con un modo oscuro con paleta propia. Inter Variable alojada en el
  sitio, con cifras tabulares (utilidad `cifras`).
- Estructura: menú lateral plegable (que en el celular es un panel desplegable), encabezado con
  navegación rápida (Ctrl/⌘ K), selector de tema (claro, oscuro o según el sistema) y enlace para saltar
  al contenido.
- Componentes comunes: `EncabezadoPagina`, `EstadoVacio`, `Panel`, `TarjetaIndicador`, `InsigniaEstado`,
  `Aviso`, `TarjetaProximamente` y `LineaDeTiempo`.
- Páginas:
  - Inicio, Agenda, Expedientes, Clientes, Tareas y Honorarios: estados vacíos reales, porque aún no hay
    datos.
  - Calculadora de plazos: aviso «Reglas pendientes de validación» y formulario deshabilitado.
  - Próximamente, con 9 módulos.
  - Página no encontrada.
  - Guía visual en `/sistema-de-diseno`.
- Pruebas (Vitest), 21 en total:
  - formato de moneda y fechas en hora de Ecuador;
  - normalización de texto;
  - navegación y paleta;
  - cada ruta se muestra dentro de la estructura;
  - la calculadora no permite calcular.

**Docker y CI**
- `docker-compose.yml`:
  - Servicios: postgres, seaweedfs (S3 con credenciales y sin telemetría), mailpit, backend y frontend
    (nginx que sirve la aplicación y hace de proxy de `/api`).
  - Todos con healthcheck y puertos solo en 127.0.0.1.
  - El backend y el frontend corren con disco de solo lectura.
- `.env.example` sin secretos; `.gitignore` ahora deja versionar `.env.example`.
- `.github/workflows/ci.yml`: backend, frontend e imágenes, con las acciones fijadas por commit.

## Decisiones tomadas durante la etapa 1

- Node 26.14 instalado con nvm, sin cambiar la versión predeterminada del equipo. En la raíz hay un
  `.nvmrc` con 26.
- TypeScript 6.0.3 y no la 7.0, porque typescript-eslint exige una versión anterior a la 6.1.
- shadcn 4.24 usa el paquete `cn` (de shadcn) en lugar de clsx y tailwind-merge, y el paquete `shadcn`
  para sus estilos base: cumplen el mismo papel previsto en el plan.
- Se quitó `next-themes`, que shadcn añade para los avisos; se usa el proveedor de tema propio
  (`src/app/tema.tsx`).
- Los componentes de `src/components/ui` conservan los nombres en inglés de shadcn (código de terceros
  copiado), pero sus textos visibles están en español.
- Las dependencias se instalan cuando se usan: date-fns, TanStack Query, React Hook Form, Zod,
  @hookform/resolvers, Recharts y qrcode.react entran en las etapas 2 y 3.
- El tema se aplica antes de pintar la página con `public/tema.js`, un archivo propio en lugar de un
  script en línea, por la CSP.
- SeaweedFS:
  - Se arranca con `-master.telemetry=false`: por defecto envía estadísticas a un servidor externo.
  - Con credenciales definidas, el acceso anónimo al S3 responde 403.
  - Su servicio IAM interno no tiene autenticación, pero solo es accesible dentro de la red de Docker;
    hay que revisarlo cuando se usen los documentos.
- nginx registra la ruta pedida sin la cadena de consulta (verificado con un token de prueba en la URL).
- Las pruebas de integración del backend usan la anotación `@PruebaDeIntegracion`, que comparte un solo
  contexto de Spring y un solo contenedor de PostgreSQL.

## Pendiente para próximas etapas

- La guía `/sistema-de-diseno` es interna: retirarla o limitarla a desarrollo en la etapa 4.
- Etapa 2:
  - Añadir a `.env.example` las variables del superadministrador inicial, la clave maestra de desarrollo
    y la contraseña y el secreto TOTP de la demostración.
  - Juan debe copiarlas a su `.env`.
- Análisis de seguridad en la CI (S22: dependencias, análisis estático, secretos e imágenes): sigue
  pendiente; no entra en la demostración.
- HSTS: se activará donde termine HTTPS (producción).

## Problemas conocidos

- La cookie Secure sobre http://localhost funciona en Chrome, Edge y Firefox; Safari puede rechazarla.
  La demostración se hace en Chrome.
