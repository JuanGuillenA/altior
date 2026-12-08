"""API experimental de sincronización ALTIOR; no usar con datos reales sin hardening."""
from __future__ import annotations
import hashlib, hmac, json, os, sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import FastAPI, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

DB_PATH = Path(os.environ.get("ALTIOR_SYNC_DB", "./altior_sync_server.db"))
# Tokens de desarrollo mapeados a firma: ALTIOR_SYNC_TOKENS='{"token-largo":"firma-uuid"}'
def _tokens() -> dict[str, str]:
    try:
        value = json.loads(os.environ.get("ALTIOR_SYNC_TOKENS", "{}"))
        return value if isinstance(value, dict) else {}
    except json.JSONDecodeError:
        return {}

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

@contextmanager
def _connect():
    """Conexión SQLite con cierre garantizado y rollback ante excepción."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10, isolation_level="DEFERRED")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=10000")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def initialize():
    with _connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS sync_events(
          firm_id TEXT NOT NULL, event_id TEXT NOT NULL, entity_type TEXT NOT NULL,
          entity_id TEXT NOT NULL, operation TEXT NOT NULL CHECK(operation IN ('INSERT','UPDATE','DELETE')),
          payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
          PRIMARY KEY(firm_id,event_id));
        CREATE INDEX IF NOT EXISTS idx_sync_events_firm_created ON sync_events(firm_id,created_at,event_id);
        CREATE TABLE IF NOT EXISTS sync_api_tokens(
          token_hash TEXT PRIMARY KEY, firm_id TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
          expires_at TEXT, created_at TEXT NOT NULL, revoked_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_sync_api_tokens_firm ON sync_api_tokens(firm_id,active);
        CREATE TABLE IF NOT EXISTS sync_files(
          firm_id TEXT NOT NULL, file_id TEXT NOT NULL, content BLOB NOT NULL,
          content_sha256 TEXT NOT NULL, content_type TEXT NOT NULL,
          size_bytes INTEGER NOT NULL, created_at TEXT NOT NULL,
          PRIMARY KEY(firm_id,file_id));
        CREATE INDEX IF NOT EXISTS idx_sync_files_firm_created ON sync_files(firm_id,created_at);
        CREATE TABLE IF NOT EXISTS sync_file_metadata(
          firm_id TEXT NOT NULL, file_id TEXT NOT NULL, title TEXT NOT NULL,
          category TEXT NOT NULL, original_name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
          case_id TEXT, client_id TEXT, mime_type TEXT NOT NULL, sha256 TEXT NOT NULL,
          size_bytes INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          PRIMARY KEY(firm_id,file_id),
          FOREIGN KEY(firm_id,file_id) REFERENCES sync_files(firm_id,file_id) ON DELETE CASCADE);
        CREATE INDEX IF NOT EXISTS idx_sync_file_metadata_firm_updated ON sync_file_metadata(firm_id,updated_at,file_id);
        ''')

    # Desarrollo: importa los tokens del entorno guardando solo su hash.
    # INSERT OR IGNORE evita reactivar automáticamente un token revocado al reiniciar.
    with _connect() as c:
        for raw_token, firm_id in _tokens().items():
            if isinstance(raw_token, str) and len(raw_token) >= 32 and isinstance(firm_id, str) and firm_id:
                digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
                c.execute("INSERT OR IGNORE INTO sync_api_tokens(token_hash,firm_id,active,created_at) VALUES(?,?,1,?)", (digest, firm_id, _now()))

def provision_token(raw_token: str, firm_id: str, expires_at: str | None = None) -> None:
    """Provisiona un token por un canal administrativo confiable; guarda solo su hash."""
    if not isinstance(raw_token, str) or len(raw_token) < 32:
        raise ValueError("El token debe tener al menos 32 caracteres.")
    if not isinstance(firm_id, str) or not firm_id.strip():
        raise ValueError("firm_id es obligatorio.")
    if expires_at:
        parsed = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("La expiración debe incluir zona horaria.")
    digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    with _connect() as c:
        c.execute("INSERT INTO sync_api_tokens(token_hash,firm_id,active,expires_at,created_at,revoked_at) VALUES(?,?,1,?,?,NULL) ON CONFLICT(token_hash) DO UPDATE SET firm_id=excluded.firm_id,active=1,expires_at=excluded.expires_at,created_at=excluded.created_at,revoked_at=NULL", (digest, firm_id, expires_at, _now()))

def revoke_token(raw_token: str) -> bool:
    """Revoca un token por su hash, sin guardar el secreto en claro."""
    if not isinstance(raw_token, str) or not raw_token:
        return False
    digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    with _connect() as c:
        cur = c.execute("UPDATE sync_api_tokens SET active=0,revoked_at=? WHERE token_hash=? AND active=1", (_now(), digest))
        return cur.rowcount == 1

class SyncEvent(BaseModel):
    event_id: str = Field(min_length=8, max_length=100)
    entity_type: str = Field(min_length=1, max_length=80)
    entity_id: str = Field(min_length=1, max_length=150)
    operation: str
    payload: dict[str, Any] = Field(default_factory=dict)
    payload_sha256: str = Field(min_length=64, max_length=64)
    created_at: str = Field(min_length=10, max_length=50)

class EventBatch(BaseModel):
    events: list[SyncEvent] = Field(min_length=1, max_length=200)


class SyncFileMetadata(BaseModel):
    file_id: str = Field(min_length=8, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")
    title: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=80)
    original_name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=4000)
    case_id: str | None = Field(default=None, max_length=150)
    client_id: str | None = Field(default=None, max_length=150)
    mime_type: str = Field(default="application/octet-stream", max_length=120)
    sha256: str = Field(min_length=64, max_length=64, pattern=r"^[0-9a-fA-F]{64}$")
    size_bytes: int = Field(gt=0, le=10_000_000)

SUPPORTED_ENTITY_TYPES = {"client", "case", "agenda_item"}
MAX_EVENT_PAYLOAD_BYTES = 1_000_000
MAX_BATCH_PAYLOAD_BYTES = 10_000_000
MAX_SYNC_FILE_BYTES = 10_000_000

app = FastAPI(title="ALTIOR Sync API (experimental)", version="0.44.0")

@app.on_event("startup")
def _startup_initialize():
    initialize()

def _firm(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Se requiere token Bearer")
    token = authorization[7:].strip()
    if len(token) < 32:
        raise HTTPException(401, "Credencial no válida")
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect() as c:
        row = c.execute("SELECT firm_id,active,expires_at FROM sync_api_tokens WHERE token_hash=?", (digest,)).fetchone()
    if not row or not row["active"]:
        raise HTTPException(401, "Credencial no válida")
    if row["expires_at"]:
        try:
            expires = datetime.fromisoformat(row["expires_at"].replace("Z", "+00:00"))
            if expires.tzinfo is None or expires.utcoffset() is None or expires <= datetime.now(timezone.utc):
                raise HTTPException(401, "Credencial expirada o no válida")
        except ValueError:
            raise HTTPException(401, "Credencial expirada o no válida")
    return str(row["firm_id"])

@app.get("/health")
def health():
    return {"status": "ok", "service": "altior-sync-experimental", "production_ready": False}

@app.post("/v1/sync/events")
def push_events(batch: EventBatch, authorization: str | None = Header(default=None)):
    firm_id = _firm(authorization)
    # Bound aggregate canonical payload size to prevent a valid-count batch from
    # carrying an unexpectedly large amount of data. Each event is also bounded below.
    aggregate_bytes = 0
    for event in batch.events:
        try:
            canonical = json.dumps(event.payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        except (TypeError, ValueError):
            raise HTTPException(422, "Contenido del evento no serializable")
        aggregate_bytes += len(canonical.encode("utf-8"))
        if aggregate_bytes > MAX_BATCH_PAYLOAD_BYTES:
            raise HTTPException(413, "El lote supera el límite total de 10 MB")
    results = []
    with _connect() as c:
        # Serialize the idempotency check + insert across concurrent requests.
        # This is a single atomic transaction for the batch.
        c.execute("BEGIN IMMEDIATE")
        for event in batch.events:
            if event.operation not in {"INSERT", "UPDATE", "DELETE"}:
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "operación no válida"}); continue
            if event.entity_type not in SUPPORTED_ENTITY_TYPES:
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "tipo de entidad no soportado por el adaptador seguro"}); continue
            if event.payload.get("id") is not None and str(event.payload.get("id")) != event.entity_id:
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "el id del contenido no coincide con entity_id"}); continue
            try:
                parsed_created = datetime.fromisoformat(event.created_at.replace("Z", "+00:00"))
                if parsed_created.tzinfo is None or parsed_created.utcoffset() is None:
                    raise ValueError("timestamp must include timezone")
            except (ValueError, TypeError):
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "fecha de evento no válida o sin zona horaria"}); continue
            payload_json = json.dumps(event.payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            if len(payload_json.encode("utf-8")) > MAX_EVENT_PAYLOAD_BYTES:
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "contenido supera el límite de 1 MB"}); continue
            digest = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
            if digest != event.payload_sha256.lower():
                results.append({"event_id": event.event_id, "status": "rechazado", "reason": "hash de contenido incorrecto"}); continue
            prior = c.execute("SELECT payload_sha256 FROM sync_events WHERE firm_id=? AND event_id=?", (firm_id, event.event_id)).fetchone()
            if prior:
                if prior["payload_sha256"] == digest:
                    results.append({"event_id": event.event_id, "status": "duplicado_idempotente"})
                else:
                    results.append({"event_id": event.event_id, "status": "conflicto_idempotencia"})
                continue
            c.execute("INSERT INTO sync_events(firm_id,event_id,entity_type,entity_id,operation,payload_json,payload_sha256,created_at) VALUES(?,?,?,?,?,?,?,?)",
                      (firm_id, event.event_id, event.entity_type, event.entity_id, event.operation, payload_json, digest, _now()))
            results.append({"event_id": event.event_id, "status": "aceptado"})
    return {"firm_id": firm_id, "results": results}

@app.get("/v1/sync/events")
def pull_events(after: str = "", after_event_id: str = "", limit: int = 100, authorization: str | None = Header(default=None)):
    firm_id = _firm(authorization)
    if not 1 <= limit <= 200:
        raise HTTPException(400, "limit debe estar entre 1 y 200")
    with _connect() as c:
        rows = c.execute("SELECT event_id,entity_type,entity_id,operation,payload_json,payload_sha256,created_at FROM sync_events WHERE firm_id=? AND (created_at>? OR (created_at=? AND event_id>?)) ORDER BY created_at,event_id LIMIT ?", (firm_id, after, after, after_event_id, limit)).fetchall()
    return {"firm_id": firm_id, "events": [{**dict(r), "payload": json.loads(r["payload_json"])} for r in rows]}


@app.put("/v1/sync/files/{file_id}/metadata")
def put_sync_file_metadata(file_id: str, metadata: SyncFileMetadata, authorization: str | None = Header(default=None)):
    """Publica metadata documental solo si el binario ya está cargado y coincide."""
    import re
    firm_id = _firm(authorization)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", file_id) or metadata.file_id != file_id:
        raise HTTPException(400, "Identificador documental no válido")
    if any(ch in metadata.original_name for ch in "\r\n\x00") or any(ch in metadata.mime_type for ch in "\r\n"):
        raise HTTPException(400, "Metadata documental no válida")
    with _connect() as c:
        binary = c.execute("SELECT content_sha256,size_bytes FROM sync_files WHERE firm_id=? AND file_id=?", (firm_id,file_id)).fetchone()
        if not binary:
            raise HTTPException(409, "Primero debe cargarse el archivo binario")
        if binary["content_sha256"] != metadata.sha256.lower() or binary["size_bytes"] != metadata.size_bytes:
            raise HTTPException(409, "Hash o tamaño de metadata no coincide con el archivo")
        now = _now()
        existing = c.execute("SELECT sha256,size_bytes FROM sync_file_metadata WHERE firm_id=? AND file_id=?", (firm_id,file_id)).fetchone()
        if existing and (existing["sha256"] != metadata.sha256.lower() or existing["size_bytes"] != metadata.size_bytes):
            raise HTTPException(409, "El documento ya existe con otro contenido; no se sobrescribió")
        c.execute("""INSERT INTO sync_file_metadata(firm_id,file_id,title,category,original_name,description,case_id,client_id,mime_type,sha256,size_bytes,created_at,updated_at)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(firm_id,file_id) DO UPDATE SET title=excluded.title,category=excluded.category,
          original_name=excluded.original_name,description=excluded.description,case_id=excluded.case_id,client_id=excluded.client_id,
          mime_type=excluded.mime_type,updated_at=excluded.updated_at""",
          (firm_id,file_id,metadata.title.strip(),metadata.category,metadata.original_name,metadata.description,metadata.case_id,metadata.client_id,metadata.mime_type,metadata.sha256.lower(),metadata.size_bytes,now,now))
        row = c.execute("SELECT file_id,title,category,original_name,description,case_id,client_id,mime_type,sha256,size_bytes,created_at,updated_at FROM sync_file_metadata WHERE firm_id=? AND file_id=?",(firm_id,file_id)).fetchone()
    return {"status":"metadata_registered","metadata":dict(row)}


@app.get("/v1/sync/files/metadata")
def list_sync_file_metadata(after: str = "", limit: int = 100, authorization: str | None = Header(default=None)):
    """Lista metadata documental de la firma; nunca devuelve contenido binario."""
    firm_id = _firm(authorization)
    if not 1 <= limit <= 200:
        raise HTTPException(400, "limit debe estar entre 1 y 200")
    with _connect() as c:
        rows = c.execute("SELECT file_id,title,category,original_name,description,case_id,client_id,mime_type,sha256,size_bytes,created_at,updated_at FROM sync_file_metadata WHERE firm_id=? AND file_id>? ORDER BY file_id LIMIT ?",(firm_id,after,limit)).fetchall()
    return {"firm_id":firm_id,"documents":[dict(row) for row in rows]}


@app.get("/v1/sync/files/{file_id}/metadata")
def get_sync_file_metadata(file_id: str, authorization: str | None = Header(default=None)):
    import re
    firm_id = _firm(authorization)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", file_id):
        raise HTTPException(400, "Identificador documental no válido")
    with _connect() as c:
        row = c.execute("SELECT file_id,title,category,original_name,description,case_id,client_id,mime_type,sha256,size_bytes,created_at,updated_at FROM sync_file_metadata WHERE firm_id=? AND file_id=?",(firm_id,file_id)).fetchone()
    if not row:
        raise HTTPException(404, "Metadata documental no encontrada")
    return dict(row)


@app.put("/v1/sync/files/{file_id}")
async def put_sync_file(file_id: str, request: Request,
                        authorization: str | None = Header(default=None),
                        x_content_sha256: str | None = Header(default=None),
                        x_content_type: str | None = Header(default=None)):
    """Almacena un archivo binario de una firma; prototipo, con límite de 10 MB."""
    import re
    firm_id = _firm(authorization)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", file_id):
        raise HTTPException(400, "Identificador de archivo no válido")
    content_type = (x_content_type or "application/octet-stream").strip().lower()
    if len(content_type) > 120 or any(ch in content_type for ch in "\r\n"):
        raise HTTPException(400, "Tipo de contenido no válido")
    # Reject a declared oversized body before reading it, then enforce the same
    # cap while streaming so a missing/false Content-Length cannot bypass the limit.
    declared_length = request.headers.get("content-length")
    if declared_length:
        try:
            if int(declared_length) > MAX_SYNC_FILE_BYTES:
                raise HTTPException(413, "El archivo supera el límite experimental de 10 MB")
        except ValueError:
            raise HTTPException(400, "Content-Length no válido")
    chunks = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_SYNC_FILE_BYTES:
            raise HTTPException(413, "El archivo supera el límite experimental de 10 MB")
        chunks.append(chunk)
    body = b"".join(chunks)
    if not body:
        raise HTTPException(400, "El archivo está vacío")
    digest = hashlib.sha256(body).hexdigest()
    if not x_content_sha256 or not hmac.compare_digest(digest, x_content_sha256.strip().lower()):
        raise HTTPException(400, "Hash SHA-256 ausente o incorrecto")
    with _connect() as c:
        c.execute("BEGIN IMMEDIATE")
        old = c.execute("SELECT content_sha256,size_bytes FROM sync_files WHERE firm_id=? AND file_id=?", (firm_id, file_id)).fetchone()
        if old:
            if old["content_sha256"] != digest or old["size_bytes"] != len(body):
                raise HTTPException(409, "El identificador ya existe con otro contenido")
            return {"file_id": file_id, "status": "duplicado_idempotente", "sha256": digest, "size_bytes": len(body)}
        c.execute("INSERT INTO sync_files(firm_id,file_id,content,content_sha256,content_type,size_bytes,created_at) VALUES(?,?,?,?,?,?,?)",
                  (firm_id, file_id, sqlite3.Binary(body), digest, content_type, len(body), _now()))
    return {"file_id": file_id, "status": "almacenado", "sha256": digest, "size_bytes": len(body)}


@app.get("/v1/sync/files/{file_id}")
def get_sync_file(file_id: str, authorization: str | None = Header(default=None)):
    """Descarga solo archivos pertenecientes a la firma asociada al token."""
    import re
    firm_id = _firm(authorization)
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", file_id):
        raise HTTPException(400, "Identificador de archivo no válido")
    with _connect() as c:
        row = c.execute("SELECT content,content_sha256,content_type,size_bytes FROM sync_files WHERE firm_id=? AND file_id=?", (firm_id, file_id)).fetchone()
    if not row:
        raise HTTPException(404, "Archivo no encontrado")
    body = bytes(row["content"])
    if len(body) != row["size_bytes"] or not hmac.compare_digest(hashlib.sha256(body).hexdigest(), row["content_sha256"]):
        raise HTTPException(500, "Integridad del archivo no verificable")
    return Response(content=body, media_type=row["content_type"], headers={
        "X-Content-SHA256": row["content_sha256"],
        "X-Content-Length": str(row["size_bytes"]),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })
