"""Trace storage backends."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import json
import sqlite3
from threading import RLock
from typing import Any
from urllib import request

from .models import TraceSpan, WorkflowTrace
from .schema import Attr, SpanKind


def _as_int(value: Any) -> int:
    if value is None:
        return 0
    return int(value)


def _as_float(value: Any) -> float:
    if value is None:
        return 0.0
    return float(value)


class InMemoryTraceStore:
    """Thread-safe local trace store for development and the embedded dashboard."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._spans: dict[str, TraceSpan] = {}
        self._workflow_names: dict[str, str] = {}

    def add_span(self, span: TraceSpan) -> None:
        with self._lock:
            self._spans[span.span_id] = span
            if span.kind == SpanKind.WORKFLOW:
                name = span.attributes.get(Attr.WORKFLOW_NAME, span.name)
                self._workflow_names[span.workflow_id] = str(name)
            else:
                self._workflow_names.setdefault(span.workflow_id, span.workflow_id)

    def get_span(self, span_id: str) -> TraceSpan | None:
        with self._lock:
            return self._spans.get(span_id)

    def list_spans(self) -> list[TraceSpan]:
        with self._lock:
            return sorted(self._spans.values(), key=lambda span: span.start_time)

    def list_workflows(self) -> list[WorkflowTrace]:
        grouped: dict[str, list[TraceSpan]] = defaultdict(list)
        with self._lock:
            for span in self._spans.values():
                grouped[span.workflow_id].append(span)

        workflows = []
        for workflow_id, spans in grouped.items():
            spans.sort(key=lambda span: span.start_time)
            trace_id = spans[0].trace_id
            name = self._workflow_names.get(workflow_id, workflow_id)
            workflows.append(WorkflowTrace(workflow_id, trace_id, name, spans))
        return sorted(workflows, key=lambda workflow: workflow.started_at or workflow.spans[0].start_time)

    def get_workflow(self, workflow_id: str) -> WorkflowTrace | None:
        for workflow in self.list_workflows():
            if workflow.workflow_id == workflow_id:
                return workflow
        return None

    def clear(self) -> None:
        with self._lock:
            self._spans.clear()
            self._workflow_names.clear()

    def analytics(self) -> dict[str, Any]:
        workflows = self.list_workflows()
        spans = [span for workflow in workflows for span in workflow.spans]
        generation_spans = [span for span in spans if span.kind == SpanKind.GENERATION]
        validation_spans = [span for span in spans if span.kind == SpanKind.VALIDATION]
        repair_spans = [span for span in spans if span.kind == SpanKind.REPAIR_LOOP]

        input_tokens = sum(_as_int(span.attributes.get(Attr.INPUT_TOKENS)) for span in generation_spans)
        output_tokens = sum(_as_int(span.attributes.get(Attr.OUTPUT_TOKENS)) for span in generation_spans)
        total_tokens = sum(_as_int(span.attributes.get(Attr.TOKEN_COUNT)) for span in generation_spans)
        if not total_tokens:
            total_tokens = input_tokens + output_tokens

        failed_validations = sum(1 for span in validation_spans if span.attributes.get(Attr.SUCCESS) is False)
        repair_iterations = sum(_as_int(span.attributes.get(Attr.ITERATION_COUNT)) for span in repair_spans)

        return {
            "workflow_count": len(workflows),
            "span_count": len(spans),
            "generation_count": len(generation_spans),
            "tool_call_count": sum(1 for span in spans if span.kind == SpanKind.TOOL_CALL),
            "validation_count": len(validation_spans),
            "failed_validation_count": failed_validations,
            "repair_loop_count": len(repair_spans),
            "repair_iteration_count": repair_iterations,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(sum(_as_float(span.attributes.get(Attr.COST_USD)) for span in generation_spans), 6),
        }


