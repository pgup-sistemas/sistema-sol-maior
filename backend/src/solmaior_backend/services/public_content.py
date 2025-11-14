"""Service layer for managing public-facing CMS content."""

from __future__ import annotations

from contextlib import suppress
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterable, Type
from uuid import UUID

from sqlalchemy import select

from solmaior_backend.db.models.extended import (
    PublicBanner,
    PublicContentChangeType,
    PublicContentStatus,
    PublicContentType,
    PublicContentVersion,
    PublicCourseHighlight,
    PublicEventContent,
    PublicLibraryItem,
    PublicNews,
    PublicTestimonial,
)
from solmaior_backend.extensions import cache
from solmaior_backend.services.base import TenantService
from solmaior_backend.services.exceptions import NotFoundError


class PublicContentService(TenantService):
    """CRUD operations for public content entities with version tracking."""

    _MODEL_MAP: dict[PublicContentType, Type[Any]] = {
        PublicContentType.BANNER: PublicBanner,
        PublicContentType.COURSE_HIGHLIGHT: PublicCourseHighlight,
        PublicContentType.EVENT: PublicEventContent,
        PublicContentType.LIBRARY_ITEM: PublicLibraryItem,
        PublicContentType.NEWS: PublicNews,
        PublicContentType.TESTIMONIAL: PublicTestimonial,
    }

    # ------------------------------------------------------------------
    # Helpers
    def _get_model(self, content_type: PublicContentType) -> Type[Any]:
        model = self._MODEL_MAP.get(content_type)
        if not model:
            raise ValueError(f"Unsupported content type: {content_type}")
        return model

    @staticmethod
    def _serialize_value(value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, UUID):
            return str(value)
        return value

    @staticmethod
    def _deserialize_value(column, value: Any) -> Any:
        if value is None:
            return None

        column_type = getattr(column, "type", None)
        if column_type is None:
            return value

        if column_type.python_type is datetime and isinstance(value, str):  # type: ignore[attr-defined]
            return datetime.fromisoformat(value)
        if column_type.python_type is date and isinstance(value, str):  # type: ignore[attr-defined]
            return date.fromisoformat(value)
        if column_type.python_type is Decimal and not isinstance(value, Decimal):  # type: ignore[attr-defined]
            return Decimal(value)
        if column_type.python_type is UUID and not isinstance(value, UUID):  # type: ignore[attr-defined]
            return UUID(str(value))
        return value

    def _serialize(self, instance: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        for column in instance.__table__.columns:  # type: ignore[attr-defined]
            payload[column.name] = self._serialize_value(getattr(instance, column.name))
        return payload

    def _record_version(
        self,
        *,
        content_type: PublicContentType,
        content_id: UUID,
        payload: dict[str, Any],
        change_type: PublicContentChangeType,
        status: PublicContentStatus,
        school_id: UUID | None,
        user_id: UUID,
    ) -> None:
        version = PublicContentVersion(
            content_type=content_type,
            content_id=content_id,
            payload=payload,
            change_type=change_type,
            status=status,
            school_id=school_id,
            changed_by_id=user_id,
        )
        self.session.add(version)

    @staticmethod
    def _invalidate_cache(school_id: UUID | None, content_type: PublicContentType) -> None:
        keys: Iterable[str] = {
            "public_landing_page",
            f"public_content::{content_type.value}::{school_id}",
            f"public_content::all::{school_id}",
        }
        for key in keys:
            with suppress(Exception):
                cache.delete(key)

    @staticmethod
    def _apply_status(instance: Any) -> None:
        if instance.status == PublicContentStatus.PUBLISHED and not instance.published_at:
            instance.published_at = datetime.utcnow()
        if instance.status in {PublicContentStatus.DRAFT, PublicContentStatus.PENDING_REVIEW}:
            instance.published_at = None

    # ------------------------------------------------------------------
    # CRUD operations
    def list(
        self,
        content_type: PublicContentType,
        *,
        status: PublicContentStatus | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[Any]:
        school_id = self._current_school_id()
        model = self._get_model(content_type)

        stmt = select(model).where(model.school_id == school_id)
        if status:
            stmt = stmt.where(model.status == status)
        stmt = stmt.order_by(model.created_at.desc())
        if offset:
            stmt = stmt.offset(offset)
        if limit:
            stmt = stmt.limit(limit)

        return self.session.execute(stmt).scalars().all()

    def get(self, content_type: PublicContentType, content_id: UUID) -> Any:
        school_id = self._current_school_id()
        model = self._get_model(content_type)

        stmt = select(model).where(
            model.id == content_id,
            model.school_id == school_id,
        )
        instance = self.session.execute(stmt).scalar_one_or_none()
        if not instance:
            raise NotFoundError(f"{content_type.value} {content_id} not found")
        return instance

    def create(
        self,
        *,
        content_type: PublicContentType,
        data: dict[str, Any],
        user_id: UUID,
    ) -> Any:
        school_id = self._current_school_id()
        user_id = self._normalize_uuid(user_id, "user_id")
        model = self._get_model(content_type)

        payload = dict(data)
        payload.setdefault("school_id", school_id)
        payload.setdefault("created_by_id", user_id)
        payload.setdefault("updated_by_id", user_id)

        instance = model(**payload)
        self._apply_status(instance)

        self.session.add(instance)
        self.session.flush()

        self._record_version(
            content_type=content_type,
            content_id=instance.id,
            payload=self._serialize(instance),
            change_type=PublicContentChangeType.CREATE,
            status=instance.status,
            school_id=instance.school_id,
            user_id=user_id,
        )

        self._invalidate_cache(instance.school_id, content_type)
        return instance

    def update(
        self,
        *,
        content_type: PublicContentType,
        content_id: UUID,
        data: dict[str, Any],
        user_id: UUID,
    ) -> Any:
        user_id = self._normalize_uuid(user_id, "user_id")
        instance = self.get(content_type, content_id)

        for key, value in data.items():
            if key in {"id", "school_id", "created_at", "created_by_id"}:
                continue
            setattr(instance, key, value)

        instance.updated_by_id = user_id
        self._apply_status(instance)

        self._record_version(
            content_type=content_type,
            content_id=instance.id,
            payload=self._serialize(instance),
            change_type=PublicContentChangeType.UPDATE,
            status=instance.status,
            school_id=instance.school_id,
            user_id=user_id,
        )

        self._invalidate_cache(instance.school_id, content_type)
        return instance

    def delete(
        self,
        *,
        content_type: PublicContentType,
        content_id: UUID,
        user_id: UUID,
    ) -> None:
        user_id = self._normalize_uuid(user_id, "user_id")
        instance = self.get(content_type, content_id)

        self._record_version(
            content_type=content_type,
            content_id=instance.id,
            payload=self._serialize(instance),
            change_type=PublicContentChangeType.DELETE,
            status=instance.status,
            school_id=instance.school_id,
            user_id=user_id,
        )

        school_id = instance.school_id
        self.session.delete(instance)
        self._invalidate_cache(school_id, content_type)

    def change_status(
        self,
        *,
        content_type: PublicContentType,
        content_id: UUID,
        status: PublicContentStatus,
        user_id: UUID,
    ) -> Any:
        user_id = self._normalize_uuid(user_id, "user_id")
        instance = self.get(content_type, content_id)

        instance.status = status
        instance.updated_by_id = user_id
        self._apply_status(instance)

        self._record_version(
            content_type=content_type,
            content_id=instance.id,
            payload=self._serialize(instance),
            change_type=PublicContentChangeType.UPDATE,
            status=instance.status,
            school_id=instance.school_id,
            user_id=user_id,
        )

        self._invalidate_cache(instance.school_id, content_type)
        return instance

    def rollback(self, *, version_id: UUID, user_id: UUID) -> Any:
        user_id = self._normalize_uuid(user_id, "user_id")

        stmt = select(PublicContentVersion).where(PublicContentVersion.id == version_id)
        version = self.session.execute(stmt).scalar_one_or_none()
        if not version:
            raise NotFoundError("Version not found")

        instance = self.get(version.content_type, version.content_id)

        for column in instance.__table__.columns:  # type: ignore[attr-defined]
            if column.name in {"id", "created_at", "created_by_id", "school_id"}:
                continue
            if column.name not in version.payload:
                continue
            value = self._deserialize_value(column, version.payload[column.name])
            setattr(instance, column.name, value)

        instance.updated_by_id = user_id
        self._apply_status(instance)

        self._record_version(
            content_type=version.content_type,
            content_id=instance.id,
            payload=self._serialize(instance),
            change_type=PublicContentChangeType.ROLLBACK,
            status=instance.status,
            school_id=instance.school_id,
            user_id=user_id,
        )

        self._invalidate_cache(instance.school_id, version.content_type)
        return instance
