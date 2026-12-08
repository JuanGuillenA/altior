import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService

class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(Path(self.tmp.name)/'accounting.db')
        self.firm=AltiorService(self.db,'x').create_firm('Firma contable')
        self.s=AltiorService(self.db,self.firm,'tester')
        self.client=self.s.create_client('Cliente Uno')
        self.case=self.s.create_case(self.client,'Asunto',year=2026)
    def tearDown(self): self.tmp.cleanup()
    def test_manual_expense_and_summary(self):
        self.s.create_accounting_transaction('Gasto','25.40',transaction_date='2026-10-20',category='Servicios',description='Internet',payment_method='Transferencia')
        summary=self.s.accounting_summary()
        self.assertEqual(summary['expense'],'25.40'); self.assertEqual(summary['income'],'0.00'); self.assertEqual(summary['net'],'-25.40')
    def test_fee_payment_posts_income_once(self):
        agreement=self.s.create_fee_agreement(self.client,'Honorarios','100',case_id=self.case['id'])
        pid=self.s.record_fee_payment(agreement,'40',paid_on='2026-10-20',method='Transferencia',reference='TR-01')
        rows=self.s.list_accounting_transactions()
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]['transaction_type'],'Ingreso'); self.assertEqual(rows[0]['amount'],'40.00')
        self.assertEqual(rows[0]['client_name'],'Cliente Uno'); self.assertEqual(rows[0]['case_code'],self.case['case_code'])
        self.assertEqual(self.s.accounting_summary()['income'],'40.00')
        self.assertEqual(len([r for r in rows if r['source_id']==pid]),1)
    def test_case_must_belong_to_selected_client(self):
        other=self.s.create_client('Otra persona')
        with self.assertRaisesRegex(ValueError,'no corresponde'):
            self.s.create_accounting_transaction('Gasto','5',transaction_date='2026-10-20',category='Tasa',description='Pago',client_id=other,case_id=self.case['id'])
    def test_firm_isolation(self):
        self.s.create_accounting_transaction('Ingreso','15',transaction_date='2026-10-20',category='Otro',description='Ingreso')
        other_firm=AltiorService(self.db,'x').create_firm('Otra firma')
        self.assertEqual(AltiorService(self.db,other_firm).list_accounting_transactions(),[])
    def test_invalid_date_and_amount_rejected(self):
        with self.assertRaises(ValueError): self.s.create_accounting_transaction('Gasto','0',transaction_date='2026-10-20',category='X',description='Y')
        with self.assertRaisesRegex(ValueError,'AAAA-MM-DD'): self.s.create_accounting_transaction('Gasto','1',transaction_date='20-10-2026',category='X',description='Y')

if __name__=='__main__': unittest.main()
