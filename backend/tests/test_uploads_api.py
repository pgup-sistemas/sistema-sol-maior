"""Integration tests for uploads API endpoints."""

from __future__ import annotations

from io import BytesIO
from uuid import uuid4

import pytest
from werkzeug.datastructures import FileStorage

from solmaior_backend.db.models.core import FileUpload, User
from solmaior_backend.extensions import db


@pytest.fixture
def uploader_user(school) -> User:
    user = User(
        school_id=school.id,
        name="Uploader",
        email="uploader-api@example.com",
        password_hash="hashed",
        role="admin",
    )
    db.session.add(user)
    db.session.commit()
    return user


def _make_file() -> FileStorage:
    return FileStorage(stream=BytesIO(b"content"), filename="doc.txt", content_type="text/plain")


def test_upload_file_success(client, tenant_headers, uploader_user):
    data = {
        "file": _make_file(),
        "uploaded_by": str(uploader_user.id),
        "entity_type": "lesson",
    }

    response = client.post("/api/uploads/", data=data, headers=tenant_headers(), content_type="multipart/form-data")

    assert response.status_code == 201
    body = response.get_json()
    print(f"Upload response body: {body}")
    print(f"Upload ID type: {type(body['id'])}")
    assert body["virus_scan_status"] == "clean"
    assert body["entity_type"] == "lesson"
    
    # Convert string ID to UUID for database lookup
    from uuid import UUID
    upload_id = UUID(body["id"])
    assert db.session.get(FileUpload, upload_id) is not None


def test_upload_file_requires_file(client, tenant_headers):
    response = client.post("/api/uploads/", data={}, headers=tenant_headers())

    assert response.status_code == 400
    assert "Arquivo" in response.get_json()["detail"]


def test_get_upload_not_found(client, tenant_headers):
    response = client.get(f"/api/uploads/{uuid4()}", headers=tenant_headers())

    assert response.status_code == 404


def test_delete_upload(client, tenant_headers, uploader_user):
    upload_response = client.post(
        "/api/uploads/",
        data={"file": _make_file(), "uploaded_by": str(uploader_user.id)},
        headers=tenant_headers(),
        content_type="multipart/form-data",
    )
    upload_id = upload_response.get_json()["id"]

    delete_response = client.delete(f"/api/uploads/{upload_id}", headers=tenant_headers())
    assert delete_response.status_code == 204
    
    # Convert string ID to UUID for database lookup
    from uuid import UUID
    upload_uuid = UUID(upload_id)
    assert db.session.get(FileUpload, upload_uuid) is None


def test_upload_file_rejects_infected(monkeypatch, client, tenant_headers, uploader_user):
    from solmaior_backend.services import uploads as uploads_module

    class AlwaysInfected(uploads_module.NoopVirusScanner):
        def scan(self, file_path: str) -> str:
            return "infected"

    monkeypatch.setattr(uploads_module, "NoopVirusScanner", AlwaysInfected)

    response = client.post(
        "/api/uploads/",
        data={"file": _make_file(), "uploaded_by": str(uploader_user.id)},
        headers=tenant_headers(),
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "infectado" in response.get_json()["detail"]
    assert db.session.query(FileUpload).count() == 0
