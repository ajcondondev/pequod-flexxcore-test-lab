# Devices and Transformers

## Device created

A primary device was created from FlexxEdge → Devices & Transformers.

| Field | Value |
|---|---|
| Device Name | `PPW-CELL-01` |
| Manufacturer | Flexxbotics |
| Machine Model | Flexxbotics |
| Controller | Flexxbotics |
| Device Type | PLC |
| Primary Device | ON |
| Monitoring Enabled | ON |
| Polling Interval | 2000 ms |

## API-confirmed device response

`GET /api/v2e/devices` returned a device with:

```json
{
  "id": "69f519c39c004a2492dd411b",
  "name": "PPW-CELL-01",
  "primaryDevice": true,
  "transformer": "work_cell",
  "transformerClass": "WorkCell",
  "manufacturer": "Flexxbotics",
  "machineModel": "Flexxbotics",
  "controller": "Flexxbotics",
  "workCellId": "69f3c3d82daee68f6db6a667",
  "monitoringEnabled": true,
  "pollingInterval": 2000
}
```

## Equipment definition

`GET /api/v2e/equipment` returned one available equipment definition:

```json
{
  "id": "69f3c2d34f95f4841f593831",
  "transformer": "work_cell",
  "manufacturer": "Flexxbotics",
  "machineModel": "Flexxbotics",
  "controller": "Flexxbotics",
  "type": "PLC"
}
```

## Interpretation

The local Basic Package exposes a generic Flexxbotics PLC/workcell equipment definition using the `work_cell` transformer. That is why the Manufacturer, Machine Model, and Controller dropdowns only offered `Flexxbotics`.

For the Pequod lab, `PPW-CELL-01` represents the primary generic workcell-level device attached to the actual local workcell `01_WC_AJC`.
