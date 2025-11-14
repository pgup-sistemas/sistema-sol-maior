"""Unit tests for FileUploadService."""

from __future__ import annotations

from io import BytesIO
from uuid import uuid4

import pytest
from werkzeug.datastructures import FileStorage

from solmaior_backend.db.models.core import FileUpload, User
from solmaior_backend.extensions import db
from solmaior_backend.services.exceptions import ValidationError
from solmaior_backend.services.uploads import FileUploadService


class MemoryStorage:
    """In-memory storage backend for tests."""

    def __init__(self) -> None:
        self.saved: dict[str, bytes] = {}

    def save(self, file: FileStorage, *, stored_name: str | None = None) -> tuple[str, str, str]:
        stored_filename = stored_name or f"{uuid4()}_{file.filename or 'upload'}"
        file.stream.seek(0)
        data = file.stream.read()
        file.stream.seek(0)
        self.saved[stored_filename] = data
        path = f"/tmp/{stored_filename}"
        url = f"https://example.com/{stored_filename}"
        return stored_filename, path, url

    def delete(self, stored_filename: str) -> None:
        self.saved.pop(stored_filename, None)


class FixedScanner:
    def __init__(self, status: str) -> None:
        self.status = status

    def scan(self, file_path: str) -> str:
        return self.status


@pytest.fixture
def uploader(school) -> User:
    user = User(
        school_id=school.id,
        name="Uploader",
        email="uploader@example.com",
        password_hash="hashed",
        role="admin",
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def file_storage() -> FileStorage:
    return FileStorage(stream=BytesIO(b"sample content"), filename="sample.txt", content_type="text/plain")


def test_upload_file_success(tenant_context, uploader, file_storage):
    storage = MemoryStorage()
    scanner = FixedScanner("clean")
    service = FileUploadService(storage=storage, scanner=scanner)

    record = service.upload_file(file_storage, uploaded_by=uploader.id, entity_type="lesson")

    assert record.id is not None
    assert record.virus_scan_status == "clean"
    assert record.file_size_bytes == len(b"sample content")
    assert record.entity_type == "lesson"
    assert record.entity_id is None
    assert record.id == db.session.get(FileUpload, record.id).id


def test_upload_file_marks_infected_and_deletes_record(tenant_context, uploader, file_storage):
    storage = MemoryStorage()
    scanner = FixedScanner("infected")
    service = FileUploadService(storage=storage, scanner=scanner)

    with pytest.raises(ValidationError) as exc:
        service.upload_file(file_storage, uploaded_by=uploader.id)

    assert "Arquivo reprovado" in str(exc.value)
    assert storage.saved == {}
    assert db.session.query(FileUpload).count() == 0


def test_upload_file_respects_size_limit(monkeypatch, tenant_context, uploader, file_storage):
    monkeypatch.setattr("solmaior_backend.services.uploads.MAX_FILE_SIZE_BYTES", 4)
    service = FileUploadService(storage=MemoryStorage(), scanner=FixedScanner("clean"))

    with pytest.raises(ValidationError) as exc:
        service.upload_file(file_storage, uploaded_by=uploader.id)

    assert "excede" in str(exc.value)
    assert db.session.query(FileUpload).count() == 0


def test_upload_requires_uploaded_by(tenant_context, file_storage):
    service = FileUploadService(storage=MemoryStorage(), scanner=FixedScanner("clean"))

    with pytest.raises(ValidationError) as exc:
        service.upload_file(file_storage, uploaded_by=None)

    assert "uploaded_by" in str(exc.value)
