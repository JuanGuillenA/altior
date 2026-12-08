import csv, tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.reports import ReportService

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.db=Database(self.root/'reports.db')
        self.firm=AltiorService(self.db,'x').create_firm('Firma Reportes')
        self.s=AltiorService(self.db,self.firm,'tester'); self.r=ReportService(self.s)
        self.client=self.s.create_client('Cliente Reporte')
        self.case=self.s.create_case(self.client,'Asunto reportable',year=2026)
    def tearDown(self): self.tmp.cleanup()
    def test_case_report_uses_firm_data(self):
        headers, rows=self.r.build('Expedientes')
        self.assertIn('Código',headers); self.assertEqual(len(rows),1); self.assertEqual(rows[0][1],'Cliente Reporte')
    def test_agenda_date_filter(self):
        self.s.create_agenda_item('Audiencia','2026-10-25 10:00',item_type='Audiencia',client_id=self.client,case_id=self.case['id'])
        self.assertEqual(len(self.r.build('Agenda','2026-10-20','2026-10-30')[1]),1)
        self.assertEqual(len(self.r.build('Agenda','2026-11-01','2026-11-30')[1]),0)
    def test_invalid_date_range_rejected(self):
        with self.assertRaisesRegex(ValueError,'posterior'):
            self.r.build('Expedientes','2026-12-01','2026-01-01')
    def test_csv_export(self):
        path=self.root/'cases.csv'; count=self.r.export_csv('Expedientes',path)
        self.assertEqual(count,1)
        with path.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
        self.assertEqual(rows[0][0],'Código'); self.assertEqual(rows[1][1],'Cliente Reporte')
    def test_accounting_export_only_firm_data(self):
        self.s.create_accounting_transaction('Gasto','12.50',transaction_date='2026-10-20',category='Tasas',description='Gasto de prueba')
        other_firm=AltiorService(self.db,'x').create_firm('Otra firma')
        AltiorService(self.db,other_firm).create_accounting_transaction('Ingreso','500',transaction_date='2026-10-20',category='Otro',description='No debe aparecer')
        _,rows=self.r.build('Contabilidad')
        self.assertEqual(len(rows),1); self.assertEqual(rows[0][3],'Gasto de prueba')
    def test_xlsx_export(self):
        path=self.root/'cases.xlsx'; count=self.r.export_xlsx('Expedientes',path)
        self.assertEqual(count,1); self.assertTrue(path.exists()); self.assertGreater(path.stat().st_size,1000)
    def test_pdf_export(self):
        path=self.root/'cases.pdf'; count=self.r.export_pdf('Expedientes',path)
        self.assertEqual(count,1); self.assertTrue(path.exists()); self.assertTrue(path.read_bytes().startswith(b'%PDF'))
    def test_unknown_report_rejected(self):
        with self.assertRaises(ValueError): self.r.build('Reporte inventado')

if __name__=='__main__': unittest.main()
