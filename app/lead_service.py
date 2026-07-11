import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.commoncrawl import fetch_commoncrawl_pages
from app.config import DEFAULT_LIMIT, DOMAINS_FILE, MAX_PAGES_PER_DOMAIN, PAGES_DIR
from app.current_web import fetch_current_web_pages
from app.database import save_leads
from app.html_tools import (
    CONTACT_PATTERNS,
    SUPPORT_COMPLEXITY_PATTERNS,
    SUPPORT_PATTERNS,
    TIMING_PATTERNS,
    VOLUME_PATTERNS,
    detect_patterns,
    detect_support_tools,
    normalize_text,
    parse_page,
    support_maturity_signals,
)
from app.intel import compute_icp_fit, extract_intel
from app.messaging import (
    build_action_plan,
    build_messages,
    build_pain_hypothesis,
    build_risk_notes,
    build_why_this_lead,
    choose_persona,
    infer_business_model,
    infer_company,
    infer_segment,
)
from app.scoring import calculate_scores, contact_priority, support_maturity_label
from app.services import firecrawl_client
from app.services.action_planner import generate_action_plan

LogFn = Callable[[str], None]
ReportFn = Callable[[str], None]


def _noop(_step: str) -> None:
    return None


def run_analysis(
    domains: list[str],
    limit: int = DEFAULT_LIMIT,
    log: LogFn | None = None,
) -> list[dict[str, Any]]:
    log_message = log or print
    normalized_domains = normalize_domains(domains)
    leads: list[dict[str, Any]] = []

    log_message(f"Dominios a analizar: {len(normalized_domains)}")

    for domain in normalized_domains:
        log_message(f"[{domain}] Analizando web actual...")
        lead = analyze_domain(domain, limit=limit, log=log_message)
        leads.append(lead)
        log_message(f"[{domain}] {lead['status']} | score {lead['total_score']}")

    save_leads(leads)
    return leads


def run_analysis_from_text(
    raw_domains: str,
    limit: int = DEFAULT_LIMIT,
    log: LogFn | None = None,
) -> list[dict[str, Any]]:
    return run_analysis(raw_domains.splitlines(), limit=limit, log=log)


def read_domains_file(path: Path = DOMAINS_FILE) -> list[str]:
    if not path.exists():
        return []
    return normalize_domains(path.read_text(encoding="utf-8").splitlines())


def save_domains_file(domains: list[str], path: Path = DOMAINS_FILE) -> None:
    normalized = normalize_domains(domains)
    path.write_text("\n".join(normalized) + ("\n" if normalized else ""), encoding="utf-8")


def normalize_domains(values: list[str]) -> list[str]:
    domains: list[str] = []
    seen: set[str] = set()

    for value in values:
        domain = normalize_domain(value)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        domains.append(domain)

    return domains


def normalize_domain(value: str) -> str:
    cleaned = value.split("#", 1)[0].strip().lower()
    if not cleaned:
        return ""

    candidate = cleaned if "://" in cleaned else f"https://{cleaned}"
    parsed = urlparse(candidate)
    domain = parsed.hostname or ""
    return domain.rstrip(".")


def analyze_domain(
    domain: str,
    limit: int,
    log: LogFn,
    report: ReportFn | None = None,
    generate_copy: bool = True,
) -> dict[str, Any]:
    report = report or _noop
    report("extrayendo")
    raw_pages, source, errors = extract_pages(domain, limit, log)

    if not raw_pages:
        return error_lead(domain, "; ".join(errors) or "No pages found")

    return build_lead(domain, raw_pages, source, report, generate_copy)


def extract_pages(domain: str, limit: int, log: LogFn) -> tuple[list[dict[str, str]], str, list[str]]:
    """Extrae paginas en capas con fallback: Firecrawl -> web actual -> Common Crawl."""
    errors: list[str] = []

    # Capa 1: Firecrawl (solo si hay key o modo mock).
    if firecrawl_client.is_enabled():
        log(f"[{domain}] Extrayendo con Firecrawl...")
        pages, error = firecrawl_client.scrape_site(domain, max_pages=MAX_PAGES_PER_DOMAIN)
        if pages:
            return pages, "firecrawl", errors
        if error:
            errors.append(f"firecrawl: {error}")
            log(f"[{domain}] Firecrawl no disponible, probando web actual...")

    # Capa 2: scraper de la web actual.
    try:
        pages = fetch_current_web_pages(domain, max_pages=MAX_PAGES_PER_DOMAIN)
        if pages:
            return pages, "current_web", errors
    except Exception as exc:
        errors.append(f"current_web: {short_error(exc)}")
        log(f"[{domain}] Web actual falla, probando Common Crawl...")

    # Capa 3: Common Crawl como ultima red de seguridad.
    try:
        pages = fetch_commoncrawl_pages(domain, limit=limit, max_pages=MAX_PAGES_PER_DOMAIN)
        if pages:
            return pages, "commoncrawl", errors
    except Exception as exc:
        errors.append(f"commoncrawl: {short_error(exc)}")

    return [], "error", errors


