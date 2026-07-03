from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class EventLevel(str, Enum):
    INFO = "INFO"
    WARN = "WARN"
    FAULT = "FAULT"
    PASS = "PASS"
    FAIL = "FAIL"


@dataclass
class SimEvent:
    seq: int
    timestamp: str
    event_type: str
    level: EventLevel
    message: str
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "seq": self.seq,
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "level": self.level.value,
            "message": self.message,
            "data": self.data,
        }


@dataclass
class SimRun:
    scenario: str
    run_id: str
    workcell: str
    device: str
    run_config: str
    part: str
    started_at: str
    completed_at: str | None = None
    outcome: str | None = None
    events: list[SimEvent] = field(default_factory=list)

    def add_event(
        self,
        event_type: str,
        level: EventLevel,
        message: str,
        data: dict | None = None,
    ) -> SimEvent:
        evt = SimEvent(
            seq=len(self.events),
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=event_type,
            level=level,
            message=message,
            data=data or {},
        )
        self.events.append(evt)
        return evt

    def finish(self, outcome: str) -> None:
        self.outcome = outcome
        self.completed_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "scenario": self.scenario,
            "workcell": self.workcell,
            "device": self.device,
            "run_config": self.run_config,
            "part": self.part,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "outcome": self.outcome,
            "event_count": len(self.events),
            "events": [e.to_dict() for e in self.events],
        }
