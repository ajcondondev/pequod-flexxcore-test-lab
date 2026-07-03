"""
Safe FlexxCore Basic Package capability probe.

Performs read-only GET requests against the local FlexxCore API and writes a
classified Markdown + JSON report to reports/.

Optional --allow-harmless-writes flag enables POST probes against RunRecord
endpoints only. All device/command/IO/license endpoints are permanently excluded.

Usage:
    python scripts/probe_basic_package_capabilities.py
    python scripts/probe_basic_package_capabilities.py --allow-harmless-writes
"""

import argparse
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
REPORTS_DIR = REPO_ROOT / "reports"

DEFAULT_BASE_URL = "http://flexxcore.app.local:7081"
OPENAPI_PATH = "/Flexx_Core_API.json"
REQUEST_TIMEOUT = 10

# Fragments that must never appear in any probe path.
DANGEROUS_PATH_FRAGMENTS: frozenset[str] = frozenset({
    "execute_command",
    "/io/do/",
    "license",
    "restart-containers",
})

DANGEROUS_METHODS: frozenset[str] = frozenset({"DELETE"})

_READ_PROBE_DEFS: list[dict] = [
    {"method": "GET", "path": "/api/v2e/workCell/",                  "label": "WorkCell root"},
    {"method": "GET", "path": "/api/v2e/workCell/status",            "label": "WorkCell status"},
    {"method": "GET", "path": "/api/v2e/workCell/parameters",        "label": "WorkCell parameters"},
    {"method": "GET", "path": "/api/v2e/workCell/jobs",              "label": "WorkCell jobs"},
    {"method": "GET", "path": "/api/v2e/workCell/workCellControls",  "label": "WorkCell controls"},
    {"method": "GET", "path": "/api/v2e/workCellLayouts",            "label": "WorkCell layouts"},
    {"method": "GET", "path": "/api/v2e/devices",                    "label": "Devices"},
    {"method": "GET", "path": "/api/v2e/equipment",                  "label": "Equipment"},
    {"method": "GET", "path": "/api/v2e/hmiControls",               "label": "HMI controls"},
    {"method": "GET", "path": "/api/v2e/variables",                  "label": "Variables"},
    {"method": "GET", "path": "/api/v2e/scripts",                    "label": "Scripts"},
    {"method": "GET", "path": "/api/v2e/runRecords/",                "label": "Run records"},
    {"method": "GET", "path": "/api/v2e/runRecords/events",          "label": "Run record events"},
]

_WRITE_PROBE_DEFS: list[dict] = [
    {
        "method": "POST",
        "path": "/api/v2e/runRecords/",
        "label": "Create run record",
        "schema_key": "runRecords_post",
    },
    {
        "method": "POST",
        "path": "/api/v2e/runRecords/events/string",
        "label": "Create run record string event",
        "schema_key": "runRecords_events_string_post",
    },
    {
        "method": "POST",
        "path": "/api/v2e/runRecords/events/status",
        "label": "Create run record status event",
        "schema_key": "runRecords_events_status_post",
    },
    {
        "method": "POST",
        "path": "/api/v2e/runRecords/events/analog",
        "label": "Create run record analog event",
        "schema_key": "runRecords_events_analog_post",
    },
]


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

def classify_response(
    status_code: int | None,
    response_json: object,
    error_text: str | None,
) -> str:
    if status_code is None:
        return "unknown"
    if 200 <= status_code < 300:
        return "available"
    if status_code == 404:
        return "unavailable"
    if status_code in (401, 403):
        return "gated"
    if 500 <= status_code < 600:
        return "error"
    return "unknown"


# ---------------------------------------------------------------------------
# Probe builders
# ---------------------------------------------------------------------------

def build_read_probes() -> list[dict]:
    return [dict(p) for p in _READ_PROBE_DEFS]


def _extract_write_probe_payloads(openapi_schema: dict | None) -> dict:
    """
    Attempt to derive minimal POST payloads from the OpenAPI schema.

    Currently returns an empty dict for all endpoints, which causes all write
    probes to be skipped with an explanatory reason. Once the actual OpenAPI
    schema is inspected and required fields are confirmed, this function can be
    updated to return concrete payloads.

    Inspect the schema at: GET /Flexx_Core_API.json  (or via Swagger UI)
    Look for: POST /api/v2e/runRecords/ and POST /api/v2e/runRecords/events/*
    """
    if openapi_schema is None:
        return {}
    # Schema is available but payload shapes have not been confirmed yet.
    # Do not guess. Return empty to force skipped behavior.
    return {}


