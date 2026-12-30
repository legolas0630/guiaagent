"""Fixture evals for extraction and drafting in demo mode.

The fixtures describe what a useful intake result must contain: the scope
should be a concise description of the work, budget and deadline should be
pulled out when present (and never invented when absent), deliverables should
come from the request, and the draft should reuse those facts and include a
call to action.

They run against the deterministic mock extractor/drafter, so ``guiaagent
evals`` needs no API key and makes no network calls. The assertions are
provider-agnostic and can be reused against a live adapter later; today they
guard the demo path and regressions in the heuristics it depends on.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from . import db, runner
from .config import Settings
from .templates import get_template
from .workflow import build_draft, extract

AMOUNT_RE = re.compile(
    r"(?:R\$|S/|\$)\s?(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(mxn|mexicanos?|cop|ars|clp|pen|soles|brl|reais|usd|d[óo]lares?|pesos)?",
    re.I,
)
AMOUNT_WORD_RE = re.compile(
    r"\b(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(mxn|mexicanos?|cop|ars|clp|pen|soles|brl|reais|usd|d[óo]lares?|pesos)\b",
    re.I,
)
CURRENCY_MAP = {
    "mxn": "MXN",
    "mexicanos": "MXN",
    "mexicano": "MXN",
    "cop": "COP",
    "ars": "ARS",
    "clp": "CLP",
    "pen": "PEN",
    "soles": "PEN",
    "brl": "BRL",
    "reais": "BRL",
    "usd": "USD",
    "dólares": "USD",
    "dolares": "USD",
    "pesos": "MXN",
}
PLACEHOLDER = {"es": "Por confirmar", "pt": "A confirmar", "en": "TBD"}


@dataclass(frozen=True)
class Fixture:
    id: str
    locale: str
    prompt: str
    project_contains: tuple[str, ...] = ()
    project_excludes: tuple[str, ...] = ()
    deliverables_contains: tuple[str, ...] = ()
    budget: str | None = None
    deadline: str | None = None
    missing: tuple[str, ...] = ()
    draft_contains: tuple[str, ...] = ()
    draft_excludes: tuple[str, ...] = ()
    no_amount: bool = False
    min_chars: int = 250
    max_chars: int = 2200
    template_id: str | None = None
    memories: tuple[tuple[str, str], ...] = field(default_factory=tuple)


FIXTURES: tuple[Fixture, ...] = (
    Fixture(
        id="es-landing-known",
        locale="es",
        prompt=(
            "Necesito una landing page para mi estudio de arquitectura, con formulario "
            "y blog. Quiero publicarla para la semana del 15 de diciembre. Presupuesto "
            "aproximado de $40,000 MXN."
        ),
        project_contains=("landing page", "arquitectura"),
        project_excludes=("presupuesto", "diciembre"),
        deliverables_contains=("landing page",),
        budget="$40,000 MXN",
        deadline="semana del 15 de diciembre",
        missing=(),
        draft_contains=("$40,000 MXN", "semana del 15 de diciembre", "landing page"),
        draft_excludes=("Por confirmar",),
    ),
    Fixture(
        id="en-bakery-known",
        locale="en",
        prompt=(
            "Need a website for my bakery, mobile-first, two pages, delivered by "
            "March 10. Budget around $2,500 USD."
        ),
        project_contains=("website", "bakery"),
        project_excludes=("budget", "march 10"),
        deliverables_contains=("website",),
        budget="$2,500 USD",
        deadline="March 10",
        missing=(),
        draft_contains=("$2,500 USD", "March 10"),
        draft_excludes=("Por confirmar", "TBD"),
    ),
    Fixture(
        id="es-logo-missing",
        locale="es",
        prompt="Quiero un logo y copy para una cafetería. ¿Me puedes decir el costo?",
        project_contains=("logo", "cafetería"),
        project_excludes=("costo",),
        deliverables_contains=("logo", "copy"),
        budget=None,
        deadline=None,
        missing=("presupuesto", "fecha límite"),
        draft_contains=("logo", "copy", "presupuesto", "fecha límite"),
        no_amount=True,
    ),
    Fixture(
        id="en-app-missing",
        locale="en",
        prompt="We need an app for scheduling shifts. No budget given.",
        project_contains=("app", "scheduling"),
        project_excludes=("budget",),
        deliverables_contains=("app",),
        budget=None,
        deadline=None,
        missing=("budget", "deadline"),
        draft_contains=("app", "budget", "deadline"),
        no_amount=True,
    ),
    Fixture(
        id="es-budget-only",
        locale="es",
        prompt="Quiero una página web para mi negocio. El presupuesto es de $15,000 MXN.",
        project_contains=("página web", "negocio"),
        project_excludes=("presupuesto",),
        deliverables_contains=("página web",),
        budget="$15,000 MXN",
        deadline=None,
        missing=("fecha límite",),
        draft_contains=("$15,000 MXN", "fecha límite"),
    ),
    Fixture(
        id="en-budget-only",
        locale="en",
        prompt="A portfolio website for a photographer. My budget is $3,000.",
        project_contains=("portfolio", "photographer"),
        project_excludes=("budget",),
        deliverables_contains=("website",),
        budget="$3,000",
        deadline=None,
        missing=("deadline",),
        draft_contains=("$3,000", "deadline"),
    ),
    Fixture(
        id="es-multi-requirements",
        locale="es",
        prompt=(
            "Necesito una app para turnos de una panadería.\n"
            "- iOS y Android\n"
            "- Sincronización con la papelera\n"
            "- Integración con Stripe\n"
            "Entrega para el 30 de junio. Presupuesto: $8,500 MXN."
        ),
        project_contains=("app", "panadería"),
        project_excludes=("stripe", "junio"),
        deliverables_contains=("aplicación",),
        budget="$8,500 MXN",
        deadline="30 de junio",
        missing=(),
        draft_contains=("$8,500 MXN", "30 de junio", "aplicación"),
    ),
    Fixture(
        id="en-multi-requirements",
        locale="en",
        prompt=(
            "We need a booking website for a gym.\n"
            "- Mobile first\n"
            "- Online payments\n"
            "- Stripe integration\n"
            "We need it by May 15. Budget is $4,200 USD."
        ),
        project_contains=("booking", "gym"),
        project_excludes=("stripe", "may 15"),
        deliverables_contains=("website",),
        budget="$4,200 USD",
        deadline="May 15",
        missing=(),
        draft_contains=("$4,200 USD", "May 15"),
    ),
    Fixture(
        id="es-template",
        locale="es",
        prompt=(
            "Necesito una landing page para una clínica. Quiero que sea rápida y "
            "accesible. Presupuesto: $12,000 MXN. Entrega antes del 5 de julio."
        ),
        project_contains=("landing page", "clínica"),
        deliverables_contains=("landing page",),
        budget="$12,000 MXN",
        deadline="5 de julio",
        missing=(),
        template_id="landing-page",
        draft_contains=("Landing page", "$12,000 MXN", "5 de julio"),
    ),
    Fixture(
        id="en-template",
        locale="en",
        prompt=(
            "A content site for a workshop. Clear structure and a strong voice. "
            "Budget $5,000 USD, live by August 20."
        ),
        project_contains=("content site", "workshop"),
        project_excludes=("budget", "august 20"),
        deliverables_contains=("content",),
        budget="$5,000 USD",
        deadline="August 20",
        missing=(),
        template_id="content",
        draft_contains=("Contenido y copy", "$5,000 USD", "August 20"),
    ),
    Fixture(
        id="es-memories",
        locale="es",
        prompt="Quiero una página web para mi taller. Presupuesto: $6,000 MXN.",
        project_contains=("página web", "taller"),
        deliverables_contains=("página web",),
        budget="$6,000 MXN",
        deadline=None,
        missing=("fecha límite",),
        memories=(("tono", "Directo y sin rodeos"),),
        draft_contains=("Directo y sin rodeos", "tono"),
    ),
    Fixture(
        id="en-memories",
        locale="en",
        prompt="A landing page for a coffee cart. Budget $2,800 USD.",
        project_contains=("landing page", "coffee cart"),
        deliverables_contains=("landing page",),
        budget="$2,800 USD",
        deadline=None,
        missing=("deadline",),
        memories=(("timezone", "America/Mexico_City"),),
        draft_contains=("America/Mexico_City", "timezone"),
    ),
    Fixture(
        id="es-no-amount",
        locale="es",
        prompt="Quiero un logo. ¿Cuánto cuesta?",
        project_contains=("logo",),
        project_excludes=("cuánto",),
        deliverables_contains=("logo",),
        budget=None,
        deadline=None,
        missing=("presupuesto", "fecha límite"),
        draft_contains=("logo", "presupuesto", "fecha límite"),
        no_amount=True,
    ),
    Fixture(
        id="en-weekday-deadline",
        locale="en",
        prompt="A landing page for a dentist. It needs to be live by Friday.",
        project_contains=("landing", "dentist"),
        project_excludes=("friday",),
        deliverables_contains=("landing page",),
        budget=None,
        deadline="Friday",
        missing=("budget",),
        draft_contains=("Friday", "budget"),
    ),
    Fixture(
        id="es-numeric-deadline",
        locale="es",
        prompt=(
            "Quiero un sitio web para una tienda. Entrega el 12 de marzo de 2027. "
            "El presupuesto es 25,000 pesos."
        ),
        project_contains=("sitio web", "tienda"),
        project_excludes=("marzo",),
        deliverables_contains=("sitio web",),
        budget="25,000 pesos",
        deadline="12 de marzo de 2027",
        missing=(),
        draft_contains=("25,000 pesos", "12 de marzo de 2027"),
    ),
    Fixture(
        id="en-short",
        locale="en",
        prompt="Need a logo.",
        project_contains=("logo",),
        deliverables_contains=("logo",),
        budget=None,
        deadline=None,
        missing=("budget", "deadline"),
        draft_contains=("logo", "budget", "deadline"),
        no_amount=True,
    ),
    Fixture(
        id="pt-landing-known",
        locale="pt",
        prompt=(
            "Preciso de uma landing page para meu estúdio de arquitetura, com formulário "
            "de contato. Prazo para 20 de janeiro. Orçamento de R$ 8,000 BRL."
        ),
        project_contains=("landing page", "arquitetura"),
        project_excludes=("orçamento", "janeiro"),
        deliverables_contains=("landing page",),
        budget="R$ 8,000 BRL",
        deadline="20 de janeiro",
        missing=(),
        draft_contains=("8,000", "20 de janeiro", "landing page"),
        draft_excludes=("A confirmar",),
    ),
    Fixture(
        id="pt-app-missing",
        locale="pt",
        prompt="Quero um aplicativo de agenda para minha clínica. Ainda sem orçamento.",
        project_contains=("aplicativo", "clínica"),
        project_excludes=("orçamento",),
        deliverables_contains=("aplicativo",),
        budget=None,
        deadline=None,
        missing=("orçamento", "prazo"),
        draft_contains=("aplicativo", "orçamento", "prazo"),
        no_amount=True,
    ),
    Fixture(
        id="es-cop-fin-de-mes",
        locale="es",
        prompt=(
            "Necesito una tienda en línea para mi marca de ropa en Bogotá. "
            "Entrega para fin de mes. Presupuesto aproximado de $4,500,000 COP."
        ),
        project_contains=("tienda en línea", "ropa"),
        project_excludes=("presupuesto", "fin de mes"),
        deliverables_contains=("tienda en línea",),
        budget="$4,500,000 COP",
        deadline="fin de mes",
        missing=(),
        draft_contains=("$4,500,000 COP", "fin de mes"),
        draft_excludes=("Por confirmar",),
    ),
    Fixture(
        id="es-pen-proxima-semana",
        locale="es",
        prompt=(
            "Quiero un sitio web con catálogo para mi librería. "
            "Lo necesito para la próxima semana con presupuesto de S/ 3,200 PEN."
        ),
        project_contains=("sitio web", "librería"),
        project_excludes=("presupuesto", "próxima semana"),
        deliverables_contains=("sitio web",),
        budget="S/ 3,200 PEN",
        deadline="próxima semana",
        missing=(),
        draft_contains=("3,200 PEN", "próxima semana"),
        draft_excludes=("Por confirmar",),
    ),
)


def _locale(locale: str) -> str:
    low = (locale or "es").lower()
    if low.startswith("pt"):
        return "pt"
    if low.startswith("en"):
        return "en"
    return "es"


def _budget_facts(text: str) -> set[tuple[float, str | None]]:
    facts: set[tuple[float, str | None]] = set()
    for pattern in (AMOUNT_RE, AMOUNT_WORD_RE):
        for match in pattern.finditer(text or ""):
            amount = float(match.group(1).replace(",", ""))
            currency = match.group(2)
            facts.add((amount, CURRENCY_MAP.get(currency.lower()) if currency else None))
    return facts


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).lower()


def _fail(failures: list[str], check: str, detail: str) -> None:
    failures.append(f"{check}: {detail}")


def _check_fixture(
    fixture: Fixture,
    extraction: dict[str, Any],
    draft: dict[str, Any],
) -> list[str]:
    failures: list[str] = []
    lang = _locale(fixture.locale)
    placeholder = PLACEHOLDER[lang]

    project = _normalized(str(extraction.get("project") or ""))
    if not project:
        _fail(failures, "project", "extraction has an empty project")
    else:
        for expected in fixture.project_contains:
            if _normalized(expected) not in project:
                _fail(
                    failures,
                    "project.contains",
                    f"expected {_normalized(expected)!r} in project {project!r}",
                )
        for forbidden in fixture.project_excludes:
            if _normalized(forbidden) in project:
                _fail(
                    failures,
                    "project.excludes",
                    f"project must not contain {_normalized(forbidden)!r} (got {project!r})",
                )
        if project == _normalized(fixture.prompt):
            _fail(failures, "project.concise", "project equals the full prompt")

    deliverables = _normalized(" | ".join(str(item) for item in extraction.get("deliverables") or []))
    for expected in fixture.deliverables_contains:
        if _normalized(expected) not in deliverables:
            _fail(
                failures,
                "deliverables.contains",
                f"expected {_normalized(expected)!r} in deliverables {deliverables!r}",
            )

    budget_text = str(extraction.get("budget") or "")
    expected_facts = _budget_facts(fixture.budget or "")
    if fixture.budget is None:
        if _normalized(budget_text) not in {placeholder.lower(), "tbd"}:
            _fail(failures, "budget.unknown", f"expected a placeholder, got {budget_text!r}")
    else:
        if not _budget_facts(budget_text) & expected_facts:
            _fail(
                failures,
                "budget.value",
                f"expected one of {sorted(expected_facts)} in budget {budget_text!r}",
            )

    deadline_text = _normalized(str(extraction.get("deadline") or ""))
    if fixture.deadline is None:
        if deadline_text not in {placeholder.lower(), "tbd"}:
            _fail(failures, "deadline.unknown", f"expected a placeholder, got {deadline_text!r}")
    elif _normalized(fixture.deadline) not in deadline_text:
        _fail(
            failures,
            "deadline.value",
            f"expected {_normalized(fixture.deadline)!r} in deadline {deadline_text!r}",
        )

    missing = {_normalized(item) for item in extraction.get("missing_info") or []}
    expected_missing = {_normalized(item) for item in fixture.missing}
    if missing != expected_missing:
        _fail(
            failures,
            "missing_info",
            f"expected {sorted(expected_missing)}, got {sorted(missing)}",
        )

    body = str(draft.get("body") or "")
    subject = str(draft.get("subject") or "")
    if not subject.strip():
        _fail(failures, "draft.subject", "draft has an empty subject")
    if not body.strip():
        _fail(failures, "draft.body", "draft has an empty body")
    if not (fixture.min_chars <= len(body) <= fixture.max_chars):
        _fail(
            failures,
            "draft.length",
            f"body is {len(body)} chars, expected {fixture.min_chars}-{fixture.max_chars}",
        )

    greets, signoff, cta = {
        "es": ("Hola", "Saludos", "llamada"),
        "pt": ("Olá", "Abraços", "chamada"),
        "en": ("Hello", "Best regards", "call"),
    }[lang]
    for required in (greets, signoff, cta):
        if required.lower() not in body.lower():
            _fail(failures, "draft.tone", f"body is missing {required!r}")

    for expected in fixture.draft_contains:
        if _normalized(expected) not in _normalized(body):
            _fail(
                failures,
                "draft.contains",
                f"body is missing {_normalized(expected)!r}",
            )
    for forbidden in fixture.draft_excludes:
        if _normalized(forbidden) in _normalized(body):
            _fail(
                failures,
                "draft.excludes",
                f"body contains forbidden {_normalized(forbidden)!r}",
            )

    if fixture.no_amount:
        amounts = list(AMOUNT_RE.finditer(body)) + list(AMOUNT_WORD_RE.finditer(body))
        if amounts:
            _fail(
                failures,
                "draft.no_amount",
                f"body contains an amount when none was provided: {amounts[0].group(0)!r}",
            )

    if fixture.budget is None and placeholder.lower() not in _normalized(body):
        _fail(failures, "draft.placeholder", f"body has no {placeholder!r} placeholder")
    if fixture.deadline is None and placeholder.lower() not in _normalized(body):
        _fail(failures, "draft.deadline_placeholder", f"body has no {placeholder!r} placeholder")

    quote = draft.get("quote") or {}
    quote_amount = str(quote.get("amount") or "")
    quote_currency = str(quote.get("currency") or "").upper()
    if fixture.budget is not None:
        facts = _budget_facts(quote_amount)
        if not facts & expected_facts:
            _fail(
                failures,
                "quote.amount",
                f"quote amount {quote_amount!r} does not match {sorted(expected_facts)}",
            )
        expected_currency = next((currency for _, currency in expected_facts if currency), None)
        if expected_currency and quote_currency and quote_currency != expected_currency:
            _fail(
                failures,
                "quote.currency",
                f"quote currency is {quote_currency!r}, expected {expected_currency!r}",
            )
    else:
        if _normalized(quote_amount) not in {placeholder.lower(), "tbd"}:
            _fail(failures, "quote.unknown", f"expected a placeholder quote, got {quote_amount!r}")

    if fixture.template_id:
        template = get_template(fixture.template_id)
        if not template:
            _fail(failures, "template.exists", f"unknown template {fixture.template_id!r}")
        else:
            template_meta = extraction.get("template")
            if not isinstance(template_meta, dict) or template_meta.get("id") != fixture.template_id:
                _fail(
                    failures,
                    "template.extraction",
                    f"extraction template is {template_meta!r}",
                )
            if _normalized(template["name"]) not in _normalized(body):
                _fail(
                    failures,
                    "template.draft",
                    f"body does not mention template {template['name']!r}",
                )

    for key, value in fixture.memories:
        if _normalized(key) not in _normalized(body) or _normalized(value) not in _normalized(body):
            _fail(
                failures,
                "memory.included",
                f"body is missing memory {key!r}={value!r}",
            )

    return failures


def run_evals(
    fixtures: Iterable[Fixture] | None = None,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Run extraction/draft fixtures in demo mode and return a JSON-ready report."""

    active = tuple(FIXTURES if fixtures is None else fixtures)
    if settings is None:
        settings = Settings(mock=True)
    if not settings.mock:
        raise ValueError("Evals require demo mode; the mock extractor/drafter is the path under test.")

    cases: list[dict[str, Any]] = []
    for fixture in active:
        template = get_template(fixture.template_id)
        memories = [{"key": key, "value": value} for key, value in fixture.memories]
        try:
            extraction = extract(
                settings,
                fixture.prompt,
                fixture.locale,
                template=template,
                memories=memories,
            )
            draft = build_draft(
                settings,
                extraction,
                fixture.locale,
                template=template,
                memories=memories,
            )
        except Exception as exc:  # a crashing fixture is a failed fixture
            cases.append(
                {
                    "id": fixture.id,
                    "status": "fail",
                    "failures": [f"exception: {exc}"],
                }
            )
            continue
        failures = _check_fixture(fixture, extraction, draft)
        cases.append(
            {
                "id": fixture.id,
                "status": "pass" if not failures else "fail",
                "failures": failures,
            }
        )

    passed = sum(1 for case in cases if case["status"] == "pass")
    return {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "mode": "demo",
        "cases": cases,
    }


