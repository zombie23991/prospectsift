import re
import unicodedata

from prospectsift.models import DetectedSignal, PageContent
from prospectsift.profiles.default import DEFAULT_PROFILE, SignalProfile


def detect_signals(
    pages: list[PageContent],
    profile: SignalProfile = DEFAULT_PROFILE,
) -> list[DetectedSignal]:
    html = "\n".join(page.html for page in pages)
    text = "\n".join(
        [page.url for page in pages]
        + [page.title for page in pages]
        + [page.description for page in pages]
        + [page.text for page in pages]
    )
    signals: list[DetectedSignal] = []
    signals.extend(_detect_support_tools(html, profile))
    signals.extend(_detect_patterns(text, "volume", profile.volume, 3))
    signals.extend(_detect_patterns(text, "complexity", profile.complexity, 3))
    signals.extend(_detect_patterns(text, "support", profile.support, 1))
    signals.extend(_detect_patterns(text, "contact", profile.contact, 2))
    signals.extend(_detect_patterns(text, "timing", profile.timing, 2))
    signals.extend(_support_maturity_signals(html, text, signals))
    return _unique_signals(signals)


def _detect_support_tools(html: str, profile: SignalProfile) -> list[DetectedSignal]:
    normalized_html = normalize_text(html)
    found: list[DetectedSignal] = []
    for tool, patterns in profile.support_tools.items():
        if any(normalize_text(pattern) in normalized_html for pattern in patterns):
            found.append(DetectedSignal(tool, "support_tool", 0, tool))
    return found


def _detect_patterns(
    text: str, group: str, patterns: tuple[str, ...], weight: int
) -> list[DetectedSignal]:
    normalized_text = normalize_text(text)
    found: list[DetectedSignal] = []
    for pattern in patterns:
        normalized_pattern = normalize_text(pattern)
        if contains_term(normalized_text, normalized_pattern):
            found.append(DetectedSignal(pattern, group, weight, pattern))
    return found


def _support_maturity_signals(
    html: str, visible_text: str, signals: list[DetectedSignal]
) -> list[DetectedSignal]:
    normalized_html = normalize_text(html)
    normalized_text = normalize_text(visible_text)
    has_tool = any(signal.group == "support_tool" for signal in signals)
    maturity: list[DetectedSignal] = []
    if not has_tool:
        maturity.append(DetectedSignal("no_support_tool_detected", "low_maturity", 10))
    if re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", html, re.I) or "mailto:" in normalized_html:
        maturity.append(DetectedSignal("email_contact", "low_maturity", 4))
    if "<form" in normalized_html or "contact form" in normalized_text:
        maturity.append(DetectedSignal("contact_form", "low_maturity", 4))
    if "whatsapp" in normalized_html or "wa.me/" in normalized_html:
        maturity.append(DetectedSignal("whatsapp", "low_maturity", 4))
    if contains_term(normalized_text, "faq"):
        maturity.append(DetectedSignal("basic_faq", "low_maturity", 3))
    if not any(term in normalized_text for term in ("help center", "knowledge base", "documentation")):
        maturity.append(DetectedSignal("no_clear_help_center", "low_maturity", 3))
    if "status page" not in normalized_text and "statuspage" not in normalized_html:
        maturity.append(DetectedSignal("no_status_page", "low_maturity", 2))
    if "live chat" not in normalized_text and "chat support" not in normalized_text:
        maturity.append(DetectedSignal("no_visible_chat", "low_maturity", 2))
    return maturity


def normalize_text(value: str) -> str:
    without_accents = unicodedata.normalize("NFKD", value)
    ascii_text = without_accents.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_text.lower())


def contains_term(text: str, term: str) -> bool:
    if re.fullmatch(r"[a-z0-9_]+", term):
        return re.search(rf"\b{re.escape(term)}\b", text) is not None
    return term in text


def _unique_signals(signals: list[DetectedSignal]) -> list[DetectedSignal]:
    result: list[DetectedSignal] = []
    seen: set[tuple[str, str]] = set()
    for signal in signals:
        key = (normalize_text(signal.name), signal.group)
        if key in seen:
            continue
        seen.add(key)
        result.append(signal)
    return result
