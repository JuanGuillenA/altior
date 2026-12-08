"""Adaptador experimental de transporte para la cola local de ALTIOR.
No aplica automáticamente datos remotos a entidades jurídicas: primero los guarda
como elementos entrantes pendientes de revisión para evitar sobrescrituras silenciosas.
"""
from __future__ import annotations
import hashlib, json
from urllib.parse import urlparse
import httpx
from .sync import SyncService
from .database import Database


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class SyncTransportError(RuntimeError):
    pass


class SyncTransportClient:
    def __init__(self, db: Database, sync: SyncService, base_url: str, token: str, *, timeout: float = 15.0, client: httpx.Client | None = None):
        parsed = urlparse(base_url)
        local_hosts = {"localhost", "127.0.0.1", "::1", "testserver"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in local_hosts):
            raise ValueError("La sincronización requiere HTTPS; HTTP solo se permite en pruebas locales.")
        if not parsed.netloc or not token or len(token.strip()) < 32:
            raise ValueError("URL y token de sincronización válidos son obligatorios.")
        self.db, self.sync, self.base_url, self.token = db, sync, base_url.rstrip("/"), token.strip()
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout)
        self._owns_client = client is None
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS sync_inbox(
              firm_id TEXT NOT NULL REFERENCES firms(id), event_id TEXT NOT NULL,
              entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, operation TEXT NOT NULL,
              payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
              received_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              status TEXT NOT NULL DEFAULT 'Pendiente de revisión'
                CHECK(status IN ('Pendiente de revisión','Revisado','Aplicado','Rechazado')),
              PRIMARY KEY(firm_id,event_id));
            CREATE TABLE IF NOT EXISTS sync_cursors(
              firm_id TEXT PRIMARY KEY REFERENCES firms(id), created_at TEXT NOT NULL DEFAULT '', event_id TEXT NOT NULL DEFAULT '');
            ''')

    def close(self):
        if self._owns_client:
            self._client.close()

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}

    def push_pending(self, limit: int = 100) -> dict:
        batch = self.sync.build_transport_batch(limit)
        if not batch:
            return {"sent": 0, "accepted": 0, "rejected": 0, "results": []}
        events = []
        for item in batch:
            payload = item.get("payload")
            if payload is None:
                payload = {"_tombstone": True, "entity_id": item["entity_id"]}
            raw = canonical_json(payload).encode("utf-8")
            events.append({"event_id": item["event_id"], "entity_type": item["entity_type"],
                           "entity_id": item["entity_id"], "operation": item["operation"],
                           "payload": payload, "payload_sha256": hashlib.sha256(raw).hexdigest(),
                           "created_at": item["created_at"]})
            self.sync.mark_result(item["event_id"], "En proceso")
        try:
            response = self._client.post(self.base_url + "/v1/sync/events", headers=self._headers(), json={"events": events})
            response.raise_for_status()
            body = response.json()
            if str(body.get("firm_id", "")) != self.sync.firm_id:
                raise SyncTransportError("La firma devuelta por el servidor no coincide con la sesión local.")
        except (httpx.HTTPError, ValueError) as exc:
            for item in batch:
                try: self.sync.mark_result(item["event_id"], "Error", error=str(exc))
                except ValueError: pass
            raise SyncTransportError(f"No se pudo completar el envío; los eventos permanecen recuperables: {exc}") from exc
        mapped = []
        for result in body.get("results", []):
            remote_status = result.get("status")
            status = "Sincronizado" if remote_status in ("aceptado", "duplicado_idempotente") else ("Conflicto" if remote_status == "conflicto_idempotencia" else "Error")
            mapped.append({"event_id": result.get("event_id", ""), "status": status,
                           "error": "" if status == "Sincronizado" else str(result.get("reason", remote_status))})
        received_ids = {str(x.get("event_id", "")) for x in body.get("results", []) if isinstance(x, dict)}
        for item in batch:
            if item["event_id"] not in received_ids:
                try: self.sync.mark_result(item["event_id"], "Error", error="El servidor no devolvió confirmación para este evento.")
                except ValueError: pass
        ack = self.sync.acknowledge_remote(mapped)
        return {"sent": len(events), **ack, "results": body.get("results", [])}

    def pull_inbox(self, limit: int = 100) -> dict:
        if not 1 <= limit <= 200:
            raise ValueError("El límite debe estar entre 1 y 200.")
        with self.db.connect() as c:
            cur = c.execute("SELECT created_at,event_id FROM sync_cursors WHERE firm_id=?", (self.sync.firm_id,)).fetchone()
            after_created = cur["created_at"] if cur else ""
            after_id = cur["event_id"] if cur else ""
        try:
            response = self._client.get(self.base_url + "/v1/sync/events", headers=self._headers(),
                                        params={"after": after_created, "after_event_id": after_id, "limit": limit})
            response.raise_for_status(); body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SyncTransportError(f"No se pudieron descargar eventos: {exc}") from exc
        inserted = 0
        events = body.get("events", [])
        with self.db.connect() as c:
            for ev in events:
                payload = ev.get("payload", {})
                digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
                if digest != str(ev.get("payload_sha256", "")).lower():
                    continue
                before = c.total_changes
                c.execute("INSERT OR IGNORE INTO sync_inbox(firm_id,event_id,entity_type,entity_id,operation,payload_json,payload_sha256,created_at) VALUES(?,?,?,?,?,?,?,?)",
                          (self.sync.firm_id, ev["event_id"], ev["entity_type"], ev["entity_id"], ev["operation"], canonical_json(payload), digest, ev["created_at"]))
                inserted += int(c.total_changes > before)
            if events:
                last = max(events, key=lambda x: (x.get("created_at", ""), x.get("event_id", "")))
                c.execute("INSERT INTO sync_cursors(firm_id,created_at,event_id) VALUES(?,?,?) ON CONFLICT(firm_id) DO UPDATE SET created_at=excluded.created_at,event_id=excluded.event_id",
                          (self.sync.firm_id, last.get("created_at", ""), last.get("event_id", "")))
        return {"received": len(events), "stored_new": inserted, "pending_review": True}

    def list_inbox(self, status: str = "Pendiente de revisión", limit: int = 500) -> list[dict]:
        if not 1 <= limit <= 5000: raise ValueError("El límite debe estar entre 1 y 5000.")
        with self.db.connect() as c:
            rows = c.execute("SELECT * FROM sync_inbox WHERE firm_id=? AND status=? ORDER BY created_at,event_id LIMIT ?",
                             (self.sync.firm_id, status, limit)).fetchall()
            result = [dict(r) for r in rows]
        for item in result:
            item["payload"] = json.loads(item.pop("payload_json"))
        return result

    def mark_inbox_reviewed(self, event_id: str, status: str, note: str) -> None:
        if status not in ("Revisado", "Rechazado") or not note.strip():
            raise ValueError("Indica Revisado o Rechazado y registra una justificación.")
        with self.db.connect() as c:
            cur = c.execute("UPDATE sync_inbox SET status=? WHERE firm_id=? AND event_id=? AND status='Pendiente de revisión'",
                            (status, self.sync.firm_id, event_id))
            if cur.rowcount != 1:
                raise ValueError("Evento entrante no encontrado o ya revisado.")
            # La justificación se conserva en auditoría de sincronización, sin aplicar cambios automáticamente.
            c.execute("CREATE TABLE IF NOT EXISTS sync_inbox_review_audit(firm_id TEXT NOT NULL,event_id TEXT NOT NULL,status TEXT NOT NULL,note TEXT NOT NULL,reviewed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))) ")
            c.execute("INSERT INTO sync_inbox_review_audit(firm_id,event_id,status,note) VALUES(?,?,?,?)", (self.sync.firm_id,event_id,status,note.strip()[:1000]))
