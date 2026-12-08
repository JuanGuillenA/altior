# Revisión de permisos de reconciliación — RC10

| Operación | Permiso | Efecto esperado |
|---|---|---|
| `apply_reviewed` | `sync.manage` | Solo roles autorizados aplican un evento previamente revisado. |
| `list_conflicts` | `sync.read` | Los roles con lectura de sincronización consultan conflictos de su firma. |
| `resolve_conflict` | `sync.manage` | Solo roles autorizados deciden si conservar local o aceptar remoto. |

Las pruebas cubren denegación al rol `Solo lectura` para aplicar eventos y resolver conflictos, y permiten consultar la lista. El servicio sigue limitado a tipos de entidad con adaptadores explícitos; no debe tratarse como sincronización de producción certificada.
