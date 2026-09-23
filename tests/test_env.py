import pytest

from synapse.graph.neo4j_client import connect
from synapse_graph.assistant import enabled


def test_credentials_are_optional_and_separate(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("SYNAPSE_CLOUD", "0")
    monkeypatch.setenv("NEO4J_URI", "")
    monkeypatch.setenv("NEO4J_PASSWORD", "")
    assert not enabled()
    with pytest.raises(ValueError, match="NEO4J_URI"):
        with connect():
            pytest.fail("Should stop before opening the driver.")