def build_lead(
    domain: str,
    raw_pages: list[dict[str, str]],
    source: str,
    report: ReportFn | None = None,
    generate_copy: bool = True,
) -> dict[str, Any]:
    report = report or _noop
    report("analizando")
    parsed_pages = [parse_page(page["url"], page["html"]) for page in raw_pages]
    save_pages(domain, raw_pages)

    combined_html = "\n".join(page["html"] for page in raw_pages)
    combined_text = "\n".join(
        [page["url"] for page in parsed_pages]
        + [page["title"] for page in parsed_pages]
        + [page["description"] for page in parsed_pages]
        + [page["text"] for page in parsed_pages]
    )

    first_page = parsed_pages[0]
    title = first_non_empty([page["title"] for page in parsed_pages])
    description = first_non_empty([page["description"] for page in parsed_pages])
    company = infer_company(domain, title)
    segment = infer_segment(combined_text, domain)
    business_model = infer_business_model(combined_text)

    support_tools = detect_support_tools(combined_html)
    volume_signals = detect_patterns(combined_text, VOLUME_PATTERNS)
    complexity_signals = detect_patterns(combined_text, SUPPORT_COMPLEXITY_PATTERNS)
    support_signals = detect_patterns(combined_text, SUPPORT_PATTERNS)
    maturity_signals = support_maturity_signals(combined_html, combined_text, support_tools)
    contact_signals = detect_patterns(combined_text, CONTACT_PATTERNS)
    timing_signals = detect_patterns(combined_text, TIMING_PATTERNS)

    intel = extract_intel(domain, parsed_pages, combined_text, combined_html, support_tools)
    norm_text = normalize_text(combined_text)
    icp_fit_score, icp_fit_reason = compute_icp_fit(
        domain, intel, volume_signals, complexity_signals, norm_text
    )
    people_text = format_people(intel["people"])

    scores = calculate_scores(
        volume_signals=volume_signals,
        complexity_signals=complexity_signals,
        maturity_signals=maturity_signals,
        support_tools=support_tools,
        contact_signals=contact_signals,
        timing_signals=timing_signals,
    )
    maturity = support_maturity_label(support_tools, maturity_signals, support_signals)
    persona = choose_persona(
        segment=segment,
        volume_score=int(scores["volume_score"]),
        complexity_score=int(scores["support_complexity_score"]),
        support_signals=support_signals,
    )
    messages = build_messages(
        company=company,
        segment=segment,
        persona=persona,
        volume_signals=volume_signals,
        complexity_signals=complexity_signals,
        maturity_signals=maturity_signals,
        support_tools=support_tools,
    )
    signal_count = len(volume_signals) + len(complexity_signals) + len(support_signals)
    risk_notes = build_risk_notes(
        status="analyzed",
        source=source,
        support_tools=support_tools,
        signal_count=signal_count,
    )
    fallback_fields = {
        "pain_hypothesis": build_pain_hypothesis(
            company,
            volume_signals,
            complexity_signals,
            maturity_signals,
        ),
        "why_this_lead": build_why_this_lead(
            str(scores["category"]),
            maturity,
            support_tools,
            volume_signals,
        ),
        "best_persona_to_contact": persona,
        "contact_priority": contact_priority(int(scores["total_score"]), maturity),
        "action_plan": build_action_plan(persona, str(scores["category"]), maturity),
        "first_message_angle": messages["first_message_angle"],
        "first_message": messages["first_message"],
        "follow_up_1": messages["follow_up_1"],
        "follow_up_2": messages["follow_up_2"],
        "risk_notes": risk_notes,
    }
    llm_context = {
        "company": company,
        "domain": domain,
        "title": title,
        "description": description,
        "segment": segment,
        "business_model": business_model,
        "product_summary": intel["product_summary"],
        "pricing_signals": intel["pricing_signals"],
        "integrations": intel["integrations"],
        "target_audience": intel["target_audience"],
        "region": intel["region"],
        "support_channels": intel["support_channels"],
        "languages": intel["languages"],
        "people": intel["people"],
        "emails": intel["emails"],
        "traction_signals": intel["traction_signals"],
        "size_hints": intel["size_hints"],
        "icp_fit_score": icp_fit_score,
        "icp_fit_reason": icp_fit_reason,
        "volume_signals": volume_signals,
        "support_complexity_signals": complexity_signals,
        "support_maturity_signals": maturity_signals,
        "detected_support_tools": support_tools,
        "support_signals": support_signals,
        "volume_score": scores["volume_score"],
        "support_complexity_score": scores["support_complexity_score"],
        "low_support_maturity_score": scores["low_support_maturity_score"],
        "contactability_score": scores["contactability_score"],
        "timing_score": scores["timing_score"],
        "total_score": scores["total_score"],
        "category": scores["category"],
        "support_maturity": maturity,
        "source": source,
        "analyzed_pages": [page["url"] for page in parsed_pages],
    }

    if generate_copy:
        report("generando")
        commercial_fields, planner_error = generate_action_plan(llm_context, fallback_fields)
        if planner_error:
            commercial_fields["risk_notes"] = append_risk_note(
                fallback_fields["risk_notes"], planner_error
            )
        ai_status = "done"
    else:
        # Modo rápido: guardamos el lead con copy de respaldo; la IA se genera
        # luego en segundo plano (ver run_service / generate_lead_copy).
        commercial_fields = dict(fallback_fields)
        ai_status = "pending"

    return {
        "company": company,
        "domain": domain,
        "final_url": first_page["url"],
        "title": title,
        "description": description,
        "segment": segment,
        "business_model": business_model,
        "product_summary": intel["product_summary"],
        "pricing": join_values(intel["pricing_signals"]),
        "integrations": join_values(intel["integrations"]),
        "target_audience": intel["target_audience"],
        "region": intel["region"],
        "support_channels": join_values(intel["support_channels"]),
        "languages": join_values(intel["languages"]),
        "people": people_text,
        "emails": join_values(intel["emails"]),
        "company_linkedin": intel["company_linkedin"],
        "traction_signals": join_values(intel["traction_signals"]),
        "size_hints": join_values(intel["size_hints"]),
        "volume_signals": join_values(volume_signals),
        "support_complexity_signals": join_values(complexity_signals),
        "support_maturity_signals": join_values(maturity_signals),
        "detected_support_tools": join_values(support_tools),
        "volume_score": scores["volume_score"],
        "support_complexity_score": scores["support_complexity_score"],
        "low_support_maturity_score": scores["low_support_maturity_score"],
        "contactability_score": scores["contactability_score"],
        "timing_score": scores["timing_score"],
        "total_score": scores["total_score"],
        "icp_fit_score": icp_fit_score,
        "icp_fit_reason": icp_fit_reason,
        "category": scores["category"],
        "support_maturity": maturity,
        "pain_hypothesis": commercial_fields["pain_hypothesis"],
        "why_this_lead": commercial_fields["why_this_lead"],
        "best_persona_to_contact": commercial_fields["best_persona_to_contact"],
        "contact_priority": commercial_fields["contact_priority"],
        "action_plan": commercial_fields["action_plan"],
        "first_message_angle": commercial_fields["first_message_angle"],
        "first_message": commercial_fields["first_message"],
        "follow_up_1": commercial_fields["follow_up_1"],
        "follow_up_2": commercial_fields["follow_up_2"],
        "risk_notes": commercial_fields["risk_notes"],
        "analyzed_pages": join_values([page["url"] for page in parsed_pages]),
        "source": source,
        "status": "analyzed",
        "ai_status": ai_status,
        "created_at": now_utc(),
    }


