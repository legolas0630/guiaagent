const $ = (selector) => document.querySelector(selector);

const els = {
  modeBadge: $("#modeBadge"),
  paletteBtn: $("#paletteBtn"),
  commandPalette: $("#commandPalette"),
  closePalette: $("#closePalette"),
  commandPaletteInput: $("#commandPaletteInput"),
  commandPaletteList: $("#commandPaletteList"),
  langBtn: $("#langBtn"),
  settingsBtn: $("#settingsBtn"),
  analyticsBar: $("#analyticsBar"),
  input: $("#input"),
  agentSelect: $("#agentSelect"),
  templateSelect: $("#templateSelect"),
  clientSelect: $("#clientSelect"),
  clientManager: $("#clientManager"),
  clientForm: $("#clientForm"),
  clientName: $("#clientName"),
  clientCompany: $("#clientCompany"),
  clientCurrency: $("#clientCurrency"),
  clientNotes: $("#clientNotes"),
  clientMessage: $("#clientMessage"),
  clientList: $("#clientList"),
  contextFiles: $("#contextFiles"),
  browseContextBtn: $("#browseContextBtn"),
  contextBrowser: $("#contextBrowser"),
  sampleBtn: $("#sampleBtn"),
  runBtn: $("#runBtn"),
  formError: $("#formError"),
  history: $("#history"),
  historySearch: $("#historySearch"),
  historyTagFilter: $("#historyTagFilter"),
  historyStatusFilter: $("#historyStatusFilter"),
  snippetForm: $("#snippetForm"),
  snippetTitle: $("#snippetTitle"),
  snippetCategory: $("#snippetCategory"),
  snippetBody: $("#snippetBody"),
  snippetMessage: $("#snippetMessage"),
  snippetList: $("#snippetList"),
  snippetInsertSelect: $("#snippetInsertSelect"),
  insertSnippetBtn: $("#insertSnippetBtn"),
  pinSessionBtn: $("#pinSessionBtn"),
  sessionTagsInput: $("#sessionTagsInput"),
  saveTagsBtn: $("#saveTagsBtn"),
  importBackupBtn: $("#importBackupBtn"),
  importBackupFile: $("#importBackupFile"),
  importReplace: $("#importReplace"),
  exportAllBtn: $("#exportAllBtn"),
  exportCsvBtn: $("#exportCsvBtn"),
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
  createFollowupSequence: $("#createFollowupSequence"),
  followupSequenceList: $("#followupSequenceList"),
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
  exportHtmlBtn: $("#exportHtmlBtn"),
  exportJsonBtn: $("#exportJsonBtn"),
  checklistPanel: $("#checklistPanel"),
  checklistList: $("#checklistList"),
  addChecklistForm: $("#addChecklistForm"),
  addChecklistInput: $("#addChecklistInput"),
  paymentPresetSelect: $("#paymentPresetSelect"),
  createPaymentSchedule: $("#createPaymentSchedule"),
  paymentScheduleList: $("#paymentScheduleList"),
  changeOrderForm: $("#changeOrderForm"),
  changeOrderRequest: $("#changeOrderRequest"),
  changeOrderPrice: $("#changeOrderPrice"),
  changeOrderTimeline: $("#changeOrderTimeline"),
  changeOrderList: $("#changeOrderList"),
  timeLogForm: $("#timeLogForm"),
  timeLogDesc: $("#timeLogDesc"),
  timeLogMinutes: $("#timeLogMinutes"),
  timeLogSummary: $("#timeLogSummary"),
  timeLogList: $("#timeLogList"),
  duplicateBtn: $("#duplicateBtn"),
  renameBtn: $("#renameBtn"),
  deleteSessionBtn: $("#deleteSessionBtn"),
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
    createFollowupSequence: "Crear secuencia (3 pasos)",
    followupSequenceCreated: "Secuencia de seguimiento creada.",
    followupSequenceError: "No se pudo crear la secuencia.",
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
    quoteCompareTier: "Opción",
    quoteCompareInvestment: "Inversión",
    quoteCompareTimeline: "Plazo",
    quoteCompareScope: "Alcance",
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
    createFollowupSequence: "Create 3-step sequence",
    followupSequenceCreated: "Follow-up sequence created.",
    followupSequenceError: "Could not create follow-up sequence.",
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
    quoteCompareTier: "Tier",
    quoteCompareInvestment: "Investment",
    quoteCompareTimeline: "Timeline",
    quoteCompareScope: "Scope",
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
  pt: {
    subtitle: "Fluxo guiado para freelancers e pequenas equipes",
    eyebrow: "GuiaAgent",
    headline: "Transforme um pedido em uma proposta clara.",
    intro: "Cole o pedido do cliente. Guia extrai o escopo, sinaliza lacunas e cria um rascunho pronto para revisar.",
    requestLabel: "Pedido do cliente",
    requestPlaceholder: "Ex.: Preciso de uma landing page para meu estúdio...",
    sample: "Usar exemplo",
    run: "Preparar rascunho",
    running: "Preparando rascunho…",
    resultEyebrow: "Sessão em revisão",
    whatToldMe: "O que entendi",
    deliverables: "Entregáveis",
    missing: "Falta confirmar",
    usedMemories: "Memória usada",
    draftReady: "Rascunho pronto",
    copy: "Copiar",
    copied: "Copiado.",
    save: "Salvar alterações",
    saved: "Alterações salvas.",
    approve: "Aprovar",
    approved: "Aprovado.",
    requestChanges: "Pedir alterações",
    changesRequested: "Alterações solicitadas.",
    export: "Exportar",
    exportJson: "Exportar JSON",
    duplicateSession: "Duplicar sessão",
    renameSession: "Renomear sessão",
    revisions: "Revisões",
    next: "Próximo passo",
    nothingSent: "Nada foi enviado automaticamente. Revise e aprove você mesmo.",
    followupNote: "Nota de acompanhamento",
    followupPlaceholder: "Ex.: confirmar reunião de sexta",
    createFollowup: "Criar acompanhamento",
    createFollowupSequence: "Criar sequência (3 passos)",
    followupSequenceCreated: "Sequência de acompanhamento criada.",
    followupSequenceError: "Não foi possível criar a sequência.",
    followupDraft: "Rascunho de acompanhamento",
    saveFollowup: "Salvar acompanhamento",
    followupCreated: "Acompanhamento criado.",
    followupSaved: "Acompanhamento salvo.",
    followupCopied: "Acompanhamento copiado.",
    followupError: "Não foi possível criar o acompanhamento.",
    quoteOptionsNote: "Nota para as opções",
    quoteOptionsPlaceholder: "Ex.: priorizar preço",
    createQuoteOptions: "Criar opções de preço",
    quoteOptionsEmpty: "Ainda não há opções de preço.",
    quoteOptionsRecommended: "Recomendada",
    quoteOptionsCreated: "Opções de preço criadas.",
    quoteOptionsError: "Não foi possível criar as opções de preço.",
    quoteCompareTier: "Opção",
    quoteCompareInvestment: "Investimento",
    quoteCompareTimeline: "Prazo",
    quoteCompareScope: "Escopo",
    selectOption: "Selecionar",
    selectedOption: "Selecionada",
    optionSelected: "Opção de preço selecionada.",
    applyToDraft: "Aplicar ao rascunho",
    draftUpdatedWithQuote: "Rascunho atualizado com a opção selecionada.",
    close: "Fechar",
    settings: "Configurações",
    baseUrl: "Base URL",
    model: "Modelo",
    apiKey: "API key",
    outputLanguage: "Idioma de saída",
    draftLoaded: "Rascunho pronto para editar.",
    emptyTitle: "Comece com um pedido real",
    emptyText: "Cole um briefing, e-mail ou mensagem. Guia extrai o escopo e prepara um rascunho para revisão.",
    recent: "Trabalhos recentes",
    activityTitle: "Atividade da sessão",
    activityEmpty: "Sem atividade registrada.",
  },
};

