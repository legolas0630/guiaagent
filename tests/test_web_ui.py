from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def test_modal_helper_is_loaded_everywhere_modals_open():
    for page in ("index.html", "lite.html", "agents.html"):
        html = read(page)
        assert 'src="/modal.js' in html, page
        assert 'id="main"' in html and 'class="skip-link"' in html, page


def test_modal_helper_handles_escape_and_focus_trap():
    js = read("modal.js")
    assert 'event.key === "Escape"' in js
    assert "lastFocused.focus()" in js
    assert 'event.key !== "Tab"' in js


def test_modal_helper_only_restores_a_real_focus_target():
    js = read("modal.js")
    assert "function isFocusable" in js
    assert "element !== document.body" in js


def test_modals_use_the_helper_in_pages():
    # Every modal open passes the element that opened it so focus returns there.
    assert "GuiaModal.open(els.settingsModal, trigger || els.settingsBtn)" in read("app.js")
    assert "GuiaModal.open(els.agentModal, trigger)" in read("agents.js")
    assert "GuiaModal.open(els.runModal, trigger)" in read("agents.js")


def test_draft_and_next_steps_have_labelled_controls():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="draftHeading"' in html, page
        assert 'aria-labelledby="draftHeading"' in html, page
        assert 'id="nextHeading"' in html, page
        assert 'aria-labelledby="nextHeading"' in html, page


def test_result_heading_is_programmatically_focusable():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert '<h2 id="sessionTitle" tabindex="-1">' in html, page


def test_status_and_feedback_are_live_regions():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="statusBadge"' in html and 'aria-live="polite"' in html, page
        assert 'id="draftNote"' in html and 'aria-live="polite"' in html, page
        assert 'id="formError"' in html and 'role="alert"' in html, page


def test_memory_inputs_have_real_labels():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'for="memoryKey"' in html, page
        assert 'for="memoryValue"' in html, page
        assert 'aria-label="Memory key"' not in html, page
        assert 'aria-label="Memory value"' not in html, page


def test_language_switch_updates_the_document_language():
    js = read("app.js")
    assert "document.documentElement.lang = state.uiLocale" in js


def test_run_result_moves_focus_to_the_heading():
    js = read("app.js")
    assert "function focusResult()" in js
    assert "els.sessionTitle.focus()" in js
    assert js.count("focusResult()") >= 2


def test_agent_page_announces_saves_and_deletes():
    js = read("agents.js")
    assert "function announce" in js
    assert "function focusAgent" in js
    assert 'data-agent-id="${escapeHtml(agent.id)}"' in js
    assert '<h3 tabindex="-1">' in js
    assert "openNewAgentModal" in js


def test_keyboard_and_reduced_motion_styles_exist():
    css = read("styles.css")
    assert ":focus-visible" in css
    assert "prefers-reduced-motion" in css
    assert "min-width: 0" in css
    assert "overflow-y: auto" in css


def test_touch_targets_and_ios_zoom_are_handled():
    css = read("styles.css")
    assert "@media (pointer: coarse)" in css
    assert "min-height: 44px" in css
    assert "font-size: 16px" in css
    assert ".memory-form .field" in css


def test_workflow_pages_expose_read_only_context_files():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="contextFiles"' in html, page
        assert 'for="contextFiles"' in html, page
        assert 'data-i18n="contextHelp"' in html, page
        assert 'data-i18n-placeholder="contextFilesPlaceholder"' in html, page
    app_js = read("app.js")
    assert "contextFiles" in app_js
    assert "body.context_files = files" in app_js
    assert "labelsContext" in app_js
    # The workflow never sends write tools or a write-capable context step.

def test_template_manager_is_present_and_interactive():
    html = read("index.html")
    assert 'id="templateManager"' in html
    assert 'data-i18n="templateManager"' in html
    assert 'id="templateForm"' in html
    assert 'id="templateList"' in html
    assert 'id="templateSubmit"' in html


def test_memory_history_and_used_memories_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="usedMemories"' in html, page
        assert 'id="memoryHistory"' in html, page
    js = read("app.js")
    assert "loadMemoryHistory" in js
    assert "restoreMemoryVersion" in js
    assert "session.memories_used" in js


def test_followup_workflow_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="followupPanel"' in html, page
        assert 'id="createFollowup"' in html, page
        assert 'id="followupDraft"' in html, page
    js = read("app.js")
    assert "createFollowup" in js
    assert "saveFollowupDraft" in js
    assert "/followup" in js


def test_quote_options_workflow_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="quoteOptionsPanel"' in html, page
        assert 'id="createQuoteOptions"' in html, page
        assert 'id="quoteOptionsList"' in html, page
    js = read("app.js")
    assert "createQuoteOptionsDraft" in js
    assert "renderQuoteOptions" in js
    assert "/quote-options" in js


