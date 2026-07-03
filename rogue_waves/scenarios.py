"""
Rogue Waves Phase 1 simulation scenarios.

Each scenario is a pure function: it receives an empty SimRun, populates
it with events, sets the outcome, and returns it. No network calls, no
FlexxCore writes. The APC correction math is delegated to scripts.apc_logic.

Manufacturing workflow modelled (White Whale Bearing Housing, WWB-204):
  1. robot_pick          — robot picks raw part from infeed fixture
  2. robot_load_cnc      — robot loads part into CNC chuck
  3. cnc_cycle_start     — CNC bore operation begins
  4. cnc_cycle_complete  — CNC bore operation complete
  5. robot_unload_cnc    — robot removes part from CNC
  6. robot_load_cmm      — robot loads part into CMM fixture
  7. cmm_inspection      — CMM measures bore diameter
  8. robot_unload_cmm    — robot removes part from CMM
  9. apc_evaluation      — APC evaluates measurement against spec
  10. part disposition   — pass → outfeed, fail → quarantine
"""

from __future__ import annotations

from datetime import datetime, timezone

from rogue_waves.models import EventLevel, SimRun
from scripts.apc_logic import ApcSpec, evaluate_bore_measurement

_SPEC = ApcSpec()
_PART_SERIAL_PREFIX = "WWB-204-SIM"


def new_run(scenario: str) -> SimRun:
    """Create a blank SimRun pre-populated with Pequod cell identifiers."""
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y%m%d-%H%M%S")
    return SimRun(
        scenario=scenario,
        run_id=f"SIM-PPW-ROGUEWAVE-{ts}-{scenario}",
        workcell="01_WC_AJC",
        device="PPW-CELL-01",
        run_config="RC-WWB-204-SS316",
        part="WWB-204",
        started_at=now.isoformat(),
    )


# ---------------------------------------------------------------------------
# Scenario 1: happy_path
# ---------------------------------------------------------------------------

def run_happy_path(sim_run: SimRun) -> SimRun:
    """
    Nominal production cycle. Bore diameter is on-target. APC recommends
    no correction. Part routes to outfeed without incident.
    """
    serial = f"{_PART_SERIAL_PREFIX}-001"
    bore_mm = 25.002

    sim_run.add_event(
        "cycle_start", EventLevel.INFO,
        f"Cycle started — part {serial}, run config {sim_run.run_config}",
        {"serial": serial, "run_config": sim_run.run_config},
    )
    sim_run.add_event(
        "robot_pick", EventLevel.INFO,
        f"Robot picked {serial} from infeed fixture",
        {"serial": serial},
    )
    sim_run.add_event(
        "robot_load_cnc", EventLevel.INFO,
        "Robot loaded part into CNC chuck",
        {"serial": serial},
    )
    sim_run.add_event(
        "cnc_cycle_start", EventLevel.INFO,
        "CNC bore operation started",
        {"serial": serial, "operation": "bore_25mm"},
    )
    sim_run.add_event(
        "cnc_cycle_complete", EventLevel.INFO,
        "CNC bore operation complete — nominal cycle time",
        {"serial": serial, "cycle_time_ms": 91200},
    )
    sim_run.add_event(
        "robot_unload_cnc", EventLevel.INFO,
        "Robot unloaded part from CNC",
        {"serial": serial},
    )
    sim_run.add_event(
        "robot_load_cmm", EventLevel.INFO,
        "Robot loaded part into CMM fixture",
        {"serial": serial},
    )
    sim_run.add_event(
        "cmm_inspection_start", EventLevel.INFO,
        "CMM bore inspection started",
        {"serial": serial},
    )

    apc = evaluate_bore_measurement(bore_mm, _SPEC)
    sim_run.add_event(
        "cmm_inspection_complete", EventLevel.INFO,
        f"CMM bore measurement: {bore_mm}mm — {apc['result']}",
        {"serial": serial, "bore_mm": bore_mm, "apc_result": apc["result"]},
    )
    sim_run.add_event(
        "robot_unload_cmm", EventLevel.INFO,
        "Robot unloaded part from CMM",
        {"serial": serial},
    )
    sim_run.add_event(
        "apc_evaluation", EventLevel.INFO,
        f"APC: {apc['result']} — {apc['reason']} No correction needed.",
        {
            "serial": serial,
            "bore_mm": bore_mm,
            "apc_result": apc["result"],
            "correction_mm": apc["recommended_offset_mm"],
            "clamped": False,
        },
    )
    sim_run.add_event(
        "part_pass", EventLevel.PASS,
        f"Part {serial} passed inspection — routed to outfeed",
        {"serial": serial, "bore_mm": bore_mm},
    )
    sim_run.add_event(
        "cycle_complete", EventLevel.INFO,
        "Cycle complete",
        {"serial": serial},
    )

    sim_run.finish("completed")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 2: drift_high
