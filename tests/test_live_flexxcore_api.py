import os

import pytest

from scripts.flexxcore_client import FlexxCoreClient


pytestmark = pytest.mark.live


def _live_enabled() -> bool:
    return os.getenv("RUN_LIVE_FLEXXCORE_TESTS", "false").lower() == "true"


@pytest.fixture
def client():
    if not _live_enabled():
        pytest.skip("Set RUN_LIVE_FLEXXCORE_TESTS=true to run live local FlexxCore tests.")
    return FlexxCoreClient.from_env()


def test_live_workcell_identity(client):
    workcell = client.workcell()
    assert workcell["name"] == os.getenv("EXPECTED_WORKCELL_NAME", "01_WC_AJC")


def test_live_pequod_device_exists(client):
    devices = client.devices()
    ppw = next((device for device in devices if device["name"] == "PPW-CELL-01"), None)
    assert ppw is not None
    assert ppw["primaryDevice"] is True
    assert ppw["transformer"] == "work_cell"


def test_live_equipment_definition_exists(client):
    equipment = client.equipment()
    assert any(
        item.get("manufacturer") == "Flexxbotics"
        and item.get("machineModel") == "Flexxbotics"
        and item.get("controller") == "Flexxbotics"
        for item in equipment
    )


def test_live_run_records_endpoint_reachable(client):
    run_records = client.run_records()
    assert isinstance(run_records, list)
