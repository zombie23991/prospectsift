from prospectsift.config import AnalysisConfig
from prospectsift.models import DetectedSignal, ProspectScore, ScoreBreakdown


def score_signals(signals: list[DetectedSignal], config: AnalysisConfig) -> ProspectScore:
    by_group: dict[str, list[DetectedSignal]] = {}
    for signal in signals:
        by_group.setdefault(signal.group, []).append(signal)

    breakdown = ScoreBreakdown(
        volume=min(30, sum(signal.weight for signal in by_group.get("volume", []))),
        complexity=min(25, sum(signal.weight for signal in by_group.get("complexity", []))),
        low_maturity=min(
            25,
            sum(signal.weight for signal in by_group.get("digital_presence", []))
            + sum(signal.weight for signal in by_group.get("low_maturity", [])),
        ),
        contactability=min(10, sum(signal.weight for signal in by_group.get("contact", []))),
        timing=min(10, sum(signal.weight for signal in by_group.get("timing", []))),
    )
    total = breakdown.total
    return ProspectScore(total=total, category=categorize_score(total, config), breakdown=breakdown)


def categorize_score(total: int, config: AnalysisConfig) -> str:
    thresholds = config.scoring_thresholds
    if total >= thresholds["top_prospect"]:
        return "Top prospect"
    if total >= thresholds["strong_prospect"]:
        return "Strong prospect"
    if total >= thresholds["manual_review"]:
        return "Manual review"
    return "Low priority"
