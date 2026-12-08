"""Gestión de correo local/offline y envío SMTP explícito con TLS.
No guarda credenciales. La sincronización IMAP/OAuth requiere configurar y probar el proveedor.
"""
from __future__ import annotations
import json, smtplib, ssl, uuid
from email.message import EmailMessage
from datetime import datetime, timezone
from .database import Database
from .service import _requires

STATUSES = ('Borrador','En cola','Enviado','Recibido','Error','Archivado')
DIRECTIONS = ('Entrante','Saliente')
def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

class EmailService:
    def __init__(self, db: Database, firm_id: str, actor_id: str='usuario-local-prototipo'):
        self.db,self.firm_id,self.actor_id=db,firm_id,actor_id
        self.role: str | None = None
        self.session_required = False  # True en la aplicación interactiva; False solo para mantenimiento/pruebas aisladas.
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS email_messages(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), direction TEXT NOT NULL CHECK(direction IN ('Entrante','Saliente')),
              sender TEXT NOT NULL DEFAULT '', recipients TEXT NOT NULL DEFAULT '', cc TEXT NOT NULL DEFAULT '', subject TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
              status TEXT NOT NULL DEFAULT 'Borrador' CHECK(status IN ('Borrador','En cola','Enviado','Recibido','Error','Archivado')),
              client_id TEXT, case_id TEXT, external_message_id TEXT NOT NULL DEFAULT '', attachments_json TEXT NOT NULL DEFAULT '[]',
              error_text TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL DEFAULT '', sent_at TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_email_firm_status ON email_messages(firm_id,status,direction,created_at);
            CREATE INDEX IF NOT EXISTS idx_email_firm_subject ON email_messages(firm_id,subject);
            ''')
    def set_session(self, actor_id: str, role: str) -> None:
        """Asocia el correo local a la sesión autenticada de ALTIOR."""
        self.actor_id, self.role = actor_id, role

    def require_permission(self, permission: str) -> None:
        # Sin rol solo se permite mantenimiento/migración y pruebas aisladas.
        if self.role is None:
            if self.session_required:
                raise PermissionError("Se requiere una sesión autenticada para esta operación.")
            return  # Modo de mantenimiento/migración o prueba aislada explícita.
        from .security import UserService
        if not UserService.allowed(self.role, permission):
            raise PermissionError(f"Permiso insuficiente para esta operación: {permission}.")

    def _audit(self,c,mid,action,details=''):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'email',mid,action,details))
    def _validate_links(self,c,client_id,case_id):
        if client_id and not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,client_id)).fetchone(): raise ValueError('Cliente no válido para esta firma.')
        if case_id:
            row=c.execute('SELECT client_id FROM cases WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,case_id)).fetchone()
            if not row: raise ValueError('Expediente no válido para esta firma.')
            if client_id and row['client_id']!=client_id: raise ValueError('El cliente no corresponde al expediente.')
    @_requires("communications.send")
    def create_draft(self, recipients:str, subject:str, body:str, *, sender:str='', cc:str='', client_id:str|None=None, case_id:str|None=None, attachments:list[str]|None=None)->str:
        recipients=recipients.strip(); subject=subject.strip()
        if not recipients or '@' not in recipients: raise ValueError('Indica al menos un destinatario con correo válido.')
        if not subject: raise ValueError('El asunto es obligatorio.')
        mid=_id()
        with self.db.connect() as c:
            self._validate_links(c,client_id,case_id)
            c.execute('INSERT INTO email_messages(id,firm_id,direction,sender,recipients,cc,subject,body,status,client_id,case_id,attachments_json) VALUES(?,?,\'Saliente\',?,?,?,?,? ,\'Borrador\',?,?,?)',
                      (mid,self.firm_id,sender.strip(),recipients,cc.strip(),subject,body,client_id,case_id,json.dumps(attachments or [])))
            self._audit(c,mid,'draft_created',subject)
        return mid
    @_requires("communications.send")
    def queue(self, message_id:str):
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM email_messages WHERE firm_id=? AND id=?',(self.firm_id,message_id)).fetchone()
            if not row: raise ValueError('Correo no encontrado en esta firma.')
            if row['direction']!='Saliente' or row['status'] not in ('Borrador','Error'): raise ValueError('Solo se pueden poner en cola borradores o correos con error.')
            c.execute("UPDATE email_messages SET status='En cola',error_text='',updated_at=? WHERE firm_id=? AND id=?",(_now(),self.firm_id,message_id))
            self._audit(c,message_id,'queued')
    @_requires("communications.read")
    def record_received(self, sender:str, recipients:str, subject:str, body:str, *, external_message_id:str, received_at:str|None=None, client_id:str|None=None, case_id:str|None=None, attachments:list[str]|None=None)->str:
        if not external_message_id.strip(): raise ValueError('El identificador externo es obligatorio para evitar duplicados.')
        mid=_id()
        with self.db.connect() as c:
            old=c.execute('SELECT id FROM email_messages WHERE firm_id=? AND external_message_id=? AND direction=\'Entrante\'',(self.firm_id,external_message_id)).fetchone()
            if old:return old['id']
            self._validate_links(c,client_id,case_id)
            c.execute('INSERT INTO email_messages(id,firm_id,direction,sender,recipients,subject,body,status,client_id,case_id,external_message_id,attachments_json,received_at) VALUES(?,?,\'Entrante\',?,?,?,?,\'Recibido\',?,?,?,?,?)',
                      (mid,self.firm_id,sender.strip(),recipients.strip(),subject.strip(),body,client_id,case_id,external_message_id,json.dumps(attachments or []),received_at or _now()))
            self._audit(c,mid,'received_imported',external_message_id)
        return mid
    @_requires("communications.read")
    def list_messages(self, search:str='', status:str|None=None, direction:str|None=None, include_archived:bool=False):
        sql='SELECT e.*,cl.full_name AS client_name,ca.case_code FROM email_messages e LEFT JOIN clients cl ON cl.id=e.client_id AND cl.firm_id=e.firm_id LEFT JOIN cases ca ON ca.id=e.case_id AND ca.firm_id=e.firm_id WHERE e.firm_id=?';args=[self.firm_id]
        if not include_archived: sql+=" AND e.status!='Archivado'"
        if status:
            if status not in STATUSES: raise ValueError('Estado no válido.')
            sql+=' AND e.status=?';args.append(status)
        if direction:
            if direction not in DIRECTIONS: raise ValueError('Dirección no válida.')
            sql+=' AND e.direction=?';args.append(direction)
        if search.strip():
            q='%'+search.strip()+'%';sql+=' AND (e.sender LIKE ? OR e.recipients LIKE ? OR e.subject LIKE ? OR e.body LIKE ? OR cl.full_name LIKE ? OR ca.case_code LIKE ?)';args.extend([q]*6)
        sql+=' ORDER BY COALESCE(NULLIF(e.received_at,\'\'),NULLIF(e.sent_at,\'\'),e.created_at) DESC'
        with self.db.connect() as c:return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("communications.send")
    def archive(self,message_id:str):
        with self.db.connect() as c:
            cur=c.execute("UPDATE email_messages SET status='Archivado',updated_at=? WHERE firm_id=? AND id=?",(_now(),self.firm_id,message_id))
            if not cur.rowcount: raise ValueError('Correo no encontrado en esta firma.')
            self._audit(c,message_id,'archived')
    @_requires("communications.send")
    def send_queued_smtp(self,message_id:str, *, host:str, port:int, username:str, password:str, sender:str, timeout:int=20)->str:
        """Envía un mensaje en cola por SMTP STARTTLS. Credenciales solo en memoria.
        No se debe usar contraseña normal de Gmail/Outlook; usar OAuth o contraseña de aplicación cuando el proveedor lo permita.
        """
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM email_messages WHERE firm_id=? AND id=?',(self.firm_id,message_id)).fetchone()
            if not row or row['status']!='En cola': raise ValueError('El mensaje no está en cola en esta firma.')
            data=dict(row)
        msg=EmailMessage();msg['From']=sender.strip();msg['To']=data['recipients'];
        if data['cc']:msg['Cc']=data['cc']
        msg['Subject']=data['subject'];msg.set_content(data['body'])
        for path in json.loads(data['attachments_json']):
            from pathlib import Path
            p=Path(path).expanduser().resolve()
            if not p.is_file(): raise ValueError(f'No existe el adjunto: {p.name}')
            import mimetypes
            typ,_=mimetypes.guess_type(p.name);maintype,subtype=(typ or 'application/octet-stream').split('/',1)
            msg.add_attachment(p.read_bytes(),maintype=maintype,subtype=subtype,filename=p.name)
        try:
            context=ssl.create_default_context()
            with smtplib.SMTP(host,port,timeout=timeout) as server:
                server.ehlo();server.starttls(context=context);server.ehlo();server.login(username,password)
                refused=server.send_message(msg)
                if refused: raise RuntimeError('El servidor rechazó uno o más destinatarios.')
        except Exception as exc:
            with self.db.connect() as c:
                c.execute("UPDATE email_messages SET status='Error',error_text=?,updated_at=? WHERE firm_id=? AND id=?",(str(exc)[:1000],_now(),self.firm_id,message_id));self._audit(c,message_id,'send_failed',str(exc)[:200])
            raise
        provider_id=msg.get('Message-ID','')
        with self.db.connect() as c:
            c.execute("UPDATE email_messages SET status='Enviado',sender=?,external_message_id=?,sent_at=?,updated_at=? WHERE firm_id=? AND id=?",(sender.strip(),provider_id,_now(),_now(),self.firm_id,message_id));self._audit(c,message_id,'sent',provider_id)
        return provider_id
