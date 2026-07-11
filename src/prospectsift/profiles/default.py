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
        "app",
        "mobile app",
        "download app",
        "app store",
        "google play",
        "thousands of users",
        "community",
        "marketplace",
        "booking",
        "users",
        "customers",
        "reviews",
        "rating",
        "pricing",
        "plans",
        "login",
        "signup",
        "register",
        "onboarding",
        "locations",
    ),
    complexity=(
        "payment",
        "payments",
        "billing",
        "invoices",
        "refunds",
        "cancellation",
        "documents",
        "verification",
        "identity",
        "bookings",
        "changes",
        "onboarding",
        "account",
        "password",
        "subscription",
        "subscriptions",
        "api",
        "webhooks",
        "integrations",
    ),
    support=(
        "help center",
        "support",
        "faq",
        "frequently asked questions",
        "knowledge base",
        "live chat",
        "chat support",
        "whatsapp",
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
    ),
    timing=(
        "careers",
        "jobs",
        "hiring",
        "we are hiring",
        "growth",
        "expansion",
        "new city",
        "new markets",
        "locations",
    ),
)
