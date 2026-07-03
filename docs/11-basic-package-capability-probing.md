# 11 — Local FlexxCore Runtime Capability Probe

## Why this probe exists

Before writing tests that depend on specific FlexxCore API endpoints, it is useful to know which ones return data, which return 404, which require additional authentication, and which are simply not present in this local deployment.

This probe provides a safe, repeatable way to map the local FlexxCore instance and produce a classified snapshot of endpoint availability — without touching any machine commands, device state, or destructive operations.

The probe is also useful as a before/after record when the local Flexxbotics instance is updated or reconfigured.

---

## What it tests

The probe performs safe GET requests against the following FlexxCore API paths:

| Endpoint | What it checks |
|---|---|
| `GET /api/v2e/workCell/` | WorkCell root object availability |
| `GET /api/v2e/workCell/status` | Runtime status of the workcell |
| `GET /api/v2e/workCell/parameters` | Workcell-level parameter definitions |
| `GET /api/v2e/workCell/jobs` | Job queue or history |
| `GET /api/v2e/workCell/workCellControls` | Control definitions |
| `GET /api/v2e/workCellLayouts` | Layout configurations |
| `GET /api/v2e/devices` | Device list |
| `GET /api/v2e/equipment` | Equipment definitions |
| `GET /api/v2e/hmiControls` | HMI control definitions |
| `GET /api/v2e/variables` | Variable definitions |
| `GET /api/v2e/scripts` | Script definitions |
| `GET /api/v2e/runRecords/` | Run record list |
| `GET /api/v2e/runRecords/events` | Run record event list |

Each response is classified as:

| Classification | Meaning |
|---|---|
| `available` | 2xx response — endpoint active and returning data |
| `unavailable` | 404 — endpoint not found in this local deployment |
| `gated` | 401/403 — endpoint exists but requires additional authentication |
| `error` | 5xx — server-side error |
| `unknown` | Connection failure, timeout, or unexpected status code |
| `skipped` | Write probe not run (flag absent or schema unclear) |

---

## What it does not test

- **Machine control:** The probe never sends commands to devices. It does not call execute_command, IO, or any state-modifying device endpoint.
- **Authentication flows:** The probe does not test login, token refresh, or session management.
- **FlexxControl UI:** This is an API probe only. FlexxControl configuration is not tested here.
- **FlexxEdge UI:** Same — FlexxEdge UI behavior is not covered.
- **APC automation:** APC correction behavior is modeled externally — see `docs/07-apc-test-scenario.md`.
- **Performance or load:** This is a single sequential request per endpoint.
- **Real production instances:** This probe is intended for a local Docker instance only.

---

## Endpoints intentionally excluded

The following endpoint categories are hardcoded as forbidden and will never appear in any probe list:

| Pattern | Reason |
|---|---|
| `execute_command` | Sends commands to physical/virtual devices |
| `/io/do/` | Controls digital outputs |
| `license` | License management — not a discovery operation |
| `restart-containers` | Infrastructure restart — destructive |
| `DELETE` (any path) | Permanent deletion — never probed |
| `PATCH /devices/.../variables/` | Writes device variable state |
| `PATCH /devices/.../parameters/` | Writes device parameters |
| `PATCH /devices/.../status/` | Changes device operational status |

---

## How to run — read-only mode

Read-only mode is the default. No writes are performed.

```bash
# From the repo root with the virtual environment active:
python scripts/probe_basic_package_capabilities.py
```

This requires:
- `.env` file with `FLEXXCORE_BASE_URL` set (or the default `http://flexxcore.app.local:7081` is used)
- The local Flexxbotics Docker instance running and reachable

Reports are written to:

```
reports/basic-package-capability-report.md
reports/basic-package-capability-report.json
```

Both files are gitignored and exist locally only.

---

## How to run — optional harmless-write mode

> **Run read-only mode first.** Review the generated report before enabling writes.
> Never use `--allow-harmless-writes` against a production instance.

```bash
python scripts/probe_basic_package_capabilities.py --allow-harmless-writes
```

When this flag is present, the script:

1. Attempts to fetch the OpenAPI schema from `GET /Flexx_Core_API.json`.
2. Inspects the schema to identify required request fields for these RunRecord endpoints:
   - `POST /api/v2e/runRecords/`
   - `POST /api/v2e/runRecords/events/string`
   - `POST /api/v2e/runRecords/events/status`
   - `POST /api/v2e/runRecords/events/analog`
3. If the schema clearly defines the required fields, builds a minimal synthetic payload using a timestamped name like `SIM-PPW-PROBE-20260501-143022`.
4. POSTs the payload and immediately GETs the same endpoint to verify persistence.
5. Records the results in the report with a warning block.

If the schema is not available or required fields cannot be confidently identified, write probes are skipped with a `skipped_reason` in the report. The script never guesses at destructive or stateful payloads.

> **Note:** As of the initial implementation, `_extract_write_probe_payloads()` returns an empty dict for all endpoints pending schema inspection. All write probes will be classified as `skipped` with reason "request schema not confidently identified from OpenAPI" until the function is updated after reviewing the actual schema.

---

## How to interpret the report

**`available`** — The endpoint is active and returned a parseable response. Check the truncated body to see what shape of data is returned.

**`unavailable`** — The endpoint returned 404. It is not present in this local deployment.

**`gated`** — The endpoint returned 401 or 403. It exists in the API but requires additional authentication to access.

**`error`** — The endpoint returned a 5xx error. The server encountered an internal error. Check the FlexxCore container logs.

**`unknown`** — The request could not complete. Common causes: the Docker instance is not running, the URL is wrong, or a firewall is blocking the port. Check the `error` field for details.

**`skipped`** — A write probe that was not executed, either because `--allow-harmless-writes` was not passed or because the request schema could not be confidently determined from the OpenAPI spec.

---

## Generated reports are gitignored

Generated probe reports are intentionally gitignored because they reflect the user's local FlexxCore instance. Commit only sanitized examples if needed.

The `reports/` directory is in `.gitignore`. Reports remain on your local machine only.

A sanitized example is available at [`docs/examples/basic-package-capability-report-example.md`](examples/basic-package-capability-report-example.md).

---

## What to check manually in Swagger if needed

If write probes are showing `skipped` and you want to enable them, open the Swagger UI for the local FlexxCore API and inspect:

1. `POST /api/v2e/runRecords/` — confirm required fields (likely `runConfigId` plus a name/label field)
2. `POST /api/v2e/runRecords/events/string` — confirm whether `runRecordId` is required and what the string payload shape is
3. `POST /api/v2e/runRecords/events/status` / `events/analog` — same

Once the required fields are confirmed, update `_extract_write_probe_payloads()` in `scripts/probe_basic_package_capabilities.py` with concrete payloads.