# ---------------------------------------------------------------------------

def run_drift_high(sim_run: SimRun) -> SimRun:
    """
    Bore diameter drifts into the high warning zone (25.008mm).
    APC recommends a negative offset; the raw correction (-0.008mm) is
    clamped to the max auto-correction limit (-0.003mm). Part passes.
    """
    serial = f"{_PART_SERIAL_PREFIX}-002"
    bore_mm = 25.008

    sim_run.add_event(
        "cycle_start", EventLevel.INFO,
        f"Cycle started — part {serial}",
        {"serial": serial, "run_config": sim_run.run_config},
    )
    sim_run.add_event("robot_pick", EventLevel.INFO, f"Robot picked {serial} from infeed",
                      {"serial": serial})
    sim_run.add_event("robot_load_cnc", EventLevel.INFO, "Robot loaded part into CNC chuck",
                      {"serial": serial})
    sim_run.add_event("cnc_cycle_start", EventLevel.INFO, "CNC bore operation started",
                      {"serial": serial, "operation": "bore_25mm"})
    sim_run.add_event("cnc_cycle_complete", EventLevel.INFO,
                      "CNC bore operation complete",
                      {"serial": serial, "cycle_time_ms": 90800})
    sim_run.add_event("robot_unload_cnc", EventLevel.INFO, "Robot unloaded part from CNC",
                      {"serial": serial})
    sim_run.add_event("robot_load_cmm", EventLevel.INFO, "Robot loaded part into CMM fixture",
                      {"serial": serial})
    sim_run.add_event("cmm_inspection_start", EventLevel.INFO, "CMM bore inspection started",
                      {"serial": serial})

    apc = evaluate_bore_measurement(bore_mm, _SPEC)
    raw_offset = _SPEC.nominal_mm - bore_mm  # -0.008
    correction = apc["recommended_offset_mm"]  # -0.003 (clamped)
    clamped = abs(raw_offset) > abs(correction)

    sim_run.add_event(
        "cmm_inspection_complete", EventLevel.WARN,
        f"CMM bore measurement: {bore_mm}mm — drifting high (warning zone)",
        {"serial": serial, "bore_mm": bore_mm, "apc_result": apc["result"],
         "warning_high_mm": _SPEC.warning_high_mm},
    )
    sim_run.add_event("robot_unload_cmm", EventLevel.INFO, "Robot unloaded part from CMM",
                      {"serial": serial})
    sim_run.add_event(
        "apc_evaluation", EventLevel.WARN,
        f"APC: {apc['result']} — raw offset {raw_offset:.3f}mm clamped to {correction:.3f}mm",
        {
            "serial": serial,
            "bore_mm": bore_mm,
            "apc_result": apc["result"],
            "raw_offset_mm": round(raw_offset, 4),
            "correction_mm": correction,
            "clamped": clamped,
            "max_auto_correction_mm": _SPEC.max_auto_correction_mm,
        },
    )
    sim_run.add_event(
        "apc_correction", EventLevel.WARN,
        f"APC correction applied: {correction:.3f}mm (clamped from raw {raw_offset:.3f}mm)",
        {"serial": serial, "correction_mm": correction, "clamped": clamped},
    )
    sim_run.add_event(
        "part_pass", EventLevel.PASS,
        f"Part {serial} passed inspection — routed to outfeed with correction flag",
        {"serial": serial, "bore_mm": bore_mm},
    )
    sim_run.add_event("cycle_complete", EventLevel.INFO, "Cycle complete with APC correction",
                      {"serial": serial})

    sim_run.finish("completed")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 3: robot_failed_pick
# ---------------------------------------------------------------------------

