const $ = (selector) => document.querySelector(selector);

const els = {
  modeBadge: $("#modeBadge"),
  langBtn: $("#langBtn"),
  settingsBtn: $("#settingsBtn"),
  input: $("#input"),
  agentSelect: $("#agentSelect"),
  templateSelect: $("#templateSelect"),
  contextFiles: $("#contextFiles"),
  sampleBtn: $("#sampleBtn"),
  runBtn: $("#runBtn"),
  formError: $("#formError"),
  history: $("#history"),
  importBackupBtn: $("#importBackupBtn"),
  importBackupFile: $("#importBackupFile"),
  importReplace: $("#importReplace"),
  exportAllBtn: $("#exportAllBtn"),
  importMessage: $("#importMessage"),
  memoryList: $("#memoryList"),
  memoryForm: $("#memoryForm"),
  memoryKey: $("#memoryKey"),
  memoryValue: $("#memoryValue"),
  memoryMessage: $("#memoryMessage"),
  usedMemories: $("#usedMemories"),
  usedMemoriesList: $("#usedMemoriesList"),
  memoryHistory: $("#memoryHistory"),
  followupPanel: $("#followupPanel"),
  followupNote: $("#followupNote"),
  followupDraft: $("#followupDraft"),
  followupSubject: $("#followupSubject"),
  createFollowup: $("#createFollowup"),
  saveFollowup: $("#saveFollowup"),
  copyFollowup: $("#copyFollowup"),
  followupMessage: $("#followupMessage"),
  quoteOptionsPanel: $("#quoteOptionsPanel"),
  quoteOptionsNote: $("#quoteOptionsNote"),
  createQuoteOptions: $("#createQuoteOptions"),
  quoteOptionsList: $("#quoteOptionsList"),
  quoteOptionsMessage: $("#quoteOptionsMessage"),
  templateManager: $("#templateManager"),
  templateForm: $("#templateForm"),
  templateId: $("#templateId"),
  templateName: $("#templateName"),
  templatePromptEs: $("#templatePromptEs"),
  templatePromptEn: $("#templatePromptEn"),
  templateSubmit: $("#templateSubmit"),
  templateCancel: $("#templateCancel"),
  templateMessage: $("#templateMessage"),
  templateList: $("#templateList"),
  empty: $("#empty"),
  result: $("#result"),
  sessionTitle: $("#sessionTitle"),
  statusBadge: $("#statusBadge"),
  summary: $("#summary"),
  extraction: $("#extraction"),
  deliverablesList: $("#deliverablesList"),
  missingWrap: $("#missingWrap"),
  missingList: $("#missingList"),
  draft: $("#draft"),
  draftNote: $("#draftNote"),
  approveNote: $("#approveNote"),
  approvalMeta: $("#approvalMeta"),
  changesBtn: $("#changesBtn"),
  changesNote: $("#changesNote"),
  changesMeta: $("#changesMeta"),
  revisionsBtn: $("#revisionsBtn"),
  revisionsPanel: $("#revisionsPanel"),
  refreshRevisions: $("#refreshRevisions"),
  revisionsList: $("#revisionsList"),
  revisionDiff: $("#revisionDiff"),
  revisionDiffBody: $("#revisionDiffBody"),
  closeRevisionDiff: $("#closeRevisionDiff"),
  activityList: $("#activityList"),
  copyBtn: $("#copyBtn"),
  saveBtn: $("#saveBtn"),
  approveBtn: $("#approveBtn"),
  exportBtn: $("#exportBtn"),
  exportJsonBtn: $("#exportJsonBtn"),
  duplicateBtn: $("#duplicateBtn"),
  renameBtn: $("#renameBtn"),
  nextSteps: $("#nextSteps"),
  settingsModal: $("#settingsModal"),
  closeSettings: $("#closeSettings"),
  baseUrl: $("#baseUrl"),
  model: $("#model"),
  apiKey: $("#apiKey"),
  localeSelect: $("#localeSelect"),
  modeSelect: $("#modeSelect"),
  mockToggle: $("#mockToggle"),
  testSettings: $("#testSettings"),
  saveSettings: $("#saveSettings"),
  localPreset: $("#localPreset"),
  localModelNote: $("#localModelNote"),
  settingsMessage: $("#settingsMessage"),
  agentLabel: $("#agentLabel"),
  templateLabel: $("#templateLabel"),
  liteNote: $("#liteNote"),
};

const hasAgentSelect = Boolean(els.agentSelect);
const hasTemplateSelect = Boolean(els.templateSelect);
const hasModeSelect = Boolean(els.modeSelect);

