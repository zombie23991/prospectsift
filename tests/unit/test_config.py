import pytest

from prospectsift import AnalysisConfig


def test_config_rejects_invalid_max_pages():
    with pytest.raises(ValueError, match="max_pages"):
        AnalysisConfig(max_pages=0)
