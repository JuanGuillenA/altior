import tempfile
import unittest
from pathlib import Path

from altior.database import Database
from altior.service import AltiorService


class AltiorServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "test.db")
        self.svc = AltiorService(self.db, "unused")
        self.firm_id = self.svc.create_firm("Estudio de prueba")
        self.svc = AltiorService(self.db, self.firm_id, actor_id="tester")
        self.client_id = self.svc.create_client("Cliente Uno")

    def tearDown(self):
        self.tmp.cleanup()

    def test_annual_code_format_and_sequence(self):
        first = self.svc.create_case(self.client_id, "Civil", year=2026)
        second = self.svc.create_case(self.client_id, "Laboral", year=2026)
        other_year = self.svc.create_case(self.client_id, "Mercantil", year=2027)
        self.assertEqual(first["case_code"], "ALT-2026-0001")
        self.assertEqual(second["case_code"], "ALT-2026-0002")
        self.assertEqual(other_year["case_code"], "ALT-2027-0001")

    def test_update_preserves_identity_and_code(self):
        case = self.svc.create_case(self.client_id, "Civil", year=2026)
        self.svc.update_case(case["id"], matter="Civil actualizado", status="En trámite")
        row = self.svc.get_case(case["id"])
        self.assertEqual(row["case_code"], case["case_code"])
        self.assertEqual(row["matter"], "Civil actualizado")
        self.assertEqual(row["status"], "En trámite")

    def test_archive_restore_keeps_record_and_history(self):
        case = self.svc.create_case(self.client_id, "Civil", year=2026)
        self.svc.archive_case(case["id"])
        self.assertEqual(self.svc.list_cases(), [])
        self.assertEqual(self.svc.get_case(case["id"])["status"], "Archivado")
        self.svc.restore_case(case["id"])
        self.assertEqual(len(self.svc.list_cases()), 1)
        self.assertEqual([e["action"] for e in self.svc.history(case["id"])], ["create", "archive", "restore"])

    def test_firm_isolation(self):
        case = self.svc.create_case(self.client_id, "Civil", year=2026)
        other_firm_id = self.svc.create_firm("Otra firma")
        other = AltiorService(self.db, other_firm_id)
        self.assertIsNone(other.get_case(case["id"]))
        self.assertEqual(other.list_cases(), [])
        with self.assertRaises(ValueError):
            other.create_case(self.client_id, "No debe permitirlo", year=2026)

    def test_reject_empty_matter(self):
        with self.assertRaises(ValueError):
            self.svc.create_case(self.client_id, "   ", year=2026)


if __name__ == "__main__":
    unittest.main()
