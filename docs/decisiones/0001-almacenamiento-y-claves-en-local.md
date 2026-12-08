# 0001 — Almacenamiento de archivos y claves de cifrado en el entorno local

- **Estado:** aceptada
- **Fecha:** 8 de diciembre de 2026
- **Decide:** Juan Alberto Guillén
- **Relacionado:** `docs/especificacion/decisiones-v1.md` §1 (infraestructura), `CLAUDE.md` (Stack, Seguridad, Nube y contenedores sin estado)

## Contexto

En producción, los archivos van al almacenamiento de objetos del proveedor de nube y la clave maestra
vive en su servicio de claves (KMS), con cifrado por sobre. El proveedor está POR DEFINIR, así que el
código usa interfaces propias para ambos. En el entorno local hacen falta sustitutos que no dependan
de ningún proveedor. MinIO quedó descartado.

## Decisión

1. **Almacenamiento local: SeaweedFS** en un solo contenedor de Docker, con la API compatible con S3
   activada. Motivos: licencia Apache 2.0, proyecto maduro (API S3 desde 2018) y activo, y arranque
   simple en un contenedor. La versión se fija a una etiqueta concreta al crear el `docker-compose.yml`.
2. **Claves en local: implementación de la interfaz de claves solo para desarrollo.** Usa una clave de
   prueba definida en `.env` (que nunca entra a Git). El sistema se niega a arrancar con esta
   implementación fuera del perfil local.

## Alternativas descartadas

- **RustFS:** lo más parecido a MinIO, pero joven (en alfa a inicios de 2026).
- **Garage:** ligero, pero con licencia AGPL-3.0 y un arranque de un solo nodo más laborioso.
- **LocalStack (S3 y KMS):** ataría el entorno local a AWS antes de elegir proveedor.
- **Emulador de KMS:** no existe uno neutral entre proveedores.

## Consecuencias

- El código habla con el almacenamiento a través de la interfaz; si el proveedor elegido no es
  compatible con S3, basta con otra implementación.
- Las pruebas de integración pueden usar el mismo contenedor de SeaweedFS.
- La clave de desarrollo nunca protege datos reales: fuera de producción no hay datos reales.
