"""
Unit tests for probe_basic_package_capabilities.py.

Covers:
  1. Response classification logic
  2. Default read probes are GET-only and contain no dangerous paths/methods
  3. Write probes require --allow-harmless-writes and only target RunRecord endpoints
  4. Report generation produces correct structure from mocked results
"""

import json

import pytest

from scripts.probe_basic_package_capabilities import (
    DANGEROUS_METHODS,
    DANGEROUS_PATH_FRAGMENTS,
    build_read_probes,
    build_write_probes,
    classify_response,
    generate_json_report,
    generate_markdown_report,
)


# ---------------------------------------------------------------------------
# 1. Classification logic
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("status_code,expected", [
    (200, "available"),
    (201, "available"),
    (204, "available"),
    (404, "unavailable"),
    (401, "gated"),
    (403, "gated"),
    (500, "error"),
    (502, "error"),
    (503, "error"),
    (None, "unknown"),
    (302, "unknown"),
    (429, "unknown"),
])
def test_classify_response(status_code, expected):
    assert classify_response(status_code, None, None) == expected


def test_classify_available_with_json_body():
    assert classify_response(200, {"id": "abc", "name": "test"}, None) == "available"


def test_classify_available_with_empty_body():
    # 200 with no JSON still counts as available
    assert classify_response(200, None, None) == "available"


def test_classify_none_status_is_unknown():
    assert classify_response(None, {"data": "present"}, None) == "unknown"


# ---------------------------------------------------------------------------
# 2. Default read probes — GET-only, no dangerous paths or methods
# ---------------------------------------------------------------------------

def test_read_probes_all_get():
    for probe in build_read_probes():
        assert probe["method"] == "GET", (
            f"Non-GET probe found in read list: {probe['method']} {probe['path']}"
        )


def test_read_probes_no_dangerous_path_fragments():
    for probe in build_read_probes():
        path = probe["path"]
        for fragment in DANGEROUS_PATH_FRAGMENTS:
            assert fragment not in path, (
                f"Dangerous fragment '{fragment}' found in read probe path: {path}"
            )


def test_read_probes_no_dangerous_methods():
    for probe in build_read_probes():
        assert probe["method"] not in DANGEROUS_METHODS, (
            f"Dangerous method '{probe['method']}' in read probe: {probe['path']}"
        )


def test_read_probes_have_required_fields():
    for probe in build_read_probes():
        assert "method" in probe
        assert "path" in probe
        assert "label" in probe
        assert probe["path"].startswith("/api/v2e/")


def test_expected_read_endpoints_present():
    paths = {p["path"] for p in build_read_probes()}
    required = {
        "/api/v2e/workCell/",
        "/api/v2e/devices",
        "/api/v2e/equipment",
        "/api/v2e/runRecords/",
        "/api/v2e/runRecords/events",
    }
    for path in required:
        assert path in paths, f"Expected read endpoint missing: {path}"


# ---------------------------------------------------------------------------
# 3. Write probes gated behind --allow-harmless-writes
# ---------------------------------------------------------------------------

def test_write_probes_empty_without_flag():
    result = build_write_probes(openapi_schema=None, allow_writes=False)
    assert result == [], "Write probes must be empty when allow_writes=False"


def test_write_probes_skipped_without_schema():
    result = build_write_probes(openapi_schema=None, allow_writes=True)
    assert len(result) > 0
    for probe in result:
        assert probe.get("skipped_reason"), (
            f"Write probe without schema must have a skipped_reason: {probe}"
        )


def test_write_probes_skipped_with_empty_schema():
    result = build_write_probes(openapi_schema={}, allow_writes=True)
    for probe in result:
        assert probe.get("skipped_reason"), (
            f"Write probe with unparseable schema must have a skipped_reason: {probe}"
        )


def test_write_probes_are_post():
    result = build_write_probes(openapi_schema=None, allow_writes=True)
    for probe in result:
        assert probe["method"] == "POST", (
            f"Write probe should use POST, got: {probe['method']} {probe['path']}"
        )


def test_write_probes_only_target_runrecords():
    result = build_write_probes(openapi_schema=None, allow_writes=True)
    for probe in result:
        assert "/runRecords" in probe["path"], (
            f"Write probe targets non-RunRecord endpoint: {probe['path']}"
        )


def test_write_probes_no_dangerous_path_fragments():
    result = build_write_probes(openapi_schema=None, allow_writes=True)
    for probe in result:
        path = probe["path"]
        for fragment in DANGEROUS_PATH_FRAGMENTS:
            assert fragment not in path, (
                f"Dangerous fragment '{fragment}' in write probe path: {path}"
            )


