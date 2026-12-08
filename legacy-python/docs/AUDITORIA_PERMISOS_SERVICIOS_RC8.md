# Inventario estático de autorización por servicio — RC8

Este inventario se generó examinando decoradores de métodos públicos de clases `*Service`. **La ausencia de `@_requires` no prueba por sí sola una vulnerabilidad** (algunos métodos pueden ser operaciones de mantenimiento o lectura), pero señala operaciones que requieren revisión manual y pruebas negativas antes de producción. No es una auditoría de seguridad completa.

Métodos públicos sin decorador `_requires` detectados: **54**.

| Archivo | Línea | Servicio | Método | Decoradores |
|---|---:|---|---|---|
| `altior/authorities.py` | 54 | `AuthorityCatalogService` | `list` | sin decorador |
| `altior/authorities.py` | 64 | `AuthorityCatalogService` | `upsert` | sin decorador |
| `altior/authorities.py` | 79 | `AuthorityCatalogService` | `deactivate` | sin decorador |
| `altior/backups.py` | 47 | `BackupService` | `create_encrypted_backup` | sin decorador |
| `altior/backups.py` | 77 | `BackupService` | `restore_to_new_database` | sin decorador |
| `altior/billing.py` | 49 | `BillingService` | `create_draft` | sin decorador |
| `altior/billing.py` | 75 | `BillingService` | `list_invoices` | sin decorador |
| `altior/billing.py` | 81 | `BillingService` | `transition` | sin decorador |
| `altior/billing.py` | 94 | `BillingService` | `get_invoice` | sin decorador |
| `altior/billing.py` | 98 | `BillingService` | `events` | sin decorador |
| `altior/full_backups.py` | 32 | `FullBackupService` | `create` | sin decorador |
| `altior/full_backups.py` | 91 | `FullBackupService` | `restore_to_new_directory` | sin decorador |
| `altior/integrations.py` | 39 | `IntegrationService` | `list_all` | sin decorador |
| `altior/integrations.py` | 41 | `IntegrationService` | `configure` | sin decorador |
| `altior/integrations.py` | 56 | `IntegrationService` | `record_verification` | sin decorador |
| `altior/integrations.py` | 64 | `IntegrationService` | `get` | sin decorador |
| `altior/judicial_portal.py` | 41 | `JudicialPortalService` | `create_record` | sin decorador |
| `altior/judicial_portal.py` | 72 | `JudicialPortalService` | `list_records` | sin decorador |
| `altior/judicial_portal.py` | 84 | `JudicialPortalService` | `transition` | sin decorador |
| `altior/judicial_portal.py` | 91 | `JudicialPortalService` | `get_record` | sin decorador |
| `altior/licensing.py` | 48 | `LicensingService` | `get_license` | sin decorador |
| `altior/licensing.py` | 57 | `LicensingService` | `set_license` | sin decorador |
| `altior/licensing.py` | 70 | `LicensingService` | `record_payment` | sin decorador |
| `altior/licensing.py` | 84 | `LicensingService` | `review_payment` | sin decorador |
| `altior/licensing.py` | 95 | `LicensingService` | `list_payments` | sin decorador |
| `altior/reports.py` | 31 | `ReportService` | `build` | sin decorador |
| `altior/reports.py` | 70 | `ReportService` | `export_csv` | sin decorador |
| `altior/reports.py` | 77 | `ReportService` | `export_xlsx` | sin decorador |
| `altior/reports.py` | 91 | `ReportService` | `export_pdf` | sin decorador |
| `altior/security.py` | 47 | `UserService` | `create_user` | sin decorador |
| `altior/security.py` | 68 | `UserService` | `list_users` | sin decorador |
| `altior/security.py` | 75 | `UserService` | `authenticate` | sin decorador |
| `altior/security.py` | 97 | `UserService` | `set_active` | sin decorador |
| `altior/security.py` | 104 | `UserService` | `change_password` | sin decorador |
| `altior/service.py` | 62 | `AltiorService` | `create_firm` | sin decorador |
| `altior/settings.py` | 48 | `SettingsService` | `get_all` | sin decorador |
| `altior/settings.py` | 61 | `SettingsService` | `update` | sin decorador |
| `altior/signatures.py` | 43 | `SignatureService` | `create_request` | sin decorador |
| `altior/signatures.py` | 53 | `SignatureService` | `list_requests` | sin decorador |
| `altior/signatures.py` | 62 | `SignatureService` | `transition` | sin decorador |
| `altior/sync.py` | 54 | `SyncService` | `queue` | sin decorador |
| `altior/sync.py` | 62 | `SyncService` | `list_outbox` | sin decorador |
| `altior/sync.py` | 69 | `SyncService` | `counts` | sin decorador |
| `altior/sync.py` | 76 | `SyncService` | `mark_result` | sin decorador |
| `altior/sync.py` | 82 | `SyncService` | `register_conflict` | sin decorador |
| `altior/sync.py` | 91 | `SyncService` | `list_conflicts` | sin decorador |
| `altior/sync.py` | 96 | `SyncService` | `resolve_conflict` | sin decorador |
| `altior/sync.py` | 109 | `SyncService` | `build_transport_batch` | sin decorador |
| `altior/sync.py` | 136 | `SyncService` | `acknowledge_remote` | sin decorador |
| `altior/templates.py` | 24 | `TemplateService` | `list` | sin decorador |
| `altior/templates.py` | 35 | `TemplateService` | `get` | sin decorador |
| `altior/templates.py` | 41 | `TemplateService` | `create` | sin decorador |
| `altior/templates.py` | 50 | `TemplateService` | `update` | sin decorador |
| `altior/templates.py` | 58 | `TemplateService` | `archive` | sin decorador |

## Criterio de liberación

Antes de producción, asignar un permiso explícito a cada operación sensible, exigir sesión autenticada por defecto en la aplicación, verificar que las verificaciones de permisos se ejecutan en los servicios y no solo en la interfaz, y añadir pruebas de denegación para cada rol y firma. Los servicios de usuarios, licencias, integraciones, respaldos, sincronización, reportes y catálogo jurídico requieren revisión prioritaria.
