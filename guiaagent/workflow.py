"""Workflow orchestration: extract, draft, persist, and return a session."""

from __future__ import annotations

import json
import re
from typing import Any

from . import db
from .config import Settings
from .llm import chat_json, LLMError
from .tools import execute_tool, log_tool_call

MAX_CONTEXT_FILES = 8
MAX_CONTEXT_CHARS = 30_000
MAX_FILE_CHARS = 20_000

EXTRACTION_SYSTEM = {
    "es": (
        "Eres Guia, un asistente de captura de clientes. Lee la petición y extrae "
        "solo información que está o claramente implicada. No inventes precios, "
        "fechas ni marcas. Si falta un dato, déjalo en 'Por confirmar' y úsalo "
        "en missing_info. Responde con un objeto JSON válido y nada más."
    ),
    "en": (
        "You are Guia, a client-intake assistant. Read the request and extract "
        "only information that is present or clearly implied. Do not invent prices, "
        "dates, or brands. If a value is missing, use 'TBD' and list it in missing_info. "
        "Reply with one valid JSON object and nothing else."
    ),
}

EXTRACTION_USER = {
    "es": (
        "Extrae: client_name, project, deliverables (lista), requirements (lista), "
        "deadline, budget, tone, missing_info (lista), summary (una oración).\n"
        "Usa 'Por confirmar' para deadline/budget si no aparecen."
    ),
    "en": (
        "Extract: client_name, project, deliverables (list), requirements (list), "
        "deadline, budget, tone, missing_info (list), summary (one sentence). "
        "Use 'TBD' for deadline/budget when they are not present."
    ),
}

DRAFT_SYSTEM = {
    "es": (
        "Eres Guia, redactor de propuestas para freelancers. Escribe un correo "
        "corto, profesional y cercano. No prometas plazos o precios que no estén "
        "en la extracción. Incluye una llamada a la acción clara. Responde con un "
        "objeto JSON válido y nada más."
    ),
    "en": (
        "You are Guia, a proposal writer for freelancers. Write a short, professional, "
        "friendly email. Do not promise timelines or prices that are not in the "
        "extraction. Include a clear call to action. Reply with one valid JSON object "
        "and nothing else."
    ),
}

DRAFT_USER = {
    "es": (
        "Crea una propuesta con: subject, body (correo completo), next_steps (lista), "
        "quote (objeto con amount/currency/notes o null). Usa los datos de la extracción."
    ),
    "en": (
        "Create a proposal with: subject, body (full email), next_steps (list), "
        "quote (object with amount/currency/notes or null). Use the extraction data."
    ),
}