def error_lead(domain: str, message: str) -> dict[str, Any]:
    created_at = now_utc()
    return {
        "company": domain,
        "domain": domain,
        "final_url": "",
        "title": "",
        "description": "",
        "segment": "",
        "business_model": "",
        "volume_signals": "",
        "support_complexity_signals": "",
        "support_maturity_signals": "",
        "detected_support_tools": "",
        "volume_score": 0,
        "support_complexity_score": 0,
        "low_support_maturity_score": 0,
        "contactability_score": 0,
        "timing_score": 0,
        "total_score": 0,
        "icp_fit_score": 0,
        "icp_fit_reason": "",
        "category": "Descartar por ahora",
        "support_maturity": "",
        "pain_hypothesis": "",
        "why_this_lead": "",
        "best_persona_to_contact": "Founder / CEO",
        "contact_priority": "Baja",
        "action_plan": "",
        "first_message_angle": "",
        "first_message": "",
        "follow_up_1": "",
        "follow_up_2": "",
        "risk_notes": f"Error de analisis: {message}",
        "analyzed_pages": "",
        "source": "error",
        "status": "error",
        "ai_status": "error",
        "created_at": created_at,
    }


def save_pages(domain: str, raw_pages: list[dict[str, str]]) -> None:
    PAGES_DIR.mkdir(parents=True, exist_ok=True)

    for index, page in enumerate(raw_pages):
        filename = page_filename(domain, page["url"], index)
        (PAGES_DIR / filename).write_text(page["html"], encoding="utf-8")


