"""Recorrido de humo por todos los módulos con base temporal aislada.
No sustituye pruebas funcionales ni usa datos del usuario.
"""
import tempfile, sys, traceback
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from altior.database import Database
from app import AltiorApp, MODULES

failures=[]
with tempfile.TemporaryDirectory() as tmp:
    db_path=Path(tmp)/'altior.sqlite3'
    def db_factory(): return Database(db_path)
    def fake_login(self):
        self.session_user={'id':'smoke-admin','full_name':'Administrador de prueba','role':'Administrador','email':'smoke@example.invalid'}
        return True
    with patch('app.Database',side_effect=db_factory), patch.object(AltiorApp,'_login_gate',fake_login):
        app=AltiorApp()
        app.update_idletasks(); app.update()
        for name, _, _ in MODULES:
            try:
                app.show_module(name)
                app.update_idletasks(); app.update()
                if app.active != name:
                    raise AssertionError(f'módulo activo quedó en {app.active!r}')
            except Exception as exc:
                failures.append((name, repr(exc), traceback.format_exc()))
        app.destroy()
if failures:
    for name, err, trace in failures:
        print(f'FAIL {name}: {err}\n{trace}')
    raise SystemExit(f'{len(failures)} de {len(MODULES)} módulos fallaron')
print(f'SMOKE UI RC2: OK ({len(MODULES)} módulos renderizados en entorno temporal)')
