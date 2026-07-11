from typing import Any


def calculate_scores(
    volume_signals: list[str],
    complexity_signals: list[str],
    maturity_signals: list[str],
    support_tools: list[str],
    contact_signals: list[str],
    timing_signals: list[str],
) -> dict[str, int | str]:
    volume_score = min(30, len(volume_signals) * 3)
    support_complexity_score = min(25, len(complexity_signals) * 3)
    low_support_maturity_score = calculate_low_support_maturity_score(
        maturity_signals,
        support_tools,
    )
    contactability_score = min(10, len(contact_signals) * 2)
    timing_score = min(10, len(timing_signals) * 2)

    total_score = min(
        100,
        volume_score
        + support_complexity_score
        + low_support_maturity_score
        + contactability_score
        + timing_score,
    )

    return {
        "volume_score": volume_score,
        "support_complexity_score": support_complexity_score,
        "low_support_maturity_score": low_support_maturity_score,
        "contactability_score": contactability_score,
        "timing_score": timing_score,
        "total_score": total_score,
        "category": categorize(total_score),
    }


def calculate_low_support_maturity_score(
    maturity_signals: list[str],
    support_tools: list[str],
) -> int:
    score = 0

    if not support_tools:
        score += 10

    weights = {
        "email_contact": 4,
        "contact_form": 4,
        "whatsapp": 4,
        "basic_faq": 3,
        "no_clear_help_center": 3,
        "no_status_page": 2,
        "no_visible_chat": 2,
    }

    for signal, weight in weights.items():
        if signal in maturity_signals:
            score += weight

    return min(25, score)


def categorize(total_score: int) -> str:
    if total_score >= 85:
        return "Sniper lead"
    if total_score >= 70:
        return "Muy buen lead"
    if total_score >= 55:
        return "Revisar manualmente"
    return "Descartar por ahora"


def support_maturity_label(
    support_tools: list[str],
    maturity_signals: list[str],
    support_signals: list[str],
) -> str:
    if support_tools and len(support_signals) >= 2:
        return "Alta"
    if support_tools or "no_clear_help_center" not in maturity_signals:
        return "Media"
    return "Baja"


def contact_priority(total_score: int, support_maturity: str) -> str:
    if total_score >= 85:
        return "Alta"
    if total_score >= 70 and support_maturity != "Alta":
        return "Alta"
    if total_score >= 55:
        return "Media"
    return "Baja"


def as_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
