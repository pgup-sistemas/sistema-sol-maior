"""Service layer for secure file uploads with virus scanning."""

from __future__ import annotations

import io
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import IO, Iterable, Protocol

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from sqlalchemy import select

from solmaior_backend.db.models.extended import FileUpload

from .base import TenantService
from .exceptions import NotFoundError, ValidationError

MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50MB, aligned to SPEC limit


class StorageBackend(Protocol):
    """Protocol defining required storage operations."""

    def save(self, file: FileStorage, *, stored_name: str | None = None) -> tuple[str, str, str]:
        """Persist the file and return (stored_filename, absolute_path, public_url)."""

    def delete(self, stored_filename: str) -> None:
        """Remove a previously stored file."""


class VirusScanner(Protocol):
    """Protocol for virus scanning backends."""

    def scan(self, file_path: str) -> str:
        """Run scan and return one of {'clean', 'infected', 'failed'}."""


class LocalFileStorage:
    """Simple filesystem-based storage backend."""

    def __init__(self, root_dir: str | os.PathLike | None = None, base_url: str | None = None) -> None:
        default_root = Path(os.getenv("SOLMAIOR_UPLOAD_ROOT", Path(os.getcwd()) / "var" / "uploads"))
        self.root_dir = Path(root_dir) if root_dir else default_root
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.base_url = base_url.rstrip("/") if base_url else None

    def save(self, file: FileStorage, *, stored_name: str | None = None) -> tuple[str, str, str]:
        original_name = file.filename or "upload.bin"
        stored_filename = stored_name or f"{uuid.uuid4()}_{secure_filename(original_name)}"
        target_path = self.root_dir / stored_filename
        file.stream.seek(0)
        file.save(target_path)
        if self.base_url:
            file_url = f"{self.base_url}/{stored_filename}"
        else:
            file_url = str(target_path)
        return stored_filename, str(target_path), file_url

    def delete(self, stored_filename: str) -> None:
        target_path = self.root_dir / stored_filename
        if target_path.exists():
            target_path.unlink()


class NoopVirusScanner:
    """Default scanner that marks files as clean."""

    def scan(self, file_path: str) -> str:  # pragma: no cover - trivial implementation
        return "clean"


class FileUploadService(TenantService):
    """Manages file uploads with storage and antivirus integration."""

    def __init__(
        self,
        session=None,
        *,
        storage: StorageBackend | None = None,
        scanner: VirusScanner | None = None,
    ) -> None:
        super().__init__(session)
        self.storage = storage or LocalFileStorage()
        self.scanner = scanner or NoopVirusScanner()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def upload_file(
        self,
        file: FileStorage,
        *,
        uploaded_by: uuid.UUID | str,
        entity_type: str | None = None,
        entity_id: uuid.UUID | str | None = None,
        is_public: bool = False,
        expires_at: datetime | None = None,
        file_type: str | None = None,
    ) -> FileUpload:
        if file is None or not file.filename:
            raise ValidationError("Arquivo é obrigatório")

        size = _detect_size(file.stream)
        if size <= 0:
            raise ValidationError("Arquivo vazio não é permitido")
        if size > MAX_FILE_SIZE_BYTES:
            raise ValidationError("Arquivo excede o limite de 50MB")

        if uploaded_by is None:
            raise ValidationError("uploaded_by é obrigatório")

        uploaded_by_id = TenantService._normalize_uuid(uploaded_by, "uploaded_by")
        entity_uuid: uuid.UUID | None = None
        if entity_id is not None:
            entity_uuid = TenantService._normalize_uuid(entity_id, "entity_id")

        stored_filename, file_path, file_url = self.storage.save(file)

        record = FileUpload(
            school_id=self._current_school_id(),
            uploaded_by_id=uploaded_by_id,
            original_filename=file.filename or stored_filename,
            stored_filename=stored_filename,
            file_path=file_path,
            file_url=file_url,
            file_type=file_type or file.mimetype or "application/octet-stream",
            file_size_bytes=size,
            mime_type=file.mimetype,
            entity_type=entity_type,
            entity_id=entity_uuid,
            virus_scan_status="pending",
            is_public=is_public,
            expires_at=expires_at,
        )
        self.session.add(record)
        self.session.flush()

        scan_result, scan_error = self._run_scan(file_path)
        record.virus_scan_status = scan_result
        record.virus_scan_at = datetime.now(timezone.utc)
        self.session.flush()

        if scan_result != "clean":
            self.storage.delete(record.stored_filename)
            self.session.delete(record)
            self.session.flush()
            detail = scan_error or "Arquivo reprovado na verificação de vírus"
            raise ValidationError(detail)

        return record

    def get_upload(self, upload_id: uuid.UUID | str) -> FileUpload:
        record = self._load_upload(upload_id)
        if record is None:
            raise NotFoundError("Upload não encontrado")
        return record

    def delete_upload(self, upload_id: uuid.UUID | str) -> None:
        record = self._load_upload(upload_id)
        if record is None:
            raise NotFoundError("Upload não encontrado")
        self.storage.delete(record.stored_filename)
        self.session.delete(record)
        self.session.flush()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _load_upload(self, upload_id: uuid.UUID | str) -> FileUpload | None:
        stmt = select(FileUpload).where(
            FileUpload.id == TenantService._normalize_uuid(upload_id, "upload_id"),
            FileUpload.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _run_scan(self, file_path: str) -> tuple[str, str | None]:
        try:
            result = self.scanner.scan(file_path)
        except Exception as exc:  # pragma: no cover - defensive path
            return "failed", str(exc)
        normalized = result.lower()
        if normalized not in {"clean", "infected", "failed"}:
            return "failed", "Resultado de antivírus desconhecido"
        if normalized == "infected":
            return "infected", "Arquivo infectado identificado pelo antivírus"
        return normalized, None


def _detect_size(stream: IO[bytes]) -> int:
    if hasattr(stream, "seek") and hasattr(stream, "tell"):
        current = stream.tell()
        stream.seek(0, io.SEEK_END)
        size = stream.tell()
        stream.seek(current)
        return size
    # Fallback: read content into buffer
    data = stream.read()
    size = len(data)
    stream.seek(0)
    return size
