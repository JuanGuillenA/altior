# ALTIOR RC9 — Informe de preliberación

## Resumen

RC9 aborda el hallazgo de RC8 sobre operaciones públicas de servicios sin decorador de autorización. Se agregaron permisos explícitos a operaciones de negocio y una verificación estática para impedir que vuelvan a pasar inadvertidas en el control de calidad.

## Evidencia ejecutada

- Compilación de Python: aprobada mediante `compileall`.
- Suite automatizada: 266 pruebas aprobadas.
- Prueba visual disponible: aprobada (`SMOKE UI V52`); cubre Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica, no todas las interacciones.
- Puerta estática: 8/8 comprobaciones aprobadas, incluida la auditoría AST de operaciones públicas de servicios.

## Hallazgo RC8 y tratamiento

El inventario RC8 detectó 54 métodos públicos sin decorador explícito. En RC9, las operaciones de negocio de esa lista se han decorado con permisos. El análisis AST actual informa 13 métodos sin decorador: métodos de sesión/autorización, creación inicial de firma, autenticación y utilidades estáticas de la matriz de permisos. La puerta de calidad los excluye expresamente por no ser operaciones de negocio ordinarias; esta exclusión requiere revisión humana periódica.

## Bloqueos de producción que continúan

- No se verificó OAuth real para Gmail/Microsoft ni recepción/envío productivo.
- No se verificó integración oficial de SATJE ni API productiva de WhatsApp Business.
- No se verificó facturación electrónica SRI real ni firma electrónica validada criptográficamente.
- No se desplegó un servidor de sincronización de producción ni se probaron conflictos multi-dispositivo bajo carga.
- No se ha completado la auditoría independiente de seguridad ni validado el cifrado de todos los documentos de trabajo en reposo.
- No existen en esta entrega binarios nativos firmados/notarizados para macOS/Windows ni clientes Android/iOS.

## Dictamen

RC9 es una candidata de desarrollo. El éxito de pruebas locales no constituye certificación de seguridad ni aprobación para expedientes reales o información jurídica confidencial.
