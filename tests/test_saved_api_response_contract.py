import json
from pathlib import Path


def load_json(name: str):
    return json.loads(Path("test-data", name).read_text())


def test_saved_workcell_response_matches_expected_runtime_identity():
    workcell = load_json("api-workcell-response.json")
    assert workcell["id"] == "69f3c3d82daee68f6db6a667"
    assert workcell["name"] == "01_WC_AJC"
    assert workcell["timezone"] == "America/New_York"
    assert workcell["defaultPollingInterval"] == 2000


def test_saved_device_response_contains_pequod_primary_device():
    devices = load_json("api-devices-response.json")
    ppw = next(device for device in devices if device["name"] == "PPW-CELL-01")
    assert ppw["primaryDevice"] is True
    assert ppw["transformer"] == "work_cell"
    assert ppw["transformerClass"] == "WorkCell"
    assert ppw["manufacturer"] == "Flexxbotics"
    assert ppw["machineModel"] == "Flexxbotics"
    assert ppw["controller"] == "Flexxbotics"
    assert ppw["workCellId"] == "69f3c3d82daee68f6db6a667"


def test_saved_equipment_response_explains_dropdown_values():
    equipment = load_json("api-equipment-response.json")
    assert len(equipment) == 1
    item = equipment[0]
    assert item["transformer"] == "work_cell"
    assert item["manufacturer"] == "Flexxbotics"
    assert item["machineModel"] == "Flexxbotics"
    assert item["controller"] == "Flexxbotics"
    assert item["type"] == "PLC"


def test_saved_run_records_response_is_empty_before_live_run():
    run_records = load_json("api-runrecords-response.json")
    assert run_records == []
