"""
Unit tests for Rogue Waves pre-flight checks.

All tests mock HTTP responses — no live FlexxCore instance required.
"""

from unittest.mock import MagicMock, patch

import pytest

from rogue_waves.preflight import (
    EXPECTED_DEVICE_NAME,
    EXPECTED_RUN_CONFIG,
    EXPECTED_WORKCELL_NAME,
    PreflightResult,
    check_preflight,
)

_BASE = "http://flexxcore.app.local:7081"


def _mock_get(workcell_name=EXPECTED_WORKCELL_NAME,
              devices=None,
              jobs=None,
              workcell_status=200,
              devices_status=200,
              jobs_status=200):
    """Return a side_effect function that dispatches GET calls by URL."""
    if devices is None:
        devices = [{"name": EXPECTED_DEVICE_NAME, "primaryDevice": True}]
    if jobs is None:
        jobs = [{"name": EXPECTED_RUN_CONFIG, "id": "abc123"}]

    def side_effect(url, timeout=10):
        resp = MagicMock()
        if "/workCell/" in url and "jobs" not in url:
            resp.status_code = workcell_status
            resp.json.return_value = {"name": workcell_name, "id": "wc1"}
        elif "/devices" in url:
            resp.status_code = devices_status
            resp.json.return_value = devices
        elif "/jobs" in url:
            resp.status_code = jobs_status
            resp.json.return_value = jobs
        else:
            resp.status_code = 404
            resp.json.return_value = {}
        return resp

    return side_effect


# ---------------------------------------------------------------------------
# Happy path — all three checks pass
# ---------------------------------------------------------------------------

def test_preflight_passes_when_all_confirmed():
    with patch("rogue_waves.preflight.requests.get", side_effect=_mock_get()):
        result = check_preflight(_BASE)
    assert result.passed is True
    assert result.workcell_confirmed is True
    assert result.device_confirmed is True
    assert result.run_config_confirmed is True
    assert result.errors == []


# ---------------------------------------------------------------------------
# WorkCell check failures
# ---------------------------------------------------------------------------

def test_preflight_fails_on_wrong_workcell_name():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(workcell_name="WRONG_WC")):
        result = check_preflight(_BASE)
    assert result.passed is False
    assert result.workcell_confirmed is False
    assert any("mismatch" in e for e in result.errors)


def test_preflight_fails_on_workcell_404():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(workcell_status=404)):
        result = check_preflight(_BASE)
    assert result.workcell_confirmed is False
    assert any("404" in e for e in result.errors)


def test_preflight_handles_workcell_connection_error():
    import requests as _requests

    def bad_get(url, timeout=10):
        if "/workCell/" in url and "jobs" not in url:
            raise _requests.exceptions.ConnectionError("refused")
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = (
            [{"name": EXPECTED_DEVICE_NAME, "primaryDevice": True}]
            if "/devices" in url
            else [{"name": EXPECTED_RUN_CONFIG}]
        )
        return resp

    with patch("rogue_waves.preflight.requests.get", side_effect=bad_get):
        result = check_preflight(_BASE)
    assert result.workcell_confirmed is False
    assert any("unreachable" in e.lower() for e in result.errors)


# ---------------------------------------------------------------------------
# Device check failures
# ---------------------------------------------------------------------------

def test_preflight_fails_when_device_missing():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(devices=[{"name": "SOME_OTHER_DEVICE", "primaryDevice": True}])):
        result = check_preflight(_BASE)
    assert result.passed is False
    assert result.device_confirmed is False
    assert any(EXPECTED_DEVICE_NAME in e for e in result.errors)


def test_preflight_warns_when_device_not_primary():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(
                   devices=[{"name": EXPECTED_DEVICE_NAME, "primaryDevice": False}]
               )):
        result = check_preflight(_BASE)
    assert result.device_confirmed is True
    assert any("primaryDevice" in w for w in result.warnings)


def test_preflight_fails_on_devices_500():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(devices_status=500)):
        result = check_preflight(_BASE)
    assert result.device_confirmed is False


# ---------------------------------------------------------------------------
# Run config check
# ---------------------------------------------------------------------------

def test_preflight_fails_when_run_config_not_in_jobs():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(jobs=[{"name": "SOME_OTHER_CONFIG"}])):
        result = check_preflight(_BASE)
    assert result.run_config_confirmed is False
    assert any(EXPECTED_RUN_CONFIG in e for e in result.errors)


def test_preflight_run_config_found_via_broad_search():
    # The run config name appears nested in the response, not at the top level.
    jobs = [{"id": "abc", "config": {"runConfigName": EXPECTED_RUN_CONFIG}}]
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(jobs=jobs)):
        result = check_preflight(_BASE)
    assert result.run_config_confirmed is True


def test_preflight_warns_on_jobs_404():
    with patch("rogue_waves.preflight.requests.get",
               side_effect=_mock_get(jobs_status=404)):
        result = check_preflight(_BASE)
    # 404 on jobs is a warning, not a hard error (endpoint may be tier-limited)
    assert any("404" in w for w in result.warnings)


# ---------------------------------------------------------------------------
# PreflightResult.to_dict()
# ---------------------------------------------------------------------------

def test_preflight_result_to_dict_structure():
    with patch("rogue_waves.preflight.requests.get", side_effect=_mock_get()):
        result = check_preflight(_BASE)
    d = result.to_dict()
    for key in ("passed", "workcell_confirmed", "device_confirmed",
                "run_config_confirmed", "errors", "warnings"):
        assert key in d, f"Missing key '{key}' in PreflightResult.to_dict()"


def test_preflight_result_passed_is_bool():
    with patch("rogue_waves.preflight.requests.get", side_effect=_mock_get()):
        result = check_preflight(_BASE)
    assert isinstance(result.to_dict()["passed"], bool)


# ---------------------------------------------------------------------------
# All-checks-fail edge case
# ---------------------------------------------------------------------------

def test_preflight_all_fail_returns_multiple_errors():
    import requests as _requests

    def all_bad(url, timeout=10):
        raise _requests.exceptions.ConnectionError("all down")

    with patch("rogue_waves.preflight.requests.get", side_effect=all_bad):
        result = check_preflight(_BASE)

    assert result.passed is False
    assert result.workcell_confirmed is False
    assert result.device_confirmed is False
    # Jobs failure goes to warnings (soft check), so errors list has workcell + device
    assert len(result.errors) >= 2
