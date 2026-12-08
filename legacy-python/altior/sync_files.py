"""Transporte experimental de archivos de ALTIOR con validación SHA-256.

No sustituye un proveedor de almacenamiento cifrado ni una API de producción.
El identificador remoto es opaco; los nombres locales nunca se usan como rutas remotas.
"""
from __future__ import annotations
import hashlib
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse
import httpx

MAX_SYNC_FILE_BYTES = 10_000_000
_FILE_ID = re.compile(r"^[A-Za-z0-9_-]{8,100}$")

class SyncFileError(RuntimeError):
    """Error verificable al transferir un archivo sincronizado."""

class SyncFileTransport:
    def __init__(self, base_url: str, token: str, *, timeout: float = 30.0,
                 client: httpx.Client | None = None):
        parsed = urlparse(base_url)
        local_hosts = {"localhost", "127.0.0.1", "::1", "testserver"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in local_hosts):
            raise ValueError("La transferencia requiere HTTPS; HTTP solo se permite en pruebas locales.")
        if not parsed.netloc or not isinstance(token, str) or len(token.strip()) < 32:
            raise ValueError("URL y token de sincronización válidos son obligatorios.")
        self.base_url, self.token = base_url.rstrip("/"), token.strip()
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout)
        self._owns_client = client is None

    def close(self):
        if self._owns_client:
            self._client.close()

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}", "Accept": "application/octet-stream"}

    @staticmethod
    def _validate_id(file_id: str):
        if not isinstance(file_id, str) or not _FILE_ID.fullmatch(file_id):
            raise ValueError("Identificador de archivo no válido.")

    def upload(self, source_path: str | Path, file_id: str, *, content_type: str = "application/octet-stream") -> dict:
        self._validate_id(file_id)
        source = Path(source_path).expanduser().resolve()
        if not source.is_file():
            raise ValueError("Selecciona un archivo existente.")
        size = source.stat().st_size
        if not 0 < size <= MAX_SYNC_FILE_BYTES:
            raise ValueError("El archivo debe tener entre 1 byte y 10 MB para la sincronización experimental.")
        digest = hashlib.sha256()
        with source.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        headers = {**self._headers(), "Content-Type": "application/octet-stream",
                   "X-Content-Type": content_type, "X-Content-SHA256": digest.hexdigest()}
        try:
            with source.open("rb") as stream:
                response = self._client.put(self.base_url + f"/v1/sync/files/{file_id}", headers=headers, content=stream.read(MAX_SYNC_FILE_BYTES + 1))
            response.raise_for_status()
            result = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SyncFileError(f"No se pudo cargar el archivo; el original local se conserva: {exc}") from exc
        if result.get("file_id") != file_id or result.get("sha256") != digest.hexdigest() or result.get("size_bytes") != size:
            raise SyncFileError("La confirmación del servidor no coincide con el archivo enviado.")
        return result

    def upload_document(self, document_service, document_id: str) -> dict:
        """Carga el binario de un documento administrado tras verificar su hash local.

        Conserva el ID documental como clave remota para facilitar su asociación,
        pero no sincroniza metadatos ni crea automáticamente el registro remoto.
        """
        try:
            path = document_service.file_path(document_id)
            integrity = document_service.verify_file(document_id)
        except Exception as exc:
            raise SyncFileError("El documento local no se pudo descifrar o verificar; no se envió.") from exc
        if integrity.get("integrity") != "ok":
            raise SyncFileError("El documento local no supera la verificación de integridad; no se envió.")
        with document_service.db.connect() as connection:
            row = connection.execute(
                "SELECT id, original_name, mime_type, sha256 FROM case_documents WHERE firm_id=? AND id=? AND archived_at IS NULL",
                (document_service.firm_id, document_id),
            ).fetchone()
        if not row:
            raise ValueError("Documento no encontrado, archivado o ajeno a la firma.")
        result = self.upload(path, document_id, content_type=row["mime_type"] or "application/octet-stream")
        with document_service.db.connect() as connection:
            metadata_row = connection.execute(
                "SELECT id,firm_id,case_id,client_id,title,category,original_name,description,mime_type,sha256 FROM case_documents WHERE firm_id=? AND id=? AND archived_at IS NULL",
                (document_service.firm_id, document_id),
            ).fetchone()
        if not metadata_row:
            raise SyncFileError("El documento dejó de estar disponible antes de publicar su metadata.")
        metadata = {
            "file_id": document_id, "title": metadata_row["title"], "category": metadata_row["category"],
            "original_name": metadata_row["original_name"], "description": metadata_row["description"],
            "case_id": metadata_row["case_id"], "client_id": metadata_row["client_id"],
            "mime_type": metadata_row["mime_type"] or "application/octet-stream", "sha256": metadata_row["sha256"],
            "size_bytes": path.stat().st_size,
        }
        try:
            response = self._client.put(self.base_url + f"/v1/sync/files/{document_id}/metadata",
                                        headers={**self._headers(), "Content-Type": "application/json"}, json=metadata)
            response.raise_for_status()
            metadata_result = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SyncFileError(f"El binario se cargó, pero no se pudo registrar su metadata; puedes reintentar: {exc}") from exc
        result.update({"document_id": document_id, "original_name": row["original_name"], "local_sha256": row["sha256"],
                       "metadata_registered": metadata_result.get("status") == "metadata_registered"})
        return result

    def list_document_metadata(self, *, after: str = "", limit: int = 100) -> list[dict]:
        """Obtiene la lista incremental de metadata documental para la firma autenticada."""
        if not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit debe estar entre 1 y 200")
        try:
            response = self._client.get(self.base_url + "/v1/sync/files/metadata", headers=self._headers(), params={"after": after, "limit": limit})
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SyncFileError(f"No se pudo consultar el catálogo documental: {exc}") from exc
        if not isinstance(data.get("documents"), list):
            raise SyncFileError("La respuesta del catálogo documental no es válida.")
        return data["documents"]

    def download_document(self, document_service, document_id: str, *, title: str, category: str,
                          case_id: str | None = None, client_id: str | None = None,
                          description: str = "") -> dict:
        """Descarga y registra un documento cuando la metadata se proporciona explícitamente."""
        self._validate_id(document_id)
        with tempfile.NamedTemporaryFile(dir=document_service.storage, prefix="sync_", suffix=".part", delete=False) as temp:
            temporary_path = Path(temp.name)
        try:
            downloaded = self.download(document_id, temporary_path, overwrite=True)
            imported_id = document_service.import_synced_file(
                str(temporary_path), document_id, title, category,
                case_id=case_id, client_id=client_id, description=description)
            return {**downloaded, "document_id": imported_id, "registered_locally": True}
        finally:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass

    def download_document_from_metadata(self, document_service, document_id: str, *,
                                        case_id: str | None = None, client_id: str | None = None) -> dict:
        """Descarga metadata y binario, verifica ambos y registra una copia local.

        Los vínculos de expediente/cliente se conservan solo si el receptor los valida
        localmente; por defecto no se asocian a registros que quizá aún no existan.
        """
        self._validate_id(document_id)
        try:
            response = self._client.get(self.base_url + f"/v1/sync/files/{document_id}/metadata", headers=self._headers())
            response.raise_for_status()
            metadata = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SyncFileError(f"No se pudo obtener la metadata documental: {exc}") from exc
        if metadata.get("file_id") != document_id:
            raise SyncFileError("El identificador de metadata no coincide con el solicitado.")
        with tempfile.NamedTemporaryFile(dir=document_service.storage, prefix="sync_", suffix=".part", delete=False) as temp:
            temporary_path = Path(temp.name)
        try:
            downloaded = self.download(document_id, temporary_path, overwrite=True)
            if downloaded["sha256"] != str(metadata.get("sha256", "")).lower():
                raise SyncFileError("El hash del binario no coincide con la metadata publicada.")
            if downloaded["size_bytes"] != metadata.get("size_bytes"):
                raise SyncFileError("El tamaño del binario no coincide con la metadata publicada.")
            imported_id = document_service.import_synced_file(
                str(temporary_path), document_id, metadata["title"], metadata["category"],
                case_id=case_id, client_id=client_id, description=metadata.get("description", ""),
                original_name=metadata.get("original_name"), mime_type=metadata.get("mime_type", "application/octet-stream"))
            return {**downloaded, "document_id": imported_id, "metadata": metadata,
                    "metadata_verified": True, "registered_locally": True}
        finally:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass

    def download(self, file_id: str, destination: str | Path, *, overwrite: bool = False) -> dict:
        self._validate_id(file_id)
        target = Path(destination).expanduser().resolve()
        if target.exists() and not overwrite:
            raise FileExistsError("El destino ya existe; usa overwrite=True solo si deseas reemplazarlo.")
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            response = self._client.get(self.base_url + f"/v1/sync/files/{file_id}", headers=self._headers())
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SyncFileError(f"No se pudo descargar el archivo: {exc}") from exc
        content = response.content
        if not content or len(content) > MAX_SYNC_FILE_BYTES:
            raise SyncFileError("El tamaño del archivo descargado no es válido.")
        actual = hashlib.sha256(content).hexdigest()
        expected = response.headers.get("x-content-sha256", "").lower()
        declared_size = response.headers.get("x-content-length", "")
        if not expected or not re.fullmatch(r"[0-9a-f]{64}", expected) or actual != expected:
            raise SyncFileError("La integridad SHA-256 del archivo descargado no coincide.")
        if declared_size != str(len(content)):
            raise SyncFileError("El tamaño declarado por el servidor no coincide con el contenido.")
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent, prefix=f".{target.name}.", suffix=".part", delete=False) as temp:
                temp_name = temp.name
                temp.write(content)
                temp.flush()
                os.fsync(temp.fileno())
            if target.exists() and not overwrite:
                raise FileExistsError("El destino apareció durante la descarga; no se reemplazó.")
            os.replace(temp_name, target)
            temp_name = None
        finally:
            if temp_name:
                try: os.unlink(temp_name)
                except FileNotFoundError: pass
        return {"file_id": file_id, "path": str(target), "sha256": actual, "size_bytes": len(content),
                "content_type": response.headers.get("content-type", "application/octet-stream"), "integrity": "ok"}
