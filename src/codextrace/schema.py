"""CodexTrace span names and OpenTelemetry attribute keys."""

from enum import StrEnum


class SpanKind(StrEnum):
    WORKFLOW = "workflow"
    AGENT = "agent"
    GENERATION = "generation"
    TOOL_CALL = "tool_call"
    SHELL = "shell"
    VALIDATION = "validation"
    REPOSITORY_ANALYSIS = "repository_analysis"
    REPAIR_LOOP = "repair_loop"


class Attr:
    WORKFLOW_ID = "codextrace.workflow.id"
    WORKFLOW_NAME = "codextrace.workflow.name"
    SPAN_KIND = "codextrace.span.kind"
    AGENT_ID = "codextrace.agent.id"
    AGENT_NAME = "codextrace.agent.name"
    AGENT_ROLE = "codextrace.agent.role"
    STEP_INDEX = "codextrace.step.index"
    PARENT_STEP_ID = "codextrace.parent_step.id"

    PROVIDER = "gen_ai.provider.name"
    MODEL = "gen_ai.request.model"
    OPERATION = "gen_ai.operation.name"
    INPUT_TOKENS = "gen_ai.usage.input_tokens"
    OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
    TOKEN_COUNT = "codextrace.token_count"
    LATENCY_MS = "codextrace.latency_ms"
    PROMPT_HASH = "codextrace.prompt_hash"
    COMPLETION_HASH = "codextrace.completion_hash"
    CONTEXT_SIZE = "codextrace.context_size"
    RETRY_COUNT = "codextrace.retry_count"
    TEMPERATURE = "gen_ai.request.temperature"
    COST_USD = "codextrace.cost.usd"

    TOOL_NAME = "gen_ai.tool.name"
    TOOL_NAME_QUERY = "codextrace.tool_name"
    EXECUTION_TIME_MS = "codextrace.execution_time_ms"
    TOOL_ARGUMENTS = "codextrace.tool.arguments"
    TOOL_RESULT_HASH = "codextrace.tool.result_hash"
    SUCCESS = "codextrace.success"

    VALIDATOR = "codextrace.validator"
    LINT_ERRORS = "codextrace.lint_errors"
    TEST_FAILURES = "codextrace.test_failures"
    TYPE_ERRORS = "codextrace.type_errors"
    VALIDATION_COMMAND = "codextrace.validation.command"
    VALIDATION_EXIT_CODE = "codextrace.validation.exit_code"
    SHELL_COMMAND = "process.command"
    SHELL_EXIT_CODE = "process.exit_code"
    SHELL_STDOUT_HASH = "codextrace.shell.stdout_hash"
    SHELL_STDERR_HASH = "codextrace.shell.stderr_hash"

    REPOSITORY_SIZE = "codextrace.repository_size"
    FRAMEWORK = "codextrace.framework"
    LANGUAGE = "codextrace.language"
    DEPENDENCY_COUNT = "codextrace.dependency_count"
    FILES_READ = "codextrace.files_read"
    FILES_TOUCHED = "codextrace.files_touched"

    ITERATION_COUNT = "codextrace.iteration_count"
    REPAIR_STRATEGY = "codextrace.repair_strategy"
    FAILURE_REASON = "codextrace.failure_reason"
    CONVERGENCE_RESULT = "codextrace.convergence_result"

    ERROR_TYPE = "error.type"
    EXCEPTION_TYPE = "exception.type"
    EXCEPTION_MESSAGE = "exception.message"


SPAN_NAMES = {
    SpanKind.WORKFLOW: "codextrace.workflow",
    SpanKind.AGENT: "codextrace.agent",
    SpanKind.GENERATION: "gen_ai.chat",
    SpanKind.TOOL_CALL: "gen_ai.execute_tool",
    SpanKind.SHELL: "codextrace.shell",
    SpanKind.VALIDATION: "codextrace.validation",
    SpanKind.REPOSITORY_ANALYSIS: "codextrace.repository_analysis",
    SpanKind.REPAIR_LOOP: "codextrace.repair_loop",
}
