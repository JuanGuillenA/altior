"""Gestión documental local para ALTIOR. Archivos privados separados por firma."""
from __future__ import annotations
import base64, hashlib, shutil, uuid, os, secrets, tempfile
from pathlib import Path
from typing import Any
from .database import Database
from .service import _requires
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from .key_store import load_or_create_key

DOC_MAGIC = b"ALTDOCE1"
TEXT_MAGIC = "ALTSTR1:"
DOC_NONCE_LEN = 12
DOC_KEY_LEN = 32

ALLOWED_CATEGORIES = ("Escrito", "Contrato", "Prueba", "Providencia", "Notificación", "Identificación", "Comprobante", "Otro")

def _id() -> str: return str(uuid.uuid4())

class DocumentService:
    def __init__(self, db: Database, firm_id: str, actor_id: str = "usuario-local-prototipo"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        self.role: str | None = None
        self.session_required = False  # True en la aplicación interactiva; False solo para mantenimiento/pruebas aisladas.
        self.storage = db.path.parent / "documentos" / firm_id
        self.storage.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._restrict_permissions(self.storage, directory=True)
        self._key_path = db.path.parent / ".altior-document.key"
        self._key = self._load_or_create_key()
        self._plaintext_tmp = tempfile.TemporaryDirectory(prefix="altior-open-")
        self._restrict_permissions(Path(self._plaintext_tmp.name), directory=True)
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS case_documents(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), case_id TEXT, client_id TEXT,
              title TEXT NOT NULL, category TEXT NOT NULL, original_name TEXT NOT NULL DEFAULT '',
              stored_name TEXT NOT NULL DEFAULT '', sha256 TEXT NOT NULL DEFAULT '', mime_type TEXT NOT NULL DEFAULT '',
              description TEXT NOT NULL DEFAULT '', authority TEXT NOT NULL DEFAULT '', responsible_attorney TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS writing_documents(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), case_id TEXT, client_id TEXT,
              title TEXT NOT NULL, document_type TEXT NOT NULL DEFAULT 'Escrito', status TEXT NOT NULL DEFAULT 'Borrador'
                CHECK(status IN ('Borrador','En revisión','Aprobado','Presentado','Archivado')),
              body TEXT NOT NULL DEFAULT '', body_html TEXT NOT NULL DEFAULT '', authority TEXT NOT NULL DEFAULT '', responsible_attorney TEXT NOT NULL DEFAULT '', version INTEGER NOT NULL DEFAULT 1, archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS writing_versions(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), writing_id TEXT NOT NULL,
              version INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, body_html TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,writing_id) REFERENCES writing_documents(firm_id,id), UNIQUE(firm_id,writing_id,version));
            CREATE INDEX IF NOT EXISTS idx_case_docs ON case_documents(firm_id,case_id,created_at);
            CREATE INDEX IF NOT EXISTS idx_writings ON writing_documents(firm_id,case_id,status);
            ''')
            # Additive, backward-compatible migrations for prior local databases.
            for table, column, definition in (
                ('case_documents','authority',"TEXT NOT NULL DEFAULT ''"),
                ('case_documents','responsible_attorney',"TEXT NOT NULL DEFAULT ''"),
                ('writing_documents','body_html',"TEXT NOT NULL DEFAULT ''"),
                ('writing_documents','authority',"TEXT NOT NULL DEFAULT ''"),
                ('writing_documents','responsible_attorney',"TEXT NOT NULL DEFAULT ''"),
                ('writing_versions','body_html',"TEXT NOT NULL DEFAULT ''"),
            ):
                cols={r['name'] for r in c.execute(f'PRAGMA table_info({table})').fetchall()}
                if column not in cols: c.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')
        self._migrate_legacy_files()
        self._migrate_legacy_writing_text()
    def _load_or_create_key(self) -> bytes:
        """Obtiene clave desde Keychain/Windows Credential Store cuando está disponible."""
        encrypted_exists = self.storage.exists() and any(self.storage.rglob('*.altiorenc'))
        self._key, self.key_backend = load_or_create_key(self.db.path.parent, self._key_path, encrypted_files_exist=encrypted_exists)
        self._restrict_permissions(self._key_path)
        return self._key
    def _encrypt_bytes(self, document_id: str, content: bytes) -> bytes:
        nonce = secrets.token_bytes(DOC_NONCE_LEN)
        aad = DOC_MAGIC + self.firm_id.encode('utf-8') + b'\0' + document_id.encode('utf-8')
        return DOC_MAGIC + nonce + AESGCM(self._key).encrypt(nonce, content, aad)
    def _decrypt_bytes(self, document_id: str, content: bytes) -> bytes:
        if not content.startswith(DOC_MAGIC) or len(content) <= len(DOC_MAGIC) + DOC_NONCE_LEN:
            raise ValueError("El archivo documental no tiene un formato cifrado ALTIOR válido.")
        nonce_start = len(DOC_MAGIC); nonce_end = nonce_start + DOC_NONCE_LEN
        aad = DOC_MAGIC + self.firm_id.encode('utf-8') + b'\0' + document_id.encode('utf-8')
        try:
            return AESGCM(self._key).decrypt(content[nonce_start:nonce_end], content[nonce_end:], aad)
        except Exception as exc:
            raise ValueError("No se pudo descifrar el documento: archivo alterado o clave incorrecta.") from exc
    def _encrypt_text(self, entity_type: str, entity_id: str, field: str, value: str | None) -> str:
        text = str(value or '')
        nonce = secrets.token_bytes(DOC_NONCE_LEN)
        aad = (TEXT_MAGIC + self.firm_id + "\0" + entity_type + "\0" + entity_id + "\0" + field).encode('utf-8')
        encrypted = AESGCM(self._key).encrypt(nonce, text.encode('utf-8'), aad)
        return TEXT_MAGIC + base64.urlsafe_b64encode(nonce + encrypted).decode('ascii')
    def _decrypt_text(self, entity_type: str, entity_id: str, field: str, value: str | None) -> str:
        text = str(value or '')
        if not text.startswith(TEXT_MAGIC):
            return text  # migration handles legacy plaintext before normal use
        try:
            blob = base64.urlsafe_b64decode(text[len(TEXT_MAGIC):].encode('ascii'))
            nonce, encrypted = blob[:DOC_NONCE_LEN], blob[DOC_NONCE_LEN:]
            aad = (TEXT_MAGIC + self.firm_id + "\0" + entity_type + "\0" + entity_id + "\0" + field).encode('utf-8')
            return AESGCM(self._key).decrypt(nonce, encrypted, aad).decode('utf-8')
        except Exception as exc:
            raise ValueError('No se pudo descifrar el texto jurídico: contenido alterado o clave incorrecta.') from exc
    def _migrate_legacy_writing_text(self) -> None:
        """Cifra bodies de escritos y versiones que fueron guardados antes de RC11."""
        with self.db.connect() as c:
            writings = c.execute('SELECT id,body,body_html FROM writing_documents WHERE firm_id=?', (self.firm_id,)).fetchall()
            for row in writings:
                body = row['body'] or ''; body_html = row['body_html'] or ''
                if not body.startswith(TEXT_MAGIC) or not body_html.startswith(TEXT_MAGIC):
                    c.execute('UPDATE writing_documents SET body=?,body_html=? WHERE firm_id=? AND id=?', (
                        body if body.startswith(TEXT_MAGIC) else self._encrypt_text('writing',row['id'],'body',body),
                        body_html if body_html.startswith(TEXT_MAGIC) else self._encrypt_text('writing',row['id'],'body_html',body_html),
                        self.firm_id,row['id']))
            versions = c.execute('SELECT writing_id,version,body,body_html FROM writing_versions WHERE firm_id=?', (self.firm_id,)).fetchall()
            for row in versions:
                entity_id = f"{row['writing_id']}:{row['version']}"
                body = row['body'] or ''; body_html = row['body_html'] or ''
                if not body.startswith(TEXT_MAGIC) or not body_html.startswith(TEXT_MAGIC):
                    c.execute('UPDATE writing_versions SET body=?,body_html=? WHERE firm_id=? AND writing_id=? AND version=?', (
                        body if body.startswith(TEXT_MAGIC) else self._encrypt_text('writing_version',entity_id,'body',body),
                        body_html if body_html.startswith(TEXT_MAGIC) else self._encrypt_text('writing_version',entity_id,'body_html',body_html),
                        self.firm_id,row['writing_id'],row['version']))

    def _migrate_legacy_files(self) -> None:
        """Cifra archivos anteriores en una operación atómica y actualiza su ruta registrada."""
        with self.db.connect() as c:
            rows = c.execute('SELECT id,stored_name FROM case_documents WHERE firm_id=?', (self.firm_id,)).fetchall()
        for row in rows:
            old_rel = row['stored_name']
            old_path = (self.storage / old_rel).resolve()
            if self.storage.resolve() not in old_path.parents or not old_path.is_file():
                continue
            raw = old_path.read_bytes()
            if raw.startswith(DOC_MAGIC):
                self._restrict_permissions(old_path)
                continue
            new_rel = old_rel + '.altiorenc'
            new_path = (self.storage / new_rel).resolve()
            if self.storage.resolve() not in new_path.parents:
                raise ValueError('Ruta documental de migración no válida.')
            encrypted = self._encrypt_bytes(row['id'], raw)
            temp_path = new_path.with_name(new_path.name + '.tmp')
            fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(encrypted); stream.flush(); os.fsync(stream.fileno())
                os.replace(temp_path, new_path)
                with self.db.connect() as c:
                    c.execute('UPDATE case_documents SET stored_name=? WHERE firm_id=? AND id=? AND stored_name=?', (new_rel,self.firm_id,row['id'],old_rel))
                old_path.unlink(missing_ok=True)
                self._restrict_permissions(new_path)
            except Exception:
                try: temp_path.unlink(missing_ok=True)
                except OSError: pass
                raise
    def close(self) -> None:
        """Elimina las copias temporales descifradas al cerrar la sesión de la aplicación."""
        tmp = getattr(self, '_plaintext_tmp', None)
        if tmp is not None:
            tmp.cleanup()
            self._plaintext_tmp = None
    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def set_session(self, actor_id: str, role: str) -> None:
        """Asocia las operaciones documentales con la sesión autenticada de la app."""
        self.actor_id = actor_id
        self.role = role

    def require_permission(self, permission: str) -> None:
        # El modo sin rol se conserva únicamente para mantenimiento/migraciones y
        # pruebas de servicios aislados. La aplicación debe fijar el rol tras login.
        if self.role is None:
            if self.session_required:
                raise PermissionError("Se requiere una sesión autenticada para esta operación.")
            return  # Modo de mantenimiento/migración o prueba aislada explícita.
        from .security import UserService
        if not UserService.allowed(self.role, permission):
            raise PermissionError(f"Permiso insuficiente para esta operación: {permission}.")

    @staticmethod
    def _restrict_permissions(path: Path, *, directory: bool = False) -> None:
        """Reduce permisos locales cuando el sistema operativo lo permite.

        Esto limita el acceso casual por otras cuentas del mismo equipo; no cifra
        los archivos ni sustituye el cifrado de disco, los controles del SO o una
        auditoría de seguridad.
        """
        try:
            path.chmod(0o700 if directory else 0o600)
        except (OSError, NotImplementedError):
            # En algunos sistemas (p. ej. ciertas configuraciones Windows) chmod
            # no representa ACL completas. No fingir que el archivo quedó cifrado.
            pass

    def _check_links(self, c, case_id, client_id):
        if case_id and not c.execute('SELECT 1 FROM cases WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,case_id)).fetchone(): raise ValueError('El expediente no existe, está archivado o pertenece a otra firma.')
        if client_id and not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,client_id)).fetchone(): raise ValueError('El cliente no existe, está archivado o pertenece a otra firma.')
        if case_id and client_id:
            row=c.execute('SELECT client_id FROM cases WHERE firm_id=? AND id=?',(self.firm_id,case_id)).fetchone()
            if row and row['client_id'] != client_id: raise ValueError('El cliente no corresponde al expediente seleccionado.')
    def _audit(self,c, entity, entity_id, action, details=''):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,entity,entity_id,action,details))
    @_requires("documents.write")
    def add_file(self, source_path: str, title: str, category: str, *, case_id=None, client_id=None, description='', authority='', responsible_attorney='') -> str:
        src=Path(source_path).expanduser().resolve()
        if not src.is_file(): raise ValueError('Selecciona un archivo existente.')
        if not title.strip(): raise ValueError('El título del documento es obligatorio.')
        if category not in ALLOWED_CATEGORIES: raise ValueError('Categoría documental no válida.')
        # Avoid storing arbitrary huge files accidentally; configurable policy comes later.
        if src.stat().st_size > 100*1024*1024: raise ValueError('El archivo supera el límite de 100 MB del prototipo.')
        doc_id=_id(); ext=src.suffix[:16]
        # Organización física automática: Firma/Cliente/Expediente o General/Independientes.
        import re, unicodedata
        def slug(value, fallback):
            value=unicodedata.normalize('NFKD',str(value or '')).encode('ascii','ignore').decode('ascii').lower()
            value=re.sub(r'[^a-z0-9]+','-',value).strip('-')[:70]
            return value or fallback
        with self.db.connect() as c:
            self._check_links(c,case_id,client_id)
            client_row=c.execute('SELECT full_name FROM clients WHERE firm_id=? AND id=?',(self.firm_id,client_id)).fetchone() if client_id else None
            case_row=c.execute('SELECT case_code FROM cases WHERE firm_id=? AND id=?',(self.firm_id,case_id)).fetchone() if case_id else None
        if client_row:
            relative=Path('Clientes')/slug(client_row['full_name'],'cliente')
            relative=relative/(slug(case_row['case_code'],'expediente') if case_row else 'Documentos generales')
        else:
            relative=Path('General')/'Documentos independientes'
        folder=(self.storage/relative).resolve()
        if self.storage.resolve() not in folder.parents: raise ValueError('Ruta documental no válida.')
        folder.mkdir(parents=True,exist_ok=True, mode=0o700)
        self._restrict_permissions(folder, directory=True)
        stored=str(relative/f'{doc_id}{ext}.altiorenc'); dest=(self.storage/stored).resolve()
        if self.storage.resolve() not in dest.parents: raise ValueError('Ruta documental no válida.')
        digest=hashlib.sha256()
        with src.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''): digest.update(chunk)
        copied = False
        try:
            with self.db.connect() as c:
                self._check_links(c,case_id,client_id)
                encrypted = self._encrypt_bytes(doc_id, src.read_bytes())
                with dest.open('xb') as encrypted_stream:
                    encrypted_stream.write(encrypted); encrypted_stream.flush(); os.fsync(encrypted_stream.fileno())
                copied = True
                self._restrict_permissions(dest)
                c.execute('INSERT INTO case_documents(id,firm_id,case_id,client_id,title,category,original_name,stored_name,sha256,mime_type,description,authority,responsible_attorney) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                          (doc_id,self.firm_id,case_id,client_id,title.strip(),category,src.name,stored,digest.hexdigest(),'application/octet-stream',description.strip(),authority.strip(),responsible_attorney.strip()))
                self._audit(c,'document',doc_id,'file_added',title.strip())
        except Exception:
            # Si falla la transacción, no dejar un binario huérfano sin metadatos.
            if copied:
                try: dest.unlink(missing_ok=True)
                except OSError: pass
            raise
        return doc_id
    @_requires("documents.write")
    def import_synced_file(self, source_path: str, document_id: str, title: str, category: str, *, case_id=None, client_id=None, description="", original_name=None, mime_type="application/octet-stream") -> str:
        """Importa un binario ya verificado conservando el ID documental compartido.

        La metadata la proporciona explícitamente el operador/dispositivo receptor;
        no se confía en ella de forma implícita desde el servidor experimental.
        """
        import re
        src = Path(source_path).expanduser().resolve()
        if not src.is_file():
            raise ValueError("El archivo recibido no existe.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", str(document_id or "")):
            raise ValueError("Identificador documental no válido.")
        if not title.strip():
            raise ValueError("El título del documento es obligatorio.")
        if category not in ALLOWED_CATEGORIES:
            raise ValueError("Categoría documental no válida.")
        if src.stat().st_size > 100 * 1024 * 1024:
            raise ValueError("El archivo supera el límite local de 100 MB del prototipo.")
        digest = hashlib.sha256()
        with src.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        ext = src.suffix[:16]
        stored = f"{document_id}{ext}.altiorenc"
        dest = (self.storage / stored).resolve()
        if dest.parent != self.storage.resolve():
            raise ValueError("Ruta documental no válida.")
        with self.db.connect() as c:
            self._check_links(c, case_id, client_id)
            if c.execute("SELECT 1 FROM case_documents WHERE firm_id=? AND id=?", (self.firm_id, document_id)).fetchone():
                raise ValueError("Ya existe un documento con este identificador en la firma.")
            if dest.exists():
                raise ValueError("Ya existe un archivo local con este identificador; no se sobrescribió.")
            encrypted = self._encrypt_bytes(document_id, src.read_bytes())
            with dest.open('xb') as encrypted_stream:
                encrypted_stream.write(encrypted); encrypted_stream.flush(); os.fsync(encrypted_stream.fileno())
            self._restrict_permissions(dest)
            try:
                safe_original_name = str(original_name or src.name).replace("\\", "_").replace("/", "_").replace("\r", " ").replace("\n", " ").strip()[:255] or src.name
                safe_mime_type = str(mime_type or "application/octet-stream").strip().lower()[:120]
                if any(ch in safe_mime_type for ch in "\r\n"):
                    raise ValueError("Tipo MIME no válido.")
                c.execute("INSERT INTO case_documents(id,firm_id,case_id,client_id,title,category,original_name,stored_name,sha256,mime_type,description) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                          (document_id, self.firm_id, case_id, client_id, title.strip(), category, safe_original_name, stored, digest.hexdigest(), safe_mime_type, description.strip()))
                self._audit(c, "document", document_id, "file_imported_from_sync", title.strip())
            except Exception:
                try: dest.unlink()
                except FileNotFoundError: pass
                raise
        return document_id

    @_requires("documents.read")
    def list_files(self, search='', *, case_id=None, include_archived=False) -> list[dict[str,Any]]:
        sql='SELECT d.*,c.case_code,cl.full_name AS client_name FROM case_documents d LEFT JOIN cases c ON c.firm_id=d.firm_id AND c.id=d.case_id LEFT JOIN clients cl ON cl.firm_id=d.firm_id AND cl.id=d.client_id WHERE d.firm_id=?'; args=[self.firm_id]
        if not include_archived: sql+=' AND d.archived_at IS NULL'
        if case_id: sql+=' AND d.case_id=?'; args.append(case_id)
        if search.strip():
            q='%'+search.strip()+'%'; sql+=' AND (d.title LIKE ? OR d.original_name LIKE ? OR d.category LIKE ? OR d.description LIKE ? OR c.case_code LIKE ? OR cl.full_name LIKE ?)'; args.extend([q]*6)
        sql+=' ORDER BY d.created_at DESC'
        with self.db.connect() as c: return [dict(x) for x in c.execute(sql,args).fetchall()]
    @_requires("documents.read")
    def file_path(self, doc_id: str) -> Path:
        with self.db.connect() as c: row=c.execute('SELECT stored_name,original_name,archived_at FROM case_documents WHERE firm_id=? AND id=?',(self.firm_id,doc_id)).fetchone()
        if not row or row['archived_at']: raise ValueError('Documento no disponible o archivado.')
        p=(self.storage/row['stored_name']).resolve()
        if self.storage.resolve() not in p.parents or not p.is_file(): raise ValueError('No se encuentra el archivo almacenado o la ruta no es válida.')
        raw = p.read_bytes()
        if not raw.startswith(DOC_MAGIC):
            raise ValueError('El archivo documental está sin cifrar; se requiere una migración controlada antes de abrirlo.')
        raw = self._decrypt_bytes(doc_id, raw)
        suffix = Path(row['original_name'] or '').suffix[:16]
        out = Path(self._plaintext_tmp.name) / f'{doc_id}{suffix}'
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        self._restrict_permissions(out)
        return out
    @_requires("documents.read")
    def verify_file(self, doc_id: str) -> dict[str, Any]:
        """Compara el contenido descifrado con el hash original; cifrado alterado se reporta como mismatch."""
        with self.db.connect() as c:
            row = c.execute('SELECT stored_name,sha256,original_name,archived_at FROM case_documents WHERE firm_id=? AND id=?', (self.firm_id, doc_id)).fetchone()
        if not row or row['archived_at']:
            raise ValueError('Documento no encontrado o archivado.')
        path = (self.storage / row['stored_name']).resolve()
        if self.storage.resolve() not in path.parents or not path.is_file():
            return {'document_id': doc_id, 'original_name': row['original_name'], 'expected_sha256': row['sha256'], 'actual_sha256': '', 'integrity': 'missing'}
        try:
            raw = self._decrypt_bytes(doc_id, path.read_bytes())
            actual = hashlib.sha256(raw).hexdigest()
            status = 'ok' if actual == row['sha256'] else 'mismatch'
        except Exception:
            actual, status = '', 'mismatch'
        return {'document_id': doc_id, 'original_name': row['original_name'], 'expected_sha256': row['sha256'], 'actual_sha256': actual, 'integrity': status}

    @_requires("documents.read")
    def verify_all_files(self, *, include_archived: bool = True) -> list[dict[str, Any]]:
        """Verifica archivos administrados de la firma sin modificar su contenido."""
        sql = 'SELECT id, stored_name, original_name, sha256, archived_at FROM case_documents WHERE firm_id=?'
        args = [self.firm_id]
        if not include_archived:
            sql += ' AND archived_at IS NULL'
        sql += ' ORDER BY created_at'
        results = []
        with self.db.connect() as c:
            rows = c.execute(sql, args).fetchall()
        for row in rows:
            path = (self.storage / row['stored_name']).resolve()
            safe = self.storage.resolve() in path.parents
            exists = safe and path.is_file()
            actual = ''
            if exists:
                try:
                    raw = self._decrypt_bytes(row['id'], path.read_bytes())
                    actual = hashlib.sha256(raw).hexdigest()
                    status = 'ok' if actual == row['sha256'] else 'mismatch'
                except Exception:
                    status = 'mismatch'
            else:
                status = 'missing'
            if not safe:
                status = 'missing' 
            results.append({'document_id': row['id'], 'original_name': row['original_name'], 'integrity': status, 'archived': bool(row['archived_at'])})
        return results

    @_requires("documents.write")
    def archive_file(self, doc_id: str):
        with self.db.connect() as c:
            cur=c.execute("UPDATE case_documents SET archived_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=? AND archived_at IS NULL",(self.firm_id,doc_id))
            if cur.rowcount!=1: raise ValueError('Documento no encontrado o ya archivado.')
            self._audit(c,'document',doc_id,'archive')
    @_requires("documents.write")
    def restore_file(self, doc_id: str):
        with self.db.connect() as c:
            cur=c.execute('UPDATE case_documents SET archived_at=NULL WHERE firm_id=? AND id=? AND archived_at IS NOT NULL',(self.firm_id,doc_id))
            if cur.rowcount!=1: raise ValueError('Documento no encontrado o ya activo.')
            self._audit(c,'document',doc_id,'restore')
    @_requires("documents.write")
    def create_writing(self, title: str, body: str, *, case_id=None, client_id=None, document_type='Escrito', status='Borrador', body_html='', authority='', responsible_attorney='') -> str:
        if not title.strip() or not body.strip(): raise ValueError('El título y el contenido del escrito son obligatorios.')
        if status not in ('Borrador','En revisión','Aprobado','Presentado','Archivado'): raise ValueError('Estado no válido.')
        wid=_id()
        with self.db.connect() as c:
            self._check_links(c,case_id,client_id)
            encrypted_body = self._encrypt_text('writing',wid,'body',body)
            encrypted_html = self._encrypt_text('writing',wid,'body_html',body_html or '')
            encrypted_version_body = self._encrypt_text('writing_version',f'{wid}:1','body',body)
            encrypted_version_html = self._encrypt_text('writing_version',f'{wid}:1','body_html',body_html or '')
            c.execute('INSERT INTO writing_documents(id,firm_id,case_id,client_id,title,document_type,status,body,body_html,authority,responsible_attorney) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(wid,self.firm_id,case_id,client_id,title.strip(),document_type.strip() or 'Escrito',status,encrypted_body,encrypted_html,authority.strip(),responsible_attorney.strip()))
            c.execute('INSERT INTO writing_versions(id,firm_id,writing_id,version,title,body,body_html) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,wid,1,title.strip(),encrypted_version_body,encrypted_version_html))
            self._audit(c,'writing',wid,'create',title.strip())
        return wid
    @_requires("documents.read")
    def list_writings(self, search='', *, case_id=None, include_archived=False) -> list[dict[str,Any]]:
        sql='SELECT w.*,c.case_code,cl.full_name AS client_name FROM writing_documents w LEFT JOIN cases c ON c.firm_id=w.firm_id AND c.id=w.case_id LEFT JOIN clients cl ON cl.firm_id=w.firm_id AND cl.id=w.client_id WHERE w.firm_id=?'; args=[self.firm_id]
        if not include_archived: sql+=" AND w.archived_at IS NULL AND w.status!='Archivado'"
        if case_id: sql+=' AND w.case_id=?'; args.append(case_id)
        sql+=' ORDER BY w.updated_at DESC'
        with self.db.connect() as c: rows=[dict(x) for x in c.execute(sql,args).fetchall()]
        result=[]; term=search.strip().casefold()
        for row in rows:
            row['body']=self._decrypt_text('writing',row['id'],'body',row.get('body'))
            row['body_html']=self._decrypt_text('writing',row['id'],'body_html',row.get('body_html'))
            if term and not any(term in str(row.get(key) or '').casefold() for key in ('title','document_type','body','body_html','case_code','client_name')):
                continue
            result.append(row)
        return result
    @_requires("documents.read")
    def get_writing(self, writing_id: str) -> dict[str,Any]:
        with self.db.connect() as c: row=c.execute('SELECT * FROM writing_documents WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,writing_id)).fetchone()
        if not row: raise ValueError('Escrito no encontrado.')
        result = dict(row)
        result['body'] = self._decrypt_text('writing',result['id'],'body',result.get('body'))
        result['body_html'] = self._decrypt_text('writing',result['id'],'body_html',result.get('body_html'))
        return result
    @_requires("documents.write")
    def update_writing(self, writing_id: str, title: str, body: str, status: str, *, case_id=None, client_id=None, body_html=None, authority=None, responsible_attorney=None):
        if not title.strip() or not body.strip(): raise ValueError('El título y el contenido son obligatorios.')
        if status not in ('Borrador','En revisión','Aprobado','Presentado'): raise ValueError('Estado no válido.')
        with self.db.connect() as c:
            row=c.execute('SELECT version,case_id,client_id,body_html,authority,responsible_attorney FROM writing_documents WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,writing_id)).fetchone()
            if not row: raise ValueError('Escrito no encontrado.')
            new_case = row['case_id'] if case_id is None else case_id
            new_client = row['client_id'] if client_id is None else client_id
            self._check_links(c,new_case,new_client)
            html_value = self._decrypt_text('writing',writing_id,'body_html',row['body_html']) if body_html is None else body_html
            authority_value = row['authority'] if authority is None else authority.strip()
            attorney_value = row['responsible_attorney'] if responsible_attorney is None else responsible_attorney.strip()
            version=row['version']+1
            encrypted_body = self._encrypt_text('writing',writing_id,'body',body)
            encrypted_html = self._encrypt_text('writing',writing_id,'body_html',html_value)
            version_entity = f'{writing_id}:{version}'
            encrypted_version_body = self._encrypt_text('writing_version',version_entity,'body',body)
            encrypted_version_html = self._encrypt_text('writing_version',version_entity,'body_html',html_value)
            c.execute("UPDATE writing_documents SET title=?,body=?,body_html=?,status=?,case_id=?,client_id=?,authority=?,responsible_attorney=?,version=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=?",(title.strip(),encrypted_body,encrypted_html,status,new_case,new_client,authority_value,attorney_value,version,self.firm_id,writing_id))
            c.execute('INSERT INTO writing_versions(id,firm_id,writing_id,version,title,body,body_html) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,writing_id,version,title.strip(),encrypted_version_body,encrypted_version_html))
            self._audit(c,'writing',writing_id,'update',f'version={version}')
    @_requires("documents.read")
    def versions(self, writing_id: str) -> list[dict[str,Any]]:
        with self.db.connect() as c: rows=[dict(r) for r in c.execute('SELECT * FROM writing_versions WHERE firm_id=? AND writing_id=? ORDER BY version DESC',(self.firm_id,writing_id)).fetchall()]
        for row in rows:
            entity_id = f"{row['writing_id']}:{row['version']}"
            row['body'] = self._decrypt_text('writing_version',entity_id,'body',row.get('body'))
            row['body_html'] = self._decrypt_text('writing_version',entity_id,'body_html',row.get('body_html'))
        return rows