const I18N = {
  es: {
    tagline: "Trabajo guiado, sin curva de aprendizaje.",
    settings: "Ajustes",
    newWork: "Nuevo trabajo",
    inputLabel: "Pega la petición del cliente",
    inputPlaceholder:
      "Ej.: Necesito una landing page para mi estudio de arquitectura, con formulario y blog. Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN.",
    sample: "Usar ejemplo",
    run: "Crear borrador",
    creating: "Creando…",
    history: "Historial",
    noHistory: "Todavía no hay sesiones.",
    importBackup: "Importar JSON",
    importBackupSuccess: "Respaldo importado.",
    importBackupReplaced: "Respaldo reemplazado.",
    importBackupError: "No se pudo importar el respaldo.",
    replaceExisting: "Reemplazar sesión existente",
    exportAll: "Exportar todo",
    exportAllSuccess: "Respaldo completo exportado.",
    sessionsImported: "sesiones importadas",
    sessionsReplaced: "sustituidas",
    templatesImported: "plantillas importadas",
    memoriesImported: "memorias importadas",
    emptyTitle: "Empieza con una petición real",
    emptyText:
      "Pega un brief, un correo o un mensaje. Guia extrae el alcance y prepara un borrador para que lo revises.",
    resultEyebrow: "Sesión en revisión",
    whatToldMe: "Qué me contaste",
    deliverables: "Entregables",
    missing: "Falta confirmar",
    draftReady: "Borrador listo",
    copy: "Copiar",
    save: "Guardar cambios",
    approve: "Aprobar",
    export: "Exportar",
    next: "Siguiente paso",
    nothingSent: "Nada se envió automáticamente. Revisa y aprueba tú.",
    followupNote: "Nota de seguimiento",
    followupPlaceholder: "Ej.: pasar a la llamada del viernes",
    createFollowup: "Crear seguimiento",
    followupDraft: "Borrador de seguimiento",
    saveFollowup: "Guardar seguimiento",
    followupCreated: "Seguimiento creado.",
    followupSaved: "Seguimiento guardado.",
    followupCopied: "Seguimiento copiado.",
    followupError: "No se pudo crear el seguimiento.",
    quoteOptionsNote: "Nota para las opciones",
    quoteOptionsPlaceholder: "Ej.: priorizar precio",
    createQuoteOptions: "Crear opciones de precio",
    quoteOptionsEmpty: "Aún no hay opciones de precio.",
    quoteOptionsRecommended: "Recomendada",
    quoteOptionsCreated: "Opciones de precio creadas.",
    quoteOptionsError: "No se pudieron crear las opciones de precio.",
    selectOption: "Seleccionar",
    selectedOption: "Seleccionada",
    optionSelected: "Opcion de precio seleccionada.",
    applyToDraft: "Aplicar al borrador",
    draftUpdatedWithQuote: "Borrador actualizado con la opción seleccionada.",
    close: "Cerrar",
    settingsIntro:
      "Tu clave se guarda en el almacén seguro del sistema. Demo mode no necesita clave.",
    baseUrl: "Base URL",
    model: "Modelo",
    apiKey: "API key",
    apiKeyPlaceholder: "No configurada",
    outputLanguage: "Idioma de salida",
    demoMode: "Demo mode (sin modelo)",
    test: "Probar conexión",
    saveSettings: "Guardar",
    inputRequired: "Escribe o pega una petición primero.",
    saved: "Cambios guardados.",
    approved: "Borrador aprobado y listo para exportar.",
    approveNote: "Nota de aprobación (opcional)",
    approveNotePlaceholder: "Ej.: revisado con el cliente",
    approvedAt: "Aprobado el",
    approvalNote: "Nota:",
    requestChanges: "Pedir cambios",
    changesNote: "Cambios solicitados (opcional)",
    changesNotePlaceholder: "Ej.: faltan dos casos de uso",
    changesRequested: "Cambios solicitados. Edita el borrador y aprueba o guarda.",
    changesAt: "Cambios solicitados el",
    revisions: "Revisiones",
    refreshRevisions: "Refrescar",
    revisionsEmpty: "No hay borradores anteriores.",
    restore: "Restaurar",
    restored: "Borrador restaurado.",
    compare: "Comparar",
    noChanges: "Sin cambios.",
    activityTitle: "Actividad de la sesión",
    activityEmpty: "Todavía no hay actividad registrada.",
    activityCreated: "Solicitud",
    activityExtraction: "Extracción",
    activityDraft: "Borrador",
    activityQuoteOptions: "Opciones de precio",
    activityFollowup: "Seguimiento",
    activityChangesRequested: "Cambios solicitados",
    activityApproved: "Aprobación",
    copied: "Borrador copiado.",
    settingsSaved: "Ajustes guardados.",
    localPreset: "Predefinido local (Ollama)",
    localPresetSaved: "Presupuesto local listo. Revisa la URL y el modelo.",
    localModelNote: "Para Ollama/LM Studio usa algo como http://127.0.0.1:11434/v1 y deja la clave vacía.",
    draftLoaded: "Borrador cargado. Edítalo y guarda cuando quieras.",
    exported: "Exportación descargada.",
    exportJson: "Exportar JSON",
    jsonExported: "JSON descargado.",
    sessionDuplicated: "Sesión duplicada.",
    renameSession: "Renombrar sesión",
    sessionRenamed: "Sesión renombrada.",
    renamePrompt: "Nuevo nombre para la sesión:",
    titleRequired: "El título no puede estar vacío.",
    statusRunning: "Creando",
    statusReady: "En revisión",
    statusApproved: "Aprobado",
    statusChangesRequested: "Cambios solicitados",
    statusError: "Error",
    labelsClient: "Cliente",
    labelsProject: "Proyecto",
    labelsDeadline: "Plazo",
    labelsBudget: "Presupuesto",
    labelsTone: "Tono",
    labelsTemplate: "Plantilla",
    labelsContext: "Archivos de contexto",
    contextFiles: "Archivos de contexto",
    contextFilesPlaceholder: "brief.txt, notas/precios.md",
    contextHelp:
      "Solo lectura. Se adjuntan al borrador; si un archivo no existe, se avisa.",
    template: "Plantilla",
    memory: "Memoria",
    memoryEmpty: "Todavía no hay memorias.",
    memoryKey: "Clave",
    memoryValue: "Valor",
    saveMemory: "Guardar",
    memoryDelete: "Quitar",
    memorySaved: "Memoria guardada.",
    memoryDeleted: "Memoria eliminada.",
    usedMemories: "Memoria usada",
    memoryHistory: "Historial",
    memoryNoVersions: "Sin versiones anteriores.",
    memoryRestored: "Memoria restaurada.",
    restore: "Restaurar",
    templateManager: "Guardar o editar una plantilla",
    templateId: "ID (opcional)",
    templateIdPlaceholder: "ej. cotizacion-premium",
    templateName: "Nombre",
    templateNamePlaceholder: "Landing page corporativa",
    templatePromptEs: "Prompt en español",
    templatePromptEsPlaceholder: "Añade un enfoque: mensaje claro y una llamada a la acción.",
    templatePromptEn: "Prompt in English",
    templatePromptEnPlaceholder: "Add a focus: clear message and one call to action.",
    templateSave: "Guardar plantilla",
    templateSaveChanges: "Guardar cambios",
    templateCancel: "Cancelar",
    templateSaved: "Plantilla guardada.",
    templateUpdated: "Plantilla actualizada.",
    templateDeleted: "Plantilla eliminada.",
    templateNoneSaved: "Aún no hay plantillas guardadas.",
    templateEdit: "Editar",
    templateDelete: "Eliminar",
    templateIncomplete: "Completa el nombre y los dos prompts para guardar la plantilla.",
    templateConfirmDelete: "¿Eliminar esta plantilla? Las sesiones que la usan seguirán guardadas.",
    quickStart: "Cómo funciona",
    quickStep1: "Pega la petición del cliente. Guia extrae cliente, proyecto, plazo y presupuesto.",
    quickStep2: "Revisa el borrador en el paso 2. Puedes editarlo y guardar cambios.",
    quickStep3: "Aprueba cuando estés conforme y exporta el archivo Markdown.",
    quickNote:
      "Modo Lite: sin gestión de agentes ni MCP. El modo se fija al arrancar con --lite.",
    fullApp: "Abrir la app completa",
  },
  en: {
    tagline: "Guided work, without the learning curve.",
    settings: "Settings",
    newWork: "New work",
    inputLabel: "Paste the client request",
    inputPlaceholder:
      "E.g.: I need a landing page for my architecture studio, with a form and a blog. I want it live by December 15. Budget around $40,000 MXN.",
    sample: "Use example",
    run: "Create draft",
    creating: "Creating…",
    history: "History",
    noHistory: "No sessions yet.",
    importBackup: "Import JSON",
    importBackupSuccess: "Backup imported.",
    importBackupReplaced: "Backup replaced.",
    importBackupError: "Could not import the backup.",
    replaceExisting: "Replace existing session",
    exportAll: "Export all",
    exportAllSuccess: "Full backup exported.",
    sessionsImported: "sessions imported",
    sessionsReplaced: "replaced",
    templatesImported: "templates imported",
    memoriesImported: "memories imported",
    emptyTitle: "Start with a real request",
    emptyText:
      "Paste a brief, an email, or a message. Guia extracts the scope and prepares a draft for you to review.",
    resultEyebrow: "Session under review",
    whatToldMe: "What I heard",
    deliverables: "Deliverables",
    missing: "Needs confirmation",
    draftReady: "Draft ready",
    copy: "Copy",
    save: "Save changes",
    approve: "Approve",
    export: "Export",
    next: "Next step",
    nothingSent: "Nothing is sent automatically. Review and approve it yourself.",
    followupNote: "Follow-up note",
    followupPlaceholder: "e.g. move to Friday's call",
    createFollowup: "Create follow-up",
    followupDraft: "Follow-up draft",
    saveFollowup: "Save follow-up",
    followupCreated: "Follow-up created.",
    followupSaved: "Follow-up saved.",
    followupCopied: "Follow-up copied.",
    followupError: "Could not create the follow-up.",
    quoteOptionsNote: "Note for the options",
    quoteOptionsPlaceholder: "e.g. prioritize price",
    createQuoteOptions: "Create price options",
    quoteOptionsEmpty: "No price options yet.",
    quoteOptionsRecommended: "Recommended",
    quoteOptionsCreated: "Price options created.",
    quoteOptionsError: "Could not create price options.",
    selectOption: "Select",
    selectedOption: "Selected",
    optionSelected: "Price option selected.",
    applyToDraft: "Apply to draft",
    draftUpdatedWithQuote: "Draft updated with the selected option.",
    close: "Close",
    settingsIntro:
      "Your key is stored in the system secure store. Demo mode does not need a key.",
    baseUrl: "Base URL",
    model: "Model",
    apiKey: "API key",
    apiKeyPlaceholder: "Not configured",
    outputLanguage: "Output language",
    demoMode: "Demo mode (no model)",
    test: "Test connection",
    saveSettings: "Save",
    inputRequired: "Add or paste a request first.",
    saved: "Changes saved.",
    approved: "Draft approved and ready to export.",
    approveNote: "Approval note (optional)",
    approveNotePlaceholder: "e.g. reviewed with client",
    approvedAt: "Approved at",
    approvalNote: "Note:",
    requestChanges: "Request changes",
    changesNote: "Changes requested (optional)",
    changesNotePlaceholder: "e.g. missing two use cases",
    changesRequested: "Changes requested. Edit the draft, then approve or save.",
    changesAt: "Changes requested at",
    revisions: "Revisions",
    refreshRevisions: "Refresh",
    revisionsEmpty: "No previous drafts yet.",
    restore: "Restore",
    restored: "Draft restored.",
    compare: "Compare",
    noChanges: "No changes.",
    activityTitle: "Session activity",
    activityEmpty: "No activity recorded yet.",
    activityCreated: "Request",
    activityExtraction: "Extraction",
    activityDraft: "Draft",
    activityQuoteOptions: "Price options",
    activityFollowup: "Follow-up",
    activityChangesRequested: "Changes requested",
    activityApproved: "Approval",
    copied: "Draft copied.",
    settingsSaved: "Settings saved.",
    localPreset: "Local preset (Ollama)",
    localPresetSaved: "Local preset ready. Check the URL and model.",
    localModelNote: "For Ollama/LM Studio, use something like http://127.0.0.1:11434/v1 and leave the key blank.",
    draftLoaded: "Draft loaded. Edit it and save whenever you like.",
    exported: "Export downloaded.",
    exportJson: "Export JSON",
    jsonExported: "JSON downloaded.",
    sessionDuplicated: "Session duplicated.",
    renameSession: "Rename session",
    sessionRenamed: "Session renamed.",
    renamePrompt: "New session name:",
    titleRequired: "Title cannot be empty.",
    statusRunning: "Creating",
    statusReady: "Under review",
    statusApproved: "Approved",
    statusChangesRequested: "Changes requested",
    statusError: "Error",
    labelsClient: "Client",
    labelsProject: "Project",
    labelsDeadline: "Deadline",
    labelsBudget: "Budget",
    labelsTone: "Tone",
    labelsTemplate: "Template",
    labelsContext: "Context files",
    contextFiles: "Context files",
    contextFilesPlaceholder: "brief.txt, notes/prices.md",
    contextHelp:
      "Read-only. Attached to the draft; a missing file is reported.",
    template: "Template",
    memory: "Memory",
    memoryEmpty: "No memories yet.",
    memoryKey: "Key",
    memoryValue: "Value",
    saveMemory: "Save",
    memoryDelete: "Remove",
    memorySaved: "Memory saved.",
    memoryDeleted: "Memory deleted.",
    usedMemories: "Memory used",
    memoryHistory: "History",
    memoryNoVersions: "No previous versions.",
    memoryRestored: "Memory restored.",
    restore: "Restore",
    templateManager: "Save or edit a template",
    templateId: "ID (optional)",
    templateIdPlaceholder: "e.g. premium-quote",
    templateName: "Name",
    templateNamePlaceholder: "Corporate landing page",
    templatePromptEs: "Prompt in Spanish",
    templatePromptEsPlaceholder: "Add a focus: clear message and one call to action.",
    templatePromptEn: "Prompt in English",
    templatePromptEnPlaceholder: "Add a focus: clear message and one call to action.",
    templateSave: "Save template",
    templateSaveChanges: "Save changes",
    templateCancel: "Cancel",
    templateSaved: "Template saved.",
    templateUpdated: "Template updated.",
    templateDeleted: "Template deleted.",
    templateNoneSaved: "No saved templates yet.",
    templateEdit: "Edit",
    templateDelete: "Delete",
    templateIncomplete: "Fill in the name and both prompts to save the template.",
    templateConfirmDelete: "Delete this template? Sessions that used it stay saved.",
    quickStart: "How it works",
    quickStep1: "Paste the client request. Guia extracts client, project, deadline, and budget.",
    quickStep2: "Review the draft in step 2. You can edit it and save changes.",
    quickStep3: "Approve when you're happy and export the Markdown file.",
    quickNote: "Lite mode: no agent or MCP management. The mode is fixed at startup with --lite.",
    fullApp: "Open the full app",
  },
};

