"""Plantillas jurídicas locales por firma, con auditoría y archivado reversible."""
from __future__ import annotations
from .service import _requires
import uuid
from typing import Any


def _id() -> str:
    return str(uuid.uuid4())


class TemplateService:
    def __init__(self, db, firm_id: str, actor_id: str = 'usuario-local-prototipo'):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with self.db.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS writing_templates(
                id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id),
                title TEXT NOT NULL, document_type TEXT NOT NULL DEFAULT 'Escrito',
                body TEXT NOT NULL, archived_at TEXT,
                created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                UNIQUE(firm_id,id))''')
            c.execute('CREATE INDEX IF NOT EXISTS idx_templates_firm ON writing_templates(firm_id,archived_at,title)')

    @_requires("documents.read")
    def list(self, search: str = '', include_archived: bool = False) -> list[dict[str, Any]]:
        sql = 'SELECT * FROM writing_templates WHERE firm_id=?'
        args: list[Any] = [self.firm_id]
        if not include_archived: sql += ' AND archived_at IS NULL'
        if search.strip():
            sql += ' AND (title LIKE ? OR document_type LIKE ? OR body LIKE ?)'
            q = f'%{search.strip()}%'; args.extend((q,q,q))
        sql += ' ORDER BY title COLLATE NOCASE'
        with self.db.connect() as c:
            return [dict(r) for r in c.execute(sql, args).fetchall()]

    @_requires("documents.read")
    def get(self, template_id: str) -> dict[str, Any]:
        with self.db.connect() as c:
            row = c.execute('SELECT * FROM writing_templates WHERE firm_id=? AND id=? AND archived_at IS NULL', (self.firm_id, template_id)).fetchone()
        if not row: raise ValueError('Plantilla no encontrada o archivada.')
        return dict(row)

    @_requires("documents.write")
    def create(self, title: str, body: str, document_type: str = 'Escrito') -> str:
        title, body, document_type = title.strip(), body.strip(), document_type.strip() or 'Escrito'
        if not title or not body: raise ValueError('El título y el contenido de la plantilla son obligatorios.')
        ident = _id()
        with self.db.connect() as c:
            c.execute('INSERT INTO writing_templates(id,firm_id,title,document_type,body) VALUES(?,?,?,?,?)', (ident,self.firm_id,title,document_type,body))
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)', (_id(),self.firm_id,self.actor_id,'writing_template',ident,'create',title))
        return ident

    @_requires("documents.write")
    def update(self, template_id: str, title: str, body: str, document_type: str = 'Escrito') -> None:
        title, body, document_type = title.strip(), body.strip(), document_type.strip() or 'Escrito'
        if not title or not body: raise ValueError('El título y el contenido de la plantilla son obligatorios.')
        with self.db.connect() as c:
            cur = c.execute("UPDATE writing_templates SET title=?,body=?,document_type=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=? AND archived_at IS NULL", (title,body,document_type,self.firm_id,template_id))
            if cur.rowcount != 1: raise ValueError('Plantilla no encontrada o archivada.')
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)', (_id(),self.firm_id,self.actor_id,'writing_template',template_id,'update',title))

    @_requires("documents.write")
    def archive(self, template_id: str) -> None:
        with self.db.connect() as c:
            cur = c.execute("UPDATE writing_templates SET archived_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=? AND archived_at IS NULL", (self.firm_id,template_id))
            if cur.rowcount != 1: raise ValueError('Plantilla no encontrada o ya archivada.')
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)', (_id(),self.firm_id,self.actor_id,'writing_template',template_id,'archive',''))
