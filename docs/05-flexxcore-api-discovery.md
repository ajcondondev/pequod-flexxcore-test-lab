# FlexxCore API Discovery

## API URL

```text
http://flexxcore.app.local:7081/api
```

## WorkCell discovery

`GET /api/v2e/workCell/` returned:

```json
{
  "_class": "com.example.beans.WorkCell",
  "autoRecoveryEnabled": true,
  "created": "2026-04-30T21:05:48.950Z",
  "currentRunRecordId": "",
  "defaultPollingInterval": 2000,
  "id": "69f3c3d82daee68f6db6a667",
  "lastBeaconMillis": 0,
  "modified": "2026-05-01T21:33:40.615Z",
  "name": "01_WC_AJC",
  "reportingInterval": 5000,
  "roiStartDate": "",
  "runRecordIds": [],
  "selectedJobId": "",
  "selectedRevision": "",
  "serialNumber": "",
  "status": "",
  "timezone": "America/New_York",
  "touched": true
}
```

## Key WorkCell fields

| Field | Value |
|---|---|
| WorkCell ID | `69f3c3d82daee68f6db6a667` |
| WorkCell name | `01_WC_AJC` |
| Timezone | `America/New_York` |
| Auto Recovery | `true` |
| Default Polling Interval | `2000` |
| Reporting Interval | `5000` |
| Status | empty string |

## Device discovery

`GET /api/v2e/devices` confirmed `PPW-CELL-01` exists and is attached to the WorkCell.

## Equipment discovery

`GET /api/v2e/equipment` confirmed the Basic Package exposes one Flexxbotics PLC/workcell equipment definition.

## WorkCell status

`GET /api/v2e/workCell/status` returned HTTP 200.

The WorkCell object's `status` field was empty at discovery time, which makes sense because no live production run was executing.

## Run records

`GET /api/v2e/runRecords/` returned HTTP 200 with:

```json
[]
```

Interpretation: the endpoint is reachable, but no production run records exist yet. This is expected because the Pequod setup includes configuration and device setup but no executed production run.
