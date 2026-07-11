import os
from pathlib import Path


def _load_dotenv() -> None:
    """Carga variables desde un archivo .env en la raiz del proyecto.

    Sin dependencias externas. No sobreescribe variables ya definidas en el
    entorno, asi que exportar la variable a mano sigue teniendo prioridad.
    """
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)) or str(default))
    except ValueError:
        return default


COMMON_CRAWL_INDEX = "CC-MAIN-2026-21"
INDEX_URL = f"https://index.commoncrawl.org/{COMMON_CRAWL_INDEX}-index"
DATA_URL_PREFIX = "https://data.commoncrawl.org/"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
PAGES_DIR = DATA_DIR / "pages"
EXPORTS_DIR = DATA_DIR / "exports"
DB_PATH = DATA_DIR / "lead_sniper.sqlite3"
DOMAINS_FILE = PROJECT_ROOT / "domains.txt"
EXPORT_FILE = EXPORTS_DIR / "leads_export.csv"

TEMPLATES_DIR = PROJECT_ROOT / "app" / "templates"
STATIC_DIR = PROJECT_ROOT / "app" / "static"

REQUEST_TIMEOUT_SECONDS = 20
USER_AGENT = "intake-lead-sniper/1.0"
DEFAULT_LIMIT = 10
MAX_PAGES_PER_DOMAIN = 8

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b").strip()
OLLAMA_TIMEOUT_SECONDS = env_int("OLLAMA_TIMEOUT_SECONDS", 300)


def env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


# External enrichment APIs. Optional: the pipeline falls back to the local
# scraper + Common Crawl when these are not configured.
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "").strip()
SERPAPI_BASE_URL = os.getenv("SERPAPI_BASE_URL", "https://serpapi.com/search").strip()
FIRECRAWL_KEY = os.getenv("FIRECRAWL_KEY", "").strip()
FIRECRAWL_BASE_URL = os.getenv("FIRECRAWL_BASE_URL", "https://api.firecrawl.dev").strip().rstrip("/")

# Develop and test the enrichment pipeline without spending API credits.
ENRICHMENT_MOCK = env_flag("ENRICHMENT_MOCK", False)

INTERESTING_PATH_PARTS = [
    "pricing",
    "precios",
    "plans",
    "help",
    "ayuda",
    "faq",
    "support",
    "soporte",
    "contact",
    "contacto",
    "docs",
    "documentation",
    "developers",
    "api",
    "login",
    "signup",
    "register",
    "app",
    "careers",
    "jobs",
]
