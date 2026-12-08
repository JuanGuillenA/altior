import tempfile, unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService

class ThirdPartyFundTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Database(Path(self.tmp.name)/'funds.db')
        firm=AltiorService(self.db,'x').create_firm('Firma prueba')
        self.s=AltiorService(self.db,firm,'tester')
        self.client=self.s.create_client('Cliente Uno')
        self.case=self.s.create_case(self.client,'Trámite de prueba',year=2026)
        self.fund=self.s.create_third_party_fund(self.client,'Gastos notariales',case_id=self.case['id'],beneficiary='Notaría')
    def tearDown(self): self.tmp.cleanup()
    def test_fund_linked_and_empty_balance(self):
        f=self.s.list_third_party_funds()[0]
        self.assertEqual(f['id'],self.fund); self.assertEqual(f['case_code'],self.case['case_code']); self.assertEqual(f['balance_amount'],'0.00')
    def test_income_and_egress_update_balance(self):
        self.s.record_third_party_transaction(self.fund,'Ingreso','100',transaction_date='2026-10-20',reference='REC-1')
        self.s.record_third_party_transaction(self.fund,'Egreso','35.50',transaction_date='2026-10-20',counterparty='Notaría')
        f=self.s.list_third_party_funds()[0]
        self.assertEqual(f['received_amount'],'100.00'); self.assertEqual(f['spent_amount'],'35.50'); self.assertEqual(f['balance_amount'],'64.50')
    def test_cannot_spend_more_than_balance(self):
        with self.assertRaisesRegex(ValueError,'supera el saldo disponible'):
            self.s.record_third_party_transaction(self.fund,'Egreso','1',transaction_date='2026-10-20')
    def test_refund_cannot_exceed_balance(self):
        self.s.record_third_party_transaction(self.fund,'Ingreso','20',transaction_date='2026-10-20')
        with self.assertRaises(ValueError): self.s.record_third_party_transaction(self.fund,'Devolución','21',transaction_date='2026-10-20')
    def test_close_requires_zero_balance(self):
        self.s.record_third_party_transaction(self.fund,'Ingreso','20',transaction_date='2026-10-20')
        with self.assertRaisesRegex(ValueError,'saldo de 20.00'): self.s.close_third_party_fund(self.fund)
        self.s.record_third_party_transaction(self.fund,'Devolución','20',transaction_date='2026-10-20')
        self.s.close_third_party_fund(self.fund)
        self.assertEqual(self.s.list_third_party_funds()[0]['status'],'Cerrado')
    def test_wrong_client_case_rejected(self):
        other=self.s.create_client('Cliente Dos')
        with self.assertRaisesRegex(ValueError,'no corresponde'): self.s.create_third_party_fund(other,'Gastos',case_id=self.case['id'])
    def test_firm_isolation(self):
        other_firm=AltiorService(self.db,'x').create_firm('Otra firma'); other=AltiorService(self.db,other_firm,'otro')
        self.assertEqual(other.list_third_party_funds(),[])
        with self.assertRaises(ValueError): other.record_third_party_transaction(self.fund,'Ingreso','10',transaction_date='2026-10-20')
    def test_invalid_date_and_zero_amount_rejected(self):
        with self.assertRaisesRegex(ValueError,'fecha debe'): self.s.record_third_party_transaction(self.fund,'Ingreso','10',transaction_date='20/10/2026')
        with self.assertRaises(ValueError): self.s.record_third_party_transaction(self.fund,'Ingreso','0',transaction_date='2026-10-20')
    def test_audit_trail_records_movements(self):
        tx=self.s.record_third_party_transaction(self.fund,'Ingreso','5',transaction_date='2026-10-20')
        self.assertEqual(self.s.history(tx)[0]['action'],'create')
        self.assertEqual(self.s.history(self.fund)[-1]['action'],'movement_added')

if __name__=='__main__': unittest.main()
