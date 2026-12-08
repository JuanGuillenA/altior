# Cambios — ALTIOR v60

## Biblioteca Jurídica: OCR selectivo por página
- La extracción PDF conserva las páginas con texto seleccionable y, si el usuario activa OCR, intenta reconocer únicamente las páginas sin texto extraíble.
- El límite de OCR de hasta 20 páginas se aplica a las páginas que necesitan reconocimiento, no al total de páginas del documento.
- Las páginas reconocidas por OCR conservan el marcador explícito «texto OCR no verificado» y se ordenan por número de página junto con las páginas extraídas directamente.
- Si no se activa OCR, los PDF sin texto extraíble siguen mostrando el mensaje para activarlo.
- Se añadieron pruebas para PDF mixtos (texto seleccionable + páginas escaneadas) y para el límite selectivo.

## Límites
- El OCR depende de Tesseract, Poppler, `pdf2image` y `pytesseract`; las pruebas automatizadas usan dobles simulados y no sustituyen validaciones en macOS/Windows con documentos reales.
- No se verifica autenticidad, vigencia ni integridad jurídica de las normas.
