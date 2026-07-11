import json
import re
from typing import Any

from app.services.llm_client import generate_text

COMMERCIAL_FIELDS = [
    "pain_hypothesis",
    "why_this_lead",
    "best_persona_to_contact",
    "contact_priority",
    "action_plan",
    "first_message_angle",
    "first_message",
    "follow_up_1",
    "follow_up_2",
    "risk_notes",
]

BANNED_OUTPUT_TERMS = [
    "common crawl",
    "scraping",
    "scrape",
    "scrapeado",
    "scrapeada",
]


def generate_action_plan(
    lead_context: dict[str, Any],
    fallback_fields: dict[str, str],
) -> tuple[dict[str, str], str | None]:
    prompt = build_prompt(lead_context)
    raw_response, error = generate_text(prompt)

    if error:
        return dict(fallback_fields), f"IA local no disponible: {error}"

    if raw_response is None:
        return dict(fallback_fields), "IA local no disponible: respuesta vacia"

    parsed, parse_error = parse_llm_json(raw_response)
    if parse_error:
        return dict(fallback_fields), (
            "Ollama no devolvio JSON valido. Respuesta cruda: "
            f"{_compact(raw_response, 360)}"
        )

    fields = merge_with_fallback(parsed, fallback_fields)
    banned_term = find_banned_term(fields)
    if banned_term:
        return dict(fallback_fields), (
            "Ollama devolvio una salida con termino prohibido: "
            f"{banned_term}"
        )

    return fields, None


def build_prompt(context: dict[str, Any]) -> str:
    compact_context = {
        "company": context.get("company", ""),
        "domain": context.get("domain", ""),
        "product_summary": context.get("product_summary", ""),
        "segment": context.get("segment", ""),
        "business_model": context.get("business_model", ""),
        "target_audience": context.get("target_audience", ""),
        "pricing_signals": context.get("pricing_signals", []),
        "integrations": context.get("integrations", []),
        "languages": context.get("languages", []),
        "traction_signals": context.get("traction_signals", []),
        "size_hints": context.get("size_hints", []),
        "support_channels": context.get("support_channels", []),
        "detected_support_tools": context.get("detected_support_tools", []),
        "support_complexity_signals": context.get("support_complexity_signals", []),
        "support_maturity_signals": context.get("support_maturity_signals", []),
        "support_maturity": context.get("support_maturity", ""),
        "people_detected": context.get("people", []),
        "total_score": context.get("total_score", 0),
        "icp_fit_score": context.get("icp_fit_score", 0),
        "category": context.get("category", ""),
    }

    return (
        "Eres un SDR senior de Intake. Intake ayuda a SaaS en crecimiento a resolver las "
        "dudas repetidas de sus usuarios sin que todo recaiga en una persona del equipo.\n\n"
        "OBJETIVO: a partir del contexto detectado de UNA empresa, escribe copy de prospeccion "
        "muy especifico y un plan de accion concreto.\n\n"
        "REGLAS DE VERACIDAD (criticas):\n"
        "- Usa SOLO datos del JSON de contexto. Prohibido inventar nombres, cargos, metricas, "
        "clientes, herramientas, rondas de financiacion o features que no aparezcan.\n"
        "- Si 'people_detected' trae personas, puedes referirte a su ROL (no inventes nombres "
        "nuevos). Si esta vacio, dirigete por rol generico sin nombre.\n"
        "- Ancla el mensaje en 'product_summary' y en un hueco concreto de 'support_channels' / "
        "'support_maturity' (ej. solo email + WhatsApp, sin help center).\n"
        "- No menciones scraping, Common Crawl ni que analizaste la web automaticamente.\n\n"
        "ESTILO:\n"
        "- Humano, directo, especifico de ESTA empresa. Nada de plantillas genericas.\n"
        "- Primer mensaje: 4-6 frases. (1) observacion concreta de su producto, (2) hipotesis "
        "prudente de dudas repetidas ligada a su operativa, (3) por que les afecta ahora, "
        "(4) pregunta de 15 min. Sin vender IA en la primera linea.\n"
        "- Evita: optimizacion, workflow, eficiencia operativa, transformacion digital, sinergia, "
        "agentic AI, 'espero que estes bien'.\n\n"
        "PLAN DE ACCION ('action_plan'): EXACTAMENTE 4-5 lineas, una por paso, con este formato "
        "literal separado por ' | ' (cuatro campos):\n"
        "Fase | Cuando | Canal | Que hacer\n"
        "Fases en este orden: Investigar, Primer contacto, Seguimiento, Demo (puedes anadir un 5o). "
        "'Cuando' es un dia relativo (Dia 0, Dia 1, Dia 4...). 'Canal' es concreto (Web/LinkedIn, "
        "Email, LinkedIn, Call 15 min). 'Que hacer' debe ser especifico y ligado a las senales "
        "reales de la empresa (que mirar, a que rol, que angulo). No uses numeros ni vinetas, solo "
        "las lineas con ' | '. Ejemplo:\n"
        "Investigar | Dia 0 | Web/LinkedIn | Revisar pricing y soporte; localizar al Head of CX\n\n"
        "PERSONA ('best_persona_to_contact'): si hay 'people_detected' con rol de soporte/CX/"
        "founder, usa ese rol; si no: operativa compleja -> COO / Head of Ops; mucho usuario "
        "final -> Head of CX; mucho soporte -> Customer Support Manager; equipo pequeno -> "
        "Founder / CEO.\n\n"
        "Devuelve EXCLUSIVAMENTE JSON valido, sin markdown ni texto fuera del JSON. Todas las "
        "claves son strings.\n\n"
        "Claves obligatorias:\n"
        "{\n"
        '  "pain_hypothesis": "",\n'
        '  "why_this_lead": "",\n'
        '  "best_persona_to_contact": "",\n'
        '  "contact_priority": "",\n'
        '  "action_plan": "",\n'
        '  "first_message_angle": "",\n'
        '  "first_message": "",\n'
        '  "follow_up_1": "",\n'
        '  "follow_up_2": "",\n'
        '  "risk_notes": ""\n'
        "}\n\n"
        f"Contexto detectado:\n{json.dumps(compact_context, ensure_ascii=False, indent=2)}"
    )


def parse_llm_json(raw_response: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        parsed = json.loads(raw_response)
    except json.JSONDecodeError:
        block = extract_json_object(raw_response)
        if block is None:
            return None, "No JSON object found"
        try:
            parsed = json.loads(block)
        except json.JSONDecodeError as exc:
            return None, str(exc)

    if not isinstance(parsed, dict):
        return None, "JSON root is not an object"

    return parsed, None


def extract_json_object(raw_response: str) -> str | None:
    start = raw_response.find("{")
    end = raw_response.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return raw_response[start : end + 1]


def merge_with_fallback(
    parsed_fields: dict[str, Any],
    fallback_fields: dict[str, str],
) -> dict[str, str]:
    result: dict[str, str] = {}

    for field in COMMERCIAL_FIELDS:
        value = parsed_fields.get(field)
        if isinstance(value, str) and value.strip():
            result[field] = value.strip()
        else:
            result[field] = fallback_fields.get(field, "")

    return result


def find_banned_term(fields: dict[str, str]) -> str | None:
    combined_text = " ".join(fields.values()).lower()
    for term in BANNED_OUTPUT_TERMS:
        if term in combined_text:
            return term
    return None


def _compact(value: str, limit: int) -> str:
    compacted = re.sub(r"\s+", " ", value).strip()
    if len(compacted) <= limit:
        return compacted
    return compacted[: limit - 3] + "..."
