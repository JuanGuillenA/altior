import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.templates import TemplateService

class TemplateServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'test.db')
        self.firm=AltiorService(self.db,'unused').create_firm('Firma A')
        self.svc=TemplateService(self.db,self.firm,'test-user')
    def tearDown(self): self.tmp.cleanup()
    def test_create_update_archive_and_audit(self):
        tid=self.svc.create('Demanda base','SEÑOR JUEZ...')
        self.assertEqual(self.svc.get(tid)['body'],'SEÑOR JUEZ...')
        self.svc.update(tid,'Demanda actualizada','Contenido actualizado','Demanda')
        self.assertEqual(self.svc.get(tid)['title'],'Demanda actualizada')
        self.svc.archive(tid)
        self.assertEqual(self.svc.list(),[])
        self.assertEqual(len(self.svc.list(include_archived=True)),1)
        with self.db.connect() as c: self.assertEqual(c.execute("SELECT count(*) FROM audit_events WHERE entity_type='writing_template'").fetchone()[0],3)
    def test_tenant_isolation(self):
        other=AltiorService(self.db,'unused').create_firm('Firma B')
        tid=self.svc.create('Privada','Contenido')
        self.assertEqual(TemplateService(self.db,other).list(),[])
        with self.assertRaises(ValueError): TemplateService(self.db,other).get(tid)
    def test_empty_rejected(self):
        with self.assertRaises(ValueError): self.svc.create('','contenido')
        with self.assertRaises(ValueError): self.svc.create('Título','')

if __name__=='__main__': unittest.main()
