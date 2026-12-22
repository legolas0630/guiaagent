"""Reusable workflow templates.

Templates are intentional opinion starting points: they add a short style
addendum to the extraction/draft prompt and are echoed in the demo draft so the
choice is visible without requiring a live model.
"""

from __future__ import annotations

from typing import Any

TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "landing-page",
        "name": "Landing page",
        "description": "Clear offer, form, and a single next step.",
        "prompt": {
            "es": "Añade un enfoque de landing page: mensaje claro, una propuesta de valor y una llamada a la acción única.",
            "en": "Use a landing-page focus: clear message, value proposition, and one call to action.",
        },
    },
    {
        "id": "automation",
        "name": "Automatización",
        "description": "Workflow, integration, and time saved.",
        "prompt": {
            "es": "Añade un enfoque de automatización: proceso actual, pasos, herramientas y tiempo ahorrado.",
            "en": "Use an automation focus: current process, steps, tools, and time saved.",
        },
    },
    {
        "id": "brand-site",
        "name": "Sitio de marca",
        "description": "Brand story, pages, and visual tone.",
        "prompt": {
            "es": "Añade un enfoque de sitio de marca: historia, páginas, tono visual y contenido.",
            "en": "Use a brand-site focus: story, pages, visual tone, and content.",
        },
    },
    {
        "id": "app",
        "name": "Aplicación",
        "description": "Users, flows, data, and release scope.",
        "prompt": {
            "es": "Añade un enfoque de aplicación: usuarios, flujos, datos y alcance de lanzamiento.",
            "en": "Use an app focus: users, flows, data, and release scope.",
        },
    },
    {
        "id": "research",
        "name": "Investigación",
        "description": "Questions, sources, and decisions.",
        "prompt": {
            "es": "Añade un enfoque de investigación: preguntas, fuentes y decisiones.",
            "en": "Use a research focus: questions, sources, and decisions.",
        },
    },
    {
        "id": "content",
        "name": "Contenido y copy",
        "description": "Messaging, structure, and editorial voice.",
        "prompt": {
            "es": "Añade un enfoque de contenido: mensaje, estructura y voz editorial.",
            "en": "Use a content focus: message, structure, and editorial voice.",
        },
    },
]


def list_templates() -> list[dict[str, Any]]:
    return [
        {
            "id": template["id"],
            "name": template["name"],
            "description": template["description"],
        }
        for template in TEMPLATES
    ]


def get_template(template_id: str | None) -> dict[str, Any] | None:
    if not template_id:
        return None
    for template in TEMPLATES:
        if template["id"] == template_id:
            return template
    return None