import tempfile
import unittest
import hashlib
import shutil
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from altior import sync_server
from altior.database import Database
from altior.documents import DocumentService
from altior.service import AltiorService
from altior.sync_files import SyncFileTransport

class SyncDocumentDownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.old_db = sync_server.DB_PATH; sync_server.DB_PATH = self.root / "server.sqlite"
        sync_server.initialize(); self.token = "R" * 48
        sync_server.provision_token(self.token, "firm-shared-sync")
        self.api = TestClient(sync_server.app)
        self.db_a = Database(self.root / "a.sqlite"); self.db_b = Database(self.root / "b.sqlite")
        self.firm = "shared-firm-identifier"
        for db in (self.db_a, self.db_b):
            with db.connect() as c:
                c.execute("INSERT INTO firms(id,name,created_at) VALUES(?,?,?)", (self.firm, "Firma compartida", "2026-10-20T00:00:00+00:00"))
        self.docs_a = DocumentService(self.db_a, self.firm, "test-user")
        self.docs_b = DocumentService(self.db_b, self.firm, "test-user")
        def route(req):
            headers = dict(req.headers)
            if req.method == "PUT": r = self.api.put(req.url.path, headers=headers, content=req.content)
            elif req.method == "GET": r = self.api.get(req.url.path, headers=headers)
            else: return httpx.Response(404)
            return httpx.Response(r.status_code, content=r.content, headers=dict(r.headers))
        self.http = httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(route))
        self.transport = SyncFileTransport("http://testserver", self.token, client=self.http)

    def tearDown(self):
        self.http.close(); sync_server.DB_PATH = self.old_db; self.tmp.cleanup()

    def test_download_document_registers_verified_file_on_second_device(self):
        original = self.root / "pleito.pdf"; original.write_bytes(b"documento compartido verificado")
        doc_id = self.docs_a.add_file(str(original), "Documento origen", "Prueba")
        self.transport.upload_document(self.docs_a, doc_id)
        result = self.transport.download_document(self.docs_b, doc_id, title="Documento recibido", category="Prueba", description="Importado desde otro dispositivo")
        self.assertTrue(result["registered_locally"])
        self.assertEqual(result["document_id"], doc_id)
        local = self.docs_b.list_files()
        self.assertEqual(len(local), 1)
        self.assertEqual(local[0]["title"], "Documento recibido")
        self.assertEqual(self.docs_b.verify_file(doc_id)["integrity"], "ok")
        self.assertEqual(self.docs_b.file_path(doc_id).read_bytes(), original.read_bytes())


    def test_upload_publishes_metadata_and_second_device_can_download_from_catalog(self):
        original = self.root / "providencia.pdf"
        original.write_bytes(b"contenido documental con metadata")
        doc_id = self.docs_a.add_file(str(original), "Providencia del caso", "Providencia", description="Resolución para revisar")
        uploaded = self.transport.upload_document(self.docs_a, doc_id)
        self.assertTrue(uploaded["metadata_registered"])
        catalog = self.transport.list_document_metadata()
        self.assertEqual(len(catalog), 1)
        self.assertEqual(catalog[0]["title"], "Providencia del caso")
        self.assertEqual(catalog[0]["category"], "Providencia")
        result = self.transport.download_document_from_metadata(self.docs_b, doc_id)
        self.assertTrue(result["metadata_verified"])
        local = self.docs_b.list_files()
        self.assertEqual(local[0]["description"], "Resolución para revisar")
        self.assertEqual(local[0]["original_name"], "providencia.pdf")
        self.assertEqual(local[0]["mime_type"], "application/octet-stream")
        self.assertEqual(self.docs_b.verify_file(doc_id)["integrity"], "ok")

    def test_metadata_rejected_when_binary_is_missing(self):
        payload = {
            "file_id": "documento_123", "title": "Sin binario", "category": "Prueba",
            "original_name": "prueba.pdf", "description": "", "case_id": None, "client_id": None,
            "mime_type": "application/pdf", "sha256": hashlib.sha256(b"no existe").hexdigest(),
            "size_bytes": len(b"no existe"),
        }
        response = self.api.put("/v1/sync/files/documento_123/metadata",
                                headers={"Authorization": f"Bearer {self.token}"}, json=payload)
        self.assertEqual(response.status_code, 409)
        self.assertIn("Primero debe cargarse", response.text)

    def test_metadata_rejected_when_hash_or_size_does_not_match_binary(self):
        original = self.root / "correcto.pdf"
        original.write_bytes(b"contenido correcto")
        doc_id = self.docs_a.add_file(str(original), "Archivo", "Prueba")
        self.transport.upload(str(original), doc_id)
        payload = {
            "file_id": doc_id, "title": "Archivo", "category": "Prueba", "original_name": "correcto.pdf",
            "description": "", "case_id": None, "client_id": None, "mime_type": "application/pdf",
            "sha256": hashlib.sha256(b"contenido distinto").hexdigest(), "size_bytes": len(b"contenido correcto"),
        }
        response = self.api.put(f"/v1/sync/files/{doc_id}/metadata",
                                headers={"Authorization": f"Bearer {self.token}"}, json=payload)
        self.assertEqual(response.status_code, 409)
        self.assertIn("Hash o tamaño", response.text)

    def test_document_metadata_is_isolated_by_firm(self):
        original = self.root / "confidencial.txt"
        original.write_text("contenido confidencial", encoding="utf-8")
        doc_id = self.docs_a.add_file(str(original), "Documento privado", "Otro")
        self.transport.upload_document(self.docs_a, doc_id)
        other_token = "S" * 48
        sync_server.provision_token(other_token, "another-firm")
        other_http = httpx.Client(base_url="http://testserver", transport=self.http._transport)
        other_transport = SyncFileTransport("http://testserver", other_token, client=other_http)
        try:
            self.assertEqual(other_transport.list_document_metadata(), [])
            with self.assertRaises(Exception):
                other_transport.download_document_from_metadata(self.docs_b, doc_id)
        finally:
            other_http.close()

    def test_download_does_not_replace_existing_document(self):
        original = self.root / "pleito.txt"; original.write_text("contenido", encoding="utf-8")
        doc_id = self.docs_a.add_file(str(original), "Origen", "Prueba")
        self.transport.upload_document(self.docs_a, doc_id)
        stored = self.docs_b.storage / "existing_copy.txt"
        shutil.copy2(original, stored)
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        with self.db_b.connect() as c:
            c.execute("INSERT INTO case_documents(id,firm_id,title,category,original_name,stored_name,sha256,mime_type,description) VALUES(?,?,?,?,?,?,?,?,?)",
                      (doc_id, self.firm, "Documento ya existente", "Prueba", "pleito.txt", stored.name, digest, "application/octet-stream", ""))
        with self.assertRaises(ValueError):
            self.transport.download_document(self.docs_b, doc_id, title="Reemplazo", category="Prueba")
        self.assertEqual(self.docs_b.list_files()[0]["title"], "Documento ya existente")
        self.assertEqual(stored.read_text(encoding="utf-8"), "contenido")

if __name__ == "__main__": unittest.main()
