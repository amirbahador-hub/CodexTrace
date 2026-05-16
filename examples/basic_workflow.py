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
