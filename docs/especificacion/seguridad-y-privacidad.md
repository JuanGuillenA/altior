# Altior — Requisitos de seguridad y protección de datos (LOPDP)

Complementa a `decisiones-v1.md`. Estos requisitos son obligatorios salvo los marcados **(propuesto)**
o **POR DEFINIR**. Ninguna funcionalidad se da por terminada si incumple alguno.

> Este documento orienta el diseño técnico. No es asesoría legal: los textos legales, el contrato de
> encargo y la evaluación de impacto debe revisarlos un abogado especialista en protección de datos.

## 1. Estándar de referencia

- Requisitos de seguridad según OWASP ASVS nivel 2 y riesgos según OWASP Top 10.
- Cada módulo, antes de cerrarse, se revisa contra esta lista y contra el ASVS.

## 2. Aislamiento entre despachos y permisos

- S1. Aislamiento en dos capas: filtro por despacho en la aplicación y, además, Row-Level Security de
  PostgreSQL. Si una capa falla, la otra impide ver datos ajenos.
- S2. Control por objeto en cada acceso por identificador: despacho, permiso del rol, asignación al
  expediente y marca "Confidencial / Restringido". Nunca confiar en que la interfaz oculta algo.
- S3. Pruebas automáticas que intentan leer, editar y descargar datos de otro despacho y de expedientes
  restringidos; deben fallar siempre. Son parte obligatoria de la CI.
- S4. El superadministrador no accede a clientes ni expedientes. Si un despacho pide soporte sobre sus
  datos, su administrador concede un acceso temporal, limitado y auditado (propuesto).

## 3. Autenticación y sesiones

- S5. Contraseñas con Argon2id (o bcrypt si no es posible), longitud mínima de 12 caracteres y
  comprobación contra contraseñas filtradas conocidas (propuesto).
- S6. Límite de intentos por cuenta y por dirección IP, y límite de peticiones en los endpoints sensibles.
- S7. Sesión en cookie HttpOnly, Secure y SameSite; protección CSRF; cierre a los 60 minutos de inactividad.
- S8. Las sesiones se revocan al cambiar la contraseña, desactivar o reasignar a un usuario, o cambiar sus permisos.
- S9. 2FA con app de códigos (TOTP) y códigos de recuperación de un solo uso.
- S10. Volver a pedir contraseña o 2FA para acciones críticas: exportar todo el despacho, cambiar
  permisos, eliminar datos, cambiar la configuración de seguridad.

## 4. Transporte y navegador

- S11. Solo HTTPS (TLS 1.2 o superior) con HSTS.
- S12. Cabeceras de seguridad: Content-Security-Policy, prohibición de mostrarse dentro de otra web,
  `X-Content-Type-Options` y `Referrer-Policy`. CORS limitado al dominio propio.

## 5. Archivos y secretos

- S13. Archivos subidos: verificar el tipo real (no solo la extensión), limitar el tamaño, sanear el
  nombre y analizarlos con antivirus antes de dejarlos disponibles.
- S14. El almacenamiento de archivos nunca es público. Las descargas se hacen con enlaces firmados de
  corta duración, generados solo después de verificar permisos (S2).
- S15. Los secretos de cada despacho (tokens de Gmail, certificados .p12) se guardan cifrados por sobre
  con la clave maestra del KMS, nunca en variables de entorno ni en logs. Se piden los permisos mínimos
  necesarios a cada proveedor.

## 6. Registros y auditoría

- S16. Los logs técnicos no contienen datos personales, contenido de expedientes, contraseñas ni tokens.
- S17. La auditoría es de solo agregar: nadie, ni siquiera el administrador, puede editarla o borrarla.
  Registra quién vio, creó, editó, exportó o borró qué, cuándo y desde dónde, con valor anterior y nuevo.
  Retención de la auditoría: POR DEFINIR.
- S18. Alertas ante señales de ataque o abuso: muchos intentos fallidos, accesos desde lugares
  inusuales, exportaciones o descargas masivas.

## 7. Infraestructura y operación

- S19. Entornos separados (desarrollo, pruebas y producción) con cuentas, claves y bases distintas.
  Nunca hay datos reales fuera de producción.
- S20. Permisos de nube con mínimo privilegio. El acceso a producción exige 2FA y queda registrado.
- S21. Respaldos cifrados, diarios, con retención de 60 días y en otra región. Restauración probada de
  forma periódica. Objetivos de recuperación (cuánto dato se puede perder y en cuánto tiempo se vuelve
  a operar): POR DEFINIR.
- S22. En la CI: análisis de dependencias vulnerables, análisis estático de código, detección de
  secretos y análisis de imágenes de contenedor. Dependencias con versión fija.
- S23. Antes de cargar datos reales: prueba de penetración por un tercero y corrección de lo encontrado.

## 8. Protección de datos personales (LOPDP)

### Roles legales
- P1. Cada despacho es **responsable** del tratamiento de los datos de sus clientes; Altior es
  **encargado**. Altior es responsable de los datos de sus propios usuarios (cuentas y facturación).
- P2. Contrato de encargo con cada despacho (puede ir dentro de los términos de servicio), con la lista
  de subencargados: proveedor de nube, Google, pasarela de pago, proveedor de facturación electrónica y,
  en fase 2, Meta. POR DEFINIR, con revisión legal.

### Vulneraciones de seguridad
- P3. Procedimiento de respuesta a incidentes escrito antes del lanzamiento.
- P4. Según la norma técnica de la Superintendencia (Resolución SPDP-SPD-2026-0040-R, septiembre de
  2026), el encargado avisa al responsable en máximo dos días, y el responsable notifica a la
  Superintendencia en el término de cinco días. Por eso el sistema debe permitir saber rápido qué
  despachos y qué titulares se vieron afectados (gracias a S17) y tener un contacto de seguridad de cada despacho.

### Derechos de los titulares
- P5. Herramientas para que el despacho atienda los derechos de sus clientes: ver y exportar todos los
  datos de un cliente, corregirlos, y eliminarlos o anonimizarlos cuando no exista obligación de
  conservarlos.
- P6. Retención: al cancelar, 60 días de gracia y luego borrado. Los respaldos guardan 60 días más, así
  que el borrado completo termina cuando vence el último respaldo. La política de privacidad debe decirlo.

### Datos especialmente sensibles
- P7. Expedientes de familia, niñez y adolescencia y penal, y documentos que puedan contener datos de
  salud: tratados como sensibles. Propuesto: esos expedientes nacen marcados como restringidos y el
  administrador puede cambiarlo.
- P8. Minimización: solo se piden los datos necesarios; los campos opcionales se marcan como tales.

### Transferencia internacional
- P9. Si la región de la nube está fuera de Ecuador, la transferencia debe cumplir la Norma General de
  Transferencia (Resolución SPDP-SPD-2026-0004-R, febrero de 2026): país con nivel adecuado o garantías
  como cláusulas contractuales tipo. Región y base legal: POR DEFINIR antes de elegir proveedor.

### Documentación obligatoria antes del lanzamiento (POR DEFINIR, con revisión legal)
- P10. Análisis de riesgos y evaluación de impacto (EIPD), por tratarse de datos sensibles y bajo secreto profesional.
- P11. Registro de actividades de tratamiento.
- P12. Política de privacidad, términos de servicio y aviso de cookies (solo cookies necesarias).
- P13. Evaluar si Altior debe designar un delegado de protección de datos.
- P14. Consentimiento de WhatsApp registrado en la ficha del cliente (fase 2).
