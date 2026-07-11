from tests.fixtures import SYNTHETIC_HTML

from prospectsift.extraction.html import parse_page
from prospectsift.signals.detectors import detect_signals


def test_detect_signals_groups_expected_terms():
    signals = detect_signals([parse_page("https://example.com", SYNTHETIC_HTML)])
    groups = {signal.group for signal in signals}
    names = {signal.name for signal in signals}
    assert "volume" in groups
    assert "complexity" in groups
    assert "pricing" in names
    assert "payments" in names
