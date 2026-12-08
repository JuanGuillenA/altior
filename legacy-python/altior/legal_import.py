"""Importación local de documentos para la biblioteca jurídica de ALTIOR.
Solo extrae texto; no verifica autenticidad, vigencia ni integridad jurídica de la fuente.
"""
from __future__ import annotations
from pathlib import Path
import html
import re
import hashlib
from datetime import datetime, timezone
import zipfile
import xml.etree.ElementTree as ET

SUPPORTED_EXTENSIONS = {".txt", ".md", ".html", ".htm", ".docx", ".pdf"}
MAX_FILE_BYTES = 15 * 1024 * 1024
MAX_EXTRACTED_CHARS = 2_000_000
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_DOCX_XML_BYTES = 20 * 1024 * 1024


def file_provenance(path: str | Path) -> dict[str, str | int]:
    """Return reproducible local-file provenance without claiming legal validity.

    The digest identifies the exact bytes imported; it does not authenticate the
    publisher or prove that the legal text is current.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError("No se encontró el archivo seleccionado.")
    size = file_path.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError("El archivo supera el límite de 15 MB.")
    digest = hashlib.sha256()
    with file_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {
        "file_name": file_path.name,
        "size_bytes": size,
        "sha256": digest.hexdigest(),
        "imported_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def extract_text(path: str | Path, *, ocr: bool = False, ocr_max_pages: int = 20) -> str:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Formato no compatible. Usa PDF con texto, TXT, Markdown, HTML o DOCX.")
    if not file_path.is_file():
        raise ValueError("No se encontró el archivo seleccionado.")
    if file_path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("El archivo supera el límite de 15 MB.")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(file_path), strict=True)
            if reader.is_encrypted:
                raise ValueError("El PDF está cifrado o protegido. Desbloquéalo de forma autorizada y vuelve a importarlo.")
            if len(reader.pages) > 1000:
                raise ValueError("El PDF supera el límite de 1000 páginas.")
            page_text = []
            pages_needing_ocr = []
            for index, page in enumerate(reader.pages):
                extracted = page.extract_text() or ""
                if extracted.strip():
                    page_text.append((index + 1, extracted.strip(), False))
                else:
                    pages_needing_ocr.append(index + 1)
            if pages_needing_ocr and ocr:
                if not isinstance(ocr_max_pages, int) or ocr_max_pages < 1 or ocr_max_pages > 20:
                    raise ValueError("El OCR está limitado a un máximo configurable de 20 páginas por importación.")
                if len(pages_needing_ocr) > ocr_max_pages:
                    raise ValueError(f"El PDF necesita OCR en {len(pages_needing_ocr)} páginas; el límite actual es {ocr_max_pages}. Divide el archivo en partes y revisa cada resultado.")
                try:
                    from pdf2image import convert_from_path
                    import pytesseract
                except ImportError as exc:
                    raise ValueError("OCR no disponible: instala las dependencias opcionales pdf2image y pytesseract, además de Tesseract OCR y Poppler en el sistema.") from exc
                try:
                    for page_number in pages_needing_ocr:
                        images = convert_from_path(str(file_path), dpi=200, fmt="png", first_page=page_number, last_page=page_number)
                        if not images:
                            continue
                        try:
                            extracted = pytesseract.image_to_string(images[0], lang="spa+eng")
                        except Exception as exc:
                            raise ValueError("No se pudo ejecutar Tesseract con los idiomas spa+eng. Verifica que los paquetes de idioma estén instalados.") from exc
                        if extracted.strip():
                            page_text.append((page_number, extracted.strip(), True))
                except ValueError:
                    raise
                except Exception as exc:
                    raise ValueError("No se pudo procesar el PDF con OCR. Verifica la instalación de Poppler/Tesseract y que el archivo sea válido.") from exc
            if not page_text:
                if not ocr:
                    raise ValueError("El PDF no contiene texto seleccionable. Si es un documento escaneado, activa la opción OCR e instala los componentes opcionales.")
                raise ValueError("No se pudo extraer texto legible del PDF, ni con extracción directa ni con OCR.")
            # Restore document order; OCR pages are explicitly marked unverified.
            page_text.sort(key=lambda item: item[0])
            raw = "\n\n".join(
                f"[Página {number}{' · texto OCR no verificado' if is_ocr else ''}]\n{text}"
                for number, text, is_ocr in page_text
            )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("No se pudo leer el PDF. Comprueba que no esté dañado o usa una copia válida.") from exc
    elif suffix in {".txt", ".md"}:
        raw = file_path.read_text(encoding="utf-8-sig", errors="replace")
    elif suffix in {".html", ".htm"}:
        raw = file_path.read_text(encoding="utf-8-sig", errors="replace")
        raw = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h[1-6]>", "\n", raw)
        raw = re.sub(r"<[^>]+>", " ", raw)
        raw = html.unescape(raw)
    else:
        try:
            with zipfile.ZipFile(file_path) as archive:
                infos = archive.infolist()
                total_uncompressed = sum(info.file_size for info in infos)
                if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise ValueError("El DOCX supera el límite de 50 MB descomprimidos; se rechazó por seguridad.")
                document_entries = [info for info in infos if info.filename == "word/document.xml"]
                if len(document_entries) != 1:
                    raise ValueError("El DOCX no contiene una estructura válida de documento principal.")
                document_info = document_entries[0]
                if document_info.file_size > MAX_DOCX_XML_BYTES:
                    raise ValueError("El contenido XML principal del DOCX supera el límite de 20 MB.")
                if document_info.flag_bits & 0x1:
                    raise ValueError("El DOCX contiene un documento cifrado y no se puede importar.")
                with archive.open(document_info) as stream:
                    data = stream.read(MAX_DOCX_XML_BYTES + 1)
                if len(data) > MAX_DOCX_XML_BYTES:
                    raise ValueError("El contenido XML principal del DOCX supera el límite de 20 MB.")
            root = ET.fromstring(data)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paragraphs = []
            for paragraph in root.findall(".//w:p", ns):
                parts = [node.text or "" for node in paragraph.findall(".//w:t", ns)]
                if parts:
                    paragraphs.append("".join(parts))
            raw = "\n".join(paragraphs)
        except ValueError:
            raise
        except (KeyError, zipfile.BadZipFile, ET.ParseError, OSError, RuntimeError) as exc:
            raise ValueError("El archivo DOCX no se pudo leer o está dañado.") from exc
    text = "\n".join(line.rstrip() for line in raw.replace("\x00", "").splitlines()).strip()
    if not text:
        raise ValueError("No se encontró texto legible en el archivo.")
    if len(text) > MAX_EXTRACTED_CHARS:
        raise ValueError("El documento extraído supera el límite de 2 millones de caracteres.")
    return text

ARTICLE_HEADING_RE = re.compile(
    r"(?im)^\s*(?:art(?:ículo|iculo)?\.?\s*)"
    r"(?P<number>(?:innumerado|\d+(?:\s*-\s*[A-Za-z])?))"
    r"\s*(?:[.)º°-]+)?\s*(?P<heading>[^\n]{0,180})\s*$"
)


def split_articles(text: str) -> list[tuple[str, str, str]]:
    """Split clearly marked article headings conservatively.

    Returns (number, heading, body) only when at least two distinct article
    headings are detected. Text before the first heading is attached to the
    first article to avoid silently discarding preambles. This is a heuristic,
    not legal structure validation; ambiguous documents should remain whole.
    """
    if not text or not text.strip():
        return []
    matches = list(ARTICLE_HEADING_RE.finditer(text))
    if len(matches) < 2:
        return []
    # Reject likely false positives such as multiple repeated references to
    # the same article number; imported text should not be fragmented blindly.
    numbers = [re.sub(r"\s+", " ", m.group("number").strip().lower()) for m in matches]
    if len(set(numbers)) < 2:
        return []
    sections: list[tuple[str, str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        number = match.group("number").strip()
        heading = (match.group("heading") or "").strip(" .:-\t")
        body = text[match.start():end].strip()
        if body:
            sections.append((number, heading, body))
    return sections if len(sections) >= 2 else []