const state = {
  settings: null,
  session: null,
  agents: [],
  templates: [],
  clients: [],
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
  const nextLabel = { es: "EN", en: "PT", pt: "ES" };
  els.langBtn.textContent = nextLabel[state.uiLocale] || "EN";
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
    renderFollowupSequence(session.followup_sequence);
  }

  if (els.quoteOptionsPanel) {
    els.quoteOptionsPanel.classList.remove("hidden");
    renderQuoteOptions(session.quote_options);
  }
  renderChecklist(session.checklist);
  renderPaymentSchedule(session.payment_schedule);
  renderChangeOrders(session.change_orders);
  loadTimeEntries(session.id);

  if (els.activityList) renderActivity(session.activity);
  if (els.pinSessionBtn) {
    els.pinSessionBtn.disabled = false;
    els.pinSessionBtn.textContent = session.pinned ? "Desfijar" : "Fijar";
  }
  if (els.sessionTagsInput) {
    els.sessionTagsInput.value = Array.isArray(session.tags) ? session.tags.join(", ") : "";
  }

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
    const params = new URLSearchParams();
    const search = els.historySearch?.value?.trim();
    const status = els.historyStatusFilter?.value?.trim();
    const tag = els.historyTagFilter?.value?.trim();
    if (search) params.set("search", search);
    if (status) params.set("status", status);
    if (tag) params.set("tag", tag);
    const query = params.toString();
    const sessions = await api(`/api/sessions${query ? `?${query}` : ""}`);
    state.sessions = sessions;
    if (!sessions.length) {
      els.history.innerHTML = `<p class="muted">${escapeHtml(t("noHistory"))}</p>`;
      return;
    }
    els.history.innerHTML = sessions
      .map(
        (session) => `
          <button class="history-item" type="button" data-id="${escapeHtml(session.id)}">
            <strong>${session.pinned ? "★ " : ""}${escapeHtml(session.title)}</strong>
            <span>${escapeHtml(statusLabel(session.status))} · ${escapeHtml(
              new Date(session.created_at).toLocaleDateString(),
            )}${Array.isArray(session.tags) && session.tags.length ? ` · #${escapeHtml(session.tags.join(" #"))}` : ""}</span>
          </button>`,
      )
      .join("");
  } catch (error) {
    els.history.innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
  }
}

async function deleteCurrentSession() {
  if (!state.session) return;
  if (!window.confirm("Delete this session?")) return;
  try {
    await api(`/api/sessions/${state.session.id}`, { method: "DELETE" });
    state.session = null;
    els.result.classList.add("hidden");
    els.empty.classList.remove("hidden");
    els.duplicateBtn.disabled = true;
    els.renameBtn.disabled = true;
    if (els.deleteSessionBtn) els.deleteSessionBtn.disabled = true;
    await loadHistory();
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function browseWorkspaceFiles(dirPath = ".") {
  if (!els.contextBrowser) return;
  els.contextBrowser.classList.remove("hidden");
  els.contextBrowser.innerHTML = '<span class="muted">…</span>';
  try {
    const data = await api(
      `/api/workspace/files?path=${encodeURIComponent(dirPath)}`,
    );
    const entries = data.entries || [];
    const parentBtn =
      data.path && data.path !== "."
        ? `<button class="ghost context-chip" type="button" data-browse-dir="${escapeHtml(data.path.includes("/") ? data.path.slice(0, data.path.lastIndexOf("/")) : ".")}">← ..</button>`
        : "";
    if (!entries.length) {
      els.contextBrowser.innerHTML = `${parentBtn}<span class="muted">No files found.</span>`;
      return;
    }
    els.contextBrowser.innerHTML =
      parentBtn +
      entries
        .map((entry) =>
          entry.is_dir
            ? `<button class="ghost context-chip" type="button" data-browse-dir="${escapeHtml(entry.path)}">📁 ${escapeHtml(entry.name)}</button>`
            : `<button class="ghost context-chip" type="button" data-pick-file="${escapeHtml(entry.path)}">+ ${escapeHtml(entry.name)}</button>`,
        )
        .join("");
  } catch (error) {
    els.contextBrowser.innerHTML = `<span class="muted">${escapeHtml(error.message)}</span>`;
  }
}

async function loadSession(id) {
  try {
    const session = await api(`/api/sessions/${id}`);
    renderSession(session);
    els.duplicateBtn.disabled = false;
    els.renameBtn.disabled = false;
    if (els.deleteSessionBtn) els.deleteSessionBtn.disabled = false;
    focusResult();
  } catch (error) {
    showFormError(error.message);
  }
}

async function loadClients() {
  try {
    state.clients = await api("/api/clients");
    renderClients();
  } catch (error) {
    if (els.clientMessage) els.clientMessage.textContent = error.message;
  }
}

function renderClients() {
  if (els.clientSelect) {
    const current = els.clientSelect.value;
    els.clientSelect.innerHTML =
      '<option value="">—</option>' +
      state.clients
        .map((item) => {
          const suffix = item.company ? ` (${item.company})` : "";
          return `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name + suffix)}</option>`;
        })
        .join("");
    if (current) els.clientSelect.value = current;
  }
  if (!els.clientList) return;
  if (!state.clients.length) {
    els.clientList.innerHTML = `<p class="muted">—</p>`;
    return;
  }
  els.clientList.innerHTML = state.clients
    .map(
      (item) => `
        <div class="template-item">
          <div>
            <strong>${escapeHtml(item.name)}</strong>
            <small class="muted">${escapeHtml(
              [item.company, item.currency, `${item.session_count || 0} ses.`]
                .filter(Boolean)
                .join(" · "),
            )}</small>
          </div>
          <button class="ghost memory-delete" type="button" data-client-delete="${escapeHtml(item.id)}">
            ${escapeHtml(t("templateDelete") || "Eliminar")}
          </button>
        </div>`,
    )
    .join("");
}

async function saveClient(event) {
  event.preventDefault();
  const name = els.clientName?.value.trim() || "";
  if (!name) return;
  try {
    const created = await api("/api/clients", {
      method: "POST",
      body: {
        name,
        company: els.clientCompany?.value.trim() || "",
        currency: els.clientCurrency?.value || "MXN",
        locale: state.settings?.locale || state.uiLocale || "es",
        notes: els.clientNotes?.value.trim() || "",
      },
    });
    if (els.clientForm) els.clientForm.reset();
    await loadClients();
    if (els.clientSelect) els.clientSelect.value = created.id;
    if (els.clientMessage) els.clientMessage.textContent = `${created.name} guardado.`;
  } catch (error) {
    if (els.clientMessage) els.clientMessage.textContent = error.message;
  }
}

async function deleteClient(clientId) {
  try {
    await api(`/api/clients/${encodeURIComponent(clientId)}`, { method: "DELETE" });
    await loadClients();
    if (els.clientMessage) els.clientMessage.textContent = "Cliente eliminado.";
  } catch (error) {
    if (els.clientMessage) els.clientMessage.textContent = error.message;
  }
}

async function loadAnalytics() {
  if (!els.analyticsBar) return;
  try {
    const data = await api("/api/analytics");
    renderAnalytics(data);
  } catch {
    els.analyticsBar.innerHTML = "";
  }
}

function renderAnalytics(data) {
  if (!els.analyticsBar || !data) return;
  const s = data.sessions || {};
  const pipelineEntries = Object.entries(data.pipeline_by_currency || {});
  const pipelineText = pipelineEntries.length
    ? pipelineEntries
        .map(([cur, val]) => `$${Number(val).toLocaleString()} ${cur}`)
        .join(" · ")
    : "—";
  els.analyticsBar.innerHTML = `
    <div class="analytics-card"><span>Sesiones</span><strong>${escapeHtml(String(s.total ?? 0))}</strong></div>
    <div class="analytics-card"><span>Aprobación</span><strong>${escapeHtml(String(s.approval_rate ?? 0))}%</strong></div>
    <div class="analytics-card"><span>Pipeline</span><strong>${escapeHtml(pipelineText)}</strong></div>
    <div class="analytics-card"><span>Clientes</span><strong>${escapeHtml(String(data.counts?.clients ?? 0))}</strong></div>
  `;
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
    if (els.clientSelect) body.client_id = els.clientSelect.value || null;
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
    await loadClients();
    await loadAnalytics();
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
    await loadAnalytics();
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
    await loadAnalytics();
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

function renderFollowupSequence(sequence) {
  if (!els.followupSequenceList) return;
  const steps = Array.isArray(sequence?.steps) ? sequence.steps : [];
  if (!steps.length) {
    els.followupSequenceList.innerHTML = "";
    return;
  }
  els.followupSequenceList.innerHTML =
    steps
      .map(
        (step, index) => `
          <article class="sequence-step-card">
            <div class="row">
              <strong>${escapeHtml(step.label || `Step ${step.step || index + 1}`)}</strong>
              <button class="ghost" type="button" data-copy-sequence="${index}">
                ${escapeHtml(t("copy"))}
              </button>
            </div>
            <p class="followup-subject">${escapeHtml(step.subject || "")}</p>
            <textarea rows="4" data-sequence-body="${index}">${escapeHtml(step.body || "")}</textarea>
          </article>`,
      )
      .join("") +
    `<div class="row"><button class="ghost" type="button" data-save-sequence="1">${escapeHtml(t("save"))}</button></div>`;
}

async function saveFollowupSequence() {
  if (!state.session?.followup_sequence) return;
  const steps = (state.session.followup_sequence.steps || []).map((step, index) => {
    const field = els.followupSequenceList?.querySelector(`[data-sequence-body="${index}"]`);
    return { ...step, body: field ? field.value : step.body };
  });
  try {
    const updated = await api(`/api/sessions/${state.session.id}/followup-sequence`, {
      method: "PUT",
      body: { sequence: { ...state.session.followup_sequence, steps } },
    });
    state.session = updated;
    els.followupMessage.textContent = t("followupSaved");
  } catch (error) {
    els.followupMessage.textContent = error.message;
  }
}

async function createFollowupSequence() {
  if (!state.session) return;
  els.followupMessage.textContent = "…";
  try {
    const updated = await api(`/api/sessions/${state.session.id}/followup-sequence`, {
      method: "POST",
      body: { note: els.followupNote.value.trim(), steps: 3 },
    });
    state.session = updated;
    renderFollowupSequence(updated.followup_sequence);
    els.followupMessage.textContent = t("followupSequenceCreated");
  } catch (error) {
    els.followupMessage.textContent = error.message || t("followupSequenceError");
  }
}

function renderQuoteOptions(options) {
  if (!els.quoteOptionsList) return;
  if (!options || !Array.isArray(options.options) || !options.options.length) {
    els.quoteOptionsList.innerHTML = `<p class="muted">${escapeHtml(t("quoteOptionsEmpty"))}</p>`;
    return;
  }
  const selectedName = state.session?.selected_quote?.name;
  const cards = options.options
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
  const tableRows = options.options
    .map((option) => {
      const recommended = option.name === options.recommendation;
      return `
        <tr>
          <td><strong>${escapeHtml(option.name)}</strong>${recommended ? ` <span class="mini-badge">${escapeHtml(t("quoteOptionsRecommended"))}</span>` : ""}</td>
          <td>${escapeHtml(option.investment || "—")}</td>
          <td>${escapeHtml(option.timeline || "—")}</td>
          <td>${escapeHtml(option.scope || "")}</td>
        </tr>`;
    })
    .join("");
  const compareTable = `
    <div class="quote-compare-wrap">
      <table class="quote-compare-table">
        <thead>
          <tr>
            <th>${escapeHtml(t("quoteCompareTier"))}</th>
            <th>${escapeHtml(t("quoteCompareInvestment"))}</th>
            <th>${escapeHtml(t("quoteCompareTimeline"))}</th>
            <th>${escapeHtml(t("quoteCompareScope"))}</th>
          </tr>
        </thead>
        <tbody>${tableRows}</tbody>
      </table>
    </div>`;
  els.quoteOptionsList.innerHTML = cards + compareTable;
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

function renderChecklist(items) {
  if (!els.checklistList) return;
  const list = Array.isArray(items) ? items : [];
  if (!list.length) {
    els.checklistList.innerHTML = `<li class="muted">—</li>`;
    return;
  }
  els.checklistList.innerHTML = list
    .map(
      (item, index) => `
        <li class="checklist-item ${item.done ? "done" : ""}">
          <label>
            <input type="checkbox" data-checklist-toggle="${index}" ${item.done ? "checked" : ""} />
            <span>${escapeHtml(item.text || "")}</span>
          </label>
          <button class="ghost memory-delete" type="button" data-checklist-remove="${index}" aria-label="Remove">×</button>
        </li>`,
    )
    .join("");
}

async function saveChecklist(items) {
  if (!state.session) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}/checklist`, {
      method: "PUT",
      body: { items },
    });
    state.session = updated;
    renderChecklist(updated.checklist);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

