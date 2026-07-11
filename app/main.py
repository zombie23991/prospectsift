from urllib.parse import parse_qs, urlencode

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import DEFAULT_LIMIT, EXPORT_FILE, STATIC_DIR, TEMPLATES_DIR
from app.csv_export import export_leads
from app.database import (
    dashboard_stats,
    delete_lead,
    delete_leads,
    get_distinct_values,
    get_lead,
    get_run,
    get_run_items,
    init_db,
    list_leads,
    recent_searches,
)
from app.lead_service import (
    generate_lead_copy,
    read_domains_file,
    save_domains_file,
    split_values,
)
from app.run_service import STEP_LABELS, start_run
from app.services import firecrawl_client, serpapi_client
from app.services.chat_assistant import answer_about_lead, answer_question, suggest_searches

app = FastAPI(title="Intake Lead Sniper")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

templates.env.filters["split_values"] = split_values
templates.env.filters["score_class"] = lambda score: score_class(int(score or 0))
templates.env.filters["icp_class"] = lambda score: icp_class(int(score or 0))
templates.env.filters["category_class"] = lambda category: category_class(str(category or ""))
templates.env.filters["parse_plan"] = lambda value: parse_plan(str(value or ""))


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "active": "dashboard",
            "stats": dashboard_stats(),
        },
    )


@app.get("/leads")
def leads(request: Request):
    filters = {
        "category": request.query_params.get("category", ""),
        "min_score": request.query_params.get("min_score", ""),
        "segment": request.query_params.get("segment", ""),
        "has_tools": request.query_params.get("has_tools", ""),
        "support_maturity": request.query_params.get("support_maturity", ""),
        "source": request.query_params.get("source", ""),
        "status": request.query_params.get("status", ""),
    }
    rows = list_leads(filters)

    return templates.TemplateResponse(
        request=request,
        name="leads.html",
        context={
            "request": request,
            "active": "leads",
            "leads": rows,
            "filters": filters,
            "active_filters": build_active_filters(filters),
            "filter_query": urlencode({k: v for k, v in filters.items() if v}),
            "segments": get_distinct_values("segment"),
            "categories": [
                "Sniper lead",
                "Muy buen lead",
                "Revisar manualmente",
                "Descartar por ahora",
            ],
            "maturities": ["Baja", "Media", "Alta"],
            "sources": ["firecrawl", "current_web", "commoncrawl", "error"],
            "statuses": ["analyzed", "error"],
        },
    )


@app.get("/leads/{lead_id}")
def lead_detail(request: Request, lead_id: int):
    lead = get_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    return templates.TemplateResponse(
        request=request,
        name="lead_detail.html",
        context={
            "request": request,
            "active": "leads",
            "lead": lead,
        },
    )


@app.get("/new")
def new_run(request: Request):
    domains = read_domains_file()
    return templates.TemplateResponse(
        request=request,
        name="new_run.html",
        context=_new_run_context(request, domains_text="\n".join(domains)),
    )


SEARCH_NICHES = [
    "reservas", "fintech", "pagos", "facturación", "recursos humanos", "logística",
    "ecommerce", "edtech", "salud digital", "inmobiliaria", "legaltech", "marketing",
    "atención al cliente", "suscripciones", "marketplace", "viajes", "fitness",
    "restauración", "seguros", "crm", "agendas", "delivery", "creator economy", "royalties",
]
SEARCH_COUNTRIES = [
    "España", "México", "Argentina", "Colombia", "Chile", "Perú", "Uruguay",
    "Ecuador", "LATAM",
]
CURATED_SEARCHES = [
    "SaaS de reservas para clínicas en España",
    "plataforma de facturación para pymes en México",
    "fintech de pagos para ecommerce en LATAM",
    "software de RRHH para startups en España",
    "SaaS de gestión para restaurantes en LATAM",
    "marketplace B2B en Colombia",
    "legaltech para autónomos en España",
    "edtech con suscripción en español",
]


