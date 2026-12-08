# ALTIOR RC10 — Informe de preliberación

## Cambios

RC10 añade control explícito de permisos al servicio de reconciliación de sincronización. Los cambios remotos requieren `sync.manage`; la consulta de conflictos requiere `sync.read`. Se añadieron pruebas negativas para el rol `Solo lectura`.

## Verificación

- Suite automatizada: 268 pruebas aprobadas.
- Compilación Python: ejecutada y aprobada.
- Prueba visual disponible: ejecutada y aprobada para las pantallas cubiertas por `tools/smoke_ui_v52.py`.
- Puerta estática: ejecutada en el proceso de empaquetado; incluye comprobación de permisos de reconciliación.

## Pendientes críticos de producción

- Cifrado de todos los documentos de trabajo en reposo y gestión segura de claves.
- Auditoría independiente de autorización, aislamiento entre firmas y seguridad del sistema de archivos.
- Pruebas de sincronización multi-dispositivo en servidor desplegado, incluyendo conflictos, fallos de red y recuperación.
- Integraciones productivas de correo, SATJE, WhatsApp Business, SRI y firma criptográfica.
- Instaladores nativos firmados/notarizados para Windows/macOS y clientes Android/iOS.

## Dictamen

RC10 sigue siendo una candidata de desarrollo. No debe usarse aún con expedientes reales ni información confidencial.
