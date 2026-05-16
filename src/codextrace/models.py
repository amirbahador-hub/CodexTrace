"""Serializable trace models used by the SDK and dashboard."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class SpanStatus(StrEnum):
    OK = "ok"
    ERROR = "error"
    UNSET = "unset"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_datetime(value: str | datetime | None) -> datetime | None:
    if value is None or isinstance(value, datetime):
        return value
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


@dataclass
class TraceSpan:
    span_id: str
    trace_id: str
    workflow_id: str
    name: str
    kind: str
    parent_span_id: str | None = None
    start_time: datetime = field(default_factory=utc_now)
    end_time: datetime | None = None
    status: SpanStatus = SpanStatus.UNSET
    attributes: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)

    @property
    def duration_ms(self) -> float | None:
        if self.end_time is None:
            return None
        return (self.end_time - self.start_time).total_seconds() * 1000

    def finish(self, status: SpanStatus = SpanStatus.OK) -> None:
        self.status = status
        self.end_time = utc_now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "workflow_id": self.workflow_id,
            "name": self.name,
            "kind": self.kind,
            "parent_span_id": self.parent_span_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "status": self.status.value,
            "attributes": self.attributes,
            "events": self.events,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TraceSpan":
        status = data.get("status", SpanStatus.UNSET)
        return cls(
            span_id=data["span_id"],
            trace_id=data["trace_id"],
            workflow_id=data["workflow_id"],
            name=data["name"],
            kind=data["kind"],
            parent_span_id=data.get("parent_span_id"),
            start_time=parse_datetime(data.get("start_time")) or utc_now(),
            end_time=parse_datetime(data.get("end_time")),
            status=SpanStatus(status),
            attributes=dict(data.get("attributes") or {}),
            events=list(data.get("events") or []),
        )


@dataclass
class WorkflowTrace:
    workflow_id: str
    trace_id: str
    name: str
    spans: list[TraceSpan]

    @property
    def status(self) -> SpanStatus:
        if any(span.status == SpanStatus.ERROR for span in self.spans):
            return SpanStatus.ERROR
        if any(span.status == SpanStatus.UNSET for span in self.spans):
            return SpanStatus.UNSET
        return SpanStatus.OK

    @property
    def started_at(self) -> datetime | None:
        return min((span.start_time for span in self.spans), default=None)

    @property
    def ended_at(self) -> datetime | None:
        ended = [span.end_time for span in self.spans if span.end_time is not None]
        return max(ended, default=None)

    @property
    def duration_ms(self) -> float | None:
        if self.started_at is None or self.ended_at is None:
            return None
        return (self.ended_at - self.started_at).total_seconds() * 1000

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "trace_id": self.trace_id,
            "name": self.name,
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_ms": self.duration_ms,
            "spans": [span.to_dict() for span in self.spans],
        }
