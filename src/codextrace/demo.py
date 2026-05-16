"""Demo data generator for local development."""

from __future__ import annotations

from .otel import configure_opentelemetry
from .tracer import CodexTracer


def seed_demo_trace(tracer: CodexTracer | None = None) -> CodexTracer:
    tracer = tracer or CodexTracer()
    with tracer.workflow("implement_dashboard", workflow_id="demo-workflow"):
        with tracer.agent("planner", role="planner"):
            with tracer.repository_analysis(
                repository_size=42,
                framework="FastAPI",
                language="Python",
                dependency_count=6,
                files_read=["README.md", "docs/architecture.md"],
            ):
                pass
            with tracer.generation(
                model="example-coding-model",
                provider="example-provider",
                prompt="Plan a trace dashboard",
                completion="Create SDK, API, and static UI",
                input_tokens=1800,
                output_tokens=420,
                latency_ms=1380,
                context_size=6200,
                temperature=0.2,
                cost_usd=0.012,
            ):
                pass
        with tracer.agent("coder", role="coder"):
            with tracer.tool_call("apply_patch", arguments='{"files": ["src/codextrace/tracer.py"]}', execution_time_ms=95):
                pass
            with tracer.validation("pytest", success=False, test_failures=1, command="pytest", exit_code=1):
                pass
            with tracer.repair_loop(
                strategy="targeted_patch",
                failure_reason="test_failure",
                convergence_result="converged",
                iteration_count=1,
            ):
                with tracer.generation(
                    model="example-coding-model",
                    provider="example-provider",
                    prompt="Fix failing trace parent test",
                    completion="Preserve parent span id in nested contexts",
                    input_tokens=900,
                    output_tokens=180,
                    latency_ms=760,
                    context_size=7100,
                    retry_count=1,
                    temperature=0.1,
                    cost_usd=0.006,
                ):
                    pass
                with tracer.validation("pytest", success=True, command="pytest", exit_code=0):
                    pass
    return tracer


def main() -> None:
    configure_opentelemetry(console_export=True)
    tracer = seed_demo_trace()
    print(tracer.store.get_workflow("demo-workflow").to_dict())