def page_filename(domain: str, url: str, index: int) -> str:
    if index == 0:
        return f"{safe_filename(domain)}.html"

    path = urlparse(url).path.strip("/") or f"page-{index + 1}"
    return f"{safe_filename(domain)}__{safe_filename(path)}.html"


def safe_filename(value: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9._-]+", "_", value)
    return safe.strip("._") or "page"


def first_non_empty(values: list[str]) -> str:
    for value in values:
        if value:
            return value
    return ""


def join_values(values: list[str]) -> str:
    return "; ".join(value for value in values if value)


def format_people(people: list[dict[str, str]]) -> str:
    return "; ".join(
        f"{person.get('name', '')} — {person.get('role', '')}".strip(" —")
        for person in people
        if person.get("name")
    )


def split_values(value: str) -> list[str]:
    return [item.strip() for item in value.split(";") if item.strip()]


def append_risk_note(existing_note: str, new_note: str) -> str:
    if not existing_note:
        return new_note
    return f"{existing_note} {new_note}"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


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


def generate_lead_copy(lead_id: int) -> bool:
    """Genera el copy comercial con IA para un lead ya guardado y lo actualiza.

    Se usa en segundo plano tras el análisis rápido. Reconstruye el contexto a
    partir de los campos ya almacenados del lead.
    """
    from app.database import get_lead, update_lead_copy

    lead = get_lead(lead_id)
    if lead is None:
        return False

    context = {
        "company": lead.get("company", ""),
        "domain": lead.get("domain", ""),
        "title": lead.get("title", ""),
        "description": lead.get("description", ""),
        "segment": lead.get("segment", ""),
        "business_model": lead.get("business_model", ""),
        "product_summary": lead.get("product_summary", ""),
        "pricing_signals": split_values(lead.get("pricing", "")),
        "integrations": split_values(lead.get("integrations", "")),
        "target_audience": lead.get("target_audience", ""),
        "region": lead.get("region", ""),
        "support_channels": split_values(lead.get("support_channels", "")),
        "languages": split_values(lead.get("languages", "")),
        "people": [{"name": p, "role": ""} for p in split_values(lead.get("people", ""))],
        "emails": split_values(lead.get("emails", "")),
        "traction_signals": split_values(lead.get("traction_signals", "")),
        "size_hints": split_values(lead.get("size_hints", "")),
        "icp_fit_score": lead.get("icp_fit_score", 0),
        "icp_fit_reason": lead.get("icp_fit_reason", ""),
        "volume_signals": split_values(lead.get("volume_signals", "")),
        "support_complexity_signals": split_values(lead.get("support_complexity_signals", "")),
        "support_maturity_signals": split_values(lead.get("support_maturity_signals", "")),
        "detected_support_tools": split_values(lead.get("detected_support_tools", "")),
        "support_signals": [],
        "total_score": lead.get("total_score", 0),
        "category": lead.get("category", ""),
        "support_maturity": lead.get("support_maturity", ""),
        "source": lead.get("source", ""),
    }
    fallback_fields = {field: str(lead.get(field, "")) for field in COMMERCIAL_FIELDS}

    commercial_fields, planner_error = generate_action_plan(context, fallback_fields)
    if planner_error:
        commercial_fields["risk_notes"] = append_risk_note(
            fallback_fields["risk_notes"], planner_error
        )
        update_lead_copy(lead_id, commercial_fields, ai_status="error")
        return False

    update_lead_copy(lead_id, commercial_fields, ai_status="done")
    return True


def short_error(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    return message[:220] or exc.__class__.__name__