def run_robot_failed_pick(sim_run: SimRun) -> SimRun:
    """
    Robot fails to pick part from infeed fixture — grip sensor fault or
    empty fixture. Cycle aborts immediately at the pick stage.
    """
    serial = f"{_PART_SERIAL_PREFIX}-003"

    sim_run.add_event(
        "cycle_start", EventLevel.INFO,
        f"Cycle started — part {serial}",
        {"serial": serial, "run_config": sim_run.run_config},
    )
    sim_run.add_event(
        "robot_pick", EventLevel.FAULT,
        f"Robot failed to pick {serial}: grip sensor fault or fixture empty",
        {"serial": serial, "fault_code": "ROBOT_PICK_FAIL",
         "sensor": "grip_confirmed"},
    )
    sim_run.add_event(
        "fault", EventLevel.FAULT,
        "Cell paused — robot pick failure requires operator intervention",
        {"fault_code": "ROBOT_PICK_FAIL", "stage": "robot_pick"},
    )
    sim_run.add_event(
        "cycle_aborted", EventLevel.FAULT,
        "Cycle aborted at stage: robot_pick",
        {"serial": serial, "abort_reason": "robot_pick_failure"},
    )

    sim_run.finish("faulted")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 4: cnc_spindle_alarm
# ---------------------------------------------------------------------------

def run_cnc_spindle_alarm(sim_run: SimRun) -> SimRun:
    """
    CNC spindle alarm fires mid-bore operation. Robot emergency-unloads the
    part. Part is quarantined — it was machined under a fault condition and
    cannot be passed to CMM without engineer sign-off.
    """
    serial = f"{_PART_SERIAL_PREFIX}-004"

    sim_run.add_event("cycle_start", EventLevel.INFO,
                      f"Cycle started — part {serial}",
                      {"serial": serial, "run_config": sim_run.run_config})
    sim_run.add_event("robot_pick", EventLevel.INFO,
                      f"Robot picked {serial} from infeed", {"serial": serial})
    sim_run.add_event("robot_load_cnc", EventLevel.INFO,
                      "Robot loaded part into CNC chuck", {"serial": serial})
    sim_run.add_event("cnc_cycle_start", EventLevel.INFO,
                      "CNC bore operation started",
                      {"serial": serial, "operation": "bore_25mm"})
    sim_run.add_event(
        "alarm", EventLevel.FAULT,
        "CNC spindle alarm: axis fault detected mid-bore operation",
        {"serial": serial, "fault_code": "CNC_SPINDLE_ALARM",
         "alarm_id": "A0031", "stage": "bore_in_progress"},
    )
    sim_run.add_event(
        "robot_unload_cnc", EventLevel.INFO,
        "Robot emergency-unloaded part from CNC after spindle alarm",
        {"serial": serial, "emergency_unload": True},
    )
    sim_run.add_event(
        "part_quarantine", EventLevel.FAIL,
        f"Part {serial} quarantined — machined under fault condition, bore dimension unknown",
        {"serial": serial, "quarantine_reason": "cnc_spindle_alarm_mid_bore"},
    )
    sim_run.add_event(
        "cycle_aborted", EventLevel.FAULT,
        "Cycle aborted: CNC spindle alarm",
        {"serial": serial, "abort_reason": "cnc_spindle_alarm"},
    )

    sim_run.finish("faulted")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 5: cmm_offline
# ---------------------------------------------------------------------------