def test_write_probes_no_dangerous_methods():
    result = build_write_probes(openapi_schema=None, allow_writes=True)
    for probe in result:
        assert probe["method"] not in DANGEROUS_METHODS, (
            f"Dangerous method '{probe['method']}' in write probe: {probe['path']}"
        )


# ---------------------------------------------------------------------------
# 4. Report generation from mocked results
# ---------------------------------------------------------------------------

_METADATA = {
    "timestamp": "2026-05-01T12:00:00+00:00",
    "base_url": "http://flexxcore.app.local:7081",
    "harmless_writes_enabled": False,
    "openapi_available": False,
}

_RESULTS = [
    {
        "method": "GET",
        "path": "/api/v2e/workCell/",
        "label": "WorkCell root",
        "classification": "available",
        "status_code": 200,
        "response_summary": '{"_id": "abc123", "name": "01_WC_AJC"}',
        "error": None,
        "skipped_reason": None,
    },
    {
        "method": "GET",
        "path": "/api/v2e/runRecords/",
        "label": "Run records",
        "classification": "available",
        "status_code": 200,
        "response_summary": "[]",
        "error": None,
        "skipped_reason": None,
    },
    {
        "method": "GET",
        "path": "/api/v2e/scripts",
        "label": "Scripts",
        "classification": "unavailable",
        "status_code": 404,
        "response_summary": None,
        "error": None,
        "skipped_reason": None,
    },
    {
        "method": "GET",
        "path": "/api/v2e/hmiControls",
        "label": "HMI controls",
        "classification": "unknown",
        "status_code": None,
        "response_summary": None,
        "error": "ConnectionError — host unreachable or refused",
        "skipped_reason": None,
    },
    {
        "method": "POST",
        "path": "/api/v2e/runRecords/",
        "label": "Create run record",
        "classification": "skipped",
        "status_code": None,
        "response_summary": None,
        "error": None,
        "skipped_reason": "request schema not confidently identified from OpenAPI",
    },
]


def test_generate_markdown_report_has_header():
    md = generate_markdown_report(_RESULTS, _METADATA)
    assert "# Basic Package Capability Report" in md


def test_generate_markdown_report_has_timestamp():
    md = generate_markdown_report(_RESULTS, _METADATA)
    assert "2026-05-01T12:00:00+00:00" in md


def test_generate_markdown_report_has_base_url():
    md = generate_markdown_report(_RESULTS, _METADATA)
    assert "http://flexxcore.app.local:7081" in md


def test_generate_markdown_report_has_classification_values():
    md = generate_markdown_report(_RESULTS, _METADATA)
    for cls in ("available", "unavailable", "unknown", "skipped"):
        assert cls in md, f"Classification '{cls}' missing from report"


def test_generate_markdown_report_has_paths():
    md = generate_markdown_report(_RESULTS, _METADATA)
    for r in _RESULTS:
        assert r["path"] in md


def test_generate_markdown_report_no_write_warning_when_disabled():
    md = generate_markdown_report(_RESULTS, _METADATA)
    # The warning block (with "allow-harmless-writes") must not appear
    assert "allow-harmless-writes" not in md


def test_generate_markdown_report_write_warning_when_enabled():
    meta = {**_METADATA, "harmless_writes_enabled": True}
    md = generate_markdown_report(_RESULTS, meta)
    assert "Warning" in md
    assert "allow-harmless-writes" in md


def test_generate_markdown_report_no_bearer_token():
    md = generate_markdown_report(_RESULTS, _METADATA)
    assert "Bearer " not in md


def test_generate_json_report_structure():
    report = generate_json_report(_RESULTS, _METADATA)
    assert "metadata" in report
    assert "probes" in report
    assert len(report["probes"]) == len(_RESULTS)


def test_generate_json_report_metadata_fields():
    report = generate_json_report(_RESULTS, _METADATA)
    meta = report["metadata"]
    assert meta["base_url"] == "http://flexxcore.app.local:7081"
    assert meta["harmless_writes_enabled"] is False
    assert meta["openapi_available"] is False
    assert "timestamp" in meta


def test_generate_json_report_is_serializable():
    report = generate_json_report(_RESULTS, _METADATA)
    serialized = json.dumps(report)
    assert len(serialized) > 0
    # Round-trip
    parsed = json.loads(serialized)
    assert len(parsed["probes"]) == len(_RESULTS)


def test_generate_json_report_probe_fields():
    report = generate_json_report(_RESULTS, _METADATA)
    for probe in report["probes"]:
        assert "method" in probe
        assert "path" in probe
        assert "classification" in probe
