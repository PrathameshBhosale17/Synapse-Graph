from unittest.mock import Mock
import os

import pytest

from scripts import run_aura


def test_refuses_missing_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
    with pytest.raises(ValueError, match="AuraDB"):
        run_aura.serve(tmp_path)


def test_launch_verifies_catalog_and_keeps_local_checkpoints_separate(tmp_path, monkeypatch):
    for key in ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD", "NEO4J_DATABASE",
                "SYNAPSE_CLOUD", "OPENAI_API_KEY"):
        monkeypatch.setenv(key, "inherited")
    (tmp_path / ".env.aura").write_text(
        "NEO4J_URI=neo4j+s://example.databases.neo4j.io\nNEO4J_USERNAME=test\n"
        "NEO4J_PASSWORD=example\nNEO4J_DATABASE=demo\nSYNAPSE_CLOUD=1\n"
    )
    service, check, create = Mock(), Mock(), Mock()
    monkeypatch.setattr(run_aura, "Service", service)
    monkeypatch.setattr(run_aura, "check_database", check)
    monkeypatch.setattr(run_aura, "create", create)
    run_aura.serve(tmp_path)
    service.assert_called_once_with(tmp_path / "private" / "aura")
    check.assert_called_once_with(service.return_value.store)
    create.return_value.run.assert_called_once_with(transport="http", host="127.0.0.1", port=8011)
    service.return_value.close.assert_called_once()
    assert os.environ["NEO4J_DATABASE"] == "demo"
    assert os.environ["SYNAPSE_CLOUD"] == "0" and "OPENAI_API_KEY" not in os.environ
