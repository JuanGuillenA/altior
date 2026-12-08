import tempfile
import unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.settings import SettingsService

class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'test.db')
        self.svc=AltiorService(self.db,'unused'); self.firm=self.svc.create_firm('Firma de prueba')
        self.settings=SettingsService(self.db,self.firm,actor_id='tester')
    def tearDown(self): self.tmp.cleanup()
    def test_defaults_available(self):
        data=self.settings.get_all(); self.assertEqual(data['firm_name'],'Firma de prueba'); self.assertEqual(data['primary_color'],'#6D1F2B')
    def test_update_profile_and_preferences(self):
        self.settings.update({'firm_name':'Estudio Nuevo','firm_email':'contacto@example.test','primary_color':'#123456','alert_urgent_hours':'12'})
        data=self.settings.get_all(); self.assertEqual(data['firm_name'],'Estudio Nuevo'); self.assertEqual(data['firm_email'],'contacto@example.test'); self.assertEqual(data['primary_color'],'#123456'); self.assertEqual(data['alert_urgent_hours'],'12')
    def test_firm_name_and_logo_path_persist(self):
        logo='/tmp/altior-test-logo.png'
        self.settings.update({'firm_name':'Estudio Logo','logo_path':logo})
        data=self.settings.get_all()
        self.assertEqual(data['firm_name'],'Estudio Logo')
        self.assertEqual(data['logo_path'],logo)

    def test_invalid_color_rejected(self):
        with self.assertRaises(ValueError): self.settings.update({'primary_color':'red'})
    def test_invalid_alert_threshold_rejected(self):
        with self.assertRaises(ValueError): self.settings.update({'alert_urgent_hours':'0'})
    def test_firm_isolation(self):
        firm2=self.svc.create_firm('Otra firma'); other=SettingsService(self.db,firm2)
        other.update({'firm_name':'Otra firma editada','primary_color':'#abcdef'})
        self.assertEqual(self.settings.get_all()['firm_name'],'Firma de prueba')
        self.assertEqual(self.settings.get_all()['primary_color'],'#6D1F2B')
    def test_audit_event_written(self):
        self.settings.update({'firm_name':'Nombre auditado'})
        with self.db.connect() as c:
            row=c.execute("SELECT action,entity_type FROM audit_events WHERE firm_id=? ORDER BY created_at DESC LIMIT 1",(self.firm,)).fetchone()
        self.assertEqual(row['action'],'update'); self.assertEqual(row['entity_type'],'firm_settings')

if __name__=='__main__': unittest.main()
