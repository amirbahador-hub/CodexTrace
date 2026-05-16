"""High-level tracing helpers for AI engineering workflows."""

from __future__ import annotations

from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Iterator
from uuid import uuid4

from .models import SpanStatus, TraceSpan
from .otel import get_tracer
from .schema import Attr, SPAN_NAMES, SpanKind
from .store import InMemoryTraceStore

_current_span_id: ContextVar[str | None] = ContextVar("codextrace_current_span_id", default=None)
_current_trace_id: ContextVar[str | None] = ContextVar("codextrace_current_trace_id", default=None)
_current_workflow_id: ContextVar[str | None] = ContextVar("codextrace_current_workflow_id", default=None)


def stable_hash(value: str | bytes | None) -> str | None:
    if value is None:
        return None
    raw = value if isinstance(value, bytes) else value.encode("utf-8")
    return sha256(raw).hexdigest()


@dataclass
class SpanHandle:
    span: TraceSpan
    otel_span: Any = None

    @property
    def span_id(self) -> str:
        return self.span.span_id

    @property
    def workflow_id(self) -> str:
        return self.span.workflow_id

    def set_attribute(self, key: str, value: Any) -> None:
        if value is None:
            return
        self.span.attributes[key] = value
        if self.otel_span is not None:
            try:
                self.otel_span.set_attribute(key, value)
            except Exception:
                pass

    def add_event(self, name: str, attributes: dict[str, Any] | None = None) -> None:
        event = {"name": name, "attributes": attributes or {}}
        self.span.events.append(event)
        if self.otel_span is not None:
            try:
                self.otel_span.add_event(name, attributes or {})
            except Exception:
                pass


