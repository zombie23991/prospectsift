from typing import Any

import requests

from app.config import (
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT_SECONDS,
)


def generate_text(prompt: str) -> tuple[str | None, str | None]:
    if LLM_PROVIDER != "ollama":
        return None, f"Proveedor LLM no soportado: {LLM_PROVIDER}"

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 900,
        },
    }

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()
    except requests.Timeout:
        return None, (
            f"Ollama tardo mas de {OLLAMA_TIMEOUT_SECONDS} segundos. "
            "El modelo local puede estar cargando o generando lento."
        )
    except requests.ConnectionError as exc:
        return None, f"No se pudo conectar con Ollama: {_short_error(exc)}"
    except requests.RequestException as exc:
        return None, _short_error(exc)
    except ValueError as exc:
        return None, f"Respuesta JSON invalida de Ollama: {_short_error(exc)}"

    text = data.get("response")
    if not isinstance(text, str) or not text.strip():
        return None, "Ollama no devolvio contenido en response"

    return text.strip(), None


def _short_error(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    return message[:220] or exc.__class__.__name__