def test_export_json_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="exportJsonBtn"' in html
        assert 'id="duplicateBtn"' in html
    js = read("app.js")
    assert "exportJson" in js
    assert "/export.json" in js
    assert "jsonExported" in js
    assert "duplicateSession" in js
    assert "/duplicate" in js
    assert "sessionDuplicated" in js
    assert "renameSession" in js
    assert "renamePrompt" in js
    assert "titleRequired" in js
    assert "sessionRenamed" in js


def test_import_backup_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="importBackupBtn"' in html, page
        assert 'id="importBackupFile"' in html, page
        assert 'id="importMessage"' in html, page
        assert 'id="importReplace"' in html, page
        assert 'id="exportAllBtn"' in html, page
    js = read("app.js")
    assert "importBackup" in js
    assert "/api/sessions/import" in js
    assert "importBackupSuccess" in js
    assert "importReplace" in js
    assert "replace: els.importReplace.checked" in js
    assert "exportAll" in js
    assert "/api/export" in js
    assert "import-bundle" in js
    assert "sessionsImported" in js
    assert "sessionsReplaced" in js
    assert "templatesImported" in js
    assert "memoriesImported" in js


def test_run_transcript_export_is_wired():
    html = read("agents.html")
    assert 'id="downloadRunBtn"' in html
    js = read("agents.js")
    assert "downloadRunTranscript" in js
    assert "activeRun" in js
    assert "guiaagent-run-" in js
    assert "text/markdown" in js


def test_profile_selector_is_wired():
    html = read("index.html")
    assert 'value="lite"' in html
    assert 'value="agents"' in html
    assert 'value="full"' in html
    assert "Lite / Core" in html
    js = read("app.js")
    assert "Lite / Core" in js
    assert "Agents + core" in html
    assert "Full + MCP" in html


def test_local_model_preset_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="localPreset"' in html, page
        assert 'id="localModelNote"' in html, page
    js = read("app.js")
    assert "applyLocalPreset" in js
    assert "localPresetSaved" in js
    assert "localModelNote" in js
    assert "127.0.0.1:11434/v1" in js
    assert ".settings-note" in read("styles.css")


def test_write_audit_is_wired():
    html = read("agents.html")
    assert 'id="refreshAudit"' in html
    assert 'id="exportAuditBtn"' in html
    assert 'id="writeAudit"' in html
    assert 'id="writeAuditMessage"' in html
    js = read("agents.js")
    assert "loadWriteAudit" in js
    assert "/api/write-decisions?limit=100" in js
    assert "write-audit-status" in js
    assert "Reason for rejecting" in js
    assert "downloadAudit" in js
    assert "/api/write-decisions/export" in js
    css = read("styles.css")
    assert ".write-audit" in css


def test_draft_revisions_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="revisionsBtn"' in html, page
        assert 'id="revisionsPanel"' in html, page
        assert 'id="revisionsList"' in html, page
        assert 'id="refreshRevisions"' in html, page
    js = read("app.js")
    assert "loadRevisions" in js
    assert "restoreRevision" in js
    assert "compareRevision" in js
    assert "/revisions/" in js
    assert "data-compare" in js
    assert "revisionDiff" in js


def test_activity_timeline_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="activityPanel"' in html, page
        assert 'id="activityList"' in html, page
    js = read("app.js")
    assert "renderActivity" in js
    assert "activityLabel" in js
    assert "activityList" in js


def test_agent_run_history_has_audit_detail():
    js = read("agents.js")
    assert "formatSteps" in js
    assert "/api/agent-runs/" in js
    assert "step_count" in js
    assert "tool_count" in js
    assert "guia_write_file" in js
    assert "Created" in js and "Updated" in js
    assert "pendingWrites" in js
    assert "renderPendingWrites" in js
    assert "/writes/" in js
    assert "data-approve" in js
    assert "runHistory" in read("agents.html")


def test_quote_option_selection_is_wired():
    js = read("app.js")
    assert "selectQuoteOption" in js
    assert "/quote-options/select" in js
    assert "data-option-index" in js
    assert "selected_quote" in js
    assert "applyQuoteToDraft" in js
    assert "/quote-options/apply" in js
    assert "data-apply-index" in js


def test_approval_audit_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="approveNote"' in html, page
        assert 'id="approvalMeta"' in html, page
        assert 'id="changesBtn"' in html, page
        assert 'id="changesNote"' in html, page
        assert 'id="changesMeta"' in html, page
    js = read("app.js")
    assert "approvalMeta" in js
    assert "note: els.approveNote" in js
    assert "approval_note" in js
    assert "changesMeta" in js
    assert "requestChangesDraft" in js
    assert "/changes" in js
    assert "changes_requested" in js


