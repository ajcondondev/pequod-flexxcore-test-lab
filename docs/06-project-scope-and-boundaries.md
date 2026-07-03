# 06 — Project Scope and Boundaries

## What this project is

A local FlexxCore runtime discovery and simulation project built around a fictional manufacturing scenario — Pequod Precision Works. It maps and verifies the FlexxCore API using safe read-only requests, models APC correction logic externally with deterministic test coverage, and exercises manufacturing fault scenarios through an in-process simulator.

---

## What this repo includes

- A configured local Flexxbotics environment (Docker) representing a fictional bearing housing cell
- FlexxCore API contract verification against saved responses and live GET requests
- An external APC correction model (bore diameter evaluation and bounded offset logic)
- A fault-injection simulator (Rogue Waves) that generates structured event logs in-process
- A runtime capability probe that classifies FlexxCore API endpoint availability
- Supporting documentation maintained in this repo alongside the test code

---

## What this repo does not include

- Flexxbotics proprietary application files, license keys, Docker volumes, or database contents
- Real robot, CNC, CMM, or PLC hardware connections — the scenario is simulated end-to-end
- Live APC automation running inside FlexxCore — APC correction logic is modeled externally for deterministic testing
- Credentials, tokens, secrets, or proprietary configuration files

---

## Supporting documents

Documentation for part families, run configs, APC rules, and device setup is maintained in this repo rather than uploaded to FlexxControl. This keeps configuration decisions version-controlled and auditable alongside the test code.

---

## APC behavior

APC correction logic is modeled externally using test data and pytest. This provides deterministic, reproducible coverage independent of the runtime state of the local FlexxCore instance. The model documents the intended correction rules — bounded offset corrections evaluated against bore diameter tolerance zones — without depending on live automation in the FlexxCore runtime.

---

## Local environment equipment definition

The local environment exposes a generic Flexxbotics workcell/PLC equipment definition. The device transformer type is `work_cell`. This is the equipment definition created during FlexxEdge device setup for the `PPW-CELL-01` device.

---

## Product model observed

```
WorkCell → Run Config → Device → Analog Variables → API verification
```

The FlexxCore API exposes these as distinct resource types: `workCell`, `devices`, `equipment`, `variables`, and `runRecords`.

---

## Safety boundaries

No write, patch, delete, or command endpoints are used in tests or automation scripts unless explicitly documented. Device command, IO, license, user, and container-restart endpoints are hardcoded as excluded from all probes and scripts.

The `--allow-harmless-writes` mode in the capability probe is the only exception, and it is limited strictly to RunRecord data endpoints.
