# OpenTelemetry Schema

CodexTrace uses OpenTelemetry semantic conventions wherever possible and adds `codextrace.*` attributes for AI engineering concepts that are not yet standardized.

The schema should remain compatible with generic OpenTelemetry backends. Backends that do not understand CodexTrace-specific fields should still receive valid traces, spans, metrics, and logs.

## Naming Rules

- Use OpenTelemetry GenAI attributes for model/provider/generation concepts.
- Use standard OpenTelemetry attributes such as `error.type`, `exception.type`, `exception.message`, `process.command`, and `code.*` where applicable.
- Use `codextrace.*` for repository, repair, validation, and workflow-analysis fields.
- Store large prompt, completion, tool argument, and repository content as hashes or external references by default.
- Capture raw content only when explicitly configured.

## Trace Shape

```mermaid
flowchart TD
    A[codextrace.workflow] --> B[codextrace.agent]
    B --> C[gen_ai.chat]
    B --> D[gen_ai.execute_tool]
    D --> E[codextrace.shell]
    B --> F[codextrace.repository_analysis]
    B --> G[codextrace.validation]
    G --> H[codextrace.repair_loop]
    H --> I[gen_ai.chat repair generation]
    H --> J[codextrace.validation retry]
```

## Common Resource Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `service.name` | string | Service or application emitting telemetry. |
| `service.version` | string | CodexTrace SDK or application version. |
| `deployment.environment.name` | string | Environment such as `local`, `ci`, `staging`, or `production`. |
| `telemetry.sdk.language` | string | SDK language, usually `python`. |
| `codextrace.project.name` | string | Human-readable project name. |
| `codextrace.repository.id` | string | Stable repository identifier or hash. |

## Common Span Attributes

| Attribute | Type | Description |
| --- | --- | --- |
| `codextrace.workflow.id` | string | Stable workflow/run identifier. |
| `codextrace.workflow.name` | string | Workflow name, such as `implement_feature` or `fix_tests`. |
| `codextrace.agent.id` | string | Agent identifier. |
| `codextrace.agent.name` | string | Human-readable agent name. |
| `codextrace.agent.role` | string | Role such as `planner`, `coder`, `reviewer`, or `validator`. |
| `codextrace.step.index` | int | Ordered step number inside the workflow. |
| `codextrace.parent_step.id` | string | Logical parent step when different from span parent. |
| `error.type` | string | Standard OpenTelemetry error classification. |

## AI Generation Span

Represents a model call that generates text, code, tool requests, or structured output.

Recommended span name:

```text
gen_ai.{operation} {model}
```

Example:

```text
gen_ai.chat example-coding-model
```

| Required by CodexTrace | Attribute | Type | Description |
| --- | --- | --- | --- |
| yes | `gen_ai.request.model` | string | Model requested by the agent. |
| yes | `gen_ai.provider.name` | string | Model provider. |
| yes | `gen_ai.usage.input_tokens` | int | Prompt/input token count. |
| yes | `gen_ai.usage.output_tokens` | int | Completion/output token count. |
| yes | `codextrace.token_count` | int | Total token count for simplified querying. |
| yes | `codextrace.latency_ms` | double | End-to-end model latency in milliseconds. |
| yes | `codextrace.prompt_hash` | string | Hash of prompt or message payload. |
| yes | `codextrace.context_size` | int | Approximate context size in tokens or bytes. |
| yes | `codextrace.retry_count` | int | Retry count for this generation request. |
| yes | `gen_ai.request.temperature` | double | Sampling temperature when available. |
| optional | `gen_ai.operation.name` | string | Operation such as `chat`, `embeddings`, or `execute_tool`. |
| optional | `gen_ai.input.messages` | string/json | Input messages, redacted or omitted by default. |
| optional | `gen_ai.output.messages` | string/json | Output messages, redacted or omitted by default. |
| optional | `codextrace.completion_hash` | string | Hash of completion payload. |
| optional | `codextrace.cost.usd` | double | Estimated provider cost. |

User-requested attributes covered: `model`, `provider`, `token_count`, `latency`, `prompt_hash`, `context_size`, `retry_count`, `temperature`.

## Tool Call Span

Represents execution of a function, hosted tool, MCP tool, repository tool, or custom agent tool.

Recommended span name:

```text
gen_ai.execute_tool {tool_name}
```

| Required by CodexTrace | Attribute | Type | Description |
| --- | --- | --- | --- |
| yes | `gen_ai.tool.name` | string | Tool name. |
| yes | `codextrace.tool_name` | string | Tool name for simple querying. |
| yes | `codextrace.execution_time_ms` | double | Tool execution time. |
| yes | `codextrace.tool.arguments` | string/json | Redacted or hashed arguments. |
| yes | `codextrace.success` | bool | Whether the tool completed successfully. |
| yes | `error.type` | string | Error type when the tool failed. |
| optional | `codextrace.tool.result_hash` | string | Hash of tool result. |
| optional | `codextrace.tool.result_size` | int | Result size in bytes or tokens. |

