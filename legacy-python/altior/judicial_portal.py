"""Registro asistido de actuaciones de portales judiciales (sin scraping ni acceso no autorizado).
Permite importar manualmente documentos obtenidos legítimamente y vincularlos a expedientes.
"""
from __future__ import annotations
from .service import _requires
import uuid
from pathlib import Path
from datetime import datetime, timezone
from .database import Database
from .documents import DocumentService

SOURCES = ("SATJE / Consulta de procesos", "Función Judicial / Notificaciones", "Otro portal judicial")
STATUSES = ("Pendiente de revisión", "Revisado", "Vinculado", "Archivado")

def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

class JudicialPortalService:
    def __init__(self, db: Database, firm_id: str, actor_id: str = "usuario-local-prototipo"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        self.documents = DocumentService(db, firm_id, actor_id)
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS judicial_records(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), case_id TEXT NOT NULL,
              source_name TEXT NOT NULL, external_reference TEXT NOT NULL DEFAULT '', process_number TEXT NOT NULL DEFAULT '',
              record_type TEXT NOT NULL, title TEXT NOT NULL, event_date TEXT NOT NULL DEFAULT '',
              received_at TEXT NOT NULL DEFAULT '', official_url TEXT NOT NULL DEFAULT '',
              document_id TEXT, status TEXT NOT NULL DEFAULT 'Pendiente de revisión'
                CHECK(status IN ('Pendiente de revisión','Revisado','Vinculado','Archivado')),
              notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              FOREIGN KEY(firm_id,document_id) REFERENCES case_documents(firm_id,id), UNIQUE(firm_id,id));
            CREATE UNIQUE INDEX IF NOT EXISTS idx_judicial_external_ref
              ON judicial_records(firm_id,source_name,external_reference) WHERE external_reference<>'';
            CREATE INDEX IF NOT EXISTS idx_judicial_case_date ON judicial_records(firm_id,case_id,event_date);
            ''')
    def _audit(self, c, rid, action, details=''):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',
                  (_id(), self.firm_id, self.actor_id, 'judicial_record', rid, action, str(details)[:500]))
    @_requires("cases.write")
    def create_record(self, *, case_id: str, source_name: str, record_type: str, title: str,
                      external_reference: str = '', process_number: str = '', event_date: str = '',
                      received_at: str = '', official_url: str = '', notes: str = '', file_path: str = '') -> dict:
        if source_name not in SOURCES: raise ValueError('Fuente judicial no válida.')
        if not record_type.strip() or not title.strip(): raise ValueError('El tipo y título de la actuación son obligatorios.')
        with self.db.connect() as c:
            case = c.execute('SELECT id,client_id,process_number FROM cases WHERE firm_id=? AND id=? AND archived_at IS NULL', (self.firm_id, case_id)).fetchone()
            if not case: raise ValueError('El expediente no existe, está archivado o pertenece a otra firma.')
            if process_number.strip() and case['process_number'].strip() and process_number.strip() != case['process_number'].strip():
                raise ValueError('El número de proceso no coincide con el expediente seleccionado; revisa la vinculación.')
            if external_reference.strip():
                dup = c.execute('SELECT id FROM judicial_records WHERE firm_id=? AND source_name=? AND external_reference=?', (self.firm_id, source_name, external_reference.strip())).fetchone()
                if dup: raise ValueError('Ya existe un registro con esa referencia externa en esta firma.')
        document_id = None
        if file_path:
            document_id = self.documents.add_file(file_path, title.strip(), 'Notificación', case_id=case_id,
                                                  description=f'Importado manualmente desde {source_name}. Referencia: {external_reference.strip()}')
        rid = _id()
        try:
            with self.db.connect() as c:
                c.execute('''INSERT INTO judicial_records(id,firm_id,case_id,source_name,external_reference,process_number,
                    record_type,title,event_date,received_at,official_url,document_id,status,notes)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (rid,self.firm_id,case_id,source_name,external_reference.strip(),process_number.strip() or case['process_number'],
                     record_type.strip(),title.strip(),event_date.strip(),received_at.strip(),official_url.strip(),document_id,
                     'Pendiente de revisión',notes.strip()))
                self._audit(c,rid,'record_created',f'{source_name}; case={case_id}; doc={document_id or "none"}')
                return dict(c.execute('SELECT * FROM judicial_records WHERE firm_id=? AND id=?',(self.firm_id,rid)).fetchone())
        except Exception:
            # Keep any imported file visible in Documents; never silently delete evidence on a failed record write.
            raise
    @_requires("cases.read")
    def list_records(self, search: str = '', include_archived: bool = False) -> list[dict]:
        sql='''SELECT r.*,ca.case_code,ca.process_number AS case_process_number,cl.full_name AS client_name,
               d.title AS document_title,d.sha256 AS document_sha256 FROM judicial_records r
               JOIN cases ca ON ca.firm_id=r.firm_id AND ca.id=r.case_id
               JOIN clients cl ON cl.firm_id=ca.firm_id AND cl.id=ca.client_id
               LEFT JOIN case_documents d ON d.firm_id=r.firm_id AND d.id=r.document_id
               WHERE r.firm_id=?'''; args=[self.firm_id]
        if not include_archived: sql+=" AND r.status<>'Archivado'"
        if search.strip():
            q='%'+search.strip()+'%'; sql+=' AND (r.title LIKE ? OR r.external_reference LIKE ? OR r.process_number LIKE ? OR ca.case_code LIKE ? OR cl.full_name LIKE ? OR r.record_type LIKE ?)'; args += [q]*6
        sql+=' ORDER BY COALESCE(NULLIF(r.event_date,\'\'),r.created_at) DESC,r.created_at DESC'
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("cases.write")
    def transition(self, record_id: str, status: str, notes: str = ''):
        if status not in STATUSES: raise ValueError('Estado no válido.')
        with self.db.connect() as c:
            cur=c.execute('UPDATE judicial_records SET status=?,notes=CASE WHEN ?<>\'\' THEN ? ELSE notes END,updated_at=? WHERE firm_id=? AND id=?',
                          (status,notes.strip(),notes.strip(),_now(),self.firm_id,record_id))
            if cur.rowcount!=1: raise ValueError('Actuación no encontrada en esta firma.')
            self._audit(c,record_id,'status_changed',status)
    @_requires("cases.read")
    def get_record(self, record_id: str) -> dict | None:
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM judicial_records WHERE firm_id=? AND id=?',(self.firm_id,record_id)).fetchone()
            return dict(row) if row else None
