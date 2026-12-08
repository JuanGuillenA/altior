import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.integrations import IntegrationService, CATALOG

class IntegrationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Database(Path(self.tmp.name)/'db.sqlite');self.firm=AltiorService(self.db,'unused').create_firm('Firma A');self.svc=IntegrationService(self.db,self.firm)
 def tearDown(self):self.tmp.cleanup()
 def test_catalog_initialized(self):self.assertEqual(len(self.svc.list_all()),len(CATALOG))
 def test_config_nonsecret(self):
  self.svc.configure('google_mail',status='Preparada para implementar',environment='sandbox',client_id='client-public-id',secret_reference='keychain://altior/google-mail')
  r=self.svc.get('google_mail');self.assertEqual(r['status'],'Preparada para implementar');self.assertEqual(r['environment'],'sandbox')
 def test_cannot_mark_verified_without_test(self):
  with self.assertRaises(ValueError):self.svc.configure('google_mail',status='Activa verificada')
 def test_cannot_put_secret_literal(self):
  with self.assertRaises(ValueError):self.svc.configure('google_mail',secret_reference='token=abc123')
 def test_verification_requires_evidence(self):
  with self.assertRaises(ValueError):self.svc.record_verification('google_mail',reference='',success=True)
 def test_verified_only_with_evidence(self):
  self.svc.record_verification('google_mail',reference='sandbox-test-2026-001',success=True)
  self.assertEqual(self.svc.get('google_mail')['status'],'Activa verificada')
 def test_tenant_isolation(self):
  firm_b=AltiorService(self.db,'unused').create_firm('Firma B');other=IntegrationService(self.db,firm_b)
  other.configure('google_mail',status='Preparada para implementar')
  self.assertEqual(self.svc.get('google_mail')['status'],'No configurada')
 def test_unknown_provider_rejected(self):
  with self.assertRaises(ValueError):self.svc.configure('not-a-provider',status='Preparada para implementar')

if __name__=='__main__':unittest.main()