def run_cmm_offline(sim_run: SimRun) -> SimRun:
    """
    CNC cycle completes normally, but the CMM station is offline when the
    robot attempts to hand off the part. Part cannot be inspected. Cell
    quarantines the part and aborts the cycle.
    """
    serial = f"{_PART_SERIAL_PREFIX}-005"

    sim_run.add_event("cycle_start", EventLevel.INFO,
                      f"Cycle started — part {serial}",
                      {"serial": serial, "run_config": sim_run.run_config})
    sim_run.add_event("robot_pick", EventLevel.INFO,
                      f"Robot picked {serial} from infeed", {"serial": serial})
    sim_run.add_event("robot_load_cnc", EventLevel.INFO,
                      "Robot loaded part into CNC chuck", {"serial": serial})
    sim_run.add_event("cnc_cycle_start", EventLevel.INFO,
                      "CNC bore operation started",
                      {"serial": serial, "operation": "bore_25mm"})
    sim_run.add_event("cnc_cycle_complete", EventLevel.INFO,
                      "CNC bore operation complete",
                      {"serial": serial, "cycle_time_ms": 90500})
    sim_run.add_event("robot_unload_cnc", EventLevel.INFO,
                      "Robot unloaded part from CNC", {"serial": serial})
    sim_run.add_event(
        "cmm_offline", EventLevel.FAULT,
        "CMM offline: device not responding at handoff — inspection not possible",
        {"serial": serial, "fault_code": "CMM_DEVICE_OFFLINE",
         "device": "cmm_station_01"},
    )
    sim_run.add_event(
        "part_quarantine", EventLevel.FAIL,
        f"Part {serial} quarantined — bore dimension unverified (CMM unavailable)",
        {"serial": serial, "quarantine_reason": "cmm_offline_no_inspection"},
    )
    sim_run.add_event(
        "cycle_aborted", EventLevel.FAULT,
        "Cycle aborted: CMM offline at inspection stage",
        {"serial": serial, "abort_reason": "cmm_offline"},
    )

    sim_run.finish("faulted")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 6: door_interlock_open
# ---------------------------------------------------------------------------

def run_door_interlock_open(sim_run: SimRun) -> SimRun:
    """
    Safety door interlock is opened while the robot is in motion loading
    the part into the CNC. Emergency stop is triggered immediately.
    All motion halts. Part disposition is unknown — cell must be inspected
    before restart.
    """
    serial = f"{_PART_SERIAL_PREFIX}-006"

    sim_run.add_event("cycle_start", EventLevel.INFO,
                      f"Cycle started — part {serial}",
                      {"serial": serial, "run_config": sim_run.run_config})
    sim_run.add_event("robot_pick", EventLevel.INFO,
                      f"Robot picked {serial} from infeed", {"serial": serial})
    sim_run.add_event(
        "door_interlock_open", EventLevel.FAULT,
        "Safety door interlock opened during robot motion (CNC load phase)",
        {"serial": serial, "fault_code": "DOOR_INTERLOCK_OPEN",
         "interlock_id": "door_01", "robot_stage": "cnc_load_in_progress"},
    )
    sim_run.add_event(
        "emergency_stop", EventLevel.FAULT,
        "Cell emergency stop triggered — all motion halted immediately",
        {"fault_code": "ESTOP_DOOR_INTERLOCK",
         "reason": "safety_door_opened_during_motion"},
    )
    sim_run.add_event(
        "part_quarantine", EventLevel.FAIL,
        f"Part {serial} quarantined — location and state unknown after E-stop",
        {"serial": serial,
         "quarantine_reason": "estop_part_disposition_unknown"},
    )
    sim_run.add_event(
        "cycle_aborted", EventLevel.FAULT,
        "Cycle aborted: safety door interlock E-stop",
        {"serial": serial, "abort_reason": "door_interlock_estop"},
    )

    sim_run.finish("faulted")
    return sim_run


# ---------------------------------------------------------------------------
# Scenario 7: apc_overcorrection
# ---------------------------------------------------------------------------

