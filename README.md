# Pequod FlexxCore Test Lab

[![CI](https://github.com/ajcondondev/pequod-flexxcore-test-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/ajcondondev/pequod-flexxcore-test-lab/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![pytest](https://img.shields.io/badge/tested%20with-pytest-brightgreen)

A local test lab built around a fictional Plymouth, Massachusetts manufacturer, **Pequod Precision Works**, using a Flexxbotics Basic Package environment running in Docker. The lab covers API contract verification, APC-style inspection logic, and scenario documentation for a robotic machine tending cell producing high-tolerance 316 stainless steel bearing housings.

> This is an independent personal project and is not affiliated with or endorsed by Flexxbotics. The Flexxbotics application is proprietary and not included here. It runs locally via Docker and requires a separate license. The offline test suite runs without it; only the `live`-marked tests require a running local instance.

---

## The scenario

Pequod Precision Works is a fictional customer. It operates the **Plymouth Advanced Manufacturing Yard** in Plymouth, MA. The pilot cell handles robot-loaded CNC machining with in-line inspection and APC-style offset correction for the White Whale Bearing Housing part family.

| | |
|---|---|
| Local Flexxbotics WorkCell | `01_WC_AJC` |
| Business mapping | `PPW-CELL-01 (White Whale Bearing Cell)` |
| Site | Plymouth Advanced Manufacturing Yard, Plymouth MA |
| Part family | White Whale Bearing Housings |
| Primary part | `WWB-204` (White Whale Bearing Housing) |
| Active run config | `RC-WWB-204-SS316` |
| Primary device | `PPW-CELL-01` |

---

## Scope

| Item | Status |
|---|---|
| Flexxbotics Basic Package app | Real (Docker, local) |
| WorkCell `01_WC_AJC` | Real, confirmed via FlexxCore API |
| Device `PPW-CELL-01` | Real, created in FlexxEdge, confirmed via API |
| Parts WWB-204, WWB-205, WWB-206 | Real, imported via FlexxControl |
| Run config `RC-WWB-204-SS316` | Real, created and set to Active |
| Analog variables | Real, configured in the run config |
| APC correction logic | Modeled externally for deterministic testing |
| Robot / CNC / CMM / PLC connections | Not present; this repo does not control real hardware |
| Pequod Precision Works | Fictional customer scenario |

---

## Repository layout

```
pequod-flexxcore-test-lab/
├── rogue_waves/                             # Rogue Waves Phase 1 simulator (package)
│   ├── models.py                            # SimRun, SimEvent, EventLevel
│   ├── preflight.py                         # Safe GET preflight checks
│   └── scenarios.py                         # 7 fault-injection scenarios
├── scripts/
│   ├── apc_logic.py                         # APC offset evaluation (external model)
│   ├── flexxcore_client.py                  # Read-only FlexxCore API client
│   ├── probe_basic_package_capabilities.py  # Safe FlexxCore capability probe
│   └── run_rogue_waves.py                   # Rogue Waves CLI entry point
├── tests/
│   ├── test_apc_offset_math.py              # Boundary and correction logic
│   ├── test_saved_api_response_contract.py  # Contract tests on saved responses
│   ├── test_live_flexxcore_api.py           # Integration tests (skipped by default)
│   ├── test_probe_capabilities.py           # Unit tests for probe logic
│   ├── test_rogue_waves_scenarios.py        # Event ordering, safety gating, APC bounds
│   └── test_rogue_waves_preflight.py        # Preflight logic with mocked HTTP
├── test-data/
│   ├── api-workcell-response.json           # Saved GET /api/v2e/workCell/
│   ├── api-devices-response.json            # Saved GET /api/v2e/devices
│   ├── api-equipment-response.json          # Saved GET /api/v2e/equipment
│   ├── api-runrecords-response.json         # Saved GET /api/v2e/runRecords/
│   ├── inspection-measurements.json         # Parameterized APC test data
│   └── part-family-import.csv              # Part family imported into FlexxControl
├── docs/                                    # Setup, scenario, and configuration notes
├── docs/examples/                           # Sanitized example outputs
├── reports/                                 # gitignored, generated locally by probe script
├── .env.example
├── pytest.ini
└── requirements.txt
```

---

## Getting started

**Requirements:** Python 3.10+

```bash
git clone https://github.com/ajcondondev/pequod-flexxcore-test-lab.git
cd pequod-flexxcore-test-lab

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate     # macOS / Linux
.venv\Scripts\activate        # Windows

pip install -r requirements.txt
cp .env.example .env
```

---

## Running the tests

```bash
# Offline suite, no local app required (default)
pytest -q

# Live suite, requires the local Flexxbotics app running
RUN_LIVE_FLEXXCORE_TESTS=true pytest -q -m live
```

Live tests are skipped automatically unless `RUN_LIVE_FLEXXCORE_TESTS=true` is set. CI runs the offline suite only.

---

## Rogue Waves: fault-injection simulator

An external fault-injection simulator that reads the local FlexxCore API via safe GETs, confirms the expected environment, then runs manufacturing fault scenarios entirely in-process. Phase 1 does not write to FlexxCore.

```bash
# Run all scenarios (pre-flight + simulation)
python scripts/run_rogue_waves.py

# Run a single scenario
python scripts/run_rogue_waves.py --scenario cnc_spindle_alarm

# Skip pre-flight (no live API calls)
python scripts/run_rogue_waves.py --skip-preflight

# Print events without writing files
python scripts/run_rogue_waves.py --dry-run
```

**Scenarios:** `happy_path`, `drift_high`, `robot_failed_pick`, `cnc_spindle_alarm`, `cmm_offline`, `door_interlock_open`, `apc_overcorrection`

Output is written to `rogue-waves/output/` (gitignored, local only). See [`docs/12-rogue-waves.md`](docs/12-rogue-waves.md) for full details.

---

## Basic Package capability probe

A read-only discovery script that probes the local FlexxCore API and produces a classified report of which endpoints are available, unavailable, gated, or in error, without touching any device commands or machine state.

```bash
# Read-only probe (safe by default)
python scripts/probe_basic_package_capabilities.py

# Optional harmless run-record probe
python scripts/probe_basic_package_capabilities.py --allow-harmless-writes
```

> **Run read-only mode first.** Only use `--allow-harmless-writes` after reviewing the generated report and OpenAPI schema. Never run this against production.

Reports are written to `reports/` (gitignored, local only). See [`docs/11-basic-package-capability-probing.md`](docs/11-basic-package-capability-probing.md) for full details and a sanitized example report.

---

## App configuration

The following was configured in the local Flexxbotics Basic Package through the UI:

- **Part family:** `White Whale Bearing Housings`, parts WWB-204, WWB-205, WWB-206 (revision A, 316 SS)
- **Run config:** `RC-WWB-204-SS316`, Active, assigned to workcell `01_WC_AJC`
- **Device:** `PPW-CELL-01`, Primary, monitoring enabled, transformer `work_cell`, type PLC
- **Analog variables:**

| Variable | Program name | Unit | Nominal |
|---|---|:---:|---:|
| Main Bearing Bore Diameter | `bore_diameter_mm` | mm | 25.000 |
| CNC Tool Offset | `cnc_tool_offset_mm` | mm | 0 |
| APC Max Correction | `apc_max_correction_mm` | mm | 0.003 |
| Cycle Time Target | `target_cycle_time_ms` | ms | 90,000 |

Runtime state verified via FlexxCore API: `GET /api/v2e/workCell/`, `/devices`, `/equipment`, `/runRecords/`. Saved responses are in `test-data/`.

---

## Project notes

The local environment exposes a generic Flexxbotics workcell/PLC equipment definition via the `work_cell` transformer.

Supporting documentation (part families, run configs, APC rules, device setup) is maintained in this repo rather than uploaded to FlexxControl. APC correction behavior is modeled externally via test data and pytest for deterministic, reproducible testing. This repo does not include or control real CNC, robot, CMM, or PLC hardware.

See [`docs/06-project-scope-and-boundaries.md`](docs/06-project-scope-and-boundaries.md) for full scope and boundary details.

---

## Documentation

| | |
|---|---|
| [01 - Local app setup](docs/01-local-app-setup.md) | Local URLs and app roles |
| [02 - Pequod scenario](docs/02-pequod-scenario.md) | Company, site, and workcell scenario |
| [03 - FlexxControl configuration](docs/03-flexxcontrol-configuration.md) | Parts, run config, and analog variables |
| [04 - Devices and transformers](docs/04-devices-and-transformers.md) | Device setup and API evidence |
| [05 - FlexxCore API discovery](docs/05-flexxcore-api-discovery.md) | Endpoints and saved responses |
| [06 - Project scope and boundaries](docs/06-project-scope-and-boundaries.md) | Project scope, safety boundaries, and what is simulated |
| [07 - APC test scenario](docs/07-apc-test-scenario.md) | Bore spec and correction rules |
| [08 - Test plan](docs/08-test-plan.md) | Test scope and coverage |
| [10 - Project notes](docs/10-project-notes.md) | Decisions and observations |
| [11 - Basic Package capability probing](docs/11-basic-package-capability-probing.md) | Safe discovery probe and report guide |
| [12 - Rogue Waves](docs/12-rogue-waves.md) | External fault-injection simulator, Phase 1 |
