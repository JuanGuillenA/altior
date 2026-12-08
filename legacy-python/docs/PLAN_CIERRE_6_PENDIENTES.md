# ALTIOR 0.68.0-rc14 — Plan de cierre de las seis pendientes

Este documento es el tablero operativo de cierre. Una tarea solo se marca como completada cuando existe evidencia verificable; la presencia de un script o una prueba unitaria no equivale a una entrega comercial.

## Estado inicial

- Código desktop y suite automatizada: **verificado parcialmente** (278 pruebas aprobadas en entorno de revisión).
- Compilación Python: **aprobada**.
- Smoke test UI: **aprobado en Xvfb cuando está disponible**; no reemplaza aceptación manual.
- Instalador comercial: **no entregado**.
- Apps móviles nativas: **no incluidas**.
- Servicios de producción y cuentas de proveedores: **no desplegados/no validados**.

## Pendiente 1 — Instalador macOS
1. En Mac compatible, crear entorno limpio e instalar dependencias.
2. Ejecutar `bash packaging/build_macos.sh`.
3. Confirmar `dist/ALTIOR.app` y DMG; probar inicio, acceso, rutas de datos, permisos, actualización, respaldo y desinstalación en usuario/Mac limpio.
4. Firmar con certificado Developer ID, habilitar hardened runtime cuando corresponda y notarizar con las credenciales de la propietaria.
5. Verificar con `codesign --verify --deep --strict`, `spctl --assess --type execute` y ticket de notarización.
**Cierre:** artefacto adjunto, logs de compilación, hashes y acta de pruebas.

## Pendiente 2 — Instalador Windows
1. En Windows limpio, instalar Python compatible y ejecutar `packaging\\build_windows.ps1`.
2. Instalar Inno Setup para producir el instalador EXE.
3. Probar instalación, inicio, actualización, migración, respaldo/restauración y desinstalación en Windows limpio.
4. Firmar ejecutable e instalador con Authenticode; verificar con `signtool verify /pa /v`.
**Cierre:** EXE instalador, logs, hashes y acta de pruebas.

## Pendiente 3 — Firma, seguridad y privacidad
1. Inventariar datos personales y sensibles; definir base jurídica, retención, eliminación, exportación y respuesta a incidentes.
2. Revisar claves, cifrado en reposo, permisos por firma, logs, backups y rotación de secretos.
3. Ejecutar auditoría independiente y pruebas de penetración.
4. Revisar cumplimiento LOPDP y contratos de encargados/proveedores.
**Cierre:** informe independiente con hallazgos corregidos o aceptados formalmente.

## Pendiente 4 — Android/iOS
1. Crear cliente móvil independiente; el Tkinter desktop no se empaqueta como app móvil.
2. Diseñar cliente Flutter con SQLite local cifrada, autenticación por dispositivo, cola offline y API versionada.
3. Implementar primero autenticación, clientes, expedientes, agenda, documentos autorizados y resolución de conflictos.
4. Probar Android con SDK/dispositivos reales; iOS requiere macOS/Xcode y firma Apple.
5. Implementar firma de release y distribución controlada.
**Cierre:** APK/AAB y build iOS firmados, pruebas en dispositivos y política de sincronización probada.

## Pendiente 5 — Integraciones oficiales
- Gmail/Outlook: OAuth, scopes mínimos, renovación y revocación de tokens.
- WhatsApp Business: cuenta y número aprobados, token de servidor, webhook HTTPS, consentimiento y plantillas.
- SATJE: solo API/método oficialmente autorizado; si no hay API, mostrar consulta asistida sin afirmar sincronización.
- SRI/facturación: proveedor autorizado, certificados, pruebas de sandbox y ambiente de producción.
- Firma electrónica: validación criptográfica real y compatibilidad con el tipo de certificado.
- Pagos: proveedor aprobado en Ecuador, webhooks autenticados, idempotencia, conciliación y reembolsos.
**Cierre:** acta por proveedor, pruebas sandbox y evidencia de producción; nunca guardar secretos en el repositorio.

## Pendiente 6 — Sincronización, actualizaciones y operación
1. Sustituir la API experimental por despliegue revisado con TLS, identidad, autorización por recurso, rate limiting y almacenamiento transaccional.
2. Cifrar tráfico y archivos; verificar hash, tamaño y pertenencia a firma.
3. Ensayar conflictos, reintentos, revocación de dispositivos, pérdida de conectividad y restauración de servidor.
4. Firmar paquetes de actualización; validar firma antes de instalar, hacer backup y permitir rollback.
5. Configurar monitorización, alertas, copias cifradas, restauración probada y respuesta a incidentes.
**Cierre:** entorno staging y producción aprobados, pruebas multi-dispositivo, acta de restauración y runbook.

## Comandos de verificación local
- QA automatizado: `python -m unittest discover -s tests -v`
- Compilación: `python -m compileall -q app.py altior tests tools`
- Preliberación: `python tools/pre_release_check.py`
- Puerta estática: `python tools/release_gate.py`
- Puerta estricta: `python tools/release_gate.py --strict-release` (debe fallar mientras existan bloqueos).
