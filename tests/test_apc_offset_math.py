import json
from pathlib import Path

from scripts.apc_logic import evaluate_bore_measurement


def test_apc_measurement_examples_match_expected_actions():
    data = json.loads(Path("test-data/inspection-measurements.json").read_text())
    for row in data["measurements"]:
        result = evaluate_bore_measurement(row["bore_mm"])
        assert result["result"] == row["expected_result"]
        assert result["action"] == row["expected_action"]


def test_apc_correction_is_bounded_for_high_drift():
    result = evaluate_bore_measurement(25.010)
    assert result["action"] == "RECOMMEND_NEGATIVE_OFFSET"
    assert result["recommended_offset_mm"] >= -0.003


def test_apc_correction_is_bounded_for_low_drift():
    result = evaluate_bore_measurement(24.990)
    assert result["action"] == "RECOMMEND_POSITIVE_OFFSET"
    assert result["recommended_offset_mm"] <= 0.003


def test_hard_high_stops_instead_of_correcting():
    result = evaluate_bore_measurement(25.013)
    assert result["action"] == "STOP_ESCALATE"
    assert result["recommended_offset_mm"] == 0.0


def test_hard_low_stops_instead_of_correcting():
    result = evaluate_bore_measurement(24.987)
    assert result["action"] == "STOP_ESCALATE"
    assert result["recommended_offset_mm"] == 0.0