User-requested attributes covered: `tool_name`, `execution_time`, `arguments`, `success`, `error_type`.

## Validation Span

Represents test, lint, typecheck, build, security, or policy validation.

Recommended span name:

```text
codextrace.validation {validator}
```

| Required by CodexTrace | Attribute | Type | Description |
| --- | --- | --- | --- |
| yes | `codextrace.validator` | string | Validator name such as `pytest`, `ruff`, `mypy`, or `tsc`. |
| yes | `codextrace.success` | bool | Whether validation passed. |
| yes | `codextrace.lint_errors` | int | Number of lint errors. |
| yes | `codextrace.test_failures` | int | Number of failed tests. |
| yes | `codextrace.type_errors` | int | Number of type errors. |
| optional | `codextrace.validation.command` | string | Command executed. |
| optional | `codextrace.validation.exit_code` | int | Process exit code. |
| optional | `codextrace.validation.duration_ms` | double | Validation duration. |
| optional | `codextrace.validation.failure_summary` | string | Redacted failure summary. |

User-requested attributes covered: `validator`, `success`, `lint_errors`, `test_failures`, `type_errors`.

## Repository Analysis Span

Represents codebase inspection, dependency analysis, file discovery, or semantic retrieval.

Recommended span name:

```text
codextrace.repository_analysis
```

| Required by CodexTrace | Attribute | Type | Description |
| --- | --- | --- | --- |
| yes | `codextrace.repository_size` | int | Repository size in files, bytes, or indexed nodes. |
| yes | `codextrace.framework` | string | Detected framework. |
| yes | `codextrace.language` | string | Primary language or language list. |
| yes | `codextrace.dependency_count` | int | Number of detected dependencies. |
| optional | `codextrace.files_read` | string/json | Files read by the agent. |
| optional | `codextrace.files_touched` | string/json | Files modified by the agent. |
| optional | `codextrace.architecture_area` | string | Area such as `api`, `frontend`, `tests`, or `infra`. |
| optional | `codextrace.retrieval.query_hash` | string | Hash of semantic retrieval query. |
| optional | `codextrace.retrieval.hit_count` | int | Number of retrieved results. |

User-requested attributes covered: `repository_size`, `framework`, `language`, `dependency_count`.

## Repair Loop Span

Represents a correction loop after a validation failure, tool failure, model error, or repository mismatch.

Recommended span name:

```text
codextrace.repair_loop {strategy}
```

| Required by CodexTrace | Attribute | Type | Description |
| --- | --- | --- | --- |
| yes | `codextrace.iteration_count` | int | Number of repair iterations. |
| yes | `codextrace.repair_strategy` | string | Strategy such as `regenerate`, `targeted_patch`, `rollback_patch`, or `expand_context`. |
| yes | `codextrace.failure_reason` | string | Classified reason for entering repair. |
| yes | `codextrace.convergence_result` | string | `converged`, `stalled`, `failed`, or `abandoned`. |
| optional | `codextrace.repair.started_by_span_id` | string | Span that triggered repair. |
| optional | `codextrace.repair.final_validation_span_id` | string | Final validation span. |
| optional | `codextrace.repair.repeated_failure_count` | int | Count of repeated failure signatures. |

User-requested attributes covered: `iteration_count`, `repair_strategy`, `failure_reason`, `convergence_result`.

## Metrics

CodexTrace should emit OpenTelemetry metrics for aggregate analysis.

| Metric | Type | Description |
| --- | --- | --- |
| `codextrace.workflow.duration` | histogram | Workflow duration. |
| `codextrace.workflow.success` | counter | Successful workflows. |
| `codextrace.workflow.failure` | counter | Failed workflows. |
| `codextrace.tokens.input` | counter | Input tokens. |
| `codextrace.tokens.output` | counter | Output tokens. |
| `codextrace.tokens.total` | counter | Total tokens. |
| `codextrace.model.latency` | histogram | Model latency. |
| `codextrace.repair.iterations` | histogram | Repair iterations per workflow. |
| `codextrace.validation.failures` | counter | Validation failures by validator. |
| `codextrace.tool.errors` | counter | Tool failures by tool and error type. |

## Privacy and Content Capture

Default behavior should be conservative:

- hash prompts and completions by default
- redact tool arguments by default
- truncate large content
- support explicit opt-in for raw message capture
- support custom redaction hooks
- store external content references instead of large span attributes
- avoid exporting secrets from shell output or repository files

## Compatibility Notes

OpenTelemetry GenAI semantic conventions are evolving. CodexTrace should version its schema and map internal fields to the closest current OpenTelemetry conventions at export time.

## Reference Concepts

This schema is informed by:

- OpenTelemetry GenAI semantic conventions for generation and agent spans.
- OpenAI Agents SDK tracing concepts for traces, spans, processors, exporters, and sensitive-data controls.
- OpenInference span kinds for LLM, tool, retriever, agent, evaluator, and guardrail workflows.
- Langfuse-style trace observations for generations, tool calls, retrieval, and evaluation.
