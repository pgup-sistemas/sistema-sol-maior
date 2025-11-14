"""Service layer for lesson media management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import and_, select
from sqlalchemy.orm import joinedload

from solmaior_backend.db.models.core import Lesson, LessonMedia
from solmaior_backend.db.models.extended import FileUpload

from .base import TenantService
from .exceptions import NotFoundError, ValidationError
from .uploads import FileUploadService

MEDIA_TYPES = {"video", "audio", "document", "image"}


class LessonMediaService(TenantService):
    """Handle creation, listing and updates for lesson media assets."""

    def list_media(
        self,
        *,
        lesson_id: uuid.UUID | str | None = None,
        media_type: Iterable[str] | None = None,
        visible_only: bool | None = None,
    ) -> list[LessonMedia]:
        filters: list = []
        if lesson_id is not None:
            filters.append(LessonMedia.lesson_id == self._normalize_uuid(lesson_id, "lesson_id"))
        if media_type is not None:
            filters.append(LessonMedia.media_type.in_(tuple(media_type)))
        if visible_only:
            filters.append(LessonMedia.visible_to_students.is_(True))

        stmt = (
            select(LessonMedia)
            .join(Lesson)
            .where(Lesson.school_id == self._current_school_id())
            .options(joinedload(LessonMedia.lesson))
            .order_by(LessonMedia.created_at.desc())
        )
        if filters:
            stmt = stmt.where(and_(*filters))
        return list(self.session.scalars(stmt))

    def add_media(self, lesson_id: uuid.UUID | str, payload: dict) -> LessonMedia:
        lesson = self._load_lesson(lesson_id)
        if lesson is None:
            raise NotFoundError("Aula não encontrada")

        title = payload.get("title")
        if not title:
            raise ValidationError("Título é obrigatório")

        media_type = payload.get("media_type")
        if media_type not in MEDIA_TYPES:
            raise ValidationError("Tipo de mídia inválido")

        file_upload_id = payload.get("file_upload_id")
        file_url = payload.get("file_url")
        external_url = payload.get("external_url")
        if not any([file_upload_id, file_url, external_url]):
            raise ValidationError("Informe file_upload_id, file_url ou external_url")

        uploaded_by = payload.get("uploaded_by")
        if uploaded_by is None:
            raise ValidationError("uploaded_by é obrigatório")
        uploaded_by_uuid = self._normalize_uuid(uploaded_by, "uploaded_by")

        stored_upload: FileUpload | None = None
        if file_upload_id:
            stored_upload = FileUploadService(self.session).get_upload(file_upload_id)
            if stored_upload.virus_scan_status != "clean":
                raise ValidationError("Upload ainda não liberado após verificação de vírus")
            file_url = stored_upload.file_url

        record = LessonMedia(
            lesson_id=lesson.id,
            title=title,
            description=payload.get("description"),
            media_type=media_type,
            file_url=file_url,
            external_url=external_url,
            duration_seconds=payload.get("duration_seconds"),
            thumbnail_url=payload.get("thumbnail_url"),
            uploaded_by_id=uploaded_by_uuid,
            visible_to_students=bool(payload.get("visible_to_students", True)),
            download_allowed=bool(payload.get("download_allowed", False)),
        )
        self.session.add(record)
        self.session.flush()

        if stored_upload is not None:
            stored_upload.entity_type = "lesson_media"
            stored_upload.entity_id = record.id
            self.session.flush()
        return record

    def update_media(self, media_id: uuid.UUID | str, payload: dict) -> LessonMedia:
        record = self._load_media(media_id)
        if record is None:
            raise NotFoundError("Mídia não encontrada")

        if "title" in payload:
            if not payload["title"]:
                raise ValidationError("Título não pode ser vazio")
            record.title = payload["title"]
        if "description" in payload:
            record.description = payload["description"]
        if "media_type" in payload:
            new_type = payload["media_type"]
            if new_type not in MEDIA_TYPES:
                raise ValidationError("Tipo de mídia inválido")
            record.media_type = new_type
        if "file_url" in payload:
            record.file_url = payload["file_url"]
        if "external_url" in payload:
            record.external_url = payload["external_url"]
        if "duration_seconds" in payload:
            record.duration_seconds = payload["duration_seconds"]
        if "thumbnail_url" in payload:
            record.thumbnail_url = payload["thumbnail_url"]
        if "visible_to_students" in payload:
            record.visible_to_students = bool(payload["visible_to_students"])
        if "download_allowed" in payload:
            record.download_allowed = bool(payload["download_allowed"])

        record.updated_at = datetime.now(timezone.utc)
        self.session.flush()
        return record

    def delete_media(self, media_id: uuid.UUID | str) -> None:
        record = self._load_media(media_id)
        if record is None:
            raise NotFoundError("Mídia não encontrada")
        self.session.delete(record)
        self.session.flush()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _load_lesson(self, lesson_id: uuid.UUID | str) -> Lesson | None:
        stmt = select(Lesson).where(
            Lesson.id == self._normalize_uuid(lesson_id, "lesson_id"),
            Lesson.school_id == self._current_school_id(),
        )
        return self.session.scalar(stmt)

    def _load_media(self, media_id: uuid.UUID | str) -> LessonMedia | None:
        stmt = (
            select(LessonMedia)
            .join(Lesson)
            .where(
                LessonMedia.id == self._normalize_uuid(media_id, "media_id"),
                Lesson.school_id == self._current_school_id(),
            )
        )
        return self.session.scalar(stmt)
