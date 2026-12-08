# Reconciliación y resolución explícita de conflictos — v30

## Qué añade

- Método `SyncReconciler.resolve_conflict(conflict_id, decision, justification)`.
- Decisiones admitidas: `local` para conservar la versión local o `remoto` para aceptar campos remotos permitidos.
- Justificación obligatoria de al menos 8 caracteres.
- Resolución limitada a la firma del servicio.
- Validación de referencias cliente/expediente dentro de la misma firma.
- Registro de auditoría y conservación del motivo de resolución.
- La opción remota actualiza únicamente campos de la lista permitida y no modifica `id` ni `created_at`.

## Límites

- Se soportan únicamente clientes, expedientes y agenda.
- No hay resolución automática ni mezcla campo a campo.
- La interfaz gráfica de administración de conflictos todavía debe conectarse a este método.
- La API sigue siendo experimental; no exponer a Internet ni usar con datos reales.
- Las pruebas unitarias no sustituyen pruebas de concurrencia multi-dispositivo, revisión de seguridad ni despliegue de producción.

## Pruebas

`python -m unittest discover -s tests -v`

La suite v30 contiene 173 pruebas automatizadas aprobadas en el entorno de desarrollo.
