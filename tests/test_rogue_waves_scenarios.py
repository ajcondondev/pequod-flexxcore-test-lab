"""
Unit tests for Rogue Waves Phase 1 scenarios.

Groups:
  1. Event ordering — seq numbering, first/last event types
  2. Safety gating — no progression events or PASS after a FAULT
  3. APC correction bounds — any correction_mm in event data is within ±0.003mm
  4. Failure behavior — faulted outcomes end with cycle_aborted; completed do not
  5. Coverage — all 7 scenarios are reachable and produce valid outcomes
"""

import pytest

from rogue_waves.models import EventLevel, SimRun
from rogue_waves.scenarios import (
    ALL_SCENARIOS,
    new_run,
    run_apc_overcorrection,
    run_cnc_spindle_alarm,
    run_cmm_offline,
    run_door_interlock_open,
    run_drift_high,
    run_happy_path,
    run_robot_failed_pick,
)
from scripts.apc_logic import ApcSpec

_SPEC = ApcSpec()

# Machine-progression event types that must not restart after a FAULT.
_PROGRESSION_TYPES = frozenset({
    "robot_pick",
    "robot_load_cnc",
    "cnc_cycle_start",
    "robot_load_cmm",
    "cmm_inspection_start",
})


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(params=list(ALL_SCENARIOS.keys()))
def any_run(request) -> SimRun:
    name = request.param
    fn = ALL_SCENARIOS[name]
    return fn(new_run(name))


@pytest.fixture
def happy() -> SimRun:
    return run_happy_path(new_run("happy_path"))


@pytest.fixture
def drift() -> SimRun:
    return run_drift_high(new_run("drift_high"))


@pytest.fixture
def robot_fail() -> SimRun:
    return run_robot_failed_pick(new_run("robot_failed_pick"))


@pytest.fixture
def cnc_alarm() -> SimRun:
    return run_cnc_spindle_alarm(new_run("cnc_spindle_alarm"))


@pytest.fixture
def cmm_off() -> SimRun:
    return run_cmm_offline(new_run("cmm_offline"))


@pytest.fixture
def door() -> SimRun:
    return run_door_interlock_open(new_run("door_interlock_open"))


@pytest.fixture
def overcorrect() -> SimRun:
    return run_apc_overcorrection(new_run("apc_overcorrection"))


# ---------------------------------------------------------------------------
# 1. Event ordering
# ---------------------------------------------------------------------------

def test_seq_starts_at_zero(any_run):
    assert any_run.events[0].seq == 0, (
        f"[{any_run.scenario}] first event seq should be 0, got {any_run.events[0].seq}"
    )


def test_seq_is_contiguous(any_run):
    for i, evt in enumerate(any_run.events):
        assert evt.seq == i, (
            f"[{any_run.scenario}] event at index {i} has seq {evt.seq}, expected {i}"
        )


def test_first_event_is_cycle_start(any_run):
    assert any_run.events[0].event_type == "cycle_start", (
        f"[{any_run.scenario}] first event should be cycle_start, "
        f"got {any_run.events[0].event_type}"
    )


def test_last_event_is_terminal(any_run):
    terminal = {"cycle_complete", "cycle_aborted"}
    last = any_run.events[-1].event_type
    assert last in terminal, (
        f"[{any_run.scenario}] last event should be terminal (cycle_complete or "
        f"cycle_aborted), got '{last}'"
    )


def test_at_least_three_events(any_run):
    assert len(any_run.events) >= 3, (
        f"[{any_run.scenario}] expected at least 3 events, got {len(any_run.events)}"
    )


def test_outcome_set(any_run):
    assert any_run.outcome in {"completed", "faulted"}, (
        f"[{any_run.scenario}] outcome must be 'completed' or 'faulted', "
        f"got '{any_run.outcome}'"
    )


def test_completed_at_set(any_run):
    assert any_run.completed_at is not None, (
        f"[{any_run.scenario}] completed_at should be set after finish()"
    )


def test_run_id_contains_scenario_name(any_run):
    assert any_run.scenario in any_run.run_id, (
        f"[{any_run.scenario}] run_id '{any_run.run_id}' should contain scenario name"
    )


def test_run_id_contains_sim_prefix(any_run):
    assert any_run.run_id.startswith("SIM-PPW-ROGUEWAVE-"), (
        f"[{any_run.scenario}] run_id should start with SIM-PPW-ROGUEWAVE-"
    )


