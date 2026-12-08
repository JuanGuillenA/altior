import tempfile
import unittest
from pathlib import Path

from altior.database import Database
from altior.service import AltiorService
from altior.templates import TemplateService
from altior.authorities import AuthorityCatalogService
from altior.settings import SettingsService
from altior.integrations import IntegrationService
from altior.sync_reconcile import SyncReconciler


class ServiceAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / 'test.db')
        self.base = AltiorService(self.db, 'unused')
        self.firm = self.base.create_firm('Firma de pruebas')
        self.templates = TemplateService(self.db, self.firm, 'user-a')
        self.authorities = AuthorityCatalogService(self.db, self.firm, 'user-a')
        self.settings = SettingsService(self.db, self.firm, 'user-a')
        self.integrations = IntegrationService(self.db, self.firm, 'user-a')
        self.reconciler = SyncReconciler(self.db, self.firm, 'user-a')

    def tearDown(self):
        self.tmp.cleanup()

    def test_protected_template_write_fails_closed_without_session(self):
        self.templates.session_required = True
        with self.assertRaises(PermissionError):
            self.templates.create('Plantilla privada', 'Contenido')

    def test_read_only_role_cannot_create_template(self):
        self.templates.session_required = True
        self.templates.role = 'Solo lectura'
        with self.assertRaises(PermissionError):
            self.templates.create('Plantilla privada', 'Contenido')

    def test_assistant_can_read_but_cannot_change_authority_catalog(self):
        self.authorities.session_required = True
        self.authorities.role = 'Asistente'
        self.assertTrue(self.authorities.list())
        with self.assertRaises(PermissionError):
            self.authorities.upsert('Autoridad no autorizada')

    def test_lawyer_cannot_change_firm_configuration(self):
        self.settings.session_required = True
        self.settings.role = 'Abogado'
        with self.assertRaises(PermissionError):
            self.settings.update({'firm_name': 'Nombre no autorizado'})

    def test_integration_configuration_fails_closed_without_session(self):
        self.integrations.session_required = True
        with self.assertRaises(PermissionError):
            self.integrations.configure('satje', notes='no autorizado')

    def test_lawyer_can_read_integration_but_cannot_configure_it(self):
        self.integrations.session_required = True
        self.integrations.role = 'Abogado'
        self.assertTrue(self.integrations.get('satje'))
        with self.assertRaises(PermissionError):
            self.integrations.configure('satje', notes='no autorizado')

    def test_read_only_role_cannot_apply_remote_sync_event(self):
        self.reconciler.session_required = True
        self.reconciler.role = 'Solo lectura'
        with self.assertRaises(PermissionError):
            self.reconciler.apply_reviewed('event-no-existente')

    def test_read_only_role_can_list_but_not_resolve_sync_conflicts(self):
        self.reconciler.session_required = True
        self.reconciler.role = 'Solo lectura'
        self.assertEqual(self.reconciler.list_conflicts(), [])
        with self.assertRaises(PermissionError):
            self.reconciler.resolve_conflict('conflict-no-existente', 'local', 'Justificación de prueba')

    def test_administrator_can_create_template_after_session(self):
        self.templates.session_required = True
        self.templates.role = 'Administrador'
        ident = self.templates.create('Plantilla permitida', 'Contenido')
        self.assertEqual(self.templates.get(ident)['title'], 'Plantilla permitida')


if __name__ == '__main__':
    unittest.main()
