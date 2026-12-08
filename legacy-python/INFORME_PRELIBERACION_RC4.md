# Informe de preliberación — ALTIOR RC4

**Estado:** candidata de desarrollo; no autorizada para producción con expedientes reales.

## Resultado de verificaciones ejecutadas

- Compilación Python: aprobada.
- Suite unitaria: 251 pruebas aprobadas.
- Prueba de interfaz disponible: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- La puerta de calidad (`tools/release_gate.py`) debe ejecutarse para reproducir las verificaciones estáticas y dejar constancia de sus bloqueos.

## Mejora principal de esta etapa

Se añadió autorización en el servicio principal. Las operaciones críticas de clientes, expedientes, agenda, finanzas, biblioteca jurídica y plazos consultan el rol cuando existe una sesión autenticada. La aplicación establece el rol tras el acceso local. El resumen contable global requiere permiso separado del registro de movimientos.

## Riesgos y bloqueos aún abiertos

1. Los servicios auxiliares necesitan revisión individual para comprobar que todas sus operaciones de lectura y escritura aplican permisos equivalentes.
2. La autorización local no sustituye el aislamiento de tenants, controles del servidor, gestión de sesiones segura ni auditoría independiente.
3. Los documentos almacenados localmente no cuentan todavía con cifrado de aplicación en reposo.
4. Deben realizarse pruebas de restauración y continuidad en equipos de destino.
5. No se verificaron conexiones productivas para Gmail/Microsoft, SATJE, WhatsApp Business, facturación SRI o firma electrónica criptográfica.
6. La sincronización requiere despliegue y pruebas de concurrencia, conflictos, autenticación, autorización y recuperación.
7. No se generaron binarios nativos firmados/notarizados para macOS/Windows ni clientes Android/iOS.
8. La biblioteca normativa requiere verificación oficial y control de vigencia por documento.

## Recomendación

No usar esta candidata con información jurídica confidencial. Próximo bloque: auditar permisos de cada servicio auxiliar y aplicar pruebas negativas de acceso por rol; después, cifrado de documentos y recuperación de respaldos en un entorno aislado.