def test_agent_approval_ux_and_audit_filters_are_wired():
    html = read("agents.html")
    assert 'id="auditDecisionFilter"' in html
    assert 'id="auditSearchInput"' in html
    js = read("agents.js")
    assert "formatDiffHtml" in js
    assert "/writes/approve-all" in js
    assert "/writes/reject-all" in js
    assert "data-approve-all" in js
    assert "data-reject-all" in js
    assert "auditDecisionFilter" in js
    assert "auditSearchInput" in js
    css = read("styles.css")
    assert ".diff-add" in css
    assert ".diff-del" in css


def test_followup_sequence_and_quote_comparison_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="createFollowupSequence"' in html, page
        assert 'id="followupSequenceList"' in html, page
    js = read("app.js")
    assert "createFollowupSequence" in js
    assert "renderFollowupSequence" in js
    assert "/followup-sequence" in js
    assert "quote-compare-table" in js
    css = read("styles.css")
    assert ".quote-compare-table" in css
    assert ".followup-sequence-list" in css


def test_power_workflow_controls_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="historySearch"' in html, page
        assert 'id="historyStatusFilter"' in html, page
        assert 'id="deleteSessionBtn"' in html, page
        assert 'id="browseContextBtn"' in html, page
        assert 'id="contextBrowser"' in html, page
    js = read("app.js")
    assert "deleteCurrentSession" in js
    assert "saveFollowupSequence" in js
    assert "/api/workspace/files" in js
    assert "historySearch" in js
    assert "historyStatusFilter" in js


def test_client_directory_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="clientSelect"' in html, page
    index_html = read("index.html")
    assert 'id="clientManager"' in index_html
    assert 'id="clientForm"' in index_html
    assert 'id="clientList"' in index_html
    js = read("app.js")
    assert "loadClients" in js
    assert "saveClient" in js
    assert "deleteClient" in js
    assert "/api/clients" in js
    assert "body.client_id" in js


def test_proposal_tools_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="exportHtmlBtn"' in html, page
        assert 'id="checklistPanel"' in html, page
        assert 'id="checklistList"' in html, page
        assert 'id="addChecklistForm"' in html, page
        assert 'id="paymentPresetSelect"' in html, page
        assert 'id="createPaymentSchedule"' in html, page
        assert 'id="paymentScheduleList"' in html, page
    js = read("app.js")
    assert "renderChecklist" in js
    assert "saveChecklist" in js
    assert "/checklist" in js
    assert "createPaymentSchedule" in js
    assert "/payment-schedule" in js
    assert "exportHtmlProposal" in js
    assert "/export.html" in js


def test_analytics_bar_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="analyticsBar"' in html, page
    js = read("app.js")
    assert "loadAnalytics" in js
    assert "renderAnalytics" in js
    assert "/api/analytics" in js
    css = read("styles.css")
    assert ".analytics-bar" in css
    assert ".analytics-card" in css


def test_command_palette_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="paletteBtn"' in html, page
        assert 'id="commandPalette"' in html, page
        assert 'id="commandPaletteInput"' in html, page
        assert 'id="commandPaletteList"' in html, page
    js = read("app.js")
    assert "openCommandPalette" in js
    assert "renderCommandPalette" in js
    assert "ctrlKey" in js and "metaKey" in js
    css = read("styles.css")
    assert ".palette-list" in css
    assert ".palette-item" in css


def test_tags_pinning_and_snippets_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="pinSessionBtn"' in html, page
        assert 'id="sessionTagsInput"' in html, page
        assert 'id="saveTagsBtn"' in html, page
        assert 'id="historyTagFilter"' in html, page
        assert 'id="snippetInsertSelect"' in html, page
        assert 'id="insertSnippetBtn"' in html, page
    index_html = read("index.html")
    assert 'id="snippetManager"' in index_html
    assert 'id="snippetForm"' in index_html
    js = read("app.js")
    assert "togglePinSession" in js
    assert "saveSessionTags" in js
    assert "loadSnippets" in js
    assert "insertSnippetIntoDraft" in js
    assert "/api/snippets" in js


def test_change_orders_are_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="changeOrderPanel"' in html, page
        assert 'id="changeOrderForm"' in html, page
        assert 'id="changeOrderRequest"' in html, page
        assert 'id="changeOrderList"' in html, page
    js = read("app.js")
    assert "renderChangeOrders" in js
    assert "createChangeOrder" in js
    assert "/change-orders" in js


def test_time_tracker_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="timeLogPanel"' in html, page
        assert 'id="timeLogForm"' in html, page
        assert 'id="timeLogSummary"' in html, page
        assert 'id="timeLogList"' in html, page
    js = read("app.js")
    assert "loadTimeEntries" in js
    assert "renderTimeLog" in js
    assert "addTimeEntry" in js
    assert "/time-entries" in js


def test_csv_export_is_wired():
    for page in ("index.html", "lite.html"):
        html = read(page)
        assert 'id="exportCsvBtn"' in html, page
    js = read("app.js")
    assert "exportCsvBtn" in js
    assert "/api/sessions/export.csv" in js
