"""Email service with provider adapter (SMTP for local, HTTPS API for deployment).

Result contract (all adapters and demo mode):
    {"status": "sent" | "failed", "reference": str | None, "detail": str | None}

`status` is "sent" on success; `reference` is the provider message ID on success;
`detail` is a human-readable error description on failure. Credentials are read
from environment variables only — never hardcoded.
"""
from __future__ import annotations

import smtplib
import uuid
from abc import ABC, abstractmethod
from email.message import EmailMessage
from typing import Any

import httpx

from app.core.config import settings

RESEND_API_URL = "https://api.resend.com/emails"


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
        """Send an email and return {"status", "reference", "detail"}."""
        ...


class SMTPEmailService(EmailService):
    """Send email via SMTP (Gmail app password)."""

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
            return {"status": "sent", "reference": msg["Message-ID"], "detail": None}
        except (smtplib.SMTPException, OSError) as e:
            return {"status": "failed", "reference": None, "detail": str(e)}


class ApiEmailService(EmailService):
    """Send email via the Resend HTTPS API (used on Render, which blocks SMTP)."""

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
        payload: dict[str, Any] = {
            "from": settings.email_from,
            "to": [to_email],
            "subject": subject,
            "text": body,
        }
        if html_body:
            payload["html"] = html_body

        try:
            response = httpx.post(
                RESEND_API_URL,
                headers={"Authorization": f"Bearer {settings.email_api_key}"},
                json=payload,
                timeout=15.0,
            )
            response.raise_for_status()
            return {
                "status": "sent",
                "reference": response.json().get("id"),
                "detail": None,
            }
        except httpx.HTTPError as e:
            return {"status": "failed", "reference": None, "detail": str(e)}


class DemoEmailService(EmailService):
    """No-op adapter used when no provider credentials are configured (spec FR-5)."""

    def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        return {"status": "sent", "reference": f"demo-{uuid.uuid4()}", "detail": None}


def _credentials_configured() -> bool:
    """True when the selected provider has the credentials it needs."""
    provider = settings.email_provider.lower()
    if provider == "smtp":
        return bool(
            settings.smtp_host
            and settings.smtp_username
            and settings.smtp_password
            and settings.email_from
        )
    if provider == "api":
        return bool(settings.email_api_key and settings.email_from)
    return False


def get_email_service() -> EmailService:
    """Return the configured adapter, falling back to demo mode when creds are absent."""
    provider = settings.email_provider.lower()
    if provider not in ("smtp", "api"):
        raise ValueError(f"Unknown EMAIL_PROVIDER '{provider}'. Use 'smtp' or 'api'.")
    if not _credentials_configured():
        return DemoEmailService()
    if provider == "smtp":
        return SMTPEmailService()
    return ApiEmailService()
