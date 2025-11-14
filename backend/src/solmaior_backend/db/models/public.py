from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.sql import func

from solmaior_backend.db.base import Base


class PortalSettings(Base):
    """Settings for the public portal."""
    __tablename__ = "portal_settings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    school_id = Column(String(36), nullable=True, index=True)
    hero_title = Column(String(255), nullable=False, default="🎵 Aprenda Música com os Melhores Professores")
    hero_subtitle = Column(Text, nullable=False, default="Escola especializada em ensino musical para todas as idades. Transforme sua paixão em habilidade.")
    hero_cta_text = Column(String(100), nullable=False, default="Agende sua Aula Experimental")
    about_content = Column(Text, nullable=True)
    contact_email = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class TrialLessonRequest(Base):
    """Requests for trial lessons from the portal."""
    __tablename__ = "trial_lesson_requests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    school_id = Column(String(36), nullable=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False)
    age = Column(Integer, nullable=True)
    instrument = Column(String(100), nullable=True)
    preferred_day = Column(String(20), nullable=True)  # e.g., "monday", "tuesday"
    preferred_time = Column(String(20), nullable=True)  # e.g., "14:00", "15:30"
    message = Column(Text, nullable=True)
    status = Column(String(20), default="pending", nullable=False)  # pending, contacted, scheduled, completed, cancelled
    notes = Column(Text, nullable=True)
    contacted_at = Column(DateTime, nullable=True)
    contacted_by = Column(String(36), nullable=True)  # User ID who contacted
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class ContactRequest(Base):
    """Contact form submissions from the portal."""
    __tablename__ = "contact_requests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    school_id = Column(String(36), nullable=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    subject = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(20), default="pending", nullable=False)  # pending, responded, closed
    response = Column(Text, nullable=True)
    responded_at = Column(DateTime, nullable=True)
    responded_by = Column(String(36), nullable=True)  # User ID who responded
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class PortalAnalytics(Base):
    """Analytics data for portal performance."""
    __tablename__ = "portal_analytics"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    school_id = Column(String(36), nullable=True, index=True)
    date = Column(DateTime, nullable=False, index=True)
    page_views = Column(Integer, default=0, nullable=False)
    unique_visitors = Column(Integer, default=0, nullable=False)
    trial_requests = Column(Integer, default=0, nullable=False)
    contact_requests = Column(Integer, default=0, nullable=False)
    course_page_views = Column(Integer, default=0, nullable=False)
    teacher_page_views = Column(Integer, default=0, nullable=False)
    recital_page_views = Column(Integer, default=0, nullable=False)
    library_downloads = Column(Integer, default=0, nullable=False)
    bounce_rate = Column(Integer, nullable=True)  # percentage
    avg_session_duration = Column(Integer, nullable=True)  # seconds
    top_referrer = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)