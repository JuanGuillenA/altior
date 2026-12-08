import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.billing import BillingService

class BillingTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'test.db')
  self.base=AltiorService(self.db,'unused'); self.firm=self.base.create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm)
  self.client=self.svc.create_client('Cliente Ejemplo',identification='0102030405',email='cliente@example.com')
  self.billing=BillingService(self.db,self.firm,'tester')
 def tearDown(self): self.tmp.cleanup()
 def test_create_draft_and_tax_rounding(self):
  iid=self.billing.create_draft(self.client,'Honorarios','100.00',tax_rate_percent='15')
  x=self.billing.get_invoice(iid); self.assertEqual(x['subtotal_cents'],10000); self.assertEqual(x['tax_cents'],1500); self.assertEqual(x['total_cents'],11500); self.assertEqual(x['status'],'Borrador')
 def test_invalid_client_rejected(self):
  other=self.base.create_firm('Firma B'); c2=AltiorService(self.db,other).create_client('Otro')
  with self.assertRaises(ValueError): self.billing.create_draft(c2,'Servicio','10')
 def test_authorized_requires_evidence(self):
  iid=self.billing.create_draft(self.client,'Honorarios','10'); self.billing.transition(iid,'Pendiente de envío'); self.billing.transition(iid,'Enviado al proveedor')
  with self.assertRaises(ValueError): self.billing.transition(iid,'Autorizada')
 def test_state_machine_and_events(self):
  iid=self.billing.create_draft(self.client,'Honorarios','10'); self.billing.transition(iid,'Pendiente de envío'); self.billing.transition(iid,'Enviado al proveedor')
  self.billing.transition(iid,'Autorizada',provider_name='Proveedor de prueba',provider_reference='ref-1',authorization_number='auth-1',authorized_at='2026-10-20T10:00:00-05:00')
  self.assertEqual(self.billing.get_invoice(iid)['status'],'Autorizada'); self.assertEqual(len(self.billing.events(iid)),4)
  with self.assertRaises(ValueError): self.billing.transition(iid,'Anulada')
 def test_wrong_tax_and_date(self):
  with self.assertRaises(ValueError): self.billing.create_draft(self.client,'Servicio','10',tax_rate_percent='150')
  with self.assertRaises(ValueError): self.billing.create_draft(self.client,'Servicio','10',issue_date='ayer')
 def test_firm_isolation(self):
  iid=self.billing.create_draft(self.client,'Honorarios','10'); other=self.base.create_firm('Firma B'); other_svc=BillingService(self.db,other)
  self.assertEqual(other_svc.list_invoices(),[]); self.assertIsNone(other_svc.get_invoice(iid))

if __name__=='__main__': unittest.main()
