from tests.fixtures import FakeProvider

from prospectsift.api import analyze_domain
from prospectsift.config import AnalysisConfig
from prospectsift.storage.memory import MemoryStorage


def test_memory_storage_saves_latest_result():
    storage = MemoryStorage()
    analyze_domain("example.com", config=AnalysisConfig(extraction_providers=("requests",)), providers=[FakeProvider()], storage=storage)
    assert len(storage.list()) == 1
    assert storage.list()[0].domain == "example.com"
