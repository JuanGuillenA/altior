# ALTIOR — plan de empaquetado y plataformas (v26)

## Escritorio
- `ALTIOR.spec` y scripts de build preparan un ejecutable local con PyInstaller.
- La compilación debe ejecutarse en el sistema operativo de destino; un build de macOS no sustituye el de Windows ni viceversa.
- Antes de distribución: instalar en equipos limpios, validar Tk/Tcl, rutas de datos, permisos, migraciones, actualización y desinstalación.
- Windows: generar instalador firmado (p. ej., MSIX/Inno Setup), probar SmartScreen/antivirus y migración de datos.
- macOS: generar `.app`, firmar con Developer ID, notarizar y validar Gatekeeper en Intel/Apple Silicon según soporte objetivo.

## Móvil
El prototipo actual usa Tkinter y no se ejecuta de forma nativa en Android/iOS. No se debe empaquetar como si fuera una app móvil. Para móvil se recomienda un cliente Flutter independiente con SQLite cifrada y una API versionada. iOS requiere macOS/Xcode y firma de Apple; Android requiere Android SDK, firma de release y pruebas en dispositivos reales.

## API remota y sincronización
La cola local `altior.sync.SyncService` prepara eventos; no transporta ni autoriza por red. La API debe implementar antes de producción:
1. TLS obligatorio y autenticación de usuario/dispositivo; MFA para operaciones sensibles.
2. Derivar `firm_id` de la sesión validada en servidor, nunca confiar en el `firm_id` del cuerpo.
3. Autorización por recurso y rol para cada lectura/escritura; límites de tamaño, esquema y frecuencia.
4. Idempotencia persistente por `(firm_id, event_id)` y respuesta estable ante reintentos.
5. Control de revisión/ETag y conflictos explícitos; tombstones para borrados y política de retención.
6. Paginación incremental, cursor opaco, reanudación, revocación de dispositivo y auditoría.
7. Almacenamiento de archivos separado, cifrado, URLs de descarga temporales, antivirus/OCR aislados y hashes verificados.
8. Migraciones, backups del servidor, restauración ensayada, observabilidad y respuesta a incidentes.

## No conectado todavía
No hay en esta etapa servidor remoto de sincronización desplegado, OAuth real para Gmail/Outlook, API oficial SATJE confirmada, integración SRI de producción, proveedor de firma conectado ni pasarela de pagos activa. Configurar un conector no significa que esté operativo.