const state = {
  settings: null,
  session: null,
  agents: [],
  templates: [],
  memories: [],
  editingTemplateId: null,
  memoryHistoryKey: null,
  memoryHistory: [],
  uiLocale: "es",
  dirty: false,
};

function t(key) {
  const dict = I18N[state.uiLocale] || I18N.es;
  return dict[key] || I18N.es[key] || key;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function api(path, options = {}) {
  const opts = { ...options, headers: { ...(options.headers || {}) } };
  if (options.body && typeof options.body !== "string") {
    opts.body = JSON.stringify(options.body);
  }
  opts.headers["Content-Type"] = "application/json";
  const response = await fetch(path, opts);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.message || "Request failed.");
  }
  return data;
}

function applyStaticTexts() {
  const dict = I18N[state.uiLocale] || I18N.es;
  document.documentElement.lang = state.uiLocale;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const value = dict[element.dataset.i18n];
    if (value) element.textContent = value;
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    const value = dict[element.dataset.i18nPlaceholder];
    if (value) element.placeholder = value;
  });
  els.langBtn.textContent = state.uiLocale === "es" ? "EN" : "ES";
}

function updateModeBadge() {
  const profile = state.settings?.mode || "lite";
  const labels = { lite: "Lite / Core", agents: "Agents", full: "Full" };
  const modeKind = state.settings?.mock ? "Demo" : "Live";
  const agentsEnabled = profile === "agents" || profile === "full";
  els.modeBadge.textContent = `${labels[profile] || "Lite / Core"} · ${modeKind}`;
  const agentsLink = document.querySelector(".nav-link");
  if (agentsLink) agentsLink.style.display = agentsEnabled ? "" : "none";
  if (els.agentLabel) els.agentLabel.hidden = !agentsEnabled;
  if (els.agentSelect) els.agentSelect.hidden = !agentsEnabled;
  if (els.liteNote) els.liteNote.hidden = profile !== "lite";
}

