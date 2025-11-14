"""Date/time helper utilities for the SolMaior project."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Union

ISOValue = Union[str, datetime, None]


def parse_iso_datetime(value: ISOValue) -> Optional[datetime]:
    """Parse an ISO formatted datetime string.

    Accepts strings with ``Z`` UTC suffixes or explicit offsets. If ``value``
    is already a :class:`~datetime.datetime` instance it is returned as-is.
    Naive datetimes are normalised to UTC.
    """

    if value is None:
        return None

    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    if not isinstance(value, str):
        raise TypeError(f"Unsupported value type for parse_iso_datetime: {type(value)!r}")

    parsed_value = value.strip()
    if not parsed_value:
        raise ValueError("Datetime string cannot be empty")

    normalized = parsed_value.replace("Z", "+00:00")

    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO datetime string: {value}") from exc

    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
