const $ = (selector) => document.querySelector(selector);

const els = {
  modeBadge: $("#modeBadge"),
  liteBanner: $("#liteBanner"),
  agentGrid: $("#agentGrid"),
  newAgentBtn: $("#newAgentBtn"),
  mcpList: $("#mcpList"),
  mcpForm: $("#mcpForm"),
  mcpName: $("#mcpName"),
  mcpCommand: $("#mcpCommand"),
  mcpArgs: $("#mcpArgs"),
  mcpUrl: $("#mcpUrl"),
  mcpEnabled: $("#mcpEnabled"),
  mcpEnv: $("#mcpEnv"),
  clearMcp: $("#clearMcp"),
  mcpMessage: $("#mcpMessage"),
  agentModal: $("#agentModal"),
  agentModalTitle: $("#agentModalTitle"),
  agentForm: $("#agentForm"),
  agentId: $("#agentId"),
  agentName: $("#agentName"),
  agentDescription: $("#agentDescription"),
  agentPrompt: $("#agentPrompt"),
  agentModel: $("#agentModel"),
  agentMcpOptions: $("#agentMcpOptions"),
  closeAgentModal: $("#closeAgentModal"),
  cancelAgent: $("#cancelAgent"),
  agentMessage: $("#agentMessage"),
  exportAllBtn: $("#exportAllBtn"),
  importBtn: $("#importBtn"),
  importFile: $("#importFile"),
  importMessage: $("#importMessage"),
  runModal: $("#runModal"),
  runModalTitle: $("#runModalTitle"),
  runForm: $("#runForm"),
  runAgentId: $("#runAgentId"),
  runMessage: $("#runMessage"),
  runWorkspace: $("#runWorkspace"),
  runAllowWrites: $("#runAllowWrites"),
  closeRunModal: $("#closeRunModal"),
  cancelRun: $("#cancelRun"),
  runTranscript: $("#runTranscript"),
  pendingWrites: $("#pendingWrites"),
  downloadRunBtn: $("#downloadRunBtn"),
  refreshHistory: $("#refreshHistory"),
  runHistory: $("#runHistory"),
  agentsStatus: $("#agentsStatus"),
  refreshAudit: $("#refreshAudit"),
  exportAuditBtn: $("#exportAuditBtn"),
  auditDecisionFilter: $("#auditDecisionFilter"),
  auditSearchInput: $("#auditSearchInput"),
  writeAudit: $("#writeAudit"),
  writeAuditMessage: $("#writeAuditMessage"),
};

let agents = [];
let mcpServers = [];
let lastRuns = [];
let activeRunId = null;
let activeRun = null;
let settings = { mode: "full" };

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function announce(message) {
  if (els.agentsStatus) els.agentsStatus.textContent = message;
}

async function api(path, options = {}) {
  const opts = { ...options, headers: { ...(options.headers || {}) } };
  if (options.body && typeof options.body !== "string") {
    opts.body = JSON.stringify(options.body);
  }
  opts.headers["Content-Type"] = "application/json";
  const response = await fetch(path, opts);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || data.message || "Request failed.");
  return data;
}

function updateMode() {
  const profile = settings.mode || "lite";
  const labels = { lite: "Lite / Core", agents: "Agents", full: "Full" };
  els.modeBadge.textContent = labels[profile] || "Lite / Core";
  els.liteBanner.classList.toggle("hidden", profile !== "lite");
  const mcpAdmin = document.querySelector(".mcp-admin");
  if (mcpAdmin) mcpAdmin.hidden = profile !== "full";
}

async function loadSettings() {
  try {
    settings = await api("/api/settings");
  } catch {
    settings = { mode: "lite" };
  }
  updateMode();
}

async function loadAgents() {
  try {
    agents = await api("/api/agents");
  } catch (error) {
    agents = [];
    els.agentGrid.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
    return;
  }
  renderAgents();
}