# ---------------------------------------------------------------------------
# 2. Safety gating
# ---------------------------------------------------------------------------

def test_no_pass_event_after_fault(any_run):
    """Once a FAULT event appears, no PASS event should follow."""
    fault_seen = False
    for evt in any_run.events:
        if evt.level == EventLevel.FAULT:
            fault_seen = True
        if fault_seen and evt.level == EventLevel.PASS:
            pytest.fail(
                f"[{any_run.scenario}] PASS event (seq {evt.seq}: {evt.event_type}) "
                f"appears after a FAULT event"
            )


def test_no_progression_events_after_fault(any_run):
    """After a FAULT, no new machine-start events should fire."""
    fault_seen = False
    for evt in any_run.events:
        if evt.level == EventLevel.FAULT:
            fault_seen = True
            continue
        if fault_seen and evt.event_type in _PROGRESSION_TYPES and evt.level != EventLevel.FAULT:
            pytest.fail(
                f"[{any_run.scenario}] progression event '{evt.event_type}' "
                f"(seq {evt.seq}) appears after a FAULT event"
            )


def test_faulted_scenarios_have_no_part_pass(robot_fail, cnc_alarm, cmm_off, door):
    for run in (robot_fail, cnc_alarm, cmm_off, door):
        pass_events = [e for e in run.events if e.event_type == "part_pass"]
        assert len(pass_events) == 0, (
            f"[{run.scenario}] faulted scenario should have no part_pass events, "
            f"found {len(pass_events)}"
        )


def test_faulted_scenarios_have_no_cycle_complete(robot_fail, cnc_alarm, cmm_off, door):
    for run in (robot_fail, cnc_alarm, cmm_off, door):
        complete = [e for e in run.events if e.event_type == "cycle_complete"]
        assert len(complete) == 0, (
            f"[{run.scenario}] faulted scenario should not have cycle_complete, "
            f"found {len(complete)}"
        )


# ---------------------------------------------------------------------------
# 3. APC correction bounds
# ---------------------------------------------------------------------------

def test_apc_correction_within_spec_happy(happy):
    for evt in happy.events:
        if "correction_mm" in evt.data:
            val = evt.data["correction_mm"]
            assert abs(val) <= _SPEC.max_auto_correction_mm + 1e-9, (
                f"happy_path correction {val}mm exceeds spec limit "
                f"±{_SPEC.max_auto_correction_mm}mm"
            )


def test_apc_correction_within_spec_drift(drift):
    for evt in drift.events:
        if "correction_mm" in evt.data:
            val = evt.data["correction_mm"]
            assert abs(val) <= _SPEC.max_auto_correction_mm + 1e-9, (
                f"drift_high correction {val}mm exceeds spec limit"
            )


def test_apc_correction_within_spec_overcorrect(overcorrect):
    for evt in overcorrect.events:
        if "correction_mm" in evt.data:
            val = evt.data["correction_mm"]
            assert abs(val) <= _SPEC.max_auto_correction_mm + 1e-9, (
                f"apc_overcorrection correction {val}mm exceeds spec limit"
            )


def test_happy_path_no_correction(happy):
    apc_events = [e for e in happy.events if e.event_type == "apc_evaluation"]
    assert len(apc_events) == 1
    assert apc_events[0].data["correction_mm"] == 0.0
    assert apc_events[0].data["apc_result"] == "PASS"


def test_drift_high_correction_is_negative(drift):
    apc_events = [e for e in drift.events if e.event_type == "apc_evaluation"]
    assert len(apc_events) == 1
    correction = apc_events[0].data["correction_mm"]
    assert correction < 0, f"drift_high correction should be negative, got {correction}"


def test_overcorrect_raw_offset_exceeds_limit(overcorrect):
    apc_events = [e for e in overcorrect.events if e.event_type == "apc_evaluation"]
    assert len(apc_events) == 1
    data = apc_events[0].data
    assert abs(data["raw_offset_mm"]) > _SPEC.max_auto_correction_mm, (
        "apc_overcorrection raw_offset_mm should exceed the correction limit"
    )
    assert data["clamped"] is True
    assert abs(data["correction_mm"]) <= _SPEC.max_auto_correction_mm + 1e-9


def test_overcorrect_has_escalation_event(overcorrect):
    escalations = [e for e in overcorrect.events if e.event_type == "escalation"]
    assert len(escalations) == 1, "apc_overcorrection should have exactly one escalation event"
    assert escalations[0].level == EventLevel.WARN


