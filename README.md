# CodexTrace

CodexTrace is an OpenTelemetry-native observability platform for AI coding agents and AI-native engineering workflows.

It provides distributed tracing, execution visibility, repair-loop analysis, token analytics, workflow debugging, and reusable instrumentation for:

- Codex workflows
- OpenAI Agents
- engineering copilots
- autonomous development systems
- multi-agent software engineering systems

CodexTrace is not a simple logging wrapper and it is not basic prompt tracing. It is designed to make AI agents observable, debuggable, measurable, and production-ready using the same operational ideas that made Datadog, New Relic, Jaeger, Grafana Tempo, and OpenTelemetry valuable for distributed systems.

## Why CodexTrace Exists

Traditional observability systems were designed for APIs, microservices, infrastructure, databases, queues, and background jobs.

AI engineering systems introduce different failure modes:

- prompt debugging
- tool-call visibility
- repair loops
- context explosion
- token inefficiency
- hallucination diagnosis
- workflow failures
- autonomous retries
- agent coordination visibility
- repository-aware context retrieval
- validation and test feedback loops

CodexTrace solves these problems using OpenTelemetry-based tracing and AI-native observability concepts. The goal is to make an autonomous coding workflow inspectable from the first prompt through model generations, tool calls, shell commands, repository analysis, validation failures, retry cascades, and final convergence.

## Core Features

### AI Workflow Tracing

Trace prompts, completions, tool calls, retries, validations, shell execution, repository analysis, and generated artifacts as parent-child OpenTelemetry spans.

### Repository-Aware Tracing

Track files touched, architecture areas involved, dependency graph traversal, semantic context retrieval, and codebase state that influenced an agent decision.

### Validation and Repair Visibility

Observe pytest runs, Ruff runs, mypy runs, autonomous retries, fix attempts, validation failures, and convergence loops.

### Token Analytics

Measure token usage, context growth, token waste, retrieval effectiveness, latency distribution, and model cost across workflows.

### Agent Graph Visualization

Visualize workflow execution, multi-agent coordination, tool-call chains, repair loops, and dependency relationships.

## What Is Implemented Now

This repository now contains a runnable MVP:

- Python SDK with context managers for workflows, agents, generations, tool calls, shell commands, validations, repository analysis, and repair loops
- OpenTelemetry span mirroring with optional OTLP or console export
- in-memory and SQLite trace stores for local development
- FastAPI JSON API with span/workflow ingestion endpoints
- browser dashboard with workflow list, summary metrics, and span timeline
- demo trace generator
- tests for parent-child trace shape, token analytics, validation failures, and repair loops

## Run It

Create an environment and install the project:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Start the dashboard:

```bash
codextrace-dashboard
```

Then open `http://127.0.0.1:8000`.

Run the demo workflow without the dashboard:

```bash
codextrace-demo
```

Run tests:

```bash
python -m pytest
```

By default the dashboard persists local traces in `.codextrace/traces.sqlite3`. For a throwaway in-memory dashboard, run:

```bash
CODEXTRACE_MEMORY_ONLY=1 codextrace-dashboard
```

To choose a different SQLite database:

```bash
CODEXTRACE_DB=/tmp/codextrace.sqlite3 codextrace-dashboard
```

## SDK Example

```python
from codextrace import CodexTracer

tracer = CodexTracer()

with tracer.workflow("fix_type_errors", workflow_id="example-run"):
    with tracer.agent("codex", role="coder"):
        with tracer.generation(
            model="example-coding-model",
            provider="example-provider",
            prompt="Fix failing type checks",
            completion="Patch type annotations and rerun mypy",
            input_tokens=1200,
            output_tokens=240,
            latency_ms=840,
            context_size=5000,
            temperature=0.1,
        ):
            pass

        with tracer.validation("mypy", success=True, type_errors=0, command="mypy src", exit_code=0):
            pass

print(tracer.store.get_workflow("example-run").to_dict())
```

## Send Spans To The Dashboard

For local development, use a composite store to keep a local copy and submit spans to a running dashboard:

```python
from codextrace import CodexTracer, CompositeTraceStore, HttpTraceStore, InMemoryTraceStore

local = InMemoryTraceStore()
remote = HttpTraceStore("http://127.0.0.1:8000/api/spans")
tracer = CodexTracer(CompositeTraceStore(local, remote))
```

The dashboard also accepts a full workflow payload at `POST /api/workflows` with a `spans` array using the same shape returned by `TraceSpan.to_dict()`.

## Planned Components

- persistent storage
- OTLP collector ingestion
- richer workflow timeline visualization
- deeper token analytics
- retry analysis dashboards
- execution graph visualization
- integrations for Codex, OpenAI Agents, and other agent frameworks

## Design Philosophy

CodexTrace should feel like:

> OpenTelemetry for AI-native engineering systems.

It should not become another chatbot analytics tool, another prompt logger, or another dashboard wrapper. The focus is observability, workflow intelligence, engineering reliability, debugging, distributed tracing, autonomous execution visibility, and AI systems infrastructure.

## Documentation

- [Architecture](docs/architecture.md)
- [Vision](docs/vision.md)
- [OpenTelemetry Schema](docs/otel-schema.md)
- [Examples](docs/examples.md)
- [Roadmap](docs/roadmap.md)

## Reference Concepts

CodexTrace is designed around current OpenTelemetry GenAI semantic conventions, OpenAI Agents SDK tracing concepts, OpenInference-style span kinds, and LLM observability systems such as Langfuse. The project should treat those systems as reference points while keeping the core schema OpenTelemetry-native and provider-agnostic.

## Status

CodexTrace is an early runnable MVP. The current implementation is suitable for local development, SDK iteration, and dashboard prototyping. It is not yet a production trace store.

## License

License information will be added before the first release.
