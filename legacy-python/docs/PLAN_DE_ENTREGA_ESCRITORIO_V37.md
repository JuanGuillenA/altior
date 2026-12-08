# ALTIOR v37 — Preparación del instalador de escritorio

## Añadido
- Script Windows que comprueba el artefacto y genera el instalador si Inno Setup está disponible.
- Especificación de paquete macOS `.app` separada.
- Instrucciones de compilación y pruebas en equipos destino.
- El instalador incluye manual PDF y README.
- Se documentan firma de código y notarización como requisitos externos.

## Limitaciones
Este paquete se generó en un host Linux. No contiene un `.exe` Windows, un `.app` macOS firmado ni instaladores finales. Los scripts deben ejecutarse en cada sistema operativo de destino. El control automático de liberación permanece bloqueado por los requisitos de producción identificados en el informe.

## Conectores de pago
Los conectores deben activarse con credenciales oficiales que aporte el titular de la cuenta y permisos adecuados. No se guardan secretos en el repositorio. La contratación de un proveedor no sustituye la implementación, revisión de scopes, configuración de callbacks/webhooks, pruebas sandbox, rotación de credenciales y validación de errores.
