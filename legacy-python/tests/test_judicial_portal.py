import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.judicial_portal import JudicialPortalService

class JudicialPortalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=Database(self.root/'db.sqlite'); helper=AltiorService(self.db,'unused')
        self.firm=helper.create_firm('Firma A'); self.svc=AltiorService(self.db,self.firm)
        self.client=self.svc.create_client('Cliente Uno')
        self.case=self.svc.create_case(self.client,'Cobro de dinero',process_number='01234-2026-00001')['id']
        self.portal=JudicialPortalService(self.db,self.firm)
    def tearDown(self): self.tmp.cleanup()
    def make(self, **kwargs):
        args=dict(case_id=self.case,source_name='SATJE / Consulta de procesos',record_type='Providencia',title='Providencia de prueba',external_reference='EXT-001',process_number='01234-2026-00001',event_date='2026-10-20')
        args.update(kwargs); return self.portal.create_record(**args)
    def test_create_and_link_case(self):
        r=self.make(); self.assertEqual(r['case_id'],self.case); self.assertEqual(self.portal.list_records()[0]['case_code'],self.svc.get_case(self.case)['case_code'])
    def test_reject_duplicate_external_reference(self):
        self.make()
        with self.assertRaises(ValueError): self.make(title='Duplicada')
    def test_firm_isolation(self):
        r=self.make(); firm_b=AltiorService(self.db,'unused').create_firm('Firma B'); other=JudicialPortalService(self.db,firm_b)
        self.assertEqual(other.list_records(),[])
        with self.assertRaises(ValueError): other.transition(r['id'],'Revisado')
    def test_reject_process_number_mismatch(self):
        with self.assertRaises(ValueError): self.make(process_number='OTHER-CASE')
    def test_status_transitions(self):
        r=self.make(); self.portal.transition(r['id'],'Revisado'); self.assertEqual(self.portal.get_record(r['id'])['status'],'Revisado')
    def test_required_title(self):
        with self.assertRaises(ValueError): self.make(title='  ')
    def test_search_by_case_code(self):
        self.make(); code=self.svc.get_case(self.case)['case_code']; self.assertEqual(len(self.portal.list_records(code)),1)

if __name__=='__main__': unittest.main()
