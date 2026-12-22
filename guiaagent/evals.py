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

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

from .config import Settings
from .templates import get_template
from .workflow import build_draft, extract

AMOUNT_RE = re.compile(
    r"\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(mxn|mexicanos?|usd|d[óo]lares?|pesos)?",
    re.I,
)
AMOUNT_WORD_RE = re.compile(
    r"\b(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(mxn|mexicanos?|usd|d[óo]lares?|pesos)\b",
    re.I,
)
CURRENCY_MAP = {
    "mxn": "MXN",
    "mexicanos": "MXN",
    "mexicano": "MXN",
    "usd": "USD",
    "dólares": "USD",
    "dolares": "USD",
    "pesos": "MXN",
}
PLACEHOLDER = {"es": "Por confirmar", "en": "TBD"}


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
)


def _locale(locale: str) -> str:
    return "es" if locale.lower().startswith("es") else "en"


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