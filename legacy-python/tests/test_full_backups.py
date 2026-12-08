import tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.full_backups import FullBackupService
from altior.documents import DocumentService

class FullBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=Database(self.root/'active'/'altior.sqlite3')
        self.firm=AltiorService(self.db,'unused').create_firm('Firma integral')
        self.service=FullBackupService(self.db)
        self.docs=DocumentService(self.db,self.firm)
        self.source=self.root/'source.txt'; self.source.write_text('documento judicial de prueba',encoding='utf-8')
        self.doc_id=self.docs.add_file(str(self.source),'Providencia','Providencia')
    def tearDown(self):
        try: self.docs.close()
        except Exception: pass
        self.tmp.cleanup()
    def test_backup_contains_documents_and_restores(self):
        backup=self.root/'full.altiorfull'
        meta=self.service.create(backup,'ClaveIntegral2026!')
        self.assertTrue(meta['includes_documents']); self.assertGreaterEqual(meta['file_count'],2)
        destination=self.root/'restored'
        result=self.service.restore_to_new_directory(backup,'ClaveIntegral2026!',destination)
        self.assertEqual(result['integrity'],'ok')
        restored_files=list((destination/'documentos'/self.firm).rglob('*.altiorenc'))
        self.assertEqual(len(restored_files),1)
        self.assertTrue((destination/'.altior-document.key').is_file())
        db=Database(destination/'altior.sqlite3')
        restored_docs=DocumentService(db,self.firm)
        with db.connect() as c:
            self.assertEqual(c.execute('SELECT name FROM firms WHERE id=?',(self.firm,)).fetchone()['name'],'Firma integral')
            restored_id=c.execute('SELECT id FROM case_documents WHERE firm_id=?',(self.firm,)).fetchone()['id']
        self.assertEqual(restored_docs.file_path(restored_id).read_text(encoding='utf-8'),'documento judicial de prueba')
        restored_docs.close()
    def test_backup_and_restored_files_have_restricted_posix_permissions(self):
        import os, stat
        if os.name != 'posix':
            self.skipTest('Los permisos POSIX no equivalen a ACL en este sistema.')
        backup = self.root / 'private.altiorfull'
        self.service.create(backup, 'ClaveIntegral2026!')
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)
        destination = self.root / 'private-restored'
        self.service.restore_to_new_directory(backup, 'ClaveIntegral2026!', destination)
        self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o700)
        db_file = destination / 'altior.sqlite3'
        self.assertEqual(stat.S_IMODE(db_file.stat().st_mode), 0o600)
        doc_files = [p for p in (destination / 'documentos').rglob('*') if p.is_file()]
        self.assertTrue(doc_files)
        for path in doc_files:
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)

    def test_full_backup_fails_closed_if_document_key_is_missing(self):
        key = self.db.path.parent / '.altior-document.key'
        # En macOS la clave puede estar solo en Keychain. Crear la copia local de prueba
        # antes de eliminarla hace que el caso sea determinista en todos los sistemas.
        key.write_bytes(self.docs._key)
        key.unlink()
        backup = self.root / 'missing-key.altiorfull'
        # Aislar la prueba del Keychain real del equipo: la clave debe faltar en
        # ambos almacenes para comprobar que el respaldo falla de forma segura.
        with patch('altior.key_store._keyring_module', return_value=None):
            with self.assertRaisesRegex(ValueError, 'faltan archivos cifrados de clave'):
                self.service.create(backup, 'ClaveIntegral2026!')
        self.assertFalse(backup.exists())

    def test_wrong_password_rejected(self):
        backup=self.root/'full.altiorfull'; self.service.create(backup,'ClaveIntegral2026!')
        with self.assertRaisesRegex(ValueError,'contraseña incorrecta'):
            self.service.restore_to_new_directory(backup,'OtraClaveIntegral2026!',self.root/'restored')

    def test_tampered_backup_is_rejected_without_creating_destination(self):
        backup=self.root/'full.altiorfull'; self.service.create(backup,'ClaveIntegral2026!')
        blob=bytearray(backup.read_bytes()); blob[-1] ^= 0x01; backup.write_bytes(blob)
        destination=self.root/'restored'
        with self.assertRaisesRegex(ValueError,'contraseña incorrecta o archivo alterado'):
            self.service.restore_to_new_directory(backup,'ClaveIntegral2026!',destination)
        self.assertFalse(destination.exists())

    def test_restore_rejects_destination_inside_active_data_root(self):
        backup=self.root/'full.altiorfull'; self.service.create(backup,'ClaveIntegral2026!')
        destination=self.db.path.parent/'restore-inside-active'
        with self.assertRaisesRegex(ValueError,'carpeta activa'):
            self.service.restore_to_new_directory(backup,'ClaveIntegral2026!',destination)
        self.assertFalse(destination.exists())

    def test_existing_destination_not_overwritten(self):
        backup=self.root/'full.altiorfull'; self.service.create(backup,'ClaveIntegral2026!')
        target=self.root/'existing'; target.mkdir(); (target/'keep').write_text('keep')
        with self.assertRaises(FileExistsError): self.service.restore_to_new_directory(backup,'ClaveIntegral2026!',target)
        self.assertEqual((target/'keep').read_text(),'keep')

if __name__=='__main__': unittest.main()
