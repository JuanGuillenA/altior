import tempfile
import unittest
from pathlib import Path
from altior.legal_import import extract_text, split_articles, file_provenance
from unittest.mock import patch

class LegalImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_file_provenance_contains_stable_sha256_and_size(self):
        p=self.root/'norma.txt'; p.write_bytes(b'contenido legal de prueba')
        first=file_provenance(p); second=file_provenance(p)
        self.assertEqual(first['sha256'], second['sha256'])
        self.assertEqual(first['size_bytes'], len(b'contenido legal de prueba'))
        self.assertEqual(len(first['sha256']), 64)
        self.assertEqual(first['file_name'], 'norma.txt')
        self.assertIn('imported_at_utc', first)

    def test_file_provenance_changes_when_file_changes(self):
        p=self.root/'norma.txt'; p.write_text('versión uno', encoding='utf-8')
        first=file_provenance(p)['sha256']
        p.write_text('versión dos', encoding='utf-8')
        self.assertNotEqual(first, file_provenance(p)['sha256'])

    def test_file_provenance_rejects_oversized_file(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        import stat as stat_module
        p=self.root/'grande.txt'; p.write_text('x', encoding='utf-8')
        fake_stat=SimpleNamespace(st_mode=stat_module.S_IFREG, st_size=15*1024*1024+1)
        with patch('pathlib.Path.stat', return_value=fake_stat):
            with self.assertRaisesRegex(ValueError, '15 MB'):
                file_provenance(p)

    def test_imports_utf8_text(self):
        p=self.root/'norma.txt'; p.write_text('Artículo 1. Debido proceso.\nTexto de prueba.',encoding='utf-8')
        self.assertIn('Debido proceso',extract_text(p))
    def test_strips_html_tags_and_scripts(self):
        p=self.root/'norma.html'; p.write_text('<h1>Norma</h1><script>no incluir secreto</script><p>Artículo 2</p>',encoding='utf-8')
        text=extract_text(p); self.assertIn('Norma',text); self.assertIn('Artículo 2',text); self.assertNotIn('secreto',text)
    def test_extracts_text_from_pdf_and_keeps_page_markers(self):
        p=self.root/'norma.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def __init__(self, text): self.text=text
            def extract_text(self): return self.text
        class Reader:
            is_encrypted=False
            pages=[Page('Artículo 1. Texto de prueba.'), Page('Artículo 2. Segundo texto.')]
            def __init__(self, path, strict=True): pass
        with patch('pypdf.PdfReader', Reader):
            text=extract_text(p)
        self.assertIn('[Página 1]', text)
        self.assertIn('[Página 2]', text)
        self.assertIn('Segundo texto', text)

    def test_rejects_pdf_without_selectable_text_as_ocr_required(self):
        p=self.root/'escaneado.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def extract_text(self): return ''
        class Reader:
            is_encrypted=False
            pages=[Page()]
            def __init__(self, path, strict=True): pass
        with patch('pypdf.PdfReader', Reader):
            with self.assertRaisesRegex(ValueError,'activa la opción OCR'):
                extract_text(p)


    def test_ocr_is_opt_in_and_marks_unverified_text(self):
        import sys, types
        p=self.root/'escaneado.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def extract_text(self): return ''
        class Reader:
            is_encrypted=False
            pages=[Page()]
            def __init__(self, path, strict=True): pass
        pdf2image=types.ModuleType('pdf2image')
        pdf2image.convert_from_path=lambda *a, **k: ['fake-image']
        pytesseract=types.ModuleType('pytesseract')
        pytesseract.image_to_string=lambda image, lang: 'Artículo 1. Texto reconocido'
        with patch('pypdf.PdfReader', Reader), patch.dict(sys.modules, {'pdf2image':pdf2image,'pytesseract':pytesseract}):
            text=extract_text(p, ocr=True)
        self.assertIn('texto OCR no verificado', text)
        self.assertIn('Texto reconocido', text)

    def test_ocr_fills_pages_without_selectable_text_in_mixed_pdf(self):
        import sys, types
        p=self.root/'mixto.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def __init__(self, text): self.text=text
            def extract_text(self): return self.text
        class Reader:
            is_encrypted=False
            pages=[Page('Página uno con texto seleccionable'),Page(''),Page('Página tres con texto seleccionable')]
            def __init__(self, path, strict=True): pass
        calls=[]
        pdf2image=types.ModuleType('pdf2image')
        def convert_from_path(path, **kwargs):
            calls.append((kwargs['first_page'], kwargs['last_page']))
            return [f"imagen-{kwargs['first_page']}"]
        pdf2image.convert_from_path=convert_from_path
        pytesseract=types.ModuleType('pytesseract')
        pytesseract.image_to_string=lambda image, lang: 'Texto reconocido de la página dos'
        with patch('pypdf.PdfReader', Reader), patch.dict(sys.modules, {'pdf2image':pdf2image,'pytesseract':pytesseract}):
            text=extract_text(p, ocr=True)
        self.assertIn('[Página 1]', text)
        self.assertIn('[Página 2 · texto OCR no verificado]', text)
        self.assertIn('[Página 3]', text)
        self.assertIn('Texto reconocido de la página dos', text)
        self.assertEqual(calls, [(2, 2)])

    def test_mixed_pdf_ocr_limit_counts_only_pages_needing_ocr(self):
        p=self.root/'mixto.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def __init__(self, text): self.text=text
            def extract_text(self): return self.text
        class Reader:
            is_encrypted=False
            pages=[Page('texto'),Page(''),Page('')]
            def __init__(self, path, strict=True): pass
        with patch('pypdf.PdfReader', Reader):
            with self.assertRaisesRegex(ValueError, 'necesita OCR en 2 páginas'):
                extract_text(p, ocr=True, ocr_max_pages=1)

    def test_ocr_rejects_more_pages_than_limit(self):
        p=self.root/'escaneado.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Page:
            def extract_text(self): return ''
        class Reader:
            is_encrypted=False
            pages=[Page(),Page(),Page()]
            def __init__(self, path, strict=True): pass
        with patch('pypdf.PdfReader', Reader):
            with self.assertRaisesRegex(ValueError,'límite actual'):
                extract_text(p, ocr=True, ocr_max_pages=2)

    def test_rejects_encrypted_pdf(self):
        p=self.root/'protegido.pdf'; p.write_bytes(b'%PDF-1.7 fake test fixture')
        class Reader:
            is_encrypted=True
            pages=[]
            def __init__(self, path, strict=True): pass
        with patch('pypdf.PdfReader', Reader):
            with self.assertRaisesRegex(ValueError,'cifrado'):
                extract_text(p)
    def test_rejects_missing_or_empty_file(self):
        with self.assertRaisesRegex(ValueError,'No se encontró'):
            extract_text(self.root/'ausente.txt')
        p=self.root/'vacio.md'; p.write_text('  ',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'No se encontró texto'):
            extract_text(p)

    def test_splits_multiple_clear_article_headings(self):
        text = "CONSTITUCIÓN\nArtículo 1. Objeto\nTexto del primero.\nArt. 2.- Derechos\nTexto del segundo."
        sections = split_articles(text)
        self.assertEqual(len(sections), 2)
        self.assertEqual(sections[0][0], "1")
        self.assertIn("Texto del primero", sections[0][2])
        self.assertEqual(sections[1][0], "2")
        self.assertIn("Texto del segundo", sections[1][2])

    def test_keeps_document_whole_if_article_structure_is_ambiguous(self):
        self.assertEqual(split_articles("Referencia al artículo 1. Luego otra mención al artículo 2."), [])
        self.assertEqual(split_articles("Artículo 1. Único artículo."), [])

    def test_extracts_docx_text(self):
        import zipfile
        p=self.root/'norma.docx'
        xml='<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Artículo constitucional</w:t></w:r></w:p></w:body></w:document>'
        with zipfile.ZipFile(p,'w') as z:z.writestr('word/document.xml',xml)
        self.assertEqual(extract_text(p),'Artículo constitucional')

    def test_rejects_docx_with_excessive_uncompressed_size(self):
        import zipfile
        p=self.root/'docx_grande.docx'
        with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('word/document.xml','x' * (50 * 1024 * 1024 + 1))
        with self.assertRaisesRegex(ValueError,'50 MB descomprimidos'):
            extract_text(p)

    def test_rejects_docx_without_main_document_xml(self):
        import zipfile
        p=self.root/'docx_invalido.docx'
        with zipfile.ZipFile(p,'w') as z:
            z.writestr('word/styles.xml','<styles/>')
        with self.assertRaisesRegex(ValueError,'estructura válida'):
            extract_text(p)

if __name__=='__main__': unittest.main()
