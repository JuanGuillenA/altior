"""Registro local de comunicaciones WhatsApp y enlaces wa.me.
No envía mensajes automáticamente ni suplanta la API oficial de WhatsApp Business.
"""
from __future__ import annotations
import re, uuid, urllib.parse
from datetime import datetime, timezone
from .database import Database
from .service import _requires

STATUSES = ("Borrador", "Preparado para abrir", "Registrado como enviado por usuario", "Fallido", "Archivado")

def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")

def normalize_phone(phone: str, default_country_code: str = "593") -> str:
    """Return digits for wa.me. Ecuador national numbers beginning with 0 are normalized to +593."""
    raw = phone.strip()
    if not raw: raise ValueError("El teléfono del cliente es obligatorio.")
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("00"): digits = digits[2:]
    if digits.startswith("0") and default_country_code == "593": digits = default_country_code + digits[1:]
    elif len(digits) == 9 and default_country_code == "593": digits = default_country_code + digits
    if not (8 <= len(digits) <= 15): raise ValueError("El teléfono debe incluir un código de país válido.")
    return digits

class WhatsAppService:
    def __init__(self, db: Database, firm_id: str, actor_id: str = "local-user"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        self.role: str | None = None
        self.session_required = False  # True en la aplicación interactiva; False solo para mantenimiento/pruebas aisladas.
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS whatsapp_contacts(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              phone_digits TEXT NOT NULL, consent_status TEXT NOT NULL DEFAULT 'No registrado'
                CHECK(consent_status IN ('No registrado','Autorizado','No autorizado','Revocado')),
              consent_note TEXT NOT NULL DEFAULT '', consent_updated_at TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), UNIQUE(firm_id,client_id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS whatsapp_messages(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              case_id TEXT, phone_digits TEXT NOT NULL, message_text TEXT NOT NULL,
              channel TEXT NOT NULL DEFAULT 'WhatsApp personal' CHECK(channel IN ('WhatsApp personal','WhatsApp Business')),
              status TEXT NOT NULL DEFAULT 'Borrador' CHECK(status IN ('Borrador','Preparado para abrir','Registrado como enviado por usuario','Fallido','Archivado')),
              external_reference TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')), updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id), UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_wa_firm_status ON whatsapp_messages(firm_id,status,created_at);
            ''')
            columns={row['name'] for row in c.execute('PRAGMA table_info(whatsapp_messages)').fetchall()}
            if 'channel' not in columns:
                c.execute("ALTER TABLE whatsapp_messages ADD COLUMN channel TEXT NOT NULL DEFAULT 'WhatsApp personal'")
    def set_session(self, actor_id: str, role: str) -> None:
        """Asocia las comunicaciones WhatsApp a la sesión autenticada."""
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

    def _audit(self,c,entity_id,action,details=''):
        c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'whatsapp',entity_id,action,details[:500]))
    @_requires("communications.send")
    def set_contact(self, client_id: str, phone: str, consent_status: str = 'No registrado', consent_note: str = '') -> str:
        if consent_status not in ('No registrado','Autorizado','No autorizado','Revocado'): raise ValueError('Estado de autorización no válido.')
        digits=normalize_phone(phone); now=_now()
        with self.db.connect() as c:
            if not c.execute('SELECT 1 FROM clients WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,client_id)).fetchone(): raise ValueError('Cliente no válido para esta firma.')
            old=c.execute('SELECT id FROM whatsapp_contacts WHERE firm_id=? AND client_id=?',(self.firm_id,client_id)).fetchone()
            if old:
                cid=old['id']; c.execute('UPDATE whatsapp_contacts SET phone_digits=?,consent_status=?,consent_note=?,consent_updated_at=? WHERE firm_id=? AND id=?',(digits,consent_status,consent_note.strip(),now,self.firm_id,cid))
            else:
                cid=_id(); c.execute('INSERT INTO whatsapp_contacts(id,firm_id,client_id,phone_digits,consent_status,consent_note,consent_updated_at) VALUES(?,?,?,?,?,?,?)',(cid,self.firm_id,client_id,digits,consent_status,consent_note.strip(),now))
            self._audit(c,cid,'contact_updated',f'consent={consent_status}')
            return cid
    @_requires("communications.send")
    def prepare_message(self, client_id: str, message_text: str, *, case_id: str|None=None, notes: str='', channel: str='WhatsApp personal') -> dict:
        message_text=message_text.strip()
        if not message_text: raise ValueError('El mensaje no puede estar vacío.')
        if channel not in ('WhatsApp personal','WhatsApp Business'): raise ValueError('Canal de WhatsApp no válido.')
        with self.db.connect() as c:
            contact=c.execute('SELECT * FROM whatsapp_contacts WHERE firm_id=? AND client_id=?',(self.firm_id,client_id)).fetchone()
            if not contact: raise ValueError('Registra primero el teléfono del cliente.')
            if contact['consent_status']!='Autorizado': raise ValueError('No se puede preparar el mensaje: no consta autorización vigente del cliente.')
            if case_id:
                case=c.execute('SELECT client_id FROM cases WHERE firm_id=? AND id=? AND archived_at IS NULL',(self.firm_id,case_id)).fetchone()
                if not case: raise ValueError('Expediente no válido para esta firma.')
                if case['client_id']!=client_id: raise ValueError('El cliente no corresponde al expediente.')
            mid=_id(); c.execute('INSERT INTO whatsapp_messages(id,firm_id,client_id,case_id,phone_digits,message_text,channel,status,notes) VALUES(?,?,?,?,?,?,?,?,?)',(mid,self.firm_id,client_id,case_id,contact['phone_digits'],message_text,channel,'Borrador',notes.strip()))
            self._audit(c,mid,'draft_created')
            return dict(c.execute('SELECT * FROM whatsapp_messages WHERE firm_id=? AND id=?',(self.firm_id,mid)).fetchone())
    @_requires("communications.send")
    def wa_url(self, message_id: str) -> str:
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM whatsapp_messages WHERE firm_id=? AND id=?',(self.firm_id,message_id)).fetchone()
            if not row: raise ValueError('Mensaje no encontrado en esta firma.')
            if row['status'] not in ('Borrador','Preparado para abrir'): raise ValueError('El mensaje ya no se puede abrir desde este estado.')
            consent=c.execute('SELECT consent_status FROM whatsapp_contacts WHERE firm_id=? AND client_id=?',(self.firm_id,row['client_id'])).fetchone()
            if not consent or consent['consent_status']!='Autorizado': raise ValueError('La autorización del cliente ya no está vigente.')
            c.execute("UPDATE whatsapp_messages SET status='Preparado para abrir',updated_at=? WHERE firm_id=? AND id=?",(_now(),self.firm_id,message_id)); self._audit(c,message_id,'prepared_for_user_send')
            return 'https://wa.me/'+row['phone_digits']+'?text='+urllib.parse.quote(row['message_text'],safe='')
    @_requires("communications.send")
    def record_user_sent(self, message_id: str, external_reference: str='', notes: str=''):
        with self.db.connect() as c:
            row=c.execute('SELECT status FROM whatsapp_messages WHERE firm_id=? AND id=?',(self.firm_id,message_id)).fetchone()
            if not row: raise ValueError('Mensaje no encontrado en esta firma.')
            if row['status']!='Preparado para abrir': raise ValueError('Primero prepara el mensaje para abrirlo en WhatsApp.')
            c.execute("UPDATE whatsapp_messages SET status='Registrado como enviado por usuario',external_reference=?,notes=?,updated_at=? WHERE firm_id=? AND id=?",(external_reference.strip(),notes.strip(),_now(),self.firm_id,message_id)); self._audit(c,message_id,'user_reported_sent',external_reference)
    @_requires("communications.read")
    def list_messages(self, search: str=''):
        sql='''SELECT m.*,cl.full_name AS client_name,ca.case_code FROM whatsapp_messages m JOIN clients cl ON cl.id=m.client_id AND cl.firm_id=m.firm_id LEFT JOIN cases ca ON ca.id=m.case_id AND ca.firm_id=m.firm_id WHERE m.firm_id=?'''; args=[self.firm_id]
        if search.strip():
            q='%'+search.strip()+'%';sql+=' AND (cl.full_name LIKE ? OR m.message_text LIKE ? OR ca.case_code LIKE ?)';args += [q,q,q]
        sql+=' ORDER BY m.created_at DESC'
        with self.db.connect() as c:return [dict(r) for r in c.execute(sql,args).fetchall()]
    @_requires("communications.send")
    def archive(self,message_id:str):
        with self.db.connect() as c:
            cur=c.execute("UPDATE whatsapp_messages SET status='Archivado',updated_at=? WHERE firm_id=? AND id=?",(_now(),self.firm_id,message_id))
            if not cur.rowcount: raise ValueError('Mensaje no encontrado en esta firma.')
            self._audit(c,message_id,'archived')
