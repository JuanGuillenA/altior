# Estado de implementación — ALTIOR v59

## Implementado en esta iteración
- Opción explícita para intentar OCR al importar PDF que no contienen texto seleccionable.
- Integración opcional con `pdf2image` y `pytesseract`.
- Límite de 20 páginas por importación OCR para evitar procesamientos grandes sin control.
- Etiquetado de páginas reconocidas como texto OCR no verificado.
- Mensajes de error cuando faltan las dependencias Python o las herramientas/idiomas externos.
- `requirements-ocr.txt` documenta las dependencias opcionales; no se instalan automáticamente.

## Verificaciones ejecutadas
- `python -m compileall -q app.py altior tests`: aprobada.
- `python -m unittest discover -s tests -q`: 229 pruebas aprobadas.
- `xvfb-run -a python tools/smoke_ui_v52.py`: aprobada para Inicio, Configuración, Expedientes, Escritos, plantillas e IA Jurídica.
- La prueba OCR automatizada usa módulos simulados; no equivale a una prueba OCR real con PDF escaneados en cada sistema operativo.

## Cómo habilitar OCR en una instalación de prueba
1. Instalar las dependencias opcionales Python con `python -m pip install -r requirements-ocr.txt`.
2. Instalar Tesseract OCR y Poppler de fuentes confiables para el sistema operativo.
3. Verificar que Tesseract tenga los idiomas `spa` y `eng`.
4. En Biblioteca Jurídica > Importar archivo, activar la casilla OCR. El máximo por importación es 20 páginas.

## Límites y pendientes
- OCR puede confundir cifras, nombres, tildes, signos y numeración; todo resultado requiere revisión humana contra la publicación oficial.
- No se verifica automáticamente autenticidad, reformas, versión ni vigencia normativa.
- No se prueba aún el OCR en instalaciones nativas macOS y Windows.
- Persisten integraciones de producción pendientes, incluyendo OAuth de correo, proveedor de pagos, WhatsApp Business, firma criptográfica productiva, despliegue seguro de sincronización y actualizador firmado.
- Los scripts de instalación no son instaladores nativos firmados/notarizados.

**Conclusión:** v59 es una versión de desarrollo. No presentarla como versión final ni usarla con datos jurídicos sensibles hasta completar validaciones funcionales, de seguridad y de distribución.
