# ALTIOR 0.68.0-rc14 — Informe de estado de entrega

**Fecha de revisión:** 28 de octubre de 2026  
**Resultado:** candidata de desarrollo validada parcialmente; **no es una versión comercial final**.

## Validaciones ejecutadas sobre esta copia

- `python -m unittest discover -s tests -q`: **278 pruebas aprobadas**.
- `python -m compileall -q app.py altior tests tools`: compilación sintáctica correcta.
- `python tools/pre_release_check.py`: 13/13 comprobaciones estáticas/de presencia aprobadas; la puerta devuelve código 0 si esas comprobaciones y las pruebas pasan. El propio informe conserva `release_allowed: false`.
- `xvfb-run -a python tools/smoke_ui_v52.py`: smoke test aprobado para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- Inspección del empaquetado: existen especificaciones PyInstaller y scripts de compilación para macOS y Windows.

Estas comprobaciones se ejecutaron en un entorno Linux de revisión. No equivalen a pruebas en macOS o Windows de destino.

## Correcciones/ajustes incluidos en esta copia

- Dependencias `openpyxl` y `reportlab` declaradas en `requirements.txt` para exportación XLSX/PDF.
- El script de compilación de Windows ejecuta la puerta de calidad antes de invocar PyInstaller.
- Manual Markdown actualizado para identificar la candidata actual y su estado real.
- Documentación explícita sobre límites de producción y validaciones que faltan.

## Bloqueos que impiden declarar el producto terminado

1. **Instalador macOS:** no se compiló aquí porque requiere un Mac real; falta ejecutar el script en macOS, comprobar la app/DMG y probar en un Mac limpio.
2. **Instalador Windows:** no se compiló aquí porque requiere Windows y su cadena de herramientas; falta ejecutar PowerShell/PyInstaller/Inno Setup y probar instalación, actualización y desinstalación en Windows limpio.
3. **Firma y publicación:** faltan certificados de firma apropiados, firma de código, notarización de Apple y pruebas de reputación/instalación en destino.
4. **Android/iOS:** no hay proyectos móviles nativos en esta entrega; la aplicación actual es Tkinter de escritorio. Es un trabajo de desarrollo separado, no un paso de empaquetado.
5. **Servicios externos:** no están validadas conexiones productivas autorizadas para SATJE, SRI/facturación, OAuth de correo, WhatsApp Business, firma electrónica ni pasarela de pagos. Requieren cuentas, credenciales y pruebas del proveedor.
6. **Sincronización/actualizaciones:** el backend documentado es experimental; no hay despliegue de producción con TLS, monitoreo, secretos, recuperación, firma de paquetes y pruebas multi-dispositivo reales.
7. **Seguridad y privacidad:** faltan auditoría independiente, validación de cumplimiento LOPDP, pruebas de autorización extremo a extremo y recuperación ante desastre.
8. **Aceptación funcional:** aunque el smoke test cubre módulos clave, debe realizarse una prueba manual completa de los 26 módulos, flujos de negocio y migración/recuperación en sistemas destino.

## Siguiente secuencia técnica

1. En un Mac real, ejecutar `bash packaging/build_macos.sh` desde la raíz de esta carpeta y revisar `dist/`.
2. Probar el `.app` y DMG en un usuario/macOS limpio; después firmar y notarizar con credenciales oficiales.
3. En Windows, ejecutar `packaging\build_windows.ps1` desde PowerShell; instalar Inno Setup para generar el instalador EXE; probar en Windows limpio.
4. Ejecutar pruebas de aceptación funcionales, seguridad, backup/restauración, migración, actualización y desinstalación en ambos sistemas.
5. Solo después de cerrar los bloqueos, publicar la versión comercial y empezar/terminar las entregas móviles y conectores externos según sus requisitos propios.

## Regla de seguridad

No usar esta candidata con expedientes reales ni distribuirla como producto terminado hasta cerrar los bloqueos anteriores. No incluir en paquetes bases de datos reales, certificados, claves privadas, tokens ni secretos.
