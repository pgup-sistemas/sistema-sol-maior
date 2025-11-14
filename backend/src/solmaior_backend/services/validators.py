"""Utility validators for service-layer business rules."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .exceptions import ValidationError

CPF_DIGITS = re.compile(r"\d+")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_digits(value: str | None) -> str | None:
    if value is None:
        return None
    digits = "".join(CPF_DIGITS.findall(value))
    return digits or None


def validate_cpf(value: str | None) -> str | None:
    digits = normalize_digits(value)
    if digits is None:
        return None
    if len(digits) != 11:
        raise ValidationError("CPF deve conter 11 dígitos")
    if digits == digits[0] * 11:
        raise ValidationError("CPF inválido")
    return digits


def validate_phone(value: str | None, field_name: str = "phone") -> str | None:
    digits = normalize_digits(value)
    if digits is None:
        return None
    if len(digits) < 10 or len(digits) > 11:
        raise ValidationError(f"{field_name} deve conter 10 ou 11 dígitos")
    return digits


def validate_zip_code(value: str | None) -> str | None:
    digits = normalize_digits(value)
    if digits is None:
        return None
    if len(digits) != 8:
        raise ValidationError("CEP deve conter 8 dígitos")
    return digits


def validate_email(value: str | None) -> str | None:
    if value is None:
        return None
    email = value.strip()
    if not EMAIL_REGEX.match(email):
        raise ValidationError("Email inválido")
    return email


def validate_required(value: Any, field_name: str) -> Any:
    if value is None:
        raise ValidationError(f"{field_name} é obrigatório")
    return value


def validate_birth_date(birth_date: date) -> None:
    if birth_date > date.today():
        raise ValidationError("Data de nascimento não pode ser futura")


def validate_graduation_date(enrollment_date: date | None, graduation_date: date | None) -> None:
    if enrollment_date and graduation_date and graduation_date < enrollment_date:
        raise ValidationError("Data de conclusão não pode ser anterior à matrícula")