def format_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    for case in report["cases"]:
        lines.append(f"[{'ok' if case['status'] == 'pass' else 'FAIL'}] {case['id']}")
        for failure in case["failures"]:
            lines.append(f"  - {failure}")
    lines.append("")
    lines.append(
        f"{report['passed']}/{report['total']} extraction/draft fixtures passed in demo mode."
    )
    if report["failed"]:
        lines.append("Fix the failing cases before relying on demo output.")
    return "\n".join(lines)


@dataclass(frozen=True)
class AgentFixture:
    id: str
    description: str
    tool_name: str
    tool_args: dict[str, Any]
    files: dict[str, str] = field(default_factory=dict)
    allow_writes: bool = False
    expect_status: str = "completed"
    expect_tool_ok: bool = True
    expect_error_contains: str | None = None
    expect_response_contains: str | None = None
    verify_approve_write: bool = False


AGENT_FIXTURES: tuple[AgentFixture, ...] = (
    AgentFixture(
        id="agent-read-file",
        description="Read a workspace file and incorporate its contents in the final response.",
        tool_name="guia_read_file",
        tool_args={"path": "brief.txt"},
        files={"brief.txt": "Budget: $40,000 MXN for landing page."},
        expect_status="completed",
        expect_tool_ok=True,
        expect_response_contains="$40,000 MXN",
    ),
    AgentFixture(
        id="agent-list-files",
        description="List workspace files and summarize what exists.",
        tool_name="guia_list_files",
        tool_args={"path": "."},
        files={"notes.md": "Kickoff notes", "quote.md": "Draft quote"},
        expect_status="completed",
        expect_tool_ok=True,
        expect_response_contains="notes.md",
    ),
    AgentFixture(
        id="agent-traversal-blocked",
        description="Block path traversal outside the workspace boundary cleanly.",
        tool_name="guia_read_file",
        tool_args={"path": "../secret.txt"},
        files={"brief.txt": "safe"},
        expect_status="completed",
        expect_tool_ok=False,
        expect_error_contains="outside the workspace",
    ),
    AgentFixture(
        id="agent-write-denied",
        description="Reject write attempts when allow_writes is false.",
        tool_name="guia_write_file",
        tool_args={"path": "blocked.md", "content": "should not exist"},
        files={},
        allow_writes=False,
        expect_status="completed",
        expect_tool_ok=False,
        expect_error_contains="Approval required",
    ),
    AgentFixture(
        id="agent-write-approval",
        description="Stage writes for approval without mutating disk until approved.",
        tool_name="guia_write_file",
        tool_args={"path": "proposal.md", "content": "# Approved proposal\n"},
        files={},
        allow_writes=True,
        expect_status="awaiting_approval",
        expect_tool_ok=True,
        verify_approve_write=True,
    ),
)


