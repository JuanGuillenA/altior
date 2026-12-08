"""Respaldo integral cifrado de SQLite y documentos administrados por ALTIOR.

El paquete se restaura en un directorio nuevo. No sobrescribe la instalación activa.
Formato ZIP interno + AES-256-GCM externo; manifest.json contiene hashes SHA-256.
"""
from __future__ import annotations
from .service import _requires
import hashlib, json, os, secrets, sqlite3, tempfile, zipfile, re, stat
from pathlib import Path, PurePosixPath
from .backups import MAGIC, SALT_LEN, NONCE_LEN, _derive_key, _integrity_check
from .key_store import get_existing_key
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FULL_MAGIC = b"ALTIORFULL1"
MAX_ARCHIVE_ENTRIES = 10000
MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
MAX_COMPRESSION_RATIO = 1000
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


class FullBackupService:
    def __init__(self, database):
        self.database = database
        self.data_root = database.path.parent

    @_requires("backups.manage")
    def create(self, destination: str | Path, password: str) -> dict:
        destination = Path(destination)
        if destination.resolve() == self.database.path.resolve():
            raise ValueError('El respaldo no puede sobrescribir la base activa.')
        destination.parent.mkdir(parents=True, exist_ok=True)
        salt, nonce = secrets.token_bytes(SALT_LEN), secrets.token_bytes(NONCE_LEN)
        key = _derive_key(password, salt)
        with tempfile.TemporaryDirectory(prefix='altior-full-backup-') as td:
            stage = Path(td)
            db_copy = stage / 'altior.sqlite3'
            src = sqlite3.connect(self.database.path)
            dst = sqlite3.connect(db_copy)
            try:
                src.backup(dst)
            finally:
                dst.close(); src.close()
            _integrity_check(db_copy)
            # SQLite may leave transient WAL/SHM sidecars after integrity checks; never archive them.
            for suffix in ('-wal', '-shm'):
                sidecar = Path(str(db_copy) + suffix)
                if sidecar.exists(): sidecar.unlink()
            entries = {'altior.sqlite3': _sha256(db_copy)}
            # La clave de documentos se incluye únicamente dentro del contenedor
            # AES-GCM exterior; sin ella, una restauración de los documentos sería imposible.
            document_key = self.data_root / '.altior-document.key'
            key_bytes, key_backend = get_existing_key(self.data_root, document_key)
            docs_root = self.data_root / 'documentos'
            encrypted_docs_exist = docs_root.exists() and any(docs_root.rglob('*.altiorenc'))
            if encrypted_docs_exist and key_bytes is None:
                raise ValueError('No se puede crear el respaldo integral: faltan archivos cifrados de clave de documentos.')
            if key_bytes is not None:
                target = stage / '.altior-document.key'
                target.write_bytes(key_bytes)
                entries['.altior-document.key'] = _sha256(target)
            if docs_root.exists():
                for file in sorted(docs_root.rglob('*')):
                    if file.is_symlink():
                        raise ValueError('No se incluyen enlaces simbólicos en el respaldo documental.')
                    if file.is_file():
                        rel = file.relative_to(self.data_root).as_posix()
                        target = stage / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(file.read_bytes())
                        entries[rel] = _sha256(target)
            manifest = {'format': 1, 'database': 'altior.sqlite3', 'files': entries}
            (stage / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True), encoding='utf-8')
            archive = stage / 'payload.zip'
            with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                for file in sorted(stage.rglob('*')):
                    if file.is_file() and file != archive:
                        zf.write(file, file.relative_to(stage).as_posix())
            raw = archive.read_bytes()
        aad = FULL_MAGIC + salt + nonce
        blob = aad + AESGCM(key).encrypt(nonce, raw, aad)
        tmp = destination.with_name(destination.name + '.tmp')
        try:
            # El respaldo contiene expedientes y datos de toda la firma: restringir
            # permisos POSIX antes de publicarlo atómicamente.
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'wb') as f:
                f.write(blob); f.flush(); os.fsync(f.fileno())
            if os.name == 'posix':
                os.chmod(tmp, 0o600)
            os.replace(tmp, destination)
            if os.name == 'posix':
                os.chmod(destination, 0o600)
        finally:
            if tmp.exists(): tmp.unlink()
        return {'path': str(destination), 'bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest(), 'encrypted': True, 'includes_documents': True, 'file_count': len(entries)}

    @_requires("backups.manage")
    def restore_to_new_directory(self, backup_path: str | Path, password: str, destination: str | Path) -> dict:
        backup_path, destination = Path(backup_path), Path(destination)
        if (destination.resolve() == self.data_root.resolve() or destination.resolve() in self.data_root.resolve().parents or self.data_root.resolve() in destination.resolve().parents):
            raise ValueError('El destino de restauración no puede ser la carpeta activa ni una carpeta superior de la instalación.')
        if destination.exists():
            raise FileExistsError('La carpeta de destino ya existe; no se sobrescribirá.')
        blob = backup_path.read_bytes()
        header_len = len(FULL_MAGIC) + SALT_LEN + NONCE_LEN
        if len(blob) <= header_len or not blob.startswith(FULL_MAGIC):
            raise ValueError('El archivo no tiene formato de respaldo integral ALTIOR.')
        salt_start = len(FULL_MAGIC); nonce_start = salt_start + SALT_LEN
        salt, nonce, aad = blob[salt_start:nonce_start], blob[nonce_start:header_len], blob[:header_len]
        key = _derive_key(password, salt)
        try:
            raw = AESGCM(key).decrypt(nonce, blob[header_len:], aad)
        except Exception as exc:
            raise ValueError('No se pudo descifrar el respaldo: contraseña incorrecta o archivo alterado.') from exc
        with tempfile.TemporaryDirectory(prefix='altior-restore-') as td:
            staging = Path(td)
            archive = staging / 'payload.zip'; archive.write_bytes(raw)
            try:
                with zipfile.ZipFile(archive, 'r') as zf:
                    infos = zf.infolist()
                    if not infos or len(infos) > MAX_ARCHIVE_ENTRIES:
                        raise ValueError('El respaldo contiene una cantidad de archivos no permitida.')
                    names = [info.filename for info in infos]
                    if len(names) != len(set(names)):
                        raise ValueError('El respaldo contiene nombres de archivo duplicados.')
                    total_uncompressed = 0
                    for info in infos:
                        name = info.filename
                        p = PurePosixPath(name)
                        if p.is_absolute() or '..' in p.parts or not p.parts or '\\' in name or name.startswith('/'):
                            raise ValueError('El respaldo contiene una ruta insegura.')
                        mode = (info.external_attr >> 16) & 0xFFFF
                        if stat.S_ISLNK(mode):
                            raise ValueError('El respaldo contiene enlaces simbólicos no permitidos.')
                        total_uncompressed += info.file_size
                        if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                            raise ValueError('El respaldo supera el tamaño máximo de extracción permitido.')
                        if info.file_size > 1024 * 1024 and (info.compress_size == 0 or info.file_size / info.compress_size > MAX_COMPRESSION_RATIO):
                            raise ValueError('El respaldo presenta una relación de compresión no permitida.')
                    zf.extractall(staging / 'payload')
            except zipfile.BadZipFile as exc:
                raise ValueError('El contenido del respaldo no es un paquete válido.') from exc
            extracted = staging / 'payload'
            manifest_path = extracted / 'manifest.json'
            if not manifest_path.is_file():
                raise ValueError('Falta el manifiesto de integridad del respaldo.')
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            files = manifest.get('files')
            if manifest.get('format') != 1 or not isinstance(files, dict) or not files or manifest.get('database') != 'altior.sqlite3':
                raise ValueError('El manifiesto del respaldo no es válido.')
            if len(files) > MAX_ARCHIVE_ENTRIES - 1:
                raise ValueError('El manifiesto contiene demasiados archivos.')
            normalized = set()
            for rel, expected in files.items():
                if not isinstance(rel, str) or not isinstance(expected, str) or not _SHA256_RE.fullmatch(expected):
                    raise ValueError('El manifiesto contiene una ruta o huella inválida.')
                p = PurePosixPath(rel)
                if p.is_absolute() or '..' in p.parts or not p.parts or '\\' in rel or rel in normalized or rel == 'manifest.json':
                    raise ValueError('El manifiesto contiene una ruta insegura o duplicada.')
                normalized.add(rel)
                file = extracted.joinpath(*p.parts)
                if not file.is_file() or file.is_symlink() or _sha256(file) != expected:
                    raise ValueError(f'Falló la verificación de integridad: {rel}')
            actual_files = {p.relative_to(extracted).as_posix() for p in extracted.rglob('*') if p.is_file() and p.name != 'manifest.json'}
            if actual_files != normalized:
                raise ValueError('El contenido del respaldo no coincide con el manifiesto.')
            db_path = extracted / 'altior.sqlite3'
            if not db_path.is_file():
                raise ValueError('No se encontró la base de datos en el respaldo.')
            _integrity_check(db_path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            # Copy only validated files, never merge into an existing target.
            try:
                destination.mkdir(mode=0o700)
                if os.name == 'posix':
                    os.chmod(destination, 0o700)
                for rel in files:
                    src = extracted.joinpath(*PurePosixPath(rel).parts)
                    out = destination.joinpath(*PurePosixPath(rel).parts)
                    # Crear cada carpeta privada con permisos mínimos; no confiar
                    # en el umask del usuario que ejecuta la restauración.
                    out.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    if os.name == 'posix':
                        os.chmod(out.parent, 0o700)
                    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, 'wb') as stream:
                        stream.write(src.read_bytes())
                    if os.name == 'posix':
                        os.chmod(out, 0o600)
            except Exception:
                import shutil
                shutil.rmtree(destination, ignore_errors=True)
                raise
        return {'path': str(destination), 'integrity': 'ok', 'file_count': len(files), 'includes_documents': True}
