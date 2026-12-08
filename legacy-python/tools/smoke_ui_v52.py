"""Smoke test UI under Xvfb; uses an isolated temporary database and never touches user data."""
import tempfile, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unittest.mock import patch
from altior.database import Database
from app import AltiorApp

with tempfile.TemporaryDirectory() as tmp:
    db_path=Path(tmp)/'altior.sqlite3'
    def db_factory(): return Database(db_path)
    def fake_login(self):
        self.session_user={'id':'smoke-admin','full_name':'Administrador de prueba','role':'Administrador','email':'smoke@example.invalid'}
        return True
    with patch('app.Database',side_effect=db_factory), patch.object(AltiorApp,'_login_gate',fake_login):
        app=AltiorApp()
        app.update_idletasks(); app.update()
        assert app.active=='Inicio'
        assert app.back_button is not None and app.forward_button is not None
        app.show_module('Configuración'); app.update_idletasks(); app.update()
        app.show_module('Expedientes'); app.update_idletasks(); app.update()
        app.show_module('Escritos'); app.update_idletasks(); app.update()
        tid=app.templates.create('Plantilla smoke','Texto de prueba')
        assert app.templates.get(tid)['title']=='Plantilla smoke'
        app.show_module('IA Jurídica'); app.update_idletasks(); app.update()
        assert app.active=='IA Jurídica'
        app.destroy()
print('SMOKE UI V52: OK (Inicio, Configuración, Expedientes, Escritos, plantillas, IA Jurídica)')
