# Local App Setup

## Purpose

This document records the local Flexxbotics Basic Package setup used for the Pequod FlexxCore Test Lab.

## Local URLs

| App | URL | Purpose |
|---|---|---|
| FlexxEdge | `https://flexxedge.app.local` | Operator / technician workcell HMI |
| FlexxControl | `https://flexxcontrol.app.local` | Workcell, part, run config, and configuration UI |
| FlexxCore API | `http://flexxcore.app.local:7081/api` | API explorer and runtime test/debug interface |

## Important distinction

| Layer | Role |
|---|---|
| FlexxControl | Configure the setup |
| FlexxEdge | Run/view the local workcell |
| FlexxCore API | Inspect and test runtime objects |

## Current setup

| Item | Value |
|---|---|
| Actual local workcell | `01_WC_AJC` |
| Business mapped cell | `PPW-CELL-01 — White Whale Bearing Cell` |
| Company | Pequod Precision Works |
| Site | Plymouth Advanced Manufacturing Yard |
| Location | Plymouth, MA |

## Why `01_WC_AJC` remains visible

The local app appears to treat `01_WC_AJC` as the runtime WorkCell name. Attempts to change the workcell name did not persist into FlexxEdge. The API later confirmed that the WorkCell object's `name` field is `01_WC_AJC`.

For this project, `01_WC_AJC` is intentionally mapped to the Pequod business workcell `PPW-CELL-01 — White Whale Bearing Cell`.
