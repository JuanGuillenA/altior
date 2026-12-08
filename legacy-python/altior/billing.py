"""Facturación electrónica: borradores y estados verificables, sin simular autorización SRI."""
from __future__ import annotations
from .service import _requires
import json, sqlite3, uuid
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
from .database import Database

STATUSES = ("Borrador", "Pendiente de envío", "Enviado al proveedor", "Autorizada", "Rechazada", "Anulada")

def _id() -> str: return str(uuid.uuid4())
def _now() -> str: return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _cents(value: str | int | float | Decimal) -> int:
    try: amount=Decimal(str(value).strip()).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError): raise ValueError("Ingrese un importe válido.")
    if not amount.is_finite() or amount <= 0: raise ValueError("El importe debe ser mayor que cero.")
    return int(amount * 100)

class BillingService:
    def __init__(self, db: Database, firm_id: str, actor_id: str="local-user"):
        self.db,self.firm_id,self.actor_id=db,firm_id,actor_id
        with db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS invoices(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              case_id TEXT, fee_agreement_id TEXT, invoice_number TEXT NOT NULL DEFAULT '',
              issue_date TEXT NOT NULL, customer_name TEXT NOT NULL, customer_identification TEXT NOT NULL DEFAULT '',
              customer_email TEXT NOT NULL DEFAULT '', description TEXT NOT NULL, subtotal_cents INTEGER NOT NULL CHECK(subtotal_cents>0),
              tax_rate_basis_points INTEGER NOT NULL DEFAULT 0 CHECK(tax_rate_basis_points BETWEEN 0 AND 10000),
              tax_cents INTEGER NOT NULL CHECK(tax_cents>=0), total_cents INTEGER NOT NULL CHECK(total_cents>0),
              status TEXT NOT NULL DEFAULT 'Borrador' CHECK(status IN ('Borrador','Pendiente de envío','Enviado al proveedor','Autorizada','Rechazada','Anulada')),
              provider_name TEXT NOT NULL DEFAULT '', provider_reference TEXT NOT NULL DEFAULT '', authorization_number TEXT NOT NULL DEFAULT '',
              authorized_at TEXT NOT NULL DEFAULT '', xml_path TEXT NOT NULL DEFAULT '', receipt_path TEXT NOT NULL DEFAULT '',
              error_message TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(firm_id,id), UNIQUE(firm_id,invoice_number),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              FOREIGN KEY(firm_id,fee_agreement_id) REFERENCES fee_agreements(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_invoices_firm_date ON invoices(firm_id,issue_date,status);
            CREATE TABLE IF NOT EXISTS invoice_events(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), invoice_id TEXT NOT NULL,
              old_status TEXT NOT NULL, new_status TEXT NOT NULL, event_note TEXT NOT NULL DEFAULT '', actor_id TEXT NOT NULL,
              created_at TEXT NOT NULL, FOREIGN KEY(firm_id,invoice_id) REFERENCES invoices(firm_id,id));
            ''')
    def _audit(self,c,invoice_id,old,new,note=""):
        c.execute("INSERT INTO invoice_events VALUES(?,?,?,?,?,?,?,?)",(_id(),self.firm_id,invoice_id,old,new,note,self.actor_id,_now()))
        c.execute("INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)",
                  (_id(),self.firm_id,self.actor_id,"invoice",invoice_id,"status_change",json.dumps({"from":old,"to":new,"note":note},ensure_ascii=False)))
    @_requires("finance.write")
    def create_draft(self, client_id: str, description: str, subtotal: str|int|float, *, issue_date: str|None=None,
                     customer_name: str|None=None, customer_identification: str="", customer_email: str="",
                     case_id: str|None=None, fee_agreement_id: str|None=None, tax_rate_percent: str|int|float=0,
                     notes: str="") -> str:
        description=description.strip()
        if not description: raise ValueError("La descripción de la factura es obligatoria.")
        day=issue_date or date.today().isoformat()
        try: date.fromisoformat(day)
        except ValueError: raise ValueError("La fecha debe tener formato AAAA-MM-DD.")
        sub=_cents(subtotal)
        try: rate=Decimal(str(tax_rate_percent)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
        except InvalidOperation: raise ValueError("La tarifa tributaria no es válida.")
        if not rate.is_finite() or rate<0 or rate>100: raise ValueError("La tarifa debe estar entre 0 y 100 por ciento.")
        bp=int(rate*100); tax=int((Decimal(sub)*Decimal(bp)/Decimal(10000)).quantize(Decimal("1"),rounding=ROUND_HALF_UP)); total=sub+tax
        iid=_id(); now=_now()
        with self.db.connect() as c:
            client=c.execute("SELECT * FROM clients WHERE firm_id=? AND id=? AND archived_at IS NULL",(self.firm_id,client_id)).fetchone()
            if not client: raise ValueError("El cliente no existe, está archivado o pertenece a otra firma.")
            if case_id and not c.execute("SELECT 1 FROM cases WHERE firm_id=? AND id=? AND client_id=? AND archived_at IS NULL",(self.firm_id,case_id,client_id)).fetchone():
                raise ValueError("El expediente debe pertenecer al cliente y a esta firma.")
            if fee_agreement_id and not c.execute("SELECT 1 FROM fee_agreements WHERE firm_id=? AND id=? AND client_id=? AND archived_at IS NULL",(self.firm_id,fee_agreement_id,client_id)).fetchone():
                raise ValueError("El acuerdo de honorarios debe pertenecer al cliente y a esta firma.")
            c.execute("""INSERT INTO invoices(id,firm_id,client_id,case_id,fee_agreement_id,issue_date,customer_name,customer_identification,customer_email,description,subtotal_cents,tax_rate_basis_points,tax_cents,total_cents,status,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (iid,self.firm_id,client_id,case_id,fee_agreement_id,day,(customer_name or client['full_name']).strip(),customer_identification.strip() or client['identification'],customer_email.strip() or client['email'],description,sub,bp,tax,total,"Borrador",notes.strip(),now,now))
            self._audit(c,iid,"","Borrador","Borrador creado; aún no es comprobante autorizado por el SRI.")
        return iid
    @_requires("finance.read")
    def list_invoices(self, include_archived=False) -> list[dict[str,Any]]:
        sql="""SELECT i.*,cl.full_name AS client_name,ca.case_code FROM invoices i JOIN clients cl ON cl.id=i.client_id AND cl.firm_id=i.firm_id LEFT JOIN cases ca ON ca.id=i.case_id AND ca.firm_id=i.firm_id WHERE i.firm_id=?"""
        args=[self.firm_id]
        if not include_archived: sql+=" AND i.archived_at IS NULL"
        sql+=" ORDER BY i.issue_date DESC,i.created_at DESC"
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args)]
    @_requires("finance.write")
    def transition(self, invoice_id: str, new_status: str, *, provider_name="", provider_reference="", authorization_number="", authorized_at="", xml_path="", receipt_path="", error_message="", note=""):
        if new_status not in STATUSES: raise ValueError("Estado de factura no válido.")
        allowed={"Borrador":{"Pendiente de envío","Anulada"},"Pendiente de envío":{"Enviado al proveedor","Anulada"},"Enviado al proveedor":{"Autorizada","Rechazada"},"Rechazada":{"Pendiente de envío","Anulada"},"Autorizada":set(),"Anulada":set()}
        with self.db.connect() as c:
            row=c.execute("SELECT * FROM invoices WHERE firm_id=? AND id=? AND archived_at IS NULL",(self.firm_id,invoice_id)).fetchone()
            if not row: raise ValueError("No se encontró la factura en esta firma.")
            old=row['status']
            if new_status not in allowed[old]: raise ValueError(f"Transición no permitida: {old} → {new_status}.")
            if new_status=="Autorizada" and (not authorization_number.strip() or not authorized_at.strip() or not provider_reference.strip()):
                raise ValueError("No se puede marcar como autorizada sin referencia verificable del proveedor, número de autorización y fecha/hora.")
            c.execute("""UPDATE invoices SET status=?,provider_name=?,provider_reference=?,authorization_number=?,authorized_at=?,xml_path=?,receipt_path=?,error_message=?,updated_at=? WHERE firm_id=? AND id=?""",
             (new_status,provider_name.strip(),provider_reference.strip(),authorization_number.strip(),authorized_at.strip(),xml_path.strip(),receipt_path.strip(),error_message.strip(),_now(),self.firm_id,invoice_id))
            self._audit(c,invoice_id,old,new_status,note or error_message)
    @_requires("finance.read")
    def get_invoice(self, invoice_id: str):
        with self.db.connect() as c:
            r=c.execute("SELECT * FROM invoices WHERE firm_id=? AND id=?",(self.firm_id,invoice_id)).fetchone()
            return dict(r) if r else None
    @_requires("finance.read")
    def events(self, invoice_id: str):
        with self.db.connect() as c: return [dict(r) for r in c.execute("SELECT * FROM invoice_events WHERE firm_id=? AND invoice_id=? ORDER BY created_at",(self.firm_id,invoice_id))]