def _new_run_context(request: Request, domains_text: str, criteria: str = "", error: str = "") -> dict:
    return {
        "request": request,
        "active": "new",
        "domains_text": domains_text,
        "criteria": criteria,
        "error": error,
        "default_limit": DEFAULT_LIMIT,
        "serpapi_enabled": serpapi_client.is_enabled(),
        "firecrawl_enabled": firecrawl_client.is_enabled(),
        "niches": SEARCH_NICHES,
        "countries": SEARCH_COUNTRIES,
        "curated_searches": CURATED_SEARCHES,
        "recent_searches": recent_searches(8),
    }


@app.get("/chat")
def chat(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={
            "request": request,
            "question": "",
            "answer": "",
            "error": "",
            "lead_count": None,
        },
    )


@app.post("/chat")
async def chat_answer(request: Request):
    form = parse_form(await request.body())
    question = form.get("question", "")
    answer, error, lead_count = answer_question(question)

    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={
            "request": request,
            "question": question,
            "answer": answer or "",
            "error": error or "",
            "lead_count": lead_count,
        },
    )


@app.post("/runs")
async def create_run(request: Request):
    form = parse_form(await request.body())
    use_domains_file = form.get("use_domains_file") == "on"
    raw_domains = form.get("domains", "")
    limit = parse_limit(form.get("limit", str(DEFAULT_LIMIT)))

    if use_domains_file:
        domains = read_domains_file()
    else:
        domains = raw_domains.splitlines()
        save_domains_file(domains)

    run_id = start_run(domains, limit=limit, source_type="domains")
    return RedirectResponse(url=f"/runs/{run_id}", status_code=303)


@app.post("/search")
async def search_run(request: Request):
    form = parse_form(await request.body())
    criteria = form.get("criteria", "").strip()
    max_results = parse_max_results(form.get("max_results", "10"))
    limit = parse_limit(form.get("limit", str(DEFAULT_LIMIT)))

    if not criteria:
        return _render_new_run(request, error="Escribe un criterio de busqueda.")

    companies, error = serpapi_client.search_companies(criteria, max_results=max_results)
    if error:
        return _render_new_run(request, criteria=criteria, error=error)
    if not companies:
        return _render_new_run(request, criteria=criteria, error="No se encontraron empresas para ese criterio.")

    domains = [company["domain"] for company in companies]
    run_id = start_run(domains, limit=limit, source_type="criteria", query=criteria)
    return RedirectResponse(url=f"/runs/{run_id}", status_code=303)


@app.post("/api/search/suggestions")
async def search_suggestions(request: Request):
    form = parse_form(await request.body())
    suggestions, error = suggest_searches(form.get("seed", ""))
    return JSONResponse({"suggestions": suggestions, "error": error or ""})


def _render_new_run(request: Request, criteria: str = "", error: str = ""):
    domains = read_domains_file()
    return templates.TemplateResponse(
        request=request,
        name="new_run.html",
        context=_new_run_context(
            request,
            domains_text="\n".join(domains),
            criteria=criteria,
            error=error,
        ),
    )


@app.get("/runs/{run_id}")
def run_progress(request: Request, run_id: int):
    run = get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    return templates.TemplateResponse(
        request=request,
        name="run_progress.html",
        context={
            "request": request,
            "active": "new",
            "run": run,
            "items": get_run_items(run_id),
            "step_labels": STEP_LABELS,
        },
    )


@app.get("/api/runs/{run_id}")
def run_status(run_id: int):
    run = get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    items = get_run_items(run_id)
    return JSONResponse(
        {
            "run": run,
            "items": [
                {
                    "domain": item["domain"],
                    "company": item["company"],
                    "status": item["status"],
                    "step": item["step"],
                    "step_label": STEP_LABELS.get(item["step"], item["step"]),
                    "total_score": item["total_score"],
                    "category": item["category"],
                    "source": item["source"],
                    "lead_id": item["lead_id"],
                    "error": item["error"],
                }
                for item in items
            ],
        }
    )


@app.post("/api/leads/{lead_id}/generate")
def lead_generate(lead_id: int):
    ok = generate_lead_copy(lead_id)
    lead = get_lead(lead_id)
    return JSONResponse({"ok": ok, "ai_status": lead.get("ai_status", "") if lead else "error"})


