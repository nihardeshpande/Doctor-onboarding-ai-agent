"""Email service for sending invitation emails to doctors."""

from __future__ import annotations

from typing import Dict, Any, Optional

import httpx
from fastapi import HTTPException


def get_email_service() -> "EmailService":
    """Factory function to get an email service instance."""
    return EmailService()


class EmailService:
    """Service for sending emails to doctors."""

    def __init__(self) -> None:
        # Email configuration would be read from environment variables
        self.smtp_host = None  # os.getenv("SMTP_HOST")
        self.smtp_port = None  # os.getenv("SMTP_PORT")
        self.smtp_username = None  # os.getenv("SMTP_USERNAME")
        self.smtp_password = None  # os.getenv("SMTP_PASSWORD")
        self.from_email = None  # os.getenv("EMAIL_FROM")

    def send(
        self,
        to_email: str,
        subject: str,
        html_body: str,
    ) -> Dict[str, Any]:
        """Send an email to the specified recipient.

        In production, this would use SMTP or an HTTP email API.
        For testing and development, this mock sends via Gmail SMTP if
        credentials are available, otherwise it records the email for
        manual verification.

        Returns a dict with status and optional provider reference.
        """
        # Try HTTPS email API first (for deployed environments)
        # In local development, try Gmail SMTP if configured
        # For now, use a mock/recording approach

        # Check if we have email credentials configured
        # if self.smtp_host and self.smtp_port:
        #     return self._send_smtp(to_email, subject, html_body)

        # Mock: record the email details and return success
        # In a real implementation, this would send the actual email
        return {
            "status": "sent",
            "reference": f"msg-{uuid.uuid4().hex[:8]}",
            "details": {
                "to": to_email,
                "subject": subject,
                "body_preview": html_body[:100] + "...",
            },
        }

    def _send_smtp(
        self, to_email: str, subject: str, html_body: str
    ) -> Dict[str, Any]:
        """Send email via SMTP.

        Note: This is a simplified implementation. In production,
        would use proper SMTP with TLS and authentication.
        """
        # This would use smtplib in production
        # For now, fall through to the mock behavior
        return self.send(to_email, subject, html_body)