function renderAgents() {
  if (!agents.length) {
    els.agentGrid.innerHTML = '<p class="muted">No agents yet.</p>';
    return;
  }
  els.agentGrid.innerHTML = agents
    .map((agent) => {
      const tools = agent.tools?.length || 0;
      const mcps = agent.mcp_servers?.length || 0;
      return `
        <article class="agent-card" data-agent-id="${escapeHtml(agent.id)}">
          <div class="agent-card-head">
            <h3 tabindex="-1">${escapeHtml(agent.name)}</h3>
            <span class="mini-badge">${agent.is_preset ? "Preset" : "Custom"}</span>
          </div>
          <p>${escapeHtml(agent.description || "No description.")}</p>
          <div class="agent-meta">
            <span>${tools} tools</span>
            <span>${mcps} MCP</span>
            ${agent.model ? `<span>${escapeHtml(agent.model)}</span>` : ""}
          </div>
          <div class="row">
            <button class="ghost" type="button" data-run="${escapeHtml(agent.id)}">Run</button>
            ${agent.is_preset ? "" : `<button class="ghost" type="button" data-export="${escapeHtml(agent.id)}">Export</button><button class="ghost" type="button" data-delete="${escapeHtml(agent.id)}">Delete</button>`}
          </div>
        </article>`;
    })
    .join("");
}

async function loadMcp() {
  try {
    mcpServers = await api("/api/mcp/servers");
  } catch (error) {
    mcpServers = [];
    els.mcpList.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
    return;
  }
  renderMcp();
  renderAgentMcpOptions();
}

function renderMcp() {
  if (!mcpServers.length) {
    els.mcpList.innerHTML = '<p class="muted">No MCP servers yet.</p>';
    return;
  }
  els.mcpList.innerHTML = mcpServers
    .map(
      (server) => `
        <div class="mcp-row">
          <div>
            <strong>${escapeHtml(server.name)}</strong>
            <span>${server.url ? escapeHtml(server.url) : escapeHtml(server.command || "stdio")}</span>
          </div>
          <div class="row">
            <button class="ghost" type="button" data-test-mcp="${escapeHtml(server.id)}">Test</button>
            <button class="ghost" type="button" data-delete-mcp="${escapeHtml(server.id)}">Delete</button>
          </div>
        </div>`,
    )
    .join("");
}

function renderAgentMcpOptions() {
  if (!mcpServers.length) {
    els.agentMcpOptions.innerHTML = '<span class="muted">No MCP servers configured.</span>';
    return;
  }
  els.agentMcpOptions.innerHTML = mcpServers
    .map(
      (server) =>
        `<label><input type="checkbox" value="${escapeHtml(server.id)}" /> ${escapeHtml(server.name)}</label>`,
    )
    .join("");
}

function openAgentModal(agent = null, trigger = null) {
  els.agentId.value = agent?.id || "";
  els.agentModalTitle.textContent = agent ? "Edit agent" : "New agent";
  els.agentName.value = agent?.name || "";
  els.agentDescription.value = agent?.description || "";
  els.agentPrompt.value = agent?.system_prompt || "";
  els.agentModel.value = agent?.model || "";
  document.querySelectorAll('#agentForm input[type="checkbox"][value^="guia_"]').forEach((box) => {
    box.checked = agent ? (agent.tools || []).includes(box.value) : box.value === "guia_read_file";
  });
  const selected = new Set(agent?.mcp_servers || []);
  document.querySelectorAll('#agentMcpOptions input[type="checkbox"]').forEach((box) => {
    box.checked = selected.has(box.value);
  });
  els.agentMessage.textContent = "";
  GuiaModal.open(els.agentModal, trigger);
}

function openNewAgentModal() {
  openAgentModal(null, els.newAgentBtn);
}

function closeAgentModal() {
  GuiaModal.close(els.agentModal);
}

