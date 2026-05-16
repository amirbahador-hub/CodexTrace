# Examples

These examples describe the intended SDK shape. APIs may change as the implementation is built.

## Basic Workflow Trace

```python
from codextrace import CodexTrace

trace = CodexTrace(service_name="repo-agent")

with trace.workflow("fix failing tests", repository=".") as workflow:
    with workflow.generation(
        model="example-coding-model",
        provider="openai",
        prompt="Find and fix the failing tests.",
        temperature=0.2,
    ) as generation:
        generation.set_usage(input_tokens=1842, output_tokens=612)

    with workflow.tool_call("shell", arguments={"cmd": "pytest"}):
        result = trace.shell.run("pytest")

    with workflow.validation("pytest", success=result.ok) as validation:
        validation.set_test_failures(result.failed_tests)
```

## Repository-Aware Trace

```python
from codextrace import CodexTrace

trace = CodexTrace(service_name="coding-agent")

with trace.workflow("implement telemetry schema", repository=".") as workflow:
    with workflow.repository_analysis() as repo:
        repo.set_summary(
            repository_size=1432,
            language="python",
            framework="fastapi",
            dependency_count=48,
        )
        repo.record_files_read([
            "pyproject.toml",
            "src/codextrace/sdk.py",
            "src/codextrace/exporters.py",
        ])

    with workflow.tool_call("edit_file", arguments={"path": "src/codextrace/sdk.py"}):
        workflow.record_files_touched(["src/codextrace/sdk.py"])
```

## Repair Loop Trace

```python
from codextrace import CodexTrace

trace = CodexTrace(service_name="autonomous-coder")

with trace.workflow("repair typecheck failure", repository=".") as workflow:
    with workflow.validation("mypy", success=False) as validation:
        validation.set_type_errors(3)

    with workflow.repair_loop(
        repair_strategy="targeted_patch",
        failure_reason="type_errors",
    ) as repair:
        for iteration in range(1, 4):
            with repair.iteration(iteration):
                with repair.generation(
                    model="example-coding-model",
                    provider="openai",
                    prompt="Fix the mypy errors.",
                ):
                    pass

                with repair.validation("mypy", success=(iteration == 3)):
                    pass

        repair.set_convergence_result("converged")
```

## OpenTelemetry Export

```python
from codextrace import configure_codextrace

configure_codextrace(
    service_name="codextrace-example",
    otlp_endpoint="http://localhost:4317",
    environment="local",
)
```

Intended local stack:

```bash
docker compose up otel-collector tempo grafana
python examples/basic_workflow.py
```

## FastAPI Dashboard

```bash
codextrace dashboard --trace-store ./traces --port 8080
```

Planned dashboard views:

- workflow timeline
- nested span waterfall
- token analytics
- repair loop analysis
- validation failure explorer
- repository context map
- execution graph visualization

## Example Trace Hierarchy

```text
codextrace.workflow fix failing tests
  codextrace.agent coder
    gen_ai.chat example-coding-model
    codextrace.repository_analysis
    gen_ai.execute_tool search_files
    gen_ai.execute_tool edit_file
    codextrace.validation pytest
    codextrace.repair_loop targeted_patch
      gen_ai.chat example-coding-model
      gen_ai.execute_tool edit_file
      codextrace.validation pytest
```

## Questions a Trace Should Answer

- Which model calls were made?
- Which tools were called?
- Which repository files were inspected?
- Which files were changed?
- Which validation command failed?
- How many repair iterations were needed?
- How many tokens were spent before convergence?
- Did the final workflow pass validation?