function renderPaymentSchedule(schedule) {
  if (!els.paymentScheduleList) return;
  const milestones = Array.isArray(schedule?.milestones) ? schedule.milestones : [];
  if (!milestones.length) {
    els.paymentScheduleList.innerHTML = `<p class="muted">—</p>`;
    return;
  }
  const rows = milestones
    .map(
      (m) => `
        <tr>
          <td><strong>${escapeHtml(m.label || "")}</strong></td>
          <td>${escapeHtml(String(m.percent))}%</td>
          <td>${escapeHtml(m.formatted_amount || "—")}</td>
          <td>${escapeHtml(m.trigger || "")}</td>
        </tr>`,
    )
    .join("");
  els.paymentScheduleList.innerHTML = `
    <div class="quote-compare-wrap">
      <table class="quote-compare-table">
        <tbody>${rows}</tbody>
      </table>
    </div>`;
}

async function createPaymentSchedule() {
  if (!state.session) return;
  const preset = els.paymentPresetSelect?.value || "50-25-25";
  try {
    const updated = await api(`/api/sessions/${state.session.id}/payment-schedule`, {
      method: "POST",
      body: { preset },
    });
    state.session = updated;
    renderPaymentSchedule(updated.payment_schedule);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

function exportHtmlProposal() {
  if (!state.session) return;
  window.open(`/api/sessions/${encodeURIComponent(state.session.id)}/export.html`, "_blank", "noopener");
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
    const order = ["es", "en", "pt"];
    const next = order[(order.indexOf(state.uiLocale) + 1) % order.length];
    state.uiLocale = next;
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
  if (els.exportHtmlBtn) els.exportHtmlBtn.addEventListener("click", exportHtmlProposal);
  els.exportJsonBtn.addEventListener("click", exportJson);
  if (els.checklistList) {
    els.checklistList.addEventListener("change", (event) => {
      const toggle = event.target.closest("[data-checklist-toggle]");
      if (!toggle || !state.session) return;
      const idx = Number(toggle.dataset.checklistToggle);
      const next = (state.session.checklist || []).map((item, i) =>
        i === idx ? { ...item, done: toggle.checked } : item,
      );
      saveChecklist(next);
    });
    els.checklistList.addEventListener("click", (event) => {
      const remove = event.target.closest("[data-checklist-remove]");
      if (!remove || !state.session) return;
      const idx = Number(remove.dataset.checklistRemove);
      const next = (state.session.checklist || []).filter((_, i) => i !== idx);
      saveChecklist(next);
    });
  }
  if (els.addChecklistForm) {
    els.addChecklistForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const text = els.addChecklistInput?.value.trim() || "";
      if (!text || !state.session) return;
      const next = [
        ...(state.session.checklist || []),
        { id: `task-${Date.now()}`, text, kind: "task", done: false },
      ];
      els.addChecklistInput.value = "";
      saveChecklist(next);
    });
  }
  if (els.createPaymentSchedule) {
    els.createPaymentSchedule.addEventListener("click", createPaymentSchedule);
  }
  els.duplicateBtn.addEventListener("click", duplicateSession);
  els.renameBtn.addEventListener("click", renameSession);
  if (els.deleteSessionBtn) {
    els.deleteSessionBtn.addEventListener("click", deleteCurrentSession);
  }
  if (els.historySearch) {
    els.historySearch.addEventListener("input", loadHistory);
  }
  if (els.historyStatusFilter) {
    els.historyStatusFilter.addEventListener("change", loadHistory);
  }
  if (els.browseContextBtn) {
    els.browseContextBtn.addEventListener("click", () => browseWorkspaceFiles("."));
  }
  if (els.contextBrowser) {
    els.contextBrowser.addEventListener("click", (event) => {
      const dir = event.target.closest("[data-browse-dir]");
      if (dir) return browseWorkspaceFiles(dir.dataset.browseDir);
      const file = event.target.closest("[data-pick-file]");
      if (!file || !els.contextFiles) return;
      const existing = els.contextFiles.value
        .split(/[\n,]+/)
        .map((item) => item.trim())
        .filter(Boolean);
      if (!existing.includes(file.dataset.pickFile)) {
        existing.push(file.dataset.pickFile);
        els.contextFiles.value = existing.join(", ");
      }
    });
  }
  els.createFollowup.addEventListener("click", createFollowup);
  if (els.createFollowupSequence) {
    els.createFollowupSequence.addEventListener("click", createFollowupSequence);
  }
  if (els.followupSequenceList) {
    els.followupSequenceList.addEventListener("click", async (event) => {
      const saveBtn = event.target.closest("[data-save-sequence]");
      if (saveBtn) return saveFollowupSequence();
      const btn = event.target.closest("[data-copy-sequence]");
      if (!btn) return;
      const index = Number(btn.dataset.copySequence);
      const step = state.session?.followup_sequence?.steps?.[index];
      if (!step) return;
      const field = els.followupSequenceList.querySelector(`[data-sequence-body="${index}"]`);
      const body = field ? field.value : step.body;
      try {
        await navigator.clipboard.writeText(`${step.subject}\n\n${body}`);
        els.followupMessage.textContent = t("followupCopied");
      } catch {
        els.followupMessage.textContent = "Copy failed; select the text manually.";
      }
    });
  }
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
  if (els.clientForm) els.clientForm.addEventListener("submit", saveClient);
  if (els.clientList) {
    els.clientList.addEventListener("click", (event) => {
      const remove = event.target.closest("[data-client-delete]");
      if (remove) deleteClient(remove.dataset.clientDelete);
    });
  }
  if (els.paletteBtn) {
    els.paletteBtn.addEventListener("click", () => openCommandPalette(els.paletteBtn));
  }
  if (els.closePalette) {
    els.closePalette.addEventListener("click", closeCommandPalette);
  }
  if (els.commandPalette) {
    els.commandPalette.addEventListener("click", (event) => {
      if (event.target === els.commandPalette) closeCommandPalette();
    });
  }
  if (els.commandPaletteInput) {
    els.commandPaletteInput.addEventListener("input", () =>
      renderCommandPalette(els.commandPaletteInput.value),
    );
    els.commandPaletteInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        const first = els.commandPaletteList?.querySelector("[data-palette-idx]");
        if (first) first.click();
      }
    });
  }
  if (els.commandPaletteList) {
    els.commandPaletteList.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-palette-idx]");
      if (!btn) return;
      const action = state.paletteActions?.[Number(btn.dataset.paletteIdx)];
      closeCommandPalette();
      if (action) action.run();
    });
  }
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (els.commandPalette && els.commandPalette.classList.contains("hidden")) {
        openCommandPalette(document.activeElement);
      } else {
        closeCommandPalette();
      }
    }
  });
}

