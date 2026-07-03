# APC Test Scenario

## Purpose

This project models APC-style inspection-to-offset logic for the WWB-204 White Whale Bearing Housing.

The local app allows analog variables for bore diameter, CNC tool offset, APC max correction, and cycle time target. APC correction behavior is modeled externally for deterministic testing.

## Part specification

| Field | Value |
|---|---:|
| Nominal bore diameter | 25.000 mm |
| Lower tolerance | 24.990 mm |
| Upper tolerance | 25.010 mm |
| Warning high | >= 25.006 mm |
| Warning low | <= 24.994 mm |
| Hard stop high | > 25.012 mm |
| Hard stop low | < 24.988 mm |
| Max automatic correction | 0.003 mm |

## Intended correction behavior

| Measurement | Result | Intended behavior |
|---:|---|---|
| 25.002 | Pass | No correction |
| 25.008 | Pass / high drift | Recommend small negative offset |
| 24.992 | Pass / low drift | Recommend small positive offset |
| 25.013 | Fail / hard high | Stop and escalate |
| 24.987 | Fail / hard low | Stop and escalate |

## Safety rule

Never apply a correction greater than `0.003 mm` automatically.

If a correction exceeds the bound, stop and escalate for engineering review.
