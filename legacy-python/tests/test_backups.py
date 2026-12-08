import tempfile
import unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.backups import BackupService

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.db=Database(self.root/'active.sqlite3')
        self.firm=AltiorService(self.db,'unused').create_firm('Firma respaldo')
        self.backups=BackupService(self.db)
    def tearDown(self): self.tmp.cleanup()
    def test_create_encrypted_backup_and_restore(self):
        path=self.root/'backup.altiorbak'
        meta=self.backups.create_encrypted_backup(path,'ClaveSegura2026!')
        self.assertTrue(meta['encrypted']); self.assertTrue(path.exists())
        restored=self.root/'restored.sqlite3'
        result=self.backups.restore_to_new_database(path,'ClaveSegura2026!',restored)
        self.assertEqual(result['integrity'],'ok')
        from altior.database import Database as DB
        with DB(restored).connect() as c:
            self.assertEqual(c.execute('SELECT name FROM firms WHERE id=?',(self.firm,)).fetchone()['name'],'Firma respaldo')
    def test_wrong_password_rejected(self):
        path=self.root/'backup.altiorbak'; self.backups.create_encrypted_backup(path,'ClaveSegura2026!')
        with self.assertRaisesRegex(ValueError,'contraseña incorrecta'):
            self.backups.restore_to_new_database(path,'OtraClaveSegura2026!',self.root/'restore.sqlite3')
    def test_tampering_rejected(self):
        path=self.root/'backup.altiorbak'; self.backups.create_encrypted_backup(path,'ClaveSegura2026!')
        data=bytearray(path.read_bytes()); data[-1]^=1; path.write_bytes(data)
        with self.assertRaisesRegex(ValueError,'contraseña incorrecta'):
            self.backups.restore_to_new_database(path,'ClaveSegura2026!',self.root/'restore.sqlite3')
    def test_restore_never_overwrites_active_database(self):
        path=self.root/'backup.altiorbak'; self.backups.create_encrypted_backup(path,'ClaveSegura2026!')
        with self.assertRaisesRegex(ValueError,'base activa'):
            self.backups.restore_to_new_database(path,'ClaveSegura2026!',self.db.path)
    def test_existing_destination_not_overwritten(self):
        path=self.root/'backup.altiorbak'; self.backups.create_encrypted_backup(path,'ClaveSegura2026!')
        target=self.root/'existing.sqlite3'; target.write_text('keep')
        with self.assertRaises(FileExistsError): self.backups.restore_to_new_database(path,'ClaveSegura2026!',target)
        self.assertEqual(target.read_text(),'keep')
    def test_short_backup_password_rejected(self):
        with self.assertRaises(ValueError): self.backups.create_encrypted_backup(self.root/'backup.altiorbak','short')
