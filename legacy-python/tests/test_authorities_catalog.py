import tempfile
import unittest
from pathlib import Path
from altior.database import Database
from altior.authorities import AuthorityCatalogService

class AuthorityCatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(Path(self.tmp.name)/'test.db')
        with self.db.connect() as c:
            c.execute("INSERT INTO firms(id,name) VALUES('firm-a','Firma A')")
            c.execute("INSERT INTO firms(id,name) VALUES('firm-b','Firma B')")
        self.a=AuthorityCatalogService(self.db,'firm-a','tester')
        self.b=AuthorityCatalogService(self.db,'firm-b','tester')
    def tearDown(self): self.tmp.cleanup()
    def test_seed_catalog_exists_and_is_scoped(self):
        self.assertGreaterEqual(len(self.a.list()),10)
        self.assertGreaterEqual(len(self.b.list()),10)  # each firm gets its own isolated seed catalog
    def test_filter_and_manual_create(self):
        ident=self.a.upsert('Unidad de prueba','Judicial','Primera instancia','Civil','Azuay','Cuenca','Unidad 1','https://example.test','2026-10-21')
        self.assertEqual(len(self.a.list(province='Azuay',canton='Cuenca')),1)
        self.assertEqual([x for x in self.a.list() if x['id']==ident][0]['name'],'Unidad de prueba')
        self.assertFalse(any(x["name"]=="Unidad de prueba" for x in self.b.list()))
    def test_update_and_deactivate_preserve_record(self):
        ident=self.a.upsert('Autoridad temporal')
        self.a.upsert('Autoridad renombrada',ident=ident)
        self.assertEqual(self.a.list(search='renombrada')[0]['name'],'Autoridad renombrada')
        self.a.deactivate(ident)
        self.assertFalse(any(x['id']==ident for x in self.a.list()))
        self.assertTrue(any(x['id']==ident for x in self.a.list(active_only=False)))
    def test_requires_name(self):
        with self.assertRaises(ValueError): self.a.upsert('  ')

if __name__=='__main__': unittest.main()