class SQLiteTraceStore(InMemoryTraceStore):
    """SQLite-backed trace store for local dashboard persistence."""

    def __init__(self, path: str | Path) -> None:
        super().__init__()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._initialize()

    def _initialize(self) -> None:
        with self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS spans (
                    span_id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    workflow_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    parent_span_id TEXT,
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    status TEXT NOT NULL,
                    attributes TEXT NOT NULL,
                    events TEXT NOT NULL
                )
                """
            )
            self._connection.execute("CREATE INDEX IF NOT EXISTS idx_spans_workflow ON spans(workflow_id)")
            self._connection.execute("CREATE INDEX IF NOT EXISTS idx_spans_start ON spans(start_time)")

    def add_span(self, span: TraceSpan) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO spans (
                    span_id, trace_id, workflow_id, name, kind, parent_span_id,
                    start_time, end_time, status, attributes, events
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(span_id) DO UPDATE SET
                    trace_id=excluded.trace_id,
                    workflow_id=excluded.workflow_id,
                    name=excluded.name,
                    kind=excluded.kind,
                    parent_span_id=excluded.parent_span_id,
                    start_time=excluded.start_time,
                    end_time=excluded.end_time,
                    status=excluded.status,
                    attributes=excluded.attributes,
                    events=excluded.events
                """,
                (
                    span.span_id,
                    span.trace_id,
                    span.workflow_id,
                    span.name,
                    span.kind,
                    span.parent_span_id,
                    span.start_time.isoformat(),
                    span.end_time.isoformat() if span.end_time else None,
                    span.status.value,
                    json.dumps(span.attributes),
                    json.dumps(span.events),
                ),
            )

    def _row_to_span(self, row: sqlite3.Row) -> TraceSpan:
        return TraceSpan.from_dict(
            {
                "span_id": row["span_id"],
                "trace_id": row["trace_id"],
                "workflow_id": row["workflow_id"],
                "name": row["name"],
                "kind": row["kind"],
                "parent_span_id": row["parent_span_id"],
                "start_time": row["start_time"],
                "end_time": row["end_time"],
                "status": row["status"],
                "attributes": json.loads(row["attributes"]),
                "events": json.loads(row["events"]),
            }
        )

    def get_span(self, span_id: str) -> TraceSpan | None:
        with self._lock:
            row = self._connection.execute("SELECT * FROM spans WHERE span_id = ?", (span_id,)).fetchone()
        return self._row_to_span(row) if row else None

    def list_spans(self) -> list[TraceSpan]:
        with self._lock:
            rows = self._connection.execute("SELECT * FROM spans ORDER BY start_time").fetchall()
        return [self._row_to_span(row) for row in rows]

    def list_workflows(self) -> list[WorkflowTrace]:
        grouped: dict[str, list[TraceSpan]] = defaultdict(list)
        for span in self.list_spans():
            grouped[span.workflow_id].append(span)

        workflows = []
        for workflow_id, spans in grouped.items():
            spans.sort(key=lambda span: span.start_time)
            trace_id = spans[0].trace_id
            workflow_span = next((span for span in spans if span.kind == SpanKind.WORKFLOW), None)
            name = workflow_id
            if workflow_span:
                name = str(workflow_span.attributes.get(Attr.WORKFLOW_NAME, workflow_span.name))
            workflows.append(WorkflowTrace(workflow_id, trace_id, name, spans))
        return sorted(workflows, key=lambda workflow: workflow.started_at or workflow.spans[0].start_time)

    def clear(self) -> None:
        with self._lock, self._connection:
            self._connection.execute("DELETE FROM spans")

    def close(self) -> None:
        self._connection.close()


class HttpTraceStore:
    """Store adapter that submits completed spans to a running CodexTrace dashboard."""

    def __init__(self, endpoint: str = "http://127.0.0.1:8000/api/spans") -> None:
        self.endpoint = endpoint

    def add_span(self, span: TraceSpan) -> None:
        payload = json.dumps(span.to_dict()).encode("utf-8")
        req = request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            request.urlopen(req, timeout=2).read()
        except Exception:
            return


class CompositeTraceStore:
    """Fan out span writes to multiple stores."""

    def __init__(self, *stores: Any) -> None:
        self.stores = stores

    def add_span(self, span: TraceSpan) -> None:
        for store in self.stores:
            store.add_span(span)