async function loadAgents() {
  if (!els.agentSelect) return;
  try {
    state.agents = await api("/api/agents");
    const current = els.agentSelect.value;
    els.agentSelect.innerHTML =
      '<option value="">General Assistant</option>' +
      state.agents
        .map(
          (agent) =>
            `<option value="${escapeHtml(agent.id)}">${escapeHtml(agent.name)}</option>`,
        )
        .join("");
    els.agentSelect.value = current;
  } catch (error) {
    state.agents = [];
  }
}

async function loadTemplates() {
  if (!els.templateSelect) return;
  try {
    state.templates = await api("/api/templates");
    const current = els.templateSelect.value;
    els.templateSelect.innerHTML =
      '<option value="">General</option>' +
      state.templates
        .map((template) => `<option value="${escapeHtml(template.id)}">${escapeHtml(template.name)}</option>`)
        .join("");
    els.templateSelect.value = current;
  } catch (error) {
    state.templates = [];
  }
}

function renderMemories() {
  if (!state.memories.length) {
    els.memoryList.innerHTML = `<p class="muted">${escapeHtml(t("memoryEmpty"))}</p>`;
    return;
  }
  els.memoryList.innerHTML = state.memories
    .map(
      (item, index) => `
        <div class="memory-item">
          <div><strong>${escapeHtml(item.key)}</strong><span>${escapeHtml(item.value)}</span></div>
          <div class="row">
            <button class="ghost memory-delete" type="button" data-memory-history="${index}">${escapeHtml(t("memoryHistory"))}</button>
            <button class="ghost memory-delete" type="button" data-memory-index="${index}">${escapeHtml(t("memoryDelete"))}</button>
          </div>
        </div>`,
    )
    .join("");
}

async function loadMemories() {
  if (!els.memoryList) return;
  try {
    state.memories = await api("/api/memories");
    renderMemories();
    els.memoryMessage.textContent = "";
  } catch (error) {
    els.memoryList.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
  }
}

async function saveMemory(event) {
  event.preventDefault();
  const key = els.memoryKey.value.trim();
  const value = els.memoryValue.value.trim();
  if (!key || !value) return;
  try {
    await api("/api/memories", { method: "PUT", body: { key, value } });
    els.memoryKey.value = "";
    els.memoryValue.value = "";
    els.memoryMessage.textContent = t("memorySaved");
    await loadMemories();
  } catch (error) {
    els.memoryMessage.textContent = error.message;
  }
}

async function deleteMemory(index) {
  const item = state.memories[index];
  if (!item) return;
  try {
    await api(`/api/memories/${encodeURIComponent(item.key)}`, { method: "DELETE" });
    els.memoryMessage.textContent = t("memoryDeleted");
    await loadMemories();
  } catch (error) {
    els.memoryMessage.textContent = error.message;
  }
}

async function loadMemoryHistory(key) {
  state.memoryHistoryKey = key;
  state.memoryHistory = [];
  els.memoryHistory.innerHTML = `<p class="muted">…</p>`;
  try {
    const data = await api(`/api/memories/${encodeURIComponent(key)}/history`);
    state.memoryHistory = data.versions || [];
    renderMemoryHistory();
  } catch (error) {
    els.memoryHistory.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
  }
}

function renderMemoryHistory() {
  if (!els.memoryHistory) return;
  if (!state.memoryHistory.length) {
    els.memoryHistory.innerHTML = `<p class="muted">${escapeHtml(t("memoryNoVersions"))}</p>`;
    return;
  }
  els.memoryHistory.innerHTML =
    `<p class="memory-history-title">${escapeHtml(t("memoryHistory"))} · ${escapeHtml(state.memoryHistoryKey)}</p>` +
    state.memoryHistory
      .map(
        (version, index) => `
          <div class="memory-history-item">
            <span>${escapeHtml(version.value)}</span>
            <small>${escapeHtml(version.created_at)}</small>
            <button class="ghost memory-delete" type="button" data-restore-memory="${index}">${escapeHtml(t("restore"))}</button>
          </div>`,
      )
      .join("");
}

async function restoreMemoryVersion(version) {
  if (!state.memoryHistoryKey) return;
  try {
    await api(`/api/memories/${encodeURIComponent(state.memoryHistoryKey)}`, {
      method: "PUT",
      body: { value: version.value },
    });
    els.memoryMessage.textContent = t("memoryRestored");
    await loadMemories();
    await loadMemoryHistory(state.memoryHistoryKey);
  } catch (error) {
    els.memoryMessage.textContent = error.message;
  }
}

function renderTemplateManager() {
  if (!els.templateList) return;
  const saved = (state.templates || []).filter((template) => template.source === "saved");
  if (!saved.length) {
    els.templateList.innerHTML = `<p class="muted">${escapeHtml(t("templateNoneSaved"))}</p>`;
    return;
  }
  els.templateList.innerHTML = saved
    .map(
      (template) => `
        <div class="template-item">
          <div>
            <strong>${escapeHtml(template.name)}</strong>
            ${template.description ? `<span class="muted">${escapeHtml(template.description)}</span>` : ""}
          </div>
          <div class="row">
            <button class="ghost" type="button" data-template-edit="${escapeHtml(template.id)}">${escapeHtml(t("templateEdit"))}</button>
            <button class="ghost" type="button" data-template-delete="${escapeHtml(template.id)}">${escapeHtml(t("templateDelete"))}</button>
          </div>
        </div>`,
    )
    .join("");
}

function resetTemplateForm() {
  state.editingTemplateId = null;
  if (!els.templateForm) return;
  els.templateForm.reset();
  els.templateId.value = "";
  els.templateId.readOnly = false;
  els.templateSubmit.textContent = t("templateSave");
  els.templateCancel.hidden = true;
}

