"""Control local de licencias y pagos declarados; no procesa cobros ni verifica bancos."""
from __future__ import annotations
from .service import _requires
import json, uuid
from datetime import date, datetime, timezone, timedelta
from .database import Database

PLANS = {
    'Inicial': {'seats': 1, 'features': 'Clientes, expedientes, agenda y documentos'},
    'Profesional': {'seats': 3, 'features': 'Módulos jurídicos y financieros'},
    'Equipo': {'seats': 10, 'features': 'Equipo y administración de firma'},
    'Empresarial': {'seats': 50, 'features': 'Configuración empresarial sujeta a contrato'},
}
PAYMENT_METHODS = ('Transferencia bancaria','Depósito bancario','Tarjeta mediante pasarela','PayPal u otro proveedor')
PAYMENT_STATUSES = ('Pendiente de revisión','Verificado manualmente','Rechazado','Reembolsado')

def _id(): return str(uuid.uuid4())
def _now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def _valid_date(value, label):
    try: date.fromisoformat(value)
    except (TypeError, ValueError): raise ValueError(f'{label} debe tener formato AAAA-MM-DD.')

class LicensingService:
    """Registro de licencia por firma. El estado de licencia nunca elimina ni bloquea la recuperación de datos."""
    def __init__(self, db: Database, firm_id: str, actor_id: str='usuario-local-prototipo'):
        self.db,self.firm_id,self.actor_id=db,firm_id,actor_id
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS firm_licenses(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL UNIQUE REFERENCES firms(id), plan_name TEXT NOT NULL DEFAULT 'Inicial',
              seat_limit INTEGER NOT NULL DEFAULT 1 CHECK(seat_limit>0), status TEXT NOT NULL DEFAULT 'Prueba',
              starts_on TEXT NOT NULL, expires_on TEXT NOT NULL, auto_renew INTEGER NOT NULL DEFAULT 0 CHECK(auto_renew IN (0,1)),
              provider TEXT NOT NULL DEFAULT '', provider_customer_ref TEXT NOT NULL DEFAULT '', last_verified_at TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS license_payments(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), license_id TEXT NOT NULL,
              amount_cents INTEGER NOT NULL CHECK(amount_cents>0), currency TEXT NOT NULL DEFAULT 'USD',
              payment_method TEXT NOT NULL, provider_reference TEXT NOT NULL DEFAULT '', evidence_note TEXT NOT NULL DEFAULT '',
              status TEXT NOT NULL DEFAULT 'Pendiente de revisión' CHECK(status IN ('Pendiente de revisión','Verificado manualmente','Rechazado','Reembolsado')),
              verified_by TEXT NOT NULL DEFAULT '', verified_at TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
              FOREIGN KEY(firm_id,license_id) REFERENCES firm_licenses(firm_id,id), UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_license_payments_firm_date ON license_payments(firm_id,created_at);
            ''')
            row=c.execute('SELECT id FROM firm_licenses WHERE firm_id=?',(firm_id,)).fetchone()
            if not row:
                today=date.today(); lid=_id()
                c.execute('INSERT INTO firm_licenses(id,firm_id,plan_name,seat_limit,status,starts_on,expires_on,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',
                          (lid,firm_id,'Inicial',1,'Prueba',today.isoformat(),(today+timedelta(days=365)).isoformat(),_now(),_now()))
    @_requires("license.manage")
    def get_license(self):
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM firm_licenses WHERE firm_id=?',(self.firm_id,)).fetchone()
            if not row: raise ValueError('No existe licencia para esta firma.')
            result=dict(row); today=date.today().isoformat()
            if result['status'] in ('Activa','Prueba') and result['expires_on'] < today: result['effective_status']='Vencida'
            else: result['effective_status']=result['status']
            result['data_access_note']='Los datos locales no se eliminan ni se bloquea su recuperación por vencimiento.'
            return result
    @_requires("license.manage")
    def set_license(self, plan_name:str, starts_on:str, expires_on:str, *, status:str='Activa', provider:str='', provider_customer_ref:str='', auto_renew:bool=False, evidence_note:str=''):
        if plan_name not in PLANS: raise ValueError('Plan no reconocido.')
        if status not in ('Prueba','Activa','Suspendida','Cancelada'): raise ValueError('Estado de licencia no válido.')
        _valid_date(starts_on,'La fecha inicial'); _valid_date(expires_on,'La fecha de expiración')
        if expires_on < starts_on: raise ValueError('La expiración no puede ser anterior al inicio.')
        if not isinstance(auto_renew,bool): raise ValueError('La renovación automática debe ser booleana.')
        now=_now()
        with self.db.connect() as c:
            row=c.execute('SELECT id FROM firm_licenses WHERE firm_id=?',(self.firm_id,)).fetchone()
            c.execute('UPDATE firm_licenses SET plan_name=?,seat_limit=?,status=?,starts_on=?,expires_on=?,auto_renew=?,provider=?,provider_customer_ref=?,updated_at=? WHERE firm_id=?',
                      (plan_name,PLANS[plan_name]['seats'],status,starts_on,expires_on,int(auto_renew),provider.strip(),provider_customer_ref.strip(),now,self.firm_id))
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',
                      (_id(),self.firm_id,self.actor_id,'license',row['id'],'license_updated',json.dumps({'plan':plan_name,'status':status,'expires_on':expires_on,'evidence_note':evidence_note[:500]},ensure_ascii=False)))
    @_requires("license.manage")
    def record_payment(self, amount, method:str, *, provider_reference:str='', evidence_note:str='') -> str:
        from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
        try: cents=int((Decimal(str(amount)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))*100)
        except (InvalidOperation, ValueError): raise ValueError('Ingrese un importe válido.')
        if cents<=0: raise ValueError('El importe debe ser mayor que cero.')
        if method not in PAYMENT_METHODS: raise ValueError('Método de pago no reconocido.')
        if any(x in (provider_reference+' '+evidence_note).lower() for x in ('cvv','cvc','contraseña','password','token=')):
            raise ValueError('No registres claves, CVV, contraseñas ni tokens en la referencia o evidencia.')
        pid=_id(); license_id=self.get_license()['id']
        with self.db.connect() as c:
            c.execute('INSERT INTO license_payments(id,firm_id,license_id,amount_cents,payment_method,provider_reference,evidence_note,created_at) VALUES(?,?,?,?,?,?,?,?)',
                      (pid,self.firm_id,license_id,cents,method,provider_reference.strip()[:250],evidence_note.strip()[:1000],_now()))
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'license_payment',pid,'payment_recorded','Pendiente de revisión; no es confirmación bancaria.'))
        return pid
    @_requires("license.manage")
    def review_payment(self, payment_id:str, status:str, *, reviewer:str, evidence_note:str=''):
        if status not in PAYMENT_STATUSES: raise ValueError('Estado de pago no válido.')
        if status=='Verificado manualmente' and (not reviewer.strip() or not evidence_note.strip()):
            raise ValueError('La verificación manual requiere responsable y evidencia de conciliación.')
        with self.db.connect() as c:
            row=c.execute('SELECT * FROM license_payments WHERE firm_id=? AND id=?',(self.firm_id,payment_id)).fetchone()
            if not row: raise ValueError('Pago no encontrado en esta firma.')
            if row['status']!='Pendiente de revisión': raise ValueError('Sólo se pueden revisar pagos pendientes.')
            c.execute('UPDATE license_payments SET status=?,verified_by=?,verified_at=?,evidence_note=? WHERE firm_id=? AND id=?',
                      (status,reviewer.strip(),_now() if status=='Verificado manualmente' else '',(row['evidence_note']+' | '+evidence_note.strip()).strip(' |')[:1500],self.firm_id,payment_id))
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(_id(),self.firm_id,self.actor_id,'license_payment',payment_id,'payment_reviewed',json.dumps({'status':status,'reviewer':reviewer.strip()},ensure_ascii=False)))
    @_requires("license.manage")
    def list_payments(self):
        with self.db.connect() as c:return [dict(r) for r in c.execute('SELECT * FROM license_payments WHERE firm_id=? ORDER BY created_at DESC',(self.firm_id,)).fetchall()]
