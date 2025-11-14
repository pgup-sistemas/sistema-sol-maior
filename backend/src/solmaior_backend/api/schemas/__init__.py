"""Pydantic schemas for SolMaior REST API."""

from .guardians import (
    GuardianCreate,
    GuardianListResponse,
    GuardianResponse,
    GuardianUpdate,
)
from .student_guardians import (
    StudentGuardianCreate,
    StudentGuardianResponse,
    StudentGuardianUpdate,
)
from .students import (
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
)

from .public_content import *

__all__ = [
    "GuardianCreate",
    "GuardianListResponse",
    "GuardianResponse",
    "GuardianUpdate",
    "StudentCreate",
    "StudentListResponse",
    "StudentResponse",
    "StudentUpdate",
    "StudentGuardianCreate",
    "StudentGuardianResponse",
    "StudentGuardianUpdate",
]