function buildPaletteActions() {
  const actions = [
    {
      label: "Nuevo trabajo (enfocar petición)",
      hint: "Composer",
      run: () => els.input?.focus(),
    },
    {
      label: "Abrir ajustes",
      hint: "Settings",
      run: () => openSettings(els.settingsBtn),
    },
    {
      label: "Cambiar idioma (ES / EN / PT)",
      hint: state.uiLocale.toUpperCase(),
      run: () => els.langBtn?.click(),
    },
    {
      label: "Exportar todo (JSON)",
      hint: "Backup",
      run: () => exportAll(),
    },
  ];
  if (state.session) {
    actions.push(
      {
        label: "Exportar sesión actual (Markdown)",
        hint: "MD",
        run: () => exportDraft(),
      },
      {
        label: "Abrir vista imprimible / PDF",
        hint: "HTML",
        run: () => exportHtmlProposal(),
      },
    );
  }
  if (document.querySelector('a[href="/agents.html"]')) {
    actions.push({
      label: "Ir a Agents & MCP",
      hint: "/agents.html",
      run: () => {
        window.location.href = "/agents.html";
      },
    });
  }
  for (const s of (state.sessions || []).slice(0, 12)) {
    actions.push({
      label: `Sesión: ${s.title}`,
      hint: s.status,
      run: () => loadSession(s.id),
    });
  }
  return actions;
}

