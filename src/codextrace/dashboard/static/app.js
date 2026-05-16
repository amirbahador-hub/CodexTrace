const state = {
  workflows: [],
  selectedWorkflowId: null,
};

const fmt = new Intl.NumberFormat();

function metric(label, value) {
  return `<div class="metric"><strong>${value}</strong><span>${label}</span></div>`;
}

function duration(ms) {
  if (ms == null) return "running";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}

async function json(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

async function load() {
  const [analytics, workflows] = await Promise.all([json("/api/analytics"), json("/api/workflows")]);
  state.workflows = workflows;
  state.selectedWorkflowId = state.selectedWorkflowId || workflows[0]?.workflow_id;
  renderMetrics(analytics);
  renderWorkflows();
  if (state.selectedWorkflowId) {
    await renderWorkflowDetail(state.selectedWorkflowId);
  }
}

function renderMetrics(analytics) {
  document.getElementById("metrics").innerHTML = [
    metric("Workflows", fmt.format(analytics.workflow_count)),
    metric("Spans", fmt.format(analytics.span_count)),
    metric("Generations", fmt.format(analytics.generation_count)),
    metric("Tool Calls", fmt.format(analytics.tool_call_count)),
    metric("Total Tokens", fmt.format(analytics.total_tokens)),
    metric("Repair Iterations", fmt.format(analytics.repair_iteration_count)),
  ].join("");
}

function renderWorkflows() {
  const root = document.getElementById("workflows");
  root.innerHTML = state.workflows
    .map((workflow) => {
      const active = workflow.workflow_id === state.selectedWorkflowId ? " active" : "";
      return `<button class="workflow-item${active}" data-id="${workflow.workflow_id}">
        ${workflow.name}
        <span>${workflow.status} · ${workflow.span_count} spans · ${duration(workflow.duration_ms)}</span>
      </button>`;
    })
    .join("");

  root.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", async () => {
      state.selectedWorkflowId = button.dataset.id;
      renderWorkflows();
      await renderWorkflowDetail(state.selectedWorkflowId);
    });
  });
}

async function renderWorkflowDetail(workflowId) {
  const workflow = await json(`/api/workflows/${workflowId}`);
  document.getElementById("workflow-title").textContent = workflow.name;
  document.getElementById("workflow-meta").textContent =
    `${workflow.workflow_id} · ${workflow.status} · ${duration(workflow.duration_ms)}`;

  const maxDuration = Math.max(...workflow.spans.map((span) => span.duration_ms || 1), 1);
  document.getElementById("timeline").innerHTML = workflow.spans
    .map((span) => {
      const indent = span.parent_span_id ? 18 : 0;
      const width = Math.max(3, ((span.duration_ms || 1) / maxDuration) * 100);
      return `<div class="span-row">
        <div class="span-name" style="padding-left:${indent}px" title="${span.name}">${span.name}</div>
        <div class="span-bar-track"><div class="span-bar" style="width:${width}%"></div></div>
        <div class="kind">${span.kind}</div>
        <div class="status ${span.status}">${span.status}</div>
      </div>`;
    })
    .join("");
}

document.getElementById("reset-demo").addEventListener("click", async () => {
  await json("/api/demo/reset", { method: "POST" });
  state.selectedWorkflowId = "demo-workflow";
  await load();
});

load().catch((error) => {
  document.getElementById("timeline").innerHTML = `<p>${error.message}</p>`;
});
