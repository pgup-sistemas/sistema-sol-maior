"""Integration tests for Public Content API endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID
from unittest.mock import MagicMock, patch

import pytest

from solmaior_backend.api.schemas.auth import SessionInfo
from solmaior_backend.db.models.core import School, User
from solmaior_backend.db.models.extended import (
    PublicContentChangeType,
    PublicContentStatus,
    PublicContentType,
    PublicContentVersion,
)
from solmaior_backend.extensions import db
from solmaior_backend.services.auth import AuthService


@pytest.fixture
def auth_context(monkeypatch, school, demo_user, db_session):
    other_school = School(
        name="Other School",
        tenant_code=f"tenant-{demo_user.id.hex[:8]}",
        contact_email="other@example.com",
    )
    db_session.add(other_school)
    db_session.flush()

    auth_service = AuthService(db_session)
    other_user = User(
        school_id=other_school.id,
        email="other-admin@example.com",
        name="Other Admin",
        password_hash=auth_service._hash_password("Admin@123456"),  # pylint: disable=protected-access
        role="admin",
        is_active=True,
    )
    db_session.add(other_user)
    db_session.commit()

    sessions: dict[str, SessionInfo] = {
        "token-primary": SessionInfo(
            user_id=demo_user.id,
            school_id=school.id,
            user_role="admin",
            permissions=["cms.manage"],
            session_id="session-primary",
            created_at=datetime.utcnow(),
        ),
        "token-other": SessionInfo(
            user_id=other_user.id,
            school_id=other_school.id,
            user_role="admin",
            permissions=["cms.manage"],
            session_id="session-other",
            created_at=datetime.utcnow(),
        ),
    }

    def fake_get_current_session(self, token: str) -> SessionInfo:  # pragma: no cover - patched behaviour
        session = sessions.get(token)
        if not session:
            raise ValueError("Invalid token")
        return session

    monkeypatch.setattr(AuthService, "get_current_session", fake_get_current_session)

    def build_headers(token: str = "token-primary") -> dict[str, str]:
        session = sessions[token]
        return {
            "Authorization": f"Bearer {token}",
            "X-School-Id": str(session.school_id),
            "X-Tenant-Code": school.tenant_code
            if token == "token-primary"
            else other_school.tenant_code,
        }

    return build_headers, other_school


@pytest.fixture
def banner_payload():
    return {
        "title": "Back to School",
        "subtitle": "Discover new courses",
        "cta_text": "Explore",
        "cta_url": "https://solmaior.example/courses",
        "status": PublicContentStatus.DRAFT.value,
    }


@pytest.fixture
def create_banner(client, banner_payload, auth_context):
    build_headers, _ = auth_context

    def _create(**overrides):
        payload = {**banner_payload, **overrides}
        response = client.post(
            "/api/public-content/banner",
            headers=build_headers("token-primary"),
            json=payload,
        )
        assert response.status_code == 201, response.data
        return response.get_json()

    return _create


def _get_versions(content_id: str) -> list[PublicContentVersion]:
    return (
        db.session.query(PublicContentVersion)
        .filter(PublicContentVersion.content_id == UUID(content_id))
        .order_by(PublicContentVersion.created_at.asc())
        .all()
    )


class TestPublicContentAPI:
    """Integration tests ensuring CRUD + versioning + tenant isolation."""

    def test_crud_flow_banner(self, client, auth_context, create_banner):
        build_headers, _ = auth_context

        created = create_banner()
        banner_id = created["id"]

        list_resp = client.get(
            f"/api/public-content/{PublicContentType.BANNER.value}",
            headers=build_headers(),
        )
        assert list_resp.status_code == 200
        payload = list_resp.get_json()
        assert payload["total"] >= 1
        assert any(item["id"] == banner_id for item in payload["items"])

        detail_resp = client.get(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=build_headers(),
        )
        assert detail_resp.status_code == 200
        assert detail_resp.get_json()["title"] == created["title"]

        update_resp = client.patch(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=build_headers(),
            json={"title": "Updated Title"},
        )
        assert update_resp.status_code == 200
        assert update_resp.get_json()["title"] == "Updated Title"

        delete_resp = client.delete(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=build_headers(),
        )
        assert delete_resp.status_code == 204

        not_found = client.get(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=build_headers(),
        )
        assert not_found.status_code == 404

        versions = _get_versions(banner_id)
        assert len(versions) >= 3  # create, update, delete

    def test_status_transition_creates_version(self, client, auth_context, create_banner):
        build_headers, _ = auth_context

        created = create_banner()
        banner_id = created["id"]

        status_resp = client.put(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}/status",
            headers=build_headers(),
            json={"status": PublicContentStatus.PUBLISHED.value},
        )
        assert status_resp.status_code == 200
        body = status_resp.get_json()
        assert body["status"] == PublicContentStatus.PUBLISHED.value
        assert body["published_at"] is not None

        versions = _get_versions(banner_id)
        assert any(v.change_type == PublicContentChangeType.UPDATE for v in versions)
        assert len(versions) >= 2

    def test_rollback_restores_previous_version(self, client, auth_context, create_banner):
        build_headers, _ = auth_context

        created = create_banner(title="Original Title")
        banner_id = created["id"]

        update_resp = client.patch(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=build_headers(),
            json={"title": "Modified Title"},
        )
        assert update_resp.status_code == 200

        versions = _get_versions(banner_id)
        first_version = versions[0]

        rollback_resp = client.post(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}/rollback",
            headers=build_headers(),
            json={"version_id": str(first_version.id)},
        )
        assert rollback_resp.status_code == 200
        assert rollback_resp.get_json()["title"] == "Original Title"

        versions_after = _get_versions(banner_id)
        assert len(versions_after) >= len(versions) + 1  # rollback recorded

    def test_tenant_isolation_blocks_cross_school_access(
        self, client, auth_context, create_banner
    ):
        build_headers, other_school = auth_context

        created = create_banner()
        banner_id = created["id"]

        other_headers = {
            "Authorization": "Bearer token-other",
            "X-School-Id": str(other_school.id),
            "X-Tenant-Code": other_school.tenant_code,
        }

        cross_resp = client.get(
            f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
            headers=other_headers,
        )
        assert cross_resp.status_code == 404

        list_resp = client.get(
            f"/api/public-content/{PublicContentType.BANNER.value}",
            headers=other_headers,
        )
        assert list_resp.status_code == 200
        assert list_resp.get_json()["total"] == 0

    def test_requires_authentication(self, client, banner_payload):
        resp = client.post("/api/public-content/banner", json=banner_payload)
        assert resp.status_code == 401

    def test_validation_error(self, client, auth_context):
        build_headers, _ = auth_context
        resp = client.post(
            "/api/public-content/banner",
            headers=build_headers(),
            json={"title": ""},
        )
        assert resp.status_code == 422
        assert "errors" in resp.get_json()

    def test_cache_invalidation_on_mutations(self, client, auth_context, create_banner):
        build_headers, _ = auth_context

        with patch("solmaior_backend.services.public_content.cache") as mock_cache:
            mock_cache.delete = MagicMock()

            created = create_banner(title="Cache Test")
            banner_id = created["id"]

            update_resp = client.patch(
                f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
                headers=build_headers(),
                json={"title": "Updated cache"},
            )
            assert update_resp.status_code == 200

            delete_resp = client.delete(
                f"/api/public-content/{PublicContentType.BANNER.value}/{banner_id}",
                headers=build_headers(),
            )
            assert delete_resp.status_code == 204

            assert mock_cache.delete.call_count >= 2
