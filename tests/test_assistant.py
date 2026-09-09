import json
import pytest
from synapse_graph import assistant
from synapse_graph.documents import Vocabulary


def test_cloud_requires_both_settings(monkeypatch):
    monkeypatch.delenv("SYNAPSE_CLOUD", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    with pytest.raises(assistant.CloudError):
        assistant.respond("test", {})


def test_grounded_output(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("SYNAPSE_CLOUD", "1")

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            text = json.dumps({"mentions": [
                {"skill":"Python","quote":"Python"},
                {"skill":"Git","quote":"Git"},
                {"skill":"Docker","quote":"Python"}]})
            return {"status":"completed","output":[{"type":"message","content":[
                {"type":"output_text","text":text}]}]}

    def fake(url, headers, json, **kwargs):
        assert json["store"] is False and json["model"] == "gpt-5-mini"
        assert json["text"]["format"]["strict"]
        return Reply()
    monkeypatch.setattr(assistant.httpx, "post", fake)
    vocab = Vocabulary(["Python", "Git", "Docker"])
    assert assistant.cloud_skills("Python and GitHub", vocab) == {"Python":"Python"}


def test_session_explanation(monkeypatch):
    rows = [dict(name="private.txt", score=1, details=[dict(skill="Python", status="direct")])]
    assert "Python" in assistant.explain("Explain #1", rows)
    def fake(instructions, data):
        assert "private.txt" not in str(data)
        return "One direct match."
    monkeypatch.setattr(assistant, "respond", fake)
    assert assistant.explain("Why #1?", rows, True) == "One direct match."
    with pytest.raises(ValueError):
        assistant.explain("Why #2?", rows)
