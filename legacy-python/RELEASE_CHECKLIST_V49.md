# ALTIOR v49 — registro de cambios y límites

## Cambios de esta revisión
- Se incrementa la identificación visible del prototipo a v49.
- En Expedientes, el número de proceso es un desplegable editable que carga números ya usados en expedientes del cliente seleccionado y permite ingresar un número nuevo.
- Se incorporó un catálogo inicial de autoridades y dependencias para facilitar selección; NO es un catálogo oficial completo ni se filtra todavía por provincia/competencia. Debe validarse y actualizarse desde fuentes oficiales antes del uso profesional.
- Se conserva la selección dependiente de materia, trámite y régimen/procedimiento ya presente en v48.
- Se mantienen los scripts de instalación local; no son instaladores firmados ni apps móviles compiladas.

## Verificaciones de esta entrega
- Compilación de `app.py` y módulos `altior/`.
- Pruebas unitarias de servicios, expedientes, configuración, finanzas y módulos locales disponibles.
- Pruebas gráficas completas requieren abrir la app en macOS/Windows con entorno de escritorio.

## No declarar como operativos
- Pasarela real de tarjetas y cobros/renovaciones automáticas.
- Conexión de correo por OAuth/IMAP real para todas las cuentas.
- WhatsApp Business Platform.
- Firma electrónica integrada con certificado real.
- Servidor de sincronización desplegado para producción.
- Publicación y autoactualización web firmada de clientes.
- Apps Android/iOS compiladas y firmadas.
- Catálogo oficial completo de unidades judiciales por provincia y competencia.

Para habilitar estos servicios se necesitan credenciales de desarrollador/proveedor, despliegue de servidor, configuración de dominio/TLS, políticas comerciales y de privacidad, pruebas de seguridad y firma de instaladores por plataforma. No se deben usar datos jurídicos sensibles en este prototipo.
