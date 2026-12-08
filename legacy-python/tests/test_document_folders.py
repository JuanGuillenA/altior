import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService

class DocumentFolderTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
        self.db=Database(root/'db.sqlite');creator=AltiorService(self.db,'unused');self.firm=creator.create_firm('Firma');self.svc=AltiorService(self.db,self.firm)
        self.client=self.svc.create_client('María López','0102030405')
        self.case=self.svc.create_case(self.client,'Familia',process_number='01234-2026-0001')
        self.docs=DocumentService(self.db,self.firm)
        self.source=root/'prueba.txt';self.source.write_text('contenido',encoding='utf-8')
    def tearDown(self):
        self.docs.close(); self.tmp.cleanup()
    def _stored_path(self, ident):
        with self.db.connect() as c:
            row=c.execute('SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?',(self.firm,ident)).fetchone()
        return self.docs.storage/row['stored_name']
    def test_file_stored_under_client_and_case(self):
        ident=self.docs.add_file(str(self.source),'Documento','Otro',client_id=self.client,case_id=self.case['id'])
        path=self._stored_path(ident)
        self.assertIn('Clientes',path.parts);self.assertIn(self.case['case_code'].lower(),str(path).lower())
        self.assertTrue(path.read_bytes().startswith(b'ALTDOCE1'))
        self.assertEqual(self.docs.verify_file(ident)['integrity'],'ok')
    def test_independent_file_goes_to_general(self):
        ident=self.docs.add_file(str(self.source),'Documento','Otro')
        self.assertIn('General',self._stored_path(ident).parts)

if __name__=='__main__':unittest.main()
