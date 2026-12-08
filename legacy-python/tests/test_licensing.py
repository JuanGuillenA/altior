import tempfile, unittest
from pathlib import Path
from datetime import date, timedelta
from altior.database import Database
from altior.service import AltiorService
from altior.licensing import LicensingService, PAYMENT_METHODS

class LicensingTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Database(Path(self.tmp.name)/'db.sqlite')
  self.firm=AltiorService(self.db,'unused').create_firm('Firma A');self.svc=LicensingService(self.db,self.firm,actor_id='admin-test')
 def tearDown(self):self.tmp.cleanup()
 def test_initial_license_exists(self):
  x=self.svc.get_license();self.assertEqual(x['plan_name'],'Inicial');self.assertEqual(x['seat_limit'],1)
 def test_plan_seat_limits_and_dates(self):
  today=date.today();end=today+timedelta(days=30)
  self.svc.set_license('Equipo',today.isoformat(),end.isoformat(),status='Activa')
  self.assertEqual(self.svc.get_license()['seat_limit'],10)
 def test_reject_expiration_before_start(self):
  with self.assertRaises(ValueError):self.svc.set_license('Inicial','2026-12-31','2026-01-01')
 def test_expiry_does_not_remove_data_or_claim_active(self):
  self.svc.set_license('Profesional','2020-01-01','2020-01-31',status='Activa')
  self.assertEqual(self.svc.get_license()['effective_status'],'Vencida')
  with self.db.connect() as c:self.assertIsNotNone(c.execute('SELECT id FROM firms WHERE id=?',(self.firm,)).fetchone())
  self.assertIn('no se eliminan',self.svc.get_license()['data_access_note'])
 def test_payment_is_pending_not_auto_verified(self):
  pid=self.svc.record_payment('29.99',PAYMENT_METHODS[0],provider_reference='TRX-123')
  self.assertEqual(self.svc.list_payments()[0]['id'],pid);self.assertEqual(self.svc.list_payments()[0]['status'],'Pendiente de revisión')
 def test_manual_verification_requires_reviewer_and_evidence(self):
  pid=self.svc.record_payment(20,PAYMENT_METHODS[1])
  with self.assertRaises(ValueError):self.svc.review_payment(pid,'Verificado manualmente',reviewer='',evidence_note='')
  self.svc.review_payment(pid,'Verificado manualmente',reviewer='admin',evidence_note='Conciliación bancaria ABC-22')
  self.assertEqual(self.svc.list_payments()[0]['status'],'Verificado manualmente')
 def test_no_card_secrets(self):
  with self.assertRaises(ValueError):self.svc.record_payment(20,PAYMENT_METHODS[2],evidence_note='CVV 123')
 def test_tenant_isolation(self):
  other=AltiorService(self.db,'unused').create_firm('Firma B');b=LicensingService(self.db,other)
  pid=self.svc.record_payment(15,PAYMENT_METHODS[0])
  with self.assertRaises(ValueError):b.review_payment(pid,'Rechazado',reviewer='admin',evidence_note='No pertenece a firma B')
  self.assertEqual(b.list_payments(),[])
 def test_invalid_plan_and_status_rejected(self):
  with self.assertRaises(ValueError):self.svc.set_license('Ilimitado','2026-01-01','2027-01-01')
  with self.assertRaises(ValueError):self.svc.set_license('Inicial','2026-01-01','2027-01-01',status='Paga')

if __name__=='__main__':unittest.main()