function startEditTemplate(template) {
  state.editingTemplateId = template.id;
  els.templateId.value = template.id;
  els.templateId.readOnly = true;
  els.templateName.value = template.name;
  els.templatePromptEs.value = template.prompt?.es || "";
  els.templatePromptEn.value = template.prompt?.en || "";
  els.templateSubmit.textContent = t("templateSaveChanges");
  els.templateCancel.hidden = false;
  els.templateMessage.textContent = "";
  els.templateName.focus();
}

async function saveTemplate(event) {
  event.preventDefault();
  const name = els.templateName.value.trim();
  const promptEs = els.templatePromptEs.value.trim();
  const promptEn = els.templatePromptEn.value.trim();
  if (!name || !promptEs || !promptEn) {
    els.templateMessage.textContent = t("templateIncomplete");
    return;
  }
  const body = { name, prompt: { es: promptEs, en: promptEn } };
  try {
    if (state.editingTemplateId) {
      await api(`/api/templates/${encodeURIComponent(state.editingTemplateId)}`, {
        method: "PUT",
        body,
      });
      els.templateMessage.textContent = t("templateUpdated");
    } else {
      await api("/api/templates", { method: "POST", body });
      els.templateMessage.textContent = t("templateSaved");
    }
    resetTemplateForm();
    await loadTemplates();
    renderTemplateManager();
  } catch (error) {
    els.templateMessage.textContent = error.message;
  }
}

async function deleteTemplate(templateId) {
  if (!window.confirm(t("templateConfirmDelete"))) return;
  try {
    await api(`/api/templates/${encodeURIComponent(templateId)}`, { method: "DELETE" });
    if (state.editingTemplateId === templateId) resetTemplateForm();
    els.templateMessage.textContent = t("templateDeleted");
    await loadTemplates();
    renderTemplateManager();
  } catch (error) {
    els.templateMessage.textContent = error.message;
  }
}

function statusLabel(status) {
  const key = `status${status
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join("")}`;
  return t(key) || status;
}

function showFormError(message) {
  els.formError.textContent = message;
  els.formError.hidden = !message;
}

function focusResult() {
  if (els.sessionTitle && document.contains(els.sessionTitle)) els.sessionTitle.focus();
}

function renderExtraction(extraction) {
  const context = Array.isArray(extraction.context_files)
    ? extraction.context_files
    : [];
  const rows = [
    [t("labelsClient"), extraction.client_name],
    [t("labelsProject"), extraction.project],
    [t("labelsDeadline"), extraction.deadline],
    [t("labelsBudget"), extraction.budget],
    [t("labelsTone"), extraction.tone],
    [t("labelsTemplate"), extraction.template?.name || "General"],
  ];
  if (context.length) {
    const ok = context.filter((item) => item.ok).length;
    rows.push([t("labelsContext"), `${ok} / ${context.length}`]);
  }
  els.extraction.innerHTML = rows
    .map(
      ([label, value]) =>
        `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value || "—")}</dd></div>`,
    )
    .join("");

  const deliverables = Array.isArray(extraction.deliverables)
    ? extraction.deliverables
    : [];
  els.deliverablesList.innerHTML = deliverables
    .map((item) => `<li>${escapeHtml(item)}</li>`)
    .join("");

  const missing = Array.isArray(extraction.missing_info)
    ? extraction.missing_info
    : [];
  if (missing.length) {
    els.missingWrap.classList.remove("hidden");
    els.missingList.innerHTML = missing
      .map((item) => `<li>${escapeHtml(item)}</li>`)
      .join("");
  } else {
    els.missingWrap.classList.add("hidden");
  }
}

function renderSession(session) {
  if (!session) return;
  state.session = session;
  state.dirty = false;

  els.empty.classList.add("hidden");
  els.result.classList.remove("hidden");
  els.sessionTitle.textContent = session.title || "GuiaAgent";
  els.statusBadge.textContent = statusLabel(session.status);
  els.statusBadge.classList.toggle("approved", session.status === "approved");

  const extraction = session.extraction || {};
  els.summary.textContent = extraction.summary || "—";
  renderExtraction(extraction);

  const usedMemories = Array.isArray(session.memories_used) ? session.memories_used : [];
  if (usedMemories.length) {
    els.usedMemories.classList.remove("hidden");
    els.usedMemoriesList.innerHTML = usedMemories
      .map(
        (item) =>
          `<li><strong>${escapeHtml(item.key)}</strong> ${escapeHtml(item.value)}</li>`,
      )
      .join("");
  } else {
    els.usedMemories.classList.add("hidden");
    els.usedMemoriesList.innerHTML = "";
  }

  if (els.followupPanel) {
    els.followupPanel.classList.remove("hidden");
    const followup = session.followup;
    if (followup) {
      els.followupSubject.textContent = followup.subject || "";
      els.followupDraft.value = followup.body || "";
    } else {
      els.followupSubject.textContent = "";
      els.followupDraft.value = "";
    }
    els.followupMessage.textContent = "";
  }

  if (els.quoteOptionsPanel) {
    els.quoteOptionsPanel.classList.remove("hidden");
    renderQuoteOptions(session.quote_options);
  }

  if (els.activityList) renderActivity(session.activity);

  els.draft.value = session.draft?.body || "";
  els.draftNote.textContent =
    session.status === "approved"
      ? t("approved")
      : session.status === "changes_requested"
        ? t("changesRequested")
        : t("draftLoaded");

  if (els.approvalMeta) {
    if (session.status === "approved") {
      const locale = session.locale === "en" ? "en-US" : "es-MX";
      const date = session.approved_at
        ? new Date(session.approved_at).toLocaleString(locale)
        : "";
      const note = session.approval_note
        ? ` · ${escapeHtml(t("approvalNote"))} ${escapeHtml(session.approval_note)}`
        : "";
      els.approvalMeta.innerHTML = `<strong>${escapeHtml(t("approvedAt"))}</strong> ${escapeHtml(date)}${note}`;
      els.approvalMeta.hidden = false;
    } else {
      els.approvalMeta.innerHTML = "";
      els.approvalMeta.hidden = true;
    }
  }

  if (els.changesMeta) {
    if (session.status === "changes_requested") {
      const locale = session.locale === "en" ? "en-US" : "es-MX";
      const date = session.changes_requested_at
        ? new Date(session.changes_requested_at).toLocaleString(locale)
        : "";
      const note = session.changes_note
        ? ` · ${escapeHtml(t("approvalNote"))} ${escapeHtml(session.changes_note)}`
        : "";
      els.changesMeta.innerHTML = `<strong>${escapeHtml(t("changesAt"))}</strong> ${escapeHtml(date)}${note}`;
      els.changesMeta.hidden = false;
    } else {
      els.changesMeta.innerHTML = "";
      els.changesMeta.hidden = true;
    }
  }
}

