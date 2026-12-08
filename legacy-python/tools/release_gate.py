#!/usr/bin/env python3
"""Auditoría estática de preliberación; no reemplaza pruebas externas."""
from pathlib import Path
import re, sys, subprocess, shutil
ROOT = Path(__file__).resolve().parents[1]
app = (ROOT / 'app.py').read_text(encoding='utf-8')
checks = []
def check(name, ok, detail): checks.append((name, bool(ok), detail))
check('Versión única de candidata', "APP_VERSION = '0.68.0-rc14'" in app and "APP_VERSION_LABEL = 'RC integrada 0.68.0-rc14'" in app, 'app.py')
check('Sin etiquetas antiguas en ventana principal', not re.search(r'Gestión Jurídica · v(?:5[6-9]|6[0-4])|ALTIOR v57', app), 'app.py')
match = re.search(r'MODULES=\[(.*?)\]\n', app, re.S)
names = re.findall(r"\('([^']+)'\s*,", match.group(1)) if match else []
dispatch = app[app.index('    def show_module(self,name):'):app.index('    def dashboard(self):')]
missing = [name for name in names if name not in dispatch]
check('Módulos declarados con referencia de navegación', not missing, f'{len(names)} declarados; sin referencia: {missing}')
check('Advertencia de seguridad visible', 'No usar todavía con datos sensibles' in app, 'pie de la aplicación')
# Static audit of public service methods: business operations must declare a permission.
import ast
unguarded = []
ignore_public = {'set_session','require_permission','create_firm','authenticate','close','permission_for_module','allowed','module_writable'}
for source in (ROOT / 'altior').glob('*.py'):
    try: tree = ast.parse(source.read_text(encoding='utf-8'))
    except SyntaxError as exc:
        unguarded.append(f'{source.name}: sintaxis: {exc}'); continue
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name.endswith('Service'):
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and not method.name.startswith('_') and method.name not in ignore_public:
                    decorators = [ast.unparse(d) for d in method.decorator_list]
                    if not any('_requires' in d for d in decorators):
                        unguarded.append(f'{source.name}:{method.lineno} {node.name}.{method.name}')
check('Operaciones públicas de servicios con permiso explícito', not unguarded, f'sin protección explícita: {unguarded}')
reconcile = (ROOT / 'altior' / 'sync_reconcile.py').read_text(encoding='utf-8')
reconcile_ok = all(re.search(r'@_requires\("' + permission + r'"\)\s+def ' + method + r'\b', reconcile)
                   for method, permission in [('apply_reviewed','sync.manage'),('list_conflicts','sync.read'),('resolve_conflict','sync.manage')])
check('Reconciliación de sincronización protegida por rol', reconcile_ok, 'apply_reviewed / list_conflicts / resolve_conflict')
docs_source = (ROOT / 'altior' / 'documents.py').read_text(encoding='utf-8')
backup_source = (ROOT / 'altior' / 'full_backups.py').read_text(encoding='utf-8')
doc_encryption_ok = all(token in docs_source for token in ('AESGCM','DOC_MAGIC = b"ALTDOCE1"','_migrate_legacy_files','_decrypt_bytes')) and "'.altior-document.key'" in backup_source
check('Cifrado de binarios documentales y clave en respaldo integral', doc_encryption_ok, 'AES-GCM por archivo; clave incluida solo en respaldo cifrado')
writing_encryption_ok = all(token in docs_source for token in ('TEXT_MAGIC = "ALTSTR1:"','_encrypt_text','_decrypt_text','_migrate_legacy_writing_text'))
check('Cifrado de cuerpos de escritos y versiones', writing_encryption_ok, 'cifrado autenticado de body/body_html; búsqueda funcional tras descifrado autorizado')
key_store_source = (ROOT / 'altior' / 'key_store.py').read_text(encoding='utf-8')
launch_mac = (ROOT / 'INICIAR_MAC.command').read_text(encoding='utf-8')
launch_win = (ROOT / 'INICIAR_WINDOWS.bat').read_text(encoding='utf-8')
keyring_ok = all(token in key_store_source for token in ('ALTIOR_REQUIRE_OS_KEYRING','os-keyring','load_or_create_key')) and 'ALTIOR_REQUIRE_OS_KEYRING=1' in launch_mac and 'ALTIOR_REQUIRE_OS_KEYRING=1' in launch_win
check('Almacén seguro del SO exigido por lanzadores de escritorio', keyring_ok, 'Keychain/credenciales del SO; falla cerrada si no hay backend')
startup_safe = all(token in app for token in ('No se pudo iniciar la protección documental','No se creó una clave sustituta','restaura la clave desde un respaldo integral válido'))
check('Error de inicio documental comunicado sin regenerar clave', startup_safe, 'mensaje visible de fallo seguro')
# Execute current checks against this candidate instead of relying on historical result files.
compile_run = subprocess.run([sys.executable, '-m', 'compileall', '-q', 'app.py', 'altior', 'tests'], cwd=ROOT, capture_output=True, text=True)
check('Compilación Python actual', compile_run.returncode == 0, (compile_run.stderr or compile_run.stdout or 'compileall OK')[-1200:])
tests_run = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], cwd=ROOT, capture_output=True, text=True)
tests_output = (tests_run.stdout + tests_run.stderr).strip()
check('Suite unitaria completa', tests_run.returncode == 0, tests_output[-1800:] or 'sin salida')
if shutil.which('xvfb-run'):
    ui_run = subprocess.run(['xvfb-run', '-a', sys.executable, 'tools/smoke_ui_v52.py'], cwd=ROOT, capture_output=True, text=True)
    check('Recorrido de interfaz de los módulos', ui_run.returncode == 0, (ui_run.stdout + ui_run.stderr).strip()[-1800:])
else:
    check('Recorrido de interfaz de los módulos', False, 'xvfb-run no está disponible; ejecutar tools/smoke_ui_rc2.py en un entorno gráfico')
# Known production blockers are explicit gates, not inferred as solved by source presence.
blockers = [
 'No se verificó en este entorno OAuth real para Gmail/Microsoft ni envío/recepción de correo.',
 'No se verificó conexión oficial de SATJE ni API productiva de WhatsApp Business.',
 'No se verificó facturación electrónica SRI real ni firma electrónica criptográficamente validada.',
 'No se desplegó ni sometió a pruebas de recuperación un servidor de sincronización de producción.',
 'No se ha validado cifrado de todos los datos en reposo ni almacenamiento de claves en el almacén seguro del sistema operativo; faltan auditoría independiente y controles de autorización de extremo a extremo.',
 'No se generaron binarios nativos firmados/notarizados para macOS/Windows ni clientes Android/iOS.'
]
print('ALTIOR · AUDITORÍA ESTÁTICA DE PRELIBERACIÓN')
for name, ok, detail in checks: print(f"[{'OK' if ok else 'FALLO'}] {name}: {detail}")
print('\nBLOQUEOS DE PRODUCCIÓN QUE REQUIEREN VALIDACIÓN REAL:')
for item in blockers: print(f'- {item}')
print(f'\nResultado estático: {sum(ok for _,ok,_ in checks)}/{len(checks)} comprobaciones. Esto no declara el producto listo para producción.')
strict_release = '--strict-release' in sys.argv
checks_pass = all(ok for _, ok, _ in checks)
if strict_release:
    print(f"Modo estricto de liberación: {'BLOQUEADO' if blockers else 'sin bloqueos documentados'}")
    if blockers:
        print("No se autoriza distribución comercial: existen dependencias externas/operativas pendientes.")
sys.exit(0 if checks_pass and (not strict_release or not blockers) else 1)
