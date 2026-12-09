"""Phase 5 — Retell service unit tests (demo mode and mocked real mode)."""
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import settings
from app.services import retell_service
from app.services.retell_service import (
    CALL_OUTCOMES,
    DEMO_CALL_OUTCOME,
    RetellService,
)


CREDS = {
    "retell_api_key": "key_test",
    "retell_agent_id": "agent_test",
    "retell_from_number": "+15550009999",
}


def _creds(**overrides):
    values = {**CREDS, **overrides}
    patcher = patch.multiple(settings, **values)
    patcher.start()
    return patcher


def _no_creds():
    patcher = patch.multiple(
        settings,
        retell_api_key=None,
        retell_agent_id=None,
        retell_from_number=None,
    )
    patcher.start()
    return patcher


def test_demo_mode_when_credentials_absent():
    patcher = _no_creds()
    try:
        result = RetellService().initiate_call("Dr. A", "+15550001111", "a@example.com")
        assert result["success"] is True
        assert result["call_id"].startswith("call-")
    finally:
        patcher.stop()


def test_real_mode_posts_to_retell_with_dynamic_variables():
    patcher = _creds()
    try:
        response = MagicMock()
        response.json.return_value = {"call_id": "retell_call_1"}
        with patch.object(retell_service.httpx, "post", return_value=response) as post:
            result = RetellService().initiate_call(
                "Dr. A",
                "+15550001111",
                "a@example.com",
                doctor_specialization="Cardiology",
                outreach_id="outreach-1",
            )
        assert result == {"success": True, "call_id": "retell_call_1"}
        call_json = post.call_args.kwargs["json"]
        assert call_json["to_number"] == "+15550001111"
        assert call_json["from_number"] == "+15550009999"
        assert call_json["override_agent_id"] == "agent_test"
        variables = call_json["retell_llm_dynamic_variables"]
        assert variables["doctor_specialization"] == "Cardiology"
        assert variables["outreach_id"] == "outreach-1"
    finally:
        patcher.stop()


def test_real_mode_without_phone_returns_failure():
    patcher = _creds()
    try:
        result = RetellService().initiate_call("Dr. A", "", "a@example.com")
        assert result["success"] is False
        assert "phone" in result["detail"].lower()
    finally:
        patcher.stop()


def test_real_mode_provider_error_is_returned_not_raised():
    patcher = _creds()
    try:
        with patch.object(
            retell_service.httpx,
            "post",
            side_effect=httpx.ConnectError("unreachable"),
        ):
            result = RetellService().initiate_call("Dr. A", "+15550001111", "a@example.com")
        assert result["success"] is False
        assert "unreachable" in result["detail"]
    finally:
        patcher.stop()


def test_process_call_result_demo_outcome():
    patcher = _no_creds()
    try:
        result = RetellService().process_call_result("call-demo")
        assert result["success"] is True
        assert result["outcome"] == DEMO_CALL_OUTCOME
        assert result["outcome"] in CALL_OUTCOMES
        assert result["transcript"]
        assert result["summary"]
    finally:
        patcher.stop()


def test_process_call_result_real_mode_normalizes_outcome():
    patcher = _creds()
    try:
        response = MagicMock()
        response.json.return_value = {
            "call_status": "ended",
            "transcript": "Hello doctor",
            "call_analysis": {
                "call_outcome": "interested",
                "call_summary": "Doctor is interested",
            },
        }
        with patch.object(retell_service.httpx, "get", return_value=response) as get:
            result = RetellService().process_call_result("retell_call_1")
        assert result == {
            "success": True,
            "outcome": "interested",
            "transcript": "Hello doctor",
            "summary": "Doctor is interested",
        }
        assert "retell_call_1" in get.call_args.args[0]
    finally:
        patcher.stop()


def test_process_call_result_unknown_outcome_falls_back_to_completed():
    patcher = _creds()
    try:
        response = MagicMock()
        response.json.return_value = {"call_analysis": {"call_outcome": "confused"}}
        with patch.object(retell_service.httpx, "get", return_value=response):
            result = RetellService().process_call_result("retell_call_2")
        assert result["outcome"] == "completed"
    finally:
        patcher.stop()