async function loadHistory() {
  try {
    const sessions = await api("/api/sessions");
    if (!sessions.length) {
      els.history.innerHTML = `<p class="muted">${escapeHtml(t("noHistory"))}</p>`;
      return;
    }
    els.history.innerHTML = sessions
      .map(
        (session) => `
          <button class="history-item" type="button" data-id="${escapeHtml(session.id)}">
            <strong>${escapeHtml(session.title)}</strong>
            <span>${escapeHtml(statusLabel(session.status))} · ${escapeHtml(
              new Date(session.created_at).toLocaleDateString(),
            )}</span>
          </button>`,
      )
      .join("");
  } catch (error) {
    els.history.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
  }
}

async function loadSession(id) {
  try {
    const session = await api(`/api/sessions/${id}`);
    renderSession(session);
    els.duplicateBtn.disabled = false;
    els.renameBtn.disabled = false;
    focusResult();
  } catch (error) {
    showFormError(error.message);
  }
}

async function createSession() {
  const text = els.input.value.trim();
  if (!text) {
    showFormError(t("inputRequired"));
    return;
  }
  showFormError("");
  els.runBtn.disabled = true;
  els.runBtn.textContent = t("creating");
  try {
    const body = {
      input_text: text,
      locale: state.settings?.locale || "es",
    };
    if (hasAgentSelect) body.agent_id = els.agentSelect.value || null;
    if (hasTemplateSelect) body.template_id = els.templateSelect.value || null;
    if (els.contextFiles) {
      const files = els.contextFiles.value
        .split(/[\n,]+/)
        .map((item) => item.trim())
        .filter(Boolean);
      if (files.length) body.context_files = files;
    }
    const session = await api("/api/sessions", {
      method: "POST",
      body,
    });
    renderSession(session);
    await loadHistory();
    focusResult();
  } catch (error) {
    showFormError(error.message);
  } finally {
    els.runBtn.disabled = false;
    els.runBtn.textContent = t("run");
  }
}

