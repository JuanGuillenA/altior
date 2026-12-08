"""Cola local de sincronización offline-first. No realiza llamadas de red por sí misma."""
from __future__ import annotations
from .service import _requires
import uuid, json, hashlib
from datetime import datetime, timezone
from .database import Database

ENTITY_TABLES = {
    'clients':'client','cases':'case','agenda_items':'agenda_item','case_documents':'document',
    'writing_documents':'writing','fee_agreements':'fee_agreement','fee_payments':'fee_payment',
    'third_party_funds':'third_party_fund','third_party_fund_transactions':'third_party_fund_transaction',
    'accounting_transactions':'accounting_transaction','legal_sources':'legal_source','legal_articles':'legal_article',
    'deadline_calculations':'deadline_calculation','whatsapp_contacts':'whatsapp_contact','whatsapp_messages':'whatsapp_message',
    'email_messages':'email_message','judicial_records':'judicial_record','invoices':'invoice','signature_requests':'signature_request'
}

def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

class SyncService:
    def __init__(self, db: Database, firm_id: str, actor_id: str='usuario-local-prototipo'):
        self.db,self.firm_id,self.actor_id=db,firm_id,actor_id
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS sync_outbox(
              event_id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), entity_type TEXT NOT NULL,
              entity_id TEXT NOT NULL, operation TEXT NOT NULL CHECK(operation IN ('INSERT','UPDATE','DELETE')),
              local_revision INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'Pendiente' CHECK(status IN ('Pendiente','En proceso','Sincronizado','Error','Conflicto')),
              attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT NOT NULL DEFAULT '', remote_revision TEXT NOT NULL DEFAULT '',
              UNIQUE(firm_id,event_id));
            CREATE INDEX IF NOT EXISTS idx_sync_outbox_queue ON sync_outbox(firm_id,status,created_at);
            CREATE TABLE IF NOT EXISTS sync_conflicts(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), entity_type TEXT NOT NULL, entity_id TEXT NOT NULL,
              local_event_id TEXT NOT NULL, remote_revision TEXT NOT NULL DEFAULT '', remote_payload TEXT NOT NULL DEFAULT '',
              local_payload TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Pendiente de resolución'
                CHECK(status IN ('Pendiente de resolución','Resuelto conservando local','Resuelto conservando remoto','Resuelto manualmente')),
              resolution_note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, resolved_at TEXT NOT NULL DEFAULT '',
              FOREIGN KEY(firm_id,local_event_id) REFERENCES sync_outbox(firm_id,event_id));
            CREATE INDEX IF NOT EXISTS idx_sync_conflicts_open ON sync_conflicts(firm_id,status,created_at);
            ''')
            # Triggers are installed only after each module has created its own table.
            for table, entity in ENTITY_TABLES.items():
                exists=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
                if not exists: continue
                for op in ('INSERT','UPDATE','DELETE'):
                    trigger=f'altior_sync_{table}_{op.lower()}'
                    old_new='OLD' if op=='DELETE' else 'NEW'
                    c.execute(f'''CREATE TRIGGER IF NOT EXISTS {trigger} AFTER {op} ON {table}
                    BEGIN
                      INSERT INTO sync_outbox(event_id,firm_id,entity_type,entity_id,operation,local_revision,created_at,status)
                      VALUES(lower(hex(randomblob(16))),{old_new}.firm_id,'{entity}',{old_new}.id,'{op}',1,
                        strftime('%Y-%m-%dT%H:%M:%fZ','now'),'Pendiente');
                    END''')
    @_requires("sync.manage")
    def queue(self, entity_type: str, entity_id: str, operation: str='UPDATE') -> str:
        if not entity_type.strip() or not entity_id.strip(): raise ValueError('La entidad y su identificador son obligatorios.')
        if operation not in ('INSERT','UPDATE','DELETE'): raise ValueError('Operación no válida.')
        eid=_id()
        with self.db.connect() as c:
            c.execute('INSERT INTO sync_outbox(event_id,firm_id,entity_type,entity_id,operation,created_at) VALUES(?,?,?,?,?,?)',
                      (eid,self.firm_id,entity_type.strip(),entity_id.strip(),operation,_now()))
        return eid
    @_requires("sync.read")
    def list_outbox(self, status: str|None=None, limit: int=500) -> list[dict]:
        if not 1 <= limit <= 5000: raise ValueError('El límite debe estar entre 1 y 5000.')
        sql='SELECT * FROM sync_outbox WHERE firm_id=?'; args=[self.firm_id]
        if status:
            sql+=' AND status=?'; args.append(status)
        sql+=' ORDER BY created_at,event_id LIMIT ?'; args.append(limit)
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("sync.read")
    def counts(self) -> dict:
        with self.db.connect() as c:
            rows=c.execute('SELECT status,COUNT(*) n FROM sync_outbox WHERE firm_id=? GROUP BY status',(self.firm_id,)).fetchall()
            result={s:0 for s in ('Pendiente','En proceso','Sincronizado','Error','Conflicto')}
            result.update({r['status']:r['n'] for r in rows})
            result['conflictos_abiertos']=c.execute("SELECT COUNT(*) FROM sync_conflicts WHERE firm_id=? AND status='Pendiente de resolución'",(self.firm_id,)).fetchone()[0]
            return result
    @_requires("sync.manage")
    def mark_result(self,event_id: str, status: str, *, error: str='', remote_revision: str=''):
        if status not in ('Pendiente','En proceso','Sincronizado','Error','Conflicto'): raise ValueError('Estado de sincronización no válido.')
        with self.db.connect() as c:
            cur=c.execute('UPDATE sync_outbox SET status=?,attempts=attempts+1,last_error=?,remote_revision=? WHERE firm_id=? AND event_id=?',
                          (status,error[:1000],remote_revision,self.firm_id,event_id))
            if cur.rowcount!=1: raise ValueError('Evento de sincronización no encontrado en esta firma.')
    @_requires("sync.manage")
    def register_conflict(self,event_id: str, *, remote_revision: str='', remote_payload: dict|str|None=None, local_payload: dict|str|None=None) -> str:
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM sync_outbox WHERE firm_id=? AND event_id=?',(self.firm_id,event_id)).fetchone()
            if not row: raise ValueError('Evento local no encontrado en esta firma.')
            cid=_id(); dump=lambda x: json.dumps(x,ensure_ascii=False,sort_keys=True) if isinstance(x,(dict,list)) else str(x or '')
            c.execute('INSERT INTO sync_conflicts(id,firm_id,entity_type,entity_id,local_event_id,remote_revision,remote_payload,local_payload,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
                      (cid,self.firm_id,row['entity_type'],row['entity_id'],event_id,remote_revision,dump(remote_payload),dump(local_payload),_now()))
            c.execute("UPDATE sync_outbox SET status='Conflicto',remote_revision=?,last_error='Requiere resolución explícita' WHERE firm_id=? AND event_id=?",(remote_revision,self.firm_id,event_id))
            return cid
    @_requires("sync.read")
    def list_conflicts(self, open_only: bool=True) -> list[dict]:
        sql='SELECT * FROM sync_conflicts WHERE firm_id=?'; args=[self.firm_id]
        if open_only: sql+=" AND status='Pendiente de resolución'"
        sql+=' ORDER BY created_at DESC'
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("sync.manage")
    def resolve_conflict(self, conflict_id: str, resolution: str, note: str=''):
        if resolution not in ('Resuelto conservando local','Resuelto conservando remoto','Resuelto manualmente'):
            raise ValueError('Resolución no válida.')
        if not note.strip(): raise ValueError('Explica la resolución para mantener trazabilidad.')
        with self.db.connect() as c:
            row=c.execute("SELECT local_event_id FROM sync_conflicts WHERE firm_id=? AND id=? AND status='Pendiente de resolución'",(self.firm_id,conflict_id)).fetchone()
            if not row: raise ValueError('Conflicto no encontrado o ya resuelto.')
            c.execute('UPDATE sync_conflicts SET status=?,resolution_note=?,resolved_at=? WHERE firm_id=? AND id=?',(resolution,note.strip(),_now(),self.firm_id,conflict_id))
            # Mark the original event as pending only when local data is retained or merged manually.
            if resolution in ('Resuelto conservando local','Resuelto manualmente'):
                c.execute("UPDATE sync_outbox SET status='Pendiente',last_error='' WHERE firm_id=? AND event_id=?",(self.firm_id,row['local_event_id']))
            else:
                c.execute("UPDATE sync_outbox SET status='Sincronizado',last_error='' WHERE firm_id=? AND event_id=?",(self.firm_id,row['local_event_id']))
    @_requires("sync.manage")
    def build_transport_batch(self, limit: int=100) -> list[dict]:
        """Construye un lote serializable para un adaptador remoto; no realiza red.

        Incluye idempotency_key y hash del contenido canónico. Los secretos se
        excluyen por nombre de campo; el servidor debe volver a validar todo.
        """
        if not 1 <= limit <= 500: raise ValueError('El lote debe contener entre 1 y 500 eventos.')
        with self.db.connect() as c:
            events=c.execute("SELECT * FROM sync_outbox WHERE firm_id=? AND status IN ('Pendiente','Error') ORDER BY created_at,event_id LIMIT ?",(self.firm_id,limit)).fetchall()
            batch=[]
            for ev in events:
                payload=None
                table=next((t for t,e in ENTITY_TABLES.items() if e==ev['entity_type']),None)
                if table:
                    exists=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
                    if exists:
                        row=c.execute(f'SELECT * FROM "{table}" WHERE firm_id=? AND id=?',(self.firm_id,ev['entity_id'])).fetchone()
                        if row is not None:
                            payload={k:row[k] for k in row.keys() if not any(secret in k.lower() for secret in ('password','passwd','token','secret','private_key','credential'))}
                envelope={'event_id':ev['event_id'],'idempotency_key':ev['event_id'],'firm_id':self.firm_id,
                          'entity_type':ev['entity_type'],'entity_id':ev['entity_id'],'operation':ev['operation'],
                          'local_revision':ev['local_revision'],'created_at':ev['created_at'],'payload':payload}
                canonical=json.dumps(envelope,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
                envelope['payload_sha256']=hashlib.sha256(canonical).hexdigest()
                batch.append(envelope)
            return batch

    @_requires("sync.manage")
    def acknowledge_remote(self, results: list[dict]) -> dict:
        """Aplica respuestas verificables por event_id; no confía en IDs de otra firma."""
        if not isinstance(results,list): raise ValueError('Las respuestas deben ser una lista.')
        accepted=0; rejected=0
        for result in results:
            if not isinstance(result,dict): rejected+=1; continue
            event_id=str(result.get('event_id',''))
            status=result.get('status')
            if status not in ('Sincronizado','Error','Conflicto'):
                rejected+=1; continue
            try:
                self.mark_result(event_id,status,error=str(result.get('error','')),remote_revision=str(result.get('remote_revision','')))
                accepted+=1
            except ValueError:
                rejected+=1
        return {'accepted':accepted,'rejected':rejected}

