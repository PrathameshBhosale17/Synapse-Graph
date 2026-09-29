import pytest

from synapse.graph.neo4j_client import connect


def test_missing_database_credentials(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NEO4J_URI", "")
    monkeypatch.setenv("NEO4J_PASSWORD", "")
    with pytest.raises(ValueError, match="NEO4J_URI"):
        with connect():
            pytest.fail("Should stop before opening the driver.")