def _first_line(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line
    return ""


def _find_deliverables(text: str, locale: str) -> list[str]:
    es = locale.lower().startswith("es")
    cues = {
        "es": [
            ("landing page", "landing page"),
            ("sitio web", "sitio web"),
            ("página web", "página web"),
            ("app", "aplicación"),
            ("aplicación", "aplicación"),
            ("diseño", "diseño"),
            ("logo", "logo"),
            ("copy", "copy"),
            ("contenido", "contenido"),
            ("base de datos", "base de datos"),
            ("automatización", "automatización"),
        ],
        "en": [
            ("landing page", "landing page"),
            ("website", "website"),
            ("web site", "website"),
            ("app", "app"),
            ("application", "application"),
            ("design", "design"),
            ("logo", "logo"),
            ("copy", "copy"),
            ("content", "content"),
            ("database", "database"),
            ("automation", "automation"),
        ],
    }[locale.lower().startswith("es") and "es" or "en"]
    lowered = text.lower()
    found: list[str] = []
    for needle, label in cues:
        if needle.lower() in lowered and label not in found:
            found.append(label)
    return found[:3] or (["Servicio acordado"] if es else ["Agreed service"])


def _find_budget(text: str, locale: str = "es") -> str:
    placeholder = "Por confirmar" if locale.lower().startswith("es") else "TBD"
    patterns = [
        r"\$\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?(?:\s*(?:mxn|mexicanos?|usd|d[óo]lares?|pesos))?",
        r"\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\s*(?:mxn|mexicanos?|usd|d[óo]lares?|pesos)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(0).strip()
    if re.search(r"\bpresupuesto\b|\bbudget\b", text, re.I):
        return placeholder
    return placeholder


def _find_deadline(text: str, locale: str = "es") -> str:
    placeholder = "Por confirmar" if locale.lower().startswith("es") else "TBD"
    months_es = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
    months_en = "january|february|march|april|may|june|july|august|september|october|november|december"
    patterns = [
        rf"(?:la\s+)?semana\s+del\s+\d{{1,2}}\s+de\s+(?:{months_es})",
        rf"\d{{1,2}}\s+de\s+(?:{months_es})(?:\s+de\s+\d{{4}})?",
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
        rf"(?:by\s+)?(?:{months_en})\s+\d{{1,2}}(?:,?\s+\d{{4}})?",
        r"\b(?:next\s+week|this\s+week|manana|tomorrow)\b",
    ]
    weekdays_es = "lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo"
    weekdays_en = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    patterns.extend(
        [
            rf"\b(?:el\s+)?(?:{weekdays_es})\b",
            rf"\b(?:{weekdays_en})\b",
        ]
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(0).strip()
    return placeholder


_PROJECT_CUE_PATTERNS = {
    "es": (
        r"\b(?:el|la)?\s*presupuesto\b",
        r"\b(?:para|para el|para la)\s+(?:la\s+)?semana\b",
        r"\bfecha\s+(?:de\s+)?l[íi]mite\b",
        r"\b\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b",
    ),
    "en": (
        r"\bbudget\b",
        r"\b(?:delivered|ready|launch(?:ed)?|live|due)\s+by\b",
        r"\bby\s+(?:january|february|march|april|may|june|july|august|september|october|november|december|next\s+week|this\s+week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    ),
}


def _project_scope(text: str, locale: str) -> str:
    """Keep the first scope sentence and drop logistics attached to it.

    Budget, deadlines and follow-up questions belong in their own fields, so
    they should not leak into the project description or the draft's opening.
    """

    es = locale.lower().startswith("es")
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    candidate = sentences[0] if sentences else text.strip()
    cut = len(candidate)
    for pattern in _PROJECT_CUE_PATTERNS["es" if es else "en"]:
        match = re.search(pattern, candidate, re.I)
        if match and match.start() < cut:
            cut = match.start()
    if cut < len(candidate):
        candidate = candidate[:cut]
    candidate = re.sub(r"[,;:]\s*(?:con|with|y|and)\s*$", "", candidate, flags=re.I)
    candidate = re.sub(
        r"^\s*(?:necesito|requiero|quiero|me gust[áa]ría|busco|need\w*|want\w*)\s+",
        "",
        candidate,
        flags=re.I,
    )
    candidate = candidate.strip(" .,;:-")
    if not candidate:
        candidate = text.strip().splitlines()[0].strip(" .,;:-")
    if len(candidate) > 220:
        candidate = candidate[:217].rsplit(" ", 1)[0] + "…"
    return candidate[:1].upper() + candidate[1:]


def _public_context(context_files: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Strip file bodies from the stored context metadata."""

    return [
        {
            "path": item.get("path", ""),
            "ok": bool(item.get("ok")),
            "chars": item.get("chars", 0),
            "truncated": bool(item.get("truncated")),
            "error": item.get("error"),
        }
        for item in context_files or []
    ]


def gather_context(
    workspace_root: str,
    paths: list[str] | None,
    *,
    session_id: str | None = None,
) -> list[dict[str, Any]]:
    """Read bounded, read-only workspace files for a workflow run.

    Only ``guia_read_file`` is ever used: workflows never propose or execute
    writes, and the tool registry still refuses anything outside the workspace.
    Missing or oversized files are reported per entry instead of failing the
    run, so one bad path does not lose the whole intake.
    """

    gathered: list[dict[str, Any]] = []
    used = 0
    for raw in list(paths or [])[:MAX_CONTEXT_FILES]:
        path = str(raw)
        if used >= MAX_CONTEXT_CHARS:
            gathered.append(
                {
                    "path": path,
                    "ok": False,
                    "chars": 0,
                    "truncated": False,
                    "error": "Context budget exhausted.",
                }
            )
            continue
        result = execute_tool(
            "guia_read_file",
            {"path": path},
            workspace_root=workspace_root,
        )
        if session_id:
            log_tool_call(session_id, "guia_read_file", {"path": path}, result)
        if not result.get("ok"):
            gathered.append(
                {
                    "path": path,
                    "ok": False,
                    "chars": 0,
                    "truncated": False,
                    "error": result.get("error") or "Could not read file.",
                }
            )
            continue
        content = str(result.get("result", {}).get("content", ""))
        truncated = len(content) > MAX_FILE_CHARS
        if truncated:
            content = content[:MAX_FILE_CHARS]
        gathered.append(
            {
                "path": path,
                "ok": True,
                "chars": len(content),
                "truncated": truncated,
                "error": None,
                "content": content,
            }
        )
        used += len(content)
    return gathered


def _context_appendix(context_files: list[dict[str, Any]] | None) -> str:
    usable = [item for item in context_files or [] if item.get("ok")]
    if not usable:
        return ""
    blocks = [f"### {item['path']}\n{item.get('content', '')}" for item in usable]
    return "WORKSPACE CONTEXT (read-only files):\n\n" + "\n\n".join(blocks)


def mock_extraction(
    input_text: str,
    locale: str = "es",
    template: dict[str, Any] | None = None,
    context_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    es = locale.lower().startswith("es")
    text = input_text.strip()
    project = _project_scope(text, locale)
    if not project:
        project = "Servicio nuevo" if es else "New service"
    project = project[:1].upper() + project[1:]

    deliverables = _find_deliverables(text, locale)
    budget = _find_budget(text, locale)
    deadline = _find_deadline(text, locale)
    context_text = "\n".join(
        str(item.get("content", "")) for item in context_files or [] if item.get("ok")
    )
    if context_text:
        # Context documents fill gaps the request left open; they never
        # override what the client actually asked for.
        placeholder = "Por confirmar" if es else "TBD"
        if budget == placeholder:
            budget = _find_budget(context_text, locale)
        if deadline == placeholder:
            deadline = _find_deadline(context_text, locale)
    missing: list[str] = []
    if "Por confirmar" in budget or "TBD" in budget:
        missing.append("presupuesto" if es else "budget")
    if "Por confirmar" in deadline or "TBD" in deadline:
        missing.append("fecha límite" if es else "deadline")

    if es:
        summary = f"{project}. Entregas: {', '.join(deliverables)}."
    else:
        summary = f"{project}. Deliverables: {', '.join(deliverables)}."
    requirements: list[str] = []
    keywords = ["necesito", "requiero", "quiero", "con "] if es else ["need", "want", "require", "with "]
    for line in text.splitlines():
        cleaned = line.strip("- •")
        if any(word in line.lower() for word in keywords):
            requirements.append(cleaned)
    requirements = requirements[:4] or [summary]

    return {
        "client_name": "Cliente" if es else "Client",
        "project": project,
        "deliverables": deliverables,
        "requirements": requirements,
        "deadline": deadline,
        "budget": budget,
        "tone": "Profesional y cercano" if es else "Professional and friendly",
        "missing_info": missing,
        "summary": summary,
        "template": {"id": template["id"], "name": template["name"]} if template else None,
        "context_files": _public_context(context_files),
    }


def mock_draft(
    extraction: dict[str, Any],
    locale: str = "es",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
    context_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    es = locale.lower().startswith("es")
    project = extraction.get("project") or ("el proyecto" if es else "the project")
    deliverables = extraction.get("deliverables") or []
    missing = extraction.get("missing_info") or []
    budget = extraction.get("budget") or ("Por confirmar" if es else "TBD")
    deadline = extraction.get("deadline") or ("Por confirmar" if es else "TBD")

    deliverable_lines = "\n".join(f"- {item}" for item in deliverables) or (
        "- El servicio acordado" if es else "- The agreed service"
    )
    missing_line = ""
    if missing:
        missing_line = (
            "\nPara cerrar el alcance, necesito que confirms: "
            + ", ".join(missing)
            + ".\n"
            if es
            else "\nTo close the scope, I need you to confirm: "
            + ", ".join(missing)
            + ".\n"
        )

    context_names = [item["path"] for item in context_files or [] if item.get("ok")]
    context_line = ""
    if context_names:
        context_line = (
            "Archivos de contexto: " + ", ".join(context_names) + ".\n"
            if es
            else "Context files: " + ", ".join(context_names) + ".\n"
        )

    context_lines: list[str] = []
    if template:
        context_lines.append(
            f"Enfoque: {template['name']}." if es else f"Approach: {template['name']}."
        )
    if memories:
        pairs = [f"{item['key']}: {item['value']}" for item in memories]
        context_lines.append(
            ("Notas de contexto: " if es else "Context notes: ") + "; ".join(pairs) + "."
        )
    context_block = ("\n" + "\n".join(context_lines) + "\n") if context_lines else ""

    if es:
        subject = f"Propuesta para {project}"
        body = (
            f"Hola,\n\n"
            f"Gracias por compartir los detalles de {project}. Con la información "
            f"recibida, puedo apoyarte con:\n{deliverable_lines}\n"
            f"{missing_line}\n"
            f"{context_line}"
            f"{context_block}"
            f"Inversión: {budget}.\nPlazo: {deadline}.\n\n"
            f"¿Te funciona una llamada breve esta semana para ajustar los detalles?\n\n"
            f"Saludos."
        )
        next_steps = [
            "Confirmar alcance y fechas",
            "Ajustar propuesta y estimación",
            "Enviar para aprobación",
        ]
    else:
        subject = f"Proposal for {project}"
        body = (
            f"Hello,\n\n"
            f"Thank you for sharing the details of {project}. Based on what you "
            f"shared, I can help with:\n{deliverable_lines}\n"
            f"{missing_line}\n"
            f"{context_line}"
            f"{context_block}"
            f"Investment: {budget}.\nTimeline: {deadline}.\n\n"
            f"Would a short call this week work to review the details?\n\n"
            f"Best regards"
        )
        next_steps = [
            "Confirm scope and dates",
            "Adjust proposal and estimate",
            "Send for approval",
        ]

    return {
        "subject": subject,
        "body": body,
        "next_steps": next_steps,
        "quote": {
            "amount": budget,
            "currency": "MXN" if es else "USD",
            "notes": "Confirmar alcance y condiciones finales." if es else "Confirm final scope and terms.",
        },
        "template": {"id": template["id"], "name": template["name"]} if template else None,
    }


FOLLOWUP_SYSTEM = {
    "es": (
        "Eres Guia, asistente de seguimiento para freelancers. Escribe un correo "
        "corto, profesional y cercano para retomar un trabajo ya propuesto. Usa "
        "solo los datos de la extracción y el borrador; no inventes precios ni "
        "fechas. Incluye la nota del usuario si la hay. Responde con un objeto "
        "JSON válido y nada más."
    ),
    "en": (
        "You are Guia, a follow-up assistant for freelancers. Write a short, "
        "professional, friendly email to continue a proposal already sent. Use "
        "only the extraction and draft data; do not invent prices or dates. "
        "Include the user note if present. Reply with one valid JSON object "
        "and nothing else."
    ),
}

FOLLOWUP_USER = {
    "es": (
        "Crea un seguimiento con: subject, body (correo completo), next_steps "
        "(lista) y quote (o null). Usa la nota, la extracción y el borrador."
    ),
    "en": (
        "Create a follow-up with: subject, body (full email), next_steps (list) "
        "and quote (or null). Use the note, extraction, and draft."
    ),
}


def mock_followup(
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    es = locale.lower().startswith("es")
    project = extraction.get("project") or ("el proyecto" if es else "the project")
    budget = extraction.get("budget") or ("Por confirmar" if es else "TBD")
    deadline = extraction.get("deadline") or ("Por confirmar" if es else "TBD")
    note_text = note.strip() or (
        "Quería seguir avanzando con este trabajo."
        if es
        else "I'd like to keep this project moving."
    )

    context_lines: list[str] = []
    if template:
        context_lines.append(
            f"Enfoque: {template['name']}." if es else f"Approach: {template['name']}."
        )
    if memories:
        pairs = [f"{item['key']}: {item['value']}" for item in memories]
        context_lines.append(
            ("Notas de contexto: " if es else "Context notes: ") + "; ".join(pairs) + "."
        )
    context_block = ("\n" + "\n".join(context_lines) + "\n") if context_lines else ""

    if es:
        subject = f"Seguimiento: {project}"
        body = (
            f"Hola,\n\n{note_text}\n\n"
            f"Quería seguir con {project}.{context_block}"
            f"Inversión: {budget}. Plazo: {deadline}.\n\n"
            f"¿Te funciona una llamada breve para cerrar el siguiente paso?\n\n"
            f"Saludos."
        )
        next_steps = [
            "Confirmar siguiente paso",
            "Ajustar alcance",
            "Enviar para aprobación",
        ]
    else:
        subject = f"Follow-up: {project}"
        body = (
            f"Hello,\n\n{note_text}\n\n"
            f"I'd like to continue with {project}.{context_block}"
            f"Investment: {budget}. Timeline: {deadline}.\n\n"
            f"Would a short call work to close the next step?\n\n"
            f"Best regards"
        )
        next_steps = [
            "Confirm next step",
            "Adjust scope",
            "Send for approval",
        ]

    return {
        "subject": subject,
        "body": body,
        "next_steps": next_steps,
        "quote": draft.get("quote"),
        "template": {"id": template["id"], "name": template["name"]} if template else None,
    }


def build_followup(
    settings: Settings,
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_followup(
            extraction,
            draft,
            locale,
            note=note,
            template=template,
            memories=memories,
        )
    lang = "es" if locale.lower().startswith("es") else "en"
    context_parts: list[str] = []
    if template:
        context_parts.append(template.get("prompt", {}).get(lang, ""))
    if memories:
        context_parts.append(
            "Memorias guardadas:\n"
            + "\n".join(f"{item['key']}: {item['value']}" for item in memories)
        )
    extra = "\n\n".join(part for part in context_parts if part)
    system = FOLLOWUP_SYSTEM[lang] + (f"\n\n{extra}" if extra else "")
    user = (
        FOLLOWUP_USER[lang]
        + f"\n\nNOTE:\n{note or '(sin nota)'}"
        + "\n\nEXTRACTION:\n"
        + json.dumps(extraction, ensure_ascii=False)
        + "\n\nDRAFT:\n"
        + json.dumps(draft, ensure_ascii=False)
    )
    try:
        return chat_json(settings, system, user)
    except LLMError as exc:
        raise RuntimeError(f"Follow-up failed: {exc}") from exc


QUOTE_OPTIONS_SYSTEM = {
    "es": (
        "Eres Guia, asistente de cotización para freelancers. A partir de la "
        "extracción y el borrador, propón tres opciones de obra (esencial, "
        "estándar y premium) con alcance, inversión, plazo y siguientes pasos. "
        "No inventes datos que no estén disponibles; si falta un dato, usa "
        "'Por confirmar'. Responde con un objeto JSON válido y nada más."
    ),
    "en": (
        "You are Guia, a quoting assistant for freelancers. Based on the extraction "
        "and draft, propose three project tiers (essential, standard, premium) with "
        "scope, investment, timeline, and next steps. Do not invent missing data; "
        "use 'TBD' when a value is unavailable. Reply with one valid JSON object "
        "and nothing else."
    ),
}

QUOTE_OPTIONS_USER = {
    "es": (
        "Crea las opciones con: note, options (lista de objetos con name, scope, "
        "investment, timeline, next_steps) y recommendation (nombre de la opción "
        "recomendada)."
    ),
    "en": (
        "Create the options with: note, options (list of objects with name, scope, "
        "investment, timeline, next_steps) and recommendation (recommended option name)."
    ),
}


def _budget_amount(budget: str) -> float | None:
    match = re.search(r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)", budget or "")
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _budget_currency(budget: str) -> str:
    upper = (budget or "").upper()
    if "MXN" in upper or "PESO" in upper:
        return "MXN"
    if "USD" in upper or "DÓLAR" in upper:
        return "USD"
    return ""


def _scale_budget(budget: str, factor: float) -> str:
    amount = _budget_amount(budget or "")
    if amount is None:
        return budget or ("Por confirmar" if not (budget or "").upper().startswith("TBD") else "TBD")
    currency = _budget_currency(budget or "")
    return f"${amount * factor:,.0f}" + (f" {currency}" if currency else "")


def mock_quote_options(
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    es = locale.lower().startswith("es")
    deliverables = extraction.get("deliverables") or []
    base_scope = "; ".join(deliverables) or (
        "el servicio acordado" if es else "the agreed service"
    )
    deadline = extraction.get("deadline") or ("Por confirmar" if es else "TBD")
    budget = extraction.get("budget") or ("Por confirmar" if es else "TBD")
    tiers = (
        (
            "Esencial" if es else "Essential",
            "Alcance base: " + base_scope + ".",
            "Core scope: " + base_scope + ".",
            1.0,
        ),
        (
            "Estándar" if es else "Standard",
            "Alcance base más formulario, blog o integraciones según el caso.",
            "Core scope plus form, blog, or integrations as needed.",
            1.25,
        ),
        (
            "Premium" if es else "Premium",
            "Alcance base más soporte y ajustes adicionales.",
            "Core scope plus support and additional adjustments.",
            1.5,
        ),
    )
    options = []
    for name, scope_es, scope_en, factor in tiers:
        scope = scope_es if es else scope_en
        options.append(
            {
                "name": name,
                "scope": scope,
                "investment": _scale_budget(budget, factor),
                "timeline": deadline,
                "next_steps": [
                    "Confirmar alcance" if es else "Confirm scope",
                    "Ajustar presupuesto" if es else "Adjust budget",
                    "Aprobar y comenzar" if es else "Approve and start",
                ],
            }
        )
    return {
        "note": note.strip(),
        "options": options,
        "recommendation": "Estándar" if es else "Standard",
    }


def build_quote_options(
    settings: Settings,
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_quote_options(
            extraction,
            draft,
            locale,
            note=note,
            template=template,
            memories=memories,
        )
    lang = "es" if locale.lower().startswith("es") else "en"
    user = (
        QUOTE_OPTIONS_USER[lang]
        + f"\n\nNOTE:\n{note or '(sin nota)'}"
        + "\n\nEXTRACTION:\n"
        + json.dumps(extraction, ensure_ascii=False)
        + "\n\nDRAFT:\n"
        + json.dumps(draft, ensure_ascii=False)
    )
    try:
        return chat_json(settings, QUOTE_OPTIONS_SYSTEM[lang], user)
    except LLMError as exc:
        raise RuntimeError(f"Quote options failed: {exc}") from exc


def extract(
    settings: Settings,
    input_text: str,
    locale: str = "es",
    extra_system: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
    context_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_extraction(
            input_text, locale, template=template, context_files=context_files
        )
    lang = "es" if locale.lower().startswith("es") else "en"
    system = EXTRACTION_SYSTEM[lang]
    if extra_system:
        system = f"{system}\n\n{extra_system}"
    user = EXTRACTION_USER[lang] + "\n\nREQUEST:\n" + input_text
    appendix = _context_appendix(context_files)
    if appendix:
        user += "\n\n" + appendix
    try:
        return chat_json(settings, system, user)
    except LLMError as exc:
        raise RuntimeError(f"Extraction failed: {exc}") from exc


def build_draft(
    settings: Settings,
    extraction: dict[str, Any],
    locale: str = "es",
    extra_system: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
    context_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_draft(
            extraction,
            locale,
            template=template,
            memories=memories,
            context_files=context_files,
        )
    lang = "es" if locale.lower().startswith("es") else "en"
    system = DRAFT_SYSTEM[lang]
    if extra_system:
        system = f"{system}\n\n{extra_system}"
    user = (
        DRAFT_USER[lang]
        + "\n\nEXTRACTION:\n"
        + json.dumps(extraction, ensure_ascii=False)
    )
    appendix = _context_appendix(context_files)
    if appendix:
        user += "\n\n" + appendix
    try:
        return chat_json(settings, system, user)
    except LLMError as exc:
        raise RuntimeError(f"Draft failed: {exc}") from exc


def run_workflow(
    settings: Settings,
    session_id: str,
    input_text: str,
    locale: str = "es",
    agent: dict[str, Any] | None = None,
    template: dict[str, Any] | None = None,
    workspace_root: str = ".",
    context_files: list[str] | None = None,
) -> dict[str, Any] | None:
    memories = db.list_memories()
    lang = "es" if locale.lower().startswith("es") else "en"
    context_parts: list[str] = []
    if agent and agent.get("system_prompt"):
        context_parts.append(agent["system_prompt"])
    if template:
        context_parts.append(template.get("prompt", {}).get(lang, ""))
    if memories:
        context_parts.append(
            "Memorias guardadas:\n" + "\n".join(f"{item['key']}: {item['value']}" for item in memories)
        )
    extra_system = "\n\n".join(part for part in context_parts if part)

    gathered = gather_context(workspace_root, context_files, session_id=session_id)
    extraction = extract(
        settings,
        input_text,
        locale,
        extra_system=extra_system,
        template=template,
        memories=memories,
        context_files=gathered,
    )
    db.save_extraction(session_id, extraction)
    draft = build_draft(
        settings,
        extraction,
        locale,
        extra_system=extra_system,
        template=template,
        memories=memories,
        context_files=gathered,
    )
    db.save_draft(session_id, draft)
    db.set_session_memories(session_id, memories)
    db.add_message(session_id, "assistant", "Extracción y borrador listos.", kind="system")
    return db.get_session(session_id)