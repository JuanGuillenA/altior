import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService

class LegalAndDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/"test.db"); seed=AltiorService(self.db,"unused"); self.firm=seed.create_firm("Firma prueba"); self.svc=AltiorService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def test_source_create_search(self):
        sid=self.svc.create_legal_source("Código de prueba","Código",subject="procesal",official_url="https://example.org",verified_status="Pendiente de verificación"); self.assertEqual(len(self.svc.list_legal_sources("prueba")),1)
    def test_article_search(self):
        sid=self.svc.create_legal_source("Código de prueba","Código"); self.svc.create_legal_article(sid,"12","El término de ejemplo se describe aquí",heading="Término"); rows=self.svc.search_legal_articles("ejemplo"); self.assertEqual(rows[0]["article_number"],"12")
    def test_find_legal_import_by_hash_is_firm_scoped(self):
        sid=self.svc.create_legal_source("Código importado","Código")
        digest="a"*64
        self.svc.create_legal_article(sid,"Documento importado","Texto de prueba",source_reference=f"Archivo: ley.txt; SHA-256={digest};")
        rows=self.svc.find_legal_import_by_hash(digest)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["source_title"],"Código importado")
        other=AltiorService(self.db,AltiorService(self.db,"unused").create_firm("Otra firma"))
        self.assertEqual(other.find_legal_import_by_hash(digest),[])
    def test_find_legal_import_by_hash_rejects_invalid_digest(self):
        with self.assertRaisesRegex(ValueError,"64 caracteres"):
            self.svc.find_legal_import_by_hash("not-a-hash")
    def test_import_hash_search_does_not_match_partial_or_unrelated_text(self):
        sid=self.svc.create_legal_source("Código importado","Código")
        self.svc.create_legal_article(sid,"Documento importado","Texto",source_reference="sin huella registrada")
        self.assertEqual(self.svc.find_legal_import_by_hash("b"*64),[])
    def test_calendar_day_draft_and_agenda_link(self):
        cid=self.svc.calculate_deadline_draft("Prueba","Notificación","2026-10-20",5,"Días calendario"); row=self.svc.list_deadline_calculations()[0]; self.assertEqual(row["computed_due"],"2026-10-25"); self.assertEqual(row["computation_status"],"Borrador no validado"); self.assertTrue(row["agenda_item_id"]); self.assertIn("REVISAR CÁLCULO",self.svc.list_agenda_items()[0]["title"])
    def test_business_days_not_automatically_calculated(self):
        self.svc.calculate_deadline_draft("Plazo hábil","Notificación","2026-10-20",5,"Días hábiles"); row=self.svc.list_deadline_calculations()[0]; self.assertEqual(row["computed_due"],""); self.assertEqual(row["computation_status"],"Borrador no validado")
    def test_invalid_duration_rejected(self):
        with self.assertRaises(ValueError): self.svc.calculate_deadline_draft("Plazo","Notificación","2026-10-20",0,"Días calendario")
    def test_firm_isolation(self):
        sid=self.svc.create_legal_source("Privada","Ley"); other=AltiorService(self.db,AltiorService(self.db,"unused").create_firm("Otra firma")); self.assertEqual(other.list_legal_sources(),[])
if __name__=="__main__": unittest.main()
