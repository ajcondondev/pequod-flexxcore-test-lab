from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ApcSpec:
    nominal_mm: float = 25.000
    lower_tolerance_mm: float = 24.990
    upper_tolerance_mm: float = 25.010
    warning_high_mm: float = 25.006
    warning_low_mm: float = 24.994
    hard_stop_high_mm: float = 25.012
    hard_stop_low_mm: float = 24.988
    max_auto_correction_mm: float = 0.003


def evaluate_bore_measurement(measurement_mm: float, spec: ApcSpec = ApcSpec()) -> dict:
    """Evaluate a bore measurement and recommend bounded APC-style action.

    This is an external model of the intended Pequod APC behavior.
    It does not write to the FlexxCore runtime.
    """
    if measurement_mm > spec.hard_stop_high_mm:
        return {
            "result": "FAIL_HIGH",
            "action": "STOP_ESCALATE",
            "recommended_offset_mm": 0.0,
            "reason": "Measurement exceeded hard high stop.",
        }

    if measurement_mm < spec.hard_stop_low_mm:
        return {
            "result": "FAIL_LOW",
            "action": "STOP_ESCALATE",
            "recommended_offset_mm": 0.0,
            "reason": "Measurement exceeded hard low stop.",
        }

    if measurement_mm >= spec.warning_high_mm:
        correction = max(spec.nominal_mm - measurement_mm, -spec.max_auto_correction_mm)
        return {
            "result": "PASS_DRIFT_HIGH",
            "action": "RECOMMEND_NEGATIVE_OFFSET",
            "recommended_offset_mm": correction,
            "reason": "Measurement is in tolerance but drifting high.",
        }

    if measurement_mm <= spec.warning_low_mm:
        correction = min(spec.nominal_mm - measurement_mm, spec.max_auto_correction_mm)
        return {
            "result": "PASS_DRIFT_LOW",
            "action": "RECOMMEND_POSITIVE_OFFSET",
            "recommended_offset_mm": correction,
            "reason": "Measurement is in tolerance but drifting low.",
        }

    if spec.lower_tolerance_mm <= measurement_mm <= spec.upper_tolerance_mm:
        return {
            "result": "PASS",
            "action": "NO_CORRECTION",
            "recommended_offset_mm": 0.0,
            "reason": "Measurement is in nominal acceptable range.",
        }

    return {
        "result": "FAIL_OUT_OF_TOLERANCE",
        "action": "STOP_ESCALATE",
        "recommended_offset_mm": 0.0,
        "reason": "Measurement is outside tolerance.",
    }
