# ALTIOR RC14 — Registro de cambios

## Cifrado de textos de escritos

- Los campos `body` y `body_html` de escritos y su historial de versiones se cifran con AES-GCM antes de guardarse en SQLite.
- Los datos asociados al cifrado vinculan firma, escrito/versión y campo, para evitar intercambiar valores cifrados entre registros.
- Los escritos y versiones antiguos se migran al formato cifrado al inicializar el servicio documental.
- `get_writing`, `list_writings`, `versions` y la edición descifran los campos autorizados para mantener la experiencia de usuario.
- La búsqueda de escritos se realiza después del descifrado autorizado, para conservar búsquedas por contenido.
- Añadí pruebas que verifican que el contenido no aparece en texto plano en SQLite, que la lectura y búsqueda siguen funcionando y que las filas heredadas se migran.
- La puerta de calidad comprueba que el cifrado de `body`/`body_html` y la migración sigan presentes.
- Versión de candidata: `0.68.0-rc14`.

## Límites

No se cifran todavía plantillas, cuerpos de correo, mensajes de WhatsApp, notas, configuraciones ni todos los metadatos de SQLite. La clave sigue dependiendo del almacén local/OS configurado. La migración debe validarse sobre copias respaldadas antes de uso real.
