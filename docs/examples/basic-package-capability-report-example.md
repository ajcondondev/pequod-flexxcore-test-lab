# Local FlexxCore Runtime Capability Report — Sanitized Example

> **This is an illustrative example only.**
> It is not a real probe output. Real probe reports are gitignored and exist locally only.
> IDs shown match those already committed publicly in `test-data/` and `.env.example`.

---

**Generated:** 2026-05-01T14:30:22+00:00
**Base URL:** `http://flexxcore.app.local:7081`
**Harmless writes enabled:** False
**OpenAPI schema available:** False

---

## Classification Key

| Status | Meaning |
|---|---|
| `available` | 2xx response with parseable body |
| `unavailable` | 404 — endpoint not found in this local deployment |
| `gated` | 401/403 — endpoint exists but requires additional authentication |
| `error` | 5xx — server-side error |
| `unknown` | Connection error, timeout, or unexpected status |
| `skipped` | Write probe not run (flag absent or schema unclear) |

---

## Summary

| Method | Path | Classification | HTTP Status |
|---|---|---|---|
| `GET` | `/api/v2e/workCell/` | `available` | 200 |
| `GET` | `/api/v2e/workCell/status` | `available` | 200 |
| `GET` | `/api/v2e/workCell/parameters` | `unavailable` | 404 |
| `GET` | `/api/v2e/workCell/jobs` | `unavailable` | 404 |
| `GET` | `/api/v2e/workCell/workCellControls` | `available` | 200 |
| `GET` | `/api/v2e/workCellLayouts` | `unavailable` | 404 |
| `GET` | `/api/v2e/devices` | `available` | 200 |
| `GET` | `/api/v2e/equipment` | `available` | 200 |
| `GET` | `/api/v2e/hmiControls` | `unavailable` | 404 |
| `GET` | `/api/v2e/variables` | `available` | 200 |
| `GET` | `/api/v2e/scripts` | `unavailable` | 404 |
| `GET` | `/api/v2e/runRecords/` | `available` | 200 |
| `GET` | `/api/v2e/runRecords/events` | `available` | 200 |

---

## Probe Details

### WorkCell root

- **Method:** `GET`
- **Path:** `/api/v2e/workCell/`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  {"_id": "69f3c3d82daee68f6db6a667", "name": "01_WC_AJC", "timezone": "America/New_York", ...}
  ```

### WorkCell status

- **Method:** `GET`
- **Path:** `/api/v2e/workCell/status`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  {"status": "idle"}
  ```

### WorkCell parameters

- **Method:** `GET`
- **Path:** `/api/v2e/workCell/parameters`
- **Classification:** `unavailable`
- **HTTP Status:** 404

### WorkCell jobs

- **Method:** `GET`
- **Path:** `/api/v2e/workCell/jobs`
- **Classification:** `unavailable`
- **HTTP Status:** 404

### WorkCell controls

- **Method:** `GET`
- **Path:** `/api/v2e/workCell/workCellControls`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  []
  ```

### WorkCell layouts

- **Method:** `GET`
- **Path:** `/api/v2e/workCellLayouts`
- **Classification:** `unavailable`
- **HTTP Status:** 404

### Devices

- **Method:** `GET`
- **Path:** `/api/v2e/devices`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  [{"_id": "69f519c39c004a2492dd411b", "name": "PPW-CELL-01", "primary": true, ...}]
  ```

### Equipment

- **Method:** `GET`
- **Path:** `/api/v2e/equipment`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  [{"manufacturer": "Flexxbotics", "model": "Flexxbotics", "controller": "Flexxbotics", ...}]
  ```

### HMI controls

- **Method:** `GET`
- **Path:** `/api/v2e/hmiControls`
- **Classification:** `unavailable`
- **HTTP Status:** 404

### Variables

- **Method:** `GET`
- **Path:** `/api/v2e/variables`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  [{"name": "bore_diameter_mm", ...}, {"name": "cnc_tool_offset_mm", ...}]
  ```

### Scripts

- **Method:** `GET`
- **Path:** `/api/v2e/scripts`
- **Classification:** `unavailable`
- **HTTP Status:** 404

### Run records

- **Method:** `GET`
- **Path:** `/api/v2e/runRecords/`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  []
  ```

### Run record events

- **Method:** `GET`
- **Path:** `/api/v2e/runRecords/events`
- **Classification:** `available`
- **HTTP Status:** 200
- **Response (truncated):**
  ```
  []
  ```

---

> **Interpretation notes for this example:**
>
> - `workCell/`, `devices`, `equipment`, `variables`, and `runRecords/` are `available` — consistent with a functioning local FlexxCore deployment.
> - `workCell/parameters`, `workCell/jobs`, `workCellLayouts`, `hmiControls`, and `scripts` are `unavailable` (404) — not present in this local deployment.
> - `runRecords/` returning `[]` is expected — no active runs have been started.
> - All write probes are omitted from this read-only example.
>
> Your actual local report may differ based on your instance version and configuration.
