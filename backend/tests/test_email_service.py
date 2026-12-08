"""Phase 2 — email service unit tests (adapter selection, templates, failure paths)."""
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import settings
from app.services import email_service
from app.services.email_service import (
    ApiEmailService,
    DemoEmailService,
    SMTPEmailService,
    get_email_service,
)
from app.services.email_templates import render_invitation_email


CREDS = {
    "email_provider": "smtp",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "smtp_username": "sender@gmail.com",
    "smtp_password": "app-password",
    "email_api_key": None,
    "email_from": "sender@gmail.com",
}


def _settings(**overrides):
    values = {**CREDS, **overrides}
    patcher = patch.multiple(settings, **values)
    patcher.start()
    return patcher


def test_demo_mode_when_smtp_credentials_absent():
    patcher = _settings(smtp_password=None)
    try:
        service = get_email_service()
        assert isinstance(service, DemoEmailService)
        result = service.send("doctor@example.com", "Subject", "Body")
        assert result["status"] == "sent"
        assert result["reference"].startswith("demo-")
        assert result["detail"] is None
    finally:
        patcher.stop()


def test_smtp_adapter_selected_when_configured():
    patcher = _settings()
    try:
        assert isinstance(get_email_service(), SMTPEmailService)
    finally:
        patcher.stop()


def test_api_adapter_selected_when_configured():
    patcher = _settings(email_provider="api", email_api_key="re_test")
    try:
        assert isinstance(get_email_service(), ApiEmailService)
    finally:
        patcher.stop()


def test_unknown_provider_raises():
    patcher = _settings(email_provider="carrier-pigeon")
    try:
        with pytest.raises(ValueError):
            get_email_service()
    finally:
        patcher.stop()


def test_smtp_send_success():
    patcher = _settings()
    try:
        with patch.object(email_service.smtplib, "SMTP", MagicMock()) as smtp_cls:
            result = SMTPEmailService().send("doctor@example.com", "Subject", "Body")
        assert result["status"] == "sent"
        assert result["detail"] is None
        smtp_cls.assert_called_once_with("smtp.gmail.com", 587, timeout=10)
        server = smtp_cls.return_value.__enter__.return_value
        server.starttls.assert_called_once()
        server.login.assert_called_once_with("sender@gmail.com", "app-password")
        server.send_message.assert_called_once()
    finally:
        patcher.stop()


def test_smtp_send_failure_is_returned_not_raised():
    patcher = _settings()
    try:
        with patch.object(email_service.smtplib, "SMTP", MagicMock()) as smtp_cls:
            server = smtp_cls.return_value.__enter__.return_value
            server.send_message.side_effect = OSError("connection refused")
            result = SMTPEmailService().send("doctor@example.com", "Subject", "Body")
        assert result["status"] == "failed"
        assert result["reference"] is None
        assert "connection refused" in result["detail"]
    finally:
        patcher.stop()


def test_api_send_success():
    patcher = _settings(email_provider="api", email_api_key="re_test")
    try:
        response = MagicMock()
        response.json.return_value = {"id": "re_msg_1"}
        with patch.object(email_service.httpx, "post", return_value=response) as post:
            result = ApiEmailService().send(
                "doctor@example.com", "Subject", "Body", html_body="<p>Body</p>"
            )
        assert result == {"status": "sent", "reference": "re_msg_1", "detail": None}
        payload = post.call_args.kwargs["json"]
        assert payload["to"] == ["doctor@example.com"]
        assert payload["html"] == "<p>Body</p>"
    finally:
        patcher.stop()


def test_api_send_failure_is_returned_not_raised():
    patcher = _settings(email_provider="api", email_api_key="re_test")
    try:
        with patch.object(
            email_service.httpx,
            "post",
            side_effect=httpx.ConnectError("unreachable"),
        ):
            result = ApiEmailService().send("doctor@example.com", "Subject", "Body")
        assert result["status"] == "failed"
        assert "unreachable" in result["detail"]
    finally:
        patcher.stop()


def test_template_renders_name_and_registration_link():
    plain_text, html_body = render_invitation_email(
        doctor_name="Dr. Alice Smith",
        doctor_email="alice@example.com",
        registration_link="http://localhost:8000/register?doctor_id=abc",
    )
    assert "Dr. Alice Smith" in plain_text
    assert "http://localhost:8000/register?doctor_id=abc" in plain_text
    assert "Dr. Alice Smith" in html_body
    assert 'href="http://localhost:8000/register?doctor_id=abc"' in html_body
