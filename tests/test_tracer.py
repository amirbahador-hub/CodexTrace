from codextrace import CodexTracer, InMemoryTraceStore, SQLiteTraceStore
from codextrace.models import TraceSpan
from codextrace.schema import Attr, SpanKind


def test_nested_spans_preserve_parent_and_workflow() -> None:
    tracer = CodexTracer(InMemoryTraceStore())

    with tracer.workflow("implement_feature", workflow_id="wf-1") as workflow:
        with tracer.agent("codex", role="coder") as agent:
            with tracer.generation(
                model="example-coding-model",
                provider="example-provider",
                prompt="build it",
                completion="done",
                input_tokens=10,
                output_tokens=5,
            ) as generation:
                pass

    stored = tracer.store.get_workflow("wf-1")

    assert stored is not None
    assert stored.workflow_id == "wf-1"
    assert len(stored.spans) == 3
    assert agent.span.parent_span_id == workflow.span_id
    assert generation.span.parent_span_id == agent.span_id
    assert generation.span.workflow_id == "wf-1"
    assert generation.span.attributes[Attr.TOKEN_COUNT] == 15


def test_analytics_aggregates_tokens_validation_and_repairs() -> None:
    tracer = CodexTracer(InMemoryTraceStore())

    with tracer.workflow("repair_loop", workflow_id="wf-2"):
        with tracer.generation(
            model="model-a",
            provider="provider-a",
            input_tokens=100,
            output_tokens=30,
            cost_usd=0.01,
        ):
            pass
        with tracer.validation("pytest", success=False, test_failures=2):
            pass
        with tracer.repair_loop(
            strategy="targeted_patch",
            failure_reason="test_failure",
            convergence_result="converged",
            iteration_count=2,
        ):
            pass

    analytics = tracer.store.analytics()

    assert analytics["workflow_count"] == 1
    assert analytics["generation_count"] == 1
    assert analytics["failed_validation_count"] == 1
    assert analytics["repair_iteration_count"] == 2
    assert analytics["total_tokens"] == 130
    assert analytics["estimated_cost_usd"] == 0.01


def test_shell_span_hashes_output_without_storing_raw_text() -> None:
    tracer = CodexTracer(InMemoryTraceStore())

    with tracer.workflow("shell", workflow_id="wf-shell"):
        with tracer.shell("pytest", success=True, exit_code=0, stdout="all passed"):
            pass

    shell_span = [span for span in tracer.store.list_spans() if span.kind == SpanKind.SHELL][0]

    assert shell_span.attributes[Attr.SHELL_COMMAND] == "pytest"
    assert shell_span.attributes[Attr.SHELL_EXIT_CODE] == 0
    assert shell_span.attributes[Attr.SHELL_STDOUT_HASH] is not None
    assert "all passed" not in shell_span.attributes.values()


def test_failed_context_marks_span_error() -> None:
    tracer = CodexTracer(InMemoryTraceStore())

    try:
        with tracer.workflow("broken", workflow_id="wf-3"):
            with tracer.tool_call("shell", success=False):
                raise RuntimeError("command failed")
    except RuntimeError:
        pass

    workflow = tracer.store.get_workflow("wf-3")
    assert workflow is not None
    failed_span = [span for span in workflow.spans if span.kind == SpanKind.TOOL_CALL][0]
    assert failed_span.status == "error"
    assert failed_span.attributes[Attr.ERROR_TYPE] == "RuntimeError"


def test_span_round_trip_from_dict() -> None:
    tracer = CodexTracer(InMemoryTraceStore())

    with tracer.workflow("round_trip", workflow_id="wf-4"):
        pass

    span = tracer.store.list_spans()[0]
    restored = TraceSpan.from_dict(span.to_dict())

    assert restored.span_id == span.span_id
    assert restored.workflow_id == "wf-4"
    assert restored.status == span.status


def test_sqlite_store_persists_finished_spans(tmp_path) -> None:
    store = SQLiteTraceStore(tmp_path / "traces.sqlite3")
    tracer = CodexTracer(store)

    with tracer.workflow("persisted", workflow_id="wf-sqlite"):
        with tracer.generation(model="m", provider="p", input_tokens=2, output_tokens=3):
            pass

    workflow = store.get_workflow("wf-sqlite")

    assert workflow is not None
    assert workflow.name == "persisted"
    assert workflow.status == "ok"
    assert len(workflow.spans) == 2
    assert store.analytics()["total_tokens"] == 5
    store.close()
