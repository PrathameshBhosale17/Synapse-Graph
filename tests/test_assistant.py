import httpx
import pytest

from synapse_graph import assistant
from synapse_graph.documents import Vocabulary


@pytest.mark.parametrize("model, available", [("llama3:latest", True), ("other", False)])
def test_inventory(monkeypatch, model, available):
    def get(url, **kwargs):
        assert url == "http://127.0.0.1:11434/api/tags"
        assert kwargs["trust_env"] is False
        return httpx.Response(200, request=httpx.Request("GET", url),
                              json={"models": [{"name": model}]})

    monkeypatch.setattr(httpx, "get", get)
    assert assistant.enabled() is available


def test_no_ollama(monkeypatch):
    def offline(*args, **kwargs):
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(httpx, "get", offline)
    monkeypatch.setattr(httpx, "post", offline)
    assert not assistant.enabled()
    with pytest.raises(assistant.CloudError, match="Start Ollama"):
        assistant.respond("test", {})


@pytest.mark.parametrize("reply", ["bad", '{"denied":"Python"}', '{"denied":["Git"]}'])
def test_reject_invalid_skill_checks(monkeypatch, reply):
    monkeypatch.setattr(assistant, "respond", lambda *args: reply)
    with pytest.raises(assistant.CloudError):
        assistant.cloud_skills("Python and GitHub", Vocabulary(["Python", "Git"]))


def test_incomplete_response(monkeypatch):
    def post(url, **kwargs):
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"done_reason": "length", "message": {"content": "partial"}})

    monkeypatch.setattr(httpx, "post", post)
    with pytest.raises(assistant.CloudError, match="Incomplete"):
        assistant.respond("test", {})


def test_session_explanation(monkeypatch):
    rows = [dict(name="private.txt", score=1, details=[dict(skill="Python", status="direct", credit=1)])]
    assert "Python" in assistant.explain("Explain #1", rows)

    def fake(instructions, data):
        assert "private.txt" not in str(data)
        assert "100.0%" in data["facts"][0]
        return "One direct match."

    monkeypatch.setattr(assistant, "respond", fake)
    assert assistant.explain("Why #1?", rows, True) == "One direct match."
    for mode in (False, True):
        with pytest.raises(ValueError):
            assistant.explain("Why #2?", rows, mode)
