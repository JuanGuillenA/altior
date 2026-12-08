# ALTIOR v55 — Restricción de resúmenes financieros globales

## Cambios
- Se añadió el permiso independiente `finance.summary`.
- Solo el rol `Administrador` recibe este permiso por defecto.
- En Contabilidad, los roles sin `finance.summary` ya no ven el resumen global de ingresos, gastos y neto.
- Los reportes de Honorarios, Fondos de terceros y Contabilidad quedan bloqueados en la interfaz de vista previa y exportación para roles sin permiso de resumen global.
- Se conserva la posibilidad de que el rol Contabilidad registre operaciones (`finance.write`) sin acceder a los totales globales.
- Se actualizan los nombres de la versión en los scripts de instalación.

## Verificación
Se agregaron pruebas de matriz de permisos para administrador, abogado, asistente, contabilidad y solo lectura. Esta restricción se aplica en la interfaz local; no debe considerarse una autorización de seguridad de producción para una API o servidor externo.

## Límites
La matriz no incluye todavía permisos configurables por propietario mediante interfaz. Los reportes financieros detallados quedan restringidos de forma conservadora junto con los resúmenes. ALTIOR sigue siendo un prototipo local y no debe usarse con expedientes confidenciales en producción.