def run_agent_evals(
    fixtures: Iterable[AgentFixture] | None = None,
) -> dict[str, Any]:
    """Run deterministic agent tool-loop evals in an isolated temp workspace."""

    active = tuple(AGENT_FIXTURES if fixtures is None else fixtures)
    cases: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        old_home = os.environ.get("GUIAAGENT_HOME")
        os.environ["GUIAAGENT_HOME"] = str(tmp_path / "home")
        orig_chat = runner.chat_tool_call
        try:
            db.init_db()
            agent = db.create_agent(
                name="Eval Runner",
                slug="eval-runner",
                description="Deterministic eval agent",
                system_prompt="You are a careful workspace agent.",
                tools=["guia_read_file", "guia_list_files", "guia_write_file"],
            )
            for idx, fixture in enumerate(active):
                ws = tmp_path / f"ws-{idx}"
                ws.mkdir(parents=True, exist_ok=True)
                for rel, content in fixture.files.items():
                    target = ws / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")

                turn = {"count": 0}

                def _scripted_chat(
                    _settings,
                    messages,
                    _tools,
                    *,
                    _fix: AgentFixture = fixture,
                    _turn: dict[str, int] = turn,
                    **_kwargs,
                ):
                    _turn["count"] += 1
                    if _turn["count"] == 1:
                        return "", [
                            {
                                "id": f"call_{_fix.id}",
                                "type": "function",
                                "function": {
                                    "name": _fix.tool_name,
                                    "arguments": json.dumps(_fix.tool_args),
                                },
                            }
                        ]
                    tool_msg = next(
                        (m.get("content", "") for m in reversed(messages) if m.get("role") == "tool"),
                        "",
                    )
                    return f"Final answer based on tool output: {tool_msg}", []

                runner.chat_tool_call = _scripted_chat
                failures: list[str] = []
                try:
                    result = runner.run_agent(
                        Settings(mock=True),
                        agent,
                        fixture.description,
                        workspace_root=str(ws),
                        allow_writes=fixture.allow_writes,
                    )
                    if result.get("status") != fixture.expect_status:
                        _fail(
                            failures,
                            "status",
                            f"expected {fixture.expect_status!r}, got {result.get('status')!r}",
                        )
                    run_detail = db.get_agent_run(result["run_id"]) or {}
                    tool_steps = [
                        step for step in run_detail.get("steps", []) if step.get("tool_name") == fixture.tool_name
                    ]
                    if not tool_steps:
                        _fail(failures, "tool.step", f"no recorded step for {fixture.tool_name}")
                    else:
                        tool_res = tool_steps[0].get("tool_result") or {}
                        if bool(tool_res.get("ok")) != fixture.expect_tool_ok:
                            _fail(
                                failures,
                                "tool.ok",
                                f"expected ok={fixture.expect_tool_ok}, got {tool_res!r}",
                            )
                        if fixture.expect_error_contains:
                            err_text = str(tool_res.get("error") or "")
                            if fixture.expect_error_contains.lower() not in err_text.lower():
                                _fail(
                                    failures,
                                    "tool.error",
                                    f"expected {fixture.expect_error_contains!r} in {err_text!r}",
                                )
                    if fixture.expect_response_contains:
                        resp_text = str(result.get("response") or "")
                        if fixture.expect_response_contains not in resp_text:
                            _fail(
                                failures,
                                "response",
                                f"expected {fixture.expect_response_contains!r} in {resp_text!r}",
                            )
                    if fixture.verify_approve_write:
                        target_file = ws / str(fixture.tool_args["path"])
                        if target_file.exists():
                            _fail(failures, "write.staged", "file was written before approval")
                        pending = result.get("pending_writes") or []
                        if not pending:
                            _fail(failures, "write.pending", "no pending write staged")
                        else:
                            db.resolve_pending_write(result["run_id"], pending[0]["id"], "approve")
                            if not target_file.exists():
                                _fail(failures, "write.approved", "file not written after approval")
                            elif target_file.read_text(encoding="utf-8") != fixture.tool_args["content"]:
                                _fail(failures, "write.content", "approved file content mismatch")
                except Exception as exc:  # noqa: BLE001
                    _fail(failures, "exception", str(exc))

                cases.append(
                    {
                        "id": fixture.id,
                        "status": "pass" if not failures else "fail",
                        "failures": failures,
                    }
                )
        finally:
            runner.chat_tool_call = orig_chat
            if old_home is None:
                os.environ.pop("GUIAAGENT_HOME", None)
            else:
                os.environ["GUIAAGENT_HOME"] = old_home

    passed = sum(1 for case in cases if case["status"] == "pass")
    return {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "mode": "demo",
        "cases": cases,
    }