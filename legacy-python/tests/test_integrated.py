import tempfile, unittest
from pathlib import Path
from datetime import datetime, timedelta
from altior.database import Database
from altior.service import AltiorService
from altior.alerts import evaluate_alert

class IntegratedTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'test.db')
  self.firm=AltiorService(self.db,'x').create_firm('Firma test'); self.s=AltiorService(self.db,self.firm,'tester')
  self.client=self.s.create_client('Cliente de prueba')
 def tearDown(self): self.tmp.cleanup()
 def test_client_update_archive_guard_and_restore(self):
  self.s.update_client(self.client, email='cliente@example.com')
  self.assertEqual(self.s.list_clients()[0]['email'],'cliente@example.com')
  case=self.s.create_case(self.client,'Materia',year=2026)
  with self.assertRaises(ValueError): self.s.archive_client(self.client)
  self.s.archive_case(case['id']); self.s.archive_client(self.client)
  self.assertEqual(self.s.list_clients(),[]); self.s.restore_client(self.client)
  self.assertEqual(len(self.s.list_clients()),1)
 def test_agenda_links_case_and_client_and_audit(self):
  case=self.s.create_case(self.client,'Civil',year=2026)
  item=self.s.create_agenda_item('Audiencia preliminar','2026-12-01 09:00',item_type='Audiencia',case_id=case['id'],client_id=self.client,priority='Alta')
  row=self.s.list_agenda_items()[0]
  self.assertEqual(row['id'],item); self.assertEqual(row['case_code'],case['case_code']); self.assertEqual(row['client_name'],'Cliente de prueba')
  self.s.update_agenda_status(item,'Completada')
  self.assertEqual(self.s.list_agenda_items()[0]['status'],'Completada')
  self.assertEqual([e['action'] for e in self.s.history(item)],['create','status_change'])
 def test_firm_isolation_agenda(self):
  other_id=AltiorService(self.db,'unused').create_firm('Otra firma'); other=AltiorService(self.db,other_id)
  self.s.create_agenda_item('Tarea','2026-12-01 10:00')
  self.assertEqual(other.list_agenda_items(),[])
 def test_alert_levels(self):
  now=datetime(2026,1,1,10,0)
  self.assertEqual(evaluate_alert(now-timedelta(minutes=1),now=now).label,'VENCIDA')
  self.assertEqual(evaluate_alert(now+timedelta(hours=2),now=now).label,'VENCE PRONTO · ATENCIÓN INMEDIATA')
  self.assertEqual(evaluate_alert(now+timedelta(days=2),now=now).label,'PRÓXIMA A VENCER')

if __name__=='__main__': unittest.main()
