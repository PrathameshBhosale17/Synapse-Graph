"""Exercise all four model uses with a simulated Ollama server."""

import json
from uuid import uuid4

import httpx

from synapse_graph import assistant, relationships
from synapse_graph.service import Service
from synapse_graph.storage import FileStore


def test_ollama_requests(monkeypatch, tmp_path):
    calls = []

    def post(url, **kwargs):
        body = kwargs["json"]
        assert url == "http://127.0.0.1:11434/api/chat"
        assert body["model"] == "llama3:latest" and not body["stream"]
        assert not kwargs["trust_env"] and not kwargs["follow_redirects"]
        assert "headers" not in kwargs
        data = json.loads(body["messages"][1]["content"])
        calls.append(data)
        if isinstance(data, list):
            assert "labels" in body["format"]["properties"]
            content = '{"labels":[{"index":0,"kind":"complement","direction":"both"}]}'
        elif "document" in data:
            assert body["format"]["properties"]["denied"]["items"]["enum"] == data["skills"]
            content = '{"denied":["Docker"]}' if "Docker" in data["skills"] else '{"denied":[]}'
        else:
            assert "secret" not in str(data)
            assert "100.0%" in data["facts"][0]
            content = "Direct match for Python."
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"done_reason": "stop", "message": {"content": content}})

    monkeypatch.setattr(assistant.httpx, "post", post)
    service = Service(tmp_path, FileStore(tmp_path))
    try:
        batch = str(uuid4())
        text = b"secret profile with Python but no Docker"
        assert service.job(batch, text.decode()) == ["Docker", "Python"]
        assert not calls
        profile = service.upload(batch, "secret.txt", text, cloud=True)
        assert profile["skills"] == ["Python"]
        skills = service.job(batch, "Looking for Python", cloud=True)
        assert service.ask(batch, skills, "What matches?", cloud=True) == "Direct match for Python."
        assert relationships.classify([("Python", "FastAPI")])[0]["kind"] == "complement"
        assert len(calls) == 4
    finally:
        service.close()
