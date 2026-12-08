import tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService

class DocumentWritingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'db.sqlite')
        self.s=AltiorService(self.db,'unused'); self.firm=self.s.create_firm('Firma A'); self.s=AltiorService(self.db,self.firm,'tester')
        self.client=self.s.create_client('Cliente Uno'); self.case=self.s.create_case(self.client,'Asunto de prueba')['id']
        self.docs=DocumentService(self.db,self.firm,'tester')
    def tearDown(self):
        try: self.docs.close()
        except Exception: pass
        self.tmp.cleanup()
    def test_file_copy_hash_search_archive_restore(self):
        source=Path(self.tmp.name)/'test.txt'; source.write_text('contenido confidencial',encoding='utf-8')
        did=self.docs.add_file(str(source),'Documento de prueba','Prueba',case_id=self.case,client_id=self.client)
        self.assertTrue(self.docs.file_path(did).is_file())
        self.assertEqual(len(self.docs.list_files('prueba')),1)
        self.docs.archive_file(did)
        with self.assertRaises(ValueError): self.docs.file_path(did)
        self.docs.restore_file(did); self.assertTrue(self.docs.file_path(did).is_file())
    def test_document_binary_is_encrypted_at_rest_and_decrypts_for_authorized_access(self):
        source=Path(self.tmp.name)/'confidential.txt'; source.write_text('contenido confidencial único',encoding='utf-8')
        did=self.docs.add_file(str(source),'Documento cifrado','Prueba',case_id=self.case,client_id=self.client)
        with self.db.connect() as c:
            row=c.execute('SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?',(self.firm,did)).fetchone()
        stored=(self.docs.storage/row['stored_name']).read_bytes()
        self.assertTrue(stored.startswith(b'ALTDOCE1'))
        self.assertNotIn(b'contenido confidencial unico',stored)
        opened=self.docs.file_path(did)
        self.assertEqual(opened.read_text(encoding='utf-8'),'contenido confidencial único')
        self.assertEqual(self.docs.verify_file(did)['integrity'],'ok')

    def test_missing_document_key_fails_closed_when_encrypted_files_exist(self):
        source=Path(self.tmp.name)/'keyed.txt'; source.write_text('clave necesaria',encoding='utf-8')
        did=self.docs.add_file(str(source),'Archivo cifrado','Otro')
        self.docs.close()
        # En macOS la clave puede residir únicamente en Keychain y no existir como archivo.
        # Materializamos una copia local de la clave de esta prueba y la eliminamos para
        # simular de forma determinista que no queda ninguna copia disponible.
        self.docs._key_path.write_bytes(self.docs._key)
        self.docs._key_path.unlink()
        # Aislar la prueba del Keychain real del equipo: queremos simular que no existe
        # ni clave local ni clave en el almacén del sistema operativo.
        with patch('altior.key_store._keyring_module', return_value=None):
            with self.assertRaisesRegex(RuntimeError,'Falta la clave local'):
                DocumentService(self.db,self.firm,'recovery-test')

    def test_legacy_plaintext_file_is_migrated_to_encrypted_storage(self):
        source=Path(self.tmp.name)/'legacy.txt'; source.write_text('archivo heredado',encoding='utf-8')
        did=self.docs.add_file(str(source),'Archivo heredado','Otro')
        with self.db.connect() as c:
            row=c.execute('SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?',(self.firm,did)).fetchone()
        encrypted_path=self.docs.storage/row['stored_name']
        legacy_rel='legacy-import.txt'; legacy_path=self.docs.storage/legacy_rel
        legacy_path.write_text('archivo heredado',encoding='utf-8')
        encrypted_path.unlink()
        with self.db.connect() as c:
            c.execute('UPDATE case_documents SET stored_name=? WHERE firm_id=? AND id=?',(legacy_rel,self.firm,did))
        migrated=DocumentService(self.db,self.firm,'migrator')
        with self.db.connect() as c:
            new_row=c.execute('SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?',(self.firm,did)).fetchone()
        migrated_path=migrated.storage/new_row['stored_name']
        self.assertTrue(migrated_path.read_bytes().startswith(b'ALTDOCE1'))
        self.assertEqual(migrated.file_path(did).read_text(encoding='utf-8'),'archivo heredado')
        migrated.close()

    def test_writing_bodies_are_encrypted_in_sqlite_and_search_remains_functional(self):
        wid=self.docs.create_writing('Escrito reservado','Texto confidencial singular',body_html='<p>HTML confidencial</p>')
        with self.db.connect() as c:
            row=c.execute('SELECT body,body_html FROM writing_documents WHERE firm_id=? AND id=?',(self.firm,wid)).fetchone()
            version=c.execute('SELECT body,body_html FROM writing_versions WHERE firm_id=? AND writing_id=?',(self.firm,wid)).fetchone()
        self.assertTrue(row['body'].startswith('ALTSTR1:'))
        self.assertNotIn('Texto confidencial singular',row['body'])
        self.assertTrue(row['body_html'].startswith('ALTSTR1:'))
        self.assertTrue(version['body'].startswith('ALTSTR1:'))
        self.assertEqual(self.docs.get_writing(wid)['body'],'Texto confidencial singular')
        self.assertEqual(self.docs.list_writings('confidencial singular')[0]['id'],wid)
        self.assertEqual(self.docs.versions(wid)[0]['body'],'Texto confidencial singular')

    def test_legacy_writing_plaintext_is_migrated(self):
        wid=self.docs.create_writing('Escrito heredado','Temporal')
        with self.db.connect() as c:
            c.execute("UPDATE writing_documents SET body=?,body_html=? WHERE firm_id=? AND id=?",('contenido heredado privado','<p>html heredado</p>',self.firm,wid))
            c.execute("UPDATE writing_versions SET body=?,body_html=? WHERE firm_id=? AND writing_id=?",('contenido heredado privado','<p>html heredado</p>',self.firm,wid))
        migrated=DocumentService(self.db,self.firm,'migrator')
        with self.db.connect() as c:
            row=c.execute('SELECT body,body_html FROM writing_documents WHERE firm_id=? AND id=?',(self.firm,wid)).fetchone()
        self.assertTrue(row['body'].startswith('ALTSTR1:'))
        self.assertNotIn('contenido heredado privado',row['body'])
        self.assertEqual(migrated.get_writing(wid)['body'],'contenido heredado privado')
        self.assertEqual(migrated.versions(wid)[0]['body'],'contenido heredado privado')
        migrated.close()

    def test_writing_versions(self):
        wid=self.docs.create_writing('Demanda','Texto uno',case_id=self.case,client_id=self.client)
        self.docs.update_writing(wid,'Demanda','Texto dos','En revisión')
        self.assertEqual(self.docs.get_writing(wid)['version'],2)
        self.assertEqual(len(self.docs.versions(wid)),2)
    def test_wrong_firm_case_rejected(self):
        other=self.s.create_firm('Firma B'); other_s=AltiorService(self.db,other); c=other_s.create_client('Otro'); case=other_s.create_case(c,'Otro asunto')['id']
        src=Path(self.tmp.name)/'x.txt';src.write_text('x')
        with self.assertRaises(ValueError): self.docs.add_file(str(src),'No autorizado','Otro',case_id=case)
    def test_client_must_match_case(self):
        other=self.s.create_client('Cliente Dos'); src=Path(self.tmp.name)/'x.txt';src.write_text('x')
        with self.assertRaises(ValueError): self.docs.add_file(str(src),'Inconsistente','Otro',case_id=self.case,client_id=other)

    def test_read_only_session_can_read_but_cannot_archive_documents(self):
        source=Path(self.tmp.name)/'private.txt'; source.write_text('contenido de prueba',encoding='utf-8')
        did=self.docs.add_file(str(source),'Documento','Prueba',case_id=self.case,client_id=self.client)
        self.docs.set_session('lector-1','Solo lectura')
        self.assertEqual(len(self.docs.list_files()),1)
        with self.assertRaisesRegex(PermissionError,'documents.write'):
            self.docs.archive_file(did)
        self.assertTrue(self.docs.file_path(did).is_file())

    def test_accounting_session_cannot_read_documents(self):
        self.docs.set_session('conta-1','Contabilidad')
        with self.assertRaisesRegex(PermissionError,'documents.read'):
            self.docs.list_files()

    def test_unknown_role_is_denied_document_operations(self):
        self.docs.set_session('intruder-1','Rol inventado')
        with self.assertRaises(PermissionError):
            self.docs.list_writings()

    def test_empty_writing_rejected(self):
        with self.assertRaises(ValueError): self.docs.create_writing('','')
    def test_rich_html_and_authority_are_persisted_in_writing_versions(self):
        wid=self.docs.create_writing('Escrito con formato','Texto legal',body_html='<html><body><b>Texto legal</b></body></html>',authority='Unidad Judicial Civil',responsible_attorney='Abogada de prueba')
        item=self.docs.get_writing(wid)
        self.assertIn('<b>Texto legal</b>',item['body_html'])
        self.assertEqual(item['authority'],'Unidad Judicial Civil')
        self.assertEqual(item['responsible_attorney'],'Abogada de prueba')
        self.docs.update_writing(wid,'Escrito con formato v2','Texto legal actualizado','En revisión',body_html='<html><body><i>Actualizado</i></body></html>',authority='Corte Provincial')
        self.assertEqual(self.docs.get_writing(wid)['authority'],'Corte Provincial')
        self.assertIn('<i>Actualizado</i>',self.docs.versions(wid)[0]['body_html'])

if __name__=='__main__': unittest.main()
