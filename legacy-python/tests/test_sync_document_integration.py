import hashlib
import tempfile
import unittest
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from altior import sync_server
from altior.database import Database
from altior.documents import DocumentService
from altior.service import AltiorService
from altior.sync_files import SyncFileError, SyncFileTransport

class SyncDocumentIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_db = sync_server.DB_PATH
        sync_server.DB_PATH = self.root / "server.sqlite"
        sync_server.initialize()
        self.token = "D" * 48
        sync_server.provision_token(self.token, "firm-document-sync")
        self.api = TestClient(sync_server.app)
        self.db = Database(self.root / "device.sqlite")
        service = AltiorService(self.db, "unused")
        self.firm = service.create_firm("Firma documental")
        self.service = AltiorService(self.db, self.firm, "test-user")
        self.client_id = self.service.create_client("Cliente de prueba")
        self.case_id = self.service.create_case(self.client_id, "Expediente de prueba")["id"]
        self.docs = DocumentService(self.db, self.firm, "test-user")
        def route(req):
            headers = dict(req.headers)
            if req.method == "PUT" and req.url.path.startswith("/v1/sync/files/"):
                r = self.api.put(req.url.path, headers=headers, content=req.content)
            elif req.method == "GET" and req.url.path.startswith("/v1/sync/files/"):
                r = self.api.get(req.url.path, headers=headers)
            else:
                return httpx.Response(404)
            return httpx.Response(r.status_code, content=r.content, headers=dict(r.headers))
        self.http = httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(route))
        self.transport = SyncFileTransport("http://testserver", self.token, client=self.http)

    def tearDown(self):
        self.http.close()
        self.docs.close()
        sync_server.DB_PATH = self.old_db
        self.tmp.cleanup()

    def test_upload_document_uses_managed_file_and_document_id(self):
        original = self.root / "documento.pdf"
        original.write_bytes(b"contenido juridico de prueba")
        doc_id = self.docs.add_file(str(original), "Documento", "Prueba", case_id=self.case_id, client_id=self.client_id)
        result = self.transport.upload_document(self.docs, doc_id)
        self.assertEqual(result["document_id"], doc_id)
        self.assertEqual(result["status"], "almacenado")
        remote = self.api.get(f"/v1/sync/files/{doc_id}", headers={"Authorization": "Bearer " + self.token})
        self.assertEqual(remote.content, self.docs.file_path(doc_id).read_bytes())

    def test_modified_local_document_is_not_uploaded(self):
        original = self.root / "documento.txt"
        original.write_text("original", encoding="utf-8")
        doc_id = self.docs.add_file(str(original), "Documento", "Prueba", case_id=self.case_id, client_id=self.client_id)
        with self.db.connect() as connection:
            row = connection.execute("SELECT stored_name FROM case_documents WHERE firm_id=? AND id=?", (self.firm, doc_id)).fetchone()
        stored = self.docs.storage / row["stored_name"]
        blob = bytearray(stored.read_bytes()); blob[-1] ^= 1; stored.write_bytes(blob)
        with self.assertRaises(SyncFileError):
            self.transport.upload_document(self.docs, doc_id)
        self.assertEqual(self.api.get(f"/v1/sync/files/{doc_id}", headers={"Authorization": "Bearer " + self.token}).status_code, 404)

if __name__ == "__main__":
    unittest.main()