async function saveAgent(event) {
  event.preventDefault();
  const agentId = els.agentId.value;
  const tools = [...document.querySelectorAll('#agentForm input[type="checkbox"][value^="guia_"]')]
    .filter((box) => box.checked)
    .map((box) => box.value);
  const mcpServers = [...document.querySelectorAll('#agentMcpOptions input[type="checkbox"]')]
    .filter((box) => box.checked)
    .map((box) => box.value);
  const payload = {
    name: els.agentName.value.trim(),
    description: els.agentDescription.value.trim(),
    system_prompt: els.agentPrompt.value.trim(),
    model: els.agentModel.value.trim(),
    tools,
    mcp_servers: mcpServers,
  };
  try {
    if (agentId) {
      await api(`/api/agents/${agentId}`, { method: "PATCH", body: payload });
    } else {
      await api("/api/agents", { method: "POST", body: payload });
    }
    closeAgentModal();
    await loadAgents();
    if (agentId) focusAgent(agentId);
    else announce("Agent created.");
  } catch (error) {
    els.agentMessage.textContent = error.message;
  }
}

function focusAgent(agentId) {
  const card = Array.from(els.agentGrid.querySelectorAll(".agent-card")).find(
    (node) => node.dataset.agentId === agentId,
  );
  const heading = card?.querySelector("h3");
  if (heading) heading.focus();
}

