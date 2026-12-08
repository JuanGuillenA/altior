"""Regression tests: application-mode services must deny operations without a session."""
import tempfile
import unittest
from pathlib import Path

from altior.database import Database
from altior.service import AltiorService
from altior.documents import DocumentService
from altior.email import EmailService
from altior.whatsapp import WhatsAppService


class SessionFailClosedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "altior.sqlite3")
        bootstrap = AltiorService(self.db, "unused")
        self.firm_id = bootstrap.create_firm("Firma ficticia")
        self.services = [
            AltiorService(self.db, self.firm_id),
            DocumentService(self.db, self.firm_id),
            EmailService(self.db, self.firm_id),
            WhatsAppService(self.db, self.firm_id),
        ]
        for service in self.services:
            service.session_required = True

    def tearDown(self):
        self.tmp.cleanup()

    def test_main_service_denies_without_session(self):
        with self.assertRaisesRegex(PermissionError, "sesión autenticada"):
            self.services[0].list_clients()

    def test_document_service_denies_without_session(self):
        with self.assertRaisesRegex(PermissionError, "sesión autenticada"):
            self.services[1].list_files()

    def test_email_service_denies_without_session(self):
        with self.assertRaisesRegex(PermissionError, "sesión autenticada"):
            self.services[2].list_messages()

    def test_whatsapp_service_denies_without_session(self):
        with self.assertRaisesRegex(PermissionError, "sesión autenticada"):
            self.services[3].list_messages()

    def test_legacy_isolated_service_mode_remains_available_for_tests(self):
        service = AltiorService(self.db, self.firm_id)
        self.assertEqual(service.list_clients(), [])


if __name__ == "__main__":
    unittest.main()
