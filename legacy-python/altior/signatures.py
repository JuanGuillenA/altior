"""Flujo de gestión y verificación de firmas electrónicas; no realiza criptografía por sí mismo."""
from __future__ import annotations
from .service import _requires
import hashlib, uuid
from pathlib import Path
from .database import Database

STATUSES = ("Preparado", "Pendiente de proveedor", "Firmado verificado", "Rechazado", "Cancelado")

def _id(): return str(uuid.uuid4())

class SignatureService:
    def __init__(self, db: Database, firm_id: str, actor_id: str = "usuario-local-prototipo"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS signature_requests(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id),
              title TEXT NOT NULL, source_type TEXT NOT NULL CHECK(source_type IN ('document','writing')),
              source_id TEXT NOT NULL, signer_name TEXT NOT NULL, signer_email TEXT NOT NULL DEFAULT '',
              provider_name TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Preparado'
                CHECK(status IN ('Preparado','Pendiente de proveedor','Firmado verificado','Rechazado','Cancelado')),
              source_sha256 TEXT NOT NULL DEFAULT '', signed_sha256 TEXT NOT NULL DEFAULT '',
              provider_reference TEXT NOT NULL DEFAULT '', evidence_path TEXT NOT NULL DEFAULT '',
              notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              signed_at TEXT, UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_signature_firm_status ON signature_requests(firm_id,status,created_at);
            ''')
    def _audit(self,c, entity_id, action, details=''):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',
                  (_id(),self.firm_id,self.actor_id,'signature_request',entity_id,action,details))
    def _source(self,c,source_type,source_id):
        if source_type=='document':
            row=c.execute('SELECT title,sha256,stored_name FROM case_documents WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,source_id)).fetchone()
        elif source_type=='writing':
            row=c.execute('SELECT title,body FROM writing_documents WHERE firm_id=? AND id=? AND archived_at IS NULL AND status!=\'Archivado\'',(self.firm_id,source_id)).fetchone()
            if row:
                import hashlib
                return row['title'], hashlib.sha256(row['body'].encode('utf-8')).hexdigest()
        else: raise ValueError('Tipo de documento no válido.')
        if not row: raise ValueError('El documento no existe, está archivado o pertenece a otra firma.')
        return row['title'], row['sha256']
    @_requires("documents.write")
    def create_request(self, source_type: str, source_id: str, signer_name: str, signer_email: str='', provider_name: str='', notes: str='') -> str:
        signer_name=signer_name.strip()
        if not signer_name: raise ValueError('El nombre del firmante es obligatorio.')
        with self.db.connect() as c:
            title,digest=self._source(c,source_type,source_id)
            rid=_id()
            c.execute('INSERT INTO signature_requests(id,firm_id,title,source_type,source_id,signer_name,signer_email,provider_name,source_sha256,notes) VALUES(?,?,?,?,?,?,?,?,?,?)',
                      (rid,self.firm_id,title,source_type,source_id,signer_name,signer_email.strip(),provider_name.strip(),digest,notes.strip()))
            self._audit(c,rid,'created',f'{source_type}:{source_id}')
        return rid
    @_requires("documents.read")
    def list_requests(self, search: str='', status: str|None=None):
        sql='SELECT * FROM signature_requests WHERE firm_id=?'; args=[self.firm_id]
        if status:
            if status not in STATUSES: raise ValueError('Estado no válido.')
            sql+=' AND status=?'; args.append(status)
        if search.strip():
            q='%'+search.strip()+'%'; sql+=' AND (title LIKE ? OR signer_name LIKE ? OR provider_name LIKE ? OR provider_reference LIKE ?)'; args.extend([q]*4)
        sql+=' ORDER BY created_at DESC'
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("documents.write")
    def transition(self, request_id: str, new_status: str, *, provider_reference: str='', signed_file_path: str='', evidence_path: str='', note: str=''):
        if new_status not in STATUSES: raise ValueError('Estado no válido.')
        allowed={'Preparado':{'Pendiente de proveedor','Cancelado'},'Pendiente de proveedor':{'Firmado verificado','Rechazado','Cancelado'},'Rechazado':{'Preparado','Cancelado'},'Firmado verificado':set(),'Cancelado':set()}
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM signature_requests WHERE firm_id=? AND id=?',(self.firm_id,request_id)).fetchone()
            if not row: raise ValueError('Solicitud de firma no encontrada en esta firma.')
            if new_status not in allowed[row['status']]: raise ValueError(f'Transición no permitida: {row["status"]} → {new_status}.')
            signed_digest=''
            if new_status=='Firmado verificado':
                if not provider_reference.strip(): raise ValueError('Se requiere referencia verificable del proveedor.')
                p=Path(signed_file_path).expanduser().resolve() if signed_file_path else None
                if not p or not p.is_file(): raise ValueError('Se requiere el archivo firmado descargado del proveedor para verificar su huella.')
                h=hashlib.sha256()
                with p.open('rb') as f:
                    for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
                signed_digest=h.hexdigest()
            c.execute('UPDATE signature_requests SET status=?,provider_reference=?,signed_sha256=?,evidence_path=?,notes=CASE WHEN ?=\'\' THEN notes ELSE notes || char(10) || ? END, updated_at=strftime(\'%Y-%m-%dT%H:%M:%fZ\',\'now\'), signed_at=CASE WHEN ?=\'Firmado verificado\' THEN strftime(\'%Y-%m-%dT%H:%M:%fZ\',\'now\') ELSE signed_at END WHERE firm_id=? AND id=?',
                      (new_status,provider_reference.strip(),signed_digest,evidence_path.strip(),note.strip(),note.strip(),new_status,self.firm_id,request_id))
            self._audit(c,request_id,'status_changed',f'{row["status"]}->{new_status}; provider_ref={provider_reference.strip()}')
        return signed_digest
