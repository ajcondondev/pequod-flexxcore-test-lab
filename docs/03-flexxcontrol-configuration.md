# FlexxControl Configuration

## Part family

The part family was imported through FlexxControl → Parts.

```text
White Whale Bearing Housings
```

Imported part rows:

| SKU / Name | Part Number | Revision | Material | Customer |
|---|---|---|---|---|
| WWB-204 White Whale Bearing Housing | WWB-204 | A | 316 stainless steel | Pequod Precision Works |
| WWB-205 White Whale Bearing Housing | WWB-205 | A | 316 stainless steel | Pequod Precision Works |
| WWB-206 White Whale Bearing Housing | WWB-206 | A | 316 stainless steel | Pequod Precision Works |

## Run config

The run config was created in FlexxControl → Run Configs.

| Field | Value |
|---|---|
| Job Name | `RC-WWB-204-SS316` |
| Part Family | `White Whale Bearing Housings` |
| Status | Active |
| Workcell | `01_WC_AJC` |

## Analog variables configured

The run config shows these analog variables:

| Display Name | Program Name | Machine Name | Device | Unit | Nominal | Lower Tolerance | Upper Tolerance |
|---|---|---|---|---|---:|---:|---:|
| Main Bearing Bore Diameter | `bore_diameter_mm` | `latest_bore_measurement_mm` | `PPW-CELL-01` | mm | 25 | -0.01 | 0.01 |
| CNC Tool Offset | `cnc_tool_offset_mm` | `cnc_tool_offset_mm` | `PPW-CELL-01` | mm | 0 | -0.003 | 0.003 |
| APC Max Correction | `apc_max_correction_mm` | `apc_max_correction_mm` | `PPW-CELL-01` | mm | 0.003 | 0 | 0 |
| Cycle Time Target | `target_cycle_time_ms` | `target_cycle_time_ms` | `PPW-CELL-01` | ms | 90000 | -10000 | 10000 |

## Supporting documents

Supporting documents — inspection plans, setup notes, APC rules — are maintained in this repo rather than uploaded into FlexxControl.
