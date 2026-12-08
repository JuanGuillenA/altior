"""Gestión inicial de usuarios de ALTIOR. Base de prototipo, no certificación de seguridad."""
from __future__ import annotations
import hashlib, hmac, os, re, secrets, uuid
from datetime import datetime, timezone
from typing import Any
from .service import _requires

ROLES = ("Administrador", "Abogado", "Asistente", "Contabilidad", "Solo lectura")
PBKDF2_ITERATIONS = 600_000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _password_hash(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return salt.hex(), digest.hex()


def _valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()))


class UserService:
    """Cuentas y roles limitados a una firma; las sesiones reales aún requieren integración."""
    def __init__(self, db, firm_id: str, actor_id: str = "administrador-local"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with self.db.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS firm_users (
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id),
              full_name TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL,
              password_salt TEXT NOT NULL, password_hash TEXT NOT NULL,
              active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
              must_change_password INTEGER NOT NULL DEFAULT 1 CHECK(must_change_password IN (0,1)),
              failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
              UNIQUE(firm_id,email), UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_firm_users_email ON firm_users(firm_id,email);
            ''')

    def _audit(self, c, entity_id: str, action: str, details: str = ""):
        c.execute("INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)",
                  (str(uuid.uuid4()), self.firm_id, self.actor_id, "firm_user", entity_id, action, details))

    @_requires("users.manage")
    def create_user(self, full_name: str, email: str, role: str, password: str) -> str:
        full_name, email = full_name.strip(), email.strip().lower()
        if not full_name: raise ValueError("El nombre es obligatorio.")
        if not _valid_email(email): raise ValueError("Ingresa un correo válido.")
        if role not in ROLES: raise ValueError("El rol seleccionado no es válido.")
        if len(password) < 12 or not any(x.islower() for x in password) or not any(x.isupper() for x in password) or not any(x.isdigit() for x in password):
            raise ValueError("La contraseña temporal debe tener al menos 12 caracteres, mayúscula, minúscula y número.")
        salt, digest = _password_hash(password)
        uid, now = str(uuid.uuid4()), _now()
        with self.db.connect() as c:
            if c.execute("SELECT 1 FROM firms WHERE id=?", (self.firm_id,)).fetchone() is None:
                raise ValueError("La firma no existe.")
            try:
                c.execute("INSERT INTO firm_users(id,firm_id,full_name,email,role,password_salt,password_hash,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
                          (uid,self.firm_id,full_name,email,role,salt,digest,now,now))
            except Exception as e:
                if "UNIQUE" in str(e).upper(): raise ValueError("Ya existe una cuenta con ese correo en esta firma.") from e
                raise
            self._audit(c,uid,"user_created",f"role={role};email={email}")
        return uid

    @_requires("users.manage")
    def list_users(self, include_inactive: bool = True) -> list[dict[str, Any]]:
        sql="SELECT id,full_name,email,role,active,must_change_password,failed_attempts,locked_until,created_at,updated_at FROM firm_users WHERE firm_id=?"
        args=[self.firm_id]
        if not include_inactive: sql += " AND active=1"
        sql += " ORDER BY full_name COLLATE NOCASE"
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]

    def authenticate(self, email: str, password: str) -> dict[str, Any] | None:
        """Comprueba credenciales; no implica que la interfaz principal ya exija login."""
        email=email.strip().lower()
        with self.db.connect() as c:
            row=c.execute("SELECT * FROM firm_users WHERE firm_id=? AND email=?",(self.firm_id,email)).fetchone()
            if not row or not row["active"]: return None
            if row["locked_until"] and row["locked_until"] > _now(): return None
            digest=hashlib.pbkdf2_hmac("sha256",password.encode("utf-8"),bytes.fromhex(row["password_salt"]),PBKDF2_ITERATIONS).hex()
            if not hmac.compare_digest(digest,row["password_hash"]):
                attempts=row["failed_attempts"]+1
                locked=""
                if attempts >= 5:
                    from datetime import timedelta
                    locked=(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat(timespec="seconds")
                    attempts=0
                c.execute("UPDATE firm_users SET failed_attempts=?,locked_until=?,updated_at=? WHERE id=?",(attempts,locked,_now(),row["id"]))
                self._audit(c,row["id"],"login_failed",f"email={email}")
                return None
            c.execute("UPDATE firm_users SET failed_attempts=0,locked_until='',updated_at=? WHERE id=?",(_now(),row["id"]))
            self._audit(c,row["id"],"credential_check_success",f"role={row['role']}")
            return {"id":row["id"],"firm_id":row["firm_id"],"full_name":row["full_name"],"email":row["email"],"role":row["role"],"must_change_password":bool(row["must_change_password"])}

    @_requires("users.manage")
    def set_active(self, user_id: str, active: bool) -> None:
        with self.db.connect() as c:
            row=c.execute("SELECT id FROM firm_users WHERE firm_id=? AND id=?",(self.firm_id,user_id)).fetchone()
            if not row: raise ValueError("Usuario no encontrado en esta firma.")
            c.execute("UPDATE firm_users SET active=?,updated_at=? WHERE firm_id=? AND id=?",(1 if active else 0,_now(),self.firm_id,user_id))
            self._audit(c,user_id,"user_activated" if active else "user_deactivated")

    @_requires("users.manage")
    def change_password(self, user_id: str, new_password: str) -> None:
        if len(new_password) < 12 or not any(x.islower() for x in new_password) or not any(x.isupper() for x in new_password) or not any(x.isdigit() for x in new_password):
            raise ValueError("La contraseña debe tener al menos 12 caracteres, mayúscula, minúscula y número.")
        salt,digest=_password_hash(new_password); now=_now()
        with self.db.connect() as c:
            row=c.execute("SELECT id FROM firm_users WHERE firm_id=? AND id=?",(self.firm_id,user_id)).fetchone()
            if not row: raise ValueError("Usuario no encontrado en esta firma.")
            c.execute("UPDATE firm_users SET password_salt=?,password_hash=?,must_change_password=0,failed_attempts=0,locked_until='',updated_at=? WHERE firm_id=? AND id=?",(salt,digest,now,self.firm_id,user_id))
            self._audit(c,user_id,"password_changed")

    @staticmethod
    def permission_for_module(module: str) -> str:
        """Mapea cada módulo a un permiso mínimo de lectura."""
        mapping = {
            "Inicio": "dashboard.read", "Clientes": "clients.read",
            "Expedientes": "cases.read", "Agenda": "agenda.read",
            "Tareas": "agenda.read", "Audiencias": "agenda.read",
            "Escritos": "documents.read", "Documentos": "documents.read",
            "Biblioteca Jurídica": "legal.read", "Calculadora de Plazos": "legal.read",
            "IA Jurídica": "legal.read", "SATJE": "cases.read",
            "Sincronización": "sync.read", "Integraciones": "integrations.read",
            "Correo": "communications.read", "WhatsApp": "communications.read",
            "Honorarios y Pagos": "finance.read", "Fondos de Terceros": "finance.read",
            "Contabilidad": "finance.read", "Facturación Electrónica": "finance.read",
            "Firma Electrónica": "documents.read", "Reportes": "reports.read",
            "Usuarios": "users.manage", "Configuración": "firm.configure",
            "Pago Suscripción": "license.manage", "Respaldos": "backups.manage",
        }
        return mapping.get(module, "dashboard.read")

    @staticmethod
    def allowed(role: str, permission: str) -> bool:
        """Matriz central de permisos para el prototipo; no sustituye controles de API."""
        base = {
          "Administrador": {
            "dashboard.read", "clients.read", "clients.write", "cases.read", "cases.write",
            "agenda.read", "agenda.write", "finance.read", "finance.write", "finance.summary", "documents.read",
            "documents.write", "reports.read", "legal.read", "legal.write", "users.manage",
            "firm.configure", "sync.read", "sync.manage", "integrations.read", "integrations.manage",
            "communications.read", "communications.send", "license.manage", "backups.manage"
          },
          "Abogado": {
            "dashboard.read", "clients.read", "clients.write", "cases.read", "cases.write",
            "agenda.read", "agenda.write", "finance.read", "documents.read", "documents.write",
            "reports.read", "legal.read", "legal.write", "sync.read", "integrations.read",
            "communications.read", "communications.send"
          },
          "Asistente": {
            "dashboard.read", "clients.read", "clients.write", "cases.read", "cases.write",
            "agenda.read", "agenda.write", "documents.read", "documents.write", "legal.read",
            "sync.read", "communications.read"
          },
          "Contabilidad": {
            "dashboard.read", "clients.read", "cases.read", "finance.read", "finance.write",
            "reports.read", "sync.read"
          },
          "Solo lectura": {
            "dashboard.read", "clients.read", "cases.read", "agenda.read", "finance.read",
            "documents.read", "reports.read", "legal.read", "sync.read", "integrations.read",
            "communications.read"
          },
        }
        return permission in base.get(role, set())

    @staticmethod
    def module_writable(module: str) -> str | None:
        """Permiso exigido al ejecutar acciones de escritura desde la barra de acciones."""
        mapping = {
            "Clientes": "clients.write", "Expedientes": "cases.write",
            "Agenda": "agenda.write", "Tareas": "agenda.write", "Audiencias": "agenda.write",
            "Escritos": "documents.write", "Documentos": "documents.write",
            "Biblioteca Jurídica": "legal.write", "Calculadora de Plazos": "legal.write",
            "SATJE": "cases.write", "Sincronización": "sync.manage",
            "Integraciones": "integrations.manage", "Correo": "communications.send",
            "WhatsApp": "communications.send", "Honorarios y Pagos": "finance.write",
            "Fondos de Terceros": "finance.write", "Contabilidad": "finance.write",
            "Facturación Electrónica": "finance.write", "Firma Electrónica": "documents.write",
            "Usuarios": "users.manage", "Configuración": "firm.configure",
            "Pago Suscripción": "license.manage", "Respaldos": "backups.manage",
        }
        return mapping.get(module)
