"""FastAPI dashboard and JSON API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from codextrace.demo import seed_demo_trace
from codextrace.models import TraceSpan
from codextrace.otel import configure_opentelemetry
from codextrace.store import InMemoryTraceStore, SQLiteTraceStore
from codextrace.tracer import CodexTracer

STATIC_DIR = Path(__file__).with_name("static")
DEFAULT_DB_PATH = Path(os.getenv("CODEXTRACE_DB", ".codextrace/traces.sqlite3"))


def build_store() -> InMemoryTraceStore:
    if os.getenv("CODEXTRACE_MEMORY_ONLY") == "1":
        return InMemoryTraceStore()
    return SQLiteTraceStore(DEFAULT_DB_PATH)


store = build_store()
tracer = CodexTracer(store)


def create_app(*, seed_demo: bool = True) -> FastAPI:
    app = FastAPI(title="CodexTrace", version="0.1.0")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    if seed_demo and not store.list_workflows():
        seed_demo_trace(tracer)

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/workflows")
    def workflows() -> list[dict[str, Any]]:
        return [
            {
                "workflow_id": workflow.workflow_id,
                "trace_id": workflow.trace_id,
                "name": workflow.name,
                "status": workflow.status.value,
                "started_at": workflow.started_at.isoformat() if workflow.started_at else None,
                "duration_ms": workflow.duration_ms,
                "span_count": len(workflow.spans),
            }
            for workflow in store.list_workflows()
        ]

    @app.get("/api/workflows/{workflow_id}")
    def workflow_detail(workflow_id: str) -> dict[str, Any]:
        workflow = store.get_workflow(workflow_id)
        if workflow is None:
            raise HTTPException(status_code=404, detail="Workflow not found")
        return workflow.to_dict()

    @app.get("/api/analytics")
    def analytics() -> dict[str, Any]:
        return store.analytics()

    @app.post("/api/spans")
    async def ingest_span(request: Request) -> dict[str, str]:
        payload = await request.json()
        span = TraceSpan.from_dict(payload)
        store.add_span(span)
        return {"status": "accepted", "span_id": span.span_id}

    @app.post("/api/workflows")
    async def ingest_workflow(request: Request) -> dict[str, Any]:
        payload = await request.json()
        spans = [TraceSpan.from_dict(span) for span in payload.get("spans", [])]
        for span in spans:
            store.add_span(span)
        return {"status": "accepted", "span_count": len(spans)}

    @app.post("/api/demo/reset")
    def reset_demo() -> dict[str, Any]:
        store.clear()
        seed_demo_trace(tracer)
        return {"status": "reset", "analytics": store.analytics()}

    return app


app = create_app()


def main() -> None:
    import uvicorn

    configure_opentelemetry()
    uvicorn.run("codextrace.dashboard.app:app", host="127.0.0.1", port=8000, reload=False)
