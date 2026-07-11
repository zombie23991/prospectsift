from dataclasses import dataclass


@dataclass(frozen=True)
class SignalProfile:
    support_tools: dict[str, tuple[str, ...]]
    volume: tuple[str, ...]
    complexity: tuple[str, ...]
    support: tuple[str, ...]
    contact: tuple[str, ...]
    timing: tuple[str, ...]


DEFAULT_PROFILE = SignalProfile(
    support_tools={
        "Intercom": ("intercom.io", "intercomcdn.com", "widget.intercom.io"),
        "Crisp": ("client.crisp.chat", "$crisp", "crisp_website_id"),
        "Zendesk": ("static.zdassets.com", "zendesk", "ze-snippet"),
        "Help Scout": ("helpscout", "beacon-v2.helpscout.net"),
        "HubSpot": ("js.hs-scripts.com", "js.usemessages.com", "hubspot"),
        "Tidio": ("code.tidio.co", "tidiochat"),
        "Chatwoot": ("chatwoot",),
        "Freshdesk": ("freshdesk", "freshworks"),
        "Drift": ("js.driftt.com", "drift.com"),
        "Gorgias": ("gorgias",),
    },
    volume=(
        "customers",
        "clients",
        "users",
        "locations",
        "countries",
        "global",
        "international",
        "enterprise",
        "team",
        "employees",
        "case studies",
        "customer stories",
        "reviews",
        "marketplace",
        "pricing",
        "plans",
    ),
    complexity=(
        "platform",
        "products",
        "services",
        "solutions",
        "enterprise",
        "multi-location",
        "international",
        "marketplace",
        "subscription",
        "subscriptions",
        "payment",
        "payments",
        "billing",
        "invoices",
        "api",
        "webhooks",
        "integrations",
        "partners",
        "compliance",
        "security",
    ),
    support=(
        "documentation",
        "resources",
        "case studies",
        "customer stories",
        "blog",
        "news",
        "press",
    ),
    contact=(
        "about",
        "contact",
        "team",
        "founder",
        "ceo",
        "coo",
        "head of",
        "careers",
        "jobs",
        "linkedin",
    ),
    timing=(
        "careers",
        "jobs",
        "hiring",
        "we are hiring",
        "growth",
        "expansion",
        "new markets",
        "locations",
        "funding",
        "acquisition",
        "partnership",
        "launch",
    ),
)
