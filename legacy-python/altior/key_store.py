"""Gestión de clave documental con almacén del SO y fallback local explícito.

En macOS/Windows los lanzadores de la candidata exigen un almacén del SO. En
entornos de desarrollo se permite fallback a un archivo local con permisos 0600.
"""
from __future__ import annotations
import base64
import hashlib
import os
import secrets
from pathlib import Path

KEY_BYTES = 32
SERVICE_NAME = "ALTIOR.DocumentEncryption"


def _account(data_root: Path) -> str:
    return hashlib.sha256(str(data_root.resolve()).encode("utf-8")).hexdigest()


def _keyring_module():
    try:
        import keyring
        backend = keyring.get_keyring()
        backend_name = (backend.__class__.__module__ + "." + backend.__class__.__name__).lower()
        if "fail.keyring" in backend_name or "nullkeyring" in backend_name:
            return None
        return keyring
    except Exception:
        return None


def _decode(secret: str) -> bytes:
    try:
        key = base64.urlsafe_b64decode(secret.encode("ascii"))
    except Exception as exc:
        raise RuntimeError("La clave documental del almacén seguro no se puede leer.") from exc
    if len(key) != KEY_BYTES:
        raise RuntimeError("La clave documental del almacén seguro tiene un tamaño inválido.")
    return key


def get_existing_key(data_root: Path, key_path: Path) -> tuple[bytes | None, str | None]:
    """Devuelve clave existente y backend; nunca genera una clave nueva."""
    keyring = _keyring_module()
    if keyring is not None:
        secret = keyring.get_password(SERVICE_NAME, _account(data_root))
        if secret:
            return _decode(secret), "os-keyring"
    if key_path.is_file():
        key = key_path.read_bytes()
        if len(key) != KEY_BYTES:
            raise RuntimeError("La clave local de documentos tiene un tamaño inválido.")
        return key, "local-file"
    return None, None


def load_or_create_key(data_root: Path, key_path: Path, *, encrypted_files_exist: bool) -> tuple[bytes, str]:
    """Usa almacén seguro del SO si está disponible; fallback solo cuando está permitido."""
    require_os = os.environ.get("ALTIOR_REQUIRE_OS_KEYRING", "").strip().lower() in {"1", "true", "yes", "on"}
    keyring = _keyring_module()
    account = _account(data_root)
    existing, backend = get_existing_key(data_root, key_path)

    if keyring is not None:
        if existing is not None:
            if backend == "local-file":
                keyring.set_password(SERVICE_NAME, account, base64.urlsafe_b64encode(existing).decode("ascii"))
                # Keep file fallback only when secure-store write fails; never delete the only copy.
                confirmed = keyring.get_password(SERVICE_NAME, account)
                if confirmed and _decode(confirmed) == existing:
                    try: key_path.unlink()
                    except OSError: pass
                    return existing, "os-keyring"
                if require_os:
                    raise RuntimeError("No se pudo confirmar la migración de la clave al almacén seguro del sistema operativo.")
            elif backend == "os-keyring":
                return existing, backend
        else:
            if encrypted_files_exist:
                raise RuntimeError("Falta la clave de documentos cifrados; no se generará una clave sustituta.")
            key = secrets.token_bytes(KEY_BYTES)
            keyring.set_password(SERVICE_NAME, account, base64.urlsafe_b64encode(key).decode("ascii"))
            confirmed = keyring.get_password(SERVICE_NAME, account)
            if not confirmed or _decode(confirmed) != key:
                raise RuntimeError("No se pudo verificar la clave en el almacén seguro del sistema operativo.")
            return key, "os-keyring"

    if require_os:
        raise RuntimeError("Se exige el almacén seguro del sistema operativo, pero no hay un backend disponible. Instala/configura keyring y el almacén del sistema; no se usará una clave en archivo local.")

    if existing is not None:
        return existing, backend or "local-file"
    if encrypted_files_exist:
        raise RuntimeError("Falta la clave local de documentos y existen archivos cifrados. No se generó otra clave para evitar pérdida de datos; restaura la clave desde un respaldo integral válido.")
    key = secrets.token_bytes(KEY_BYTES)
    try:
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(key); stream.flush(); os.fsync(stream.fileno())
    except FileExistsError:
        key = key_path.read_bytes()
        if len(key) != KEY_BYTES:
            raise RuntimeError("La clave local de documentos tiene un tamaño inválido.")
    try: key_path.chmod(0o600)
    except OSError: pass
    return key, "local-file"
