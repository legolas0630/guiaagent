"""Reusable workflow templates.

Built-in templates are intentional opinion starting points: they add a short style
addendum to the extraction/draft prompt and are echoed in the demo draft so the
choice is visible without requiring a live model. Users can save their own
templates; they live in SQLite, resolve exactly like built-ins, and are marked
``source="saved"`` in the API so the UI can separate the two groups.
"""

from __future__ import annotations

import re
from typing import Any

from . import db

TEMPLATE_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
MAX_TEMPLATE_NAME = 120
MAX_TEMPLATE_DESCRIPTION = 500
MAX_TEMPLATE_PROMPT = 4000
PROMPT_LANGUAGES = ("es", "en")


class TemplateError(Exception):
    """A template payload or target that cannot be used, with an HTTP status."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code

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


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _normalize_template(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate a template payload and return its canonical form.

    Explicit ids are normalized the same way as generated ones so a template
    never ends up with an id containing spaces or capitals in its URL. Built-in
    ids are rejected by the create/update wrappers, not here, because the same
    normalizer serves updates that must keep their id.
    """

    errors: list[str] = []
    raw_id = payload.get("id")
    name = payload.get("name")
    description = payload.get("description", "")
    prompt = payload.get("prompt", {})

    if not isinstance(name, str) or not name.strip():
        errors.append("name is required.")
        name = ""
    else:
        name = name.strip()
        if len(name) > MAX_TEMPLATE_NAME:
            errors.append(f"name must be at most {MAX_TEMPLATE_NAME} characters.")

    if not isinstance(description, str):
        errors.append("description must be a string.")
        description = ""
    else:
        description = description.strip()
        if len(description) > MAX_TEMPLATE_DESCRIPTION:
            errors.append(
                f"description must be at most {MAX_TEMPLATE_DESCRIPTION} characters."
            )

    if not isinstance(prompt, dict):
        errors.append("prompt must be an object with 'es' and 'en' strings.")
        prompt = {}
    else:
        unknown = sorted(set(prompt) - set(PROMPT_LANGUAGES))
        if unknown:
            errors.append("prompt may only contain 'es' and 'en'.")
        clean_prompt: dict[str, str] = {}
        for language in PROMPT_LANGUAGES:
            value = prompt.get(language)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"prompt.{language} is required.")
                clean_prompt[language] = ""
            else:
                value = value.strip()
                if len(value) > MAX_TEMPLATE_PROMPT:
                    errors.append(
                        f"prompt.{language} must be at most {MAX_TEMPLATE_PROMPT} characters."
                    )
                clean_prompt[language] = value
        prompt = clean_prompt

    if raw_id is None or (isinstance(raw_id, str) and not raw_id.strip()):
        template_id = _slugify(name)
        if not template_id:
            errors.append("id is required when the name cannot become an id.")
    elif not isinstance(raw_id, str):
        errors.append("id must be a string.")
        template_id = ""
    else:
        template_id = _slugify(raw_id)
        if not TEMPLATE_ID_PATTERN.match(template_id):
            errors.append(
                "id must be 2-64 characters using lowercase letters, numbers and hyphens."
            )

    if errors:
        raise TemplateError("; ".join(errors))
    return {
        "id": template_id,
        "name": name,
        "description": description,
        "prompt": prompt,
    }


def create_template(payload: dict[str, Any]) -> dict[str, Any]:
    data = _normalize_template(payload)
    builtin_ids = {template["id"] for template in TEMPLATES}
    if data["id"] in builtin_ids:
        raise TemplateError(
            f"Template id '{data['id']}' collides with a built-in template.", 409
        )
    if db.get_workflow_template(data["id"]) is not None:
        raise TemplateError(f"Template with id '{data['id']}' already exists.", 409)
    return db.create_workflow_template(
        data["id"], data["name"], data["description"], data["prompt"]
    )


def update_template(template_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    if any(template["id"] == template_id for template in TEMPLATES):
        raise TemplateError("Built-in templates cannot be edited.")
    if db.get_workflow_template(template_id) is None:
        raise TemplateError("Template not found.", 404)
    data = _normalize_template({**payload, "id": template_id})
    updated = db.update_workflow_template(template_id, **data)
    if updated is None:
        raise TemplateError("Template not found.", 404)
    return updated


def delete_template(template_id: str) -> None:
    if any(template["id"] == template_id for template in TEMPLATES):
        raise TemplateError("Built-in templates cannot be deleted.")
    if not db.delete_workflow_template(template_id):
        raise TemplateError("Template not found.", 404)


def list_templates() -> list[dict[str, Any]]:
    templates = [
        {
            "id": template["id"],
            "name": template["name"],
            "description": template["description"],
            "prompt": template["prompt"],
            "source": "builtin",
        }
        for template in TEMPLATES
    ]
    return templates + db.list_workflow_templates()


def get_template(template_id: str | None) -> dict[str, Any] | None:
    if not template_id:
        return None
    for template in TEMPLATES:
        if template["id"] == template_id:
            return {
                "id": template["id"],
                "name": template["name"],
                "description": template["description"],
                "prompt": template["prompt"],
                "source": "builtin",
            }
    return db.get_workflow_template(template_id)