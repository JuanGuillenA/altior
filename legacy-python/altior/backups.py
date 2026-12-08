"""Respaldos locales cifrados y restauración validada para ALTIOR.

La contraseña del respaldo no se almacena. La copia contiene la base SQLite completa;
por eso debe protegerse como información sensible de toda la instalación.
"""
from __future__ import annotations
from .service import _requires
import hashlib, os, secrets, sqlite3, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

MAGIC = b"ALTIORBK1"
SALT_LEN = 16
NONCE_LEN = 12
KEY_LEN = 32
PBKDF2_ITERATIONS = 600_000


def _derive_key(password: str, salt: bytes) -> bytes:
    if not password or len(password) < 12:
        raise ValueError("La contraseña del respaldo debe tener al menos 12 caracteres.")
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=KEY_LEN, salt=salt, iterations=PBKDF2_ITERATIONS)
    return kdf.derive(password.encode("utf-8"))


def _integrity_check(db_path: Path) -> None:
    try:
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            result = conn.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise ValueError("La copia de base de datos no supera PRAGMA integrity_check.")
            # Comprueba que el archivo realmente sea una base ALTIOR y tenga su versión.
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone():
                raise ValueError("El archivo no parece una base de datos de ALTIOR.")
        finally:
            conn.close()
    except sqlite3.DatabaseError as exc:
        raise ValueError("La base de datos está dañada o no es válida.") from exc


class BackupService:
    def __init__(self, database):
        self.database = database

    @_requires("backups.manage")
    def create_encrypted_backup(self, destination: str | Path, password: str) -> dict:
        """Crea una instantánea SQLite coherente y la cifra con AES-256-GCM."""
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.resolve() == self.database.path.resolve():
            raise ValueError("El respaldo no puede sobrescribir la base activa.")
        salt, nonce = secrets.token_bytes(SALT_LEN), secrets.token_bytes(NONCE_LEN)
        key = _derive_key(password, salt)
        with tempfile.TemporaryDirectory(prefix="altior-backup-") as td:
            snapshot = Path(td) / "snapshot.sqlite3"
            src = sqlite3.connect(self.database.path)
            dst = sqlite3.connect(snapshot)
            try:
                src.backup(dst)
            finally:
                dst.close(); src.close()
            _integrity_check(snapshot)
            raw = snapshot.read_bytes()
        aad = MAGIC + salt + nonce
        encrypted = AESGCM(key).encrypt(nonce, raw, aad)
        blob = aad + encrypted
        temp_dest = destination.with_name(destination.name + ".tmp")
        try:
            with open(temp_dest, "wb") as f:
                f.write(blob); f.flush(); os.fsync(f.fileno())
            os.replace(temp_dest, destination)
        finally:
            if temp_dest.exists(): temp_dest.unlink()
        return {"path": str(destination), "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(), "encrypted": True}

    @_requires("backups.manage")
    def restore_to_new_database(self, backup_path: str | Path, password: str, destination: str | Path) -> dict:
        """Descifra, valida y restaura a una ruta nueva; nunca cambia la base activa."""
        backup_path, destination = Path(backup_path), Path(destination)
        if destination.resolve() == self.database.path.resolve():
            raise ValueError("Por seguridad, no se permite restaurar directamente sobre la base activa.")
        if destination.exists():
            raise FileExistsError("La ruta de destino ya existe. Elige una ruta nueva; no se sobrescribirá.")
        blob = backup_path.read_bytes()
        header_len = len(MAGIC) + SALT_LEN + NONCE_LEN
        if len(blob) <= header_len or not blob.startswith(MAGIC):
            raise ValueError("El archivo no tiene un formato de respaldo ALTIOR reconocido.")
        salt_start = len(MAGIC); nonce_start = salt_start + SALT_LEN
        salt, nonce = blob[salt_start:nonce_start], blob[nonce_start:header_len]
        aad = blob[:header_len]
        key = _derive_key(password, salt)
        try:
            raw = AESGCM(key).decrypt(nonce, blob[header_len:], aad)
        except Exception as exc:
            raise ValueError("No se pudo descifrar el respaldo: contraseña incorrecta o archivo alterado.") from exc
        destination.parent.mkdir(parents=True, exist_ok=True)
        temp_dest = destination.with_name(destination.name + ".restore-tmp")
        try:
            with open(temp_dest, "wb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
            _integrity_check(temp_dest)
            os.replace(temp_dest, destination)
        finally:
            if temp_dest.exists(): temp_dest.unlink()
        return {"path": str(destination), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "integrity": "ok"}
