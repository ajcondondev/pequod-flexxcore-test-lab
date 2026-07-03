"""
Pre-flight checks for Rogue Waves.

Performs safe GET-only reads against the local FlexxCore API to confirm:
  - WorkCell name matches 01_WC_AJC
  - Device PPW-CELL-01 exists and is primary
  - WorkCell jobs include a reference to RC-WWB-204-SS316

No writes, patches, or deletes are ever issued here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import requests

EXPECTED_WORKCELL_NAME = "01_WC_AJC"
EXPECTED_DEVICE_NAME = "PPW-CELL-01"
EXPECTED_RUN_CONFIG = "RC-WWB-204-SS316"
REQUEST_TIMEOUT = 10


@dataclass
class PreflightResult:
    passed: bool
    workcell_confirmed: bool
    device_confirmed: bool
    run_config_confirmed: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "workcell_confirmed": self.workcell_confirmed,
            "device_confirmed": self.device_confirmed,
            "run_config_confirmed": self.run_config_confirmed,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def check_preflight(base_url: str, timeout: int = REQUEST_TIMEOUT) -> PreflightResult:
    """
    Confirm the local FlexxCore instance matches the expected Pequod configuration.
    Returns a PreflightResult with pass/fail and a list of errors/warnings.

    passed = workcell_confirmed AND device_confirmed AND run_config_confirmed.

    The run-config check uses a broad string search across the jobs JSON because
    the exact field name varies by FlexxCore version. Use --skip-preflight if the
    jobs endpoint format doesn't surface the run config name.
    """
    errors: list[str] = []
    warnings: list[str] = []
    workcell_confirmed = False
    device_confirmed = False
    run_config_confirmed = False
    base = base_url.rstrip("/")

    # --- WorkCell identity ---
    try:
        resp = requests.get(f"{base}/api/v2e/workCell/", timeout=timeout)
        if resp.status_code == 200:
            data = resp.json()
            name = data.get("name", "")
            if name == EXPECTED_WORKCELL_NAME:
                workcell_confirmed = True
            else:
                errors.append(
                    f"WorkCell name mismatch: expected '{EXPECTED_WORKCELL_NAME}', got '{name}'"
                )
        else:
            errors.append(f"WorkCell GET returned HTTP {resp.status_code}")
    except requests.exceptions.ConnectionError:
        errors.append(
            "WorkCell check failed: FlexxCore API unreachable — "
            "is the local Docker instance running?"
        )
    except requests.exceptions.Timeout:
        errors.append(f"WorkCell check failed: timeout after {timeout}s")
    except Exception as exc:
        errors.append(f"WorkCell check failed: {type(exc).__name__}: {exc}")

    # --- Device existence ---
    try:
        resp = requests.get(f"{base}/api/v2e/devices", timeout=timeout)
        if resp.status_code == 200:
            devices = resp.json()
            found = next(
                (d for d in devices if d.get("name") == EXPECTED_DEVICE_NAME), None
            )
            if found:
                device_confirmed = True
                if not found.get("primaryDevice"):
                    warnings.append(
                        f"Device '{EXPECTED_DEVICE_NAME}' found but primaryDevice is not True"
                    )
            else:
                names = [d.get("name") for d in devices]
                errors.append(
                    f"Device '{EXPECTED_DEVICE_NAME}' not found in devices list. "
                    f"Found: {names}"
                )
        else:
            errors.append(f"Devices GET returned HTTP {resp.status_code}")
    except requests.exceptions.ConnectionError:
        errors.append("Device check failed: FlexxCore API unreachable")
    except requests.exceptions.Timeout:
        errors.append(f"Device check failed: timeout after {timeout}s")
    except Exception as exc:
        errors.append(f"Device check failed: {type(exc).__name__}: {exc}")

    # --- Run config in WorkCell jobs ---
    try:
        resp = requests.get(f"{base}/api/v2e/workCell/jobs", timeout=timeout)
        if resp.status_code == 200:
            jobs = resp.json()
            # Broad text search — the run config name may appear in name, configId,
            # runConfigName, or nested fields depending on the FlexxCore version.
            if EXPECTED_RUN_CONFIG in json.dumps(jobs):
                run_config_confirmed = True
            else:
                errors.append(
                    f"Run config '{EXPECTED_RUN_CONFIG}' not found in jobs response. "
                    "Verify the run config is Active in FlexxControl, or use "
                    "--skip-preflight if the jobs endpoint format doesn't surface it."
                )
        elif resp.status_code == 404:
            warnings.append(
                "Jobs endpoint returned 404 — run config confirmation skipped. "
                "Use --skip-preflight to bypass."
            )
        else:
            warnings.append(
                f"Jobs GET returned HTTP {resp.status_code} — "
                "run config presence could not be confirmed"
            )
    except requests.exceptions.ConnectionError:
        warnings.append("Jobs check: FlexxCore API unreachable — run config check skipped")
    except requests.exceptions.Timeout:
        warnings.append(f"Jobs check: timeout after {timeout}s — run config check skipped")
    except Exception as exc:
        warnings.append(f"Jobs check failed: {type(exc).__name__}: {exc}")

    passed = workcell_confirmed and device_confirmed and run_config_confirmed

    return PreflightResult(
        passed=passed,
        workcell_confirmed=workcell_confirmed,
        device_confirmed=device_confirmed,
        run_config_confirmed=run_config_confirmed,
        errors=errors,
        warnings=warnings,
    )