async function deleteAgent(agentId) {
  if (!confirm("Delete this custom agent?")) return;
  try {
    await api(`/api/agents/${agentId}`, { method: "DELETE" });
    await loadAgents();
    announce("Agent deleted.");
    els.newAgentBtn.focus();
  } catch (error) {
    alert(error.message);
  }
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

async function exportAllAgents() {
  try {
    const data = await api("/api/agents/export");
    const stamp = new Date().toISOString().slice(0, 10);
    downloadJson(`guiaagent-agents-${stamp}.json`, data);
    els.importMessage.textContent = `Exported ${data.agents.length} custom agent(s).`;
  } catch (error) {
    els.importMessage.textContent = error.message;
  }
}

async function exportSingleAgent(agentId) {
  try {
    const data = await api(`/api/agents/${agentId}/export`);
    downloadJson(`guiaagent-agent-${data.slug}.json`, data);
  } catch (error) {
    alert(error.message);
  }
}

async function importAgentFile(file) {
  if (!file) return;
  let payload;
  try {
    payload = JSON.parse(await file.text());
  } catch {
    els.importMessage.textContent = "That file is not valid JSON.";
    return;
  }
  els.importMessage.textContent = "Importing…";
  try {
    const data = await api("/api/agents/import", { method: "POST", body: { payload } });
    const parts = [];
    if (data.imported?.length) parts.push(`${data.imported.length} imported`);
    if (data.skipped?.length) parts.push(`${data.skipped.length} updated`);
    if (data.errors?.length) parts.push(`${data.errors.length} failed`);
    els.importMessage.textContent = `Import complete: ${parts.join(", ") || "nothing changed"}.`;
    await loadAgents();
  } catch (error) {
    els.importMessage.textContent = error.message;
  }
}

function openRunModal(agentId, trigger = null) {
  const agent = agents.find((item) => item.id === agentId);
  if (!agent) return;
  els.runAgentId.value = agent.id;
  els.runModalTitle.textContent = `Run · ${agent.name}`;
  els.runMessage.value = "";
  els.runWorkspace.value = "";
  els.runAllowWrites.checked = false;
  els.runTranscript.textContent = "";
  els.pendingWrites.classList.add("hidden");
  els.pendingWrites.innerHTML = "";
  els.runMessage.textContent = "";
  els.runHistory.innerHTML = "";
  activeRun = null;
  if (els.downloadRunBtn) els.downloadRunBtn.classList.add("hidden");
  loadRunHistory(agent.id);
  GuiaModal.open(els.runModal, trigger);
}

function closeRunModal() {
  GuiaModal.close(els.runModal);
}

function renderTranscript(data) {
  const transcript = formatTranscript(data.transcript) || "No transcript.";
  const steps = formatSteps(data.steps);
  els.runTranscript.textContent = steps ? `${transcript}\n\nSteps:\n${steps}` : transcript;
}

function formatSteps(steps) {
  if (!Array.isArray(steps) || !steps.length) return "";
  return steps
    .map((step) => {
      const tool = step.tool_name ? ` → ${step.tool_name}` : "";
      const args = step.tool_args ? ` ${JSON.stringify(step.tool_args)}` : "";
      let result = "";
      if (step.tool_result) {
        let value = step.tool_result;
        if (typeof value === "string") {
          try {
            value = JSON.parse(value);
          } catch {
            value = step.tool_result;
          }
        }
        if (step.tool_name === "guia_write_file" && value?.result) {
          const write = value.result;
          result = `\n   ${write.created ? "Created" : "Updated"} ${write.path}\n${write.diff || "(no changes)"}`;
        } else {
          result = `\n   result: ${
            typeof step.tool_result === "string"
              ? step.tool_result
              : JSON.stringify(step.tool_result)
          }`;
        }
      }
      return `step ${step.step}: ${step.role}${tool}${args}${result}`;
    })
    .join("\n");
}

function formatTranscript(transcript) {
  const lines = [];
  for (const item of transcript || []) {
    if (item.role === "tool") {
      lines.push(`[tool] ${item.content || ""}`);
    } else if (item.role === "assistant" && item.tool_calls?.length) {
      lines.push(`[assistant] ${item.content || ""}`);
      for (const call of item.tool_calls) {
        lines.push(`  -> ${call.function?.name} ${call.function?.arguments || ""}`);
      }
    } else {
      lines.push(`[${item.role}] ${item.content || ""}`);
    }
  }
  return lines.join("\n");
}

async function loadRunHistory(agentId) {
  lastRuns = [];
  els.runHistory.innerHTML = '<p class="muted">Loading past runs…</p>';
  try {
    const runs = await api(`/api/agents/${agentId}/runs`);
    lastRuns = runs;
    if (!runs.length) {
      els.runHistory.innerHTML = '<p class="muted">No past runs for this agent.</p>';
      return;
    }
    els.runHistory.innerHTML = runs
      .map(
        (run) => `
          <button class="run-row" type="button" data-history="${escapeHtml(run.id)}">
            <span>${escapeHtml(run.message || "")}</span>
            <strong>${escapeHtml(run.status || "")} · ${escapeHtml(run.step_count ?? 0)} steps · ${escapeHtml(run.tool_count ?? 0)} tools · ${escapeHtml(run.created_at || "")}</strong>
          </button>`,
      )
      .join("");
  } catch (error) {
    els.runHistory.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
  }
}

function showRunTranscript(run) {
  activeRun = run;
  activeRunId = run.id;
  if (els.downloadRunBtn) els.downloadRunBtn.classList.remove("hidden");
  const transcript = formatTranscript(run.transcript) || "No transcript.";
  const steps = formatSteps(run.steps);
  els.runMessage.textContent = `Past run · ${run.status || ""} · ${run.step_count ?? 0} steps · ${run.tool_count ?? 0} tools · ${run.created_at || ""}`;
  els.runTranscript.textContent = steps ? `${transcript}\n\nSteps:\n${steps}` : transcript;
  renderPendingWrites(run);
}

function formatDiffHtml(diff) {
  const text = String(diff || "");
  if (!text) return '<span class="diff-line">(no diff)</span>';
  return text
    .split("\n")
    .map((line) => {
      let cls = "diff-line";
      if (line.startsWith("+") && !line.startsWith("+++")) cls += " diff-add";
      else if (line.startsWith("-") && !line.startsWith("---")) cls += " diff-del";
      else if (line.startsWith("@@")) cls += " diff-hunk";
      return `<span class="${cls}">${escapeHtml(line)}</span>`;
    })
    .join("");
}

function renderPendingWrites(run) {
  if (!els.pendingWrites) return;
  const pending = (run.pending_writes || []).filter((item) => item.status === "pending");
  if (!pending.length) {
    els.pendingWrites.classList.add("hidden");
    els.pendingWrites.innerHTML = "";
    return;
  }
  els.pendingWrites.classList.remove("hidden");
  const batchBar =
    pending.length > 1
      ? `
        <div class="pending-batch-bar">
          <strong>${pending.length} pending write(s)</strong>
          <div class="row">
            <button class="ghost" type="button" data-reject-all="1">Reject all (${pending.length})</button>
            <button class="primary" type="button" data-approve-all="1">Approve all (${pending.length})</button>
          </div>
        </div>`
      : "";
  els.pendingWrites.innerHTML =
    batchBar +
    pending
      .map(
        (item) => `
          <div class="pending-write">
            <div class="row">
              <strong>${escapeHtml(item.tool_name)}</strong>
              <span>${escapeHtml(item.args?.path || "")}</span>
            </div>
            <pre>${formatDiffHtml(item.diff || "")}</pre>
            <div class="row">
              <button class="ghost" type="button" data-reject="${escapeHtml(item.id)}">Reject</button>
              <button class="primary" type="button" data-approve="${escapeHtml(item.id)}">Approve</button>
            </div>
          </div>`,
      )
      .join("");
}

async function resolveAllPendingWrites(action) {
  if (!activeRunId) return;
  let reason = null;
  if (action === "reject") {
    const answer = window.prompt(
      "Reason for rejecting all pending writes (optional):",
      "",
    );
    if (answer === null) return;
    reason = answer.trim() || null;
  }
  try {
    const endpoint =
      action === "approve"
        ? `/api/agent-runs/${activeRunId}/writes/approve-all`
        : `/api/agent-runs/${activeRunId}/writes/reject-all`;
    const updated = await api(endpoint, {
      method: "POST",
      body: action === "reject" ? { reason } : {},
    });
    showRunTranscript(updated);
  } catch (error) {
    els.runMessage.textContent = error.message;
  } finally {
    await loadWriteAudit();
  }
}

async function resolvePendingWrite(writeId, action) {
  if (!activeRunId) return;
  let reason = null;
  if (action === "reject") {
    const answer = window.prompt(
      "Reason for rejecting this write (optional):",
      "",
    );
    if (answer === null) return;
    reason = answer.trim() || null;
  }
  try {
    const updated = await api(
      `/api/agent-runs/${activeRunId}/writes/${writeId}/${action}`,
      {
        method: "POST",
        body: action === "reject" ? { reason } : {},
      },
    );
    showRunTranscript(updated);
  } catch (error) {
    els.runMessage.textContent = error.message;
  } finally {
    await loadWriteAudit();
  }
}

function auditFilterSuffix() {
  const params = new URLSearchParams();
  const decision = els.auditDecisionFilter?.value?.trim();
  const search = els.auditSearchInput?.value?.trim();
  if (decision) params.set("decision", decision);
  if (search) params.set("search", search);
  const query = params.toString();
  return query ? `&${query}` : "";
}

async function loadWriteAudit() {
  if (!els.writeAudit) return;
  try {
    const data = await api(`/api/write-decisions?limit=100${auditFilterSuffix()}`);
    const writes = data.writes || [];
    const summary = data.summary || {
      total: writes.length,
      approved: writes.filter((item) => item.status === "approved").length,
      rejected: writes.filter((item) => item.status === "rejected").length,
    };
    if (!writes.length) {
      els.writeAudit.innerHTML = '<p class="muted">No matching write decisions.</p>';
      els.writeAuditMessage.textContent = "0 decisions.";
      return;
    }
    els.writeAudit.innerHTML = writes
      .map((item) => {
        const path = item.args?.path || item.args?.file_path || "";
        const result =
          item.result && typeof item.result === "object"
            ? item.result.error || JSON.stringify(item.result)
            : "";
        const status = item.status === "approved" ? "approved" : "rejected";
        const when = formatAuditDate(item.decided_at || item.created_at);
        return `
          <div class="write-audit-item">
            <div class="write-audit-path"><strong>${escapeHtml(item.tool_name)}</strong> · ${escapeHtml(path)}</div>
            <div class="write-audit-meta">Run ${escapeHtml(item.run_id || "")} · ${escapeHtml(item.run_message || "")}</div>
            <div class="row">
              <span class="write-audit-status ${status}">${escapeHtml(status)}</span>
              <span class="write-audit-meta">${escapeHtml(when)}</span>
            </div>
            ${result ? `<div class="write-audit-meta" style="grid-column:1/-1">${escapeHtml(result)}</div>` : ""}
          </div>`;
      })
      .join("");
    els.writeAuditMessage.textContent =
      `${summary.total} decision(s) · ${summary.approved} approved · ${summary.rejected} rejected.`;
  } catch (error) {
    els.writeAudit.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
    els.writeAuditMessage.textContent = "";
  }
}

function formatAuditDate(value) {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

async function downloadAudit() {
  try {
    const data = await api(`/api/write-decisions/export?limit=500${auditFilterSuffix()}`);
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `guiaagent-write-audit-${new Date()
      .toISOString()
      .slice(0, 10)}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    els.writeAuditMessage.textContent = "Audit JSON downloaded.";
  } catch (error) {
    els.writeAuditMessage.textContent = error.message;
  }
}

function downloadRunTranscript() {
  if (!activeRun) return;
  const transcript = formatTranscript(activeRun.transcript) || "";
  const steps = formatSteps(activeRun.steps);
  const body = [
    `# Agent run ${activeRun.id}`,
    "",
    `- Status: ${activeRun.status || ""}`,
    `- Created: ${activeRun.created_at || ""}`,
    `- Request: ${activeRun.message || ""}`,
    `- Response: ${activeRun.response || ""}`,
    "",
    "## Transcript",
    "",
    transcript || "No transcript.",
    "",
    "## Steps",
    "",
    steps || "No steps.",
    "",
  ].join("\n");
  const blob = new Blob([body], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `guiaagent-run-${activeRun.id}.md`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

async function submitRun(event) {
  event.preventDefault();
  const message = els.runMessage.value.trim();
  if (!message) return;
  els.runMessage.textContent = "Running…";
  try {
    const data = await api(`/api/agents/${els.runAgentId.value}/run`, {
      method: "POST",
      body: {
        message,
        workspace_root: els.runWorkspace.value.trim() || ".",
        allow_writes: els.runAllowWrites.checked,
      },
    });
    els.runMessage.textContent = `${data.status} · ${Array.isArray(data.steps) ? data.steps.length : data.steps ?? 0} steps`;
    try {
      const detail = await api(`/api/agent-runs/${data.run_id}`);
      showRunTranscript(detail);
    } catch {
      renderTranscript(data);
    }
  } catch (error) {
    els.runMessage.textContent = error.message;
  }
}

async function saveMcp(event) {
  event.preventDefault();
  let env = {};
  if (els.mcpEnv.value.trim()) {
    try {
      env = JSON.parse(els.mcpEnv.value);
    } catch {
      els.mcpMessage.textContent = "Environment must be valid JSON.";
      return;
    }
  }
  const args = els.mcpArgs.value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  try {
    await api("/api/mcp/servers", {
      method: "POST",
      body: {
        name: els.mcpName.value.trim(),
        command: els.mcpCommand.value.trim() || null,
        args,
        env,
        url: els.mcpUrl.value.trim() || null,
        enabled: els.mcpEnabled.checked,
      },
    });
    els.mcpMessage.textContent = "MCP server added.";
    els.mcpForm.reset();
    els.mcpEnabled.checked = true;
    await loadMcp();
  } catch (error) {
    els.mcpMessage.textContent = error.message;
  }
}

async function testMcp(serverId) {
  els.mcpMessage.textContent = "Testing…";
  try {
    const data = await api(`/api/mcp/servers/${serverId}/test`, { method: "POST" });
    els.mcpMessage.textContent = `Connected. Tools: ${data.tools.map((tool) => tool.name).join(", ") || "none"}`;
  } catch (error) {
    els.mcpMessage.textContent = error.message;
  }
}

async function deleteMcp(serverId) {
  if (!confirm("Delete this MCP server?")) return;
  try {
    await api(`/api/mcp/servers/${serverId}`, { method: "DELETE" });
    await loadMcp();
  } catch (error) {
    alert(error.message);
  }
}

function bindEvents() {
  els.newAgentBtn.addEventListener("click", openNewAgentModal);
  els.exportAllBtn.addEventListener("click", exportAllAgents);
  els.importBtn.addEventListener("click", () => els.importFile.click());
  els.importFile.addEventListener("change", () => {
    const file = els.importFile.files?.[0];
    els.importFile.value = "";
    importAgentFile(file);
  });
  els.closeAgentModal.addEventListener("click", closeAgentModal);
  els.cancelAgent.addEventListener("click", closeAgentModal);
  els.agentForm.addEventListener("submit", saveAgent);
  els.agentGrid.addEventListener("click", (event) => {
    const run = event.target.closest("[data-run]");
    if (run) return openRunModal(run.dataset.run, run);
    const exportBtn = event.target.closest("[data-export]");
    if (exportBtn) return exportSingleAgent(exportBtn.dataset.export);
    const del = event.target.closest("[data-delete]");
    if (del) deleteAgent(del.dataset.delete);
  });
  els.runForm.addEventListener("submit", submitRun);
  els.refreshHistory.addEventListener("click", () => loadRunHistory(els.runAgentId.value));
  els.refreshAudit.addEventListener("click", loadWriteAudit);
  els.exportAuditBtn.addEventListener("click", downloadAudit);
  if (els.auditDecisionFilter) {
    els.auditDecisionFilter.addEventListener("change", loadWriteAudit);
  }
  if (els.auditSearchInput) {
    els.auditSearchInput.addEventListener("input", loadWriteAudit);
  }
  els.downloadRunBtn.addEventListener("click", downloadRunTranscript);
  els.runHistory.addEventListener("click", (event) => {
    const row = event.target.closest("[data-history]");
    if (!row) return;
    const run = lastRuns.find((item) => item.id === row.dataset.history);
    if (!run) return;
    els.runMessage.textContent = "Loading run…";
    api(`/api/agent-runs/${run.id}`)
      .then((detail) => showRunTranscript(detail))
      .catch((error) => {
        els.runMessage.textContent = error.message;
        showRunTranscript(run);
      });
  });
  els.pendingWrites.addEventListener("click", (event) => {
    const approveAll = event.target.closest("[data-approve-all]");
    if (approveAll) {
      resolveAllPendingWrites("approve");
      return;
    }
    const rejectAll = event.target.closest("[data-reject-all]");
    if (rejectAll) {
      resolveAllPendingWrites("reject");
      return;
    }
    const approve = event.target.closest("[data-approve]");
    if (approve) {
      resolvePendingWrite(approve.dataset.approve, "approve");
      return;
    }
    const reject = event.target.closest("[data-reject]");
    if (reject) resolvePendingWrite(reject.dataset.reject, "reject");
  });
  els.closeRunModal.addEventListener("click", closeRunModal);
  els.cancelRun.addEventListener("click", closeRunModal);
  els.mcpForm.addEventListener("submit", saveMcp);
  els.clearMcp.addEventListener("click", () => {
    els.mcpForm.reset();
    els.mcpEnabled.checked = true;
    els.mcpMessage.textContent = "";
  });
  els.mcpList.addEventListener("click", (event) => {
    const test = event.target.closest("[data-test-mcp]");
    if (test) return testMcp(test.dataset.testMcp);
    const del = event.target.closest("[data-delete-mcp]");
    if (del) deleteMcp(del.dataset.deleteMcp);
  });
}

async function init() {
  bindEvents();
  await loadSettings();
  const agentsEnabled = settings.mode === "agents" || settings.mode === "full";
  if (!agentsEnabled) {
    els.agentGrid.innerHTML =
      '<p class="muted">Core mode is active. Agents and MCP are disabled in this profile. Switch to Agents or Full in Settings to enable them.</p>';
    return;
  }
  const loads = [loadAgents()];
  if (settings.mode === "full") loads.push(loadMcp());
  await Promise.all(loads);
  await loadWriteAudit();
}

init();