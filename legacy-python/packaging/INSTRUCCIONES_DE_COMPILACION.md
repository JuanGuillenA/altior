# ALTIOR — creación de paquetes nativos

Candidata de escritorio identificada en `app.py`: `0.68.0-rc14`.
Los archivos de changelog V52–V64 son registros de iteraciones de desarrollo; no deben confundirse con el identificador de versión mostrado al usuario. La candidata continúa siendo de pruebas y no está autorizada para distribución comercial.

## macOS
Ejecutar en un Mac real, no en Linux/Windows:
```bash
bash packaging/build_macos.sh
```
Se espera `dist/ALTIOR.app` y un DMG de pruebas si `hdiutil` está disponible. La firma ad-hoc solo sirve para pruebas locales. Para distribuir a terceros se necesita Apple Developer Program, certificado Developer ID, firma de código, notarización y prueba en equipos limpios.

## Windows
Abrir PowerShell en la raíz del proyecto y ejecutar:
```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\packaging\build_windows.ps1
```
Se crea `dist/ALTIOR.exe`. Si Inno Setup está instalado, se genera también el instalador en `dist/installer`. Para distribuir profesionalmente se necesita certificado Authenticode, firma, escaneo de seguridad y prueba de instalación/desinstalación en Windows limpio.

## Antes de liberar
1. Ejecutar `python tools/pre_release_check.py`, `python tools/release_gate.py` y la suite de pruebas en el entorno virtual de compilación.
2. Revisar el informe de preliberación; un resultado de pruebas no equivale a certificación de seguridad.
3. Confirmar que no se incluyan bases de datos reales, claves, tokens, certificados privados o secretos.
4. Probar migración, respaldo, restauración y actualización fallida.
5. Configurar las integraciones en `docs/CONEXIONES_Y_CREDENCIALES_PENDIENTES_V53.md`.
6. No publicar como terminado un módulo que no haya pasado una prueba real de extremo a extremo.


## Puerta estricta de distribución comercial
La puerta normal de QA no significa que el producto esté autorizado para venderse. Ejecutar:
`python tools/release_gate.py --strict-release`
debe devolver un error mientras sigan pendientes los certificados, pruebas de destino, integraciones y auditoría de seguridad. No forzar la liberación omitiendo este resultado.

## Auditoría de instaladores generados
Después de compilar en el sistema de destino, ejecutar:
`python tools/audit_release_artifacts.py`
El informe `RESULTADO_AUDITORIA_ARTEFACTOS.json` registra los artefactos, sus SHA-256 y verificaciones disponibles. En un sistema no compatible, el script no da por validado un instalador nativo.

## Aplicaciones móviles
No se genera Android/iOS desde los scripts de escritorio. El cliente actual utiliza Tkinter; se necesita una aplicación móvil independiente y validación en Android SDK/dispositivos e iOS/Xcode.
