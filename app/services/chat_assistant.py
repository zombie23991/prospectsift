import json
from typing import Any

from app.database import get_lead, list_leads
from app.services.llm_client import generate_text

MAX_FIELD_LENGTH = 500


def suggest_searches(seed: str = "") -> tuple[list[str], str | None]:
    """Propone ideas de búsqueda/nichos alineadas al ICP (SaaS B2B/B2C ES/LATAM)."""
    seed_line = f"Relacionadas con: {seed.strip()}.\n" if seed.strip() else ""
    prompt = (
        "Eres un SDR de Intake (atención al cliente para SaaS). Propón 6 ideas de búsqueda "
        "para encontrar prospectos del ICP: SaaS B2B o B2C con mucho usuario, en tracción "
        "(seed–Series B), en España o LATAM, con operativa compleja (pagos, reservas, cuentas, "
        "documentos). Cada idea es una frase de búsqueda concreta por nicho + país, como "
        "'SaaS de reservas para clínicas en España'. NADA de gigantes.\n"
        f"{seed_line}"
        "Devuelve SOLO las 6 frases, una por línea, sin numerar ni comillas."
    )
    text, error = generate_text(prompt)
    if error:
        return [], error
    lines = [_clean_suggestion(line) for line in (text or "").splitlines()]
    return [line for line in lines if line][:6], None


def _clean_suggestion(line: str) -> str:
    cleaned = line.strip().lstrip("0123456789.-•*) ").strip().strip('"').strip("'")
    return cleaned if 6 <= len(cleaned) <= 90 else ""


def answer_about_lead(lead_id: int, question: str) -> tuple[str | None, str | None]:
    clean_question = question.strip()
    if not clean_question:
        return None, "Escribe una pregunta."

    lead = get_lead(lead_id)
    if lead is None:
        return None, "Lead no encontrado."

    prompt = build_lead_prompt(clean_question, lead)
    answer, error = generate_text(prompt)
    if error:
        return None, f"IA local no disponible: {error}"
    return answer, None


def build_lead_prompt(question: str, lead: dict[str, Any]) -> str:
    context = {
        "company": lead.get("company", ""),
        "domain": lead.get("domain", ""),
        "product_summary": lead.get("product_summary", ""),
        "segment": lead.get("segment", ""),
        "target_audience": lead.get("target_audience", ""),
        "pricing": lead.get("pricing", ""),
        "integrations": lead.get("integrations", ""),
        "support_channels": lead.get("support_channels", ""),
        "detected_support_tools": lead.get("detected_support_tools", ""),
        "support_maturity": lead.get("support_maturity", ""),
        "people": lead.get("people", ""),
        "emails": lead.get("emails", ""),
        "traction_signals": lead.get("traction_signals", ""),
        "icp_fit_score": lead.get("icp_fit_score", 0),
        "total_score": lead.get("total_score", 0),
        "category": lead.get("category", ""),
        "persona": lead.get("best_persona_to_contact", ""),
        "pain_hypothesis": _truncate(str(lead.get("pain_hypothesis", ""))),
        "why_this_lead": _truncate(str(lead.get("why_this_lead", ""))),
        "action_plan": _truncate(str(lead.get("action_plan", ""))),
        "first_message": _truncate(str(lead.get("first_message", ""))),
    }
    return (
        "Eres un SDR senior de Intake ayudando a preparar el contacto con UNA empresa. "
        "Usa SOLO el contexto del lead. No inventes nombres, emails, cargos ni metricas. "
        "Si te piden reescribir un mensaje, hazlo natural y especifico de esta empresa, "
        "sin vender IA en la primera linea. No menciones scraping ni Common Crawl. "
        "Responde en espanol, claro y directo.\n\n"
        f"Pregunta:\n{question}\n\n"
        f"Lead:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
    )


def answer_question(question: str) -> tuple[str | None, str | None, int]:
    clean_question = question.strip()
    if not clean_question:
        return None, "Escribe una pregunta.", 0

    leads = list_leads()
    prompt = build_chat_prompt(clean_question, leads)
    answer, error = generate_text(prompt)
    if error:
        return None, f"IA local no disponible: {error}", len(leads)

    return answer, None, len(leads)


def build_chat_prompt(question: str, leads: list[dict[str, Any]]) -> str:
    return (
        "Eres el asistente interno de Intake Lead Sniper. Puedes responder preguntas "
        "sobre los leads analizados usando SOLO el contexto que recibes. No inventes "
        "datos, emails, nombres de personas ni metricas. Si falta informacion, dilo. "
        "No menciones scraping ni Common Crawl. Responde en espanol, claro y corto. "
        "Prioriza recomendaciones accionables.\n\n"
        f"Pregunta del usuario:\n{question}\n\n"
        "Leads disponibles:\n"
        f"{json.dumps(compact_leads(leads), ensure_ascii=False, indent=2)}"
    )


def compact_leads(leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "company": lead.get("company", ""),
            "domain": lead.get("domain", ""),
            "score": lead.get("total_score", 0),
            "category": lead.get("category", ""),
            "segment": lead.get("segment", ""),
            "support_maturity": lead.get("support_maturity", ""),
            "persona": lead.get("best_persona_to_contact", ""),
            "contact_priority": lead.get("contact_priority", ""),
            "tools": lead.get("detected_support_tools", ""),
            "volume_signals": _truncate(str(lead.get("volume_signals", ""))),
            "complexity_signals": _truncate(str(lead.get("support_complexity_signals", ""))),
            "maturity_signals": _truncate(str(lead.get("support_maturity_signals", ""))),
            "pain_hypothesis": _truncate(str(lead.get("pain_hypothesis", ""))),
            "why_this_lead": _truncate(str(lead.get("why_this_lead", ""))),
            "first_message": _truncate(str(lead.get("first_message", ""))),
            "risk_notes": _truncate(str(lead.get("risk_notes", ""))),
            "status": lead.get("status", ""),
        }
        for lead in leads
    ]


def _truncate(value: str) -> str:
    clean_value = " ".join(value.split())
    if len(clean_value) <= MAX_FIELD_LENGTH:
        return clean_value
    return clean_value[: MAX_FIELD_LENGTH - 3] + "..."