def build_write_probes(openapi_schema: dict | None, allow_writes: bool) -> list[dict]:
    """
    Build write probe entries.

    Returns an empty list when allow_writes is False.
    When allow_writes is True but schema is unclear, returns probes with
    skipped_reason populated so no network call is attempted.
    """
    if not allow_writes:
        return []

    payloads = _extract_write_probe_payloads(openapi_schema)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    synthetic_name = f"SIM-PPW-PROBE-{timestamp}"

    probes: list[dict] = []
    for defn in _WRITE_PROBE_DEFS:
        probe = dict(defn)
        if defn["schema_key"] not in payloads:
            probe["skipped_reason"] = (
                "request schema not confidently identified from OpenAPI"
            )
            probe["payload"] = None
        else:
            probe["payload"] = payloads[defn["schema_key"]]
            probe["synthetic_name"] = synthetic_name
            probe["skipped_reason"] = None
        probes.append(probe)
    return probes


# ---------------------------------------------------------------------------
# Probe execution
# ---------------------------------------------------------------------------

def run_probe(session: requests.Session, base_url: str, probe: dict) -> dict:
    """Execute one probe and return a result dict. Never raises."""
    result: dict = {
        "method": probe["method"],
        "path": probe["path"],
        "label": probe.get("label", probe["path"]),
        "classification": None,
        "status_code": None,
        "response_summary": None,
        "error": None,
        "skipped_reason": probe.get("skipped_reason"),
    }

    if probe.get("skipped_reason"):
        result["classification"] = "skipped"
        return result

    url = base_url.rstrip("/") + probe["path"]
    try:
        if probe["method"] == "GET":
            resp = session.get(url, timeout=REQUEST_TIMEOUT)
        elif probe["method"] == "POST":
            resp = session.post(url, json=probe.get("payload"), timeout=REQUEST_TIMEOUT)
        else:
            result["classification"] = "skipped"
            result["skipped_reason"] = f"method {probe['method']} not handled"
            return result

        response_json = None
        try:
            response_json = resp.json()
        except Exception:
            pass

        result["status_code"] = resp.status_code
        result["classification"] = classify_response(resp.status_code, response_json, None)

        if response_json is not None:
            raw = json.dumps(response_json)
            result["response_summary"] = raw[:500] + ("..." if len(raw) > 500 else "")
        else:
            text = (resp.text or "")[:200]
            result["response_summary"] = text if text else "(empty body)"

    except requests.exceptions.ConnectionError:
        result["classification"] = "unknown"
        result["error"] = "ConnectionError — host unreachable or refused"
    except requests.exceptions.Timeout:
        result["classification"] = "unknown"
        result["error"] = f"Timeout after {REQUEST_TIMEOUT}s"
    except Exception as exc:
        result["classification"] = "unknown"
        result["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"

    return result


# ---------------------------------------------------------------------------
# OpenAPI schema fetch
# ---------------------------------------------------------------------------

def fetch_openapi_schema(base_url: str) -> tuple[dict | None, bool]:
    url = base_url.rstrip("/") + OPENAPI_PATH
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            return resp.json(), True
    except Exception:
        pass
    return None, False


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_json_report(results: list[dict], metadata: dict) -> dict:
    return {"metadata": metadata, "probes": results}


def generate_markdown_report(results: list[dict], metadata: dict) -> str:
    lines: list[str] = []

    lines += [
        "# Basic Package Capability Report",
        "",
        f"**Generated:** {metadata['timestamp']}",
        f"**Base URL:** `{metadata['base_url']}`",
        f"**Harmless writes enabled:** {metadata['harmless_writes_enabled']}",
        f"**OpenAPI schema available:** {metadata['openapi_available']}",
        "",
    ]

    if metadata.get("harmless_writes_enabled"):
        lines += [
            "> **Warning:** This report was generated with `--allow-harmless-writes` enabled.",
            "> Synthetic run-record entries may have been created in the local FlexxCore instance.",
            "> Do not run write mode against production.",
            "",
        ]

    lines += [
        "## Classification Key",
        "",
        "| Status | Meaning |",
        "|---|---|",
        "| `available` | 2xx response with parseable body |",
        "| `unavailable` | 404 — endpoint not found in this local deployment |",
        "| `gated` | 401/403 — endpoint exists but requires additional authentication |",
        "| `error` | 5xx — server-side error |",
        "| `unknown` | Connection error, timeout, or unexpected status |",
        "| `skipped` | Write probe not run (flag absent or schema unclear) |",
        "",
        "## Summary",
        "",
        "| Method | Path | Classification | HTTP Status |",
        "|---|---|---|---|",
    ]

    for r in results:
        status = str(r["status_code"]) if r["status_code"] is not None else "—"
        lines.append(
            f"| `{r['method']}` | `{r['path']}` | `{r['classification']}` | {status} |"
        )

    lines += ["", "## Probe Details", ""]

    for r in results:
        lines += [
            f"### {r['label']}",
            "",
            f"- **Method:** `{r['method']}`",
            f"- **Path:** `{r['path']}`",
            f"- **Classification:** `{r['classification']}`",
        ]
        if r["status_code"] is not None:
            lines.append(f"- **HTTP Status:** {r['status_code']}")
        if r.get("skipped_reason"):
            lines.append(f"- **Skipped reason:** {r['skipped_reason']}")
        if r.get("error"):
            lines.append(f"- **Error:** {r['error']}")
        if r.get("response_summary"):
            lines += [
                "- **Response (truncated):**",
                "  ```",
                f"  {r['response_summary']}",
                "  ```",
            ]
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description=(
            "Safe FlexxCore Basic Package capability probe. "
            "Runs GET-only by default and writes a classified report to reports/."
        )
    )
    parser.add_argument(
        "--allow-harmless-writes",
        action="store_true",
        help=(
            "Enable harmless POST probes against RunRecord endpoints only. "
            "Review the read-only report before using this flag. "
            "Never use against production."
        ),
    )
    args = parser.parse_args()

    base_url = os.environ.get("FLEXXCORE_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    timestamp = datetime.now(timezone.utc).isoformat()

    print(f"[probe] Base URL:          {base_url}")
    print(f"[probe] Harmless writes:   {args.allow_harmless_writes}")

    openapi_schema: dict | None = None
    openapi_available = False
    if args.allow_harmless_writes:
        print("[probe] Fetching OpenAPI schema ...", end=" ", flush=True)
        openapi_schema, openapi_available = fetch_openapi_schema(base_url)
        print("available" if openapi_available else "not available")

    probes = build_read_probes() + build_write_probes(openapi_schema, args.allow_harmless_writes)

    results: list[dict] = []
    with requests.Session() as session:
        for probe in probes:
            print(f"[probe] {probe['method']:4s} {probe['path']} ... ", end="", flush=True)
            result = run_probe(session, base_url, probe)
            results.append(result)
            print(result["classification"])

            # After a successful write, immediately verify persistence with GET.
            if probe["method"] == "POST" and result["classification"] == "available":
                print(f"[probe] GET  {probe['path']} (verify) ... ", end="", flush=True)
                verify = {
                    "method": "GET",
                    "path": probe["path"],
                    "label": f"[verify] {probe.get('label', probe['path'])}",
                }
                verify_result = run_probe(session, base_url, verify)
                results.append(verify_result)
                print(verify_result["classification"])

    metadata = {
        "timestamp": timestamp,
        "base_url": base_url,
        "harmless_writes_enabled": args.allow_harmless_writes,
        "openapi_available": openapi_available,
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    md_path = REPORTS_DIR / "basic-package-capability-report.md"
    json_path = REPORTS_DIR / "basic-package-capability-report.json"

    md_path.write_text(generate_markdown_report(results, metadata), encoding="utf-8")
    json_path.write_text(
        json.dumps(generate_json_report(results, metadata), indent=2), encoding="utf-8"
    )

    print(f"\n[probe] Reports written:")
    print(f"  {md_path}")
    print(f"  {json_path}")

    counts = Counter(r["classification"] for r in results)
    print("\n[probe] Classification summary:")
    for cls in sorted(counts):
        print(f"  {cls}: {counts[cls]}")


if __name__ == "__main__":
    main()
