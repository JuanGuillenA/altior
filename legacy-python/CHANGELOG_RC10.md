# ALTIOR RC10 — Registro de cambios

## Protección de reconciliación de sincronización

- Protegí `apply_reviewed` con `sync.manage`.
- Protegí `list_conflicts` con `sync.read`.
- Protegí `resolve_conflict` con `sync.manage`.
- Añadí pruebas negativas que confirman que un rol de solo lectura puede consultar conflictos, pero no aplicar eventos remotos ni resolverlos.
- Añadí una comprobación a la puerta de calidad para confirmar que los tres métodos mantienen sus permisos explícitos.
- Actualicé el identificador de la candidata a `0.68.0-rc10`.

## Límites

El control de rol no sustituye autenticación fuerte del servidor, aislamiento validado de cada registro, pruebas de carga, revisión de sincronización en producción ni auditoría independiente.
