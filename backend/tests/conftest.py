"""Pytest fixtures for SolMaior backend tests."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator

import pytest
from fakeredis import FakeRedis

from solmaior_backend import create_app
from solmaior_backend.core import context
from solmaior_backend.db.models.core import School, User
from solmaior_backend.extensions import db
from solmaior_backend.services.auth import AuthService


@pytest.fixture
def app(tmp_path, monkeypatch: pytest.MonkeyPatch) -> Iterator:
    database_path = tmp_path / "test.db"

    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{database_path}")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret")
    monkeypatch.setenv("JWT_REFRESH_SECRET_KEY", "test-refresh-secret")
    monkeypatch.setenv("FLASK_SECRET_KEY", "test-flask-secret")
    monkeypatch.setenv("ENV", "testing")
    upload_root = tmp_path / "uploads"
    upload_root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("SOLMAIOR_UPLOAD_ROOT", str(upload_root))

    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    # Mock Redis for testing
    fake_redis = FakeRedis()
    app.redis = fake_redis

    # Disable rate limiting for tests
    from solmaior_backend.extensions import limiter
    limiter.enabled = False

    # Override limiter storage to use in-memory
    limiter._storage = None

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Database session fixture."""
    with app.app_context():
        yield db.session


@pytest.fixture(autouse=True)
def clean_database(app):
    yield
    db.session.remove()
    db.drop_all()
    db.create_all()


@pytest.fixture
def school(app) -> School:
    school = School(
        name="Test School",
        tenant_code=f"tenant-{uuid.uuid4().hex[:8]}",
        contact_email="admin@example.com",
    )
    db.session.add(school)
    db.session.commit()
    return school


@pytest.fixture
def tenant_headers(school: School) -> Callable[..., dict[str, str]]:
    def _build(**overrides: str) -> dict[str, str]:
        headers = {
            "X-School-Id": str(school.id),
            "X-Tenant-Code": school.tenant_code,
        }
        headers.update(overrides)
        return headers

    return _build


@pytest.fixture
def tenant_context(school: School) -> Iterator[None]:
    context.set_school_context(str(school.id), school.tenant_code)
    context.set_correlation_id("test-correlation")
    yield
    context.clear_context()


@pytest.fixture
def demo_school(school: School) -> School:
    """Alias for school fixture to match test expectations."""
    return school


@pytest.fixture
def demo_user(school: School) -> User:
    """Create a demo user for testing."""
    user = User(
        school_id=school.id,
        email="admin@demo.com",
        name="Demo Admin",
        password_hash=AuthService(db.session)._hash_password("Admin@123456"),
        role="admin",
        is_active=True,
    )
    db.session.add(user)
    db.session.commit()
    return user
