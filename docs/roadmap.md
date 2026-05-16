# Roadmap

This roadmap prioritizes a useful OpenTelemetry-native foundation before advanced analytics.

## Phase 0: Documentation and Schema

- Define project vision.
- Define architecture layers.
- Define initial OpenTelemetry span schema.
- Document example workflows.
- Establish privacy and redaction principles.

## Phase 1: Python SDK Foundation

- Create `codextrace` Python package.
- Add workflow, agent, generation, tool call, validation, repository analysis, and repair loop context managers.
- Integrate with OpenTelemetry Python SDK.
- Support OTLP trace export.
- Add local JSON trace export for development.
- Add schema versioning.
- Add unit tests for span shape and parent-child relationships.

## Phase 2: Core Instrumentation

- Instrument OpenAI-compatible model calls.
- Add OpenAI Agents SDK tracing processor integration.
- Add shell command tracing.
- Add pytest tracing.
- Add Ruff tracing.
- Add mypy tracing.
- Add repository file-read and file-touch tracking APIs.
- Add redaction and content hashing hooks.

## Phase 3: Local Dashboard

- Build FastAPI backend.
- Add trace ingestion from local JSON and OTLP-derived stores.
- Build workflow timeline view.
- Build nested span waterfall.
- Build token analytics panels.
- Build validation and repair loop views.
- Build execution graph visualization.

## Phase 4: Repository-Aware Analytics

- Add repository summarization.
- Detect languages and frameworks.
- Track dependency graph traversal.
- Track semantic context retrieval.
- Connect retrieved files to generated patches.
- Add context effectiveness scoring.

## Phase 5: Failure Root Cause Analysis

- Classify validation failures.
- Detect retry cascades.
- Detect repeated failure signatures.
- Reconstruct causal chains.
- Attribute failures to missing context, bad tool output, model generation, validation constraints, or dependency mismatch.
- Add failure propagation graphs.

## Phase 6: AI Workflow Benchmarking

- Compare Codex, OpenAI Agents, Claude workflows, and other engineering agent systems.
- Track latency, correctness, repair efficiency, token efficiency, and validation success rate.
- Add benchmark reports.
- Add run-to-run diffing.
- Add regression detection for agent workflows.

## Phase 7: Production Readiness

- Add sampling controls.
- Add persistent storage options.
- Add authentication for dashboard deployments.
- Add multi-tenant project support.
- Add CI integration.
- Add governance telemetry.
- Add OpenTelemetry Collector examples.
- Add Grafana dashboard templates.

## Non-Goals for Early Releases

- Building a proprietary tracing backend before OTLP support.
- Storing raw prompts or source code by default.
- Optimizing for chatbot analytics before coding-agent workflows.
- Replacing existing OpenTelemetry infrastructure.

## Success Criteria

CodexTrace is successful when an engineer can inspect a failed autonomous coding workflow and quickly answer:

- what happened
- why it happened
- where the workflow spent time and tokens
- which validation step failed
- which repair attempts were made
- whether the workflow converged
- what should be improved in the agent, prompt, tool, or repository context strategy
