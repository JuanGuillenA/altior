import tempfile
import unittest
from pathlib import Path
from altior.database import Database
from altior.service import AltiorService
from altior.security import UserService

class UserSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(Path(self.tmp.name)/'security.db')
        self.firm=AltiorService(self.db,'unused').create_firm('Firma Uno')
        self.users=UserService(self.db,self.firm,actor_id='admin-test')
    def tearDown(self): self.tmp.cleanup()
    def test_create_user_and_authenticate(self):
        uid=self.users.create_user('Abogada Uno','abogada@example.com','Abogado','ContraseñaSegura2026A')
        result=self.users.authenticate('ABOGADA@example.com','ContraseñaSegura2026A')
        self.assertEqual(result['id'],uid); self.assertEqual(result['role'],'Abogado')
    def test_wrong_password_rejected(self):
        self.users.create_user('Abogada Uno','abogada@example.com','Abogado','ContraseñaSegura2026A')
        self.assertIsNone(self.users.authenticate('abogada@example.com','Incorrecta2026A'))
    def test_weak_password_rejected(self):
        with self.assertRaises(ValueError): self.users.create_user('Abogada','a@example.com','Abogado','abc123')
    def test_duplicate_email_rejected_case_insensitive(self):
        self.users.create_user('Abogada Uno','abogada@example.com','Abogado','ContraseñaSegura2026A')
        with self.assertRaises(ValueError): self.users.create_user('Abogada Dos','ABOGADA@example.com','Abogado','ContraseñaSegura2026B')
    def test_deactivated_user_cannot_authenticate(self):
        uid=self.users.create_user('Abogada Uno','abogada@example.com','Abogado','ContraseñaSegura2026A')
        self.users.set_active(uid,False)
        self.assertIsNone(self.users.authenticate('abogada@example.com','ContraseñaSegura2026A'))
    def test_firm_isolation(self):
        uid=self.users.create_user('Abogada Uno','abogada@example.com','Abogado','ContraseñaSegura2026A')
        other=AltiorService(self.db,'unused').create_firm('Firma Dos')
        other_users=UserService(self.db,other)
        self.assertEqual(other_users.list_users(),[])
        with self.assertRaises(ValueError): other_users.set_active(uid,False)
    def test_role_permissions(self):
        self.assertTrue(UserService.allowed('Administrador','users.manage'))
        self.assertFalse(UserService.allowed('Solo lectura','users.manage'))
        self.assertFalse(UserService.allowed('Asistente','finance.write'))

if __name__=='__main__': unittest.main()

class PermissionMatrixTests(unittest.TestCase):
    def test_read_only_cannot_manage_users_or_license(self):
        self.assertFalse(UserService.allowed('Solo lectura', 'users.manage'))
        self.assertFalse(UserService.allowed('Solo lectura', 'license.manage'))
    def test_accounting_role_can_manage_finance_but_not_cases(self):
        self.assertTrue(UserService.allowed('Contabilidad', 'finance.write'))
        self.assertFalse(UserService.allowed('Contabilidad', 'cases.write'))
    def test_module_permissions_are_defined(self):
        self.assertEqual(UserService.permission_for_module('SATJE'), 'cases.read')
        self.assertEqual(UserService.permission_for_module('Usuarios'), 'users.manage')
    def test_unknown_role_denied_by_default(self):
        self.assertFalse(UserService.allowed('Rol desconocido', 'cases.read'))


class FinancialSummaryPermissionTests(unittest.TestCase):
    def test_only_administrator_can_read_global_financial_summary(self):
        self.assertTrue(UserService.allowed('Administrador', 'finance.summary'))
        for role in ('Abogado', 'Asistente', 'Contabilidad', 'Solo lectura', 'Rol desconocido'):
            with self.subTest(role=role):
                self.assertFalse(UserService.allowed(role, 'finance.summary'))

    def test_accounting_role_can_record_transactions_without_global_summary(self):
        self.assertTrue(UserService.allowed('Contabilidad', 'finance.write'))
        self.assertTrue(UserService.allowed('Contabilidad', 'finance.read'))
        self.assertFalse(UserService.allowed('Contabilidad', 'finance.summary'))

    def test_lawyer_can_access_fee_module_but_not_global_summary(self):
        self.assertTrue(UserService.allowed('Abogado', 'finance.read'))
        self.assertFalse(UserService.allowed('Abogado', 'finance.summary'))
