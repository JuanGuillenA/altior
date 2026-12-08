# Checklist de liberación ALTIOR 0.68.0-rc14

## Automatización local
- [x] 278 pruebas unitarias pasan en el entorno de revisión.
- [x] Compilación sintáctica Python.
- [x] Smoke test de interfaz cubierto por `tools/smoke_ui_v52.py` en Xvfb.
- [x] Control estático 13/13 en esta copia.
- [x] Dependencias XLSX/PDF declaradas.
- [x] Compilación Windows bloqueada si falla la puerta de calidad.

## Requiere ejecución en equipos/cuentas del titular
- [ ] Compilar `.app`/DMG en macOS.
- [ ] Probar instalación, inicio, actualización y desinstalación en macOS limpio.
- [ ] Firmar con Developer ID y notarizar en Apple.
- [ ] Compilar `ALTIOR.exe` e instalador Inno Setup en Windows.
- [ ] Firmar Authenticode y probar instalación/actualización/desinstalación en Windows limpio.
- [ ] Prueba manual de todos los módulos y roles.
- [ ] Pruebas reales de backup/restauración y migración con datos sintéticos.
- [ ] Auditoría independiente de seguridad y privacidad.
- [ ] Despliegue y pruebas de sincronización/actualizaciones en infraestructura de producción.
- [ ] Pruebas oficiales de integraciones con credenciales del titular.
- [ ] Desarrollo y publicación de apps Android/iOS.

**Criterio:** no marcar como comercialmente liberada mientras exista una casilla sin verificar.
