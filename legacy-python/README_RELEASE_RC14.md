# ALTIOR 0.68.0-rc14 — paquete de revisión

Esta es una candidata de escritorio para pruebas, no una liberación comercial.

## Verificaciones de esta copia
- 278 pruebas unitarias aprobadas.
- Compilación sintáctica Python aprobada.
- Smoke test de interfaz aprobado en Xvfb para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Puerta estática: 28 comprobaciones presentes/aprobadas.
- La puerta informa expresamente `release_allowed: false` porque siguen existiendo bloqueos de producción.

## Compilar en macOS
En un Mac real, abrir Terminal en la carpeta raíz y ejecutar:

```bash
bash packaging/build_macos.sh
```

El script instala dependencias de construcción, ejecuta la puerta de calidad y trata de crear `dist/ALTIOR.app` y `dist/ALTIOR-RC14-CORREGIDA-macOS.dmg`. La firma ad-hoc solo sirve para pruebas locales. La distribución pública requiere Developer ID, notarización y pruebas en un Mac limpio.

## Compilar en Windows
En Windows, con Python 3 y PowerShell, ejecutar desde la carpeta raíz:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\packaging\build_windows.ps1
```

El script ejecuta la puerta de calidad antes de PyInstaller. Para generar el instalador EXE hace falta Inno Setup. La distribución requiere Authenticode y pruebas en un Windows limpio.

## Bloqueos que siguen abiertos
- No se han compilado binarios nativos desde este entorno Linux.
- No hay apps nativas Android/iOS en este proyecto Tkinter.
- Integraciones oficiales SATJE/SRI/correo/WhatsApp Business/firma/pagos requieren configuración y pruebas con el titular.
- Sincronización y actualizaciones no están desplegadas en infraestructura de producción.
- Auditoría independiente de seguridad/privacidad y pruebas en sistemas destino pendientes.

Consultar `docs/ESTADO_ENTREGA_RC14.md` y `RELEASE_CHECKLIST_RC14_FINAL.md` antes de cualquier distribución. No usar con expedientes reales hasta cerrar los bloqueos.
