import hashlib
import tempfile
import unittest
from pathlib import Path
import httpx
from fastapi.testclient import TestClient
from altior import sync_server
from altior.sync_files import SyncFileError, SyncFileTransport

class SyncFileClientTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_db = sync_server.DB_PATH
        sync_server.DB_PATH = self.root / "server.sqlite"
        sync_server.initialize()
        self.token = "F" * 48
        sync_server.provision_token(self.token, "firm-files-test")
        self.api = TestClient(sync_server.app)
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
        sync_server.DB_PATH = self.old_db
        self.tmp.cleanup()

    def test_upload_and_verified_atomic_download(self):
        source = self.root / "original.pdf"
        source.write_bytes(b"%PDF-1.7\ntexto legal de prueba")
        sent = self.transport.upload(source, "doc_000001", content_type="application/pdf")
        self.assertEqual(sent["status"], "almacenado")
        dest = self.root / "downloads" / "documento.pdf"
        got = self.transport.download("doc_000001", dest)
        self.assertEqual(got["integrity"], "ok")
        self.assertEqual(dest.read_bytes(), source.read_bytes())
        self.assertEqual(got["sha256"], hashlib.sha256(source.read_bytes()).hexdigest())

    def test_upload_is_idempotent(self):
        source = self.root / "file.bin"
        source.write_bytes(b"contenido")
        self.assertEqual(self.transport.upload(source, "doc_000002")["status"], "almacenado")
        self.assertEqual(self.transport.upload(source, "doc_000002")["status"], "duplicado_idempotente")

    def test_download_will_not_overwrite_without_explicit_opt_in(self):
        source = self.root / "file.bin"
        source.write_bytes(b"contenido")
        self.transport.upload(source, "doc_000003")
        dest = self.root / "already.bin"
        dest.write_bytes(b"preservar")
        with self.assertRaises(FileExistsError):
            self.transport.download("doc_000003", dest)
        self.assertEqual(dest.read_bytes(), b"preservar")

    def test_invalid_remote_id_is_rejected_before_request(self):
        with self.assertRaises(ValueError):
            self.transport.download("../escape", self.root / "bad")

    def test_http_public_host_is_rejected(self):
        with self.assertRaises(ValueError):
            SyncFileTransport("http://example.com", self.token)

if __name__ == "__main__":
    unittest.main()
