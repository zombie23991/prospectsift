"""Orquestacion de analisis en segundo plano con progreso en vivo.

El endpoint web crea un run, lanza un hilo y responde al instante. El hilo va
analizando dominio a dominio, guarda cada lead en cuanto esta listo y actualiza
el estado en SQLite para que la UI muestre el progreso por dominio.
"""

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.config import DEFAULT_LIMIT, EXPORT_FILE
from app.csv_export import export_leads
from app.database import (
    create_run,
    fail_run_item,
    finish_run,
    finish_run_item,
    save_lead,
    set_run_status,
    update_run_item,
)
from app.lead_service import (
    analyze_domain,
    generate_lead_copy,
    normalize_domains,
    now_utc,
    short_error,
)

# Extracción + scoring en paralelo (es I/O de red). El copy de IA va aparte.
FAST_WORKERS = 5

# Pasos posibles de un run_item (para etiquetas en la UI).
STEP_LABELS = {
    "pending": "En cola",
    "extrayendo": "Extrayendo web",
    "analizando": "Detectando senales",
    "generando": "Redactando con IA",
    "guardado": "Guardado",
    "error": "Error",
}


def start_run(domains: list[str], limit: int = DEFAULT_LIMIT, source_type: str = "domains", query: str = "") -> int:
    """Crea el run, lo lanza en background y devuelve su id de inmediato."""
    normalized = normalize_domains(domains)
    run_id = create_run(source_type, query, normalized, now_utc())

    if not normalized:
        finish_run(run_id, "done", 0, "No se recibieron dominios validos", now_utc())
        return run_id

    thread = threading.Thread(
        target=_run_job,
        args=(run_id, normalized, limit),
        name=f"run-{run_id}",
        daemon=True,
    )
    thread.start()
    return run_id


def _run_job(run_id: int, domains: list[str], limit: int) -> None:
    set_run_status(run_id, "running")
    saved: list[int] = []  # lead_ids analizados, para el pase de IA

    # --- Pase 1: extracción + scoring en paralelo (rápido, SIN IA) ---
    try:
        with ThreadPoolExecutor(max_workers=FAST_WORKERS) as pool:
            futures = {}
            for domain in domains:
                update_run_item(run_id, domain, status="running", step="extrayendo")
                futures[pool.submit(_analyze_fast, domain, limit)] = domain

            for future in as_completed(futures):
                domain = futures[future]
                try:
                    lead = future.result()
                except Exception as exc:
                    fail_run_item(run_id, domain, short_error(exc))
                    continue
                lead_id = save_lead(lead)
                finish_run_item(run_id, domain, lead, lead_id)
                if lead.get("status") == "analyzed":
                    saved.append(lead_id)

        export_leads(EXPORT_FILE)
        # Los leads ya están listos y navegables; el copy de IA llega después.
        finish_run(run_id, "done", len(saved), "", now_utc())
    except Exception as exc:
        finish_run(run_id, "error", len(saved), short_error(exc), now_utc())
        return

    # --- Pase 2: copy comercial con IA en segundo plano (secuencial) ---
    for lead_id in saved:
        try:
            generate_lead_copy(lead_id)
        except Exception:
            continue
    export_leads(EXPORT_FILE)


def _analyze_fast(domain: str, limit: int) -> dict:
    return analyze_domain(domain, limit=limit, log=_silent, generate_copy=False)


def _silent(_message: str) -> None:
    return None