# ---------------------------------------------------------------------------
# 4. Failure behavior
# ---------------------------------------------------------------------------

def test_robot_fail_outcome(robot_fail):
    assert robot_fail.outcome == "faulted"


def test_cnc_alarm_outcome(cnc_alarm):
    assert cnc_alarm.outcome == "faulted"


def test_cmm_offline_outcome(cmm_off):
    assert cmm_off.outcome == "faulted"


def test_door_interlock_outcome(door):
    assert door.outcome == "faulted"


def test_happy_path_outcome(happy):
    assert happy.outcome == "completed"


def test_drift_high_outcome(drift):
    assert drift.outcome == "completed"


def test_apc_overcorrection_outcome(overcorrect):
    assert overcorrect.outcome == "completed"


def test_faulted_last_event_is_cycle_aborted(robot_fail, cnc_alarm, cmm_off, door):
    for run in (robot_fail, cnc_alarm, cmm_off, door):
        last = run.events[-1].event_type
        assert last == "cycle_aborted", (
            f"[{run.scenario}] last event of faulted run should be 'cycle_aborted', got '{last}'"
        )


def test_completed_last_event_is_cycle_complete(happy, drift, overcorrect):
    for run in (happy, drift, overcorrect):
        last = run.events[-1].event_type
        assert last == "cycle_complete", (
            f"[{run.scenario}] last event of completed run should be 'cycle_complete', "
            f"got '{last}'"
        )


def test_faulted_contains_fault_level_event(robot_fail, cnc_alarm, cmm_off, door):
    for run in (robot_fail, cnc_alarm, cmm_off, door):
        fault_events = [e for e in run.events if e.level == EventLevel.FAULT]
        assert len(fault_events) >= 1, (
            f"[{run.scenario}] faulted scenario should have at least one FAULT event"
        )


def test_cnc_alarm_has_quarantine_event(cnc_alarm):
    q = [e for e in cnc_alarm.events if e.event_type == "part_quarantine"]
    assert len(q) == 1
    assert q[0].level == EventLevel.FAIL


def test_cmm_offline_has_quarantine_event(cmm_off):
    q = [e for e in cmm_off.events if e.event_type == "part_quarantine"]
    assert len(q) == 1


def test_door_interlock_has_emergency_stop(door):
    estop = [e for e in door.events if e.event_type == "emergency_stop"]
    assert len(estop) == 1
    assert estop[0].level == EventLevel.FAULT


# ---------------------------------------------------------------------------
# 5. Coverage — all 7 scenarios, correct metadata
# ---------------------------------------------------------------------------

def test_all_scenarios_registered():
    expected = {
        "happy_path", "drift_high", "robot_failed_pick",
        "cnc_spindle_alarm", "cmm_offline", "door_interlock_open",
        "apc_overcorrection",
    }
    assert set(ALL_SCENARIOS.keys()) == expected


def test_all_scenarios_run_without_error():
    for name, fn in ALL_SCENARIOS.items():
        run = fn(new_run(name))
        assert run.outcome is not None, f"[{name}] outcome not set"
        assert len(run.events) > 0, f"[{name}] no events generated"


def test_scenario_metadata_is_pequod(any_run):
    assert any_run.workcell == "01_WC_AJC"
    assert any_run.device == "PPW-CELL-01"
    assert any_run.run_config == "RC-WWB-204-SS316"
    assert any_run.part == "WWB-204"


def test_to_dict_is_json_serializable(any_run):
    import json
    serialized = json.dumps(any_run.to_dict())
    assert len(serialized) > 0


def test_to_dict_structure(any_run):
    d = any_run.to_dict()
    for key in ("run_id", "scenario", "workcell", "device", "run_config",
                "part", "started_at", "completed_at", "outcome",
                "event_count", "events"):
        assert key in d, f"[{any_run.scenario}] missing key '{key}' in to_dict()"
    assert d["event_count"] == len(any_run.events)


def test_event_to_dict_structure(any_run):
    for evt in any_run.events:
        d = evt.to_dict()
        for key in ("seq", "timestamp", "event_type", "level", "message", "data"):
            assert key in d, (
                f"[{any_run.scenario}] event seq {evt.seq} missing key '{key}'"
            )
        assert isinstance(d["level"], str), "level should be serialized as str, not Enum"
