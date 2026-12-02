"""Email service with provider adapter (SMTP for local, HTTPS API for deployment)."""
from __future__ import annotations

import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage
from typing import Any

from app.core.config import settings


class EmailService(ABC):
    """Abstract base for email providers."""

    @abstractmethod
    def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        """Send an email and return a result dict with keys: status, reference, error."""
        ...


class SMTPEmailService(EmailService):
    """Send email via SMTP (Gmail)."""

    def __init__(self):
        if not settings.smtp_host:
            raise ValueError("SMTP_HOST is not configured")
        if not settings.smtp_username:
            raise ValueError("SMTP_USERNAME is not configured")
        if not settings.smtp_password:
            raise ValueError("SMTP_PASSWORD is not configured")
        if not settings.email_from:
            raise ValueError("EMAIL_FROM is not configured")

    def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        msg = EmailMessage()
        msg["From"] = settings.email_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        if html_body:
            msg.add_alternative(html_body, subtype="html")

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                server.starttls()
                server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(msg)
            return {
                "status": "sent",
                "reference": None,
                "error": None,
            }
        except smtplib.SMTPException as e:
            return {
                "status": "failed",
                "reference": None,
                "error": str(e),
            }
        except OSError as e:
            return {
                "status": "failed",
                "reference": None,
                "error": str(e),
            }


class ApiEmailService(EmailService):
    """Send email via HTTPS API (placeholder for Resend/SendGrid)."""

    def __init__(self):
        if not settings.email_api_key:
            raise ValueError("EMAIL_API_KEY is not configured")
        if not settings.email_from:
            raise ValueError("EMAIL_FROM is not configured")

    def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        # Placeholder: would use httpx to POST to an HTTPS email API
        # e.g. POST https://api.resend.com/emails with Authorization: Bearer <key>
        return {
            "status": "failed",
            "reference": None,
            "error": "HTTPS email API not implemented yet",
        }


def get_email_service() -> EmailService:
    """Return the configured email service based on EMAIL_PROVIDER env var."""
    provider = settings.email_provider.lower()
    if provider == "smtp":
        return SMTPEmailService()
    elif provider == "api":
        return ApiEmailService()
    else:
        raise ValueError(
            f"Unknown EMAIL_PROVIDER '{provider}'. Use 'smtp' or 'api'."
        )