async function saveDraft() {
  if (!state.session?.draft) return;
  try {
    const draft = { ...state.session.draft, body: els.draft.value };
    const updated = await api(`/api/sessions/${state.session.id}/draft`, {
      method: "POST",
      body: { draft },
    });
    state.session = updated;
    els.draftNote.textContent = t("saved");
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function approveDraft() {
  if (!state.session) return;
  try {
    const draft = { ...state.session.draft, body: els.draft.value };
    const updated = await api(`/api/sessions/${state.session.id}/approve`, {
      method: "POST",
      body: { draft, note: els.approveNote.value.trim() },
    });
    renderSession(updated);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function requestChangesDraft() {
  if (!state.session) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}/changes`, {
      method: "POST",
      body: { note: els.changesNote.value.trim() },
    });
    state.session = updated;
    renderSession(updated);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function loadRevisions() {
  if (!state.session) return;
  try {
    const revisions = await api(`/api/sessions/${state.session.id}/revisions`);
    if (!revisions.length) {
      els.revisionsList.innerHTML = `<li class="muted">${escapeHtml(t("revisionsEmpty"))}</li>`;
      return;
    }
    els.revisionsList.innerHTML = revisions
      .map(
        (revision) => `
          <li>
            <span>${escapeHtml(revision.draft?.subject || "")}</span>
            <button class="ghost" type="button" data-restore="${escapeHtml(revision.id)}">
              ${escapeHtml(t("restore"))}
            </button>
            <button class="ghost" type="button" data-compare="${escapeHtml(revision.id)}">
              ${escapeHtml(t("compare"))}
            </button>
          </li>`,
      )
      .join("");
  } catch (error) {
    els.revisionsList.innerHTML = `<li class="muted">${escapeHtml(error.message)}</li>`;
  }
}

async function compareRevision(revisionId) {
  if (!state.session) return;
  try {
    const data = await api(
      `/api/sessions/${state.session.id}/revisions/${revisionId}/diff`,
    );
    els.revisionDiffBody.textContent = data.diff || t("noChanges");
    els.revisionDiff.classList.remove("hidden");
  } catch (error) {
    els.revisionDiffBody.textContent = error.message;
    els.revisionDiff.classList.remove("hidden");
  }
}

async function restoreRevision(revisionId) {
  if (!state.session) return;
  try {
    const updated = await api(
      `/api/sessions/${state.session.id}/revisions/${revisionId}/restore`,
      { method: "POST" },
    );
    state.session = updated;
    renderSession(updated);
    els.draftNote.textContent = t("restored");
    await loadRevisions();
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function duplicateSession() {
  if (!state.session) return;
  try {
    const data = await api(`/api/sessions/${state.session.id}/duplicate`, {
      method: "POST",
    });
    await loadSession(data.session.id);
    await loadHistory();
    els.importMessage.textContent = t("sessionDuplicated");
  } catch (error) {
    showFormError(error.message);
  }
}

async function renameSession() {
  if (!state.session) return;
  const next = window.prompt(t("renamePrompt"), state.session.title);
  if (next === null) return;
  const title = next.trim();
  if (!title) {
    showFormError(t("titleRequired"));
    return;
  }
  try {
    const updated = await api(`/api/sessions/${state.session.id}`, {
      method: "PATCH",
      body: { title },
    });
    state.session.title = updated.title;
    els.sessionTitle.textContent = updated.title;
    await loadHistory();
    els.importMessage.textContent = t("sessionRenamed");
  } catch (error) {
    showFormError(error.message);
  }
}

async function exportJson() {
  if (!state.session) return;
  try {
    const response = await fetch(`/api/sessions/${state.session.id}/export.json`);
    if (!response.ok) throw new Error("Request failed.");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `guiaagent-${state.session.id.slice(0, 8)}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    els.draftNote.textContent = t("jsonExported");
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function exportAll() {
  try {
    const response = await fetch("/api/export");
    if (!response.ok) throw new Error("Request failed.");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `guiaagent-backup-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    els.importMessage.textContent = t("exportAllSuccess");
  } catch (error) {
    els.importMessage.textContent = error.message;
  }
}

async function importBackupFile(file) {
  try {
    const payload = JSON.parse(await file.text());
    const isBundle = Array.isArray(payload.sessions);
    const data = isBundle
      ? await api("/api/sessions/import-bundle", {
          method: "POST",
          body: { payload, replace: els.importReplace.checked },
        })
      : await api("/api/sessions/import", {
          method: "POST",
          body: { payload, replace: els.importReplace.checked },
        });
    if (isBundle) {
      const parts = [];
      if (data.imported) parts.push(`${data.imported} ${t("sessionsImported")}`);
      if (data.templates_imported) {
        parts.push(`${data.templates_imported} ${t("templatesImported")}`);
      }
      if (data.memories_imported) {
        parts.push(`${data.memories_imported} ${t("memoriesImported")}`);
      }
      const suffix = data.replaced
        ? ` · ${data.replaced} ${t("sessionsReplaced")}`
        : "";
      els.importMessage.textContent = `${parts.join(" · ")}${suffix}`;
      await loadHistory();
      if (data.session_ids?.length) await loadSession(data.session_ids[0]);
    } else {
      els.importMessage.textContent = data.replaced
        ? t("importBackupReplaced")
        : t("importBackupSuccess");
      await loadHistory();
      await loadSession(data.session.id);
    }
  } catch (error) {
    els.importMessage.textContent = error.message || t("importBackupError");
  } finally {
    els.importBackupFile.value = "";
  }
}

async function copyDraft() {
  try {
    await navigator.clipboard.writeText(els.draft.value);
    els.draftNote.textContent = t("copied");
  } catch {
    els.draftNote.textContent = "Copy failed; select the text manually.";
  }
}

async function createFollowup() {
  if (!state.session) return;
  els.followupMessage.textContent = "…";
  try {
    const updated = await api(`/api/sessions/${state.session.id}/followup`, {
      method: "POST",
      body: { note: els.followupNote.value.trim() },
    });
    state.session = updated;
    const followup = updated.followup;
    els.followupSubject.textContent = followup?.subject || "";
    els.followupDraft.value = followup?.body || "";
    els.followupMessage.textContent = t("followupCreated");
  } catch (error) {
    els.followupMessage.textContent = error.message || t("followupError");
  }
}

async function saveFollowupDraft() {
  if (!state.session?.followup) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}/followup`, {
      method: "PUT",
      body: {
        draft: {
          ...state.session.followup,
          body: els.followupDraft.value,
        },
      },
    });
    state.session = updated;
    els.followupMessage.textContent = t("followupSaved");
  } catch (error) {
    els.followupMessage.textContent = error.message;
  }
}

async function copyFollowupDraft() {
  try {
    await navigator.clipboard.writeText(els.followupDraft.value);
    els.followupMessage.textContent = t("followupCopied");
  } catch {
    els.followupMessage.textContent = "Copy failed; select the text manually.";
  }
}

function renderQuoteOptions(options) {
  if (!els.quoteOptionsList) return;
  if (!options || !Array.isArray(options.options) || !options.options.length) {
    els.quoteOptionsList.innerHTML = `<p class="muted">${escapeHtml(t("quoteOptionsEmpty"))}</p>`;
    return;
  }
  const selectedName = state.session?.selected_quote?.name;
  els.quoteOptionsList.innerHTML = options.options
    .map((option, index) => {
      const recommended = option.name === options.recommendation;
      const selected = option.name === selectedName;
      const steps = Array.isArray(option.next_steps) ? option.next_steps : [];
      return `
        <article class="quote-card ${recommended ? "recommended" : ""} ${selected ? "selected" : ""}">
          <h3>${escapeHtml(option.name)}${recommended ? ` <span class="mini-badge">${escapeHtml(t("quoteOptionsRecommended"))}</span>` : ""}</h3>
          <p>${escapeHtml(option.scope || "")}</p>
          <p class="quote-price">${escapeHtml(option.investment || "—")}</p>
          <p>${escapeHtml(option.timeline || "—")}</p>
          ${steps.length ? `<ul>${steps.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ul>` : ""}
          <button class="ghost select-option" type="button" data-option-index="${index}" ${selected ? "disabled" : ""}>
            ${escapeHtml(selected ? t("selectedOption") : t("selectOption"))}
          </button>
          <button class="ghost select-option" type="button" data-apply-index="${index}">
            ${escapeHtml(t("applyToDraft"))}
          </button>
        </article>`;
    })
    .join("");
}

function activityLabel(type) {
  const key = `activity${type
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join("")}`;
  return t(key) || type;
}

function renderActivity(activity) {
  if (!els.activityList) return;
  if (!Array.isArray(activity) || !activity.length) {
    els.activityList.innerHTML = `<li class="muted">${escapeHtml(t("activityEmpty"))}</li>`;
    return;
  }
  const locale = state.session?.locale === "en" ? "en-US" : "es-MX";
  els.activityList.innerHTML = activity
    .map((item) => {
      const date = item.at ? new Date(item.at).toLocaleString(locale) : "";
      const note = item.note
        ? ` · ${escapeHtml(t("approvalNote"))} ${escapeHtml(item.note)}`
        : "";
      return `<li><strong>${escapeHtml(activityLabel(item.type))}</strong><span>${escapeHtml(date)}</span>${note}</li>`;
    })
    .join("");
}

async function applyQuoteToDraft(index) {
  if (!state.session) return;
  try {
    const updated = await api(
      `/api/sessions/${state.session.id}/quote-options/apply`,
      { method: "POST", body: { index } },
    );
    state.session = updated;
    els.draft.value = updated.draft?.body || "";
    renderQuoteOptions(updated.quote_options);
    els.quoteOptionsMessage.textContent = t("draftUpdatedWithQuote");
  } catch (error) {
    els.quoteOptionsMessage.textContent = error.message;
  }
}

async function selectQuoteOption(index) {
  if (!state.session) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}/quote-options/select`, {
      method: "POST",
      body: { index },
    });
    state.session = updated;
    renderQuoteOptions(updated.quote_options);
    els.quoteOptionsMessage.textContent = t("optionSelected");
  } catch (error) {
    els.quoteOptionsMessage.textContent = error.message;
  }
}

async function createQuoteOptionsDraft() {
  if (!state.session) return;
  els.quoteOptionsMessage.textContent = "…";
  try {
    const updated = await api(`/api/sessions/${state.session.id}/quote-options`, {
      method: "POST",
      body: { note: els.quoteOptionsNote.value.trim() },
    });
    state.session = updated;
    renderQuoteOptions(updated.quote_options);
    els.quoteOptionsMessage.textContent = t("quoteOptionsCreated");
  } catch (error) {
    els.quoteOptionsMessage.textContent = error.message || t("quoteOptionsError");
  }
}

function download(filename, content) {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

async function exportDraft() {
  if (!state.session) return;
  try {
    const data = await api(`/api/sessions/${state.session.id}/export`, {
      method: "POST",
    });
    download(data.filename, data.content);
    els.draftNote.textContent = t("exported");
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

function openSettings(trigger) {
  els.baseUrl.value = state.settings?.base_url || "";
  els.model.value = state.settings?.model || "";
  els.apiKey.value = "";
  els.apiKey.placeholder = state.settings?.has_api_key
    ? t("apiKeyPlaceholder")
    : t("apiKeyPlaceholder");
  els.localeSelect.value = state.settings?.locale || "es";
  if (els.modeSelect) els.modeSelect.value = state.settings?.mode || "lite";
  els.mockToggle.checked = Boolean(state.settings?.mock);
  els.settingsMessage.textContent = "";
  GuiaModal.open(els.settingsModal, trigger || els.settingsBtn);
}

function closeSettings() {
  GuiaModal.close(els.settingsModal);
}

async function saveSettings() {
  const payload = {
    base_url: els.baseUrl.value.trim(),
    model: els.model.value.trim(),
    mock: els.mockToggle.checked,
    locale: els.localeSelect.value,
    mode: hasModeSelect ? els.modeSelect.value : state.settings?.mode || "lite",
    api_key: els.apiKey.value.trim() || null,
  };
  try {
    state.settings = await api("/api/settings", {
      method: "PUT",
      body: payload,
    });
    updateModeBadge();
    if (hasAgentSelect && (state.settings?.mode === "agents" || state.settings?.mode === "full")) {
      await loadAgents();
    }
    els.settingsMessage.textContent = t("settingsSaved");
  } catch (error) {
    els.settingsMessage.textContent = error.message;
  }
}

function applyLocalPreset() {
  els.baseUrl.value = "http://127.0.0.1:11434/v1";
  if (!els.model.value.trim()) els.model.value = "llama3.2";
  els.apiKey.value = "";
  els.mockToggle.checked = false;
  els.settingsMessage.textContent = t("localPresetSaved");
}

async function testSettings() {
  els.settingsMessage.textContent = "…";
  try {
    const data = await api("/api/settings/test", { method: "POST" });
    els.settingsMessage.textContent = data.message || "OK";
  } catch (error) {
    els.settingsMessage.textContent = error.message;
  }
}

function bindEvents() {
  els.runBtn.addEventListener("click", createSession);
  els.sampleBtn.addEventListener("click", () => {
    els.input.value =
      "Necesito una landing page para mi estudio de arquitectura, con formulario y blog. Quiero publicarla para la semana del 15 de diciembre. Presupuesto aproximado de $40,000 MXN.";
  });
  els.langBtn.addEventListener("click", () => {
    state.uiLocale = state.uiLocale === "es" ? "en" : "es";
    applyStaticTexts();
  });
  els.settingsBtn.addEventListener("click", () => openSettings(els.settingsBtn));
  els.closeSettings.addEventListener("click", closeSettings);
  els.settingsModal.addEventListener("click", (event) => {
    if (event.target === els.settingsModal) closeSettings();
  });
  els.saveSettings.addEventListener("click", saveSettings);
  els.localPreset.addEventListener("click", applyLocalPreset);
  els.testSettings.addEventListener("click", testSettings);
  els.copyBtn.addEventListener("click", copyDraft);
  els.saveBtn.addEventListener("click", saveDraft);
  els.approveBtn.addEventListener("click", approveDraft);
  els.changesBtn.addEventListener("click", requestChangesDraft);
  els.revisionsBtn.addEventListener("click", () => {
    const isHidden = els.revisionsPanel.classList.contains("hidden");
    els.revisionsPanel.classList.toggle("hidden", !isHidden);
    if (isHidden) loadRevisions();
  });
  els.refreshRevisions.addEventListener("click", loadRevisions);
  els.revisionsList.addEventListener("click", (event) => {
    const restore = event.target.closest("[data-restore]");
    if (restore) {
      restoreRevision(restore.dataset.restore);
      return;
    }
    const compare = event.target.closest("[data-compare]");
    if (compare) compareRevision(compare.dataset.compare);
  });
  els.closeRevisionDiff.addEventListener("click", () => {
    els.revisionDiff.classList.add("hidden");
  });
  els.exportBtn.addEventListener("click", exportDraft);
  els.exportJsonBtn.addEventListener("click", exportJson);
  els.duplicateBtn.addEventListener("click", duplicateSession);
  els.renameBtn.addEventListener("click", renameSession);
  els.createFollowup.addEventListener("click", createFollowup);
  els.saveFollowup.addEventListener("click", saveFollowupDraft);
  els.copyFollowup.addEventListener("click", copyFollowupDraft);
  els.createQuoteOptions.addEventListener("click", createQuoteOptionsDraft);
  els.quoteOptionsList.addEventListener("click", (event) => {
    const apply = event.target.closest("[data-apply-index]");
    if (apply) {
      applyQuoteToDraft(Number(apply.dataset.applyIndex));
      return;
    }
    const button = event.target.closest("[data-option-index]");
    if (button && !button.disabled) {
      selectQuoteOption(Number(button.dataset.optionIndex));
    }
  });
  els.draft.addEventListener("input", () => {
    state.dirty = true;
    els.draftNote.textContent = t("draftLoaded");
  });
  els.history.addEventListener("click", (event) => {
      const button = event.target.closest("[data-id]");
      if (button) loadSession(button.dataset.id);
    });
    els.importBackupBtn.addEventListener("click", () => els.importBackupFile.click());
      els.importBackupFile.addEventListener("change", () => {
        const file = els.importBackupFile.files?.[0];
        if (file) importBackupFile(file);
      });
      els.exportAllBtn.addEventListener("click", exportAll);
  if (els.memoryForm) els.memoryForm.addEventListener("submit", saveMemory);
  if (els.memoryList) {
    els.memoryList.addEventListener("click", (event) => {
      const historyButton = event.target.closest("[data-memory-history]");
      if (historyButton) {
        const item = state.memories[Number(historyButton.dataset.memoryHistory)];
        if (item) loadMemoryHistory(item.key);
        return;
      }
      const button = event.target.closest("[data-memory-index]");
      if (button) deleteMemory(Number(button.dataset.memoryIndex));
    });
  }
  if (els.memoryHistory) {
    els.memoryHistory.addEventListener("click", (event) => {
      const button = event.target.closest("[data-restore-memory]");
      if (button) restoreMemoryVersion(state.memoryHistory[Number(button.dataset.restoreMemory)]);
    });
  }
  if (els.templateForm) els.templateForm.addEventListener("submit", saveTemplate);
  if (els.templateCancel) {
    els.templateCancel.addEventListener("click", () => {
      resetTemplateForm();
      els.templateMessage.textContent = "";
    });
  }
  if (els.templateList) {
    els.templateList.addEventListener("click", (event) => {
      const edit = event.target.closest("[data-template-edit]");
      if (edit) {
        const template = (state.templates || []).find(
          (item) => item.id === edit.dataset.templateEdit,
        );
        if (template) startEditTemplate(template);
        return;
      }
      const remove = event.target.closest("[data-template-delete]");
      if (remove) deleteTemplate(remove.dataset.templateDelete);
    });
  }
}

async function init() {
  bindEvents();
  applyStaticTexts();
  try {
    state.settings = await api("/api/settings");
    updateModeBadge();
    if (hasAgentSelect) await loadAgents();
    if (hasTemplateSelect) await loadTemplates();
    if (els.memoryList) await loadMemories();
    if (els.templateList) renderTemplateManager();
  } catch (error) {
    els.settingsMessage.textContent = error.message;
  }
  await loadHistory();
}

init();