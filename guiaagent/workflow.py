"""Workflow orchestration: extract, draft, persist, and return a session."""

from __future__ import annotations

import html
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

def _lang(locale: str | None) -> str:
    low = (locale or "es").lower()
    if low.startswith("pt"):
        return "pt"
    if low.startswith("en"):
        return "en"
    return "es"


def _placeholder(locale: str | None) -> str:
    return {"es": "Por confirmar", "pt": "A confirmar", "en": "TBD"}[_lang(locale)]


EXTRACTION_SYSTEM = {
    "es": (
        "Eres Guia, un asistente de captura de clientes. Lee la petición y extrae "
        "solo información que está o claramente implicada. No inventes precios, "
        "fechas ni marcas. Si falta un dato, déjalo en 'Por confirmar' y úsalo "
        "en missing_info. Responde con un objeto JSON válido y nada más."
    ),
    "pt": (
        "Você é Guia, um assistente de briefing para freelancers. Leia o pedido e "
        "extraia apenas informações presentes ou claramente implícitas. Não invente "
        "preços, datas ou marcas. Quando faltar um dado, use 'A confirmar' e inclua "
        "em missing_info. Responda com um único objeto JSON válido e nada mais."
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
    "pt": (
        "Extraia: client_name, project, deliverables (lista), requirements (lista), "
        "deadline, budget, tone, missing_info (lista), summary (uma frase).\n"
        "Use 'A confirmar' para deadline/budget se não aparecerem."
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
    "pt": (
        "Você é Guia, redator de propostas para freelancers. Escreva um e-mail "
        "curto, profissional e acolhedor. Não prometa prazos ou preços que não "
        "estejam na extração. Inclua uma chamada para ação clara. Responda com um "
        "único objeto JSON válido e nada mais."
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
    "pt": (
        "Crie uma proposta com: subject, body (e-mail completo), next_steps (lista), "
        "quote (objeto com amount/currency/notes ou null). Use os dados da extração."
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
    lang = _lang(locale)
    cues = {
        "es": [
            ("landing page", "landing page"),
            ("tienda en línea", "tienda en línea"),
            ("tienda online", "tienda en línea"),
            ("e-commerce", "tienda en línea"),
            ("sitio web", "sitio web"),
            ("página web", "página web"),
            ("catálogo", "catálogo"),
            ("app", "aplicación"),
            ("aplicación", "aplicación"),
            ("crm", "CRM"),
            ("diseño", "diseño"),
            ("identidad visual", "identidad visual"),
            ("logo", "logo"),
            ("copy", "copy"),
            ("contenido", "contenido"),
            ("base de datos", "base de datos"),
            ("automatización", "automatización"),
        ],
        "pt": [
            ("landing page", "landing page"),
            ("loja virtual", "loja virtual"),
            ("e-commerce", "e-commerce"),
            ("site", "site"),
            ("página web", "página web"),
            ("aplicativo", "aplicativo"),
            ("app", "aplicativo"),
            ("crm", "CRM"),
            ("design", "design"),
            ("identidade visual", "identidade visual"),
            ("logo", "logo"),
            ("copy", "copy"),
            ("conteúdo", "conteúdo"),
            ("banco de dados", "banco de dados"),
            ("automação", "automação"),
        ],
        "en": [
            ("landing page", "landing page"),
            ("website", "website"),
            ("web site", "website"),
            ("e-commerce", "e-commerce store"),
            ("app", "app"),
            ("application", "application"),
            ("crm", "CRM"),
            ("design", "design"),
            ("logo", "logo"),
            ("copy", "copy"),
            ("content", "content"),
            ("database", "database"),
            ("automation", "automation"),
        ],
    }[lang]
    lowered = text.lower()
    found: list[str] = []
    for needle, label in cues:
        if needle.lower() in lowered and label not in found:
            found.append(label)
    fallback = {
        "es": ["Servicio acordado"],
        "pt": ["Serviço acordado"],
        "en": ["Agreed service"],
    }[lang]
    return found[:3] or fallback


_CURRENCY_SUFFIX = (
    r"(?:mxn|mexicanos?|cop|ars|clp|pen|soles|brl|reais|usd|d[óo]lares?|pesos)"
)


def _find_budget(text: str, locale: str = "es") -> str:
    placeholder = _placeholder(locale)
    patterns = [
        rf"(?:R\$|S/|\$)\s?\d{{1,3}}(?:[.,]\d{{3}})*(?:[.,]\d+)?(?:\s*{_CURRENCY_SUFFIX})?",
        rf"\b\d{{1,3}}(?:[.,]\d{{3}})*(?:[.,]\d+)?\s*{_CURRENCY_SUFFIX}\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(0).strip()
    if re.search(r"\bpresupuesto\b|\bor[çc]amento\b|\bbudget\b", text, re.I):
        return placeholder
    return placeholder


def _find_deadline(text: str, locale: str = "es") -> str:
    placeholder = _placeholder(locale)
    months_es = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
    months_pt = "janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"
    months_en = "january|february|march|april|may|june|july|august|september|october|november|december"
    patterns = [
        rf"(?:la\s+)?semana\s+del\s+\d{{1,2}}\s+de\s+(?:{months_es})",
        rf"\d{{1,2}}\s+de\s+(?:{months_es})(?:\s+de\s+\d{{4}})?",
        rf"(?:a\s+)?semana\s+de\s+\d{{1,2}}\s+de\s+(?:{months_pt})",
        rf"\d{{1,2}}\s+de\s+(?:{months_pt})(?:\s+de\s+\d{{4}})?",
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
        rf"(?:by\s+)?(?:{months_en})\s+\d{{1,2}}(?:,?\s+\d{{4}})?",
        r"\b(?:pr[óo]xima\s+semana|esta\s+semana|fin\s+de\s+mes|fim\s+do\s+m[êe]s|quincena|ma[ñn]ana|amanh[ãa]|next\s+week|this\s+week|tomorrow)\b",
    ]
    weekdays_es = "lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo"
    weekdays_pt = "segunda(?:-feira)?|ter[çc]a(?:-feira)?|quarta(?:-feira)?|quinta(?:-feira)?|sexta(?:-feira)?|s[áa]bado|domingo"
    weekdays_en = "monday|tuesday|wednesday|thursday|friday|saturday|sunday"
    patterns.extend(
        [
            rf"\b(?:el\s+)?(?:{weekdays_es})\b",
            rf"\b(?:na\s+)?(?:{weekdays_pt})\b",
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
        r"\b(?:para|para el|para la|antes de la)\s+(?:la\s+)?(?:semana|pr[óo]xima\s+semana|esta\s+semana|fin\s+de\s+mes|quincena)\b",
        r"\bfecha\s+(?:de\s+)?l[íi]mite\b",
        r"\b\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b",
    ),
    "pt": (
        r"\b(?:o\s+)?or[çc]amento\b",
        r"\bprazo\b",
        r"\b(?:para|at[ée])\s+(?:a\s+)?(?:semana|pr[óo]xima\s+semana|esta\s+semana|fim\s+do\s+m[êe]s)\b",
        r"\b\d{1,2}\s+de\s+(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b",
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

    lang = _lang(locale)
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    candidate = sentences[0] if sentences else text.strip()
    cut = len(candidate)
    for pattern in _PROJECT_CUE_PATTERNS[lang]:
        match = re.search(pattern, candidate, re.I)
        if match and match.start() < cut:
            cut = match.start()
    if cut < len(candidate):
        candidate = candidate[:cut]
    candidate = re.sub(r"[,;:]\s*(?:con|com|with|y|e|and)\s*$", "", candidate, flags=re.I)
    candidate = re.sub(
        r"^\s*(?:necesito|requiero|quiero|me gust[áa]ría|busco|preciso(?:\s+de)?|quero|gostaria\s+de|need\w*|want\w*)\s+",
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
    client_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    lang = _lang(locale)
    placeholder = _placeholder(lang)
    text = input_text.strip()
    project = _project_scope(text, lang)
    if not project:
        project = {"es": "Servicio nuevo", "pt": "Novo serviço", "en": "New service"}[lang]
    project = project[:1].upper() + project[1:]

    deliverables = _find_deliverables(text, lang)
    budget = _find_budget(text, lang)
    deadline = _find_deadline(text, lang)
    context_text = "\n".join(
        str(item.get("content", "")) for item in context_files or [] if item.get("ok")
    )
    if context_text:
        # Context documents fill gaps the request left open; they never
        # override what the client actually asked for.
        if budget == placeholder:
            budget = _find_budget(context_text, lang)
        if deadline == placeholder:
            deadline = _find_deadline(context_text, lang)
    missing: list[str] = []
    if any(token in budget for token in ("Por confirmar", "A confirmar", "TBD")):
        missing.append({"es": "presupuesto", "pt": "orçamento", "en": "budget"}[lang])
    if any(token in deadline for token in ("Por confirmar", "A confirmar", "TBD")):
        missing.append({"es": "fecha límite", "pt": "prazo", "en": "deadline"}[lang])

    if lang == "es":
        summary = f"{project}. Entregas: {', '.join(deliverables)}."
        keywords = ["necesito", "requiero", "quiero", "con "]
    elif lang == "pt":
        summary = f"{project}. Entregáveis: {', '.join(deliverables)}."
        keywords = ["preciso", "quero", "gostaria", "com "]
    else:
        summary = f"{project}. Deliverables: {', '.join(deliverables)}."
        keywords = ["need", "want", "require", "with "]

    requirements: list[str] = []
    for line in text.splitlines():
        cleaned = line.strip("- •")
        if any(word in line.lower() for word in keywords):
            requirements.append(cleaned)
    requirements = requirements[:4] or [summary]

    profile_name = str((client_profile or {}).get("name") or "").strip()
    client_name = profile_name or {"es": "Cliente", "pt": "Cliente", "en": "Client"}[lang]

    return {
        "client_name": client_name,
        "project": project,
        "deliverables": deliverables,
        "requirements": requirements,
        "deadline": deadline,
        "budget": budget,
        "tone": {
            "es": "Profesional y cercano",
            "pt": "Profissional e acolhedor",
            "en": "Professional and friendly",
        }[lang],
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
    client_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    lang = _lang(locale)
    placeholder = _placeholder(lang)
    project = extraction.get("project") or {
        "es": "el proyecto",
        "pt": "o projeto",
        "en": "the project",
    }[lang]
    deliverables = extraction.get("deliverables") or []
    missing = extraction.get("missing_info") or []
    budget = extraction.get("budget") or placeholder
    deadline = extraction.get("deadline") or placeholder

    raw_client_name = str(
        (client_profile or {}).get("name") or extraction.get("client_name") or ""
    ).strip()
    personalized_name = (
        raw_client_name if raw_client_name not in {"", "Cliente", "Client"} else ""
    )

    deliverable_lines = "\n".join(f"- {item}" for item in deliverables) or {
        "es": "- El servicio acordado",
        "pt": "- O serviço acordado",
        "en": "- The agreed service",
    }[lang]
    missing_line = ""
    if missing:
        if lang == "es":
            missing_line = "\nPara cerrar el alcance, necesito que confirms: " + ", ".join(missing) + ".\n"
        elif lang == "pt":
            missing_line = "\nPara fechar o escopo, preciso confirmar: " + ", ".join(missing) + ".\n"
        else:
            missing_line = "\nTo close the scope, I need you to confirm: " + ", ".join(missing) + ".\n"

    context_names = [item["path"] for item in context_files or [] if item.get("ok")]
    context_line = ""
    if context_names:
        prefix = {
            "es": "Archivos de contexto: ",
            "pt": "Arquivos de contexto: ",
            "en": "Context files: ",
        }[lang]
        context_line = prefix + ", ".join(context_names) + ".\n"

    context_lines: list[str] = []
    if template:
        label = {"es": "Enfoque", "pt": "Abordagem", "en": "Approach"}[lang]
        context_lines.append(f"{label}: {template['name']}.")
    if client_profile and str(client_profile.get("notes") or "").strip():
        note_label = {
            "es": "Nota del cliente",
            "pt": "Nota do cliente",
            "en": "Client note",
        }[lang]
        context_lines.append(f"{note_label}: {str(client_profile['notes']).strip()}")
    if memories:
        pairs = [f"{item['key']}: {item['value']}" for item in memories]
        mem_prefix = {
            "es": "Notas de contexto: ",
            "pt": "Notas de contexto: ",
            "en": "Context notes: ",
        }[lang]
        context_lines.append(mem_prefix + "; ".join(pairs) + ".")
    context_block = ("\n" + "\n".join(context_lines) + "\n") if context_lines else ""

    template_id = template.get("id") if template else None
    if template_id == "scoping":
        if lang == "es":
            subject = f"Alcance del proyecto: {project}"
            risks = (
                "\n".join(f"- Falta confirmar: {item}" for item in missing)
                or "- Dependencias de contenido y aprobaciones a tiempo."
            )
            body = (
                f"# Alcance: {project}\n\n"
                f"## En alcance\n{deliverable_lines}\n\n"
                f"## Fuera de alcance\n"
                f"- Cambios mayores fuera de los entregables listados.\n"
                f"- Integraciones o licencias de terceros no especificadas.\n\n"
                f"## Supuestos y riesgos\n{risks}\n\n"
                f"{context_line}{context_block}"
                f"## Estimación y plazo\n- Inversión: {budget}\n- Plazo objetivo: {deadline}\n"
            )
            next_steps = [
                "Validar lista de entregables en alcance",
                "Confirmar exclusiones y supuestos",
                "Aprobar alcance para iniciar",
            ]
        elif lang == "pt":
            subject = f"Escopo do projeto: {project}"
            risks = (
                "\n".join(f"- A confirmar: {item}" for item in missing)
                or "- Dependências de conteúdo e aprovações no prazo."
            )
            body = (
                f"# Escopo: {project}\n\n"
                f"## No escopo\n{deliverable_lines}\n\n"
                f"## Fora de escopo\n"
                f"- Alterações maiores fora dos entregáveis listados.\n"
                f"- Integrações ou licenças de terceiros não especificadas.\n\n"
                f"## Premissas e riscos\n{risks}\n\n"
                f"{context_line}{context_block}"
                f"## Estimativa e prazo\n- Investimento: {budget}\n- Prazo alvo: {deadline}\n"
            )
            next_steps = [
                "Validar lista de entregáveis no escopo",
                "Confirmar exclusões e premissas",
                "Aprovar escopo para iniciar",
            ]
        else:
            subject = f"Project scope: {project}"
            risks = (
                "\n".join(f"- Needs confirmation: {item}" for item in missing)
                or "- Timely client content and review sign-off."
            )
            body = (
                f"# Scope: {project}\n\n"
                f"## In scope\n{deliverable_lines}\n\n"
                f"## Out of scope\n"
                f"- Major changes outside the listed deliverables.\n"
                f"- Unspecified third-party licenses or integrations.\n\n"
                f"## Assumptions & risks\n{risks}\n\n"
                f"{context_line}{context_block}"
                f"## Estimate & timeline\n- Investment: {budget}\n- Target timeline: {deadline}\n"
            )
            next_steps = [
                "Validate in-scope deliverables",
                "Confirm exclusions and assumptions",
                "Approve scope to kick off",
            ]
    elif template_id == "project-notes":
        if lang == "es":
            subject = f"Notas de proyecto: {project}"
            questions = (
                "\n".join(f"- {item}" for item in missing)
                or "- Confirmar criterios de cierre y fecha de revisión."
            )
            body = (
                f"# Notas de proyecto: {project}\n\n"
                f"## Resumen\n{extraction.get('summary') or project}\n\n"
                f"## Decisiones clave\n{deliverable_lines}\n\n"
                f"## Acciones pendientes\n"
                f"- [ ] Confirmar alcance final (Responsable: Cliente)\n"
                f"- [ ] Preparar siguiente entrega para {deadline} (Responsable: Equipo)\n\n"
                f"## Preguntas abiertas\n{questions}\n\n"
                f"{context_line}{context_block}"
                f"Presupuesto de referencia: {budget}.\n"
            )
            next_steps = [
                "Compartir notas con el cliente",
                "Confirmar responsables y fechas",
                "Resolver preguntas abiertas",
            ]
        elif lang == "pt":
            subject = f"Notas do projeto: {project}"
            questions = (
                "\n".join(f"- {item}" for item in missing)
                or "- Confirmar critérios de entrega e próxima revisão."
            )
            body = (
                f"# Notas do projeto: {project}\n\n"
                f"## Resumo\n{extraction.get('summary') or project}\n\n"
                f"## Decisões-chave\n{deliverable_lines}\n\n"
                f"## Próximas ações\n"
                f"- [ ] Confirmar escopo final (Responsável: Cliente)\n"
                f"- [ ] Preparar próxima entrega para {deadline} (Responsável: Equipe)\n\n"
                f"## Perguntas em aberto\n{questions}\n\n"
                f"{context_line}{context_block}"
                f"Orçamento de referência: {budget}.\n"
            )
            next_steps = [
                "Compartilhar notas com o cliente",
                "Confirmar responsáveis e prazos",
                "Resolver perguntas em aberto",
            ]
        else:
            subject = f"Project notes: {project}"
            questions = (
                "\n".join(f"- {item}" for item in missing)
                or "- Confirm sign-off criteria and next review date."
            )
            body = (
                f"# Project notes: {project}\n\n"
                f"## Summary\n{extraction.get('summary') or project}\n\n"
                f"## Key decisions\n{deliverable_lines}\n\n"
                f"## Action items\n"
                f"- [ ] Confirm final scope (Owner: Client)\n"
                f"- [ ] Prepare next milestone for {deadline} (Owner: Team)\n\n"
                f"## Open questions\n{questions}\n\n"
                f"{context_line}{context_block}"
                f"Reference budget: {budget}.\n"
            )
            next_steps = [
                "Share notes with stakeholders",
                "Confirm owners and due dates",
                "Resolve open questions",
            ]
    elif lang == "es":
        greeting = f"Hola {personalized_name}," if personalized_name else "Hola,"
        subject = f"Propuesta para {project}"
        body = (
            f"{greeting}\n\n"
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
    elif lang == "pt":
        greeting = f"Olá {personalized_name}," if personalized_name else "Olá,"
        subject = f"Proposta para {project}"
        body = (
            f"{greeting}\n\n"
            f"Obrigado por compartilhar os detalhes de {project}. Com as informações "
            f"recebidas, posso ajudar com:\n{deliverable_lines}\n"
            f"{missing_line}\n"
            f"{context_line}"
            f"{context_block}"
            f"Investimento: {budget}.\nPrazo: {deadline}.\n\n"
            f"Funciona fazermos uma chamada rápida esta semana para alinhar os detalhes?\n\n"
            f"Abraços."
        )
        next_steps = [
            "Confirmar escopo e prazos",
            "Ajustar proposta e estimativa",
            "Enviar para aprovação",
        ]
    else:
        greeting = f"Hello {personalized_name}," if personalized_name else "Hello,"
        subject = f"Proposal for {project}"
        body = (
            f"{greeting}\n\n"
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

    default_currency = {"es": "MXN", "pt": "BRL", "en": "USD"}[lang]
    profile_currency = str((client_profile or {}).get("currency") or "").strip().upper()
    detected_currency = _budget_currency(budget) or profile_currency or default_currency
    quote_notes = {
        "es": "Confirmar alcance y condiciones finales.",
        "pt": "Confirmar escopo e condições finais.",
        "en": "Confirm final scope and terms.",
    }[lang]
    return {
        "subject": subject,
        "body": body,
        "next_steps": next_steps,
        "quote": {
            "amount": budget,
            "currency": detected_currency,
            "notes": quote_notes,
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
    "pt": (
        "Você é Guia, assistente de acompanhamento para freelancers. Escreva um "
        "e-mail curto, profissional e acolhedor para retomar uma proposta enviada. "
        "Use apenas os dados da extração e do rascunho; não invente preços ou datas. "
        "Inclua a nota do usuário, se houver. Responda com um único objeto JSON válido."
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
    "pt": (
        "Crie um acompanhamento com: subject, body (e-mail completo), next_steps "
        "(lista) e quote (ou null). Use a nota, a extração e o rascunho."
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
    lang = _lang(locale)
    placeholder = _placeholder(lang)
    project = extraction.get("project") or {
        "es": "el proyecto",
        "pt": "o projeto",
        "en": "the project",
    }[lang]
    budget = extraction.get("budget") or placeholder
    deadline = extraction.get("deadline") or placeholder
    note_text = note.strip() or {
        "es": "Quería seguir avanzando con este trabajo.",
        "pt": "Gostaria de seguir avançando com este trabalho.",
        "en": "I'd like to keep this project moving.",
    }[lang]

    context_lines: list[str] = []
    if template:
        label = {"es": "Enfoque", "pt": "Abordagem", "en": "Approach"}[lang]
        context_lines.append(f"{label}: {template['name']}.")
    if memories:
        pairs = [f"{item['key']}: {item['value']}" for item in memories]
        mem_prefix = {
            "es": "Notas de contexto: ",
            "pt": "Notas de contexto: ",
            "en": "Context notes: ",
        }[lang]
        context_lines.append(mem_prefix + "; ".join(pairs) + ".")
    context_block = ("\n" + "\n".join(context_lines) + "\n") if context_lines else ""

    if lang == "es":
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
    elif lang == "pt":
        subject = f"Acompanhamento: {project}"
        body = (
            f"Olá,\n\n{note_text}\n\n"
            f"Gostaria de continuar com {project}.{context_block}"
            f"Investimento: {budget}. Prazo: {deadline}.\n\n"
            f"Funciona fazermos uma chamada rápida para fechar o próximo passo?\n\n"
            f"Abraços."
        )
        next_steps = [
            "Confirmar próximo passo",
            "Ajustar escopo",
            "Enviar para aprovação",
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
    lang = _lang(locale)
    context_parts: list[str] = []
    if template:
        prompt_map = template.get("prompt", {})
        context_parts.append(prompt_map.get(lang) or prompt_map.get("es") or "")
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
    "pt": (
        "Você é Guia, assistente de orçamento para freelancers. A partir da "
        "extração e do rascunho, proponha três opções (Essencial, Padrão e Premium) "
        "com escopo, investimento, prazo e próximos passos. Não invente dados "
        "ausentes; use 'A confirmar'. Responda com um único objeto JSON válido."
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
    "pt": (
        "Crie as opções com: note, options (lista de objetos com name, scope, "
        "investment, timeline, next_steps) e recommendation (nome da opção recomendada)."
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
    if "MXN" in upper or "MEXICANO" in upper:
        return "MXN"
    if "COP" in upper:
        return "COP"
    if "ARS" in upper:
        return "ARS"
    if "CLP" in upper:
        return "CLP"
    if "PEN" in upper or "SOLES" in upper or upper.lstrip().startswith("S/"):
        return "PEN"
    if "BRL" in upper or "REAIS" in upper or "R$" in upper:
        return "BRL"
    if "USD" in upper or "DÓLAR" in upper or "DOLAR" in upper:
        return "USD"
    if "PESO" in upper:
        return "MXN"
    return ""


def _scale_budget(budget: str, factor: float) -> str:
    amount = _budget_amount(budget or "")
    if amount is None:
        return budget or "Por confirmar"
    currency = _budget_currency(budget or "")
    if currency == "BRL" and "R$" in (budget or ""):
        prefix = "R$ "
    elif currency == "PEN" and "S/" in (budget or ""):
        prefix = "S/ "
    else:
        prefix = "$"
    return f"{prefix}{amount * factor:,.0f}" + (f" {currency}" if currency else "")


def mock_quote_options(
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    lang = _lang(locale)
    placeholder = _placeholder(lang)
    deliverables = extraction.get("deliverables") or []
    base_scope = "; ".join(deliverables) or {
        "es": "el servicio acordado",
        "pt": "o serviço acordado",
        "en": "the agreed service",
    }[lang]
    deadline = extraction.get("deadline") or placeholder
    budget = extraction.get("budget") or placeholder
    tiers_by_lang = {
        "es": (
            ("Esencial", "Alcance base: " + base_scope + ".", 1.0),
            ("Estándar", "Alcance base más formulario, blog o integraciones según el caso.", 1.25),
            ("Premium", "Alcance base más soporte y ajustes adicionales.", 1.5),
        ),
        "pt": (
            ("Essencial", "Escopo base: " + base_scope + ".", 1.0),
            ("Padrão", "Escopo base mais formulário, blog ou integrações conforme necessário.", 1.25),
            ("Premium", "Escopo base mais suporte e ajustes adicionais.", 1.5),
        ),
        "en": (
            ("Essential", "Core scope: " + base_scope + ".", 1.0),
            ("Standard", "Core scope plus form, blog, or integrations as needed.", 1.25),
            ("Premium", "Core scope plus support and additional adjustments.", 1.5),
        ),
    }[lang]
    steps_by_lang = {
        "es": ["Confirmar alcance", "Ajustar presupuesto", "Aprobar y comenzar"],
        "pt": ["Confirmar escopo", "Ajustar orçamento", "Aprovar e começar"],
        "en": ["Confirm scope", "Adjust budget", "Approve and start"],
    }[lang]
    options = [
        {
            "name": name,
            "scope": scope,
            "investment": _scale_budget(budget, factor),
            "timeline": deadline,
            "next_steps": list(steps_by_lang),
        }
        for name, scope, factor in tiers_by_lang
    ]
    return {
        "note": note.strip(),
        "options": options,
        "recommendation": {"es": "Estándar", "pt": "Padrão", "en": "Standard"}[lang],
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
    lang = _lang(locale)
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


FOLLOWUP_SEQUENCE_SYSTEM = {
    "es": (
        "Eres Guia, asistente de seguimiento comercial para freelancers. A partir "
        "de la extracción y el borrador, crea una secuencia breve de correos de "
        "seguimiento (sin sonar insistente). No inventes precios ni fechas. "
        "Responde con un objeto JSON válido y nada más."
    ),
    "pt": (
        "Você é Guia, assistente de acompanhamento comercial para freelancers. A "
        "partir da extração e do rascunho, crie uma sequência curta de mensagens "
        "de acompanhamento sem parecer insistente. Não invente preços nem datas. "
        "Responda com um único objeto JSON válido."
    ),
    "en": (
        "You are Guia, a follow-up assistant for freelancers. Based on the "
        "extraction and draft, create a short sequence of follow-up messages "
        "without sounding pushy. Do not invent prices or dates. Reply with one "
        "valid JSON object and nothing else."
    ),
}

FOLLOWUP_SEQUENCE_USER = {
    "es": (
        "Devuelve un JSON con: note y steps (lista de objetos con step, "
        "day_offset, label, subject, body)."
    ),
    "pt": (
        "Retorne um JSON com: note e steps (lista de objetos com step, "
        "day_offset, label, subject, body)."
    ),
    "en": (
        "Return JSON with: note and steps (list of objects with step, "
        "day_offset, label, subject, body)."
    ),
}


def mock_followup_sequence(
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    steps: int = 3,
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    lang = _lang(locale)
    placeholder = _placeholder(lang)
    count = max(2, min(int(steps or 3), 5))
    project = extraction.get("project") or {
        "es": "el proyecto",
        "pt": "o projeto",
        "en": "the project",
    }[lang]
    budget = extraction.get("budget") or placeholder
    deadline = extraction.get("deadline") or placeholder
    clean_note = note.strip()
    note_line = f"{clean_note}\n\n" if clean_note else ""

    if lang == "es":
        cadence = [
            (
                2,
                "Día 2 · Confirmación inicial",
                f"Seguimiento 1: {project}",
                f"Hola,\n\n{note_line}Solo paso a confirmar si pudiste revisar la propuesta para {project}. Quedo atento por si quieres ajustar algún detalle.\n\nSaludos.",
            ),
            (
                5,
                "Día 5 · Alcance y calendario",
                f"Seguimiento 2: {project}",
                f"Hola,\n\nRetomo {project} para reservar espacio en calendario. Referencia actual — Inversión: {budget}, plazo: {deadline}. ¿Te funciona una llamada de 15 minutos esta semana?\n\nSaludos.",
            ),
            (
                10,
                "Día 10 · Cierre amable",
                f"Cierre de seguimiento: {project}",
                f"Hola,\n\nNo quiero saturarte con correos sobre {project}. Si prefieres retomarlo más adelante, avísame cuando te convenga y con gusto continuamos.\n\nSaludos.",
            ),
            (
                14,
                "Día 14 · Alternativa de alcance",
                f"Opción modular: {project}",
                f"Hola,\n\nSi ayuda empezar con una primera fase más acotada para {project}, puedo preparar un alcance reducido.\n\nSaludos.",
            ),
            (
                21,
                "Día 21 · Archivo temporal",
                f"Dejamos abierto {project}",
                f"Hola,\n\nDejo este hilo pausado por ahora; cuando quieras retomar {project}, solo respóndeme por aquí.\n\nSaludos.",
            ),
        ]
    elif lang == "pt":
        cadence = [
            (
                2,
                "Dia 2 · Confirmação inicial",
                f"Acompanhamento 1: {project}",
                f"Olá,\n\n{note_line}Passando apenas para confirmar se você conseguiu revisar a proposta para {project}. Fico à disposição para ajustar qualquer detalhe.\n\nAbraços.",
            ),
            (
                5,
                "Dia 5 · Escopo e agenda",
                f"Acompanhamento 2: {project}",
                f"Olá,\n\nRetomo {project} para reservar espaço na agenda. Referência atual — Investimento: {budget}, prazo: {deadline}. Funciona fazermos uma chamada de 15 minutos esta semana?\n\nAbraços.",
            ),
            (
                10,
                "Dia 10 · Encerramento cordial",
                f"Fechamento de acompanhamento: {project}",
                f"Olá,\n\nNão quero lotar sua caixa de entrada sobre {project}. Se preferir retomar mais adiante, é só me avisar quando fizer sentido.\n\nAbraços.",
            ),
            (
                14,
                "Dia 14 · Opção modular",
                f"Primeira fase: {project}",
                f"Olá,\n\nSe ajudar começar com uma primeira fase menor para {project}, posso montar um escopo enxuto.\n\nAbraços.",
            ),
            (
                21,
                "Dia 21 · Pausa no tópico",
                f"Deixamos {project} em aberto",
                f"Olá,\n\nVou pausar os acompanhamentos por aqui; quando quiser retomar {project}, basta responder a este e-mail.\n\nAbraços.",
            ),
        ]
    else:
        cadence = [
            (
                2,
                "Day 2 · Quick check-in",
                f"Follow-up 1: {project}",
                f"Hello,\n\n{note_line}Just checking in to see if you had a chance to review the proposal for {project}. Happy to adjust any detail.\n\nBest regards",
            ),
            (
                5,
                "Day 5 · Scope & timeline",
                f"Follow-up 2: {project}",
                f"Hello,\n\nFollowing up on {project} so we can lock in timeline capacity. Current reference — Investment: {budget}, timeline: {deadline}. Would a 15-minute call this week help?\n\nBest regards",
            ),
            (
                10,
                "Day 10 · Close the loop",
                f"Closing the loop: {project}",
                f"Hello,\n\nI don't want to crowd your inbox regarding {project}. If timing shifted, just let me know whenever you're ready to pick it back up.\n\nBest regards",
            ),
            (
                14,
                "Day 14 · Lighter scope option",
                f"Phased option: {project}",
                f"Hello,\n\nIf starting with a smaller phase for {project} works better, I can put together a pared-back scope.\n\nBest regards",
            ),
            (
                21,
                "Day 21 · Parking the thread",
                f"Keeping {project} open",
                f"Hello,\n\nI'll pause follow-ups here for now — whenever you want to revisit {project}, just reply to this thread.\n\nBest regards",
            ),
        ]

    sequence_steps = [
        {
            "step": idx,
            "day_offset": day_offset,
            "label": label,
            "subject": subject,
            "body": body,
        }
        for idx, (day_offset, label, subject, body) in enumerate(cadence[:count], start=1)
    ]
    return {
        "note": clean_note,
        "steps": sequence_steps,
        "template": {"id": template["id"], "name": template["name"]} if template else None,
    }


def build_followup_sequence(
    settings: Settings,
    extraction: dict[str, Any],
    draft: dict[str, Any],
    locale: str = "es",
    note: str = "",
    steps: int = 3,
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_followup_sequence(
            extraction,
            draft,
            locale,
            note=note,
            steps=steps,
            template=template,
            memories=memories,
        )
    lang = _lang(locale)
    count = max(2, min(int(steps or 3), 5))
    user = (
        FOLLOWUP_SEQUENCE_USER[lang]
        + f"\n\nSTEPS: {count}\nNOTE:\n{note or '(sin nota)'}"
        + "\n\nEXTRACTION:\n"
        + json.dumps(extraction, ensure_ascii=False)
        + "\n\nDRAFT:\n"
        + json.dumps(draft, ensure_ascii=False)
    )
    try:
        return chat_json(settings, FOLLOWUP_SEQUENCE_SYSTEM[lang], user)
    except LLMError as exc:
        raise RuntimeError(f"Follow-up sequence failed: {exc}") from exc


def build_quote_comparison(
    quote_options: dict[str, Any], locale: str = "es"
) -> dict[str, Any]:
    """Build a structured side-by-side comparison matrix from quote options."""

    placeholder = _placeholder(locale)
    options = quote_options.get("options") or []
    recommendation = quote_options.get("recommendation") or ""
    base_amount = _budget_amount(options[0].get("investment", "")) if options else None
    rows: list[dict[str, Any]] = []
    for idx, option in enumerate(options):
        investment = str(option.get("investment") or "")
        amount = _budget_amount(investment)
        if idx == 0:
            delta = "Base"
        elif base_amount and amount is not None and base_amount > 0:
            pct = round(((amount - base_amount) / base_amount) * 100)
            delta = f"+{pct}%" if pct >= 0 else f"{pct}%"
        else:
            delta = "—"
        steps = option.get("next_steps") or []
        rows.append(
            {
                "index": idx,
                "name": option.get("name") or f"Option {idx + 1}",
                "recommended": bool(option.get("name") == recommendation),
                "investment": investment or placeholder,
                "delta_vs_base": delta,
                "timeline": option.get("timeline") or "—",
                "scope": option.get("scope") or "",
                "next_steps_count": len(steps) if isinstance(steps, list) else 0,
            }
        )
    return {
        "recommendation": recommendation,
        "base_investment": options[0].get("investment") if options else None,
        "rows": rows,
    }


def extract(
    settings: Settings,
    input_text: str,
    locale: str = "es",
    extra_system: str = "",
    template: dict[str, Any] | None = None,
    memories: list[dict[str, str]] | None = None,
    context_files: list[dict[str, Any]] | None = None,
    client_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_extraction(
            input_text,
            locale,
            template=template,
            context_files=context_files,
            client_profile=client_profile,
        )
    lang = _lang(locale)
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
    client_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if settings.mock:
        return mock_draft(
            extraction,
            locale,
            template=template,
            memories=memories,
            context_files=context_files,
            client_profile=client_profile,
        )
    lang = _lang(locale)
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
    client_profile: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    memories = db.list_memories()
    lang = _lang(locale)
    context_parts: list[str] = []
    if agent and agent.get("system_prompt"):
        context_parts.append(agent["system_prompt"])
    if template:
        prompt_map = template.get("prompt", {})
        context_parts.append(prompt_map.get(lang) or prompt_map.get("es") or "")
    if client_profile:
        bits = [f"Name: {client_profile.get('name', '')}"]
        if client_profile.get("company"):
            bits.append(f"Company: {client_profile['company']}")
        if client_profile.get("currency"):
            bits.append(f"Preferred currency: {client_profile['currency']}")
        if client_profile.get("notes"):
            bits.append(f"Notes: {client_profile['notes']}")
        context_parts.append("Client profile:\n" + "\n".join(bits))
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
        client_profile=client_profile,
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
        client_profile=client_profile,
    )
    db.save_draft(session_id, draft)
    db.save_checklist(session_id, initial_checklist(extraction))
    db.set_session_memories(session_id, memories)
    db.add_message(session_id, "assistant", "Extracción y borrador listos.", kind="system")
    return db.get_session(session_id)


def initial_checklist(extraction: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Build an initial checklist from deliverables and missing info."""

    if not isinstance(extraction, dict):
        return []
    items: list[dict[str, Any]] = []
    idx = 1
    for deliverable in extraction.get("deliverables") or []:
        text = str(deliverable).strip()
        if text:
            items.append(
                {
                    "id": f"deliv-{idx}",
                    "text": text,
                    "kind": "deliverable",
                    "done": False,
                }
            )
            idx += 1
    for missing in extraction.get("missing_info") or []:
        text = str(missing).strip()
        if text:
            items.append(
                {
                    "id": f"q-{idx}",
                    "text": text,
                    "kind": "question",
                    "done": False,
                }
            )
            idx += 1
    return items


PAYMENT_PRESETS: dict[str, list[int]] = {
    "50-50": [50, 50],
    "50-25-25": [50, 25, 25],
    "40-40-20": [40, 40, 20],
}


def _milestone_copy(lang: str, count: int) -> list[tuple[str, str]]:
    if lang == "es":
        if count == 2:
            return [
                ("Anticipo de inicio", "Al aprobar la propuesta"),
                ("Saldo final", "Contra entrega y aprobación final"),
            ]
        if count == 3:
            return [
                ("Anticipo de inicio", "Al aprobar la propuesta"),
                ("Avance intermedio", "Al aprobar entregable principal"),
                ("Saldo final", "Contra entrega y cierre"),
            ]
        return [(f"Pago {i + 1}", f"Hito {i + 1}") for i in range(count)]
    if lang == "pt":
        if count == 2:
            return [
                ("Sinal inicial", "Na aprovação da proposta"),
                ("Saldo final", "Na entrega final aprovada"),
            ]
        if count == 3:
            return [
                ("Sinal inicial", "Na aprovação da proposta"),
                ("Entrega intermediária", "Na aprovação do marco principal"),
                ("Saldo final", "Na entrega e encerramento"),
            ]
        return [(f"Parcela {i + 1}", f"Marco {i + 1}") for i in range(count)]
    if count == 2:
        return [
            ("Kickoff deposit", "Upon proposal approval"),
            ("Final balance", "Upon final delivery and sign-off"),
        ]
    if count == 3:
        return [
            ("Kickoff deposit", "Upon proposal approval"),
            ("Mid-project milestone", "Upon primary deliverable review"),
            ("Final balance", "Upon final delivery and sign-off"),
        ]
    return [(f"Payment {i + 1}", f"Milestone {i + 1}") for i in range(count)]


def build_payment_schedule(
    session: dict[str, Any],
    *,
    preset: str = "50-25-25",
    custom_splits: list[int] | None = None,
) -> dict[str, Any]:
    """Compute a payment milestone schedule from the session's active quote or budget."""

    lang = _lang(session.get("locale"))
    if custom_splits is not None:
        if not custom_splits or any(not isinstance(p, int) or p <= 0 for p in custom_splits):
            raise ValueError("Splits must be positive integers.")
        if sum(custom_splits) != 100:
            raise ValueError("Splits must sum to 100.")
        splits = list(custom_splits)
        preset_name = "-".join(str(p) for p in splits)
    else:
        if preset not in PAYMENT_PRESETS:
            raise ValueError(f"Unknown payment schedule preset: {preset}")
        splits = list(PAYMENT_PRESETS[preset])
        preset_name = preset

    selected = session.get("selected_quote") or {}
    draft_quote = (session.get("draft") or {}).get("quote") or {}
    extraction = session.get("extraction") or {}
    raw_amount = (
        selected.get("investment")
        or draft_quote.get("amount")
        or extraction.get("budget")
        or ""
    )
    total = _budget_amount(str(raw_amount))
    default_currency = {"es": "MXN", "pt": "BRL", "en": "USD"}[lang]
    currency = (
        _budget_currency(str(raw_amount))
        or str(draft_quote.get("currency") or "").strip().upper()
        or default_currency
    )

    copy = _milestone_copy(lang, len(splits))
    milestones: list[dict[str, Any]] = []
    allocated = 0
    for idx, pct in enumerate(splits):
        label, trigger = copy[idx]
        if total is not None:
            if idx == len(splits) - 1:
                amount = total - allocated
            else:
                amount = round(total * pct / 100)
                allocated += amount
            formatted = f"${amount:,} {currency}"
        else:
            amount = None
            formatted = _placeholder(lang)
        milestones.append(
            {
                "index": idx + 1,
                "label": label,
                "percent": pct,
                "amount": amount,
                "formatted_amount": formatted,
                "trigger": trigger,
            }
        )

    return {
        "preset": preset_name,
        "currency": currency,
        "total": total,
        "formatted_total": f"${total:,} {currency}" if total is not None else _placeholder(lang),
        "milestones": milestones,
    }


def render_proposal_html(
    session: dict[str, Any],
    client_profile: dict[str, Any] | None = None,
) -> str:
    """Render a self-contained, print-ready HTML proposal document for human review/PDF export."""

    lang = _lang(session.get("locale"))
    labels = {
        "es": {
            "print": "Imprimir / Guardar PDF",
            "proposal": "Propuesta de trabajo",
            "client": "Cliente",
            "project": "Proyecto",
            "timeline": "Plazo",
            "budget": "Inversión",
            "deliverables": "Entregables",
            "draft": "Propuesta",
            "quotes": "Opciones de inversión",
            "payments": "Calendario de pagos",
            "checklist": "Lista de verificación",
            "approval": "Aprobación",
            "approved": "Aprobado",
            "pending": "En revisión — pendiente de confirmación",
            "col_tier": "Opción",
            "col_invest": "Inversión",
            "col_time": "Plazo",
            "col_scope": "Alcance",
            "col_milestone": "Hito",
            "col_pct": "%",
            "col_amount": "Monto",
            "col_trigger": "Condición",
        },
        "pt": {
            "print": "Imprimir / Salvar PDF",
            "proposal": "Proposta de trabalho",
            "client": "Cliente",
            "project": "Projeto",
            "timeline": "Prazo",
            "budget": "Investimento",
            "deliverables": "Entregáveis",
            "draft": "Proposta",
            "quotes": "Opções de investimento",
            "payments": "Cronograma de pagamentos",
            "checklist": "Checklist",
            "approval": "Aprovação",
            "approved": "Aprovado",
            "pending": "Em revisão — aguardando confirmação",
            "col_tier": "Opção",
            "col_invest": "Investimento",
            "col_time": "Prazo",
            "col_scope": "Escopo",
            "col_milestone": "Marco",
            "col_pct": "%",
            "col_amount": "Valor",
            "col_trigger": "Condição",
        },
        "en": {
            "print": "Print / Save PDF",
            "proposal": "Work Proposal",
            "client": "Client",
            "project": "Project",
            "timeline": "Timeline",
            "budget": "Investment",
            "deliverables": "Deliverables",
            "draft": "Proposal",
            "quotes": "Pricing options",
            "payments": "Payment schedule",
            "checklist": "Checklist",
            "approval": "Approval",
            "approved": "Approved",
            "pending": "In review — awaiting confirmation",
            "col_tier": "Tier",
            "col_invest": "Investment",
            "col_time": "Timeline",
            "col_scope": "Scope",
            "col_milestone": "Milestone",
            "col_pct": "%",
            "col_amount": "Amount",
            "col_trigger": "Trigger",
        },
    }[lang]

    esc = html.escape
    extraction = session.get("extraction") or {}
    draft = session.get("draft") or {}
    client_name = (
        (client_profile or {}).get("name")
        or extraction.get("client_name")
        or "—"
    )
    company = (client_profile or {}).get("company") or ""
    client_display = f"{client_name} · {company}" if company else client_name
    project = extraction.get("project") or session.get("title") or labels["proposal"]
    budget = (
        (session.get("selected_quote") or {}).get("investment")
        or extraction.get("budget")
        or "—"
    )
    deadline = (
        (session.get("selected_quote") or {}).get("timeline")
        or extraction.get("deadline")
        or "—"
    )

    deliverables = extraction.get("deliverables") or []
    deliverables_html = (
        "<ul>" + "".join(f"<li>{esc(str(item))}</li>" for item in deliverables) + "</ul>"
        if deliverables
        else ""
    )

    quote_section = ""
    options = (session.get("quote_options") or {}).get("options") or []
    if options:
        rows = "".join(
            f"<tr><td><strong>{esc(str(o.get('name') or ''))}</strong></td>"
            f"<td>{esc(str(o.get('investment') or '—'))}</td>"
            f"<td>{esc(str(o.get('timeline') or '—'))}</td>"
            f"<td>{esc(str(o.get('scope') or ''))}</td></tr>"
            for o in options
        )
        quote_section = (
            f"<section><h2>{esc(labels['quotes'])}</h2>"
            f"<table><thead><tr><th>{esc(labels['col_tier'])}</th><th>{esc(labels['col_invest'])}</th>"
            f"<th>{esc(labels['col_time'])}</th><th>{esc(labels['col_scope'])}</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></section>"
        )

    schedule_section = ""
    schedule = session.get("payment_schedule") or {}
    milestones = schedule.get("milestones") or []
    if milestones:
        rows = "".join(
            f"<tr><td>{esc(str(m.get('label') or ''))}</td>"
            f"<td>{esc(str(m.get('percent')))}%</td>"
            f"<td>{esc(str(m.get('formatted_amount') or '—'))}</td>"
            f"<td>{esc(str(m.get('trigger') or ''))}</td></tr>"
            for m in milestones
        )
        schedule_section = (
            f"<section><h2>{esc(labels['payments'])}</h2>"
            f"<table><thead><tr><th>{esc(labels['col_milestone'])}</th><th>{esc(labels['col_pct'])}</th>"
            f"<th>{esc(labels['col_amount'])}</th><th>{esc(labels['col_trigger'])}</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></section>"
        )

    checklist_section = ""
    checklist = session.get("checklist") or []
    if checklist:
        items_html = "".join(
            f"<li>{'☑' if item.get('done') else '☐'} {esc(str(item.get('text') or ''))}</li>"
            for item in checklist
        )
        checklist_section = (
            f"<section><h2>{esc(labels['checklist'])}</h2><ul class='checklist'>{items_html}</ul></section>"
        )

    change_orders_section = ""
    change_orders = session.get("change_orders") or []
    if change_orders:
        co_heading = {
            "es": "Cambios de alcance / Anexos",
            "pt": "Mudanças de escopo / Aditivos",
            "en": "Scope changes / Addenda",
        }[lang]
        co_rows = "".join(
            f"<tr><td><strong>{esc(str(co.get('title') or ''))}</strong><br/><small>{esc(str(co.get('request_text') or ''))}</small></td>"
            f"<td>{esc(str(co.get('price_delta') or '—'))}</td>"
            f"<td>{esc(str(co.get('timeline_delta') or '—'))}</td>"
            f"<td>{esc(str(co.get('status') or 'draft'))}</td></tr>"
            for co in change_orders
        )
        change_orders_section = (
            f"<section><h2>{esc(co_heading)}</h2>"
            f"<table><tbody>{co_rows}</tbody></table></section>"
        )

    approval_text = (
        f"{labels['approved']} · {session.get('approved_at')}"
        if session.get("approved_at")
        else labels["pending"]
    )
    if session.get("approval_note"):
        approval_text += f" — {session['approval_note']}"

    draft_subject = str(draft.get("subject") or project)
    draft_body = str(draft.get("body") or "")

    return f"""<!doctype html>
<html lang="{esc(lang)}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(draft_subject)} — GuiaAgent</title>
  <style>
    :root {{ color-scheme: light; }}
    body {{ font-family: Georgia, "Times New Roman", serif; color: #1b1a18; background: #f8f5ef; margin: 0; padding: 32px 20px; line-height: 1.6; }}
    .sheet {{ max-width: 820px; margin: 0 auto; background: #fff; border: 1px solid #e5dfd3; border-radius: 14px; padding: 40px 44px; box-shadow: 0 8px 30px rgba(20, 20, 19, 0.06); }}
    .toolbar {{ max-width: 820px; margin: 0 auto 14px; display: flex; justify-content: flex-end; }}
    .print-btn {{ background: #141413; color: #f4ecd9; border: 0; padding: 10px 16px; border-radius: 999px; font-size: 14px; cursor: pointer; }}
    header {{ border-bottom: 2px solid #141413; padding-bottom: 16px; margin-bottom: 24px; }}
    .eyebrow {{ font-family: system-ui, sans-serif; text-transform: uppercase; letter-spacing: 0.08em; font-size: 12px; color: #6b6359; }}
    h1 {{ margin: 6px 0 0; font-size: 28px; }}
    h2 {{ font-family: system-ui, sans-serif; font-size: 15px; text-transform: uppercase; letter-spacing: 0.05em; color: #524b42; margin: 28px 0 10px; }}
    .meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; background: #faf7f2; padding: 16px; border-radius: 10px; font-family: system-ui, sans-serif; font-size: 14px; }}
    .meta dt {{ font-size: 11px; text-transform: uppercase; color: #70685e; }}
    .meta dd {{ margin: 2px 0 0; font-weight: 600; }}
    .draft-body {{ white-space: pre-wrap; font-family: system-ui, -apple-system, sans-serif; font-size: 15px; background: #fcfbf8; border: 1px solid #ece6db; border-radius: 10px; padding: 20px; }}
    table {{ width: 100%; border-collapse: collapse; font-family: system-ui, sans-serif; font-size: 14px; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #e8e2d6; vertical-align: top; }}
    th {{ background: #faf7f2; font-size: 12px; text-transform: uppercase; color: #5d554c; }}
    ul.checklist {{ list-style: none; padding-left: 0; font-family: system-ui, sans-serif; font-size: 14px; }}
    footer {{ margin-top: 32px; padding-top: 16px; border-top: 1px solid #e5dfd3; font-family: system-ui, sans-serif; font-size: 13px; color: #5d554c; }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .toolbar {{ display: none; }}
      .sheet {{ box-shadow: none; border: 0; padding: 0; max-width: none; }}
    }}
  </style>
</head>
<body>
  <div class="toolbar">
    <button class="print-btn" type="button" onclick="window.print()">{esc(labels['print'])}</button>
  </div>
  <article class="sheet">
    <header>
      <div class="eyebrow">GuiaAgent · {esc(labels['proposal'])}</div>
      <h1>{esc(draft_subject)}</h1>
    </header>
    <dl class="meta">
      <div><dt>{esc(labels['client'])}</dt><dd>{esc(client_display)}</dd></div>
      <div><dt>{esc(labels['project'])}</dt><dd>{esc(project)}</dd></div>
      <div><dt>{esc(labels['budget'])}</dt><dd>{esc(str(budget))}</dd></div>
      <div><dt>{esc(labels['timeline'])}</dt><dd>{esc(str(deadline))}</dd></div>
    </dl>
    {f"<section><h2>{esc(labels['deliverables'])}</h2>{deliverables_html}</section>" if deliverables_html else ""}
    <section>
      <h2>{esc(labels['draft'])}</h2>
      <div class="draft-body">{esc(draft_body)}</div>
    </section>
    {quote_section}
    {schedule_section}
    {change_orders_section}
    {checklist_section}
    <footer>
      <strong>{esc(labels['approval'])}:</strong> {esc(approval_text)}
    </footer>
  </article>
</body>
</html>
"""


def build_change_order(
    settings: Settings,
    session: dict[str, Any],
    *,
    request_text: str,
    price_delta: str = "",
    timeline_delta: str = "",
    locale: str | None = None,
) -> dict[str, Any]:
    """Generate a polite, firm scope change / addendum message without inventing prices or dates."""

    import uuid
    from datetime import datetime, timezone

    clean_request = request_text.strip()
    if not clean_request:
        raise ValueError("Change request cannot be empty.")

    lang = _lang(locale or session.get("locale"))
    placeholder = _placeholder(lang)
    extraction = session.get("extraction") or {}
    project = extraction.get("project") or session.get("title") or {
        "es": "el proyecto",
        "pt": "o projeto",
        "en": "the project",
    }[lang]
    clean_price = price_delta.strip() or placeholder
    clean_timeline = timeline_delta.strip() or placeholder
    short_title = clean_request.splitlines()[0][:72]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    if settings.mock:
        if lang == "es":
            title = f"Anexo de alcance: {short_title}"
            impact = f"Inversión adicional: {clean_price} · Ajuste de plazo: {clean_timeline}"
            body = (
                f"Hola,\n\n"
                f"Con gusto podemos incluir este ajuste adicional en {project}:\n"
                f"- Solicitud: {clean_request}\n\n"
                f"Dado que queda fuera del alcance original acordado, el impacto estimado es:\n"
                f"- Inversión adicional: {clean_price}\n"
                f"- Ajuste de plazo: {clean_timeline}\n\n"
                f"En cuanto me confirmes por escrito si deseas proceder con este anexo, lo integro al plan de trabajo.\n\n"
                f"Saludos."
            )
        elif lang == "pt":
            title = f"Aditivo de escopo: {short_title}"
            impact = f"Investimento adicional: {clean_price} · Ajuste de prazo: {clean_timeline}"
            body = (
                f"Olá,\n\n"
                f"Com prazer podemos incluir este ajuste adicional em {project}:\n"
                f"- Solicitação: {clean_request}\n\n"
                f"Como fica fora do escopo original acordado, o impacto estimado é:\n"
                f"- Investimento adicional: {clean_price}\n"
                f"- Ajuste de prazo: {clean_timeline}\n\n"
                f"Assim que você confirmar por escrito que deseja seguir com este aditivo, incluo no cronograma.\n\n"
                f"Abraços."
            )
        else:
            title = f"Scope addendum: {short_title}"
            impact = f"Additional investment: {clean_price} · Timeline adjustment: {clean_timeline}"
            body = (
                f"Hello,\n\n"
                f"Happy to include this additional change in {project}:\n"
                f"- Requested change: {clean_request}\n\n"
                f"Since this is outside the original agreed scope, the estimated impact is:\n"
                f"- Additional investment: {clean_price}\n"
                f"- Timeline adjustment: {clean_timeline}\n\n"
                f"Please reply with written confirmation if you'd like to approve this addendum before I begin.\n\n"
                f"Best regards"
            )
        return {
            "id": uuid.uuid4().hex[:12],
            "title": title,
            "request_text": clean_request,
            "impact_summary": impact,
            "price_delta": clean_price,
            "timeline_delta": clean_timeline,
            "message_body": body,
            "status": "draft",
            "created_at": now,
        }

    system = {
        "es": "Eres Guia. Redacta un anexo de cambio de alcance profesional y claro. No inventes precios ni fechas; usa 'Por confirmar' si faltan. Devuelve un JSON con title, impact_summary y message_body.",
        "pt": "Você é Guia. Redija um aditivo de escopo profissional e claro. Não invente preços ou datas; use 'A confirmar' se faltarem. Retorne JSON com title, impact_summary e message_body.",
        "en": "You are Guia. Draft a clear, professional scope change addendum. Never invent prices or dates; use 'TBD' if missing. Return JSON with title, impact_summary, and message_body.",
    }[lang]
    user = (
        f"PROJECT: {project}\nREQUEST: {clean_request}\n"
        f"PRICE_DELTA: {clean_price}\nTIMELINE_DELTA: {clean_timeline}"
    )
    try:
        generated = chat_json(settings, system, user)
    except LLMError as exc:
        raise RuntimeError(f"Change order failed: {exc}") from exc
    return {
        "id": uuid.uuid4().hex[:12],
        "title": str(generated.get("title") or short_title),
        "request_text": clean_request,
        "impact_summary": str(generated.get("impact_summary") or ""),
        "price_delta": clean_price,
        "timeline_delta": clean_timeline,
        "message_body": str(generated.get("message_body") or ""),
        "status": "draft",
        "created_at": now,
    }