"""Registro de conectores y configuración no secreta por firma."""
from __future__ import annotations
from .service import _requires
import uuid
from datetime import datetime, timezone
from .database import Database

CATALOG = {
 'satje':('SATJE / Función Judicial','Consulta autorizada, registro de actuaciones e importación de notificaciones'),
 'google_mail':('Gmail / Google Workspace','OAuth, lectura y envío de correo'),
 'microsoft_mail':('Outlook / Microsoft 365','Microsoft Graph / OAuth'),
 'whatsapp_business':('WhatsApp Business Platform','Mensajería oficial y webhooks de estado'),
 'sri_invoice':('Facturación electrónica SRI','Proveedor compatible, firma y autorización tributaria'),
 'e_signature':('Firma electrónica','Proveedor/certificado y validación criptográfica'),
 'payments':('Pasarela de pagos','Cobros seguros y webhooks firmados'),
 'cloud_sync':('Servidor de sincronización ALTIOR','API multiempresa, cambios incrementales y archivos privados'),
 'legal_ai':('IA jurídica','Proveedor, privacidad y citas de fuentes'),
 'legal_ocr':('OCR / actualización normativa','OCR de documentos y proceso de actualización de fuentes'),
}
STATUSES=('No configurada','Preparada para implementar','Requiere autorización','En pruebas','Activa verificada','Deshabilitada','Error')
def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

class IntegrationService:
 def __init__(self,db:Database,firm_id:str,actor_id:str='usuario-local-prototipo'):
  self.db,self.firm_id,self.actor_id=db,firm_id,actor_id
  with db.connect() as c:
   c.executescript('''CREATE TABLE IF NOT EXISTS integration_connections(
    id TEXT PRIMARY KEY,firm_id TEXT NOT NULL REFERENCES firms(id),provider_key TEXT NOT NULL,
    display_name TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT 'No configurada'
      CHECK(status IN ('No configurada','Preparada para implementar','Requiere autorización','En pruebas','Activa verificada','Deshabilitada','Error')),
    environment TEXT NOT NULL DEFAULT 'development' CHECK(environment IN ('development','sandbox','production')),
    base_url TEXT NOT NULL DEFAULT '',client_id TEXT NOT NULL DEFAULT '',scopes TEXT NOT NULL DEFAULT '',
    secret_reference TEXT NOT NULL DEFAULT '',external_account TEXT NOT NULL DEFAULT '',
    last_check_at TEXT NOT NULL DEFAULT '',verification_reference TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',notes TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
    UNIQUE(firm_id,provider_key),UNIQUE(firm_id,id));''')
   for key,(name,desc) in CATALOG.items():
    c.execute('INSERT OR IGNORE INTO integration_connections(id,firm_id,provider_key,display_name,description,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(_id(),firm_id,key,name,desc,_now(),_now()))
 @_requires("integrations.read")
 def list_all(self):
  with self.db.connect() as c:return [dict(r) for r in c.execute('SELECT * FROM integration_connections WHERE firm_id=? ORDER BY display_name',(self.firm_id,)).fetchall()]
 @_requires("integrations.manage")
 def configure(self,key:str,*,status:str|None=None,environment:str|None=None,base_url:str|None=None,client_id:str|None=None,scopes:str|None=None,secret_reference:str|None=None,external_account:str|None=None,notes:str|None=None):
  if key not in CATALOG:raise ValueError('Conector no reconocido.')
  if status is not None and status not in STATUSES:raise ValueError('Estado de integración no válido.')
  if environment is not None and environment not in ('development','sandbox','production'):raise ValueError('Entorno no válido.')
  if status=='Activa verificada':raise ValueError('El estado Activa verificada sólo se puede asignar tras una prueba técnica con evidencia verificable.')
  vals={'status':status,'environment':environment,'base_url':base_url,'client_id':client_id,'scopes':scopes,'secret_reference':secret_reference,'external_account':external_account,'notes':notes}
  with self.db.connect() as c:
   row=c.execute('SELECT * FROM integration_connections WHERE firm_id=? AND provider_key=?',(self.firm_id,key)).fetchone()
   if not row:raise ValueError('Conector no disponible para esta firma.')
   updates={k:v for k,v in vals.items() if v is not None}
   if updates.get('secret_reference') and any(x in updates['secret_reference'].lower() for x in ('password=','token=','secret=')):
    raise ValueError('No escribas secretos aquí; registra únicamente una referencia a un almacén seguro del sistema.')
   updates['updated_at']=_now()
   c.execute('UPDATE integration_connections SET '+','.join(f'{k}=?' for k in updates)+' WHERE firm_id=? AND provider_key=?',(*updates.values(),self.firm_id,key))
   c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'integration',row['id'],'configuration_updated',','.join(sorted(updates))))
 @_requires("integrations.manage")
 def record_verification(self,key:str,*,reference:str,success:bool,error:str=''):
  if not reference.strip():raise ValueError('Se requiere referencia de la prueba o evidencia técnica.')
  with self.db.connect() as c:
   row=c.execute('SELECT id FROM integration_connections WHERE firm_id=? AND provider_key=?',(self.firm_id,key)).fetchone()
   if not row:raise ValueError('Conector no disponible para esta firma.')
   status='Activa verificada' if success else 'Error'
   c.execute('UPDATE integration_connections SET status=?,last_check_at=?,verification_reference=?,last_error=?,updated_at=? WHERE firm_id=? AND provider_key=?',(status,_now(),reference.strip(),error.strip()[:1000],_now(),self.firm_id,key))
   c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'integration',row['id'],'verification_success' if success else 'verification_failed',reference.strip()[:300]))
 @_requires("integrations.read")
 def get(self,key:str):
  with self.db.connect() as c:
   r=c.execute('SELECT * FROM integration_connections WHERE firm_id=? AND provider_key=?',(self.firm_id,key)).fetchone();return dict(r) if r else None
