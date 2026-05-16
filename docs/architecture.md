# Architecture

CodexTrace is organized as a modular observability stack. Each layer can be adopted independently, but the full system is designed to reconstruct AI engineering workflows as distributed traces, execution graphs, validation timelines, and token analytics.

## System Overview

```mermaid
flowchart TD
    A[AI Coding Agent] --> B[Instrumentation Layer]
    B --> C[AI Workflow Tracing Layer]
    C --> D[Token Analytics Layer]
    C --> E[Agent Graph Reconstruction]
    C --> F[Repository Context Layer]
    C --> G[Validation and Repair Tracking]
    D --> H[OpenTelemetry Export Layer]
    E --> H
    F --> H
    G --> H
    H --> I[Jaeger / Tempo / Grafana / OTLP Backends]
    H --> J[CodexTrace FastAPI Dashboard]
    J --> K[Workflow Timeline]
    J --> L[Execution Graph]
    J --> M[Evaluation Layer]
```

## 1. Instrumentation Layer

The instrumentation layer captures events from agent runtimes, model providers, tool execution, shell commands, validators, and repository analysis.

Responsibilities:

- provide Python decorators and context managers for manual tracing
- integrate with OpenTelemetry tracer providers
- wrap OpenAI Agents, Codex-like workflows, and provider SDK calls
- capture shell execution, tool invocation, file edits, and validation commands
- redact, hash, or truncate sensitive prompt and completion content
- preserve parent-child span relationships across async and multi-agent workflows

Primary implementation targets:

- `codextrace-sdk`
- `codextrace-instrumentation-openai-agents`
- `codextrace-instrumentation-shell`
- `codextrace-instrumentation-repository`

## 2. AI Workflow Tracing Layer

The workflow tracing layer turns raw agent activity into semantically meaningful spans.

It models:

- agent runs
- model generations
- tool calls
- shell commands
- planning steps
- retrieval steps
- validation steps
- retries
- repair loops
- handoffs between agents

```mermaid
sequenceDiagram
    participant User
    participant Agent
    participant Model
    participant Tool
    participant Validator
    participant OTel

    User->>Agent: Start workflow
    Agent->>OTel: workflow span
    Agent->>Model: generation request
    Model-->>Agent: completion / tool request
    Agent->>OTel: AI generation span
    Agent->>Tool: execute tool
    Tool-->>Agent: result
    Agent->>OTel: tool call span
    Agent->>Validator: run tests / lint / typecheck
    Validator-->>Agent: failures
    Agent->>OTel: validation span
    Agent->>Model: repair attempt
    Agent->>OTel: repair loop span
```

## 3. Token Analytics Layer

The token analytics layer aggregates token usage and cost signals across traces.

It tracks:

- prompt tokens
- completion tokens
- total tokens
- context growth over time
- repeated or wasted context
- retrieval effectiveness
- model latency by token volume
- estimated cost by provider and model
- token usage per repair iteration

This layer should support both span attributes and metrics. Spans explain why a workflow consumed tokens; metrics explain how usage changes across workflows and time.

## 4. Agent Graph Reconstruction

The graph layer reconstructs the logical execution graph from traces.

It connects:

- agent spans
- model calls
- tool calls
- shell commands
- file edits
- validations
- retries
- handoffs
- dependencies between retrieved files and modified files

```mermaid
flowchart LR
    W[Workflow] --> A1[Planner Agent]
    A1 --> G1[Model Generation]
    G1 --> T1[Repository Search]
    T1 --> G2[Patch Generation]
    G2 --> S1[Shell Command]
    S1 --> V1[pytest]
    V1 -->|failed| R1[Repair Loop]
    R1 --> G3[Fix Generation]
    G3 --> V2[pytest]
    V2 -->|passed| Done[Converged]
```

## 5. Repository Context Layer

Repository-aware tracing captures the codebase context that shaped agent behavior.

It records:

- repository size
- primary languages
- framework detection
- dependency count
- files read
- files modified
- dependency graph traversal
- semantic search queries
- retrieved snippets
- architectural areas involved

The goal is to answer questions such as:

- Did the agent inspect the right files?
- Did the failure come from missing repository context?
- Which subsystems were involved in the workflow?
- Did retrieval improve or degrade the final result?

## 6. Validation and Repair Tracking

Validation and repair tracking makes autonomous correction loops visible.

It observes:

- test runs
- lint runs
- type checks
- build failures
- shell exit codes
- failure classification
- repair strategy
- retry count
- convergence result

Repair loops should be represented as explicit spans with child spans for the generation, tool calls, file edits, and validation runs inside each iteration.

## 7. OpenTelemetry Export Layer

CodexTrace exports telemetry through OpenTelemetry APIs and OTLP wherever possible.

Supported targets should include:

- OpenTelemetry Collector
- Jaeger
- Grafana Tempo
- Grafana dashboards
- vendor backends that accept OTLP
- local JSON export for development
- CodexTrace's own dashboard storage

CodexTrace should avoid vendor lock-in. Any CodexTrace-specific attributes should be namespaced under `codextrace.*` and remain compatible with generic OpenTelemetry backends.

## 8. Workflow Visualization Layer

The visualization layer is a FastAPI application with a dashboard for inspecting traces.

Views:

- workflow timeline
- nested span waterfall
- token usage over time
- retry and repair loop view
- tool-call chain view
- repository context map
- execution graph visualization
- validation failure explorer

The dashboard should work with local development traces first, then support remote OTLP backends and persisted trace stores.

## 9. Evaluation Layer

The evaluation layer compares workflows by reliability, cost, latency, and correctness.

Metrics:

- validation success rate
- repair efficiency
- convergence rate
- mean repair iterations
- latency distribution
- model cost
- token efficiency
- retrieval effectiveness
- failure recurrence

This layer turns traces into engineering feedback loops for improving agents, prompts, tools, and repository context strategies.

## Data Flow

```mermaid
flowchart LR
    Runtime[Agent Runtime] --> SDK[CodexTrace SDK]
    SDK --> OTel[OpenTelemetry SDK]
    OTel --> Collector[OTel Collector]
    Collector --> Backend[Jaeger / Tempo / Vendor OTLP]
    Collector --> Store[CodexTrace Trace Store]
    Store --> API[FastAPI Dashboard API]
    API --> UI[Timeline and Graph UI]
```
