import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from altior.database import Database
from altior.service import AltiorService
from altior.sync import SyncService
from altior.sync_transport import SyncTransportClient, canonical_json
from altior import sync_server


class SyncEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.original_db_path = sync_server.DB_PATH
        sync_server.DB_PATH = self.root / "server.sqlite"
        sync_server.initialize()
        self.firm_id = "firm-e2e-test"
        self.token = "T" * 48
        sync_server.provision_token(self.token, self.firm_id)
        self.api = TestClient(sync_server.app)

        self.db_a = Database(self.root / "device-a.sqlite")
        self.db_b = Database(self.root / "device-b.sqlite")
        # Create a stable shared test tenant ID in each isolated device database.
        for db in (self.db_a, self.db_b):
            with db.connect() as c:
                c.execute(
                    "INSERT INTO firms(id,name,created_at) VALUES(?,?,?)",
                    (self.firm_id, "Firma de prueba", "2026-10-20T00:00:00+00:00"),
                )
        self.service_a = AltiorService(self.db_a, self.firm_id)
        self.sync_a = SyncService(self.db_a, self.firm_id)
        self.sync_b = SyncService(self.db_b, self.firm_id)

    def tearDown(self):
        sync_server.DB_PATH = self.original_db_path
        self.tmp.cleanup()

    def client_for(self, db, sync):
        def route(req):
            headers = dict(req.headers)
            if req.url.path == "/v1/sync/events" and req.method == "POST":
                response = self.api.post(req.url.path, headers=headers, content=req.content)
            elif req.url.path == "/v1/sync/events" and req.method == "GET":
                response = self.api.get(req.url.path, headers=headers, params=dict(req.url.params))
            else:
                return httpx.Response(404)
            return httpx.Response(response.status_code, json=response.json())
        http_client = httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(route))
        return SyncTransportClient(db, sync, "http://testserver", self.token, client=http_client)

    def test_client_event_moves_from_outbox_to_server_and_second_device_inbox(self):
        client_id = self.service_a.create_client("Cliente de integración")
        client_a = self.client_for(self.db_a, self.sync_a)
        client_b = self.client_for(self.db_b, self.sync_b)
        try:
            sent = client_a.push_pending()
            self.assertEqual(sent["accepted"], 1)
            with self.root.joinpath("server.sqlite").open("rb"):
                pass
            pulled = client_b.pull_inbox()
            self.assertEqual(pulled["stored_new"], 1)
            inbox = client_b.list_inbox()
            self.assertEqual(len(inbox), 1)
            self.assertEqual(inbox[0]["entity_type"], "client")
            self.assertEqual(inbox[0]["payload"]["id"], client_id)
            self.assertEqual(inbox[0]["status"], "Pendiente de revisión")
        finally:
            client_a.close()
            client_b.close()

    def test_retries_are_idempotent(self):
        self.service_a.create_client("Cliente reintento")
        client = self.client_for(self.db_a, self.sync_a)
        try:
            first = client.push_pending()
            self.assertEqual(first["accepted"], 1)
            # The event is already acknowledged locally; a second call has nothing to send.
            second = client.push_pending()
            self.assertEqual(second["sent"], 0)
            # Direct duplicate of the exact event is accepted idempotently by the API.
            with sync_server._connect() as c:
                row = c.execute("SELECT * FROM sync_events WHERE firm_id=? ORDER BY created_at,event_id LIMIT 1", (self.firm_id,)).fetchone()
            event = dict(row)
            payload = json.loads(event["payload_json"])
            body = {"events": [{
                "event_id": event["event_id"], "entity_type": event["entity_type"],
                "entity_id": event["entity_id"], "operation": event["operation"],
                "payload": payload, "payload_sha256": event["payload_sha256"],
                "created_at": event["created_at"],
            }]}
            response = self.api.post("/v1/sync/events", headers={"Authorization": "Bearer " + self.token}, json=body)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["results"][0]["status"], "duplicado_idempotente")
        finally:
            client.close()

    def test_file_transfer_is_integrity_checked_and_idempotent(self):
        content = b"documento de prueba\x00contenido"
        digest = hashlib.sha256(content).hexdigest()
        headers = {
            "Authorization": "Bearer " + self.token,
            "X-Content-SHA256": digest,
            "X-Content-Type": "application/pdf",
        }
        put = self.api.put("/v1/sync/files/documento_001", headers=headers, content=content)
        self.assertEqual(put.status_code, 200)
        self.assertEqual(put.json()["status"], "almacenado")
        retry = self.api.put("/v1/sync/files/documento_001", headers=headers, content=content)
        self.assertEqual(retry.json()["status"], "duplicado_idempotente")
        download = self.api.get("/v1/sync/files/documento_001", headers={"Authorization": "Bearer " + self.token})
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.content, content)
        self.assertEqual(download.headers["x-content-sha256"], digest)

    def test_file_cannot_be_downloaded_by_another_firm(self):
        other_token = "O" * 48
        sync_server.provision_token(other_token, "another-firm")
        content = b"confidential test"
        headers = {"Authorization": "Bearer " + self.token,
                   "X-Content-SHA256": hashlib.sha256(content).hexdigest()}
        self.assertEqual(self.api.put("/v1/sync/files/private_001", headers=headers, content=content).status_code, 200)
        response = self.api.get("/v1/sync/files/private_001", headers={"Authorization": "Bearer " + other_token})
        self.assertEqual(response.status_code, 404)

    def test_file_rejects_bad_hash_and_path_like_id(self):
        headers = {"Authorization": "Bearer " + self.token, "X-Content-SHA256": "0" * 64}
        bad_hash = self.api.put("/v1/sync/files/documento_002", headers=headers, content=b"contenido")
        self.assertEqual(bad_hash.status_code, 400)
        good_hash = hashlib.sha256(b"contenido").hexdigest()
        headers["X-Content-SHA256"] = good_hash
        bad_id = self.api.put("/v1/sync/files/../escape", headers=headers, content=b"contenido")
        self.assertIn(bad_id.status_code, (400, 404))

    def test_file_upload_rejects_oversized_body(self):
        content = b"x" * (sync_server.MAX_SYNC_FILE_BYTES + 1)
        headers = {
            "Authorization": "Bearer " + self.token,
            "X-Content-SHA256": hashlib.sha256(content).hexdigest(),
            "X-Content-Type": "application/octet-stream",
        }
        response = self.api.put("/v1/sync/files/oversized_001", headers=headers, content=content)
        self.assertEqual(response.status_code, 413)
        with sync_server._connect() as c:
            count = c.execute("SELECT COUNT(*) FROM sync_files WHERE firm_id=?", (self.firm_id,)).fetchone()[0]
        self.assertEqual(count, 0)

    def test_invalid_token_cannot_read_events(self):
        response = self.api.get("/v1/sync/events", headers={"Authorization": "Bearer " + "X" * 48})
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
