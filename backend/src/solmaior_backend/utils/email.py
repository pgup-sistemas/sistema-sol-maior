from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from flask import current_app


@dataclass
class EmailMessage:
    subject: str
    sender: str
    recipients: list[str]
    body: str | None = None
    html: str | None = None


def send_email(message: EmailMessage) -> None:
    """Send email using configured provider.

    Placeholder implementation that logs the email. Integrate with real provider
    (e.g. SES, SendGrid) when credentials are available.
    """
    logger = current_app.logger
    logger.info(
        "Sending email",
        extra={
            "subject": message.subject,
            "sender": message.sender,
            "recipients": message.recipients,
            "has_html": bool(message.html),
        },
    )


def ensure_list(value: str | Iterable[str]) -> list[str]:
    if isinstance(value, str):
        return [value]
    return list(value)
