"""Reconciliación conservadora de eventos remotos, solo tras revisión explícita.

Solo aplica clientes, expedientes y agenda. Otros tipos permanecen en la bandeja
hasta que exista un adaptador específico con sus reglas de negocio.
"""
from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from .database import Database
from .service import _requires

_ALLOWED = {
    'client': ('clients', {'id','full_name','identification','email','phone','notes','archived_at','created_at','updated_at'}),
    'case': ('cases', {'id','client_id','case_code','process_number','matter','procedure_type','opposing_party','authority','instance','judge','status','start_date','notes','archived_at','created_at','updated_at'}),
    'agenda_item': ('agenda_items', {'id','case_id','client_id','item_type','title','description','due_at','priority','status','responsible','created_at','updated_at'}),
}

def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

class SyncReconciler:
    def __init__(self, db: Database, firm_id: str, actor_id: str='sync-reviewer'):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with db.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS sync_reconciliation_conflicts(
                id TEXT PRIMARY KEY, firm_id TEXT NOT NULL, event_id TEXT NOT NULL, entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL, local_json TEXT NOT NULL, remote_json TEXT NOT NULL,
                reason TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Pendiente')''')

    @_requires("sync.manage")
    def apply_reviewed(self, event_id: str) -> dict:
        """Aplica un evento previamente marcado Revisado; conflictos nunca sobrescriben local."""
        with self.db.connect() as c:
            ev = c.execute("SELECT * FROM sync_inbox WHERE firm_id=? AND event_id=?", (self.firm_id,event_id)).fetchone()
            if not ev: raise ValueError('Evento no encontrado en esta firma.')
            if ev['status'] != 'Revisado': raise ValueError('Primero debe marcarse Revisado con una justificación.')
            kind = ev['entity_type']
            if kind not in _ALLOWED: raise ValueError('Esta entidad aún no dispone de adaptador seguro de aplicación.')
            table, allowed = _ALLOWED[kind]
            payload = json.loads(ev['payload_json'])
            if not isinstance(payload, dict): raise ValueError('El contenido remoto debe ser un objeto JSON.')
            if payload.get('id') and str(payload['id']) != ev['entity_id']:
                raise ValueError('El identificador del contenido no coincide con el evento.')
            payload = {k:v for k,v in payload.items() if k in allowed}
            if not payload.get('id'): payload['id'] = ev['entity_id']
            if ev['operation'] not in ('INSERT','UPDATE','DELETE'): raise ValueError('Operación remota no permitida.')
            current = c.execute(f'SELECT * FROM {table} WHERE firm_id=? AND id=?',(self.firm_id,ev['entity_id'])).fetchone()
            if ev['operation'] == 'DELETE':
                if not current:
                    c.execute("UPDATE sync_inbox SET status='Aplicado' WHERE firm_id=? AND event_id=?",(self.firm_id,event_id))
                    return {'status':'Aplicado','action':'no-op; registro ya no existe'}
                if kind == 'client': c.execute("UPDATE clients SET archived_at=COALESCE(archived_at,?),updated_at=? WHERE firm_id=? AND id=?",(_now(),_now(),self.firm_id,ev['entity_id']))
                elif kind == 'case': c.execute("UPDATE cases SET status='Archivado',archived_at=COALESCE(archived_at,?),updated_at=? WHERE firm_id=? AND id=?",(_now(),_now(),self.firm_id,ev['entity_id']))
                else: c.execute("UPDATE agenda_items SET status='Cancelada',updated_at=? WHERE firm_id=? AND id=?",(_now(),self.firm_id,ev['entity_id']))
                self._audit(c,kind,ev['entity_id'],'sync_remote_archive',event_id)
                c.execute("UPDATE sync_inbox SET status='Aplicado' WHERE firm_id=? AND event_id=?",(self.firm_id,event_id))
                return {'status':'Aplicado','action':'archived'}
            # Do not overwrite an existing row unless its content is already identical.
            if current:
                local = dict(current)
                comparable = {k:v for k,v in payload.items() if k != 'firm_id'}
                same = all(k in local and local[k] == v for k,v in comparable.items())
                if same:
                    c.execute("UPDATE sync_inbox SET status='Aplicado' WHERE firm_id=? AND event_id=?",(self.firm_id,event_id))
                    return {'status':'Aplicado','action':'identical; no-op'}
                cid=str(uuid.uuid4())
                c.execute('INSERT INTO sync_reconciliation_conflicts(id,firm_id,event_id,entity_type,entity_id,local_json,remote_json,reason,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
                          (cid,self.firm_id,event_id,kind,ev['entity_id'],json.dumps(local,ensure_ascii=False,sort_keys=True),json.dumps(payload,ensure_ascii=False,sort_keys=True),'El registro local ya existe y difiere; no se sobrescribió.',_now()))
                return {'status':'Conflicto','conflict_id':cid,'action':'no overwrite'}
            # Foreign-key validation and firm scoping before insert.
            if kind == 'case':
                client_id = payload.get('client_id')
                if not client_id or not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=?',(self.firm_id,client_id)).fetchone():
                    raise ValueError('No se puede aplicar: el cliente asociado no existe en esta firma.')
                required=('case_code','matter')
                if any(not payload.get(x) for x in required): raise ValueError('El expediente remoto no contiene código y materia obligatorios.')
                if payload.get('status','Iniciado') not in ('Iniciado','En trámite','Suspendido','Finalizado','Archivado'): raise ValueError('Estado de expediente no válido.')
            if kind == 'agenda_item':
                if payload.get('case_id') and not c.execute('SELECT 1 FROM cases WHERE firm_id=? AND id=?',(self.firm_id,payload['case_id'])).fetchone(): raise ValueError('El expediente de la agenda no pertenece a esta firma.')
                if payload.get('client_id') and not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=?',(self.firm_id,payload['client_id'])).fetchone(): raise ValueError('El cliente de la agenda no pertenece a esta firma.')
                if not all(payload.get(x) for x in ('item_type','title','due_at')): raise ValueError('La tarea remota no contiene tipo, título y fecha obligatorios.')
            if kind == 'client' and not payload.get('full_name'): raise ValueError('El cliente remoto no contiene nombre obligatorio.')
            payload['firm_id'] = self.firm_id
            cols=list(payload.keys())
            # All column names are selected from the allowlist above.
            placeholders=','.join('?' for _ in cols)
            c.execute(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})",[payload[x] for x in cols])
            self._audit(c,kind,ev['entity_id'],'sync_remote_insert',event_id)
            c.execute("UPDATE sync_inbox SET status='Aplicado' WHERE firm_id=? AND event_id=?",(self.firm_id,event_id))
            return {'status':'Aplicado','action':'inserted'}

    def _audit(self,c,kind,entity_id,action,event_id):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',
                  (str(uuid.uuid4()),self.firm_id,self.actor_id,kind,entity_id,action,json.dumps({'event_id':event_id},sort_keys=True)))

    @_requires("sync.read")
    def list_conflicts(self):
        with self.db.connect() as c:
            return [dict(r) for r in c.execute("SELECT * FROM sync_reconciliation_conflicts WHERE firm_id=? AND status='Pendiente' ORDER BY created_at",(self.firm_id,)).fetchall()]
    @_requires("sync.manage")
    def resolve_conflict(self, conflict_id: str, decision: str, justification: str) -> dict:
        """Resuelve un conflicto explícitamente: conservar local o aceptar remoto.

        Nunca permite resolver sin justificación y solo actualiza columnas incluidas
        en la lista permitida para el tipo de entidad.
        """
        decision = (decision or '').strip().lower()
        justification = (justification or '').strip()
        if decision not in ('local', 'remoto'):
            raise ValueError("La decisión debe ser 'local' o 'remoto'.")
        if len(justification) < 8:
            raise ValueError('Registre una justificación de al menos 8 caracteres.')
        with self.db.connect() as c:
            conflict = c.execute(
                "SELECT * FROM sync_reconciliation_conflicts WHERE firm_id=? AND id=? AND status='Pendiente'",
                (self.firm_id, conflict_id)).fetchone()
            if not conflict:
                raise ValueError('Conflicto pendiente no encontrado en esta firma.')
            kind = conflict['entity_type']
            if kind not in _ALLOWED:
                raise ValueError('La entidad no tiene reglas de resolución configuradas.')
            table, allowed = _ALLOWED[kind]
            action = 'keep_local'
            if decision == 'remoto':
                remote = json.loads(conflict['remote_json'])
                if not isinstance(remote, dict):
                    raise ValueError('El contenido remoto no es un objeto válido.')
                remote = {k: v for k, v in remote.items() if k in allowed and k not in ('id','created_at')}
                if not remote:
                    raise ValueError('No hay campos remotos permitidos para actualizar.')
                current = c.execute(f'SELECT * FROM {table} WHERE firm_id=? AND id=?',
                                    (self.firm_id, conflict['entity_id'])).fetchone()
                if not current:
                    raise ValueError('El registro local ya no existe; no se aplicó el remoto.')
                # Validate references within the same firm before update.
                if kind == 'case':
                    client_id = remote.get('client_id', current['client_id'])
                    if not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=?', (self.firm_id, client_id)).fetchone():
                        raise ValueError('El cliente asociado no existe en esta firma.')
                    status = remote.get('status', current['status'])
                    if status not in ('Iniciado','En trámite','Suspendido','Finalizado','Archivado'):
                        raise ValueError('Estado de expediente no válido.')
                if kind == 'agenda_item':
                    case_id = remote.get('case_id', current['case_id'])
                    client_id = remote.get('client_id', current['client_id'])
                    if case_id and not c.execute('SELECT 1 FROM cases WHERE firm_id=? AND id=?', (self.firm_id, case_id)).fetchone():
                        raise ValueError('El expediente asociado no pertenece a esta firma.')
                    if client_id and not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=?', (self.firm_id, client_id)).fetchone():
                        raise ValueError('El cliente asociado no pertenece a esta firma.')
                if kind == 'client' and not remote.get('full_name', current['full_name']):
                    raise ValueError('El nombre del cliente no puede quedar vacío.')
                fields = list(remote.keys())
                assignments = ','.join(f'{field}=?' for field in fields)
                values = [remote[field] for field in fields]
                if 'updated_at' in allowed:
                    assignments += ',updated_at=?'; values.append(_now())
                values.extend([self.firm_id, conflict['entity_id']])
                c.execute(f'UPDATE {table} SET {assignments} WHERE firm_id=? AND id=?', values)
                action = 'accept_remote'
            c.execute("UPDATE sync_reconciliation_conflicts SET status=?, reason=reason || ? WHERE firm_id=? AND id=?",
                      ('Resuelto local' if decision == 'local' else 'Resuelto remoto',
                       ' | Resolución: '+decision+'; Justificación: '+justification, self.firm_id, conflict_id))
            c.execute("UPDATE sync_inbox SET status=? WHERE firm_id=? AND event_id=?",
                      ('Aplicado', self.firm_id, conflict['event_id']))
            self._audit(c, kind, conflict['entity_id'], 'sync_conflict_'+action, conflict['event_id'])
            return {'status':'Resuelto', 'decision':decision, 'entity_type':kind, 'entity_id':conflict['entity_id']}

