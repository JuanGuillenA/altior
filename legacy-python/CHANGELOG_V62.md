# ALTIOR v62 — endurecimiento de importación DOCX

- Limita el tamaño total descomprimido de paquetes DOCX a 50 MiB para reducir el riesgo de archivos comprimidos abusivos.
- Limita el XML principal del documento a 20 MiB y lo lee con un máximo explícito.
- Rechaza archivos DOCX sin una única entrada `word/document.xml` y archivos principales cifrados.
- Mantiene mensajes de error controlados para archivos dañados o con estructura no válida.
- Añade pruebas de regresión para DOCX excesivamente grandes y paquetes sin documento principal.

Los límites son defensas básicas, no una auditoría completa de seguridad de todos los formatos admitidos.