@app.post("/api/leads/{lead_id}/chat")
async def lead_chat(request: Request, lead_id: int):
    form = parse_form(await request.body())
    question = form.get("question", "")
    answer, error = answer_about_lead(lead_id, question)
    return JSONResponse({"answer": answer or "", "error": error or ""})


@app.post("/leads/delete")
async def delete_leads_route(request: Request):
    form = parse_form(await request.body())
    ids = [int(value) for value in form.get("ids", "").split(",") if value.strip().isdigit()]
    delete_leads(ids)
    return RedirectResponse(url="/leads", status_code=303)


@app.post("/leads/{lead_id}/delete")
def delete_lead_route(lead_id: int):
    delete_lead(lead_id)
    return RedirectResponse(url="/leads", status_code=303)


@app.get("/.well-known/appspecific/com.chrome.devtools.json")
def chrome_devtools_probe():
    # Chrome DevTools sondea esta ruta automáticamente; devolvemos 204 para no
    # ensuciar el log con 404.
    return Response(status_code=204)


@app.post("/clear")
def clear_filters():
    return RedirectResponse(url="/leads", status_code=303)


@app.get("/export")
def export_csv():
    path = export_leads(EXPORT_FILE)
    return FileResponse(path, media_type="text/csv", filename=path.name)


def build_active_filters(filters: dict[str, str]) -> list[dict[str, str]]:
    labels = {
        "category": "Categoría",
        "min_score": "Score ≥",
        "segment": "Segmento",
        "has_tools": "Soporte",
        "support_maturity": "Madurez",
        "source": "Fuente",
        "status": "Estado",
    }
    value_display = {"has_tools": {"yes": "con herramienta", "no": "sin herramienta"}}

    chips: list[dict[str, str]] = []
    for key, value in filters.items():
        if not value or key not in labels:
            continue
        others = {k: v for k, v in filters.items() if v and k != key}
        remove_url = "/leads" + (f"?{urlencode(others)}" if others else "")
        display = value_display.get(key, {}).get(value, value)
        chips.append({"label": labels[key], "value": display, "remove_url": remove_url})
    return chips


def parse_form(body: bytes) -> dict[str, str]:
    parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    return {key: values[-1] if values else "" for key, values in parsed.items()}


def parse_limit(value: str) -> int:
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return DEFAULT_LIMIT
    return max(1, min(limit, 50))


def parse_max_results(value: str) -> int:
    try:
        count = int(value)
    except (TypeError, ValueError):
        return 10
    return max(1, min(count, 25))


def score_class(score: int) -> str:
    if score >= 85:
        return "score-sniper"
    if score >= 70:
        return "score-strong"
    if score >= 55:
        return "score-review"
    return "score-low"


def parse_plan(value: str) -> list[dict[str, str]]:
    """Parsea el plan de acción 'Fase | Cuándo | Canal | Qué hacer' en pasos.

    Devuelve [] si el texto no sigue el formato (el template muestra el texto crudo).
    """
    steps: list[dict[str, str]] = []
    for raw_line in value.splitlines():
        line = raw_line.strip().lstrip("0123456789.-) ").strip()
        if "|" not in line:
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) >= 4:
            steps.append({"phase": parts[0], "when": parts[1], "channel": parts[2], "detail": " ".join(parts[3:])})
        elif len(parts) == 3:
            steps.append({"phase": parts[0], "when": "", "channel": parts[1], "detail": parts[2]})
        elif len(parts) == 2:
            steps.append({"phase": parts[0], "when": "", "channel": "", "detail": parts[1]})
    return steps


def icp_class(score: int) -> str:
    if score >= 70:
        return "badge-sniper"
    if score >= 45:
        return "badge-strong"
    if score >= 25:
        return "badge-review"
    return "badge-low"


def category_class(category: str) -> str:
    return {
        "Sniper lead": "badge-sniper",
        "Muy buen lead": "badge-strong",
        "Revisar manualmente": "badge-review",
        "Descartar por ahora": "badge-low",
    }.get(category, "badge-low")
