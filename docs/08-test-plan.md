# Test Plan

## Scope

This test plan covers what can be safely tested in the local Flexxbotics Basic Package and what is modeled externally.

## API tests

| Test | Purpose |
|---|---|
| WorkCell endpoint returns 200 | Confirms FlexxCore API is reachable |
| WorkCell name is `01_WC_AJC` | Confirms local runtime workcell identity |
| WorkCell timezone is `America/New_York` | Confirms local configuration |
| Devices endpoint returns `PPW-CELL-01` | Confirms Pequod primary device exists |
| `PPW-CELL-01` is primary | Confirms correct device role |
| `PPW-CELL-01` uses `work_cell` transformer | Confirms expected generic workcell transformer |
| Equipment endpoint returns Flexxbotics definition | Confirms available Basic Package equipment |
| Run records endpoint returns 200 | Confirms run record API is reachable |
| Run records initially empty | Confirms no live run has been executed |

## APC logic tests

| Test | Input | Expected |
|---|---|---|
| Nominal measurement | 25.002 | Pass, no correction |
| High drift | 25.008 | Pass, recommend negative offset |
| Low drift | 24.992 | Pass, recommend positive offset |
| Hard high | 25.013 | Fail, stop/escalate |
| Hard low | 24.987 | Fail, stop/escalate |
| Correction exceeds bound | any correction > 0.003 | Do not auto-apply |

## Out of scope

- real robot motion
- real CNC communication
- real CMM/probe communication
- file upload features (supporting documents are maintained in this repo)
- live APC automation inside FlexxCore (modeled externally for deterministic testing)
