from prospectsift.config import AnalysisConfig
from prospectsift.models import DetectedSignal
from prospectsift.scoring.engine import score_signals


def test_score_signals_calculates_category():
    signals = [DetectedSignal(f"v{i}", "volume", 3) for i in range(10)]
    signals += [DetectedSignal(f"c{i}", "complexity", 3) for i in range(8)]
    signals += [DetectedSignal("no_support_tool_detected", "low_maturity", 10)]
    score = score_signals(signals, AnalysisConfig())
    assert score.total >= 55
    assert score.category in {"Manual review", "Strong prospect", "Top prospect"}
