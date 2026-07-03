# 12 — Rogue Waves: External Fault-Injection Simulator

## What Rogue Waves is

Rogue Waves is an external fault-injection simulator for the Pequod FlexxCore Test Lab. It models realistic manufacturing fault scenarios for the White Whale Bearing Housing cell entirely in-process, without writing anything to FlexxCore.

**Phase 1 is entirely external.** It reads the live FlexxCore API via safe GET requests to confirm the expected local environment, then runs all scenarios in-process and writes event logs locally. No data enters FlexxCore in Phase 1.

---

## Why it exists

FlexxCore does not expose a fault-injection API in this local deployment. Rogue Waves models the full manufacturing event lifecycle externally, generating structured JSON event logs that can be used to:

- Test APC correction logic against realistic fault conditions
- Verify event ordering and safety invariants in the simulator itself
- Document the expected event shapes for future Phase 2 FlexxCore ingestion
- Demonstrate fault scenario handling without requiring a real robot or CNC

---

## Phase 1 scope

| Item | Phase 1 |
|---|---|
| FlexxCore reads (safe GETs) | Yes — preflight only |
| FlexxCore writes | **No** — not in Phase 1 |
| RunRecord creation | **No** — not in Phase 1 |
| Event ingestion into FlexxCore | **No** — not in Phase 1 |
| Scenario simulation (in-process) | Yes |
| Local JSON event log output | Yes |
| APC correction math | Yes — via `scripts/apc_logic.py` |

Phase 2 would wire the scenario event logs into FlexxCore RunRecord/event endpoints once those schemas are confirmed via the capability probe.

---

## What it does not test

- That FlexxCore correctly ingests or stores fault events
- That FlexxCore triggers any response to the simulated faults
- Real robot or CNC behavior
- Physical sensor signals
- FlexxEdge event propagation

---

## Endpoints used (read-only)

The pre-flight check uses three safe GET requests:

| Endpoint | What it confirms |
|---|---|
| `GET /api/v2e/workCell/` | WorkCell name is `01_WC_AJC` |
| `GET /api/v2e/devices` | Device `PPW-CELL-01` exists and is primary |
| `GET /api/v2e/workCell/jobs` | Run config `RC-WWB-204-SS316` is present |

No other endpoints are called. No write, patch, delete, or command endpoints are ever touched.

---

## Scenarios

| Scenario | Bore (mm) | Outcome | Description |
|---|---|---|---|
| `happy_path` | 25.002 | completed | Nominal cycle, bore on target, no APC correction |
| `drift_high` | 25.008 | completed | High warning zone, APC correction clamped to −0.003mm |
| `robot_failed_pick` | — | faulted | Robot grip sensor fault at infeed, cycle aborts at pick |
| `cnc_spindle_alarm` | — | faulted | CNC spindle alarm mid-bore, part quarantined |
| `cmm_offline` | — | faulted | CMM offline at inspection stage, part quarantined |
| `door_interlock_open` | — | faulted | Safety door opened during robot motion, E-stop |
| `apc_overcorrection` | 25.011 | completed | Near hard stop, raw correction −0.011mm clamped, escalation flagged |

### Event level scheme

| Level | Meaning |
|---|---|
| `INFO` | Normal manufacturing step |
| `WARN` | Drift detected or correction applied — process continues |
| `FAULT` | Cell-stopping fault — cycle aborts |
| `PASS` | Part passed inspection, routed to outfeed |
| `FAIL` | Part failed inspection or quarantined |

### Safety invariants enforced

These are tested by `tests/test_rogue_waves_scenarios.py`:

- `cycle_start` is always the first event (seq 0)
- Events are contiguous and zero-indexed
- After any `FAULT` event, no `PASS` events follow
- After any `FAULT` event, no machine-progression events restart (no new `robot_pick`, `cnc_cycle_start`, etc.)
- Faulted scenarios end with `cycle_aborted`; completed scenarios end with `cycle_complete`
- All `correction_mm` values in event data are within `±0.003mm`

---

## Output

Scenario runs write JSON event logs to `rogue-waves/output/` (gitignored, local only).

File naming: `SIM-PPW-ROGUEWAVE-{YYYYMMDD-HHMMSS}-{scenario}.json`

Each file contains:

```json
{
  "run_id": "SIM-PPW-ROGUEWAVE-20260501-143022-happy_path",
  "scenario": "happy_path",
  "workcell": "01_WC_AJC",
  "device": "PPW-CELL-01",
  "run_config": "RC-WWB-204-SS316",
  "part": "WWB-204",
  "started_at": "...",
  "completed_at": "...",
  "outcome": "completed",
  "event_count": 13,
  "events": [
    {
      "seq": 0,
      "timestamp": "...",
      "event_type": "cycle_start",
      "level": "INFO",
      "message": "...",
      "data": {}
    },
    ...
  ]
}
```

Output files are gitignored. They exist locally only. Do not commit them.

---

## How to run

**Prerequisites:** Local Flexxbotics Docker instance running. `.env` with `FLEXXCORE_BASE_URL` set (or default `http://flexxcore.app.local:7081` is used).

```bash
# Run all scenarios (with pre-flight)
python scripts/run_rogue_waves.py

# Run a single scenario
python scripts/run_rogue_waves.py --scenario drift_high

# Skip pre-flight (scenarios still run; no live API calls)
python scripts/run_rogue_waves.py --skip-preflight

# Print events to stdout without writing files
python scripts/run_rogue_waves.py --dry-run

# List available scenario names
python scripts/run_rogue_waves.py --list-scenarios
```

**Using `--skip-preflight`:**
Use this when the Flexxbotics Docker instance is not running, or when the jobs endpoint doesn't surface the run config name. The scenarios run identically with or without preflight — it is purely a confirmation step.

---

## Tests

```bash
# Offline — no live instance required (default)
pytest tests/test_rogue_waves_scenarios.py tests/test_rogue_waves_preflight.py -v
```

| Test file | What it covers |
|---|---|
| `test_rogue_waves_scenarios.py` | Event ordering, safety gating, APC correction bounds, failure behavior, JSON serialization |
| `test_rogue_waves_preflight.py` | Preflight pass/fail logic with mocked HTTP, device/workcell/run-config checks, connection error handling |

---

## What Phase 2 would add

Phase 2 would extend Rogue Waves to POST synthetic run-record events into FlexxCore's RunRecord endpoints, once:

1. The OpenAPI schema for `POST /api/v2e/runRecords/` is confirmed (see `docs/11-basic-package-capability-probing.md`)
2. The RunRecord endpoints are confirmed as available in the local deployment
3. A safe synthetic naming convention is established (`SIM-PPW-*`)

Phase 2 events would use the same JSON shapes already produced by the Phase 1 simulator, mapped to FlexxCore's expected request schema.
