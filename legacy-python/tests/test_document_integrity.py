import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService

class DocumentIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=Database(self.root/'db.sqlite3'); self.firm=AltiorService(self.db,'unused').create_firm('Firma')
        self.docs=DocumentService(self.db,self.firm)
        self.source=self.root/'file.txt'; self.source.write_text('original')
        self.doc=self.docs.add_file(str(self.source),'Archivo','Otro')
    def tearDown(self): self.docs.close(); self.tmp.cleanup()
    def _stored_path(self):
        with self.db.connect() as c:
            row=c.execute('SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?',(self.firm,self.doc)).fetchone()
        return self.docs.storage/row['stored_name']
    def test_document_integrity_ok(self): self.assertEqual(self.docs.verify_file(self.doc)['integrity'],'ok')
    def test_document_modification_detected(self):
        path=self._stored_path(); blob=bytearray(path.read_bytes()); blob[-1] ^= 1; path.write_bytes(blob)
        self.assertEqual(self.docs.verify_file(self.doc)['integrity'],'mismatch')
        self.assertEqual(self.docs.verify_all_files()[0]['integrity'],'mismatch')

    def test_stored_document_permissions_are_restricted_on_posix(self):
        import os, stat
        if os.name != 'posix':
            self.skipTest('Los permisos POSIX no son equivalentes a ACL en este sistema.')
        path = self._stored_path()
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.docs.storage.stat().st_mode), 0o700)

    def test_failed_database_write_does_not_leave_orphaned_file(self):
        before = set(self.docs.storage.rglob('*'))
        original_audit = self.docs._audit
        def fail_audit(*args, **kwargs):
            raise RuntimeError('simulated audit failure')
        self.docs._audit = fail_audit
        try:
            with self.assertRaises(RuntimeError):
                self.docs.add_file(str(self.source), 'Otro archivo', 'Otro')
        finally:
            self.docs._audit = original_audit
        after = set(self.docs.storage.rglob('*'))
        self.assertEqual(after, before)
        self.assertEqual(len(self.docs.list_files()), 1)

if __name__=='__main__': unittest.main()
