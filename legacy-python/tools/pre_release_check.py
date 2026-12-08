"""Auditoría estática previa a liberación de ALTIOR; no certifica seguridad."""
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    'app.py', 'requirements.txt', 'docs/MANUAL_USUARIO_ES.md',
    'docs/MANUAL_USUARIO_ES.pdf', 'docs/MANUAL_USUARIO_ES.docx',
    'docs/ESTADO_REAL_Y_BLOQUEOS_PRELIBERACION.md',
    'docs/API_SERVIDOR_EXPERIMENTAL.md', 'RELEASE_CHECKLIST_V36.md', 'packaging/ALTIOR_windows.iss', 'packaging/ALTIOR_mac.spec', 'packaging/INSTRUCCIONES_DE_COMPILACION.md', 'docs/PLAN_DE_ENTREGA_ESCRITORIO_V37.md', 'deploy/experimental/Dockerfile', 'deploy/experimental/compose.yaml', 'deploy/experimental/README.md', 'tests/test_sync_end_to_end.py', 'altior/sync_files.py', 'tests/test_sync_files_client.py', 'docs/ARCHIVOS_SYNC_CLIENTE_EXPERIMENTAL_V41.md', 'tests/test_sync_document_integration.py', 'tests/test_sync_document_download.py', 'docs/ARCHIVOS_SYNC_DOCUMENTOS_V43.md', 'docs/ENDURECIMIENTO_API_V44.md', 'docs/SYNC_METADATA_DOCUMENTAL_V45.md', 'docs/VALIDACION_METADATA_DOCUMENTAL_V46.md',
]
BLOCKERS = [
    'API experimental no desplegada ni auditada para producción',
    'Sincronización integral de documentos y todas las entidades pendiente',
    'Aplicaciones nativas Android/iOS no incluidas',
    'Instaladores firmados/notarizados para Windows/macOS pendientes',
    'Integraciones oficiales requieren credenciales, permisos y pruebas del proveedor',
    'Auditoría independiente de seguridad y privacidad pendiente',
]

def run() -> int:
    checks = []
    for rel in REQUIRED:
        checks.append({'check': f'required:{rel}', 'ok': (ROOT / rel).is_file()})
    # No inspeccionar entornos virtuales ni paquetes de terceros: certifi incluye
    # cacert.pem (certificados CA públicos), que no es una clave privada del proyecto.
    excluded_dirs = {'.venv', '.venv-build', '__pycache__', '.git', 'build', 'dist'}
    forbidden_suffixes = {'.db', '.sqlite', '.sqlite3', '.p12', '.pfx', '.key'}
    forbidden = []
    for p in ROOT.rglob('*'):
        if not p.is_file() or any(part in excluded_dirs for part in p.parts):
            continue
        if p.suffix.lower() in forbidden_suffixes:
            forbidden.append(str(p.relative_to(ROOT)))
        elif p.suffix.lower() == '.pem':
            # Solo bloquear PEM que contengan material de clave privada, no CA públicos.
            try:
                sample = p.read_text(encoding='utf-8', errors='ignore')[:20000]
            except OSError:
                sample = ''
            if 'PRIVATE KEY-----' in sample:
                forbidden.append(str(p.relative_to(ROOT)))
    checks.append({'check': 'no_database_or_private_key_files', 'ok': not forbidden, 'found': forbidden})
    py = subprocess.run([sys.executable, '-m', 'py_compile', 'app.py', *[str(x.relative_to(ROOT)) for x in (ROOT/'altior').glob('*.py')]], cwd=ROOT, capture_output=True, text=True)
    checks.append({'check': 'python_compile', 'ok': py.returncode == 0, 'detail': (py.stderr or py.stdout)[-2000:]})
    tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=ROOT, capture_output=True, text=True)
    checks.append({'check': 'unit_tests', 'ok': tests.returncode == 0, 'detail': (tests.stdout + tests.stderr)[-3000:]})
    app_text = (ROOT / 'app.py').read_text(encoding='utf-8') if (ROOT / 'app.py').is_file() else ''
    version_match = re.search(r"^APP_VERSION\s*=\s*['\"]([^'\"]+)['\"]", app_text, re.M)
    result = {
        'product': 'ALTIOR', 'version': version_match.group(1) if version_match else 'unknown', 'scope': 'development QA only',
        'static_and_automated_checks_pass': all(c['ok'] for c in checks),
        'release_allowed': False,
        'release_blockers': BLOCKERS,
        'checks': checks,
        'warning': 'Este informe no sustituye pruebas manuales, auditoría independiente ni pruebas en los sistemas destino.'
    }
    output = ROOT / 'RESULTADO_PRELIBERACION.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['static_and_automated_checks_pass'] else 1

if __name__ == '__main__':
    raise SystemExit(run())
