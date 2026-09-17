"""Exercise all four hosted uses without a network connection or real documents."""

import json
from uuid import uuid4

from synapse_graph import assistant, relationships
from synapse_graph.service import Service
from synapse_graph.storage import FileStore


def test_gpt_requests(monkeypatch, tmp_path):
    monkeypatch.setenv("SYNAPSE_CLOUD", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    calls = []

    class Response:
        def __init__(self, content):
            self.content = content

        def raise_for_status(self):
            pass

        def json(self):
            return {"status": "completed", "output": [{"type":"message", "content":[
                {"type":"output_text", "text":self.content}]}]}

    def post(url, **kwargs):
        body = kwargs["json"]
        assert url == "https://api.openai.com/v1/responses"
        assert body["model"] == "gpt-5-mini" and not body["store"]
        assert kwargs["headers"]["Authorization"] == "Bearer fake"
        data = json.loads(body["input"])
        calls.append(data)
        if isinstance(data, list):
            return Response('{"labels":[{"index":0,"kind":"complement","direction":"both"}]}')
        if "document" in data:
            return Response('{"mentions":[{"skill":"Python","quote":"Python"}]}')
        assert "secret" not in str(data)
        assert data["results"][0]["score"] == 1
        return Response("Direct match for Python.")

    monkeypatch.setattr(assistant.httpx, "post", post)
    service = Service(tmp_path, FileStore(tmp_path))
    try:
        batch = str(uuid4())
        service.upload(batch, "secret.txt", b"secret profile with Python", cloud=True)
        skills = service.job(batch, "Looking for Python", cloud=True)
        assert service.ask(batch, skills, "What matches?", cloud=True) == "Direct match for Python."
        assert relationships.classify([("Python","FastAPI")])[0]["kind"] == "complement"
        assert len(calls) == 4
    finally:
        service.close()
