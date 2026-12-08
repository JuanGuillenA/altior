"""Configuración por firma para ALTIOR. Prototipo: no guarda secretos de integraciones."""
from __future__ import annotations
import json
from .service import new_id, _requires

DEFAULTS = {
    "primary_color": "#6D1F2B",
    "dark_color": "#531720",
    "accent_color": "#E8DDCB",
    "background_color": "#F7F4EF",
    "text_color": "#292929",
    "timezone": "America/Guayaquil",
    "date_format": "DD/MM/AAAA",
    "alert_urgent_hours": "24",
    "alert_soon_days": "3",
    "hearing_reminders": "7,1,0.04",
    "document_footer": "Documento generado con ALTIOR",
    "default_document_category": "Escrito",
    "logo_path": "",
    "export_folder": "",
    "firm_address": "",
    "firm_phone": "",
    "firm_email": "",
    "firm_website": "",
    "currency": "USD",
    "font_family": "Helvetica",
    "font_size": "10",
}

class SettingsService:
    def __init__(self, db, firm_id: str, actor_id: str = "usuario-local-prototipo"):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with self.db.connect() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS firm_settings (
                firm_id TEXT NOT NULL REFERENCES firms(id) ON DELETE CASCADE,
                setting_key TEXT NOT NULL, setting_value TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                PRIMARY KEY(firm_id, setting_key))""")
            c.execute("""CREATE TABLE IF NOT EXISTS firm_profile (
                firm_id TEXT PRIMARY KEY REFERENCES firms(id) ON DELETE CASCADE,
                address TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
                website TEXT NOT NULL DEFAULT '', logo_path TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')))""")
            c.execute("INSERT OR IGNORE INTO firm_profile(firm_id) VALUES (?)", (self.firm_id,))
            for k, v in DEFAULTS.items():
                c.execute("INSERT OR IGNORE INTO firm_settings(firm_id,setting_key,setting_value) VALUES (?,?,?)", (self.firm_id,k,v))

    @_requires("firm.configure")
    def get_all(self) -> dict[str, str]:
        with self.db.connect() as c:
            row = c.execute("SELECT name FROM firms WHERE id=?", (self.firm_id,)).fetchone()
            if not row:
                raise ValueError("La firma configurada no existe.")
            result = {"firm_name": row["name"]}
            result.update({r["setting_key"]: r["setting_value"] for r in c.execute("SELECT setting_key,setting_value FROM firm_settings WHERE firm_id=?", (self.firm_id,))})
            p = c.execute("SELECT * FROM firm_profile WHERE firm_id=?", (self.firm_id,)).fetchone()
            if p:
                result.update({"firm_address":p["address"], "firm_phone":p["phone"], "firm_email":p["email"], "firm_website":p["website"], "logo_path":p["logo_path"]})
            for k,v in DEFAULTS.items(): result.setdefault(k,v)
            return result

    @_requires("firm.configure")
    def update(self, values: dict[str, str]) -> None:
        current = self.get_all()
        allowed = set(DEFAULTS) | {"firm_name","firm_address","firm_phone","firm_email","firm_website"}
        unknown = set(values) - allowed
        if unknown: raise ValueError("Configuraciones no reconocidas: " + ", ".join(sorted(unknown)))
        merged = {**current, **{k: str(v).strip() for k,v in values.items()}}
        name = merged["firm_name"].strip()
        if not name: raise ValueError("El nombre de la firma es obligatorio.")
        for key in ("primary_color","dark_color","accent_color","background_color","text_color"):
            val = merged[key]
            if len(val) != 7 or not val.startswith("#") or any(ch not in "0123456789abcdefABCDEF" for ch in val[1:]):
                raise ValueError(f"El color {key} debe tener formato hexadecimal #RRGGBB.")
        try:
            urgent = int(merged["alert_urgent_hours"]); soon = int(merged["alert_soon_days"])
            if not 1 <= urgent <= 168: raise ValueError
            if not 1 <= soon <= 90: raise ValueError
        except ValueError as exc:
            raise ValueError("Las alertas deben ser números: horas urgentes entre 1 y 168; días próximos entre 1 y 90.") from exc
        if merged["currency"] not in ("USD",):
            raise ValueError("En esta versión el código de moneda habilitado es USD.")
        if merged['font_family'] not in ('Helvetica','Arial','Times New Roman','Georgia','Verdana','Aptos'):
            raise ValueError('La tipografía seleccionada no está permitida en esta versión.')
        try:
            if not 8 <= int(merged['font_size']) <= 18: raise ValueError
        except ValueError as exc:
            raise ValueError('El tamaño de letra debe estar entre 8 y 18 puntos.') from exc
        with self.db.connect() as c:
            c.execute("UPDATE firms SET name=? WHERE id=?", (name,self.firm_id))
            for key in DEFAULTS:
                c.execute("""INSERT INTO firm_settings(firm_id,setting_key,setting_value,updated_at) VALUES (?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'))
                    ON CONFLICT(firm_id,setting_key) DO UPDATE SET setting_value=excluded.setting_value,updated_at=excluded.updated_at""", (self.firm_id,key,merged[key]))
            c.execute("""UPDATE firm_profile SET address=?,phone=?,email=?,website=?,logo_path=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=?""",
                      (merged["firm_address"],merged["firm_phone"],merged["firm_email"],merged["firm_website"],merged["logo_path"],self.firm_id))
            c.execute("INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES (?,?,?,?,?,?,?)",
                      (new_id(),self.firm_id,self.actor_id,"firm_settings",self.firm_id,"update",json.dumps({"keys":sorted(values)},ensure_ascii=False)))
