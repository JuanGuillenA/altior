"""SQLite database for ALTIOR integrated desktop prototype v4."""
from __future__ import annotations
import os, sqlite3, sys
from pathlib import Path
APP_NAME = "ALTIOR"
SCHEMA_VERSION = 7

class ClosingConnection(sqlite3.Connection):
    """SQLite connection that commits/rolls back and always closes on context exit."""
    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()

def default_data_dir() -> Path:
    if os.name == "nt": base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin": base = Path.home() / "Library" / "Application Support"
    else: base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / APP_NAME / "prototype_v4"

class Database:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else default_data_dir() / "altior_v4.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10, factory=ClosingConnection)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        return conn
    def initialize(self):
        with self.connect() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript('''
            CREATE TABLE IF NOT EXISTS schema_version(version INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS firms(id TEXT PRIMARY KEY,name TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')));
            CREATE TABLE IF NOT EXISTS clients(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), full_name TEXT NOT NULL,
              identification TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
              notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS cases(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              case_code TEXT NOT NULL, process_number TEXT NOT NULL DEFAULT '', matter TEXT NOT NULL,
              submatter TEXT NOT NULL DEFAULT '', legal_regime TEXT NOT NULL DEFAULT '', responsible_attorney TEXT NOT NULL DEFAULT '',
              procedure_type TEXT NOT NULL DEFAULT '', opposing_party TEXT NOT NULL DEFAULT '', authority TEXT NOT NULL DEFAULT '',
              instance TEXT NOT NULL DEFAULT '', judge TEXT NOT NULL DEFAULT '',
              status TEXT NOT NULL DEFAULT 'Iniciado' CHECK(status IN ('Iniciado','En trámite','Suspendido','Finalizado','Archivado')),
              start_date TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id), UNIQUE(firm_id,id), UNIQUE(firm_id,case_code));
            CREATE TABLE IF NOT EXISTS case_code_counters(firm_id TEXT NOT NULL REFERENCES firms(id),year INTEGER NOT NULL,last_number INTEGER NOT NULL,PRIMARY KEY(firm_id,year));
            CREATE TABLE IF NOT EXISTS agenda_items(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), case_id TEXT, client_id TEXT,
              item_type TEXT NOT NULL CHECK(item_type IN ('Tarea','Audiencia','Actividad','Vencimiento','Reunión')),
              title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', due_at TEXT NOT NULL,
              priority TEXT NOT NULL DEFAULT 'Media' CHECK(priority IN ('Baja','Media','Alta','Urgente')),
              status TEXT NOT NULL DEFAULT 'Pendiente' CHECK(status IN ('Pendiente','En curso','Completada','Cancelada')),
              responsible TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id));
            CREATE TABLE IF NOT EXISTS audit_events(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), actor_id TEXT NOT NULL,
              entity_type TEXT NOT NULL, entity_id TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')));
            CREATE TABLE IF NOT EXISTS fee_agreements(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              case_id TEXT, description TEXT NOT NULL, agreed_cents INTEGER NOT NULL CHECK(agreed_cents > 0),
              due_date TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Activo' CHECK(status IN ('Activo','Finalizado','Anulado')),
              notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS fee_payments(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), agreement_id TEXT NOT NULL,
              paid_cents INTEGER NOT NULL CHECK(paid_cents > 0), paid_on TEXT NOT NULL,
              method TEXT NOT NULL CHECK(method IN ('Efectivo','Transferencia','Tarjeta','Cheque','Otro')),
              reference TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,agreement_id) REFERENCES fee_agreements(firm_id,id), UNIQUE(firm_id,id));

            CREATE TABLE IF NOT EXISTS legal_sources(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), title TEXT NOT NULL,
              norm_type TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '', issuing_body TEXT NOT NULL DEFAULT '',
              official_number TEXT NOT NULL DEFAULT '', publication_date TEXT NOT NULL DEFAULT '',
              official_url TEXT NOT NULL DEFAULT '', version_label TEXT NOT NULL DEFAULT '',
              verified_status TEXT NOT NULL DEFAULT 'Pendiente de verificación' CHECK(verified_status IN ('Pendiente de verificación','En revisión','Contrastada','Requiere actualización')),
              verified_on TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS legal_articles(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), source_id TEXT NOT NULL,
              article_number TEXT NOT NULL, heading TEXT NOT NULL DEFAULT '', body TEXT NOT NULL,
              effective_status TEXT NOT NULL DEFAULT 'Pendiente de verificación' CHECK(effective_status IN ('Pendiente de verificación','Vigente verificado','Reformado o derogado','En revisión')),
              source_reference TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,source_id) REFERENCES legal_sources(firm_id,id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS deadline_calculations(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), case_id TEXT, client_id TEXT,
              title TEXT NOT NULL, norm_source_id TEXT, article_reference TEXT NOT NULL DEFAULT '',
              trigger_event TEXT NOT NULL, start_date TEXT NOT NULL, duration_value INTEGER NOT NULL CHECK(duration_value > 0),
              unit TEXT NOT NULL CHECK(unit IN ('Días calendario','Días hábiles','Horas','Meses','Años')),
              computed_due TEXT NOT NULL DEFAULT '', computation_status TEXT NOT NULL DEFAULT 'Borrador no validado' CHECK(computation_status IN ('Borrador no validado','Pendiente de revisión jurídica','Verificado por revisor')),
              assumptions TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', agenda_item_id TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id), FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id),
              FOREIGN KEY(firm_id,norm_source_id) REFERENCES legal_sources(firm_id,id), UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_legal_sources_search ON legal_sources(firm_id,title,norm_type,subject);
            CREATE INDEX IF NOT EXISTS idx_legal_articles_number ON legal_articles(firm_id,article_number);
            CREATE INDEX IF NOT EXISTS idx_deadline_case ON deadline_calculations(firm_id,case_id,start_date);

            CREATE INDEX IF NOT EXISTS idx_clients_firm_name ON clients(firm_id,full_name);
            CREATE INDEX IF NOT EXISTS idx_cases_firm_code ON cases(firm_id,case_code);
            CREATE INDEX IF NOT EXISTS idx_cases_firm_status ON cases(firm_id,status);
            CREATE INDEX IF NOT EXISTS idx_agenda_firm_due ON agenda_items(firm_id,due_at,status);
            CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_events(firm_id,entity_type,entity_id);
            CREATE INDEX IF NOT EXISTS idx_fee_client ON fee_agreements(firm_id,client_id,status);
            CREATE INDEX IF NOT EXISTS idx_fee_payment_agreement ON fee_payments(firm_id,agreement_id,paid_on);
            CREATE TABLE IF NOT EXISTS third_party_funds(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), client_id TEXT NOT NULL,
              case_id TEXT, purpose TEXT NOT NULL, beneficiary TEXT NOT NULL DEFAULT '',
              currency TEXT NOT NULL DEFAULT 'USD' CHECK(currency='USD'),
              status TEXT NOT NULL DEFAULT 'Abierto' CHECK(status IN ('Abierto','Cerrado','Anulado')),
              notes TEXT NOT NULL DEFAULT '', archived_at TEXT,
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id), UNIQUE(firm_id,id));
            CREATE TABLE IF NOT EXISTS third_party_fund_transactions(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id), fund_id TEXT NOT NULL,
              direction TEXT NOT NULL CHECK(direction IN ('Ingreso','Egreso','Devolución')),
              amount_cents INTEGER NOT NULL CHECK(amount_cents > 0), transaction_date TEXT NOT NULL,
              category TEXT NOT NULL DEFAULT '', counterparty TEXT NOT NULL DEFAULT '',
              reference TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,fund_id) REFERENCES third_party_funds(firm_id,id), UNIQUE(firm_id,id));
            CREATE INDEX IF NOT EXISTS idx_third_party_fund_client ON third_party_funds(firm_id,client_id,status);
            CREATE INDEX IF NOT EXISTS idx_third_party_tx_fund_date ON third_party_fund_transactions(firm_id,fund_id,transaction_date);
            CREATE TABLE IF NOT EXISTS accounting_transactions(
              id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id),
              transaction_type TEXT NOT NULL CHECK(transaction_type IN ('Ingreso','Gasto')),
              amount_cents INTEGER NOT NULL CHECK(amount_cents > 0), transaction_date TEXT NOT NULL,
              category TEXT NOT NULL, description TEXT NOT NULL, client_id TEXT, case_id TEXT,
              payment_method TEXT NOT NULL DEFAULT 'Otro' CHECK(payment_method IN ('Efectivo','Transferencia','Tarjeta','Cheque','Otro')),
              reference TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
              source_type TEXT NOT NULL DEFAULT 'manual', source_id TEXT NOT NULL DEFAULT '',
              created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
              FOREIGN KEY(firm_id,client_id) REFERENCES clients(firm_id,id),
              FOREIGN KEY(firm_id,case_id) REFERENCES cases(firm_id,id), UNIQUE(firm_id,id),
              UNIQUE(firm_id,source_type,source_id));
            CREATE INDEX IF NOT EXISTS idx_accounting_firm_date ON accounting_transactions(firm_id,transaction_date,transaction_type);
            ''')
            # Migración compatible: agrega columnas sin borrar ni recrear expedientes existentes.
            existing_columns={row['name'] for row in c.execute('PRAGMA table_info(cases)').fetchall()}
            for column, declaration in {
                'submatter': "TEXT NOT NULL DEFAULT ''",
                'legal_regime': "TEXT NOT NULL DEFAULT ''",
                'responsible_attorney': "TEXT NOT NULL DEFAULT ''",
            }.items():
                if column not in existing_columns:
                    c.execute(f'ALTER TABLE cases ADD COLUMN {column} {declaration}')
            rows=c.execute('SELECT version FROM schema_version').fetchall()
            if not rows: c.execute('INSERT INTO schema_version(version) VALUES(?)',(SCHEMA_VERSION,))
            elif max(r['version'] for r in rows)>SCHEMA_VERSION: raise RuntimeError('La base fue creada por una versión más nueva de ALTIOR.')
            elif max(r['version'] for r in rows)<SCHEMA_VERSION:
                c.execute('DELETE FROM schema_version'); c.execute('INSERT INTO schema_version(version) VALUES(?)',(SCHEMA_VERSION,))