class CodexTracer:
    """Records CodexTrace spans locally and mirrors them to OpenTelemetry."""

    def __init__(self, store: Any | None = None, service_name: str = "codextrace") -> None:
        self.store = store or InMemoryTraceStore()
        self.service_name = service_name

    @contextmanager
    def span(
        self,
        name: str,
        kind: SpanKind | str,
        *,
        attributes: dict[str, Any] | None = None,
        workflow_id: str | None = None,
    ) -> Iterator[SpanHandle]:
        span_kind = SpanKind(kind)
        parent_span_id = _current_span_id.get()
        trace_id = _current_trace_id.get() or uuid4().hex
        active_workflow_id = workflow_id or _current_workflow_id.get() or uuid4().hex
        span_id = uuid4().hex[:16]

        attrs = dict(attributes or {})
        attrs.setdefault(Attr.SPAN_KIND, span_kind.value)
        attrs.setdefault(Attr.WORKFLOW_ID, active_workflow_id)

        local_span = TraceSpan(
            span_id=span_id,
            trace_id=trace_id,
            workflow_id=active_workflow_id,
            name=name,
            kind=span_kind.value,
            parent_span_id=parent_span_id,
            attributes=attrs,
        )
        self.store.add_span(local_span)

        otel_tracer = get_tracer()
        otel_context = nullcontext(None)
        if otel_tracer is not None:
            otel_context = otel_tracer.start_as_current_span(name, attributes=attrs)

        span_token = _current_span_id.set(span_id)
        trace_token = _current_trace_id.set(trace_id)
        workflow_token = _current_workflow_id.set(active_workflow_id)

        try:
            with otel_context as otel_span:
                handle = SpanHandle(local_span, otel_span)
                yield handle
                if local_span.status == SpanStatus.UNSET:
                    local_span.finish(SpanStatus.OK)
        except BaseException as exc:
            local_span.attributes[Attr.ERROR_TYPE] = exc.__class__.__name__
            local_span.attributes[Attr.EXCEPTION_TYPE] = exc.__class__.__name__
            local_span.attributes[Attr.EXCEPTION_MESSAGE] = str(exc)
            local_span.finish(SpanStatus.ERROR)
            raise
        finally:
            self.store.add_span(local_span)
            _current_span_id.reset(span_token)
            _current_trace_id.reset(trace_token)
            _current_workflow_id.reset(workflow_token)

    def workflow(self, name: str, **attributes: Any) -> Any:
        workflow_id = str(attributes.pop("workflow_id", uuid4().hex))
        attrs = {Attr.WORKFLOW_NAME: name, **attributes}
        return self.span(f"{SPAN_NAMES[SpanKind.WORKFLOW]} {name}", SpanKind.WORKFLOW, attributes=attrs, workflow_id=workflow_id)

    def agent(self, name: str, *, role: str | None = None, agent_id: str | None = None, **attributes: Any) -> Any:
        attrs = {Attr.AGENT_NAME: name, Attr.AGENT_ID: agent_id or name, Attr.AGENT_ROLE: role, **attributes}
        return self.span(f"{SPAN_NAMES[SpanKind.AGENT]} {name}", SpanKind.AGENT, attributes=attrs)

    def generation(
        self,
        *,
        model: str,
        provider: str,
        operation: str = "chat",
        prompt: str | None = None,
        completion: str | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        latency_ms: float | None = None,
        context_size: int | None = None,
        retry_count: int = 0,
        temperature: float | None = None,
        cost_usd: float | None = None,
        **attributes: Any,
    ) -> Any:
        token_count = input_tokens + output_tokens
        attrs = {
            Attr.MODEL: model,
            Attr.PROVIDER: provider,
            Attr.OPERATION: operation,
            Attr.INPUT_TOKENS: input_tokens,
            Attr.OUTPUT_TOKENS: output_tokens,
            Attr.TOKEN_COUNT: token_count,
            Attr.LATENCY_MS: latency_ms,
            Attr.PROMPT_HASH: stable_hash(prompt),
            Attr.COMPLETION_HASH: stable_hash(completion),
            Attr.CONTEXT_SIZE: context_size,
            Attr.RETRY_COUNT: retry_count,
            Attr.TEMPERATURE: temperature,
            Attr.COST_USD: cost_usd,
            **attributes,
        }
        return self.span(f"gen_ai.{operation} {model}", SpanKind.GENERATION, attributes=attrs)

    def tool_call(
        self,
        tool_name: str,
        *,
        arguments: str | None = None,
        success: bool = True,
        execution_time_ms: float | None = None,
        error_type: str | None = None,
        **attributes: Any,
    ) -> Any:
        attrs = {
            Attr.TOOL_NAME: tool_name,
            Attr.TOOL_NAME_QUERY: tool_name,
            Attr.TOOL_ARGUMENTS: arguments,
            Attr.SUCCESS: success,
            Attr.EXECUTION_TIME_MS: execution_time_ms,
            Attr.ERROR_TYPE: error_type,
            **attributes,
        }
        return self.span(f"gen_ai.execute_tool {tool_name}", SpanKind.TOOL_CALL, attributes=attrs)

    def validation(
        self,
        validator: str,
        *,
        success: bool,
        lint_errors: int = 0,
        test_failures: int = 0,
        type_errors: int = 0,
        command: str | None = None,
        exit_code: int | None = None,
        **attributes: Any,
    ) -> Any:
        attrs = {
            Attr.VALIDATOR: validator,
            Attr.SUCCESS: success,
            Attr.LINT_ERRORS: lint_errors,
            Attr.TEST_FAILURES: test_failures,
            Attr.TYPE_ERRORS: type_errors,
            Attr.VALIDATION_COMMAND: command,
            Attr.VALIDATION_EXIT_CODE: exit_code,
            **attributes,
        }
        return self.span(f"codextrace.validation {validator}", SpanKind.VALIDATION, attributes=attrs)

    def shell(
        self,
        command: str,
        *,
        success: bool,
        exit_code: int | None = None,
        execution_time_ms: float | None = None,
        stdout: str | None = None,
        stderr: str | None = None,
        error_type: str | None = None,
        **attributes: Any,
    ) -> Any:
        attrs = {
            Attr.SHELL_COMMAND: command,
            Attr.SHELL_EXIT_CODE: exit_code,
            Attr.SUCCESS: success,
            Attr.EXECUTION_TIME_MS: execution_time_ms,
            Attr.SHELL_STDOUT_HASH: stable_hash(stdout),
            Attr.SHELL_STDERR_HASH: stable_hash(stderr),
            Attr.ERROR_TYPE: error_type,
            **attributes,
        }
        return self.span("codextrace.shell", SpanKind.SHELL, attributes=attrs)

    def repository_analysis(
        self,
        *,
        repository_size: int,
        framework: str,
        language: str,
        dependency_count: int,
        files_read: list[str] | None = None,
        files_touched: list[str] | None = None,
        **attributes: Any,
    ) -> Any:
        attrs = {
            Attr.REPOSITORY_SIZE: repository_size,
            Attr.FRAMEWORK: framework,
            Attr.LANGUAGE: language,
            Attr.DEPENDENCY_COUNT: dependency_count,
            Attr.FILES_READ: files_read or [],
            Attr.FILES_TOUCHED: files_touched or [],
            **attributes,
        }
        return self.span(SPAN_NAMES[SpanKind.REPOSITORY_ANALYSIS], SpanKind.REPOSITORY_ANALYSIS, attributes=attrs)

    def repair_loop(
        self,
        *,
        strategy: str,
        failure_reason: str,
        convergence_result: str,
        iteration_count: int,
        **attributes: Any,
    ) -> Any:
        attrs = {
            Attr.REPAIR_STRATEGY: strategy,
            Attr.FAILURE_REASON: failure_reason,
            Attr.CONVERGENCE_RESULT: convergence_result,
            Attr.ITERATION_COUNT: iteration_count,
            **attributes,
        }
        return self.span(f"codextrace.repair_loop {strategy}", SpanKind.REPAIR_LOOP, attributes=attrs)