def run_apc_overcorrection(sim_run: SimRun) -> SimRun:
    """
    Bore measures 25.011mm — well into the warning zone and within 0.001mm
    of the hard stop (25.012mm). The raw APC correction would be -0.011mm,
    which significantly exceeds the max auto-correction limit of ±0.003mm.
    Correction is clamped. An escalation event is generated. Part is within
    tolerance and passes, but the process engineer flag is raised.
    """
    serial = f"{_PART_SERIAL_PREFIX}-007"
    bore_mm = 25.011

    sim_run.add_event("cycle_start", EventLevel.INFO,
                      f"Cycle started — part {serial}",
                      {"serial": serial, "run_config": sim_run.run_config})
    sim_run.add_event("robot_pick", EventLevel.INFO,
                      f"Robot picked {serial} from infeed", {"serial": serial})
    sim_run.add_event("robot_load_cnc", EventLevel.INFO,
                      "Robot loaded part into CNC chuck", {"serial": serial})
    sim_run.add_event("cnc_cycle_start", EventLevel.INFO,
                      "CNC bore operation started",
                      {"serial": serial, "operation": "bore_25mm"})
    sim_run.add_event("cnc_cycle_complete", EventLevel.INFO,
                      "CNC bore operation complete",
                      {"serial": serial, "cycle_time_ms": 90200})
    sim_run.add_event("robot_unload_cnc", EventLevel.INFO,
                      "Robot unloaded part from CNC", {"serial": serial})
    sim_run.add_event("robot_load_cmm", EventLevel.INFO,
                      "Robot loaded part into CMM fixture", {"serial": serial})
    sim_run.add_event("cmm_inspection_start", EventLevel.INFO,
                      "CMM bore inspection started", {"serial": serial})

    apc = evaluate_bore_measurement(bore_mm, _SPEC)
    raw_offset = round(_SPEC.nominal_mm - bore_mm, 4)   # -0.011
    correction = apc["recommended_offset_mm"]            # -0.003 (clamped)
    clamp_delta = round(raw_offset - correction, 4)      # -0.008 lost to clamping

    sim_run.add_event(
        "cmm_inspection_complete", EventLevel.WARN,
        (
            f"CMM bore measurement: {bore_mm}mm — significantly high, "
            f"{round(_SPEC.hard_stop_high_mm - bore_mm, 3)}mm below hard stop "
            f"({_SPEC.hard_stop_high_mm}mm)"
        ),
        {"serial": serial, "bore_mm": bore_mm, "apc_result": apc["result"],
         "hard_stop_high_mm": _SPEC.hard_stop_high_mm,
         "margin_to_hard_stop_mm": round(_SPEC.hard_stop_high_mm - bore_mm, 4)},
    )
    sim_run.add_event("robot_unload_cmm", EventLevel.INFO,
                      "Robot unloaded part from CMM", {"serial": serial})
    sim_run.add_event(
        "apc_evaluation", EventLevel.WARN,
        (
            f"APC: {apc['result']} — raw offset {raw_offset:.3f}mm significantly "
            f"exceeds max auto-correction limit ±{_SPEC.max_auto_correction_mm:.3f}mm"
        ),
        {
            "serial": serial,
            "bore_mm": bore_mm,
            "apc_result": apc["result"],
            "raw_offset_mm": raw_offset,
            "correction_mm": correction,
            "clamped": True,
            "clamp_delta_mm": clamp_delta,
            "max_auto_correction_mm": _SPEC.max_auto_correction_mm,
        },
    )
    sim_run.add_event(
        "apc_correction_clamped", EventLevel.WARN,
        (
            f"APC correction clamped to {correction:.3f}mm "
            f"(raw {raw_offset:.3f}mm, delta {clamp_delta:.3f}mm lost to clamp). "
            "Process engineer review recommended."
        ),
        {
            "serial": serial,
            "correction_mm": correction,
            "raw_offset_mm": raw_offset,
            "clamp_delta_mm": clamp_delta,
        },
    )
    sim_run.add_event(
        "escalation", EventLevel.WARN,
        (
            "Escalation flagged: sustained high drift approaching hard stop boundary. "
            "Tool wear inspection recommended before next cycle."
        ),
        {
            "serial": serial,
            "bore_mm": bore_mm,
            "margin_to_hard_stop_mm": round(_SPEC.hard_stop_high_mm - bore_mm, 4),
        },
    )
    sim_run.add_event(
        "part_pass", EventLevel.PASS,
        f"Part {serial} passed inspection — within tolerance, routed to outfeed with escalation flag",
        {"serial": serial, "bore_mm": bore_mm},
    )
    sim_run.add_event(
        "cycle_complete", EventLevel.INFO,
        "Cycle complete with APC overcorrection escalation",
        {"serial": serial},
    )

    sim_run.finish("completed")
    return sim_run


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

ALL_SCENARIOS: dict[str, object] = {
    "happy_path":          run_happy_path,
    "drift_high":          run_drift_high,
    "robot_failed_pick":   run_robot_failed_pick,
    "cnc_spindle_alarm":   run_cnc_spindle_alarm,
    "cmm_offline":         run_cmm_offline,
    "door_interlock_open": run_door_interlock_open,
    "apc_overcorrection":  run_apc_overcorrection,
}
