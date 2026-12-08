import tempfile
import unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService

class FeeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / 'fees.db')
        self.firm = AltiorService(self.db, 'x').create_firm('Firma honorarios')
        self.s = AltiorService(self.db, self.firm, 'tester')
        self.client = self.s.create_client('Cliente uno')
        self.case = self.s.create_case(self.client, 'Asunto civil', year=2026)

    def tearDown(self):
        self.tmp.cleanup()

    def test_create_agreement_is_linked_to_client_and_case(self):
        fid = self.s.create_fee_agreement(self.client, 'Honorarios proceso', '1250.50', case_id=self.case['id'], due_date='2026-12-31')
        row = self.s.list_fee_agreements()[0]
        self.assertEqual(row['id'], fid)
        self.assertEqual(row['client_name'], 'Cliente uno')
        self.assertEqual(row['case_code'], self.case['case_code'])
        self.assertEqual(row['balance_amount'], '1250.50')
        self.assertEqual(row['payment_status'], 'Pendiente')

    def test_partial_payments_update_balance(self):
        fid = self.s.create_fee_agreement(self.client, 'Asesoría', '100', case_id=self.case['id'])
        self.s.record_fee_payment(fid, '35.25', paid_on='2026-10-20', method='Transferencia', reference='TR-1')
        row = self.s.list_fee_agreements()[0]
        self.assertEqual(row['paid_amount'], '35.25')
        self.assertEqual(row['balance_amount'], '64.75')
        self.assertEqual(row['payment_status'], 'Abono parcial')

    def test_full_payment_marks_agreement_finalized(self):
        fid = self.s.create_fee_agreement(self.client, 'Consulta', '80')
        self.s.record_fee_payment(fid, '80', paid_on='2026-10-20', method='Efectivo')
        row = self.s.list_fee_agreements()[0]
        self.assertEqual(row['balance_cents'], 0)
        self.assertEqual(row['status'], 'Finalizado')
        self.assertEqual(row['payment_status'], 'Pagado')

    def test_overpayment_rejected(self):
        fid = self.s.create_fee_agreement(self.client, 'Consulta', '80')
        with self.assertRaisesRegex(ValueError, 'excede el saldo'):
            self.s.record_fee_payment(fid, '80.01', paid_on='2026-10-20', method='Efectivo')
        self.assertEqual(self.s.list_fee_payments(), [])

    def test_wrong_client_case_rejected(self):
        other_client = self.s.create_client('Cliente dos')
        with self.assertRaisesRegex(ValueError, 'no corresponde'):
            self.s.create_fee_agreement(other_client, 'Honorarios', '20', case_id=self.case['id'])

    def test_cross_firm_payment_not_found(self):
        fid = self.s.create_fee_agreement(self.client, 'Honorarios', '20')
        other_firm = AltiorService(self.db, 'x').create_firm('Otra firma')
        other = AltiorService(self.db, other_firm, 'other')
        with self.assertRaises(ValueError):
            other.record_fee_payment(fid, '5', paid_on='2026-10-20', method='Efectivo')
        self.assertEqual(other.list_fee_agreements(), [])

    def test_audit_records_agreement_and_payment(self):
        fid = self.s.create_fee_agreement(self.client, 'Honorarios', '20')
        pid = self.s.record_fee_payment(fid, '5', paid_on='2026-10-20', method='Otro')
        self.assertEqual([e['action'] for e in self.s.history(fid)], ['create'])
        self.assertEqual([e['action'] for e in self.s.history(pid)], ['create'])

    def test_invalid_amount_and_date_rejected(self):
        with self.assertRaises(ValueError):
            self.s.create_fee_agreement(self.client, 'Honorarios', '-10')
        fid = self.s.create_fee_agreement(self.client, 'Honorarios', '20')
        with self.assertRaisesRegex(ValueError, 'fecha de pago'):
            self.s.record_fee_payment(fid, '5', paid_on='20-10-2026', method='Efectivo')

if __name__ == '__main__':
    unittest.main()
