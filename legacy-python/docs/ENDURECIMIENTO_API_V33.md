# Endurecimiento adicional de la API experimental — v33

## Cambios
- Se limita el tamaño canónico agregado del lote a 10 MB, además del límite individual de 1 MB por evento.
- Se rechazan timestamps sin zona horaria explícita.
- La ruta `/health` sigue declarando `production_ready: false` para evitar confundir pruebas locales con despliegue de producción.

## Límites que siguen vigentes
- Token Bearer por mapa de configuración en variable de entorno; no es todavía un servicio completo de identidad/rotación/revocación.
- No hay TLS propio en la aplicación ASGI: la terminación TLS y cabeceras seguras requieren un proxy/reverse proxy correctamente configurado.
- La API almacena eventos y no aplica de forma integral todos los cambios a todas las entidades del negocio.
- No hay limitación de tasa distribuida, monitorización, rotación de secretos ni auditoría independiente.
- No desplegar públicamente ni utilizar con expedientes reales.

## Pruebas
La suite de pruebas cubre el rechazo de timestamps ingenuos y el límite agregado de lote. La suite completa debe ejecutarse con `python -m unittest discover -s tests -v`.
