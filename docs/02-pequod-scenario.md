# Pequod Precision Works Scenario

## Company

**Pequod Precision Works** is a fictional Plymouth, Massachusetts precision manufacturer producing high-tolerance machined components for marine robotics, offshore inspection systems, aerospace fixtures, and defense-style applications.

## Site

```text
Plymouth Advanced Manufacturing Yard
Plymouth, MA
```

## Workcell

| Field | Value |
|---|---|
| Local Flexxbotics workcell | `01_WC_AJC` |
| Mapped business cell | `PPW-CELL-01 — White Whale Bearing Cell` |
| Primary device | `PPW-CELL-01` |
| Device type | PLC |
| Transformer | `work_cell` |

## Production use case

The cell represents a robot-loaded CNC machining workflow with in-line inspection and APC-style correction.

Intended flow:

1. Verify safety interlocks are clear.
2. Robot picks raw 316 stainless steel blank from infeed.
3. Robot loads blank into CNC.
4. CNC runs WWB-204 machining program.
5. Robot unloads machined part.
6. Robot presents part to CMM/probe station.
7. Inspection station measures main bearing bore diameter.
8. Passing part routes to outfeed.
9. Failed part routes to rework.
10. If measurements drift, apply bounded CNC tool offset correction.
11. Record audit event linking work order, part, measurement, correction, and result.

## Device naming model

| Device | Meaning |
|---|---|
| `PPW-CELL-01` | Primary generic workcell/PLC-style device currently configured |
| `PPW-CNC-01` | Planned CNC machining center in scenario documentation |
| `PPW-CMM-01` | Planned CMM/probe station in scenario documentation |
| `PPW-ROBOT-01` | Planned robot loader/unloader in scenario documentation |
| `PPW-SAFE-01` | Planned safety interlock simulator in scenario documentation |

The Basic Package exposed only one Flexxbotics equipment definition, so the current live configuration uses `PPW-CELL-01` as the primary generic workcell-level device.