function renderCommandPalette(query = "") {
  if (!els.commandPaletteList) return;
  const q = query.trim().toLowerCase();
  const filtered = buildPaletteActions().filter(
    (item) =>
      !q ||
      item.label.toLowerCase().includes(q) ||
      String(item.hint || "").toLowerCase().includes(q),
  );
  state.paletteActions = filtered;
  if (!filtered.length) {
    els.commandPaletteList.innerHTML = `<li class="muted">—</li>`;
    return;
  }
  els.commandPaletteList.innerHTML = filtered
    .map(
      (item, idx) => `
        <li>
          <button class="ghost palette-item" type="button" data-palette-idx="${idx}">
            <span>${escapeHtml(item.label)}</span>
            <small class="muted">${escapeHtml(item.hint || "")}</small>
          </button>
        </li>`,
    )
    .join("");
}

function openCommandPalette(trigger) {
  if (!els.commandPalette) return;
  if (els.commandPaletteInput) els.commandPaletteInput.value = "";
  renderCommandPalette("");
  GuiaModal.open(els.commandPalette, trigger || els.paletteBtn);
  els.commandPaletteInput?.focus();
}

function closeCommandPalette() {
  if (!els.commandPalette) return;
  GuiaModal.close(els.commandPalette);
}

async function togglePinSession() {
  if (!state.session) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}`, {
      method: "PATCH",
      body: { pinned: !state.session.pinned },
    });
    state.session = updated;
    renderSession(updated);
    await loadHistory();
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function saveSessionTags() {
  if (!state.session || !els.sessionTagsInput) return;
  const tags = els.sessionTagsInput.value
    .split(/[,\s#]+/)
    .map((item) => item.trim())
    .filter(Boolean);
  try {
    const updated = await api(`/api/sessions/${state.session.id}`, {
      method: "PATCH",
      body: { tags },
    });
    state.session = updated;
    renderSession(updated);
    await loadHistory();
    els.draftNote.textContent = "Tags guardados.";
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function loadSnippets() {
  try {
    state.snippets = await api("/api/snippets");
    renderSnippets();
  } catch (error) {
    if (els.snippetMessage) els.snippetMessage.textContent = error.message;
  }
}

function renderSnippets() {
  const list = state.snippets || [];
  if (els.snippetInsertSelect) {
    els.snippetInsertSelect.innerHTML =
      '<option value="">Insertar snippet…</option>' +
      list
        .map(
          (item) =>
            `<option value="${escapeHtml(item.id)}">${escapeHtml(item.title)} (${escapeHtml(item.category)})</option>`,
        )
        .join("");
  }
  if (!els.snippetList) return;
  if (!list.length) {
    els.snippetList.innerHTML = `<p class="muted">—</p>`;
    return;
  }
  els.snippetList.innerHTML = list
    .map(
      (item) => `
        <div class="template-item">
          <div>
            <strong>${escapeHtml(item.title)}</strong>
            <small class="muted">${escapeHtml(item.category)} · ${escapeHtml(item.locale)}</small>
          </div>
          <div class="row">
            <button class="ghost" type="button" data-snippet-insert="${escapeHtml(item.id)}">+</button>
            <button class="ghost memory-delete" type="button" data-snippet-delete="${escapeHtml(item.id)}">×</button>
          </div>
        </div>`,
    )
    .join("");
}

function insertSnippetIntoDraft(snippetId) {
  const item = (state.snippets || []).find((s) => s.id === snippetId);
  if (!item || !els.draft) return;
  const current = els.draft.value.trimEnd();
  els.draft.value = current ? `${current}\n\n${item.body}` : item.body;
  state.dirty = true;
  els.draftNote.textContent = `Snippet insertado: ${item.title}`;
}

async function saveSnippet(event) {
  event.preventDefault();
  const title = els.snippetTitle?.value.trim() || "";
  const body = els.snippetBody?.value.trim() || "";
  if (!title || !body) return;
  try {
    await api("/api/snippets", {
      method: "POST",
      body: {
        title,
        category: els.snippetCategory?.value || "general",
        locale: state.settings?.locale || state.uiLocale || "es",
        body,
      },
    });
    if (els.snippetForm) els.snippetForm.reset();
    await loadSnippets();
    if (els.snippetMessage) els.snippetMessage.textContent = "Snippet guardado.";
  } catch (error) {
    if (els.snippetMessage) els.snippetMessage.textContent = error.message;
  }
}

async function deleteSnippet(snippetId) {
  try {
    await api(`/api/snippets/${encodeURIComponent(snippetId)}`, { method: "DELETE" });
    await loadSnippets();
    if (els.snippetMessage) els.snippetMessage.textContent = "Snippet eliminado.";
  } catch (error) {
    if (els.snippetMessage) els.snippetMessage.textContent = error.message;
  }
}

function renderChangeOrders(orders) {
  if (!els.changeOrderList) return;
  const list = Array.isArray(orders) ? orders : [];
  if (!list.length) {
    els.changeOrderList.innerHTML = `<p class="muted">—</p>`;
    return;
  }
  els.changeOrderList.innerHTML = list
    .map(
      (order) => `
        <article class="sequence-step-card">
          <div class="row">
            <strong>${escapeHtml(order.title || "")}</strong>
            <span class="mini-badge">${escapeHtml(order.status || "draft")}</span>
          </div>
          <p class="muted small">${escapeHtml(order.price_delta || "—")} · ${escapeHtml(order.timeline_delta || "—")}</p>
          <textarea rows="4" readonly>${escapeHtml(order.message_body || "")}</textarea>
          <div class="row">
            <button class="ghost" type="button" data-co-copy="${escapeHtml(order.id)}">Copiar</button>
            <button class="ghost" type="button" data-co-approve="${escapeHtml(order.id)}" ${order.status === "approved" ? "disabled" : ""}>Aprobar</button>
            <button class="ghost memory-delete" type="button" data-co-delete="${escapeHtml(order.id)}">×</button>
          </div>
        </article>`,
    )
    .join("");
}

async function createChangeOrder(event) {
  event.preventDefault();
  if (!state.session) return;
  const requestText = els.changeOrderRequest?.value.trim() || "";
  if (!requestText) return;
  try {
    const updated = await api(`/api/sessions/${state.session.id}/change-orders`, {
      method: "POST",
      body: {
        request_text: requestText,
        price_delta: els.changeOrderPrice?.value.trim() || "",
        timeline_delta: els.changeOrderTimeline?.value.trim() || "",
      },
    });
    state.session = updated;
    if (els.changeOrderForm) els.changeOrderForm.reset();
    renderChangeOrders(updated.change_orders);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function approveChangeOrder(orderId) {
  if (!state.session) return;
  try {
    const updated = await api(
      `/api/sessions/${state.session.id}/change-orders/${encodeURIComponent(orderId)}`,
      { method: "PATCH", body: { status: "approved" } },
    );
    state.session = updated;
    renderChangeOrders(updated.change_orders);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function deleteChangeOrder(orderId) {
  if (!state.session) return;
  try {
    const updated = await api(
      `/api/sessions/${state.session.id}/change-orders/${encodeURIComponent(orderId)}`,
      { method: "DELETE" },
    );
    state.session = updated;
    renderChangeOrders(updated.change_orders);
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function loadTimeEntries(sessionId) {
  if (!els.timeLogList || !sessionId) return;
  try {
    const summary = await api(`/api/sessions/${encodeURIComponent(sessionId)}/time-entries`);
    renderTimeLog(summary);
  } catch {
    els.timeLogList.innerHTML = "";
  }
}

function renderTimeLog(summary) {
  if (!els.timeLogList || !summary) return;
  if (els.timeLogSummary) {
    const rate =
      summary.effective_hourly_rate != null
        ? ` · Tarifa efectiva: $${Number(summary.effective_hourly_rate).toLocaleString()} ${summary.currency || ""}/h`
        : "";
    els.timeLogSummary.textContent = `${summary.total_hours || 0} h (${summary.total_minutes || 0} min)${rate}`;
  }
  const entries = Array.isArray(summary.entries) ? summary.entries : [];
  if (!entries.length) {
    els.timeLogList.innerHTML = `<li class="muted">—</li>`;
    return;
  }
  els.timeLogList.innerHTML = entries
    .map(
      (item) => `
        <li class="checklist-item">
          <span><strong>${escapeHtml(String(item.minutes))}m</strong> · ${escapeHtml(item.description)} <small class="muted">(${escapeHtml(item.entry_date)})</small></span>
          <button class="ghost memory-delete" type="button" data-time-delete="${escapeHtml(item.id)}" aria-label="Delete">×</button>
        </li>`,
    )
    .join("");
}

async function addTimeEntry(event) {
  event.preventDefault();
  if (!state.session) return;
  const description = els.timeLogDesc?.value.trim() || "";
  const minutes = Number(els.timeLogMinutes?.value || 0);
  if (!description || minutes <= 0) return;
  try {
    const summary = await api(`/api/sessions/${state.session.id}/time-entries`, {
      method: "POST",
      body: { description, minutes, billable: true },
    });
    if (els.timeLogDesc) els.timeLogDesc.value = "";
    renderTimeLog(summary);
    await loadAnalytics();
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function deleteTimeEntry(entryId) {
  if (!state.session) return;
  try {
    const summary = await api(
      `/api/sessions/${state.session.id}/time-entries/${encodeURIComponent(entryId)}`,
      { method: "DELETE" },
    );
    renderTimeLog(summary);
    await loadAnalytics();
  } catch (error) {
    els.draftNote.textContent = error.message;
  }
}

async function init() {
  bindEvents();
  if (els.pinSessionBtn) els.pinSessionBtn.addEventListener("click", togglePinSession);
  if (els.saveTagsBtn) els.saveTagsBtn.addEventListener("click", saveSessionTags);
  if (els.historyTagFilter) els.historyTagFilter.addEventListener("input", loadHistory);
  if (els.insertSnippetBtn) {
    els.insertSnippetBtn.addEventListener("click", () => {
      if (els.snippetInsertSelect?.value) insertSnippetIntoDraft(els.snippetInsertSelect.value);
    });
  }
  if (els.snippetForm) els.snippetForm.addEventListener("submit", saveSnippet);
  if (els.snippetList) {
    els.snippetList.addEventListener("click", (event) => {
      const ins = event.target.closest("[data-snippet-insert]");
      if (ins) return insertSnippetIntoDraft(ins.dataset.snippetInsert);
      const del = event.target.closest("[data-snippet-delete]");
      if (del) deleteSnippet(del.dataset.snippetDelete);
    });
  }
  if (els.changeOrderForm) els.changeOrderForm.addEventListener("submit", createChangeOrder);
  if (els.changeOrderList) {
    els.changeOrderList.addEventListener("click", async (event) => {
      const cp = event.target.closest("[data-co-copy]");
      if (cp) {
        const order = (state.session?.change_orders || []).find((o) => o.id === cp.dataset.coCopy);
        if (order) {
          try {
            await navigator.clipboard.writeText(order.message_body || "");
            els.draftNote.textContent = "Anexo copiado.";
          } catch {
            // ignore clipboard permission errors
          }
        }
        return;
      }
      const ap = event.target.closest("[data-co-approve]");
      if (ap) return approveChangeOrder(ap.dataset.coApprove);
      const del = event.target.closest("[data-co-delete]");
      if (del) deleteChangeOrder(del.dataset.coDelete);
    });
  }
  if (els.timeLogForm) els.timeLogForm.addEventListener("submit", addTimeEntry);
  if (els.timeLogList) {
    els.timeLogList.addEventListener("click", (event) => {
      const del = event.target.closest("[data-time-delete]");
      if (del) deleteTimeEntry(del.dataset.timeDelete);
    });
  }
  if (els.exportCsvBtn) {
    els.exportCsvBtn.addEventListener("click", () => {
      window.location.href = "/api/sessions/export.csv";
    });
  }
  applyStaticTexts();
  try {
    state.settings = await api("/api/settings");
    updateModeBadge();
    if (hasAgentSelect) await loadAgents();
    if (hasTemplateSelect) await loadTemplates();
    if (els.clientSelect || els.clientList) await loadClients();
    if (els.snippetInsertSelect || els.snippetList) await loadSnippets();
    if (els.memoryList) await loadMemories();
    if (els.templateList) renderTemplateManager();
  } catch (error) {
    els.settingsMessage.textContent = error.message;
  }
  await loadHistory();
  await loadAnalytics();
}

init();