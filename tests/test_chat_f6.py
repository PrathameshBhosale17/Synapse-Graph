import pytest

from synapse.mcp.chat import ask


def test_chat_requires_rank_and_permission(local_engine, session_id, monkeypatch):
    monkeypatch.setattr('synapse.agent.enabled', lambda: False)
    service = local_engine
    service.upload(session_id, "sample.txt", b"Python")
    assert "#1 sample" in ask(service, session_id, ["Python"], "Explain #1")
    with pytest.raises(ValueError, match="disabled"):
        ask(service, session_id, ["Python"], "Explain #1", hosted=True)
    with pytest.raises(ValueError, match="question"):
        ask(service, session_id, ["Python"], "  ")
