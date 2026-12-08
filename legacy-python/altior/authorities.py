"""Catálogo local y configurable de autoridades/unidades por firma.

El catálogo inicial es una taxonomía general, no un padrón oficial completo.
Cada firma puede añadir o actualizar registros conforme valide fuentes oficiales.
"""
from __future__ import annotations
from .service import _requires
import uuid
from typing import Any

SEED = [
    ("Consejo de la Judicatura", "Administrativa", "Nacional", "Nacional", "Consejo de la Judicatura"),
    ("Unidad Judicial Civil", "Judicial", "Primera instancia", "Civil", "Unidad Judicial Civil"),
    ("Unidad Judicial de Familia, Mujer, Niñez y Adolescencia", "Judicial", "Primera instancia", "Familia", "Unidad Judicial de Familia, Mujer, Niñez y Adolescencia"),
    ("Unidad Judicial Penal", "Judicial", "Primera instancia", "Penal", "Unidad Judicial Penal"),
    ("Unidad Judicial de Trabajo", "Judicial", "Primera instancia", "Laboral", "Unidad Judicial de Trabajo"),
    ("Unidad Judicial de Tránsito", "Judicial", "Primera instancia", "Tránsito", "Unidad Judicial de Tránsito"),
    ("Unidad Judicial de Violencia contra la Mujer o miembros del núcleo familiar", "Judicial", "Primera instancia", "Violencia intrafamiliar", "Unidad Judicial especializada"),
    ("Unidad Judicial Multicompetente", "Judicial", "Primera instancia", "Multicompetente", "Unidad Judicial Multicompetente"),
    ("Tribunal de Garantías Penales", "Judicial", "Primera instancia", "Penal", "Tribunal de Garantías Penales"),
    ("Corte Provincial de Justicia", "Judicial", "Segunda instancia", "Varias materias", "Corte Provincial"),
    ("Corte Nacional de Justicia", "Judicial", "Casación", "Según competencia", "Corte Nacional"),
    ("Tribunal Contencioso Administrativo", "Judicial", "Primera instancia", "Contencioso-administrativo", "Tribunal Contencioso Administrativo"),
    ("Tribunal Contencioso Tributario", "Judicial", "Primera instancia", "Contencioso-tributario", "Tribunal Contencioso Tributario"),
    ("Fiscalía General del Estado", "Fiscalía", "Investigación", "Penal", "Fiscalía"),
    ("Defensoría Pública", "Asistencia jurídica", "Nacional", "Varias materias", "Defensoría Pública"),
    ("Servicio de Rentas Internas (SRI)", "Administrativa", "Administrativa", "Tributario", "SRI"),
    ("Ministerio del Trabajo", "Administrativa", "Administrativa", "Laboral", "Ministerio del Trabajo"),
    ("Superintendencia de Compañías, Valores y Seguros", "Administrativa", "Administrativa", "Societario", "Superintendencia"),
    ("Gobierno Autónomo Descentralizado", "Administrativa", "Administrativa", "Varias materias", "GAD"),
]

class AuthorityCatalogService:
    def __init__(self, db, firm_id: str, actor_id: str = 'usuario-local-prototipo'):
        self.db, self.firm_id, self.actor_id = db, firm_id, actor_id
        with db.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS authority_catalog (
                id TEXT PRIMARY KEY, firm_id TEXT NOT NULL REFERENCES firms(id),
                name TEXT NOT NULL, authority_type TEXT NOT NULL DEFAULT '',
                instance_level TEXT NOT NULL DEFAULT '', matter TEXT NOT NULL DEFAULT '',
                province TEXT NOT NULL DEFAULT '', canton TEXT NOT NULL DEFAULT '',
                unit_name TEXT NOT NULL DEFAULT '', official_url TEXT NOT NULL DEFAULT '',
                verified_on TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                updated_at TEXT NOT NULL DEFAULT(strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                UNIQUE(firm_id,name,province,canton,unit_name))''')
            c.execute('CREATE INDEX IF NOT EXISTS idx_authorities_filter ON authority_catalog(firm_id,active,province,canton,matter,instance_level)')
            count = c.execute('SELECT COUNT(*) n FROM authority_catalog WHERE firm_id=?', (firm_id,)).fetchone()['n']
            if count == 0:
                for name, typ, level, matter, unit in SEED:
                    c.execute('''INSERT OR IGNORE INTO authority_catalog
                        (id,firm_id,name,authority_type,instance_level,matter,unit_name)
                        VALUES(?,?,?,?,?,?,?)''', (str(uuid.uuid4()), firm_id, name, typ, level, matter, unit))

    @_requires("legal.read")
    def list(self, search: str = '', province: str = '', canton: str = '', matter: str = '', instance_level: str = '', active_only: bool = True) -> list[dict[str, Any]]:
        sql='SELECT * FROM authority_catalog WHERE firm_id=?'; args=[self.firm_id]
        if active_only: sql += ' AND active=1'
        for col, val in [('province',province),('canton',canton),('matter',matter),('instance_level',instance_level)]:
            if val: sql += f' AND {col}=?'; args.append(val)
        if search.strip():
            q=f'%{search.strip()}%'; sql += ' AND (name LIKE ? OR unit_name LIKE ? OR province LIKE ? OR canton LIKE ?)'; args.extend([q,q,q,q])
        sql += ' ORDER BY province,canton,name COLLATE NOCASE'
        with self.db.connect() as c: return [dict(r) for r in c.execute(sql,args).fetchall()]

    @_requires("legal.write")
    def upsert(self, name: str, authority_type: str = '', instance_level: str = '', matter: str = '', province: str = '', canton: str = '', unit_name: str = '', official_url: str = '', verified_on: str = '', ident: str | None = None) -> str:
        name=name.strip()
        if not name: raise ValueError('El nombre de la autoridad es obligatorio.')
        vals=(name,authority_type.strip(),instance_level.strip(),matter.strip(),province.strip(),canton.strip(),unit_name.strip(),official_url.strip(),verified_on.strip())
        with self.db.connect() as c:
            if ident:
                cur=c.execute('''UPDATE authority_catalog SET name=?,authority_type=?,instance_level=?,matter=?,province=?,canton=?,unit_name=?,official_url=?,verified_on=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=?''', (*vals,self.firm_id,ident))
                if cur.rowcount != 1: raise ValueError('Autoridad no encontrada en esta firma.')
                result=ident; action='update'
            else:
                result=str(uuid.uuid4())
                c.execute('''INSERT INTO authority_catalog(id,firm_id,name,authority_type,instance_level,matter,province,canton,unit_name,official_url,verified_on) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(result,self.firm_id,*vals)); action='create'
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4()),self.firm_id,self.actor_id,'authority_catalog',result,action,name))
        return result

    @_requires("legal.write")
    def deactivate(self, ident: str) -> None:
        with self.db.connect() as c:
            cur=c.execute("UPDATE authority_catalog SET active=0,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE firm_id=? AND id=? AND active=1",(self.firm_id,ident))
            if cur.rowcount != 1: raise ValueError('Autoridad no encontrada o ya inactiva.')
            c.execute('INSERT INTO audit_events(id,firm_id,actor_id,entity_type,entity_id,action,details) VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4()),self.firm_id,self.actor_id,'authority_catalog',ident,'deactivate',''))
