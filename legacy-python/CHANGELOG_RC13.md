# ALTIOR RC13 — Registro de cambios

- Refactoricé el arranque de la aplicación para que los servicios se inicialicen en pasos legibles.
- Si la protección documental no puede inicializarse (por ejemplo, almacén seguro no disponible o clave faltante), ALTIOR muestra un mensaje claro y cierra el arranque.
- El mensaje indica que no se creó una clave sustituta y orienta a comprobar el almacén seguro o restaurar la clave desde un respaldo integral válido.
- Añadí una comprobación a la puerta de calidad para evitar que se elimine este comportamiento fail-closed.
- Actualicé la versión a `0.68.0-rc13`.
