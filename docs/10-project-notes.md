# Project Notes

## What this lab demonstrates

The local Flexxbotics Basic Package separates concerns into three distinct layers:

- **FlexxControl** — configuration (parts, run configs, devices, variables)
- **FlexxEdge** — operator/workcell view and device management
- **FlexxCore API** — runtime object inspection (WorkCell, Device, Equipment, Run Records)

This project exercises all three layers against a fictional but realistic manufacturing scenario and verifies runtime state through the API.

## Why `01_WC_AJC` remains the workcell name

The API confirmed that `01_WC_AJC` is the WorkCell object's `name` field in the local runtime. Attempts to change the workcell name did not persist into FlexxEdge. Rather than fighting the product, `01_WC_AJC` is treated as the immutable local runtime ID and mapped to the Pequod business workcell name `PPW-CELL-01 — White Whale Bearing Cell`.

## APC modeling decision

The local environment allows analog variables (bore diameter, tool offset, correction bounds, cycle time) to be configured in a run config. APC correction behavior is modeled externally using test data and pytest logic. This provides deterministic, reproducible coverage and documents the intended correction rules independently of the FlexxCore runtime state.

## Supporting documents

Supporting documentation is stored in this repo rather than uploaded to FlexxControl. This keeps configuration decisions version-controlled alongside the test code.

## Product model observed

```
WorkCell → Run Config → Device → Analog Variables → API verification
```

The FlexxCore API exposes these as distinct resource types: `workCell`, `devices`, `equipment`, `variables`, and `runRecords`.
