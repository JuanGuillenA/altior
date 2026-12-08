"""Business rules for ALTIOR prototype: firm-scoped clients and cases."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date, datetime, timezone
from typing import Any

from .database import Database


def _requires(permission: str):
    """Aplica permisos en la capa de servicio cuando existe una sesión autenticada.

    El modo sin rol se conserva para migraciones y pruebas internas; la aplicación
    de escritorio debe fijar el rol después de autenticar al usuario.
    """
    from functools import wraps
    def decorator(fn):
        @wraps(fn)
        def guarded(self, *args, **kwargs):
            checker = getattr(self, "require_permission", None)
            if callable(checker):
                checker(permission)
            else:
                role = getattr(self, "role", None)
                session_required = bool(getattr(self, "session_required", False))
                if role is None:
                    if session_required:
                        raise PermissionError("Se requiere una sesión autenticada para esta operación.")
                else:
                    from .security import UserService
                    if not UserService.allowed(role, permission):
                        raise PermissionError(f"Permiso insuficiente para esta operación: {permission}.")
            return fn(self, *args, **kwargs)
        return guarded
    return decorator

CASE_STATUSES = ("Iniciado", "En trámite", "Suspendido", "Finalizado", "Archivado")


def new_id() -> str:
    return str(uuid.uuid4())


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AltiorService:
    def __init__(self, db: Database, firm_id: str, actor_id: str = "local-user"):
        self.db = db
        self.firm_id = firm_id
        self.actor_id = actor_id
        self.role: str | None = None
        self.session_required = False  # True en la aplicación interactiva; False solo para mantenimiento/pruebas aisladas.

    def set_session(self, actor_id: str, role: str) -> None:
        """Vincula el servicio a la identidad y rol autenticados en la aplicación."""
        self.actor_id = actor_id
        self.role = role

    def require_permission(self, permission: str) -> None:
        """Deniega operaciones si una sesión autenticada no posee el permiso."""
        if self.role is None:
            if self.session_required:
                raise PermissionError("Se requiere una sesión autenticada para esta operación.")
            return  # Modo de mantenimiento/migración o prueba aislada explícita.
        from .security import UserService
        if not UserService.allowed(self.role, permission):
            raise PermissionError(f"Permiso insuficiente para esta operación: {permission}.")

    def create_firm(self, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("El nombre de la firma es obligatorio.")
        firm_id = new_id()
        with self.db.connect() as conn:
            conn.execute("INSERT INTO firms(id,name) VALUES (?,?)", (firm_id, name))
        return firm_id

    def _audit(self, conn: sqlite3.Connection, entity_type: str, entity_id: str,
               action: str, details: dict[str, Any] | None = None) -> None:
        conn.execute(
            "INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES (?,?,?,?,?,?,?)",
            (new_id(), self.firm_id, self.actor_id, entity_type, entity_id, action,
             json.dumps(details or {}, ensure_ascii=False, sort_keys=True)),
        )

    @_requires("clients.write")
    def create_client(self, full_name: str, identification: str = "", email: str = "",
                      phone: str = "", notes: str = "") -> str:
        full_name = full_name.strip()
        if not full_name:
            raise ValueError("El nombre del cliente es obligatorio.")
        client_id = new_id()
        with self.db.connect() as conn:
            if not conn.execute("SELECT 1 FROM firms WHERE id=?", (self.firm_id,)).fetchone():
                raise ValueError("La firma no existe.")
            conn.execute("""INSERT INTO clients(id,firm_id,full_name,identification,email,phone,notes)
                            VALUES (?,?,?,?,?,?,?)""",
                         (client_id, self.firm_id, full_name, identification.strip(), email.strip(), phone.strip(), notes.strip()))
            self._audit(conn, "client", client_id, "create", {"full_name": full_name})
        return client_id

    @_requires("clients.read")
    def list_clients(self, include_archived: bool = False) -> list[dict[str, Any]]:
        sql = "SELECT * FROM clients WHERE firm_id=?"
        args: list[Any] = [self.firm_id]
        if not include_archived:
            sql += " AND archived_at IS NULL"
        sql += " ORDER BY full_name COLLATE NOCASE"
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def _next_case_code(self, conn: sqlite3.Connection, year: int) -> str:
        row = conn.execute("SELECT last_number FROM case_code_counters WHERE firm_id=? AND year=?",
                           (self.firm_id, year)).fetchone()
        last = row["last_number"] if row else 0
        # Existing legacy-format codes are never renamed or reused. Counter advances
        # beyond any already-existing ALT-YYYY-NNNN code in this firm.
        existing = conn.execute("SELECT case_code FROM cases WHERE firm_id=? AND case_code LIKE ?",
                                (self.firm_id, f"ALT-{year}-%")).fetchall()
        for item in existing:
            tail = item["case_code"].rsplit("-", 1)[-1]
            if tail.isdigit():
                last = max(last, int(tail))
        number = last + 1
        conn.execute("""INSERT INTO case_code_counters(firm_id,year,last_number) VALUES (?,?,?)
                        ON CONFLICT(firm_id,year) DO UPDATE SET last_number=excluded.last_number""",
                     (self.firm_id, year, number))
        return f"ALT-{year}-{number:04d}"

    @_requires("cases.write")
    def create_case(self, client_id: str, matter: str, *, process_number: str = "",
                    submatter: str = "", legal_regime: str = "", responsible_attorney: str = "",
                    procedure_type: str = "", opposing_party: str = "", authority: str = "",
                    instance: str = "", judge: str = "", status: str = "Iniciado",
                    start_date: str | None = None, notes: str = "", year: int | None = None) -> dict[str, str]:
        matter = matter.strip()
        if not matter:
            raise ValueError("La materia o asunto es obligatorio.")
        if status not in CASE_STATUSES or status == "Archivado":
            raise ValueError("Seleccione un estado válido; para archivar use la acción Archivar.")
        year = year or date.today().year
        start_date = start_date if start_date is not None else date.today().isoformat()
        case_id = new_id()
        with self.db.connect() as conn:
            client = conn.execute("SELECT id FROM clients WHERE id=? AND firm_id=? AND archived_at IS NULL",
                                  (client_id, self.firm_id)).fetchone()
            if not client:
                raise ValueError("El cliente no existe, está archivado o pertenece a otra firma.")
            code = self._next_case_code(conn, year)
            conn.execute("""INSERT INTO cases(id,firm_id,client_id,case_code,process_number,matter,submatter,legal_regime,responsible_attorney,
                procedure_type,opposing_party,authority,instance,judge,status,start_date,notes)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (case_id, self.firm_id, client_id, code, process_number.strip(), matter, submatter.strip(),
                 legal_regime.strip(), responsible_attorney.strip(), procedure_type.strip(), opposing_party.strip(),
                 authority.strip(), instance.strip(), judge.strip(), status, start_date, notes.strip()))
            self._audit(conn, "case", case_id, "create", {"case_code": code, "matter": matter})
        return {"id": case_id, "case_code": code}

    @_requires("cases.read")
    def get_case(self, case_id: str, include_archived: bool = True) -> dict[str, Any] | None:
        sql = "SELECT c.*, cl.full_name AS client_name FROM cases c JOIN clients cl ON cl.id=c.client_id AND cl.firm_id=c.firm_id WHERE c.id=? AND c.firm_id=?"
        args: list[Any] = [case_id, self.firm_id]
        if not include_archived:
            sql += " AND c.archived_at IS NULL"
        with self.db.connect() as conn:
            row = conn.execute(sql, args).fetchone()
            return dict(row) if row else None

    @_requires("cases.read")
    def list_cases(self, search: str = "", status: str | None = None,
                   include_archived: bool = False) -> list[dict[str, Any]]:
        sql = """SELECT c.*, cl.full_name AS client_name FROM cases c
                 JOIN clients cl ON cl.id=c.client_id AND cl.firm_id=c.firm_id
                 WHERE c.firm_id=?"""
        args: list[Any] = [self.firm_id]
        if not include_archived:
            sql += " AND c.archived_at IS NULL"
        if status:
            sql += " AND c.status=?"
            args.append(status)
        if search.strip():
            term = f"%{search.strip()}%"
            sql += " AND (c.case_code LIKE ? OR cl.full_name LIKE ? OR c.process_number LIKE ? OR c.matter LIKE ? OR c.judge LIKE ?)"
            args.extend([term] * 5)
        sql += " ORDER BY c.created_at DESC"
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    @_requires("cases.write")
    def update_case(self, case_id: str, **fields: str) -> None:
        allowed = {"process_number", "matter", "submatter", "legal_regime", "responsible_attorney",
                   "procedure_type", "opposing_party", "authority", "instance", "judge", "status", "start_date", "notes"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            raise ValueError("No hay campos válidos para actualizar.")
        if "matter" in updates and not updates["matter"].strip():
            raise ValueError("La materia o asunto es obligatorio.")
        if "status" in updates and (updates["status"] not in CASE_STATUSES or updates["status"] == "Archivado"):
            raise ValueError("Seleccione un estado válido; para archivar use la acción Archivar.")
        before = self.get_case(case_id)
        if not before:
            raise ValueError("No se encontró el expediente en esta firma.")
        if before["archived_at"]:
            raise ValueError("No se puede editar un expediente archivado; restáurelo primero.")
        updates["updated_at"] = utc_now()
        assignments = ",".join(f"{key}=?" for key in updates)
        values = list(updates.values()) + [case_id, self.firm_id]
        with self.db.connect() as conn:
            cur = conn.execute(f"UPDATE cases SET {assignments} WHERE id=? AND firm_id=? AND archived_at IS NULL", values)
            if cur.rowcount != 1:
                raise ValueError("No se pudo actualizar el expediente.")
            self._audit(conn, "case", case_id, "update", {"fields": sorted(k for k in updates if k != "updated_at")})

    @_requires("cases.write")
    def archive_case(self, case_id: str) -> None:
        with self.db.connect() as conn:
            cur = conn.execute("UPDATE cases SET archived_at=?, status='Archivado', updated_at=? WHERE id=? AND firm_id=? AND archived_at IS NULL",
                               (utc_now(), utc_now(), case_id, self.firm_id))
            if cur.rowcount != 1:
                raise ValueError("El expediente no existe o ya está archivado.")
            self._audit(conn, "case", case_id, "archive")

    @_requires("cases.write")
    def restore_case(self, case_id: str, status: str = "En trámite") -> None:
        if status not in CASE_STATUSES or status == "Archivado":
            raise ValueError("Seleccione un estado válido para restaurar.")
        with self.db.connect() as conn:
            cur = conn.execute("UPDATE cases SET archived_at=NULL, status=?, updated_at=? WHERE id=? AND firm_id=? AND archived_at IS NOT NULL",
                               (status, utc_now(), case_id, self.firm_id))
            if cur.rowcount != 1:
                raise ValueError("El expediente no existe o no está archivado.")
            self._audit(conn, "case", case_id, "restore", {"status": status})

    @_requires("clients.write")
    def update_client(self, client_id: str, **fields: str) -> None:
        allowed = {"full_name", "identification", "email", "phone", "notes"}
        updates = {k: (v.strip() if isinstance(v, str) else v) for k, v in fields.items() if k in allowed}
        if not updates:
            raise ValueError("No hay campos válidos para actualizar.")
        if "full_name" in updates and not updates["full_name"]:
            raise ValueError("El nombre del cliente es obligatorio.")
        before = next((x for x in self.list_clients(include_archived=True) if x["id"] == client_id), None)
        if not before or before["archived_at"]:
            raise ValueError("No se encontró un cliente activo en esta firma.")
        updates["updated_at"] = utc_now()
        assignments = ",".join(f"{k}=?" for k in updates)
        with self.db.connect() as conn:
            cur = conn.execute(f"UPDATE clients SET {assignments} WHERE id=? AND firm_id=? AND archived_at IS NULL", list(updates.values())+[client_id,self.firm_id])
            if cur.rowcount != 1: raise ValueError("No se pudo actualizar el cliente.")
            self._audit(conn, "client", client_id, "update", {"fields": sorted(k for k in updates if k != "updated_at")})

    @_requires("clients.write")
    def archive_client(self, client_id: str) -> None:
        with self.db.connect() as conn:
            linked = conn.execute("SELECT COUNT(*) FROM cases WHERE firm_id=? AND client_id=? AND archived_at IS NULL", (self.firm_id,client_id)).fetchone()[0]
            if linked: raise ValueError("El cliente tiene expedientes activos. Archive o reasigne los expedientes antes de archivar al cliente.")
            cur = conn.execute("UPDATE clients SET archived_at=?,updated_at=? WHERE id=? AND firm_id=? AND archived_at IS NULL", (utc_now(),utc_now(),client_id,self.firm_id))
            if cur.rowcount != 1: raise ValueError("El cliente no existe o ya está archivado.")
            self._audit(conn,"client",client_id,"archive")

    @_requires("clients.write")
    def restore_client(self, client_id: str) -> None:
        with self.db.connect() as conn:
            cur=conn.execute("UPDATE clients SET archived_at=NULL,updated_at=? WHERE id=? AND firm_id=? AND archived_at IS NOT NULL",(utc_now(),client_id,self.firm_id))
            if cur.rowcount != 1: raise ValueError("El cliente no existe o no está archivado.")
            self._audit(conn,"client",client_id,"restore")

    @_requires("agenda.write")
    def create_agenda_item(self, title: str, due_at: str, *, item_type: str = "Tarea", description: str = "", priority: str = "Media", status: str = "Pendiente", case_id: str | None = None, client_id: str | None = None, responsible: str = "") -> str:
        allowed_types={"Tarea","Audiencia","Actividad","Vencimiento","Reunión"}
        if not title.strip(): raise ValueError("El título es obligatorio.")
        if item_type not in allowed_types: raise ValueError("Tipo de actividad inválido.")
        if priority not in {"Baja","Media","Alta","Urgente"}: raise ValueError("Prioridad inválida.")
        if status not in {"Pendiente","En curso","Completada","Cancelada"}: raise ValueError("Estado inválido.")
        try:
            from datetime import datetime
            datetime.fromisoformat(due_at)
        except (ValueError, TypeError): raise ValueError("La fecha y hora debe tener formato AAAA-MM-DD HH:MM.")
        item_id=new_id()
        with self.db.connect() as conn:
            if case_id:
                ok=conn.execute("SELECT 1 FROM cases WHERE id=? AND firm_id=? AND archived_at IS NULL",(case_id,self.firm_id)).fetchone()
                if not ok: raise ValueError("El expediente asociado no existe o está archivado.")
            if client_id:
                ok=conn.execute("SELECT 1 FROM clients WHERE id=? AND firm_id=? AND archived_at IS NULL",(client_id,self.firm_id)).fetchone()
                if not ok: raise ValueError("El cliente asociado no existe o está archivado.")
            conn.execute("INSERT INTO agenda_items(id,firm_id,case_id,client_id,item_type,title,description,due_at,priority,status,responsible) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(item_id,self.firm_id,case_id,client_id,item_type,title.strip(),description.strip(),due_at,priority,status,responsible.strip()))
            self._audit(conn,"agenda_item",item_id,"create",{"title":title.strip(),"item_type":item_type,"due_at":due_at})
        return item_id

    @_requires("agenda.read")
    def list_agenda_items(self, include_completed: bool = True) -> list[dict[str, Any]]:
        sql="""SELECT a.*, c.case_code, cl.full_name AS client_name FROM agenda_items a
               LEFT JOIN cases c ON c.id=a.case_id AND c.firm_id=a.firm_id
               LEFT JOIN clients cl ON cl.id=a.client_id AND cl.firm_id=a.firm_id
               WHERE a.firm_id=?"""
        args=[self.firm_id]
        if not include_completed: sql += " AND a.status NOT IN ('Completada','Cancelada')"
        sql += " ORDER BY a.due_at ASC"
        with self.db.connect() as conn: return [dict(r) for r in conn.execute(sql,args).fetchall()]

    @_requires("agenda.write")
    def update_agenda_status(self, item_id: str, status: str) -> None:
        if status not in {"Pendiente","En curso","Completada","Cancelada"}: raise ValueError("Estado inválido.")
        with self.db.connect() as conn:
            cur=conn.execute("UPDATE agenda_items SET status=?,updated_at=? WHERE id=? AND firm_id=?",(status,utc_now(),item_id,self.firm_id))
            if cur.rowcount != 1: raise ValueError("No se encontró la actividad.")
            self._audit(conn,"agenda_item",item_id,"status_change",{"status":status})

    @_requires("agenda.write")
    def delete_agenda_item(self, item_id: str) -> None:
        # Activities are cancelled, never physically deleted, to preserve the audit trail.
        self.update_agenda_status(item_id,"Cancelada")

    @staticmethod
    def _money_to_cents(value: Any) -> int:
        from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
        try:
            amount = Decimal(str(value).strip().replace(',', '.'))
        except (InvalidOperation, AttributeError):
            raise ValueError("Ingrese un importe monetario válido.")
        if not amount.is_finite() or amount <= 0:
            raise ValueError("El importe debe ser mayor que cero.")
        return int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    @staticmethod
    def _cents_to_money(cents: int) -> str:
        return f"{cents / 100:.2f}"

    @_requires("finance.write")
    def create_fee_agreement(self, client_id: str, description: str, agreed_amount: Any, *,
                             case_id: str | None = None, due_date: str = "", notes: str = "") -> str:
        description = description.strip()
        if not description:
            raise ValueError("La descripción del honorario es obligatoria.")
        cents = self._money_to_cents(agreed_amount)
        if due_date:
            try:
                from datetime import date
                date.fromisoformat(due_date)
            except ValueError:
                raise ValueError("La fecha de vencimiento debe tener formato AAAA-MM-DD.")
        agreement_id = new_id()
        with self.db.connect() as conn:
            client = conn.execute("SELECT id FROM clients WHERE id=? AND firm_id=? AND archived_at IS NULL", (client_id, self.firm_id)).fetchone()
            if not client:
                raise ValueError("El cliente no existe, está archivado o pertenece a otra firma.")
            if case_id:
                case = conn.execute("SELECT client_id FROM cases WHERE id=? AND firm_id=? AND archived_at IS NULL", (case_id, self.firm_id)).fetchone()
                if not case:
                    raise ValueError("El expediente no existe, está archivado o pertenece a otra firma.")
                if case['client_id'] != client_id:
                    raise ValueError("El expediente seleccionado no corresponde al cliente del honorario.")
            conn.execute("INSERT INTO fee_agreements(id,firm_id,client_id,case_id,description,agreed_cents,due_date,notes) VALUES(?,?,?,?,?,?,?,?)",
                         (agreement_id, self.firm_id, client_id, case_id, description, cents, due_date, notes.strip()))
            self._audit(conn, "fee_agreement", agreement_id, "create", {"description": description, "agreed_cents": cents, "client_id": client_id, "case_id": case_id})
        return agreement_id

    @_requires("finance.read")
    def list_fee_agreements(self, include_archived: bool = False) -> list[dict[str, Any]]:
        sql = """SELECT f.*, cl.full_name AS client_name, c.case_code,
                 COALESCE((SELECT SUM(p.paid_cents) FROM fee_payments p WHERE p.firm_id=f.firm_id AND p.agreement_id=f.id),0) AS paid_cents
                 FROM fee_agreements f JOIN clients cl ON cl.id=f.client_id AND cl.firm_id=f.firm_id
                 LEFT JOIN cases c ON c.id=f.case_id AND c.firm_id=f.firm_id WHERE f.firm_id=?"""
        args: list[Any] = [self.firm_id]
        if not include_archived:
            sql += " AND f.archived_at IS NULL"
        sql += " ORDER BY f.created_at DESC"
        with self.db.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        for row in rows:
            row['agreed_amount'] = self._cents_to_money(row['agreed_cents'])
            row['paid_amount'] = self._cents_to_money(row['paid_cents'])
            row['balance_cents'] = row['agreed_cents'] - row['paid_cents']
            row['balance_amount'] = self._cents_to_money(row['balance_cents'])
            row['payment_status'] = 'Pagado' if row['balance_cents'] == 0 else ('Abono parcial' if row['paid_cents'] else 'Pendiente')
        return rows

    @_requires("finance.write")
    def record_fee_payment(self, agreement_id: str, amount: Any, *, paid_on: str, method: str,
                           reference: str = "", notes: str = "") -> str:
        cents = self._money_to_cents(amount)
        from datetime import date
        try:
            date.fromisoformat(paid_on)
        except (ValueError, TypeError):
            raise ValueError("La fecha de pago debe tener formato AAAA-MM-DD.")
        if method not in {"Efectivo", "Transferencia", "Tarjeta", "Cheque", "Otro"}:
            raise ValueError("Seleccione un medio de pago válido.")
        payment_id = new_id()
        with self.db.connect() as conn:
            agreement = conn.execute("SELECT agreed_cents,status,archived_at,description,client_id,case_id FROM fee_agreements WHERE id=? AND firm_id=?", (agreement_id, self.firm_id)).fetchone()
            if not agreement or agreement['archived_at'] or agreement['status'] == 'Anulado':
                raise ValueError("El acuerdo de honorarios no existe, está archivado o fue anulado.")
            paid = conn.execute("SELECT COALESCE(SUM(paid_cents),0) FROM fee_payments WHERE firm_id=? AND agreement_id=?", (self.firm_id, agreement_id)).fetchone()[0]
            balance = agreement['agreed_cents'] - paid
            if cents > balance:
                raise ValueError(f"El pago excede el saldo pendiente de {self._cents_to_money(balance)}.")
            conn.execute("INSERT INTO fee_payments(id,firm_id,agreement_id,paid_cents,paid_on,method,reference,notes) VALUES(?,?,?,?,?,?,?,?)",
                         (payment_id, self.firm_id, agreement_id, cents, paid_on, method, reference.strip(), notes.strip()))
            # Every recorded fee payment is posted to firm accounting exactly once.
            accounting_id = new_id()
            conn.execute("""INSERT INTO accounting_transactions
                (id,firm_id,transaction_type,amount_cents,transaction_date,category,description,client_id,case_id,
                 payment_method,reference,notes,source_type,source_id)
                VALUES(?,?,'Ingreso',?,?,?,?,?,?,?,?,?,'fee_payment',?)""",
                (accounting_id, self.firm_id, cents, paid_on, 'Honorarios', agreement['description'],
                 agreement['client_id'], agreement['case_id'], method, reference.strip(), notes.strip(), payment_id))
            self._audit(conn, "fee_payment", payment_id, "create", {"agreement_id": agreement_id, "paid_cents": cents, "method": method})
            self._audit(conn, "accounting_transaction", accounting_id, "fee_payment_posted", {"source_id": payment_id, "amount_cents": cents})
            new_paid = paid + cents
            if new_paid == agreement['agreed_cents']:
                conn.execute("UPDATE fee_agreements SET status='Finalizado',updated_at=? WHERE id=? AND firm_id=?", (utc_now(), agreement_id, self.firm_id))
                self._audit(conn, "fee_agreement", agreement_id, "fully_paid")
        return payment_id

    @_requires("finance.read")
    def list_fee_payments(self, agreement_id: str | None = None) -> list[dict[str, Any]]:
        sql = """SELECT p.*, f.description AS agreement_description, cl.full_name AS client_name
                 FROM fee_payments p JOIN fee_agreements f ON f.id=p.agreement_id AND f.firm_id=p.firm_id
                 JOIN clients cl ON cl.id=f.client_id AND cl.firm_id=f.firm_id WHERE p.firm_id=?"""
        args: list[Any] = [self.firm_id]
        if agreement_id:
            sql += " AND p.agreement_id=?"
            args.append(agreement_id)
        sql += " ORDER BY p.paid_on DESC,p.created_at DESC"
        with self.db.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        for row in rows:
            row['paid_amount'] = self._cents_to_money(row['paid_cents'])
        return rows

    @_requires("finance.write")
    def archive_fee_agreement(self, agreement_id: str) -> None:
        with self.db.connect() as conn:
            cur = conn.execute("UPDATE fee_agreements SET archived_at=?,updated_at=? WHERE id=? AND firm_id=? AND archived_at IS NULL", (utc_now(), utc_now(), agreement_id, self.firm_id))
            if cur.rowcount != 1:
                raise ValueError("El acuerdo no existe o ya está archivado.")
            self._audit(conn, "fee_agreement", agreement_id, "archive")

    @_requires("finance.write")
    def create_third_party_fund(self, client_id: str, purpose: str, *, case_id: str | None = None,
                                beneficiary: str = "", notes: str = "") -> str:
        purpose = purpose.strip()
        if not purpose:
            raise ValueError("La finalidad del fondo es obligatoria.")
        fund_id = new_id()
        with self.db.connect() as conn:
            client = conn.execute("SELECT id FROM clients WHERE id=? AND firm_id=? AND archived_at IS NULL", (client_id, self.firm_id)).fetchone()
            if not client:
                raise ValueError("El cliente no existe, está archivado o pertenece a otra firma.")
            if case_id:
                case = conn.execute("SELECT client_id FROM cases WHERE id=? AND firm_id=? AND archived_at IS NULL", (case_id, self.firm_id)).fetchone()
                if not case:
                    raise ValueError("El expediente no existe, está archivado o pertenece a otra firma.")
                if case['client_id'] != client_id:
                    raise ValueError("El expediente no corresponde al cliente seleccionado.")
            conn.execute("INSERT INTO third_party_funds(id,firm_id,client_id,case_id,purpose,beneficiary,notes) VALUES(?,?,?,?,?,?,?)",
                         (fund_id, self.firm_id, client_id, case_id, purpose, beneficiary.strip(), notes.strip()))
            self._audit(conn, "third_party_fund", fund_id, "create", {"client_id": client_id, "case_id": case_id, "purpose": purpose})
        return fund_id

    @_requires("finance.read")
    def list_third_party_funds(self, include_closed: bool = True) -> list[dict[str, Any]]:
        sql = """SELECT f.*, cl.full_name AS client_name, c.case_code,
                 COALESCE(SUM(CASE WHEN t.direction='Ingreso' THEN t.amount_cents
                                   WHEN t.direction IN ('Egreso','Devolución') THEN -t.amount_cents ELSE 0 END),0) AS balance_cents,
                 COALESCE(SUM(CASE WHEN t.direction='Ingreso' THEN t.amount_cents ELSE 0 END),0) AS received_cents,
                 COALESCE(SUM(CASE WHEN t.direction IN ('Egreso','Devolución') THEN t.amount_cents ELSE 0 END),0) AS spent_cents
                 FROM third_party_funds f JOIN clients cl ON cl.id=f.client_id AND cl.firm_id=f.firm_id
                 LEFT JOIN cases c ON c.id=f.case_id AND c.firm_id=f.firm_id
                 LEFT JOIN third_party_fund_transactions t ON t.fund_id=f.id AND t.firm_id=f.firm_id
                 WHERE f.firm_id=? AND f.archived_at IS NULL"""
        args: list[Any] = [self.firm_id]
        if not include_closed:
            sql += " AND f.status='Abierto'"
        sql += " GROUP BY f.id ORDER BY f.created_at DESC"
        with self.db.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        for row in rows:
            row['balance_amount'] = self._cents_to_money(row['balance_cents'])
            row['received_amount'] = self._cents_to_money(row['received_cents'])
            row['spent_amount'] = self._cents_to_money(row['spent_cents'])
        return rows

    @_requires("finance.write")
    def record_third_party_transaction(self, fund_id: str, direction: str, amount: Any, *,
                                       transaction_date: str, category: str = "", counterparty: str = "",
                                       reference: str = "", notes: str = "") -> str:
        from datetime import date
        if direction not in {"Ingreso", "Egreso", "Devolución"}:
            raise ValueError("Tipo de movimiento inválido.")
        try:
            date.fromisoformat(transaction_date)
        except (ValueError, TypeError):
            raise ValueError("La fecha debe tener formato AAAA-MM-DD.")
        cents = self._money_to_cents(amount)
        transaction_id = new_id()
        with self.db.connect() as conn:
            fund = conn.execute("SELECT status FROM third_party_funds WHERE id=? AND firm_id=? AND archived_at IS NULL", (fund_id, self.firm_id)).fetchone()
            if not fund or fund['status'] != 'Abierto':
                raise ValueError("El fondo no existe, está archivado o no está abierto.")
            current = conn.execute("SELECT COALESCE(SUM(CASE WHEN direction='Ingreso' THEN amount_cents ELSE -amount_cents END),0) FROM third_party_fund_transactions WHERE fund_id=? AND firm_id=?", (fund_id, self.firm_id)).fetchone()[0]
            if direction in {"Egreso", "Devolución"} and cents > current:
                raise ValueError(f"El movimiento supera el saldo disponible de {self._cents_to_money(current)}.")
            conn.execute("INSERT INTO third_party_fund_transactions(id,firm_id,fund_id,direction,amount_cents,transaction_date,category,counterparty,reference,notes) VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (transaction_id, self.firm_id, fund_id, direction, cents, transaction_date, category.strip(), counterparty.strip(), reference.strip(), notes.strip()))
            self._audit(conn, "third_party_fund_transaction", transaction_id, "create", {"fund_id": fund_id, "direction": direction, "amount_cents": cents})
            self._audit(conn, "third_party_fund", fund_id, "movement_added", {"transaction_id": transaction_id, "direction": direction, "amount_cents": cents})
        return transaction_id

    @_requires("finance.read")
    def list_third_party_transactions(self, fund_id: str | None = None) -> list[dict[str, Any]]:
        sql = """SELECT t.*, f.purpose, cl.full_name AS client_name FROM third_party_fund_transactions t
                 JOIN third_party_funds f ON f.id=t.fund_id AND f.firm_id=t.firm_id
                 JOIN clients cl ON cl.id=f.client_id AND cl.firm_id=f.firm_id WHERE t.firm_id=?"""
        args: list[Any] = [self.firm_id]
        if fund_id:
            sql += " AND t.fund_id=?"; args.append(fund_id)
        sql += " ORDER BY t.transaction_date DESC,t.created_at DESC"
        with self.db.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        for row in rows:
            row['amount'] = self._cents_to_money(row['amount_cents'])
        return rows

    @_requires("finance.write")
    def close_third_party_fund(self, fund_id: str) -> None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT status FROM third_party_funds WHERE id=? AND firm_id=? AND archived_at IS NULL", (fund_id, self.firm_id)).fetchone()
            if not row or row['status'] != 'Abierto':
                raise ValueError("El fondo no existe o ya está cerrado.")
            balance = conn.execute("SELECT COALESCE(SUM(CASE WHEN direction='Ingreso' THEN amount_cents ELSE -amount_cents END),0) FROM third_party_fund_transactions WHERE fund_id=? AND firm_id=?", (fund_id, self.firm_id)).fetchone()[0]
            if balance != 0:
                raise ValueError(f"No se puede cerrar un fondo con saldo de {self._cents_to_money(balance)}. Registre la devolución o el gasto documentado pendiente.")
            conn.execute("UPDATE third_party_funds SET status='Cerrado',updated_at=? WHERE id=? AND firm_id=?", (utc_now(), fund_id, self.firm_id))
            self._audit(conn, "third_party_fund", fund_id, "close")

    @_requires("finance.write")
    def create_accounting_transaction(self, transaction_type: str, amount: Any, *, transaction_date: str,
                                      category: str, description: str, client_id: str | None = None,
                                      case_id: str | None = None, payment_method: str = "Otro",
                                      reference: str = "", notes: str = "") -> str:
        from datetime import date
        if transaction_type not in {"Ingreso", "Gasto"}:
            raise ValueError("Tipo contable inválido.")
        try:
            date.fromisoformat(transaction_date)
        except (ValueError, TypeError):
            raise ValueError("La fecha debe tener formato AAAA-MM-DD.")
        if not category.strip() or not description.strip():
            raise ValueError("La categoría y la descripción son obligatorias.")
        if payment_method not in {"Efectivo", "Transferencia", "Tarjeta", "Cheque", "Otro"}:
            raise ValueError("Medio de pago inválido.")
        cents = self._money_to_cents(amount)
        tx_id = new_id()
        with self.db.connect() as conn:
            if client_id:
                client = conn.execute("SELECT id FROM clients WHERE id=? AND firm_id=? AND archived_at IS NULL", (client_id, self.firm_id)).fetchone()
                if not client: raise ValueError("El cliente no existe, está archivado o pertenece a otra firma.")
            if case_id:
                case = conn.execute("SELECT client_id FROM cases WHERE id=? AND firm_id=? AND archived_at IS NULL", (case_id, self.firm_id)).fetchone()
                if not case: raise ValueError("El expediente no existe, está archivado o pertenece a otra firma.")
                if client_id and case['client_id'] != client_id: raise ValueError("El expediente no corresponde al cliente seleccionado.")
                if not client_id: client_id = case['client_id']
            conn.execute("""INSERT INTO accounting_transactions
                (id,firm_id,transaction_type,amount_cents,transaction_date,category,description,client_id,case_id,
                 payment_method,reference,notes,source_type,source_id)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?, 'manual', ?)""",
                (tx_id, self.firm_id, transaction_type, cents, transaction_date, category.strip(), description.strip(),
                 client_id, case_id, payment_method, reference.strip(), notes.strip(), tx_id))
            self._audit(conn, "accounting_transaction", tx_id, "create", {"type": transaction_type, "amount_cents": cents, "category": category.strip()})
        return tx_id

    @_requires("finance.read")
    def list_accounting_transactions(self, *, start_date: str | None = None, end_date: str | None = None,
                                     transaction_type: str | None = None) -> list[dict[str, Any]]:
        sql = """SELECT t.*, cl.full_name AS client_name, c.case_code FROM accounting_transactions t
                 LEFT JOIN clients cl ON cl.id=t.client_id AND cl.firm_id=t.firm_id
                 LEFT JOIN cases c ON c.id=t.case_id AND c.firm_id=t.firm_id WHERE t.firm_id=?"""
        args: list[Any] = [self.firm_id]
        if start_date:
            sql += " AND t.transaction_date>=?"; args.append(start_date)
        if end_date:
            sql += " AND t.transaction_date<=?"; args.append(end_date)
        if transaction_type:
            if transaction_type not in {"Ingreso", "Gasto"}: raise ValueError("Filtro contable inválido.")
            sql += " AND t.transaction_type=?"; args.append(transaction_type)
        sql += " ORDER BY t.transaction_date DESC,t.created_at DESC"
        with self.db.connect() as conn:
            rows=[dict(r) for r in conn.execute(sql,args).fetchall()]
        for row in rows: row['amount']=self._cents_to_money(row['amount_cents'])
        return rows

    @_requires("finance.summary")
    def accounting_summary(self, *, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
        rows=self.list_accounting_transactions(start_date=start_date,end_date=end_date)
        income=sum(r['amount_cents'] for r in rows if r['transaction_type']=='Ingreso')
        expense=sum(r['amount_cents'] for r in rows if r['transaction_type']=='Gasto')
        return {"income_cents":income,"expense_cents":expense,"net_cents":income-expense,
                "income":self._cents_to_money(income),"expense":self._cents_to_money(expense),
                "net":self._cents_to_money(income-expense),"count":len(rows)}


    # Biblioteca jurídica: se almacenan metadatos y texto aportado/importado; el estado
    # de vigencia no se marca automáticamente como verificado.
    @_requires("legal.write")
    def create_legal_source(self, title: str, norm_type: str, *, subject: str = "", issuing_body: str = "",
                            official_number: str = "", publication_date: str = "", official_url: str = "",
                            version_label: str = "", verified_status: str = "Pendiente de verificación",
                            verified_on: str = "", notes: str = "") -> str:
        title = title.strip(); norm_type = norm_type.strip()
        if not title or not norm_type: raise ValueError("El título y el tipo de norma son obligatorios.")
        allowed = ("Pendiente de verificación", "En revisión", "Contrastada", "Requiere actualización")
        if verified_status not in allowed: raise ValueError("Estado de verificación no válido.")
        source_id = new_id()
        with self.db.connect() as conn:
            conn.execute("""INSERT INTO legal_sources(id,firm_id,title,norm_type,subject,issuing_body,official_number,publication_date,official_url,version_label,verified_status,verified_on,notes)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                         (source_id,self.firm_id,title,norm_type,subject.strip(),issuing_body.strip(),official_number.strip(),publication_date.strip(),official_url.strip(),version_label.strip(),verified_status,verified_on.strip(),notes.strip()))
            self._audit(conn,"legal_source",source_id,"create",{"title":title,"status":verified_status})
        return source_id

    @_requires("legal.read")
    def list_legal_sources(self, search: str = "", include_archived: bool = False) -> list[dict[str, Any]]:
        sql="SELECT * FROM legal_sources WHERE firm_id=?"; args:[Any]=[self.firm_id]
        if not include_archived: sql += " AND archived_at IS NULL"
        if search.strip():
            term=f"%{search.strip()}%"; sql += " AND (title LIKE ? OR norm_type LIKE ? OR subject LIKE ? OR issuing_body LIKE ? OR official_number LIKE ?)"; args.extend([term]*5)
        sql += " ORDER BY title COLLATE NOCASE"
        with self.db.connect() as conn: return [dict(r) for r in conn.execute(sql,args).fetchall()]

    @_requires("legal.write")
    def create_legal_article(self, source_id: str, article_number: str, body: str, *, heading: str = "",
                             effective_status: str = "Pendiente de verificación", source_reference: str = "") -> str:
        if not article_number.strip() or not body.strip(): raise ValueError("Número de artículo y texto son obligatorios.")
        allowed=("Pendiente de verificación","Vigente verificado","Reformado o derogado","En revisión")
        if effective_status not in allowed: raise ValueError("Estado jurídico no válido.")
        article_id=new_id()
        with self.db.connect() as conn:
            if not conn.execute("SELECT 1 FROM legal_sources WHERE firm_id=? AND id=? AND archived_at IS NULL",(self.firm_id,source_id)).fetchone(): raise ValueError("La fuente no existe o está archivada.")
            conn.execute("INSERT INTO legal_articles(id,firm_id,source_id,article_number,heading,body,effective_status,source_reference) VALUES(?,?,?,?,?,?,?,?)",(article_id,self.firm_id,source_id,article_number.strip(),heading.strip(),body.strip(),effective_status,source_reference.strip()))
            self._audit(conn,"legal_article",article_id,"create",{"source_id":source_id,"article_number":article_number.strip()})
        return article_id

    @_requires("legal.read")
    def find_legal_import_by_hash(self, sha256: str) -> list[dict[str, Any]]:
        """Find prior imported legal-library records with the same source-file hash.

        The query is restricted to the current firm. A matching digest identifies
        identical file bytes; it does not prove source authenticity or legal validity.
        """
        digest = (sha256 or "").strip().lower()
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("La huella SHA-256 debe contener 64 caracteres hexadecimales.")
        with self.db.connect() as conn:
            rows = conn.execute(
                """SELECT a.id, a.source_id, a.article_number, a.heading, a.created_at,
                          s.title AS source_title
                   FROM legal_articles a
                   JOIN legal_sources s ON s.firm_id=a.firm_id AND s.id=a.source_id
                   WHERE a.firm_id=? AND s.archived_at IS NULL
                     AND instr(lower(a.source_reference), ?) > 0
                   ORDER BY a.created_at DESC, a.article_number
                   LIMIT 100""",
                (self.firm_id, digest),
            ).fetchall()
        return [dict(row) for row in rows]

    @_requires("legal.read")
    def search_legal_articles(self, query: str, include_unverified: bool = True) -> list[dict[str, Any]]:
        if not query.strip(): return []
        term=f"%{query.strip()}%"; sql="""SELECT a.*,s.title AS source_title,s.norm_type,s.verified_status AS source_verification,s.official_url,s.version_label
                 FROM legal_articles a JOIN legal_sources s ON s.firm_id=a.firm_id AND s.id=a.source_id
                 WHERE a.firm_id=? AND s.archived_at IS NULL AND (a.article_number LIKE ? OR a.heading LIKE ? OR a.body LIKE ? OR s.title LIKE ?)"""
        args=[self.firm_id,term,term,term,term]
        if not include_unverified: sql += " AND a.effective_status='Vigente verificado' AND s.verified_status='Contrastada'"
        sql += " ORDER BY s.title,a.article_number"
        with self.db.connect() as conn: return [dict(r) for r in conn.execute(sql,args).fetchall()]

    @_requires("legal.write")
    def calculate_deadline_draft(self, title: str, trigger_event: str, start_date: str, duration_value: int,
                                 unit: str, *, case_id: str | None = None, client_id: str | None = None,
                                 norm_source_id: str | None = None, article_reference: str = "", assumptions: str = "",
                                 notes: str = "", create_agenda: bool = True) -> str:
        """Calculates only a transparent draft. No legal business-day/holiday rules are inferred."""
        from datetime import date, datetime, timedelta
        from calendar import monthrange
        import re
        title=title.strip(); trigger_event=trigger_event.strip()
        if not title or not trigger_event: raise ValueError("La actividad y el evento inicial son obligatorios.")
        try: start=date.fromisoformat(start_date)
        except Exception as exc: raise ValueError("La fecha inicial debe tener formato AAAA-MM-DD.") from exc
        try: duration=int(duration_value)
        except Exception as exc: raise ValueError("La duración debe ser un entero positivo.") from exc
        if duration <= 0: raise ValueError("La duración debe ser mayor que cero.")
        if unit not in ("Días calendario","Días hábiles","Horas","Meses","Años"): raise ValueError("Unidad de plazo no válida.")
        due=""
        if unit == "Días calendario": due=(start+timedelta(days=duration)).isoformat()
        elif unit == "Meses":
            total=start.year*12+(start.month-1)+duration; y,m=divmod(total,12); m+=1; due=date(y,m,min(start.day,monthrange(y,m)[1])).isoformat()
        elif unit == "Años":
            y=start.year+duration; due=date(y,start.month,min(start.day,monthrange(y,start.month)[1])).isoformat()
        elif unit == "Horas": due=(datetime.combine(start,datetime.min.time())+timedelta(hours=duration)).isoformat(sep="T")
        else:
            # Do not calculate business-day terms without verified legal rules and holiday calendar.
            due=""
        calculation_id=new_id(); agenda_id=None
        with self.db.connect() as conn:
            if case_id and not conn.execute("SELECT 1 FROM cases WHERE firm_id=? AND id=?",(self.firm_id,case_id)).fetchone(): raise ValueError("El expediente seleccionado no pertenece a esta firma.")
            if client_id and not conn.execute("SELECT 1 FROM clients WHERE firm_id=? AND id=?",(self.firm_id,client_id)).fetchone(): raise ValueError("El cliente seleccionado no pertenece a esta firma.")
            if norm_source_id and not conn.execute("SELECT 1 FROM legal_sources WHERE firm_id=? AND id=?",(self.firm_id,norm_source_id)).fetchone(): raise ValueError("La fuente normativa no pertenece a esta firma.")
            conn.execute("""INSERT INTO deadline_calculations(id,firm_id,case_id,client_id,title,norm_source_id,article_reference,trigger_event,start_date,duration_value,unit,computed_due,computation_status,assumptions,notes)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(calculation_id,self.firm_id,case_id,client_id,title,norm_source_id,article_reference.strip(),trigger_event,start_date,duration,unit,due,"Borrador no validado",assumptions.strip(),notes.strip()))
            if create_agenda and due and unit != "Horas":
                agenda_id=new_id(); conn.execute("INSERT INTO agenda_items(id,firm_id,case_id,client_id,item_type,title,description,due_at,priority,status,responsible) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(agenda_id,self.firm_id,case_id,client_id,"Vencimiento",f"REVISAR CÁLCULO: {title}",f"Borrador de cálculo no validado. Evento: {trigger_event}. Fundamento: {article_reference or 'pendiente'}. Verificar jurídicamente antes de confiar en esta fecha.",due+"T23:59:00", "Alta","Pendiente",self.actor_id))
                conn.execute("UPDATE deadline_calculations SET agenda_item_id=? WHERE id=? AND firm_id=?",(agenda_id,calculation_id,self.firm_id))
            self._audit(conn,"deadline_calculation",calculation_id,"draft_created",{"unit":unit,"computed_due":due,"status":"Borrador no validado"})
        return calculation_id

    @_requires("legal.read")
    def list_deadline_calculations(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            return [dict(r) for r in conn.execute("""SELECT d.*,s.title AS source_title,c.case_code FROM deadline_calculations d
             LEFT JOIN legal_sources s ON s.firm_id=d.firm_id AND s.id=d.norm_source_id
             LEFT JOIN cases c ON c.firm_id=d.firm_id AND c.id=d.case_id WHERE d.firm_id=? ORDER BY d.created_at DESC""",(self.firm_id,)).fetchall()]

    @_requires("reports.read")
    def history(self, entity_id: str) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM audit_events WHERE firm_id=? AND entity_id=? ORDER BY created_at",
                                (self.firm_id, entity_id)).fetchall()
            return [dict(r) for r in rows]
